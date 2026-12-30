"""FOLLOW2 row 1 (23 Dec 2026): TWO FILMS NEVER WITHIN 4 HOURS. After a pause every waiting Short went out in one pass; now a Short of which nothing is out yet waits while another film of ours went public
less than PUBLIC_GAP_H hours ago, goes public within them, or is being sent. Only public films hold it up, so the wait always ends. Fake mode, no keys, no network."""
import datetime as dt
import pytest
from whatifs import core, hdgate as HG, ladder as LAD, launch as LA, publicdoor as DOOR, publish as PUB, release as REL
from tests.test_v12_release import H, NOW, _count, _recs, _row, _shipped_cells, _short

WAIT = "UPLOAD_WAITING (another film of ours went public less than 4 h ago)"

@pytest.fixture(autouse=True)
def _clean(monkeypatch, setting):
    monkeypatch.setattr(DOOR, "LEGACY", True); _shipped_cells(setting); setting("SHORT_LOCALIZE_ON", "FALSE"); setting("PUBLIC_GAP_H", "4"); setting("LONG_SHORT_GAP_H", "4")      # the rule itself, at the hours it was built with; shipped since 24 Dec 2026: 20 (tests/test_stage1_life.py)
    PUB.FAKE_FAULTS.clear(); yield; PUB.FAKE_FAULTS.clear()

def _up(sid, hours, state=REL.DONE, note="", vid=None):
    """Another Short of ours, out `hours` ago."""
    REL._save(sid, "youtube", NOW - hours * H, state=state, native_id=f"yt{sid}" if vid is None else vid, note=note)
    if vid is None: core.store().append("Ladder", [{"id": sid, "yt_id": f"yt{sid}", "posted": core.iso(NOW - hours * H), "state": "POSTED"}])

def _hd(vid, state, uploaded, public=None): core.store().append(HG.TAB, [{"vid": vid, "kind": "short", "uploaded": core.iso(NOW - uploaded * H), "cap_min": 120, "state": state, "public_at": core.iso(NOW - public * H) if public is not None else ""}])

def _long(status, slot, vid="ytL", public_at=""): core.store().append("Episodes", [{"episode_id": "EPL", "yt_id": vid, "status": status, "slot_et": core.iso(NOW + slot * H), "public_at": public_at}])

# ------------------------------------------------------------------ the whole road
def test_three_finished_films_after_a_pause_go_out_four_hours_apart(monkeypatch, setting):
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: False); n = _count(monkeypatch); ids = ["SHGAP1", "SHGAP2", "SHGAP3"]
    for sid, p in zip(ids, ("What if the Moon left tonight?", "What if rain fell upward?", "What if the wind stopped?")): _short(monkeypatch, setting, sid, premise=p)
    out = lambda: [s for s in ids if _row(s)["yt_id"]]; assert out() == []
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True)
    REL.settle(NOW + H); assert out() == ids[:1] and n["youtube"] == 1
    y = _recs("SHGAP2")["youtube"]; assert _row("SHGAP2")["status"] == WAIT and y["state"] == REL.QUEUED and int(y["tries"]) == 0 and set(_recs("SHGAP2")) == {"youtube"}
    REL.settle(NOW + 4 * H); assert out() == ids[:1]
    REL.settle(NOW + 5 * H); assert out() == ids[:2]
    REL.settle(NOW + 8 * H); assert out() == ids[:2]
    REL.settle(NOW + 9 * H); assert out() == ids and n == {"youtube": 3, "instagram": 3, "facebook": 3}
    assert not [r for r in core.store().rows("Owner_Actions") if "4 h" in str(r.get("text"))]      # no card, no line

def test_a_short_that_is_partly_out_is_finished_at_once(monkeypatch, setting):
    down = [1]; real = PUB.ig_reel; monkeypatch.setattr(PUB, "ig_reel", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no answer")) if down else real(*a, **k))
    _short(monkeypatch, setting, "SHGAP4"); assert _row("SHGAP4")["yt_id"] and _recs("SHGAP4")["instagram"]["state"] == REL.RETRY
    down.clear(); _up("SHX", 0); REL.settle(NOW + H); assert _recs("SHGAP4")["instagram"]["native_id"]

# ------------------------------------------------------------------ what holds a Short up, and what never does
@pytest.mark.parametrize("hours,near", [(0, True), (3.9, True), (4, False), (30, False)])
def test_another_short_holds_it_up_for_four_hours(hours, near): _up("SHX", hours); assert REL._near("SHNEW", NOW) is near and REL._near("SHX", NOW) is False

def test_the_cell_sets_the_hours_and_nought_is_off(setting):
    _up("SHX", 5); assert REL._near("SHNEW", NOW) is False; setting("PUBLIC_GAP_H", "6"); assert REL._near("SHNEW", NOW) is True; setting("PUBLIC_GAP_H", "0"); assert REL._near("SHNEW", NOW) is False

def test_a_short_being_sent_by_another_run_holds_it_up_and_a_dead_run_does_not():
    _up("SHX", 1, REL.SENDING, f"being sent since {core.iso(NOW)} by run r1", vid=""); assert REL._near("SHNEW", NOW) is True and REL._near("SHNEW", NOW + 7 * H) is False

def test_a_film_that_never_went_up_holds_nothing():
    _up("SHX", 0, REL.FAILED, vid=""); _up("SHY", 0, REL.QUEUED, vid=""); assert REL._near("SHNEW", NOW) is False

def test_the_minute_it_became_public_counts_not_the_upload():
    _up("SHX", 5); _hd("ytSHX", HG.PUBLIC, 5, public=3); assert REL._near("SHNEW", NOW) is True and REL._near("SHNEW", NOW + 1.1 * H) is False

@pytest.mark.parametrize("state,up,near", [(HG.WAITING, 1, True), (HG.WAITING, 5, False), (HG.BLOCKED, 1, False), (HG.LOCKED, 1, False)])
def test_a_short_that_waits_for_hd_counts_from_its_upload_and_one_that_stays_private_never(state, up, near): _up("SHX", up); _hd("ytSHX", state, up); assert REL._near("SHNEW", NOW) is near

def test_a_job_cut_off_before_the_ladder_was_written_still_counts():
    REL._save("SHX", "youtube", NOW, state=REL.OPEN, native_id="ytCUT"); assert REL._near("SHNEW", NOW) is False
    core.store().append(PUB.LEDGER, [{"ts": core.iso(NOW - H), "yt_id": "ytCUT", "kind": "short", "public_at": ""}]); assert REL._near("SHNEW", NOW) is True

@pytest.mark.parametrize("status,slot,near", [("SCHEDULED", 3, True), ("SCHEDULED", 5, False), ("LIVE", -3, True), ("LIVE", -5, False), ("AWAITING_APPROVAL", 3, False), ("HELD (no film verdict)", 3, False), ("FAILED", -1, False)])
def test_a_long_video_holds_it_up_four_hours_before_and_after_its_time(status, slot, near): _long(status, slot); assert REL._near("SHNEW", NOW) is near

def test_a_long_videos_moved_time_counts_and_one_without_a_video_does_not():
    _long("SCHEDULED", 3, public_at=core.iso(NOW + 5 * H)); assert REL._near("SHNEW", NOW) is False
    _long("SCHEDULED", 1, vid=""); assert REL._near("SHNEW", NOW) is False

def test_a_tab_that_cannot_be_read_never_holds_a_short_for_ever(monkeypatch):
    _up("SHX", 0); monkeypatch.setattr(LAD, "rows", lambda: (_ for _ in ()).throw(OSError("no line"))); assert REL._near("SHNEW", NOW) is False
