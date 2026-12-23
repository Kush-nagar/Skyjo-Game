"""Plays every looping track through pygame's real mixer, records what comes out and checks the join. The recording must
equal the end of the file followed directly by its start: no gap, no lost samples, no click."""
import os
import sys
import tempfile
import time
from pathlib import Path

RECORDING = Path(tempfile.gettempdir()) / f"skyjo_loop_{os.getpid()}.raw"
os.environ.update(SDL_AUDIODRIVER="disk", SDL_DISKAUDIODELAY="1", PYGAME_HIDE_SUPPORT_PROMPT="1")
import numpy as np  # noqa: E402
import pygame  # noqa: E402

MUSIC = Path(__file__).resolve().parent.parent / "assets/audio/music"


def check(name):
    pygame.mixer.init(44100, -16, 2, 1024, devicename=str(RECORDING), allowedchanges=0)
    whole = pygame.sndarray.array(pygame.mixer.Sound(MUSIC / f"{name}.ogg")).astype(int)
    pygame.mixer.music.load(MUSIC / f"{name}.ogg")
    pygame.mixer.music.play(-1, start=len(whole) / 44100 - 3)
    while pygame.mixer.get_init() and RECORDING.stat().st_size < 7 * 44100 * 4:
        time.sleep(.02)
    pygame.mixer.quit()
    heard = np.fromfile(RECORDING, dtype=np.int16)
    heard = heard[:len(heard) // 2 * 2].reshape(-1, 2).astype(int)
    RECORDING.unlink()
    # Find the file's first half second in the recording, then compare a second on each side of the join.
    probe = whole[:22050, 0] + whole[:22050, 1]
    mono = heard.sum(axis=1)
    size = 2 ** int(np.ceil(np.log2(len(mono) + len(probe))))
    match = np.fft.irfft(np.fft.rfft(mono, size) * np.conj(np.fft.rfft(probe, size)), size)
    join = int(match[:len(mono) - len(probe)].argmax())
    want = np.concatenate([whole[-44100:], whole[:44100]])
    got = heard[join - 44100:join + 44100]
    got = got * (want * got).sum() / (got * got).sum()  # the music channel plays a hair under full level
    away = abs(want - got).max(axis=1)
    worst = away.max()
    step = abs(np.diff(whole, axis=0)).max(axis=1)
    jump = abs(whole[0] - whole[-1]).max()
    print(f"{name:8} join at {join / 44100:.3f} s of recording, largest difference {worst:.0f} of 32768, "
          f"at {(away.argmax() - 44100) / 44.1:+.1f} ms, "
          f"step across the join {abs(got[44100] - got[44099]).max():.0f} (99th percentile inside the track {np.percentile(step, 99):.0f})")
    return worst <= 3 and jump <= np.percentile(step, 99)


if __name__ == "__main__":
    results = [check(n) for n in ("menu", "game_1", "game_2", "tense")]
    sys.exit(not all(results))
