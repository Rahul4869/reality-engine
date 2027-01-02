"""SIXTY DAYS WITHOUT A RUPEE (1 Jan 2027): January and February played through the REAL pace, money and publishing doors (comicfilm.run, begin, room, line_ahead, publish_slot, facts, governor); only the making itself is a clock and a bill.
The figures are the plan's own: a film about Rs 700 with its two Shorts, the first two dearer, a lost one Rs 300, 3 dollars of movement a film of which 30 a month are free, about 30 hours a film."""
import datetime as dt, json
import pytest
from whatifs import comicfilm as CF, comicidea as CI, core, costguard as CG, facts as F, governor as G, manage as MG, paintalive as PA, proof as PRF, publicdoor as DOOR, quietday as QD, scenecut as SC, setfilm as SF, shorts2 as SH, storyshort as ST, telling as TL, unwatched as UNW
from whatifs.org import finance as FIN
from tests.test_k23_month_money import ON
from tests.test_longmoney_26dec import T, at, pay

FX, IST, H, D = 117.9, dt.timezone(dt.timedelta(hours=5, minutes=30)), dt.timedelta(hours=1), dt.timedelta(days=1)
START, END, CREDIT_END = T("2027-01-01 16:30"), T("2027-03-01 18:30"), T("2027-01-10 06:26")
BILL, LOOKS = {"P00": 1290.0, "P01": 940.0}, 640.0      # the first two dearer; the rest Rs 700 with two Shorts of Rs 30
MOVE = {"P00": 6.0, "P01": 4.5}                         # dollars of movement; the rest 3
VOICE, DIRECT = 75.0, 69.0
WORLDS = ("sea", "sea", "war", "war", "moon", "home", "home", "past")


class Play:
    def __init__(self, monkeypatch, setting, lost=(), dead=(), february=640.0):
        self.now, self.lost, self.dead, self.february, self.usd, self.shorts, self.jobs, self.slots, self.line_h = [START], lost, dead, february, {}, [], [], [], 0.0; self.noes = {}
        for k, v in (*ON, ("PAINTED_ON", "TRUE"), ("PAINT_FLOW_ON", "TRUE"), ("TELLING_ON", "TRUE"), ("TELL_KINDS_ON", "TRUE"), ("COMIC_FILM_MAX_INR", "1500"), ("MONTH_CAP_OVERRIDES", "2027-01=14110,2027-02=12610"),
                     ("COMIC_FILMS_MONTH", "16"), ("COMIC_WEEK_FIRST", "4"), ("COMIC_WEEK_THEN", "4"), ("SHORTS_BESIDE_LONG", "28")): setting(k, v)
        at(monkeypatch, self.now); core._base["v"] = None; M = monkeypatch.setattr
        M(type(core.store()), "save", lambda s: None); steps, had = CG.paid_steps, {}      # sixty days in seconds: nothing is written to the disk, one price list is reckoned once
        M(CG, "paid_steps", lambda *a, **k: [dict(x) for x in had.setdefault(repr((a, sorted(k.items()))), None) or had.__setitem__(repr((a, sorted(k.items()))), steps(*a, **k)) or had[repr((a, sorted(k.items())))]])
        usual = G._usual_flow_inr(); M(G, "_usual_flow_inr", lambda: usual); M(CF, "make", self.make); M(CF, "send", self.send); M(CF, "_unsound", lambda now: ""); M(PRF, "make", lambda *a: None); M(MG, "_learned_hour", lambda: None); M(DOOR, "youtube_refuses", lambda: "")
        M(FIN, "wide_open", lambda now, lane="": now < CREDIT_END); M(SF, "start", lambda *a: True); M(CI, "weekly", lambda *a, **k: 0); M(QD, "_preprod", lambda *a: True); M(SH, "time_left_min", lambda: None)
        M(PA, "affordable", lambda: True); M(PA, "by_machine", lambda: True); M(PA, "stop_holds", lambda n, price: True); M(PA, "month_inr", lambda n: self.over(3.0 * n)); M(CF, "rest_inr", lambda p, after: 0.0)
        for k in range(45):
            d = {"id": f"P{k:02d}", "idea": f"i{k}", "title": f"Film {k}", "step": "ready", "jobs": 0, "rounds": 0, "plan": {"world": WORLDS[k % len(WORLDS)]}, "told_by": TL.mark(), "own_mend": True}
            core.store().append(ST.TAB, [{"ts": core.iso(START - 9 * D + k * H), "kind": CF.PAPER, "id": d["id"], "short_id": "", "json": json.dumps(d)}])
        self.posted("ONE", T("2027-01-01 15:00")); pay("ONE", 500.0, START - H); self.month_usd(3.5)      # film one, built and put up by the desk

    # --- the bill
    def month_usd(self, more=0.0): m = f"{self.now[0]:%Y-%m}"; self.usd[m] = self.usd.get(m, 0.0) + more; return self.usd[m]
    def over(self, usd): had = self.month_usd(); return (max(0.0, had + usd - 30.0) - max(0.0, had - 30.0)) * FX
    def go(self, h): self.now[0] += h * H
    def rest(self, p, why, h): p["after"] = core.iso(self.now[0] + h * H); raise CF.Waits(why)

    # --- the making: a clock and a bill
    def make(self, p, wd, now, have=None):
        fid = p["id"]; ahead = fid in CF._LINED; t0 = self.now[0]
        if ahead: assert CF.current() is None or CF.current()["id"] != fid
        try:
            if not p.get("v"): p["step"] = "voice"; self.go(.3); pay(fid, VOICE, self.now[0], provider="fal", item="tts"); p["v"] = 1; p["seconds"] = 600.0; CF._keep(p)
            CF._enough(p, "voiced")
            if not p.get("d"): self.go(.7); pay(fid, DIRECT if self.now[0] >= CREDIT_END else 0.0, self.now[0], provider="anthropic"); p["d"] = 1; CF._keep(p)
            CF._enough(p, "directed")
        finally:
            if ahead: self.line_h += (self.now[0] - t0) / H
        p["step"] = "pictures"
        while int(p.get("painted") or 0) < 3:      # half-price orders: three visits, three hours apart
            p["painted"] = int(p.get("painted") or 0) + 1; self.go(.5); left = (BILL.get(fid, LOOKS if self.now[0].month == 1 else self.february) - VOICE - DIRECT) / 3; pay(fid, left if fid not in self.lost else min(left, 52.0), self.now[0]); CF._keep(p); self.rest(p, "painted sheet orders out", 3)
        p["step"] = "scenes"
        while int(p.get("moved") or 0) < 5:
            self.go(1.2)
            if self.dead and self.dead[0] <= self.now[0] < self.dead[1]: self.rest(p, "its views do not move yet (the machine is away)", 20)
            p["moved"] = int(p.get("moved") or 0) + 1; usd = MOVE.get(fid, 3.0) / 5; inr = self.over(usd); self.month_usd(usd)
            if inr: pay(fid, inr, self.now[0], item="rented_machine")
            CF._keep(p)
            if fid in self.lost and p["moved"] == 2: raise CF.GiveWay("its pictures do not hold")
            self.rest(p, "its views do not move yet", 2)
        self.go(1.5); p["step"] = "check"; return {"id": fid, "sec": 600, "title": p["title"]}

    def send(self, row, private, now=None): slot = core.parse_iso(CF.publish_slot(self.now[0], row["id"])); self.slots.append((slot, row["id"])); self.posted(row["id"], slot); return {"status": "POSTED"}
    def posted(self, fid, when):
        core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "ts": core.iso(when), "yt_id": f"v{fid}", "status": "POSTED", "title": fid, "sec": 600}])
        if fid == "ONE": self.slots.append((when, fid))

    # --- the Shorts: two of each film, one a morning, made when no film job is due
    def short(self):
        n = {}; now = self.now[0]
        for fid, _t in self.shorts: n[fid] = n.get(fid, 0) + 1
        fid = next((f for t, f in self.slots if n.get(f, 0) < 2), None); days = {t.astimezone(IST).date() for _f, t in self.shorts}
        def no(why): k = f"{now.astimezone(IST):%m} {why}"; self.noes[k] = self.noes.get(k, 0) + 1; return False      # told where a count is missed: which rule held the Short
        if not fid: return no("no film without its two")
        if SH.made_this_month(now) >= G.shorts_plan(now): return no("the month's count is full")
        ok, why = SH._budget_ok(30.0, now)
        if not ok: return no("money: " + "".join("#" if c.isdigit() else c for c in why)[:90])
        out = next(t for t, f in self.slots if f == fid) + 8 * H; out = max(out, now + 3 * H).astimezone(IST); day = out.date() if (out.hour, out.minute) <= (4, 30) else out.date() + D
        while day in days: day += D
        when = dt.datetime(day.year, day.month, day.day, 4, 30, tzinfo=IST).astimezone(dt.timezone.utc)
        if when - now > 4 * D: return no("its morning is over four days away")
        self.go(1.0); sid = f"S{len(self.shorts):03d}"; pay(sid, 30.0, self.now[0]); self.shorts.append((fid, when))
        core.store().append("Specials", [{"id": sid, "kind": "short", "ts": core.iso(when), "made": core.iso(self.now[0]), "status": "POSTED", "sec": 30, "turns": ""}])
        st = SC._state(fid); st["made"].append({"ep": sid, "scene": len(st["made"]) + 1, "at": core.iso(self.now[0]), "lid": fid}); SC._keep(fid, st, self.now[0]); return True      # on record as the program writes it: else the money door keeps the first Short of every film made for ever

    # --- the clock
    def run(self):
        last, day, asked = None, None, None
        while self.now[0] < END:
            now = self.now[0]
            if day != now.date(): day = now.date(); core._base["v"] = None; G.keeps_write(); F._money(now)
            if not last or now - last >= SF.GAP_H * H:      # setfilm.start: one job at a time, two hours apart
                what = CF.due(now)
                if not what and (not asked or now - asked >= 3 * H):      # 2 Jan 2027: three hours after a Short was really ASKED for; the wait began anew every hour, so after one "not yet" and no film job none was asked for again (24 to 31 January). setfilm.due asks at every tick
                    what = "short" if self.short() else ""; asked = None if what else now
                what = what or ("line" if CF.line_due(now) else "")
                if what: last = now; self.jobs.append((now, what))
                if what == "film": CF.run(now)
                if what == "line": CF.line_ahead(now)
            self.now[0] = max(self.now[0], now + H)
        return self

    # --- what came out
    def films(self, m): return [(t.astimezone(IST), f) for t, f in sorted(self.slots) if t.astimezone(IST).month == m and t.astimezone(IST).year == 2027]
    def out(self, m): return len(self.films(m)), sum(1 for _f, t in self.shorts if t.astimezone(IST).month == m)
    def rupees(self, m): return sum(float(r["inr"]) for r in core.store().rows("Cost_Log") if str(r["ts"]).startswith(f"2027-{m:02d}"))
    def told(self): return {m: (*self.out(m), round(self.rupees(m)), [f"{t:%a%d}" for t, _f in self.films(m)]) for m in (1, 2)} | {"why no Short": self.noes}


def laws(p):
    """What holds on every day of every play."""
    world = {r["id"]: CF._world(json.loads(r["json"])) for r in ST.rows(CF.PAPER)}; seq = [world.get(f, "") for _t, f in sorted(p.slots)]
    assert not [k for k, (a, b) in enumerate(zip(seq, seq[1:])) if a and a == b], " ".join(f"{f}:{w}" for (_t, f), w in zip(sorted(p.slots), seq))      # no evening with a film of the world of the evening before
    days = [t.astimezone(IST).date() for t, _f in sorted(p.slots)]; assert len(days) == len(set(days)) and all((c - a).days >= 3 for a, c in zip(days, days[2:]))      # never two on one evening, at most two in three days
    assert {f"{t:%a}" for t, _f in p.films(2)} <= {"Tue", "Thu", "Sat", "Sun"} and all(18 <= t.hour <= 22 for t, _f in p.films(2))
    assert p.rupees(1) <= 14110 and p.rupees(2) <= 12610, p.told()
    for fid in [f for _t, f in p.slots if f != "ONE"]:      # what was bought ahead stands on its own film, once, under its own stop
        mine = [r for r in core.store().rows("Cost_Log") if r["episode_id"] == fid]; assert sum(1 for r in mine if r["provider"] == "fal") == 1 and sum(1 for r in mine if r["provider"] == "anthropic") == 1 and sum(float(r["inr"]) for r in mine) <= 1500


def free(): return sum(1 for r in core.store().rows("Cost_Log") if r["provider"] == "anthropic" and not float(r["inr"]))

def test_january_fifteen_february_sixteen_with_one_lost_film(monkeypatch, setting):
    p = Play(monkeypatch, setting, lost=("P06",), february=515.0).run(); laws(p)      # 515 + two Shorts = the plan's Rs 575 a film in February
    assert p.out(1)[0] == 15 and p.out(2)[0] == 16 and all(27 <= p.out(m)[1] <= 30 for m in (1, 2)), p.told()      # the long films to the number; of the Shorts never fewer than 27 (28 in January since the further Shorts pass one door)
    assert 13000 <= p.rupees(1) <= 13900 and 11000 <= p.rupees(2) <= 12100, p.told()
    assert [f"{t:%a}" for t, _f in p.films(2)] == ["Tue", "Thu", "Sat", "Sun"] * 4 and free() >= 10 and p.line_h > 20      # directed on the free credit: 6 without the line

def test_a_dead_machine_week_and_a_lost_film(monkeypatch, setting):
    p = Play(monkeypatch, setting, lost=("P06",), dead=(T("2027-01-13 00:00"), T("2027-01-20 00:00")), february=515.0).run(); laws(p); assert p.out(1)[0] == 14 and p.out(2)[0] == 16, p.told()

def test_a_february_film_as_dear_as_in_january_leaves_fourteen(monkeypatch, setting):
    p = Play(monkeypatch, setting, lost=("P06",)).run(); laws(p); assert p.out(2)[0] == 14, p.told()      # the month's money ends it, never the other way round
