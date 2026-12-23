"""Skyjo rules. No graphics here: main.py draws this, ai.py plays it, tests/ checks it."""
import random
from collections import Counter
from dataclasses import dataclass, field

DECK = Counter({-2: 5, -1: 10, 0: 15, **{v: 10 for v in range(1, 13)}})
ROWS, COLS = 3, 4
MIN_PLAYERS, MAX_PLAYERS = 2, 8
GAME_END = 100
HIDDEN = "?"  # a face-down card in a View

# Phases
SETUP = "setup"            # current player turns over two of their cards
TURN = "turn"              # draw(), or take() the top discard
DRAWN = "drawn"            # holding a card from the draw pile: swap(i) or discard()
TAKEN = "taken"            # holding the top discard: must swap(i)
FLIP = "flip"              # threw the drawn card away: must reveal(i)
ROUND_OVER = "round over"
GAME_OVER = "game over"


class IllegalMove(Exception):
    pass


@dataclass
class Card:
    value: int
    up: bool = False


@dataclass
class Player:
    name: str
    grid: list = field(default_factory=list)  # 12 Cards in rows of 4; None where a column was removed
    rounds: list = field(default_factory=list)  # score of each finished round, doubling included

    @property
    def total(self):
        return sum(self.rounds)

    @property
    def visible(self):
        return sum(c.value for c in self.grid if c and c.up)

    @property
    def done(self):
        return all(c is None or c.up for c in self.grid)


@dataclass(frozen=True)
class View:
    """Everything player `me` can see, and nothing else. Computer players get only this."""
    me: int
    phase: str
    held: int | None     # a card from the draw pile shows only to the player holding it
    discard: tuple       # whole pile, top card last
    grids: tuple         # per player: 12 of value / HIDDEN / None (removed)
    totals: tuple
    ender: int | None
    turns: int           # finished turns this round, all players together
    unseen: Counter      # cards this player cannot see, worked out from the ones they can


class Game:
    def __init__(self, names, rng=None):
        if not MIN_PLAYERS <= len(names) <= MAX_PLAYERS:
            raise ValueError(f"Skyjo needs {MIN_PLAYERS} to {MAX_PLAYERS} players")
        self.rng = rng or random.Random()
        self.players = [Player(n) for n in names]
        self.round = 0
        self.ender = None
        self._deal()

    # --- rounds ---

    def _deal(self):
        self.round += 1
        self.starter = self.ender  # None in round 1: the highest pair decides
        self.ender = None
        self.doubled = False
        self.turns = 0
        self.held = None
        self.events = []  # (kind, player, ...) for the screen to show
        self.draw_pile = list(DECK.elements())
        self.rng.shuffle(self.draw_pile)
        for p in self.players:
            p.grid = [Card(self.draw_pile.pop()) for _ in range(ROWS * COLS)]
        self.discard_pile = [self.draw_pile.pop()]
        self.current = 0
        self.phase = SETUP

    def next_round(self):
        self._need(ROUND_OVER)
        self._deal()

    # --- moves ---

    def reveal(self, i):
        """Turn over one of your own cards: twice at the start, or after throwing a drawn card away."""
        self._need(SETUP, FLIP)
        card = self._card(i)
        if card.up:
            raise IllegalMove("That card is already face up")
        card.up = True
        self.events.append(("reveal", self.current, i, card.value))
        if self.phase == FLIP:
            self._end_turn()
        elif sum(c.up for c in self.players[self.current].grid) == 2:
            self.current += 1
            if self.current == len(self.players):
                self._choose_starter()

    def draw(self):
        self._need(TURN)
        if not self.draw_pile:
            self.draw_pile, self.discard_pile = self.discard_pile[:-1], self.discard_pile[-1:]
            self.rng.shuffle(self.draw_pile)
            self.events.append(("reshuffle", self.current))
        self.held = self.draw_pile.pop()
        self.phase = DRAWN
        self.events.append(("draw", self.current, self.held))

    def take(self):
        self._need(TURN)
        self.held = self.discard_pile.pop()
        self.phase = TAKEN
        self.events.append(("take", self.current, self.held))

    def swap(self, i):
        self._need(DRAWN, TAKEN)
        old = self._card(i)
        self.players[self.current].grid[i] = Card(self.held, True)
        self.discard_pile.append(old.value)
        self.events.append(("swap", self.current, i, self.held, old.value))
        self.held = None
        self._end_turn()

    def discard(self):
        self._need(DRAWN)
        self.discard_pile.append(self.held)
        self.events.append(("discard", self.current, self.held))
        self.held = None
        self.phase = FLIP

    # --- what players may know ---

    def view(self, me):
        grids = tuple(tuple(None if c is None else c.value if c.up else HIDDEN for c in p.grid) for p in self.players)
        seen = Counter(v for g in grids for v in g if isinstance(v, int))
        seen.update(self.discard_pile)
        held = self.held if me == self.current or self.phase == TAKEN else None
        if held is not None:
            seen[held] += 1
        return View(me, self.phase, held, tuple(self.discard_pile), grids,
                    tuple(p.total for p in self.players), self.ender, self.turns, DECK - seen)

    @property
    def winners(self):
        """Everyone on the lowest total: ties share the win."""
        best = min(p.total for p in self.players)
        return [p for p in self.players if p.total == best]

    # --- internals ---

    def _need(self, *phases):
        if self.phase not in phases:
            raise IllegalMove(f"Not allowed now ({self.phase})")

    def _card(self, i):
        card = self.players[self.current].grid[i] if 0 <= i < ROWS * COLS else None
        if card is None:
            raise IllegalMove("There is no card there")
        return card

    def _choose_starter(self):
        if self.starter is None:
            # A tie goes to the earliest seat.
            self.starter = max(range(len(self.players)), key=lambda i: (self.players[i].visible, -i))
        self.current = self.starter
        self.phase = TURN
        self.events.append(("start", self.current))

    def _clear_columns(self, who):
        grid = self.players[who].grid
        for col in range(COLS):
            cells = range(col, ROWS * COLS, COLS)
            cards = [grid[i] for i in cells]
            if all(c and c.up for c in cards) and len({c.value for c in cards}) == 1:
                self.discard_pile += [c.value for c in cards]
                for i in cells:
                    grid[i] = None
                self.events.append(("column", who, col, cards[0].value))

    def _end_turn(self):
        self.turns += 1
        self._clear_columns(self.current)
        if self.ender is None and self.players[self.current].done:
            self.ender = self.current
            self.events.append(("ending", self.current))
        self.current = (self.current + 1) % len(self.players)
        if self.current == self.ender:
            self._score_round()
        else:
            self.phase = TURN

    def _score_round(self):
        for who, p in enumerate(self.players):
            for c in p.grid:
                if c:
                    c.up = True
            self._clear_columns(who)
        scores = [p.visible for p in self.players]
        mine = scores[self.ender]
        self.doubled = mine > 0 and mine >= min(s for i, s in enumerate(scores) if i != self.ender)
        if self.doubled:
            scores[self.ender] *= 2
        for p, s in zip(self.players, scores):
            p.rounds.append(s)
        self.phase = GAME_OVER if max(p.total for p in self.players) >= GAME_END else ROUND_OVER
        self.events.append(("scored", self.ender))
