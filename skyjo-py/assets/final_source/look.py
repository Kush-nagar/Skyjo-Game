"""Shared look of the final set: palette, light and metal. Uses the modelling kit of the card concepts."""
import sys
from pathlib import Path

FINAL = Path(__file__).parents[1] / "final"
sys.path.insert(0, str(Path(__file__).parents[2] / "concepts" / "cards" / "source"))

import bpy
import kit
from kit import *
from shapely.geometry import LineString

HERE = Path(__file__).parent
kit.FONTS = FINAL / "fonts"
BLACK = "Outfit-Black.ttf"

MIDNIGHT, INK, VIOLET = "#14102E", "#0E0A22", "#4A2A9A"
GOLD, IVORY, BERRY, TEAL = "#E8B84F", "#FBF3E2", "#D93A6A", "#1FA592"


def stage_light():
    """Soft light from the top left, warm highlights in the gold and cool violet shadows."""
    studio("toybox")
    s = bpy.context.scene
    s.cycles.samples = 96
    ramp = next(n for n in s.world.node_tree.nodes if n.type == "VALTORGB").color_ramp
    for e, c in zip(ramp.elements, ("#2A2050", "#4B3E78", "#8F84B4", "#FFF4DE", "#FFFFFF")):
        e.color = lin(c)
    next(n for n in s.world.node_tree.nodes if n.type == "BACKGROUND").inputs["Strength"].default_value = 0.8


def gold(rough=0.24, glow=0.12):
    return mat("#FFC861", rough, metal=1.0, coat=0.3, glow=glow)


def flat(color):
    """A colour that light cannot wash out: matt, no reflections."""
    m = mat(color, 1.0, coat=0)
    m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0
    return m


def facets(outline, m, z, h, x=0, y=0):
    """A cut gem: every edge of the outline rises to one point in the middle."""
    n = len(outline)
    mesh = bpy.data.meshes.new("f")
    mesh.from_pydata([(a + x, b + y, z) for a, b in outline] + [(x, y, z + h)], [],
                     [(i, (i + 1) % n, n) for i in range(n)])
    mesh.materials.append(m)
    ob = bpy.data.objects.new("f", mesh)
    bpy.context.collection.objects.link(ob)
    return ob


def spikes(n, outer, inner, turn=90):
    return [((inner if i % 2 else outer) * math.cos(math.radians(turn + 180 * i / n)),
             (inner if i % 2 else outer) * math.sin(math.radians(turn + 180 * i / n))) for i in range(2 * n)]


def line(pts, w):
    return LineString(pts).buffer(w / 2, 8)
