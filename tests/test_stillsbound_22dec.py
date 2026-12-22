"""Desk, 22 Dec 2026 (TOPS_BRIEF point 4; the owner's yes of that day): THE STILLS PROOF MAY COST AT MOST RS 100 (was 55). At $1.50 / $7.50 a million - a newer model's price, and from
1 January the price of the one in use - its 18 looks and the worst one more need Rs 96.40, so at Rs 55 no proof of the look could be made at all and no Short with it. Offline, no money."""
import json
import pytest
from whatifs import core, manage as MG, publicdoor as DOOR, stillsproof as SPF
from tests.test_job55_own_pair import JAN, _cell, _films, _run
from tests.test_models_22dec import FLASH, HELIUM, PRO
from tests.test_reproof import _drift_on, _gone, desk, world      # noqa: F401 (fixtures)


def _sheet(value, **stamps):
    for k in ("STILLSCAP_FLIPS_DONE", "STILLSCAP51_DONE", "STILLSCAP55_DONE", "STILLSCAP100_DONE"): core.set_setting(k, stamps.get(k, "stamped"))
    core.set_setting("STILLS_PROOF_MOST_INR", value)


def test_the_bound_is_100_and_nothing_else_was_raised():
    from whatifs import filmjudge as FJ
    assert core.DEFAULTS["STILLS_PROOF_MOST_INR"][0] == "100" and core.DEFAULTS["STILLSCAP100_DONE"][0] == ""
    assert FJ.CALIB_MOST_INR == 600 and core.DEFAULTS["TEXT_CANARY_CAP_INR"][0] == "150" and core.DEFAULTS["TEXT_CANARY_MONTH_INR"][0] == "300"


def test_his_live_bound_moves_once_from_55_to_100_and_a_typed_figure_is_left(monkeypatch):
    _sheet("55", STILLSCAP100_DONE=""); assert SPF.bounds_up(core.store()) == ["STILLS_PROOF_MOST_INR"] and _cell("STILLS_PROOF_MOST_INR") == "100" and _cell("STILLSCAP100_DONE").strip()
    core.set_setting("STILLS_PROOF_MOST_INR", "55"); assert SPF.bounds_up(core.store()) == [] and _cell("STILLS_PROOF_MOST_INR") == "55"      # he set it back: never twice
    said = []; monkeypatch.setattr(SPF, "log", lambda m, level="INFO", *a, **k: said.append((level, m, k.get("public"))))
    _sheet("45", STILLSCAP100_DONE=""); assert SPF.bounds_up(core.store()) == [] and _cell("STILLS_PROOF_MOST_INR") == "45"
    assert any(lv == "WARN" and "'45'" in m and p and "45" not in p for lv, m, p in said), said
    said.clear(); _sheet("100", STILLSCAP100_DONE=""); assert SPF.bounds_up(core.store()) == [] and _cell("STILLS_PROOF_MOST_INR") == "100" and not said
    _sheet("51", STILLSCAP55_DONE="", STILLSCAP100_DONE=""); SPF.bounds_up(core.store()); assert _cell("STILLS_PROOF_MOST_INR") == "100"      # a Sheet no run has met since JOB 52
    _sheet("100", STILLSCAP_FLIPS_DONE="", STILLSCAP51_DONE="", STILLSCAP55_DONE="", STILLSCAP100_DONE="")                                  # a new Sheet: the old moves run first and end here too
    assert SPF.bounds_up(core.store()) == [] and not _cell("STILLSCAP100_DONE")                                                             # the tick comes first: it waits for them
    MG.stillscap_upgrade(core.store()); MG.stillscap51_upgrade(core.store()); SPF.bounds_up(core.store()); assert _cell("STILLS_PROOF_MOST_INR") == "100"


def test_it_moves_wherever_the_cell_is_read_not_in_the_run_alone(desk, monkeypatch):
    """The pipeline asks the bound BEFORE it starts the run (reproof.fits): moved in the run alone, a cell at 55 would keep that run from ever starting."""
    src = open(MG.__file__, encoding="utf-8").read(); assert src.count("SPF.bounds_up(st)") == src.count("try: stillscap51_upgrade(st)") == 2      # the daily pass and the setup
    _sheet("55", STILLSCAP100_DONE=""); _gone(desk, monkeypatch, [PRO, HELIUM], dead=(FLASH,), role="gem_flash"); assert not DOOR.stills_proven()[0]
    desk.tick(); assert desk.sent == [("calibrate.yml", {"form": "D", "mode": "stills", "model": HELIUM})] and _cell("STILLS_PROOF_MOST_INR") == "100", desk.sent      # RED: a card instead - "costs more than its limit of Rs 55"
    _sheet("55"); assert not desk.RP.fits("gem_flash", HELIUM, core.S("STILLS_PROOF_MOST_INR", float))                                     # his own 55 is his: such a proof is not started


def test_at_the_price_of_january_the_proof_runs_whole_and_still_stops_at_its_bound(monkeypatch, tmp_path):
    """$1.50 / $7.50 a million: today's Flash from 1 January, Helium today."""
    _sheet("55", STILLSCAP100_DONE=""); row, seen = _run(monkeypatch, tmp_path, {}, now=JAN, cost=SPF.look_inr); ev = json.loads(row["evidence"])
    assert row["status"] == "pass" and len(seen) == 18 and ev["rupees"] == pytest.approx(74.57, abs=0.2) and core.S("STILLS_PROOF_MOST_INR", float) == 100.0, row      # RED: "over the bound of Rs 55", no look
    srcs = {f: s for f, (_r, s) in _films().items()}; assert SPF.size(srcs, 100.0) == {"looks": 18, "priced": 74.57, "spare": 21.83} and SPF.size(srcs, 96.0) is None
    for i, bill in enumerate((SPF.worst_inr, lambda s: 1.15 * SPF.look_inr(s), lambda s: 1.25 * SPF.look_inr(s), lambda s: SPF.worst_inr(s) if isinstance(s, list) else SPF.look_inr(s))):
        row, seen = _run(monkeypatch, tmp_path, {}, now=JAN, cost=bill); assert json.loads(row["evidence"])["rupees"] <= 100.0, (i, row, len(seen))
    row, seen = _run(monkeypatch, tmp_path, {}, now=JAN, cost=lambda s: 1.6 * SPF.look_inr(s)); assert row["status"] == "fail" and len(seen) == 3 and "the measured price of 3 looks" in json.loads(row["evidence"])["why"], row
    last = [s for s in srcs.values()][-1]; k = next(k / 100 for k in range(100, 134) if 74.57 * k / 100 - SPF.look_inr(last) * k / 100 + SPF.worst_inr(last) > 100.0)      # dear enough that ONE more look could pass Rs 100, and no more
    row, seen = _run(monkeypatch, tmp_path, {}, now=JAN, cost=lambda s: k * SPF.look_inr(s)); ev = json.loads(row["evidence"])
    assert row["status"] == "fail" and len(seen) < 18 and "the most one more look can cost would take the run past Rs 100" in ev["why"] and ev["rupees"] <= 100.0, (k, row, len(seen))
    row, seen = _run(monkeypatch, tmp_path, {}, now=JAN, room=96.0); assert row["status"] == "fail" and seen == [] and "under the run's bound" in json.loads(row["evidence"])["why"], row      # the month's room must hold the whole set (Rs 96.40) ...
    row, seen = _run(monkeypatch, tmp_path, {}, now=JAN, room=99.0, cost=lambda s: 1.25 * SPF.look_inr(s)); assert seen and json.loads(row["evidence"])["rupees"] <= 99.0, row      # ... and with less than the limit it is held to the room (G3: the models branch's rule)


def test_the_bound_is_no_word_of_the_proof():
    v = SPF.version(); _sheet("55"); assert SPF.version() == v; _sheet("100"); assert SPF.version() == v
