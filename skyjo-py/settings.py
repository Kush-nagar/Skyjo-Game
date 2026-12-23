"""What the game remembers between starts. A missing or damaged file just means the normal values."""
import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

from ai import LEVELS
from rules import MAX_PLAYERS, MIN_PLAYERS

KINDS = ("person",) + LEVELS
SPEEDS = ("slow", "normal", "fast")
NAME_LENGTH = 12
AVATARS = 8
FOLDER = Path(os.environ.get("APPDATA") or Path.home() / ".config") / "Skyjo"


def default_seats():
    return [{"name": n, "kind": k, "avatar": i} for i, (n, k) in enumerate(
        (("You", "person"), ("Mia", "medium"), ("Leo", "medium"), ("Nora", "medium")))]


@dataclass
class Settings:
    music_on: bool = True
    music: int = 80          # volume in per cent
    effects_on: bool = True
    effects: int = 80
    speed: str = "normal"
    less_motion: bool = False
    fullscreen: bool = False
    seats: list = field(default_factory=default_seats)
    path: Path | None = None

    @classmethod
    def load(cls, path=None):
        new = cls(path=Path(path) if path else FOLDER / "settings.json")
        try:
            data = json.loads(new.path.read_text("utf-8"))
        except (OSError, ValueError, RecursionError):
            return new
        if not isinstance(data, dict):
            return new
        for key in ("music_on", "effects_on", "less_motion", "fullscreen"):
            if isinstance(data.get(key), bool):
                setattr(new, key, data[key])
        for key in ("music", "effects"):
            if type(data.get(key)) is int:
                setattr(new, key, max(0, min(100, data[key])))
        if data.get("speed") in SPEEDS:
            new.speed = data["speed"]
        if good_seats(data.get("seats")):
            new.seats = [{k: s[k] for k in ("name", "kind", "avatar")} for s in data["seats"]]
        return new

    def save(self):
        data = asdict(self)
        path = data.pop("path")
        if not path:
            return
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            new = path.with_suffix(".new")
            new.write_text(json.dumps(data, indent=1), "utf-8")
            os.replace(new, path)  # never leaves half a file behind
        except OSError:
            pass  # a full or read-only disk must not stop the game


def good_seats(seats):
    return (isinstance(seats, list) and MIN_PLAYERS <= len(seats) <= MAX_PLAYERS
            and all(isinstance(s, dict) and isinstance(s.get("name"), str) and 0 < len(s["name"].strip()) <= NAME_LENGTH
                    and s["name"].isprintable() and s.get("kind") in KINDS and type(s.get("avatar")) is int
                    and 0 <= s["avatar"] < AVATARS for s in seats)
            and len({s["avatar"] for s in seats}) == len(seats))
