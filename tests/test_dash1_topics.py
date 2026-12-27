"""DASH1 D (his word of 13 Dec 2026: "old filthy topics still seen in to be made line items"): what both screens list as coming next - the plan's
lines on the dashboard, WhatsApp's "What to post" and the morning brief - is what the pipeline will really make: the bench's READY rows that are not
too old, in the Shorts' and the long video's own order, never one already made or dropped; nothing is marked or deleted on any tab. Fake mode."""
import datetime as dt
from whatifs import core, owner_view as OV

def _day(n): return (core.now_utc() - dt.timedelta(days=n)).strftime("%Y-%m-%dT%H:%M:%SZ")

def _bench(setting):
    setting("SEED_ON", "FALSE")
    core.store().append("Premise_Bench", [
        {"bench_id": "B_OLD", "added": _day(60), "status": "READY", "premise": "What if the moon was a mirror", "headline": "The Mirror Moon", "combined": "9.5", "src": "original"},
        {"bench_id": "B_MADE", "added": _day(10), "status": "READY", "premise": "What if rain fell upward", "headline": "Rain That Falls Up", "combined": "9.0", "src": "original"},
        {"bench_id": "B_NEW", "added": _day(3), "status": "READY", "premise": "What if glass could bend", "headline": "Glass That Bends", "combined": "8.0", "src": "original"},
        {"bench_id": "B_USED", "added": _day(2), "status": "USED", "premise": "What if sand could sing", "headline": "Singing Sand", "combined": "9.9", "src": "original"}])
    core.store().append("Specials", [{"ts": _day(5), "id": "SH1", "kind": "short", "premise": "What if rain fell upward", "title": "Rain That Falls Up", "status": "POSTED", "made": _day(5)}])

def test_the_lists_name_only_what_will_be_made_next(setting):
    _bench(setting)
    rec = OV.recommendations(3); long = OV.coming_long(3)      # read outside the fallback too: an error in it must name itself (red once in a whole run of 27 Dec, never alone)
    assert [c["premise"] for c in rec["next_cases"]] == ["Rain That Falls Up", "Glass That Bends"], (core.S("DASH_TIDY_ON"), core.S("PREMISE_BENCH_MAX_AGE_DAYS"), core.now_utc(), long)      # the long video's room: never the 60-day-old row or a USED one (a Short's topic may grow into it)
    assert [x["topic"] for x in rec["shorts"]] == ["Glass That Bends"] and all("Pilot test" not in x["idea"] for x in rec["shorts"])      # the Shorts: never one already made
    plan = OV.strategy()["plan"]
    assert "Next long video's strongest idea: Rain That Falls Up" in plan and "Next Short's topic: Glass That Bends" in plan
    assert not any("Mirror Moon" in l for l in plan)
    text = OV.render("recommendations", OV.build())
    assert "Short: Glass That Bends (next to make)" in text and "Mirror Moon" not in text and "Short: Rain That Falls Up" not in text
    assert {r["bench_id"]: r["status"] for r in core.store().rows("Premise_Bench")} == {"B_OLD": "READY", "B_MADE": "READY", "B_NEW": "READY", "B_USED": "USED"}      # nothing marked, nothing deleted

def test_a_clock_leaked_into_premise_lets_no_old_row_back(setting, monkeypatch):
    """27 Dec 2026: premise bound a planted core clock when it was first imported under one (monkeypatch restores core, never the binding a new module took from it), so _age_days judged the 60-day row by the planted day. The heal at the next test's start puts every module's binding back on the real clock."""
    from tests import conftest as CT
    from whatifs import premise as PRM
    _bench(setting)
    monkeypatch.setattr(PRM, "now_utc", lambda: core.now_utc() - dt.timedelta(days=30))
    assert any(r.get("bench_id") == "B_OLD" for r in OV.coming_long(3))      # the leak itself: 30 planted days make the 60-day row look 30 days old
    CT._heal_clocks()
    assert PRM.now_utc is CT._REAL_NOW and [r.get("bench_id") for r in OV.coming_long(3)] == ["B_MADE", "B_NEW"]


def test_the_cell_off_keeps_the_lists_as_before(setting):
    _bench(setting); setting("DASH_TIDY_ON", "FALSE")
    assert OV.recommendations(3)["next_cases"][0]["premise"] == "The Mirror Moon"
    assert any(l.startswith("Strongest idea on the bench: ") for l in OV.strategy()["plan"])
