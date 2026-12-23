"""Plays the real screens without a window: clicks, drags and keys go through the same code as the real ones."""
import os
import random
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from audio import EFFECTS, FOLDER, Audio
from main import GUARD, App
from rules import DRAWN, FLIP, GAME_OVER, MAX_PLAYERS, ROUND_OVER, SETUP, TURN, Card
from screens import Menu, Options, Pause, Question, Results, Setup, Winner, tell_apart
from settings import Settings, default_seats
from table import Table
from tests.test_rules import LOW, grid
from ui import H, W

EMPTY_TABLE = (580, 700)      # between the piles and the big board
NAMES = ["Ann", "Ben", "Cat", "Dan", "Eve", "Fay", "Gus", "Hal"]


def seats(*kinds):
    return [{"name": n, "kind": k, "avatar": i} for i, (n, k) in enumerate(zip(NAMES, kinds))]


class Screen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = App(Settings(), size=(1600, 900), seed=3)     # loading the pictures takes a moment, so all tests share it

    def app(self, *kinds, size=(1600, 900)):
        """A game right after dealing, or the menu."""
        a = self.a
        a.settings = a.audio.settings = Settings()
        a.windowed = None
        a.window = a.ui.window = pygame.display.set_mode(size, pygame.RESIZABLE)
        a.rng = random.Random(3)
        a.running, a.mouse = True, None
        a.to_menu()
        if kinds:
            a.start(seats(*kinds))
            a.table.finish()
        self.wait(a, 300)
        return a

    def wait(self, a, ms):
        while ms > 0:
            a.update(min(ms, 40))
            ms -= 40
        a.draw()

    def settle(self, a):
        """Until nothing moves and a person has to do something."""
        for _ in range(4000):
            t = a.table
            if a.top is not t or not t.plan and (not t.playing or not t.is_bot(t.game.current)):
                return a.draw()
            a.update(40)
        self.fail("the table never came to rest")

    def mouse(self, a, kind, pos):
        a.ui.fit()
        real = a.ui.px((*pos, 0, 0)).topleft
        a.handle(pygame.event.Event(kind, button=1, pos=real))

    def click(self, a, pos):
        self.mouse(a, pygame.MOUSEBUTTONDOWN, pos)
        self.mouse(a, pygame.MOUSEBUTTONUP, pos)

    def drag(self, a, start, end):
        self.mouse(a, pygame.MOUSEBUTTONDOWN, start)
        for k in (1, 2, 3):
            self.mouse(a, pygame.MOUSEMOTION, tuple(s + (e - s) * k / 3 for s, e in zip(start, end)))
            self.wait(a, 40)
        self.mouse(a, pygame.MOUSEBUTTONUP, end)

    def press(self, a, id):
        a.draw()
        self.click(a, next(w for w in a.ui.widgets if w.id == id).rect.center)
        self.wait(a, GUARD + 50)

    def key(self, a, key):
        a.handle(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0))
        a.handle(pygame.event.Event(pygame.KEYUP, key=key, mod=0))

    def at(self, a, where):
        return a.table.rect(where).center

    def ready(self, *kinds, size=(1600, 900)):
        """A game in which a person is about to start their turn."""
        a = self.app(*kinds, size=size)
        t = a.table
        for _ in range(60):
            self.settle(a)
            if t.handover:
                self.press(a, "I'm ready")
            elif t.game.phase == SETUP:
                me = t.game.current
                self.click(a, self.at(a, (me, next(i for i in range(12) if not t.game.players[me].grid[i].up))))
            else:
                break
        self.assertEqual(t.game.phase, TURN)
        self.wait(a, 300)
        return a

    def same(self, a):
        """The table shows exactly what the game says."""
        t, g, s = a.table, a.table.game, a.table.shown
        self.assertEqual(s.grids, [[c and [c.value, c.up] for c in p.grid] for p in g.players])
        self.assertEqual((s.discard, s.held, s.pile), (g.discard_pile, g.held, len(g.draw_pile)))
        self.assertEqual((s.current, s.phase, s.ender), (g.current, g.phase, g.ender))

    # --- a turn ---

    def test_draw_and_drag_at_several_window_sizes(self):
        for size in ((1600, 900), (1280, 720), (1000, 900)):
            for kinds in (["person"] * 2, ["person"] * 5):
                with self.subTest(size=size, players=len(kinds)):
                    a = self.ready(*kinds, size=size)
                    g, me = a.table.game, a.table.game.current
                    self.click(a, self.at(a, "draw"))
                    self.settle(a)
                    self.assertEqual(g.phase, DRAWN)
                    card = g.held
                    self.drag(a, self.at(a, "held"), (585, 700) if len(kinds) == 2 else (740, 880))    # a missed drop
                    self.settle(a)
                    self.assertEqual((g.phase, g.held), (DRAWN, card))
                    self.same(a)
                    self.drag(a, self.at(a, "held"), self.at(a, (me, 4)))
                    self.assertEqual(g.players[me].grid[4].value, card)
                    self.settle(a)
                    self.same(a)
                    self.assertEqual(a.table.handover, len(kinds) == 2)

    def test_draw_and_drop_in_one_movement(self):
        a = self.ready("person", "easy")
        g, me = a.table.game, a.table.game.current
        top = g.draw_pile[-1]
        self.drag(a, self.at(a, "draw"), self.at(a, (me, 7)))
        self.assertEqual(g.players[me].grid[7].value, top)

    def test_throw_away_then_flip(self):
        for way in (self.drag, lambda a, start, end: self.click(a, end)):
            a = self.ready("person", "person")
            g, me = a.table.game, a.table.game.current
            self.click(a, self.at(a, "draw"))
            self.settle(a)
            way(a, self.at(a, "held"), self.at(a, "discard"))
            self.assertEqual(g.phase, FLIP)
            self.settle(a)
            up = next(i for i in range(12) if g.players[me].grid[i].up)
            self.click(a, self.at(a, (me, up)))
            self.assertEqual((g.phase, bool(a.table.hint)), (FLIP, True))
            i = next(i for i in range(12) if not g.players[me].grid[i].up)
            self.click(a, self.at(a, (me, i)))
            self.assertTrue(g.players[me].grid[i] is None or g.players[me].grid[i].up)

    def test_dropping_the_discard_beside_a_card_changes_nothing(self):
        # Java bugs: a click gave a free flip, and a card dropped on the table vanished.
        a = self.ready("person", "person")
        g = a.table.game
        pile, grids = list(g.discard_pile), g.view(0).grids
        for end in ("discard", EMPTY_TABLE, "draw"):
            x, y = self.at(a, end) if isinstance(end, str) else end
            self.drag(a, self.at(a, "discard"), (x + 30, y))
            self.settle(a)
            self.assertEqual((g.phase, g.discard_pile, g.view(0).grids), (TURN, pile, grids))
            self.same(a)

    def test_discard_by_click_can_be_put_back_until_it_is_placed(self):
        a = self.ready("person", "person")
        t, g, me = a.table, a.table.game, a.table.game.current
        card = g.discard_pile[-1]
        self.click(a, self.at(a, "discard"))
        self.click(a, self.at(a, "discard"))      # a double click takes it once
        self.settle(a)
        self.assertEqual((t.lifted, t.shown.held, g.phase), (True, card, TURN))
        for back in (lambda: self.click(a, self.at(a, "discard")), lambda: self.key(a, pygame.K_ESCAPE)):
            self.wait(a, 400)
            back()
            self.settle(a)
            self.assertFalse(t.lifted)
            self.same(a)
            self.click(a, self.at(a, "discard"))
            self.settle(a)
        self.click(a, self.at(a, (me, 7)))
        self.assertEqual(g.players[me].grid[7].value, card)
        self.settle(a)
        self.same(a)

    def test_drag_discard_onto_a_card(self):
        a = self.ready("person", "person")
        g, me, card = a.table.game, a.table.game.current, a.table.game.discard_pile[-1]
        self.drag(a, self.at(a, "discard"), self.at(a, (me, 7)))
        self.assertEqual(g.players[me].grid[7].value, card)

    def test_fast_clicks_do_not_wait_for_the_animation(self):
        a = self.ready("person", "easy")
        g, me = a.table.game, a.table.game.current
        self.click(a, self.at(a, "draw"))
        card = g.held
        self.click(a, self.at(a, (me, 9)))       # the drawn card is still flying
        self.assertEqual(g.players[me].grid[9].value, card)

    def test_the_whole_turn_with_the_keyboard(self):
        a = self.ready("person", "easy")
        g, me = a.table.game, a.table.game.current
        for where in ("draw", (me, 6)):
            for _ in range(40):
                if a.ui.focus == ("card", where):
                    break
                self.key(a, pygame.K_TAB)
                a.draw()
            self.key(a, pygame.K_RETURN)
            self.settle(a) if where == "draw" else None
        self.assertTrue(g.players[me].grid[6].up)

    def test_second_press_during_a_drag_is_ignored(self):
        # A finger on a touchscreen also counts as a press. This used to crash the next frame.
        a = self.ready("person", "person")
        t = a.table
        self.mouse(a, pygame.MOUSEBUTTONDOWN, self.at(a, "draw"))
        self.mouse(a, pygame.MOUSEMOTION, EMPTY_TABLE)
        card = t.game.held
        a.draw()
        for where in ("discard", (t.game.current, 4), None):
            self.mouse(a, pygame.MOUSEBUTTONDOWN, self.at(a, where) if where else (1178, 832))
            a.draw()
            self.assertEqual((t.game.phase, t.game.held, t.drag.moved, a.top), (DRAWN, card, True, t))

    def test_enter_during_a_drag_is_ignored(self):
        a = self.ready("person", "person")
        g, me = a.table.game, a.table.game.current
        self.click(a, self.at(a, "draw"))
        self.settle(a)
        card = g.held
        self.mouse(a, pygame.MOUSEBUTTONDOWN, self.at(a, "held"))
        self.mouse(a, pygame.MOUSEMOTION, EMPTY_TABLE)
        a.draw()
        a.ui.focus = ("card", "discard")
        self.key(a, pygame.K_RETURN)
        self.assertEqual(g.phase, DRAWN)
        self.mouse(a, pygame.MOUSEBUTTONUP, self.at(a, (me, 4)))
        self.assertEqual(g.players[me].grid[4].value, card)

    def test_losing_the_mouse_or_a_dialog_during_a_drag_gives_the_card_back(self):
        a = self.ready("person", "person")
        for start in ("discard", "draw"):
            for stop in (lambda: a.handle(pygame.event.Event(pygame.WINDOWFOCUSLOST)), a.pause):
                self.mouse(a, pygame.MOUSEBUTTONDOWN, self.at(a, start if a.table.game.held is None else "held"))
                self.mouse(a, pygame.MOUSEMOTION, EMPTY_TABLE)
                stop()
                if a.top is not a.table:
                    a.pop()
                self.wait(a, 600)
                self.settle(a)
                self.assertIsNone(a.table.drag)
                self.same(a)

    def test_every_pixel_of_a_drawn_card_can_be_clicked(self):
        for size in ((1600, 900), (1283, 727), (1000, 900), (801, 453)):
            t = self.ready("person", "person", size=size).table
            for i in range(12):
                r = t.app.ui.px(t.rect((t.viewer, i)))
                for pos in (r.topleft, (r.right - 1, r.bottom - 1)):
                    self.assertEqual(t.spot(pos), (t.viewer, i), (size, i, pos))
                self.assertNotEqual(t.spot(r.bottomright), (t.viewer, i))

    def test_people_cannot_move_for_the_computer_and_computers_are_paced(self):
        a = self.app("hard", "person")
        t, g = a.table, a.table.game
        for where in ("draw", (0, 0), (1, 0)):
            self.click(a, self.at(a, where))
        ups = lambda: sum(c.up for p in g.players for c in p.grid)
        t.finish()
        before = ups()
        t.wait = 260
        a.update(200)
        self.assertEqual(ups(), before)
        a.update(100)
        self.assertEqual(ups(), before + 1)

    # --- messages ---

    def test_message_names_the_player_whose_column_cleared_in_the_final_reveal(self):
        a = self.ready("person", "person", "person")
        t = a.table
        g = t.game
        me, g.ender, other = g.current, (g.current + 1) % 3, (g.current + 2) % 3   # so `me` has the very last turn
        g.players[g.ender].grid = grid(*LOW)
        g.players[me].grid = grid(*LOW, down=(0,))
        g.players[other].grid = grid(5, 1, 2, 3, 5, 2, 3, 4, 5, 3, 4, 6, down=(0,))
        g.discard_pile[-1] = 9
        t.shown.grids = [[[c.value, c.up] for c in p.grid] for p in g.players]
        t.shown.discard[-1] = 9
        self.drag(a, self.at(a, "discard"), self.at(a, (me, 3)))
        self.assertEqual(g.phase, ROUND_OVER)
        self.settle(a)
        self.assertEqual(t.shown.news, f"{t.name(other)} cleared a column of 5s")
        self.assertIsInstance(a.top, Results)
        self.assertEqual(t.shown.totals, [p.total for p in g.players])
        self.same(a)

    def test_reshuffle_is_shown_and_told(self):
        a = self.ready("person", "person")
        t, g = a.table, a.table.game
        g.discard_pile, g.draw_pile = g.draw_pile + g.discard_pile, []
        t.shown.discard, t.shown.pile = list(g.discard_pile), 0
        self.click(a, self.at(a, "draw"))
        self.settle(a)
        self.assertEqual(t.shown.news, f"The discards were shuffled. {t.name(g.current)} drew a {g.held}")
        self.same(a)

    # --- screens ---

    def test_from_the_menu_into_a_game_and_back(self):
        a = self.app()
        self.press(a, "Play")
        self.press(a, ("add", 4))
        self.press(a, ((4, "hard")))
        self.press(a, "Start game")
        t = a.table
        self.assertEqual([s["kind"] for s in t.seats], ["person", "medium", "medium", "medium", "hard"])
        self.assertEqual(a.settings.seats, t.seats)
        self.key(a, pygame.K_ESCAPE)
        self.wait(a, 300)
        self.assertIsInstance(a.top, Pause)
        self.press(a, "Leave game")
        self.assertIsInstance(a.top, Question)      # asks first
        self.press(a, "Keep playing")
        self.press(a, "Resume")
        self.assertIs(a.top, t)
        a.handle(pygame.event.Event(pygame.QUIT))
        self.assertTrue(a.running)
        self.wait(a, 300)
        self.press(a, "Keep playing")
        a.leave_game()
        self.wait(a, 300)
        self.press(a, "Leave game")
        self.assertIsInstance(a.top, Menu)
        self.press(a, "Quit")
        self.assertFalse(a.running)

    def test_double_clicks_press_a_button_once(self):
        # The second click used to hit whatever came next: nine seats, a removed player, or a crash.
        a = self.app()
        a.settings.seats = seats(*["easy"] * 7)
        a.push(Setup(a))
        self.wait(a, 300)
        pos = next(w for w in a.ui.widgets if w.id == ("add", 7)).rect.center
        for _ in range(3):
            self.click(a, pos)
            a.draw()
        self.assertEqual([s["kind"] for s in a.top.seats], ["easy"] * 7 + ["medium"])
        self.wait(a, 300)
        for _ in range(3):
            self.click(a, next(w for w in a.ui.widgets if w.id == ("remove", 0)).rect.center if a.ui.widgets else pos)
        self.assertEqual(len(a.top.seats), 7)
        a = self.app("person", "person")
        a.table.game.ender = 0
        a.table.game._score_round()
        a.table.show_results()
        self.wait(a, 3000)
        pos = next(w for w in a.ui.widgets if w.id == "Start round 2").rect.center
        for _ in range(3):
            self.click(a, pos)
            a.draw()
        self.assertEqual((a.table.game.round, a.table.game.phase, a.top), (2, SETUP, a.table))

    def test_names_can_be_typed(self):
        a = self.app()
        self.press(a, "Play")
        s = a.top
        self.press(a, ("name", 1))
        for _ in range(5):
            self.key(a, pygame.K_BACKSPACE)
        for text in ("Zoë", "\n", "漢", " the 1st of all"):      # signs the font doesn't have are left out
            a.handle(pygame.event.Event(pygame.TEXTINPUT, text=text))
        self.key(a, pygame.K_RETURN)
        self.assertEqual(s.seats[1]["name"], "Zoë the 1st")
        self.press(a, ("name", 1))
        for _ in range(20):
            self.key(a, pygame.K_BACKSPACE)
        self.press(a, ("face", 2))         # clicking elsewhere ends typing; an empty name is not taken over
        self.assertEqual((s.editing, s.seats[1]["name"]), (None, "Zoë the 1st"))
        self.assertEqual(len({p["avatar"] for p in s.seats}), 4)
        self.assertEqual([p["name"] for p in tell_apart([{"name": n} for n in ("Mia", "mia", "Mia 2", "Twelve chars", "Twelve chars")])],
                         ["Mia", "mia 2", "Mia 2 2", "Twelve chars", "Twelve cha 2"])

    def test_settings_by_mouse_and_keyboard(self):
        with tempfile.TemporaryDirectory() as folder:
            a = self.app()
            a.settings = a.audio.settings = Settings.load(Path(folder) / "new" / "settings.json")
            a.options()
            self.wait(a, 300)
            w = next(w for w in a.ui.widgets if w.id == "music")
            self.drag(a, w.rect.center, (w.rect.x + 16, w.rect.centery))
            self.assertEqual((a.settings.music, a.settings.music_on), (0, False))
            self.wait(a, 300)
            self.press(a, "music_on")
            self.press(a, ("speed", "fast"))
            self.press(a, "less")
            a.ui.focus = "effects"
            a.draw()
            self.key(a, pygame.K_LEFT)
            old = Settings.load(a.settings.path)
            self.assertEqual((old.music_on, old.music), (True, 50))
            self.assertEqual((old.music_on, old.effects, old.speed, old.less_motion), (True, 75, "fast", True))
            self.assertIsInstance(a.top, Options)

    def test_full_screen_uses_the_whole_monitor_and_goes_back(self):
        # pygame's own toggle switched the monitor to 1024x768 when the window was small.
        a = self.app("person", "easy", size=(1000, 640))
        for size in (pygame.display.get_desktop_sizes()[0], (1000, 640)):
            self.key(a, pygame.K_F11)
            a.draw()
            self.assertEqual(a.window.get_size(), size)

    def test_holding_a_key_counts_once(self):
        a = self.app("person", "easy", size=(1000, 640))
        for key, check in ((pygame.K_F11, lambda: a.settings.fullscreen), (pygame.K_ESCAPE, lambda: isinstance(a.top, Pause))):
            for _ in range(4):
                a.handle(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0))
                self.wait(a, 300)
                self.assertTrue(check())
            a.handle(pygame.event.Event(pygame.KEYUP, key=key, mod=0))
        self.key(a, pygame.K_F11)

    def test_dialogs_keep_the_music(self):
        a = self.app("person", "easy")
        for dialog in (a.pause, a.options, a.credits, a.help):
            dialog()
            self.wait(a, 100)
            self.assertEqual(a.audio.next, "game_1")

    def test_resizing_does_not_pile_up_images(self):
        a = self.app("person", "easy")
        used = len(a.ui.cache)
        for w in range(1000, 1010):
            a.window = a.ui.window = pygame.display.set_mode((w, 700), pygame.RESIZABLE)
            a.draw()
        self.assertLessEqual(len(a.ui.cache), used)

    def test_nothing_overlaps_on_the_table(self):
        for n in range(2, 9):
            t = self.app("person", *["easy"] * (n - 1)).table
            boards = [t.board(i).union(t.board(i).move(0, -42)) for i in range(n)]
            boards += [t.rect(p) for p in t.piles]
            boards += [pygame.Rect(62, 404, 484, 130), pygame.Rect(1090, 408, 440, 452)] if n <= 4 else [
                pygame.Rect(62, 376, 470, 136), pygame.Rect(1060, 416, 468, 58)]
            for i, r in enumerate(boards):
                self.assertTrue(pygame.Rect(0, 0, W, H).contains(r), (n, i))
                self.assertEqual(r.collidelistall(boards), [i], (n, i))

    # --- whole games ---

    def test_whole_computer_game_on_screen(self):
        a = self.app(*["easy", "medium", "hard"] * 2)
        rounds = 0
        for step in range(60_000):
            t = a.table
            if t and a.top is t:
                a.update(40)
                a.now += 1000
                if t.plan and t.skip_from is not None and t.game.round > 1:
                    t.finish()
                if step % 60 == 0:
                    a.draw()
                if not t.plan:
                    self.same(a)
            elif isinstance(a.top, Results):
                self.wait(a, 300)
                self.click(a, EMPTY_TABLE)             # skips the counting
                rounds += 1
                self.assertEqual(a.table.game.round, rounds)
                self.press(a, "See the winner" if t.game.phase == GAME_OVER else f"Start round {rounds + 1}")
            else:
                break
        self.assertIsInstance(a.top, Winner)
        self.wait(a, 300)
        self.press(a, "Play again")
        self.assertEqual((a.top, len(a.table.seats)), (a.table, 6))

    def test_wild_input_never_breaks_the_game(self):
        """Random clicks, drags, keys, pauses and window sizes, at any moment, also in the middle of animations."""
        for seed, kinds in enumerate((["person", "medium"], ["person"] * 3 + ["easy"], ["person", "hard"] * 4)):
            rng = random.Random(seed)
            a = self.app(*kinds, size=(800, 450))
            moves = 0
            for step in range(1100):
                t, g = a.table, a.table.game
                spots = ["draw", "discard", "held"] + [(g.current, i) for i in range(12)]
                where = lambda: self.at(a, rng.choice(spots)) if rng.random() < 0.9 else (rng.uniform(0, W), rng.uniform(0, H))
                what = rng.random()
                before = g.phase, g.current, g.turns
                if what < 0.5:
                    self.mouse(a, pygame.MOUSEMOTION, where())
                    self.click(a, where())
                elif what < 0.7:
                    self.mouse(a, pygame.MOUSEBUTTONDOWN, where())
                    for _ in range(rng.randrange(4)):
                        self.mouse(a, pygame.MOUSEMOTION, where())
                        if rng.random() < 0.3:
                            a.draw()
                            self.key(a, pygame.K_TAB)
                            self.key(a, pygame.K_RETURN)
                        a.update(rng.randrange(60))
                    self.mouse(a, pygame.MOUSEBUTTONUP, where())
                elif what < 0.72:
                    self.key(a, rng.choice((pygame.K_ESCAPE, pygame.K_TAB, pygame.K_RETURN, pygame.K_LEFT, pygame.K_SPACE)))
                elif what < 0.73:
                    size = rng.choice(((800, 450), (640, 480), (900, 400)))
                    a.window = a.ui.window = pygame.display.set_mode(size, pygame.RESIZABLE)
                moves += before != (g.phase, g.current, g.turns)
                a.update(rng.choice((0, 16, 16, 50, 400)))
                if step % 4 == 0:
                    a.draw()
                if a.table is not t or a.top is not t or t.handover:       # a dialog came up: on with the game
                    a.audio_off = False
                    if a.table is not t:
                        a = self.app(*kinds, size=(800, 450))
                    elif isinstance(a.top, Results) and g.phase == ROUND_OVER:
                        a.top.next()
                    elif t.handover:
                        t.ready()
                    else:
                        while a.top is not t:
                            a.pop()
                elif not t.plan and not t.drag and not t.lifted:
                    self.same(a)
                cards = sum(c is not None for p in g.players for c in p.grid) + len(g.draw_pile) + len(g.discard_pile)
                self.assertEqual(cards + (g.held is not None), 150)
            self.assertGreater(moves, 30)


class Sounds(unittest.TestCase):
    def setUp(self):
        pygame.init()
        if not pygame.mixer.get_init():
            pygame.mixer.init(44100, -16, 2, 512)

    def test_every_sound_in_the_game_has_a_file(self):
        audio = Audio(Settings())
        self.assertEqual(set(audio.takes), set(EFFECTS))
        code = "".join((FOLDER.parents[1] / f).read_text("utf-8") for f in ("main.py", "table.py", "screens.py"))
        self.assertEqual({n for n in EFFECTS if f'sound("{n}"' not in code}, set())
        for track in ("menu", "game_1", "game_2", "tense", "fanfare"):
            self.assertTrue((FOLDER / "music" / f"{track}.ogg").exists(), track)

    def test_silent_without_files_or_a_sound_device(self):
        with tempfile.TemporaryDirectory() as empty:
            audio = Audio(Settings(), empty)
        audio.play("deal")
        for off in (False, True):
            audio.on = audio.on and not off
            for track in ("menu", "tense"):
                audio.music(track)
                for _ in range(100):
                    audio.update(50)
            audio.volumes()

    def test_a_track_asked_for_again_during_the_fade_comes_back(self):
        audio = Audio(Settings())
        for track in ("menu", "game_1", "menu"):
            audio.music(track)
            audio.update(16)
        for _ in range(300):
            if audio.playing:
                break
            pygame.time.wait(5)
            audio.update(16)
        self.assertEqual(audio.playing, "menu")
        self.assertTrue(pygame.mixer.music.get_busy())

    def test_music_gets_softer_under_signals_and_mute_is_mute(self):
        s = Settings(music=50)
        audio = Audio(s)
        volume = lambda: round(pygame.mixer.music.get_volume(), 1)
        audio.update(16)
        audio.play("round_ending")
        for _ in range(30):
            audio.update(16)
        self.assertEqual(volume(), 0.2)
        for _ in range(200):
            audio.update(16)
        self.assertEqual(volume(), 0.5)
        s.music_on = s.effects_on = False
        audio.volumes()
        self.assertEqual((volume(), audio.takes["flip"][0].get_volume()), (0, 0))


class Remembered(unittest.TestCase):
    def test_settings_survive_a_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "deep" / "settings.json"
            s = Settings.load(file)
            s.music, s.speed, s.seats = 5, "slow", seats("easy", "person", "hard")
            s.save()
            self.assertEqual(Settings.load(file), s)
            self.assertEqual([p.name for p in file.parent.iterdir()], ["settings.json"])

    def test_damaged_settings_are_harmless(self):
        good = Settings(path=None)
        one = {"name": "A", "kind": "easy", "avatar": 0}
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "settings.json"
            for text in (b"", b"{", b"\xff\xfe\x00", b"[]", b"null", b'{"music": "loud", "effects": 1e400, "speed": [], "seats": 3}',
                         b'{"music_on": 1, "less_motion": "yes", "seats": [null, null]}', b"[" * 100_000,
                         *(('{"seats": %s}' % s).replace("'", '"').encode() for s in (
                             [one], [one, one], [one, {**one, "avatar": 8}], [one, {**one, "avatar": 1, "name": " "}],
                             [one, {"avatar": 1}], [one, {**one, "avatar": 1, "kind": "god"}],
                             [one, {**one, "avatar": 1, "name": "x" * 13}]))):
                file.write_bytes(text)
                s = Settings.load(file)
                s.path = None
                self.assertEqual(s, good, text[:60])
            file.write_text('{"music": 900, "effects": -4}')
            self.assertEqual((Settings.load(file).music, Settings.load(file).effects), (100, 0))
            self.assertEqual(Settings.load(folder).seats, default_seats())     # a folder where the file should be
            Settings(path=Path(folder)).save()                                 # can't be written: no crash


if __name__ == "__main__":
    unittest.main()
