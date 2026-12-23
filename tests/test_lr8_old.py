"""OLD FINISHED SHORTS (the last rows, order 8, 23 Dec 2026). (a) A Short handed to publishing that never went out and is older than LADDER_WINDOW_DAYS was dropped in silence and counted as made for
ever: now its row is closed, he gets one line and its place is made up. (b) A Short finished before his Resume does not go out by itself after it: one card asks him, silence = it stays back and its
place is made up. His own tap on that very Short is his yes. A Short made after the Resume is not touched. Offline."""
import datetime as dt

import pytest

from tests.test_m_p1_owed import T, iso, his_plan, _his_december      # noqa: F401
from tests.test_partb_to import clock      # noqa: F401 - the one clock every module reads, moved by the test
from whatifs import core, launch as LA, makeup as MU, notify as NT, publicdoor as DOOR, release as REL, shorts2 as SH, specials as SP

RESUME = T("2027-01-02 06:00")


@pytest.fixture
def world(clock, his_plan, setting, monkeypatch):
    """His December made three, uploads open, the film judge passes everything; go(sid) at the end of the door = it went out."""
    _his_december(); setting("OLD_SHORTS_ASK", "TRUE"); setting("CARD_OLD_DAYS", "14"); setting("RESUMED_AT", ""); setting("PAUSED", "FALSE"); setting("TWO_SCREENS_ON", "TRUE"); out = []
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True); monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "pass"))
    def short(sid, *a, now=None, **k):
        row = REL._short_row(sid); have = {r["platform"]: r for r in REL.records(sid)}; why = REL._door(sid, row, None, have, now or core.now_utc())
        if not why:
            out.append(sid)
            for p in REL.PLATFORMS: REL._save(sid, p, now or core.now_utc(), state=REL.DONE, native_id="x" + sid, checked=iso(core.now_utc()))
        return {} if why else {"yt_id": "x" + sid}
    monkeypatch.setattr(REL, "short", short); return out


def add(sid, made, status="APPROVED", queued=True, **k):
    core.store().append("Specials", [{"kind": "short", "id": sid, "ts": iso(T(made)), "made": iso(T(made)), "title": f"What if {sid}?", "checks": "pass", "status": status, "file": "drive:x", **k}])
    if queued: REL.queue(sid, T(made))
def row(sid): return next(r for r in core.store().rows("Specials") if r["id"] == sid)
def cards(kind=None): return [r for r in core.store().rows("Owner_Actions") if kind in (None, r.get("kind"))]
def at(clock, when): clock[0] = T(when); return clock[0]


# ---- (a)
def test_past_its_window_it_is_closed_told_once_and_its_place_is_made_up(world, clock):
    add("SHX", "2026-12-02 06:00"); at(clock, "2027-01-01 01:00"); MU.turn(clock[0]); n = MU.carried("2027-01")[0]
    now = at(clock, "2027-01-03 06:00"); REL.settle(now); line, = cards("special_held")
    assert SH._kept(row("SHX")) and row("SHX")["status"] == SH.STAYS_BACK and all(r["state"] == REL.SKIPPED and r["checked"] for r in REL.records("SHX")) and world == []
    assert "What if SHX?" in line["text"] and "30 days" in line["text"] and "Nothing is asked" in line["text"] and MU.carried("2027-01")[0] == n + 1
    REL.settle(at(clock, "2027-01-04 06:00")); assert len(cards("special_held")) == 1 and MU.carried("2027-01")[0] == n + 1


def test_a_line_that_was_not_sent_closes_nothing_and_one_that_is_out_somewhere_is_left(world, clock, monkeypatch):
    add("SHX", "2026-12-02 06:00"); add("SHY", "2026-12-02 07:00"); REL._save("SHY", "youtube", clock[0], state=REL.DONE, native_id="y1"); REL._save("SHY", "instagram", clock[0], state=REL.RETRY); now = at(clock, "2027-01-03 06:00")
    with monkeypatch.context() as m:
        m.setattr(NT, "send", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no line"))); REL.settle(now); assert row("SHX")["status"] == "APPROVED"
    REL.settle(now); assert row("SHX")["status"] == SH.STAYS_BACK and row("SHY")["status"] == "APPROVED"


# ---- (b)
def test_finished_before_the_resume_it_waits_for_one_card_and_his_yes_lets_it_out(world, clock, setting):
    add("SHO", "2027-01-01 06:00"); add("SHN", "2027-01-02 09:00"); setting("RESUMED_AT", iso(RESUME))
    for h in ("2027-01-02 10:00", "2027-01-02 11:00", "2027-01-03 10:00"): REL.settle(at(clock, h))
    card, = cards(NT.OLD_KIND); assert world == ["SHN"] and card["episode_id"] == "SHO" and "before your Resume" in card["text"] and "it stays private" in card["text"] and row("SHO")["status"].startswith("UPLOAD_WAITING (")
    NT.answer(card["id"], f"{NT.OLD_PUBLISH} SHO"); REL.settle(at(clock, "2027-01-03 11:00")); assert world == ["SHN", "SHO"]


@pytest.mark.parametrize("how", ["silence", "leave it"])
def test_silence_or_his_no_keeps_it_back_and_its_place_is_owed(world, clock, setting, how):
    add("SHO", "2027-01-01 06:00"); setting("RESUMED_AT", iso(RESUME)); REL.settle(at(clock, "2027-01-02 10:00")); card, = cards(NT.OLD_KIND); had = MU.short_made("2027-01")
    if how == "leave it": NT.answer(card["id"], f"{NT.OLD_KEEP} SHO"); now = at(clock, "2027-01-03 10:00")
    else: now = at(clock, "2027-01-16 11:00"); NT.expire_defaults(now)
    REL.settle(now); assert row("SHO")["status"] == SH.STAYS_BACK and world == [] and MU.short_made("2027-01") == had - 1 and not cards("special_held")      # he knows: no second line
    REL.settle(now); assert len(cards(NT.OLD_KIND)) == 1


def test_a_ready_card_of_before_the_resume_never_posts_by_silence_but_his_tap_does(world, clock, setting, monkeypatch):
    monkeypatch.setattr(REL, "rule", lambda *a, **k: "")
    for sid in ("SHO", "SHP"):
        add(sid, "2027-01-01 06:00", status="AWAITING_APPROVAL", queued=False); core.store().append("Owner_Actions", [{"id": "c" + sid, "created": iso(T("2027-01-01 07:00")), "kind": "special_ready", "episode_id": sid, "status": "DEFAULTED" if sid == "SHO" else "OPEN"}])
    setting("RESUMED_AT", iso(RESUME)); at(clock, "2027-01-02 10:00"); SP.ready_sweep(); assert world == [] and [c["episode_id"] for c in cards(NT.OLD_KIND)] == ["SHO"]
    NT.answer("cSHP", "SPECIAL APPROVE SHP"); assert world == ["SHP"]
    NT.expire_defaults(at(clock, "2027-01-17 11:00")); SP.ready_sweep(); assert row("SHO")["status"] == SH.STAYS_BACK


def test_no_resume_yet_the_cell_off_or_one_already_out_change_nothing(world, clock, setting):
    add("SHO", "2027-01-01 06:00"); assert not REL.old_short(row("SHO")); setting("RESUMED_AT", iso(RESUME)); assert REL.old_short(row("SHO")); setting("OLD_SHORTS_ASK", "FALSE"); assert not REL.old_short(row("SHO"))
    REL.settle(at(clock, "2027-01-02 10:00")); assert world == ["SHO"] and not cards(NT.OLD_KIND) and core.DEFAULTS["OLD_SHORTS_ASK"][0] == "TRUE"
