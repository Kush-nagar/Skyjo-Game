# Sound: what to play when

44 files, 10 MB, all OGG Vorbis, 44.1 kHz stereo. The game does not use them yet. `audio.json` lists every file with its
purpose, exact length and level.

**Nobody has listened to these by ear yet.** They were composed and checked by measurement only. Listen before shipping.

## Volumes

The balance is already in the files: play everything at volume 1.0, then multiply by the player's music and effects
sliders. Two exceptions: dealing many cards at once at 0.6, and lower the music to about 0.4 under `round_ending`,
`round_won` and `score_*`.

## Music (`music/`)

| File | Length | When |
|---|---|---|
| `menu` | 1:23, loops | Menu and player setup. Swing band, finger snaps, the main tune |
| `game_1` | 2:51, loops | At the table. Soft bossa with long rests |
| `game_2` | 2:37, loops | At the table. Slow swing with brushes and piano. Alternate with `game_1` each round |
| `tense` | 1:04, loops | Last turns. The main tune in minor over a ticking pulse |
| `fanfare` | 0:09.5, once | Final results; then back to `menu` |

Loop with `pygame.mixer.music.play(-1)`: the end runs straight into the start, so do not fade there. To change track,
call `fadeout(600)`, keep drawing, and `load` the next one only once `get_busy()` is false: loading during the fade freezes
the game until the fade is over. For the last turns: fade out, play `round_ending`, start `tense` about 2 seconds later.

## Effects (`sfx/`)

Numbered files are takes of the same sound: pick one at random, not the same one twice in a row.

| File | Takes | When |
|---|---|---|
| `deal_` | 5 | A card is dealt. At most one every 60 ms |
| `draw_` | 3 | Card leaves the draw pile |
| `pickup_` | 3 | Card lifted by hand, or the discard taken |
| `flip_` | 4 | Card turned over; start it with the animation |
| `place_` | 4 | Card lands in the grid; start it on landing |
| `discard_` | 3 | Card goes to the discard pile; start it with the movement |
| `illegal` | 1 | Move not allowed |
| `column_clear` | 1 | Three of a kind leave the table |
| `your_turn` | 1 | A person's turn starts. Not for computer players |
| `round_ending` | 1 | Someone turned their last card |
| `score_tick_` | 4 | Score counting. Play 1, 2, 3, 4 upwards, about every 80 ms |
| `score_total` | 1 | Counting has finished |
| `round_won` | 1 | Round result |
| `game_won` | 1 | Winner shown. Has no melody, so it can start together with `fanfare` |
| `button_hover` | 1 | Pointer enters a button. Very quiet on purpose |
| `button_press_` | 3 | Button pressed |
| `dialog_open`, `dialog_close` | 1 | Dialog, pause menu, how to play |

Use `pygame.mixer.init(44100, -16, 2, 512)` and `set_num_channels(16)`. Never let a sound be the only sign of something.

## Source, author, licence

**All music, melodies and arrangements** were written for this project by Claude (AI) on 2026-12-23 and are not based on
an existing piece. Purely AI-made music may not be protected by copyright everywhere. The effects were built the same way
from the recordings below. Nothing was bought or taken from another game.

Every file is a mix; these are the recordings in it.

| Used in | Source | Author | Licence |
|---|---|---|---|
| `deal`, `draw`, `pickup`, `flip`, `place`, `discard`, `column_clear` | [Casino Audio](https://opengameart.org/content/54-casino-sound-effects-cards-dice-chips) | Kenney (kenney.nl) | CC0 |
| Bass: all music, `illegal`, `round_ending`, `round_won` | [Meatbass](https://github.com/sfzinstruments/karoryfer.meatbass) | D. Smolken and L. Zamenhof, Karoryfer Samples | CC0 |
| Electric piano: all music, `button_press`, `dialog`, `column_clear`, `round_won` | [jRhodes3c](https://github.com/sfzinstruments/jlearman.jRhodes3c) | Jeff Learman | Free to use in any music. Only the raw samples are CC BY 4.0, and they are not shipped here |
| Drums: all music except `game_2`, `score_total`, `round_won`, `game_won` | [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums) | Versilian Studios and Karoryfer Samples, played by Austin McMahon | CC0 |
| Brushes: `game_2` | [Swirly Drums](https://github.com/sfzinstruments/karoryfer.swirly-drums) | Karoryfer Samples | CC0 |
| Finger snaps: `menu`, `tense` | [Body percussion](https://github.com/sfzinstruments/body_percussion) | sfzinstruments | CC0 |
| Vibraphone: all music, `your_turn`, `column_clear`, `score`, `round_won`. Saxophone: `menu`, `tense`, `fanfare`. Piano: `game_2`. Wood block: `button`, `score_tick`, `illegal`. Cymbal, wind chimes: `round_ending`, `column_clear`, `game_won` | [VCSL](https://github.com/sgossner/VCSL) | Versilian Studios | CC0 |
| Trumpet: all music, `round_ending`, `round_won`. Trombone: `menu`, `tense`, `fanfare`, `round_ending`, `round_won`. Strings: `game_1`, `tense`, `round_ending`. Timpani: `tense`, `fanfare`, `round_ending`. Harp: `fanfare` | [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) | Versilian Studios | CC0 |
| Air, table knock, party poppers, room echo | Own code | this project | none needed |

**Put this in the game's credits:** "Electric piano samples from jRhodes3 by Jeff Learman
(github.com/sfzinstruments/jlearman.jRhodes3d), CC BY 4.0, mixed and edited. Card sounds by Kenney. Other instruments by
Versilian Studios and Karoryfer Samples." The CC0 sources don't ask for credit. The piano's author allows any use in music,
but it is also heard in button sounds, so naming them keeps the game clearly within the licence.
The link says jRhodes3**d** on purpose: that is the address the licence of jRhodes3c asks for.

## Checked by measurement, 2026-12-23

- Every file loads in pygame-ce 2.5.8 and has the listed length and level (`tests/test_audio.py`).
- Each loop was recorded through pygame's mixer across the join (`audio_src/check_loops.py`): no gap, no lost samples, no click.
- Highest peak in any file is about -5.7 dB, so nothing clips on its own. Several loud sounds at once could still add up.
- All four looping tracks measure about -26 LUFS, the fanfare -17. Every effect except `button_hover` is at least 3 dB louder
  at its loudest moment than the average of any looping track.
- Every instrument was checked for tuning, silent notes and clicks when notes end; long melody notes were checked against
  their chords.
- Not measurable: whether it is pleasant, whether it gets annoying after an hour, and how real the instruments sound.
