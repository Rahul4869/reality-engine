"""ROLES B3 (his item 636): the buffer. (b) A failed or held Short or long video is made up in the same month at the next free slot while the month's
money holds it; what the month's end leaves is carried into the next month's first week only when that month's free money holds it, with ONE line to
him with the count. No video is paid twice; the cap and every reserve are untouched (the existing money doors decide every make-up). Cell MAKEUP_ON:
FALSE = the old bytes. (a), a Short made ahead of a slot, is NOT built: a Short has no slot and goes out at once on three platforms (the final report
says why)."""
import datetime as dt, inspect
import pytest
from whatifs import core, makeup as MU, shorts2 as SH, governor as G, manage as MG

def T(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
def iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

@pytest.fixture
def plan(monkeypatch):
    for k, v in (("SHORTS_PER_WEEK", "3"), ("SHORTS_PER_MONTH", "12"), ("SPLIT_ON", "FALSE"), ("SHORTS_WEEKLY_CAP", "10"), ("PUBLISH_HOUR_ET", "10:00"), ("MAKEUP_ON", "TRUE"), ("MAKEUP_CARRY", "")):
        core.set_setting(k, v)
    from whatifs import publicdoor as PD
    monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long"))      # MENDS 22 Dec 1: a long video's make-up is asked only while one can start (while none can: tests/test_mends_22dec_long.py)
    monkeypatch.setattr(G, "max_long_videos", lambda: 4); monkeypatch.setattr(G, "publish_days", lambda: "Sat")
    fit = {"fits": True, "free_inr": 1000.0}
    monkeypatch.setattr(G, "month_fit", lambda *a, **k: dict(fit))
    return fit

def shorts(*rows):
    core.store().append("Specials", [{"ts": iso(T(ts)), "id": f"S{i}-{ts[:10]}", "kind": "short", "status": "POSTED" if made else "HELD at the short gate", "made": iso(T(ts)) if made else ""}
                                     for i, (ts, made) in enumerate(rows)])

DEC_MADE = [(f"2026-12-{d:02d} 12:00", True) for d in (1, 4, 8, 12, 16, 19, 21, 23)]
NOW = T("2026-12-25 12:00")

# ------------------------------------------------------------------ Shorts
def test_a_short_lost_this_month_is_made_up_while_the_month_cannot_reach_its_count_at_its_own_pace(plan):
    shorts(*DEC_MADE, ("2026-12-06 12:00", False), ("2026-12-10 12:00", False))
    assert SH.cadence(NOW) == (True, "")                                              # 8 made, 7 days left: 3 a week reach 11 of 12 - one more a week
    core.set_setting("MAKEUP_ON", "FALSE")
    assert SH.cadence(NOW) == (False, "3 of 3 Shorts were made in the last 7 days")   # the old bytes

def test_nothing_lost_or_the_pace_reaches_the_count_is_the_cadence_as_before(plan):
    shorts(*DEC_MADE); core.set_setting("SHORTS_PER_MONTH", "11")                       # P1 (job 26): the month owes its count less made - here the pace reaches its 11
    assert SH.cadence(NOW) == (False, "3 of 3 Shorts were made in the last 7 days")
    core.set_setting("SHORTS_PER_MONTH", "12"); core.store().append("Specials", [{"ts": iso(T("2026-12-03 12:00")), "id": "SX", "kind": "short", "status": "HELD", "made": ""}])
    assert MU.short_terms(T("2026-12-10 12:00"), 3, 12, 3) == (3, 12, None)           # 22 days left: the month's own pace makes 9 more

def test_a_made_short_is_never_made_again_and_a_winners_follow_up_is_outside_the_count(plan):
    core.store().append("Specials", [{"ts": iso(T("2026-12-06 12:00")), "id": "S-made", "kind": "short", "status": "FAILED on Instagram", "made": iso(T("2026-12-06 12:10"))},
                                     {"ts": iso(T("2026-12-07 12:00")), "id": "BRK-1", "kind": "short", "status": "HELD", "made": ""}])
    assert MU.short_lost("2026-12") == 0

def test_the_make_up_never_passes_the_weekly_safety_cap(plan):
    shorts(*DEC_MADE, ("2026-12-06 12:00", False), ("2026-12-10 12:00", False))
    core.set_setting("SHORTS_WEEKLY_CAP", "3")
    assert SH.cadence(NOW)[0] is True                                                 # P1 (job 26, G24): owed Shorts ride above the week's cap ...
    core.set_setting("SHORTS_PER_MONTH", "16"); shorts(("2026-12-25 02:00", True), ("2026-12-25 06:00", True), ("2026-12-25 10:00", True))
    assert SH.cadence(NOW) == (False, f"3 Shorts were made today (India time): at most {MU.OWED_DAY_MAX} a day")      # ... and at most 3 an India day bound them

def test_the_cadence_and_the_slot_picker_ask_the_make_up():
    assert "MU.short_terms(" in inspect.getsource(SH.cadence)
    assert "_makeup_slots(eps)" in inspect.getsource(MG._produce_slot) and "_makeup_room()" in inspect.getsource(G.can_start_episode)

# ------------------------------------------------------------------ the month's turn
def test_the_months_turn_carries_what_was_lost_only_when_the_new_months_money_holds_it_with_one_line(plan):
    shorts(*[(f"2026-12-{d:02d} 12:00", True) for d in (1, 3, 5, 8, 10, 13, 15, 18, 20, 22)], *[(f"2026-12-{d:02d} 18:00", False) for d in (2, 9, 16)])
    jan = T("2027-01-02 12:00")
    assert MU.turn(jan)[0] == 2 and core.S("MAKEUP_CARRY").startswith("2027-01:2:")    # 3 lost, the month 2 short of 12: 2 carried (P2: this fixture's December has no long video - its days are P2's)
    told = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "carry"]
    assert len(told) == 1 and "2 Shorts" in told[0]["text"]
    assert MU.turn(jan)[0] == 2 and len([r for r in core.store().rows("Owner_Actions") if r.get("kind") == "carry"]) == 1      # once a month (P2: the long part is P2's)
    assert MU.short_terms(jan, 3, 12, 0)[1] == 14                                     # the month's count carries them on top
    shorts(*[(f"2027-01-0{d} 12:00", True) for d in (1, 2, 3, 5)])
    assert MU.short_terms(T("2027-01-10 12:00"), 3, 12, 4)[1] == 14                   # P1 (job 26): carried until made - not only through the first week
    assert MU.carried("2027-02") == (0, 0)

def test_what_the_new_months_money_does_not_hold_is_written_off_in_one_line(plan):
    shorts(*[(f"2026-12-{d:02d} 12:00", True) for d in (1, 3, 5, 8, 10)], ("2026-12-02 18:00", False))
    plan["fits"] = False
    assert MU.turn(T("2027-01-01 12:00")) == (0, 0) and core.S("MAKEUP_CARRY") == "2027-01:0:0"      # MENDS 22 Dec 2: was (7, 0) - carried until made, a debt without an end
    told = [r["text"] for r in core.store().rows("Owner_Actions") if r.get("kind") == "carry"]; assert len(told) == 1 and "7 Shorts" in told[0] and "written off" in told[0], told
    assert not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == MU.OWED_KIND]      # and no card asks money for it

# ------------------------------------------------------------------ long videos
def eps(*rows):
    core.store().append("Episodes", [{"episode_id": f"EP{i}", "slot_et": s, "status": st, "yt_id": y} for i, (s, st, y) in enumerate(rows)])

SUN = T("2026-12-20 15:00")

def test_a_lost_long_slot_is_made_up_on_the_next_free_day_of_the_month_once(plan, monkeypatch):
    monkeypatch.setattr(G, "now_utc", lambda: SUN); monkeypatch.setattr(MU, "now_utc", lambda: SUN)
    eps(("2026-12-05T15:00:00Z", "FAILED", ""), ("2026-12-12T15:00:00Z", "LIVE", "y2"), ("2026-12-19T15:00:00Z", "LIVE", "y3"))
    assert MU.long_slots(now=SUN) == [T("2026-12-21 15:00")]                          # Monday, the publish hour: the 26th alone cannot carry two
    plan["fits"] = False; assert MU.long_slots(now=SUN) == []                         # the month's money does not hold it: none
    plan["fits"] = True; core.set_setting("MAKEUP_ON", "FALSE"); assert MU.long_slots(now=SUN) == []      # the old bytes
    core.set_setting("MAKEUP_ON", "TRUE"); eps(("2026-12-21T15:00:00Z", "PRODUCING", ""))
    assert MU.long_slots(now=SUN) == []                                               # made up once: never a second video for it

def test_an_uploaded_video_is_never_lost_and_a_held_one_is_never_made_again(plan, monkeypatch):
    monkeypatch.setattr(G, "now_utc", lambda: SUN); monkeypatch.setattr(MU, "now_utc", lambda: SUN)
    eps(("2026-12-05T15:00:00Z", "LIVE", "y1"), ("2026-12-12T15:00:00Z", "HOLD_QC", ""), ("2026-12-19T15:00:00Z", "LIVE", "y3"), ("2026-12-26T15:00:00Z", "SCHEDULED", "y4"),
        ("2026-11-28T15:00:00Z", "FAILED", "y0"))
    assert MU.long_lost("2026-12", now=SUN) == 1 and MU.long_lost("2026-11", now=SUN) == 0      # an uploaded FAILED row is never made and paid twice
    assert G.long_videos_this_month() == 4 and MU.long_room(now=SUN) == 1 and G.can_start_episode()[1].startswith("Rs ")      # the held one's place: the count door opens once, the money door still asks
    assert MU.long_slots(now=SUN) == [T("2026-12-21 15:00")]
    held = next(r for r in core.store().rows("Episodes") if r["status"] == "HOLD_QC")
    assert held["episode_id"] == "EP1"                                               # the held video keeps its own row and his tap
    core.set_setting("MAKEUP_ON", "FALSE"); assert MU.long_room(now=SUN) == 0 and not G.can_start_episode()[0]

def test_a_carried_long_video_is_made_in_the_new_months_first_week(plan, monkeypatch):
    eps(("2026-12-05T15:00:00Z", "FAILED", ""), ("2026-12-12T15:00:00Z", "LIVE", "y2"), ("2026-12-19T15:00:00Z", "LIVE", "y3"), ("2026-12-26T15:00:00Z", "LIVE", "y4"))
    jan = T("2027-01-01 12:00"); monkeypatch.setattr(G, "now_utc", lambda: jan); monkeypatch.setattr(MU, "now_utc", lambda: jan)
    assert MU.turn(jan) == (0, 1) and "1 long video" in [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "carry"][0]["text"]
    assert MU.long_slots(now=jan) == [T("2027-01-03 15:00")]                          # Sunday of the first week (January has five Saturdays: they are its own)
    assert MU.long_room(now=jan) == 1
    late = T("2027-01-09 12:00"); assert MU.long_slots(now=late) == [T("2027-01-10 15:00")] and MU.long_room(now=late) == 1      # P2 (job 26): not made in the first week - still owed until made
