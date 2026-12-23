"""Buttons, panels, markers and the logo.  python ui.py [name ...]
One unit is 10 px on the 1600x900 canvas; pictures are made at twice that size."""
from look import *

UI = FINAL / "ui"
LACQUER, LACQUER2 = "#1A1240", "#2A1C62"


def save(name, w, h, scale=20):
    shoot(UI / f"{name}.png", w, h, round(w * scale))


def rim(shape, w=0.18, z=0.3, h=0.2, m=None):
    solid(shape.buffer(w / 2).difference(shape.buffer(-w / 2)), m or gold(), z, h, min(w, h) * 0.42)


def key_corners(w, h, off, s, z):
    """Stepped art-deco corner: two small open squares, as in GPT's panel."""
    for cx in (1, -1):
        for cy in (1, -1):
            for a, b in ((0.5, 1.5), (1.5, 0.5), (0.5, 0.5)):
                rim(rrect(s, s, 0.02, cx * (w / 2 - off - a * s), cy * (h / 2 - off - b * s)), 0.09, z, 0.14)


def panel(name, w, h, r, color=LACQUER, line=True, corner=0.0, edge=0.2, ring=None):
    outer = rrect(w - edge - 0.06, h - edge - 0.06, r)
    solid(outer, flat(color), 0, 0.3, 0.05)
    rim(outer, edge, 0.15, 0.3, ring)
    if line:
        off = 0.75
        inner = rrect(w - 2 * off, h - 2 * off, 0.05)
        rim(inner, 0.1, 0.25, 0.12)
        if corner:
            key_corners(w, h, off, corner, 0.25)
    save(name, w, h)


def button(color, state, size=(24, 7.2), r=1.5, name="button"):
    """The face moves, the base stays; the whole picture keeps its size in all states."""
    w, h = size
    face = {"gold": "#F2B632", "violet": "#6A3FE0", "berry": "#E22F62"}[color]
    dark = {"gold": "#8A5410", "violet": "#321C86", "berry": "#6E0F2F"}[color]
    if state == "hover":    # berry stays darker, or its label would be hard to read
        face = mix(face, "#FFFFFF", 0.1 if color == "berry" else 0.2)
    if state == "pressed":
        face = mix(face, "#000000", 0.2)
    if state == "disabled":
        face, dark = "#5B5673", "#2D2942"
    metal = gold() if state != "disabled" else mat("#8F8AA6", 0.4, metal=0.6)
    up = -0.25 if state == "pressed" else 0.25
    top = lambda d: rrect(w - 0.4 - d, h - 1.0 - d, r - d / 2, y=up)
    solid(rrect(w - 0.2, h - 0.8, r + 0.1, y=-0.3), flat(dark), 0, 0.3, 0.1)
    solid(top(0), metal, 0.2, 0.4, 0.12)
    solid(top(0.36), flat(face), 0.35, 0.42, 0.14)
    full = f"{name}_{color}_{state}" if name == "button" else f"{name}_{state}"
    save(full, w, h)
    # soft light from above, only up and down, so the piece can be stretched
    im = np.asarray(Image.open(UI / f"{full}.png"), float)
    y = np.linspace(1, 0, len(im))[:, None, None]
    im[..., :3] *= 0.86 + 0.26 * y
    Image.fromarray(im.clip(0, 255).astype("uint8")).save(UI / f"{full}.png")


def logo_letters():
    """S K Y J O after GPT's lettering, redrawn with even spacing. Units: letter height 4.5."""
    k = lambda pts, dx=0: Polygon([((x + dx) / 100, (596 - y) / 100) for x, y in pts])
    arc = lambda cx, cy, r, a, b, n=40: [(cx + r * math.cos(math.radians(a + (b - a) * i / n)),
                                         cy - r * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]
    half = [(440, 143), (440, 262), (284, 262)] + arc(284, 281, 19, 90, 246, 14) + arc(338, 467, 129, 66, -90)
    S = k(half + [(548 - x, 739 - y) for x, y in half])
    K = k([(487, 143), (620, 143), (620, 300), (736, 143), (884, 143), (728, 347), (912, 596), (752, 596),
           (620, 420), (620, 596), (487, 596)])
    Y = k([(868, 143), (1022, 143), (1100, 268), (1178, 143), (1332, 143), (1167, 398), (1167, 596), (1033, 596), (1033, 398)], 36)
    J = k([(1415, 143), (1550, 143)] + arc(1398, 444, 152, 0, -90) + [(1262, 596), (1262, 470), (1376, 470)] +
          arc(1376, 431, 39, -90, 0, 14), 2)
    O = Point(18.24, 2.265).buffer(2.40, 128).difference(Point(18.24, 2.265).buffer(1.36, 128))
    return [soften(p, 0.035) for p in (S, K, Y, J)] + [O]


def logo():
    letters = [move(p, -10.68, -2.26) for p in logo_letters()]
    whole = unary_union(letters)
    edge = unary_union([whole, Point(7.56, 0.005).buffer(2.3)])
    for i in range(41):    # extrusion to the lower right, with the dark outline around everything
        solid(edge.buffer(0.2), flat(INK), -2 + i * 0.02, 0.1, 0.01, x=0.01 * (40 - i), y=-0.01 * (40 - i))
    for i in range(36):
        solid(whole.buffer(0.03), flat(mix("#3A1C9E", "#7A4CF0", i / 35)), -1.05 + i * 0.02, 0.1, 0.01,
              x=0.01 * (35 - i), y=-0.01 * (35 - i))
    solid(Point(7.56, 0.005).buffer(1.38, 96), flat("#2A1670"), -0.3, 0.1, 0.01)
    for p in letters:
        solid(p, gold(0.2), 0, 0.6, 0.26)
        solid(p.buffer(-0.17), mat(IVORY, 0.35), 0.3, 0.42, 0.06)
    facets(spikes(5, 1.27, 0.53), gold(0.35, 0.45), 0.2, 0.42, x=7.56, y=0.0)
    shoot(FINAL / "logo.png", 21.8, 6.2, 1500, samples=128)


def pieces():
    out = {}
    for c in ("gold", "violet", "berry"):
        for s in ("normal", "hover", "pressed", "disabled"):
            out[f"button_{c}_{s}"] = lambda c=c, s=s: button(c, s)
    for s in ("normal", "hover", "pressed", "disabled"):
        out[f"round_{s}"] = lambda s=s: button("violet", s, (6.4, 6.8), 2.9, "round")
    G = "#FFE08A"
    out |= {
        "button_focus": lambda: (rim(rrect(25.2, 8.4, 2.2), 0.24, m=mat("#FFFFFF", 0.4)), save("button_focus", 26, 9.2)),
        "dialog": lambda: panel("dialog", 24, 24, 1.3, corner=0.8),
        "board": lambda: panel("board", 16, 16, 1.0, line=False, edge=0.14, ring=mat("#8B78D8", 0.4)),
        "board_active": lambda: panel("board_active", 16, 16, 1.0, "#33207A", line=False, edge=0.36),
        "player_panel": lambda: panel("player_panel", 20, 5.6, 1.1, line=False, edge=0.16),
        "player_panel_active": lambda: panel("player_panel_active", 20, 5.6, 1.1, "#F2B632", line=False, edge=0.24, ring=mat("#FFF1C4", 0.3)),
        "message_bar": lambda: panel("message_bar", 24, 6.4, 1.2, LACQUER, line=False, edge=0.2),
        "score_chip": lambda: panel("score_chip", 8, 4, 0.9, "#0E0A22", line=False, edge=0.12),
        "score_row": lambda: panel("score_row", 16, 5, 0.8, LACQUER2, line=False, edge=0.06, ring=flat("#4A37A0")),
        "score_row_active": lambda: panel("score_row_active", 16, 5, 0.8, "#F2B632", line=False, edge=0.16, ring=mat("#FFF1C4", 0.3)),
        "field": lambda: panel("field", 16, 5.6, 0.9, "#0E0A22", line=False, edge=0.12, ring=mat("#8B78D8", 0.4)),
        "score_panel": score_panel, "pile_slot": pile_slot, "turn_arrow": turn_arrow, "logo": logo,
        "slider_track": lambda: panel("slider_track", 8, 1.6, 0.7, "#0E0A22", line=False, edge=0.12, ring=mat("#8B78D8", 0.4)),
        "slider_fill": lambda: (solid(rrect(7.96, 1.56, 0.76), mat("#F2B632", 0.4), 0, 0.4, 0.2), save("slider_fill", 8, 1.6)),
        "slider_knob": lambda: (solid(Point(0, 0).buffer(1.55, 64), gold(), 0, 0.6, 0.3),
                                solid(Point(0, 0).buffer(1.05, 64), mat(IVORY, 0.35), 0.35, 0.4, 0.12), save("slider_knob", 3.2, 3.2)),
        "toggle_on": lambda: toggle(True), "toggle_off": lambda: toggle(False),
    }
    return out


def toggle(on):
    r = rrect(7.0, 3.4, 1.7)
    solid(r, flat("#1FA592" if on else "#0E0A22"), 0, 0.3, 0.05)
    rim(r, 0.16, m=gold() if on else mat("#8B78D8", 0.4))
    x = 1.8 if on else -1.8
    solid(Point(x, 0).buffer(1.25, 64), mat(IVORY if on else "#A79FC9", 0.35), 0.3, 0.5, 0.2)
    if on:    # a tick, so on and off differ by more than colour
        solid(line([(x - .5, 0), (x - .12, -.42), (x + .55, .42)], 0.26), flat(INK), 0.8, 0.1, 0.02)
    save(f"toggle_{'on' if on else 'off'}", 7.4, 3.8)


def score_panel():
    w, h = 24, 24
    solid(rrect(w - 1.5, 5.1, 0.05, y=h / 2 - 3.3), flat("#3A2590"), 0.05, 0.27, 0.02)
    rim(rrect(w - 1.5, 0.02, 0.01, y=h / 2 - 5.9), 0.12, 0.25, 0.14)
    panel("score_panel", w, h, 1.3, corner=0.8)


def pile_slot():
    r = rrect(7.7, 11.7, 0.75)
    solid(r, flat("#120C30"), 0, 0.1, 0.02)
    rim(r, 0.14, 0.05, 0.12)
    solid(star(5, 1.5, 0.62, 0.03), flat("#3A2590"), 0.1, 0.08, 0.02)
    save("pile_slot", 8, 12)


def turn_arrow():
    """Points down at the active player: a cut gold drop."""
    p = [(-1.7, 1.5), (1.7, 1.5), (0, -1.7)]
    solid(soften(Polygon(p).buffer(0.3), 0.1), flat(INK), 0, 0.2, 0.05)
    facets(p, gold(0.35, 0.35), 0.2, 0.6)
    save("turn_arrow", 4.8, 4.4)


if __name__ == "__main__":
    todo = pieces()
    for name in sys.argv[1:] or todo:
        stage_light()
        todo[name]()
