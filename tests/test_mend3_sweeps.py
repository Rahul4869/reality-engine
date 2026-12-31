"""MEND3 M6 (Duet R6): the three sweeps that ask a DEFAULTED card again never approve or post for a card older than CARD_OLD_DAYS; a younger one is asked again as before. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json
from whatifs import core, notify as NT

def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def _card(kind, ep, days, default):
    made = core.now_utc() - dt.timedelta(days=days); aid = NT._new_id()
    core.store().append("Owner_Actions", [{"id": aid, "created": _iso(made), "tier": "now", "kind": kind, "episode_id": ep, "text": f"A {kind} card.",
                                           "buttons": json.dumps([["Approve", f"APPROVE {ep}"]]), "default_action": default, "expires_at": _iso(made + dt.timedelta(hours=24)),
                                           "status": "DEFAULTED", "answered_at": _iso(made + dt.timedelta(hours=24)), "answer": default, "channel": "",
                                           "delivered_at": "", "dedupe_key": f"{kind}|{ep}", "urgent": ""}])
    return aid

def _short(sid, days):
    made = core.now_utc() - dt.timedelta(days=days)
    core.store().append("Specials", [{"ts": _iso(made), "id": sid, "kind": "short", "status": "AWAITING_APPROVAL", "checks": "pass", "made": _iso(made), "title": "A test Short"}])

def _film(ep): core.store().append("Episodes", [{"episode_id": ep, "status": "AWAITING_APPROVAL", "title": "A test film", "notes": ""}])

def test_ready_sweep_never_posts_a_30_day_old_refused_short_and_asks_a_2_day_old_again(monkeypatch, setting):
    from whatifs import specials as SP
    setting("TWO_SCREENS_ON", "TRUE"); ran = []
    monkeypatch.setattr(SP, "_ready_silence", lambda row: ran.append(row["episode_id"]) or "posted")
    _short("SOLD", 30); _card("special_ready", "SOLD", 30, "posted after 24 hours when its checks passed")
    _short("SNEW", 2); _card("special_ready", "SNEW", 2, "posted after 24 hours when its checks passed")
    for _tick in range(3): SP.ready_sweep()
    assert ran == ["SNEW", "SNEW", "SNEW"]                                             # the old one: nothing posted at ticks 1-3

def test_eye_sweep_never_approves_a_30_day_old_film_and_asks_a_2_day_old_again(monkeypatch):
    from whatifs.org import floor as FL
    ran = []; monkeypatch.setattr(FL, "_approve_eye", lambda ep, msg=None: ran.append(ep) or False)
    _film("E_OLD"); _card("floor_eye", "E_OLD", 30, "approved by your silence")
    _film("E_NEW"); _card("floor_eye", "E_NEW", 2, "approved by your silence")
    for _tick in range(3): FL.eye_sweep()
    assert ran == ["E_NEW", "E_NEW", "E_NEW"]

def test_review_sweep_never_approves_a_30_day_old_film_and_asks_a_2_day_old_again(monkeypatch, setting):
    from whatifs import contract as CON
    setting("TWO_SCREENS_ON", "TRUE"); ran = []
    monkeypatch.setattr(CON, "approve_by_silence", lambda ep, row=None: ran.append(ep) or "refused: the uploads are locked")
    _film("R_OLD"); _card("creative_review", "R_OLD", 30, "approved by your silence")
    _film("R_NEW"); _card("creative_review", "R_NEW", 2, "approved by your silence")
    for _tick in range(3): CON.review_sweep()
    assert ran == ["R_NEW", "R_NEW", "R_NEW"]

def test_the_cell_at_0_asks_every_age_as_before(monkeypatch, setting):
    from whatifs import contract as CON
    setting("TWO_SCREENS_ON", "TRUE"); setting("CARD_OLD_DAYS", "0"); ran = []
    monkeypatch.setattr(CON, "approve_by_silence", lambda ep, row=None: ran.append(ep) or "")
    _film("R_OLD"); _card("creative_review", "R_OLD", 30, "approved by your silence")
    CON.review_sweep()
    assert ran == ["R_OLD"]

def test_too_old_reads_z_times_with_fractions_and_never_guesses():
    now = core.now_utc()
    assert NT.too_old({"created": (now - dt.timedelta(days=20)).strftime("%Y-%m-%dT%H:%M:%S.123Z")}, now)
    assert NT.too_old({"made": "", "ts": _iso(now - dt.timedelta(days=20))}, now, keys=("made", "ts"))
    assert not NT.too_old({"created": "not a time"}, now) and not NT.too_old({"created": _iso(now - dt.timedelta(days=3))}, now)
