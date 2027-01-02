"""THE GAPS OF THE 3D ROAD, second part (2 Jan 2027, the owner's 2033 and 2034). No key, no network, no browser; the story is invented."""
import copy, json, os
import pytest
from tests.test_kit3d_2jan import PAPER, V, _kitfilm, _mix, film, kit, world      # noqa: F401
from tests.test_kitgaps_2jan import drawn      # noqa: F401 (a film drawn, sounded and kept)
from tests.test_stagejob import NOW
from whatifs import comiccheck as CC, comicfilm as CF, eyemend as EYE, flowplan as FP, kit3d as KT, setfilm as SF, stagesound as SO

ROWS = [{"line": i, "word": 0, "kind": "scene", "place": "ice"} for i in range(6)]
def rec(**k): return {"rows": ROWS, "clock": V["clock"], "lines": [], "drawer": "kit3d", **k}


# ------------------------------------------------------------------ L2: a fault goes to the shot it was seen in
def test_l2_the_check_sends_the_second_and_the_words_beside_the_scene_the_count_reads():
    m = CC._mend(rec(), ROWS, 1, 12.0, "the picture is black"); assert m["second"] == 12.0 and m["why"] == "the picture is black" and "scene" in m and CF._named({"mend": [m]}) == [m]
    assert CC._mend(rec(drawer="painted"), ROWS, 1, 12.0, "x") == CC.mend_of_row(ROWS, 1) and CC._mend(rec(drawer="stage"), ROWS, 1, 12.0, "x") == dict(CC.mend_of_row(ROWS, 1), row=1), "every other film as before"
    got = CC.viewer_mend(rec(), {"viral": False, "thing": "nobody sees who runs", "thing_at": 23}); assert not got or got[0]["second"] == 23.0

def test_l2_the_shot_on_screen_is_mended_with_what_was_seen_and_no_other(drawn):
    CF.mend(drawn.p, _kitfilm(), {"mend": [dict(CC._mend(rec(), ROWS, 3, 25.0, "two heads"))]}, drawn.job); assert [x.split(":")[0] for x in drawn.asked[0]] == ["shot 5"] and "two heads" in drawn.asked[0][0], "until 2 Jan 2027: shot 4, the first of its line, and 'the viewer did not understand it'"

def test_l2_where_only_the_line_is_known_every_shot_of_it_is_named(drawn):
    CF.mend(drawn.p, _kitfilm(), {"mend": [{"row": 3, "scene": 3, "why": "dull"}]}, drawn.job); got = [x.split(":")[0] for x in drawn.asked[0]]; L, W = V["clock"]["lines"][3], V["clock"]["words"]; a, b = W[L["first"]]["t0"], W[L["last"]]["t1"]
    assert got == [f"shot {q['n'] + 1}" for q in KT.timed(PAPER, KT.words_of(V), V["seconds"])[0] if min(b, q["b"]) - max(a, q["a"]) > .25] and got


# ------------------------------------------------------------------ L5: a grave fault no mend took out
@pytest.mark.parametrize("n", range(7))
def test_l5_a_shot_taken_out_moves_nothing_else(n):
    words, end = KT.words_of(V), V["seconds"]; old = KT.timed(PAPER, words, end)[0]; tried = [x for back in (True, False) if (x := KT._without(PAPER, V, n, back))]; assert tried
    for new in tried:
        got, bad = KT.timed(new, words, end); assert not bad and len(got) == 6 and got[0]["a"] == 0 and got[-1]["b"] == end and all(a["b"] == b["a"] for a, b in zip(got, got[1:]))
        assert {q["a"] for q in got} < {q["a"] for q in old}, "every other shot begins where it began"
        things = lambda Q: [d[:4] for q in Q for d in q["do"] if d[1] == "bag"]; assert things(got) == things(old), "what a thing does happens all the same"
        last = {}; [last.setdefault(w, {}).update({a: b for a, b in (d or {}).items() if a != "do"}) for s in PAPER["shots"] for w, d in s.get("who", {}).items()]
        have = {}; [have.setdefault(w, {}).update({a: b for a, b in (d or {}).items() if a != "do"}) for s in new["shots"] for w, d in s.get("who", {}).items()]; assert all(have[w] == last[w] for w in have), "who is seen again looks as they would have"

def test_l5_the_film_goes_out_without_the_shot_and_only_its_piece_is_drawn(drawn, monkeypatch):
    monkeypatch.setattr(EYE, "_done", lambda *a: drawn.p.update(done=True)); private = []; monkeypatch.setattr(EYE, "_private", lambda p, why: private.append(why)); s = _kitfilm(); drawn.p["eye"] = {}; bad = [{"second": 36.0, "wrong": "two heads", "kind": "picture"}]
    with pytest.raises(SF.Waits): EYE._go_without(drawn.p, s, V, drawn.job, bad)
    kept = json.loads(drawn.kept["script"][0]["script.json"]); assert len(kept["kit3d"]["shots"]) == 6 and drawn.asked == [] and not private
    with pytest.raises(SF.Waits): EYE._go_without(drawn.p, kept, V, drawn.job, bad)      # a next job takes no second shot out
    assert len(kept["kit3d"]["shots"]) == 6; [KT.part("SC1", k, NOW) for k in range(KT.MACHINES)]; made = EYE._go_without(drawn.p, kept, V, drawn.job, bad); assert made and not private and drawn.p["done"] and len(drawn.sounded) == 1

def test_l5_private_only_where_no_such_paper_may_be_drawn_or_the_machines_failed(drawn, monkeypatch):
    monkeypatch.setattr(EYE, "_done", lambda *a: None); private = []; monkeypatch.setattr(EYE, "_private", lambda p, why: private.append(why)); bad = [{"second": 36.0, "wrong": "two heads", "kind": "picture"}]
    drawn.p["eye"] = {"dropped": "another paper"}; assert EYE._go_without(drawn.p, _kitfilm(), V, drawn.job, bad) is None and private == ["two heads"], "the old paper came back: the fault would be seen"
    drawn.p["eye"] = {}; monkeypatch.setattr(KT, "check", lambda *a: ["no"]); s = _kitfilm(); assert EYE._go_without(drawn.p, s, V, drawn.job, bad) is None and len(private) == 2 and s["kit3d"] == PAPER


# ------------------------------------------------------------------ 1428: silence before the great blow
def struck(at="+2.0", deed="fall_shot"):
    s = _kitfilm(); s["kit3d"]["shots"][4]["who"]["ann"] = {"do": [[deed, at]]}; return s

def test_1428_the_great_blows_are_told_by_what_the_deeds_sound_like():
    s = struck(); assert KT.strikes(s, V) == [26.5] and KT.hits(s, V) == [] and KT.strikes(_kitfilm(), V) == [], "a run is no blow"
    s["kit3d"]["shots"][5]["who"] = {"ann": {"do": [["fire", "+0.5"]]}}; assert len(KT.strikes(s, V)) == 1, "one a minute: where all is great nothing is"

def test_1428_one_blow_is_heard_once_and_all_is_quiet_before_it(tmp_path):
    import numpy as np, soundfile as sf
    s = dict(struck(), plan={}); clock = V["clock"]; rate = 8000
    laid = CF.bed(s, clock, 42.0, "SCBLOW", str(tmp_path / "bed.wav"), rate); before = dict(SO.LAST["quiet_before"]); assert 26.5 in before and before[26.5] >= .5
    assert not [b for b in SO.LAST["blows"] if abs(b["t"] - 26.5) < 2] and not [x for x in laid if abs(x[0] - 26.5) < 1], "the kit's own blow is laid by own_sounds: a recording beside it would be a second one"
    y, _r = sf.read(tmp_path / "bed.wav"); y = y if y.ndim == 1 else y.mean(1); level = lambda a, b: float(np.sqrt((y[int(a * rate):int(b * rate)] ** 2).mean()) + 1e-9); assert level(26.1, 26.45) < .35 * level(23.0, 25.0)

def test_1428_the_small_sounds_are_gone_before_it_too(tmp_path, monkeypatch):
    import numpy as np, soundfile as sf
    rate = 48000; path, voice, v, _w = _mix(tmp_path, rate); s = struck(); s["kit3d"]["shots"][4]["who"]["ben"] = {"do": [["run", "+0.1"]]}; was = sf.read(path)[0]
    def own(quiet): sf.write(path, was.astype("float32"), rate); SO.LAST["quiet_before"] = quiet; KT._MADE.clear(); assert KT.own_sounds(path, s, v, voice); return sf.read(path)[0] - was
    loud, soft = own([]), own([(26.5, .8)]); part = lambda y, a, b: float(np.abs(y[int(a * rate):int(b * rate)]).max()); SO.LAST["quiet_before"] = []
    assert part(loud, 25.8, 26.45) > 1e-4 and part(soft, 25.8, 26.45) < .1 * part(loud, 25.8, 26.45) and part(soft, 26.5, 26.9) > .8 * part(loud, 26.5, 26.9), "the blow itself is whole"


# ------------------------------------------------------------------ L8: the thing the viewers are asked to find
def hiding(): return dict(_kitfilm(), paper={"find": {"what": "a small bag", "where_line": 4, "first_comment": "Did you see the bag?"}})

def test_l8_the_writer_of_the_3d_paper_is_told_what_is_hidden_and_where():
    told = KT._told(hiding(), V); assert "HIDDEN HERE: a small bag" in told.splitlines()[4] and '"find"' in told and "HIDDEN" not in KT._told(_kitfilm(), V)
    words = KT.words_of(V); got = KT._found(dict(PAPER, find={"shot": 6, "thing": "bag"}), words, 42.0); assert got["find"] == {"at": 31.5, "thing": "bag"} and "find" not in KT._found(dict(PAPER, find={"shot": 6, "thing": "a lion"}), words, 42.0) and KT._found(got, words, 42.0) == got

def test_l8_it_is_looked_for_at_its_shot_and_never_asked_where_it_is_not(tmp_path, monkeypatch):
    import subprocess
    from whatifs import paintalive as PA
    f = str(tmp_path / "f.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=red:s=64x36:d=42:r=5", f], check=True); asked = []
    for n in ("_pays", "_keep"): monkeypatch.setattr(CF, n, lambda *a, **k: None)
    monkeypatch.setattr(CF, "_fits", lambda *a: True); monkeypatch.setattr(PA, "_ask_one", lambda sys_, q, pics, fid: asked.append(q) or {"there": True})
    s = hiding(); assert FP.find_seen({"id": "SC1"}, s, V, f) is False and not asked; s["kit3d"] = dict(PAPER, find={"at": 31.5, "thing": "bag"}); assert FP.find_seen({"id": "SC1"}, s, V, f) is True and "a small bag" in asked[0]
