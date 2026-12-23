import random
import unittest
from collections import Counter

from rules import DECK, FLIP, GAME_OVER, ROUND_OVER, SETUP, TURN, Card, Game, IllegalMove


def game(n=2, seed=1, ready=True):
    g = Game([f"P{i + 1}" for i in range(n)], random.Random(seed))
    while ready and g.phase == SETUP:
        g.reveal(next(i for i, c in enumerate(g.players[g.current].grid) if not c.up))
    return g


def grid(*values, down=()):
    """12 cards, face up except the places in `down`. None is a removed card."""
    return [None if v is None else Card(v, i not in down) for i, v in enumerate(values)]


# Scores without columns: LOW is 6, MID is 26.
LOW = (0, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 0)
MID = (1, 2, 3, 4, 2, 3, 1, 1, 3, 1, 2, 3)


def everything(g):
    cards = Counter(g.draw_pile) + Counter(g.discard_pile)
    cards.update(c.value for p in g.players for c in p.grid if c)
    if g.held is not None:
        cards[g.held] += 1
    return cards


def finish(g, *grids, ender=0):
    """Score a round where `ender` finished it and everyone else has had their last turn."""
    for p, values in zip(g.players, grids):
        p.grid = grid(*values)
    g.ender = ender
    g._score_round()


class Setup(unittest.TestCase):
    def test_deck(self):
        self.assertEqual(sum(DECK.values()), 150)
        self.assertEqual([DECK[v] for v in range(-2, 13)], [5, 10, 15] + [10] * 12)

    def test_players_2_to_8(self):
        for n in (2, 8):
            self.assertEqual(len(game(n).players), n)
        for n in (1, 9):
            with self.assertRaises(ValueError):
                game(n)

    def test_each_player_picks_two(self):
        g = game(ready=False)
        g.reveal(3)
        self.assertEqual(g.current, 0)
        with self.assertRaises(IllegalMove):
            g.reveal(3)
        g.reveal(7)
        self.assertEqual((g.current, g.phase), (1, SETUP))
        self.assertEqual([i for i, c in enumerate(g.players[0].grid) if c.up], [3, 7])

    def start_with(self, *pairs):
        g = game(len(pairs), ready=False)
        for p, (a, b) in zip(g.players, pairs):
            p.grid[0], p.grid[1] = Card(a), Card(b)
        for _ in pairs:
            g.reveal(0)
            g.reveal(1)
        return g

    def test_highest_pair_starts(self):
        self.assertEqual(self.start_with((1, 2), (12, 0), (5, 6)).current, 1)
        self.assertEqual(self.start_with((12, -2), (5, 6)).current, 1)  # the sum counts, not the highest card

    def test_tied_pairs_go_to_the_earliest_seat(self):
        self.assertEqual(self.start_with((1, 2), (6, 5), (5, 6)).current, 1)

    def test_round_ender_starts_the_next_round(self):
        g = game(3)
        finish(g, MID, LOW, MID, ender=2)
        g.next_round()
        while g.phase == SETUP:
            g.reveal(next(i for i, c in enumerate(g.players[g.current].grid) if not c.up))
        self.assertEqual(g.current, 2)


class Turns(unittest.TestCase):
    def test_draw_then_swap(self):
        g = game()
        me, old = g.current, g.players[g.current].grid[5].value
        g.draw()
        card = g.held
        g.swap(5)
        self.assertEqual(g.players[me].grid[5], Card(card, True))
        self.assertEqual(g.discard_pile[-1], old)
        self.assertEqual((g.current, g.phase, g.held), (1 - me, TURN, None))

    def test_draw_then_discard_then_flip(self):
        g = game()
        me = g.current
        g.draw()
        card = g.held
        g.discard()
        self.assertEqual((g.discard_pile[-1], g.phase, g.current), (card, FLIP, me))
        up = next(i for i, c in enumerate(g.players[me].grid) if c.up)
        with self.assertRaises(IllegalMove):
            g.reveal(up)
        g.reveal(next(i for i, c in enumerate(g.players[me].grid) if not c.up))
        self.assertEqual(g.current, 1 - me)

    def test_taken_discard_must_be_placed(self):
        # Java bug: click the discard pile, let go, and flip a card for free.
        g = game()
        g.take()
        for move in (g.discard, g.draw, g.take, lambda: g.reveal(0)):
            with self.assertRaises(IllegalMove):
                move()
        g.swap(0)

    def test_no_skipping_or_second_move(self):
        # Java bug: Show Scores let you skip a turn or draw again.
        g = game()
        for move in (g.discard, lambda: g.swap(0), lambda: g.reveal(0), g.next_round):
            with self.assertRaises(IllegalMove):
                move()
        g.draw()
        with self.assertRaises(IllegalMove):
            g.draw()

    def test_no_move_onto_a_removed_or_missing_card(self):
        g = game()
        g.players[g.current].grid[0] = None
        g.draw()
        for i in (0, -1, 12):
            with self.assertRaises(IllegalMove):
                g.swap(i)
        self.assertIsNotNone(g.held)

    def test_empty_draw_pile_reshuffles_discards_but_keeps_the_top(self):
        g = game()
        g.discard_pile = g.draw_pile + g.discard_pile
        g.draw_pile = []
        top, count = g.discard_pile[-1], len(g.discard_pile)
        g.draw()
        self.assertEqual(g.discard_pile, [top])
        self.assertEqual(len(g.draw_pile), count - 2)
        self.assertEqual(everything(g), DECK)

    def test_only_its_holder_sees_a_drawn_card(self):
        g = game()
        me = g.current
        g.draw()
        self.assertEqual((g.view(me).held, g.view(1 - me).held), (g.held, None))
        self.assertEqual(g.view(1 - me).unseen, g.view(me).unseen + Counter([g.held]))
        g = game()
        g.take()  # everybody saw this one on the discard pile
        self.assertEqual(g.view(1 - g.current).held, g.held)

    def test_always_exactly_one_deck(self):
        # Java bug: 276 cards in the draw pile, and leftovers carried into later rounds.
        g = game()
        self.assertEqual(len(g.draw_pile), 150 - 24 - 1)
        self.assertEqual(everything(g), DECK)
        finish(g, LOW, MID)
        g.next_round()
        self.assertEqual(everything(g), DECK)
        self.assertEqual(len(g.discard_pile), 1)


class Columns(unittest.TestCase):
    def column_game(self, down):
        g = game()
        self.me = g.current
        g.players[self.me].grid = grid(5, 1, 2, 3, 5, 2, 3, 4, 5, 3, 4, 6, down=down)
        return g

    def removed(self, g):
        return [i for i, c in enumerate(g.players[self.me].grid) if c is None]

    def test_removed_after_a_swap(self):
        g = self.column_game(down=(1, 2))
        g.players[self.me].grid[4] = Card(9, True)
        g.discard_pile.append(5)
        g.take()
        g.swap(4)
        self.assertEqual(self.removed(g), [0, 4, 8])
        self.assertEqual(g.discard_pile[-4:], [9, 5, 5, 5])

    def test_removed_right_after_a_flip(self):
        # Java bug: the column stayed until a later swap.
        g = self.column_game(down=(1, 8))
        g.draw()
        g.discard()
        g.reveal(8)
        self.assertEqual(self.removed(g), [0, 4, 8])

    def test_face_down_match_stays(self):
        g = self.column_game(down=(1, 2, 8))
        g.draw()
        g.discard()
        g.reveal(1)
        self.assertEqual(self.removed(g), [])

    def test_row_of_three_stays(self):
        g = game()
        self.me = g.current
        g.players[self.me].grid = grid(5, 5, 5, 3, 1, 2, 3, 4, 2, 3, 4, 6, down=(0, 11))
        g.draw()
        g.discard()
        g.reveal(0)
        self.assertEqual(self.removed(g), [])

    def test_removed_in_the_final_reveal(self):
        g = game()
        self.me = 1
        g.players[0].grid = grid(*LOW)
        g.players[1].grid = grid(5, 1, 2, 3, 5, 2, 3, 4, 5, 3, 4, 6, down=(0, 4))
        g.ender = 0
        g._score_round()
        self.assertEqual(self.removed(g), [0, 4, 8])
        self.assertEqual(g.players[1].rounds, [28])

    def test_removing_the_last_cards_ends_the_round(self):
        g = game()
        self.me = g.current
        g.players[self.me].grid = grid(*(v if i % 4 == 0 else None for i, v in enumerate([5] * 12)), down=(8,))
        g.draw()
        g.discard()
        g.reveal(8)
        self.assertEqual(g.ender, self.me)


class RoundEnd(unittest.TestCase):
    def test_everyone_else_gets_exactly_one_more_turn(self):
        g = game(4)
        first = g.current
        g.players[first].grid = grid(*LOW, down=(0,))
        g.draw()
        g.discard()
        g.reveal(0)
        self.assertEqual(g.ender, first)
        turns = []
        while g.phase == TURN:
            turns.append(g.current)
            g.draw()
            g.swap(0)
        self.assertEqual(turns, [(first + k) % 4 for k in (1, 2, 3)])
        self.assertEqual(g.phase, ROUND_OVER)
        self.assertTrue(all(p.done for p in g.players))

    def test_final_reveal_with_a_removed_column(self):
        # Java bug: crashed, so the round never ended.
        g = game()
        g.players[0].grid = grid(*LOW)
        g.players[1].grid = grid(None, 1, 2, 3, None, 2, 3, 4, None, 3, 4, 6, down=(1, 2))
        g.ender = 0
        g._score_round()
        self.assertEqual(g.players[1].rounds, [28])

    def test_scores_are_always_saved(self):
        # Java bug: answering "No" to the next round lost the scores.
        g = game()
        finish(g, LOW, MID)
        self.assertEqual([p.total for p in g.players], [6, 26])
        g.next_round()
        self.assertEqual([p.total for p in g.players], [6, 26])
        self.assertEqual([p.visible for p in g.players], [0, 0])  # Java bug: everyone showed Player 1's score

    def test_doubling(self):
        zero = (0, 0, 1, -1, 1, -1, 0, 1, -1, 1, -1, 0)
        minus = (-2, 0, 0, 0, 0, -1, 0, 1, 0, 1, -1, 0)
        cases = [("lowest alone", LOW, MID, [6, 26]), ("beaten", MID, LOW, [52, 6]), ("tied", LOW, LOW, [12, 6]),
                 ("zero", zero, minus, [0, -2]), ("negative", minus, minus, [-2, -2])]
        for name, a, b, want in cases:
            with self.subTest(name):
                g = game()
                finish(g, a, b)
                self.assertEqual([p.total for p in g.players], want)
                self.assertEqual(g.doubled, want[0] != sum(a))

    def test_only_the_ender_is_doubled(self):
        g = game(3)
        finish(g, LOW, MID, MID, ender=1)
        self.assertEqual([p.total for p in g.players], [6, 52, 26])


class GameEnd(unittest.TestCase):
    def with_totals(self, *before):
        g = game(len(before))
        for p, t in zip(g.players, before):
            p.rounds = [t]
        finish(g, *[LOW] + [MID] * (len(before) - 1))
        return g

    def test_ends_at_exactly_100(self):
        self.assertEqual(self.with_totals(93, 0).phase, ROUND_OVER)
        g = self.with_totals(94, 0)
        self.assertEqual(g.phase, GAME_OVER)
        with self.assertRaises(IllegalMove):
            g.next_round()

    def test_a_player_who_did_not_end_the_round_can_end_the_game(self):
        self.assertEqual(self.with_totals(0, 73).phase, ROUND_OVER)
        self.assertEqual(self.with_totals(0, 74).phase, GAME_OVER)

    def test_lowest_total_wins(self):
        # Java bug: always announced Player 1.
        self.assertEqual([p.name for p in self.with_totals(120, 5, 40).winners], ["P2"])

    def test_tied_winners_share(self):
        self.assertEqual([p.name for p in self.with_totals(100, 5, 5).winners], ["P2", "P3"])


if __name__ == "__main__":
    unittest.main()
