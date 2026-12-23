"""Music and sound effects. Without a sound device or without a file the game simply stays silent."""
import random
from pathlib import Path

import pygame

FOLDER = Path(__file__).parent / "assets" / "audio"
# The names used in the game. sfx/<name>.ogg, or <name>_1.ogg, <name>_2.ogg ... for several takes of one sound.
EFFECTS = ("deal", "draw", "flip", "pickup", "place", "discard", "illegal", "column_clear", "your_turn", "round_ending",
           "score_tick", "score_total", "round_won", "game_won", "button_hover", "button_press", "dialog_open",
           "dialog_close")
GAIN = {"deal": 0.6}       # quieter than their files; everything else plays as it is, times the player's volume
GAP = {"deal": 60}         # ms between two starts of the same sound
DUCK = {"round_ending": 2400, "round_won": 2400, "score_tick": 300, "score_total": 1200}    # ms with softer music
SOFT = 0.4                 # how loud the music is during those
LATER = {"tense": 1400}    # ms of silence before a track, on top of the fade: the last-turns signal comes first
# music/<name>.ogg: menu, game_1 and game_2 (they take turns, one per round), tense (last turns), fanfare (winner)
ONCE = ("fanfare",)
FADE = 600  # ms


class Audio:
    def __init__(self, settings, folder=FOLDER):
        self.settings, self.folder = settings, Path(folder)
        self.takes, self.last = {}, {}
        self.playing = self.next = None      # tracks: the one that plays, the one that should
        self.wait = self.now = self.soft_until = 0
        self.level = 1.0                     # goes down to SOFT and up again
        self.started = {}                    # when each effect was last played
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2, 512)
            pygame.mixer.set_num_channels(16)
        except pygame.error:
            self.on = False
            return
        self.on = True
        for name in EFFECTS:
            files = [self.folder / "sfx" / f"{name}.ogg", *sorted((self.folder / "sfx").glob(f"{name}_[0-9]*.ogg"))]
            for f in files:
                try:
                    if f.exists():
                        self.takes.setdefault(name, []).append(pygame.mixer.Sound(f))
                except pygame.error:
                    pass
        self.volumes()

    def volumes(self):
        """Call after a change in the settings."""
        if self.on:
            s = self.settings
            pygame.mixer.music.set_volume(s.music / 100 * self.level if s.music_on else 0)
            for name, takes in self.takes.items():
                for t in takes:
                    t.set_volume(s.effects / 100 * GAIN.get(name, 1) if s.effects_on else 0)

    def play(self, name, take=None):
        """take: which one of several; otherwise any, but never the same twice in a row."""
        takes = self.takes.get(name)
        if not takes or not self.settings.effects_on or self.now - self.started.get(name, -999) < GAP.get(name, 1):
            return
        others = [t for t in takes if t is not self.last.get(name)]
        self.last[name] = random.choice(others or takes) if take is None else takes[min(take, len(takes) - 1)]
        self.last[name].play()
        self.started[name] = self.now
        self.soft_until = max(self.soft_until, self.now + DUCK.get(name, 0))

    def music(self, name):
        """Fade over to another piece. Asking again for the one that is playing does nothing."""
        if self.on and name != self.next:
            self.next, self.wait = name, LATER.get(name, 0)
            self.playing = None      # fading out: whatever is wanted now has to be loaded, even the same track again
            pygame.mixer.music.fadeout(FADE)

    def update(self, ms):
        if not self.on:
            return
        self.now += ms
        goal = SOFT if self.now < self.soft_until else 1.0
        if self.level != goal:
            step = ms / 300
            self.level = max(goal, self.level - step) if goal < self.level else min(goal, self.level + step)
            self.volumes()
        if self.playing == self.next or pygame.mixer.music.get_busy():   # loading during the fade would freeze the game
            return
        self.wait -= ms
        if self.wait <= 0:
            self.playing = self.next
            file = self.folder / "music" / f"{self.next}.ogg"
            try:
                if file.exists():
                    pygame.mixer.music.load(file)
                    pygame.mixer.music.play(0 if self.next in ONCE else -1, fade_ms=0 if self.next in ONCE else FADE)
            except pygame.error:
                pass
