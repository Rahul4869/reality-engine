"""JOB 25 PART B (the desk's audit, 18 Dec 2026): every road by which a SHORT becomes public or changes in public, and where its gate can be walked
around. Each test is RED on the code as it is (main 6ea856a) and names in its docstring what the owner would see go wrong. Real offline Shorts
(tests/test_partb_d_release.py's `_eye_short`), the uploads that really leave counted. No keys, no network."""
import datetime as dt, json
from whatifs import core, release as REL, publish as PUB, notify as NT, launch as LA


def _row(sid): return next(r for r in core.store().rows("Specials") if r["id"] == sid)

def _made_short(monkeypatch, setting, sid):
    """One real offline Short, fully checked, waiting for his eye (the shipped SHORT_EYE_ON / TWO_SCREENS_ON); returns the counter of uploads."""
    from tests.test_partb_d_release import _eye_short
    n = _eye_short(monkeypatch, setting, sid)
    monkeypatch.setattr(LA, "uploads_open", lambda: True)          # uploads are open after his Resume (the upload check passed long ago)
    return n

def _good(sid):
    card = next(r for r in core.store().rows("Owner_Actions") if r.get("episode_id") == sid and r.get("kind") == "special_ready")
    return NT.answer(card["id"], f"SPECIAL GOOD {sid}")


def test_a_short_whose_title_carries_an_ask_goes_up_public_and_is_only_judged_after(monkeypatch, setting):
    """A Short whose title says "Subscribe" goes up public on YouTube at once, and the release sheet only notices the ask after viewers can see it."""
    sid = "SH209912180011"; n = _made_short(monkeypatch, setting, sid)
    core.store().update("Specials", "id", sid, {"title": "What if the Moon left tonight? Subscribe for part 2"})      # what a writer's reply can carry: no gate before the upload reads the title
    said = _good(sid)
    rec = next((r for r in REL.records(sid) if r["platform"] == "youtube"), {})
    sent = json.loads(rec.get("sent") or "{}"); title = (sent.get("snippet") or {}).get("title", ""); privacy = (sent.get("status") or {}).get("privacyStatus", "")
    bad = REL.text_issues("youtube", title)
    assert not (n["youtube"] and privacy == "public" and bad), (
        f"uploaded PUBLIC with a title the release sheet itself calls wrong ({bad}): '{title}' - its receipt, judged only after: {rec.get('receipts', {}).get('title')}; {said}")


def test_a_short_made_more_than_card_old_days_ago_is_posted_by_settle_at_the_first_tick_after_a_long_pause(monkeypatch, setting):
    """A Short made three weeks before his Resume and left waiting on the release sheet is posted by itself at the first tick after the Resume, though code promises that nothing that old is posted by a sweep."""
    sid = "SH209912180021"; n = _made_short(monkeypatch, setting, sid)
    core.store().update("Specials", "id", sid, {"status": "UPLOAD_WAITING (uploads are not confirmed open)"}); REL.queue(sid)      # handed to Publishing while uploads were not open
    made = core.parse_iso(_row(sid)["made"]); resume = made + dt.timedelta(days=20)                                    # > CARD_OLD_DAYS (14), < LADDER_WINDOW_DAYS (30)
    assert NT.too_old(_row(sid), resume, keys=("made", "ts"))                                                            # notify.py:174-177: "never ... posted ... by a sweep or a default"
    done = REL.settle(now=resume)                                                                                        # what manage.tick runs (manage.py:547) at the first tick after his Resume
    assert n["youtube"] == 0, f"settle posted a Short made {(resume - made).days} days ago, past CARD_OLD_DAYS ({core.S('CARD_OLD_DAYS')}): {done}; status {_row(sid)['status']}"


def test_his_good_posts_a_short_whose_own_ledger_shows_a_failed_measured_check(monkeypatch, setting):
    """A Short whose record says "pass" but whose newest check of the finished file says it does not move is posted on his Good, because the release rule re-reads only the two look checks."""
    sid = "SH209912180031"; n = _made_short(monkeypatch, setting, sid)
    core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": sid, "stage": "short_file", "feature": "short_moving", "status": "FAIL",
                                            "evidence": "the half second at 4.0 s does not change"}])                      # its own ledger, newest row: a MEASURED fault
    why = REL.rule(sid); said = _good(sid)
    assert n["youtube"] == 0, f"the release rule said '{why}' (nothing wrong) and the Short went up: {said}; status {_row(sid)['status']}"


def test_a_short_whose_upload_went_through_just_before_the_pause_is_uploaded_a_second_time_after_the_resume(monkeypatch, setting):
    """A Short whose upload reached YouTube just before his pause, its record not yet written, is uploaded again at the first tick after his Resume, so the same Short is public twice."""
    sid = "SH209912180041"; n = _made_short(monkeypatch, setting, sid)
    setting("ANTI_MYTH_ON", "TRUE")                                                                                     # the shipped value (tests/conftest.py runs the older tests with it off)
    from whatifs.org import audience as AUD
    row = _row(sid); core.store().update("Specials", "id", sid, {"status": "APPROVED"}); REL.queue(sid)              # release.approved -> _release: queued, then the upload
    cut = core.parse_iso(row["made"]) + dt.timedelta(minutes=5)
    path, _ = REL.master(row); tx = REL.texts(row)
    first = PUB.yt_upload(path, tx["youtube"]["title"], tx["youtube"]["description"], tx["youtube"]["tags"], short=True, now=cut,
                          script_sha=PUB.spoken_sha(AUD.spoken(row.get("script"))))                                     # release.py:456 - it went through; the job is cut before release.py:463 writes its id
    assert first and n["youtube"] == 1 and not REL.records(sid)[0].get("native_id")
    resume = cut + dt.timedelta(days=8)                                                                                  # paused 16 Dec, Resume 24 Dec: past publish.ORPHAN_H (72 h)
    REL.settle(now=resume)
    assert n["youtube"] == 1, f"the Short went up a second time {(resume - cut).days} days after its first upload {first} (ORPHAN_H {PUB.ORPHAN_H} h): {n}"
