"""Duet job 25, PART B (long videos): red tests only - each one FAILS on the code as it is and names a road by which a long video goes public, or
changes in public, past a gate his order puts before it. Offline (WI_FAKE), the fake Sheet of tests/conftest.py, the stand-in YouTube of publish.py."""
import datetime as dt, json, os, tempfile, uuid
import pytest
import time_machine
from whatifs import core, notify as NT, publish as PUB

UTC = dt.timezone.utc


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    PUB.FAKE_FAULTS.clear()
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    yield
    PUB.FAKE_FAULTS.clear()


def _readable(name):
    """A render on disk whose bytes are unique to the call (ANTI_MYTH_ON refuses a file it cannot hash)."""
    d = os.path.join(tempfile.gettempdir(), "duet25_public_long"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, name)
    with open(p, "wb") as fh: fh.write(f"{name}|{uuid.uuid4().hex}".encode("utf-8"))
    return p


def _row(ep): return next((r for r in core.store().rows("Episodes") if r.get("episode_id") == ep), {})
def _fixed(vid): return PUB._fake_get("youtube", vid).get("fixed") or {}
def _on_schedule(vid):
    """The time YouTube will make it public by itself ("" when none): the upload's own publishAt unless a later change took it private or public."""
    rec = PUB._fake_get("youtube", vid); fx = rec.get("fixed") or {}
    if "publish_at" in fx: return fx.get("publish_at") or ""
    if "privacy" in fx: return ""                                                              # a privacy set after the upload drops the time (yt_set_privacy)
    return (((rec.get("sent") or {}).get("status") or {}).get("publishAt")) or ""


# ------------------------------------------------------------------ 1. "Bring it back" ignores the pause and the closed uploads
def test_bring_it_back_makes_part_two_public_while_the_pipeline_is_paused(setting):
    """While he has paused the pipeline, his old Bring it back tap still makes Part 2 public on YouTube, although every other Approve waits for the pause to end."""
    from whatifs.org import appetite as APP
    setting("TWO_SCREENS_ON", "TRUE"); setting("APPETITE_ON", "TRUE"); setting("SALVO_ON", "TRUE"); setting("UPLOAD_LOCK", "off")
    setting("PAUSED", "TRUE")
    vp = PUB.yt_upload(_readable("EPDB1.mp4"), "Part 2", "D", ["t"], privacy="private", hd_gate=False)
    st = core.store()
    st.append("Episodes", [{"episode_id": "EPDB1", "yt_id": vp, "status": "HELD_BY_OWNER", "slot_et": "2026-12-15T14:30:00Z", "title": "Part 2"}])
    st.append("Appetite_Plans", [{"ts": "2026-12-15T09:00:00Z", "ep": "EPDB1", "role": "part2", "yt_id": vp, "plan": "{}", "state": "frozen",
                                  "note": "early release; was SCHEDULED", "undone_at": "2026-12-15T10:00:00Z"}])
    from whatifs.contract import _channel_lock
    assert _channel_lock() == "the pipeline is paused"                                        # the channel's own lock says nothing may go public
    out = APP._answer({"id": "no-such-row"}, "APPETITE BACK EPDB1")
    assert PUB.yt_read(vp)["privacy"] != "public", f"Part 2 went public during the pause: {out}"


# ------------------------------------------------------------------ 2. the packaging rescue puts an advertiser-risk title on a public video
def test_packaging_rescue_swaps_in_a_runner_up_title_no_check_has_read(setting, monkeypatch, tmp_path):
    """A week after release the packaging rescue renames his public video to the Packager's runner-up title even when that title fails the advertiser check."""
    from whatifs import episode as EP, growth as GR, packaging as PK, manage as MG
    setting("ANTI_MYTH_ON", "TRUE")
    titles = ["What You Feel If Earth Stops Spinning", "Bloody Gravity: What You Feel If Earth Stops"]
    best, _runner = GR.choose_titles(titles)
    title_b = EP._title_b({"titles": [best, _runner]}, best)                                   # what episode._finish writes into release.json
    assert PK.ad_risk(title_b), title_b                                                        # the runner-up fails the advertiser check
    rel = tmp_path / "release.json"; rel.write_text(json.dumps({"title_b": title_b, "thumb_b": ""}), encoding="utf-8")
    monkeypatch.setattr(MG, "_fetch_some", lambda ep, assets, names: {"release.json": str(rel)})
    sent = []
    monkeypatch.setattr(PUB, "yt_set_title", lambda vid, t: sent.append(t) or True)
    slot = core.iso(core.now_utc() - dt.timedelta(days=10))
    e = {"episode_id": "EPDB2", "yt_id": "FAKE_EPDB2", "status": "LIVE", "slot_et": slot, "title": best, "pkg_check": ""}
    core.store().append("Episodes", [e])
    out = MG._swap(core.store(), e, {"views": 10, "age_h": 240.0, "ratio": 0.3, "pace": 0.04})
    bad = [t for t in sent if PK.ad_risk(t)]
    assert not bad, f"{out}: the public title became {bad[0]!r} ({PK.ad_risk(bad[0])})"


# ------------------------------------------------------------------ 3. the floor's silence approves past his KILL (TWO_SCREENS_ON FALSE)
def test_floor_eye_silence_schedules_a_video_he_typed_kill_for(setting):
    """With TWO_SCREENS_ON FALSE, a film the floor could not judge is put on YouTube's schedule by his silence even after he typed KILL for it."""
    from whatifs import contract as CON
    setting("TWO_SCREENS_ON", "FALSE"); setting("UPLOAD_LOCK", "off"); setting("PAUSED", "FALSE")
    slot = core.iso(core.now_utc() + dt.timedelta(days=2))
    vid = PUB.yt_upload("x/EPDB3.mp4", "Title EPDB3", "D", [], publish_at=slot)
    core.store().append("Episodes", [{"episode_id": "EPDB3", "slot_et": slot, "status": "UPLOADED", "yt_id": vid, "title": "Title EPDB3"}])
    CON.await_approval("EPDB3", vid, slot, "the floor could not judge it", kind="floor_eye", default="goes public by itself", expires_h=1)
    core.store().update("Episodes", "episode_id", "EPDB3", {"kill": "KILL"})                   # he types KILL; kill_check never reads AWAITING_APPROVAL
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=2))
    e = _row("EPDB3")
    assert e.get("status") != "SCHEDULED" and not _on_schedule(vid), f"his KILL was passed over: {e.get('status')}, YouTube time {_on_schedule(vid)}"


# ------------------------------------------------------------------ 4. the closed uploads do not stop a scheduled long video
def test_end_of_pause_reschedules_held_videos_while_the_uploads_are_closed(setting):
    """When the pause ends while the uploads are closed (a rejected video), held long videos are put back on YouTube's schedule and go public anyway."""
    from whatifs import manage as MG
    setting("PAUSED", "FALSE"); setting("UPLOAD_LOCK", "on")
    from whatifs.contract import _channel_lock
    assert _channel_lock() == "uploads are not confirmed open yet"
    slot = core.iso(core.now_utc() + dt.timedelta(days=3))
    vid = PUB.yt_upload("x/EPDB4.mp4", "Title EPDB4", "D", [], privacy="private", hd_gate=False)
    core.store().append("Episodes", [{"episode_id": "EPDB4", "slot_et": slot, "status": "HELD", "yt_id": vid, "title": "Title EPDB4", "updated": core.iso()}])
    MG.resume_held()
    assert _row("EPDB4").get("status") == "HELD" and not _on_schedule(vid), f"uploads closed, yet the end of the pause made it {_row('EPDB4').get('status')} for {_on_schedule(vid)}"


def test_closing_the_uploads_leaves_a_scheduled_long_video_on_youtubes_schedule(setting):
    """When YouTube rejects a video and the uploads close, the next long video already on YouTube's schedule still goes public at its slot."""
    from whatifs.org import risk as RK
    setting("PAUSED", "FALSE"); setting("UPLOAD_LOCK", "off")
    slot = core.iso(core.now_utc() + dt.timedelta(days=1))
    vid = PUB.yt_upload("x/EPDB5.mp4", "Title EPDB5", "D", [], publish_at=slot)
    core.store().append("Episodes", [{"episode_id": "EPDB5", "slot_et": slot, "status": "SCHEDULED", "yt_id": vid, "title": "Title EPDB5"}])
    RK.lock("FAKE_OTHER", "YouTube rejected 'Another video'", title="Another video")
    assert core.S("UPLOAD_LOCK") == "on"
    assert not _on_schedule(vid), f"uploads closed, yet {vid} stays on YouTube's schedule for {_on_schedule(vid)} (status {_row('EPDB5').get('status')})"


# ------------------------------------------------------------------ 5. the pause misses an upload with no Episodes row
def test_pause_leaves_an_upload_without_its_episodes_row_on_youtubes_schedule(setting):
    """A long video uploaded by a run that stopped before writing its Episodes row still goes public at its slot during his pause."""
    from whatifs import manage as MG
    setting("ANTI_MYTH_ON", "TRUE"); setting("PAUSED", "TRUE")
    slot = core.iso(core.now_utc() + dt.timedelta(days=2))
    vid = PUB.yt_upload(_readable("EPDB6.mp4"), "Title EPDB6", "D", ["t"], publish_at=slot, script_sha="abc", hd_gate=False)
    assert any(r.get("yt_id") == vid for r in core.store().rows("Upload_Hashes"))              # the ledger knows the upload
    assert not _row("EPDB6")                                                                   # the run stopped before its Episodes row
    asked = []; real = PUB.yt_set_privacy
    def rec(v, p, *a, **k): asked.append((v, p)); return real(v, p, *a, **k)
    PUB.yt_set_privacy = rec
    try: MG.hold_scheduled("paused")
    finally: PUB.yt_set_privacy = real
    assert (vid, "private") in asked, f"the pause never asked YouTube to hold {vid}; it goes public by itself at {_on_schedule(vid)}"


# ------------------------------------------------------------------ 6. a renewed review card still names a slot that has passed
def test_review_card_renewed_after_the_pause_still_names_the_slot_that_passed(setting):
    """After the Resume, his review card waits a fresh window but still says the video goes public on a slot that passed during the pause."""
    from whatifs import contract as CON
    setting("TWO_SCREENS_ON", "TRUE"); setting("UPLOAD_LOCK", "off"); setting("PAUSED", "FALSE")
    slot = "2026-12-19T15:00:00Z"
    with time_machine.travel(dt.datetime(2026, 12, 15, 10, 0, tzinfo=UTC), tick=False):
        vid = PUB.yt_upload("x/EPDB7.mp4", "Title EPDB7", "D", [], publish_at=slot)
        core.store().append("Episodes", [{"episode_id": "EPDB7", "slot_et": slot, "status": "UPLOADED", "yt_id": vid, "title": "Title EPDB7"}])
        CON.await_approval("EPDB7", vid, slot, "self-review")
    card = next(r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "review|EPDB7")
    assert CON._ist(slot) in card["text"], card["text"]
    with time_machine.travel(dt.datetime(2026, 12, 24, 9, 0, tzinfo=UTC), tick=False):
        NT.expire_defaults(now=core.now_utc())
        card = next(r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "review|EPDB7")
        assert card["status"] in ("OPEN", "QUEUED") and core.parse_iso(card["expires_at"]) > core.now_utc(), card     # renewed for a fresh window
        assert CON._ist(slot) not in card["text"], f"renewed card still says: ...{card['text'][-260:]}"
