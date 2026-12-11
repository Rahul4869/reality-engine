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
    assert "whatsapp: needs list" in faces(aid), faces(aid)                                       # GRIMM is still a draft: the card still asks
    old = (core.now_utc() - dt.timedelta(hours=100)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().update_where("Character_Sheets", {"hash": "hGRIMM"}, {"ts": old})
    assert SH.auto_lock() == 1
    assert faces(aid) == [] and counts()["needs"] == 0, (faces(aid), counts())
    assert NT.answer(aid, "APPROVE SHEET GRIMM").startswith(NT.ALREADY)                            # an old tap on it says it was settled, in plain words
