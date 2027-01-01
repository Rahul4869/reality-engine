"""1 Jan 2027, package 2: a Short is read with the sound off. Offline, made-up lines."""
import os, re, subprocess
import numpy as np, pytest
from PIL import Image
from whatifs import scenecut as SC, shortread as RD

LINES = [("", "The river stood up, and it was nine hundred feet of god."), ("river", "Kneel, little keeper."), ("hero", "No."), ("river", "Nine, and ten thousand gods have knelt."), ("girl", "Do not look at him!"),
         ("", "One hundred percent of the town was watching."), ("hero", "Then count again \u2014 I am still up."), ("river", "SIT."), ("girl", "Yes!"), ("", "And the river sat."), ("hero", "Good river."), ("fish", "Unbelievable."), ("", "Nobody spoke for an hour.")]


def _said(lines, step=.3, gap=.4):
    out, t = [], 0.0
    for i, (who, text) in enumerate(lines):
        ws = [{"w": w, "s": round(t + k * step, 3), "e": round(t + k * step + step - .02, 3)} for k, w in enumerate(text.split())]; out.append({"line": i, "who": who, "text": text, "start": ws[0]["s"], "end": ws[-1]["e"], "words": ws}); t = ws[-1]["e"] + gap
    return out


def _rows(path):
    """[(seconds from, to, size or None, colour or None, the words)]."""
    out = []
    for l in open(path, encoding="utf-8").read().splitlines():
        if not l.startswith("Dialogue: 1,"): continue
        q = l.split(",", 9); sec = lambda t: sum(float(x) * m for x, m in zip(t.split(":"), (3600, 60, 1))); size = re.search(r"\\fs(\d+)", q[9]); rgb = re.search(r"\\1c(&H\w+&)", q[9]); out.append((sec(q[1]), sec(q[2]), int(size[1]) if size else None, rgb[1] if rgb else None, re.sub(r"\{[^}]*\}", "", q[9])))
    return out


def test_golden_a_whole_short_read_with_the_sound_off(tmp_path):
    said = _said(LINES); before = repr(said); path = SC.captions(said, str(tmp_path / "a.ass"), hero=("hero", "mo")); R = _rows(path); text = [r[4] for r in R]
    assert all(f" {w} " in f" {' '.join(text)} " for w in ("900 FEET", "10,000 GODS", "100%", "NINE"))      # as one stream: how many words a group holds follows the font of the machine      # 1 Jan 2027: "nine" alone stood 0.3 s; no caption flashes by any more
    assert " / " not in open(path, encoding="utf-8").read() and all(len(t.split()) <= 5 for t in text)
    cap = int(re.search(r"Style: Cap,[^,]+,(\d+)", open(path, encoding="utf-8").read())[1]); big = {r[0]: r[2] and r[2] / cap == pytest.approx(160 / 88, abs=.02) for r in R}      # drawn, a caption's letters are 88 high and these 160
    of = lambda words: next(r for r in R if r[4].startswith(words)); assert all(big[of(w)[0]] for w in ("NO.", "SIT.", "YES!")) and not big[of("KNEEL")[0]]
    col = lambda i: {r[3] for r in R if said[i]["start"] - .01 <= r[0] <= said[i]["end"]}
    assert col(0) == col(5) == {None} and col(2) == col(6) == {RD.colour(RD.GOLD)} and col(1) == col(3) == col(7) == {RD.colour(RD.SKY)} and col(4) == col(8) == {RD.colour(RD.CORAL)} and col(11) == {RD.colour(RD.MINT)}      # the fish is not the girl: a colour each (1 Jan 2027). The same for each the whole Short through
    assert not any(re.search(r"[,;:\u2014-]$", t) for t in text) and all(b[0] >= a[1] - .011 for a, b in zip(R, R[1:])) and repr(said) == before      # the voice's words are never touched


def test_one_voice_alone_has_one_gold_word_a_group_and_never_a_small_one(tmp_path, setting):
    setting("SHORT_CAPTION_LIT_ON", "TRUE")
    path = SC.captions(_said([("", "The mountain opened and it was not for them."), ("", "NO.")]), str(tmp_path / "b.ass")); L = [l for l in open(path, encoding="utf-8").read().splitlines() if l.startswith("Dialogue: 1,")]
    gold = [re.findall(re.escape("{\\1c" + RD.colour(RD.GOLD) + "}") + r"([^{]+)", l) for l in L]; assert all(len(g) <= 1 for g in gold) and ["MOUNTAIN"] in gold and ["NO."] in gold and not {"THE", "AND", "IT", "WAS", "FOR", "THEM"} & {g[0] for g in gold if g}


def test_numbers_are_figures_only_from_ten_up_and_stay_whole():
    of = lambda t: [x["w"] for x in RD.shown([{"w": w, "s": k, "e": k + 1} for k, w in enumerate(t.split())])]
    assert of("two of them") == ["two", "of", "them"] and of("a hundred and one dogs") == ["101 dogs"] and of("ten, twenty, thirty") == ["10", "20", "30"] and of("twenty twenty-six begins") == ["2026 begins"]
    assert of("five thousand two hundred men") == ["5,200 men"] and of("three million years") == ["3 MILLION years"] and of("half a million") == ["half", "a", "million"] and of("one hundred and I ran") == ["100", "and", "I", "ran"] and of("900 feet") == ["900 feet"]
    w = RD.shown([{"w": "nine", "s": 1.0, "e": 1.3}, {"w": "hundred", "s": 1.3, "e": 1.7}, {"w": "feet", "s": 1.7, "e": 2.0}])[0]; assert (w["s"], w["e"]) == (1.0, 2.0)


def test_the_captions_are_silent_while_the_voice_says_the_hook(tmp_path):
    said = _said([("", "He told the sea no and the sea went quiet."), ("hero", "Told you.")]); R = _rows(SC.captions(said, str(tmp_path / "c.ass"), hero=("hero",), hook="HE TOLD THE SEA NO")); text = " ".join(r[4] for r in R)
    assert R[0][0] >= .8 and "HE TOLD" not in text and "WENT QUIET" in text and "TOLD YOU." in text      # after the hook the same words are written again


def test_the_heros_names():
    P = {"paper": {"people": [{"name": "Mo"}, {"name": "Ana"}]}}; assert SC.hero_names(dict(P, lines=[{"who": "hero"}])) == ("hero", "Mo") and SC.hero_names(dict(P, lines=[{"who": "hero"}, {"who": "Mo"}])) == ("hero",) and SC.hero_names({}) == ("hero", "")


# ------------------------------------------------------------------ the hook, the cover, the first moment
def test_the_hook_stands_high_white_with_one_gold_word_and_no_box(tmp_path):
    for text in ("HE TOLD THE SEA NO", "SIT", "EVERY BROKEN PROMISE FREEZES THE ROOM"):
        words, box = RD.hook(text, str(tmp_path / "h.png")); a = np.array(Image.open(tmp_path / "h.png")); assert words == text and abs(box[1] - 288) <= 2 and box[3] <= 480 and box[0] >= SC.EDGE and box[2] <= SC.SIZE[0] - SC.EDGE
        solid = a[a[..., 3] == 255]; assert (solid[:, :3] == (255, 210, 63)).all(1).sum() > 500 and not ((a[..., 3] > 100) & (a[..., 3] < 200)).mean() > .01
        assert text == "SIT" or (solid[:, :3] == 255).all(1).sum() > 500


def test_a_face_in_those_rows_sends_the_hook_to_its_old_place(tmp_path, monkeypatch):
    for face, top in ((True, 1020), (False, 286)): monkeypatch.setattr(RD, "face_up_there", lambda *a, f=face: f); assert SC.hook_on("HE TOLD THE SEA NO", "", str(tmp_path / "h.png"))[1][1] >= top and (face or SC.hook_on("HE TOLD THE SEA NO", "", str(tmp_path / "h.png"))[1][3] <= 480)


def test_a_painted_head_in_the_hooks_rows_is_seen(tmp_path):
    y, x = np.mgrid[0:320, 0:180]; night = np.full((320, 180, 3), (30, 40, 90)); head = night.copy(); head[(y - 75) ** 2 + (x - 90) ** 2 < 48 ** 2] = (250, 222, 180); far = night.copy(); far[(y - 200) ** 2 + (x - 90) ** 2 < 48 ** 2] = (250, 222, 180)
    assert RD.face_up_there(_film(tmp_path / "h.mp4", [(2, head)]), 2.5) and not RD.face_up_there(_film(tmp_path / "f.mp4", [(2, far)]), 2.5)


def _film(path, parts, rate=24):
    """parts = [(seconds, one 320x180 picture or a function of the second)]."""
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "180x320", "-r", str(rate), "-i", "-", "-pix_fmt", "yuv420p", "-crf", "8", str(path)], stdin=subprocess.PIPE)
    for secs, im in parts:
        for k in range(round(secs * rate)): p.stdin.write((im(k / rate) if callable(im) else im).astype(np.uint8).tobytes())
    p.stdin.close(); assert p.wait() == 0; return str(path)


def _pictures():
    y, x = np.mgrid[0:320, 0:180]; dull = np.full((320, 180, 3), 90); busy = np.random.default_rng(1).integers(0, 255, (320, 180, 3)); strong = np.zeros((320, 180, 3)); strong[(y - 160) ** 2 + (x - 90) ** 2 < 70 ** 2] = (255, 170, 20); strong[..., 2] = np.maximum(strong[..., 2], 60); return dull, busy, strong


def test_the_cover_is_the_clear_strong_picture_not_the_busiest_and_not_the_end(tmp_path):
    dull, busy, strong = _pictures(); f = _film(tmp_path / "v.mp4", [(2, dull), (2, busy), (2, strong), (4, dull), (4, strong)]); got = RD.cover_seconds(f, 14.0)
    assert 4.0 <= got[0] < 6.0 and all(t < .7 * 14 for t in got) and 1 <= len(got) <= 3 and all(abs(a - b) >= 2 for i, a in enumerate(got) for b in got[:i]) and SC.cover_second(f, 14.0) == got[0]


def test_a_first_moment_in_which_nothing_moves_is_moved_in_on_and_no_other(tmp_path, monkeypatch):
    from whatifs import shortab as AB
    monkeypatch.setattr(AB, "level", lambda *a, **k: None)
    _d, _b, strong = _pictures(); still = _film(tmp_path / "s.mp4", [(6, strong)]); moves = _film(tmp_path / "m.mp4", [(6, lambda t: np.roll(strong, int(t * 60), 1))]); assert RD.first_push(moves, 24) == "" and RD.first_push(still, 24)
    a = str(tmp_path / "a.wav"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=300:d=6", a], check=True)
    out = SC.join(still, a, SC.captions([], str(tmp_path / "c.ass")), str(tmp_path / "o.mp4"), 6.0); F = RD._frames(out, 180, 320, 0, 2.0); disc = lambda im: (im[..., 0] > 128).sum()
    assert np.mean([np.abs(p.astype(float) - q).mean() for p, q in zip(F, F[1:])]) >= .3
    G = RD._frames(out, 180, 320, 4, 6.0); area = [disc(g) for g in G]; assert area[2] / disc(F[0]) == pytest.approx(1.08 ** 2, rel=.04) and area[-1] == pytest.approx(disc(F[0]), rel=.02)


# ------------------------------------------------------------------ the end that comes round
def _end(tmp_path, tail, clock=None, rows=None):
    import soundfile as sf
    r = 48000; x = np.random.default_rng(2).standard_normal(6 * r) * .1; x[4 * r:] *= 10 ** ((tail + 20) / 20) if tail else 0.0; f = str(tmp_path / "m.wav"); sf.write(f, x, r)
    voice = {"clock": clock or {}, "units": [{"line": 0, "words": [{"w": "so", "s": 10.0, "e": 14.0}]}]}; p = {"i": 0, "j": 0, "s": 0, "t0": 10.0, "t1": 16.0}; said = [{"end": 4.0}]
    why = SC.end_bed(f, said, {"rows": rows or [{"kind": "scene", "place": "beach", "light": "day"}]}, voice, p); y = sf.read(f, always_2d=True)[0]; q = r // 4; return why, x, y[:, 0], [10 * np.log10(np.mean(y[i:i + q] ** 2) + 1e-12) for i in range(len(y) - 6 * q, len(y) - q + 1, q)]


def test_the_place_goes_on_under_the_end_of_a_short(tmp_path):
    why, x, y, db = _end(tmp_path, None); assert why == "" and min(db) >= -38 and max(db) < -27 and np.allclose(x[48000:3 * 48000], y[48000:3 * 48000], atol=1e-4)      # to the very last quarter; the words before it are untouched
    assert not np.allclose(x[:4800], y[:4800], atol=1e-3)      # the same recording goes on over the first moment of the next round
    assert np.sqrt(np.mean(y[-480:] ** 2)) > 10 ** (-40 / 20)      # no fade
    for places in ("a tower no recording knows", "the void"): assert min(_end(tmp_path, None, rows=[{"kind": "scene", "place": places, "light": "day"}])[3]) >= -38


def test_an_end_that_sounds_or_is_silent_by_the_storys_order_is_left_alone(tmp_path):
    _w, x, y, _db = _end(tmp_path, -34); assert np.allclose(x, y, atol=1e-4)
    _w, x, y, db = _end(tmp_path, None, clock={"alone": [[0, 14.9, 15.7]]}); assert np.allclose(x, y, atol=1e-4) and min(db) < -60


def test_two_speakers_in_a_row_never_have_the_same_colour():
    said = [{"who": w} for w in ("NARRATOR", "GUARD", "KING", "QUEEN", "KING", "COOK", "QUEEN", "HERO", "NARRATOR", "COOK", "GUARD")]; c = RD.voices(said, ())
    assert all(c[a["who"].lower()] != c[b["who"].lower()] for a, b in zip(said, said[1:])) and c["narrator"] == RD.WHITE and c["hero"] == RD.GOLD and c["guard"] == RD.SKY
    assert len({c[w] for w in ("guard", "king", "queen", "cook")}) == 4      # and each has one of their own for the whole Short, as long as there are colours


def test_no_caption_flashes_by():
    def unit(who, t, text, per): ws = text.split(); return {"who": who, "words": [{"w": w, "s": t + i * per, "e": t + (i + 1) * per - .01} for i, w in enumerate(ws)]}
    said = [unit("NARRATOR", 0.0, "The whole wall came down on him at last.", .2), unit("GUARD", 1.82, "Run!", .3), unit("NARRATOR", 2.14, "He ran out into the cold rain.", .22), unit("GUARD", 5.0, "Now.", .2)]; gs = RD.groups(said, None, ())
    assert min(g["e"] - g["a"] for g in gs) >= .55 and all(a["e"] <= b["a"] + 1e-6 for a, b in zip(gs, gs[1:])) and " ".join(t["w"] for g in gs for t in g["tokens"]).split()[:4] == ["The", "whole", "wall", "came"]
    assert sum(len(g["tokens"]) for g in gs) == 9 + 1 + 7 + 1      # no word is lost
