"""Measures every finished file and writes assets/audio/audio.json: what it is for, its length and its level."""
import json

import numpy as np

from dsp import OUT, SR, load, lufs, punch, true_peak

USE = {
    "music/menu": "Main menu and player setup", "music/game_1": "Calm table music, first track",
    "music/game_2": "Calm table music, second track", "music/tense": "Last turns of a round",
    "music/fanfare": "Final results, once",
    "sfx/deal": "One card dealt", "sfx/draw": "Card taken from the draw pile", "sfx/flip": "Card turned over",
    "sfx/pickup": "Card lifted by hand, or discard taken", "sfx/place": "Card laid into the grid",
    "sfx/discard": "Card thrown on the discard pile", "sfx/illegal": "Move not allowed", "sfx/column_clear": "Three of a kind cleared",
    "sfx/your_turn": "A person's turn begins", "sfx/round_ending": "Someone has turned their last card",
    "sfx/score_tick": "Score counting up", "sfx/score_total": "Score has finished counting", "sfx/round_won": "Round result",
    "sfx/game_won": "Winner shown; sounds over the fanfare", "sfx/button_hover": "Pointer on a button",
    "sfx/button_press": "Button pressed", "sfx/dialog_open": "Dialog opens", "sfx/dialog_close": "Dialog closes",
}

if __name__ == "__main__":
    out = {}
    for path in sorted(OUT.rglob("*.ogg")):
        name = path.relative_to(OUT).with_suffix("").as_posix()
        x = load(path)
        family = name if name in USE else name.rsplit("_", 1)[0]
        out[name] = {
            "use": USE[family], "loop": name.startswith("music/") and name != "music/fanfare", "seconds": round(len(x) / SR, 3),
            "loudest_100ms": round(punch(x), 1), "peak_db": round(true_peak(x), 1),
            "rms_db": round(10 * np.log10((x ** 2).mean()), 1), "kb": round(path.stat().st_size / 1000),
        }
        if name.startswith("music/"):
            out[name]["lufs"] = round(lufs(x), 1)
    lines = ",\n".join(f"  {json.dumps(k)}: {json.dumps(v)}" for k, v in out.items())
    (OUT / "audio.json").write_text("{\n" + lines + "\n}\n")
    assert {n if n in USE else n.rsplit("_", 1)[0] for n in out} == set(USE), "a sound is missing"
    print(len(out), "files", round(sum(v["kb"] for v in out.values()) / 1000, 1), "MB")
