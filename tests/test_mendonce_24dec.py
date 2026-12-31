"""24 Dec 2026, fewer lost days: a finished film that is refused for ONE thing (a clip, a picture, a line that is drowned, its end) is mended once from what is paid, for a third of a new film at most, and judged again before it is given up.
No keys, no network, no money."""
import copy, json, os
import numpy as np, soundfile as sf
import pytest
from whatifs import contract as CON, core, governor as G, models as M, publicdoor as DOOR, publish as PUB, release as REL, sellers as SL, shortab as AB, shorts2 as SH, storypics as SP, storyrun as RUN, storyshort as ST, storyview as VIEW
from tests import test_story_run as TR
from tests.test_sound_anew_24dec import ID, _made, _rec
from tests.test_steady_24dec import shop      # noqa: F401 - fixture
from tests.test_story_pics import eye, first      # noqa: F401 - fixture
from tests.test_story_run import quick, road, spoken      # noqa: F401 - fixture

DRAW = "Her left hand rests whole on the table."
def film(): st = first(); return st, RUN.plan(st, spoken(st))
def middle(pl, k): s = pl["shots"][k - 1]; return (s["start"] + s["end"]) / 2
def clip_of(st): return [k for k in ST.filmed(st) if k in ST.pictures(st) and k > 1][-1]

# ------------------------------------------------------------------ where it is wrong
def place(pl, k, at_once="no"): return {"second": middle(pl, k), "what": "a hand melts", "draw": DRAW, "at_once": at_once}

@pytest.fixture
def looked(monkeypatch):
    def go(st, pl, answer): monkeypatch.setattr(M, "ask_video", lambda s, *a, **k: (go.asked.append(s), answer)[1]); return VIEW.where(st, pl, "f.mp4", "the rows: look_ok is a no", "S", ".")
    go.asked = []; return go

def test_a_fault_that_comes_with_the_movement_is_the_clips_and_one_that_is_there_at_once_the_pictures(looked):
    st, pl = film(); k = clip_of(st)
    assert looked(st, pl, {"all_over": "no", "places": [place(pl, k)]}) == {("clip", k): {"draw": DRAW, "faults": []}} and "look_ok is a no" in looked.asked[0]
    assert looked(st, pl, {"all_over": "no", "places": [place(pl, k, "yes")]}) == {("picture", k): {"draw": DRAW, "faults": []}}
    for own in [i for i in range(2, len(pl["shots"]) + 1) if ST.owner(st, i) != i and pl["shots"][ST.owner(st, i) - 1]["type"] != "still"][:1]: assert set(looked(st, pl, {"all_over": "no", "places": [place(pl, own)]})) == {("clip", ST.owner(st, own))}      # it shows another shot's clip: that one is made anew

def test_what_is_in_the_whole_film_in_its_first_picture_or_nowhere_is_not_mended(looked):
    st, pl = film(); k = clip_of(st); p = place(pl, k)
    for a in ({"all_over": "yes", "places": [p]}, {"all_over": "no", "places": []}, {"all_over": "no", "places": [p] * 3}, {"all_over": "no", "places": [place(pl, 1, "yes")]}, {"all_over": "no", "places": [dict(p, second="x")]}, {"all_over": "no", "places": [dict(p, second=999)]}, None, {}):
        assert looked(st, pl, a) == {}, a

# ------------------------------------------------------------------ only that is made anew, and for a third at most
def said(monkeypatch):
    words, real = [], SL.buy; monkeypatch.setattr(SL, "buy", lambda kind, text, *a, **k: (words.append(text), real(kind, text, *a, **k))[1]); return words

def test_one_clip_is_bought_again_with_what_to_draw_instead_and_nothing_else(shop, tmp_path, monkeypatch):
    st = first(); secs = [2.0] * len(ST.shots(st)); wd = str(tmp_path / "d1"); shop(st); k = clip_of(st); words = said(monkeypatch); shop.pics.clear(); shop.clips.clear(); shop.asked.clear()
    assert SP.once_more(copy.deepcopy(st), secs, "SHD1", wd, {("clip", k): {"draw": DRAW, "faults": []}}) is True and len(shop.asked) == 1 and 0 < shop.asked[0] < SP.rest_inr(st, whole=True) / 3
    SP.make(st, secs, "SHD1", wd); assert [s for _m, s in shop.clips] == [k] and shop.pics == [] and len(words) == 1 and DRAW.rstrip(".") in words[0]

def test_a_picture_that_is_wrong_is_drawn_again_with_the_clip_that_stands_on_it(shop, tmp_path):
    st = first(); secs = [2.0] * len(ST.shots(st)); wd = str(tmp_path / "d1"); shop(st); k = clip_of(st); shop.pics.clear(); shop.clips.clear()
    assert SP.once_more(st, secs, "SHD1", wd, {("picture", k): {"draw": DRAW, "faults": []}}) is True; SP.make(st, secs, "SHD1", wd)
    assert str(k) in shop.pics and k in [s for _m, s in shop.clips] and all(ST.base(st, s) == k or ST.like(st, ST.base(st, s)) == k for _m, s in shop.clips)

def test_a_mend_that_costs_more_than_a_third_of_a_new_film_is_none(shop, tmp_path):
    st = first(); wd = str(tmp_path / "d1"); shop(st); shop.pics.clear(); shop.clips.clear(); shop.asked.clear()
    assert SP.once_more(st, [2.0] * len(ST.shots(st)), "SHD1", wd, {("picture", k): {"draw": DRAW, "faults": []} for k in ST.pictures(st) if k > 1}) is False and shop.asked == [] and not shop.pics + shop.clips

def test_what_lies_under_the_voices_goes_down_by_six(tmp_path):
    n = 6 * AB.SR if hasattr(AB, "SR") else 6 * 48000; r = n // 6; t = np.arange(n) / r; bed, voice = str(tmp_path / "b.wav"), str(tmp_path / "v.wav")
    sf.write(bed, np.stack([0.1 * np.sin(2 * np.pi * 220 * t)] * 2, 1), r); sf.write(voice, np.where((t > 1) & (t < 5), 0.3 * np.sin(2 * np.pi * 440 * t), 0.0), r)
    lev = lambda u: (AB.mix(bed, voice, str(tmp_path / f"m{u}.wav"), under_db=u), float(np.sqrt(np.mean(sf.read(AB.stem_paths(str(tmp_path / f"m{u}.wav"))["bed"])[0] ** 2))))[1]
    assert 20 * np.log10(lev(4.5) / lev(4.5 + RUN.DEEPER_DB)) == pytest.approx(6.0, abs=0.7)

# ------------------------------------------------------------------ in the job that made it
FADE, DROWNED, FACES = "it ends in a fade to dark, or its end could not be read", "3 of its 20 lines are drowned: 'It is over'", "2 scenes show a deformed face or hand or garbled text"
OK = {"ok": True, "failed": [], "rows": [{"feature": "story_film", "status": CON.PASS}], "lost": None, "eye": ""}
def no(*failed, eye=""): return {"ok": False, "failed": list(failed), "rows": [{"feature": f, "status": CON.FAIL, "evidence": e} for f, e in failed], "lost": None, "eye": eye}

@pytest.fixture
def job(quick, monkeypatch):
    """The road whose first film is held: go(first gate, second gate) -> (its row, what was made, what was asked anew, how deep the sound lay)."""
    def go(one, two=OK, money=True):
        monkeypatch.setattr(SH, "_STEPS_SEEN", {}); saw, wrong, under = [one, two], [], []; monkeypatch.setattr(RUN, "judged", lambda *a: (quick.append(("judged", "")), saw.pop(0))[1]); real = RUN.film
        monkeypatch.setattr(RUN, "film", lambda *a, under_=under, **k: (under_.append(k.get("under", 0.0)), real(*a))[1]); monkeypatch.setattr(SP, "once_more", lambda st, secs, ep, wd, w=None: (wrong.append(w), money)[1])
        monkeypatch.setattr(VIEW, "where", lambda st, pl, *a: {("clip", clip_of(st)): {"draw": DRAW, "faults": []}}); TR.go()
        return [x for x in core.store().rows("Specials") if x.get("kind") == "short"][-1], [d[0] for d in quick], wrong, under
    return go

@pytest.mark.parametrize("gate, what", [(no(("story_sound", DROWNED)), "sound"), (no(("story_sound", "a silence of the story is not silent (8 dB under the voices)")), "sound"), (no(("story_film", FADE)), "end"), (no(("short_stranger", "x"), eye=FACES), "clip")])
def test_one_thing_wrong_is_mended_and_the_film_goes_on(job, gate, what):
    row, did, wrong, under = job(gate); assert str(row["status"]).startswith("AWAITING") and did.count("film") == did.count("judged") == 2 and did.count("pictures") == (1 if what == "sound" else 2)
    assert under == ([0.0, RUN.DEEPER_DB] if what == "sound" else [0.0, 0.0]) and json.loads(row["steps"])["remake"]; st = json.loads(next(x["json"] for x in ST.rows() if x["short_id"] == row["id"])); n = len(ST.shots(st))
    if what == "end": x = list(wrong[0])[0]; assert x[1] in (ST.owner(st, ST.turned(st, n) or n), ST.base(st, n)) and "bright" in wrong[0][x]["draw"]
    if what == "clip": assert list(wrong[0]) == [("clip", clip_of(st))]

@pytest.mark.parametrize("gate", [no(("story_film", "it is 71 s long (30 to 60)")), no(("story_film", FADE + "; nothing moves in 70 per cent of it")), no(("story_film", FADE), ("story_sound", DROWNED)), no(("story_sound", DROWNED + "; it is -30.0 LUFS loud: hardly to be heard")),
                                  no(("short_stranger", "x"), eye=FACES + "; the voice is not clear"), no(("short_stranger", "x"), eye="it never understood what it is about"), no()])
def test_two_things_or_one_that_nothing_here_mends_hold_it_as_ever(job, gate): row, did, wrong, _u = job(gate); assert did.count("film") == 1 and wrong == [] and not str(row["status"]).startswith("AWAITING") and "remake" not in json.loads(row["steps"] or "{}")

def test_it_is_mended_once_and_never_without_the_money_or_with_the_switch_off(job, setting):
    row, did, _w, _u = job(no(("story_film", FADE)), no(("story_film", FADE))); assert did.count("film") == 2 and SH._kept(row)
def test_no_money_no_mend(job): row, did, wrong, _u = job(no(("story_film", FADE)), money=False); assert did.count("film") == 1 and len(wrong) == 1 and SH._kept(row)
def test_the_switch_ends_it(job, setting): setting("SHORT_REMAKE_ON", "FALSE"); _r, did, wrong, _u = job(no(("story_sound", DROWNED))); assert did.count("film") == 1 and wrong == []

# ------------------------------------------------------------------ after the film judge's no
class Cut(BaseException): pass
NO = "the rows: look_ok is a no"

@pytest.fixture
def judge(tmp_path, monkeypatch, setting):
    """A made story film that waits; judge(word, word ...) = what the film judge says, look by look. .made = the mends that were begun."""
    old = tmp_path / "old.mp4"; old.write_bytes(b"the first film"); fid = PUB.drive_upload(str(old), "old.mp4")[0]; setting("STORY_ON", "TRUE"); setting("PAUSED", "FALSE"); SH._STEPS_SEEN.clear()
    _made(tmp_path, status="AWAITING_APPROVAL", file="drive:" + fid, sha=REL.sha(str(old)), steps='{"file":"1"}')
    core.store().append("Owner_Actions", [{"id": "A1", "kind": "special_ready", "episode_id": ID, "status": "OPEN", "text": f"Watch: https://drive.google.com/file/d/{fid}/view"}])
    def go(*words): say = list(words); go.asked = []; monkeypatch.setattr(DOOR, "_judge", lambda: lambda f, kind, path: (go.asked.append(path), (say[0][0], {"why": say.pop(0)[1], "digest": f"d{len(say)}"}))[1]); return DOOR.sweep()
    go.made, go.money, go.gate, go.cut = [], True, OK, False; monkeypatch.setattr(DOOR, "judge_ready", lambda *a: (True, "")); monkeypatch.setattr(SP, "brought", lambda st, wd: True)
    monkeypatch.setattr(SP, "once_more", lambda st, secs, ep, wd, w=None: (go.made.append(w), go.money)[1]); monkeypatch.setattr(VIEW, "where", lambda st, pl, *a: {("clip", clip_of(st)): {"draw": DRAW, "faults": []}})
    def make(st, secs, ep, wd):
        if go.cut: raise Cut()
        return {"clips": [], "pictures": [], "by_code": []}
    def put(st, v, pl, got, ep, wd, **k): p = os.path.join(wd, ep + ".mp4"); assert open(p, "rb").read() == b"the first film"; open(p, "wb").write(b"the mended film"); return {"path": p, "cover": ""}
    monkeypatch.setattr(SP, "make", make); monkeypatch.setattr(RUN, "film", put); monkeypatch.setattr(RUN, "judged", lambda *a: go.gate); return go

def test_a_no_for_one_thing_is_mended_and_the_new_film_is_judged_and_goes_out(judge):
    was = _rec(); judge(("fail", NO), ("pass", "no fault found")); now = _rec(); assert DOOR.verdict(ID) == ("pass", "d0") and len(judge.asked) == 2 and judge.asked[0] is None and open(judge.asked[1], "rb").read() == b"the mended film"
    assert now["status"] == "AWAITING_APPROVAL" and now["file"] != was["file"] and now["sha"] == REL.sha(judge.asked[1]) and now["made"] == was["made"] and now["cover"] == was["cover"] and json.loads(now["steps"])["file"] == "1" and "look_ok" in json.loads(now["steps"])["remake"]
    card = core.store().rows("Owner_Actions")[0]["text"]; assert now["file"].replace("drive:", "") in card and "old.mp4" not in card; assert "film" not in G._TRIAL and list(judge.made[0]) == [("clip", clip_of(first()))]      # its own ceiling ends with it

def test_a_second_no_is_the_last(judge):
    judge(("fail", NO), ("fail", NO)); assert DOOR.verdict(ID)[0] == "fail" and _rec()["status"] == "FILE_HELD (film_verdict)" and len(judge.made) == 1; r = DOOR._rows(ID, DOOR.VERDICT); assert len(r) == 1 and NO in r[0]["evidence"]

@pytest.mark.parametrize("why", ["the rows: explaining is a no", "the rows: look_ok is a no, ends_clean is a no", "the rows: captions_ok is a no", "code gates: length_s", "the stills: the figure is not drawn the same (held for a remake)"])
def test_another_no_or_two_at_once_stand(judge, why): was = _rec(); judge(("fail", why)); assert _rec()["status"] == "FILE_HELD (film_verdict)" and judge.made == [] and _rec()["file"] == was["file"] and "remake" not in _rec()["steps"]

def test_no_money_or_a_film_that_is_not_whole_after_it_stays_refused(judge):
    judge.money = False; judge(("fail", NO)); r = _rec(); assert r["status"] == "FILE_HELD (film_verdict)" and "remake" not in r["steps"] and r["sha"] == REL.sha(os.path.join(PUB._fake_drive(), "old.mp4"))
def test_a_mended_film_that_is_not_whole_never_takes_its_place(judge): was = _rec(); judge.gate = no(("story_sound", DROWNED)); judge(("fail", NO)); assert _rec()["status"] == "FILE_HELD (film_verdict)" and _rec()["sha"] == was["sha"] and len(judge.asked) == 1

def test_a_job_that_is_cut_off_in_it_does_not_pay_for_it_twice(judge):
    judge.cut = True
    with pytest.raises(Cut): judge(("fail", NO))
    assert _rec()["status"] == "AWAITING_APPROVAL" and json.loads(_rec()["steps"])["remake"].startswith("begun"); SH._STEPS_SEEN.clear(); judge.cut = False; n = len(judge.made); judge(("fail", NO)); assert len(judge.made) == n and _rec()["status"] == "FILE_HELD (film_verdict)"

def test_a_short_of_the_older_road_is_refused_as_ever(judge): core.store().update("Specials", "id", ID, {"slate": ""}); judge(("fail", NO)); assert judge.made == [] and _rec()["status"] == "FILE_HELD (film_verdict)"
