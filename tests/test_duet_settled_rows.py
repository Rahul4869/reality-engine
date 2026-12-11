"""JOB 16 (the settled sweep): cards and reminders whose matter is settled by a REAL SOURCE (his recharge, his lock of the portraits on the
dashboard or by the e-mail link, a key renewed, a held video no longer held) that the card never reads; two rows for one matter; numbers of
"what waits for you" that disagree between two faces. Fake mode; nothing outside is called."""
import datetime as dt
from whatifs import core, notify as NT, dash as DS, wa as WA, digests as DG, manage as MG, preview as PV
from tests.test_duet_settled_faces import live, row, faces, counts


def _open(kind):
    return [r for r in NT.open_rows() if r.get("kind") == kind]


# ------------------------------------------------------------------ GAP C1: the top-up reminder - a new row every day, and "I have recharged" closes none
def test_gap_c1_the_top_up_reminder_is_one_row_for_one_matter(monkeypatch, setting):
    """manage.money_check (manage.py:1813 and :1819) mails "Top-up reminder" with the key topup|<India day>, and an inform row stays open
    INFORM_KEEP_H = 336 hours (notify.py:55, :233-235): while a balance is low he gets a NEW row every day - fourteen open rows of one matter in the
    money group, and the morning message (digests.py:100) repeats the oldest two, with their old numbers. MUST CHANGE: manage.py:1813/1819 (one
    key for the matter, e.g. said_key, so the newest words replace the older row)."""
    live(monkeypatch, setting)
    for day in ("2026-12-09", "2026-12-10", "2026-12-11"):
        monkeypatch.setattr(NT, "_india_day", lambda d=day: d)
        NT.mail("topup", "Top-up reminder", f"<p>fal: about {day[-2:]} days of credit left.</p>", dedupe_key="topup|" + NT._india_day())
    assert len(_open("topup")) == 1, f"one matter (a low balance) stands as {len(_open('topup'))} open rows"


def test_gap_c1b_his_i_have_recharged_tap_settles_the_top_up_reminder_on_every_face(monkeypatch, setting):
    """His tap "I have recharged" (dash.route FUNDED|<service>|<USD> -> dash.funded, dash.py:941-953) adds to the service's cell and closes
    nothing: the reminder stays in the money group for 14 days and the morning message keeps saying "Top-up reminder ... days of credit left".
    MUST CHANGE: dash.py:952 (close the open topup rows naming that service) - or the next money_check, which re-reads the balance, closes them."""
    live(monkeypatch, setting)
    NT.mail("topup", "Top-up reminder", "<p>fal: about 2 days of credit left.</p>", dedupe_key="topup|" + NT._india_day())
    aid = _open("topup")[0]["id"]
    assert "whatsapp+mail: morning message" in faces(aid), faces(aid)
    ok, note = DS.route("FUNDED|fal|50")
    assert ok, note
    assert faces(aid) == [] and not _open("topup"), f"recharged, the reminder still stands: {faces(aid)}"


# ------------------------------------------------------------------ GAP C2: portraits locked on the dashboard or by the e-mail link - the card stays on WhatsApp
def _portraits(*chars):
    core.store().append("Character_Sheets", [{"ts": core.iso(), "character": c, "expression": "master", "hash": f"h{c}", "prompt": "p", "file": "drive:x",
                                              "status": "DRAFT", "approved_at": ""} for c in chars])
    NT.mail("sheets_review", "New Toybox Noir character masters to approve", "<p>Masters in your Drive.</p>",
            buttons=[(f"Approve {c}", f"APPROVE SHEET {c}") for c in chars], default="they lock by themselves", expires_h=72,
            dedupe_key=f"sheets|masters|{','.join(chars)}|{NT._india_day()}")
    return _open("sheets_review")[0]["id"]


def test_gap_c2_portraits_locked_on_the_dashboard_leave_the_whatsapp_list_and_the_count(monkeypatch, setting):
    """The dashboard skips sheets_review rows and builds its own card from tab Character_Sheets (dash.py:92 and :122-128). His "Lock these"
    there (dash.route LOCKSHEETS, dash.py:520-525) locks the portraits and leaves the sheets_review row OPEN: WhatsApp's "Needs you" list and
    the morning count still ask him to approve portraits that are locked. MUST CHANGE: dash.py:524-525 (close the open sheets_review rows once no
    portrait of theirs is a DRAFT) - or a sweep at the tick that does it for every road."""
    live(monkeypatch, setting)
    aid = _portraits("VALE")
    ok, note = DS.route("LOCKSHEETS|VALE")
    assert ok, note
    assert faces(aid) == [] and counts()["needs"] == 0, f"locked on the dashboard, still asked: {faces(aid)} {counts()}"


def test_gap_c2b_portraits_approved_by_the_email_link_leave_every_face(monkeypatch, setting):
    """The e-mail's own link opens issue "APPROVE SHEET VALE" (preview.yml -> preview.decide -> sheets.decide, sheets.py:201-207): the portraits
    are locked, the sheets_review row stays OPEN on WhatsApp. MUST CHANGE: sheets.py:206 (as C2)."""
    live(monkeypatch, setting)
    aid = _portraits("VALE")
    PV.decide("APPROVE SHEET VALE")
    assert faces(aid) == [], f"approved by the e-mail link, still asked: {faces(aid)}"


def test_gap_c2c_the_dashboard_and_whatsapp_count_the_same_portrait_card_the_same(monkeypatch, setting):
    """One sheets_review row for two characters is ONE decision on WhatsApp and in the morning message (notify.needs) and TWO cards on the
    dashboard (one a character, dash.py:122-128); WhatsApp's 'status' reply (wa.py:426) counts the dashboard's docket. MUST CHANGE: dash.py:122-128
    or notify.needs - one count of one matter on every face."""
    live(monkeypatch, setting)
    _portraits("VALE", "GRIMM")
    c = counts()
    assert c["docket"] == c["needs"] == c["morning"] == c["menu"], f"the faces count differently: {c}"


# ------------------------------------------------------------------ GAP C3: an expiry he marked Done comes back, urgent
def test_gap_c3_an_expiry_he_marked_done_never_comes_back(monkeypatch, setting):
    """caretaker.expiry_check (caretaker.py:82-96) sends the card "expires on ... How to renew" with ONE button, Done (verb RENEWED), 14 days and
    again 3 days before the date. No handler is registered for kind expiry (caretaker.register, caretaker.py:171-173, registers only policy): his
    Done closes the card and leaves the calendar row as it was, so 3 days before the OLD date an urgent card asks him again about the key he
    renewed. MUST CHANGE: caretaker.py:171-173 (register an answer for expiry that marks the calendar row renewed, or asks for its new date) and
    caretaker.py:90-91 (a row he marked renewed is not told again)."""
    from whatifs import caretaker as CT
    live(monkeypatch, setting)
    today = core.now_utc().date()
    core.store().append("Expiry_Calendar", [{"item": "Meta token (WA_TOKEN)", "expires": (today + dt.timedelta(days=10)).isoformat(), "renew": "Meta, Business settings", "reminded": ""}])
    CT.expiry_check(core.now_utc())
    first = _open("expiry"); assert len(first) == 1
    NT.answer(first[0]["id"], "RENEWED")                                                            # his Done: he renewed the key
    CT.expiry_check(core.now_utc() + dt.timedelta(days=8))
    back = _open("expiry")
    assert not back, f"he marked it Done; it came back: {[r['text'] for r in back]}"


# ------------------------------------------------------------------ GAP C4: a lost fix request's hold card never closes
def test_gap_c4_the_lost_fix_request_card_closes_when_the_video_is_no_longer_held(monkeypatch, setting):
    """manage.fix_sweep (manage.py:273-310, the mail at :299) mails contract_hold "A fix request did not run to its end" with the key fix_lost|<issue> and NO
    episode. contract_hold is a HOLD (no clock, notify.py:231); contract.hold_sweep (contract.py:1556-1567) closes only keys "contract|...".
    Once the video is fixed, killed or published by another road the card still asks him, for ever. MUST CHANGE: manage.py:299 (pass the
    episode) and contract.py:1563 (admit fix_lost| keys)."""
    from whatifs import contract as CON
    live(monkeypatch, setting)
    core.store().append("Episodes", [{"episode_id": "EP202612110002", "status": "HOLD_QC", "title": "x"}])
    NT.mail("contract_hold", "A fix request did not run to its end", "<p>Your fix request FIX EP202612110002 was started again 3 times and did not run to its end.</p>",
            dedupe_key="fix_lost|77")
    aid = _open("contract_hold")[0]["id"]
    core.store().update("Episodes", "episode_id", "EP202612110002", {"status": "KILLED"})
    CON.hold_sweep(); MG.tick()
    assert faces(aid) == [], f"the video is no longer held; the card still asks: {faces(aid)}"


# ------------------------------------------------------------------ GAP C5: the dashboard counts cover picks WhatsApp and the mail never show
def test_gap_c5_a_cover_pick_the_dashboard_counts_is_counted_on_every_face(monkeypatch, setting):
    """The dashboard builds a "Pick the cover" card for EVERY episode with Packaging_Tests rows before its pick deadline (dash.py:107-120), while
    a title_pick row - the one WhatsApp, the morning message and the evening mail count - is sent only for the first THUMB_APPROVAL_FIRST_N
    videos (packaging.py:112). His dashboard says 1 waits, his phone says 0 (and WhatsApp's 'status' reply, wa.py:426, says 1). MUST CHANGE:
    dash.py:107-120 (build the card only where a title_pick row stands) or packaging.py:112."""
    live(monkeypatch, setting)
    slot = (core.now_utc() + dt.timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Episodes", [{"episode_id": "EP202612110003", "status": "SCHEDULED", "title": "A case", "slot_et": slot, "yt_id": "vidX"}])
    core.store().append("Packaging_Tests", [{"episode_id": "EP202612110003", "yt_id": "vidX", "variant": k, "title": f"Title {k}", "thumb_text": k, "status": "LIVE" if k == "A" else "READY",
                                             "picked_by": "", "created": core.iso()} for k in "ABC"])
    c = counts()
    assert c["docket"] == c["needs"] == c["morning"] == c["menu"], f"the faces count differently: {c}"


# ------------------------------------------------------------------ GAP C6: a duty past its day stands as two cards
def test_gap_c6_a_duty_past_its_day_is_one_card_not_two(monkeypatch, setting):
    """duties.sweep (whatifs/org/duties.py:105-126) tells a duty 7 days before its day (key duty|<date>|<what>, no clock: notify.WAITS) and,
    when the day passed undone, sends a SECOND card (key duty_late|<date>|<what>) and leaves the first open: one duty is two rows on WhatsApp's
    list, two in the morning count, two on the dashboard (his Done on either closes both, duties._close). MUST CHANGE: duties.py:120-122 (the
    late card replaces the first, as memos._tell_owner does with _clear_cards)."""
    from whatifs.org import duties as DUT
    live(monkeypatch, setting); setting("DUTIES_ON", "TRUE")
    day = (core.now_utc() + dt.timedelta(days=3)).date().isoformat()
    core.store().append("Duties", [{"date": day, "what": "Re-read the fal price page", "where": "fal.ai", "cells": "", "done": "", "told": "", "late": "", "was": "", "every": ""}])
    DUT.sweep(core.now_utc())
    DUT.sweep(core.now_utc() + dt.timedelta(days=5))
    rows = _open("duty")
    assert len(rows) == 1, f"one duty stands as {len(rows)} open cards: {[r['dedupe_key'] for r in rows]}"
    assert counts()["needs"] == 1, counts()
