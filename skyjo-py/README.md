# Skyjo in Python

Needs [uv](https://docs.astral.sh/uv/), which fetches everything else on the first run.

- **Play:** double-click `play.bat`, or run `uv run --project skyjo-py python skyjo-py/main.py` from the project folder.
- **Test:** `uv run --project skyjo-py python -m unittest discover -s skyjo-py/tests -t skyjo-py`

`rules.py` is the game, `ai.py` the computer players, `main.py` the window, `table.py` the game table, `screens.py` every other screen. Start with `docs/handoff.md`; the other notes are in `docs/` too.
