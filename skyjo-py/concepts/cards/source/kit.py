"""Small 3D modelling kit on top of Blender (bpy). Flat outlines come from shapely, Blender gives them depth."""
import math
from pathlib import Path

import bpy
import numpy as np
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageFilter
from shapely import affinity, make_valid
from shapely.geometry import MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).parent
FONTS = HERE.parent / "fonts"
_fonts = {}


# --- outlines ---

def rrect(w, h, r, x=0, y=0):
    r = min(r, w / 2 - 0.005, h / 2 - 0.005)
    return box(x - w / 2 + r, y - h / 2 + r, x + w / 2 - r, y + h / 2 - r).buffer(r, 24)


def soften(p, r):
    """Round every corner, inside and outside."""
    return p.buffer(-r, 16).buffer(2 * r, 16).buffer(-r, 16)


def star(n, outer, inner, r=0.2, turn=90):
    pts = []
    for i in range(2 * n):
        a, d = math.radians(turn + 180 * i / n), inner if i % 2 else outer
        pts.append((d * math.cos(a), d * math.sin(a)))
    return soften(Polygon(pts), r)


def clover(size):
    d = size * 0.46
    return soften(unary_union([Point(x * d, y * d).buffer(size * 0.56, 32) for x in (-1, 1) for y in (-1, 1)]), 0.08 * size)


def text(s, size, font="TitanOne-Regular.ttf", track=0.0):
    """The outline of a word, centred on 0,0. size is the height of a digit."""
    if font not in _fonts:
        f = TTFont(FONTS / font)
        _fonts[font] = f, f.getGlyphSet(), f.getBestCmap()
    f, glyphs, cmap = _fonts[font]
    x, shape = 0, Polygon()
    for ch in s:
        g = glyphs[cmap[ord(ch)]]
        pen = DecomposingRecordingPen(glyphs)
        g.draw(pen)
        rings, cur = [], []
        for op, args in pen.value:
            if op == "moveTo":
                cur = [args[0]]
            elif op == "lineTo":
                cur.append(args[0])
            elif op == "qCurveTo":
                pts = list(args)
                if pts[-1] is None:    # a closed curve with no fixed point: start halfway between two
                    a, b = pts[-2], pts[0]
                    pts[-1] = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                    cur = [pts[-1]]
                p0 = cur[-1]
                for i in range(len(pts) - 1):
                    c = pts[i]
                    e = pts[i + 1] if i == len(pts) - 2 else ((c[0] + pts[i + 1][0]) / 2, (c[1] + pts[i + 1][1]) / 2)
                    cur += [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * d for a, b, d in zip(p0, c, e))
                            for t in [k / 10 for k in range(1, 11)]]
                    p0 = e
            elif op == "curveTo":
                p0, (a, b, c) = cur[-1], args
                cur += [tuple((1 - t) ** 3 * w + 3 * t * (1 - t) ** 2 * u + 3 * t * t * (1 - t) * v + t ** 3 * z
                              for w, u, v, z in zip(p0, a, b, c)) for t in [k / 14 for k in range(1, 15)]]
            else:
                rings.append(make_valid(Polygon(cur)).buffer(0.01))
        glyph = Polygon()
        for r in sorted(rings, key=lambda r: -r.area):    # a ring inside the shape so far is a hole
            inside = glyph.contains(r.representative_point())
            glyph = glyph.difference(r) if inside else glyph.union(r)
        shape = shape.union(affinity.translate(glyph, x))
        x += g.width + track * 1000
    ref = _ref(font)
    shape = affinity.scale(shape, size / ref, size / ref, origin=(0, 0))
    a, b, c, d = shape.bounds
    return affinity.translate(shape, -(a + c) / 2, -(size / 2))


def _ref(font):
    f = _fonts[font][0]
    return getattr(f["OS/2"], "sCapHeight", 0) or 700


def move(p, x=0, y=0, turn=0, scale=1):
    return affinity.translate(affinity.rotate(affinity.scale(p, scale, scale, origin=(0, 0)), turn, origin=(0, 0)), x, y)


# --- 3D ---

def lin(hexa, k=1.0):
    c = [int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [min(1, k * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)) for v in c] + [1]


def mix(a, b, t):
    va, vb = ([int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in (a, b))
    return "#" + "".join(f"{round(p + (q - p) * t):02X}" for p, q in zip(va, vb))


def mat(color, rough=0.28, metal=0.0, coat=0.6, glow=0.0):
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.08
    b.inputs["Specular IOR Level"].default_value = 0.5 if coat else 0.15
    if glow:
        b.inputs["Emission Color"].default_value = lin(color)
        b.inputs["Emission Strength"].default_value = glow
    return m


def solid(shape, m, z=0.0, h=0.2, bevel=0.1, x=0, y=0):
    """Give a flat outline depth: it stands on z, is h high and has a round edge. Returns its top."""
    if shape.is_empty:
        return z
    if hasattr(shape, "geoms"):
        for part in shape.geoms:
            if part.area > 1e-4:
                solid(part, m, z, h, bevel, x, y)
        return z + h
    bevel = min(bevel, h / 2)
    while shape.buffer(-bevel, 12).area < 0.12 * shape.area:    # too thin for this edge
        bevel *= 0.7
    shape = affinity.translate(shape, x, y).buffer(-bevel, 12).simplify(0.002)
    cu = bpy.data.curves.new("c", "CURVE")
    cu.dimensions, cu.fill_mode = "2D", "BOTH"
    cu.extrude, cu.bevel_depth, cu.bevel_resolution = h / 2 - bevel, bevel, 8
    for p in getattr(shape, "geoms", [shape]):
        if p.is_empty:
            continue
        for ring in [p.exterior, *p.interiors]:
            pts = list(ring.coords)[:-1]
            sp = cu.splines.new("POLY")
            sp.points.add(len(pts) - 1)
            for q, (a, b) in zip(sp.points, pts):
                q.co = (a, b, 0, 1)
            sp.use_cyclic_u = True
    ob = bpy.data.objects.new("o", cu)
    ob.location.z = z + h / 2
    cu.materials.append(m)
    bpy.context.collection.objects.link(ob)
    return z + h


def ball(m, x, y, z, rx, ry=None, rz=None, turn=0, tilt=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, location=(x, y, z))
    ob = bpy.context.object
    ob.scale = (rx, ry or rx, rz or rx)
    ob.rotation_euler = (math.radians(tilt), 0, math.radians(turn))
    bpy.ops.object.shade_smooth()
    ob.data.materials.append(m)
    return ob


def blob(m, balls, detail=0.035):
    """Balls melted together into one soft shape, such as a cloud."""
    obs = [ball(m, *b) for b in balls]
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    ob = bpy.context.object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    r = ob.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", detail, True
    s = ob.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = 0.6, 12
    return ob


def along(shape, step):
    """Points at even steps along an outline."""
    ring = shape.exterior
    n = round(ring.length / step)
    return [ring.interpolate(i / n, normalized=True).coords[0] for i in range(n)]


# --- light and camera; light always comes from the top left ---

def studio(style):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            for d in prefs.devices:
                d.use = d.type == kind
            s.cycles.device = "GPU"
            break
        except TypeError:
            continue
    s.cycles.samples, s.cycles.use_denoising = 160, True
    s.cycles.sample_clamp_indirect = 4
    s.render.film_transparent = True
    s.render.image_settings.color_mode, s.render.image_settings.color_depth = "RGBA", "8"
    s.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    co = n.new("ShaderNodeTexCoord")
    dot = n.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = (-0.55, 0.6, 0.58)
    ramp = n.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    bands = {"toybox": [(0, "#8FA6C8"), (0.45, "#A9BCD8"), (0.62, "#C4D4EA"), (0.8, "#FFFFFF"), (1, "#FFFFFF")],
             "nightshow": [(0, "#7A2F86"), (0.3, "#2A1C66"), (0.55, "#3B2C80"), (0.72, "#FFE9C4"), (1, "#FFFFFF")]}[style]
    e[0].position, e[0].color = bands[0][0], lin(bands[0][1])
    e[1].position, e[1].color = bands[-1][0], lin(bands[-1][1])
    for p, c in bands[1:-1]:
        e.new(p).color = lin(c)
    half = n.new("ShaderNodeMapRange")
    half.inputs["From Min"].default_value = -1
    l.new(co.outputs["Generated"], dot.inputs[0])
    l.new(dot.outputs["Value"], half.inputs["Value"])
    l.new(half.outputs["Result"], ramp.inputs["Fac"])
    l.new(ramp.outputs["Color"], n["Background"].inputs["Color"])
    n["Background"].inputs["Strength"].default_value = {"toybox": 0.75, "nightshow": 0.7}[style]

    def sun(power, angle, tilt, color="#FFFFFF"):
        d = bpy.data.lights.new("sun", "SUN")
        d.energy, d.angle, d.color = power, math.radians(angle), lin(color)[:3]
        ob = bpy.data.objects.new("sun", d)
        ob.rotation_euler = tilt
        s.collection.objects.link(ob)

    # -Z of the lamp points from the top left down to the lower right
    r = math.radians
    sun({"toybox": 2.3, "nightshow": 2.4}[style], 14, (r(-38), r(-32), 0), {"toybox": "#FFF8EC", "nightshow": "#FFF1DC"}[style])
    if style == "nightshow":
        sun(0.6, 20, (r(50), r(45), 0), "#FF4F9A")


def shoot(path, w, h, px, bloom=0.0, samples=None):
    """Photograph the area w x h around 0,0 from straight above. px is the picture width."""
    s = bpy.context.scene
    cam = bpy.data.cameras.new("cam")
    cam.type, cam.ortho_scale = "ORTHO", max(w, h)
    ob = bpy.data.objects.new("cam", cam)
    ob.location.z = 40
    s.collection.objects.link(ob)
    s.camera = ob
    s.render.resolution_x, s.render.resolution_y = px, round(px * h / w)
    if samples:
        s.cycles.samples = samples
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    s.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    if bloom:
        glow(path, bloom)


def glow(path, k):
    """Soft light around the brightest parts. The outline of the picture stays as it is."""
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im, float) / 255
    rgb = a[..., :3] * a[..., 3:]
    hot = rgb * np.clip((rgb.max(-1, keepdims=True) - 0.8) / 0.2, 0, 1)
    src = Image.fromarray((hot * 255).astype("uint8"))
    out = a[..., :3]
    for r, g in ((im.width / 90, 0.6), (im.width / 30, 0.5)):
        b = np.asarray(src.filter(ImageFilter.GaussianBlur(r)), float) / 255 * k * g
        out = 1 - (1 - out) * (1 - np.clip(b, 0, 1))
    Image.fromarray((np.dstack([out, a[..., 3]]) * 255).round().astype("uint8"), "RGBA").save(path)


def halo(path, color, size, k=1.0):
    """Coloured light behind a picture, fading out over size pixels."""
    im = Image.open(path).convert("RGBA")
    a = im.getchannel("A")
    soft = np.zeros((im.height, im.width))
    for r, g in ((size / 5, 0.9), (size / 2.2, 1.0)):
        soft = np.maximum(soft, np.asarray(a.filter(ImageFilter.GaussianBlur(r)), float) / 255 * g)
    under = Image.new("RGBA", im.size, color)
    under.putalpha(Image.fromarray((np.clip(soft * k, 0, 1) * 255).astype("uint8")))
    under.alpha_composite(im)
    under.save(path)
