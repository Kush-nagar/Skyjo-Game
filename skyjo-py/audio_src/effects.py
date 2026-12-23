"""Builds every sound effect. Card sounds are cut from Kenney's recordings; the rest is played on the music's instruments,
in F like the menu tune, so an effect never clashes with the music."""
import numpy as np
import soundfile as sf

from dsp import (INST, SR, db, fade, fit, hp, limit, load, lp, midi, pan, play, punch, reverb, room, save, shelf)
from music import instruments

CARDS = INST / "kenney/Audio"
SMALL, HALL = room(.35, .004, 6000, 3), room(1.4, .012, 6000, 4)
I = instruments()


def card(name, length=None, pitch=0, body=0, bright=0, start=.0):
    """One card recording, trimmed to where it starts. pitch in semitones, body and bright are tone in dB."""
    x = load(CARDS / f"card-{name}.ogg")
    if pitch:
        t = np.arange(0, len(x) - 1, 2 ** (pitch / 12))
        x = np.stack([np.interp(t, np.arange(len(x)), x[:, c]) for c in (0, 1)], axis=1)
    level = np.abs(x).max(axis=1)
    first = max(int(np.argmax(level > level.max() * .06)) - int(.003 * SR), 0)
    x = x[first + int(start * SR):]
    if length:
        x = fade(fit(x, length), 0, length * .4)
    x = shelf(shelf(hp(x, 70), 250, body, high=False), 5000, bright)
    return x / np.abs(x).max()


def notes(inst, text, vel=90, length=1.5, gap=0.0):
    """'C5@0 F5@.1:.4': notes with start and, optionally, length in seconds."""
    out = []
    for token in text.split():
        name, _, at = token.partition("@")
        at, _, n = at.partition(":")
        out.append((float(at or 0) + .002, float(n or .5), midi(name), vel))
    x = play(I[inst], out, length)
    return x / max(np.abs(x).max(), 1e-6)


def drum(inst, key, vel, length, at=0.0):
    x = play(I[inst], [(at + .002, .2, key, vel)], length)
    return x / max(np.abs(x).max(), 1e-6)


def sample(path, length=None):
    x = load(INST / "more" / path)
    x = fit(x, length) if length else x
    return x / np.abs(x).max()


def whoosh(length, low, high, seed, peak=.45):
    """Soft air: noise through a filter that sweeps from low to high Hz."""
    rng = np.random.default_rng(seed)
    n = int(length * SR)
    noise = rng.standard_normal((n, 2))
    t = np.linspace(0, 1, n)
    bands = np.geomspace(min(low, high) * .7, max(low, high) * 1.4, 7)
    centre = np.interp(t, [0, 1], np.log([low, high]))
    out = sum(lp(hp(noise, b / 1.25), b * 1.25) * np.exp(-((centre - np.log(b)) / .35) ** 2)[:, None] for b in bands)
    env = np.where(t < peak, np.sin(t / peak * np.pi / 2) ** 2, np.cos((t - peak) / (1 - peak) * np.pi / 2) ** 2)
    out *= env[:, None]
    return out / np.abs(out).max()


def mix(*parts):
    """(sound, gain dB, start seconds) layers."""
    n = max(len(x) + int(at * SR) for x, _, at in parts)
    out = np.zeros((n, 2))
    for x, gain, at in parts:
        i = int(at * SR)
        out[i:i + len(x)] += x * db(gain)
    return out


def finish(name, x, level, space=SMALL, wet=-16, end=.08, length=None):
    """Add the room, cut trailing silence, set the level (loudest 100 ms) and write the file."""
    echo = reverb(x, space) * db(wet)
    x = np.pad(x, ((0, len(echo) - len(x)), (0, 0))) + echo
    if length:
        x = fit(x, length)
    loud = np.abs(x).max(axis=1)
    x = x[:np.flatnonzero(loud > loud.max() * db(-50))[-1] + 1]
    x = fade(x, .001, min(max(end, .02), len(x) / SR * .5))
    x = limit(x * db(level - punch(x)), -6)
    # A few silent milliseconds at the end, so the encoder never cuts into the sound.
    path = save(f"sfx/{name}.ogg", np.pad(x, ((0, 441), (0, 0))), .6)
    print(f"{name:16} {len(x) / SR:5.2f} s  {punch(x):6.1f}  peak {20 * np.log10(np.abs(x).max()):6.1f}  {path.stat().st_size / 1000:.0f} kB")


# Levels, loudest 100 ms. The calm music is typically near -26 on the same scale, so all of these come through.
FEEL, SOFT, CUE, BIG = -18, -21, -16, -14


def build():
    # Heard hundreds of times: short, dry and in several takes.
    for i, (src, p, cut) in enumerate((("slide-1", 0, 0), ("slide-2", .4, 0), ("slide-4", -.4, .06), ("slide-6", .2, 0), ("slide-8", -.2, .01)), 1):
        finish(f"deal_{i}", mix((card(src, .17, p, 0, -1, cut), 0, 0), (card(f"place-{i % 4 + 1}", .09, 1), -9, .055)), SOFT + 1, wet=-20)
    for i, src in enumerate(("slide-3", "slide-5", "slide-7"), 1):
        finish(f"draw_{i}", mix((card(src, .34, 0, 1), 0, 0), (whoosh(.26, 700, 2200, i), -20, 0)), FEEL - 1)
    for i, (src, p) in enumerate((("place-1", 2), ("place-2", 1.5), ("place-3", 2.5), ("place-4", 1)), 1):
        finish(f"flip_{i}", mix((whoosh(.13, 1200, 3500, 10 + i), -15, 0), (card(f"slide-{i}", .1, 3), -8, 0),
                                (card(src, .1, p, 1, 1), 0, .07)), FEEL)
    for i, src in enumerate(("shove-1", "shove-3", "shove-4"), 1):
        finish(f"pickup_{i}", card(src, .16, 1.5, -2), SOFT)
    for i in range(1, 5):
        finish(f"place_{i}", mix((card(f"place-{i}", .22, -1.5, 4, -1), 0, 0), (thud(i), -9, 0)), FEEL + 1)
    for i, src in enumerate(("slide-2", "slide-5", "slide-7"), 1):
        finish(f"discard_{i}", mix((card(src, .1, -.5), -6, 0), (card(f"place-{i + 1}", .11, -2.5, 3, -2), 0, .1)), FEEL)

    # Buttons and dialogs: a wooden tick with a hint of electric piano.
    finish("button_hover", mix((wood("pp_rr1", .05), 0, 0)), -33, wet=-26)
    for i, (w, note) in enumerate((("mp", "F5"), ("pp_rr2", "F5"), ("pp_rr3", "F5")), 1):
        finish(f"button_press_{i}", mix((wood(w, .09), 0, 0), (fade(notes("rhodes", f"{note}@0:.05", 70, .16), 0, .1), -7, 0)), FEEL - 1)
    finish("dialog_open", mix((whoosh(.3, 500, 2400, 31), -12, 0), (notes("rhodes", "F4@.05:.2 C5@.12:.3", 62, .8), 0, 0)), SOFT + 1, HALL, -18, .3)
    finish("dialog_close", mix((whoosh(.26, 2200, 450, 32, .3), -12, 0), (notes("rhodes", "C5@.02:.12 F4@.09:.2", 58, .6), 0, 0)), SOFT, HALL, -20, .25)
    finish("illegal", mix((notes("bass", "C3@0:.09 B2@.13:.12", 85, .4), 0, 0), (wood("mp", .06, -7), -10, 0), (wood("mp", .06, -9), -10, .13)), FEEL, wet=-20)

    # Moments.
    finish("your_turn", notes("vibes", "C5@0:.3 F5@.13:.8", 72, 1.4), CUE - 1, HALL, -14, .5)
    run = "F5@0 A5@.07 C6@.14 D6@.21 F6@.28:1"
    finish("column_clear", mix((notes("vibes_hard", run, 88, 1.6), 0, 0), (notes("rhodes", run, 80, 1.6), -9, 0),
                               (chimes("fastAsc1", 1.5), -15, .05), (card("fan-1", .4), -8, 0)), CUE, HALL, -12, .6)
    for i, n in enumerate(("F5", "G5", "A5", "C6"), 1):
        finish(f"score_tick_{i}", mix((fade(notes("vibes", f"{n}@0:.05", 60, .14), 0, .1), 0, 0), (wood("pp_rr1", .04), -8, 0)), SOFT, wet=-22)
    finish("score_total", mix((notes("vibes_hard", "F5@0:.6 C6@0:.6", 80, 1.1), 0, 0), (drum("kit", 88, 70, .3), -10, 0)), CUE - 1, HALL, -14, .4)
    warn = mix((notes("timpani", "D2@0 D2@.18 D2@.36:1.2", 95, 2.4), -3, 0),
               (notes("harmon", "C#5@.36:1.1 F5@.36:1.1", 86, 2.4), -4, 0), (notes("bone", "D3@.36:1 A3@.36:1", 76, 2.4), -6, 0),
               (notes("low_tremolo", "D3@.36:1.3", 90, 2.4), -8, 0), (sample("Suspended Cymbal 1/susCymb1_hit_mp1.wav", 2), -14, .36),
               (notes("bass", "D2@.36:1", 95, 2), -5, 0))
    finish("round_ending", warn, CUE + 1, HALL, -12, .7, 2.6)
    won = mix((notes("vibes_hard", "C5@0:.2 D5@.11:.2 F5@.22:.3 A5@.44:.2 C6@.55:1.2", 92, 2.2), 0, 0),
              (notes("trumpet_stab", "F5@.44:.1 A5@.44:.1 A5@.55:.4 C6@.55:.4", 96, 2.2), -4, 0),
              (notes("bone_stab", "C4@.44:.1 C4@.55:.4 F3@.55:.4", 96, 2.2), -5, 0),
              (notes("rhodes", "A4@.55:1 D5@.55:1 G4@.55:1", 84, 2.2), -5, 0), (notes("bass", "F2@.55:.9", 95, 2), -4, 0),
              (drum("cymbals", 49, 70, 1.8), -12, .55), (drum("kit", 36, 90, .5), -8, .55))
    finish("round_won", won, BIG - 1, HALL, -13, .7, 2.6)
    # Unpitched on purpose: it plays on top of the winner fanfare.
    game = mix((sample("Suspended Cymbal 1/susCymb1_cresc_1.5s.wav", 1.5)[int(.9 * SR):], -6, 0), (drum("cymbals", 49, 110, 2.6), -3, .55),
               (drum("kit", 36, 115, .8), -3, .55), (chimes("fastAsc1", 2.4), -9, .6),
               *((pop(i), -6 - i % 3 * 2, .56 + t) for i, t in enumerate((0, .05, .13, .19, .3, .42, .6))))
    finish("game_won", game, BIG, HALL, -14, 1, 3.2)


def thud(i):
    """The table under the card: a short low knock."""
    t = np.arange(int(.09 * SR)) / SR
    x = np.sin(2 * np.pi * (105 + 6 * i) * t * (1 - t * 2)) * np.exp(-t * 55)
    return np.stack([x, x], axis=1)


def wood(kind, length, pitch=0):
    x = sample(f"Woodblock/wood_click_{kind}.wav")
    level = np.abs(x).max(axis=1)
    x = x[max(int(np.argmax(level > .08)) - 60, 0):]
    if pitch:
        t = np.arange(0, len(x) - 1, 2 ** (pitch / 12))
        x = np.stack([np.interp(t, np.arange(len(x)), x[:, c]) for c in (0, 1)], axis=1)
    return lp(fade(fit(x, length), 0, length * .6), 5000)


def chimes(kind, length):
    return fade(sample(f"Mark Trees/Legacy/windchimes_{kind}.wav", length), 0, length * .5)


def pop(seed):
    """A party popper: a tiny click of noise with a low puff, panned at random."""
    rng = np.random.default_rng(100 + seed)
    t = np.arange(int(.12 * SR)) / SR
    x = rng.standard_normal(len(t)) * np.exp(-t * 90) + np.sin(2 * np.pi * rng.uniform(170, 260) * t) * np.exp(-t * 45)
    x = pan(lp(np.stack([x, x], axis=1), 4500), rng.uniform(-.8, .8))
    return x / np.abs(x).max()


if __name__ == "__main__":
    build()
