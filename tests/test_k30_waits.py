"""JOB K30, waiting and money and voice: a paid film that waits, gives way, runs long or meets a fault of ours. Offline, made-up stories only. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json, os

import pytest
from tests.test_comicfilm import NOW, bought_drawings, paper, road      # noqa: F401  the offline road of a comic film
from whatifs import comicfilm as CF, comicshots as CS, core, setfilm as SF, setplan as SPL, storyshort as ST

D = dt.timedelta(days=1)


def idea(i): return json.loads(next(r for r in ST.rows("comicidea") if r["id"] == i)["json"])
def set_idea(i, **kw): SPL._row("comicidea", i, NOW, json=SPL._js(dict(idea(i), **kw)))
def calls(road, what): return sum(c[0] == what for c in road.calls)
def the_paper(fid): return next(d for r, d in paper() if r["id"] == fid)


# ------------------------------------------------------------------ 4a: paid and waiting for money: it goes first, no new idea is bought
@pytest.mark.parametrize("stop", [CF.Waits("money: this month's money is spent"), CF.Held("money: Rs 400 are spent or out, a picture costs Rs 20 at most; short by Rs 10")], ids=["month", "film"])
def test_a_paid_film_that_waited_for_money_is_finished_first_and_no_new_idea_is_bought(road, monkeypatch, setting, stop):
    pays = CF._pays
    def no_money(p, what, need, after):
        if after == "pictures": raise stop
        return pays(p, what, need, after)
    monkeypatch.setattr(CF, "_pays", no_money)
    r = CF.run(NOW); fid = r["id"]; assert r["waits"] and calls(road, "voice") == 4, r
    r = CF.run(NOW + (CF.WAIT_D + 1) * D); assert not r["ok"] and "no new idea" in r["why"], r
    CF._keep({"id": "SCREADY", "idea": "idea-spoon", "title": "The Spoon", "step": "ready", "plan": {}}, NOW)      # a paper written ahead waits too
    setting("COMIC_PAPERS_ON", "TRUE"); assert "money" in CF._no_paper(NOW + 5 * D)
    r = CF.run(NOW + 5 * D); assert r.get("id") == fid and r.get("waits"), r
    assert calls(road, "script") == 1 and calls(road, "voice") == 4 and idea("idea-spoon")["state"] == "waiting", road.calls
    monkeypatch.setattr(CF, "_pays", pays)
    r = CF.run(NOW + 7 * D); assert r["ok"] and r["id"] == fid and calls(road, "script") == 1 and calls(road, "voice") == 4, r
    assert not the_paper(fid).get("owed")


# ------------------------------------------------------------------ 4b: replaced for its pictures, what is paid stays for its next try
def test_a_film_that_gave_way_keeps_its_story_voice_and_paintings(road, monkeypatch):
    set_idea("idea-spoon", state="later"); scenes = CF.scenes
    def unfinished(p, *a, **k):
        p.update(safe_wait={"since": core.iso(NOW), "asked": True}, safe_draws=2); raise CF.GiveWay("its pictures are not finished")
    monkeypatch.setattr(CF, "scenes", unfinished)
    r = CF.run(NOW); fid = r["id"]; assert r["gave_way"] and idea("idea-kettle")["kept"] == fid, r
    did = (calls(road, "script"), calls(road, "voice")); pictures = list(road.bought)
    monkeypatch.setattr(CF, "scenes", scenes)
    r = CF.run(NOW + D); assert r["ok"] and r["id"] == fid, r
    assert (calls(road, "script"), calls(road, "voice")) == did and road.bought == pictures
    assert not {"safe_wait", "safe_draws"} & set(the_paper(fid))


def test_a_film_that_gives_way_twice_is_not_tried_a_third_time(road, monkeypatch):
    set_idea("idea-spoon", state="later")
    def unfinished(*a, **k): raise CF.GiveWay("its pictures are not finished")
    monkeypatch.setattr(CS, "film", unfinished)
    CF.run(NOW); r = CF.run(NOW + D); assert r["gave_way"], r
    assert idea("idea-kettle")["state"] == "not ready" and CF.ideas(NOW + 3 * D) == [] and calls(road, "voice") == 4


def test_a_paper_written_ahead_and_dropped_after_waiting_keeps_its_writing(road, tmp_path):
    set_idea("idea-spoon", state="later"); set_idea("idea-kettle", state="taken")
    p = {"id": "SC202612200900009", "idea": "idea-kettle", "title": "The Kettle That Flew", "step": "ordered", "jobs": 0, "rounds": 0, "ahead": True, "plan": {"title": "The Kettle That Flew"}}
    CF._keep(p, NOW); wd = str(tmp_path / "w"); os.makedirs(os.path.join(wd, "write"))
    open(os.path.join(wd, "write", "spine.json"), "w").write("{}"); SF._store(p, "write", wd, [os.path.join("write", "spine.json")])
    CF._let_go(p, False, NOW)
    assert idea("idea-kettle")["kept"] == p["id"] and CF._unwritten(NOW) == []
    got = CF.begin(NOW + D); assert got["id"] == p["id"] and got["step"] == "script" and CF.current()["id"] == p["id"]
    got.update(step="ordered"); CF._let_go(got, False, NOW + 9 * D)      # dropped a second time: given up, as a paper that broke twice
    assert CF.ideas(NOW + 10 * D) == [] and idea("idea-kettle")["state"] != "waiting"


# ------------------------------------------------------------------ G5: a paid voice and its story are not thrown away for the length
def test_a_voice_a_second_under_goes_on(road, monkeypatch):
    from tests import test_comicfilm as T
    monkeypatch.setattr(CF, "SECONDS", (480.0, 660.0)); monkeypatch.setattr(T, "LINE_S", 43.9)      # 439 s
    r = CF.run(NOW); assert r["ok"] and calls(road, "voice") > 0, r


def test_a_voice_over_the_length_loses_its_own_silences_and_goes_on(road, monkeypatch):
    import soundfile as sf
    from tests import test_comicfilm as T
    monkeypatch.setattr(T, "LINE_S", 4.0); monkeypatch.setattr(CF, "SECONDS", (20.0, 34.0))      # 40 s of voice with a pause after each line: over 34 + 5 %
    r = CF.run(NOW); assert r["ok"] and calls(road, "script") == 1, r
    wd = os.path.join(CF.WORK, r["id"]); v = json.load(open(os.path.join(wd, "voice.json")))
    assert v["seconds"] <= 34.0 * 1.05 and abs(sf.info(os.path.join(wd, "voice.wav")).duration - v["seconds"]) < 0.2, v["seconds"]
    words = v["clock"]["words"]; assert words[-1]["t1"] <= v["seconds"] and all(a["t1"] <= b["t0"] + 1e-6 for a, b in zip(words, words[1:]))


def test_a_voice_far_off_gets_its_telling_mended_and_the_film_stays_open(road, monkeypatch):
    from tests import test_comicfilm as T
    from whatifs import comicwrite as CW
    monkeypatch.setattr(CF, "SECONDS", (480.0, 660.0)); monkeypatch.setattr(T, "LINE_S", 42.0)      # 420 s
    notes = []; write = CW.run
    def writing(plan, *a, **k): notes.append(plan.get("length_note") or ""); return write(plan, *a, **k)
    monkeypatch.setattr(CW, "run", writing)
    r = CF.run(NOW); fid = r["id"]; assert not r["ok"] and "420 s long" in r.get("waits", "") and road.bought == [], r
    assert CF.current()["id"] == fid and not CF.papers()[0][0].get("short_id")
    monkeypatch.setattr(T, "LINE_S", 47.0); was = calls(road, "voice")
    r = CF.run(NOW + D); assert r["ok"] and r["id"] == fid, r
    assert notes[0] == "" and "420" in notes[1] and calls(road, "voice") == 2 * was


def test_a_voice_still_far_off_after_the_mend_gives_way_and_the_next_try_writes_anew(road, monkeypatch):
    from tests import test_comicfilm as T
    set_idea("idea-spoon", state="later")
    monkeypatch.setattr(CF, "SECONDS", (480.0, 660.0)); monkeypatch.setattr(T, "LINE_S", 42.0)
    CF.run(NOW); r = CF.run(NOW + D); assert r["gave_way"] and road.bought == [], r
    assert idea("idea-kettle")["state"] == "waiting" and "kept" not in idea("idea-kettle"), "a voice of the wrong length is no use to its next try"


def test_a_desk_paper_far_off_never_goes_on_to_the_pictures(road, monkeypatch):
    from tests import test_comicfilm as T
    monkeypatch.setattr(CF, "SECONDS", (480.0, 660.0)); monkeypatch.setattr(CF, "OWN_LEAST_S", 440.0); monkeypatch.setattr(T, "LINE_S", 30.0)      # 300 s
    p = CF.begin(NOW); p["desk"] = "kettle"; CF._keep(p, NOW)
    r = CF.run(NOW); assert not r["ok"] and "300 s long" in r.get("waits", ""), r
    r = CF.run(NOW + D); assert not r["ok"] and "300 s long" in r.get("waits", "") and road.bought == [], r


def test_the_teller_is_told_how_long_the_last_telling_ran():
    from whatifs import telling as TL
    note = "Your last telling ran 420 s aloud."
    assert note in TL._brief({"title": "T", "wish": "w", "length_note": note}, {}) and TL.ready({"told": "word " * 2000, "length_note": note}) == ""


# ------------------------------------------------------------------ G7: a fault of ours ends after WAIT_D days, told again, one film at a time
def test_a_fault_of_ours_is_told_again_and_ends_and_no_second_film_begins_beside_it(road, monkeypatch):
    from whatifs import eyemend as EYE, notify as NT
    cards = []; monkeypatch.setattr(NT, "send", lambda kind, line, *a, **k: cards.append(line))
    now = core.now_utc().replace(microsecond=0)
    def broken(*a, **k): return {}["a word nobody wrote"]
    monkeypatch.setattr(CS, "film", broken)
    for k in range(CF.OURS_MOST): r = CF.run(now); assert not r["ok"], r
    fid = CF.current()["id"]; p = the_paper(fid)
    assert CF.due(now) == "" and len(CF.papers()) == 1 and len(cards) == 1, "it rests, and nothing begins beside it"
    assert EYE.aside_inr(p) == 0.0, "the rest mark is not the money laid aside"
    assert CF.due(now + D + dt.timedelta(hours=1)) == "film"
    for k in range(1, CF.WAIT_D + 1): CF.run(now + k * D + dt.timedelta(hours=k))
    assert "set aside" in cards[1] and "given up" not in cards[1], cards      # Job 98: a paid film that our own code broke at the same place for a day is laid aside with all it has, not given up
    assert CF.papers()[0][0]["short_id"].startswith("none:") and idea("idea-kettle")["kept"] == fid


def test_a_film_that_waits_for_a_repair_is_not_waiting_for_ever(road, monkeypatch):
    def waits_for_us(*a, **k): raise CF.Waits(f"{CF.OUR_WAIT} stands in a call: it waits for the repair")
    monkeypatch.setattr(CF, "make", waits_for_us)
    r = CF.run(NOW); assert r["waits"], r
    r = CF.run(NOW + (CF.WAIT_D + 1) * D); assert not r["ok"] and "nothing new came" in r["why"] and CF.current() is None, r


# ------------------------------------------------------------------ K: the kind is never lost: a story told before its film that brings none is asked for it once
def _given(tmp_path, setting, idea, said="love"):
    """The writer's whole road for a told story: (the film, the steps it asked)."""
    from tools import livesim_long as LL, m7_months as M7
    from whatifs import comicwrite as CW, fakes as FK
    from tests import test_told_days_30dec as TD
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE"); setting("COMIC_DRAWER", "stage"); setting("PROMISE_ON", "FALSE"); setting("TELL_KINDS_ON", "TRUE")
    steps = []
    def ask(role, prompt, **kw):
        steps.append(kw["step"])
        if kw["step"] == "telling_kind": assert idea["told"] in prompt and "LOVE" in kw["system"]; return {"kind": said}
        got = M7.practice(LL._answers())(TD.IDEAS[1])(role, prompt, **kw); return json.dumps(got) if got is not None else FK.fake_reply(f"comic_{kw['step']}", prompt)
    return CW.run(idea, "E-kind", ask=ask, spent=lambda ep: 0.0, work=str(tmp_path / "w")), steps


def test_a_told_story_without_a_kind_is_asked_for_it_once_and_the_paper_has_it(tmp_path, setting):
    from tools import m7_months as M7
    from tests import test_told_days_30dec as TD
    from whatifs import breath as BR, tellkind as TK
    idea = dict(TD.IDEAS[1], told=M7.told_story(TD.IDEAS[1]))
    got, steps = _given(tmp_path, setting, idea)
    assert steps.count("telling_kind") == 1 and got["paper"].get("tell_kind") == "LOVE", (steps, got["paper"].get("tell_kind"))
    assert TK.of(got["paper"]) == "LOVE" and BR.nature({}, got["paper"]) == "LOVE" and "amused" in BR.mark([], "LOVE")
    again, steps = _given(tmp_path, setting, idea)      # the job is run again over what it wrote
    assert "telling_kind" not in steps and again["paper"]["tell_kind"] == "LOVE", steps


def test_a_told_story_that_names_its_kind_is_never_asked_and_keeps_it(tmp_path, setting):
    from tools import m7_months as M7
    from tests import test_told_days_30dec as TD
    idea = dict(TD.IDEAS[1], told=M7.told_story(TD.IDEAS[1]), tell_kind="DANGER")
    got, steps = _given(tmp_path, setting, idea)
    assert "telling_kind" not in steps and got["paper"]["tell_kind"] == "DANGER", steps


class Killed(BaseException): pass


def test_the_kind_asked_is_kept_in_the_ideas_row_across_a_killed_job_and_a_new_try(road, monkeypatch, setting, tmp_path):
    from whatifs import comicwrite as CW, telling as TL
    setting("TELL_KINDS_ON", "TRUE"); setting("TELLING_ON", "TRUE"); set_idea("idea-kettle", told="I put the kettle on and it flew."); asked, got = [], []
    def ask(role, prompt, **kw): asked.append(kw["step"]); return {"kind": "mystery"}
    def writing(plan, ep, ask_=None, spent=None, keep=0, stop=0, work=None, **k):
        got.append(TL.kind_of(plan, CW.Book(ep, work), CW.Purse(ep, spent, keep, stop), ask, plan["told"])); raise Killed
    monkeypatch.setattr(CW, "run", writing)
    with pytest.raises(Killed): CF.run(NOW)
    fid = CF.current()["id"]
    assert got == ["MYSTERY"] and idea("idea-kettle").get("asked_kind") == "MYSTERY" and "tell_kind" not in idea("idea-kettle"), idea("idea-kettle")
    with pytest.raises(Killed): CF.run(NOW + D)      # the same film again
    for k in ("asked_kind", "state", "told"): assert k in idea("idea-kettle")
    assert CF.told_of({"idea": "idea-kettle"}) == {"told": "I put the kettle on and it flew.", "tell_kind": "MYSTERY"} and asked == ["telling_kind"] and got == ["MYSTERY", "MYSTERY"]
    new = CW.Book("SC-another-try", str(tmp_path / "another"))      # a new try of the same idea has a new film and a new book: the row answers
    assert TL.kind_of(dict(CF.told_of({"idea": "idea-kettle"})), new, CW.Purse("SC-another-try", lambda ep: 0.0, 0, 1e9), ask, "x") == "MYSTERY" and asked == ["telling_kind"], (fid, asked)


def test_a_told_story_whose_kind_nobody_can_name_is_not_asked_again(road, monkeypatch, setting, tmp_path):
    from whatifs import comicwrite as CW, telling as TL
    setting("TELL_KINDS_ON", "TRUE"); setting("TELLING_ON", "TRUE"); set_idea("idea-kettle", told="I put the kettle on and it flew."); asked, got = [], []
    def ask(role, prompt, **kw): asked.append(kw["step"]); return {"kind": "banana"}
    def writing(plan, ep, ask_=None, spent=None, keep=0, stop=0, work=None, **k):
        got.append(TL.kind_of(plan, CW.Book(ep, work), CW.Purse(ep, spent, keep, stop), ask, plan["told"])); raise Killed
    monkeypatch.setattr(CW, "run", writing)
    with pytest.raises(Killed): CF.run(NOW)
    n = len(asked); assert got == [""] and idea("idea-kettle").get("asked_kind") == "" and n <= 2, (asked, got)
    new = CW.Book("SC-another-try", str(tmp_path / "another"))
    assert TL.kind_of(dict(CF.told_of({"idea": "idea-kettle"})), new, CW.Purse("SC-another-try", lambda ep: 0.0, 0, 1e9), ask, "x") == "" and len(asked) == n
