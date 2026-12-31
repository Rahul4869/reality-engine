"""27 Dec 2026: the five buttons on the weekly Studio card. "All clear" closes it and records nothing; the other four ask ONE short question
(which film, or which day - today first) and then call the function that sends the dated card (shown.claim, ypp.refused, ypp.income_stop,
risk.strike). Every road the taps travel - dashboard, mail link, WhatsApp word - calls the function once; a double tap acts once; no answer
leaves the card to lapse as before; a wrong completed tap is taken back by "All clear" within a day. Fake mode, no keys."""
import base64, datetime as dt, json, os
import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from tests.test_b_years_24dec import DAY, H, _at, _short
from whatifs import core, dash as DS, notify as NT, preview as PV, shown as SHOWN, unwatched as UNW, wa as WA, ypp as YPP
from whatifs.org import risk as RISK

T0 = dt.datetime(2027, 2, 1, 6, 0, tzinfo=dt.timezone.utc)      # a Monday, 11:30 in India the same day
TODAY = "2027-02-01"
BUTTONS = ["All clear", "A claim on a film", "The programme said no", "A warning about earnings", "A strike"]


def _setup(setting, monkeypatch):
    _NOW[0] = T0
    setting("TWO_SCREENS_ON", "TRUE"); setting("LASTDAY_ON", "TRUE"); setting("DUTIES_ON", "TRUE")
    setting("PAUSED", "FALSE"); setting("JUDGE_FROM", "2027-01-10T00:00:00Z"); setting("QUIET_HOURS_IST", "00:00-00:00")
    from whatifs import silence as SIL
    monkeypatch.setattr(SIL, "last_public", lambda now=None: T0 - DAY)
    _short("SH0", "OOOOOOOOOOO", "The old channel film", 90000, "2026-11-01T06:00:00Z")
    _short("SH1", "AAAAAAAAAAA", "The kettle film", 100, "2027-01-15T06:00:00Z")
    _short("SH2", "BBBBBBBBBBB", "The moon film", 200, "2027-01-20T06:00:00Z")
    _short("SH3", "CCCCCCCCCCC", "The river film", 300, "2027-01-25T06:00:00Z")


def _stubs(monkeypatch):
    calls = {"claim": [], "refused": [], "income": [], "strike": []}
    monkeypatch.setattr(SHOWN, "claim", lambda vid, when, title="", now=None: calls["claim"].append((vid, str(when)[:10], title)) or "Aclaimresult1")
    monkeypatch.setattr(YPP, "refused", lambda when, later=False, now=None: calls["refused"].append((str(when)[:10], later)) or "Arefusedres1")
    monkeypatch.setattr(YPP, "income_stop", lambda when, stage="warned", now=None: calls["income"].append((str(when)[:10], stage)) or "Aincomeres1")
    monkeypatch.setattr(RISK, "strike", lambda when, vid="", now=None: calls["strike"].append((str(when)[:10], vid)) or "Astrikeres1")
    return calls


def _rows(kind=None):
    return [r for r in core.store().rows("Owner_Actions") if kind is None or r.get("kind") == kind]


def _weekly(at=None):
    with _at(at or _NOW[0]): assert UNW.studio_week() == 1
    return [r for r in _rows("studio_week") if r.get("status") in ("OPEN", "QUEUED") and "undo" not in str(r.get("dedupe_key"))][-1]


def _btn(row, label):
    btns = json.loads(row["buttons"])
    return next((i, v) for i, (l, v) in enumerate(btns) if l == label)


def _followups(parent_id):
    return [r for r in _rows("studio_week") if str(r.get("dedupe_key") or "").startswith(f"studio_look|{parent_id}|") and r.get("status") in ("OPEN", "QUEUED")]


def _by_label(row, label): return [i for i, (l, _v) in enumerate(json.loads(row["buttons"])) if l == label][0]


_wa_n = [0]


_NOW = [T0]      # the hour a tap happens at; a test moves it (the undo after a day)


def _tap(row, label, road, monkeypatch=None):
    i, verb = _btn(row, label)
    with _at(_NOW[0]):
        if road == "dash":
            ok, note = DS.route(f"ACT|{row['id']}|{i}"); assert ok, note; return note
        if road == "mail":
            return PV.decide(f"ACT {row['id']} {verb}")
        assert road == "wa"
        _wa_n[0] += 1
        key = base64.b64encode(bytes(range(32))).decode(); monkeypatch.setenv("WA_RELAY_KEY", key); n = os.urandom(12)
        c = AESGCM(base64.b64decode(key)).encrypt(n, json.dumps({"messages": [{"id": f"wamid.week{_wa_n[0]}", "type": "text", "payload": f"ACT|{row['id']}|{i}"}]}).encode(), None)
        WA.handle_inbound(json.dumps({"c": base64.b64encode(c).decode(), "n": base64.b64encode(n).decode()}))
        return ""


def _nothing(calls):
    assert all(not v for v in calls.values()), calls


# ------------------------------------------------------------------ the weekly card itself
def test_the_weekly_card_has_the_five_buttons_and_all_clear_records_nothing(setting, monkeypatch):
    _setup(setting, monkeypatch); setting("STUDIO_LOOK_MONTH", T0.strftime("%Y-%m")); calls = _stubs(monkeypatch); card = _weekly()
    labels = [l for l, _v in json.loads(card["buttons"])]
    assert labels == BUTTONS, labels
    assert len(card["text"]) <= 220 and "https://studio.youtube.com" in card["text"] and NT.asks_him(card)
    _tap(card, "All clear", "dash"); _nothing(calls)
    closed = next(r for r in _rows("studio_week") if r["id"] == card["id"])
    assert closed["status"] == "ANSWERED" and not _followups(card["id"])


def test_an_old_done_tap_still_closes_the_weekly_card(setting, monkeypatch):
    _setup(setting, monkeypatch); calls = _stubs(monkeypatch); card = _weekly()
    NT.answer(card["id"], "DONE"); _nothing(calls)
    assert next(r for r in _rows("studio_week") if r["id"] == card["id"])["status"] == "ANSWERED"


# ------------------------------------------------------------------ a claim: which film, then shown.claim
@pytest.mark.parametrize("road", ("dash", "mail", "wa"))
def test_a_claim_asks_which_film_and_calls_claim_once_on_every_road(setting, monkeypatch, road):
    _setup(setting, monkeypatch); calls = _stubs(monkeypatch); sent = []
    if road == "wa":
        monkeypatch.setattr(WA, "send_list", lambda *a, **k: sent.append(("list", a)) or "wamid.x")
        monkeypatch.setattr(WA, "send_buttons", lambda *a, **k: sent.append(("buttons", a)) or "wamid.x")
    card = _weekly(); _tap(card, "A claim on a film", road, monkeypatch); _nothing(calls)
    q, = _followups(card["id"]); t = q["text"]
    assert "The river film" in t and "The moon film" in t and "The kettle film" in t and "old channel" not in t, t
    assert [l for l, _v in json.loads(q["buttons"])] == ["Film 1", "Film 2", "Film 3"]
    if road == "wa": assert sent and "Film 1" in json.dumps(sent), "the question itself comes back on WhatsApp as its reply"
    _tap(q, "Film 2", road, monkeypatch)
    assert calls["claim"] == [("BBBBBBBBBBB", TODAY, "The moon film")], calls


# ------------------------------------------------------------------ the three dates: which day, then the dated card
@pytest.mark.parametrize("label,fn,key", (("The programme said no", "refused", "refused"), ("A warning about earnings", "income_stop", "income"),
                                          ("A strike", "strike", "strike")))
@pytest.mark.parametrize("road,ago", (("dash", 2), ("mail", 0), ("wa", 5)))
def test_a_date_button_asks_the_day_and_calls_its_function_once(setting, monkeypatch, label, fn, key, road, ago):
    _setup(setting, monkeypatch); calls = _stubs(monkeypatch); card = _weekly()
    _tap(card, label, road, monkeypatch); _nothing(calls)
    q, = _followups(card["id"])
    labels = [l for l, _v in json.loads(q["buttons"])]
    assert labels[0].startswith("Today") and "01 Feb" in labels[0], labels          # today is the first tap: the default day
    assert labels[-1] == "All clear" and len(labels) == 10, labels                    # nine days and All clear: a WhatsApp list holds ten
    day = (dt.date(2027, 2, 1) - dt.timedelta(days=ago)).strftime("%d %b")
    _tap(q, f"Today {day}" if ago == 0 else day, road, monkeypatch)
    want = (dt.date(2027, 2, 1) - dt.timedelta(days=ago)).isoformat()
    if key == "refused": assert calls["refused"] == [(want, False)], calls
    elif key == "income": assert calls["income"] == [(want, "warned")], calls
    else: assert calls["strike"] == [(want, "")], calls


# ------------------------------------------------------------------ double taps, no answer, All clear on the question
def test_a_double_tap_acts_once_on_the_dashboard_and_by_mail(setting, monkeypatch):
    _setup(setting, monkeypatch); calls = _stubs(monkeypatch); card = _weekly()
    i, _v = _btn(card, "A claim on a film")
    with _at(_NOW[0]):
        assert DS.route(f"ACT|{card['id']}|{i}")[0]
        ok, note = DS.route(f"ACT|{card['id']}|{i}"); assert not ok and "already settled" in note.lower(), note
    assert len(_followups(card["id"])) == 1
    q, = _followups(card["id"]); j, _v2 = _btn(q, "Film 1")
    with _at(_NOW[0]):
        assert DS.route(f"ACT|{q['id']}|{j}")[0]
        ok, _n = DS.route(f"ACT|{q['id']}|{j}"); assert not ok
    assert len(calls["claim"]) == 1, calls
    _NOW[0] = T0 + 7 * DAY
    with _at(_NOW[0]): UNW.studio_week()
    card2 = [r for r in _rows("studio_week") if r.get("status") in ("OPEN", "QUEUED") and "undo" not in str(r.get("dedupe_key"))][-1]
    _tap(card2, "The programme said no", "mail")
    q2, = _followups(card2["id"]); _tap(q2, json.loads(q2["buttons"])[0][0], "mail")
    assert len(calls["refused"]) == 1, calls
    PV.decide(f"ACT {q2['id']} {_btn(q2, json.loads(q2['buttons'])[0][0])[1]}")
    assert len(calls["refused"]) == 1, calls


def test_no_answer_leaves_the_weekly_card_to_lapse_as_before_and_records_nothing(setting, monkeypatch):
    _setup(setting, monkeypatch); calls = _stubs(monkeypatch); card = _weekly()
    _tap(card, "A strike", "dash"); q, = _followups(card["id"])
    with _at(T0 + 25 * H): NT.expire_defaults()
    assert not [r for r in _rows("studio_week") if r["id"] == q["id"] and r.get("status") in ("OPEN", "QUEUED")], "the unanswered question leaves by itself"
    _nothing(calls)
    with _at(T0 + 7 * DAY + 2 * H): UNW.studio_week()
    assert len([r for r in _rows("studio_week") if r.get("dedupe_key") == "studio_look"]) == 2, "the next week's look still comes on its weekday"
    _nothing(calls)


def test_all_clear_on_the_day_question_records_nothing(setting, monkeypatch):
    _setup(setting, monkeypatch); calls = _stubs(monkeypatch); card = _weekly()
    _tap(card, "A warning about earnings", "wa", monkeypatch); q, = _followups(card["id"])
    _tap(q, "All clear", "wa", monkeypatch); _nothing(calls)
    assert next(r for r in _rows("studio_week") if r["id"] == q["id"])["status"] == "ANSWERED"


# ------------------------------------------------------------------ taken back within a day, where the function allows it
def test_a_wrong_claim_tap_is_taken_back_by_all_clear_within_a_day(setting, monkeypatch):
    _setup(setting, monkeypatch)      # no stubs: the real shown.claim and its dated card
    card = _weekly(); _tap(card, "A claim on a film", "dash"); q, = _followups(card["id"])
    _tap(q, "Film 1", "dash")
    made, = [r for r in _rows("film_changed") if r.get("dedupe_key") == "film_changed|CCCCCCCCCCC|claim" and r.get("status") in ("OPEN", "QUEUED")]
    assert "dispute" in made["text"].lower()
    undo, = [r for r in _followups(q["id"]) if "undo" in str(r.get("dedupe_key"))]
    _tap(undo, "All clear", "dash")
    assert next(r for r in _rows("film_changed") if r["id"] == made["id"])["status"] == "ANSWERED", "the dated card is closed"
    import json as _js
    from whatifs.core import S as _S
    matters = _js.loads(_S("LASTDAY") or "{}")
    assert not [m for m in matters.values() if m.get("dedupe") == "film_changed|CCCCCCCCCCC|claim"], "its one repeat will not come either"


def test_all_clear_after_a_day_takes_nothing_back(setting, monkeypatch):
    _setup(setting, monkeypatch)
    card = _weekly(); _tap(card, "A claim on a film", "dash"); q, = _followups(card["id"])
    _tap(q, "Film 1", "dash")
    undo, = [r for r in _followups(q["id"]) if "undo" in str(r.get("dedupe_key"))]
    _NOW[0] = T0 + 25 * H
    _tap(undo, "All clear", "dash")
    assert any(r.get("status") in ("OPEN", "QUEUED") for r in _rows("film_changed") if r.get("dedupe_key") == "film_changed|CCCCCCCCCCC|claim"), "a day on, the card stands as it was sent"


def test_a_wrong_refused_and_strike_tap_are_taken_back_the_same_way(setting, monkeypatch):
    from whatifs import proof as PRF
    from whatifs.core import S as _S
    _setup(setting, monkeypatch); monkeypatch.setattr(PRF, "appeal", lambda **k: {"link": "https://example.invalid/appeal.mp4"})
    for label, kind, key in (("The programme said no", "ypp_tier", "ypp_tier|refused|2027-02-01|first"),
                             ("A strike", "risk_lock", "risk_lock|strike|2027-02-08")):
        card = _weekly(); _tap(card, label, "dash"); q, = _followups(card["id"])
        _tap(q, json.loads(q["buttons"])[0][0], "dash")
        made, = [r for r in _rows(kind) if r.get("dedupe_key") == key and r.get("status") in ("OPEN", "QUEUED")]
        undo, = [r for r in _followups(q["id"]) if "undo" in str(r.get("dedupe_key"))]
        _tap(undo, "All clear", "dash")
        assert next(r for r in _rows(kind) if r["id"] == made["id"])["status"] == "ANSWERED", label
        assert not [m for m in json.loads(_S("LASTDAY") or "{}").values() if m.get("dedupe") == key], label
        _NOW[0] = T0 + 7 * DAY      # the next week's card, for the second tap


# ------------------------------------------------------------------ the older weekly card of the duties carries the same buttons
def test_the_duties_weekly_card_answers_the_same_way_by_mail(setting, monkeypatch):
    from whatifs.org import duties as DUT
    _setup(setting, monkeypatch); calls = _stubs(monkeypatch)
    with _at(T0): DUT.sweep()
    card, = [r for r in _rows("duty") if r.get("dedupe_key") == DUT.STUDIO_KEY and r.get("status") in ("OPEN", "QUEUED")]
    assert [l for l, _v in json.loads(card["buttons"])] == BUTTONS
    _tap(card, "A strike", "mail"); q, = _followups(card["id"])
    _tap(q, json.loads(q["buttons"])[0][0], "mail")
    assert calls["strike"] == [(TODAY, "")], calls
