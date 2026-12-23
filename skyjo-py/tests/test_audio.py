"""Every sound loads in pygame-ce and has the length and level written down in assets/audio/audio.json."""
import array
import json
import math
import os
import unittest
from pathlib import Path

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

AUDIO = Path(__file__).resolve().parent.parent / "assets" / "audio"
LISTED = json.loads((AUDIO / "audio.json").read_text())


def decibels(value):
    return 20 * math.log10(max(value, 1) / 32768)


class Audio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.mixer.quit()
        pygame.mixer.init(44100, -16, 2, allowedchanges=0)

    @classmethod
    def tearDownClass(cls):
        pygame.mixer.quit()

    def test_list_matches_folder(self):
        found = {p.relative_to(AUDIO).with_suffix("").as_posix() for p in AUDIO.rglob("*.ogg")}
        self.assertEqual(found, set(LISTED))

    def test_length_and_level(self):
        for name, want in LISTED.items():
            with self.subTest(name):
                sound = pygame.mixer.Sound(AUDIO / f"{name}.ogg")
                samples = array.array("h", sound.get_raw())
                few = samples[::11]  # odd step, so both channels count
                self.assertAlmostEqual(len(samples) / 2 / 44100, want["seconds"], delta=.002)
                self.assertAlmostEqual(decibels(math.sqrt(sum(s * s for s in few) / len(few))), want["rms_db"], delta=.5)
                self.assertLess(decibels(max(max(samples), -min(samples))), -5)

    def test_music_streams(self):
        for name in LISTED:
            if name.startswith("music/"):
                pygame.mixer.music.load(AUDIO / f"{name}.ogg")
                pygame.mixer.music.play(-1)
                self.assertTrue(pygame.mixer.music.get_busy())
                pygame.mixer.music.stop()

    def test_effects_are_louder_than_music(self):
        """At their loudest moment, against the average of every looping track. Only the hover tick may hide."""
        loudest_track = max(item["lufs"] for item in LISTED.values() if item["loop"])
        for name, item in LISTED.items():
            if name.startswith("sfx/") and name != "sfx/button_hover":
                self.assertGreater(item["loudest_100ms"], loudest_track + 3, name)


if __name__ == "__main__":
    unittest.main()
