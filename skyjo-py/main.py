"""Skyjo on screen. All rules live in rules.py; this file only draws the game and passes on clicks."""
import random
import sys
from pathlib import Path

import pygame

import ai
from rules import (COLS, DRAWN, FLIP, GAME_OVER, MAX_PLAYERS, MIN_PLAYERS, ROUND_OVER, ROWS, SETUP, TURN, Game)

ASSETS = Path(__file__).parent / "assets"
W, H = 1600, 900        # everything is placed on this canvas, then scaled to the window
BOT_DELAY = 1100        # ms between the steps of a computer turn; hold Space to speed up
SEAT_TYPES = ("person",) + ai.LEVELS

WHITE, BLACK, GREY = (245, 245, 245), (20, 22, 28), (150, 155, 165)
PANEL, GREEN, ORANGE, CYAN, RED = (24, 28, 38), (90, 220, 120), (255, 180, 70), (90, 210, 235), (255, 110, 100)

BOARD = pygame.Rect(90, 380, 430, 470)      # the big board
HELD = pygame.Rect(620, 510, 100, 150)
DISCARD = pygame.Rect(790, 510, 100, 150)
DRAW = pygame.Rect(960, 510, 100, 150)
BUTTON = pygame.Rect(700, 796, 280, 60)
SCORES = pygame.Rect(1170, 380, 400, 480)


class App:
    def __init__(self, seats=None, seed=None, size=None):
        pygame.init()
        pygame.display.set_caption("Skyjo")
        if size is None:
            desk_w, desk_h = pygame.display.get_desktop_sizes()[0]
            scale = min(desk_w * 0.9 / W, desk_h * 0.85 / H, 1)
            size = int(W * scale), int(H * scale)
        self.window = pygame.display.set_mode(size, pygame.RESIZABLE)
        self.windowed = None                      # window size to go back to from full screen
        self.faces = {v: pygame.image.load(ASSETS / f"image{v + 2}.png").convert_alpha() for v in range(-2, 13)}
        self.back = pygame.image.load(ASSETS / "image15.png").convert_alpha()
        self.table = pygame.image.load(ASSETS / "back.jpg").convert()
        self.cache = {}
        self.cache_size = None
        self.fonts = {}
        self.rng = random.Random(seed)
        self.seats = list(seats or ["person", "medium"])
        self.game = None
        self.running = True
        self.dragging = None                      # "held" or "discard"
        self.buttons = []
        self.ignore_until = 0                     # presses before this time (ms) do nothing
        if seats:
            self.start()

    # --- game flow ---

    def start(self):
        count = {}
        names = []
        for s in self.seats:
            kind = "Player" if s == "person" else "Computer"
            count[kind] = count.get(kind, 0) + 1
            names.append(f"{kind} {count[kind]}")
        self.game = Game(names, self.rng)
        people = [i for i, s in enumerate(self.seats) if s == "person"]
        self.viewer = people[0] if people else 0  # whose board is the big one
        self.dragging = None
        self.show_scores = False
        self.wait = BOT_DELAY
        self.seen_events = 0
        self.news = ""
        self.changed = None                       # (player, cells) to outline after a move
        self.hint = ""

    def is_bot(self, i):
        return self.seats[i] != "person"

    @property
    def playing(self):
        return self.game.phase not in (ROUND_OVER, GAME_OVER)

    @property
    def my_turn(self):
        return self.playing and self.viewer == self.game.current and not self.is_bot(self.viewer)

    @property
    def handover(self):
        """Another person is next: they press the button before the big board changes."""
        return self.playing and not self.is_bot(self.game.current) and self.viewer != self.game.current

    def move(self, name, *args):
        getattr(self.game, name)(*args)
        self.hint = ""
        self.wait = BOT_DELAY
        self.read_events()

    def read_events(self):
        last, shuffled = None, ""  # who the message is about so far
        for kind, who, *rest in self.game.events[self.seen_events:]:
            name = self.game.players[who].name
            if kind == "reveal":
                self.news, self.changed = f"{name} turned over a {rest[1]}", (who, [rest[0]])
            elif kind == "swap":
                self.news, self.changed = f"{name} placed a {rest[1]} and threw away a {rest[2]}", (who, [rest[0]])
            elif kind == "draw":
                self.news, self.changed = f"{shuffled}{name} drew a {rest[0]}", None
            elif kind == "take":
                self.news, self.changed = f"{name} took the {rest[0]} from the discard pile", None
            elif kind == "discard":
                self.news = f"{name} threw away the {rest[0]}"
            elif kind == "column":
                # In the final reveal, columns of players who did not make this move can clear too.
                self.news += f"{' and' if who == last else f'. {name}'} cleared a column of {rest[1]}s"
                self.changed = who, list(range(rest[0], ROWS * COLS, COLS))
            elif kind == "ending":
                self.news += ". Last turns!"
            elif kind == "reshuffle":
                shuffled = "The discards were shuffled into a new draw pile. "
            elif kind == "start":
                self.news = f"{name} starts the round"
            elif kind == "scored":
                self.changed = None
            last = who
        self.seen_events = len(self.game.events)

    def update(self, ms):
        """Let a computer player do one step whenever the pause is over."""
        if not self.game or not self.playing or not self.is_bot(self.game.current):
            return
        self.wait -= ms * (6 if pygame.key.get_pressed()[pygame.K_SPACE] else 1)
        if self.wait <= 0:
            who = self.game.current
            name, *args = ai.choose(self.game.view(who), self.seats[who], self.rng)
            self.move(name, *args)

    def next_round(self):
        self.game.next_round()
        self.show_scores = False
        self.seen_events, self.news, self.changed, self.wait = 0, "", None, BOT_DELAY

    def message(self):
        g = self.game
        name = g.players[g.current].name
        if g.phase == GAME_OVER:
            return "Game over!"
        if g.phase == ROUND_OVER:
            return f"Round {g.round} is over. All cards are shown."
        if self.handover:
            return f"{name} is next. Press the button when ready."
        if self.is_bot(g.current):
            return f"{name} is playing..."
        last = "LAST TURN! " if g.ender is not None else ""
        if g.phase == SETUP:
            left = 2 - sum(c.up for c in g.players[g.current].grid)
            return f"{name}: click {left} card{'s' * (left > 1)} to turn over"
        return f"{name}: {last}" + {
            TURN: "click the draw pile, or drag the discard onto one of your cards",
            DRAWN: "drag the card onto your board, or onto the discard pile",
            FLIP: "click a face-down card to turn it over",
        }[g.phase]

    # --- input: positions are window pixels, compared with the rectangles as drawn ---

    def hit(self, rect, pos):
        self.fit()
        return self.px(rect).collidepoint(pos)

    def spot(self, pos):
        """What is under the mouse: a card number, "draw", "discard", "held" or None."""
        for i, r in enumerate(self.cells(self.viewer)):
            if self.hit(r, pos) and self.game.players[self.viewer].grid[i]:
                return i
        return next((n for n, r in (("draw", DRAW), ("discard", DISCARD), ("held", HELD)) if self.hit(r, pos)), None)

    def press(self, pos):
        # A second press, such as a finger on a touchscreen, or the second half of a double click on "Change players".
        if self.dragging or pygame.time.get_ticks() < self.ignore_until:
            return
        for rect, action in reversed(self.buttons):
            if self.hit(rect, pos):
                self.buttons = []  # gone until the next draw, so a double click cannot press it again
                return action()
        if not self.game or not self.my_turn:
            return
        g, spot = self.game, self.spot(pos)
        if g.phase == TURN and spot == "draw":
            self.move("draw")
            self.dragging = "held"
        elif g.phase == TURN and spot == "discard":
            self.dragging = "discard"
        elif g.phase == DRAWN and spot == "held":
            self.dragging = "held"
        elif g.phase == DRAWN and spot == "discard":
            self.move("discard")
        elif g.phase == DRAWN and isinstance(spot, int):
            self.move("swap", spot)
        elif g.phase in (SETUP, FLIP) and isinstance(spot, int):
            if g.players[g.current].grid[spot].up:
                self.hint = "That card is already face up. Pick a face-down one."
            else:
                self.move("reveal", spot)

    def release(self, pos):
        dragging, self.dragging = self.dragging, None
        if not dragging or not self.my_turn:
            return
        spot = self.spot(pos)
        if dragging == "discard":  # nothing has happened yet, so a missed drop changes nothing
            if isinstance(spot, int):
                self.move("take")
                self.move("swap", spot)
            else:
                self.hint = "Drop the discard on one of your cards to swap it."
        elif isinstance(spot, int):
            self.move("swap", spot)
        elif spot == "discard":
            self.move("discard")

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.press(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.game:
            self.release(event.pos)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            self.toggle_fullscreen()

    def toggle_fullscreen(self):
        # Not pygame's own toggle: from a small window that switches the monitor to a low resolution.
        if self.windowed:
            self.window, self.windowed = pygame.display.set_mode(self.windowed, pygame.RESIZABLE), None
        else:
            self.windowed = self.window.get_size()
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)

    # --- drawing helpers: canvas coordinates in, window pixels out ---

    def fit(self):
        w, h = self.window.get_size()
        if (w, h) != self.cache_size:  # images scaled for another window size
            self.cache.clear()
            self.cache_size = w, h
        self.scale = max(min(w / W, h / H), 0.1)
        self.offset = (w - W * self.scale) / 2, (h - H * self.scale) / 2

    def to_canvas(self, pos):
        self.fit()
        return (pos[0] - self.offset[0]) / self.scale, (pos[1] - self.offset[1]) / self.scale

    def px(self, r):
        s, (ox, oy) = self.scale, self.offset
        return pygame.Rect(round(r[0] * s + ox), round(r[1] * s + oy), round(r[2] * s), round(r[3] * s))

    def box(self, rect, color, line=0, radius=8):
        pygame.draw.rect(self.window, color, self.px(rect), max(1, round(line * self.scale)) if line else 0,
                         round(radius * self.scale))

    def image(self, img, rect):
        r = self.px(rect)
        key = id(img), r.size
        if key not in self.cache:
            self.cache[key] = pygame.transform.smoothscale(img, r.size)
        self.window.blit(self.cache[key], r)

    def text(self, text, size, color, pos, anchor="topleft", width=None):
        """One line of text, made smaller if it is wider than `width`."""
        while True:
            real = max(8, round(size * self.scale))
            if real not in self.fonts:
                self.fonts[real] = pygame.font.Font(None, real)
            font = self.fonts[real]
            if not width or real == 8 or font.size(text)[0] <= width * self.scale:
                break
            size -= 1
        img = font.render(text, True, color)
        self.window.blit(img, img.get_rect(**{anchor: self.px((*pos, 0, 0)).topleft}))

    def button(self, rect, label, action, color=CYAN, size=30):
        rect = pygame.Rect(rect)
        over = self.hit(rect, pygame.mouse.get_pos())
        self.box(rect, tuple(min(255, c + 25) for c in color) if over else color)
        self.text(label, size, BLACK, rect.center, "center", rect.w - 12)
        self.buttons.append((rect, action))

    # --- drawing ---

    def cells(self, who):
        """The 12 card places of a player's board."""
        if who == self.viewer:
            x, y, w = BOARD.x, BOARD.y, 100
        else:
            others = [i for i in range(len(self.seats)) if i != self.viewer]
            slot = (W - 20) / len(others)
            w = min(56, (slot - 30) / 4.3)
            x = 10 + slot * others.index(who) + (slot - w * 4.3) / 2
            y = 62
        h, gap = w * 1.5, w * 0.1
        return [pygame.Rect(round(x + (i % COLS) * (w + gap)), round(y + (i // COLS) * (h + gap)), round(w), round(h))
                for i in range(ROWS * COLS)]

    def draw_board(self, who):
        g, p, cells = self.game, self.game.players[who], self.cells(who)
        big = who == self.viewer
        area = cells[0].unionall(cells)
        active = self.playing and who == g.current
        self.box(area.inflate(20, 20).move(0, 0), PANEL)
        if active:
            self.box(area.inflate(20, 20), GREEN, 4)
        last = " (out)" if g.ender == who and self.playing else ""
        self.box((area.x - 10, area.y - 44, area.w + 20, 36), PANEL)
        self.text(p.name + last, 32 if big else 26, GREEN if active else ORANGE, (area.centerx, area.top - 26),
                  "center", area.w + 20)
        for i, (card, r) in enumerate(zip(p.grid, cells)):
            if card:
                self.image(self.faces[card.value] if card.up else self.back, r)
            if self.changed and self.changed[0] == who and i in self.changed[1]:
                self.box(r.inflate(4, 4), CYAN, 4)

    def draw_piles(self):
        g = self.game
        self.box((580, 440, 520, 270), PANEL)
        if g.draw_pile:
            self.image(self.back, DRAW)
        top = g.discard_pile[:-1] if self.dragging == "discard" else g.discard_pile
        for rect in [DISCARD] + [HELD] * (g.held is not None):
            self.box(rect, GREY, 2)
        if top:
            self.image(self.faces[top[-1]], DISCARD)
        if g.held is not None and self.dragging != "held":
            self.image(self.faces[g.held], HELD)
        for rect, label in ((DRAW, f"Draw ({len(g.draw_pile)})"), (DISCARD, "Discard"), (HELD, "In hand")):
            if rect is not HELD or g.held is not None:
                self.text(label, 24, WHITE, (rect.centerx, 675), "midtop")
        if self.my_turn:
            for rect in {TURN: (DRAW, DISCARD), DRAWN: (DISCARD,)}.get(g.phase, ()):
                self.box(rect.inflate(8, 8), GREEN, 4)
        self.text(f"Round {g.round}", 34, GREEN, (840, 455), "midtop")

    def draw_scores(self):
        g = self.game
        self.box(SCORES, PANEL)
        x, y = SCORES.topleft
        self.text("Now", 24, GREY, (x + 290, y + 16), "topright")
        self.text("Total", 24, GREY, (x + 380, y + 16), "topright")
        for i, p in enumerate(g.players):
            row = y + 56 + i * 52
            color = GREEN if self.playing and i == g.current else WHITE
            self.text(p.name, 30, color, (x + 20, row), width=195)
            self.text(str(p.visible), 30, color, (x + 290, row), "topright")
            self.text(str(p.total), 30, ORANGE, (x + 380, row), "topright")

    def draw_results(self):
        g, over = self.game, self.game.phase == GAME_OVER
        rows = len(g.players)
        panel = pygame.Rect(0, 0, 900, 260 + rows * 50)
        panel.center = W // 2, H // 2
        self.box(panel, PANEL, radius=16)
        self.box(panel, CYAN, 3, 16)
        title = f"Round {g.round} scores"
        if over:
            title = " and ".join(p.name for p in g.winners) + (" win!" if len(g.winners) > 1 else " wins!")
        self.text(title, 52, GREEN, (panel.centerx, panel.y + 24), "midtop", panel.w - 60)
        x = panel.x
        for label, right in (("This round", 540), ("Total", 830)):
            self.text(label, 26, GREY, (x + right, panel.y + 90), "topright")
        for i, p in enumerate(sorted(g.players, key=lambda p: p.total)):
            y = panel.y + 124 + i * 50
            color = GREEN if over and p in g.winners else WHITE
            self.text(p.name, 34, color, (x + 60, y))
            self.text(str(p.rounds[-1]), 34, color, (x + 540, y), "topright")
            if g.doubled and p is g.players[g.ender]:
                self.text("doubled!", 26, RED, (x + 560, y + 4))
            self.text(str(p.total), 34, color, (x + 830, y), "topright")
        y = panel.bottom - 84
        self.button((panel.centerx - 340, y, 200, 56), "Show cards", lambda: setattr(self, "show_scores", False), GREY)
        if over:
            self.button((panel.centerx - 100, y, 200, 56), "Play again", self.start, GREEN)
            self.button((panel.centerx + 140, y, 200, 56), "Change players", self.leave, ORANGE)
        else:
            self.button((panel.centerx - 100, y, 440, 56), f"Start round {g.round + 1}", self.next_round, GREEN)

    def leave(self):
        self.game = None
        self.ignore_until = pygame.time.get_ticks() + 500  # "Remove player" can appear right under the mouse

    def draw_game(self):
        for i in range(len(self.seats)):
            self.draw_board(i)
        self.draw_piles()
        self.draw_scores()
        self.box((535, 718, 610, 62), PANEL)
        self.text(self.message(), 34, WHITE, (840, 725), "midtop", 590)
        self.text(self.hint or self.news, 26, RED if self.hint else CYAN, (840, 754), "midtop", 590)
        if self.handover:
            g = self.game
            self.button(BUTTON, f"{g.players[g.current].name}'s turn", lambda: setattr(self, "viewer", g.current))
        elif not self.playing:
            self.button(BUTTON, "Show scores", lambda: setattr(self, "show_scores", True), ORANGE)
        elif self.is_bot(self.game.current):
            self.box((720, 796, 240, 36), PANEL)
            self.text("Hold Space to speed up", 24, GREY, (840, 814), "center")
        if self.dragging:
            value = self.game.held if self.dragging == "held" else self.game.discard_pile[-1]
            x, y = self.to_canvas(pygame.mouse.get_pos())
            self.image(self.faces[value], (x - 50, y - 75, 100, 150))
        if self.show_scores and not self.playing:
            self.draw_results()

    def draw_setup(self):
        panel = pygame.Rect(350, 60, 900, 780)
        self.box(panel, PANEL, radius=16)
        self.text("Skyjo", 80, GREEN, (W // 2, 90), "midtop")
        self.text("Who is playing? Click a seat to change it.", 30, WHITE, (W // 2, 160), "midtop")
        colors = {"person": GREEN, "easy": CYAN, "medium": ORANGE, "hard": RED}
        for i, s in enumerate(self.seats):
            y = 206 + i * 58
            self.text(f"Seat {i + 1}", 32, WHITE, (520, y + 24), "midleft")
            label = "Person" if s == "person" else f"Computer: {s}"
            self.button((680, y, 400, 48), label, lambda i=i, s=s: self.seats.__setitem__(
                i, SEAT_TYPES[(SEAT_TYPES.index(s) + 1) % len(SEAT_TYPES)]), colors[s])
        if len(self.seats) < MAX_PLAYERS:
            self.button((520, 684, 270, 48), "Add player", lambda: self.seats.append("medium"), GREY)
        if len(self.seats) > MIN_PLAYERS:
            self.button((810, 684, 270, 48), "Remove player", self.seats.pop, GREY)
        self.button((520, 750, 560, 66), "Start game", self.start, GREEN, 40)

    def draw(self):
        self.fit()
        self.buttons = []
        self.window.fill(BLACK)
        self.image(self.table, (0, 0, W, H))
        if self.game:
            self.draw_game()
        else:
            self.draw_setup()

    def run(self):
        clock = pygame.time.Clock()
        while self.running:
            ms = clock.tick(60)
            for event in pygame.event.get():
                self.handle(event)
            self.update(ms)
            self.draw()
            pygame.display.flip()
        pygame.quit()


if __name__ == "__main__":
    App().run()
    sys.exit()
