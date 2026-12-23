"""Skyjo: the window, the stack of screens and the input. The rules are in rules.py, the game table in table.py,
the other screens in screens.py, drawing in ui.py."""
import math
import os
import random
import sys

os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")    # sharp on scaled Windows desktops

import pygame

from audio import Audio
from rules import GAME_OVER
from screens import Credits, Help, Menu, Options, Pause, Question, Results, Setup, Winner, tell_apart
from settings import Settings
from table import Table
from ui import UI, H, W, ease_out

GUARD = 250        # ms after a screen change in which presses do nothing, so a double click can't hit what comes next
REPEAT = (pygame.K_BACKSPACE, pygame.K_TAB, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN, None)   # keys that
# do their work again and again while they are held; None is typed text
FADE = 220         # ms from one screen to the next


class App:
    def __init__(self, settings=None, size=None, seed=None):
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        pygame.display.set_caption("Skyjo")
        self.settings = settings or Settings.load()
        if size is None:
            desk_w, desk_h = pygame.display.get_desktop_sizes()[0]
            scale = min(desk_w * 0.9 / W, desk_h * 0.85 / H)
            size = int(W * scale), int(H * scale)
        self.window = pygame.display.set_mode(size, pygame.RESIZABLE)
        self.windowed = None          # window size to go back to from full screen
        self.ui = UI(self.window)
        pygame.display.set_icon(pygame.transform.smoothscale(self.ui.sources["cards/back"], (43, 64)))
        pygame.key.set_repeat(400, 40)
        pygame.key.stop_text_input()
        self.audio = Audio(self.settings)
        self.audio_off = False        # while animations are being skipped
        self.rng = random.Random(seed)
        self.now = 0                  # ms since the start, counted by update()
        self.guard = 0
        self.mouse = None             # window position, None when the mouse is outside
        self.old = None               # the last picture of the screen before, while fading
        self.fade = 0
        self.behind = None            # still picture under an overlay
        self.running = True
        self.down = set()             # keys held down
        self.screens = [Menu(self)]
        if self.settings.fullscreen:
            self.set_fullscreen(True)

    # --- screens ---

    @property
    def top(self):
        return self.screens[-1]

    @property
    def table(self):
        return next((s for s in self.screens if isinstance(s, Table)), None)

    def change(self):
        """Call before the picture changes: fades over, and ignores presses for a moment."""
        self.old, self.fade = self.window.copy(), FADE
        self.behind = None
        self.hold()
        self.ui.focus = None

    def hold(self):
        """What is under the mouse changes: the second half of a double click must not hit it."""
        self.guard = self.now + GUARD
        self.ui.widgets = []
        self.ui.hover = self.ui.pressed = None

    def push(self, screen):
        self.change()
        if self.table:
            self.table.cancel()
        self.screens.append(screen)
        if screen.overlay:
            self.sound("dialog_open")

    def pop(self):
        self.change()
        if self.top.overlay:
            self.sound("dialog_close")
        self.screens.pop()

    def set_screens(self, *screens):
        self.change()
        self.screens = list(screens)

    def start(self, seats):
        self.change()
        self.screens = [Table(self, tell_apart([dict(s) for s in seats]), random.Random(self.rng.random()))]

    def to_menu(self):
        self.set_screens(Menu(self))

    def change_players(self):
        self.set_screens(Menu(self), Setup(self))

    def show_results(self, table):
        self.push(Results(self, table))

    def winner(self, table):
        self.set_screens(Winner(self, table))

    def help(self):
        self.push(Help(self))

    def options(self):
        self.push(Options(self))

    def credits(self):
        self.push(Credits(self))

    def pause(self):
        self.push(Pause(self))

    @property
    def at_stake(self):
        """A game that would be lost."""
        return self.table is not None and self.table.game.phase != GAME_OVER

    def leave_game(self):
        if self.at_stake:
            self.push(Question(self, "Leave this game?", "It can't be continued later, and the scores are lost.", "Leave game",
                               self.to_menu))
        else:
            self.to_menu()

    def quit(self):
        """The window's X, Alt+F4 or the menu. During a game it asks once; closing again closes."""
        if self.at_stake and not isinstance(self.top, Question):
            self.push(Question(self, "Quit Skyjo?", "This game can't be continued later, and the scores are lost.", "Quit",
                               self.stop))
        else:
            self.stop()

    def stop(self):
        self.running = False

    # --- sound and window ---

    def sound(self, name, take=None):
        if not self.audio_off:
            self.audio.play(name, take)

    def sound_buttons(self, x, y, d=56):
        s = self.settings
        self.ui.icon_button("sound" if s.effects_on else "sound_off", x, y, lambda: self.mute("effects"), d, "sound")
        self.ui.icon_button("music" if s.music_on else "music_off", x + 66, y, lambda: self.mute("music"), d, "music")
        self.ui.icon_button("windowed" if s.fullscreen else "fullscreen", x + 132, y, self.toggle_fullscreen, d, "fullscreen")

    def mute(self, what):
        s = self.settings
        on = not getattr(s, what + "_on")
        setattr(s, what + "_on", on)
        if on and getattr(s, what) == 0:
            setattr(s, what, 50)
        s.save()
        self.audio.volumes()

    def set_fullscreen(self, on):
        # Not pygame's own toggle: from a small window that switches the monitor to a low resolution.
        if on:
            self.windowed = self.window.get_size()
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.window = pygame.display.set_mode(self.windowed or (1280, 720), pygame.RESIZABLE)
            self.windowed = None
        self.ui.window = self.window
        self.old = self.behind = None

    def toggle_fullscreen(self):
        self.settings.fullscreen = not self.settings.fullscreen
        self.settings.save()
        self.set_fullscreen(self.settings.fullscreen)
        self.hold()

    # --- input: positions are window pixels, compared with the places as they were last drawn ---

    def widget(self, pos):
        return next((w for w in reversed(self.ui.widgets) if w.mouse and self.ui.px(w.rect).collidepoint(pos)), None)

    def point(self, pos):
        """The mouse is here now."""
        self.mouse = pos
        self.ui.fit()
        w = self.widget(pos)
        new = w.id if w else None
        if new != self.ui.hover:
            self.ui.hover = new
            if w and not self.ui.pressed:
                self.sound("button_hover")

    def slide(self, w, pos):
        x = self.ui.to_canvas(pos)[0]
        w.slide(max(0, min(1, (x - w.rect.x - 16) / (w.rect.w - 32))))

    def press(self, pos):
        if self.now < self.guard:
            return
        self.point(pos)
        self.ui.focus = None
        if getattr(self.top, "drag", None):
            return
        if getattr(self.top, "press_skips", lambda: False)():
            return
        w = self.widget(pos)
        if w:
            self.ui.pressed = w.id
            if w.slide:
                self.slide(w, pos)
            else:
                self.sound("button_press")
        elif isinstance(self.top, Table):
            self.top.press(pos)
        elif hasattr(self.top, "outside"):
            self.top.outside()

    def release(self, pos):
        self.point(pos)
        id, self.ui.pressed = self.ui.pressed, None
        if id is not None:
            w = self.widget(pos)
            if self.slider(id):
                self.settings.save()
                self.sound("button_press")
            elif w and w.id == id:
                self.use(w)
        elif isinstance(self.top, Table):
            self.top.release(pos)

    def slider(self, id):
        return next((w for w in self.ui.widgets if w.id == id and w.slide), None)

    def use(self, w):
        self.ui.widgets = []      # gone until the next picture, so nothing can be pressed twice
        w.action()

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.quit()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.press(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.release(event.pos)
        elif event.type == pygame.MOUSEMOTION:
            self.point(event.pos)
            self.ui.focus = None
            w = self.slider(self.ui.pressed)
            if w:
                self.slide(w, event.pos)
            elif isinstance(self.top, Table):
                self.top.motion(event.pos)
        elif event.type == pygame.WINDOWLEAVE:
            self.mouse = self.ui.hover = None
        elif event.type == pygame.KEYUP:
            self.down.discard(event.key)
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.down.clear()
            self.ui.pressed = None
            if isinstance(self.top, Table) and self.top.drag:
                self.top.cancel()
        elif event.type in (pygame.KEYDOWN, pygame.TEXTINPUT):
            self.key(event)

    def key(self, event):
        key = getattr(event, "key", None)
        if key in self.down and key not in REPEAT:
            return
        self.down.add(key)
        if key == pygame.K_F11:
            return self.toggle_fullscreen()
        if getattr(self.top, "key", lambda e: False)(event) or key is None:
            return
        if key == pygame.K_ESCAPE:
            if isinstance(self.top, Table):
                if not self.top.cancel():
                    self.pause()
            elif self.now >= self.guard:
                self.top.back()
        elif key in (pygame.K_TAB, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
            self.move_focus(key, event)
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) and self.now >= self.guard:
            w = next((w for w in self.ui.widgets if w.id == self.ui.focus and w.action), None)
            if w:
                self.sound("button_press")
                self.use(w)

    def move_focus(self, key, event):
        ui = self.ui
        if not ui.widgets:
            return
        at = next((w for w in ui.widgets if w.id == ui.focus), None)
        if at and at.slide and key in (pygame.K_LEFT, pygame.K_RIGHT):
            value = getattr(self.settings, at.id) + (5 if key == pygame.K_RIGHT else -5)
            at.slide(max(0, min(100, value)) / 100)
            self.settings.save()
        elif at is None:
            ui.focus = ui.widgets[-1 if isinstance(self.top, Table) and self.top.targets() else 0].id
        elif key == pygame.K_TAB:
            step = -1 if getattr(event, "mod", 0) & pygame.KMOD_SHIFT else 1
            ui.focus = ui.widgets[(ui.widgets.index(at) + step) % len(ui.widgets)].id
        else:
            dx, dy = {pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1)}[key]

            def far(w):
                x, y = w.rect.centerx - at.rect.centerx, w.rect.centery - at.rect.centery
                along = x * dx + y * dy
                return along + 2.5 * abs(x * dy + y * dx) if along > 4 else math.inf
            best = min(ui.widgets, key=far)
            if far(best) < math.inf:
                ui.focus = best.id

    # --- every frame ---

    def update(self, ms):
        self.now += ms
        self.ui.time += ms
        self.fade -= ms
        self.audio.update(ms)
        music = next((s.music for s in reversed(self.screens) if s.music), None)
        self.audio.music(music)
        self.top.update(ms)

    def draw(self):
        ui = self.ui
        ui.fit()
        if getattr(self.top, "overlay", False):
            if not self.behind or self.behind.get_size() != ui.size:    # it stands still, so it is drawn only once
                next(s for s in reversed(self.screens) if not getattr(s, "overlay", False)).draw()
                ui.dim(150)
                self.behind = self.window.copy()
            self.window.blit(self.behind, (0, 0))
            ui.shift = 0 if self.settings.less_motion else round(26 * (1 - ease_out(min(1, self.top.age / 200))))
        ui.widgets = []
        self.top.draw()
        ui.shift = 0
        if self.old and self.fade > 0 and self.old.get_size() == ui.size:
            ui.blit(self.old, (0, 0), 255 * self.fade / FADE)
        else:
            self.old = None

    def run(self):
        clock = pygame.time.Clock()
        while self.running:
            ms = min(clock.tick(60), 50)       # after a hitch, or while the window is being moved, don't jump
            for event in pygame.event.get():
                self.handle(event)
            if not pygame.display.get_active():     # minimised
                continue
            self.update(ms)
            self.draw()
            pygame.display.flip()
        pygame.quit()


if __name__ == "__main__":
    App().run()
    sys.exit()
