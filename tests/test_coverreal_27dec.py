"""The long film's cover maker with the REAL drawer (27 Dec 2026): a cover's paper has no shots, and every other test stands in for the drawer. Offline; needs node, three and a browser (else skipped)."""
import json, os, pathlib, shutil

import pytest
from PIL import Image

from whatifs import clickrules as CK, comicwrite as CW

S = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage"
BROWSERS = ("/usr/bin/google-chrome", "/usr/bin/chromium-browser", "/usr/bin/chromium", r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
TITLE = "What If You Could Stop The Kettle"


@pytest.mark.parametrize("aspect", ["16:9", "9:16"])
def test_both_covers_are_drawn_by_the_cover_road(tmp_path, setting, aspect):
    if not shutil.which("node") or not (S / "node_modules" / "three").is_dir() or not (os.environ.get("CHROME") or any(os.path.exists(p) for p in BROWSERS)):
        pytest.skip("no browser: the real cover drawer is NOT checked")
    setting("COVER_PAINTED_ON", "FALSE")
    lines = [{"say": f"you hold the kettle still and number {i} goes by slowly", "who": {1: "hero", 3: "grubb"}.get(i % 6, ""), "place": "kitchen", "seen": "", "shown": "", "hurt": False} for i in range(8)]
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f: json.dump({"clock": CW.estimate(lines)}, f)
    order = {k: {"line": i, "hero": "hero", "hero_face": "sly", "other": "grubb", "other_face": "angry", "thing": "clock", "words": "ONE SECOND"} for k, i in (("a", 0), ("b", 6))}
    script = {"lines": lines, "drawer": "stage", "paper": {"people": [{"name": "hero"}, {"name": "grubb"}], "carrier": "note"}, "cover_order": order}
    out = CK.covers({"id": "F1", "title": TITLE}, script, str(tmp_path), 2, aspect=aspect)
    for key, path in zip("ab", out):
        with Image.open(path) as im:
            w, h = im.size
        assert (w > h) == (aspect == "16:9"), (aspect, w, h)
        if os.path.isdir("out"): shutil.copy(path, f"out/cover_{key}{'' if aspect == '16:9' else '_upright'}.jpg")
    assert len(out) == 2
