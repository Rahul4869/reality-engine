"""PART B (27 Dec 2026): Instagram's page cuts an upright cover (1080x1920) to its middle 3:4 (rows 240..1680).
Every upright cover maker keeps words, faces and the one thing strictly inside rows 260..1660, checked by geometry
in clickrules (the one cover acceptance gate), relayed out by code on failure without buying again, while wide
covers (16:9) stay byte-for-byte identical. Offline, WI_FAKE=1."""
import hashlib, json, os
import numpy as np
import pytest
from PIL import Image, ImageDraw

from whatifs import clickrules as CK, scenecut as SC, shorts2 as SH, specials as SP, storycover as COV

BG = (40, 90, 140)
SHORT_TITLE = "GO"
LONG_TITLE = "WHAT IF EVERY SINGLE CLOCK ON EARTH STOPPED RUNNING AT MIDNIGHT FOREVER"


@pytest.fixture(autouse=True)
def _letters_of_this_machine(monkeypatch):
    house = any(os.path.isfile(f) for f in ("fonts/Anton-Regular.ttf", os.path.join(os.environ.get("WINDIR") or "", "Fonts", "impact.ttf")))
    if not house:
        monkeypatch.setattr(CK, "LETTERS_PX", 7)


def _ink_rows(path, bg=BG):
    a = np.asarray(Image.open(path).convert("RGB"), dtype=int)
    hit = np.where((np.abs(a - np.array(bg)).sum(2) > 40).any(1))[0]
    assert len(hit) > 0, f"no drawn pixels found in {path}"
    return int(hit[0]), int(hit[-1]) + 1


def _order(**kw):
    base = {"line": 0, "hero": "hero", "hero_face": "sly", "other": "grubb", "other_face": "angry", "thing": "clock", "words": "ONE SECOND"}
    base.update(kw)
    return base


def _drawn_upright(d, table, heads=None, boxes=None, bg=(47, 143, 157)):
    os.makedirs(d, exist_ok=True)
    W, H = tuple(table.get("canvas") or (1080, 1920))
    im = Image.new("RGB", (W, H), bg)
    dr = ImageDraw.Draw(im)
    if heads is None:
        heads = {}
        for e in table["elements"]:
            if e.get("kind") == "figure":
                x, y, w, h = e["box"]
                hh = int(e.get("headH") or 0.56 * h)
                heads[e["id"]] = [x + 10, y, x + w - 10, y + hh]
    if boxes is None:
        boxes = {}
        for e in table["elements"]:
            if e.get("kind") not in ("fill", "figure"):
                x, y, w, h = e["box"]
                boxes[e.get("id") or e["kind"]] = [x, y, x + w, y + h]
    for b in heads.values():
        dr.ellipse(b, fill=(234, 150, 91))
    n = next(e for e in table["elements"] if e.get("kind") == "note")["box"]
    dr.rectangle((n[0], n[1], n[0] + n[2], n[1] + n[3]), fill=(255, 210, 63))
    im.save(os.path.join(d, "f00000.jpg"), quality=95)
    Image.new("RGB", (W, H), (255, 0, 255)).save(os.path.join(d, "z00000.png"))
    with open(os.path.join(d, "notes.json"), "w", encoding="utf-8") as f:
        json.dump({"cover": {"heads": heads, "hands": [], "boxes": boxes}}, f)
    return d


def _fake_upright_drawer(seen, bad_first=None):
    def run(paper, out, a, b, **kw):
        with open(paper, encoding="utf-8") as f:
            C = json.load(f)["cover"]
        seen.append((C, kw))
        extra = bad_first if (bad_first and len(seen) == 1) else {}
        _drawn_upright(out, C, **extra)
    return run


# ------------------------------------------------------------------ 1. geometry acceptance check refuses out-of-band words, faces and things
def test_upright_cover_with_word_at_line_200_or_head_or_thing_outside_band_is_refused(tmp_path):
    t = CK.auto_table(_order(words="STOP NOW"), "#2f8f9d", aspect="9:16")
    d = _drawn_upright(str(tmp_path), t)
    out = os.path.join(d, "cover.png")
    lettered = CK.letter(t, os.path.join(d, "f00000.jpg"), os.path.join(d, "z00000.png"), out)
    with open(os.path.join(d, "notes.json"), encoding="utf-8") as f:
        notes = json.load(f)["cover"]

    # Word at line 200 (above 260) must be refused by geometry, not pixel guesses
    bad_word_top = dict(lettered, box=[200, 200, 880, 360])
    faults = CK.measure(t, notes, bad_word_top, out)
    assert any(c == "middle" for c, _ in faults), faults

    # Word past line 1660 must be refused
    bad_word_bot = dict(lettered, box=[200, 1520, 880, 1700])
    faults = CK.measure(t, notes, bad_word_bot, out)
    assert any(c == "middle" for c, _ in faults), faults

    # Face/head above line 260 must be refused
    bad_head = dict(notes, heads=dict(notes["heads"], hero=[60, 180, 460, 620]))
    faults = CK.measure(t, bad_head, lettered, out)
    assert any(c == "middle" for c, _ in faults), faults

    # The one thing past line 1660 must be refused
    bad_thing = dict(notes, boxes=dict(notes["boxes"], clock=[440, 1500, 640, 1690]))
    faults = CK.measure(t, bad_thing, lettered, out)
    assert any(c == "middle" for c, _ in faults), faults

    # Direct geometry helper refuses row 200 and passes 260..1660
    assert CK.upright_faults((1080, 1920), [("the words", [100, 200, 900, 340])])
    assert CK.upright_faults((1080, 1920), [("the words", [100, 260, 900, 1660])]) == []


# ------------------------------------------------------------------ 2. stage upright cover maker (short and long title)
@pytest.mark.parametrize("words", [SHORT_TITLE, "NEVER LOOK BACK AGAIN"])
def test_stage_upright_cover_short_and_long_title_in_middle_band(tmp_path, words):
    seen = []
    path, notes, faults = CK.draw_cover(_order(words=words), "#2f8f9d", str(tmp_path), run=_fake_upright_drawer(seen), aspect="9:16")
    assert faults == [], faults
    assert Image.open(path).size == (1080, 1920)
    assert seen[0][1]["size"] == (1080, 1920)
    for b in notes["heads"].values():
        assert 260 <= b[1] and b[3] <= 1660, b
    for k in ("clock", "note"):
        b = notes["boxes"][k]
        assert 260 <= b[1] and b[3] <= 1660, (k, b)


# ------------------------------------------------------------------ 3. failing upright cover is relayed out by code, never bought again
def test_failing_upright_cover_relayout_by_code_never_buys_again(tmp_path, monkeypatch):
    from whatifs import sellers as SL
    bought = []
    monkeypatch.setattr(SL, "buy", lambda *a, **kw: bought.append((a, kw)))
    seen = []
    bad_first = {"heads": {"hero": [60, 180, 460, 660], "other": [620, 520, 1020, 1000]}}
    path, notes, faults = CK.draw_cover(_order(words="TOO LATE"), "#2f8f9d", str(tmp_path), run=_fake_upright_drawer(seen, bad_first=bad_first), aspect="9:16")
    assert len(seen) >= 2, "must relayout after middle-band failure"
    assert faults == [], faults
    assert bought == [], "relayout must never buy a picture again"
    for b in notes["heads"].values():
        assert 260 <= b[1] and b[3] <= 1660, b


# ------------------------------------------------------------------ 4. specials._cover upright maker (short and long title)
@pytest.mark.parametrize("title", [SHORT_TITLE, LONG_TITLE])
def test_specials_upright_cover_short_and_long_title_in_middle_band(tmp_path, title):
    f = str(tmp_path / "f.png")
    out = str(tmp_path / "c.png")
    Image.new("RGB", (1080, 1920), BG).save(f)
    SP._cover(f, title, out, 1080, 1920)
    y0, y1 = _ink_rows(out)
    assert 260 <= y0 and y1 <= 1660, (title, y0, y1)
    assert CK.upright_faults((1080, 1920), [("the words", [0, y0, 1080, y1])]) == []


# ------------------------------------------------------------------ 5. shorts2.cover upright maker (short and long title)
@pytest.mark.parametrize("title", [SHORT_TITLE, LONG_TITLE])
def test_shorts2_upright_cover_short_and_long_title_in_middle_band(tmp_path, monkeypatch, title):
    monkeypatch.setattr(SP, "SMALL", False)
    f = str(tmp_path / "f.png")
    out = str(tmp_path / "c.jpg")
    Image.new("RGB", (1080, 1920), BG).save(f)
    checked = []
    orig = CK.upright_faults
    def spy(size, boxes):
        res = orig(size, boxes)
        checked.append((size, boxes, res))
        return res
    monkeypatch.setattr(CK, "upright_faults", spy)
    SH.cover(f, title, out)
    y0, y1 = _ink_rows(out)
    assert 260 <= y0 and y1 <= 1660, (title, y0, y1)
    assert checked and checked[-1][2] == [], checked


# ------------------------------------------------------------------ 6. scenecut.cover upright maker (short and long title)
@pytest.mark.parametrize("title", ["What If You Flew", LONG_TITLE, "What If You Dropped Jumping Puppies"])
def test_scenecut_upright_cover_short_and_long_title_in_middle_band(tmp_path, monkeypatch, title):
    f = str(tmp_path / "f.png")
    out = str(tmp_path / "c.jpg")
    Image.new("RGB", (1080, 1920), BG).save(f)
    checked = []
    orig = CK.upright_faults
    def spy(size, boxes):
        res = orig(size, boxes)
        checked.append((size, boxes, res))
        return res
    monkeypatch.setattr(CK, "upright_faults", spy)
    SC.cover(f, title, out)
    y0, y1 = _ink_rows(out)
    assert 260 <= y0 and y1 <= 1660, (title, y0, y1)
    assert checked and checked[-1][2] == [], checked


# ------------------------------------------------------------------ 7. storycover upright maker (short and long title + named thing)
@pytest.mark.parametrize("words", [SHORT_TITLE, "NEVER LOOK BACK"])
def test_storycover_upright_short_and_long_title_in_middle_band(tmp_path, monkeypatch, words):
    p = str(tmp_path / "c.jpg")
    Image.new("RGB", (1080, 1920), BG).save(p, quality=95)
    checked = []
    orig = CK.upright_faults
    def spy(size, boxes):
        res = orig(size, boxes)
        checked.append((size, boxes, res))
        return res
    monkeypatch.setattr(CK, "upright_faults", spy)
    assert COV.set_words(p, words) == []
    y0, y1 = _ink_rows(p)
    assert 260 <= y0 and y1 <= 1660, (words, y0, y1)
    assert checked and checked[-1][2] == [], checked
    # Named thing stays inside 260..1660 for edge boxes
    for box in ([0.2, 0.05, 0.6, 0.5], [0.5, 0.6, 0.9, 0.95]):
        l, t, w, h = COV.window((1080, 1920), {"box": box})
        assert t + (260 / 1920) * h <= box[1] * 1920 + 1 and box[3] * 1920 <= t + (1660 / 1920) * h + 1


# ------------------------------------------------------------------ 8. wide covers (16:9) do not change by one pixel
def test_wide_covers_are_byte_for_byte_identical(tmp_path):
    # clickrules wide auto_table + letter
    o = _order(words="ONE SECOND")
    t_default = CK.auto_table(o, "#2f8f9d")
    t_wide = CK.auto_table(o, "#2f8f9d", aspect="16:9")
    assert t_default == t_wide and t_default["canvas"] == [1280, 720]
    assert CK.upright_faults((1280, 720), [("the words", [0, 10, 1280, 710])]) == []

    # Wide specials._cover: must draw at the exact original y = int(720 * 0.70) byte-for-byte
    f = str(tmp_path / "fw.png")
    out_sp = str(tmp_path / "sp_w.png")
    out_ref = str(tmp_path / "sp_ref.png")
    Image.new("RGB", (1280, 720), BG).save(f)
    SP._cover(f, LONG_TITLE, out_sp, 1280, 720)
    # Reproduce exact pre-change wide specials._cover output
    from whatifs.media import font
    im = Image.open(f).convert("RGB")
    d = ImageDraw.Draw(im)
    fn = font(max(28, 1280 // 9))
    y = int(720 * 0.70)
    for line in SP._wrap(d, LONG_TITLE.upper(), fn, int(1280 * 0.9))[:3]:
        w = d.textlength(line, font=fn)
        d.text(((1280 - w) / 2 + 3, y + 3), line, font=fn, fill=(0, 0, 0))
        d.text(((1280 - w) / 2, y), line, font=fn, fill=(255, 214, 0))
        y += int(fn.size * 1.15)
    im.save(out_ref, "PNG")
    assert open(out_sp, "rb").read() == open(out_ref, "rb").read()

    # Wide storycover.set_words: keeps TOP=0.10 (above 260/1920)
    p_cov = str(tmp_path / "cov_w.jpg")
    Image.new("RGB", (1280, 720), BG).save(p_cov, quality=95)
    assert COV.set_words(p_cov, "NOBODY MOVES") == []
    y0, _ = _ink_rows(p_cov)
    assert y0 < 0.12 * 720
