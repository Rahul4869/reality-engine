"""1 Jan 2027 (his item 1882: "only the most important ones"): a message goes out only for what he alone can mend, a decision only he can take, a real hit, and once on Sunday; each by one road; the rest stands on his dashboard.
And the monthly auditor, which from 2 January reads the pipeline's numbers when nobody else does."""
import base64, datetime as dt, json

import pytest

from tests.test_asks_22dec import EVENING, GO, SEEN, _row, on, sent  # noqa: F401  (the two fixtures)
from whatifs import core, caretaker as CT, dash as DS, digests as DG, models as M, notify as NT, publish as PUB, quietday as QD, steward as STW, wa as WA
from whatifs.org import audit as AUD

NOW = core.now_utc

@pytest.fixture
def few(on, monkeypatch):
    for k, v in (("MESSAGES_FEW_ON", "TRUE"), ("DAILY_BRIEF_ON", "FALSE"), ("DIGEST_WA_ON", "TRUE"), ("DIGEST_WEEKLY_DAY", "Sun"), ("DIGEST_DAILY_HOUR_IST", "8")): on(k, v)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    return on

def card(kind, text="One thing waits for you.", buttons=GO, key="", **kw): return NT.send(kind, text, buttons, tier=kw.pop("tier", "now"), default=kw.pop("default", "it waits"), dedupe_key=key or f"{kind}|1", **kw)
def went(sent): return len(sent["texts"]) + len(sent["lists"]), len(sent["mails"])

# ------------------------------------------------------------------ 1. which matter takes which road
@pytest.mark.parametrize("kind,road", [("pipeline_stop", "both"), ("money_stop", "both"), ("uploads_private", "both"), ("policy", "both"), ("google_signin_dead", "both"), ("recharge", "both"), ("audit_p0", "one"), ("kids_flag", "one"),
                                       ("contract_hold", "one"), ("copyright_claim", "one"), ("breakout", "one"), ("org_watchdog", "board"), ("budget", "board"), ("budget_pct", "board"), ("model_new", "board"), ("advisor", "board"),
                                       ("clip_family_new", "board"), ("build_ready", "board"), ("api_drift", "board"), ("strategy", "board")])
def test_each_kind_has_its_road(few, kind, road): assert NT.road({"kind": kind, "text": "x", "tier": "now", "buttons": json.dumps([list(b) for b in GO])}) == road

def test_every_kind_has_a_road_and_nothing_that_stops_the_films_is_silent(few):
    for k in NT.KINDS: assert NT.road({"kind": k, "text": "x", "tier": "now", "buttons": "[]"}) in (NT.BOTH, NT.ONE, NT.BOARD), k
    for k in NT.TWICE:
        row = {"kind": k, "text": "x", "tier": "now", "buttons": json.dumps([list(b) for b in GO])}
        if k in ("model_dead", "model_preview_only"): assert NT.reason(row) == NT.OWN and NT.road(row) == NT.BOARD, k      # a model it replaces by itself; with nothing to replace it the next line holds
        else: assert NT.road(row) == NT.BOTH, k
    for text in ("Both makers of your films' moving clips have stopped (a, b). No film goes out until one of them is back.", "no approved replacement fits the price rule"): assert NT.road({"kind": "model_dead", "text": text, "buttons": "[]"}) != NT.BOARD
    assert NT.road({"kind": "a_kind_nobody_described", "text": "x", "buttons": json.dumps([list(b) for b in GO])}) != NT.BOARD      # never lost

def test_what_stops_the_films_goes_by_both_roads_and_a_decision_by_one(few, sent):
    card("money_stop", "The month's money is used. No film is made until you choose."); assert went(sent) == (1, 1)
    a = card("contract_hold", "A film is held by a check."); assert went(sent) == (2, 1) and _row(a)["channel"] == "whatsapp"

def test_the_mail_carries_it_when_whatsapp_did_not(few, sent, monkeypatch):
    monkeypatch.setattr(WA, "send_action", lambda row: ""); a = card("contract_hold", "A film is held by a check.")
    assert went(sent) == (0, 1) and _row(a)["channel"] == "email"

def test_whatsapp_took_it_and_could_not_deliver_it_so_the_mail_follows_once(few, sent):
    a = card("contract_hold", "A film is held by a check."); assert went(sent)[1] == 0
    core.store().append("WA_Outbox", [{"ts": core.iso(), "action_id": a, "wamid": "wamid.2", "status": "failed"}])
    assert NT.mail_instead() == 1 and NT.mail_instead() == 0 and went(sent)[1] == 1

def test_what_the_pipeline_mends_or_decides_itself_sends_nothing_and_stands_on_the_dashboard(few, sent):
    for k in ("org_watchdog", "model_new", "budget_pct", "strategy", "advisor"): assert _row(card(k, buttons=SEEN))["kind"] == k
    assert went(sent) == (0, 0)

def test_the_same_matter_is_not_said_again_within_the_week(few, sent):
    """A matter that still waits is not said again (the Sunday message names it); one that closed by time and comes back is said again only after a week."""
    say = lambda: card("expiry", "A key ends soon.", key="expiry|a key"); row = lambda **k: core.store().update("Owner_Actions", "id", a, k)
    a = say(); n = went(sent); assert n[0] == 1 and say() == a and went(sent) == n
    row(status="EXPIRED"); assert say() == a and went(sent) == n
    row(status="EXPIRED", delivered_at=core.iso(NOW() - dt.timedelta(days=8))); say(); assert went(sent)[0] == n[0] + 1

def test_the_switch_off_is_the_old_road(few, sent):
    few("MESSAGES_FEW_ON", "FALSE"); card("contract_hold", "A film is held by a check."); assert went(sent)[1] == 1

# ------------------------------------------------------------------ 2. no daily message, one on Sunday
def _at(day, hour): return dt.datetime(2027, 1, day, hour, 0, tzinfo=NT.IST).astimezone(dt.timezone.utc)      # 3 Jan 2027 is a Sunday

def test_no_morning_message_and_one_on_sunday(few):
    assert not DG.due("daily", _at(4, 9)) and DG.due("weekly", _at(3, 9)); few("DAILY_BRIEF_ON", "TRUE"); assert DG.due("daily", _at(4, 9))

def test_the_sunday_message_goes_by_one_road(few, monkeypatch):
    out = []; monkeypatch.setattr(WA, "push", lambda kind, row=None, now=None, text="", label="": out.append(("wa", label, text)) or "wamid.9"); monkeypatch.setattr(PUB, "email", lambda *a, **k: out.append(("mail",)) or True)
    assert DG._send_new("weekly", _at(3, 9))["via"] == "whatsapp" and [x[0] for x in out] == ["wa"] and out[0][1] == "Your week" and len(out[0][2].splitlines()) <= 8
    monkeypatch.setattr(WA, "push", lambda *a, **k: ""); assert DG._send_new("weekly", _at(10, 9))["via"] == "email" and out[-1] == ("mail",)
    monkeypatch.setattr(PUB, "email", lambda *a, **k: False); core.set_setting("DIGEST_WEEKLY_SENT", ""); assert DG._send_new("weekly", _at(17, 9))["via"] == "none" and not core.S("DIGEST_WEEKLY_SENT")      # the next tick tries again

def test_what_waited_for_the_morning_message_is_stamped_by_the_dashboard(few, monkeypatch):
    from whatifs.org import desk, strategy
    n = []; monkeypatch.setattr(strategy, "briefed", lambda now=None: n.append("briefed")); monkeypatch.setattr(desk, "went", lambda now=None: n.append("went"))
    assert DG.board_told(_at(4, 7)) is False and DG.board_told(_at(4, 9)) is True and n == ["briefed", "went"] and DG.board_told(_at(4, 12)) is False
    few("DAILY_BRIEF_ON", "TRUE"); assert DG.board_told(_at(5, 9)) is False      # the message stamps it itself

def test_no_evening_mail(few, sent): card("budget", "A figure.", SEEN, tier="digest"); assert NT.digest(EVENING) is False and sent["mails"] == []

# ------------------------------------------------------------------ 3. the outside clock while the pipeline is paused on purpose
class _KV:
    def __init__(self, v): self.v = {"wd_status": json.dumps({"at": core.iso(), "seen": "runs", **({"v": v} if v else {})})}
    def get(self, k): return self.v.get(k, "")
    def put(self, k, v, *a, **kw): self.v[k] = v; return 200

@pytest.mark.parametrize("paused,ver,says", [("TRUE", 0, False), ("FALSE", 0, True), ("TRUE", 2, True)])
def test_a_pause_on_purpose_is_no_standstill(monkeypatch, setting, paused, ver, says):
    made_up = base64.b64encode(bytes(range(32))).decode()
    for k, v in {"WA_RELAY_KEY": made_up, "WA_PHONE_ID": "1", "WA_TOKEN": "t", "OWNER_WA": "2"}.items(): monkeypatch.setenv(k, v)
    setting("PAUSED", paused); kv = _KV(ver); CT.clock_letter(kv, ver); l = DS.decrypt(json.loads(kv.v["wd_letter"]))
    assert bool(l.get("silent")) is says and l["refused"]

# ------------------------------------------------------------------ 4. small mends
def test_half_a_model_name_is_no_page():
    page = '<a href="/models/acme/zeta/image-to-video">z</a> zeta/image-to-video <b>fal-ai/solo/image-to-video</b>'
    assert STW._fal_ids(page) == ["acme/zeta/image-to-video", "fal-ai/solo/image-to-video"]

def test_a_card_says_what_each_of_its_taps_does():
    from whatifs import plain as PL
    row = lambda *b, kind="special_ready": {"kind": kind, "text": "x", "default_action": "it waits", "buttons": json.dumps([list(x) for x in b])}
    assert PL.words(row(("Approve", "APPROVE SP1"), ("Remake", "REMAKE SP1")))["means"] == "Approve: it goes out. Remake: it is made once more."
    assert PL.words(row(("Use the preview", "PREVIEW judge"), ("OK", "OK"), kind="model_preview_only"))["means"] == "Use the preview: the pipeline works with it from now on. OK: nothing changes."
    assert "means" not in PL.words(row(("Turn it", "AN UNKNOWN VERB"), ("OK", "OK"))) and "means" not in PL.words(row(("OK", "OK")))      # a tap nobody described says nothing wrong; the card's own text stands under it

def test_two_duties_do_not_stand_under_one_title():
    from whatifs import plain as PL
    say = lambda k, t: PL.words({"kind": k, "text": t, "buttons": json.dumps([["Done", "DONE"]]), "default_action": "it waits"})["title"]
    assert say("duty", "Open Studio: any warning, claim or message? https://studio.example : look at the bell.") == "Open Studio: any warning, claim or message?"
    assert say("recharge", "Recharge Claude: USD 20 (about Rs 2,378) for a month. The free credit ends on 10 January; then it stops.") == "Recharge Claude: USD 20 (about Rs 2,378) for a month"
    assert say("duty", "LATE - a duty of yours was due on 2026-12-12 and is not done: Renew the key of the mail. It ends soon.") == "Renew the key of the mail"
    assert say("duty", "x" * 200) == "A dated duty of yours"

# ------------------------------------------------------------------ 4b. a card whose matter is over does not stay
def test_a_stop_of_last_month_and_a_duty_another_credit_pays_close_by_themselves(few, monkeypatch):
    from whatifs import governor as G, settle as SET
    from whatifs.org import finance as FI
    now = core.parse_iso("2027-01-01T04:00:00Z"); monkeypatch.setattr(G, "now_utc", lambda: now); monkeypatch.setattr(FI, "free_until", lambda n=None: "2027-01-10")
    row = lambda kind, key: {"kind": kind, "dedupe_key": key, "text": "x"}
    assert SET.settled(row("pipeline_stop", "pipeline_stop|machine_base|2026-12")) == SET.settled(row("pipeline_stop", "pipeline_stop|machine|2026-12")) == "its month is over"
    for key in ("pipeline_stop|machine_base|2027-01", "pipeline_stop|fails", "pipeline_stop|channel_unnamed", "pipeline_stop|stall|2026-11-10T14:50:00Z"): assert SET.settled(row("pipeline_stop", key)) == "", key      # a stop that lasts is never closed by the calendar
    assert SET.settled(row("duty", "duty_late|2026-12-12|Claude API credit: the line ends 13 Dec")) == "a later free credit pays Claude now"
    assert SET.settled(row("duty", "duty_late|2026-12-12|Renew the key")) == SET.settled(row("duty", "studio_look")) == ""
    monkeypatch.setattr(FI, "free_until", lambda n=None: "2026-12-12"); assert SET.settled(row("duty", "duty_late|2026-12-12|Claude API credit: the line ends 13 Dec")) == ""      # nothing pays: it stays his

def test_one_matter_stands_once_in_needs_you_and_a_pause_says_no_false_cause(few, monkeypatch):
    monkeypatch.setattr(DS, "_balance_rows", lambda: [{"id": "claude", "name": "Claude", "state": "LOW", "until": "2027-01-10", "url": ""}])
    assert [n["kind"] for n in DS._needs_list(True)].count("balance") == 1      # alone it is said
    NT.send("recharge", "Recharge Claude: USD 20 for a month. The free credit ends on 10 January.", [("Seen", "SEEN")], tier="now", default="the stand-in writes", dedupe_key="recharge|claude_end|2027-01-10")
    assert [n["kind"] for n in DS._needs_list(True) if n["kind"] in ("balance", "recharge")] == ["recharge"]
    NT.send("pipeline_stop", "No long video was made in 7 days. The pipeline tries again at every run.", tier="now", dedupe_key="pipeline_stop|stall|never")
    seen = lambda: any("No long video was made" in i["text"] for i in DS._info_list(True, [])[0])
    monkeypatch.setattr("whatifs.manage.paused", lambda: False); assert seen()
    monkeypatch.setattr("whatifs.manage.paused", lambda: True); assert not seen()

# ------------------------------------------------------------------ 5. the auditor: the films of the story road, monthly from its day, a second look when the first saw hardly a film
T = lambda d, m=1: dt.datetime(2027, m, d, 17, 30, tzinfo=dt.timezone.utc)

@pytest.fixture
def auditor(setting, monkeypatch):
    for k, v in (("AUDITOR_FROM", "2027-01-02"), ("AUDIT_EVERY_M", "2"), ("AUDIT_MONTH", "2026-12:done"), ("YT_CHANNEL_REPLACED_AT", "2026-12-27T11:10:00Z"), ("MESSAGES_FEW_ON", "TRUE"), ("CARDS_RULE_ON", "TRUE"), ("TWO_SCREENS_ON", "TRUE")): setting(k, v)
    box = {"asked": [], "findings": [{"title": "Two films cost twice what they should", "evidence": ["tab:Cost_Log", "whatifs/costguard.py"], "impact": "money", "size": "Rs 300", "severity": "P1", "suggested": "look at the second clip"}]}
    def ask(role, system, prompt, **k): box["asked"].append(prompt); M._note_call("claude", "opus", "fake-opus"); return {"findings": list(box["findings"])}
    monkeypatch.setattr(M, "ask", ask); return box

def film(i, at="2027-01-03T12:00:00Z", views="40", kind="setfilm"): core.store().append("Specials", [{"ts": at, "made": at, "id": i, "kind": kind, "title": "A SECRET TITLE", "yt_id": "y" + i, "status": "POSTED", "views_7d": views, "sec": "700"}])

def test_from_its_day_the_audit_is_monthly_whatever_the_cadence_says(auditor, setting):
    assert AUD.run(T(1)) is None and AUD.run(T(2))["ran"] and len(auditor["asked"]) == 1
    setting("AUDITOR_FROM", ""); setting("AUDITOR_ON", "TRUE"); core.set_setting("AUDIT_MONTH", "2026-12:done"); assert AUD.run(T(3)) is None      # by the switch alone the cadence still counts

def test_an_audit_that_saw_hardly_a_film_looks_once_more_when_three_have_viewers(auditor):
    assert AUD.run(T(2))["ran"] and core.S("AUDIT_MONTH") == "2027-01:early" and AUD.run(T(3)) is None
    film("F1"); film("F2", kind="short"); film("F3", views="0"); film("OLD", at="2026-12-01T12:00:00Z"); assert AUD.run(T(9)) is None      # two with viewers; one of the old channel is not ours
    film("F4"); assert AUD.run(T(12))["ran"] and core.S("AUDIT_MONTH") == "2027-01:done" and AUD.run(T(20)) is None and len(auditor["asked"]) == 2
    assert AUD.run(T(1, 2))["ran"] and core.S("AUDIT_MONTH") == "2027-02:done"      # films enough: one look, and the next month follows

def test_it_reads_the_films_of_the_story_road_and_never_a_title(auditor):
    film("F1"); film("F2"); film("F3"); core.store().append("Cost_Log", [{"ts": "2027-01-03T10:00:00Z", "episode_id": "F1", "item": "hero_clip", "provider": "fal", "inr": "210", "basis": "measured"}])
    f = AUD.facts(T(5)); row = next(r for r in f["Specials"] if r["id"] == "F1"); assert row["inr"] == "210" and row["views"] == "40" and row["kind"] == "setfilm" and "SECRET" not in json.dumps(f)

def test_a_grave_finding_is_a_message_an_ordinary_one_stands_on_the_dashboard_and_goes_to_the_repair_bot(auditor, monkeypatch):
    from whatifs import builds as BLD
    built, told = [], []; monkeypatch.setattr(BLD, "request_build", lambda spec, **k: built.append((spec, k)) or True); monkeypatch.setattr(NT, "_deliver_now", lambda row: told.append(row) or True)
    AUD.run(T(2)); assert told == [] and AUD.found(T(2)) == ["Two films cost twice what they should."]
    assert AUD.to_repair(T(2)) and AUD.to_repair(T(2)) == "" and len(built) == 1 and built[0][1]["kind"] == "repair" and "whatifs/costguard.py" in built[0][0]
    auditor["findings"] = [dict(auditor["findings"][0], title="Every upload of the last week stayed private", severity="P0")]; core.set_setting("AUDIT_MONTH", ""); AUD.run(T(4))
    assert [r["kind"] for r in told] == ["audit_p0"] and "stayed private" in told[0]["text"] and NT.road(told[0]) == NT.ONE


def test_away_for_days_a_card_that_needs_him_still_comes_and_only_a_plain_note_waits_for_sunday(few, sent, monkeypatch):
    """Job 107 (1) under the law of few messages: no morning message names what waits, so three days without an answer must not make the cards that need him silent."""
    monkeypatch.setattr(NT, "away", lambda now=None, rows=None: True); a = card("contract_hold", "A film is held by a check."); assert went(sent) == (1, 0) and _row(a)["channel"] == "whatsapp"
    note = next(k for k in NT.KINDS if NT.klass(k) == NT.INFORM and k not in NT.TOLD_ONCE and k not in NT.PAUSE_TELLS and NT.road({"kind": k, "text": "x", "tier": "now", "buttons": "[]"}) != NT.BOARD)
    b = card(note, "Something was noted.", buttons=()); assert went(sent) == (1, 0) and _row(b)["channel"] == NT.AWAY_ROAD
    monkeypatch.setattr(NT, "away", lambda now=None, rows=None: False); card(note, "Something else was noted.", buttons=(), key="other|1"); assert went(sent)[0] == 2      # he answers: the note goes at once again
