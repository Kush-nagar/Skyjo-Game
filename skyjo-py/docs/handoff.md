# Handoff

Written 2026-12-23 for whoever continues this, person or AI session. Read this first, then:
[rules.md](rules.md) (the exact rules and where they come from), [strategy.md](strategy.md) (computer players),
[design.md](design.md) (timings, layout and sound ideas for the visual work).

## Where it stands

**Step 1, a playable game, is done.** 2 to 8 seats, each a person or an easy, medium or hard computer player; full
rules, scoring over several rounds, drag and drop, a player setup screen and a results screen.

**The user is playing it now. Do not start the visual work until they say it plays well.** Fix what they report first.

It is on local `main` and has not been pushed. The Java version (`src/`, `bin/`, the jars) is left as it was.

## Run and test

Needs [uv](https://docs.astral.sh/uv/); it fetches Python and pygame-ce on the first run. From the project folder:

- **Play:** double-click `skyjo-py/play.bat`, or `uv run --project skyjo-py python skyjo-py/main.py`
- **Test:** `uv run --project skyjo-py python -m unittest discover -s skyjo-py/tests -t skyjo-py`

The tests take about 15 seconds and open no window. They are the project check and must pass before anything merges.

| File | What it does |
|---|---|
| `rules.py` | The whole game, no graphics. Refuses illegal moves with `IllegalMove`. |
| `ai.py` | Computer players. They get only a `View`: what the player whose turn it is can see. |
| `main.py` | Draws the game and turns clicks into moves. Everything is placed on a 1600x900 canvas and scaled to the window. |
| `tests/` | `test_rules.py`, `test_ai.py`, and `test_screen.py`, which clicks through the real screen without a window. |

`Game.events` lists what happened in the round. The screen reads it for its message line; animations can use it too.

## Decisions the user made

- Python with pygame-ce, not Godot. The new game lives in `skyjo-py/`, with rules separate from graphics.
- 2 to 8 players. Each player picks the two cards to flip at the start.
- The highest starting pair goes first; in later rounds, whoever ended the last round.
- Three matching face-up cards in a column are removed at once, also after a flip.
- If the player who ended the round is tied or beaten for lowest, their round score is doubled, only if positive.
- The game ends when someone reaches 100. The lowest total wins.
- An empty draw pile is refilled by reshuffling the discards, keeping the top card.
- Computer players: easy, medium, hard, in any seat. They never use hidden cards, and play slowly enough to follow.
- Keep the hard version that wins most, and make sure rounds don't drag on. The user stopped further tuning; other ideas
  stay in `strategy.md`.
- Tests stay fast and are the check before merging. Merge locally, don't push. Use only free or included AI models.

**Chosen by Claude, not the user**, so open to change: a tied starting pair goes to the earliest seat; tied winners share
the win; computer players stop stalling after 20 turns each per round; F11 for full screen; holding Space speeds up
computer turns.

## Review of the code, 2026-12-23

Codex read all of `skyjo-py/`, read-only. It found nothing that blocks normal play. Fixed afterwards, each with a test:

- A second press while dragging a drawn card (a finger on a touchscreen) crashed the game.
- Two very quick clicks on one button could crash it, or add a ninth player.
- Resizing the window kept old copies of every image in memory.
- Several tests would have passed even with the bug they were meant to catch.

## Game check, 2026-12-23

Full games were played through the real screen code with simulated mouse events: 2, 4 and 8 seats, people and all three
computer levels, clicking and dragging, stray clicks, missed drops and seven window sizes. After every move the whole
table was compared with a second, separate version of the rules written from `rules.md`. No difference was found in
rules, scoring, doubling, reshuffling or who starts. A real window was also opened, resized and put in full screen.

Fixed, with a test unless noted:

- F11 from a small window switched the monitor to 1024x768. It now uses the monitor's full resolution. (new)
- The message that the discards were reshuffled was never visible. (new)
- After a game with 7 or 8 players, a double click on "Change players" also removed the last player. (new)
- A column cleared in the final reveal was credited to the wrong player in the message line.
- A click on the outermost pixel of a card could miss.
- Hard now judges a draw by the discards when they are about to be reshuffled.
- `Game.view(seat)` shows a drawn card only to the player holding it.
- `play_out` accepts a game that ends exactly on the last allowed move.
- `test_rounds_do_not_drag_on` fails instead of hanging. (the test itself)
- Fonts are loaded once per size, not for every line. (no test)

Not a bug after all: lifting a second finger during a drag. SDL, the library under pygame, only turns the first finger
into mouse events. This was read in its source, not tried on a touchscreen.

## Known problems

Missing on purpose until the visual stage: animations, sound, a how-to-play screen, and a way back to the menu during a
game. The cards are the original photographed images, about 103x166 pixels, and show the publisher's Skyjo design.

Small things still open:

- Hard slightly overrates a pair of negative cards beside a hidden one: a third match would clear the column and lose
  those points. **Left like this on purpose:** with the obvious fix, hard won only 47% of 1,500 two-player games against
  the version without it. (The reshuffle fix above was in too, but hardly ever matters with 2 players.)
- F11 always fills the main monitor, even if the window is on another one. It has only been tried on Windows, not on
  Linux with Wayland.

Limits of the testing:

- Dragging was tested with simulated mouse events, not by hand, and never on a touchscreen.
- Computer players were tested mostly with 2 players. With 8, hard is only slightly better than medium.
- Tests marked "Java bug" cover bugs found in the Java version.

## Plan for the visual work

Start only after the user says the game plays well.

**Final look, 2026-12-23:** the user chose a mix of both styles and gave a free hand. The finished art is in `assets/final/`;
`style-guide.md` says how to use it, `mockups/` shows the goal. Step 1 is done; step 2 is next.

1. **Two styles first.** Show 2 different visual styles as screenshots of the real game table and let the user pick.
2. **Then build the chosen one:**
   - original, sharp card art
   - smooth dealing, flipping and dragging
   - column-clear and round-end effects
   - sound with a mute button
   - a main menu, player setup and a how-to-play screen
   - an animated scoreboard
3. **Readable everywhere:** easy to read with 8 players, at laptop size and full screen.
4. **Check by looking:** run the game and look at screenshots, not just the tests.
5. **Then a Windows .exe** to share with friends (step 3 of the original plan), built with PyInstaller and tried outside
   the project folder. Windows may warn about unsigned programs. The Skyjo name and card design belong to the publisher,
   so use original art, and a different name if it is shared publicly.
