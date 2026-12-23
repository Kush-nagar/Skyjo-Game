"""Scenes, avatars, icons and light effects, made from GPT's pictures and own drawing.
python raster.py gpt_folder [scenes|avatars|icons|effects ...]"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from scipy import ndimage

HERE = Path(__file__).parent
FINAL = HERE.parent / "final"
CONCEPT = HERE.parents[1] / "concepts" / "backgrounds" / "nightshow" / "layers"
GPT = Path(sys.argv[1])
W, H = 1920, 1080
rng = np.random.default_rng(7)


def load(name, mode="RGB"):
    return Image.open(GPT / name).convert(mode)


def arr(im):
    return np.asarray(im, float) / 255


def img(a):
    """Back to 8 bits with a little noise, so soft gradients do not show bands."""
    n = rng.random(a.shape[:2] + (1,)) if a.ndim == 3 else rng.random(a.shape)
    return Image.fromarray((a * 255 + n * 0.999).clip(0, 255).astype("uint8"))


def full(name):
    return load(name).resize((W, H), Image.LANCZOS)


def radial(cx, cy, rx, ry, p=2.0):
    y, x = np.mgrid[0:H, 0:W]
    return np.exp(-(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2) ** (p / 2))


def save_jpg(im, name):
    im.save(FINAL / "scenes" / name, quality=93, subsampling=0)


def layer(color, alpha):
    a = np.zeros(alpha.shape + (4,))
    a[..., :3] = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    a[..., 3] = alpha.clip(0, 1)
    out = img(a)
    clear = alpha <= 0.002
    px = np.asarray(out).copy()
    px[clear] = 0
    return Image.fromarray(px)


# --- scenes ---

def table():
    a = arr(full("table.webp"))
    lum = ndimage.gaussian_filter(a.mean(-1), 60)
    detail = ndimage.gaussian_filter(a.mean(-1), 0.8) / lum - 1    # GPT's pattern without its uneven light
    # the left third holds the clearest pattern: mirror it so both sides look the same
    axis = 966    # the middle of a fan
    detail = detail[:, [x if x <= axis else 2 * axis - x for x in range(W)]]
    light = 0.30 + 0.70 * radial(W / 2, H / 2, 1150, 720)
    base = np.array([0.235, 0.135, 0.47])[None, None] * light[..., None]
    out = base * (1 + 1.2 * detail.clip(-0.2, 0.2))[..., None]
    edge = 12
    frame = np.ones((H, W), bool)
    frame[edge:-edge, edge:-edge] = False
    out[frame] = a[frame]
    s = 54    # corner pieces stay as GPT made them
    for ys in (slice(0, s), slice(H - s, H)):
        for xs in (slice(0, s), slice(W - s, W)):
            c = a[ys, xs]
            g = ((c[..., 0] - c[..., 2] > 0.06) | frame[ys, xs])
            g = ndimage.gaussian_filter(ndimage.binary_dilation(ndimage.binary_closing(g, iterations=2)).astype(float), 0.7)[..., None]
            out[ys, xs] = out[ys, xs] * (1 - g) + c * g
    save_jpg(img(out), "table.jpg")


def card_fan(h):
    """Three real cards of the game, standing on the floor side by side."""
    big = Image.new("RGBA", (h * 2, round(h * 1.4)))
    for name, turn, dx in (("card_-2", 12, -0.29), ("card_3", 0, 0), ("card_12", -12, 0.31)):
        c = Image.open(FINAL / "cards" / f"{name}.png")
        c = c.resize((round(h * c.width / c.height), h), Image.LANCZOS).rotate(turn, Image.BICUBIC, expand=True)
        c = c.crop(c.getbbox())
        at = round(big.width / 2 + dx * h - c.width / 2), big.height - c.height
        sh = Image.new("RGBA", (c.width + 60, c.height + 60), "#07041A")
        al = Image.new("L", sh.size)
        al.paste(c.getchannel("A"), (30, 30))
        sh.putalpha(al.filter(ImageFilter.GaussianBlur(12)).point(lambda v: v * 0.6))
        big.alpha_composite(sh, (at[0] - 20, at[1] - 30))
        big.alpha_composite(c, at)
    return big.crop(big.getbbox())


def menu():
    a = arr(full("menu.webp"))
    # lift the dead black middle to a deep violet, like stage haze behind the logo
    haze = radial(W / 2, 430, 560, 380, 2.4)[..., None] * np.array([0.20, 0.10, 0.47])
    a = 1 - (1 - a) * (1 - haze)
    # floor and wall patch over the painted cards: take the same area from the clean side of the stage
    im = img(a)
    px = arr(im)
    # paint out GPT's cards: wall from just above them, floor from just right of them
    x0, x1, y0, y1, ground = 14, 480, 545, 966, 868
    patch = np.repeat(px[500:545, x0:x1].mean(0)[None], y1 - y0, 0) * np.linspace(1, 0.7, y1 - y0)[:, None, None]
    strip = px[ground:y1, 520:700]
    tiles = np.concatenate([strip[:, ::-1], strip] * 2, 1)
    patch[ground - y0:] = tiles[:, -(x1 - x0):]
    m = np.zeros((H, W))
    m[y0 + 6:y1 - 14, x0 + 12:x1 - 12] = 1
    m = ndimage.gaussian_filter(m, (3, 8))[..., None]
    p = px.copy()
    p[y0:y1, x0:x1] = patch
    im = img(px * (1 - m) + p * m).convert("RGBA")
    fan = card_fan(350)
    fx, floor = 268 - fan.width // 2, 912
    r = np.asarray(fan.transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(4)), float).copy()[:46]
    r[..., 3] *= np.linspace(0.42, 0.0, 46)[:, None]
    im.alpha_composite(Image.fromarray(r.astype("uint8")), (fx, floor - 1))
    im.alpha_composite(fan, (fx, floor - fan.height))
    # GPT's front steps jump near both ends: continue them to the picture edges
    px = arr(im.convert("RGB"))
    y0, y1, a, b = 942, 1042, 440, 1480
    ends = np.ones(W)
    ends[a:b] = 0
    ends = ndimage.gaussian_filter(ends, 6)[None, :, None]
    fade = np.interp(np.arange(y0, y1), [y0, y0 + 9, y1 - 5, y1 - 1], [0, 1, 1, 0])[:, None, None]
    long = np.concatenate([px[y0:y1, a:2 * a][:, ::-1], px[y0:y1, a:b], px[y0:y1, 2 * b - W:b][:, ::-1]], 1)    # mirrored ends
    px[y0:y1] = px[y0:y1] * (1 - ends * fade) + long * ends * fade
    save_jpg(img(px), "menu.jpg")


def win():
    a = arr(full("win.webp"))
    glow = radial(1240, 420, 760, 520)[..., None] * np.array([0.10, 0.045, 0.20])
    a = 1 - (1 - a) * (1 - glow)
    save_jpg(img(a), "win.jpg")


def clean_alpha(im, lo=0.25):
    """Drop stray specks and near-invisible haze left by the picture tool."""
    a = np.asarray(im).copy()
    al = ((a[..., 3] / 255 - lo) / (0.96 - lo)).clip(0, 1)
    lab, n = ndimage.label(al > 0.02)
    size = np.bincount(lab.ravel())
    al[(size < 4000)[lab] & (lab > 0)] = 0
    # colour of soft edge pixels comes from the nearest solid pixel
    idx = ndimage.distance_transform_edt(al < 0.97, return_distances=False, return_indices=True)
    a[..., :3] = a[..., :3][tuple(idx)]
    a[..., 3] = (al * 255).round()
    a[al == 0] = 0
    return Image.fromarray(a)


def trophy():
    t = clean_alpha(load("trophy.webp", "RGBA"))
    t = t.crop(t.getbbox())
    t.resize((round(t.width * 760 / t.height), 760), Image.LANCZOS).save(FINAL / "scenes" / "trophy.png", optimize=True)


def scenes():
    table(), menu(), win(), trophy()


# --- avatars ---

NAMES = "fox wolf owl lynx bear stag raven tiger".split()


def avatars():
    sheet = clean_alpha(load("avatars.webp", "RGBA"))
    a = np.asarray(sheet).copy()
    lab, n = ndimage.label(a[..., 3] > 8)
    boxes = [(i + 1, s) for i, s in enumerate(ndimage.find_objects(lab)) if (lab[s] == i + 1).sum() > 40000]
    boxes.sort(key=lambda b: (b[1][0].stop > 700, b[1][1].start))
    assert len(boxes) == 8, len(boxes)
    for name, (i, (ys, xs)) in zip(NAMES, boxes):
        c = a[ys, xs].copy()
        c[lab[ys, xs] != i] = 0
        # the ring is 392 px wide and ends at the lower edge of each piece; horns and ears stand out above it
        im = Image.fromarray(c)
        size = 480
        out = Image.new("RGBA", (size, size))
        out.alpha_composite(im, (round(size / 2 - im.width / 2), size - im.height - 6))
        rgb = arr(out.convert("RGB")) ** 0.80    # brighter, for small sizes
        o = ImageEnhance.Color(Image.fromarray((rgb * 255).astype("uint8"))).enhance(1.22)
        o.putalpha(out.getchannel("A"))
        o.resize((320, 320), Image.LANCZOS).save(FINAL / "avatars" / f"{name}.png", optimize=True)


# --- icons: drawn at 8x on a 24 x 24 grid ---

def icons():
    S = 32
    def draw(name, f):
        im = Image.new("L", (24 * S, 24 * S))
        d = ImageDraw.Draw(im)
        class G:
            def line(s, pts, w=2.4, fill=255):
                p = [(x * S, y * S) for x, y in pts]
                d.line(p, fill=fill, width=round(w * S), joint="curve")
                for x, y in p:
                    d.ellipse([x - w * S / 2, y - w * S / 2, x + w * S / 2, y + w * S / 2], fill=fill)
            def poly(s, pts, fill=255, r=0.7):
                d.polygon([(x * S, y * S) for x, y in pts], fill=fill)
                s.line(list(pts) + [pts[0]], r * 2, fill) if r else None
            def disc(s, x, y, r, fill=255):
                d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=fill)
            def arc(s, x, y, r, a, b, w=2.4):
                n = 40
                s.line([(x + r * math.cos(math.radians(a + (b - a) * i / n)), y + r * math.sin(math.radians(a + (b - a) * i / n)))
                        for i in range(n + 1)], w)
            def box(s, x, y, w, h, r=1, fill=255):
                d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], r * S, fill=fill)
        f(G())
        a = np.zeros((96, 96, 4), "uint8")
        a[..., :3] = (251, 243, 226)
        a[..., 3] = np.asarray(im.resize((96, 96), Image.LANCZOS))
        Image.fromarray(a).save(FINAL / "icons" / f"{name}.png", optimize=True)

    def slash(g):
        g.line([(4, 4), (20, 20)], 5.2, 0)
        g.line([(4, 4), (20, 20)], 2.4)
    speaker = lambda g: g.poly([(3.6, 9.6), (7.4, 9.6), (12, 5.6), (12, 18.4), (7.4, 14.4), (3.6, 14.4)])
    def note(g):
        g.line([(9, 17), (9, 5.6), (19, 3.8), (19, 15)], 2.2)
        g.poly([(9, 5.6), (19, 3.8), (19, 6.4), (9, 8.2)], r=0.5)
        g.disc(6.8, 17.4, 3.1), g.disc(16.8, 15.4, 3.1)
    def gear(g):
        for i in range(8):
            t = math.radians(45 * i)
            g.line([(12, 12), (12 + 8.6 * math.cos(t), 12 + 8.6 * math.sin(t))], 3.6)
        g.disc(12, 12, 7.2), g.disc(12, 12, 3.1, 0)
    def help_(g):
        g.arc(12, 8.6, 4.4, -170, 50, 3), g.line([(14.8, 12), (12, 14.2), (12, 15)], 3), g.disc(12, 19.8, 1.9)
    def corners(inward):
        def f(g):
            for sx in (1, -1):
                for sy in (1, -1):
                    c, e = (4.2, 4.6) if inward else (8.2, -4.6)
                    x, y = 12 + sx * c, 12 + sy * c
                    g.line([(x + sx * e, y), (x, y), (x, y + sy * e)], 2.6)
        return f
    def person(g):
        g.disc(12, 7.6, 4.2), g.box(4, 13.4, 16, 12, 6), g.box(0, 20.6, 24, 4, 0, 0)
    def computer(g):
        g.box(3, 4, 18, 12.4, 2), g.box(5.4, 6.4, 13.2, 7.6, 0.6, 0), g.line([(12, 16), (12, 19)], 3), g.line([(8, 20), (16, 20)], 2.4)
    def crown(g):
        g.poly([(3.6, 7.4), (8, 11.6), (12, 5), (16, 11.6), (20.4, 7.4), (18.8, 16), (5.2, 16)], r=0.6), g.box(4.6, 17.8, 14.8, 2.6, 1)
    def flag(g):
        g.line([(6, 3.6), (6, 20.6)], 2.4), g.poly([(7, 4.4), (19.4, 4.4), (16, 8.6), (19.4, 12.8), (7, 12.8)], r=0.5)
    draw("sound", lambda g: (speaker(g), g.arc(12.6, 12, 3.8, -45, 45, 2), g.arc(12.6, 12, 7.8, -45, 45, 2)))
    draw("sound_off", lambda g: (speaker(g), g.line([(16, 9.4), (21, 14.6)], 2.4), g.line([(21, 9.4), (16, 14.6)], 2.4)))
    draw("music", note)
    draw("music_off", lambda g: (note(g), slash(g)))
    draw("settings", gear)
    draw("help", help_)
    draw("back", lambda g: (g.line([(20, 12), (5, 12)], 3), g.line([(11, 5.4), (4.4, 12), (11, 18.6)], 3)))
    draw("fullscreen", corners(False))
    draw("windowed", corners(True))
    draw("close", lambda g: (g.line([(5.6, 5.6), (18.4, 18.4)], 3.2), g.line([(18.4, 5.6), (5.6, 18.4)], 3.2)))
    draw("play", lambda g: g.poly([(7.4, 4.8), (19, 12), (7.4, 19.2)], r=1.2))
    draw("pause", lambda g: (g.box(5.6, 4, 4.6, 16, 1.4), g.box(13.8, 4, 4.6, 16, 1.4)))
    draw("plus", lambda g: (g.line([(12, 5), (12, 19)], 3.2), g.line([(5, 12), (19, 12)], 3.2)))
    draw("minus", lambda g: g.line([(5, 12), (19, 12)], 3.2))
    draw("check", lambda g: g.line([(4.6, 12.6), (9.6, 17.6), (19.4, 6.6)], 3.2))
    draw("person", person), draw("computer", computer), draw("crown", crown), draw("last_round", flag)


# --- light and confetti ---

def effects():
    out = FINAL / "effects"
    y, x = np.mgrid[0:256, 0:256] / 127.5 - 1
    r = np.hypot(x, y)
    layer("#FFFFFF", (1 - r).clip(0, 1) ** 2).save(out / "glow_soft.png", optimize=True)
    y, x = np.mgrid[0:256, 0:256] / 127.5 - 1
    r = np.hypot(x, y)
    spark = np.exp(-(np.abs(x * y) ** 0.5) * 16) * (1 - r).clip(0, 1) ** 1.3 + np.exp(-(r * 9) ** 2)
    layer("#FFF6DC", spark).save(out / "sparkle.png", optimize=True)
    # a turning wheel of soft rays, to go behind the trophy or a cleared column
    y, x = np.mgrid[0:1000, 0:1000] / 499.5 - 1
    r, t = np.hypot(x, y), np.arctan2(y, x)
    ray = (0.5 + 0.5 * np.cos(t * 14)) ** 2.2 * ((1 - r).clip(0, 1) ** 1.2) * (r * 3).clip(0, 1) * 0.9
    layer("#FFD88A", ray).save(out / "rays.png", optimize=True)
    # stage beams: hang them from the top edge and swing them around their upper end
    for name, color, spread in (("beam_warm", "#FFE2A6", 0.15), ("beam_violet", "#A98BFF", 0.19)):
        yy, xx = np.mgrid[0:1000, 0:500]
        d = np.abs(xx - 249.5) / (14 + yy * spread)
        b = np.exp(-(d * 1.35) ** 2.6) * (1 - yy / 1000) ** 1.25 * 0.5
        layer(color, b).save(out / f"{name}.png", optimize=True)
    # shadow and glow around a card: they stick out an eighth of the card width on each side
    for name, color, blur, k, dy in (("card_shadow", "#05020F", 16, 0.62, 12), ("card_glow", "#FFD25E", 20, 1.7, 0), ("card_glow_teal", "#3FF0D0", 20, 1.7, 0)):
        m = Image.new("L", (600, 840))
        ImageDraw.Draw(m).rounded_rectangle([60, 60 + dy, 539, 779 + dy], 42, fill=255)
        s = arr(m.filter(ImageFilter.GaussianBlur(blur))) * k
        im = layer(color, s.clip(0, 1) * (0.95 if dy == 0 else 1))
        im.save(out / f"{name}.png", optimize=True)
    # confetti: GPT's foil pieces from the Night Show concept, in the final, calmer colours
    for name, n, shift in (("ribbon_1", 1, 0), ("ribbon_2", 2, 0), ("ribbon_3", 3, 0), ("ribbon_4", 4, 0), ("strip_1", 7, 0),
                           ("strip_2", 8, 0), ("star_gold", 11, 0), ("star_violet", 9, 0), ("star_berry", 5, 5), ("star_teal", 9, -72)):
        im = Image.open(CONCEPT / "confetti_pieces" / f"{n:02d}.png").convert("RGBA")
        h, sat, v = im.convert("RGB").convert("HSV").split()
        h = h.point(lambda x: (x + shift) % 256)
        c = Image.merge("HSV", (h, sat.point(lambda x: x * 0.88), v.point(lambda x: x * 0.95))).convert("RGB")
        c.putalpha(im.getchannel("A"))
        c.thumbnail((96, 96), Image.LANCZOS)
        c.save(out / f"confetti_{name}.png", optimize=True)


if __name__ == "__main__":
    for name in sys.argv[2:] or ["scenes", "avatars", "icons", "effects"]:
        globals()[name]()
