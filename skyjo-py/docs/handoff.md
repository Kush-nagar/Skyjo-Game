# Handoff

Written 2026-12-23 for whoever continues this, person or AI session. Read this first, then:
[rules.md](rules.md) (the exact rules and where they come from), [strategy.md](strategy.md) (computer players),
[design.md](design.md) (timings, layout and sound ideas for the visual work).

## Where it stands

**The whole game is built (2026-12-23):** main menu, player setup, how to play, settings, credits, the table for 2 to 8
players, round results, winner, pause; animations, music and effects. It is on local `main`, not pushed. The Java version
(`src/`, `bin/`) is code only: its card photos and the jars were removed on 2026-12-23, so it no longer runs. Next: the user plays it and reports; after that a Windows .exe (see the end).

## Run and test

Needs [uv](https://docs.astral.sh/uv/); it fetches Python and pygame-ce on the first run. From the project folder:

- **Play:** double-click `skyjo-py/play.bat`, or `uv run --project skyjo-py python skyjo-py/main.py`
- **Test:** `uv run --project skyjo-py python -m unittest discover -s skyjo-py/tests -t skyjo-py`

The tests take about 15 seconds and open no window. They are the project check and must pass before anything merges.

| File | What it does |
|---|---|
| `rules.py` | The whole game, no graphics. Refuses illegal moves with `IllegalMove`. |
| `ai.py` | Computer players. They get only a `View`: what the player whose turn it is can see. |
| `main.py` | The window, the stack of screens, mouse and keyboard, the main loop. |
| `table.py` | The game table: animations, clicking, dragging, messages. |
| `screens.py` | Every other screen. |
| `ui.py` | Draws the art in `assets/final/` on a 1600x900 canvas scaled to the window; buttons, sliders, text. |
| `audio.py` | Music and effects. Volumes per sound are in `GAIN`, `DUCK` and `LATER` at the top. |
| `settings.py` | What is remembered, in `%APPDATA%/Skyjo/settings.json`. |
| `tests/` | `test_rules.py`, `test_ai.py`, and `test_screen.py`, which clicks through the real screen without a window. |

How the pieces fit:

- `Game` changes at once. `Table.shown` is what the player sees. `Table.animate()` turns new `Game.events` into a list of
  timed animations; each changes `shown` when it starts or ends. When nothing moves, `shown` must equal the game: the tests
  check this after every move, also after random clicking.
- Clicking or dragging the discard doesn't tell the game yet (`Table.lifted`), because the rules forbid giving it back. The
  game's `take` and `swap` happen together when the card is placed. Until then Esc or the discard pile puts it back.
- During somebody else's animation clicks do nothing; during your own it jumps to the end and then does what you clicked.
  A click skips the deal and the final reveal.
- For 250 ms after every change of screen, presses are ignored, so a double click can't hit what appears under the mouse.
- With 2 to 4 seats the person to move gets the big board, after an "I'm ready" button if several people play. With 5 to 8
  all boards stay where they are.
- To swap a sound, replace the file under the same name in `assets/audio/` and update `audio.json` (a test compares them).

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

- Nobody has listened to the music and effects yet; they were only measured.
- A game can't be saved: leaving it loses the scores. The game asks first.
- One of three speed measurements in a real window gave 37 frames a second instead of 60, on every screen alike. The cause was
  not found; perhaps the window was in the background, where Windows slows timers down. It did not happen again.

## Checks of the finished game, 2026-12-23

- Speed at 1920x1080 with 8 players, real window: 60 frames a second (limit 60); drawing a table frame takes about 4 ms of the 16
  available. In full screen at 2560x1600 about 7 ms, menu 13, winner 11.
- Memory: about 175 MB, no growth between rounds 3 and 5 of continuous 8-player play.
- Sound: the mixed output of dealing with 8 players, fast computer play, and a round end with columns cleared was recorded
  at full volume: loudest peak -3 dB, nothing clipped.
- Not tested: a touchscreen, a real mouse in a human hand, two monitors, Linux or a Mac.

## Next: a Windows .exe

Step 3 of the original plan: build it with PyInstaller and try it outside the project folder. Windows may warn about
unsigned programs. The name Skyjo belongs to its publisher: use a different name if the game is shared publicly.
