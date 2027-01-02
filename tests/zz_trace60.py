"""January of the 60-day play, day by day: every Short, every no of the money door with its figures."""
import json, pytest
from whatifs import core, governor as G, comicfilm as CF, shorts2 as SH
from tests.test_ahead_60days_1jan import *      # noqa: F401,F403
from tests import test_ahead_60days_1jan as T60

@pytest.mark.parametrize("way", ["as it is", "pace down", "asks 6"])
def test_trace(monkeypatch, setting, way):
    monkeypatch.setattr(T60, "END", T("2027-02-02 18:30"))
    if way == "pace down": monkeypatch.setattr(G, "_pace_left", lambda now, d: max(1, CF.week_most(now) * d // 7))
    if way == "asks 6": monkeypatch.setattr(G, "SHORT_ASKS_INR", 6.0)
    p = T60.Play(monkeypatch, setting, lost=("P06",)); real = SH._budget_ok; out = []
    def door(est, now=None, free=False):
        ok, why = real(est, now, free)
        if not ok: out.append(f"NO {now.astimezone(IST):%d %H:%M} {why} | kept {G.long_kept(now)} made {G.long_videos_this_month(now)} price {G.long_price():.0f} pace {CF.week_most(now)} reserve {G.reserve_left_inr(now):.0f} ahead {G.paid_ahead_inr(G.long_kept(now), now):.0f} begun {bool(G.begun_next(now))}")
        return ok, why
    monkeypatch.setattr(SH, "_budget_ok", door); p.run()
    print("WAY", way, json.dumps(p.told(), default=str))
    for x in out: print("WAY", way, x)
    print("WAY", way, "SHORTS", [(f, f"{t.astimezone(IST):%d%b}") for f, t in p.shorts])
    print("WAY", way, "JOBS", " ".join(f"{t.astimezone(IST):%d.%H}{w[0]}" for t, w in p.jobs))
    print("WAY", way, "SLOTS", [(f, f"{t.astimezone(IST):%d%b}") for t, f in sorted(p.slots)])
