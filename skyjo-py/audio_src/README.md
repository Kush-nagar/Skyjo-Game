# How the sounds were made

Only needed to change or rebuild the sounds. The game uses the finished files in `assets/audio/`.

| File | What it does |
|---|---|
| `music.py` | The compositions, arrangement and mix. `python music.py` or `python music.py menu` |
| `effects.py` | All sound effects |
| `dsp.py` | Plays the instruments, room sound, levels, OGG writing |
| `measure.py` | Writes `assets/audio/audio.json`. Run it after any change, the tests compare against it |
| `check_loops.py` | Records each loop through pygame's real mixer and checks the join |

Setup (Windows, about 10 GB of downloads):

1. Make a work folder and set `SKYJO_AUDIO_WORK` to it.
2. Unpack [sfizz 1.2.3 win64](https://github.com/sfztools/sfizz/releases/tag/1.2.3) into `sfizz/`.
3. Into `inst/`, clone from `github.com/sfzinstruments`: `jlearman.jRhodes3c`, `virtuosity_drums`, `body_percussion`,
   `karoryfer.meatbass` (as `meatbass`), `karoryfer.swirly-drums` (as `swirly`). From `github.com/sgossner`: `VCSL`, and
   branch `SFZ` of `VSCO-2-CE` (as `VSCO`). Unpack Kenney's Casino Audio as `kenney`.
4. Copy the folders `Vibraphone`, `Woodblock`, `Suspended Cymbal 1` and `Mark Trees` from VCSL's
   `Idiophones/Struck Idiophones` to `inst/more/`.
5. `pip install numpy scipy soundfile pyloudnorm mido pygame-ce`, then run the scripts from this folder.
