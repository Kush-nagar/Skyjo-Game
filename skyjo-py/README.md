# Skyjo in Python: notes for developers

What the game is, how to install it and how to play: see the [main README](../README.md).

With [uv](https://docs.astral.sh/uv/) installed, from the project folder:

- **Play:** `uv run --project skyjo-py python skyjo-py/main.py`, or double-click `play.bat`
- **Test:** `uv run --project skyjo-py python -m unittest discover -s skyjo-py/tests -t skyjo-py` (opens no window)

| File | What it does |
|---|---|
| `rules.py` | The game itself, no graphics |
| `ai.py` | The computer players |
| `main.py` | The window, the input and the main loop |
| `table.py` | The game table |
| `screens.py` | Every other screen |
| `ui.py` | Drawing, buttons and text |
| `audio.py` | Music and effects |
| `settings.py` | What is remembered between starts |

Start with [docs/handoff.md](docs/handoff.md). The other notes are in `docs/` too.
