"""CARDS (his word of 22 Dec 2026: "make sure the cards i get in dashboard or other places are the important ones only ... and not spamming unnecessary
ones which the pipeline should handle by itself"): one rule on every screen for what may ask him, every kind's reason as data, no repeats, no nagging."""
import datetime as dt
import json
import re

import pytest

from whatifs import core
from whatifs import dash as D
from whatifs import digests as DG
from whatifs import notify as NT
from whatifs import publish as PUB
from whatifs import wa as WA

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NOW = core.now_utc()
EVENING = NOW.astimezone(IST).replace(hour=19, minute=0, second=0, microsecond=0).astimezone(dt.timezone.utc)


def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def _row(aid): return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)

def _rows(**want): return [r for r in core.store().rows("Owner_Actions") if all(str(r.get(k)) == str(v) for k, v in want.items())]

def _card(kind, buttons=(), hours=30, ep="", text="", key=None, created=None, status="OPEN", default="nothing changes", tier="week"):
    aid = NT._new_id()
    core.store().append("Owner_Actions", [{"id": aid, "created": _iso(created or NOW - dt.timedelta(minutes=5)), "tier": tier, "kind": kind, "episode_id": ep,
                                           "text": text or f"Card {aid} speaks.", "buttons": json.dumps([list(b) for b in buttons]), "default_action": default,
                                           "expires_at": _iso(NOW + dt.timedelta(hours=hours)) if hours is not None else "", "status": status, "answered_at": "", "answer": "",
                                           "channel": "", "delivered_at": "", "dedupe_key": key or f"t|{aid}", "urgent": ""}])
    return aid

GO = [("Do it", "GO 1"), ("Leave it", "OK")]      # a tap that changes something
SEEN = [("OK", "OK")]                              # one that changes nothing

@pytest.fixture
def on(setting, monkeypatch):
    for k in ("TWO_SCREENS_ON", "NEEDS_LIST_ON", "SETTLE_ON", "PHONE_SHAPE_ON", "CARDS_RULE_ON"): setting(k, "TRUE")
    setting("MESSAGES_FEW_ON", "FALSE")                        # these tests are of each kind's own roads; the law of few messages (1 Jan 2027, it ships TRUE) has tests/test_messages_1jan.py
    setting("NEEDS_WEEK_AIM", "9999")                          # the guard has its own tests
    monkeypatch.setattr(D, "_balance_rows", list)
    monkeypatch.setattr(WA, "in_window", lambda *a, **k: True)
    yield setting

@pytest.fixture
def sent(monkeypatch):
    """What left for him: the WhatsApp lists and texts, and the e-mails."""
    box = {"lists": [], "texts": [], "mails": []}
    monkeypatch.setattr(WA, "send_list", lambda text, button, rows, *a, **k: box["lists"].append((text, [r[0] for r in rows])) or "wamid.1")
    monkeypatch.setattr(WA, "send_text", lambda text, *a, **k: box["texts"].append(text) or "wamid.2")
    monkeypatch.setattr(WA, "send_buttons", lambda text, pairs, *a, **k: box["texts"].append(text) or "wamid.3")
    monkeypatch.setattr(PUB, "email", lambda subject, html, **k: box["mails"].append((subject, html)) or True)
    return box

def _flat(items):
    """Ids of a list's rows, a joined row counted by the rows inside it."""
    out = []
    for i in items: out += [x["id"] for x in i["rows"]] if i.get("rows") else [i["id"]]
    return sorted(out)

# ------------------------------------------------------------------ 1. one rule on every screen
def _every_kind():
    """One open row of every kind of the register that carries a tap, one that carries none, and one of a kind the register does not know."""
    st = core.store(); rows = []
    for i, k in enumerate(list(NT.KINDS) + ["a_new_kind"]):
        for j, (b, link) in enumerate(((GO, ""), (SEEN, ""), ((), " See https://studio.youtube.com/video/x/edit"))):
            aid = f"K{i:03d}{j}"
            rows.append({"id": aid, "created": _iso(NOW - dt.timedelta(minutes=5)), "tier": "week", "kind": k, "episode_id": "", "text": f"Card {aid} speaks.{link}",
                         "buttons": json.dumps([list(x) for x in b]), "default_action": "nothing changes", "expires_at": _iso(NOW + dt.timedelta(hours=30)), "status": "OPEN",
                         "answered_at": "", "answer": "", "channel": "", "delivered_at": "", "dedupe_key": f"t|{aid}", "urgent": ""})
    st.append("Owner_Actions", rows)

def test_every_screen_gives_the_same_answer_for_every_kind(on, sent):
    _every_kind()
    page = _flat(D._needs_list(True)); phone = _flat(WA._decisions())
    names = {r["id"]: r["kind"] for r in core.store().rows("Owner_Actions")}
    assert page, "nothing asks him at all"
    assert sorted({names[i] for i in set(page) ^ set(phone)}) == []                                # a kind on one screen and not on the other
    for r in core.store().rows("Owner_Actions"):                                                   # (the morning head lists every open alarm first: nine of them fill its eight lines)
        if NT.klass(r["kind"]) == NT.ALARM: core.store().update("Owner_Actions", "id", r["id"], {"status": "ANSWERED"})
    page = _flat(D._needs_list(True))
    n = int(re.search(r"Needs you: (\d+)", DG.head("daily", EVENING)).group(1))                   # the morning head
    assert n == len(page)
    assert DG.needs_tick(now=EVENING) is True                                                       # the 18:00 list and its mail
    text, rows = sent["lists"][0]
    assert f"Needs you: {n} decisions" in text and len(rows) == 10
    subject, html = sent["mails"][0]
    assert sorted(re.findall(r"Card (K\d+) speaks", html)) == page and f"{n} decision" in subject
    assert f"{len(page)} open decisions" in " ".join(DG._risks({})) and sorted(c["id"] for c in D._docket()) == page

def test_a_low_balance_is_on_every_screen_and_leaves_them_all_together(on, sent, monkeypatch):
    b = {"id": "fal", "name": "fal", "state": "LOW", "until": "2026-12-30", "url": "https://fal.ai/dashboard/billing"}
    monkeypatch.setattr(D, "_balance_rows", lambda: [b])
    _card("recharge", [("Seen", "SEEN")], text="Recharge fal: https://fal.ai/dashboard/billing", key="recharge|fal")      # the same matter: said once
    assert _flat(D._needs_list(True)) == ["bal:fal"] == _flat(WA._decisions()) and "Needs you: 1" in DG.head("daily", EVENING)
    assert DG.needs_tick(now=EVENING) is True
    assert sent["lists"][0][1] == ["CARD|bal:fal"] and "Fal runs low" in sent["mails"][0][1] and "about 30 Dec" in sent["mails"][0][1]
    assert "Fal runs low" in WA.send_card("bal:fal") and "https://fal.ai/dashboard/billing" in sent["texts"][-1]      # his tap on the list's row opens it
    b["state"] = "OK"
    assert _flat(D._needs_list(True)) == _flat(WA._decisions()) and len(WA._decisions()) == 1                  # the provider's own "ran out" row stands alone again

def test_with_the_switch_off_each_screen_keeps_its_own_rule(on):
    on("CARDS_RULE_ON", "FALSE"); aid = _card("model_plan", [("Discuss", "DISCUSS x")])
    assert _flat(WA._decisions()) == [aid] and _flat(D._needs_list(True)) == []

# ------------------------------------------------------------------ 2. every kind carries its reason, as data beside KINDS
ASKING = ("only_he", "his_money", "his_eye", "stopped")
AHEAD = {"go_back": "only_he", "monthly_fault": "only_he", "google_cap": "only_he", "long_rule": "own"}      # kinds the branches joined after this one bring

def _without_reason(kinds): return sorted(k for k in kinds if NT.REASONS.get(k) not in ASKING + ("own",))

def test_every_kind_of_message_carries_its_reason():
    """THE BUILD FAILS FOR A KIND WITH NO REASON: say in notify.REASONS why it may ask him, or that the pipeline does it itself (notify.OWN_BY)."""
    assert _without_reason(NT.KINDS) == []
    assert _without_reason(list(NT.KINDS) + ["a_new_kind"]) == ["a_new_kind"]                       # and it does fail
    assert {k: NT.REASONS.get(k) for k in AHEAD} == AHEAD

def test_the_reasons_are_the_briefs():
    own = ("model_new", "clip_family_new", "clip_price", "scout_price", "platform_change", "advisor", "watch_blind", "dept_line", "drift", "title_pick", "short_title", "style_pick",
           "voice_pick", "voice_trial", "machine_time", "model_upgrade", "text_model_new", "bakeoff")
    assert {NT.REASONS[k] for k in own} == {"own"}
    assert {NT.REASONS[k] for k in ("recharge", "expiry", "google_signin_dead", "google_testing", "token_undated", "api_audit", "ypp_tier", "credit_line", "google_credit", "duty", "kids_flag", "policy",
                                    "uploads_private", "risk_lock", "risk_gone", "balance_empty", "balance_low")} == {"only_he"}
    assert {NT.REASONS[k] for k in ("budget", "budget_all", "voice_budget", "push", "money_stop")} == {"his_money"}
    assert {NT.REASONS[k] for k in ("contract_hold", "creative_review", "floor_eye", "floor_hold", "look_hold", "special_review", "scene_wait")} == {"his_eye"}
    assert {NT.REASONS[k] for k in ("pipeline_stop", "judge_void", "shorts_kept")} == {"stopped"}

def test_a_row_the_pipeline_decides_itself_asks_on_no_screen(on, sent):
    _every_kind()
    rows = {r["id"]: r for r in core.store().rows("Owner_Actions")}; asked = {rows[i]["kind"] for i in _flat(D._needs_list(True))}
    assert asked and [r["kind"] for i, r in rows.items() if i in _flat(D._needs_list(True)) and NT.reason(r) == "own"] == []
    assert not asked & {"model_switch", "model_upgrade", "clip_family_new", "platform_change", "advisor", "watch_blind", "title_pick", "short_title", "voice_pick", "bakeoff", "linkpack", "machine_time"}
    assert "a_new_kind" in asked                                                                     # a kind nobody described asks: never lost
    assert {"budget_all", "google_credit", "expiry", "contract_hold", "recharge", "credit_line"} <= asked

def test_one_kind_two_reasons_is_told_by_the_row(on):
    """A kind sent for two different matters: the row's own words or key say which (notify.ROW_REASONS)."""
    why = lambda aid: NT.reason(_row(aid))
    tweak = _card("build_ready", [("Merge", "MERGE #7")], text="Change #7 (tweak) is built and its checks are running. It merges by itself 24 h after every check is green unless you stop it.")
    guarded = _card("build_ready", [("Merge", "MERGE #8")], text="Change #8 (feature) is built and its checks are running. Tap Merge when you want it live.")
    short = _card("special_ready", [("Good", "SPECIAL GOOD S1"), ("Don't publish", "SPECIAL STOP S1")]); short2 = _card("special_ready", [("Approve", "SPECIAL APPROVE S1"), ("Remake", "SPECIAL REMAKE short")])
    special = _card("special_ready", [("Approve", "SPECIAL APPROVE C1"), ("Remake", "SPECIAL REMAKE compilation")])
    assert [why(tweak), why(guarded)] == ["own", "only_he"] and [why(short), why(short2), why(special)] == ["own", "own", "his_eye"]
    label = _card("api_drift", [("Done", "DONE")], key="label|vid1"); drift = _card("api_drift", key="drift|V1|changed|2026-W51")
    assert [why(label), why(drift)] == ["only_he", "own"]
    dead = _card("model_dead", [("Discuss", "DISCUSS x")], text="The hero model x stopped working and no approved replacement fits the price rule. Videos continue with what still works; please choose a model (Discuss).")
    backup = _card("model_dead", text="The Short's writer is running on its backup model since 3 pm: Google no longer serves y. That work still goes on. Nothing to do; the pipeline looks for the replacement at every run.")
    assert [why(dead), why(backup)] == ["stopped", "own"]
    asked = _flat(D._needs_list(True)); assert asked == _flat(WA._decisions()) == sorted([guarded, special, label, dead])

def test_the_words_that_tell_two_matters_apart_stand_in_their_sender():
    """A sender that changes these words turns this test red: the row would be read as the other matter."""
    import glob
    code = "\n".join(open(f, encoding="utf-8").read() for f in glob.glob("whatifs/**/*.py", recursive=True) if not f.endswith("notify.py"))
    here = [w for rows in NT.ROW_REASONS.values() for _rx, _why, w in rows if w]
    assert here and [w for w in here if w not in code] == []

# ------------------------------------------------------------------ 3. "own" is never a shrug
def _resolves(where):
    import importlib
    mod, fn = where.split(":")
    return callable(getattr(importlib.import_module(mod), fn, None))

def _live_uses(where):
    """How often the function's name is used in the pipeline's code beside its own definition."""
    import glob
    fn = where.split(":")[1]; n = 0
    for f in glob.glob("whatifs/**/*.py", recursive=True):
        if not f.endswith("notify.py"): n += len(re.findall(rf"(?<!def )\b{fn}\b", open(f, encoding="utf-8").read()))
    return n

def test_every_own_kind_names_the_function_that_does_its_job():
    own = sorted(k for k, v in NT.REASONS.items() if v == "own" and k in NT.KINDS)
    assert own and [k for k in own if not NT.OWN_BY.get(k) and not NT.NOBODY.get(k)] == []            # the job has a doer, or the table says plainly that nobody does it
    assert [k for k in own if NT.OWN_BY.get(k) and not _resolves(NT.OWN_BY[k])] == []
    assert [k for k in own if NT.OWN_BY.get(k) and not _live_uses(NT.OWN_BY[k])] == []                 # and something calls it
    assert not set(NT.OWN_BY) & set(NT.NOBODY) and set(NT.NOBODY) <= set(NT.REASONS)
    assert not _resolves("whatifs.steward:nobody_wrote_this")                                         # and the test can fail

def test_a_job_nobody_does_keeps_its_card(on):
    """The row's words say that only his tap does it today: it asks, whatever its kind's reason is."""
    new = _card("model_new", [("Use the new one", "USENEW gem_tts"), ("Keep", "KEEPNEW gem_tts")], text="A newer voice model is listed. Nothing changes without your tap: 'Use the new one' switches it on probation, 'Keep' keeps the current one.")
    unread = _card("model_new", [("Discuss", "DISCUSS x")], text="A new clip model is listed; its price could not be read, so it is ignored for now.")
    move = _card("api_drift", [("Build the move", "BUILD ANTH_VERSION 2"), ("Not now", "WAIT")], key="drift|move|ANTH_VERSION|2")
    build = _card("build_wait", [("Set 7,000", "BUDGETSET 7000 r"), ("Wait for the 1st", "WAIT1ST r")]); first = _card("build_wait", [("Build on the 1st", "WAIT1ST r"), ("Drop it", "DROP r")])
    memo = _card("org_stuck", [("Yes, do it", "KEEP M1"), ("Drop it", "DROP M1")], text='Your instruction has not been carried out in time: "x". Do you still want it?')
    assert _flat(WA._decisions()) == sorted([new, move, build, memo]) and unread and first

# ------------------------------------------------------------------ 4. where "own" shows: one line in the weekly message, the history page, never a push or a mail of its own
def test_a_row_the_pipeline_decides_itself_is_never_a_push_and_never_a_mail(on, sent):
    a = NT.send("model_switch", "The picture model was switched by itself.", [("OK", "OK")], tier="now", urgent=True, default="the new one stays", dedupe_key="switch|a")
    b = NT.mail("scheduled", "Your video is scheduled", "<p>It goes out on Friday.</p>")
    c = NT.send("special_ready", "Your new Short is ready.", [("Good", "SPECIAL GOOD S1"), ("Don't publish", "SPECIAL STOP S1")], tier="now", urgent=True, default="posted after 6 hours", expires_h=6)
    assert sent["mails"] == [] and sent["texts"] == [] and all(_row(x)["status"] == "OPEN" for x in (a, b, c))      # written down all the same
    listed = json.dumps(D._groups(True)) + json.dumps(D._info_list(True, []))
    assert all(x in listed for x in (a, b, c))                                                                       # and on the dashboard
    NT.send("contract_hold", "A check held your film.", [("Post it", "APPROVE x")], tier="now", urgent=True, default="it stays private", dedupe_key="hold|x")
    NT.mail("topup", "Top-up reminder", "<p>fal runs out in about 3 days.</p>", dedupe_key="topup|x")
    assert [s for s, _h in sent["mails"]] == ["URGENT: A check held your film.", "Top-up reminder"]                  # what is his reaches him as before

def test_no_alarm_is_ever_an_own_kind():
    assert [k for k in NT.KINDS if NT.klass(k) == NT.ALARM and NT.REASONS[k] == "own"] == []

def test_the_weekly_message_says_in_one_line_what_was_done_by_itself(on, sent):
    old = NOW - dt.timedelta(days=9)
    for i, (k, t) in enumerate((("model_switch", "The picture model was switched to a newer one."), ("model_switch", "The clip model was switched to a newer one."), ("budget_guard", "Extras are paused for this month."),
                                ("split", "This month's money pays 9 Shorts, not 12."), ("text_model_switch", "The writer moved to a newer model."), ("scout_price", "Price update: a clip costs $0.30."), ("special_held", "A Short was kept back: its picture check failed."),
                                ("advisor", "This month so far: spend Rs 900."), ("watch_blind", "An outside check could not look."), ("platform_change", "A platform page changed."))):
        _card(k, SEEN, text=t, key=f"w|{i}", created=NOW - dt.timedelta(days=1, minutes=i))
    _card("model_upgrade", SEEN, text="An older upgrade.", created=old)
    _card("build_ready", [("Merge", "MERGE #7")], text="Change #7 (tweak) is built. It merges by itself 24 h after every check is green.", status="DEFAULTED", created=NOW - dt.timedelta(days=2))
    core.store().update("Owner_Actions", "kind", "build_ready", {"answer": "merged #7 by itself after 24 h green", "answered_at": _iso(NOW - dt.timedelta(days=1))})
    lines = NT.done_by_itself(NOW)
    assert 1 <= len(lines) <= 5 and any("clip model" in x or "picture model" in x for x in lines) and any("#7" in x for x in lines)
    assert not any(w in " ".join(lines) for w in ("spend Rs 900", "could not look", "platform page", "older upgrade"))      # only what changed his films, money or safety
    top = DG.head("weekly", NOW)
    assert top.count("Done by itself this week:") == 1 and len(top.splitlines()) <= 8
    assert "Done by itself this week" not in DG.head("daily", NOW)                                                # once a week, never daily
    DG._send_new("weekly", NOW)
    assert sum(x in sent["mails"][-1][1] for x in [l.replace("<", "&lt;") for l in lines]) == len(lines)           # the mail of the weekly message holds every line whole

def test_a_week_in_which_nothing_changed_has_no_line(on):
    _card("advisor", SEEN, text="This month so far: spend Rs 900.")
    assert NT.done_by_itself(NOW) == [] and "Done by itself" not in DG.head("weekly", NOW)

# ------------------------------------------------------------------ 5. no repeats, no daily nagging
def test_the_same_page_model_or_key_is_one_row_across_weeks(on):
    for wk in ("2026-W50", "2026-W51", "2026-W52"):                                                # the same page changes every week
        NT.send("platform_change", f"A platform page changed ({wk}).", [("Noted", "NOTED")], default="noted", expires_h=24 * 7, dedupe_key=f"facts|https://a.example/x|{wk}")
    rows = _rows(kind="platform_change")
    assert len(rows) == 1 and "2026-W52" in rows[0]["text"] and rows[0]["dedupe_key"].endswith("2026-W52") and int(rows[0]["count"]) == 3 and rows[0]["status"] == "OPEN"
    NT.send("platform_change", "Another page changed.", [("Noted", "NOTED")], default="noted", expires_h=24 * 7, dedupe_key="facts|https://a.example/y|2026-W52")
    assert len(_rows(kind="platform_change")) == 2                                                  # another page is another matter
    a = NT.send("clip_family_new", "A new clip maker is listed.", SEEN, default="it is not used", expires_h=24, dedupe_key="newfam|abc")
    core.store().update("Owner_Actions", "id", a, {"status": "EXPIRED"})
    assert NT.send("clip_family_new", "A new clip maker is listed.", SEEN, default="it is not used", expires_h=24, dedupe_key="newfam|abc") == a and _row(a)["status"] == "OPEN"      # the same model, after its row closed by time

def test_what_he_answered_is_never_written_over_and_a_film_keeps_its_own_rows(on):
    a = NT.send("platform_change", "A platform page changed.", [("Noted", "NOTED")], default="noted", expires_h=24, dedupe_key="facts|https://a.example/x|2026-W50")
    core.store().update("Owner_Actions", "id", a, {"status": "ANSWERED", "answer": "NOTED", "channel": "dash"})
    b = NT.send("platform_change", "A platform page changed.", [("Noted", "NOTED")], default="noted", expires_h=24, dedupe_key="facts|https://a.example/x|2026-W51")
    assert a != b and _row(a)["answer"] == "NOTED"
    c = NT.send("special_ready", "Ready.", [("Good", "SPECIAL GOOD S1")], episode="S1", default="posted", expires_h=6, dedupe_key="special|S1")
    core.store().update("Owner_Actions", "id", c, {"status": "DEFAULTED", "answer": "posted"})
    assert NT.send("special_ready", "Ready.", [("Good", "SPECIAL GOOD S1")], episode="S1", default="posted", expires_h=6, dedupe_key="special|S1") != c and _row(c)["status"] == "DEFAULTED"

def _evening(d): return EVENING + dt.timedelta(days=d)

def test_the_evening_list_goes_only_when_something_new_needs_him_or_a_deadline_is_near(on, sent, monkeypatch):
    monkeypatch.setattr(NT, "away", lambda now=None, rows=None: False)      # job 107 (1): he answers; a man away gets one message a day (tests/test_job107_quiet_alone.py)
    a = _card("budget", GO, hours=24 * 6 + 12)                                                      # a decision with six days to go
    said = [DG.needs_tick(now=_evening(d)) for d in range(3)]
    assert said == [True, False, False] and len(sent["mails"]) == 1                                 # said once, never daily
    b = _card("contract_hold", GO, hours=None, key="hold|x")
    assert DG.needs_tick(now=_evening(3)) is True and "2 decisions" in sent["mails"][-1][0]         # something new: the whole list, once
    assert DG.needs_tick(now=_evening(4)) is False
    core.store().update("Owner_Actions", "id", a, {"expires_at": _iso(_evening(5) + dt.timedelta(hours=20))})
    assert [DG.needs_tick(now=_evening(d)) for d in (5, 6)] == [True, False]                        # its deadline falls within 24 hours: once more
    assert _row(b)["status"] == "OPEN"

def test_what_stops_the_videos_or_the_money_is_said_again_every_third_day_and_nothing_else_is(on, sent, monkeypatch):
    monkeypatch.setattr(NT, "away", lambda now=None, rows=None: False)      # job 107 (1): he answers; away, it is a line of the one message a day
    _card("model_dead", [("Discuss", "DISCUSS x")], hours=None, text="The hero model stopped working. Videos continue with what still works; please choose a model (Discuss).")
    assert [DG.needs_tick(now=_evening(d)) for d in range(7)] == [True, False, False, True, False, False, True]
    for r in _rows(kind="model_dead"): core.store().update("Owner_Actions", "id", r["id"], {"status": "ANSWERED"})
    assert DG.needs_tick(now=_evening(9)) is False                                                  # settled: nothing is open, nothing is said
    b = {"id": "fal", "name": "fal", "state": "LOW", "until": "", "url": ""}; monkeypatch.setattr(D, "_balance_rows", lambda: [b])
    assert [DG.needs_tick(now=_evening(d)) for d in (10, 11)] == [True, False]
    b["state"] = "EMPTY"
    assert [DG.needs_tick(now=_evening(d)) for d in (12, 13, 14, 15)] == [True, False, False, True]      # from low to empty is new; then every third day

def test_the_top_up_mail_is_no_daily_mail(on, sent):
    import time_machine
    for d in range(7):
        with time_machine.travel(NOW + dt.timedelta(days=d), tick=False):
            NT.mail("topup", "Top-up reminder", f"<p>fal runs out in about {9 - d} days.</p>", dedupe_key=f"topup|{NT._india_day()}")
    assert len(sent["mails"]) == 3 and len(_rows(kind="topup")) == 1 and "about 3 days" in _rows(kind="topup")[0]["text"]      # days 0, 3 and 6; the row says today's state

def test_a_broken_memory_of_what_was_said_never_silences_the_list(on, sent):
    _card("budget", GO, hours=None); core.set_setting("NEEDS_SAID", "x=yesterday,,A=2026-99-99," + ",".join(f"{r['id']}=soon" for r in _rows()))
    assert DG.needs_tick(now=EVENING) is True and len(sent["mails"]) == 1

# ------------------------------------------------------------------ 6. his optional taps sit on the video's or the topic's own row
def _taps():
    """The optional taps of the brief, one of each: a Short's Good, a reply, a Short's other title, the coming topics, a film's A/B pick, and a step in Studio."""
    st = core.store(); st.append("Specials", [{"id": "S9", "ts": _iso(NOW - dt.timedelta(hours=2)), "kind": "short", "title": "What if snow was warm?", "status": "AWAITING_APPROVAL"},
                                              {"id": "S8", "ts": _iso(NOW - dt.timedelta(hours=30)), "kind": "short", "title": "What if rain fell up?", "status": "POSTED", "yt_id": "abcdefghijk"}])
    return {"good": _card("special_ready", [("Good", "SPECIAL GOOD S9"), ("Don't publish", "SPECIAL STOP S9")], ep="S9", default="posted after 6 hours when its checks passed"),
            "title": _card("short_title", [("Use it", "STITLE S8 1")], ep="S8", default="the first title stays"),
            "reply": _card("comment_reply", [("Send this reply", "REPLY c1"), ("Leave it", "OK")], ep="S8"),
            "topic": _card("week_pick", [("Not this one", "WEEKNO t1"), ("Keep it", "OK")], text="Next week: what if the wind stopped for a day?"),
            "link": _card("linkpack", [("Done", "LINKED")], text="This week's Shorts: set each one's Related video in Studio: https://studio.youtube.com/video/abcdefghijk/edit")}

def test_an_optional_tap_is_on_its_videos_row_and_never_counted_as_needs_you(on, sent):
    ids = _taps(); snap = json.loads(json.dumps(D.build_snapshot(), default=str))
    got = {o["id"]: o for o in snap["optional"]}
    assert set(ids.values()) <= set(got) and snap["needs"] == [] and snap["docket"] == [] and NT.waiting() == []
    assert got[ids["good"]]["of"] == "S9" and "snow" in got[ids["good"]]["title"] and got[ids["good"]]["verbs"] == {"Good": f"ACT|{ids['good']}|0", "Don't publish": f"ACT|{ids['good']}|1"}
    assert not {i["id"] for i in snap["info"]} & set(ids.values())                                   # never under "no tap": it has one
    assert "Needs you: 0" in DG.head("daily", EVENING) and [DG.needs_tick(now=_evening(d)) for d in range(3)] == [False] * 3 and sent["mails"] == []      # never counted, never reminded
    posted = {r["id"] for r in NT.group_rows("posted", limit=50)}
    assert set(ids.values()) - {ids["topic"]} <= posted                                             # on WhatsApp: under "Posted and next"

def test_his_answer_takes_the_optional_tap_away(on):
    ids = _taps(); core.store().update("Owner_Actions", "id", ids["good"], {"status": "ANSWERED", "answer": "SPECIAL GOOD S9"})
    assert ids["good"] not in {o["id"] for o in D.build_snapshot()["optional"]}

def test_the_page_draws_each_optional_tap_on_its_videos_row(on, tmp_path):
    from tests.test_v12_owner_face import _render
    ids = _taps(); snap = json.loads(json.dumps(D.build_snapshot(), default=str)); d = _render(snap, tmp_path, "optional")
    videos = d["videos"]
    for i in ids.values(): assert f'id="case-{i}"' in videos and f'id="case-{i}"' not in d["home"], i
    assert "Nothing needs you" in d["home"] and videos.count('data-verb="ACT|' + ids["good"]) >= 2
    row = videos[videos.index("What if rain fell up?"):]
    assert row.index(f'id="case-{ids["title"]}"') < row.index('id="nextup"') if 'id="nextup"' in row else True      # on the Short's own row, above the next block
    assert videos.count(f'id="case-{ids["title"]}"') == d["videos"].count(f'id="case-{ids["reply"]}"')      # each once a drawing
    assert "optional" in videos.lower()

def test_a_tap_on_an_optional_row_finds_its_row():
    page = open("mission_control/mission_control.html", encoding="utf-8").read()
    body = page[page.index("async function tapVerb"):]; body = body[:body.index("\n}")]
    assert "S.optional" in body                                                                     # else the tap does nothing

def test_the_covers_pick_is_on_its_films_row_and_its_tap_finds_it(on, tmp_path):
    from tests.test_v12_owner_face import _render
    st = core.store(); st.append("Episodes", [{"episode_id": "EP1", "yt_id": "v1", "slot_et": _iso(NOW + dt.timedelta(hours=30)), "status": "SCHEDULED", "title": "Your Phone Weighs 400 Kilos"}])
    st.append("Packaging_Tests", [{"episode_id": "EP1", "variant": k, "title": f"Title {k}", "thumb_text": "9 SECONDS", "status": "LIVE" if k == "A" else "READY"} for k in "ABC"])
    row = _card("title_pick", [("A", "PICK A"), ("B", "PICK B")], ep="EP1")
    snap = json.loads(json.dumps(D.build_snapshot(), default=str)); got = [o for o in snap["optional"] if o["of"] == "EP1"]
    assert [o["id"] for o in got] == ["pick-EP1"] and snap["needs"] == [] and snap["docket"] == [] and row not in {o["id"] for o in snap["optional"]}      # one card a cover, never two
    v = _render(snap, tmp_path, "pick")["videos"]
    assert v.index('id="nextup"') < v.index('data-expand="pick-EP1"') < v.index('id="recent"')
    page = open("mission_control/mission_control.html", encoding="utf-8").read()
    line = next(l for l in page.splitlines() if "t.dataset.rule" in l and "find(" in l)
    assert "S.optional" in line                                                                     # else "Confirm" does nothing

# ------------------------------------------------------------------ 7. the guard: a week with too many decisions
def _busy():
    """Eight rows that ask him in one week: two of each reason."""
    return {"eye": [_card("contract_hold", GO, hours=None, text="A check held the film A."), _card("creative_review", GO, text="Film B waits for your eye.")],
            "money": [_card("budget", GO, text="A budget for you."), _card("voice_budget", GO, text="Money for a new voice.")],
            "he": [_card("api_audit", GO, hours=None), _card("duty", GO, hours=None)],
            "stop": [_card("shorts_kept", GO), _card("model_dead", [("Discuss", "DISCUSS x")], text="It stopped working; please choose a model (Discuss).")],
            "alarm": [_card("risk_lock", [("Undo", "UNLOCK")], hours=None)], "his20": [_card("budget_all", GO, hours=None)]}

def test_a_week_over_the_aim_joins_his_eye_and_his_money_into_one_row(on, sent):
    ids = _busy(); on("NEEDS_WEEK_AIM", "5"); together = sorted(ids["eye"] + ids["money"]); alone = sorted(ids["he"] + ids["stop"] + ids["alarm"] + ids["his20"])
    assert NT.asked_in_week() == 10
    page = D._needs_list(True); one = [r for r in page if r.get("rows")]
    assert len(one) == 1 and sorted(x["id"] for x in one[0]["rows"]) == together and sorted(r["id"] for r in page if not r.get("rows")) == alone      # joined, never dropped; the others are never held back
    assert all(x["verbs"] for x in one[0]["rows"])                                                  # each keeps its own taps
    phone = WA._decisions(); assert _flat(phone) == _flat(page) and len(phone) == len(page) == len(alone) + 1
    assert f"Needs you: {len(alone) + 1}" in NT.group_rows("needs") or f"Needs you: {len(alone) + 1}" in "\n".join(DG.head("daily", EVENING).splitlines())
    assert DG.needs_tick(now=EVENING) is True and all(t in sent["mails"][0][1] for t in ("A check held the film A.", "Film B waits for your eye.", "A budget for you.", "Money for a new voice."))
    WA.send_card("joined"); assert sorted(sent["lists"][-1][1]) == sorted(f"CARD|{i}" for i in together)      # his tap on the joined row opens its rows
    assert sorted(c["id"] for c in D._docket()) == sorted(together + alone)                          # a tap on a joined row's own button still finds its card

def test_a_week_at_the_aim_or_with_the_guard_off_joins_nothing(on):
    ids = _busy(); everything = sorted(sum(ids.values(), []))
    for aim in ("10", "0"):
        on("NEEDS_WEEK_AIM", aim); assert not any(r.get("rows") for r in NT.waiting()) and sorted(r["id"] for r in NT.waiting()) == everything
    on("NEEDS_WEEK_AIM", "5")
    for r in core.store().rows("Owner_Actions"): core.store().update("Owner_Actions", "id", r["id"], {"created": _iso(NOW - dt.timedelta(days=8))})
    assert NT.asked_in_week() == 0 and not any(r.get("rows") for r in NT.waiting())                 # last week's rows count no more; open ones still stand

def test_one_decision_alone_is_never_wrapped(on):
    for _ in range(6): _card("duty", GO, hours=None)
    one = _card("budget", GO); on("NEEDS_WEEK_AIM", "5")
    assert one in [r["id"] for r in NT.waiting()] and not any(r.get("rows") for r in NT.waiting())

def test_the_page_draws_the_joined_rows_with_their_taps(on, tmp_path):
    from tests.test_v12_owner_face import _render
    ids = _busy(); on("NEEDS_WEEK_AIM", "5"); snap = json.loads(json.dumps(D.build_snapshot(), default=str)); home = _render(snap, tmp_path, "joined")["home"]
    for i in ids["eye"] + ids["money"]: assert f'data-case="{i}"' in home, i
    assert f'<span class="nd-count">{len(snap["needs"])}</span>' in home and len(snap["needs"]) == 7

# ------------------------------------------------------------------ never quieten
LOUD = {"kids_flag": ("now", True), "policy": ("now", True), "risk_lock": ("now", True), "risk_gone": ("now", True), "uploads_private": ("now", True), "money_stop": ("now", True), "pipeline_stop": ("now", True), "org_watchdog": ("now", True), "input_unread": ("now", True),
        "recharge": ("now", True), "expiry": ("now", True), "google_signin_dead": ("now", True), "google_testing": ("now", False), "budget_all": ("now", False), "google_credit": ("now", False)}

def _loud(kind, setting, monkeypatch, rule):
    """What leaves at once in the quiet hours when this kind is sent, and whether both screens list it - with the one rule on or off."""
    core._store.d["Owner_Actions"] = []
    setting("CARDS_RULE_ON", rule); out = []; tier, urgent = LOUD[kind]
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: True); monkeypatch.setattr(PUB, "email", lambda subject, html, **k: out.append(("mail", subject)) or True)
    monkeypatch.setattr(WA, "push", lambda k, row=None, now=None, text="": out.append(("push", k)) or "wamid.9")
    aid = NT.send(kind, f"{NT.name(kind)}: read https://studio.youtube.com/ now.", GO, tier=tier, urgent=urgent, default="it waits", dedupe_key=f"loud|{kind}|{rule}")
    return aid, out, aid in _flat(D._needs_list(True)) and aid in _flat(WA._decisions())

def _heard(kind, setting, monkeypatch):
    aid, new, listed = _loud(kind, setting, monkeypatch, "TRUE"); _aid, old, _l = _loud(kind, setting, monkeypatch, "FALSE")
    return new == old and listed

@pytest.mark.parametrize("kind", sorted(LOUD))
def test_what_must_reach_him_reaches_him_in_the_quiet_hours_as_before(on, monkeypatch, kind):
    assert _heard(kind, on, monkeypatch)

def test_and_the_check_hears_a_kind_that_was_quietened(on, monkeypatch):
    monkeypatch.setitem(NT.REASONS, "expiry", "own"); assert not _heard("expiry", on, monkeypatch)

def test_the_loud_kinds_stand_alone_in_a_busy_week(on):
    on("NEEDS_WEEK_AIM", "5"); ids = [_card(k, GO, hours=None, text=f"{NT.name(k)} https://studio.youtube.com/") for k in LOUD]; more = [_card("budget", GO), _card("contract_hold", GO, hours=None)]
    top = [r["id"] for r in NT.waiting()]; assert set(ids) <= set(top) and "joined" in top and not set(more) & set(top)

# ------------------------------------------------------------------ 8. his old rows
def _old_rows():
    old = NOW - dt.timedelta(days=9)
    own = [_card(k, [("Discuss", "DISCUSS x"), ("OK", "OK")], hours=None, created=old, tier="week") for k in ("platform_change", "clip_family_new", "model_switch", "advisor", "watch_blind", "scout_price")]
    keep = {"his": _card("budget", GO, hours=None, created=old), "alarm": _card("risk_lock", GO, hours=None, created=old), "ready": _card("special_ready", [("Good", "SPECIAL GOOD S1"), ("Don't publish", "SPECIAL STOP S1")], ep="S1", created=old),
            "merge": _card("build_ready", [("Merge", "MERGE #7")], text="Change #7. It merges by itself 24 h after every check is green.", created=old), "idea": _card("idea", [("Build it", "BUILD 1")], hours=None, created=old),
            "undo": _card("strategy", [("Undo", "STRATEGY UNDO 1")], hours=None, created=old), "now": _card("platform_change", [("Discuss", "DISCUSS x")], hours=None, created=NOW - dt.timedelta(minutes=2))}
    return own, keep

def test_his_old_rows_close_once_as_handled_by_the_pipeline_and_silently(on, sent):
    own, keep = _old_rows(); n = len(_rows())
    on("PAUSED", "TRUE"); assert NT.close_old() == 0 and all(_row(i)["status"] == "OPEN" for i in own)      # in the pause nothing is touched: his Resume starts it
    on("PAUSED", "FALSE"); NT.tick()
    assert [(_row(i)["status"], _row(i)["answer"]) for i in own] == [("ANSWERED", "handled by the pipeline")] * len(own) and len([r for r in _rows() if r["kind"] != "phone_lost"]) == n      # closed, nothing deleted, no new row (M9b: the evening digest adds its one standing lost-phone card)
    assert {k: _row(i)["status"] for k, i in keep.items() if k not in ("ready", "merge")} == {"his": "OPEN", "alarm": "OPEN", "idea": "OPEN", "undo": "OPEN", "now": "OPEN"}      # what is his, his ideas, an Undo and today's rows stay
    assert _row(keep["ready"])["answer"] != "handled by the pipeline" and _row(keep["merge"])["answer"] != "handled by the pipeline"      # a silence that does something keeps its own rule
    assert not any("handled" in str(x) for x in sent["mails"] + sent["texts"] + sent["lists"]) and [r["id"] for r in NT.self_closed(NOW) if r["id"] in own] == []      # no message, no line in the digest
    assert any(i in json.dumps(D._settled_list(True, [], now=core.now_utc())) for i in own)         # the history page has them
    later = _card("platform_change", [("Discuss", "DISCUSS x")], hours=None, created=NOW - dt.timedelta(days=9)); NT.tick()
    assert _row(later)["status"] == "OPEN"                                                          # once, never again

def test_with_the_rule_off_no_old_row_is_closed(on):
    own, _keep = _old_rows(); on("CARDS_RULE_ON", "FALSE"); assert NT.close_old() == 0 and all(_row(i)["status"] == "OPEN" for i in own)

HAND = {      # the real words and taps of the senders that ask for his hand with no address and no tap that changes something
    "kids_flag": ("YouTube marked video v1 as made for kids (comments and notifications off). Check the audience setting in Studio; appeal if wrong.", ()),
    "ypp_tier": ("You may now qualify for YouTube's 500-subscriber tier (620 subs, ~3100 long-form hours). Open Studio > Earn: if it says eligible, apply.", ()),
    "api_audit": ("Reminder: send the YouTube API audit form. The form is not sent yet.", ()),
    "input_unread": ("One tap or message you gave 30 hours ago was kept while the pipeline could not run. Give it again if you still want it.", ()),
    "token_undated": ("These keys have no end date on record, so no reminder can come before one stops: a key.", ()),
    "recharge": ("The account ran out of credit: add some in its billing page.", [("Seen", "SEEN")]),
    "google_testing": ("The Google sign-in is still in testing mode: it ends in a few days. Publish the app.", ()),
    "contract_hold": ("The Moon Film is still on YouTube's schedule and its pair is not ready. Set it to Private in Studio: https://studio.youtube.com/video/v1/edit", ()),
    "hd_blocked": ("The film is still not HD after 48 hours. It stays private.", ())}

@pytest.mark.parametrize("kind", sorted(HAND))
def test_a_step_only_he_can_do_asks_him_with_no_address_and_no_button_too(on, monkeypatch, kind):
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(WA, "push", lambda *a, **k: "wamid.1")
    text, buttons = HAND[kind]; aid = NT.send(kind, text, buttons, dedupe_key=f"hand|{kind}")
    assert aid in _flat(D._needs_list(True)) and aid in _flat(WA._decisions()) and aid in _flat(NT.waiting())

def test_a_stop_with_nothing_to_tap_is_pushed_and_heads_the_dashboard(on, monkeypatch):
    out = []; monkeypatch.setattr(PUB, "email", lambda s, *a, **k: out.append("mail") or True); monkeypatch.setattr(WA, "push", lambda k, *a, **kw: out.append(k) or "wamid.1")
    aid = NT.send("pipeline_stop", "Production paused: a health check failed.", dedupe_key="hand|stop")
    assert out == ["mail", "alarm"] and aid in {a["id"] for a in D.build_snapshot()["alarms"]}      # as today: at once, and in the alarms; no decision to take

def test_the_sweep_walks_his_two_screens_with_the_one_rule_on(setting, monkeypatch):
    """tools/sweep.py plants ONE decision and wants an evening list: the planted kind must be one that asks him."""
    from tests.test_v12_owner import _mailbox, _window, _wire
    from tools import sweep as SW
    setting("TWO_SCREENS_ON", "TRUE"); setting("CARDS_RULE_ON", "TRUE"); _wire(monkeypatch); _mailbox(monkeypatch); _window(False)
    ok, words = SW.screens_of(core, ["EPONE"]); assert ok and "1 morning, 1 needs" in words, words

# ------------------------------------------------------------------ the replay of his real pattern (8 Nov to 22 Dec 2026)
def _pattern(setting, monkeypatch):
    """The 108 of his 185 rows whose kind is known (40 changes, 22 advisor, 15 pages, 15 clip families, 11 models, and the five he answered), each by its own
    sender where that is one call, else in its words, taps and hours; spread evenly over the 45 days."""
    from whatifs import builds as BD
    D0 = dt.datetime(2026, 11, 8, 9, 0, tzinfo=NT.IST).astimezone(dt.timezone.utc); talk = lambda x: [("Discuss", f"DISCUSS {x}"), ("Noted", "NOTED")]
    def put(kind, i, n, text, buttons, hours, default, ep=""):
        t = D0 + dt.timedelta(days=45 * (i + 0.5) / n); _card(kind, buttons, hours=(t + dt.timedelta(hours=hours) - NOW).total_seconds() / 3600, created=t, text=text, default=default, ep=ep, key=f"{kind}|{i}")
    for i in range(40):
        aid = BD.build_ready(str(100 + i), "tweak"); t = D0 + dt.timedelta(days=45 * (i + 0.5) / 40)
        core.store().update("Owner_Actions", "id", aid, {"created": _iso(t), "expires_at": _iso(t + dt.timedelta(hours=24))})
    for i in range(22): put("advisor", i, 22, "This week: the first second of the last Shorts moved less than the ones before.", [("Discuss", "DISCUSS advisor"), ("OK", "OK")], 144, "noted")
    for i in range(15): put("platform_change", i, 15, f"A platform page changed: https://support.google.com/youtube/answer/{i}.", talk("facts"), 168, "noted")
    for i in range(15): put("clip_family_new", i, 15, f"A clip model family the build does not know appeared: family-{i}; it is not used.", talk("clip family"), 168, "noted")
    for i in range(11): put("model_new", i, 11, f"A newer video model appeared: clip-{i}, but its price or inputs could not be read safely. Want it tested? (Discuss)", [("Discuss", f"DISCUSS model {i}")], 144, "ignored for now")
    for i in range(2): put("special_ready", i, 2, "Your new Short waits for your Approve (nothing is posted yet). If you do nothing for 72 hours it is posted by your silence, and Remake makes a new one instead.", [("Approve", f"SPECIAL APPROVE S{i}"), ("Remake", "SPECIAL REMAKE short")], 72, "posted after 72 hours when its checks passed", ep=f"S{i}")
    put("credit_line", 0, 1, "Has your Claude credit arrived?", [("Yes, it arrived", "CREDIT YES"), ("Not yet", "CREDIT NO")], 168, "asked again")
    put("push", 0, 3, "A push to the launch: more money for three weeks.", [("Start", "PUSH START"), ("Keep present plan", "PUSH KEEP")], 72, "the present plan stays")
    put("budget", 2, 3, "Rs 15,000 this month does not pay every new tool, so these wait.", [("Set Rs 18,000", "BUDGETSET 18000"), ("OK", "OK")], 240, "Rs 15,000 stays")
    return D0

def _replay(setting, monkeypatch, sent, rule):
    """Walk the 45 evenings: (asks in all, evening lists sent, lines in them, the most rows that asked in one week)."""
    core._store.d["Owner_Actions"] = []; sent["mails"].clear(); setting("CARDS_RULE_ON", rule); setting("NEEDS_WEEK_AIM", "5"); setting("NEEDS_SENT", ""); setting("NEEDS_SAID", ""); clock = [NOW]
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); D0 = _pattern(setting, monkeypatch); rows = core.store().rows("Owner_Actions"); asks = {}
    for m in (NT, DG, WA, D): monkeypatch.setattr(m, "now_utc", lambda: clock[0])
    n0 = len(sent["mails"]); lines = 0
    for d in range(46):
        clock[0] = D0 + dt.timedelta(days=d, hours=9, minutes=5)                                     # 18:05 India time
        up = [dict(r) for r in rows if core.parse_iso(r["created"]) <= clock[0] < core.parse_iso(r["expires_at"])]; core._store.d["Owner_Actions"] = up      # a row past its time closed by itself, as his did
        for r in (NT.waiting() if rule == "TRUE" else NT.needs()): asks.update({x["id"]: x["created"] for x in r.get("rows") or [r]})
        if DG.needs_tick(now=clock[0]): lines += len(NT.waiting())
    week = [sum(1 for c in asks.values() if D0 + dt.timedelta(days=7 * w) <= core.parse_iso(c) < D0 + dt.timedelta(days=7 * w + 7)) for w in range(7)]
    return len(asks), len(sent["mails"]) - n0, lines, max(week)

def test_the_replay_of_his_six_weeks(on, sent, monkeypatch):
    monkeypatch.setattr(NT, "away", lambda now=None, rows=None: False)      # job 107 (1): the card rules alone; away he gets fewer still
    old = _replay(on, monkeypatch, sent, "FALSE"); new = _replay(on, monkeypatch, sent, "TRUE")
    print("REPLAY old", old, "new", new, "a week", [round(x / (45 / 7), 1) for x in old[:3]], [round(x / (45 / 7), 1) for x in new[:3]])
    assert old[0] >= 40 and old[1] >= 40 and new[0] == 3 and new[3] <= 3 and new[1] <= 5 and new[2] <= 5      # his aim: at most three asks a week in a normal week

def test_a_dashboard_that_does_not_update_is_told_outside_the_dashboard(on, sent, monkeypatch):
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)      # G2: by day (at night the mail waits for the morning; this test was red from 00:30 to 08:00 India time)
    aid = NT.send("dash_down", "Your dashboard is not updating: its store refused the last 6 updates, so it still shows the last numbers it got.", tier="now", dedupe_key="dash_down")
    assert any("not updating" in str(m) for m in sent["mails"]) and aid not in _flat(NT.waiting())      # his mail, once; nothing for him to decide

def test_a_job_whose_switch_is_off_has_no_doer():
    assert core.DEFAULTS["ORG_BUILDS_ON"][0] == "FALSE" and "org_build_held" in NT.NOBODY and "org_build_held" not in NT.OWN_BY      # nobody builds what the organisation asks for while the switch is off: said, never called done
