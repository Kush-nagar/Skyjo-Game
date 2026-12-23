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

## Known problems

Missing on purpose until the visual stage: animations, sound, a how-to-play screen, and a way back to the menu during a
game. The cards are the original photographed images, about 103x166 pixels, and show the publisher's Skyjo design.

Small bugs, found in the review and still open:

- Hard, when the draw pile has just run out, judges a draw by all unseen cards instead of the discards about to be
  reshuffled. It can pick a slightly worse move. Rare, mostly with 8 players.
- Hard slightly overrates a pair of negative cards beside a hidden one: a third match would clear the column and lose
  those points.
- If a column clears in the final reveal, the message line can credit the wrong player. The scores are right.
- Right at the edge of a card, a click can miss by one pixel at some window sizes.
- On a touchscreen, lifting a second finger drops the card being dragged, wherever that finger was.
- `text()` in `main.py` loads the font again for every line it draws. Not noticeable now; fix it before adding animations.
- `test_rounds_do_not_drag_on` would hang, not fail, if rounds stopped ending.
- F11 may do nothing on Linux with Wayland. The game has only been run on Windows.
- `Game.view(seat)` shows a drawn card to every seat. Harmless now, because only the player whose turn it is asks for a
  view. Fix it before adding network play.
- `play_out` in `ai.py`, used by tests, reports an unfinished game if it ends exactly on the last allowed move.

Limits of the testing:

- Dragging was tested with simulated mouse events, not by hand.
- Computer players were tested mostly with 2 players. With 8, hard is only slightly better than medium.
- Tests marked "Java bug" cover bugs found in the Java version.

## Plan for the visual work

Start only after the user says the game plays well.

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
