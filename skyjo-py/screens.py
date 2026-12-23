"""Every screen except the game table: menu, player setup, how to play, settings, pause, results and winner."""
import math
import random

import pygame

import rules
from rules import GAME_OVER, MAX_PLAYERS, MIN_PLAYERS
from settings import AVATARS, NAME_LENGTH
from ui import GOLD, INK, IVORY, MUTED, H, W, bounce, ease_out

NAMES = ["Mia", "Leo", "Nora", "Max", "Ida", "Finn", "Zoe", "Tom"]


class Screen:
    """overlay: drawn on top of the screen below, which stands still and gets darker."""
    overlay = False
    music = "menu"
    age = 0

    def __init__(self, app):
        self.app, self.ui = app, app.ui

    def update(self, ms):
        self.age += ms

    def back(self):
        self.app.pop()

    def key(self, event):
        """Returns True if the key was used."""

    def panel(self, w, h, title=None, y=None):
        """A dialog in the middle. Returns its rectangle."""
        r = pygame.Rect(0, 0, w, h)
        r.center = W // 2, H // 2
        if y is not None:
            r.y = y
        self.ui.piece("dialog", r)
        if title:
            self.ui.text(title, 44, GOLD, (r.centerx, r.y + 56), width=w - 160)
        return r


class Menu(Screen):
    def draw(self):
        ui, app, t = self.ui, self.app, self.age / 1000
        ui.background("menu")
        if not app.settings.less_motion:
            for name, x, sign, period, alpha in (("beam_warm", 460, 1, 7, 120), ("beam_violet", 1140, -1, 8, 150)):
                angle = sign * (24 + 4 * math.sin(t * 2 * math.pi / period))
                a = math.radians(angle)     # the beam hangs from the top: turn it around its upper end
                top = 460 - 135 * sign if name == "beam_warm" else 1140 + 135 * -sign
                cx = top + math.sin(a) * 400
                ui.soft(f"effects/{name}", (cx, -30 + math.cos(a) * 400), (460, 920), angle, alpha)
        ui.image("effects/glow_soft", (420, 10, 760, 420), 34)
        ui.image("logo", (490, 118, 620, 176.5))
        spots = ((520, 130, 74), (1092, 268, 90), (905, 118, 50), (668, 150, 56), (1015, 180, 60), (770, 282, 50))
        if app.settings.less_motion:
            for x, y, s in spots[:3]:
                ui.sparkle(x, y, s)
        else:
            for k, (x, y, s) in enumerate(spots):    # they take turns
                p = (t - k * 0.9) % (0.9 * len(spots))
                if p < 1.3:
                    ui.sparkle(x, y, round(s * (0.5 + 0.5 * math.sin(p / 1.3 * math.pi)) / 4) * 4,
                               255 * math.sin(p / 1.3 * math.pi))
        ui.button("Play", (610, 366, 380, 92), lambda: app.push(Setup(app)), "gold", 44)
        ui.button("How to play", (640, 474, 320, 70), app.help, size=30)
        ui.button("Settings", (640, 556, 320, 70), app.options, size=30)
        ui.button("Quit", (640, 638, 320, 70), app.quit, size=30)
        app.sound_buttons(1420, 48)

    def back(self):
        pass


class Setup(Screen):
    overlay = True

    def __init__(self, app):
        super().__init__(app)
        self.seats = [dict(s) for s in app.settings.seats]
        self.editing = None      # seat whose name is being typed
        self.typed = ""

    def draw(self):
        ui, app, n = self.ui, self.app, len(self.seats)
        r = self.panel(1080, 850, "Who is playing?")
        ui.text("Click a picture or a name to change it", 21, MUTED, (800, r.y + 98), weight="Medium")
        for i in range(n, MAX_PLAYERS):
            row = r.x + 40, r.y + 124 + i * 72, r.w - 80, 66
            hot = ui.hover == ("add", i) or ui.focus == ("add", i)
            ui.piece("score_row", row, 255 if hot else 110)
            ui.image("icons/plus", (r.x + 72, row[1] + 19, 28, 28), 255 if hot else 130)
            ui.text("Add a player", 24, IVORY if hot else MUTED, (r.x + 148, row[1] + 32), "midleft", "Medium")
            ui.widget(("add", i), row, self.add)
            ui.ring(("add", i), row)
        for i, s in enumerate(self.seats):
            y = r.y + 124 + i * 72
            ui.piece("score_row", (r.x + 40, y, r.w - 80, 66))
            self.face(i, r.x + 86, y + 35)
            self.name_field(i, (r.x + 132, y + 8, 290, 50))
            ui.choice([((i, k), k, label) for k, label in (("person", "Person"), ("easy", "Easy"), ("medium", "Medium"),
                                                           ("hard", "Hard"))],
                      s["kind"], (r.x + 440, y + 8, 508, 50), lambda k, s=s: self.set_kind(s, k))
            if n > MIN_PLAYERS:
                ui.icon_button("close", r.right - 88, y + 33, lambda i=i: self.remove(i), 46, ("remove", i))
        y = r.bottom - 92
        ui.button("Back", (r.x + 40, y, 180, 66), self.back, icon="back")
        ui.button("Start game", (r.right - 420, y - 4, 380, 74), self.start, "gold", 36)

    def face(self, i, cx, cy):
        ui = self.ui
        hot = ui.hover == ("face", i)
        ui.avatar(self.seats[i]["avatar"], cx, cy, 58 if hot else 54)
        ui.widget(("face", i), (cx - 29, cy - 29, 58, 58), lambda: self.next_face(i))
        ui.ring(("face", i), (cx - 29, cy - 29, 58, 58))

    def name_field(self, i, rect):
        ui, (x, y, w, h) = self.ui, rect
        on = self.editing == i
        ui.piece("field", rect, 255 if on or ui.hover == ("name", i) else 150)
        name = self.typed if on else self.seats[i]["name"]
        end = ui.text(name or " ", 26, IVORY, (x + 16, y + h / 2 - 1), "midleft", width=w - 40)
        if on and self.age % 1000 < 560:
            end.left = end.right if name else end.left
            pygame.draw.rect(ui.window, GOLD, (end.left + 2, end.top + 2, max(2, round(3 * ui.scale)), end.h - 4))
        ui.widget(("name", i), rect, lambda: self.edit(i))
        ui.ring(("name", i), rect)

    def set_kind(self, seat, kind):
        """A name that nobody typed follows the kind of player."""
        self.done_typing()
        if kind == "person" and seat["name"] in NAMES and not any(s["name"] == "You" for s in self.seats):
            seat["name"] = "You"
        elif kind != "person" and seat["name"] == "You":
            seat["name"] = self.free_name()
        seat["kind"] = kind

    def free_name(self):
        return next(n for n in NAMES + ["Eve"] if all(s["name"].lower() != n.lower() for s in self.seats))

    def add(self):
        self.done_typing()
        self.app.hold()
        if len(self.seats) < MAX_PLAYERS:
            used = {s["avatar"] for s in self.seats}
            self.seats.append({"name": self.free_name(), "kind": "medium",
                               "avatar": next(a for a in range(AVATARS) if a not in used)})

    def remove(self, i):
        self.done_typing()
        self.app.hold()
        if len(self.seats) > MIN_PLAYERS:
            del self.seats[i]

    def next_face(self, i):
        """The next free picture; with 8 players they change places instead."""
        self.done_typing()
        used = {s["avatar"]: s for s in self.seats}
        old = self.seats[i]["avatar"]
        order = [(old + k) % AVATARS for k in range(1, AVATARS)]
        new = next((a for a in order if a not in used), order[0])
        if new in used:
            used[new]["avatar"] = old
        self.seats[i]["avatar"] = new

    def edit(self, i):
        self.done_typing()
        self.editing, self.typed = i, self.seats[i]["name"]
        pygame.key.start_text_input()

    def done_typing(self):
        if self.editing is not None:
            self.seats[self.editing]["name"] = self.typed.strip() or self.seats[self.editing]["name"]
            self.editing = None
            pygame.key.stop_text_input()

    def outside(self):
        """A press next to every button."""
        self.done_typing()

    def key(self, event):
        if self.editing is None:
            return False
        if event.type == pygame.TEXTINPUT:
            font = self.ui.font(26, "Bold")
            missing = pygame.image.tobytes(font.render("\uffff", True, IVORY), "RGBA")      # the box for unknown signs
            new = "".join(c for c in event.text if c.isprintable()
                          and pygame.image.tobytes(font.render(c, True, IVORY), "RGBA") != missing)
            self.typed = (self.typed + new)[:NAME_LENGTH]
        elif event.key == pygame.K_BACKSPACE:
            self.typed = self.typed[:-1]
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE, pygame.K_TAB):
            self.done_typing()
        return True

    def keep(self):
        self.done_typing()
        self.app.settings.seats = [dict(s) for s in self.seats]
        self.app.settings.save()

    def back(self):
        self.keep()
        self.app.pop()

    def start(self):
        self.keep()
        self.app.start([dict(s) for s in self.seats])


def tell_apart(seats):
    """Two players called Mia become Mia and Mia 2, so it is always clear who is meant."""
    seen = set()
    for s in seats:
        name, k = s["name"], 2
        while s["name"].lower() in seen:
            s["name"] = f"{name[:NAME_LENGTH - 2].rstrip()} {k}"
            k += 1
        seen.add(s["name"].lower())
    return seats


class Options(Screen):
    overlay = True
    music = None

    def draw(self):
        ui, app, s = self.ui, self.app, self.app.settings
        r = self.panel(860, 660, "Settings")
        x, right = r.x + 70, r.right - 70

        def row(k, label, detail=None):
            y = r.y + 146 + k * 84
            ui.text(label, 28, IVORY, (x, y - (12 if detail else 0)), "midleft")
            if detail:
                ui.text(detail, 19, MUTED, (x, y + 17), "midleft", "Medium")
            return y
        for k, (label, on, level) in enumerate((("Music", "music_on", "music"), ("Sound effects", "effects_on", "effects"))):
            y = row(k, label)
            volume = getattr(s, level) if getattr(s, on) else 0
            ui.slider(level, volume / 100, (x + 260, y - 24, 250, 48), lambda v, a=on, b=level: self.volume(a, b, v))
            ui.text(f"{volume}%", 22, MUTED, (x + 588, y), "midright", "Medium")
            ui.toggle(on, getattr(s, on), right - 74, y - 19, lambda a=on: self.flip(a))
        y = row(2, "Computer speed")
        ui.choice([(("speed", v), v, v.capitalize()) for v in ("slow", "normal", "fast")], s.speed,
                  (right - 420, y - 26, 420, 52), lambda v: self.set("speed", v))
        y = row(3, "Less motion", "No light beams, confetti or bouncing")
        ui.toggle("less", s.less_motion, right - 74, y - 19, lambda: self.flip("less_motion"))
        y = row(4, "Full screen", "Or press F11")
        ui.toggle("full", s.fullscreen, right - 74, y - 19, app.toggle_fullscreen)
        ui.button("Credits", (x, r.bottom - 104, 200, 72), app.credits)
        ui.button("Done", (right - 260, r.bottom - 104, 260, 72), self.back, "gold", 32)

    def set(self, key, value):
        setattr(self.app.settings, key, value)
        self.app.settings.save()

    def flip(self, key):
        self.set(key, not getattr(self.app.settings, key))
        self.app.audio.volumes()

    def volume(self, on, level, value):
        s = self.app.settings
        setattr(s, level, round(value * 100))
        setattr(s, on, value > 0.004)
        self.app.audio.volumes()     # saved when the mouse is let go


CREDITS = (
    ("Pictures and cards", ["Painted by GPT, finished and built by Claude, for this game"]),
    ("Music and sound", ["Composed for this game by Claude",
                         "Electric piano samples from jRhodes3 by Jeff Learman",
                         "(github.com/sfzinstruments/jlearman.jRhodes3d), CC BY 4.0, mixed and edited.",
                         "Card sounds by Kenney.",
                         "Other instruments by Versilian Studios and Karoryfer Samples."]),
    ("Lettering", ["Outfit by The Outfit Project Authors, SIL Open Font License 1.1"]),
    ("Made with", ["Python and pygame-ce"]))


class Credits(Screen):
    overlay = True
    music = None

    def draw(self):
        r = self.panel(980, 760, "Credits")
        y = r.y + 130
        for title, lines in CREDITS:
            self.ui.text(title, 26, IVORY, (800, y))
            for line in lines:
                y += 32
                self.ui.text(line, 21, MUTED, (800, y), weight="Medium", width=r.w - 80)
            y += 52
        self.ui.button("Done", (670, r.bottom - 104, 260, 72), self.back, "gold", 32)


class Help(Screen):
    overlay = True
    music = None

    def __init__(self, app):
        super().__init__(app)
        self.page = 0

    def draw(self):
        ui = self.ui
        r = self.panel(1140, 760)
        title, picture, lines = self.pages()[self.page]
        ui.text(title, 44, GOLD, (800, r.y + 60))
        picture(r)
        for k, line in enumerate(lines):
            ui.text(line, 24, IVORY, (800, r.y + 480 + k * 38), weight="Medium", width=r.w - 100)
        n = len(self.pages())
        for k in range(n):
            pygame.draw.circle(ui.window, GOLD if k == self.page else "#6A3FE0",
                               ui.px((800 + (k - (n - 1) / 2) * 30, r.bottom - 66, 0, 0)).topleft,
                               max(2, round((8 if k == self.page else 5) * ui.scale)))
        ui.icon_button("close", r.right - 52, r.y + 52, self.back, 52)
        y = r.bottom - 104
        if self.page:
            ui.button("Back", (r.x + 50, y, 200, 70), lambda: self.turn(-1), icon="back")
        if self.page < n - 1:
            ui.button("Next", (r.right - 270, y, 220, 70), lambda: self.turn(1), "gold", 32)
        else:
            ui.button("Got it", (r.right - 270, y, 220, 70), self.back, "gold", 32)

    def turn(self, by):
        self.page = max(0, min(len(self.pages()) - 1, self.page + by))

    def key(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.turn(1 if event.key == pygame.K_RIGHT else -1)
            return True

    def cards(self, r, values, w, y=130, gap=14, glow=None):
        """A row of cards in the middle of the dialog. None is face down, "" is an empty place."""
        step = w + gap
        x = 800 - (len(values) * step - gap) / 2
        for k, v in enumerate(values):
            if v != "":
                self.ui.card(v, x + k * step, r.y + y, w, glow)
        return x

    def pages(self):
        ui = self.ui

        def goal(r):
            self.cards(r, [-2, 0, 3, 7, 12], 132, 170, 40)

        def turn(r):
            for cx, label, value, below in (
                    (530, "Take the discard", 4, ["Swap it for one of your cards"]),
                    (1070, "Draw a card", None, ["Swap it for one of your cards, or discard it", "and turn over a face-down card"])):
                ui.text(label, 28, IVORY, (cx, r.y + 134))
                ui.card(value, cx - 57, r.y + 168, 114, "card_glow")
                for k, line in enumerate(below):
                    ui.text(line, 22, MUTED, (cx, r.y + 378 + 30 * k), weight="Medium")
            ui.text("or", 28, MUTED, (800, r.y + 250))

        def column(r):
            grid = [[5, 8, None, 1], [None, 8, 11, 0], [3, 8, None, 4]]
            for y, row in enumerate(grid):
                for x, v in enumerate(row):
                    ui.card(v, 652 + x * 76, r.y + 112 + y * 112, 68, "card_glow" if v == 8 else None)
            ui.text("Three 8s:", 30, GOLD, (1140, r.y + 250))
            ui.text("all gone, 24 points fewer", 22, IVORY, (1140, r.y + 288), weight="Medium")

        def ending(r):
            for k, (name, a, score, badge) in enumerate((("Leo", 2, 8, ""), ("Mia", 1, 11, "ended the round: 11 × 2 = 22"),
                                                         ("You", 0, 15, ""))):
                y = r.y + 140 + k * 96
                ui.piece("score_row", (430, y, 740, 80))
                ui.avatar(a, 486, y + 42, 62)
                ui.text(name, 30, IVORY, (540, y + 40), "midleft")
                ui.text(badge, 22, GOLD, (640, y + 40), "midleft", "Medium")
                ui.text(str(score * 2 if badge else score), 34, GOLD, (1140, y + 40), "midright")

        def controls(r):
            rows = (("Click or drag", "Click a card and then its new place, or drag it there"),
                    ("Tab, arrows, Enter", "Play without a mouse"),
                    ("Space", "Hold it to speed up the computer players"),
                    ("Esc", "Pause, or put the card back"),
                    ("F11", "Full screen on and off"))
            for k, (a, b) in enumerate(rows):
                y = r.y + 124 + k * 66
                ui.piece("score_row", (310, y, 980, 58))
                ui.text(a, 24, GOLD, (340, y + 29), "midleft")
                ui.text(b, 22, IVORY, (610, y + 29), "midleft", "Medium")
        return [
            ("Collect few points", goal, ["Everyone has 12 cards, face down. You start by turning over two of yours.",
                                          "Your cards are your points, from -2 to 12. Low is good.",
                                          "Each round adds to your total. The lowest total wins the game."]),
            ("Your turn", turn, ["Take the open card or draw a hidden one. The card you give away goes on the discard pile.",
                                 "You may swap out a face-down card without looking at it first.",
                                 "The card you take from the discard pile must be used."]),
            ("Three of a kind", column, ["Three equal cards on top of each other leave the game at once.",
                                         "All three must be face up. Rows don't count, only columns.",
                                         "Careful: this also happens with minus cards, and then you lose a bonus."]),
            ("The end of a round", ending, ["When all cards of one player are face up, everybody else has one more turn.",
                                            "Whoever ended the round must have the fewest points alone. If not, their points double.",
                                            f"The game ends when someone reaches {rules.GAME_END} points."]),
            ("Controls", controls, ["", "Places where a card may go glow while it is your turn."]),
        ]


class Pause(Screen):
    overlay = True
    music = None      # keeps what is playing

    def draw(self):
        ui, app = self.ui, self.app
        r = self.panel(520, 560, "Paused")
        x, w = r.x + 80, r.w - 160
        ui.button("Resume", (x, r.y + 116, w, 84), self.back, "gold", 36)
        ui.button("How to play", (x, r.y + 218, w, 70), app.help, size=30)
        ui.button("Settings", (x, r.y + 304, w, 70), app.options, size=30)
        ui.button("Leave game", (x, r.y + 390, w, 70), app.leave_game, "berry", 30)
        app.sound_buttons(r.centerx - 66, r.bottom - 52, 48)


class Question(Screen):
    overlay = True
    music = None

    def __init__(self, app, title, detail, yes, action):
        super().__init__(app)
        self.title, self.detail, self.yes, self.action = title, detail, yes, action

    def draw(self):
        ui = self.ui
        r = self.panel(720, 330)
        ui.text(self.title, 40, GOLD, (r.centerx, r.y + 78), width=640)
        ui.text(self.detail, 24, IVORY, (r.centerx, r.y + 140), weight="Medium", width=640)
        ui.button(self.yes, (r.x + 60, r.bottom - 128, 270, 76), self.action, "berry", 30)
        ui.button("Keep playing", (r.right - 350, r.bottom - 128, 290, 76), self.back, "gold", 30)


class Results(Screen):
    """Scores after a round: the round's points come in, are added to the totals, then the rows find their order."""
    overlay = True
    music = None
    IN, COUNT, MOVE = 500, 800, 450       # ms

    def __init__(self, app, table):
        super().__init__(app)
        self.table = table
        g = self.g = table.game
        self.before = [p.total - p.rounds[-1] for p in g.players]
        n = range(len(g.players))
        self.old = sorted(n, key=lambda i: (self.before[i], i))
        self.new = sorted(n, key=lambda i: (g.players[i].total, i))
        self.ticks = 0
        self.ended = self.cheered = False
        best = min(p.rounds[-1] for p in g.players)
        self.cheer = any(p.rounds[-1] == best and not table.is_bot(i) for i, p in enumerate(g.players))

    @property
    def length(self):
        return self.IN + self.COUNT + self.MOVE + 200

    def press_skips(self):
        """A click anywhere during the counting shows the end of it."""
        if self.age < self.length:
            self.age = self.length
            return True

    def counted(self):
        return max(0, min(1, (self.age - self.IN) / self.COUNT))

    def update(self, ms):
        super().update(ms)
        p = self.counted()
        if 0 < p < 1 and int(p * 10) > self.ticks:
            self.ticks = int(p * 10)
            self.app.sound("score_tick", int(p * 4))
        if p == 1 and not self.ended:
            self.ended = True
            self.app.sound("score_total")
        if self.cheer and not self.cheered and self.age > self.length:
            self.cheered = True
            self.app.sound("round_won")

    def draw(self):
        ui, g, t = self.ui, self.g, self.table
        n, over = len(g.players), g.phase == GAME_OVER
        step = 74 if n > 6 else 82
        r = pygame.Rect(0, 0, 1060, 250 + n * step)
        r.center = 800, 450
        ui.piece("score_panel", r)
        ui.text(f"Round {g.round}", 38, IVORY, (800, r.y + 36))
        for label, x in (("This round", r.x + 590), ("Total", r.right - 60)):
            ui.text(label, 21, MUTED, (x, r.y + 92), "midright", "Medium")
        ui.text(f"The game ends at {rules.GAME_END}", 18, MUTED, (r.x + 640, r.y + 92), "midleft", "Medium")
        p = self.counted()
        slide = ease_out(max(0, min(1, (self.age - self.IN - self.COUNT - 100) / self.MOVE)))
        for i in sorted(range(n), key=lambda i: i == self.new[0]):
            player = g.players[i]
            k = self.old.index(i) + (self.new.index(i) - self.old.index(i)) * slide
            y = r.y + 114 + k * step
            top = i == self.new[0] and p == 1
            ink, dull = (INK, INK) if top else (IVORY, MUTED)
            ui.piece("score_row_active" if top else "score_row", (r.x + 30, y, r.w - 60, step - 8))
            mid = y + (step - 8) / 2
            ui.avatar(t.seats[i]["avatar"], r.x + 80, mid + 2, 56)
            ui.text(player.name, 30, ink, (r.x + 126, mid), "midleft", width=200)
            points = player.rounds[-1]
            if g.doubled and i == g.ender:
                ui.text("×2", 28, ink if top else GOLD, (r.x + 505, mid - 9), "midright", "Black")
                ui.text("not lowest alone", 18, dull, (r.x + 505, mid + 15), "midright", "Medium")
            elif i == g.ender:
                ui.text("ended the round", 18, dull, (r.x + 505, mid), "midright", "Medium")
            shown = self.before[i] + round(points * ease_out(p))
            ui.text(f"{points:+d}" if points else "0", 32, ink, (r.x + 590, mid), "midright")
            # how far it is to the end of the game
            x, w = r.x + 640, 250
            ui.piece("slider_track", (x, mid - 8, w, 16))
            part = max(0, min(1, shown / rules.GAME_END))
            if part > 0.03:
                ui.piece("slider_fill", (x, mid - 8, max(16, w * part), 16))
            ui.text(str(shown), 36, INK if top else GOLD, (r.right - 60, mid), "midright")
        y = r.bottom - 100
        ui.button("See the table", (r.x + 60, y, 300, 72), self.back)
        if over:
            ui.button("See the winner", (r.right - 460, y, 400, 72), lambda: self.app.winner(t), "gold", 32)
        else:
            ui.button(f"Start round {g.round + 1}", (r.right - 460, y, 400, 72), self.next, "gold", 32)

    def back(self):
        self.table.results_open = False
        self.app.pop()

    def next(self):
        self.app.pop()
        self.table.next_round()


class Winner(Screen):
    @property
    def music(self):
        return "fanfare" if self.age < 11_000 else "menu"

    def __init__(self, app, table):
        super().__init__(app)
        self.table = table
        g = self.g = table.game
        self.order = sorted(range(len(g.players)), key=lambda i: (g.players[i].total, i))
        rng = random.Random(4)
        # Each piece keeps its own way of falling, so nothing has to be remembered from frame to frame.
        self.foil = [(k, rng.uniform(-20, W), rng.uniform(0, H + 60), rng.uniform(70, 150), rng.uniform(16, 32),
                      rng.uniform(0, 360), rng.choice((-1, 1)) * rng.uniform(40, 160), rng.uniform(0, 7)) for k in range(90)]
        self.ticks = 0
        self.landed = False
        app.sound("game_won")

    def update(self, ms):
        super().update(ms)
        if not self.landed and self.age > 420:
            self.landed = True
            self.app.sound("place")
        p = self.counted()
        if 0 < p < 1 and int(p * 14) > self.ticks:
            self.ticks = int(p * 14)
            self.app.sound("score_tick", int(p * 4))

    def counted(self):
        return max(0, min(1, (self.age - 700) / 1100))

    def draw(self):
        ui, g, t, less = self.ui, self.g, self.age / 1000, self.app.settings.less_motion
        ui.background("win")
        ui.soft("effects/rays", (318, 330), (860, 860), 0 if less else -t * 9 % 360, 150)
        if not less:
            for k, x, start, speed, size, angle, spin, sway in self.foil:
                y = start - H - 60 + speed * t
                if y > -40:
                    y = (y + 40) % (H + 80) - 40
                    ui.confetti(k, x + 26 * math.sin(t * 1.3 + sway), y, size, angle + spin * t)
        fall = 1 if less else bounce(min(1, self.age / 900))
        ui.image("effects/glow_soft", (68, 130, 500, 500), 60)
        ui.image("effects/card_shadow", (208, 612, 220, 60), 255 * fall)
        w = 430 * 508 / 760
        ui.image("scenes/trophy", (318 - w / 2, 222 - 700 * (1 - fall), w, 430))
        if self.age > 900 or less:
            for k, (x, y, s) in enumerate(((232, 262, 90), (405, 340, 60), (335, 560, 46))):
                p = 0.5 if less else (t - k * 0.7) % 2.1 / 1.4
                if p < 1:
                    ui.sparkle(x, y, s, 255 * math.sin(p * math.pi))
        self.scores()
        ui.button("Play again", (700, 690, 310, 82), lambda: self.app.start(self.table.seats), "gold", 34)
        ui.button("Change players", (1024, 690, 270, 82), self.app.change_players)
        ui.button("Main menu", (1308, 690, 192, 82), self.back, size=26)

    def scores(self):
        ui, g, n = self.ui, self.g, len(self.order)
        ui.piece("score_panel", (700, 90, 800, 560))
        names = [p.name for p in g.winners]
        who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        ui.text(f"{who} {'win' if len(names) > 1 or who == 'You' else 'wins'}!", 40, GOLD, (1100, 125), width=700)
        ui.text("This round", 21, MUTED, (1290, 180), "midright", "Medium")
        ui.text("Total", 21, MUTED, (1456, 180), "midright", "Medium")
        step = min(106, 432 / n)
        h = step - max(5, step * 0.11)
        k = h / 94
        for row, i in enumerate(self.order):
            player = g.players[i]
            y = 200 + row * step
            top = player in g.winners
            place = 1 + sum(p.total < player.total for p in g.players)
            ui.piece("score_row_active" if top else "score_row", (728, y, 744, h))
            mid = y + h / 2
            ui.text(str(place), max(22, 34 * k), INK if top else MUTED, (766, mid))
            ui.avatar(self.table.seats[i]["avatar"], 840, mid + 2, 74 * k if k > 0.6 else 50 * k / 0.5)
            ui.text(player.name, round(max(24, 36 * k)), INK if top else IVORY, (900, mid), "midleft", width=260)
            ui.text(str(player.rounds[-1]), round(max(22, 30 * k)), INK if top else MUTED, (1290, mid), "midright")
            total = round(player.total * ease_out(self.counted()))
            ui.text(str(total), round(max(26, 40 * k)), INK if top else GOLD, (1452, mid), "midright")

    def back(self):
        self.app.to_menu()
