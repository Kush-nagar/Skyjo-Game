"""Draws the 15 faces and the back in both styles.  python cards.py [toybox|nightshow] [value|back ...]"""
import sys

from kit import *

OUT = HERE.parent
NAVY, CREAM = "#17305C", "#FFF6E5"
INDIGO, GOLD = "#1E1550", "#FFC34D"
W, H = 8, 12


def group(v):
    return "minus" if v < 0 else "zero" if v == 0 else "low" if v < 5 else "mid" if v < 9 else "high"


# every group has its own shape as well as its own colour, so colour is never the only sign
SHAPES = {"minus": lambda s: star(5, 1.12 * s, 0.66 * s, 0.13 * s), "zero": lambda s: Point(0, 0).buffer(0.96 * s, 64),
          "low": lambda s: clover(0.98 * s), "mid": lambda s: move(rrect(1.64 * s, 1.64 * s, 0.3 * s), turn=45),
          "high": lambda s: star(10, 1.1 * s, 0.84 * s, 0.06 * s)}
#            field      plate      pattern
TOY = {"minus": ("#7440DD", "#A97BFF", "#6433C9"), "zero": ("#E6EEF8", "#A9BBD6", "#D3DEEC"),
       "low": ("#12A594", "#4FD9C4", "#0E9585"), "mid": ("#FFB400", "#FFDD55", "#F2A300"),
       "high": ("#F0383F", "#FF7F7A", "#DB2A33")}
NIGHT = {"minus": ("#1B4FE0", "#4F9BFF"), "zero": ("#C9D2F2", "#FFFFFF"), "low": ("#00C4A2", "#4BFFDC"),
         "mid": ("#F29A00", "#FFD23F"), "high": ("#B80F52", "#FF6FAE")}

DEEP = {"mid": "#A03000", "low": "#003C5C", "zero": "#5B4BB0"}    # what the darker rays lean to


def scatter(shape, inside, step, skip=None):
    for r in range(-7, 8):
        for c in range(-5, 6):
            x, y = (c + (r % 2) / 2) * step, r * step * 0.87
            p = move(shape, x, y, turn=15 if (r + c) % 2 else -12).intersection(inside)
            if not p.is_empty and p.area > 0.02:
                yield p


def number(v, size):
    """The number, with a short thick minus and a line under 6 and 9."""
    t = text(str(abs(v)), size, track=-0.03)
    if v < 0:
        a = t.bounds[0]
        t = t.union(rrect(size * 0.36, size * 0.25, size * 0.07, x=a - size * 0.24))
    if v in (6, 9):
        t = t.union(rrect(size * 0.62, size * 0.11, size * 0.05, y=-size * 0.64))
    a, b, c, d = t.bounds
    return move(t, -(a + c) / 2, -(b + d) / 2)


def corners(v, size, x, y, back, front, z):
    t = number(v, size * (0.86 if v < 0 or v > 9 else 1))
    t = move(t, x - t.bounds[0], y - t.bounds[3])
    for turn in (0, 180):
        p = move(move(t, 0, 0, turn), 0, 0.15)
        solid(p.buffer(0.17), back, z, 0.12, 0.05)
        solid(p, front, z + 0.1, 0.2, 0.07)


def toybox(v):
    cream = mat(CREAM)
    face = rrect(W - 0.1, H - 0.4, 1.05, y=0.15)
    solid(rrect(W - 0.1, H - 0.4, 1.05, y=-0.15), mat("#D9BE92" if v != "back" else "#D9BE92"), 0, 0.5, 0.2)
    solid(face, cream, 0.2, 0.6, 0.2)
    hole = rrect(W - 1.2, H - 1.5, 0.68, y=0.15)
    if v == "back":
        return toy_back(hole, cream, face)
    g = group(v)
    field, plate, pattern = TOY[g]
    solid(hole.buffer(0.1), mat(field, 0.6, coat=0), 0.4, 0.42, 0.02)
    m = mat(pattern, 0.5, coat=0)
    for p in scatter(SHAPES[g](0.42), hole.buffer(-0.05), 1.45):
        solid(p, m, 0.8, 0.06, 0.03)
    solid(face.buffer(-0.05).difference(hole), cream, 0.5, 0.75, 0.22)
    z = solid(move(SHAPES[g](3.3), 0, 0.02), mat(mix(field, NAVY, 0.35)), 0.8, 0.3, 0.12)
    z = solid(move(SHAPES[g](3.15), 0, 0.15), mat(plate), 0.95, 0.7, 0.32)
    big(v, 4.2, z, mat("#FFFFFF", 0.2), mat(NAVY, 0.35, coat=0), 0.15)
    corners(v, 1.2, -2.95, 4.75, mat(NAVY, 0.35, coat=0), mat("#FFFFFF"), 0.8)


def big(v, size, z, front, back, y, gold=None):
    t = number(v, size)
    w = t.bounds[2] - t.bounds[0]
    if w > 4.9:
        t = affinity.scale(t, 4.9 / w, (4.9 / w) ** 0.4, origin=(0, 0))
    t = move(t, 0, y)
    if gold:
        solid(t.buffer(0.5, 16), back, z - 0.05, 0.25, 0.1, y=-0.12)
        solid(t.buffer(0.27, 16), gold, z + 0.1, 0.5, 0.2)
        solid(t, front, z + 0.4, 0.4, 0.12)
    else:
        solid(t.buffer(0.34, 16), back, z - 0.05, 0.4, 0.15, y=-0.1)
        solid(t.buffer(0.03), front, z + 0.2, 0.7, 0.26)


def toy_back(hole, cream, face):
    solid(hole.buffer(0.1), mat("#2FA8F5", 0.6, coat=0), 0.4, 0.42, 0.02)
    a, b = mat("#1F93E3", 0.5, coat=0), mat("#6CC6FF", 0.6, coat=0)
    for p in scatter(star(5, 0.4, 0.22, 0.05), hole.buffer(-0.05), 1.5):
        solid(p, a, 0.8, 0.06, 0.03)
    solid(face.buffer(-0.05).difference(hole), cream, 0.5, 0.75, 0.22)
    solid(Point(0, 0.15).buffer(2.95, 64), mat("#0F6FC0"), 0.8, 0.3, 0.1, y=-0.15)
    solid(Point(0, 0.15).buffer(2.85, 64), cream, 0.9, 0.5, 0.2)
    solid(Point(0, 0.15).buffer(2.45, 64), b, 1.2, 0.3, 0.02)
    yellow = mat("#FFC72C")
    solid(move(star(12, 1.95, 1.4, 0.12), 0.45, 0.75), mat("#FF9F1C"), 1.5, 0.4, 0.18)
    ball(yellow, 0.45, 0.75, 1.9, 1.3, rz=0.7)
    white = mat("#FFFFFF", 0.35)
    blob(white, [(x, y, 2.5, r, r, r * 0.8) for x, y, r in (
        (-1.4, -0.9, 0.62), (-0.65, -0.45, 0.95), (0.4, -0.6, 0.85), (1.3, -0.92, 0.6), (0, -1.0, 0.6), (-0.8, -1.0, 0.58), (0.75, -1.0, 0.56))])
    coral = mat("#FF5A5F")
    for s, turn in ((1, 0), (-1, 180)):
        for x in (-2.25, 2.25):
            solid(move(star(5, 0.72, 0.42, 0.1), x * s, 0.15 + s * 4.15, turn), mat("#0F6FC0"), 0.8, 0.15, 0.05, y=-0.1)
            solid(move(star(5, 0.68, 0.4, 0.1), x * s, 0.15 + s * 4.15, turn), yellow if x * s < 0 else coral, 0.9, 0.4, 0.17)


def rays(inside, n, y=0.0):
    for i in range(n):
        a, b = (math.radians(360 * (i + k) / n) for k in (0, 0.5))
        yield Polygon([(0, y), (12 * math.cos(a), y + 12 * math.sin(a)), (12 * math.cos(b), y + 12 * math.sin(b))]).intersection(inside)


def nightshow(v):
    gold = mat(GOLD, 0.2, 1.0, 0.3)
    face = rrect(W - 0.1, H - 0.4, 1.05, y=0.15)
    solid(rrect(W - 0.1, H - 0.4, 1.05, y=-0.15), mat("#9A5A12", 0.3, 1.0), 0, 0.5, 0.2)
    solid(face, gold, 0.2, 0.6, 0.2)
    solid(face.buffer(-0.2), mat("#2B1A86", 0.4, coat=0), 0.5, 0.42, 0.12)
    hole = rrect(W - 1.75, H - 2.05, 0.6, y=0.15)
    solid(hole.buffer(0.17), gold, 0.7, 0.45, 0.15)
    bulb = mat("#FFE2A0", 0.3, glow=1.6)
    for x, y in along(face.buffer(-0.52), 0.74):
        ball(bulb, x, y, 0.95, 0.13)
    if v == "back":
        return night_back(hole, gold)
    g = group(v)
    field, neon = NIGHT[g]
    dark, light = mat(mix(field, DEEP.get(g, INDIGO), 0.4), 0.6, coat=0), mat(field, 0.6, coat=0)
    solid(hole, dark, 0.8, 0.4, 0.02)
    for p in rays(hole.buffer(-0.02), 16, 0.15):
        solid(p, light, 1.18, 0.05, 0.01)
    plate = SHAPES[g]
    solid(move(plate(2.98), 0, 0.0), mat(mix(field, "#0C0730", 0.75)), 1.2, 0.2, 0.08)
    solid(move(plate(2.93), 0, 0.15), gold, 1.3, 0.45, 0.2)
    solid(move(plate(2.72), 0, 0.15), mat(field, glow=0.12), 1.6, 0.25, 0.08)
    tube = move(plate(2.55), 0, 0.15)
    z = solid(tube.difference(tube.buffer(-0.13)), mat(neon, glow=1.5), 1.8, 0.13, 0.06)
    big(v, 4.0, z, mat("#FFF3DC", 0.25, glow=0.12), mat("#150D3D", 0.35, coat=0), 0.15, gold)
    corners(v, 1.15, -2.7, 4.5, mat("#150D3D", 0.35, coat=0), mat("#FFF3DC", glow=0.12), 1.2)


def night_back(hole, gold):
    solid(hole, mat("#3A1F9C", 0.6, coat=0), 0.8, 0.4, 0.02)
    m = mat("#5F35D6", 0.6, coat=0)
    for p in rays(hole.buffer(-0.02), 24, 0.15):
        solid(p, m, 1.18, 0.05, 0.01)
    solid(Point(0, 0).buffer(2.85, 64), mat("#120A38", 0.4, coat=0), 1.2, 0.2, 0.08)
    solid(Point(0, 0.15).buffer(2.8, 64), gold, 1.3, 0.45, 0.2)
    solid(Point(0, 0.15).buffer(2.45, 64), mat("#1E1550", 0.4, coat=0), 1.6, 0.25, 0.05)
    pink = mat("#FF4F9A", glow=1.4)
    ring = Point(0, 0.15).buffer(2.25, 64)
    solid(ring.difference(ring.buffer(-0.1)), pink, 1.8, 0.12, 0.05)
    moon = Point(-0.15, 0.15).buffer(1.6, 64).difference(Point(0.65, 0.55).buffer(1.3, 64))
    solid(soften(moon, 0.1), gold, 1.85, 0.7, 0.33)
    solid(move(star(5, 0.85, 0.48, 0.1), 0.72, 0.6, 12), mat("#FFF3DC", glow=0.25), 1.85, 0.6, 0.25)
    for x, y, r in ((-1.2, 1.45, 0.16), (1.3, -0.85, 0.2), (1.65, 1.35, 0.13)):
        solid(move(star(4, r * 1.7, r * 0.6, 0.02), x, y + 0.15), mat("#FFF3DC", glow=1.0), 1.85, 0.12, 0.05)
    for s in (1, -1):
        for x in (-2.1, 2.1):
            solid(move(star(5, 0.66, 0.38, 0.09), x, 0.15 + s * 4.0, 0 if s > 0 else 180), gold, 1.2, 0.45, 0.2)


if __name__ == "__main__":
    args = sys.argv[1:]
    styles = [a for a in args if a in ("toybox", "nightshow")] or ["toybox", "nightshow"]
    values = [a for a in args if a not in styles] or ["back", *map(str, range(-2, 13))]
    for style in styles:
        for v in values:
            studio(style)
            globals()[style](v if v == "back" else int(v))
            shoot(OUT / style / "cards" / f"{'card_' if v != 'back' else ''}{v}.png", W, H, 600, 0.5 if style == "nightshow" else 0)
