"""THE REELS' CLOSING LINES (2 Jan 2027): one more piece of the film's own voice sitting, no part of the film; the Short cut from a planned reel ends on its line. Offline, made-up stories only."""
import json, os, subprocess

import numpy as np, pytest
from tests import test_comicfilm as T, test_filmteaser_1jan as F
from tests.test_comicfilm import NOW, bought_drawings, road      # noqa: F401  the offline road of a comic film
from tests.test_scenecut_26dec import road as short_road      # noqa: F401  the offline road of a scene Short
from whatifs import comicfilm as CF, reelclose as RC, scenecut as SC, setfilm as SF, storyvoice as SV

CLOSES = ["The kettle is cold, and nobody asks who drank the tea.", "He puts the lid back on and tips his hat to it."]
REELS = [{"first": "a", "last": "b", "story": "s", "close": c, "end_kind": "laugh"} for c in CLOSES]


def paper_with(monkeypatch, n=2):
    old = T.script
    monkeypatch.setattr(T, "script", lambda: dict(old(), paper={"want": "tea", "mix": {"feeling": "fear", "n": n}, "reels": REELS}))


def voices(road): return [c[1] for c in road.calls if c[0] == "voice"]
def files(fid):
    wd = os.path.join(CF.WORK, fid); read = lambda n: open(os.path.join(wd, n), "rb").read(); return wd, read("voice.wav"), json.loads(read("voice.json"))


@pytest.fixture
def mix(setting): setting("MIX_ON", "TRUE")


def test_one_more_piece_after_the_last_and_the_film_s_voice_clock_and_seconds_are_the_same(road, mix, monkeypatch):
    paper_with(monkeypatch, 3); a = CF.run(NOW); assert a["ok"] and len(voices(road)) == 4, a; _wd, wav, v = files(a["id"])      # the other half of our films: their Shorts are not cut from the reels
    assert "voice_reels" not in SF._rows({"id": a["id"]}); road.calls.clear(); paper_with(monkeypatch, 2); told = []; was = SV.speak
    monkeypatch.setattr(SV, "speak", lambda st, ep, wd: told.append((st, wd)) or was(st, ep, wd))
    b = CF.run(NOW + CF.dt.timedelta(days=9)); assert b["ok"] and voices(road)[4:] == [2], (b, road.calls); wd, wav2, v2 = files(b["id"])
    assert wav2 == wav and v2 == v and "voice_reels" in SF._rows({"id": b["id"]})
    st, folder = told[-1]; assert [x["lines"][0]["say"] for x in st["beats"]] == CLOSES and not st["figures"] and folder.endswith("voice_reels") and st["first"] is False
    got = json.load(open(os.path.join(wd, "voice_reels.json"))); assert [u["say"] for u in got["units"]] == CLOSES and all(u["words"] for u in got["units"]) and os.path.exists(os.path.join(wd, "voice_reels.wav"))


def test_a_piece_that_fails_stops_nothing_and_is_not_ordered_twice(road, mix, monkeypatch, capsys):
    paper_with(monkeypatch); was = SV.speak; asked = []
    def breaks(st, ep, wd):
        if wd.endswith("voice_reels"): asked.append(1); raise RuntimeError("the seller is away")
        return was(st, ep, wd)
    monkeypatch.setattr(SV, "speak", breaks); r = CF.run(NOW); assert r["ok"] and len(voices(road)) == 4 and asked == [1], r
    assert "its Shorts end as before" in capsys.readouterr().out


def test_a_job_killed_in_the_piece_goes_on_without_ordering_it_again(road, mix, monkeypatch):
    class Killed(BaseException): pass
    paper_with(monkeypatch); was = SV.speak; asked = []
    def dies(st, ep, wd):
        if wd.endswith("voice_reels"): asked.append(1); raise Killed()
        return was(st, ep, wd)
    monkeypatch.setattr(SV, "speak", dies)
    with pytest.raises(Killed): CF.run(NOW)
    r = CF.run(NOW + CF.dt.timedelta(days=1)); assert r["ok"] and asked == [1] and len(voices(road)) == 4, (r, asked)


def call(p, tmp_path, pays=lambda *a: None, say=None):
    said = []; RC.speak(p, {"mix": {"n": 2}, "reels": REELS}, [{"say": "x", "who": "", "tone": "calm"}], str(tmp_path), say or (lambda ls, to: said.append(ls) or 1 / 0), pays); return said


def test_a_film_voiced_before_this_was_live_and_a_film_without_room_buy_nothing(mix, tmp_path, monkeypatch):
    monkeypatch.setattr(CF, "_keep", lambda p, *a: None); monkeypatch.setattr(CF, "_fits", lambda p, n, after: after == "voice" and 0 < n < 20)
    assert call({"id": "E1"}, tmp_path) == []      # its first piece was there before: no mark
    p = {"id": "E2", "reels_due": 1}; (ls,) = call(p, tmp_path); assert [(l["say"], l["who"], l["tone"]) for l in ls] == [(c, "", "calm") for c in CLOSES] and p["reels_asked"] == 1 and call(p, tmp_path) == []
    def no(*a): raise CF.Waits("money: the month is full")
    assert call({"id": "E3", "reels_due": 1}, tmp_path, pays=no) == []
    monkeypatch.setattr(CF, "_fits", lambda *a: False); assert call({"id": "E4", "reels_due": 1}, tmp_path) == []


def test_its_price_stands_in_the_film_s_by_name(mix, setting):
    from whatifs import costguard as CG
    line = lambda: next((x for x in CG.paid_steps("long", most=True) if x["key"] == "voice_reels"), None); usual = next(x for x in CG.paid_steps("long") if x["key"] == "voice_reels")
    assert 0 < usual["inr"] == pytest.approx(CF.voice_inr(44 / 2.5), rel=.5) and usual["inr"] < line()["inr"] < 20
    setting("MIX_ON", "FALSE"); assert line() is None


# ------------------------------------------------------------------ the Short
def scene(tmp_path, close=CLOSES[0], keep=True, drawn=True):
    """A film's own files with its closing lines, and the Short's own sound and picture (drawn = really made)."""
    import soundfile as sf
    src, wd = str(tmp_path / "film"), str(tmp_path / "work"); os.makedirs(src); os.makedirs(wd); script, voice = F._moving_film(src, F.N * (F.LINE_S + F.GAP)) if drawn else F.film(); p = dict(F.short(), loops=2, mark={"by": "reel", "close": close})
    if keep:
        r = 24000; t = np.arange(int(3.5 * r)) / r; sf.write(os.path.join(src, "voice_reels.wav"), 0.02 * np.sin(2 * np.pi * 440 * t) * ((t > .5) & (t < 3.0)), r); w = CLOSES[0].split()
        with open(os.path.join(src, "voice_reels.json"), "w") as f: json.dump({"units": [{"say": CLOSES[0], "start": .5, "end": 3.0, "words": [{"w": x, "s": round(.5 + 2.5 * k / len(w), 3), "e": round(.5 + 2.5 * (k + 1) / len(w), 3)} for k, x in enumerate(w)]}]}, f)
    said, parts = SC.units(script, voice, p), SC.pieces(voice, p); total = sum(n for _a, _b, n in parts); silent = str(tmp_path / "silent.mp4"); drawn and F._story_picture(silent, total)
    return p, script, voice, wd, src, silent, said, parts, total


def test_a_short_ends_on_its_line_over_the_last_picture_with_its_words(tmp_path):
    import soundfile as sf
    a = scene(tmp_path); p, script, voice, wd, src, silent, said, parts, total = a; s2, said2, parts2, total2 = RC.lay(F.LID, *a)
    assert total2 == pytest.approx(total + .3 + 2.6 + .35, abs=.01) and sum(n for _a, _b, n in parts2) == pytest.approx(total2, abs=.01) and F._length(s2) == pytest.approx(total2, abs=.08) and p["close_s"] == pytest.approx(total2 - total, abs=.01) and not p["loops"]
    u = said2[-1]; assert said2[:-1] == said and u["text"] == CLOSES[0] and u["start"] == pytest.approx(total + .35, abs=.02) and u["end"] < total2 and " ".join(w["w"] for w in u["words"]) == CLOSES[0] and 0 <= u["line"] < len(script["lines"])
    voices = SC.cut_sound(os.path.join(src, "voice.wav"), parts2, os.path.join(wd, "voice.wav")); mix = SC.cut_sound(os.path.join(src, "film.mp4"), parts2, os.path.join(wd, "mix.wav"), loud=True)
    for path in (voices, mix):
        x, r = sf.read(path, always_2d=True); x = x.mean(1); rms = lambda s, e: float(np.sqrt(np.mean(x[int(s * r):int(e * r)] ** 2)) + 1e-9); assert len(x) / r == pytest.approx(total2, abs=.05)
        assert .5 < rms(u["start"] + .1, u["end"] - .1) / rms(said[-1]["start"], said[-1]["end"]) < 2 and rms(total + .05, total + .25) < .1 * rms(u["start"] + .1, u["end"] - .1)
    g = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{total2 - .2:.3f}", "-i", s2, "-frames:v", "1", "-vf", "scale=54:96,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout; assert len(g) == 54 * 96 and np.frombuffer(g, np.uint8).std() > 5


@pytest.mark.parametrize("how", ["no piece", "another line", "not a reel", "too long"])
def test_a_short_without_the_line_is_cut_as_before(tmp_path, monkeypatch, how):
    a = scene(tmp_path, close="A line that was never spoken." if how == "another line" else CLOSES[0], keep=how != "no piece", drawn=False); p, *_x = a; monkeypatch.setattr(SF, "_back", lambda *b: {})
    if how == "not a reel": p["mark"] = {"by": "writer"}
    if how == "too long": monkeypatch.setattr(SC, "PIECE_S", (25.0, a[-1] + 2.0))
    got = RC.lay(F.LID, *a); assert got == (a[5], a[6], a[7], a[8]) and p["loops"] == 2 and "close_s" not in p


def test_the_sound_the_teaser_and_the_mended_row_are_made_of_the_longer_short(tmp_path, monkeypatch):
    from whatifs import filmteaser as TEASE, scenemend as MEND
    class Seen(Exception): pass
    p, script, voice, wd, src, silent, said, parts, total = scene(tmp_path, drawn=False); line = {"line": 18, "who": "", "text": "L", "start": total + .3, "end": total + 2, "words": []}; cut = []
    monkeypatch.setattr(RC, "lay", lambda lid, p_, s, v, w, sr, sil, sa, pa, to: ("closed.mp4", [*sa, line], [*pa, (-1e6, -1e6, 3.0)], to + 3.0)); monkeypatch.setattr(SC, "cut_sound", lambda s, pa, out, **k: cut.append(sum(x[2] for x in pa)) or out); monkeypatch.setattr(SC, "hush", lambda path: "")
    def add(lid, st, p_, long_, sc, vo, w, sr, sil, mix, voices, sa, pa, to, **k): assert (sil, sa[-1], len(pa)) == ("closed.mp4", line, 2) and to == pytest.approx(total + 3) and cut == [pytest.approx(total + 3)] * 2; raise Seen
    monkeypatch.setattr(TEASE, "add", add)
    with pytest.raises(Seen): SC._finish(F.LID, {"made": []}, p, {"id": F.LID, "title": "T"}, script, voice, wd, src, silent, NOW, joined=True)
    assert 'float(q.get("close_s") or 0)' in open(MEND.__file__, encoding="utf-8").read()


def test_the_whole_way_of_a_scene_short_ends_its_story_on_the_line_and_then_shows_the_way_to_the_film(short_road, tmp_path, monkeypatch, setting):
    setting("SCENE_TEASER_ON", "TRUE"); setting("SCENE_TEASER_S", "4"); F._long(); _p, script, voice, _wd, src, *_x = scene(tmp_path)
    for name, val in (("script.json", script), ("voice.json", voice)):
        with open(os.path.join(src, name), "w", encoding="utf-8") as f: json.dump(val, f)
    q = {"id": F.LID}; SF._store(q, "script", src, ["script.json"]); SF._store(q, "voice", src, ["voice.wav", "voice.json"]); SF._store(q, "film", src, ["film.mp4"]); SF._store(q, "voice_reels", src, ["voice_reels.wav", "voice_reels.json"])
    was = SC._finish; monkeypatch.setattr(SC, "_finish", lambda lid, st, p, *a, **k: was(lid, st, dict(p, mark={"by": "reel", "close": CLOSES[0]}), *a, **k)); got = SC.run(F.LID, F.NOW); assert got["ok"], got
    row = next(r for r in F.core.store().rows("Specials") if r.get("id") == got["id"]); said = row["script"].split("\n"); assert CLOSES[0] in said[-2:] and float(row["sec"]) == pytest.approx(got["seconds"]) and got["seconds"] <= 58.0
    assert F._length(got["path"]) == pytest.approx(got["seconds"], abs=.15) and json.loads(row["line_map"])


def test_the_piece_outlives_the_film_s_publishing_and_goes_with_a_telling_that_is_thrown_away():
    assert not SF.THROWN.fullmatch("voice_reels")
    src = open(CF.__file__, encoding="utf-8").read(); assert src.count("|_reels)") == 4
