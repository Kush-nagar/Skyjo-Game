"""Sampler and mixing helpers shared by music.py and effects.py. How to run them: see README.md."""
import hashlib
import os
import re
import subprocess
from pathlib import Path

import mido
import numpy as np
import pyloudnorm
import soundfile as sf
from scipy import signal

SR = 44100
WORK = Path(os.environ["SKYJO_AUDIO_WORK"])  # holds inst/ (downloaded samples) and sfizz/; see README.md
INST = WORK / "inst"
OUT = Path(__file__).resolve().parent.parent / "assets" / "audio"
VCSL = INST / "VCSL"

NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(name):
    """C4 = 60."""
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", name)
    return NAMES[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]] + 12 * (int(m[3]) + 1)


# ---- instruments -------------------------------------------------------------------------------------------------

def map_folder(folder, pattern, octave=0, release=0.3, extra=""):
    """Write an SFZ map for a folder of single-note recordings. pattern has named groups note and vel (1 = softest)."""
    found = {}
    for f in sorted(folder.glob("*.wav")):
        m = re.search(pattern, f.name)
        if m:
            vel = {"soft": 1, "pp": 1, "medium": 2, "mf": 2, "loud": 3, "ff": 3}.get(m["vel"], None) or int(m["vel"])
            found.setdefault(vel, {}).setdefault(midi(m["note"]) + 12 * octave, f)
    assert found, folder
    text = [f"<global> ampeg_release={release} {extra}"]
    vels = sorted(found)
    for i, v in enumerate(vels):
        lo_v, hi_v = 1 + 127 * i // len(vels), 127 * (i + 1) // len(vels)
        keys = sorted(found[v])
        for j, k in enumerate(keys):
            lo = 0 if j == 0 else (keys[j - 1] + k) // 2 + 1
            hi = 127 if j == len(keys) - 1 else (k + keys[j + 1]) // 2
            text.append(f"<region> sample={os.path.relpath(found[v][k], WORK / 'maps')} pitch_keycenter={k} "
                        f"lokey={lo} hikey={hi} lovel={lo_v} hivel={hi_v}")
    out = WORK / "maps" / (re.sub(r"\W+", "_", folder.name) + ".sfz")
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(text))
    return out


def play(sfz, notes, seconds, cc=(), poly=128):
    """Render (start_s, length_s, key, velocity) notes through an SFZ instrument. Returns stereo, `seconds` long."""
    events = [(0.0, 0, mido.Message("control_change", control=c, value=v)) for c, v in cc]
    for t, d, k, v in notes:
        v = int(np.clip(round(v), 1, 127))
        events.append((max(t, 0), 2, mido.Message("note_on", note=k, velocity=v)))
        events.append((max(t, 0) + max(d, 0.03), 1, mido.Message("note_off", note=k)))
    # The player stops at the last event, so a do-nothing one keeps it running while the final notes ring out.
    events.append((seconds, 3, mido.Message("control_change", control=119, value=0)))
    events.sort(key=lambda e: e[:2])
    track, last = mido.MidiTrack(), 0
    for t, _, msg in events:
        tick = round(t * 9600)
        track.append(msg.copy(time=tick - last))
        last = tick
    mid = mido.MidiFile(ticks_per_beat=4800, tracks=[track])  # 120 BPM: 9600 ticks a second
    # Finished takes are kept, so changing the mix does not mean playing everything again.
    key = hashlib.sha1(repr((str(sfz), Path(sfz).read_bytes(), seconds, [e[2].hex() for e in events],
                             [round(e[0], 6) for e in events])).encode()).hexdigest()[:20]
    take = WORK / "takes" / f"{key}.wav"
    if not take.exists():
        take.parent.mkdir(exist_ok=True)
        mid.save(take.with_suffix(".mid"))
        part = take.with_suffix(".part.wav")
        subprocess.run([WORK / "sfizz/bin/Release/sfizz_render.exe", "--sfz", sfz, "--midi", take.with_suffix(".mid"),
                        "--wav", part, "-s", str(SR), "-p", str(poly), "-q", "3", "--use-eot"],
                       check=True, capture_output=True)
        part.replace(take)
    x, sr = sf.read(take, always_2d=True)
    assert sr == SR and np.abs(x).max() < .99, f"{sfz} clips"
    return fit(x, seconds)


def fit(x, seconds):
    n = round(seconds * SR)
    return x[:n] if len(x) >= n else np.pad(x, ((0, n - len(x)), (0, 0)))


def load(path):
    """Read a recording as stereo at our sample rate."""
    x, sr = sf.read(path, always_2d=True)
    if sr != SR:
        x = signal.resample_poly(x, SR, sr, axis=0)
    return x[:, :2] if x.shape[1] > 1 else np.repeat(x, 2, axis=1)


# ---- processing --------------------------------------------------------------------------------------------------

def db(x):
    return 10 ** (x / 20)


def hp(x, hz, order=2):
    return signal.sosfilt(signal.butter(order, hz, "high", fs=SR, output="sos"), x, axis=0)


def lp(x, hz, order=2):
    return signal.sosfilt(signal.butter(order, hz, "low", fs=SR, output="sos"), x, axis=0)


def shelf(x, hz, gain, high=True):
    """Gentle high or low shelf, gain in dB."""
    band = hp(x, hz, 1) if high else lp(x, hz, 1)
    return x + (db(gain) - 1) * band


def pan(x, p, width=1.0):
    """p from -1 (left) to 1 (right); width 0 makes it mono first."""
    mid, side = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2 * width
    a = (p + 1) * np.pi / 4
    return np.stack([mid * np.cos(a) + side * 0.7, mid * np.sin(a) - side * 0.7], axis=1) * 1.2


def room(seconds, predelay=0.012, dark=5000, seed=7):
    """A synthetic room: a few early echoes, then smooth stereo noise that decays and gets darker."""
    rng = np.random.default_rng(seed)
    n = int(SR * seconds * 1.3)
    t = np.arange(n) / SR
    tail = rng.standard_normal((n, 2))
    bright, dull = hp(tail, 1800, 1), lp(tail, 1800, 1)
    tail = dull * np.exp(-6.9 * t / seconds)[:, None] + bright * np.exp(-6.9 * t / (seconds * 0.55))[:, None]
    tail = hp(lp(tail, dark), 180) * np.minimum(t / 0.03, 1)[:, None]
    tail /= np.sqrt((tail ** 2).sum(axis=0))
    early = np.zeros((int(0.08 * SR), 2))
    for _ in range(14):
        early[rng.integers(int(0.006 * SR), len(early)), rng.integers(2)] += rng.uniform(-1, 1) * 0.16
    tail[:len(early)] += lp(early, dark)
    return np.pad(tail, ((int(predelay * SR), 0), (0, 0)))


def reverb(x, ir):
    return np.stack([signal.fftconvolve(x[:, c], ir[:, c]) for c in (0, 1)], axis=1)


def compress(x, threshold, ratio=2.0, attack=0.02, release=0.2):
    """Bus compressor, linked stereo, on a 1 ms level envelope."""
    hop = SR // 1000
    n = len(x) // hop
    level = np.sqrt((x[:n * hop].reshape(n, -1) ** 2).mean(axis=1) + 1e-12)
    a, r = np.exp(-1 / (attack * 1000)), np.exp(-1 / (release * 1000))
    env, e = np.empty(n), level[0]
    for i, v in enumerate(level):
        k = a if v > e else r
        e = k * e + (1 - k) * v
        env[i] = e
    over = np.maximum(20 * np.log10(env + 1e-9) - threshold, 0)
    gain = db(-over * (1 - 1 / ratio))
    return x * np.interp(np.arange(len(x)), np.arange(n) * hop, gain)[:, None]


def limit(x, ceiling):
    """Look-ahead limiter: peaks stay under `ceiling` dBFS, also between samples (measured at 4x)."""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    up = np.abs(signal.resample_poly(x, 4, 1, axis=0)).max(axis=1)[:len(x) * 4].reshape(-1, 4).max(axis=1)
    need = np.minimum(1, db(ceiling) / np.maximum(up, 1e-9))
    w = int(0.004 * SR)
    return x * uniform_filter1d(minimum_filter1d(need, 2 * w), w)[:, None]


def true_peak(x):
    return 20 * np.log10(np.abs(signal.resample_poly(x, 4, 1, axis=0)).max() + 1e-12)


def lufs(x):
    return pyloudnorm.Meter(SR).integrated_loudness(x)


def punch(x, window=0.1):
    """Loudest 100 ms, K-weighted like LUFS. Fair for comparing sounds too short for a LUFS reading."""
    n = int(window * SR)
    y = np.pad(x, ((n, n), (0, 0)))
    for f in pyloudnorm.Meter(SR)._filters.values():
        y = np.stack([f.apply_filter(y[:, c]) for c in (0, 1)], axis=1)
    p = np.cumsum((y ** 2).sum(axis=1))
    return -0.691 + 10 * np.log10((p[n:] - p[:-n]).max() / n + 1e-12)


def fade(x, start=0.0, end=0.0):
    x = x.copy()
    a, b = int(start * SR), int(end * SR)
    if a:
        x[:a] *= (0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a))[:, None]
    if b:
        x[-b:] *= (0.5 + 0.5 * np.cos(np.pi * np.arange(b) / b))[:, None]
    return x


def save(name, x, quality):
    """Write an OGG Vorbis file. quality 0..1."""
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    # In pieces: libsndfile's Vorbis writer overflows the stack on Windows with one long write.
    with sf.SoundFile(path, "w", SR, 2, format="OGG", subtype="VORBIS", compression_level=1 - quality) as f:
        for i in range(0, len(x), 8192):
            f.write(x[i:i + 8192])
    return path
