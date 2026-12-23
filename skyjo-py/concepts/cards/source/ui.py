"""Draws the interface pieces in both styles.  python ui.py [toybox|nightshow] [name ...]"""
import sys

from shapely.geometry import LineString

from kit import *

OUT = HERE.parent
TOY = dict(trim="#FFF6E5", lip="#D9BE92", tray="#1C7FCB", dark="#17305C", panel="#FFF6E5", row="#E3F1FD", on="#FFC72C",
           halo="#FFE14A", buttons={"yellow": "#FFC72C", "blue": "#2FA8F5", "coral": "#FF5A5F"})
NIGHT = dict(trim="#FFC34D", lip="#8A4E10", tray="#2B1A86", dark="#150D3D", panel="#2B1A86", row="#4427A8", on="#FF4F9A",
             halo="#FF5FA8", buttons={"gold": "#FFB52E", "violet": "#6C3BE4", "pink": "#FF3D8F"})
STYLES = {"toybox": TOY, "nightshow": NIGHT}


class Kit:
    def __init__(self, style):
        self.style, self.c, self.night = style, STYLES[style], style == "nightshow"
        studio(style)
        c = self.c
        self.trim = mat(c["trim"], 0.2, 1.0, 0.3) if self.night else mat(c["trim"])
        self.lip = mat(c["lip"], 0.3, 1.0) if self.night else mat(c["lip"])
        self.dark = mat(c["dark"], 0.4, coat=0)
        self.bulb = mat("#FFE2A0", 0.3, glow=1.6)

    def flat(self, color, **k):
        return mat(color, 0.6, coat=0, **k)

    def frame(self, w, h, r, fill, edge=0.3, lip=0.16, z=0.0, y=0.0, bulbs=0.0):
        """A tray: thick lip below, raised edge, sunk middle. Returns the height of the middle."""
        full = rrect(w, h - lip, r, y=y + lip / 2)
        solid(rrect(w, h - lip, r, y=y - lip / 2), self.lip, z, 0.5, 0.18)
        solid(full, self.trim, z + 0.1, 0.5, 0.18)
        hole = full.buffer(-edge)
        solid(hole.buffer(0.05), fill, z + 0.3, 0.33, 0.02)
        if bulbs:
            band = mat("#2B1A86", 0.4, coat=0)
            solid(full.buffer(-0.12).difference(hole.buffer(0.1)), band, z + 0.45, 0.22, 0.04)
            solid(hole.buffer(0.12).difference(hole), self.trim, z + 0.4, 0.42, 0.05)
            for a, b in along(full.buffer(-edge / 2), bulbs):
                ball(self.bulb, a, b, z + 0.72, edge * 0.17)
        else:
            solid(full.buffer(-0.02).difference(hole), self.trim, z + 0.3, 0.6, 0.14)
        return z + 0.63


def shade(color, f):
    """A darker, richer version of a colour, for the side of a button."""
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return "#" + "".join(f"{round(255 * v ** 1.35 * f):02X}" for v in (r, g, b))


def button(k, name):
    color, state = name.split("_")[1:]
    base = k.c["buttons"][color]
    top, glint = 0.2, True
    if state == "hover":
        base, top = mix(base, "#FFFFFF", 0.22 if not k.night else 0.12), 0.27
    elif state == "pressed":
        base, top, glint = mix(base, k.c["dark"], 0.18), 0.02, False
    elif state == "disabled":
        base, glint = "#8E86AD" if k.night else "#B4BFCC", False
    w, h, r = 5.7, 1.62, 0.72
    off = state == "disabled"
    rim = (mat("#6F6890", 0.5) if off else k.trim) if k.night else mat("#FFFFFF" if state == "hover" else k.c["trim"] if not off else "#DDE3EA")
    solid(rrect(w + 0.2, h + 0.36, r + 0.2, y=-0.08), rim, 0, 0.3, 0.12)
    solid(rrect(w - 0.1, h, r, y=-0.12), k.flat(shade(base, 0.72), glow=0.18), 0.2, 0.2, 0.05)
    cap = rrect(w - 0.1, h - 0.1, r, y=top - 0.05)
    solid(cap, mat(base, 0.22), 0.3, 0.45, 0.22)
    if glint:
        upper = cap.buffer(-0.16).intersection(box(-9, top, 9, 9)).buffer(-0.05).buffer(0.05)
        solid(upper, mat(mix(base, "#FFFFFF", 0.28), 0.25), 0.65, 0.12, 0.05)
    if glint:
        m = mat("#FFFFFF", 0.2, glow=0.4)
        solid(rrect(0.62, 0.13, 0.06, -w / 2 + 0.95, top + h / 2 - 0.31), m, 0.75, 0.08, 0.04)
        solid(Point(-w / 2 + 0.5, top + h / 2 - 0.42).buffer(0.075), m, 0.75, 0.08, 0.04)
    return 6.3, 2.3, 504


def board(k, name):
    k.frame(9.5, 10.3, 0.75, k.flat(k.c["tray"]), 0.32 if not k.night else 0.4, bulbs=0)
    pocket = k.flat(mix(k.c["tray"], k.c["dark"], 0.45))
    for c in range(4):
        for r in range(3):
            solid(rrect(2.0, 3.0, 0.3, (c - 1.5) * 2.16, (1 - r) * 3.16 + 0.08), pocket, 0.6, 0.05, 0.01)
    return 9.6, 10.4, 960


def glowframe(k, w, h, r, step):
    """The sign for whose turn it is: a lit frame that goes around a piece."""
    out, hole = rrect(w, h, r), rrect(w - 0.9, h - 0.9, r - 0.4)
    if k.night:
        solid(out.difference(hole), k.trim, 0, 0.4, 0.15)
        solid(out.buffer(-0.12).difference(hole.buffer(0.12)), mat("#C4135C", 0.4), 0.3, 0.15, 0.03)
        for a, b in along(out.buffer(-0.225), step):
            ball(mat("#FFF0B8", glow=1.8), a, b, 0.48, 0.13)
    else:
        solid(out.difference(hole), mat("#FFFFFF"), 0, 0.3, 0.12)
        solid(out.buffer(-0.08).difference(hole.buffer(0.08)), mat("#FFB800", 0.2, glow=0.15), 0.1, 0.45, 0.17)
        pip = mat("#FFFFFF", glow=0.3)
        for a, b in along(out.buffer(-0.225), step * 2):
            solid(Point(a, b).buffer(0.09), pip, 0.5, 0.1, 0.04)


def board_active(k, name):
    glowframe(k, 10.2, 11.0, 1.05, 0.52)
    return 12, 12.8, 1200


def panel_active(k, name):
    glowframe(k, 9.95, 3.2, 1.55, 0.5)
    return 11.6, 4.8, 928


def player_panel(k, name):
    """Avatar goes on the left, the name in the middle, the points in the pocket on the right."""
    z = k.frame(9.3, 2.5, 1.2, k.flat(k.c["tray"]), 0.22)
    solid(rrect(2.0, 1.4, 0.62, 3.15, 0.08), k.trim, z - 0.05, 0.25, 0.1)
    solid(rrect(1.76, 1.16, 0.5, 3.15, 0.08), k.dark, z + 0.1, 0.12, 0.02)
    return 9.4, 2.6, 752


def score_panel(k, name):
    k.frame(9.4, 10.6, 0.95, k.flat(k.c["panel"]), 0.6 if k.night else 0.4, bulbs=0.72 if k.night else 0, y=-0.65)
    if not k.night:
        inner = rrect(8.5, 9.5, 0.6, y=-0.57)
        solid(inner.difference(inner.buffer(-0.1)), k.flat("#F1DFBF"), 0.6, 0.08, 0.03)
    red = k.c["buttons"]["pink" if k.night else "coral"]
    for s in (-1, 1):                                         # ribbon tails
        tail = Polygon([(2.9 * s, 5.5), (4.95 * s, 5.5), (4.5 * s, 4.8), (4.95 * s, 4.1), (2.9 * s, 4.1)])
        solid(soften(tail, 0.06), mat(mix(red, k.c["dark"], 0.35)), 1.0, 0.3, 0.1)
    solid(rrect(7.6, 1.6, 0.45, y=4.88), k.trim, 1.3, 0.35, 0.15)
    solid(rrect(7.6, 1.6, 0.45, y=5.0), k.trim, 1.4, 0.35, 0.15)
    solid(rrect(7.25, 1.26, 0.32, y=5.0), mat(red, 0.25), 1.6, 0.35, 0.14)
    return 10.2, 12, 1020


def score_row(k, name):
    active = name.endswith("active")
    fill = k.c["on"] if active else k.c["row"]
    solid(rrect(8.0, 1.3, 0.55, y=-0.06), mat(mix(fill, k.c["dark"], 0.35)), 0, 0.25, 0.08)
    solid(rrect(8.0, 1.24, 0.55, y=0.04), mat(fill, 0.3) if active else k.flat(fill), 0.1, 0.3, 0.12)
    return 8.1, 1.5, 810


def message_bar(k, name):
    k.frame(9.6, 1.9, 0.9, k.flat(k.c["dark"] if k.night else "#FFFFFF"), 0.2)
    return 9.7, 2.0, 970


def pile_slot(k, name):
    c = mix(k.c["tray"], k.c["dark"], 0.3)
    solid(rrect(7.9, 11.6, 1.05), mat(mix(c, "#FFFFFF", 0.3)), 0, 0.3, 0.1)
    solid(rrect(7.3, 11.0, 0.8), k.flat(c), 0.2, 0.15, 0.02)
    solid(move(star(5, 1.7, 0.98, 0.25), 0, 0), k.flat(mix(c, "#FFFFFF", 0.16)), 0.33, 0.1, 0.04)
    return 8, 12, 400


def turn_arrow(k, name):
    a = soften(Polygon([(-1.5, 1.1), (1.5, 1.1), (0, -1.3)]), 0.3)
    solid(a, mat("#FFFFFF") if not k.night else k.trim, 0, 0.4, 0.17)
    solid(a.buffer(-0.24), mat(k.c["buttons"]["pink" if k.night else "coral"], 0.2, glow=0.2), 0.2, 0.6, 0.26)
    return 3.6, 3.2, 288


# --- avatars: four original animal toys ---

def on(head, x, y):
    cx, cy, cz, rx, ry, rz = head
    return cz + rz * math.sqrt(max(0, 1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2))


def eyes(head, dx, y, r=0.3, tall=1.25):
    black, white = mat("#1A1426", 0.1), mat("#FFFFFF", glow=0.8)
    for s in (-1, 1):
        z = on(head, dx * s, y)
        ball(black, dx * s, y, z - 0.05, r, r * tall, 0.2)
        ball(white, dx * s - r * 0.3, y + r * 0.45, z + 0.12, r * 0.34, r * 0.34, 0.06)
        ball(white, dx * s + r * 0.32, y - r * 0.5, z + 0.1, r * 0.16, r * 0.16, 0.05)


def smile(head, w, y, m, x=0.0, thick=0.07, deep=0.45, front=0.0):
    pts = [(x + w * math.cos(a), y + w * deep * math.sin(a)) for a in np.linspace(math.pi * 1.08, math.pi * 1.92, 24)]
    solid(LineString(pts).buffer(thick), m, on(head, x, y - w * 0.4) - 0.05 + front, 0.14, 0.06)


def blush(head, dx, y, color):
    for s in (-1, 1):
        ball(mat(color, 0.5, coat=0), dx * s, y, on(head, dx * s, y) - 0.04, 0.34, 0.24, 0.12)


def fox(k):
    orange, cream, ink = mat("#FF8A2B"), mat("#FFF3DF"), mat("#2A1C2E", 0.2)
    h = (0, -0.15, 2.2, 2.1, 1.8, 1.5)
    for s in (-1, 1):
        ear = soften(Polygon([(0.35 * s, 0.9), (1.95 * s, 0.6), (1.65 * s, 2.75)]), 0.18)
        solid(ear, orange, 1.6, 0.8, 0.35)
        solid(affinity.scale(ear, 0.5, 0.55), mat("#5B2A3C"), 2.25, 0.2, 0.09)
        ball(cream, 1.05 * s, -0.85, 2.6, 0.98, 0.78, 1.0, turn=18 * s)
    ball(orange, *h)
    ball(cream, 0, -0.95, 3.1, 0.85, 0.62, 0.85)
    ball(ink, 0, -0.62, 3.95, 0.3, 0.21, 0.2)
    m = (0, -0.95, 3.1, 0.85, 0.62, 0.85)
    smile(m, 0.34, -1.02, ink, thick=0.05, deep=0.6, front=0.05)
    eyes(h, 0.85, 0.15)
    return h


def frog(k):
    green, white, ink = mat("#4CC93F"), mat("#FFFFFF"), mat("#1A1426", 0.1)
    h = (0, -0.4, 2.2, 2.2, 1.65, 1.5)
    ball(green, *h)
    for s in (-1, 1):
        ball(green, 1.12 * s, 1.05, 2.4, 0.86, 0.86, 0.86)
        ball(white, 1.12 * s, 1.12, 2.85, 0.64, 0.64, 0.6)
        ball(ink, 1.05 * s, 1.08, 3.3, 0.36, 0.4, 0.22)
        ball(mat("#FFFFFF", glow=0.8), 1.05 * s - 0.12, 1.24, 3.5, 0.12, 0.12, 0.06)
        ball(mat("#1E7A2B"), 0.2 * s, 0.05, on(h, 0.2 * s, 0.05), 0.06, 0.09, 0.04)
    ball(mat("#B6F08A"), 0, -1.35, 2.75, 1.35, 0.62, 0.8)
    smile(h, 1.1, -0.35, mat("#14532A", 0.3), thick=0.075, deep=0.42, front=0.12)
    blush(h, 1.45, -0.5, "#FF8E8E")
    return h


def penguin(k):
    navy, white = mat("#3558C8"), mat("#FFFFFF")
    h = (0, -0.1, 2.2, 2.05, 1.95, 1.5)
    ball(navy, *h)
    blob(white, [(0.68, 0.05, 2.75, 0.95, 1.02, 1.1), (-0.68, 0.05, 2.75, 0.95, 1.02, 1.1), (0, -0.72, 2.6, 1.45, 1.0, 1.18)])
    f = (0, -0.1, 2.72, 1.75, 1.6, 1.12)
    eyes(f, 0.7, 0.18, 0.28)
    beak = mat("#FFA51F")
    ball(beak, 0, -0.42, 3.95, 0.46, 0.27, 0.42)
    ball(mat("#E07A10"), 0, -0.62, 3.8, 0.32, 0.17, 0.32)
    blush(f, 1.12, -0.5, "#FF9FB0")
    return h


def bunny(k):
    fur, pink, ink = mat("#FFE9F0"), mat("#FF86AE"), mat("#2A1C2E", 0.2)
    h = (0, -0.4, 2.2, 1.95, 1.7, 1.5)
    for s in (-1, 1):
        ball(fur, 0.85 * s, 1.75, 1.7, 0.52, 1.35, 0.5, turn=-12 * s)
        ball(pink, 0.87 * s, 1.75, 2.02, 0.28, 0.95, 0.3, turn=-12 * s)
    ball(fur, *h)
    for s in (-1, 1):
        ball(mat("#FFFFFF"), 0.36 * s, -0.95, 3.25, 0.5, 0.4, 0.5)
    solid(rrect(0.42, 0.34, 0.08, y=-1.38), mat("#FFFFFF"), 3.2, 0.3, 0.06)
    ball(pink, 0, -0.62, 3.78, 0.24, 0.17, 0.16)
    eyes(h, 0.82, -0.05)
    blush(h, 1.32, -0.7, "#FF9DBC")
    return h


def star_specs(k, h):
    for s in (-1, 1):
        g = move(star(5, 0.98, 0.62, 0.12), 0.88 * s, 0.12)
        solid(g, k.trim, 3.55, 0.3, 0.12)
        solid(g.buffer(-0.17), mat("#FF3D8F", 0.08), 3.7, 0.2, 0.08)
    solid(rrect(0.7, 0.16, 0.07, y=0.2), k.trim, 3.6, 0.2, 0.07)


def bow(k, x, y, z, color, size=1.0, turn=0):
    m = mat(color)
    for s in (-1, 1):
        wing = soften(Polygon([(0, 0.16), (0.95 * s, 0.55), (0.95 * s, -0.55), (0, -0.16)]), 0.13)
        solid(move(wing, x, y, turn, size), m, z, 0.5, 0.22)
    ball(k.trim if k.night else mat("#FFC72C"), x, y, z + 0.35, 0.27 * size)


def cap(k, x, y, z, color, turn, s=1.0):
    m = mat(color)
    ball(m, x, y, z, s, 0.72 * s, 0.8 * s, turn=turn)
    solid(move(rrect(2.3, 0.36, 0.17), x + 0.1 * s, y - 0.5 * s, turn, s), mat(mix(color, "#000000", 0.2)), z + 0.4, 0.5, 0.17)
    ball(mat("#FFC72C"), x - 0.75 * s * math.sin(math.radians(turn)), y + 0.75 * s, z + 0.3, 0.2 * s)


def top_hat(k, x, y, z, turn):
    m = mat("#3A1F9C")
    solid(move(soften(Polygon([(-0.72, 0), (0.72, 0), (0.88, 1.45), (-0.88, 1.45)]), 0.12), x, y, turn), m, z, 0.8, 0.3)
    solid(move(rrect(1.62, 0.34, 0.08, y=0.28), x, y, turn), mat("#FF3D8F"), z + 0.3, 0.65, 0.12)
    solid(move(rrect(2.5, 0.36, 0.17), x, y, turn), k.trim, z + 0.4, 0.6, 0.17)


DISC = {"fox": ("#2FA8F5", "#6C3BE4"), "frog": ("#FFC72C", "#C4135C"), "penguin": ("#FF7A7E", "#D98A00"), "bunny": ("#19B8A6", "#1B4FE0")}


def avatar(k, name):
    who = name.split("_")[1]
    color = DISC[who][k.night]
    solid(Point(0, -0.62).buffer(2.95, 64), k.lip, 0, 0.4, 0.15)
    solid(Point(0, -0.45).buffer(2.95, 64), k.trim, 0.1, 0.5, 0.2)
    solid(Point(0, -0.45).buffer(2.6, 64), k.flat(color), 0.4, 0.24, 0.03)
    if k.night:
        for i in range(12):
            a, b = (math.radians(30 * (i + j)) for j in (0, 0.5))
            p = Polygon([(0, -0.45), (4 * math.cos(a), 4 * math.sin(a) - 0.45), (4 * math.cos(b), 4 * math.sin(b) - 0.45)])
            solid(p.intersection(Point(0, -0.45).buffer(2.58, 64)), k.flat(mix(color, "#FFFFFF", 0.18)), 0.63, 0.03, 0.01)
    h = globals()[who](k)
    if k.night:
        {"fox": lambda: star_specs(k, h), "frog": lambda: bow(k, 0, -2.2, 3.0, "#FF3D8F", 1.15),
         "penguin": lambda: top_hat(k, 0.35, 1.35, 3.0, -10), "bunny": lambda: bow(k, 0.95, 0.95, 3.2, "#FFB52E", 0.85, -20)}[who]()
    else:
        {"fox": lambda: bow(k, 0, -2.2, 2.8, "#FF5A5F", 1.0), "frog": lambda: cap(k, 0, 1.75, 1.9, "#FF5A5F", 0, 0.78),
         "penguin": lambda: cap(k, 0.1, 1.5, 2.7, "#FFC72C", -8), "bunny": lambda: bow(k, 0.95, 0.95, 3.2, "#2FA8F5", 0.85, -20)}[who]()
    return 7.3, 7.3, 438


NAMES = ["board", "board_active", "player_panel", "panel_active", "score_panel", "score_row", "score_row_active", "message_bar",
         "pile_slot", "turn_arrow", *(f"avatar_{a}" for a in DISC)]


if __name__ == "__main__":
    args = sys.argv[1:]
    for style in [a for a in args if a in STYLES] or STYLES:
        names = NAMES + [f"button_{c}_{s}" for c in STYLES[style]["buttons"] for s in ("normal", "hover", "pressed", "disabled")]
        for name in [a for a in args if a not in STYLES] or names:
            k = Kit(style)
            draw = globals().get(name) or globals()[name.split("_")[0] if name.split("_")[0] in ("button", "avatar") else "score_row"]
            w, h, px = draw(k, name)
            path = OUT / style / "ui" / f"{name}.png"
            shoot(path, w, h, px, 0.6 if k.night else 0)
            if name in ("board_active", "panel_active"):
                halo(path, k.c["halo"], 70 if name[0] == "b" else 60, 1.1)
