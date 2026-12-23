"""Plays the real screen without a window: clicks and drags go through the same code as the mouse."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from main import BUTTON, DISCARD, DRAW, HELD, SCORES, App, H, W
from rules import DRAWN, FLIP, GAME_OVER, ROUND_OVER, SETUP, TURN
from tests.test_rules import LOW, grid

EMPTY_TABLE = (560, 860)


class Screen(unittest.TestCase):
    def app(self, *seats, size=(1600, 900)):
        a = App(seats, seed=3, size=size)
        a.draw()
        return a

    def mouse(self, a, kind, pos):
        a.fit()
        real = pos[0] * a.scale + a.offset[0], pos[1] * a.scale + a.offset[1]
        a.handle(pygame.event.Event(kind, button=1, pos=real))
        a.draw()

    def drag(self, a, start, end):
        self.mouse(a, pygame.MOUSEBUTTONDOWN, start)
        self.mouse(a, pygame.MOUSEBUTTONUP, end)

    def click(self, a, pos):
        self.drag(a, pos, pos)

    def ready(self, *seats, size=(1600, 900)):
        """A game where the big board belongs to the player whose turn it is."""
        a = self.app(*seats, size=size)
        while a.game.phase == SETUP:
            if a.handover:
                self.click(a, BUTTON.center)
            i = next(i for i, c in enumerate(a.game.players[a.game.current].grid) if not c.up)
            self.click(a, a.cells(a.viewer)[i].center)
        if a.handover:
            self.click(a, BUTTON.center)
        return a

    def test_draw_and_drag_at_several_window_sizes(self):
        for size in ((1600, 900), (1280, 720), (1000, 900)):
            with self.subTest(size=size):
                a = self.ready("person", "person", size=size)
                me = a.viewer
                self.click(a, DRAW.center)
                self.assertEqual(a.game.phase, DRAWN)
                card = a.game.held
                self.drag(a, HELD.center, EMPTY_TABLE)  # a missed drop keeps the card
                self.assertEqual((a.game.phase, a.game.held), (DRAWN, card))
                self.drag(a, HELD.center, a.cells(me)[4].center)
                self.assertEqual(a.game.players[me].grid[4].value, card)
                self.assertTrue(a.handover)

    def test_throw_away_then_flip(self):
        a = self.ready("person", "person")
        me = a.viewer
        self.click(a, DRAW.center)
        self.drag(a, HELD.center, DISCARD.center)
        self.assertEqual(a.game.phase, FLIP)
        i = next(i for i, c in enumerate(a.game.players[me].grid) if not c.up)
        self.click(a, a.cells(me)[i].center)
        self.assertTrue(a.game.players[me].grid[i].up)

    def test_clicking_or_dropping_the_discard_changes_nothing(self):
        # Java bugs: a click gave a free flip, and a card dropped on the table vanished.
        a = self.ready("person", "person")
        pile, grids = list(a.game.discard_pile), a.game.view(0).grids
        for end in (DISCARD.center, EMPTY_TABLE, DRAW.center):
            self.drag(a, DISCARD.center, end)
            self.assertEqual((a.game.phase, a.game.discard_pile, a.game.view(0).grids), (TURN, pile, grids))

    def test_drag_discard_onto_a_card(self):
        a = self.ready("person", "person")
        me, card = a.viewer, a.game.discard_pile[-1]
        self.drag(a, DISCARD.center, a.cells(me)[7].center)
        self.assertEqual(a.game.players[me].grid[7].value, card)

    def test_from_the_opening_screen_into_a_game(self):
        a = App(size=(1600, 900))
        a.draw()
        self.click(a, (655, 708))  # Add player
        self.assertEqual(a.seats, ["person", "medium", "medium"])
        self.click(a, (800, 783))  # Start game
        self.assertEqual(a.game.phase, SETUP)

    def test_second_press_during_a_drag_is_ignored(self):
        # A finger on a touchscreen also counts as a press. This used to crash the next frame.
        a = self.ready("person", "person")
        self.mouse(a, pygame.MOUSEBUTTONDOWN, DRAW.center)
        card = a.game.held
        for pos in (DISCARD.center, a.cells(a.viewer)[4].center):
            self.mouse(a, pygame.MOUSEBUTTONDOWN, pos)
            self.assertEqual((a.game.phase, a.game.held, a.dragging), (DRAWN, card, "held"))

    def test_double_click_before_the_next_frame_presses_a_button_once(self):
        # The second click used to hit a button that was no longer there: nine seats, or a crash.
        def twice(a, label_rect):
            for _ in range(2):
                a.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=label_rect.center))
        a = self.app(*["easy"] * 7)
        a.game = None
        a.draw()
        twice(a, pygame.Rect(520, 684, 270, 48))  # Add player
        self.assertEqual(len(a.seats), 8)
        a = self.app("person", "person")
        a.game.ender = 0
        a.game._score_round()
        a.show_scores = True
        a.draw()
        twice(a, a.buttons[-1][0])  # Start round 2
        self.assertEqual((a.game.round, a.game.phase), (2, SETUP))

    def test_every_pixel_of_a_drawn_card_can_be_clicked(self):
        for size in ((1600, 900), (1283, 727), (1000, 900), (801, 453)):
            a = self.ready("person", "person", size=size)
            for i, cell in enumerate(a.cells(a.viewer)):
                r = a.px(cell)
                for pos in (r.topleft, (r.right - 1, r.bottom - 1)):
                    self.assertEqual(a.spot(pos), i, (size, i, pos))
                self.assertNotEqual(a.spot(r.bottomright), i)

    def test_message_names_the_player_whose_column_cleared_in_the_final_reveal(self):
        a = self.ready("person", "person", "person")
        g = a.game
        me, g.ender, other = g.current, (g.current + 1) % 3, (g.current + 2) % 3  # so `me` has the very last turn
        g.players[g.ender].grid = grid(*LOW)
        g.players[me].grid = grid(*LOW, down=(0,))
        g.players[other].grid = grid(5, 1, 2, 3, 5, 2, 3, 4, 5, 3, 4, 6, down=(0,))
        g.discard_pile[-1] = 9
        self.drag(a, DISCARD.center, a.cells(me)[3].center)
        self.assertEqual(g.phase, ROUND_OVER)
        self.assertEqual(a.news, f"{g.players[me].name} placed a 9 and threw away a 1. "
                                 f"{g.players[other].name} cleared a column of 5s")

    def test_message_says_when_the_discards_were_reshuffled(self):
        a = self.ready("person", "person")
        g = a.game
        g.discard_pile, g.draw_pile = g.draw_pile + g.discard_pile, []
        self.click(a, DRAW.center)
        self.assertEqual(a.news, f"The discards were shuffled into a new draw pile. "
                                 f"{g.players[a.viewer].name} drew a {g.held}")

    def test_full_screen_uses_the_whole_monitor_and_goes_back(self):
        # pygame's own toggle switched the monitor to 1024x768 when the window was small.
        a = self.app("person", "easy", size=(1000, 640))
        f11 = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F11)
        a.handle(f11)
        a.draw()
        self.assertEqual(a.window.get_size(), pygame.display.get_desktop_sizes()[0])
        a.handle(f11)
        a.draw()
        self.assertEqual(a.window.get_size(), (1000, 640))

    def test_double_click_on_change_players_keeps_all_seats(self):
        a = self.app(*["easy"] * 8)
        a.game.ender = 0
        a.game.players[0].rounds = [100]
        a.game._score_round()
        a.show_scores = True
        a.draw()
        pos = a.buttons[-1][0].center  # after the first click "Remove player" is here
        self.click(a, pos)
        self.click(a, pos)
        self.assertIsNone(a.game)
        self.assertEqual(len(a.seats), 8)
        a.ignore_until = 0
        self.click(a, pos)
        self.assertEqual(len(a.seats), 7)

    def test_resizing_does_not_pile_up_images(self):
        a = self.app("person", "easy")
        used = len(a.cache)
        for w in range(1000, 1010):
            a.window = pygame.display.set_mode((w, 700), pygame.RESIZABLE)
            a.draw()
        self.assertLessEqual(len(a.cache), used)

    def test_people_cannot_move_for_the_computer_and_computers_are_paced(self):
        a = self.app("hard", "person")
        self.assertEqual(a.game.current, 0)
        for pos in (DRAW.center, a.cells(0)[0].center, a.cells(1)[0].center):
            self.click(a, pos)
        a.update(500)
        self.assertEqual(sum(c.up for p in a.game.players for c in p.grid), 0)
        a.update(1000)
        self.assertEqual(sum(c.up for p in a.game.players for c in p.grid), 1)

    def test_whole_computer_game_on_screen(self):
        a = self.app(*["easy", "medium", "hard"] * 2)
        rounds = 0
        for step in range(20_000):
            if a.game.phase == GAME_OVER:
                break
            a.update(10_000)
            if step < 300:
                a.draw()
            if a.game.phase == ROUND_OVER:
                a.draw()
                self.click(a, BUTTON.center)
                rounds += 1
                self.click(a, a.buttons[-1][0].center)
                self.assertEqual(a.game.round, rounds + 1)
        self.assertEqual(a.game.phase, GAME_OVER)
        a.draw()
        self.click(a, BUTTON.center)
        self.click(a, a.buttons[-1][0].center)
        self.assertIsNone(a.game)

    def test_boards_never_overlap(self):
        for n in range(2, 9):
            a = self.app("person", *["easy"] * (n - 1))
            boards = [a.cells(i)[0].unionall(a.cells(i)).inflate(20, 20) for i in range(n)]
            boards += [pygame.Rect(580, 440, 520, 270), SCORES]
            for i, r in enumerate(boards):
                self.assertTrue(pygame.Rect(0, 0, W, H).contains(r), (n, i))
                self.assertEqual(r.collidelistall(boards), [i], (n, i))


if __name__ == "__main__":
    unittest.main()
