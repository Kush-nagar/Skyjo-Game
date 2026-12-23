# Card and interface graphics: two styles to choose from

Previews only. The game does not use any of this yet.

| Look at | Toybox | Night Show |
|---|---|---|
| Everything together | `toybox_overview.png` | `nightshow_overview.png` |
| 4-player table, 1600x900 | `toybox_table.png` | `nightshow_table.png` |
| Separate transparent pieces | `toybox/cards/`, `toybox/ui/` | `nightshow/cards/`, `nightshow/ui/` |

## The pieces

- **Cards**, 600x900: `back.png` and `card_-2.png` to `card_12.png`. The game draws them at 45x68 (8 players) to 100x150.
- **Buttons**: three colours, each `normal`, `hover`, `pressed` and `disabled`. No words on them, so the game writes the label.
- **Panels**: `player_panel`, `score_panel`, `score_row`, `score_row_active`, `message_bar`, `board`, `pile_slot`. Also blank.
- **Avatars**: fox, bunny, frog, penguin. With more than four players, some more are needed.
- **Active player**: `board_active` and `panel_active` go around the piece, `turn_arrow` points at it.

Shadows on the table are not part of the pieces; `source/pictures.py` shows how they were added and where everything sits.

## Card groups

Colour is never the only sign: each group also has its own shape behind the number, and 6 and 9 are underlined.

| Cards | Shape | Toybox | Night Show |
|---|---|---|---|
| -2, -1 | star | violet | blue |
| 0 | circle | white | white |
| 1 to 4 | clover | teal | teal |
| 5 to 8 | diamond | yellow | orange |
| 9 to 12 | burst | red | crimson |

Smallest colour difference between any two groups (CIE76; about 2 is just visible), calculated from the finished cards.
It is a simulation, not a test with colour-blind players. `source/pictures.py` stops if a value falls to 15 or lower.

| Sight | Toybox | Night Show |
|---|---|---|
| Normal | 50 | 56 |
| Red-blind | 28 | 28 |
| Green-blind | 35 | 21 |
| Blue-blind | 44 | 32 |

## What was looked at first

Only ideas were taken from these, no art.

- [How Monopoly Go got its art style](https://www.pocketgamer.biz/the-recipe-behind-monopoly-gos-art-style/): one clear
  idea per style, bold shapes, colour that gives volume. Hence one toy world and one show world, each kept up everywhere.
- [Colour-blind decks in Uno Mobile, Skip-Bo and Phase 10](https://www.pocketgamer.com/uno-mobile/beyond-color-update):
  a shape for each colour. Hence the five group shapes.
- [Improving readability in Dragon Bridge](https://www.gamedeveloper.com/design/improving-readability-in-dragon-bridge):
  keep to card conventions, big and at the top left. Hence the corner numbers as well as the large one.
- [Building a 3D button](https://www.joshwcomeau.com/animation/3d-button/): the face moves, the base stays. Hence the states.
- Colour-blindness simulation: the full-strength matrices of Machado, Oliveira and Fernandes (2009).

## Sources and licences

| What | Made by | Licence |
|---|---|---|
| All cards, panels, buttons, avatars | Original, modelled for this project by the scripts in `source/` | See below |
| Card numbers: Titan One | Rodrigo Fuenzalida | SIL Open Font License 1.1, `fonts/OFL-TitanOne.txt` |
| All other text: Lilita One | Juan Montoreano | SIL Open Font License 1.1, `fonts/OFL-LilitaOne.txt` |

**The artwork** was made from scratch for this game's owner, with nothing from anyone else in it except the shapes of the
numbers (Titan One, whose licence allows this). No outside licence limits it: the owner may use, change and share it freely.
The repository has no licence for other people yet. Whether others may reuse the art is the owner's choice, still open.

Both fonts come from [Google Fonts](https://github.com/google/fonts) and may be shared with the game if their licence files go along.
Tools, all free: Blender 4.5 as a Python package (GPL; it does not cover the pictures made with it), Shapely, fontTools, Pillow, NumPy.
No art, logo or character of another game was used, nor the publisher's Skyjo card design. No image generator was used.

## Drawing them again

Needs Python 3.11 and `pip install "bpy==4.5.*" shapely fonttools pillow numpy` (bpy is about 300 MB; if pip can't find it,
add `--extra-index-url https://download.blender.org/pypi/`). Then, in `source/`:

    python cards.py               # or: python cards.py toybox 7 back
    python ui.py                  # or: python ui.py nightshow avatar_fox
    python pictures.py            # overviews and tables
