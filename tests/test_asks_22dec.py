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
    assert {NT.REASONS[k] for k in ("budget", "budget_all", "owed_money", "voice_budget", "push", "money_stop")} == {"his_money"}
    assert {NT.REASONS[k] for k in ("contract_hold", "creative_review", "floor_eye", "floor_hold", "look_hold", "special_review")} == {"his_eye"}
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
