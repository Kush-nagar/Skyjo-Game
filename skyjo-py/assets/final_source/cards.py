"""The card back and the 15 faces.  python cards.py [back|-2|...|12 ...]"""
from look import *

W, H = 8, 12
PX = 400
#           field      plate      line work
GROUPS = {"minus": ("#4A2BD0", "#8B74F2", "#6A4DE6"), "zero": ("#C3C6DC", "#FFFFFF", "#A9AECB"),
          "low": ("#00877A", "#35C4AE", "#12A392"), "mid": ("#F08C00", "#FFC23C", "#FFA51F"),
          "high": ("#BE1238", "#F0516B", "#DB2F50")}
SHAPES = {"minus": lambda s: star(5, 1.14 * s, 0.56 * s, 0.05 * s), "zero": lambda s: Point(0, 0).buffer(0.92 * s, 96),
          "low": lambda s: unary_union([Point(x * .43 * s, y * .43 * s).buffer(.56 * s, 48) for x, y in
                                        ((1, 0), (-1, 0), (0, 1), (0, -1))]),
          "mid": lambda s: soften(Polygon([(0, 1.18 * s), (.98 * s, 0), (0, -1.18 * s), (-.98 * s, 0)]), 0.05 * s),
          "high": lambda s: star(16, 1.04 * s, 0.84 * s, 0.02 * s)}


def group(v):
    return "minus" if v < 0 else "zero" if v == 0 else "low" if v < 5 else "mid" if v < 9 else "high"


def number(v, size):
    """The number, with a short thick minus and a line under 6 and 9."""
    t = text(str(abs(v)), size, BLACK, track=-0.012)
    if v < 0:
        t = t.union(rrect(size * 0.36, size * 0.2, size * 0.03, x=t.bounds[0] - size * 0.25))
    if v in (6, 9):
        t = t.union(rrect(size * 0.6, size * 0.1, size * 0.02, y=-size * 0.66))
    a, b, c, d = t.bounds
    return move(t, -(a + c) / 2, -(b + d) / 2)


def body(field):
    solid(rrect(W - 0.02, H - 0.02, 0.72), mat("#BFA878", 0.5), 0, 0.3, 0.05)
    hole = rrect(W - 0.86, H - 0.86, 0.4)
    solid(hole.buffer(0.1), flat(field), 0.1, 0.3, 0.01)
    solid(rrect(W - 0.08, H - 0.08, 0.69).difference(hole), mat(IVORY, 0.45, coat=0.2), 0.2, 0.42, 0.09)
    return hole


def flare(k, a, b, up=1):
    """A thin line that leaves the middle axis at height a and bends outwards until b."""
    return [(k * (i / 24) ** 2.3, up * (a + (b - a) * i / 24)) for i in range(25)]


def face(v):
    field, plate, deco = GROUPS[group(v)]
    hole = body(field)
    m = flat(deco)
    for up in (1, -1):
        for k in (0.55, 1.15, 1.8, 2.5):
            for side in (1, -1):
                solid(line(flare(side * k, 2.6, 5.6, up), 0.075).intersection(hole), m, 0.38, 0.06, 0.02)
        solid(Polygon([(0, up * 2.6), (0.2, up * 5.6), (-0.2, up * 5.6)]).intersection(hole), m, 0.38, 0.06, 0.02)
        for r in (1.0, 1.3, 1.6):
            solid(Point(up * 3.57, up * 5.57).buffer(r, 48).exterior.buffer(0.04).intersection(hole), m, 0.38, 0.06, 0.02)
    shape = SHAPES[group(v)](3.22)
    if v < 0:
        shape = move(shape, 0, -0.25)
    solid(shape.buffer(0.17), gold(), 0.36, 0.36, 0.1)
    solid(shape.buffer(-0.02), mat(plate, 0.5, coat=0.15), 0.4, 0.36, 0.03)
    ink = mat(INK, 0.5, coat=0)
    t = number(v, 4.5)
    w = t.bounds[2] - t.bounds[0]
    if w > 5.5:
        t = affinity.scale(t, 5.5 / w, max(5.5 / w, 0.94), origin=(0, 0))
    solid(t.buffer(0.24, join_style=1), ink, 0.72, 0.3, 0.06, x=0.04, y=-0.05)
    solid(t, mat(IVORY, 0.3), 0.95, 0.45, 0.13)
    c = number(v, 1.12)
    c = move(c, -3.2 - c.bounds[0], 5.13 - c.bounds[3])
    for turn in (0, 180):
        p = move(c, turn=turn)
        solid(p.buffer(0.13), ink, 0.4, 0.08, 0.02)
        solid(p, mat(IVORY, 0.4, coat=0), 0.48, 0.1, 0.03)


def fan(n, spread, r0, r1, turn):
    """An art-deco fan: pointed blades side by side. Returns the outlines."""
    out = []
    step = 2 * spread / n
    for i in range(n):
        a = turn - spread + step * (i + 0.5)
        long = r1 * (1 - 0.1 * abs(i - (n - 1) / 2))
        p = lambda ang, r: (r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang)))
        out.append(Polygon([p(a - step * .42, r0), p(a - step * .42, long), p(a, long + 0.32), p(a + step * .42, long), p(a + step * .42, r0)]))
    return out


def back():
    hole = body("#1B1147")
    g = gold(0.28)
    inner = rrect(W - 1.5, H - 1.5, 0.12)
    for cx in (1, -1):    # stepped corners
        for cy in (1, -1):
            inner = inner.difference(Polygon([(cx * 2.7, cy * 6), (cx * 2.7, cy * 4.95), (cx * 4, cy * 4.95), (cx * 4, cy * 6)]))
            solid(rrect(0.34, 0.34, 0.03, cx * 3.08, cy * 5.08), g, 0.38, 0.12, 0.04)
    solid(inner.buffer(0.07).difference(inner.buffer(-0.07)), g, 0.38, 0.12, 0.04)
    violet = mat("#5B36D6", 0.5, coat=0.2)
    for turn, n, spread, r1 in ((90, 7, 50, 4.75), (270, 7, 50, 4.75), (0, 5, 38, 2.85), (180, 5, 38, 2.85)):
        for p in fan(n, spread, 1.9, r1, turn):
            p = p.intersection(inner.buffer(-0.12))
            solid(p, g, 0.38, 0.12, 0.03)
            solid(p.buffer(-0.075, join_style=2), violet, 0.42, 0.11, 0.02)
    solid(Point(0, 0).buffer(2.12, 96), g, 0.4, 0.45, 0.14)
    solid(Point(0, 0).buffer(1.86, 96), flat("#1B1147"), 0.5, 0.37, 0.02)
    solid(Point(0, 0).buffer(1.66, 96).exterior.buffer(0.03), g, 0.84, 0.06, 0.02)
    facets(spikes(5, 1.55, 0.64), gold(0.35, 0.4), 0.88, 0.5)


if __name__ == "__main__":
    for name in sys.argv[1:] or ["back", *map(str, range(-2, 13))]:
        stage_light()
        back() if name == "back" else face(int(name))
        shoot(FINAL / "cards" / (f"{name}.png" if name == "back" else f"card_{name}.png"), W, H, PX)
