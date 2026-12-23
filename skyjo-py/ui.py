"""Drawing with the art in assets/final, and the buttons on the screen. Everything is placed on a 1600x900 canvas and
drawn at the real size of the window. docs/style-guide.md explains the pieces."""
import json
import math
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import pygame

FINAL = Path(__file__).parent / "assets" / "final"
W, H = 1600, 900
INK, IVORY, GOLD, MUTED, DARK = "#0E0A22", "#FBF3E2", "#F2B632", "#B9AEE0", "#1A1240"
STRETCH = json.loads((FINAL / "ui" / "pieces.json").read_text())["stretch"]
FACES = ["fox", "owl", "tiger", "wolf", "lynx", "stag", "raven", "bear"]
CONFETTI = sorted(p.stem for p in (FINAL / "effects").glob("confetti_*.png"))
TURNS = 16            # confetti is kept in this many angles
KEEP = 900            # scaled pictures kept; the one unused for longest goes first


def ease_out(p):
    return 1 - (1 - p) ** 3


def ease_in(p):
    return p * p


def ease_back(p):
    return 1 + 2.7 * (p - 1) ** 3 + 1.7 * (p - 1) ** 2


def bounce(p):
    """Falls, then bounces twice, a little."""
    for start, size, base in ((0, 0.55, 0), (0.55, 0.3, 0.1), (0.85, 0.15, 0.03)):
        if p < start + size:
            q = (p - start) / size
            return q * q if not base else 1 - base * 4 * q * (1 - q)
    return 1


@dataclass
class Widget:
    id: Any
    rect: pygame.Rect             # canvas
    action: Callable | None
    slide: Callable | None = None   # sliders: called with 0 to 1 while pressed
    mouse: bool = True            # False: reached by keyboard only; the table handles the mouse itself


class UI:
    def __init__(self, window):
        self.window = window
        self.sources, self.cache, self.fonts = {}, OrderedDict(), {}
        self.size = None
        self.shift = 0            # moves everything down while a dialog opens
        self.widgets = []
        self.hover = self.pressed = self.focus = None   # widget ids
        self.time = 0
        for path in sorted(FINAL.rglob("*.png")) + sorted(FINAL.rglob("*.jpg")):
            im = pygame.image.load(path)
            self.sources[path.relative_to(FINAL).with_suffix("").as_posix()] = (
                im.convert() if path.suffix == ".jpg" else im.convert_alpha())

    # --- canvas and window ---

    def fit(self):
        w, h = self.window.get_size()
        if (w, h) != self.size:   # pictures scaled for another window size
            self.cache.clear()
            self.fonts.clear()
            self.size = w, h
        self.scale = max(min(w / W, h / H), 0.1)
        self.offset = (w - W * self.scale) / 2, (h - H * self.scale) / 2

    def px(self, r):
        s, (ox, oy) = self.scale, self.offset
        return pygame.Rect(round(r[0] * s + ox), round((r[1] + self.shift) * s + oy), round(r[2] * s), round(r[3] * s))

    def to_canvas(self, pos):
        self.fit()
        return (pos[0] - self.offset[0]) / self.scale, (pos[1] - self.offset[1]) / self.scale

    def cached(self, key, make):
        if key in self.cache:
            self.cache.move_to_end(key)
        else:
            self.cache[key] = make()
            if len(self.cache) > KEEP:
                self.cache.popitem(last=False)
        return self.cache[key]

    # --- pictures ---

    def scaled(self, name, size):
        return self.cached((name, size), lambda: pygame.transform.smoothscale(self.sources[name], size))

    def image(self, name, rect, alpha=255, turn=0):
        """turn is in degrees; use it with few different angles, because every one is kept."""
        r = self.px(rect)
        if r.w < 1 or r.h < 1 or alpha <= 0:
            return
        im = self.scaled(name, r.size)
        if turn:
            im = self.cached((name, r.size, turn), lambda: pygame.transform.rotate(self.scaled(name, r.size), turn))
        self.blit(im, im.get_rect(center=r.center), alpha)

    def blit(self, im, rect, alpha=255):
        if alpha >= 255:
            self.window.blit(im, rect)
        elif alpha > 0:
            im.set_alpha(int(alpha))
            self.window.blit(im, rect)
            im.set_alpha(255)

    def soft(self, name, centre, size, angle, alpha=255):
        """A blurry picture turned to any angle, a new one every frame. Turned while small, which is quick."""
        small = self.cached((name, "small"), lambda: pygame.transform.smoothscale(
            self.sources[name], (round(size[0] / 5), round(size[1] / 5))))
        im = pygame.transform.rotozoom(small, angle, 1)
        w, h = im.get_size()
        r = self.px((centre[0] - w * 2.5, centre[1] - h * 2.5, w * 5, h * 5))
        view = r.clip(self.window.get_rect())
        if view.w < 1 or view.h < 1:
            return
        im = pygame.transform.smoothscale(im, r.size)
        self.blit(im, r, alpha)

    def background(self, name):
        """The scene, and around it, if the window has another shape, a darker copy."""
        def make():
            w, h = self.size
            r = pygame.Rect(self.offset, (math.ceil(W * self.scale), math.ceil(H * self.scale)))
            out = pygame.Surface((w, h)).convert()
            if r.w < w - 2 or r.h < h - 2:
                k = max(w / W, h / H)
                big = pygame.transform.smoothscale(self.sources[f"scenes/{name}"], (math.ceil(W * k), math.ceil(H * k)))
                big.fill((70, 70, 80), special_flags=pygame.BLEND_RGB_MULT)
                out.blit(big, big.get_rect(center=(w // 2, h // 2)))
            out.blit(pygame.transform.smoothscale(self.sources[f"scenes/{name}"], r.size), r)
            return out
        self.window.blit(self.cached(("scene", name), make), (0, 0))

    def dim(self, alpha):
        def make():
            s = pygame.Surface(self.size).convert()
            s.fill(INK)
            return s
        self.blit(self.cached("dim", make), (0, 0), alpha)

    def piece(self, name, rect, alpha=255):
        """A stretchable piece: corners keep their shape, edges and middle stretch."""
        r = self.px(rect)
        if r.w < 2 or r.h < 2:
            return

        def make():
            src = self.sources[f"ui/{name}"]
            left, top, right, bottom = STRETCH[name]
            w, h = r.size
            k = min(0.5 * self.scale, w / (left + right), h / (top + bottom))   # pictures are twice the canvas size
            sw, sh = src.get_size()
            xs, ys = (0, left, sw - right, sw), (0, top, sh - bottom, sh)
            xd = (0, round(left * k), w - round(right * k), w)
            yd = (0, round(top * k), h - round(bottom * k), h)
            out = pygame.Surface(r.size, pygame.SRCALPHA)
            for i in range(3):
                for j in range(3):
                    size = xd[i + 1] - xd[i], yd[j + 1] - yd[j]
                    if min(size) > 0:
                        part = src.subsurface((xs[i], ys[j], xs[i + 1] - xs[i], ys[j + 1] - ys[j]))
                        out.blit(pygame.transform.smoothscale(part, size), (xd[i], yd[j]))
            return out
        self.blit(self.cached((name, "piece", r.size), make), r, alpha)

    # --- text ---

    def font(self, size, weight):
        real = max(6, round(size * self.scale))
        if (real, weight) not in self.fonts:
            self.fonts[real, weight] = pygame.font.Font(FINAL / "fonts" / f"Outfit-{weight}.ttf", real)
        return self.fonts[real, weight]

    def fitted(self, s, size, weight, width):
        """Text and size that fit the width: smaller down to 18, then shortened."""
        while width and s and self.font(size, weight).size(s)[0] > width * self.scale:
            if size > 18:
                size -= 1
            elif s == "…":
                break
            else:
                s = s.rstrip("…")[:-1].rstrip() + "…"
        return s, size

    def text(self, s, size, color, pos, anchor="center", weight="Bold", width=None, alpha=255, zoom=1.0):
        def make():
            line, fits = self.fitted(s, size, weight, width)
            return self.font(fits, weight).render(line, True, color)
        im = self.cached((s, size, color, weight, width), make)
        if zoom != 1:
            im = pygame.transform.smoothscale_by(im, zoom)
        r = im.get_rect(**{anchor: self.px((*pos, 0, 0)).topleft})
        self.blit(im, r, alpha)
        return r

    # --- cards and players ---

    def card(self, value, x, y, w, glow=None, glow_alpha=255, squeeze=1.0, zoom=1.0, keep=True, alpha=255):
        """value None is a face-down card. squeeze below 1 narrows it for a flip. keep=False while the size changes."""
        h = w * 1.5
        cx, cy = x + w / 2, y + h / 2
        w, h = w * zoom, h * zoom
        r = self.px((cx - w * 0.625, cy - h / 2 - w / 8, w * 1.25, w * 1.75))
        if r.w < 2 or r.h < 2:
            return
        name = "back" if value is None else f"card_{value}"

        def make(size=r.size):
            out = pygame.transform.smoothscale(self.sources["effects/card_shadow"], size)
            cw, ch = round(size[0] * 0.8), round(size[1] * 6 / 7)
            out.blit(pygame.transform.smoothscale(self.sources[f"cards/{name}"], (cw, ch)),
                     ((size[0] - cw) // 2, (size[1] - ch) // 2))
            return out
        if glow:
            light = self.scaled(f"effects/{glow}", r.size) if keep else pygame.transform.scale(
                self.scaled(f"effects/{glow}", (round(160 * self.scale), round(224 * self.scale))),
                (max(1, round(r.w * squeeze)), r.h))
            self.blit(light, light.get_rect(center=r.center), glow_alpha)
        if keep and squeeze == 1:
            im = self.cached((name, "card", r.size), make)
        else:  # scaled from one kept in a fixed size, so that moving cards don't fill the memory
            big = self.cached((name, "moving"), lambda: make((round(182 * self.scale), round(255 * self.scale))))
            im = pygame.transform.smoothscale(big, (max(1, round(r.w * squeeze)), r.h))
        self.blit(im, im.get_rect(center=r.center), alpha)

    def avatar(self, i, cx, cy, ring, alpha=255):
        """ring is the width of the gold ring; ears and antlers stand out of it."""
        s = ring * 480 / 392
        self.image(f"avatars/{FACES[i]}", (cx - s / 2, cy - s * 278 / 480, s, s), alpha)

    def sparkle(self, x, y, size, alpha=255):
        self.image("effects/sparkle", (x - size / 2, y - size / 2, size, size), alpha)

    # --- buttons ---

    def widget(self, id, rect, action, **more):
        self.widgets.append(Widget(id, pygame.Rect(rect), action, **more))

    def state(self, id):
        return "pressed" if self.pressed == id and self.hover == id else "hover" if self.hover == id else "normal"

    def ring(self, id, rect):
        if self.focus == id:
            x, y, w, h = rect
            self.piece("button_focus", (x - 10, y - 10, w + 20, h + 20))

    def button(self, label, rect, action, color="violet", size=28, id=None, enabled=True, icon=None):
        id = id or label
        state = self.state(id) if enabled else "disabled"
        self.piece(f"button_{color}_{state}", rect)
        x, y, w, h = rect
        cy = y + h / 2 - 2 + 4 * (state == "pressed")
        ink = INK if color == "gold" else IVORY
        if icon:
            s = size * 1.15
            half = self.font(size, "Bold").size(label)[0] / self.scale / 2
            self.image(f"icons/{icon}", (x + w / 2 - half - s * 0.75, cy - s / 2, s, s))
            self.text(label, size, ink if enabled else MUTED, (x + w / 2 + s * 0.55, cy), width=w - 30 - s)
        else:
            self.text(label, size, ink if enabled else MUTED, (x + w / 2, cy), width=w - 20)
        if enabled:
            self.widget(id, rect, action)
            self.ring(id, rect)

    def icon_button(self, icon, cx, cy, action, d=56, id=None):
        id = id or icon
        state = self.state(id)
        self.image(f"ui/round_{state}", (cx - d / 2, cy - d * 0.53, d, d * 1.0625))
        self.image(f"icons/{icon}", (cx - d * 0.27, cy - d * 0.3 + 3 * (state == "pressed"), d * 0.54, d * 0.54))
        rect = (cx - d / 2, cy - d / 2, d, d)
        self.widget(id, rect, action)
        self.ring(id, rect)

    def choice(self, options, chosen, rect, pick, size=22):
        """A row of choices of which one is on. options: (id, value, label)."""
        x, y, w, h = rect
        self.piece("field", rect)
        each = (w - 8) / len(options)
        for k, (id, value, label) in enumerate(options):
            r = (x + 4 + k * each, y + 4, each, h - 8)
            on = value == chosen
            if on:
                self.piece("button_violet_normal", r)
            hot = self.hover == id or self.focus == id
            self.text(label, size, IVORY if on or hot else MUTED, (r[0] + each / 2, y + h / 2 - 1), width=each - 10,
                      weight="Bold" if on else "Medium")
            self.widget(id, r, lambda v=value: pick(v))
            self.ring(id, r)

    def toggle(self, id, on, x, y, flip):
        rect = (x, y, 74, 38)
        self.image("ui/toggle_on" if on else "ui/toggle_off", rect)
        self.widget(id, rect, flip)
        self.ring(id, rect)

    def slider(self, id, value, rect, slide):
        """value 0 to 1."""
        x, y, w, h = rect
        self.piece("slider_track", (x, y + h / 2 - 8, w, 16))
        if value > 0.02:
            self.piece("slider_fill", (x, y + h / 2 - 8, max(16, w * value), 16))
        d = 36 if self.hover == id or self.pressed == id else 32
        self.image("ui/slider_knob", (x + w * value - d / 2, y + h / 2 - d / 2, d, d))
        self.widget(id, (x - 16, y, w + 32, h), None, slide=slide)
        self.ring(id, (x - 16, y, w + 32, h))

    def confetti(self, i, x, y, size, angle):
        """Foil piece number i. Kept in a few sizes and angles."""
        name = f"effects/{CONFETTI[i % len(CONFETTI)]}"
        src = self.sources[name]
        k = size / max(src.get_size())
        turn = int(angle / 360 * TURNS) % TURNS * (360 // TURNS)
        self.image(name, (x, y, src.get_width() * k, src.get_height() * k), turn=turn)
