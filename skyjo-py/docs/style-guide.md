# Style guide: the final look

"Evening theatre": Night Show's stage, light and gold with Toybox's clear cards. Grown-up, warm, colourful.
All art is in `assets/final/`. The mock-ups in `docs/mockups/` are made only from those files:
`menu.png`, `table4.png`, `table8.png`, `winner.png`.

## Rules of the look

- One light, from the top left. Shadows fall down and slightly right.
- Dark and calm behind, bright and clear in front. The cards are always the most colourful thing on the table.
- Gold means "important": the active player, the main button, totals. At most one gold button per screen.
- Thin gold lines and art-deco corners, no rows of bulbs, no bubbles, no cute faces.
- Never show meaning by colour alone. Add a shape, icon, word or position.

## Colours

| Name | Hex | Use |
|---|---|---|
| Ink | `#0E0A22` | Text on gold, outlines, fields |
| Midnight | `#1A1240` | Panels |
| Deep violet | `#2A1C62` | Rows, quiet areas |
| Violet | `#6A3FE0` | Normal buttons |
| Gold | `#F2B632` | Main button, active player, totals |
| Berry | `#E22F62` | Leave, remove, warnings |
| Teal | `#1FA592` | Switched on; glow of a place where a card may go |
| Ivory | `#FBF3E2` | Text on dark, card edges, icons |
| Muted | `#B9AEE0` | Less important text on dark |

| Cards | Colour | Shape behind the number |
|---|---|---|
| -2, -1 | blue-violet `#4A2BD0` | five-point star |
| 0 | pearl `#C3C6DC` | circle |
| 1 to 4 | teal `#00877A` | four-leaf |
| 5 to 8 | amber `#F08C00` | diamond |
| 9 to 12 | crimson `#BE1238` | sunburst |

6 and 9 are underlined. The back is midnight with a violet fan and a gold star, unlike every face.

## Fonts

Outfit, one family for everything. Sizes are for the 1600x900 canvas; nothing below 18.

| File | Use | Size |
|---|---|---|
| `fonts/Outfit-Black.ttf` | Numbers drawn into the cards; big score pop-ups | 40 and up |
| `fonts/Outfit-Bold.ttf` | Titles 40-46, main button 34-44, buttons 28-30, names 18-36, scores 19-40 | 22-46 |
| `fonts/Outfit-Medium.ttf` | Explanations, column heads | 19-22 |

Text on gold is Ink. Text on every other colour is Ivory. On a disabled button use Muted. Normal capitals, not ALL CAPS.

## Files

Everything is made at twice its size on the 1600x900 canvas, so it stays sharp in full screen. Scale down with
`pygame.transform.smoothscale` and keep the result; don't scale the big picture again every frame.

| File | What it is |
|---|---|
| `cards/back.png`, `cards/card_-2.png` to `cards/card_12.png` | 400x600. No shadow. Drawn 62x93 (8 players) to 146x219 (piles) |
| `scenes/table.jpg`, `scenes/menu.jpg`, `scenes/win.jpg` | 1920x1080, full screen |
| `scenes/trophy.png` | Stands on the winner podium: 430 high, bottom at (318, 652) |
| `logo.png` | Title; about 620 wide in the menu |
| `avatars/*.png` | fox, owl, tiger, wolf, lynx, stag, raven, bear. 320x320 |
| `ui/button_*` | gold, violet, berry, each `normal`, `hover`, `pressed`, `disabled` |
| `ui/button_focus.png` | White ring around the button chosen by keyboard: 10 px bigger on every side |
| `ui/round_*` | Round button for an icon, same four states. Not stretchable |
| `ui/player_panel.png`, `ui/player_panel_active.png` | Name plate, 44 high |
| `ui/board.png`, `ui/board_active.png` | Tray under a player's 12 cards |
| `ui/score_panel.png`, `ui/score_row.png`, `ui/score_row_active.png` | Score list, with a title band (centre 36 px below the top) |
| `ui/score_chip.png` | Small dark box for a total |
| `ui/message_bar.png` | What to do now: gold title, ivory line below |
| `ui/dialog.png` | Settings, help, questions |
| `ui/field.png` | Seat or name field |
| `ui/slider_track.png`, `ui/slider_fill.png`, `ui/slider_knob.png` | Volume and speed |
| `ui/toggle_on.png`, `ui/toggle_off.png` | Switches. "On" also has a tick |
| `ui/pile_slot.png` | Empty pile, same shape as a card |
| `ui/turn_arrow.png` | Points at the active player. Turn it 180 degrees to point up |
| `icons/*.png` | 96x96, ivory: sound, sound_off, music, music_off, settings, help, back, fullscreen, windowed, close, play, pause, plus, minus, check, person, computer, crown, last_round |
| `effects/card_shadow.png` | Under every card |
| `effects/card_glow.png`, `effects/card_glow_teal.png` | Gold: you can take this, or it is in your hand; the card is also raised 16 px. Teal: a card can go here; it stays flat and the glow pulses. Mark every legal place |
| `effects/glow_soft.png`, `effects/rays.png`, `effects/sparkle.png` | Light behind the logo and trophy, twinkles |
| `effects/beam_warm.png`, `effects/beam_violet.png` | Stage beams |
| `effects/confetti_*.png` | Ten foil pieces, 16 to 32 px on screen |

## How the pieces fit

- **Stretching.** `ui/pieces.json` lists every stretchable piece with its corner sizes (left, top, right, bottom, in picture
  pixels). Corners keep their shape, edges and middle stretch. `piece()` in `assets/final_source/mockups.py` does it in 20 lines.
- **Card with shadow or glow.** They stand out an eighth of the card width on each side. For a card `w` wide at (x, y) draw it at
  (x - w/8, y - w/8), size 1.25w x 1.75w. Order: shadow, glow, card.
- **Avatar.** The gold ring is 392/480 of the picture; its centre is at 50% across and 58% down. Ears and antlers stand out above.
- **Player.** Name plate on top, board 2 px under it. Left to right: avatar, name, points showing now, total in the chip.
  "Computer 6" fits at 20 px beside 62 px cards. Longer names shrink to 18, then end in "…".
- **Card gap** is 8% of the card width, board padding 13%. A cleared column stays empty; nothing moves up.

## Places on the 1600x900 canvas

| | 8 players | 4 players |
|---|---|---|
| Other players | 4 on top (y 16), 4 below (y 532), centres x 206, 602, 998, 1394, cards 62 wide | 3 on top (y 18), centres x 330, 800, 1270, cards 62 wide |
| You | first seat, same size | below in the middle (y 404), cards 88 wide |
| Middle | band y 366 to 522; no plate, board or card of a seat reaches into it, only the tips of ears and antlers (6 px) | left: message and piles; right: scores and icons |
| Draw, in hand, discard | x 640, 752, 864, y 369, 98 wide | x 62, 231, 400, y 556, 146 wide |

2 and 3 players: like 4, with 1 or 2 seats on top. 5 to 7: like 8, with each row centred.
In the menu the middle, x 440 to 1160, is free. In the winner scene everything right of x 660 is free.

## Motion

The timings in `design.md` still apply. Ideas for these pieces:

- **Hover:** card up 6 px, 4% bigger, shadow 10% bigger. Buttons just change picture; pressed text moves down 4 px.
- **Your turn:** gold plate and board fade in over 150 ms, the arrow moves up and down 5 px, once per second.
- **Flip:** squeeze the width to zero, change the picture, open again.
- **Column cleared:** `glow_soft` behind the three cards, 6 to 8 sparkles, then the cards fly to the discard pile.
- **Menu:** beams hang from the top and swing 4 degrees in 6 to 8 seconds; sparkles on the logo take turns, one per second.
- **Winner:** trophy drops in with a small bounce, `rays` turns slowly (one turn in 40 s), confetti falls and spins behind
  the trophy and the score panel. The points count up.
- Offer "less motion": no beams, confetti or bounce.

## Checks

`assets/final_source/check.py` measures the finished files. Smallest colour difference between two card groups (CIE76, 2 is just
visible): see the table. This is a simulation, not a test with colour-blind players.

| Sight | Normal | Red-blind | Green-blind | Blue-blind |
|---|---|---|---|---|
| Difference | 47 | 21 | 28 | 31 |

Text contrast, measured on the finished pieces: all text on panels, rows and name plates is 7:1 or better, gold on the violet score title 6:1. Button labels are
between 3.7:1 (ivory on a berry button under the mouse) and 10.9:1; that is enough only for large text, so keep button labels
at 26 px bold or more. The numbers were also looked at with cards only 45x68 in size.

## Where it comes from, and licences

1. **GPT** (image tool of OpenAI Codex, included in the user's plan) painted eight new pictures on 2026-12-23, after looking at the
   two concept overviews: menu, winner scene, table, trophy, cards, avatars, logo, interface parts. They are kept in
   `assets/final_source/gpt/`.
2. **Claude** reviewed and refined them:

| Part | What was done |
|---|---|
| Menu, winner scene, table | GPT's pictures. Dead black areas lit, the table's uneven light evened out, painted cards replaced by the game's own |
| Trophy, avatars | GPT's pictures. Cut out cleanly; avatars made brighter for small sizes |
| Cards, buttons, panels | Rebuilt in 3D (Blender) after GPT's design: stronger colours, exact symmetry, big numbers, stretchable |
| Logo | Lettering rebuilt after GPT's. Its star sat on the O like the tail of a Q, so it moved inside the O |
| Confetti | GPT's foil pieces from the Night Show concept, in calmer colours |
| Icons, beams, glows, shadows | Drawn by our own scripts |

- Under OpenAI's terms the user owns the pictures, as far as the law allows; details in `concepts/backgrounds/NOTES.md`.
  Nothing else limits the art. No stock art and no art, logo or character of another game was used.
- **Outfit**: The Outfit Project Authors, SIL Open Font License 1.1, `fonts/OFL.txt`. Fixed weights were made from the variable
  font at https://github.com/google/fonts/tree/main/ofl/outfit. Keep the licence file with the fonts.
- The name Skyjo belongs to its publisher. Use another name if the game is shared publicly.

## Making it again

Python 3.11 and `pip install "bpy==4.5.*" shapely fonttools pillow numpy scipy pygame-ce`. In `assets/final_source/`:

    python cards.py                  # or: python cards.py back 7
    python ui.py                     # or: python ui.py logo dialog
    python raster.py gpt             # scenes, avatars, icons, effects
    python mockups.py
    python check.py
