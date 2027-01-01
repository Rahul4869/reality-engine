"""1 Jan 2027: a long film a person made and put on YouTube by hand stands in the pipeline's memory (whatifs/handfilm.py). Offline; the film is invented."""
import datetime as dt, json, os
import pytest, time_machine
from whatifs import breakout as BRK, clickrules as CK, comicfilm as CF, comicidea as CI, core, governor as G, handfilm as HF, hourfilm as HOUR, ladder as LAD, lifetime as LIFE, longlearn as LL, notify as NT, publish as PUB, scenecut as SC, seo as SEO, setfilm as SF, setplan as SPL, shown as SHOWN, storyshort as ST

PUBLIC = dt.datetime(2027, 2, 3, 16, 0, tzinfo=dt.timezone.utc)
D, H = dt.timedelta(days=1), dt.timedelta(hours=1)
VID, FID = "AbCdEfGhI_1", "SC20270203160000"
SECRET = "Quillon"      # a word of the story that may stand in no print and no log
LINES = [("narrator", "The clockmaker Quillon stopped the noon bell.", 0.3, 3.0), ("you", "Stand still.", 3.4, 4.6), ("narrator", "And the whole street stood still.", 5.0, 8.0),
         ("narrator", "In the end Quillon let the bell ring again.", 580.0, 584.0), ("Pell", "Who is still standing in the street?", 585.0, 588.0)]


def record(**kw):
    d = {"name": "bellone", "title": "What If You Could Stop The Noon Bell?", "public_at": "2027-02-03T16:00:00Z", "begun": "2027-02-01T00:00:00Z", "seconds": 590.0, "wish": "everything waits for you",
         "telling": "Quillon stops the noon bell. " + "The street waits for him. " * 40 + 'In the end he lets it ring. Pell: "Who is still standing in the street?"',
         "people": [{"name": "Quillon", "sex": "he", "want": "one more hour", "called": "the round-headed man in the red coat", "look": "thirty, slim", "clothes": "a long red coat, black boots"}, {"name": "Pell", "sex": "she", "want": "to be asked first"}], "rule": "What he tells to stand still stands still.", "tell_kind": "POWER",
         "plan": {"world": "power", "form": "power", "engine": "rule", "palette": "sea", "opening": "person", "ending": "twist"},
         "dare": {"claim": "Everything waits for you, but nobody remembers it.", "ask": "Do you take it?", "a": "take it", "b": "leave it"}, "mirror": "the friend who is always late", "send_on": {"answers": "Where are you?", "line": "The bell can wait."},
         "lines": [{"who": w, "say": s, "t0": a, "t1": b} for w, s, a, b in LINES], "covers": ["wait.", "now."], "more_titles": ["What If The Noon Bell Waited For You?"], "first_comment": True}
    return {**d, **kw}


@pytest.fixture(autouse=True)
def world(tmp_path, monkeypatch, setting):
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "w")); monkeypatch.setattr(HF, "WORK", str(tmp_path / "w")); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(PUB, "uploads", lambda: [(VID, "x", "2027-02-03T16:00:00Z")]); setting("JUDGE_FROM", "2027-01-01T00:00:00Z"); monkeypatch.setattr(PUB, "yt_duration_s", lambda v: 591)


def laid(tmp_path, d=None, name="r.json"):
    p = tmp_path / name; p.write_text(json.dumps(d or record()), encoding="utf-8"); return str(p)


def enter(tmp_path, now=PUBLIC + H, d=None):
    with time_machine.travel(now, tick=False): return HF.enter(laid(tmp_path, d), VID, now)


def older(fid, age, now=PUBLIC):
    core.store().append("Specials", [{"ts": core.iso(now - age), "id": fid, "kind": "setfilm", "format": "comic", "title": "What If Tea " + fid, "status": "POSTED", "yt_id": "yt_" + fid, "sec": 600}])


# ------------------------------------------------------------------ the rows
def test_the_film_stands_everywhere_a_film_of_ours_stands(tmp_path, capsys):
    got = enter(tmp_path); now = PUBLIC + 2 * H; assert got["ok"] and got["id"] == FID
    row = LL.films()[FID]; assert row["yt_id"] == VID and row["status"] == "POSTED" and row["ts"] == "2027-02-03T16:00:00Z" and row["format"] == "comic" and float(row["sec"]) == 590
    assert [(k, t) for r, t in SHOWN.long_films(now) if (k := r["id"])] == [(FID, PUBLIC)] and CF.hours()[FID] == "2027-02-03T16:00:00Z"
    with time_machine.travel(now, tick=False): assert [x[0] for x in LIFE._public()] == [FID] == [f["id"] for f in SEO.public_films(now)]
    p = CF.paper_of(FID); assert p["paper"]["tell_kind"] == "POWER" and p["seconds"] == 590 and [round(x, 1) for x in CK.starts(p["clock"])] == [0.3, 3.4, 5.0, 580.0, 585.0]
    assert CF.dare_of(FID)["ask"] == "Do you take it?"
    c = CK.row(FID); assert c["order"]["b"]["words"] == "now." and c["more_titles"] == ["What If The Noon Bell Waited For You?"] and c["vid"] == VID and c["posted"] == "2027-02-03T16:00:00Z"
    assert CF.current() is None and HOUR._ours() == set()      # no film in the making; its file is not in the Drive, so it is joined with nothing
    said = capsys.readouterr().out + json.dumps(core.store().rows("Run_Log")); assert SECRET not in said and "Noon Bell" not in said


def test_it_takes_none_of_the_pipelines_places_in_the_month_and_no_money_is_written(tmp_path, setting):
    """The cell counts every month: raised for this one film it would let a paid film too many begin in every later month, with nobody there to set it back."""
    from whatifs import publicdoor as DOOR
    setting("COMIC_FILMS_MONTH", "6"); setting("STORY_ON", "TRUE"); setting("COMIC_ON", "TRUE"); before = [dict(r) for r in core.store().rows("Cost_Log")]; room = lambda t: (G.comic_month() - CF.begun(t), G.max_long_videos() - G.long_videos_this_month(t))
    assert room(PUBLIC) == (6, 6); enter(tmp_path); now = PUBLIC + 2 * H
    assert G.long_first() and room(now) == (6, 6) and core.store().rows("Cost_Log") == before and "1 put up by hand" in G.month_line(now)
    for n in range(5): older(f"SCown{n}", H, now); SPL._row(CF.PAPER, f"SCown{n}", now, short_id=f"made: SCown{n}", json=SPL._js({"id": f"SCown{n}", "step": "made", "begun": core.iso(now)}))
    assert room(now) == (1, 1) and DOOR.month_full("setfilm", "SCsixth", now) == ""; older("SCsixth", H, now); assert "6 of 6" in DOOR.month_full("setfilm", "SCseventh", now)      # six of its own, as decided, and never a seventh
    assert G.month_line(now + 35 * D).count("by hand") == 0


def test_a_film_made_by_hand_does_not_make_the_pace_faster(tmp_path):
    """It never went through a look: three good films of the PIPELINE make the pace of five a week."""
    enter(tmp_path); own = lambda n: SPL._row(CF.PAPER, f"SCown{n}", PUBLIC + n * D, short_id=f"made: SCown{n}", json=SPL._js({"id": f"SCown{n}", "step": "made", "rounds": 0, "begun": core.iso(PUBLIC + n * D), "closed": core.iso(PUBLIC + n * D)}))
    own(1); own(2); assert CF.week_most(PUBLIC + 5 * D) == core.S("COMIC_WEEK_FIRST", int) < core.S("COMIC_WEEK_THEN", int); own(3); assert CF.week_most(PUBLIC + 5 * D) == core.S("COMIC_WEEK_THEN", int)


def test_it_is_no_film_the_pipeline_paid_or_made(tmp_path, monkeypatch):
    from whatifs import costguard as CGD, sellers as SEL
    enter(tmp_path); assert SEL._first_film({"id": "SCown"})      # the pipeline's own first film still waits for no half-price order
    with time_machine.travel(PUBLIC + 2 * H, tick=False):
        assert CGD.film_report() is None; older("SCown", H, PUBLIC + 2 * H); monkeypatch.setattr(CF, "_spent", lambda i: {"SCown": 1500.0}.get(i, 0.0)); assert CGD.film_report()[0] == 1500      # not halved by a film of 0 rupees
    assert not SEL._first_film({"id": "SCnext"})


# ------------------------------------------------------------------ it is never written over
def test_it_refuses_a_second_time_another_id_and_the_same_title(tmp_path, monkeypatch):
    enter(tmp_path); was = json.dumps(core.store().rows("Specials")) + json.dumps(core.store().rows("Stories"))
    again = enter(tmp_path); assert again["ok"] and again.get("stood") and not again.get("parts")
    monkeypatch.setattr(PUB, "uploads", lambda: [("AbCdEfGhI_2", "x", ""), (VID, "x", "")])
    with pytest.raises(SystemExit, match="stands already"): HF.enter(laid(tmp_path), "AbCdEfGhI_2", PUBLIC + H)
    with pytest.raises(SystemExit, match="title"): HF.enter(laid(tmp_path, record(name="belltwo", public_at="2027-02-03T15:00:00Z")), "AbCdEfGhI_2", PUBLIC + H)
    with pytest.raises(SystemExit, match="stands already"): HF.enter(laid(tmp_path, record(name="belltwo", title="What If", public_at="2027-02-03T15:00:00Z")), VID, PUBLIC + H)
    assert json.dumps(core.store().rows("Specials")) + json.dumps(core.store().rows("Stories")) == was


@pytest.mark.parametrize("bad,word", [({"telling": ""}, "telling"), ({"people": []}, "people"), ({"lines": []}, "lines"), ({"public_at": "tonight"}, "public_at"), ({"plan": {"world": "cheese"}}, "plan"), ({"tell_kind": "SOUP"}, "tell_kind"), ({"covers": []}, "covers"), ({"seconds": 20}, "seconds")])
def test_a_record_that_says_too_little_is_refused_and_no_word_of_it_is_said(tmp_path, bad, word):
    with pytest.raises(SystemExit) as e: HF.enter(laid(tmp_path, record(**bad)), VID, PUBLIC + H)
    assert word in str(e.value) and SECRET not in str(e.value) and core.store().rows("Specials") == []


def test_only_a_public_film_of_our_own_channel_is_entered(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="not public before"): HF.enter(laid(tmp_path), VID, PUBLIC - H)
    monkeypatch.setattr(PUB, "yt_status", lambda v: "private")
    with pytest.raises(SystemExit, match="not public on YouTube"): HF.enter(laid(tmp_path), VID, PUBLIC + H)
    monkeypatch.setattr(PUB, "yt_status", lambda v: "public"); monkeypatch.setattr(PUB, "uploads", lambda: [("other", "x", "")])
    with pytest.raises(SystemExit, match="uploads"): HF.enter(laid(tmp_path), VID, PUBLIC + H)
    with pytest.raises(SystemExit, match="YouTube id"): HF.enter(laid(tmp_path), "https://youtu.be/x", PUBLIC + H)
    assert core.store().rows("Specials") == []


@pytest.mark.parametrize("long", [35, 586, 594, None], ids=["a Short of ours", "too short", "too long", "not read"])
def test_a_video_of_ours_that_is_not_as_long_as_the_film_is_refused(tmp_path, monkeypatch, long):
    """The id of one of our own Shorts is public and among our uploads too: the film would be followed, linked and answered under it."""
    monkeypatch.setattr(PUB, "yt_duration_s", lambda v: long)
    with pytest.raises(SystemExit, match="length|as long"): enter(tmp_path)
    assert core.store().rows("Specials") == [] and not ST.rows(HF.DONE)


def test_a_record_inside_the_repository_is_refused():
    p = os.path.join(HF.HOME, "tests", "data", "standards.json")
    with pytest.raises(SystemExit, match="outside"): HF.load(p)


def test_the_record_may_lie_in_his_sheet_as_the_desks_tool_writes_it(tmp_path):
    from tools import paper_rows as PR
    text = json.dumps(record(), ensure_ascii=True, separators=(",", ":")); assert PR.too_long("handfilm", record()) == [] and PR.too_long("handfilm", record(people=[]))
    core.store().append("Stories", PR.paper_rows("handfilm", "bellone", text, most=900)); assert len(ST.rows("handfilm")) > 1
    assert HF.enter("bellone", VID, PUBLIC + H)["ok"] and CF.paper_of(FID)["paper"]["rule"].startswith("What he tells")
    with pytest.raises(SystemExit, match="neither a file"): HF.load("nobody")


# ------------------------------------------------------------------ the first painted film of the pipeline keeps its lock
def test_the_first_painted_film_of_the_pipeline_still_waits_for_a_look(tmp_path, setting):
    setting("PAINT_FIRST_PRIVATE", "TRUE"); SPL._row(CF.REC, "SCnext", PUBLIC, json='{"drawer":"painted"}'); assert CF._first_painted("SCnext")
    enter(tmp_path); assert CF._first_painted("SCnext")


# ------------------------------------------------------------------ what comes of it
def views(n, at): core.store().append(LIFE.TAB, [{"yt_id": VID, "video_key": FID, "kind": "long", "published": core.iso(PUBLIC), "marks": json.dumps({"3": [3.0, n]}), "days": "[]", "covered": 3}])


def tick(monkeypatch, now, n):
    monkeypatch.setattr(BRK, "_views", lambda ids: {y: n for y in ids})
    with time_machine.travel(now, tick=False): BRK.monitor(now)


def test_six_thousand_views_after_72_hours_bring_a_part_2_that_knows_the_people_and_the_end(tmp_path, monkeypatch):
    tick(monkeypatch, PUBLIC + 73 * H, 6000); assert not CI.ideas()      # without the record: nothing (what a film put up by hand had until now)
    enter(tmp_path); tick(monkeypatch, PUBLIC + 71 * H, 6000); assert not [d for d in CI.ideas() if d.get("goes_on")]
    tick(monkeypatch, PUBLIC + 73 * H, 6000); d, = [d for d in CI.ideas() if d.get("goes_on")]
    assert d["goes_on"] == FID and d["state"] == "waiting" and d["title"] == "What If You Could Stop The Noon Bell? Part 2" and d["wish"] == "everything waits for you" and d["world"] == "power" and d["tell_kind"] == "POWER"
    assert "Quillon (he), wanted one more hour; Pell (she), wanted to be asked first" in d["pitch"] and "What he tells to stand still" in d["pitch"] and 'Who is still standing in the street?' in d["pitch"]


def test_its_part_2_is_drawn_with_the_people_as_they_looked(tmp_path):
    from whatifs import flowplan as FP
    enter(tmp_path); wd = tmp_path / "p2"; wd.mkdir(); script = {"painted": {}}; got = FP.part1_pages({"id": "SCpart2", "plan": {"goes_on": FID}}, script, str(wd))
    q, = got["people"]; assert q["name"] == "Quillon" and "red coat" in q["called"] and "black boots" in q["clothes"] and got["sheets"] == []


def test_the_next_films_link_to_it_and_it_leads_to_the_next_film(tmp_path, monkeypatch, setting):
    enter(tmp_path); now = PUBLIC + 3 * D; older("SCnext", dt.timedelta(0), now - H); sent = {}; setting("NEXT_FILM_ON", "TRUE"); monkeypatch.setattr("whatifs.manage.paused", lambda *a: False)
    monkeypatch.setattr(PUB, "yt_read", lambda v: {"description": "About it.\n\n#whatif"}); monkeypatch.setattr(PUB, "yt_set_description", lambda v, t: sent.update({v: t}) or True)
    with time_machine.travel(now, tick=False): SEO.link_next(now)
    assert list(sent) == [VID] and "watch?v=yt_SCnext" in sent[VID]
    r, t = next((r, t) for r, t in SHOWN.long_films(now) if r["id"] == "SCnext")
    with time_machine.travel(now, tick=False): assert VID in LAD._older_tail(dict(r, posted=core.iso(t)), t, now)


def test_no_second_first_comment_is_put_under_it(tmp_path, monkeypatch, setting):
    setting("SHORT_OWN_COMMENT_ON", "TRUE"); said = []; monkeypatch.setattr(PUB, "yt_comment", lambda v, t: said.append(v) or "c1"); monkeypatch.setattr("whatifs.manage.paused", lambda *a: False)
    enter(tmp_path)
    with time_machine.travel(PUBLIC + 2 * H, tick=False): LAD.own_comment(PUBLIC + 2 * H)
    assert said == []; assert LAD.next_turn() in (None, "hidden")      # the turn goes on after it


def test_a_job_cut_off_before_the_note_of_his_comment_makes_it_the_next_time(tmp_path, monkeypatch, setting):
    real = HF._own_up; monkeypatch.setattr(HF, "_own_up", lambda *a: (_ for _ in ()).throw(RuntimeError("cut")))
    with pytest.raises(RuntimeError): enter(tmp_path)
    monkeypatch.setattr(HF, "_own_up", real); assert enter(tmp_path)["stood"] and enter(tmp_path)["stood"]; assert [a["short"] for a in LAD._own_state()] == [FID]      # once, however often it is started
    setting("SHORT_OWN_COMMENT_ON", "TRUE"); said = []; monkeypatch.setattr(PUB, "yt_comment", lambda v, t: said.append(v) or "c1"); monkeypatch.setattr("whatifs.manage.paused", lambda *a: False)
    with time_machine.travel(PUBLIC + 2 * H, tick=False): LAD.own_comment(PUBLIC + 2 * H)
    assert said == []


def test_marked_too_late_it_would_count_for_nothing(tmp_path, monkeypatch, setting, capsys):
    setting("JUDGE_FROM", "2027-02-04T00:00:00Z"); enter(tmp_path); tick(monkeypatch, PUBLIC + 73 * H, 6000); assert not CI.ideas()
    HF.main(["enter", laid(tmp_path), VID]); assert "JUDGE_FROM" in capsys.readouterr().out      # why the desk moves JUDGE_FROM back before its hour


def test_a_job_cut_off_in_the_middle_is_ended_by_the_next(tmp_path, monkeypatch):
    real = CK.note; monkeypatch.setattr(CK, "note", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("cut")))
    with pytest.raises(RuntimeError): enter(tmp_path)
    assert FID not in LL.films(); monkeypatch.setattr(CK, "note", real); got = enter(tmp_path); assert got["ok"] and not got.get("stood") and FID in LL.films() and [d["id"] for _r, d in CF.papers()] == [FID]


def test_its_shorts_are_offered(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "on", lambda: True); monkeypatch.setattr("whatifs.manage.paused", lambda *a: False); assert SC.due(PUBLIC + D) == ""
    enter(tmp_path); assert SC.due(PUBLIC + D) == FID
    got = SC.run(FID, PUBLIC + D); assert not got["ok"] and SC.due(PUBLIC + D) == ""      # its script has no sheets of ours to draw from: it is closed at once and holds no other film's Short up
    assert HF.undo("bellone", PUBLIC + D)["ok"]


# ------------------------------------------------------------------ its files, when they come
def test_its_film_and_covers_are_taken_in_when_they_lie_in_the_drive(tmp_path):
    enter(tmp_path); assert HOUR._ours() == set() and not CK._both_covers(FID)
    for n in ("film_bellone.jpg", "film_bellone-2.jpg", "film_bellone.mp4"):
        with open(os.path.join(PUB._fake_drive(), n), "wb") as f: f.write(n.encode())
    got = enter(tmp_path); assert got["stood"] and got["parts"] == ["film", "covers"] and CK._both_covers(FID) and LL.films()[FID]["file"] == "drive:film_bellone.mp4"
    assert HOUR._ours() == {FID} and not enter(tmp_path)["parts"]
    with open(os.path.join(CK._covers(FID), "cover2.jpg"), "rb") as f: assert f.read() == b"film_bellone-2.jpg"


# ------------------------------------------------------------------ taken back
def test_it_can_be_taken_back_and_entered_again(tmp_path, monkeypatch):
    older("SCold", 9 * D); core.set_setting("OWN_COMMENT_STATE", '[{"short":"a","cid":"b"}]'); enter(tmp_path); got = HF.undo("bellone", PUBLIC + H); now = PUBLIC + 2 * H
    assert got["ok"] and FID not in LL.films() and CF.paper_of(FID) is None and FID not in CF.hours() and CK.row(FID) == {} and CF.begun(now) == 0 and [r["id"] for r, _t in SHOWN.long_films(now)] == ["SCold"]
    assert json.loads(core.S("OWN_COMMENT_STATE")) == [{"short": "a", "cid": "b"}] and len(core.store().rows("Specials")) == 2 and not any(r.get("yt_id") == VID for r in core.store().rows("Specials"))      # set aside, not deleted
    with pytest.raises(SystemExit, match="does not stand"): HF.undo("bellone", PUBLIC + H)
    assert enter(tmp_path)["ok"] and FID in LL.films() and CF.paper_of(FID)["seconds"] == 590


@pytest.mark.parametrize("wrong", ["SHORTclip_1", VID], ids=["a wrong id", "the same id"])
def test_taken_back_the_numbers_of_the_other_video_do_not_stay_under_it(tmp_path, monkeypatch, setting, wrong):
    setting("LIFE_ON", "TRUE"); monkeypatch.setattr(PUB, "uploads", lambda: [("SHORTclip_1", "x", ""), (VID, "y", "")]); n = [50_000]; monkeypatch.setattr(BRK, "_views", lambda ids: {i: n[0] for i in ids}); now = PUBLIC + 25 * H
    with time_machine.travel(now, tick=False):
        HF.enter(laid(tmp_path), wrong, now); LIFE.tick(now); HF.undo("bellone", now); assert LIFE.life(FID) is None and LIFE.life(wrong) is None and LIFE.shorts_at(20000, kinds=("short", "long")) == []
        n[0] = 900; HF.enter(laid(tmp_path), VID, now); LIFE.tick(now); assert LIFE.life(FID)["yt_id"] == VID and LIFE.life(FID)["marks"][1]["views"] == 900 and len(core.store().rows("Lifetime")) == 2      # set aside, not deleted


def test_what_the_pipeline_built_on_is_not_taken_back(tmp_path, monkeypatch):
    enter(tmp_path); tick(monkeypatch, PUBLIC + 73 * H, 6000)
    with pytest.raises(SystemExit, match="built on it"): HF.undo("bellone", PUBLIC + 74 * H)


def test_the_command_and_its_place_on_github(tmp_path, monkeypatch, capsys):
    import sys, yaml
    from whatifs import cli
    monkeypatch.setattr(sys, "argv", ["cli", "handfilm", "check", laid(tmp_path)]); cli.main(); out = capsys.readouterr().out; assert "whole" in out and SECRET not in out and core.store().rows("Specials") == []
    wf = yaml.safe_load(open(os.path.join(HF.HOME, ".github", "workflows", "floorkit.yml"), encoding="utf-8")); on = wf.get("on") or wf[True]
    assert {"handfilm", "handfilm_undo"} <= set(on["workflow_dispatch"]["inputs"]["task"]["options"])
