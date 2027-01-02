"""Job 117: eight lessons of a hand-made film, each with a test that is red without it. Offline; every word, name and number here is made up."""
import hashlib
import os

import pytest

from whatifs import shortab as AB


# ------------------------------------------------------------------ lesson 4: the finished sound gets up to seven tries, and the best stays
def test_level_tries_up_to_seven_times_and_keeps_the_best(tmp_path, setting, monkeypatch):
    for k, v in (("SHORT_LUFS", "-14"), ("SHORT_TRUE_PEAK_DB", "-1")): setting(k, v)
    f = tmp_path / "film.mp4"; f.write_bytes(b"first")
    runs = []
    def fake_run(cmd, **kw):
        out = cmd[-1]; runs.append(out); open(out, "wb").write(f"try{len(runs)}".encode())
    reads = iter([(-20.0, -3.0)] + [(-17.0, -3.0)] * 5 + [(-14.2, -1.5)])      # the file, then five tries too quiet, the sixth right
    monkeypatch.setattr(AB.subprocess, "run", fake_run); monkeypatch.setattr(AB, "loudness", lambda p: next(reads))
    assert AB.level(str(f)) == -14.2
    assert len(runs) == 6 and f.read_bytes() == b"try6"
    assert not [p for p in os.listdir(tmp_path) if "_level" in p]


# ------------------------------------------------------------------ lesson 5: a caption group never ends on a small word when a better break lies one word away
def _words(text): return [{"w": w, "s": i * 0.3, "e": i * 0.3 + 0.25} for i, w in enumerate(text.split())]


def test_a_short_caption_group_never_ends_on_a_small_word():
    gs = AB._sentence_groups(_words("he ran to the old mill."), 2)
    assert not [g for g in gs[:-1] if AB._small_end(g)], [[x["w"] for x in g] for g in gs]
    assert [" ".join(x["w"] for x in g) for g in AB._sentence_groups(_words("big dogs bark loud."), 2)] == ["big dogs", "bark loud."]      # nothing small: as before


def test_the_long_films_captions_never_end_on_a_small_word():
    from whatifs import render as RN
    ws = _words("the cook dropped her pot into cold soup on a wet stone floor of the old mill and then she laughed at the big dogs until everybody in town heard")
    got = [" ".join(t.split()).split() for _a, _b, t in RN.captions({"units": [{"start": 0.0, "end": ws[-1]["e"], "text": "", "words": ws}]})]
    assert sum(got, []) == [w["w"] for w in ws] and len(got) > 1 and not [c for c in got[:-1] if AB._small_end(c)], got
    assert RN._turns("cut of the old mill".split(), 3) > RN._turns("cut of the old mill".split(), 4)      # behind "the" it costs more than behind "old"


# ------------------------------------------------------------------ lessons 1 and 2: a dull blow never lies on a word's beginning; before a great blow everything else is quiet
import numpy as np      # noqa: E402

from whatifs import stagesound as SO      # noqa: E402


def test_a_dull_blow_moves_off_the_beginning_of_a_word_and_a_bright_click_stays():
    starts = [1.0, 1.5]
    assert SO.off_word(1.05, "thud", starts) == pytest.approx(1.12)      # inside the word's first 0.12 s: to the first free place
    assert SO.off_word(1.05, "finger_snap", starts) == 1.05      # a bright click stays
    assert SO.off_word(1.3, "thud", starts) == 1.3      # not on a word's beginning
    assert SO.off_word(1.45, "boom", [1.44, 1.56, 1.68]) == 1.45      # no free place within 0.2 s: it stays


def _files(tmp_path, r=48000, secs=3.0, word_at=1.0):
    import soundfile as sf
    n = int(secs * r); t = np.arange(n) / r
    voice = np.where((t >= word_at) & (t < word_at + 0.4), 0.3 * np.sin(2 * np.pi * 220 * t), 0.0)
    mix = tmp_path / "mix.wav"; sf.write(str(mix), np.stack([voice, voice], 1).astype(np.float32), r); sf.write(str(tmp_path / "mix_voice.wav"), voice.astype(np.float32), r)
    return str(mix)


def test_the_lifted_mix_lays_a_dull_blow_after_the_words_beginning(tmp_path, monkeypatch):
    from whatifs import storysound as SS
    monkeypatch.setattr(SS, "stroke", lambda name, x, pitch=0: 0.0)
    mix = _files(tmp_path); x = np.zeros(int(0.2 * SS._SR)); x[0] = 1.0
    SO.LAST.update(blows=[{"t": 1.0, "name": "thud", "deep": False, "pitch": 0, "under": SO.LIFT_ROW_DB, "gain": 1.0, "x": x, "build": False}], hush=None, quiet_before=[])
    out = SO.lift(mix)
    assert out and out[0][0] >= 1.0 + SO.DULL_ON_WORD_S - 0.03, out


def test_a_blow_is_moved_by_its_stroke_not_by_the_beginning_of_its_file(tmp_path, monkeypatch):
    from whatifs import storysound as SS
    monkeypatch.setattr(SO, "from_stroke", lambda x, name, pitch=0: (x, 0.1))      # the stroke lies 0.1 s inside the recording
    mix = _files(tmp_path); x = np.zeros(int(0.3 * SS._SR)); x[int(0.1 * SS._SR)] = 1.0
    SO.LAST.update(blows=[{"t": 1.0, "name": "thud", "deep": False, "pitch": 0, "under": SO.LIFT_ROW_DB, "gain": 1.0, "x": x, "build": False}], hush=None, quiet_before=[])
    out = SO.lift(mix)
    assert out and out[0][0] + 0.1 >= 1.0 + SO.DULL_ON_WORD_S - 0.03, out


def test_the_quiet_before_a_great_blow_lasts_as_long_as_nobody_speaks():
    assert SO.quiet_before(5.0, [(3.0, 6.0)]) == 1.0      # a long silence: a whole second
    assert SO.quiet_before(5.0, [(4.3, 6.0)]) == pytest.approx(0.7)
    assert SO.quiet_before(5.0, [(4.9, 6.0)]) == SO.QUIET_LEAST_S      # words up to just before: at least a quarter of a second
    g = SO.before([2.0], 48000 * 3, 48000, [0.8])
    assert g[int(1.3 * 48000)] < 0.25 and g[int(1.1 * 48000)] > 0.9      # quiet from 1.2 s, not only from 1.75 s


def test_nothing_else_sounds_in_the_quiet_before_a_great_blow(tmp_path, monkeypatch):
    from whatifs import storysound as SS
    monkeypatch.setattr(SS, "stroke", lambda name, x, pitch=0: 0.0)
    mix = _files(tmp_path, word_at=0.1); x = np.zeros(int(0.2 * SS._SR)); x[0] = 1.0
    other = {"t": 1.6, "name": "cup_down", "deep": False, "pitch": 0, "under": SO.LIFT_ROW_DB, "gain": 1.0, "x": x, "build": False}
    great = {"t": 2.0, "name": "crash", "deep": False, "great": True, "pitch": 0, "under": 4.0, "gain": 1.0, "x": x.copy(), "build": False}
    SO.LAST.update(blows=[other, great], hush=None, quiet_before=[(2.0, SO.quiet_before(2.0, [(0.5, 3.0)]))])
    out = SO.lift(mix)
    assert [o[1] for o in out] == ["crash"], out


def test_the_comic_film_keeps_its_music_and_air_quiet_before_a_great_blow():
    import inspect
    from whatifs import comicfilm as CF
    src = inspect.getsource(CF.bed)
    assert "SO.quiet_before(" in src and "room_wave = room_wave * quiet" in src and 'SO.LAST["quiet_before"]' in src


# ------------------------------------------------------------------ lesson 8: a food stain is ordered small and orange-brown, never red
def test_a_food_stain_is_ordered_small_and_orange_brown_never_red():
    from whatifs import paintplan as PP
    t = PP.stain_rule("field 1: the cook drops the pot and red sauce splashes over her apron.")
    assert "red sauce" not in t and "orange-brown sauce" in t and PP.STAIN_RULE in t
    assert PP.stain_rule("field 1: a red kite over the hill.") == "field 1: a red kite over the hill."      # no stain: nothing added
    assert PP.stain_rule(PP.stain_rule("a jam stain")).count(PP.STAIN_RULE) == 1
    for t in ("red cars jam the road", "a wave splashes over the boat", "a window of stained glass"): assert PP.stain_rule(t) == t      # no food, no stain


@pytest.fixture
def kitchen(monkeypatch, tmp_path, setting):
    """A sheet of an older program whose order names a stain, its store and its painter stood in."""
    from PIL import Image
    from whatifs import paintbuy as PB, sellers as SL, skins as SKN
    setting("PAINT_FINE_ON", "FALSE"); sent, store = [], {}
    def paint(kind, text, ep, path, refs=(), **k): sent.append(text); Image.new("RGB", (64, 64)).save(path); return path
    def fetch(name, path):
        if name not in store: return False
        with open(path, "wb") as f: f.write(store[name])
        return True
    monkeypatch.setattr(SL, "buy", paint); monkeypatch.setattr(SKN, "_fetch", fetch); monkeypatch.setattr(SKN, "_keep", lambda *a: None)
    monkeypatch.setattr(PB, "_old_paid", lambda *a: False); monkeypatch.setattr(PB, "_unfit", lambda *a: "")
    p = {"id": "SCSTAIN", "title": "t"}; sheet = {"id": "cook", "kind": "things", "of": "a kitchen", "text": "field 1: red sauce splashes over her apron"}
    go = lambda: PB.buy_sheet(p, sheet, wd=str(tmp_path), skip_pays=True, paper=p)
    return type("K", (), dict(go=staticmethod(go), sent=sent, store=store, sheet=sheet, old=PB.kept_name("SCSTAIN", "cook", hashlib.md5(sheet["text"].encode()).hexdigest()[:8]), setting=staticmethod(setting), mp=monkeypatch))


def test_an_order_says_the_stain_rule_as_it_leaves(kitchen):
    from whatifs import paintplan as PP
    assert kitchen.go() and len(kitchen.sent) == 1 and PP.STAIN_RULE in kitchen.sent[0] and "orange-brown sauce" in kitchen.sent[0]


def test_a_sheet_painted_before_the_rule_is_fetched_and_never_bought_again(kitchen):
    kitchen.store[kitchen.old] = b"the painting the older program paid for"      # kept under the key of the words as the older program hashed them
    with open(kitchen.go(), "rb") as f: assert f.read() == kitchen.store[kitchen.old]
    assert kitchen.sent == []


def test_an_order_out_since_before_the_rule_is_read_under_its_own_name(kitchen):
    from whatifs import sellers as SL
    read = []; kitchen.setting("PICTURE_HALF_PRICE_ON", "TRUE")
    kitchen.mp.setattr(SL, "pic_later_active", lambda *a, **k: True); kitchen.mp.setattr(SL, "pic_known", lambda slot: slot == "SCSTAIN|sheet|cook|0")
    def later(kind, text, ep, path, name="", slot="", **k):
        read.append((name, slot))
        with open(path, "wb") as f: f.write(b"x")
        return path
    kitchen.mp.setattr(SL, "picture_later", later)
    assert kitchen.go() and read == [(kitchen.old, "SCSTAIN|sheet|cook|0")] and kitchen.sent == []


import subprocess      # noqa: E402


# ------------------------------------------------------------------ lesson 3: one speaker sounds like one person through the whole film
R3 = 24000


def _voice(f0, tilt, secs=1.2, seed=0):
    rng = np.random.default_rng(seed); t = np.arange(int(secs * R3)) / R3
    ph = 2 * np.pi * np.cumsum(f0 * (1 + 0.03 * np.sin(2 * np.pi * 5 * t) + 0.02 * rng.standard_normal())) / R3; x = sum((k ** -tilt) * np.sin(k * ph) for k in range(1, 25))
    return (0.3 * x * np.clip(np.sin(np.pi * t / secs) * 3, 0, 1) / np.max(np.abs(x))).astype(np.float32)


def _film(odd_line=3, f0s=None):
    """Six lines of one speaker, the odd one spoken by another voice; (voice.json, its sound)."""
    f0s = f0s or [118, 122, 120, 175, 119, 121]; parts, units, at = [], [], 0.0
    for i, f in enumerate(f0s):
        y = _voice(f, 0.9 if i == odd_line else 1.2, seed=i); parts += [y, np.zeros(int(0.3 * R3), np.float32)]
        units.append({"line": i, "start": at, "end": at + len(y) / R3, "words": [{"w": "word", "s": at, "e": at + len(y) / R3}]}); at += len(y) / R3 + 0.3
    return {"units": units, "seconds": at}, np.concatenate(parts)


def test_a_line_far_off_its_speaker_is_found_and_the_others_are_not():
    from whatifs import comicfilm as CF
    v, x = _film(); feats = {u["line"]: ("hero", CF.voice_of(x[int(u["start"] * R3):int(u["end"] * R3)], R3)) for u in v["units"]}
    assert set(CF.far_off(feats)) == {3}
    v, x = _film(odd_line=-1, f0s=[118, 122, 120, 121, 119, 121]); feats = {u["line"]: ("hero", CF.voice_of(x[int(u["start"] * R3):int(u["end"] * R3)], R3)) for u in v["units"]}
    assert CF.far_off(feats) == {}


def test_the_far_line_is_told_in_its_paid_second_take_when_that_one_is_nearer():
    from whatifs import comicfilm as CF
    v, x = _film(); lines = [{"who": "hero", "say": "word"} for _ in range(6)]
    good = _voice(120, 1.2, seed=7); t = {"lines": [3], "units": [{"line": 3, "start": 0.0, "end": len(good) / R3, "words": []}]}
    assert CF.one_voice(v, x, R3, t, good, R3, lines, {}) == {3: 2}
    bad = _voice(178, 0.9, seed=8)      # its second take is as far off: the line stays, and the log names it
    assert CF.one_voice(v, x, R3, dict(t, units=[dict(t["units"][0], end=len(bad) / R3)]), bad, R3, lines, {}) == {}
    assert CF.one_voice(v, x, R3, t, good, R3, lines, {3: 1}) == {3: 1}      # the desk's own choice stands
    assert CF.one_voice(v, x, R3, {}, None, R3, lines, {}) == {}      # no second take: nothing is bought


def test_the_own_films_voice_is_measured_before_its_takes_are_chosen():
    import inspect
    from whatifs import comicfilm as CF, core
    src = inspect.getsource(CF._used)
    assert src.index("one_voice(") < src.index("take_in(") and core.DEFAULTS["ONE_VOICE_ON"][0] == "TRUE"


# ------------------------------------------------------------------ lesson 7: every encoder says BT.709
def _code_files():
    import glob
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return sorted(glob.glob(os.path.join(root, "whatifs", "**", "*.py"), recursive=True) + glob.glob(os.path.join(root, "tools", "*.py")))


ENCODERS = ("libx264", "libx265", "libvpx", "libvpx-vp9", "libaom-av1", "libsvtav1", "mpeg4", "h264_nvenc")


def encoder_calls(paths):
    """Job 117 lesson 7: THE ONE LIST of the ffmpeg calls that encode, read from the code itself: [(file, line, says BT.709)]. An encoder's words count from the list that names the encoder up to the call
    that holds it; they say BT.709 when TAGS (or the words bt709) stand in them, and WAS says that a piece on its way still carries the old numbers."""
    import ast
    out = []
    for p in paths:
        src = open(p, encoding="utf-8").read()
        if not any(f'"{e}"' in src for e in ENCODERS): continue
        tree, lines = ast.parse(src), src.split("\n"); spans = [(n.lineno, n.end_lineno) for n in ast.walk(tree) if isinstance(n, ast.Call)]
        for n in ast.walk(tree):
            if isinstance(n, (ast.List, ast.Tuple)) and any(isinstance(e, ast.Constant) and e.value in ENCODERS for e in n.elts) and any(isinstance(e, ast.Constant) and e.value in ("-c:v", "-vcodec", "-codec:v") for e in n.elts):
                a, b = min(((x, y) for x, y in spans if x <= n.lineno and y >= n.end_lineno), key=lambda s: s[1] - s[0], default=(n.lineno, n.end_lineno))
                text = "\n".join(lines[min(a, n.lineno) - 1:max(b, n.end_lineno)])
                out.append((str(p), n.lineno, any(w in text for w in ("TAGS", "bt709", "TC.WAS"))))
    return sorted(set(out))


def test_every_ffmpeg_call_that_encodes_says_its_colours_are_bt709():
    calls = encoder_calls(_code_files())
    assert len(calls) >= 50      # the one list: every call the code holds today
    assert not [f"{os.path.relpath(f)}:{n}" for f, n, ok in calls if not ok]


def test_the_list_finds_a_call_that_does_not_say_it(tmp_path):
    bad = tmp_path / "bad.py"; bad.write_text('import subprocess\nsubprocess.run(["ffmpeg", "-i", "a.mp4", "-c:v", "libx264", "b.mp4"])\n')
    good = tmp_path / "good.py"; good.write_text('import subprocess\nfrom whatifs import truecolour as TC\nsubprocess.run(["ffmpeg", "-i", "a.mp4", "-c:v", "libx264", *TC.TAGS, "b.mp4"])\n')
    assert encoder_calls([str(bad), str(good)]) == [(str(bad), 2, False), (str(good), 3, True)]


def test_a_raw_picture_is_coded_by_bt709_not_only_said_so(tmp_path):
    import cv2
    from whatifs import render as RN, truecolour as TC
    assert RN._enc_args(64, 36)[1].endswith(TC.SAYS) and "out_color_matrix=bt709:out_range=tv,format=yuv420p,eq=" in RN._enc_args(64, 36)[1]      # turned once, before the grade
    red = np.zeros((36, 64, 3), np.uint8); red[:] = (30, 40, 200)
    def off(vf):
        out = str(tmp_path / "r.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "64x36", "-r", "10", "-i", "-", "-vf", vf, "-c:v", "libx264", "-crf", "4", *TC.TAGS, "-pix_fmt", "yuv420p", out], input=red.tobytes() * 5, check=True)
        cap = cv2.VideoCapture(out); ok, f = cap.read(); cap.release(); f = TC.seen(f) if TC.shifted(out) else f
        return float(np.abs(f[18, 32].astype(float) - red[0, 0]).max())
    assert off(TC.CODED) < 8 and off(TC.CODED) <= off("format=yuv420p")      # said BT.709 and coded by it: the painted colour (a new ffmpeg codes by the words alone, an old one does not)


@pytest.mark.parametrize("name, rgb", [("red", (200, 40, 30)), ("blue", (30, 50, 200)), ("skin", (224, 172, 140))])
def test_a_colour_comes_whole_through_grade_grain_and_coding(tmp_path, monkeypatch, setting, name, rgb):
    """The whole chain of a segment with its real filters and a grade that changes nothing: read back as BT.709, as every player reads it, a patch is what was painted (the middle of the picture: the vignette darkens the rim)."""
    from whatifs import render as RN
    setting("GRAIN_LEVEL", "0"); setting("VIDEO_CRF", "16"); real = RN.GRADE; neutral = "eq=contrast=1.0:saturation=1.0:gamma=1.0,vignette=PI/5"; monkeypatch.setattr(RN, "GRADE", neutral)
    assert [x.split("=")[0] for x in real.split(",")] == [x.split("=")[0] for x in neutral.split(",")]      # a new filter in the grade comes into this test too
    out = str(tmp_path / f"{name}.mp4"); pic = np.zeros((360, 640, 3), np.uint8); pic[:] = rgb[::-1]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "640x360", "-r", "10", "-i", "-", *RN._enc_args(640, 360), out], input=pic.tobytes() * 5, check=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", out, "-frames:v", "1", "-vf", "scale=in_color_matrix=bt709:in_range=tv:flags=bicubic+accurate_rnd+full_chroma_int,format=rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    got = np.frombuffer(raw, np.uint8).reshape(360, 640, 3)[176:184, 316:324].reshape(-1, 3).mean(0); print(f"PATCH {name} in {rgb} out {got.round(1).tolist()}")
    assert np.abs(got - np.array(rgb)).max() <= 3, (name, rgb, got.round(1).tolist())
