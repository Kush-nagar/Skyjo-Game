"""The game table. rules.Game changes at once; `shown` is what the player sees and follows through animations."""
import math
import random
from dataclasses import dataclass, field

import pygame

import ai
from rules import COLS, DRAWN, FLIP, GAME_OVER, ROUND_OVER, ROWS, SETUP, TURN, Game
from ui import GOLD, INK, IVORY, MUTED, H, W, ease_back, ease_in, ease_out

CELLS = range(ROWS * COLS)
PLATE = 44                 # height of a name plate
SMALL, BIG = 62, 88        # card widths
PACE = {"slow": 0.65, "normal": 1.0, "fast": 2.2}
PICKED = "picked"          # shown phase: the discard is in your hand, but you may still put it back


def size_of(w):
    """Width and height of a board, its padding and the gap between cards."""
    gap, pad = round(w * 0.08), round(w * 0.13)
    return 4 * w + 3 * gap + 2 * pad, round(4.5 * w) + 2 * gap + 2 * pad, pad, gap


@dataclass
class Anim:
    start: float
    length: float
    begin: object = None
    end: object = None
    draw: object = None       # draw(progress 0 to 1)
    begun: bool = False


@dataclass
class Drag:
    value: int
    home: str                 # "held" or "discard": where it goes back to
    press: tuple              # canvas position of the press
    pos: tuple
    moved: bool = False
    since: float = 0          # clock when it left its place
    origin: tuple = ()        # x, y, w at that time
    flip: bool = False        # it was still face down


@dataclass
class Shown:
    grids: list
    discard: list = field(default_factory=list)
    held: int | None = None
    pile: int = 150
    current: int = 0
    phase: str = "deal"
    ender: int | None = None
    totals: list = field(default_factory=list)
    news: str = ""
    news_by: int | None = None
    pick: str = ""            # pile a computer player is about to take from
    changed: tuple = ()       # (player, cells, clock)


class Table:
    scene = "table"

    def __init__(self, app, seats, rng=None):
        self.app, self.seats = app, seats
        self.rng = rng or random.Random()
        self.game = Game([s["name"] for s in seats], self.rng)
        people = [i for i in range(len(seats)) if not self.is_bot(i)]
        self.viewer = people[0] if people else 0     # whose board is the big one, with up to 4 players
        self.layout()
        self.clock = 0.0
        self.plan = []
        self.new_round()

    def new_round(self):
        g = self.game
        self.shown = Shown([[None] * 12 for _ in g.players], totals=[p.total for p in g.players])
        self.seen = 0
        self.free = self.clock
        self.drag = None
        self.lifted = False       # the discard is already in hand or on the pointer, though the game doesn't know yet
        self.picked_at = 0
        self.handover = self.done = self.results_open = False
        self.wait = 0
        self.hint, self.hint_until = "", 0
        self.lift = {}            # hovered place -> 0 to 1
        self.skip_from = None     # from then on a click skips to the end of the animations
        self.deal()

    # --- who is who ---

    def is_bot(self, i):
        return self.seats[i]["kind"] != "person"

    def name(self, i):
        return self.seats[i]["name"]

    @property
    def rotates(self):
        """Up to 4 players: the one to move sits at the big board."""
        return len(self.seats) <= 4

    @property
    def playing(self):
        return self.game.phase not in (ROUND_OVER, GAME_OVER)

    @property
    def mine(self):
        """A person may act now."""
        return self.playing and not self.is_bot(self.game.current) and not self.handover

    @property
    def less(self):
        return self.app.settings.less_motion

    @property
    def music(self):
        return "tense" if self.shown.ender is not None and not self.done else f"game_{2 - self.game.round % 2}"

    # --- places ---

    def layout(self):
        n = len(self.seats)
        self.places = []          # per seat: centre x, top, card width
        if n <= 4:
            others = [(self.viewer + k) % n for k in range(1, n)]
            xs = {1: (800,), 2: (500, 1100), 3: (330, 800, 1270)}[n - 1]
            for i in range(n):
                self.places.append((800, 404, BIG) if i == self.viewer else (xs[others.index(i)], 18, SMALL))
        else:
            top = (n + 1) // 2
            for i in range(n):
                row, k, y = (top, i, 16) if i < top else (n - top, i - top, 532)
                self.places.append((800 + (k - (row - 1) / 2) * 396, y, SMALL))
        # x, y and width of the piles
        self.piles = ({"draw": (62, 562, 140), "held": (234, 562, 140), "discard": (406, 562, 140)} if n <= 4 else
                      {"draw": (640, 371, 98), "held": (752, 371, 98), "discard": (864, 371, 98)})

    def board(self, who):
        cx, top, w = self.places[who]
        bw, bh, _, _ = size_of(w)
        return pygame.Rect(round(cx - bw / 2), top + PLATE - 2, bw, bh)

    def place(self, where):
        """x, y and width of a card: "draw", "held", "discard", a (player, cell) pair, or numbers as they are."""
        if isinstance(where, str):
            x, y, w = self.piles[where]
            return (x, y - (16 if self.rotates else 4), w) if where == "held" else (x, y, w)
        if len(where) == 3:
            return where
        who, i = where
        w = self.places[who][2]
        _, _, pad, gap = size_of(w)
        b = self.board(who)
        return b.x + pad + i % COLS * (w + gap), b.y + pad + i // COLS * (w * 1.5 + gap), w

    def rect(self, where):
        x, y, w = self.place(where)
        return pygame.Rect(round(x), round(y), round(w), round(w * 1.5))

    # --- animations: a list with times on the table's own clock ---

    def add(self, at, length, begin=None, end=None, draw=None):
        self.plan.append(Anim(at, length, begin, end, draw))
        self.free = max(self.free, at + length)

    def advance(self, to):
        """Move the clock, starting and ending animations in the right order."""
        while self.plan:
            due = min(self.plan, key=lambda a: (a.start + a.length, 0) if a.begun else (a.start, 1))
            when = due.start + due.length if due.begun else due.start
            if when > to:
                break
            self.clock = max(self.clock, when)
            if due.begun:
                self.plan.remove(due)
                if due.end:
                    due.end()
            else:
                due.begun = True
                if due.begin:
                    due.begin()
        self.clock = max(self.clock, to)
        if not self.plan:
            self.skip_from = None

    def finish(self):
        """Jump to the end of everything that is moving."""
        self.app.audio_off = True
        while self.plan:
            self.advance(max(a.start + a.length for a in self.plan))
        self.app.audio_off = False

    def sound(self, name):
        return lambda: self.app.sound(name)

    def fly(self, at, length, value, src, dst, up=(True, True), begin=None, end=None, ease=ease_out, glow=None, arc=26):
        """One card from src to dst. up: face up at the start and at the end; if they differ it turns over on the way."""
        if self.less:
            length, arc = length * 0.6, 0

        def draw(p):
            (x0, y0, w0), (x1, y1, w1) = self.place(src), self.place(dst)
            q = ease(p)
            w = w0 + (w1 - w0) * q
            face, squeeze = up[0], 1.0
            if up[0] != up[1]:
                squeeze = max(0.02, abs(math.cos(p * math.pi)))
                face = up[p >= 0.5]
            zoom = 1 if self.less else 1 + 0.08 * math.sin(p * math.pi)
            y = y0 + (y1 - y0) * q - arc * math.sin(q * math.pi)
            self.app.ui.card(value if face else None, x0 + (x1 - x0) * q, y, w, glow, squeeze=squeeze, zoom=zoom, keep=False)
        self.add(at, length, begin, end, draw)

    def deal(self):
        g, s = self.game, self.shown
        n, t = len(g.players), self.clock
        self.banner(t, f"Round {g.round}", "Lowest total wins" if g.round == 1 else
                    f"{self.name(g.starter)} ended the last round and {'start' if self.name(g.starter) == 'You' else 'starts'}", 1100)
        t += 850
        s.pile, s.phase = 150, "deal"
        gap = max(28, 60 - n * 4)
        for k in range(12 * n):
            who, i = k % n, k // n
            value = g.players[who].grid[i].value

            def begin():
                s.pile -= 1
                self.app.sound("deal")

            def end(who=who, i=i, value=value):
                s.grids[who][i] = [value, False]
            if self.less:
                self.add(t, 0, begin if k < 2 else lambda: setattr(s, "pile", s.pile - 1), end)
            else:
                self.fly(t + k * gap, 220, value, "draw", (who, i), (False, False), begin, end, arc=0)
        first = g.discard_pile[-1]
        self.fly(self.free + 60, 320, first, "draw", "discard", (False, True),
                 lambda: (setattr(s, "pile", s.pile - 1), self.app.sound("flip")), lambda: s.discard.append(first))
        self.add(self.free, 0, end=self.sync)
        self.skip_from = self.app.now + 250

    def sync(self):
        """The animations have caught up with the game."""
        g, s = self.game, self.shown
        s.phase, s.ender, s.pick, s.pile = g.phase, g.ender, "", len(g.draw_pile)
        turned, s.current = s.current != g.current, g.current
        self.wait = {SETUP: 260, FLIP: 420}.get(g.phase, 560)
        if self.playing and not self.is_bot(g.current):
            if self.rotates and self.viewer != g.current:
                self.handover = True
                self.app.sound("dialog_open")
            elif turned or g.phase == TURN:
                self.app.sound("your_turn")

    def banner(self, at, title, detail, length=1500):
        def draw(p):
            ui, t = self.app.ui, p * length
            show = 1 if self.less else ease_out(min(1, t / 220))
            alpha = 255 * min(1, t / 160, (length - t) / 220)
            half = 84 * show
            ui.piece("message_bar", (-60, 450 - half, W + 120, half * 2), alpha)
            ui.text(title, 72, GOLD, (800, 432), weight="Black", alpha=alpha,
                    zoom=1 if self.less else 1.25 - 0.25 * ease_out(min(1, t / 260)))
            ui.text(detail, 28, IVORY, (800, 494), weight="Medium", alpha=alpha, width=1300)
        self.add(at, length, draw=draw)

    def animate(self, origin=None):
        """Plan the animations for everything that has happened in the game since the last call.
        origin: where the card in hand is right now, if it was dropped."""
        g, s = self.game, self.shown
        events, self.seen = g.events[self.seen:], len(g.events)
        t = self.clock if not self.plan else max(self.clock, self.free)
        over = any(e[0] == "scored" for e in events)
        ahead = [[c and c[1] for c in row] for row in s.grids]    # face up once these animations are done
        columns = []
        shuffled = ""
        for kind, who, *rest in events:
            name = self.name(who)
            if kind == "reveal":
                i, v = rest
                self.turn_over(t, who, i, f"{name} turned over a {v}")
                ahead[who][i] = True
                t += 300
            elif kind == "reshuffle":
                shuffled = "The discards were shuffled. "
                self.reshuffle(t)
                t = self.free
            elif kind == "draw":
                v, = rest
                self.fly(t, 260, v, "draw", "held", (False, True), lambda: (setattr(s, "pile", s.pile - 1),
                         self.app.sound("draw")), lambda v=v: setattr(s, "held", v), glow="card_glow")
                self.say(t, f"{shuffled}{name} drew a {v}", who)
                t += 280
            elif kind == "take":
                v, = rest
                self.say(t, f"{name} took the {v} from the discard pile", who)
                if self.lifted:
                    self.lifted = False
                    continue
                self.fly(t, 260, v, "discard", "held", begin=lambda: (s.discard.pop(), self.app.sound("pickup")),
                         end=lambda v=v: setattr(s, "held", v), glow="card_glow")
                t += 280
            elif kind == "swap":
                t = self.swap(t, who, *rest, origin, f"{name} placed a {rest[1]} and threw away a {rest[2]}")
                ahead[who][rest[0]] = True
            elif kind == "discard":
                v, = rest
                self.say(t, f"{name} threw away the {v}", who)
                self.fly(t, 240, v, origin or "held", "discard",
                         begin=lambda: (setattr(s, "held", None), self.app.sound("discard")),
                         end=lambda v=v: s.discard.append(v))
                t += 240
            elif kind == "column":
                if all(ahead[who][i] for i in range(rest[0], ROWS * COLS, COLS)):
                    t = self.clear(t + 60, who, *rest)
                    for i in range(rest[0], ROWS * COLS, COLS):
                        ahead[who][i] = None
                else:
                    columns.append((who, *rest))    # comes up in the final reveal
            elif kind == "ending":
                other = "Everybody else has" if len(self.seats) > 2 else f"{self.name(1 - who)} {'have' if self.name(1 - who) == 'You' else 'has'}"
                self.add(t, 0, lambda who=who: (setattr(s, "ender", who), self.app.sound("round_ending")))
                self.banner(t, "Last turns!", f"All of {'your' if name == 'You' else name + chr(39) + 's'} cards are face up. {other} one more turn.")
                self.skip_from = self.app.now + 400
                t = self.free
            elif kind == "start" and g.round == 1:
                self.say(t, f"{name} had the highest pair and {'go' if name == 'You' else 'goes'} first", who)
        if over:
            t = self.reveal_all(max(t, self.free) + 350, ahead, columns)
            self.skip_from = self.app.now + 400
        self.add(max(t, self.free), 0, end=self.sync)
        if over:
            self.add(self.free, 1100, end=self.round_done)

    def say(self, at, news, who=None):
        self.add(at, 0, lambda: self.tell(news, who))

    def tell(self, news, who=None):
        self.shown.news, self.shown.news_by = news, who

    def turn_over(self, t, who, i, news=None):
        """A card is turned face up in its place."""
        s = self.shown

        def begin():
            s.grids[who][i][1] = None                 # in the air: not drawn by the board
            self.app.sound("flip")
            if news:
                self.tell(news, who)

        def end():
            s.grids[who][i][1] = True
            if news:
                s.changed = who, (i,), self.clock
        value = s.grids[who][i][0]
        self.fly(t, 260, value, (who, i), (who, i), (False, True), begin, end, arc=8)

    def swap(self, t, who, i, new, old, origin, news):
        s = self.shown
        was_up = s.grids[who][i][1]

        def begin():
            s.held = None
            self.tell(news, who)
            s.grids[who][i] = None
            self.app.sound("pickup")

        def land():
            s.grids[who][i] = [new, True]
            s.changed = who, (i,), self.clock
            self.app.sound("place")
        length = 200 if origin else 320
        self.add(t, 0, begin)
        self.fly(t + 60, 340, old, (who, i), "discard", (was_up, True), self.sound("discard"),
                 lambda: s.discard.append(old))
        self.fly(t, length, new, origin or "held", (who, i), end=land)
        return self.free

    def clear(self, t, who, col, value):
        """Three of a kind: they light up, then fly to the discard pile."""
        s, cells = self.shown, range(col, ROWS * COLS, COLS)
        rng = random.Random(col)
        dots = [(rng.uniform(-0.2, 1.2), rng.uniform(0, 3), rng.uniform(0, 0.5)) for _ in range(9)]

        def light(p):
            ui = self.app.ui
            x, y, w = self.place((who, col))
            on = math.sin(min(1, p * 1.6) * math.pi / 2)
            ui.image("effects/glow_soft", (x - w * 1.4, y - w * 0.7, w * 3.8, w * 6), 190 * on)
            for i in cells:
                ui.card(value, *self.place((who, i)), glow="card_glow", glow_alpha=255 * on)
            for dx, dy, start in dots:
                q = (p - start) * 2
                if 0 < q < 1 and not self.less:
                    ui.sparkle(x + dx * w, y + dy * w * 1.55, w * 0.9 * math.sin(q * math.pi))
            up, b = y - 26 - 10 * on, self.board(who)
            mid = max(b.x + 130, min(b.right - 130, x + w / 2))
            ui.piece("message_bar", (mid - 130, up - 26, 260, 52), 255 * on)
            ui.text("Three of a kind!", 29, GOLD, (mid, up), weight="Black", alpha=255 * on)

        def begin():
            self.app.sound("column_clear")
            s.changed = ()
            self.tell(f"{self.name(who)} cleared a column of {value}s", who)
        self.add(t, 620, begin, draw=light)
        for k, i in enumerate(cells):
            self.fly(t + 620 + 60 * k, 340, value, (who, i), "discard", begin=lambda i=i: (s.grids[who].__setitem__(i, None),
                     self.app.sound("discard")), end=lambda: s.discard.append(value), ease=ease_in)
        return self.free

    def reshuffle(self, t):
        s, left = self.shown, len(self.shown.discard) - 1

        def begin():
            s.discard = s.discard[-1:]
        self.add(t, 0, begin)
        for k in range(6):
            self.fly(t + k * 60, 260, 0, "discard", "draw", (False, False), self.sound("deal"),
                     lambda: setattr(s, "pile", s.pile + left // 6))
        self.add(self.free, 0, lambda: setattr(s, "pile", left))

    def reveal_all(self, t, ahead, columns):
        """End of the round: all hidden cards are turned over, player by player."""
        self.add(t, 0, lambda: (setattr(self.shown, "phase", ROUND_OVER), self.tell("All cards are turned over")))
        n = len(self.seats)
        for who in [(self.game.ender + k) % n for k in range(n)]:
            hidden = [i for i in CELLS if ahead[who][i] is False]
            for i in hidden:
                self.turn_over(t, who, i)
                t += 80
            if hidden:
                t += 260
            for owner, col, value in columns:
                if owner == who:
                    t = self.clear(t, who, col, value)
        return t

    def round_done(self):
        self.done = True
        self.shown.totals = [p.total for p in self.game.players]
        self.show_results()

    def show_results(self):
        self.results_open = True
        self.app.show_results(self)

    # --- what happens over time ---

    def update(self, ms):
        s = self.app.settings
        bot = self.playing and self.is_bot(self.shown.current) and self.shown.phase != "deal"
        rate = PACE[s.speed] if bot else 1
        if bot and pygame.key.get_pressed()[pygame.K_SPACE]:
            rate = 5
        self.advance(self.clock + ms * rate)
        self.hovering(ms)
        g = self.game
        if self.plan or not self.playing or not self.is_bot(g.current):
            return
        self.wait -= ms * rate
        if self.wait <= 0:
            move, *args = ai.choose(g.view(g.current), self.seats[g.current]["kind"], self.rng)
            if move in ("draw", "take"):    # first show which pile it reaches for
                self.add(self.clock, 300, lambda: setattr(self.shown, "pick", "draw" if move == "draw" else "discard"),
                         lambda: setattr(self.shown, "pick", ""))
            getattr(g, move)(*args)
            self.animate()

    def hovering(self, ms):
        over = self.legal(self.app.mouse) if not self.drag and self.app.top is self else None
        for k in set(self.lift) | {over}:
            v = self.lift.get(k, 0) + (ms if k == over else -ms) / 100
            self.lift[k] = min(1, v)
            if v <= 0 or k is None:
                del self.lift[k]

    # --- input ---

    def targets(self):
        """Places that do something when a person clicks or drops there now."""
        if not self.mine or self.plan or self.shown.current != self.game.current:
            return []
        me, phase = self.game.current, self.phase
        grid = [(me, i) for i in CELLS if self.shown.grids[me][i]]
        hidden = [(me, i) for i in CELLS if self.shown.grids[me][i] and not self.shown.grids[me][i][1]]
        return {SETUP: hidden, FLIP: hidden, TURN: ["draw", "discard"], DRAWN: grid + ["discard"],
                PICKED: grid + ["discard"]}[phase]

    @property
    def phase(self):
        """The game's phase, or PICKED while the discard is in hand but not yet used."""
        return PICKED if self.lifted else self.game.phase

    def spot(self, pos):
        """The place under a window position, or None. Where something else is on top, nothing is hit."""
        ui = self.app.ui
        ui.fit()
        for name in ("held", "draw", "discard"):
            if ui.px(self.rect(name)).collidepoint(pos) and (name != "held" or self.shown.held is not None):
                return name
        for who in range(len(self.seats)):
            for i in CELLS:
                if ui.px(self.rect((who, i))).collidepoint(pos):
                    return (who, i) if self.shown.grids[who][i] else None
        return None

    def legal(self, pos):
        spot = self.spot(pos) if pos else None
        return spot if spot in self.targets() else None

    def say_no(self, hint):
        self.hint, self.hint_until = hint, self.app.now + 3500
        self.app.sound("illegal")

    def move(self, name, *args, origin=None):
        getattr(self.game, name)(*args)
        self.hint = ""
        self.animate(origin)

    def press(self, pos):
        if self.drag:       # a second finger
            return
        if self.plan:
            if self.skip_from is not None:
                if self.app.now >= self.skip_from:
                    self.finish()
                return
            if not self.mine or self.shown.current != self.game.current:
                return      # somebody else's move is still being shown
            self.finish()   # your own card is still moving: be quick, then do what was clicked
        if self.mine:
            self.act(self.spot(pos), self.app.ui.to_canvas(pos))

    def act(self, spot, at=None):
        """A person presses on a place. at is the canvas position, or None for the keyboard."""
        g, s, phase = self.game, self.shown, self.phase
        me = g.current
        cell = spot[1] if isinstance(spot, tuple) and spot[0] == me else None
        if isinstance(spot, tuple) and cell is None:
            return self.say_no(f"Those cards belong to {self.name(spot[0])}")
        if phase == TURN and spot == "draw":
            self.move("draw")
            self.grab(g.held, "held", at, flip=True)
        elif phase == TURN and spot == "discard":
            if at:
                self.grab(s.discard[-1], "discard", at)
            else:
                self.pick()
        elif phase == TURN and cell is not None:
            self.say_no("First draw a card or take the discard")
        elif phase in (DRAWN, PICKED) and spot == "held":
            self.grab(s.held, "held", at)
        elif phase in (DRAWN, PICKED) and cell is not None:
            self.put(cell)
        elif phase == DRAWN and spot == "discard":
            self.move("discard")
        elif phase == PICKED and spot == "discard":
            if self.app.now - self.picked_at > 350:   # not the second half of a double click
                self.unpick()
        elif phase in (DRAWN, PICKED) and spot == "draw":
            self.say_no("You already have a card in your hand")
        elif phase in (SETUP, FLIP) and cell is not None:
            if s.grids[me][cell][1]:
                self.say_no("That card is already face up. Pick a face-down one")
            else:
                self.move("reveal", cell)
        elif phase in (SETUP, FLIP) and spot:
            self.say_no("Turn over one of your face-down cards")

    def put(self, cell, origin=None):
        """Place the card in hand; a picked discard is taken only now, because the rules don't allow giving it back."""
        if self.lifted:
            self.game.take()
        self.move("swap", cell, origin=origin)

    def pick(self):
        """Take the discard into the hand. The game is told once it is placed, so it can still be put back."""
        s, v = self.shown, self.shown.discard[-1]
        self.lifted, self.picked_at, self.hint = True, self.app.now, ""
        self.fly(self.clock, 220, v, "discard", "held", begin=lambda: (s.discard.pop(), self.app.sound("pickup")),
                 end=lambda: setattr(s, "held", v), glow="card_glow")

    def unpick(self, origin=None):
        s, v = self.shown, self.shown.held if origin is None else self.drag.value
        self.lifted, self.hint = False, ""

        def begin():
            s.held = None
            self.app.sound("discard")
        self.fly(self.clock, 220, v, origin or "held", "discard", begin=begin, end=lambda: s.discard.append(v))

    def grab(self, value, home, at, flip=False):
        if at:
            self.drag = Drag(value, home, at, at, flip=flip)

    def motion(self, pos):
        d = self.drag
        if not d:
            return
        d.pos = self.app.ui.to_canvas(pos)
        if not d.moved and math.dist(d.pos, d.press) > 8:
            s = self.shown
            d.flip = d.flip and bool(self.plan)
            self.finish()
            self.hint = ""
            d.moved, d.since, d.origin = True, self.clock, self.place("draw" if d.flip else d.home)
            if d.home == "held":
                s.held = None
            else:
                s.discard.pop()
                self.lifted = True
            self.app.sound("pickup")

    def dragged(self):
        """x, y and width of the card on the pointer. It jumps to the pointer within 120 ms."""
        d = self.drag
        w = 104 if self.rotates else 86
        x, y = d.pos[0] - w / 2, d.pos[1] - w * 0.75
        p = ease_out(min(1, (self.clock - d.since) / 120))
        return tuple(a + (b - a) * p for a, b in zip(d.origin, (x, y, w)))

    def drop_spot(self):
        """Where a dragged card would land: under the pointer, or else under its middle."""
        d, ui = self.drag, self.app.ui
        x, y, w = self.dragged()
        for point in (d.pos, (x + w / 2, y + w * 0.75)):
            spot = self.spot(ui.px((*point, 0, 0)).topleft)
            if spot == "discard" or isinstance(spot, tuple) and spot[0] == self.game.current:
                return spot
        return None

    def release(self, pos):
        d = self.drag
        if not d:
            return
        if not d.moved:
            self.drag = None
            if d.home == "discard" and self.game.phase == TURN and not self.lifted:
                self.pick()
            return
        d.pos = self.app.ui.to_canvas(pos)
        spot, origin = self.drop_spot(), self.dragged()
        if isinstance(spot, tuple):
            self.drag = None
            self.put(spot[1], origin)
        elif spot == "discard" and not self.lifted:
            self.drag = None
            self.move("discard", origin=origin)
        elif spot == "discard":
            self.unpick(origin)
            self.drag = None
        else:
            self.say_no("Drop it on one of your cards" + ("" if self.lifted else " or on the discard pile"))
            self.back(origin)

    def back(self, origin):
        """A drop that missed: the card returns to where it came from."""
        d, s = self.drag, self.shown
        self.drag = None
        if d.home == "discard":
            self.lifted = False
        self.fly(self.clock, 260, d.value, origin, d.home, ease=ease_out if self.less else ease_back, arc=0,
                 end=lambda: s.discard.append(d.value) if d.home == "discard" else setattr(s, "held", d.value))

    def cancel(self):
        """Escape, a dialog, or the window lost the mouse. Returns whether there was something to cancel."""
        if self.drag:
            if self.drag.moved:
                self.back(self.dragged())
            self.drag = None
            return True
        if self.lifted and not self.plan:
            self.unpick()
            return True
        return False

    def ready(self):
        self.app.change()
        self.viewer, self.handover = self.game.current, False
        self.layout()
        self.app.sound("your_turn")

    def next_round(self):
        self.app.change()
        self.game.next_round()
        self.new_round()

    # --- drawing ---

    def draw(self):
        ui, s = self.app.ui, self.shown
        ui.background("table")
        targets = self.targets()
        if self.drag and self.drag.moved:
            targets = [t for t in targets if t != "draw"]
        self.over = self.drop_spot() if self.drag and self.drag.moved else None    # where the dragged card would land
        self.raised = {k: v for k, v in self.lift.items() if k in targets}
        for who in range(len(self.seats)):
            self.draw_seat(who, targets)
        self.draw_arrow()
        self.draw_piles(targets)
        self.draw_message()
        self.draw_icons()
        if self.rotates:
            self.draw_scores()
        self.draw_lifted(targets)
        top = [a for a in self.plan if a.begun and a.draw]
        for a in top:
            a.draw(min(1, (self.clock - a.start) / a.length) if a.length else 1)
        if self.drag and self.drag.moved:
            self.draw_dragged()
        if self.handover:
            self.draw_handover()
        elif self.done:
            x = (800, 385) if self.rotates else (800, 444)
            ui.button("Show the scores", (x[0] - 150, x[1] - 34, 300, 68), self.show_results, "gold", 28)
        else:
            for t in targets:       # for playing with the keyboard
                r = self.rect(t)
                ui.widget(("card", t), r, lambda t=t: self.act(t), mouse=False)
                ui.ring(("card", t), r)

    def glow(self, where, targets):
        """Name and strength of the light around a place."""
        s = self.shown
        if where == self.over and not (where == "discard" and self.lifted):
            return "card_glow", 255
        pulse = 200 + 55 * math.sin(self.app.ui.time / 260)
        if where in targets:
            return ("card_glow" if self.phase == TURN else "card_glow_teal"), pulse
        if s.pick == where:
            return "card_glow", 255
        if s.changed and isinstance(where, tuple) and where[0] == s.changed[0] and where[1] in s.changed[1]:
            age = (self.clock - s.changed[2]) / 1800
            if age < 1:
                return "card_glow", 255 * (1 - age * age)
        return None, 0

    def now(self, who):
        return sum(c[0] for c in self.shown.grids[who] if c and c[1])

    def draw_seat(self, who, targets):
        ui, s = self.app.ui, self.shown
        b = self.board(who)
        active = s.current == who and s.phase not in ("deal", ROUND_OVER, GAME_OVER)
        x, top, mid = b.x, b.y - PLATE + 2, b.y - PLATE / 2 + 2
        on = "_active" if active else ""
        ui.piece("board" + on, b)
        ui.piece("player_panel" + on, (x, top, b.w, PLATE))
        ui.avatar(self.seats[who]["avatar"], x + 28, mid, 54)
        now, total = self.now(who), s.totals[who]
        ui.text(self.name(who), 25, INK if active else IVORY, (x + 60, mid), "midleft", width=b.w - 162)
        ui.text(f"{now:+d}" if now else "0", 19, INK if active else MUTED, (x + b.w - 59, mid), "midright")
        ui.piece("score_chip", (x + b.w - 55, top + 6, 49, PLATE - 12))
        ui.text(str(total), 22, GOLD, (x + b.w - 30.5, mid), width=44)
        if s.ender == who:
            ui.image("ui/round_normal", (x + 33, mid + 3, 26, 27))
            ui.image("icons/last_round", (x + 38, mid + 8, 16, 16))
        for i in CELLS:
            c = s.grids[who][i]
            if c and c[1] is not None and (who, i) not in self.raised:
                glow, alpha = self.glow((who, i), targets)
                ui.card(c[0] if c[1] else None, *self.place((who, i)), glow, alpha)

    def draw_lifted(self, targets):
        """Cards under the mouse, on top of their neighbours."""
        for where, p in self.raised.items():
            x, y, w = self.place(where)
            p = 0 if self.less else round(ease_out(p) * 5) / 5
            c = None if where == "draw" else self.shown.discard[-1:] if where == "discard" else self.shown.grids[where[0]][where[1]]
            if c == [] or where == "draw" and not self.shown.pile:
                continue
            value = None if c is None or (isinstance(where, tuple) and not c[1]) else c[0]
            self.app.ui.card(value, x, y - 6 * p, w, *self.glow(where, targets), zoom=1 + 0.04 * p)

    def draw_arrow(self):
        """Points at the player whose turn it is."""
        ui, s = self.app.ui, self.shown
        if s.phase in ("deal", ROUND_OVER, GAME_OVER):
            return
        bob = 0 if self.less else 4 * math.sin(ui.time / 1000 * 2 * math.pi)
        b = self.board(s.current)
        if not self.rotates:
            ui.image("ui/turn_arrow", (b.x - 40 + bob, b.y - PLATE / 2 - 16, 36, 33), turn=90)
        elif s.current == self.viewer:
            ui.image("ui/turn_arrow", (780, 364 + bob, 40, 37))
        else:
            ui.image("ui/turn_arrow", (b.centerx - 20, 368 + bob, 40, 37), turn=180)

    def draw_piles(self, targets):
        ui, s = self.app.ui, self.shown
        big = self.rotates
        for name, empty in (("draw", not s.pile), ("discard", not s.discard)):
            if empty and name in targets:
                x, y, w = self.place(name)
                light, alpha = self.glow(name, targets)
                ui.image(f"effects/{light}", (x - w / 8, y - w / 8, w * 1.25, w * 1.75), alpha)
        for name in ("draw", "discard") + (("held",) if big else ()):
            x, y, w = self.piles[name]
            ui.image("ui/pile_slot", (x, y, w, w * 1.5), 255 if name != "held" else 150)
        if s.pile > 0:
            x, y, w = self.place("draw")
            for k in range(min(3, s.pile // 25), 0, -1):      # the pile gets thinner
                ui.card(None, x + 2 * k, y + 2.5 * k, w)
            if "draw" not in self.raised:
                ui.card(None, x, y, w, *self.glow("draw", targets))
        if s.discard and "discard" not in self.raised:
            ui.card(s.discard[-1], *self.place("discard"), *self.glow("discard", targets))
        if s.held is not None:
            ui.card(s.held, *self.place("held"), "card_glow")
        if big:
            for name, label in (("draw", "Draw"), ("held", "In hand"), ("discard", "Discard")):
                x, y, w = self.piles[name]
                ui.text(label, 25, IVORY if name != "held" or s.held is not None else MUTED, (x + w / 2, 806))
            ui.text(f"{s.pile} left", 19, MUTED, (self.piles["draw"][0] + 70, 834), weight="Medium")
        else:
            ui.text("Draw", 22, IVORY, (628, 432), "midright")
            ui.text(f"{s.pile} left", 18, MUTED, (628, 458), "midright", "Medium")
            ui.text("Discard", 22, IVORY, (974, 444), "midleft")

    def words(self):
        """Title, explanation and the line about what happened last."""
        s, g = self.shown, self.game
        who = self.name(s.current)
        you = who == "You"
        if s.phase == "deal":
            return f"Round {g.round}", "Dealing the cards", ""
        if self.done:
            return f"Round {g.round} is over", "All cards are shown", s.news
        if s.phase in (ROUND_OVER, GAME_OVER):
            return f"Round {g.round} is over", s.news, ""
        title = "Your turn" if you else f"{who}'s turn"
        if s.ender is not None:
            title = "Your last turn" if you else f"{who}'s last turn"
        if self.is_bot(s.current):
            if s.news_by == s.current:
                return title, s.news, "Hold Space to speed up"
            return title, "Choosing two cards" if s.phase == SETUP else "Thinking", s.news
        if (s.phase, s.current) != (g.phase, g.current) and s.news_by == s.current:     # your move is being shown
            return title, s.news, ""
        phase = PICKED if self.lifted else s.phase
        if phase == SETUP:
            left = 2 - sum(bool(c and c[1]) for c in s.grids[s.current])
            return ("Choose two cards" if you else f"{who}: choose two cards",
                    f"Turn over {'two of your cards' if left > 1 else 'one more card'}", s.news)
        if phase == TURN:
            return title, "Draw a card or take the discard", s.news
        value = self.drag.value if self.drag and self.drag.moved else s.held
        if value is None and phase in (DRAWN, PICKED):     # on its way
            return title, s.news, ""
        if phase == DRAWN:
            return (f"{who} drew a {value}",
                    "Swap it for one of your cards, or discard it", "")
        if phase == PICKED:
            return (f"{who} took the {value}",
                    "Swap it for one of your cards, or put it back", "")
        return "Turn over a card", "Choose one of your face-down cards", s.news

    def draw_message(self):
        ui = self.app.ui
        x, y, w, h = (62, 404, 484, 130) if self.rotates else (62, 376, 470, 136)
        ui.piece("message_bar", (x, y, w, h))
        title, detail, last = self.words()
        if self.hint and self.app.now < self.hint_until:
            detail, last = self.hint, ""
        one = not last
        ui.text(title, 32, GOLD, (x + w / 2, y + h * (0.34 if one else 0.25)), width=w - 40)
        ui.text(detail, 21, IVORY, (x + w / 2, y + h * (0.67 if one else 0.54)), weight="Medium", width=w - 28)
        if last:
            ui.text(last, 18, MUTED, (x + w / 2, y + h * 0.79), weight="Medium", width=w - 28)

    def draw_icons(self):
        app = self.app
        x, y = (1178, 832) if self.rotates else (1236, 444)
        if not self.rotates:
            app.ui.text(f"Round {self.game.round}", 28, GOLD, (1128, 444), width=130)
        app.ui.icon_button("pause", x, y, app.pause)
        app.ui.icon_button("help", x + 66, y, app.help)
        app.sound_buttons(x + 132, y)

    def draw_scores(self):
        ui, s = self.app.ui, self.shown
        n = len(self.seats)
        top = 408
        ui.piece("score_panel", (1090, top, 440, 124 + n * 64))
        ui.text(f"Round {self.game.round}", 30, IVORY, (1310, top + 36))
        ui.text("Now", 19, MUTED, (1405, top + 82), "midright", "Medium")
        ui.text("Total", 19, MUTED, (1500, top + 82), "midright", "Medium")
        for k, i in enumerate(sorted(range(n), key=lambda i: s.totals[i])):
            y = top + 98 + k * 64
            on = i == s.current and s.phase not in ("deal", ROUND_OVER, GAME_OVER)
            ui.piece("score_row_active" if on else "score_row", (1108, y, 404, 56))
            ui.avatar(self.seats[i]["avatar"], 1142, y + 29, 44)
            ui.text(self.name(i), 26, INK if on else IVORY, (1180, y + 28), "midleft", width=170)
            ui.text(str(self.now(i)), 24, INK if on else MUTED, (1405, y + 28), "midright")
            ui.text(str(s.totals[i]), 28, INK if on else GOLD, (1495, y + 28), "midright")

    def draw_dragged(self):
        d = self.drag
        x, y, w = self.dragged()
        p = min(1, (self.clock - d.since) / 200) if d.flip else 1
        value = d.value if p >= 0.5 else None
        self.app.ui.card(value, x, y, w, "card_glow", squeeze=max(0.02, abs(math.cos(p * math.pi))), keep=False)

    def draw_handover(self):
        ui, who = self.app.ui, self.game.current
        ui.dim(150)
        ui.widgets.clear()
        ui.piece("dialog", (550, 270, 500, 360))
        ui.avatar(self.seats[who]["avatar"], 800, 385, 130)
        ui.text(f"{self.name(who)}, it's your turn", 36, IVORY, (800, 490), width=440)
        ui.button("I'm ready", (670, 530, 260, 72), self.ready, "gold", 32)
