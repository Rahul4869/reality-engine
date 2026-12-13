"""REST W3: a protective row (notify.PROTECTIVE: risk_gone) carries its taps on both screens while it is open, even past its time in a pause. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json
from whatifs import core, notify as NT, wa as WA


def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _plant(kind, days, buttons, default):
    made = core.now_utc() - dt.timedelta(days=days); aid = NT._new_id()
    core.store().append("Owner_Actions", [{"id": aid, "created": _iso(made), "tier": "now", "kind": kind, "episode_id": "", "text": f"A test row of {kind}.",
                                           "buttons": json.dumps(buttons), "default_action": default, "expires_at": _iso(made + dt.timedelta(hours=48)), "status": "OPEN",
                                           "answered_at": "", "answer": "", "channel": "", "delivered_at": "", "dedupe_key": f"{kind}|w3", "urgent": "1"}])
    return aid


GONE = [["I deleted it", "RISK MINE vid1"], ["Close the uploads now", "RISK CLOSE vid1"]]


def _said(monkeypatch):
    said = []
    monkeypatch.setattr(WA, "send_text", lambda t, kind=None, now=None: said.append(("text", t, [])) or "wamid.T")
    monkeypatch.setattr(WA, "send_buttons", lambda t, b, kind=None, now=None: said.append(("buttons", t, list(b))) or "wamid.T")
    monkeypatch.setattr(WA, "send_list", lambda t, b, rows, header="", kind=None, now=None: said.append(("list", t, list(rows))) or "wamid.T")
    return said


def test_a_late_risk_gone_in_a_pause_shows_its_taps_on_the_dashboard(setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("PAUSED", "TRUE"); setting("DASH_TIDY_ON", "TRUE")
    aid = _plant("risk_gone", 30, GONE, "the uploads close")
    from whatifs import dash as DS
    card = next(c for c in DS._alarms(True) if c["id"] == aid)
    assert set(card["buttons"]) == {"I deleted it", "Close the uploads now"}, card
    assert "the uploads close at the first check after the pause" in card["text"]                      # what happens with no tap stays said
    assert "Close the uploads now: no video goes up until you open them again" in card["text"]          # and what each tap does
    assert "If you don't tap" not in card["text"]                                                     # never a past time as if it were ahead


def test_a_late_risk_gone_in_a_pause_shows_its_taps_on_whatsapp(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); setting("PAUSED", "TRUE")
    aid = _plant("risk_gone", 30, GONE, "the uploads close")
    said = _said(monkeypatch); WA.send_card(aid)
    assert len(said) == 1 and said[0][0] == "buttons" and [t for t, _i in said[0][2]] == ["I deleted it", "Close the uploads now"], said
    assert "the uploads close at the first check after the pause" in said[0][1]


def test_a_late_row_of_another_kind_still_has_no_live_tap(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); setting("PAUSED", "TRUE")
    aid = _plant("uploads_private", 3, [["Seen", "SEEN"]], "")                                         # past its time a day ago: still listed, its tap gone as before
    from whatifs import dash as DS
    card = next(c for c in DS._alarms(True) if c["id"] == aid)
    assert card["buttons"] == {}, card
    said = _said(monkeypatch); WA.send_card(aid)
    assert said and said[0][0] == "text", said
