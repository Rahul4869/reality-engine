"""THE LAUNCH SLATE REALLY RUNS (22 Dec 2026, after Job 57 and Duet Job 56): one title rule for the slate and for form D's own check, a refused row told
to him as an alarm, the five judged rows in their order with their facts and clothes, and no paid round for words the code puts back. Fake mode."""
import datetime as dt
import json
import os
import pytest
from whatifs import core, formats as FMT, fakes as FK, shorts2 as SH
from whatifs.org import shortseat as SEAT

SHIPPED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "launch_slate.json")
NOW = dt.datetime(2026, 12, 26, 6, 0, tzinfo=dt.timezone.utc)
ROW = {"id": "T1", "premise": "What if rain fell upward?", "title": "What If Rain Fell Up Over Your House?", "first_picture": "the man on his porch as raindrops rise from the grass",
       "first_sentence": "When rain falls up, your roof goes first.", "count_from": "", "count_to": ""}


@pytest.fixture
def slate(tmp_path, monkeypatch):
    p = tmp_path / "launch_slate.json"; monkeypatch.setattr(SH, "SLATE_PATH", str(p))
    def put(rows): p.write_text(rows if isinstance(rows, str) else json.dumps(rows), encoding="utf-8")
    put([ROW]); return put


def _script(**kw):
    s = json.loads(FK.fake_reply("short_script", "PREMISE: What if rain fell upward?\nSHORT FORMAT: D\n")); return dict(s, **kw)

def _alarms(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("pipeline_stop|slate|")]

def _short(sid, slate_id, made=True, status="POSTED", n=0, **kw):
    t = core.iso(NOW + dt.timedelta(minutes=n))
    core.store().append("Specials", [dict({"ts": t, "id": sid, "kind": "short", "title": "t", "format": "D", "status": status, "made": t if made else "", "premise": "p" + sid,
                                           "hook": "when", "script": "Line one here.\nLine two here.", "slate": slate_id}, **kw)])


# ------------------------------------------------------------------ 1. one title rule
GOOD = ("What If You Parachuted Into a Thundercloud?", "What if your elevator stopped between floors?")
BAD = {"a statement": "Rain Falls Up Over Your House", "another question": "Would Your Roof Survive Rain Falling Up?", "no viewer": "What If Rain Fell Up?",
       "two sentences": "What If Rain Fell Up? Your Roof Goes First?", "no question mark": "What If Rain Fell Up Over Your House", "too long": "What If Rain Fell Up Over Your House And Then Over The Whole Long Street?"}

def test_the_title_rule_is_one_function():
    for t in GOOD: assert FMT.d_title_issues(t) == [], t
    for name, t in BAD.items(): assert FMT.d_title_issues(t), name


def test_the_slate_and_form_ds_own_check_ask_the_same_rule(monkeypatch):
    assert SH.slate_issues(ROW) == []                                                      # a question is what form D asks for: it was refused before
    for name, t in BAD.items():
        said = FMT.d_title_issues(t)
        assert [p for p in SH.slate_issues(dict(ROW, title=t)) if p in said] == said, name
        assert any(said[0] in i for i in FMT.variety_issues(_script(title=t), "D", [])), name
    monkeypatch.setattr(FMT, "d_title_issues", lambda t: ["PLANTED RULE"])                   # both read the ONE function
    assert "PLANTED RULE" in SH.slate_issues(ROW) and any("PLANTED RULE" in i for i in FMT.variety_issues(_script(), "D", []))


def test_the_title_rule_is_advice_for_the_writer_never_a_hold():
    s = _script(title=BAD["a statement"])
    assert any("THE TITLE" in i for i in SEAT.script_issues(s, "D", [])) and not any("THE TITLE" in i for i in SEAT.script_issues(_script(), "D", []))
    assert not [p for p in FMT.short_kept_report(s, "D")["problems"] if "title" in p]
    assert not [i for i in FMT.variety_issues(dict(s, title="x"), "A", []) if "TITLE" in i]     # form D only


# ------------------------------------------------------------------ 5. a refused row is loud
def test_a_refused_row_is_an_alarm_that_names_the_row_and_the_reason(slate):
    slate([dict(ROW, title="Rain Falls Up"), dict(ROW, id="T2")])
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "T2"                                  # the rows behind it are not blocked
    a = _alarms(); assert len(a) == 1 and a[0]["kind"] == "pipeline_stop" and a[0]["tier"] == "now"
    assert "T1" in a[0]["text"] and "Rain Falls Up" in a[0]["text"] and FMT.d_title_issues("Rain Falls Up")[0] in a[0]["text"], a[0]["text"]
    SH.pick_topic(None, NOW, "D"); assert len(_alarms()) == 1                                # the same fault: one alarm
    core.store().update("Owner_Actions", "id", a[0]["id"], {"status": "ANSWERED", "answer": "SEEN"})
    SH.pick_topic(None, NOW, "D"); assert len(_alarms()) == 1                                # he has seen it: not again for the same words
    slate([dict(ROW, first_sentence="Hey guys, rain falls up.")]); SH.pick_topic(None, NOW, "D")
    assert len(_alarms()) == 2 and "greeting" in _alarms()[-1]["text"]                       # another reason: another alarm


def test_a_row_given_up_after_two_tries_and_an_unreadable_file_are_alarms_too(slate):
    core.set_setting("TWO_SCREENS_ON", "TRUE")                                                # the live default
    _short("SH1", "T1", made=False, status="HELD (short_open)"); SH.pick_topic(None, NOW, "D"); assert not _alarms()      # once: tried again, no word
    _short("SH2", "T1", made=False, status="FAILED (the voice broke)", n=1); SH.pick_topic(None, NOW, "D")
    assert len(_alarms()) == 1 and "T1" in _alarms()[0]["text"] and "2 times" in _alarms()[0]["text"] and "HELD (short_open)" in _alarms()[0]["text"], _alarms()
    slate("[{"); SH.pick_topic(None, NOW, "D"); assert len(_alarms()) == 2 and "could not be read" in _alarms()[1]["text"]


def test_an_alarm_that_cannot_be_sent_never_stops_the_pick(slate, monkeypatch):
    from whatifs import notify as NT
    said = []; monkeypatch.setattr(SH, "log", lambda m, *a, **k: said.append(m))
    def down(*a, **k): raise TimeoutError("planted")
    monkeypatch.setattr(NT, "send", down); slate([dict(ROW, title="Rain Falls Up"), dict(ROW, id="T2")])
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "T2" and any("alarm" in m and "T1" in m for m in said), said


def test_a_good_slate_raises_no_alarm(slate):
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "T1" and SH.pick_topic(None, NOW, "A") is None and not _alarms()
    slate([]); SH.pick_topic(None, NOW, "D"); assert not _alarms()
