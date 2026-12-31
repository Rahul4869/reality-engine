"""List 2, rows 4 and 5 (23 Dec 2026, ruling 3): reach is the idea. 30 topics found, 8 kept by free code, the proven judge reads the 8; until it is proven a topic beside a live
hit of others comes first, and a family told in the last four Shorts comes last: an order, never a hold (item 1146). The launch slate's five go the same road. Offline."""
import datetime as dt, json

import pytest

from whatifs import core, shorts2 as SH, topicgate as TPG, topicroad as ROAD
from whatifs import premise as PRM

NOW = dt.datetime(2026, 12, 28, 6, 0, tzinfo=dt.timezone.utc)
FAMS = [f"F{i:02d}_x" for i in range(1, 13)]


@pytest.fixture(autouse=True)
def _ship(setting, monkeypatch):
    setting("TOPIC_ROAD_ON", core.DEFAULTS["TOPIC_ROAD_ON"][0])
    monkeypatch.setattr(core, "now_utc", lambda: NOW); monkeypatch.setattr(SH, "launch_slate", lambda path=None: [])


def bench(n, near=()):
    rows = [{"bench_id": f"B{i}", "status": "READY", "added": core.iso(NOW), "premise": f"What if subject{chr(97 + i % 26)}{i} vanished", "headline": f"H{i}", "family": FAMS[i % 12], "combined": "9",
             "demand_json": json.dumps({"video_id": f"hit{i}"}) if i in near else "{}"} for i in range(n)]
    core.store().append("Premise_Bench", rows)
    if near: core.store().append("Small_Watch", [{"id": f"w{i}", "ts": core.iso(NOW), "ring": "1", "video_id": f"hit{i}", "title": f"Other film {i}", "views": 3_000_000, "multiple": 6, "published": core.iso(NOW - dt.timedelta(days=5))} for i in near])


def proven(monkeypatch, asked, passes=lambda p: True):
    monkeypatch.setattr(ROAD, "holds", lambda: True)
    monkeypatch.setattr(TPG, "judge", lambda prem, first="", kind="short", title="", family="", episode=None: asked.append(prem) or (("pass", "7 and 7 of 8") if passes(prem) else ("fail", "3 and 3 of 8")))


def made(i, family, days=3):
    prem = f"What if earlier{i} rose"; core.store().append("Premise_Bench", [{"bench_id": f"M{i}", "status": "USED", "premise": prem, "family": family, "added": core.iso(NOW)}])
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=days, minutes=i)), "id": f"SHR{i}", "kind": "short", "format": "D", "premise": prem, "title": prem, "made": core.iso(NOW - dt.timedelta(days=days, minutes=i)), "status": "POSTED"}])


def test_thirty_found_and_eight_asked(monkeypatch):
    bench(34); asked = []; proven(monkeypatch, asked, passes=lambda p: False)
    assert SH.pick_topic(None, NOW, "D") is None and len(asked) == 8, asked
    asked.clear(); proven(monkeypatch, asked, passes=lambda p: p == rows[5]) if (rows := [b["premise"] for b in ROAD.sieve0(PRM.bench_rows(mark_stale=False), NOW)]) else None
    assert SH.pick_topic(None, NOW, "D")["premise"] == rows[5]


def test_no_near_hit_and_no_proof_is_made_all_the_same_and_the_judge_is_not_paid(monkeypatch):
    """Item 1146 (more posts): without a live hit the best of the bench is told; a hit only comes first."""
    bench(6); monkeypatch.setattr(TPG, "_ask", lambda *a, **k: pytest.fail("a judge without a proof was asked")); t = SH.pick_topic(None, NOW, "D"); assert t["bench_id"] == "B0" and "near" not in t, t
    bench(8, near=(7,)); t = SH.pick_topic(None, NOW, "D"); assert t["bench_id"] == "B7" and t["near"]["id"] == "hit7", t


def test_a_hit_is_near_when_ours_changes_one_thing_of_it():
    live = [{"id": "v", "title": "What if a black hole passed by Earth?", "views": 5e6}]
    assert ROAD.near({"premise": "What if a black hole passed by the Moon?"}, live)["id"] == "v"
    assert not ROAD.near({"premise": "What if your shoes could talk?"}, live)
    assert not ROAD.near({"premise": "What if a black hole passed by Earth?"}, live)                      # the same film again is no topic of ours


def test_a_hit_over_a_million_comes_before_a_small_channels_in_the_first_five(monkeypatch):
    bench(3, near=(1, 2)); core.store().update("Small_Watch", "id", "w1", {"views": 90_000}); assert SH.pick_topic(None, NOW, "D")["bench_id"] == "B2"
    core.store().update("Premise_Bench", "bench_id", "B2", {"status": "USED"}); assert SH.pick_topic(None, NOW, "D")["bench_id"] == "B1"      # none over a million left: a small channel's hit, before a topic without one
    core.store().update("Premise_Bench", "bench_id", "B1", {"status": "USED"}); assert SH.pick_topic(None, NOW, "D")["bench_id"] == "B0"


def test_a_second_of_one_family_in_five_comes_last_and_never_waits(monkeypatch):
    bench(14, near=(0, 1, 12)); made(1, FAMS[0], days=1); t = SH.pick_topic(None, NOW, "D"); assert t["bench_id"] == "B1", t      # B0 and B12 share the family of the last Short
    for r in core.store().rows("Premise_Bench"):
        if r["bench_id"].startswith("B") and r["bench_id"] not in ("B0", "B12"): core.store().update("Premise_Bench", "bench_id", r["bench_id"], {"status": "USED"})
    assert SH.pick_topic(None, NOW, "D")["bench_id"] in ("B0", "B12")                                      # nothing else is left: it is told the same day


def test_the_cell_brings_the_old_pick_back(setting):
    setting("TOPIC_ROAD_ON", "FALSE"); bench(3); assert SH.pick_topic(None, NOW, "D")["bench_id"] == "B0"


SLATE = [{"id": "1-thundercloud", "premise": "What if you parachuted into a thundercloud?", "title": "T1"}, {"id": "2-space-leak", "premise": "What if you started to drown in space?", "title": "T2"}]


def _slate(monkeypatch, views):
    monkeypatch.setattr(SH, "launch_slate", lambda path=None: [dict(r) for r in SLATE]); monkeypatch.setattr(SH, "slate_issues", lambda r: [])
    monkeypatch.setattr(ROAD, "read", lambda ids: {v: {"id": v, "title": "", "views": views[v], "published": core.iso(NOW - dt.timedelta(days=20))} for v in ids if v in views})


def test_a_slate_topic_without_a_near_hit_is_replaced_and_not_burnt(monkeypatch):
    first, second = (ROAD.SLATE[r["id"]]["near"] for r in SLATE)
    _slate(monkeypatch, {second: 3_200_000}); assert SH.pick_topic(None, NOW, "D")["slate_id"] == "2-space-leak"
    _slate(monkeypatch, {first: 2_100_000, second: 3_200_000}); assert SH.pick_topic(None, NOW, "D")["slate_id"] == "1-thundercloud"      # still open: it comes when its hit is live
    _slate(monkeypatch, {}); bench(2, near=(1,)); assert SH.pick_topic(None, NOW, "D")["bench_id"] == "B1"                                # none: the bench tells the Short
    _slate(monkeypatch, {}); assert SH._slate_topic("D", road=False)["slate_id"] == "1-thundercloud"                                     # the trial of a pause is no launch


def test_the_slates_five_are_never_refused_for_the_age_of_their_hit_and_the_judge_still_reads_them(monkeypatch):
    """The desk, 23 Dec 2026: the five were judged one by one before; the 60 days are for NEW topics. A proven judge still has its say, and a hit that is gone or was never big is no hit."""
    old = lambda views: monkeypatch.setattr(ROAD, "read", lambda ids: {v: {"id": v, "title": "", "views": views, "published": core.iso(NOW - dt.timedelta(days=700))} for v in ids})
    old(2_100_000); assert len(ROAD.SLATE) == 5 and [ROAD.slate_ok({"id": i, "premise": p}, NOW) for i, p in zip(ROAD.SLATE, "vwxyz")] == [(True, "")] * 5
    old(40_000); assert not ROAD.slate_ok(SLATE[0], NOW)[0]
    old(2_100_000); monkeypatch.setattr(ROAD, "holds", lambda: True); monkeypatch.setattr(TPG, "judge", lambda *a, **k: ("no", "2 of 10")); ok, why = ROAD.slate_ok(SLATE[0], NOW); assert not ok and "the topic judge" in why


def test_one_exam_and_its_pass_puts_the_judge_in_force(monkeypatch):
    v = TPG.version(); from whatifs import governor as G; monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); assert not ROAD.holds()
    row = TPG.calibrate(); assert row["status"] == "pass" and TPG._ev(row)["version"] == v == TPG.version() and ROAD.holds()
    assert [r["feature"] for r in core.store().rows("Feature_Ledger") if r["stage"] == TPG.STAGE] == [TPG.CALIBRATED]                     # one row: no second exam behind it


def test_its_first_proof_starts_once(monkeypatch, setting):
    from whatifs import publicdoor as PD, governor as G, filmjudge as FJ
    setting("TOPIC_EXAM_OK", "TRUE")      # his yes to its price is there (tests/test_exam_asks_him_23dec.py: without it nothing starts)
    n = []; monkeypatch.setattr(TPG, "calibrate", lambda *a, **k: n.append(1) or core.store().append("Feature_Ledger", [{"ts": core.iso(NOW), "episode_id": TPG.CALIB_ID, "stage": TPG.STAGE, "feature": TPG.CALIBRATED, "status": "fail", "evidence": "{}"}]))
    monkeypatch.setattr(PD, "judge_ready", lambda f=None: (False, "")); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); ROAD.first_proof(); assert not n      # the film judge comes first
    monkeypatch.setattr(PD, "judge_ready", lambda f=None: (True, "")); setting("PAUSED", "TRUE"); ROAD.first_proof(); assert not n
    setting("PAUSED", "FALSE"); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (False, "no room")); ROAD.first_proof(); assert not n
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(FJ, "run_bound", lambda: TPG.EXAM_MOST_INR - 1)
    ROAD.first_proof(); assert not n                                                                                                       # the month's room is under the exam's most: it waits, and no row is written
    monkeypatch.setattr(FJ, "run_bound", lambda: 600.0)
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); ROAD.first_proof(); ROAD.first_proof(); assert n == [1]                                            # a row, whatever it says: never again by itself


def test_a_full_bench_without_a_near_hit_is_refilled_with_the_live_hits_first(monkeypatch):
    """Without this a bench of twelve far topics would stop every Short for good: the refill (COLD_REFILL_DAYS, its own money door) is owed, and it is told the hits to answer."""
    bench(12); monkeypatch.setattr(PRM, "now_utc", lambda: NOW); have = PRM.bench_rows(mark_stale=False); assert not PRM._cold_owed(have)      # no live hit anywhere: nothing to ask for
    core.store().append("Demand_Signals", [{"ts": core.iso(NOW), "video_id": "small", "title": "A small one", "views": 90_000, "multiple": 40, "published": core.iso(NOW - dt.timedelta(days=4))},
                                           {"ts": core.iso(NOW), "video_id": "big", "title": "A big one", "views": 4_000_000, "multiple": 5, "published": core.iso(NOW - dt.timedelta(days=30))}])
    assert PRM._cold_fresh() == {"big"} and PRM._cold_owed(have); txt = PRM._demand_text(); assert txt.index('"big"') < txt.index('"small"')
    core.set_setting("COLD_REFILL_AT", core.iso(NOW - dt.timedelta(days=2))); assert not PRM._cold_owed(have)                                       # every third day at most
    core.set_setting("COLD_REFILL_AT", ""); near = [{"premise": "What if x", "demand_json": json.dumps({"video_id": "big"})}]; assert PRM._cold_owed(have + near * 2) and not PRM._cold_owed(have + near * 3)      # three wait
    monkeypatch.setattr(ROAD, "holds", lambda: True); assert PRM._cold_fresh() == set()                                                             # a proven judge needs no hit


def test_what_the_refill_keeps_answers_a_live_hit_first(monkeypatch):
    core.store().append("Demand_Signals", [{"ts": core.iso(NOW), "video_id": "big", "title": "A big one", "views": 4_000_000, "multiple": 5, "published": core.iso(NOW - dt.timedelta(days=30))}])
    far = [{"premise": f"What if far{i}", "headline": "h", "family": "", "ptype": "body", "demand": {}, "combined": 9} for i in range(12)]; hit = {"premise": "What if near", "headline": "h", "family": "", "ptype": "body", "demand": {"video_id": "big"}, "combined": 8}
    monkeypatch.setattr(PRM, "_bench_make", lambda want, ep, **k: (far + [hit], far + [hit])); from whatifs import manage as MG; monkeypatch.setattr(MG, "paused", lambda: False)
    assert PRM.refill_bench(force=True) and "What if near" in [r["premise"] for r in core.store().rows("Premise_Bench")]
