"""JOB 16 (the settled sweep), point 3 (c): an old WhatsApp button, an old dashboard card or an old e-mail link on a matter that is already
settled answers ONCE, plainly, "already done" - what was done and when - changes nothing and starts no new card. The three roads:
WhatsApp (wa.handle_inbound -> dash.route -> notify.answer), the dashboard (dash.route, its Dash_Acks line) and the e-mail's one-tap link
(preview.yml -> preview.decide -> notify.answer, closed with preview.closing's words). Fake mode; nothing outside is called."""
import json
from whatifs import core, notify as NT, dash as DS, wa as WA, preview as PV
from tests.test_duet_settled_faces import live, row


def _settled_merge_card(monkeypatch, setting, n="61"):
    """A Merge card the tick closed because he closed the pull request on GitHub (his own case)."""
    from whatifs import builds as BD
    live(monkeypatch, setting); BD.ensure_registered()
    aid = BD.build_ready(n, "feature")
    monkeypatch.setattr(BD, "pr_state", lambda x: {"merged": False, "state": "closed", "checks": "green", "cross": False})
    assert BD.sweep() == 1
    return aid


def _plain_already(text, r):
    """What a plain 'already done' must hold: the word 'already', what was done (the row's answer) and when (its day), and no code word: never
    'Done:' (nothing was done now), never the row's id, never a status word in capitals."""
    t = str(text); d = core.parse_iso(r.get("answered_at"))
    when = d and any(w in t for w in (d.strftime("%Y-%m-%d"), f"{d.day} {d:%b}", f"{d:%b} {d.day}"))
    missing = [x for x, ok in (("'already'", "already" in t.lower()), ("what was done (" + str(r.get("answer")) + ")", str(r.get("answer")).lower() in t.lower()),
                               ("when", bool(when)), ("no 'Done:'", not t.startswith("Done:")), ("no id", r["id"] not in t),
                               ("no status word", not any(w in t for w in ("ANSWERED", "DEFAULTED", "EXPIRED"))))
               if not ok]
    return missing


def _wa_tap(monkeypatch, payload, text="Merge"):
    said = []
    monkeypatch.setattr(DS, "decrypt", lambda p, key_b64=None: p)
    monkeypatch.setattr(WA, "send_text", lambda t, kind=None, now=None: said.append(("text", t)) or "wamid.T")
    monkeypatch.setattr(WA, "send_buttons", lambda t, b, kind=None, now=None: said.append(("buttons", t)) or "wamid.T")
    monkeypatch.setattr(WA, "send_list", lambda t, b, rows, header="", kind=None, now=None: said.append(("list", t)) or "wamid.T")
    WA.handle_inbound({"messages": [{"id": "wamid.OLD" + str(len(core.store().rows("WA_Chat"))), "type": "interactive", "payload": payload, "text": text}], "statuses": []})
    return said


# ------------------------------------------------------------------ what WORKS: a stale tap changes nothing and starts no card (every road)
def test_an_old_tap_on_a_settled_card_changes_nothing_and_starts_no_card_on_any_road(monkeypatch, setting):
    aid = _settled_merge_card(monkeypatch, setting)
    before = [dict(r) for r in core.store().rows("Owner_Actions")]
    _wa_tap(monkeypatch, f"ACT|{aid}|0")
    DS.route(f"ACT|{aid}|1")
    PV.decide(f"ACT {aid} MERGE #61")
    after = [dict(r) for r in core.store().rows("Owner_Actions")]
    assert after == before, "a tap on a settled card changed or added a row"


# ------------------------------------------------------------------ GAP T1: WhatsApp answers "Done: <id> already ANSWERED"
def test_gap_t1_an_old_whatsapp_button_answers_plainly_already_done_what_and_when(monkeypatch, setting):
    """wa.handle_inbound (whatifs/wa.py:418) prefixes "Done: " to whatever dash.route answers, and notify.answer (notify.py:473) answers a
    settled row with f"{aid} already {status}". His phone reads "Done: A2026121108...  already ANSWERED": it says Done (nothing was done), shows
    a 24-digit id and a status word, and neither what was done nor when. MUST CHANGE: notify.py:473 (the plain line: what - the row's answer -
    and when) and wa.py:418 (no "Done:" for a tap on a settled card)."""
    aid = _settled_merge_card(monkeypatch, setting)
    said = _wa_tap(monkeypatch, f"ACT|{aid}|0")
    assert len(said) == 1, said                                                                 # answered once
    missing = _plain_already(said[0][1], row(aid))
    assert not missing, f"his phone read {said[0][1]!r}; it lacks {missing}"


def test_gap_t2_an_old_dashboard_card_answers_plainly_already_done_what_and_when(monkeypatch, setting):
    """dash.route ACT (whatifs/dash.py:496-502) returns (True, notify.answer(...)) - the Dash_Acks line his dashboard shows reads ok and
    "A2026... already ANSWERED". MUST CHANGE: notify.py:473 (as T1) and dash.py:502 (a settled card is not an ok act)."""
    aid = _settled_merge_card(monkeypatch, setting)
    ok, note = DS.route(f"ACT|{aid}|0")
    missing = _plain_already(note, row(aid))
    assert not missing and not ok, f"the dashboard said ok={ok} {note!r}; it lacks {missing}"


def test_gap_t3_an_old_email_link_answers_plainly_already_done_what_and_when(monkeypatch, setting):
    """The e-mail's one-tap link opens issue "ACT <id> <verb>"; preview.yml records it (preview.decide -> notify.answer) and closes the issue with
    preview.closing's words (whatifs/preview.py:154-155): "Not recorded again: this question was already answered or closed (answered). Your
    dashboard shows what was decided." - neither what was done nor when. MUST CHANGE: preview.py:154-155 (say the row's answer and its day)."""
    aid = _settled_merge_card(monkeypatch, setting)
    title = f"ACT {aid} MERGE #61"
    words = PV.closing(title, PV.decide(title))
    missing = _plain_already(words, row(aid))
    assert not missing, f"the issue was closed with {words!r}; it lacks {missing}"


def test_gap_t4_an_old_whatsapp_list_row_on_a_settled_card_says_what_was_done(monkeypatch, setting):
    """A row of an old 'Needs you' list (payload CARD|<id>) on a card that is settled: wa.send_card (whatifs/wa.py:265-277) sends the card's own
    words again with "(answered)" - the Merge question as if it were still asked, and not what happened. MUST CHANGE: wa.py:270-276."""
    aid = _settled_merge_card(monkeypatch, setting)
    said = _wa_tap(monkeypatch, f"CARD|{aid}", text="A change is ready")
    assert len(said) == 1, said
    missing = _plain_already(said[0][1], row(aid))
    assert not missing, f"his phone read {said[0][1]!r}; it lacks {missing}"
