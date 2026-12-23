# Design notes: making it feel polished

Items tagged with a source come from a page that was read. Everything tagged **(judgement)** is a starting value chosen for this game, to be tuned by playing.

## Sources

- [NNG] Nielsen Norman Group, animation duration and easing: https://www.nngroup.com/articles/animation-duration/
- [GAG] Game Accessibility Guidelines, full list: https://gameaccessibilityguidelines.com/full-list/
- [XAG] Xbox Accessibility Guideline 101, text size: https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/101
- [JUICE] Brad Woods, notes on "juice": https://garden.bradwoods.io/notes/design/juice

## Principles

- Most UI animation belongs between 100 and 500 ms; 500 ms starts to drag. Use the shortest time that is not jarring. [NNG]
- Ease out for things arriving; ease in is acceptable for things leaving. Linear looks wrong. Arcs look more natural than straight diagonals. [NNG]
- The more often an animation plays, the shorter and subtler it should be. [NNG]
- Put the polish into the actions repeated every turn, not only into rare events. [JUICE]

## Card movement (judgement, within the ranges above)

| Action | Duration | Easing | Notes |
|---|---|---|---|
| Hover lift | 100 ms | ease-out cubic | rise 6 px, scale 1.04, softer and larger shadow |
| Pick up / drop | 120 ms | ease-out cubic | dragged card follows the pointer with no delay |
| Draw from pile to "held" spot | 250 ms | ease-out cubic | slight arc |
| Swap into grid | 320 ms | ease-out cubic | new card in and old card out together, old starts 60 ms later |
| Flip | 260 ms | ease-in then ease-out | scale width 1 to 0, change face, 0 to 1; lift a few px mid-flip |
| Invalid drop | 220 ms | ease-out back | snap back |
| Deal | 180 ms per card, 30 ms stagger | ease-out | any click skips; 96 cards at 8 players is about 3 s |
| Column clear | 150 ms glow, then 350 ms fly to discard, 60 ms stagger | ease-in | the three cards visibly leave; the gap stays empty |
| Final reveal | 260 ms flip, 80 ms stagger, player by player | | |

- ease-out cubic: `1 - (1 - t) ** 3`
- Animate by elapsed time, not frame count.
- The rules state changes at once; the view replays it. Block input only for the card being moved.

## Computer turns (judgement)

Think 500 ms, show the pick (draw or discard highlighted) 300 ms, move 320 ms, pause 400 ms. About 1.5 s per turn, roughly 10 s for a full round of 7 computers. Provide Slow / Normal / Fast; adjustable game speed is a basic guideline [GAG].

## Turn clarity

- Current player: bright border and glow on their board, name in a top banner ("Ana's turn"). Never colour alone [GAG]: add the text and a marker arrow.
- One prompt line that always says what to do now: "Draw or take the discard", "Choose a card to swap, or click the discard pile to throw this away", "Flip a face-down card". Keeping the current objective visible is recommended [GAG].
- Highlight legal targets only, and make clickable things visibly clickable [GAG].
- A short last-action line ("Ben took the 3 and swapped out an 11") so computer turns can be followed. (judgement)
- When someone ends the round: banner "Last turns", with a marker on the ender. (judgement)
- Tint the discard pile's top value large; it is the most-read number on the table. (judgement)

## Sound

- Separate mute or volume for effects and music. [GAG]
- Distinct sounds for distinct events; nothing essential by sound alone. [GAG]
- Set of effects (judgement): deal tick, draw slide, place thud, flip snap, column-clear chime, "last turns" cue, your-turn ping for humans, score count tick, win fanfare.
- 50 to 300 ms each; vary pitch or pick from 3 takes for repeated sounds so dealing does not machine-gun. (judgement)
- Sound starts with the motion; the place thud lands on arrival. (judgement)
- Use self-made or CC0 sounds and card art only; do not copy Magilano's logo or art. (judgement)

## Menus (judgement)

- Main: Play, How to play, Settings, Quit.
- Setup on one screen: player count 2 to 8; each seat has a name and Human / Easy / Medium / Hard. Sensible default (1 human, 3 medium) so Play is two clicks. Remember the last setup.
- Pause on Esc: resume, how to play, sound, speed, quit (with confirmation).
- How to play: 3 or 4 short pages with pictures, reachable during a game. Reminders of controls and rules during play are recommended [GAG].
- Buttons at least 40 px high at 768p; large, well-spaced targets [GAG].

## Scores

- Running total always visible beside each name. (judgement)
- Round-end panel, sorted by total: player, round score, "x2" badge with the reason ("tied for lowest"), new total, bar toward 100.
- Count up over about 600 ms; click to skip. Let the player advance at their own pace [GAG].
- History table: one column per player, one row per round, like the paper score pad. (judgement)
- Game end: winner banner, full table, "Play again" with the same seats.

## Readability with 8 players

- Minimum text size for PC: 18 px at 1080p. [XAG] Provide high contrast [GAG] and carry meaning by more than colour [GAG].
- Layout (judgement): 8 boards as 4 across, 2 down, with draw and discard piles in a band between them. 2 to 4 players get larger boards.
- Budget at 1366x768: each board cell about 340 x 280; card about 52 x 76 with 6 px gaps; card number 34 px or more; names 18 px or more. At 1920x1080 scale by 1.4 (cards about 74 x 106).
- Numbers: big, centred, dark outline on every card colour. Face-down backs must be clearly unlike any face. Underline 6 and 9.
- Value colour bands as on the real cards (dark blue, light blue, green, yellow, red) help scanning, but the number is the information. See rules.md.
- Cleared columns keep their space so boards never reflow.
- Compute sizes from the window size and render text and cards at native resolution; do not stretch one small bitmap. Support resizing and fullscreen (F11).
- Optional: hover a small board to enlarge it.
