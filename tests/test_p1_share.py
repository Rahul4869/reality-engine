"""P1 A - THE SHARE (22 Dec 2026): how many real clips a form-D Short gets from what the month's money still holds (governor.motion_share), fixed once a
Short; the long videos' kept money while no long video may start (governor.long_kept); January's 27 also needs the money. The count, the caps and
his cells are never touched, and no card asks him for money. Fake mode, made-up keys, nothing is bought."""
import datetime as dt, json, sys
import pytest
from whatifs import core, costguard as CG, governor as G, looks as LK, makeup as MU, notify as NT, publicdoor as PD, push as PU, shorts2 as SH
from whatifs.org import finance as FIN, shortseat as SEAT
from tests.test_s1z_fit import _his
from tests.test_tools_partb_money import _clock, _real_clock_after      # noqa: F401 - the planted clock is put back after each test


def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")


class Month:
    """His Sheet of 18 Dec with form D alone, long videos shut (as pull request 44 ships it), a clock and, when asked, a room and a long video's price typed by the test."""
    def __init__(self, setting, mp): self.setting, self.mp, self.now, self.n = setting, mp, None, 0
    def at(self, when): self.now = T(when); _clock(self.mp, self.now); self.fresh(); return self.now
    def fresh(self): getattr(G, "_SHARE", {}).clear(); G._YMEMO.clear(); FIN.forget(); core._base["v"] = None      # as a new job reads it
    def room(self, inr, full=1108.0): self.box = {"room": float(inr)}; self.mp.setattr(G, "production_room_inr", lambda: self.box["room"]); self.mp.setattr(G, "full_episode_inr", lambda *a, **k: float(full))
    def made(self, n=1, when=None, inr=0.0):
        t = when or self.now
        for _ in range(n):
            self.n += 1; ep = f"SHP1{self.n:04d}"
            core.store().append("Specials", [{"kind": "short", "id": ep, "format": "D", "ts": _iso(t), "status": "POSTED", "made": _iso(t)}])
            if inr: core.store().append("Cost_Log", [{"ts": _iso(t), "episode_id": ep, "item": "image", "provider": "fal", "units": 1, "inr": round(inr, 2), "basis": "measured"}])
        FIN.forget(); core._base["v"] = None
    def told(self, *kinds): return [r["text"] for r in core.store().rows("Owner_Actions") if r.get("kind") in kinds]


@pytest.fixture
def month(setting, monkeypatch):
    _his(setting, monkeypatch); setting("PAUSED", "FALSE"); setting("PUSH_UNTIL", "2027-01-31")
    monkeypatch.setattr(PD, "JUDGED_KINDS", ("short",), raising=False); monkeypatch.setattr(PD, "LEGACY", False)
    return Month(setting, monkeypatch)

def _price(k):
    with G.assume((), None, k * LK.clip_s()): return CG.total(CG.lines("short", fmt="D"))

def _reserve(now): return core.S("MONTH_RESERVE_INR", float) * (31 - now.day + 1) / 31

def _room_for(per, owed, now, kept=1, full=1108.0): return per * owed + kept * full * core.S("BUDGET_SAFETY_MARGIN", float) + _reserve(now)      # the room that leaves `per` rupees for each Short owed


# ------------------------------------------------------------------ the share itself
def test_share_gives_3_4_5_by_money(month):
    now = month.at("2027-01-01 12:00")
    for k in (3, 4, 5, 9):
        month.room(_room_for(_price(k) + 1, 23, now)); month.fresh(); assert G.motion_clips() == k, (k, G.motion_share())
        month.room(_room_for(_price(k) - 1, 23, now)); month.fresh(); assert G.motion_clips() == max(3, k - 1), (k, G.motion_share())
    assert G.d_clip_s() == G.motion_clips() * LK.clip_s() and LK.clip_count() == G.motion_clips()      # what the plan buys and what the estimate counts


def test_never_under_3_never_over_12(month):
    month.at("2027-01-01 12:00")
    for room, want in ((-500, 3), (0, 3), (2000, 3), (900000, 12)):
        month.room(room); month.fresh(); assert G.motion_clips() == want, room
    month.room(900000); month.made(23); month.fresh(); sh = G.motion_share(); assert sh["owed"] == 0 and sh["clips"] == 12      # nothing owed: no division, the count's own door refuses


def test_share_rises_when_money_is_left(month):
    now = month.at("2027-01-10 12:00"); month.room(_room_for(_price(5) + 1, 23, now)); a = G.motion_clips()
    month.made(9); month.fresh(); b = G.motion_clips()                                               # nine made and none of the room spent: the others get more
    assert a == 5 and b > a, (a, b)


def test_share_does_not_move_inside_one_short(month):
    now = month.at("2027-01-05 12:00"); month.room(_room_for(_price(6) + 1, 23, now)); a = G.motion_clips(); assert a == 6
    month.box["room"] -= 700; assert G.motion_clips() == 6 and LK.clip_count() == 6 and G.d_clip_s() == 30.0      # its own pictures are paid: the plan, the price and the buy still read one figure
    month.made(1); assert G.motion_clips() == 5, G.motion_share()                                    # the next Short is asked anew
    month.box["room"] += 90000; month.setting("MONTH_CAP_OVERRIDES", "2026-12=15203"); assert G.motion_clips() == 12      # his tap is read at once


def test_a_resumed_short_is_planned_priced_and_bought_on_one_share(month):
    """A Short that waited for its voice keeps its script only: its plan is made in the job that resumes it - on that job's one reading of the money."""
    from tests.test_s1d_plan import SC
    from tests.test_format_c import tl_of
    from whatifs import formats as FMT
    now = month.at("2027-01-05 12:00"); month.setting("SHORT_SIGHTS_ON", "TRUE"); month.room(_room_for(_price(8) + 1, 23, now)); assert G.motion_clips() == 8
    month.fresh(); month.box["room"] = _room_for(_price(5) + 1, 23, now)                               # another job, less money
    est = SH.est_inr("D"); month.box["room"] -= 300
    with FMT.short_using("D"): pl = SH.plan(SC, tl_of(SC), "D")
    paid = [s for s in pl["shots"] if s["type"] == "kling" and s["src"] == "picture"]
    assert len(paid) == 5 == LK.clip_count() and SH.est_inr("D", pl) <= est, len(paid)


def test_carried_shorts_share_what_is_left(month):
    month.setting("MAKEUP_CARRY", "2027-01:3:0"); now = month.at("2027-01-20 12:00"); month.made(23)
    month.room(_room_for(_price(5) + 1, 3, now)); sh = G.motion_share()
    assert sh["owed"] == 3 and sh["clips"] == 5, sh                                                    # not 12 for the first and nothing for the third


def test_carry_does_not_thin_the_share(month):
    now = month.at("2027-01-02 12:00"); month.room(_room_for(_price(6) + 1, 23, now)); a = G.motion_share()
    month.setting("MAKEUP_CARRY", "2027-01:5:0"); month.fresh(); b = G.motion_share()
    assert MU.month_count("2027-01", now) == 28 and (a["owed"], a["clips"]) == (b["owed"], b["clips"]) == (23, 6), (a, b)


def test_december_shares_over_what_its_days_can_make(month):
    month.room(5000)
    for when, owed in (("2026-12-26 12:00", 12), ("2026-12-27 12:00", 9), ("2026-12-28 12:00", 6)):
        month.at(when); assert G.motion_share()["owed"] == owed, when                                # the first three one a day, then three a day


def test_motion_clips_cold_does_not_recurse(month):
    month.at("2027-01-01 12:00"); was = sys.getrecursionlimit(); sys.setrecursionlimit(400)
    try:
        for ask in (G.motion_clips, G.yields, lambda: G.tool_on("clip_sound"), lambda: SH.est_inr("D"), PU.jan_count, G.split, lambda: G.month_fit(4, 23), G.full_episode_inr):
            month.fresh(); ask()
    finally: sys.setrecursionlimit(was)
    assert G._assumed() is None


def test_other_forms_keep_the_cell(month):
    month.at("2027-01-05 12:00"); month.room(900000); assert G.motion_clips() == 12
    assert G.short_clip_s_max() == core.S("SHORT_CLIP_S_MAX", float) == 25.0
    n = SEAT.clip_count(); month.setting("MONTH_CAP_OVERRIDES", "2027-01=60000"); month.setting("SHORT_MOTION_ON", "FALSE"); month.fresh()      # a month with no gap: the switch off reads the cell
    assert SEAT.clip_count() == n and G.motion_clips() is None and LK.clip_count() == 5
    month.setting("SHORT_MOTION_ON", "TRUE"); month.setting("SHORT_SHARE_A", "50"); month.fresh()
    assert G.motion_clips() is None and G.d_clip_s() == 25.0                                          # another form is planned beside D: its money is not told apart - the cell as before


# ------------------------------------------------------------------ the long videos' kept money
def test_long_door_shut_keeps_nothing_and_an_open_one_all_four(month):
    """TROUBLES 9 (the desk's brief of 22 Dec 2026, over P1_RULING's one kept long video): money is kept only while a long video can really start."""
    month.at("2027-01-01 12:00"); assert G.episodes_left_this_month() >= 4 and G.long_kept() == 0
    assert G.split()["long_left"] == 0 and G.month_fit(4, 23)["long_left"] == 0
    month.mp.setattr(PD, "JUDGED_KINDS", ("short", "long")); assert G.long_kept() == 4 == G.split()["long_left"]
    month.mp.delattr(PD, "JUDGED_KINDS"); assert G.long_kept() == 4                                 # without pull request 44 nothing stops a long video: its money is kept as before
    room = G.production_room_inr(); full = G.full_episode_inr()
    for kinds, n in ((("short",), 0), (("short", "long"), 4)):
        month.mp.setattr(PD, "JUDGED_KINDS", kinds, raising=False); ok, why = SH._budget_ok(100)
        assert f"for {n} long slot(s)" in why and ok == (room - 100 >= n * full), why


def test_long_kept_leaves_the_doctor_lane_and_the_calendar(month):
    month.at("2027-01-01 12:00"); month.mp.setattr(PD, "JUDGED_KINDS", ("short", "long")); a = (G.episodes_left_this_month(), G.max_long_videos())
    month.mp.setattr(PD, "JUDGED_KINDS", ("short",)); assert (G.episodes_left_this_month(), G.max_long_videos()) == a
    import inspect
    assert "episodes_left_this_month" in inspect.getsource(FIN) and "long_kept" not in inspect.getsource(FIN)


def test_an_open_door_keeps_only_the_long_videos_the_money_can_still_start(month):
    """TROUBLES 9: what the month can no longer pay is no reason to keep a Short from its money."""
    month.at("2027-01-01 12:00"); month.mp.setattr(PD, "JUDGED_KINDS", ("short", "long")); one = G.min_episode_cost_inr() * core.S("BUDGET_SAFETY_MARGIN", float)
    for room, n in ((one * 9, 4), (one * 2.5, 2), (one - 1, 0), (-50, 0)):
        month.room(room); assert G.long_kept() == n == G.split()["long_left"] and f"kept for {n} long slot(s)" in SH._budget_ok(1)[1], (room, n, G.long_kept())
    month.room(one - 1); assert G.month_fit(4, 0)["long_left"] == 4, "a plan for other counts is asked what they cost, never what is left"


def test_the_money_a_long_video_cannot_use_pays_more_shorts_never_dearer_ones(month):
    """TROUBLES 9, lived 70 days: the freed money went into longer clips (Rs 198 a Short, not 156) - 64 Shorts made where the same money had made 71."""
    now = month.at("2027-01-10 12:00"); f = _price(3); month.room(_room_for(_price(5) + 1, 23, now, kept=1)); a = G.motion_share()
    assert a["kept"] == 0 and a["clips"] == 5, a                                                       # the clips of a Short beside the long video's money, as before
    month.mp.setattr(PD, "JUDGED_KINDS", ("short", "long")); month.room(f * 9 + 1108.0); month.fresh(); b = G.motion_share()
    month.mp.setattr(PD, "JUDGED_KINDS", ("short",)); month.fresh(); c = G.motion_share(); assert b["pays"] < c["pays"] == int((f * 9 + 1108.0) // f) and b["clips"] == c["clips"] == 3, (b, c)
    month.at("2027-01-28 12:00"); month.room(900000); month.fresh(); assert G.motion_share()["clips"] == 12      # the month's last days hold nothing back


def test_an_extra_never_gets_the_money_a_long_video_cannot_use(month):
    """TROUBLES 9: that money is the Shorts'. The stop for extras (governor._production_kept) stays as strict as it was: long videos shut out, or a month too short for one."""
    month.at("2027-01-12 12:00"); month.setting("SHORTS_GUARD_ON", "FALSE"); full = 1108.0      # the price month.room gives a long video
    for kinds, n in ((("short",), 1), (("short", "long"), 3)):
        month.mp.setattr(PD, "JUDGED_KINDS", kinds); month.room(full * n + 40); ok, why = G._production_kept(50)
        assert not ok and f"needed for {n} video(s)" in why, (kinds, why)
    month.mp.setattr(PD, "JUDGED_KINDS", ("short",)); month.room(full + 60); assert G._production_kept(50) == (True, "ok")
    month.setting("SHORTS_GUARD_ON", "TRUE"); month.setting("SHORTS_TRACK_ON", "TRUE"); month.mp.setattr(G, "short_inr", lambda: 200.0); fit = {"n": 0}      # the Shorts that fit beside it
    month.mp.setattr(G, "split", lambda now=None: {"fit": fit["n"], "fits": True, "long_left": 0})
    for n, room, free in ((4, 800 + full + 90, 90), (4, 800 + full - 300, 8), (4, 830, 30), (4, 790, 0)):      # beside the plan it is held whole; what the Shorts took of it counts once; under one Short is left, as before
        fit["n"] = n; month.room(room); assert G._production_kept(free)[0] == (free > 0) and not G._production_kept(free + 1)[0], (n, room, free, G._production_kept(free))


def test_long_money_released_in_the_last_5_days(month):
    month.setting("LONG_SHUT_MONTH", "2027-01"); month.mp.setattr(PD, "JUDGED_KINDS", ("short", "long"))
    month.at("2027-01-26 12:00"); assert G.long_kept() == 1
    month.at("2027-01-27 12:00"); assert G.episodes_left_this_month() == 1 and G.long_kept() == 0


def test_a_door_opened_mid_month_keeps_the_share(month):
    month.at("2027-01-05 12:00"); G.long_shut_note(); assert core.S("LONG_SHUT_MONTH") == "2027-01"
    month.mp.setattr(PD, "JUDGED_KINDS", ("short", "long")); month.at("2027-01-12 12:00"); assert G.long_kept() == 1      # not three more
    month.mp.setattr(G, "long_videos_this_month", lambda now=None: 1); assert G.long_kept() == 0                          # the one it kept is made
    month.mp.setattr(G, "long_videos_this_month", lambda now=None: 0); month.at("2027-02-02 12:00"); assert G.long_kept() == min(4, G.episodes_left_this_month()) > 1      # the next month keeps its own
    G.long_shut_note(); assert core.S("LONG_SHUT_MONTH") == "2027-01"


# ------------------------------------------------------------------ months walked, a Short at a time
def _walk(month, mk, days, cap=None):
    """Every Short asks the share, its price and the money door as shorts2.run does, and books its whole price. Returns the clips of each and the first refusal."""
    if cap: month.setting("MONTH_CAP_OVERRIDES", f"{mk}={cap}")
    ks = []; why = ""
    for d in days:
        month.at(f"{mk}-{d:02d} 08:00"); k = G.motion_clips(); est = SH.est_inr("D"); ok, why_ = SH._budget_ok(est)
        if not ok: why = why or why_; G.opening_tell(); G.opening_tell(); continue
        ks.append(k); month.made(1, inr=est)
    return ks, why

JAN_DAYS = [1 + (i * 30) // 22 for i in range(23)]

def test_a_walked_january_never_passes_the_room(month):
    ks, why = _walk(month, "2027-01", JAN_DAYS, cap=13250)
    assert len(ks) == 23 and not why, (ks, why)
    assert all(3 <= k <= 12 for k in ks) and min(ks) >= 4, ks
    assert ks == sorted(ks) and ks[19] - ks[0] <= 3, ks                                             # early_shorts_do_not_eat_late_ones: no Short gets fewer than one before it; the shut long video's money goes to the last three
    assert G.production_room_inr() >= 0, G.production_room_inr()


def test_untapped_january_refuses_the_last_shorts_and_says_so_once(month):
    month.at("2027-01-01 08:00"); G.split_tell(); tap = month.told("split")
    assert len(tap) == 1 and "January" in tap[0] and "Rs 20,000" in tap[0] and "carried to February" in tap[0] and "Rs 9,260" in tap[0], tap
    ks, why = _walk(month, "2027-01", JAN_DAYS)
    assert 14 <= len(ks) < 23 and set(ks) == {3} and why, (ks, why)                                  # the opening moves in every one; the last wait
    G.split_tell(); said = month.told("split"); assert len(said) == 2, said
    left = 23 - len(ks); assert said[1] == f"Shorts wait: this month's money no longer pays a moving opening. {left} are carried to February.", (said, len(ks))         # and true at the month's end
    assert not month.told(MU.OWED_KIND) and all("Add Rs" not in t for t in said)                       # no card asks for money
    rows = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "split"]; assert all(json.loads(r["buttons"] or "[]") in ([], [["OK", "OK"]]) for r in rows), rows


def test_a_month_with_nothing_kept_says_its_last_shorts_are_carried(month):
    month.setting("MONTH_CAP_OVERRIDES", "2027-01=13250"); month.at("2027-01-28 12:00"); month.made(20); month.room(100); aid = G.opening_tell()
    assert aid and month.told("split") == ["Shorts wait: this month's money no longer pays a moving opening. 3 are carried to February."] and G.opening_tell() == ""


def test_the_freed_money_is_the_clips_never_a_builds(month):
    month.setting("MONTH_CAP_OVERRIDES", "2027-01=13250"); month.at("2027-01-01 08:00"); sh = G.motion_share()
    assert 0 <= G.build_free_inr() <= sh["free_inr"] - sh["owed"] * sh["clips_inr"] + 1 < 23 * 21.1, (G.build_free_inr(), sh)      # what is left once every owed Short has its share: under one clip a Short


def test_no_short_of_the_plan_card_while_openings_are_paid(month):
    month.setting("MONTH_CAP_OVERRIDES", "2027-01=13250"); month.at("2027-01-01 08:00"); y = G.yields()
    assert y["fits"] and y["bridge"] is None and y["off"] == frozenset() and y["short_inr"] == 0.0 and y["line"] >= y["hero"], y
    n = len(core.store().rows("Owner_Actions")); G.split_tell(); assert len(core.store().rows("Owner_Actions")) == n, month.told("split", "budget_guard", "clip_price")


def test_the_cap_and_the_count_are_untouched(month):
    month.at("2027-01-01 08:00"); keys = ("BUDGET_FLOOR_INR", "BUDGET_CEILING_INR", "MONTH_CAP_OVERRIDES", "PUSH_MONTH_SHORTS", "PUSH_SHORTS_PER_WEEK", "SHORTS_PER_MONTH", "SHORT_CLIP_S_MAX")
    a = ([core.S(k) for k in keys], G.cap_inr(), MU.month_count("2027-01"), G.max_long_videos()); assert a[2] == 23
    month.setting("SHORT_MOTION_ON", "FALSE"); month.fresh(); b = ([core.S(k) for k in keys], G.cap_inr(), MU.month_count("2027-01"), G.max_long_videos())
    month.setting("SHORT_MOTION_ON", "TRUE"); month.fresh(); G.motion_clips(); G.split_tell()
    assert a == b == ([core.S(k) for k in keys], G.cap_inr(), MU.month_count("2027-01"), G.max_long_videos())


def test_owed_shorts_ask_him_for_no_money_while_the_share_decides(month):
    now = month.at("2027-01-20 12:00"); month.made(4, T("2027-01-05 12:00")); month.room(200)
    ok, why = SH.cadence(now); assert not ok and "money pays 4 Shorts" in why and "Add Rs" not in why, why
    month.setting("MAKEUP_CARRY", ""); month.setting("SHORTS_PER_MONTH", "12"); month.at("2027-02-01 12:00"); left = MU.turn(month.now)[0]
    line = month.told("carry"); assert left > 0 and len(line) == 1 and "after this month's own" in line[0] and not month.told(MU.OWED_KIND), (left, line)


# ------------------------------------------------------------------ his Google credit, and January's 27
def _credit(month, inr): month.setting("GOOGLE_CREDIT_MONTH_INR", str(inr)); month.setting("GOOGLE_CREDIT_PAUSED", ""); month.setting("GOOGLE_CREDIT_PROVEN_AT", _iso(month.now))      # P1 B: and Google's bill shows it this month

def test_credit_ahead_capped_by_google_lines(month):
    now = month.at("2027-01-10 12:00"); month.room(_room_for(_price(4) + 1, 23, now)); base = G.motion_share(); assert base["ahead_inr"] == 0.0
    with G.assume((), None): gs, gl = G.google_parts()
    _credit(month, 900000); month.fresh(); sh = G.motion_share(count=23)                        # (at the push's own count this much money would raise January to 27: P1 B)
    assert sh["ahead_inr"] == pytest.approx(23 * gs) and sh["free_inr"] == pytest.approx(base["free_inr"] + sh["ahead_inr"])      # never more than the lines Google bills
    _credit(month, 1000); month.fresh(); assert G.motion_share()["ahead_inr"] == pytest.approx(1000)


def _december_good():
    for i in range(5):
        core.store().append("Specials", [{"kind": "short", "id": f"SHDEC{i}", "format": "D", "ts": f"2026-12-2{i}T06:00:00Z", "status": "POSTED", "made": f"2026-12-2{i}T07:00:00Z",
                                          "steps": json.dumps({"stills": "1", "clips": "1"})}])

def test_jan_27_needs_the_money(month):
    _december_good(); now = month.at("2027-01-01 08:00")
    month.room(_room_for(_price(5) - 1, 27, now)); month.fresh(); assert PU.jan_count() == 23                 # four clips at 27: the rate is good, the money is not
    ev = json.loads(PU.jan_decision()["evidence"]); assert ev["count"] == 23 and ev["clips_at_27"] == 4 and "4 moving clips" in ev["why"], ev
    assert "January: 23 Shorts, not 27" in month.told("strategy")[-1]

def test_jan_27_when_the_rate_and_the_money_are_there(month):
    _december_good(); now = month.at("2027-01-01 08:00"); month.room(_room_for(_price(5) + 1, 27, now)); month.fresh()
    assert PU.jan_count() == 27 and json.loads(PU.jan_decision()["evidence"])["clips_at_27"] == 5

def test_jan_is_not_decided_on_decembers_last_rupees(month):
    _december_good(); month.at("2026-12-31 19:00"); month.room(900000); month.fresh()                       # 1 Jan in India, still December in the books
    assert PU.jan_decide(month.now) is None and PU.jan_decision() is None


def test_the_split_and_the_share_give_one_answer(month):
    """TROUBLES 9: the 70-day test life before his tap - the share said "pays 4" while the split let no Short start from 9 to 24 February for a long video nobody could make."""
    month.setting("SHORTS_PER_MONTH", "16"); month.setting("SHORTS_PER_WEEK", "4"); month.at("2027-02-09 12:00"); month.made(12); month.room(1690)
    sh, sp = G.share_now(), G.split(); assert sh["door"] and sh["pays"] >= sh["owed"] > 0 and sp["fits"] and sp["fit"] == 16, (sh, sp)
    G.split_tell(); assert month.told("split") == []                                                 # nothing waits: nothing is said
    for day, made, rooms in (("2027-02-09", 0, (1100, 700, 380, 200, 0, -40)), ("2027-02-03", 0, (4400, 3600, 2900, 2200, 1500, 800)), ("2027-02-20", 2, (1900, 1500, 1200, 900, 600, 300))):
        month.at(day + " 12:00"); month.made(made)
        for room in rooms:
            month.room(room); month.fresh(); sh, sp = G.share_now(), G.split(); assert sp["fit"] == sp["made"] + min(sh["pays"], sh["owed"]) and sp["fits"] == (sh["pays"] >= sh["owed"]), (day, room, sh, sp)


def test_shorts_spread_far_apart_are_said_with_his_tap_and_without(month):
    """One more fits: the cadence makes it at the end of the days left (312 hours apart in the life) - said, his Rs 20,000 set or not (TROUBLES 9: with it set he was told nothing)."""
    from whatifs import allin as AI
    month.setting("SHORTS_PER_MONTH", "16"); month.setting("SHORTS_PER_WEEK", "4"); month.at("2027-02-08 12:00"); month.made(12); month.room(500); month.at("2027-02-16 12:00")
    sp = G.split(); assert sp["fit"] == 13 and "hours apart" in SH.cadence(core.now_utc())[1], (sp, SH.cadence(core.now_utc()))
    for tap in (False, True):
        core.store().d["Owner_Actions"] = []; month.mp.setattr(AI, "done", lambda: tap); G.split_tell(); G.split_tell()
        (t,) = month.told("split"); assert "pays about 13 of its 16 Shorts" in t and "carried to March" in t and ("Rs 20,000" in t) is (not tap), t
    core.store().d["Owner_Actions"] = []; month.room(90000); month.fresh(); G.split_tell(); assert month.told("split") == [], month.told("split")
