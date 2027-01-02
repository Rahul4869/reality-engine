"""RECHECK C: my own walk of a January of 25 films and of 9 through the real start, begin, calendar and release rules (stand-ins of test_job118_walk). Fake mode."""
import collections, datetime as dt, json

import pytest
import time_machine

from whatifs import comicfilm as CF, core, release as REL, scenecut as SC, setfilm as SF
from whatifs.manage import ET
from whatifs.notify import IST
from tests import test_job118_walk as W

UTC, H = dt.timezone.utc, dt.timedelta(hours=1)
START, END = dt.datetime(2027, 1, 2, tzinfo=UTC), dt.datetime(2027, 2, 1, tzinfo=UTC)
SHIPPED = ("PUBLIC_GAP_H", "LONG_SHORT_GAP_H", "SHORT_DAY_H", "SHORTS_DAY_MOST", "SCENE_SHORTS", "SCENE_AFTER_D", "COMIC_WEEK_FIRST", "COMIC_WEEK_THEN", "COMIC_OPEN_MOST", "COMIC_LINE")
NINE = dict({k: core.DEFAULTS[k][0] for k in SHIPPED}, COMIC_ON="TRUE", STORY_ON="TRUE", SCENE_ON="TRUE", COMIC_FILMS_MONTH="9", SCENE_SHORTS_MONTH="75", SHORTS_BESIDE_LONG="75", BUDGET_CEILING_INR="500000", COMIC_LINE="0", MOVERS="own")


def walk(monkeypatch, setting, tmp_path, cells, work=12, wait=6):
    seen = {"finished": []}; W.stand_ins(monkeypatch, tmp_path, work, wait, seen)
    for k, v in cells.items(): setting(k, v)
    core.store().append("Stories", [{"ts": core.iso(START - (99 - k) * H), "kind": "comicidea", "id": f"idea-{k:02d}", "json": json.dumps({"title": f"Film {k}", "wish": "a kettle that flies", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return", "state": "waiting"})} for k in range(60)])
    posted, held, lay = [], collections.defaultdict(set), {}
    with time_machine.travel(START, tick=False) as clock:
        now = START
        while now < END:
            clock.move_to(now)
            if SF.start(now): SF.run(now)
            done = {r["id"] for _t, r in posted}
            waiting = [r for r in core.store().rows("Specials") if r.get("kind") == "short" and r["id"] not in done]
            ready = [r["id"] for r in waiting if not SC.post_wait(r, now)]
            if ready: lay.setdefault(now.astimezone(IST).date(), ready[0])
            W.release(now, waiting, posted, held)
            now += H
    longs = sorted(t for t in (core.parse_iso(x) for x in CF.hours().values()) if t and t < END)
    return longs, sorted(t for t, _r in posted), lay


def faults(cells, longs, shorts, lay):
    """Every pair closer than the cells say, and every India day with no post although a Short lay ready in it."""
    lg, gap = float(cells["LONG_SHORT_GAP_H"]), min(REL.SCENE_GAP_H, max(float(cells["PUBLIC_GAP_H"]), float(cells["SHORT_DAY_H"])))      # while more than one waits, two of different films stand SCENE_GAP_H apart
    close = [("long-Short", l.isoformat(), s.isoformat()) for l in longs for s in shorts if abs((l - s).total_seconds()) < lg * 3600]
    close += [("Short-Short", a.isoformat(), b.isoformat()) for a, b in zip(shorts, shorts[1:]) if (b - a).total_seconds() < gap * 3600]
    close += [("two long films on one day", str(d)) for d, n in collections.Counter(t.astimezone(ET).date() for t in longs).items() if n > 1]
    close += [("Shorts of one day", str(d), n) for d, n in collections.Counter(t.astimezone(IST).date() for t in shorts).items() if n > int(cells["SHORTS_DAY_MOST"])]
    out_days = {t.astimezone(IST).date() for t in longs + shorts}
    empty = [str(d) for d in sorted(lay) if d not in out_days and d < END.date()]
    return close, empty


@pytest.mark.parametrize("name,cells,films,shorts_least", [("25", dict(W.CELLS, MOVERS="own"), 25, 60), ("9", NINE, 9, 20)])
def test_a_january_walked(monkeypatch, setting, tmp_path, name, cells, films, shorts_least):
    longs, shorts, lay = walk(monkeypatch, setting, tmp_path, cells)
    close, empty = faults(cells, longs, shorts, lay)
    print(f"\nMONTH {name}: {len(longs)} long films, {len(shorts)} Shorts, closer than the cells: {close[:6]} ({len(close)}), empty days with a Short ready: {empty}")
    assert len(longs) >= films and len(shorts) >= shorts_least, (len(longs), len(shorts))
    assert not close, close[:6]
    assert not empty, empty
