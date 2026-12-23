# Background previews: two styles

Previews only. The game does not use any of these files yet. Start with the two overview pictures:

- `toybox_overview.png`: style A, bright daytime toy world
- `nightshow_overview.png`: style B, evening game show

## Files, the same in `toybox/` and `nightshow/`

| File | What it is |
|---|---|
| `table.png` | Game table. Decoration only along the edges and in the corners. |
| `menu.png`, `menu_with_logo.png` | Main menu, without and with the logo. Room for buttons in the lower middle. |
| `win.png` | Winner scene. Free for the score panel from x=800 to the right edge. |
| `logo.png` | Title logo, transparent. |
| `table_8_players_test.png` | Readability test only, not game art. |
| `layers/` | The parts, for later animation. |

Scenes are 1920x1080, the same shape as the game's 1600x900 canvas: multiply positions by 1600/1920.

## Putting the layers together

All full-size layers go at (0, 0), in this order, with normal alpha blending. The result is exactly the finished picture.

- Toybox menu: `menu_base`, `menu_clouds`, `menu_balloons`
- Toybox win: `win_base`, `win_clouds`, `confetti`, `trophy_shadow`, `trophy`, `win_sparkles`
- Night Show menu: `menu_base`, `beam_1` to `beam_4`, `menu_sparkles`
- Night Show win: `win_base`, `confetti`, `trophy_shadow`, `trophy`, `win_sparkles`

`trophy.png` is not full-size. Scale and place it: Toybox 511x450 at (124, 222), Night Show 466x440 at (119, 240).

Loose parts to move one by one: `cloud_*`, `balloon_*`, `lamp_*` (spare, not in the scenes), `sparkle`, `confetti_pieces/`.

## Where the art comes from, and its licence

- All scenes, props and logos were made for this project on 2026-12-23 with the image tool of OpenAI Codex, included in the
  user's plan. No existing picture was used as input, only written descriptions and pictures made earlier in this task.
- Under OpenAI's terms of use (version of 1 January 2026) the user owns the output, as far as the law allows. Others may get
  similar pictures, and purely AI-made art may not be protected by copyright everywhere:
  https://openai.com/policies/row-terms-of-use/
- Sparkles, light beams, shadows and the confetti arrangement were made with our own code. No stock art was used.
- Labels in the overviews and names in the 8-player test: Lilita One, SIL Open Font License 1.1, https://fonts.google.com/specimen/Lilita+One
- Cards in the 8-player test come from this project's separate card graphics task.
- The lettering is our own, but the name Skyjo belongs to its publisher. Use another name if the game is shared publicly.

## What the research said, and how it was used

- Monopoly Go's art lead sums the style up in one word and checks everything against it, and says "the art also needs to
  serve the game". Here: one clear idea per style, one main object per scene.
  https://www.pocketgamer.biz/the-recipe-behind-monopoly-gos-art-style/
- Card games keep the backdrop quiet so the cards stand out, and build scenes in layers. Here: an empty table with a faint
  pattern, and separate layers.
  https://gamedeveloper.com/design/contrast-and-user-focus-in-ui-design-for-an-online-ccg
- Game logos need heavy letters, a dark outline and little clutter, and must work at small sizes. Here: tested at three sizes.
  https://gamedeveloper.com/art/designing-game-logos
- Text needs a plain background or a strong outline. Here: player names on the table are outlined.
  https://gameaccessibilityguidelines.com/full-list/
