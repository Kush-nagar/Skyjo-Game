"""Checks the set: every file is there, groups differ for colour-blind eyes, text has contrast, sizes stay small."""
import json
import re

from look import *
import pictures    # colour-blindness simulation of the card concepts


def tone(path, kind):
    im = Image.open(path)
    im = im if kind == "Normal" else pictures.seen_by(im, kind)
    return pictures.lab(pictures.to_linear(np.asarray(im.crop((210, 34, 335, 92)).convert("RGB"), float) / 255).mean((0, 1)))


def contrast(a, b):
    lum = lambda c: sum(k * v for k, v in zip((0.2126, 0.7152, 0.0722), lin(c)))
    a, b = sorted((lum(a), lum(b)))
    return (b + 0.05) / (a + 0.05)


cards = [FINAL / "cards" / f"card_{v}.png" for v in range(-2, 13)] + [FINAL / "cards" / "back.png"]
assert {Image.open(c).size for c in cards} == {(400, 600)}
assert len(list((FINAL / "avatars").glob("*.png"))) == 8
for name, s in json.loads((FINAL / "ui" / "pieces.json").read_text())["stretch"].items():
    w, h = Image.open(FINAL / "ui" / f"{name}.png").size
    assert s[0] + s[2] < w and s[1] + s[3] < h, name
for f in re.findall(r"`((?:cards|ui|icons|avatars|effects|scenes|fonts)/[\w./-]+)`", (HERE.parents[1] / "docs" / "style-guide.md").read_text("utf-8")):
    assert (FINAL / f).exists(), f"style guide names a missing file: {f}"
for kind in ("Normal", *pictures.SEEN):
    t = [tone(FINAL / "cards" / f"card_{v}.png", kind) for v in (-2, 0, 3, 7, 11)]
    low = min(float(np.linalg.norm(a - b)) for i, a in enumerate(t) for b in t[i + 1:])
    print(f"{kind}: smallest difference between two card groups {low:.0f}")
    assert low > 15


def middle(name):
    """The real colour in the middle of a finished piece."""
    im = Image.open(FINAL / "ui" / f"{name}.png").convert("RGB")
    c = im.crop((im.width // 2 - 20, im.height // 2 - 20, im.width // 2 + 20, im.height // 2 + 20)).resize((1, 1), Image.BOX)
    return "#%02X%02X%02X" % c.getpixel((0, 0))


title = Image.open(FINAL / "ui" / "score_panel.png").convert("RGB").getpixel((240, 70))


GOLD, MUTED = "#F2B632", "#B9AEE0"
pairs = [(IVORY, "message_bar", 4.5), (IVORY, "player_panel", 4.5), (GOLD, "dialog", 4.5), (GOLD, "score_chip", 4.5),
         (MUTED, "player_panel", 4.5), (MUTED, "score_row", 4.5), (INK, "score_row_active", 4.5), (INK, "player_panel_active", 4.5)]
for s in ("normal", "hover", "pressed"):    # button labels are large and bold: 3:1 is enough
    pairs += [(INK, f"button_gold_{s}", 3), (IVORY, f"button_violet_{s}", 3), (IVORY, f"button_berry_{s}", 3)]
print(f"gold on the score title: {contrast('#F2B632', '#%02X%02X%02X' % title):.1f}:1")
for color, name, least in pairs:
    c = contrast(color, middle(name))
    print(f"{color} on {name}: {c:.1f}:1")
    assert c >= least, name
total = sum(f.stat().st_size for f in FINAL.rglob("*") if f.is_file())
print(f"whole set: {total / 1e6:.1f} MB")
assert total < 15e6
