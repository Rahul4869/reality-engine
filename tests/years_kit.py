"""The YEARS tests' own small life: his Sheet as it stands with form D alone, before or after his Rs 20,000 tap, on a planted day (2027, 2028, 2029).
Offline, made-up rows, nothing is bought. Used by tests/test_years_*.py."""
import datetime as dt, json
import time_machine
from whatifs import allin as AI, core, governor as G
from whatifs.org import finance as FIN
from tests.test_s1z_fit import _his

DAYS = ("2027-02-01", "2027-07-01", "2027-12-31", "2028-02-29", "2029-05-14")      # the brief's planted clocks: a year has no other clock here


def T(s): return dt.datetime.strptime(s if len(s) > 10 else s + " 12:00", "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
def z(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
def month_before(t): return (t.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")


class Year:
    """His Sheet, a money state and a clock. at(day) moves the clock; every cached reading is forgotten, as a new job finds it."""
    def __init__(self, setting, mp): self.setting, self.mp, self._tm, self.n = setting, mp, None, 0
    def fresh(self): G._SHARE.clear(); G._YMEMO.clear(); FIN.forget(); core._base["v"] = None; core._settings_cache = None
    def at(self, day):
        self.stop(); self._tm = time_machine.travel(T(day), tick=False); self._tm.start(); self.fresh(); return T(day)
    def stop(self):
        if self._tm is not None: self._tm.stop(); self._tm = None
    def tapped(self):
        for k, v in AI.cells(True): self.setting(k, v)
        self.setting("MONTH_CAP_OVERRIDES", "2026-12=15203"); self.setting("BUDGET_ALL_TAP_AT", "2026-12-26T06:00:00Z"); self.fresh()
    def earned(self, month, inr, source="typed by hand"): core.store().append("Revenue_Log", [{"month": month, "source": source, "inr_received": str(inr), "note": ""}])
    def plan(self):
        """What the month plans: the counts, the cap, the line of the clip market, a Short's price and its clips."""
        self.fresh(); p = G.plan_parts()
        return {"mode": G.budget_mode(), "cap": G.cap_inr(), "long": G.max_long_videos(), "n_long": p["n_long"], "n_short": p["n_short"], "line": round(p["line"], 5),
                "short_inr": round(G.short_inr(), 1), "clips": G.motion_clips()}
    def cost(self, ep, inr, when=None, item="image", provider="fal"):
        core.store().append("Cost_Log", [{"ts": z(when or core.now_utc()), "episode_id": ep, "item": item, "provider": provider, "units": 1, "inr": str(inr), "basis": "measured"}]); self.fresh()
    def cards(self): return [r for r in core.store().rows("Owner_Actions") if r.get("status") in ("OPEN", "QUEUED", "SENT")]


def make(setting, monkeypatch):
    _his(setting, monkeypatch); setting("PAUSED", "FALSE"); setting("STRATEGY_ON", "TRUE"); setting("LADDER_ON", "TRUE")
    from whatifs import publicdoor as PD
    monkeypatch.setattr(PD, "LEGACY", False)
    return Year(setting, monkeypatch)
