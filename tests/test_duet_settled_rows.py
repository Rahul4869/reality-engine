"""JOB 16 (the settled sweep), the cards JOB 19 mends: cards whose matter is settled by a REAL SOURCE (his lock of the portraits on the dashboard
or by the e-mail link, the clock's lock) that the card never read; two rows for one matter; numbers of "what waits for you" that disagree between
two faces. Fake mode; nothing outside is called. (C1, C1b, C3, C4 and C2c are not mended in JOB 19: their tests stay on branch duet/settled.)"""
import datetime as dt
from whatifs import core, notify as NT, dash as DS, wa as WA, digests as DG, manage as MG, preview as PV
from tests.test_duet_settled_faces import live, row, faces, counts


def _open(kind):
    return [r for r in NT.open_rows() if r.get("kind") == kind]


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


def test_c2_the_clock_lock_closes_the_card_and_a_card_with_a_portrait_still_a_draft_stays(monkeypatch, setting):
    """JOB 19 (12, C2): the clock's lock (sheets.auto_lock) settles the card as his taps do; a card about two characters stays while one of them is
    still a draft, and leaves once both are locked."""
    from whatifs import sheets as SH
    live(monkeypatch, setting); setting("SHEETS_DEFAULT_LOCK_H", "72")
    aid = _portraits("VALE", "GRIMM")
    assert DS.route("LOCKSHEETS|VALE")[0]
    assert "dashboard: group posted (open, with buttons)" in faces(aid), faces(aid)               # GRIMM is still a draft: the card stands, its taps too (G2, 22 Dec 2026: the portraits lock by themselves, so it is on no "Needs you" list)
    old = (core.now_utc() - dt.timedelta(hours=100)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().update_where("Character_Sheets", {"hash": "hGRIMM"}, {"ts": old})
    assert SH.auto_lock() == 1
    assert faces(aid) == [] and counts()["needs"] == 0, (faces(aid), counts())
    assert NT.answer(aid, "APPROVE SHEET GRIMM").startswith(NT.SETTLED)                            # an old tap on it says it was settled, in plain words (list R: the head's words, REVIEW1 A11; Duet's NT.ALREADY came with 4bb2f7a, left)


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


def test_c5_a_cover_pick_he_was_asked_is_one_card_on_every_face_and_leaves_with_his_pick(monkeypatch, setting):
    """JOB 19 (12, C5): where the pick card was sent (a title_pick row stands) the dashboard still shows its cover card - one on every face - and
    his pick on the dashboard settles all of them."""
    setting("CARDS_RULE_ON", "FALSE")      # G2 (22 Dec 2026): a cover is the pipeline's own choice now and his tap optional, counted nowhere (notify.OPTIONAL); this pins that the older lists agree on it
    from whatifs import packaging as PK
    live(monkeypatch, setting)
    slot = (core.now_utc() + dt.timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Episodes", [{"episode_id": "EP202612110004", "status": "SCHEDULED", "title": "A case", "slot_et": slot, "yt_id": "vidY"}])
    PK.record("EP202612110004", "vidY", [{"key": k, "title": f"Title {k}", "thumb_text": k} for k in "ABC"], {})
    assert any(c["id"] == "pick-EP202612110004" for c in DS._docket())
    c = counts(); assert c == {"needs": 1, "morning": 1, "menu": 1, "docket": 1}, c
    monkeypatch.setattr(PK, "_switch", lambda row: None)
    assert DS.route("PICK|EP202612110004|B")[0]
    c = counts(); assert c == {"needs": 0, "morning": 0, "menu": 0, "docket": 0}, c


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


def test_c6_his_done_on_the_first_card_still_closes_the_duty(monkeypatch, setting):
    """JOB 19 (12, C6): the first card is replaced by the late one, but his Done on the first (an old WhatsApp message) still closes the duty and
    every card of it - never "nothing was changed" while the duty stays open."""
    from whatifs.org import duties as DUT
    live(monkeypatch, setting); setting("DUTIES_ON", "TRUE")
    day = (core.now_utc() + dt.timedelta(days=3)).date().isoformat()
    core.store().append("Duties", [{"date": day, "what": "Re-read the fal price page", "where": "fal.ai", "cells": "", "done": "", "told": "", "late": "", "was": "", "every": ""}])
    DUT.sweep(core.now_utc())
    first = _open("duty")[0]["id"]
    DUT.sweep(core.now_utc() + dt.timedelta(days=5))
    NT.answer(first, "DONE")
    assert not _open("duty") and counts()["needs"] == 0, [r["dedupe_key"] for r in _open("duty")]
    assert str(next(r for r in core.store().rows("Duties") if r["what"] == "Re-read the fal price page").get("done") or "").strip()
