"""Mock-ups at 1600x900, drawn with pygame from the files in ../final only.  python mockups.py
Also the example for the game: nine-slice drawing, seat places and text sizes."""
import json
import math
import os
import random
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

HERE = Path(__file__).parent
FINAL = HERE.parent / "final"
OUT = HERE.parents[1] / "docs" / "mockups"
W, H = 1600, 900
INK, IVORY, GOLD, MUTED = "#0E0A22", "#FBF3E2", "#F2B632", "#B9AEE0"
STRETCH = json.loads((FINAL / "ui" / "pieces.json").read_text())["stretch"]
AVATARS = ["fox", "owl", "tiger", "wolf", "lynx", "stag", "raven", "bear"]
NAMES = ["You", "Mia", "Leo", "Nora"]
SEATS8 = ["Player 1", "Player 2"] + [f"Computer {i}" for i in range(1, 7)]    # the names the game uses

pygame.init()
screen = pygame.display.set_mode((W, H))
_cache, _fonts = {}, {}


def load(path):
    if path not in _cache:
        _cache[path] = pygame.image.load(FINAL / path).convert_alpha()
    return _cache[path]


def image(path, rect, turn=0, alpha=255):
    im = pygame.transform.smoothscale(load(path), (round(rect[2]), round(rect[3])))
    if turn:
        im = pygame.transform.rotate(im, turn)
    if alpha < 255:
        im.set_alpha(alpha)
    screen.blit(im, im.get_rect(center=(rect[0] + rect[2] / 2, rect[1] + rect[3] / 2)))


def piece(name, rect):
    """Draw a stretchable piece: corners keep their shape, edges and middle stretch."""
    src = load(f"ui/{name}.png")
    l, t, r, b = STRETCH[name]
    x, y, w, h = map(round, rect)
    k = min(0.5, w / (l + r), h / (t + b))        # pictures are twice the canvas size
    sw, sh = src.get_size()
    xs, ys = (0, l, sw - r, sw), (0, t, sh - b, sh)
    xd = (x, x + round(l * k), x + w - round(r * k), x + w)
    yd = (y, y + round(t * k), y + h - round(b * k), y + h)
    for i in range(3):
        for j in range(3):
            size = xd[i + 1] - xd[i], yd[j + 1] - yd[j]
            if min(size) > 0:
                part = src.subsurface((xs[i], ys[j], xs[i + 1] - xs[i], ys[j + 1] - ys[j]))
                screen.blit(pygame.transform.smoothscale(part, size), (xd[i], yd[j]))


def text(s, size, color, pos, anchor="center", weight="Bold", width=None):
    while True:
        f = _fonts.setdefault((size, weight), pygame.font.Font(FINAL / "fonts" / f"Outfit-{weight}.ttf", size))
        if not width or f.size(s)[0] <= width:
            break
        if size > 18:
            size -= 1
        else:    # never smaller than 18: shorten instead
            s = s.rstrip("…")[:-1] + "…"
    im = f.render(s, True, color)
    screen.blit(im, im.get_rect(**{anchor: pos}))


def button(label, rect, color="violet", state="normal", size=30):
    piece(f"button_{color}_{state}", rect)
    x, y, w, h = rect
    text(label, size, MUTED if state == "disabled" else INK if color == "gold" else IVORY, (x + w / 2, y + h / 2 - 2))


def icon_button(icon, cx, cy, d=56, state="normal"):
    image(f"ui/round_{state}.png", (cx - d / 2, cy - d * 0.53, d, d * 1.0625))
    image(f"icons/{icon}.png", (cx - d * 0.27, cy - d * 0.3, d * 0.54, d * 0.54))


def card(value, x, y, w, glow=None, turn=0):
    h = w * 1.5
    around = (x - w / 8, y - w / 8, w * 1.25, h * 7 / 6)    # glow and shadow stand out an eighth of the card width
    image("effects/card_shadow.png", around, turn)
    if glow:
        image(f"effects/{glow}.png", around, turn)
    image("cards/back.png" if value is None else f"cards/card_{value}.png", (x, y, w, h), turn)


def avatar(i, cx, cy, ring):
    """ring = wanted ring diameter; the picture is wider, because ears and antlers stand out of the ring."""
    s = ring * 480 / 392
    image(f"avatars/{AVATARS[i]}.png", (cx - s / 2, cy - s * 278 / 480, s, s))


def seat(i, name, cx, top, w, grid, now, total, active=False, glow=None):
    """Name plate and board of one player. Returns the board's rectangle."""
    gap, pad = round(w * 0.08), round(w * 0.13)
    bw, bh = 4 * w + 3 * gap + 2 * pad, round(3 * w * 1.5) + 2 * gap + 2 * pad
    x, plate = round(cx - bw / 2), 44
    piece("board_active" if active else "board", (x, top + plate - 2, bw, bh))
    piece("player_panel_active" if active else "player_panel", (x, top, bw, plate))
    avatar(i, x + 28, top + plate / 2, 54)
    text(name, 25, INK if active else IVORY, (x + 60, top + plate / 2), "midleft", width=bw - 162)
    text(f"+{now}" if now >= 0 else str(now), 19, INK if active else MUTED, (x + bw - 59, top + plate / 2), "midright")
    piece("score_chip", (x + bw - 55, top + 6, 49, plate - 12))
    text(str(total), 22, GOLD, (x + bw - 30.5, top + plate / 2))
    for k, v in enumerate(grid):
        if v != "gone":
            card(v, x + pad + k % 4 * (w + gap), top + plate - 2 + pad + k // 4 * (w * 1.5 + gap), w, glow)
    return pygame.Rect(x, top, bw, plate - 2 + bh)


def grids(n, seed):
    rng = random.Random(seed)
    deck = [v for v in range(-2, 13) for _ in range(5 if v == -2 else 15 if v == 0 else 10)]
    rng.shuffle(deck)
    out = []
    for _ in range(n):
        g = [deck.pop() if rng.random() < 0.55 else None for _ in range(12)]
        out.append(g)
    c = rng.randrange(4)
    for r in range(3):
        out[-1][c + 4 * r] = "gone"
    return out, [sum(v for v in g if isinstance(v, int)) for g in out]


def message(title, detail, rect):
    piece("message_bar", rect)
    x, y, w, h = rect
    text(title, 32, GOLD, (x + w / 2, y + h * 0.35), width=w - 40)
    text(detail, 21, IVORY, (x + w / 2, y + h * 0.7), weight="Medium", width=w - 40)


def background(name):
    image(f"scenes/{name}.jpg", (0, 0, W, H))


def menu():
    background("menu")
    image("effects/beam_warm.png", (230, -90, 460, 920), 24, 120)
    image("effects/beam_violet.png", (910, -90, 460, 920), -24, 150)
    image("effects/glow_soft.png", (420, 10, 760, 420), 0, 34)
    image("logo.png", (490, 118, 620, 620 * load("logo.png").get_height() / load("logo.png").get_width()))
    for x, y, s in ((520, 130, 74), (1092, 268, 90), (905, 118, 46)):
        image("effects/sparkle.png", (x - s / 2, y - s / 2, s, s))
    button("Play", (610, 366, 380, 92), "gold", size=44)
    button("How to play", (640, 474, 320, 70), size=30)
    button("Settings", (640, 556, 320, 70), size=30)
    button("Quit", (640, 638, 320, 70), size=30)
    for i, n in enumerate(("sound", "music", "fullscreen")):
        icon_button(n, 1420 + i * 66, 48)


def table4():
    background("table")
    g, now = grids(4, 11)
    totals = [23, 41, 18, 36]
    for i, cx in ((1, 330), (2, 800), (3, 1270)):
        seat(i, NAMES[i], cx, 18, 62, g[i], now[i], totals[i])
    seat(0, NAMES[0], 800, 404, 88, g[0], now[0], totals[0], True, "card_glow_teal")
    image("ui/turn_arrow.png", (780, 366, 40, 37))
    message("You drew a 7", "Swap it for one of your cards, or discard it", (62, 410, 484, 92))
    for x, label, v, glow in ((62, "Draw", None, None), (400, "Discard", 4, "card_glow_teal"), (231, "In hand", 7, "card_glow")):
        image("ui/pile_slot.png", (x, 556, 146, 219))
        card(v, x, 556 if v != 7 else 540, 146, glow)
        text(label, 25, IVORY, (x + 73, 812))
    piece("score_panel", (1090, 408, 440, 380))
    text("Round 3", 30, IVORY, (1310, 444))
    text("Now", 19, MUTED, (1405, 490), "midright", "Medium")
    text("Total", 19, MUTED, (1500, 490), "midright", "Medium")
    for k, i in enumerate(sorted(range(4), key=lambda i: totals[i])):
        y = 506 + k * 64
        me = i == 0
        piece("score_row_active" if me else "score_row", (1108, y, 404, 56))
        avatar(i, 1142, y + 29, 44)
        text(NAMES[i], 26, INK if me else IVORY, (1180, y + 28), "midleft")
        text(str(now[i]), 24, INK if me else MUTED, (1405, y + 28), "midright")
        text(str(totals[i]), 28, INK if me else GOLD, (1495, y + 28), "midright")
    for k, n in enumerate(("settings", "help", "sound", "music_off", "fullscreen")):
        icon_button(n, 1178 + k * 66, 832)


def table8():
    background("table")
    g, now = grids(8, 5)
    totals = [23, 41, 18, 36, 52, 9, 67, 30]
    seats = [seat(i, SEATS8[i], 206 + (i % 4) * 396, 16 if i < 4 else 532, 62, g[i], now[i], totals[i], i == 5) for i in range(8)]
    middle = pygame.Rect(0, 366, W, 156)
    assert not any(s.colliderect(middle) for s in seats), "the middle band covers a seat"
    message("Computer 4's turn", "Computer 4 took a 3 from the discard pile", (62, 398, 480, 92))
    for x, label, v in ((640, "Draw", None), (864, "Discard", 9)):    # a drawn card goes between them, at 752
        card(v, x, 369, 98)
    text("Draw", 22, IVORY, (628, 444), "midright")
    text("Discard", 22, IVORY, (974, 444), "midleft")
    text("Round 3", 28, GOLD, (1128, 444))
    for k, n in enumerate(("settings", "help", "sound", "music", "fullscreen")):
        icon_button(n, 1236 + k * 66, 444)
    image("ui/turn_arrow.png", (584, 492, 36, 33))


def winner():
    background("win")
    image("effects/rays.png", (318 - 430, 330 - 430, 860, 860), 0, 150)
    rng = random.Random(4)
    pieces = sorted(p.name for p in (FINAL / "effects").glob("confetti_*.png"))
    for k in range(80):
        n = pieces[k % len(pieces)]
        im = load(f"effects/{n}")
        s = rng.uniform(16, 32) / max(im.get_size())
        x, y = rng.uniform(0, W), 880 * rng.random() ** 1.5
        image(f"effects/{n}", (x, y, im.get_width() * s, im.get_height() * s), rng.uniform(1, 359))
    t = load("scenes/trophy.png")
    h = 430
    image("effects/glow_soft.png", (68, 130, 500, 500), 0, 60)
    image("effects/card_shadow.png", (208, 612, 220, 60))
    image("scenes/trophy.png", (318 - h * t.get_width() / t.get_height() / 2, 652 - h, h * t.get_width() / t.get_height(), h))
    for x, y, s in ((232, 262, 90), (405, 340, 60), (335, 560, 46)):
        image("effects/sparkle.png", (x - s / 2, y - s / 2, s, s))
    piece("score_panel", (700, 90, 800, 560))
    text("Mia wins!", 40, GOLD, (1100, 125))
    text("This round", 21, MUTED, (1290, 180), "midright", "Medium")
    text("Total", 21, MUTED, (1456, 180), "midright", "Medium")
    for k, (i, last, total) in enumerate(((1, 4, 61), (0, 12, 74), (3, 19, 88), (2, 27, 103))):
        y = 200 + k * 106
        top = k == 0
        piece("score_row_active" if top else "score_row", (728, y, 744, 94))
        text(str(k + 1), 34, INK if top else MUTED, (766, y + 47))
        avatar(i, 840, y + 49, 74)
        text(NAMES[i], 36, INK if top else IVORY, (900, y + 47), "midleft")
        text(str(last), 30, INK if top else MUTED, (1290, y + 47), "midright")
        text(str(total), 40, INK if top else GOLD, (1452, y + 47), "midright")
    button("Play again", (780, 690, 330, 82), "gold", size=34)
    button("Change players", (1130, 690, 300, 82), size=28)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (menu, table4, table8, winner):
        f()
        pygame.image.save(screen, OUT / f"{f.__name__}.png")
