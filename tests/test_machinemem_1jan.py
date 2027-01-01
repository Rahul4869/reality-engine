"""THE FILM MACHINE ASKS FOR NO MORE MEMORY THAN ITS STARTS REALLY HELD (1 Jan 2027, cell FREE_MOTION_MEM, written by the code): all of it until three starts have said it, and again for a month after one broke with less. No key, no network, no machine."""
import json

import pytest

from tests.test_free_takes import _clip, free      # noqa: F401 - a fixture
from tests.test_freemotion import _starts, cloud      # noqa: F401 - a fixture
from whatifs import cloud_motion as CM, core, freemotion as FM


@pytest.fixture(autouse=True)
def whole():
    yield; CM.set_mem(CM.MEM_FULL)


def said(ram, clips=12, **k): return {"starts": 1, "why": "", "mem": {"ram": ram}, "takes": [{}] * clips, **k}


def test_less_is_asked_for_only_once_three_starts_have_said_what_they_held(setting):
    setting("FREE_MOTION_MEM", ""); assert FM.mem_gib() == 192
    for ram, clips, gib in ((38.0, 12, 192), (300.0, 5, 192), (41.2, 12, 192), (35.0, 12, 48)): FM._mem_seen(said(ram, clips), 192); assert FM.mem_gib() == gib      # one of few clips held too little to go by
    FM._mem_seen(said(44.0), 48); assert FM.mem_gib() == 56; FM._mem_seen(said(180.0), 56); assert FM.mem_gib() == 192      # never more than before
    setting("FREE_MOTION_MEM", ""); [FM._mem_seen(said(41.2), 192, first=not k) for k in range(5)]; assert FM.mem_gib() == 192      # five orders of one start are one start
    for broken in ("x", "[]", json.dumps({"most": "much", "n": 9}), json.dumps({"most": 0, "n": 9})): setting("FREE_MOTION_MEM", broken); assert FM.mem_gib() == 192


@pytest.mark.parametrize("why", ["crash", "restart"])
def test_one_that_broke_with_less_gives_the_month_all_of_it_back(setting, monkeypatch, why):
    setting("FREE_MOTION_MEM", json.dumps({"most": 41.2, "n": 3})); FM._mem_seen({"starts": 0, "why": why}, 48); assert FM.mem_gib() == 48      # no machine came at all
    FM._mem_seen({"starts": 1, "why": "stop"}, 48); FM._mem_seen({"starts": 1, "why": why}, 192); assert FM.mem_gib() == 48      # not its memory
    FM._mem_seen({"starts": 1, "why": why}, 48); assert FM.mem_gib() == 192; now = FM.month(); monkeypatch.setattr(FM, "month", lambda: "2099-01" if now != "2099-01" else "2099-02"); assert FM.mem_gib() == 48


def test_the_machine_gets_it_and_every_count_goes_by_it(free, setting, tmp_path):      # noqa: F811
    free.on(meter=1.0); most = {}
    for ep, cell in (("SHFULL", ""), ("SHLESS", json.dumps({"most": 41.2, "n": 3}))):
        setting("FREE_MOTION_MEM", cell); assert sorted(FM.takes("clip", [_clip(tmp_path, k, tries=1, looked=True) for k in "ab"], ep, film=4.0)) == ["a", "b"]; most[ep] = float(next(r for r in core.store().rows(FM.TAB) if r["ep"] == ep)["usd_most"])
    assert [x["memory"] for x in _starts(free)] == [[192 * 512, 192 * 1024], [48 * 512, 48 * 1024]] and CM.RATE == CM.rate_of(48) and most["SHLESS"] == pytest.approx(most["SHFULL"] * CM.rate_of(48) / CM.rate_of(192), abs=.002)      # what it may hold at most is what is counted: never under the bill
