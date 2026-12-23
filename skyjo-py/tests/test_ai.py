import random
import unittest
from collections import Counter
from dataclasses import replace

from ai import LEVELS, MAX_TURNS, choose, play_out
from rules import DECK, GAME_OVER, ROUND_OVER, Game
from tests.test_rules import LOW, MID, everything, game, grid


def bots(levels, seed):
    rng = random.Random(seed)
    g = Game([f"{i}" for i in range(len(levels))], rng)
    play_out(g, levels, rng)
    return g


class ComputerPlayers(unittest.TestCase):
    def test_games_always_finish(self):
        for n in range(2, 9):
            for seed in range(4):
                levels = [LEVELS[(i + seed) % 3] for i in range(n)]
                with self.subTest(levels=levels, seed=seed):
                    g = bots(levels, seed)
                    self.assertEqual(g.phase, GAME_OVER)
                    self.assertEqual(everything(g), DECK)
        for level in LEVELS:
            self.assertEqual(bots([level] * 8, 9).phase, GAME_OVER)

    def match(self, strong, weak, games):
        """Wins for the stronger side, swapping seats every game. A shared win counts half."""
        wins = 0
        for seed in range(games):
            g = bots([strong, weak] if seed % 2 else [weak, strong], seed)
            if g.players[seed % 2 == 0] in g.winners:
                wins += 1 / len(g.winners)
        return wins / games

    def test_hard_beats_medium_beats_easy(self):
        self.assertGreater(self.match("hard", "easy", 40), 0.8)
        self.assertGreater(self.match("hard", "medium", 40), 0.65)
        self.assertGreater(self.match("medium", "easy", 200), 0.6)

    def test_rounds_do_not_drag_on(self):
        for seed in range(15):
            rng = random.Random(seed)
            g = Game(["a", "b"], rng)
            for _ in range(20_000):
                if g.phase == GAME_OVER:
                    break
                if g.phase == ROUND_OVER:
                    g.next_round()
                move, *args = choose(g.view(g.current), "hard", rng)
                getattr(g, move)(*args)
                # After 20 turns each they must finish: at most the 10 cards still hidden, plus the last lap.
                self.assertLessEqual(g.turns, 2 * (MAX_TURNS + 11))
            self.assertEqual(g.phase, GAME_OVER)

    def test_play_out_accepts_a_game_that_ends_on_the_last_allowed_move(self):
        def play(limit):
            rng = random.Random(2)
            return play_out(Game(["a", "b"], rng), ["easy", "easy"], rng, limit)
        moves = play(100_000)
        self.assertEqual(play(moves), moves)
        with self.assertRaises(RuntimeError):
            play(moves - 1)

    def test_never_uses_hidden_cards(self):
        """Shuffling every card nobody can see must not change what a computer player sees or does."""
        rng = random.Random(5)
        g = Game(list("abcd"), rng)
        for step in range(400):
            if g.phase == GAME_OVER:
                break
            if g.phase == ROUND_OVER:
                g.next_round()
            view = g.view(g.current)
            before = [choose(view, level, random.Random(step)) for level in LEVELS]
            down = [c for p in g.players for c in p.grid if c and not c.up]
            values = [c.value for c in down] + g.draw_pile
            rng.shuffle(values)
            for c in down:
                c.value = values.pop()
            g.draw_pile = values
            self.assertEqual(g.view(g.current), view)
            self.assertEqual([choose(g.view(g.current), level, random.Random(step)) for level in LEVELS], before)
            move, *args = before[step % 3]
            getattr(g, move)(*args)

    def test_unseen_cards_are_the_hidden_ones(self):
        g = game(3)

        def check():
            hidden = Counter(c.value for p in g.players for c in p.grid if c and not c.up)
            self.assertEqual(g.view(g.current).unseen, hidden + Counter(g.draw_pile))
        check()
        g.discard_pile, g.draw_pile = g.draw_pile + g.discard_pile, []
        check()
        g.draw()  # reshuffles
        check()

    def hard(self, g):
        return choose(g.view(g.current), "hard", random.Random(0))

    def test_hard_takes_a_discard_that_finishes_a_column(self):
        g = game()
        g.players[g.current].grid = grid(9, 1, 2, 3, 9, 2, 3, 4, 1, 3, 4, 6, down=(1, 2, 3, 5, 6, 7, 8))
        g.discard_pile[-1] = 9
        self.assertEqual(self.hard(g), ("take",))
        g.take()
        self.assertEqual(self.hard(g), ("swap", 8))

    def test_hard_judges_a_draw_by_the_discards_when_they_are_about_to_be_reshuffled(self):
        def move(buried):
            g = game()
            g.players[g.current].grid = grid(*MID, down=(0, 1))
            g.players[1 - g.current].grid = grid(*MID, down=(0, 1))
            g.ender = 1 - g.current  # the last turn, so only the points count
            g.draw_pile, g.discard_pile = [], [buried] * 40 + [1]
            # The real deck cannot be this one-sided, so say which cards are unseen: the four hidden ones.
            view = replace(g.view(g.current), unseen=Counter({5: 4}))
            return choose(view, "hard", random.Random(0))
        self.assertEqual(move(12), ("take",))
        self.assertEqual(move(-2), ("draw",))

    def test_hard_does_not_end_a_round_it_would_lose(self):
        g = game()
        g.players[g.current].grid = grid(*MID, down=(0,))
        g.players[1 - g.current].grid = grid(*LOW, down=(0, 1))
        g.phase, g.held = "drawn", 3
        move, *args = self.hard(g)
        self.assertEqual(move, "swap")
        self.assertNotEqual(args, [0])

    def test_hard_ends_a_round_it_should_win(self):
        g = game()
        g.players[g.current].grid = grid(*LOW, down=(0,))
        g.players[1 - g.current].grid = grid(9, 8, 7, 9, 8, 7, 9, 8, 7, 9, 8, 7, down=range(6))
        g.phase, g.held = "drawn", -1
        self.assertEqual(self.hard(g), ("swap", 0))


if __name__ == "__main__":
    unittest.main()
