"""Music and sound effects. Without a sound device or without a file the game simply stays silent."""
import random
from pathlib import Path

import pygame

FOLDER = Path(__file__).parent / "assets" / "audio"
# The names used in the game. sfx/<name>.ogg, or <name>_1.ogg, <name>_2.ogg ... for several takes of one sound.
EFFECTS = ("deal", "draw", "flip", "pickup", "place", "discard", "illegal", "column_clear", "your_turn", "round_ending",
           "score_tick", "score_total", "round_won", "game_won", "button_hover", "button_press", "dialog_open",
           "dialog_close")
# music/<name>.ogg: menu, game_1 and game_2 (they take turns, one per round), tense (last turns), fanfare (winner)
ONCE = ("fanfare",)
FADE = 500  # ms


class Audio:
    def __init__(self, settings, folder=FOLDER):
        self.settings, self.folder = settings, Path(folder)
        self.takes, self.last, self.playing, self.next, self.wait = {}, {}, None, None, 0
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
            pygame.mixer.music.set_volume(s.music / 100 if s.music_on else 0)
            for takes in self.takes.values():
                for t in takes:
                    t.set_volume(s.effects / 100 if s.effects_on else 0)

    def play(self, name):
        takes = self.takes.get(name)
        if takes and self.settings.effects_on:
            others = [t for t in takes if t is not self.last.get(name)]  # never the same take twice in a row
            self.last[name] = random.choice(others or takes)
            self.last[name].play()

    def music(self, name):
        """Fade over to another piece. Asking again for the one that is playing does nothing."""
        if self.on and name != self.next:
            self.next, self.wait = name, FADE if self.playing else 0
            pygame.mixer.music.fadeout(FADE)

    def update(self, ms):
        if not self.on or self.playing == self.next:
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
