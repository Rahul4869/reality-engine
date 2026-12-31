"""JOB 62 part 1, WHERE WOULD YOU LEAVE: one look a story film, after the judge's pass - at which second would a stranger swipe away, and why. A note on its
record, in the Sunday reading and in one line for the next story's writer; never a hold; its price is a line of the film's own bill. Fake mode, no keys."""
import inspect, json
import pytest
from whatifs import core, costguard as CG, digests as DG, governor as G, models as M, publicdoor as DOOR, storyrun as RUN, storyshort as ST
from whatifs import leavelook as LL


@pytest.fixture(autouse=True)
def _asked_again(setting): setting("REPEAT_JUDGES_ON", "TRUE")      # V1 (29 Dec 2026): the leave look is silent beside the one viewer; these tests are of the look itself

SAY = {"leave_s": 4, "why": "Nothing happens after the first picture."}

def _short(sid, stranger="", ts="2026-12-20T10:00:00Z"):
    core.store().append("Specials", [{"ts": ts, "id": sid, "kind": "short", "title": f"Film {sid}", "format": "D", "status": "PUBLIC", "slate": ST.MARK + sid, "stranger": stranger, "sha": "x"}])

@pytest.fixture
def asked(monkeypatch):
    log = []; say = [dict(SAY)]
    def look(system, prompt, path, seconds=60, episode=None, role="gem_flash", fake=None, max_tokens=2000, think=None):
        log.append({"system": system, "prompt": prompt, "path": path, "episode": episode, "role": role})
        if isinstance(say[0], Exception): raise say[0]
        return say[0]
    monkeypatch.setattr(M, "ask_video", look)
    monkeypatch.setattr(LL, "_master", lambda row, path: path or "film.mp4")
    monkeypatch.setattr(LL, "_small", lambda p, wd: p)
    monkeypatch.setattr(LL, "_seconds", lambda p: 40.0)
    return type("A", (), {"log": log, "say": say})

def _rec(sid): return json.loads(next(r for r in core.store().rows("Specials") if r["id"] == sid)["stranger"] or "{}")

def test_one_look_asks_where_a_stranger_leaves_and_the_answer_is_a_note_on_the_record(asked):      # RULES 40: no bored person is asked
    _short("SL1", '{"eye": {"status": "pass"}}')
    got = LL.after_pass("SL1", "f.mp4"); (one,) = asked.log
    assert one["episode"] == "SL1" and "swipe" in one["system"].lower() and "bored" not in one["system"].lower() and "stranger" in one["system"].lower() and "Film SL1" not in one["system"] + one["prompt"]      # no title, no script: the film alone
    assert got["status"] == "read" and got["answer"] == {"leave_s": 4.0, "why": SAY["why"]}
    rec = _rec("SL1"); assert rec["eye"] == {"status": "pass"} and rec["leave"]["answer"]["leave_s"] == 4.0

def test_one_look_a_film_never_a_second_and_never_a_hold(asked):
    _short("SL2")
    LL.after_pass("SL2", "f.mp4"); LL.after_pass("SL2", "f.mp4"); assert len(asked.log) == 1
    for bad in (None, {}, {"leave_s": "soon"}, RuntimeError("away")):
        _short("SL3" + str(id(bad))[-4:]); asked.say[0] = bad
        got = LL.after_pass("SL3" + str(id(bad))[-4:], "f.mp4"); assert got["status"] == "unread"      # never raises, holds nothing
    asked.say[0] = {"leave_s": None, "why": "I watched it to the end."}; _short("SL4"); assert LL.after_pass("SL4", "f.mp4")["answer"]["leave_s"] is None

def test_only_a_story_film_is_asked_and_only_when_the_month_holds_its_price(asked, monkeypatch):
    core.store().append("Specials", [{"ts": "2026-12-20T10:00:00Z", "id": "OLD1", "kind": "short", "title": "Old", "format": "D", "status": "PUBLIC", "slate": "", "stranger": ""}])
    assert LL.after_pass("OLD1", "f.mp4") is None and asked.log == []
    _short("SL5"); monkeypatch.setattr(G, "production_room_inr", lambda: 0.0); assert LL.after_pass("SL5", "f.mp4") is None and asked.log == []

def test_its_price_is_a_line_of_the_films_own_bill_paid_once_the_film_exists():
    line = next(x for x in RUN.lines(CG.lines("short", fmt="D")) if x["key"] == LL.LINE); assert 0 < line["inr"] <= 3 and line["n"] == 1
    assert LL.LINE in G.TRIAL_AFTER and LL.LINE not in RUN.BEFORE

def test_the_door_asks_it_once_right_after_a_pass_and_only_there():
    src = inspect.getsource(DOOR.sweep); assert src.count("_leave(") == 1 and src.index("_leave(") > src.index("record(fid, status")
    assert "LL.after_pass(" in inspect.getsource(DOOR._leave)

def test_the_sunday_reading_and_the_next_writer_read_the_last_five_answers(asked):
    for i in range(7):
        _short(f"SW{i}", ts=f"2026-12-2{i}T10:00:00Z"); asked.say[0] = {"leave_s": i + 1, "why": f"reason {i}"}; LL.after_pass(f"SW{i}", "f.mp4")
    line = LL.writer_line(); assert line.count(" s (") == 5 and "reason 6" in line and "reason 1" not in line and "\n" not in line
    assert line in ST.ask_words() and "LL.week_line" in inspect.getsource(DG.own_lines)
    assert any("reason 6" in x for x in LL.week_line(core.now_utc()))

def test_no_answer_yet_changes_nothing_in_the_writers_order():
    assert LL.writer_line() == "" and LL.week_line() == []
