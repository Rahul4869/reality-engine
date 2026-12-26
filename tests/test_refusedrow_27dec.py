"""27 Dec 2026: papers of long films refused one after another at one step are not only slowed to one a day: the third leaves its case for the Repair Bot, the fourth one card for the owner, and a paper that holds ends both. Offline."""
import datetime as dt, json, os, re
import pytest
from whatifs import badrule as BR, builds as BLD, comicfilm as CF, comicwrite as CW, core
from tests.test_comicfilm import NOW, bought_drawings, paper, road, script      # noqa: F401  (fixtures)

SPINE = "spine: the reply could not be read twice (scene 3 has no place)"

@pytest.fixture
def writer(road, monkeypatch, setting, tmp_path):
    """The hourly writer, day after day: say[0] = why the writing refuses its paper ("" = it holds). -> hours(n): n visits an hour apart, each in a job of its own; the cases its Repair Bot found."""
    from whatifs.org import finance as FIN
    f = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(f)); monkeypatch.setattr(BLD, "repair_shut", lambda films=False: ("", "", False)); setting("COMIC_ON", "FALSE"); setting("COMIC_STOCK", "9"); setting("COMIC_STOCK_CREDIT", "9")
    monkeypatch.setattr(FIN, "wide_run", lambda lane, est, fn, now=None: ("ran", fn())); monkeypatch.setattr(FIN, "wide_id", lambda lane, now, x: f"CRD{x}")
    core.store().append("Stories", [{"ts": core.iso(NOW - dt.timedelta(hours=20 - k)), "kind": "comicidea", "id": f"idea-{k}", "json": json.dumps({"title": f"Idea {k}", "wish": f"wish {k}", "engine": "rule", "palette": "sea", "opening": "sound", "ending": "gift", "state": "waiting"})} for k in range(9)])
    class W: say, at, cases, papers = [SPINE], NOW, [], []
    def run(idea, ep, **k):
        W.papers.append(W.at)
        if W.say[0]: raise CW.Held(W.say[0])
        return script()
    monkeypatch.setattr(CW, "run", run)
    def hours(n):
        for _ in range(n):
            CF.write_ahead(W.at)
            if f.exists(): W.cases.append(f.read_text(encoding="utf-8")); f.unlink()
            W.at += dt.timedelta(hours=1)
    W.hours = staticmethod(hours); return W

def cards(open_=False): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key")).startswith(BR.KEY + "paper|") and (not open_ or r.get("status") in ("OPEN", "QUEUED"))]

def test_five_refusals_at_one_step_are_one_case_one_card_and_one_paper_a_day(writer):
    writer.hours(3); assert len(writer.papers) == 3 and len(writer.cases) == 1 and not cards(), "the case goes in at once, he is not told yet"
    case = writer.cases[0]; ids = [r["id"] for r, _d in paper()]; assert all(i in case for i in ids) and "spine" in case and "never loosen" in case and not core.machine_fault(case) and not BR.OUTSIDE.search(case)
    assert re.findall(r'File "([^"]*?/(?:whatifs|tools)/[^"]+\.py)"', case)[-1].endswith("/whatifs/comicwrite.py")
    writer.hours(20); assert len(writer.papers) == 3
    writer.hours(30); assert len(writer.papers) == 5 and len(writer.cases) == 1 and len(cards()) == 1
    said = cards()[0]["text"]; assert "long film" in said and "one a day" in said and "The pipeline is repairing it" in said and "spine" not in said
    days = [b - a for a, b in zip(writer.papers[2:], writer.papers[3:])]; assert all(d >= dt.timedelta(hours=24) for d in days)

def test_a_paper_that_holds_ends_it_and_a_later_row_is_a_new_case(writer):
    writer.hours(28); assert len(cards(True)) == 1
    writer.say[0] = ""; writer.hours(24); assert not cards(True) and len(CF._ready()) >= 1 and CF._refused_row(writer.at) is False
    writer.say[0] = SPINE; writer.hours(3); assert len(writer.cases) == 2

def test_another_step_in_between_is_no_case_and_no_card(writer):
    for why in (SPINE, SPINE, "act2: the reply could not be read twice (x)", SPINE, SPINE): writer.say[0] = why; writer.hours(1)
    assert len(writer.papers) == 5 and not writer.cases and not cards()

def test_a_paper_too_dear_is_no_fault_a_repair_mends(writer):
    writer.say[0] = "money: Rs 90 spent + Rs 40 at most for words + Rs 0 kept is over Rs 120"; writer.hours(28)
    assert not writer.cases and len(cards()) == 1 and "repairing" not in cards()[0]["text"]

def test_the_case_and_the_card_hold_no_word_of_the_story(writer):
    writer.say[0] = "the strangers still do not tell the same story after one mend: she keeps the silver ladder under her bed"; writer.hours(28)
    assert len(writer.cases) == 1 and "ladder" not in writer.cases[0] + cards()[0]["text"]

def test_a_case_that_could_not_go_in_goes_in_with_the_next_refusal(writer, monkeypatch):
    monkeypatch.setattr(BLD, "repair_shut", lambda films=False: ("the week's 3 repairs are used", "Wait", False)); writer.hours(28); assert not writer.cases and len(cards()) == 1 and "Nobody repairs it yet" in cards()[0]["text"]
    monkeypatch.setattr(BLD, "repair_shut", lambda films=False: ("", "", False)); writer.hours(24); assert len(writer.cases) == 1 and len(cards()) == 1 and "The pipeline is repairing it" in cards()[0]["text"]

def test_the_film_job_begins_no_new_paper_either_while_the_row_holds(writer, setting):
    writer.hours(3); setting("COMIC_ON", "TRUE"); assert CF._due(writer.at) == "" and CF.begin(writer.at) is None
    late = writer.at + dt.timedelta(hours=24); assert CF._due(late) == "film" and CF.begin(late)["step"] == "script"

def test_the_films_and_the_stories_alarm_as_before():
    assert BR.RUN_N == 3 and not core.store().rows("Owner_Actions")
