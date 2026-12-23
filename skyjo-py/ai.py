"""Computer players. choose() sees only a rules.View, so it cannot look at hidden cards."""
import math
from collections import Counter

from rules import COLS, DRAWN, FLIP, HIDDEN, ROWS, SETUP, TAKEN, TURN

LEVELS = ("easy", "medium", "hard")
CELLS = range(ROWS * COLS)
MAX_TURNS = 20  # per player and round; after that nobody holds the round open any longer


def choose(view, level, rng):
    """The next move as (Game method name, *arguments)."""
    if view.phase == SETUP and level == "medium":
        return "reveal", _same_column(view.grids[view.me], rng)
    if view.turns >= MAX_TURNS * len(view.grids) and view.phase != TAKEN:
        return _finish_up(view, rng)
    return {"easy": _easy, "medium": _medium, "hard": _hard}[level](view, rng)


def _hidden(grid):
    return [i for i in CELLS if grid[i] == HIDDEN]


def _column(grid, i):
    return [grid[j] for j in range(i % COLS, ROWS * COLS, COLS)]


def _same_column(grid, rng):
    """Two starting cards in one column show early whether it can become a set."""
    return rng.choice([i for i in _hidden(grid) if any(isinstance(v, int) for v in _column(grid, i))] or _hidden(grid))


def _finish_up(view, rng):
    hidden = _hidden(view.grids[view.me])
    if view.phase == TURN:
        return ("draw",)
    if view.phase == DRAWN:
        return ("swap", rng.choice(hidden)) if view.held < 5 else ("discard",)
    return "reveal", rng.choice(hidden)


def _completes(grid, card):
    """Where this card would finish a column of three, or None."""
    for i in CELLS:
        if grid[i] is not None and grid[i] != card and _column(grid, i).count(card) == 2:
            return i
    return None


def _highest(grid):
    return max((i for i in CELLS if isinstance(grid[i], int)), key=lambda i: grid[i], default=None)


# --- easy: likes low cards, never notices columns or the risk of ending a round ---

def _easy(view, rng):
    grid, hidden = view.grids[view.me], _hidden(view.grids[view.me])
    if view.phase in (SETUP, FLIP):
        return "reveal", rng.choice(hidden)
    if view.phase == TURN:
        return ("take",) if view.discard[-1] <= 2 and rng.random() < 0.7 else ("draw",)
    if view.phase == DRAWN and view.held > 5:
        return ("discard",)
    high = _highest(grid)
    if high is not None and grid[high] > view.held and (not hidden or rng.random() < 0.5):
        return "swap", high
    return "swap", rng.choice(hidden or [high])


# --- medium: fixed limits from docs/strategy.md, finishes columns, avoids risky endings ---

def _medium(view, rng):
    grid = view.grids[view.me]
    hidden = _hidden(grid)
    if view.phase == FLIP:
        # Next to a known card there is a chance of a set.
        return "reveal", rng.choice([i for i in hidden if any(isinstance(v, int) and v > 0 for v in _column(grid, i))]
                                    or hidden)

    def spot(card):
        done = _completes(grid, card)
        if done is not None and card > 0:
            return done
        # Positive pairs stay together.
        loose = [i for i in CELLS if isinstance(grid[i], int) and not (grid[i] > 0 and _column(grid, i).count(grid[i]) == 2)]
        high = max(loose, key=lambda i: grid[i], default=None)
        if high is not None and grid[high] >= card + 5:
            return high
        if card <= 4 and hidden and (len(hidden) > 1 or _safe_to_end(view, card)):
            return rng.choice(hidden)
        return high if high is not None and grid[high] > card else None

    if view.phase == TURN:
        top, i = view.discard[-1], spot(view.discard[-1])
        good = i is not None and (top <= 2 or i == _completes(grid, top) or (grid[i] != HIDDEN and grid[i] >= top + 5))
        return ("take",) if good else ("draw",)
    i = spot(view.held)
    if i is None and view.phase == DRAWN and (len(hidden) > 1 or _safe_to_end(view, 5)):
        return ("discard",)
    # Nothing good to do: put the card where it costs least and keep the round open.
    return "swap", _highest(grid) if i is None else i


def _safe_to_end(view, card):
    """Would going out with this as the last card leave me clearly in front?"""
    mine = card + sum(v for v in view.grids[view.me] if isinstance(v, int))
    others = [sum(5 if v == HIDDEN else v or 0 for v in g) for i, g in enumerate(view.grids) if i != view.me]
    return view.ender is not None or mine <= 0 or mine + 6 <= min(others)


# --- hard: scores every move by the points it expects to be left with ---

class _Odds:
    """Chances worked out from the cards nobody has seen yet."""
    PROGRESS = 0.6  # points a revealed card is worth for getting nearer the end of the round

    def __init__(self, view):
        self.view = view
        self.n = sum(view.unseen.values())
        self.mean = sum(v * k for v, k in view.unseen.items()) / self.n
        self.var = sum((v - self.mean) ** 2 * k for v, k in view.unseen.items()) / self.n
        self.last = view.ender is not None  # this is my last turn
        self.turns = 0 if self.last else min(len(_hidden(g)) for g in view.grids)
        self.cache = {}

    def column(self, cells):
        """Points this column is expected to cost by the end of the round."""
        cells = tuple(sorted(cells, key=str))
        if cells not in self.cache:
            self.cache[cells] = self._column(cells)
        return self.cache[cells]

    def _column(self, cells):
        up = [v for v in cells if isinstance(v, int)]
        if not cells or cells[0] is None or (len(up) == 3 and len(set(up)) == 1):
            return 0
        cost = sum(up) + (3 - len(up)) * self.mean
        best = 0
        for v in set(up):
            k = up.count(v)
            chance = self.view.unseen[v] / self.n
            if k == 2:
                third = cost - 2 * v
                if self.last:
                    saved = chance * 3 * v if len(up) == 2 else 0
                else:  # my draws, plus what others throw away
                    saved = (1 - (1 - min(0.9, 1.6 * chance)) ** self.turns) * (2 * v + third)
            else:
                saved = 0 if self.last else (1 - (1 - min(0.9, 1.6 * chance)) ** (self.turns / 2)) ** 2 * cost
            best = max(best, saved if v > 0 else 0)
        return cost - best

    def grid(self, grid):
        """Expected cost of a whole grid, including the risk if it ends the round."""
        cost = sum(self.column(grid[c::COLS]) for c in range(COLS))
        left = grid.count(HIDDEN)
        if self.last:
            return cost
        if left:
            return cost + self.PROGRESS * left
        score = self.final(grid)
        return score + max(score, 0) * self.beaten(score)

    @staticmethod
    def final(grid):
        return sum(sum(grid[c::COLS]) for c in range(COLS)
                   if grid[c] is not None and len(set(grid[c::COLS])) > 1)

    def expected(self, i):
        """(points, uncertainty) another player should finish with after one last turn."""
        g = self.view.grids[i]
        hidden = g.count(HIDDEN)
        up = [v for v in g if isinstance(v, int)]
        gain = max([self.mean if hidden else 0] + up) * 0.6  # a typical last turn
        return sum(up) + hidden * self.mean - gain, math.sqrt(hidden * self.var + 9)

    def beaten(self, score):
        """Chance that somebody ties or beats this score after their last turn."""
        safe = 1.0
        for i in range(len(self.view.grids)):
            if i != self.view.me:
                expect, spread = self.expected(i)
                safe *= 0.5 * (1 + math.erf((expect - score - 0.5) / spread / math.sqrt(2)))
        return 1 - safe

    def best_swap(self, grid, card):
        """(cost, cell) for the best place to put this card."""
        return min((self.grid(grid[:i] + (card,) + grid[i + 1:]), i) for i in CELLS if grid[i] is not None)

    def best_reveal(self, grid):
        """(cost, cell) for the best card to turn over. Cards in alike columns are worth the same."""
        options = {}
        for i in _hidden(grid):
            options.setdefault(tuple(sorted(_column(grid, i), key=str)), i)
        return min((sum(k * self.grid(grid[:i] + (v,) + grid[i + 1:]) for v, k in self.view.unseen.items()) / self.n, i)
                   for i in options.values())


def _hard(view, rng):
    grid, odds = view.grids[view.me], _Odds(view)
    if view.phase == SETUP:
        return "reveal", _hidden(grid)[0]
    if view.phase == FLIP:
        return "reveal", odds.best_reveal(grid)[1]
    if view.phase == TAKEN:
        return "swap", odds.best_swap(grid, view.held)[1]
    flip = odds.best_reveal(grid)[0]
    if view.phase == DRAWN:
        cost, i = odds.best_swap(grid, view.held)
        return ("swap", i) if cost <= flip else ("discard",)
    pile = view.unseen
    if odds.n == sum(g.count(HIDDEN) for g in view.grids):  # draw pile empty: the discards are about to be reshuffled
        pile = Counter(view.discard[:-1])
    drawing = sum(k * min(flip, odds.best_swap(grid, v)[0]) for v, k in pile.items()) / pile.total()
    return ("take",) if odds.best_swap(grid, view.discard[-1])[0] <= drawing else ("draw",)


def play_out(game, levels, rng, limit=100_000):
    """Play a computer-only game to its end. Returns the number of moves."""
    from rules import GAME_OVER, ROUND_OVER
    n = 0
    while game.phase != GAME_OVER:
        if n == limit:
            raise RuntimeError("The game did not finish")
        if game.phase == ROUND_OVER:
            game.next_round()
        move, *args = choose(game.view(game.current), levels[game.current], rng)
        getattr(game, move)(*args)
        n += 1
    return n
