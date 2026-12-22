"""FOREVER 5 (22 Dec 2026, the audit's A6): no what-if topic is left for a Short = ONE refill of the topics at once, inside the Short's own money door; the
Short goes on with a new topic. When nothing comes the alarm of silence names it. Fake mode, no key, no network."""
import datetime as dt
import pytest
from tests.test_s1d_clips import _d_run
from whatifs import core, premise as PRM, shorts2 as SH, silence as SIL

NOW = dt.datetime(2027, 2, 10, 6, 0, tzinfo=dt.timezone.utc)
NEW = "What if every river on Earth ran backwards for one day?"


@pytest.fixture
def empty(monkeypatch, tmp_path, setting):
    """A running channel whose topics are all used; `made` = the refills asked; the maker of premises answers `bed["brings"]`."""
    real = SH.pick_topic; _d_run(monkeypatch, tmp_path, setting); monkeypatch.setattr(SH, "pick_topic", real); monkeypatch.setattr(SH, "_slate_topic", lambda fmt=None: None)
    setting("BENCH_EMPTY_REFILL_ON", "TRUE"); setting("PAUSED", "FALSE"); setting("SHORT_VOICE_D", "voice_el_v4|George")
    bed = {"made": [], "brings": [{"premise": NEW, "combined": 8.4, "claude": 8, "gemini": 9, "family": "F01"}], "wrote": []}
    for i in range(14): PRM.safe_append("Premise_Bench", [{"bench_id": f"PB{i}", "status": "READY", "premise": f"What if old idea {i} came true?", "added": core.iso(NOW), "combined": 8, "src": ""}])
    monkeypatch.setattr(SH, "_spent_premises", lambda: ({f"what if old idea {i} came true?" for i in range(14)}, set()))
    monkeypatch.setattr(PRM, "_bench_make", lambda want, episode, **k: (bed["made"].append(want), (bed["brings"], bed["brings"]))[1])
    monkeypatch.setattr(PRM, "_bench_row", lambda c, src: {"bench_id": "PBN" + str(len(bed["made"])), "status": "READY", "premise": c["premise"], "added": core.iso(NOW), "combined": 8.4, "src": ""})
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (bed.setdefault("asked", []).append(est), (bed.get("money", True), "Rs 10 left after this"))[1])
    def write(topic, *a, **k): bed["wrote"].append(topic["premise"]); raise RuntimeError("the test ends here")
    monkeypatch.setattr(SH, "write", write); return bed

def _go(now=NOW, n=1): return SH.run(force=True, publish=False, now=now, episode_id=f"SHT{n}")


def test_the_job_refills_once_and_the_short_goes_on(empty):
    """Fourteen rows wait on the bench, every one used: the old refill counted them and did nothing."""
    assert PRM.refill_bench() == 0 and empty["made"] == [], "the daily refill sees a full bench"
    _go(); assert len(empty["made"]) == 1 and empty["wrote"] == [NEW], empty
    assert empty["asked"][0] == pytest.approx(SH.est_inr("D") + core.S("PREMISE_BENCH_EST_INR", float)), "the refill AND the Short must fit before anything is paid"


def test_nothing_comes_is_no_topic_and_not_asked_again_for_a_week(empty):
    empty["brings"] = []
    r = _go(); assert r["skipped"] == "no topic" and "refill" in r["why"], r
    for d in (0.02, 1, 6): assert _go(NOW + dt.timedelta(days=d))["skipped"] == "no topic"
    assert len(empty["made"]) == 1
    _go(NOW + dt.timedelta(days=7.1)); assert len(empty["made"]) == 2
    SIL.note_stop(r, NOW); assert "no topic" in core.S("SILENCE_STOP") and "what-if topic" in SIL.STOPS["no topic"][0]


@pytest.mark.parametrize("what", ["money", "paused", "off", "bench_off"])
def test_no_refill_is_paid_when_it_may_not_or_cannot_help(empty, setting, monkeypatch, what):
    if what == "money": empty["money"] = False
    if what == "paused": setting("PAUSED", "TRUE")
    if what == "off": setting("BENCH_EMPTY_REFILL_ON", "FALSE")
    if what == "bench_off": setting("PREMISE_BENCH_ON", "FALSE")
    r = _go(); assert r["skipped"] == "no topic" and empty["made"] == [] and not core.S("BENCH_EMPTY_REFILL_AT"), r
    if what == "money": assert "Rs 10 left" in r["why"]


def test_a_topic_on_the_bench_asks_no_refill(empty):
    PRM.safe_append("Premise_Bench", [{"bench_id": "PBX", "status": "READY", "premise": "What if the sea froze tonight?", "added": core.iso(NOW), "combined": 9, "src": ""}])
    _go(); assert empty["made"] == [] and empty["wrote"] == ["What if the sea froze tonight?"]


def test_a_refill_that_breaks_never_breaks_the_job(empty, monkeypatch):
    def boom(*a, **k): raise RuntimeError("the maker fell over")
    monkeypatch.setattr(PRM, "_bench_make", boom); assert _go()["skipped"] == "no topic"
