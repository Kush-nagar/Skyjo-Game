"""Puts the finished pieces together: a 4-player table and an overview for each style.  python pictures.py"""
import numpy as np
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).parent.parent
S = 2                                  # everything is drawn at twice the size, then reduced
LOOK = {
    "toybox": dict(name="Toybox", mid="#7CCBFF", edge="#2FA8F5", ink="#17305C", soft="#4A6A9C", light="#FFFFFF", line="#17305C",
                   row="#17305C", on="#17305C", msg="#17305C", go="yellow", go_ink="#17305C", other=("blue", "coral"), shade="#0B3E73",
                   groups=("violet", "white", "teal", "yellow", "red")),
    "nightshow": dict(name="Night Show", mid="#4A2BB0", edge="#1E1550", ink="#FFF3DC", soft="#C9B8FF", light="#FFF3DC", line="#150D3D",
                      row="#FFF3DC", on="#2A0A3A", msg="#FFF3DC", go="gold", go_ink="#3A1500", other=("violet", "pink"), shade="#05021A",
                      groups=("blue", "white", "teal", "orange", "crimson"))}
AVATARS = {"You": "fox", "Ruby": "bunny", "Milo": "frog", "Zoe": "penguin"}
X, D = "gone", None                    # a cleared place, a face-down card
BOARDS = {"Ruby": [D, 4, D, X, 9, D, 1, X, D, D, 6, X], "Milo": [3, D, D, 11, D, 0, D, D, 8, D, -1, D],
          "Zoe": [D, 12, D, 2, 5, D, D, 2, D, D, 7, D], "You": [-2, D, 5, 10, D, 1, 5, D, 0, D, D, 3]}
# points from finished rounds; this round only counts once it is over
BEFORE = {"You": 21, "Ruby": 34, "Milo": 12, "Zoe": 47}


def font(size):
    return ImageFont.truetype(str(OUT / "fonts" / "LilitaOne-Regular.ttf"), round(size * S))


class Sheet:
    def __init__(self, style, w, h):
        self.style, self.c, self.w, self.h = style, LOOK[style], w, h
        y, x = np.mgrid[0:h, 0:w]
        t = np.clip(np.hypot((x - w * 0.45) / w, (y - h * 0.42) / h) * 1.5, 0, 1)[..., None]
        a, b = (np.array([int(self.c[k][i:i + 2], 16) for i in (1, 3, 5)]) for k in ("mid", "edge"))
        rng = np.random.default_rng(1)                 # a little noise, so the fade has no visible steps
        flat = a + (b - a) * t + rng.uniform(-0.5, 0.5, (h, w, 1))
        self.im = Image.fromarray(np.clip(flat, 0, 255).round().astype("uint8")).resize((w * S, h * S)).convert("RGBA")

    def piece(self, name, x, y, w, shadow=6, glow=None, folder="ui"):
        im = Image.open(OUT / self.style / folder / f"{name}.png")
        k = round(w * S) / im.width
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        if glow:
            self.behind(im, x, y, glow, 11, 0, 1.9)
        if shadow:
            self.behind(im, x, y, self.c["shade"], shadow, shadow * 0.8, 0.55)
        self.im.alpha_composite(im, (round(x * S), round(y * S)))
        return im.height / S

    def behind(self, im, x, y, color, blur, down, k):
        pad = round(blur * 3 * S)
        a = Image.new("L", (im.width + 2 * pad, im.height + 2 * pad))
        a.paste(im.getchannel("A"), (pad, pad))
        a = a.filter(ImageFilter.GaussianBlur(blur * S)).point(lambda v: min(255, round(v * k)))
        layer = Image.new("RGBA", a.size, color)
        layer.putalpha(a)
        whole = Image.new("RGBA", self.im.size)
        whole.paste(layer, (round(x * S) - pad, round((y + down) * S) - pad))
        self.im.alpha_composite(whole)

    def write(self, s, x, y, size, color, anchor="mm", edge=0, line=None):
        d = ImageDraw.Draw(self.im)
        if edge:
            d.text((x * S, (y + edge * 0.7) * S), s, font=font(size), fill=line or self.c["line"], anchor=anchor,
                   stroke_width=round(edge * S), stroke_fill=line or self.c["line"])
        d.text((x * S, y * S), s, font=font(size), fill=color, anchor=anchor, stroke_width=round(edge * S), stroke_fill=line or self.c["line"])

    def button(self, name, label, x, y, w):
        """Label moves with the button face."""
        h = self.piece(f"button_{name}", x, y, w, 5)
        state = name.split("_")[1]
        up = {"normal": 0.44, "hover": 0.41, "pressed": 0.5, "disabled": 0.44}[state]
        gold = name.split("_")[0] in ("yellow", "gold")
        color = "#F2F4F8" if state == "disabled" else self.c["go_ink"] if gold else "#FFFFFF"
        if state == "disabled" and self.style == "toybox":
            color = "#6F7F93"
        self.write(label, x + w / 2, y + h * up, h * 0.4, color, edge=0 if gold or state == "disabled" else w / 130)

    def board(self, who, x, y, w):
        u = w / 9.6
        self.piece("board", x, y, w, 8)
        for i, card in enumerate(BOARDS[who]):
            if card == X:
                continue
            cx, cy = 4.8 + (i % 4 - 1.5) * 2.16, 5.2 - (1 - i // 4) * 3.16 - 0.08
            self.piece("back" if card is D else f"card_{card}", x + (cx - 1.0) * u, y + (cy - 1.5) * u, 2.0 * u, 2.5, folder="cards")

    def player(self, who, x, y, w, active=False):
        u = w / 9.4
        if active:
            self.piece("panel_active", x - 1.1 * u, y - 1.1 * u, 11.6 * u, 0)
        self.piece("player_panel", x, y, w, 5)
        self.piece(f"avatar_{AVATARS[who]}", x - 0.55 * u, y - 0.75 * u, 3.55 * u, 3)
        self.write(who, x + 4.35 * u, y + 1.24 * u, 1.05 * u, self.c["light"], edge=u * 0.09)
        self.write(str(points(who)), x + 7.85 * u, y + 1.24 * u, 1.0 * u, "#FFC72C")

    def save(self, name):
        self.im.convert("RGB").resize((self.w, self.h), Image.LANCZOS).save(OUT / name)


def points(who):
    return sum(c for c in BOARDS[who] if isinstance(c, int))


def scores(s, x, y, w):
    u = w / 10.2
    s.piece("score_panel", x, y, w, 9)
    s.write("Scores", x + 5.1 * u, y + 0.98 * u, 1.0 * u, "#FFFFFF", edge=0.07 * u)
    s.write("Now", x + 6.6 * u, y + 2.65 * u, 0.55 * u, s.c["soft"])
    s.write("Total", x + 8.35 * u, y + 2.65 * u, 0.55 * u, s.c["soft"])
    for i, who in enumerate(sorted(AVATARS, key=BEFORE.get)):
        ry = y + (3.2 + i * 1.92) * u
        me = who == "You"
        s.piece("score_row_active" if me else "score_row", x + 1.0 * u, ry, 8.2 * u, 2)
        s.piece(f"avatar_{AVATARS[who]}", x + 0.75 * u, ry - 0.24 * u, 1.85 * u, 2)
        color = s.c["on"] if me else s.c["row"]
        s.write(who, x + 2.85 * u, ry + 0.72 * u, 0.72 * u, color, "lm")
        s.write(str(points(who)), x + 6.6 * u, ry + 0.72 * u, 0.72 * u, color)
        s.write(str(BEFORE[who]), x + 8.35 * u, ry + 0.72 * u, 0.86 * u, color)


def table(style):
    s = Sheet(style, 1600, 900)
    glow = "#FFE14A" if style == "toybox" else "#FF5FA8"
    for i, who in enumerate(("Ruby", "Milo", "Zoe")):
        x = 155 + i * 520
        s.board(who, x, 86, 246)
        s.player(who, x + 2, 24, 242)
    s.piece("board_active", 607 - 385 / 8, 456 - 385 / 8, 385 * 1.25, 0)
    s.board("You", 607, 456, 385)
    s.player("You", 630, 374, 340)
    s.piece("message_bar", 42, 392, 490, 6)
    s.write("Draw, or take the discard", 287, 438, 33, s.c["msg"])
    for k in (2, 1):
        s.piece("back", 122 - k * 3, 525 + k * 5, 140, 3, folder="cards")
    s.piece("back", 122, 525, 140, 0, glow=glow, folder="cards")
    s.piece("card_4", 318, 530, 140, 3, folder="cards")
    s.piece("card_8", 312, 525, 140, 0, glow=glow, folder="cards")
    s.piece("turn_arrow", 172, 487, 40, 3)
    s.piece("turn_arrow", 362, 487, 40, 3)
    s.write("Draw (83)", 192, 757, 25, s.c["light"], edge=3)
    s.write("Discard", 382, 757, 25, s.c["light"], edge=3)
    s.button(f"{s.c['go']}_normal", "Draw a card", 40, 786, 245)
    s.button(f"{s.c['other'][0]}_normal", "Take the 8", 291, 786, 245)
    scores(s, 1112, 372, 440)
    s.save(f"{style}_table.png")


# How the three common kinds of colour blindness see a colour (Machado, Oliveira and Fernandes 2009, full strength)
SEEN = {"Red-blind": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
        "Green-blind": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
        "Blue-blind": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]]}


def to_linear(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def seen_by(im, kind):
    v = np.asarray(im.convert("RGBA"), float) / 255
    out = np.clip(to_linear(v[..., :3]) @ np.array(SEEN[kind]).T, 0, 1)
    out = np.where(out <= 0.0031308, out * 12.92, 1.055 * out ** (1 / 2.4) - 0.055)
    return Image.fromarray((np.dstack([out, v[..., 3]]) * 255).round().astype("uint8"), "RGBA")


def overview(style):
    s = Sheet(style, 2000, 1780)
    c = s.c
    head = lambda t, x, y: s.write(t, x, y, 34, c["light"], "lm", edge=3.5)
    s.write(c["name"], 60, 62, 70, "#FFC72C" if style == "nightshow" else "#FFFFFF", "lm", edge=6)
    names = ["back"] + [f"card_{v}" for v in range(-2, 13)]
    for i, n in enumerate(names):
        s.piece(n, 60 + i % 8 * 238, 120 + i // 8 * 340, 212, 7, folder="cards")

    head("Card groups: each has its own colour and shape", 60, 830)
    for i, (v, t) in enumerate(((-2, f"-2, -1  star, {c['groups'][0]}"), (0, f"0  circle, {c['groups'][1]}"), (3, f"1 to 4  clover, {c['groups'][2]}"),
                                (7, f"5 to 8  diamond, {c['groups'][3]}"), (11, f"9 to 12  burst, {c['groups'][4]}"))):
        s.piece(f"card_{v}", 60 + i * 190, 860, 62, 3, folder="cards")
        a, b = t.split("  ")
        s.write(a, 130 + i * 190, 892, 24, c["light"], "lm", edge=2.5)
        s.write(b.split(", ")[0], 130 + i * 190, 918, 19, c["light"], "lm", edge=2)
        s.write(b.split(", ")[1], 130 + i * 190, 938, 19, c["light"], "lm", edge=2)

    head("At 8-player size (45 x 68), and as colour-blind players see it", 60, 1000)
    plain = Image.new("RGBA", (45 * S * 15 + 14 * 6 * S, 68 * S))
    for i, n in enumerate(names[1:]):
        im = Image.open(OUT / style / "cards" / f"{n}.png").resize((45 * S, 68 * S), Image.LANCZOS)
        plain.alpha_composite(im, (i * 51 * S, 0))
    for i, kind in enumerate(("Normal", *SEEN)):
        im = plain if kind == "Normal" else seen_by(plain, kind)
        s.im.alpha_composite(im, (200 * S, (1030 + i * 78) * S))
        s.write(kind, 60, 1064 + i * 78, 23, c["light"], "lm", edge=2.5)

    head("Buttons", 1060, 830)
    for i, t in enumerate(("Normal", "Hover", "Pressed", "Disabled")):
        for j, color in enumerate((c["go"], *c["other"])):
            s.button(f"{color}_{t.lower()}", t, 1060 + i * 224, 856 + j * 84, 212)

    head("Player panel, and the same when it is that player's turn", 1060, 1150)
    s.player("Ruby", 1085, 1212, 370)
    s.player("You", 1530, 1212, 370, active=True)

    head("Avatars", 60, 1385)
    for i, a in enumerate(("fox", "bunny", "frog", "penguin")):
        s.piece(f"avatar_{a}", 50 + i * 172, 1412, 172, 5)
    head("Message bar, turn arrow, empty pile", 60, 1628)
    s.piece("message_bar", 60, 1655, 440, 5)
    s.write("Your turn!", 280, 1697, 34, c["msg"])
    s.piece("turn_arrow", 540, 1665, 80, 4)
    s.piece("pile_slot", 655, 1625, 90, 4)

    head("Highlight for the active player", 820, 1385)
    s.piece("board_active", 815, 1404, 340, 0)
    w = 340 * 9.6 / 12
    s.board("Milo", 815 + (340 - w) / 2, 1404 + 340 * 1.2 / 12, w)
    head("Score panel", 1400, 1385)
    scores(s, 1395, 1410, 300)
    s.piece("score_row", 1725, 1480, 240, 3)
    s.piece("score_row_active", 1725, 1540, 240, 3)
    s.write("Rows are separate,", 1845, 1625, 22, c["light"], edge=2.5)
    s.write("for 2 to 8 players", 1845, 1652, 22, c["light"], edge=2.5)
    s.save(f"{style}_overview.png")


def lab(rgb):
    xyz = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]) @ rgb / [0.9505, 1, 1.089]
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def check_colours(style):
    """Smallest colour difference (delta E 1976) between any two card groups, for each kind of sight."""
    out = {}
    for kind in ("Normal", *SEEN):
        tones = []
        for v in (-2, 0, 3, 7, 11):
            im = Image.open(OUT / style / "cards" / f"card_{v}.png")
            im = im if kind == "Normal" else seen_by(im, kind)
            px = np.asarray(im.crop((330, 90, 480, 160)).convert("RGB"), float) / 255
            tones.append(lab(to_linear(px).mean((0, 1))))
        out[kind] = min(float(np.linalg.norm(a - b)) for i, a in enumerate(tones) for b in tones[i + 1:])
    return out


if __name__ == "__main__":
    for style in LOOK:
        table(style)
        overview(style)
        low = check_colours(style)
        print(style, {k: round(v) for k, v in low.items()})
        assert min(low.values()) > 15, "two card groups look too much alike"
