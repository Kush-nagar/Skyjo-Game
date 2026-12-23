"""Composes and renders the soundtrack. `python music.py` makes every track, `python music.py menu tense` just those."""
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from dsp import (INST, SR, VCSL, compress, db, fade, fit, hp, limit, lp, lufs, map_folder, midi, pan, play,
                 reverb, room, save, shelf)

NOTE = r"_(?P<note>[A-G]#?\d)_"
CHORDS = {  # notes above the root, without the root itself: the bass plays that
    "maj9": (4, 7, 11, 14), "69": (4, 7, 9, 14), "9": (4, 7, 10, 14), "13": (4, 9, 10, 14), "7b9": (4, 7, 10, 13),
    "7alt": (4, 8, 10, 13), "9#11": (4, 6, 10, 14), "m9": (3, 7, 10, 14), "m7": (3, 7, 10, 17), "m69": (3, 7, 9, 14),
    "mM9": (3, 7, 11, 14), "m7b5": (3, 6, 10, 17), "dim7": (3, 6, 9, 12),
}
FIFTH = {"7alt": 8, "9#11": 7, "m7b5": 6, "dim7": 6}
ROOTS = {"C": 0, "Db": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}


def instruments():
    vsco, vibes = INST / "VSCO", INST / "more/Vibraphone"
    sax = VCSL / "Aerophones/Reed Aerophones/Tenor Saxophone"
    kit = INST / "virtuosity_drums/Programs/02-full-kit.sfz"
    brushes = INST / "swirly/Programs/Basic_kit.sfz"
    found = {
        "bass": INST / "meatbass/Programs/04_pizz.sfz",
        "rhodes": INST / "jlearman.jRhodes3c/jRhodes3c-looped-flac-sfz/_jRhodes-stereo-looped.sfz",
        "kit": kit, "cymbals": kit, "brushes": brushes, "stirs": brushes,
        "snaps": INST / "body_percussion/Programs/body.sfz",
        # Vibraphone and saxophone files are named an octave below what they sound.
        "vibes": map_folder(vibes / "Soft Mallets", NOTE + r"v(?P<vel>\d)", 1, .5),
        "vibes_hard": map_folder(vibes / "Hard Mallets", NOTE + r"v(?P<vel>\d)", 1, .5),
        "sax": map_folder(sax / "Non-Vibrato", NOTE + r"vl(?P<vel>\d)", 1),
        "sax_stab": map_folder(sax / "Staccato", NOTE + r"vl(?P<vel>\d)", 1),
        "piano": map_folder(VCSL / "Chordophones/Zithers/Grand Piano, Steinway B/Sus", NOTE + r"vl(?P<vel>\d)", 0, .25),
        "harmon": vsco / "TrumpetHarmonMuteSus.sfz", "trumpet": vsco / "TrumpetSus.sfz",
        "trumpet_stab": vsco / "TrumpetStac.sfz", "bone_stab": vsco / "TromboneStac.sfz",
        "bone": vsco / "TromboneSus.sfz", "tremolo": vsco / "ViolinEnsTrem.sfz", "low_tremolo": vsco / "CelloEnsTrem.sfz",
        "pizz": vsco / "ViolaEnsPizz.sfz", "strings": vsco / "ViolaEnsSusVib-Quiet.sfz",
        "low_strings": vsco / "ViolaEnsSusVib-Quiet.sfz", "timpani": vsco / "Timpani.sfz", "harp": vsco / "Harp.sfz",
    }
    # The player writes 16-bit files, so quiet instruments are turned up inside it to keep their noise floor low.
    # The timpani samples sound about half a semitone flat; tune corrects D and F, the two notes used here.
    for name, lines in BOOST.items():
        copy = found[name].with_name(f"boosted_{name}.sfz")
        copy.write_text(found[name].read_text().replace("<global>", f"<global>\n{lines}\n"))
        found[name] = copy
    return found


BOOST = {"kit": "global_volume=5", "cymbals": "global_volume=16", "brushes": "global_volume=18",
         "stirs": "global_volume=38", "snaps": "global_volume=30", "vibes": "global_volume=15",
         "vibes_hard": "global_volume=12", "sax": "global_volume=14", "sax_stab": "global_volume=16",
         "timpani": "global_volume=12\ntune=54", "piano": "global_volume=10"}


# Balance per instrument: loudness of its part in LUFS, pan, width, reverb send dB, seconds behind the beat, tone.
MIX = {
    "bass": (-24.5, 0, .2, -30, 0, lambda x: shelf(hp(x, 38), 1500, 2)),
    "rhodes": (-27, -.18, .9, -15, .006, lambda x: shelf(hp(x, 140), 3500, -2)),
    "piano": (-26, -.22, .8, -14, .006, lambda x: hp(x, 140)),
    "kit": (-27, 0, .9, -20, 0, lambda x: hp(x, 35)),
    "cymbals": (-32, .1, 1, -20, 0, lambda x: hp(x, 250)),
    "brushes": (-29, .05, .9, -19, .003, lambda x: hp(x, 40)),
    "stirs": (-36, .05, .9, -22, 0, lambda x: hp(x, 200)),
    "snaps": (-32, .25, .6, -11, .002, lambda x: hp(x, 400)),
    "vibes": (-23.5, .28, .8, -9, .008, lambda x: hp(x, 180)),
    "vibes_hard": (-24, .28, .8, -10, .006, lambda x: hp(x, 180)),
    "sax": (-27, -.3, .7, -10, .004, lambda x: shelf(hp(x, 120), 4000, -2)),
    "sax_stab": (-29, -.35, .7, -11, .004, lambda x: hp(x, 120)),
    "harmon": (-25.5, -.25, .6, -8, .010, lambda x: shelf(hp(x, 250), 4000, -2.5)),
    "trumpet": (-24, .3, .7, -10, .004, lambda x: shelf(hp(x, 200), 4500, -2)),
    "trumpet_stab": (-26, .35, .7, -10, .002, lambda x: shelf(hp(x, 200), 4500, -2)),
    "bone": (-26, -.4, .7, -11, .004, lambda x: hp(x, 90)),
    "bone_stab": (-27, -.4, .7, -11, .004, lambda x: hp(x, 90)),
    "tremolo": (-34, .4, .9, -10, 0, lambda x: hp(x, 250)),
    "low_tremolo": (-32, -.35, .9, -11, 0, lambda x: hp(x, 100)),
    "pizz": (-30, .4, .8, -10, 0, lambda x: hp(x, 200)),
    "strings": (-34, .4, 1, -9, 0, lambda x: hp(x, 200)),
    "low_strings": (-34, -.35, 1, -10, 0, lambda x: hp(x, 110)),
    "timpani": (-29, .1, .8, -12, 0, lambda x: hp(x, 40)),
    "harp": (-29, .45, .8, -9, 0, lambda x: hp(x, 150)),
}


class Song:
    """Notes are placed in beats from the start; swing moves the second eighth of each beat later."""

    def __init__(self, bpm, bars, chords, swing=0.5, seed=1):
        self.bpm, self.bars, self.swing = bpm, bars, swing
        self.rng = np.random.default_rng(seed)
        self.notes, self.gain, self.chords = {}, {}, []
        for bar, text in enumerate(chords.split("|")):
            parts = text.split()
            for i, c in enumerate(parts):
                root, kind = c.split(":")
                self.chords.append((bar * 4 + i * 4 / len(parts), 4 / len(parts), ROOTS[root], kind))
        assert bar + 1 == bars, (bar + 1, bars)

    def seconds(self, beat):
        whole, f = divmod(beat, 1)
        s = self.swing
        f = f * 2 * s if f < .5 else s + (f - .5) * 2 * (1 - s)
        return (whole + f) * 60 / self.bpm

    def add(self, inst, beat, length, key, vel, tight=False):
        jitter = 0 if tight else self.rng.normal(0, .004)
        top = {"bone": 67, "bone_stab": 67, "sax": 74, "sax_stab": 74}.get(inst, 127)  # highest comfortable note
        while key > top:
            key -= 12
        t = max(self.seconds(beat) + MIX[inst][4] + jitter, 0)
        end = self.seconds(beat + length)
        self.notes.setdefault(inst, []).append((t, end - self.seconds(beat), key, vel + self.rng.normal(0, 3)))

    def chord_at(self, beat):
        return next(c for c in self.chords if c[0] <= beat < c[0] + c[1])

    def line(self, inst, bar, text, vel, shift=0, legato=.95):
        """'r:.5 C5:.5 D5:1': note and length in beats. Offbeats and high notes are a touch stronger."""
        beat = bar * 4
        for token in text.split():
            name, length = token.split(":")
            length = float(length)
            if name != "r":
                k = midi(name)
                self.add(inst, beat, length * legato, k + shift, vel + (5 if beat % 1 else 0) + (k - 72) * .5)
            beat += length
        assert beat % 4 == 0, (bar, text, beat)

    def voicings(self, low=54, high=73):
        """One close voicing per chord, each moving as little as possible from the one before."""
        out, prev = [], None
        for start, length, root, kind in self.chords:
            pcs = sorted({(root + i) % 12 for i in CHORDS[kind]})
            options = []
            for k in range(low, high):
                if k % 12 in pcs:
                    i = pcs.index(k % 12)
                    v = [k]
                    for j in range(1, len(pcs)):
                        v.append(v[-1] + (pcs[(i + j) % len(pcs)] - v[-1]) % 12)
                    if v[-1] <= high:
                        options.append(v)
            goal = prev or [57, 60, 64, 67]
            best = min(options, key=lambda v: sum(abs(a - b) for a, b in zip(v, goal)) + 3 * (v[-1] - v[-2] == 1))
            out.append((start, length, best))
            prev = best
        return out

    def comp(self, inst, bars, patterns, vel, low=54, high=73):
        """Play chords in rhythm. A pattern is a list of (beat, length); they alternate bar by bar."""
        voiced = self.voicings(low, high)
        for bar in bars:
            busy = sum(bar * 4 <= c[0] < bar * 4 + 4 for c in self.chords) > 1  # two chords: play each where it falls
            for beat, length in [(0, 1.4), (2, 1.4)] if busy else patterns[bar % len(patterns)]:
                at = bar * 4 + beat
                # An offbeat at the end of a bar belongs to the next chord, as a pianist would anticipate it.
                look = (at + .5) % (self.bars * 4) if beat % 1 and beat >= 3.5 else at
                v = next(v for s, n, v in voiced if s <= look < s + n)
                for i, k in enumerate(v):
                    self.add(inst, at + i * .008, length, k, vel + (3 if i == len(v) - 1 else 0) - (4 if beat % 1 else 0))

    def bass_root(self, root, near):
        return min((k for k in range(28, 46) if k % 12 == root), key=lambda k: abs(k - near) + abs(k - 36) * .3)

    def walk(self, bars, vel=80):
        """Walking bass: root on the change, chord tones between, a neighbour note leading into the next root."""
        pos = 36
        chords = [c for c in self.chords if c[0] // 4 in bars]
        for start, length, root, kind in chords:
            nxt = self.chord_at((start + length) % (self.bars * 4))
            here = self.bass_root(root, pos)
            goal = self.bass_root(nxt[2], here)
            third, fifth = CHORDS[kind][0], FIFTH.get(kind, 7)
            up = goal >= here
            line = [here]
            if length >= 4:
                options = [(here + third, here + fifth), (here + fifth, here + third), (here + 12, here + fifth),
                           (here + 2 if kind[0] != "7" else here + third, here + third)]
                if not up:
                    options += [(here - 12 + fifth, here - 12 + third), (here + third, here + fifth)]
                options = [o for o in options if all(27 < k < 51 for k in o)]
                line += options[self.rng.integers(len(options))]
            if length >= 2:
                near = [goal - 1, goal + 1, goal + 7 if goal < 38 else goal - 5]
                near = [k for k in near if k != line[-1] and 27 < k < 51] or [goal + 1]
                line.append(min(near, key=lambda k: abs(k - line[-1]) + self.rng.uniform(0, 4)))
            for i, k in enumerate(line):
                self.add("bass", start + i, .93, k, vel + (4 if i == 0 else 0))
                if i == 2 and self.rng.random() < .22:
                    self.add("bass", start + i + .5, .4, k, vel - 26)
            pos = line[-1]

    def two_feel(self, bars, vel=76, bossa=False):
        """Half-note bass: root and fifth; bossa adds the dotted push."""
        pos = 36
        for start, length, root, kind in (c for c in self.chords if c[0] // 4 in bars):
            r = self.bass_root(root, pos)
            f = r + FIFTH.get(kind, 7) - (12 if r > 33 else 0)
            if length < 4:
                self.add("bass", start, length * .9, r, vel)
            elif bossa:
                for b, n, k, v in ((0, 1.4, r, 0), (1.5, .45, f, -12), (2, 1.4, f, -3), (3.5, .45, r, -13)):
                    self.add("bass", start + b, n, k, vel + v)
            else:
                self.add("bass", start, 1.85, r, vel)
                self.add("bass", start + 2, 1.7 if self.rng.random() < .6 else 1.2, f, vel - 4)
                if self.rng.random() < .3:
                    self.add("bass", start + 3.5, .45, r + CHORDS[kind][0], vel - 22)
            pos = r

    def grid(self, inst, key, bars, text, vel=1.0):
        """Drum steps: digits are strength 1-9, dots are rests. Any number of steps to the bar."""
        for bar in bars:
            for i, ch in enumerate(text):
                if ch != ".":
                    self.add(inst, bar * 4 + i * 4 / len(text), .2, key, int(ch) * 13 * vel)

    def stab(self, bar, beat, top, vel=92, length=.3):
        """Five horns in close harmony under `top`, the trombones an octave lower."""
        at = bar * 4 + beat
        _, _, root, kind = self.chord_at(min(at + (.5 if beat == 3.5 else 0), self.bars * 4 - 1))
        pcs = {(root + i) % 12 for i in CHORDS[kind]}
        top = midi(top)
        under = [k for k in range(top - 1, top - 14, -1) if k % 12 in pcs][:3]
        for inst, k in (("trumpet_stab", top), ("trumpet_stab", under[0]), ("sax_stab", under[1]),
                        ("bone_stab", under[2]), ("bone_stab", top - 12)):
            self.add(inst, at, length, k, vel, tight=True)

    # -- rendering ------------------------------------------------------------------------------------------------

    def render(self, tail, wet=0, seconds=None):
        length = seconds or self.bars * 4 * 60 / self.bpm
        ir = room(1.5)
        dry, send, stems = 0, 0, {}
        with ThreadPoolExecutor(5) as pool:  # each instrument is a separate program run
            raw = dict(zip(self.notes, pool.map(lambda i: play(INSTRUMENTS[i], self.notes[i], length + tail), self.notes)))
        for inst in self.notes:
            level, p, width, rev, _, tone = MIX[inst]
            x = pan(tone(raw[inst]), p, width)
            stems[inst] = lufs(x), abs(x).max()
            x *= db(level + self.gain.get(inst, 0) - lufs(x))
            dry = dry + x
            send = send + x * db(rev + wet)
        return dry, reverb(send, ir) * db(4), stems

    def loop(self, tail=6, wet=0):
        """A seamless loop: whatever still rings after the last bar is added to the first one."""
        n = round(self.bars * 4 * 60 / self.bpm * SR)
        dry, echo, stems = self.render(tail, wet)
        self.report(stems)
        out = np.zeros((n, 2))
        for part in (dry, echo):
            for i in range(0, len(part), n):
                piece = part[i:i + n]
                out[:len(piece)] += piece
        return out

    def report(self, stems):
        print("   raw level: " + "  ".join(f"{k} {v[0]:.0f}" for k, v in stems.items()))


def master(x, loudness, loop):
    """Light bus compression, level, limiter. A loop gets a run-up of its own ending, so the seam matches."""
    n, lead = len(x), 10 * SR
    if loop:
        x = np.concatenate([x[-lead:], x, x[:lead]])
    x = shelf(hp(x, 30), 7000, 1.5)
    x *= db(-20 - lufs(x))
    x = compress(x, -20, 1.8, .025, .25)
    for _ in range(2):
        x = limit(x * db(loudness - lufs(x)), -6)
    return x[lead:lead + n] if loop else x


# ---- the tracks --------------------------------------------------------------------------------------------------
# Every track uses the same five-note tune, "C D F A G", so the menu, the fanfare and the jingles belong together.

SNAP, KICK, STICK, SNARE, CLOSED, PEDAL, RIDE, CRASH = 56, 36, 88, 38, 42, 44, 51, 49
SLOW_STIR, FAST_STIR = 60, 64


def menu():
    """Curtain Up: medium swing, finger snaps, vibraphone tune, horns answering. AABA and an 8-bar vamp."""
    a = "F:69|D:7b9|G:m9|C:13|A:m7|D:7b9|G:m9 C:13|"
    s = Song(116, 40, a + "F:69|" + a + "F:69|Bb:maj9|B:dim7|A:m7|D:7b9|G:m9|Eb:9#11|A:m7 D:7b9|G:m9 C:13|" + a
             + "F:69|F:69|Eb:9#11|Db:maj9|C:13|F:69|Eb:9#11|Db:maj9|C:13", swing=.64, seed=3)
    tune = ["r:.5 C5:.5 D5:.5 F5:1 A5:.5 G5:1", "F#5:1.5 D5:.5 r:1 A4:.5 C5:.5", "r:.5 D5:.5 F5:.5 G5:1 Bb5:.5 A5:1",
            "G5:1.5 E5:.5 r:2", "r:.5 E5:.5 G5:.5 A5:1 C6:.5 A5:1", "G5:.5 F#5:.5 Eb5:1 D5:1 r:1",
            "r:.5 D5:.5 F5:.5 A5:.5 G5:.5 E5:.5 D5:.5 C5:.5", "F5:1.5 r:2.5"]
    bridge = ["D5:3 F5:.5 D5:.5", "D5:1.5 F5:.5 Ab5:2", "A5:2.5 G5:.5 E5:1", "C6:1.5 A5:.5 F#5:1 r:1",
              "Bb5:3 A5:.5 G5:.5", "G5:1.5 F5:.5 Db5:2", "C5:.5 E5:.5 G5:1 F#5:1 Eb5:1", "D5:1 F5:.5 A5:.5 r:.5 D5:.5 C5:1"]
    for i in range(8):
        s.line("vibes", i, tune[i], 84)
        s.line("vibes", 8 + i, tune[i], 84)
        s.line("harmon", 8 + i, tune[i], 74, shift=0)
        s.line("harmon", 16 + i, bridge[i], 84)
        s.line("vibes", 24 + i, tune[i], 90)
        s.line("harmon", 24 + i, tune[i], 80)
    # Horn answers fall in the gaps of the tune.
    for start in (8, 24):
        for bar, beat, top in ((3, 2.5, "A5"), (3, 3.5, "A5"), (5, 3.5, "E5"), (7, 1.5, "G5"), (7, 2.5, "A5")):
            s.stab(start + bar, beat, top, 84 if start == 8 else 92)
    for bar, beat, top in ((32, 0, "G5"), (33, .5, "F5"), (34, 0, "F5"), (35, .5, "E5"), (35, 1.5, "D5"),
                           (36, 0, "G5"), (37, .5, "F5"), (38, 0, "F5"), (39, .5, "E5"), (39, 1.5, "A5")):
        s.stab(bar, beat, top, 78)
    for bar, text in ((32, "r:1.5 C5:.5 D5:.5 F5:1 A5:.5"), (33, "G5:1 r:3"), (34, "r:1.5 C5:.5 Eb5:.5 F5:1 Ab5:.5"),
                      (35, "G5:1 r:3"), (36, "r:1.5 C5:.5 D5:.5 F5:1 A5:.5"), (37, "A5:1 G5:.5 F5:.5 r:2"),
                      (38, "r:1 C6:1 Ab5:.5 F5:.5 Eb5:1"), (39, "D5:1 r:3")):
        s.line("vibes", bar, text, 80)
    light = [[(1.5, .4), (3.5, .4)], [(.5, .3), (2.5, .9)]]
    s.comp("rhodes", range(8), light, 62)
    s.comp("rhodes", range(8, 32), [[(0, 1.2), (1.5, .4)], [(1.5, .4), (3.5, .4)], [(.5, .4), (2, 1)], [(1.5, .3), (2.5, .4)]], 64)
    s.comp("rhodes", range(32, 40), [[(0, 2.5)]], 58)
    s.two_feel(range(8), 80)
    s.walk(range(8, 32), 82)
    s.two_feel(range(32, 40), 82)
    s.grid("snaps", SNAP, range(40), ".7.7", 1)
    s.grid("snaps", SNAP + 1, range(40), ".6.6", 1)
    s.grid("kit", PEDAL, range(40), ".5.5")
    s.grid("cymbals", RIDE, range(8, 32), "4.534.53", .8)
    s.grid("kit", KICK, range(8, 32), "2222", 1)
    s.grid("kit", KICK, [*range(8), *range(32, 40)], "4..2", 1)
    s.grid("kit", STICK, [i for i in range(32) if i % 2], ".......4")
    s.grid("kit", STICK, range(16, 24), "...4", .9)
    s.grid("kit", SNARE, [15, 23, 39], "....2436", .9)
    s.grid("cymbals", CRASH, [24], "4...", .9)
    s.gain = {"harmon": -1}
    return s, -21


def game_1():
    """Low Lights: soft bossa in D minor. Short vibraphone phrases with long rests, so nothing nags."""
    a1 = "D:m9|D:m9|G:13|G:13|G:m9|C:13|F:maj9|A:7alt|"
    a2 = "D:m9|D:m9|G:13|G:13|G:m9|C:13|F:69|E:m7b5 A:7alt|"
    b = "Bb:maj9|Bb:maj9|A:m7|D:7b9|G:m9|C:13|F:maj9|F:13|Bb:maj9|Eb:9#11|A:m7|D:7b9|G:m9|A:7alt|D:m9|A:7alt|"
    s = Song(90, 64, a1 + a2 + a1 + a2 + b + a1 + a2.rstrip("|"), seed=11)
    vibes = {2: "r:1.5 A4:.5 B4:.5 D5:1.5", 3: "E5:2.5 r:1.5", 6: "r:.5 C5:.5 E5:.5 G5:2.5", 7: "F5:1 C#5:1 r:2",
             10: "r:1 D5:.5 E5:1 B4:1.5", 14: "A4:1 C5:.5 D5:.5 r:.5 G5:1.5",
             25: "r:1.5 F5:.5 E5:.5 C5:1.5", 26: "B4:2 r:2", 30: "r:.5 C5:.5 D5:.5 F5:1 A5:.5 G5:1", 31: "r:4",
             48: "r:2.5 A4:.5 C5:1", 49: "E5:3 r:1", 52: "r:1.5 D5:.5 F5:.5 A5:1.5", 53: "G5:2 r:2",
             58: "r:1 E5:.5 D5:.5 B4:2", 61: "r:2 A4:.5 C5:.5 D5:1", 62: "C5:3 r:1"}
    rhodes = {17: "r:2 A4:.5 C5:.5 E5:1", 18: "D5:3 r:1", 21: "r:1 E5:.5 D5:.5 A4:2", 22: "G4:.5 A4:.5 C5:3",
              56: "r:1 F5:.5 E5:.5 C5:2"}
    harmon = {32: "D5:3 r:1", 34: "C5:1.5 E5:2.5", 36: "r:1 Bb4:1 D5:1 F5:1", 37: "E5:1.5 D5:2.5", 38: "C5:3.5 r:.5",
              40: "r:1 D5:1 F5:1 A5:1", 41: "G5:1.5 F5:2.5", 42: "E5:3 r:1", 43: "Eb5:1 D5:1 C5:1 r:1", 44: "Bb4:3 r:1",
              45: "r:1 C#5:1 F5:2", 46: "E5:3.5 r:.5"}
    for part, inst, vel in ((vibes, "vibes", 70), (rhodes, "rhodes", 74), (harmon, "harmon", 70)):
        for bar, text in part.items():
            s.line(inst, bar, text, vel)
    s.comp("rhodes", range(64), [[(0, 1.3), (1.5, .9), (3, .4)], [(.5, .4), (2, 1.2), (3.5, .4)]], 54, 53, 70)
    for start, length, v in s.voicings(50, 69):  # quiet string bed under the middle section
        if 32 * 4 <= start < 48 * 4:
            for k in v[1:3]:
                s.add("strings", start, length, k, 60)
            s.add("low_strings", start, length, v[0] - 12 if v[0] > 57 else v[0], 60)
    s.two_feel(range(64), 74, bossa=True)
    full = [i for i in range(64) if not 48 <= i < 56]
    s.grid("kit", STICK, [i for i in full if i % 2 == 0], "4..4..4.", .8)
    s.grid("kit", STICK, [i for i in full if i % 2], "..4.4...", .8)
    s.grid("kit", KICK, range(64), "4..34..3", .75)
    s.grid("kit", CLOSED, range(64), "32323232", .62)
    s.grid("kit", PEDAL, range(64), ".3.3", .8)
    s.grid("cymbals", RIDE, range(32, 48), "3.2.3.2.", .7)
    s.grid("kit", 82, full, "3121312131213121", .9)
    s.gain = {"kit": -3}
    return s, -26


def game_2():
    """Velvet Table: slow swing in B flat, brushes and piano. Two choruses, the second a little fuller."""
    a = "Bb:maj9|G:7b9|C:m9|F:13|D:m7|G:7b9|C:m9 F:13|"
    b = "Eb:maj9|Ab:13|D:m7|G:7b9|C:9|C:9|C:m9|F:7b9|"
    chorus = a + "Bb:69 F:13|" + a + "Bb:69 Bb:13|" + b + a + "Bb:69 F:13|"
    s = Song(98, 64, (chorus * 2).rstrip("|"), swing=.65, seed=21)
    piano = {0: "r:2 F4:.5 A4:.5 C5:1", 1: "B4:1.5 Ab4:.5 r:2", 4: "r:1 F5:.5 A5:.5 G5:.5 F5:1.5", 5: "D5:1 r:3",
             8: "r:.5 D5:.5 F5:.5 A5:1 G5:.5 F5:1", 10: "Eb5:2 D5:2", 14: "r:1 C5:.5 D5:.5 Eb5:.5 A4:1.5", 15: "D5:2 r:2",
             24: "r:2 F4:.5 A4:.5 C5:1", 25: "D5:1.5 B4:.5 r:2", 28: "r:1.5 F5:.5 D5:.5 C5:1.5", 30: "r:1 G5:1 Eb5:.5 D5:1.5",
             48: "G5:3 F5:1", 49: "F5:1.5 Eb5:.5 C5:2", 51: "r:1 F5:1 D5:1 B4:1", 52: "r:1 E5:.5 G5:.5 Bb5:2",
             53: "D5:3 r:1", 55: "A4:1 C5:1 Eb5:2"}
    vibes = {3: "r:1 A4:.5 C5:.5 D5:2", 7: "r:2.5 C5:.5 D5:1", 12: "r:2 A5:.5 F5:1.5", 27: "r:1 D5:.5 C5:.5 A4:2",
             32: "r:.5 F4:.5 G4:.5 Bb4:1 D5:.5 C5:1", 33: "B4:2 r:2", 36: "r:1 A5:.5 G5:.5 F5:2", 40: "r:2.5 D5:.5 F5:1",
             41: "Ab5:1.5 F5:.5 r:2", 44: "F5:1 D5:.5 C5:.5 r:2", 46: "r:1 G5:.5 F5:.5 Eb5:1 D5:1",
             58: "r:.5 G5:.5 Eb5:.5 D5:2.5", 62: "r:2 A4:1 C5:1", 63: "D5:2 r:2"}
    harmon = {16: "G5:3 F5:1", 17: "F5:1.5 Eb5:.5 C5:2", 18: "A4:1 D5:1 F5:2", 19: "F5:1 D5:1 B4:2", 20: "r:1 E5:.5 G5:.5 Bb5:2",
              21: "D5:3 r:1", 22: "Eb5:1.5 D5:.5 C5:2", 23: "A4:1 C5:1 Gb5:1 Eb5:1", 56: "r:.5 F4:.5 G4:.5 Bb4:1 D5:.5 C5:1",
              57: "B4:2 r:2", 60: "r:1 A4:1 D5:1 F5:1", 61: "Ab5:1 F5:1 D5:2"}
    for part, inst, vel in ((piano, "piano", 66), (vibes, "vibes", 68), (harmon, "harmon", 70)):
        for bar, text in part.items():
            s.line(inst, bar, text, vel)
    s.comp("piano", range(32), [[(0, 1.6), (2.5, .5)], [(1.5, .5), (3.5, .4)]], 50, 52, 70)
    s.comp("rhodes", range(32, 64), [[(0, 1.6), (2.5, .5)], [(1.5, .5), (3.5, .4)]], 54, 52, 70)
    s.two_feel([*range(16), *range(24, 40), *range(56, 64)], 74)
    s.walk([*range(16, 24), *range(40, 56)], 76)
    s.grid("stirs", SLOW_STIR, range(64), "5.5.", 1)
    s.grid("brushes", SNARE, range(64), ".3.3", .8)
    s.grid("brushes", SNARE, [i for i in range(64) if i % 4 == 3], ".....2.2", .8)
    s.grid("brushes", PEDAL, range(64), ".5.5", .8)
    s.grid("brushes", RIDE, [*range(16, 24), *range(40, 56)], "4.534.53", .7)
    s.grid("brushes", KICK, range(64), "3.2.", .7)
    return s, -26


def tense():
    """Last Turns: the same tune turned to minor over a ticking pulse, low strings and a stalking bass."""
    a = "D:mM9|D:m69|D:mM9|D:m69|Bb:maj9|G:m69|E:m7b5|A:7alt|"
    s = Song(120, 32, a + a + "G:m9|G:m9|D:m9|D:m9|Eb:9#11|Eb:9#11|A:7alt|A:7alt|" + a.rstrip("|"), seed=5)
    hook = ["r:.5 C#5:.5 D5:.5 F5:1 A5:.5 G#5:1", "A5:1 r:3", "r:.5 C#5:.5 D5:.5 F5:1 A5:.5 G#5:1", "B5:1 r:3"]
    for i in range(4):
        s.line("vibes", 8 + i, hook[i], 80)
        s.line("vibes", 24 + i, hook[i], 86)
        s.line("harmon", 24 + i, hook[i], 80)
    for bar, text in ((4, "r:2 D5:1 F5:1"), (6, "r:2 G5:.5 E5:.5 D5:1"), (12, "r:2 D5:1 F5:1"), (14, "r:2 Bb5:.5 G5:.5 E5:1"),
                      (16, "D5:3 F5:1"), (17, "A5:3.5 r:.5"), (18, "E5:3 F5:1"), (19, "A5:3.5 r:.5"), (20, "G5:3 F5:1"),
                      (21, "A5:3.5 r:.5"), (28, "r:2 D5:1 F5:1"), (30, "r:2 Bb5:.5 G5:.5 E5:1")):
        s.line("harmon", bar, text, 78)
    for bar, beat, top in ((15, 2.5, "F5"), (15, 3.5, "F5"), (19, 3.5, "G5"), (22, 0, "F5"), (22, 1.5, "F5"), (22, 3, "G5"),
                           (23, 0, "G5"), (23, 1.5, "A5"), (27, 2.5, "A5"), (31, 2.5, "F5"), (31, 3.5, "F5")):
        s.stab(bar, beat, top, 80)
    for start, length, root, kind in s.chords:  # stalking bass, two bars of push and one leading note
        r = s.bass_root(root, 36)
        nxt = s.bass_root(s.chord_at((start + length) % 128)[2], r)
        lead = nxt - 1 if nxt >= r else nxt + 1
        for b, n, k, v in ((0, .8, r, 4), (1.5, .4, r, -8), (2, .8, r + FIFTH.get(kind, 7), 0), (3, .4, r + CHORDS[kind][0], -4),
                           (3.5, .4, lead, -6)):
            s.add("bass", start + b, n, k, 84 + v)
    for start, length, v in s.voicings(57, 77):
        bar = start // 4
        for k in v[-2:]:
            s.add("tremolo", start, length, k, 50 + (bar % 8) * 5)
        if bar >= 8:
            s.add("low_tremolo", start, length, v[0] - 12, 50 + (bar % 8) * 5)
            for i, b in enumerate((.5, 1.5, 2.5, 3.5)):
                s.add("pizz", start + b, .3, v[i % len(v)], 72)
    s.comp("rhodes", range(32), [[(0, .4), (1.5, .4)], [(2.5, .4)]], 58, 53, 70)
    s.grid("kit", CLOSED, range(32), "5232423252324233", .7)
    s.grid("kit", STICK, range(32), "..5...5.", .9)
    s.grid("kit", KICK, range(32), "6..45...", .9)
    s.grid("snaps", SNAP, range(32), ".6.6")
    s.grid("kit", 76, range(32), "4...", .8)
    s.grid("kit", 77, range(32), "..4.", .8)
    s.grid("kit", SNARE, [7, 15, 23, 31], "........1.2.3456", .9)
    s.grid("timpani", 38, [8, 24], "6...")
    s.grid("timpani", 38, [15, 23, 31], "..56")
    s.gain = {"tremolo": 2}
    return s, -23


def fanfare():
    """Winner: the tune in the full band, then a held chord and a two-note button."""
    s = Song(126, 5, "F:69|G:m9 C:13|F:69|F:69|F:69", swing=.62, seed=9)
    top = ["C5:.5 D5:.5 F5:1 A5:.5 G5:1 A5:.5", "Bb5:1 A5:.5 G5:1 E5:.5 G5:.5 B5:.5", "C6:4", "r:4"]
    for bar, text in enumerate(top):
        beat = bar * 4
        for token in text.split():
            name, length = token.split(":")
            length = float(length)
            if name != "r":
                k = midi(name)
                _, _, root, kind = s.chord_at(beat)
                pcs = {(root + i) % 12 for i in CHORDS[kind]}
                under = [n for n in range(k - 2, k - 15, -1) if n % 12 in pcs][:3]
                hold = length > 1
                for inst, n in (("trumpet", k), ("trumpet", under[0]), ("sax", under[1]), ("bone", under[2]), ("bone", k - 12)):
                    if hold or inst == "sax":
                        s.add(inst, beat, length * .9, n, 96, tight=True)
                    if not hold or inst != "sax":
                        s.add({"trumpet": "trumpet_stab", "bone": "bone_stab", "sax": "sax_stab"}[inst], beat, length * .8, n, 104, tight=True)
                s.add("vibes_hard", beat, length, k, 96, tight=True)
            beat += length
    s.stab(3, .5, "A5", 100, .3)
    s.stab(3, 1.5, "C6", 112, .4)
    s.add("vibes_hard", 13.5, 2, midi("C6"), 100)
    s.add("vibes_hard", 13.5, 2, midi("F5"), 96)
    for i, n in enumerate("F4 G4 A4 C5 D5 F5 G5 A5 C6 D6 F6".split()):
        s.add("harp", 8 + i * .16, 3, midi(n), 70 + i * 3)
    s.comp("rhodes", range(2), [[(0, 1), (1.5, 1), (3, .8)]], 78)
    for b, k, n in ((0, 29, .9), (1, 33, .9), (2, 36, .9), (3, 30, .9), (4, 31, .9), (5, 34, .9), (6, 36, .9), (7, 28, .9), (8, 29, 3.5),
                    (12.5, 36, .3), (13.5, 29, 1.5)):
        s.add("bass", b, n, k, 96)
    s.grid("cymbals", RIDE, range(2), "6.755.76")
    s.grid("kit", PEDAL, range(2), ".6.6")
    s.grid("kit", KICK, range(2), "6.4.6.45")
    s.grid("kit", SNARE, [0], "...4..4.")
    s.grid("kit", SNARE, [1], ".4..5678")
    s.grid("cymbals", CRASH, [2], "8...")
    s.grid("kit", KICK, [2], "8...")
    s.grid("kit", SNARE, [2], "7.......2.3.4567")
    s.grid("kit", SNARE, [3], ".6.8....")
    s.grid("kit", KICK, [3], ".6.8....")
    s.grid("cymbals", CRASH, [3], "...7....")
    s.grid("timpani", 41, [2], "7...")
    s.grid("timpani", 41, [3], "...8....")
    return s, -17


TRACKS = {"menu": menu, "game_1": game_1, "game_2": game_2, "tense": tense, "fanfare": fanfare}


def main(wanted):
    for name in wanted or TRACKS:
        song, loudness = TRACKS[name]()
        print(name)
        if name == "fanfare":
            dry, echo, stems = song.render(3, seconds=song.bars * 4 * 60 / song.bpm)
            song.report(stems)
            n = max(len(dry), len(echo))
            x = fit(np.pad(dry, ((0, n - len(dry)), (0, 0))) + np.pad(echo, ((0, n - len(echo)), (0, 0))), 9.5)
            x = fade(master(x, loudness, False), 0, 1.2)
        else:
            x = master(song.loop(), loudness, True)
        path = save(f"music/{name}.ogg", x, .5)
        print(f"   {len(x) / SR:.2f} s, {lufs(x):.1f} LUFS, {path.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    INSTRUMENTS = instruments()
    main(sys.argv[1:])
