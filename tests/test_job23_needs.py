"""JOB 23 PART 1 (his word of 14 Dec 2026): ONE "Needs you" list - only what his tap changes, in his order, three plain lines a row - and a card
settled by any route leaves by itself. Every rule is proven both ways on the real code path."""
import datetime as dt
import json

import pytest

from whatifs import builds as BD
from whatifs import core
from whatifs import dash as D
from whatifs import notify as NT
from whatifs import plain as PL
from whatifs import settle as SE


def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")
NOW = core.now_utc()

def _card(kind, buttons=(), hours=None, ep="", text="A card.", key=None, created=None, status="OPEN", **extra):
    aid = NT._new_id(); c = created or NOW - dt.timedelta(minutes=5)
    core.store().append("Owner_Actions", [{"id": aid, "created": _iso(c), "tier": "week", "kind": kind, "episode_id": ep, "text": text,
                                           "buttons": json.dumps([list(b) for b in buttons]), "default_action": extra.pop("default", "nothing changes"),
                                           "expires_at": _iso(NOW + dt.timedelta(hours=hours)) if hours is not None else "", "status": status,
                                           "answered_at": extra.pop("answered_at", ""), "answer": extra.pop("answer", ""), "channel": extra.pop("channel", ""), "delivered_at": "",
                                           "dedupe_key": key or f"t|{aid}", "urgent": "", **extra}])
    return aid

def _row(aid): return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)

@pytest.fixture
def on(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); setting("NEEDS_LIST_ON", "TRUE"); setting("SETTLE_ON", "TRUE")
    monkeypatch.setattr(D, "_balance_rows", list)
    BD.FAKE_GH["pulls"].clear(); BD.FAKE_GH["main"] = []
    yield setting
    BD.FAKE_GH["pulls"].clear(); BD.FAKE_GH["main"] = []

# ------------------------------------------------------------------ the one table of plain words
def _missing(table):
    """Every kind sent with buttons (the scan of every NT.send / NT.mail call), every kind that can ask or alarm him, and the dashboard's own cards,
    that has no entry in `table`."""
    import ast

    from tests.test_v12_owner import VARIABLE_KINDS, _sends
    sent = {a.value for _f, _l, a in _sends() if isinstance(a, ast.Constant)} | {k for ks in VARIABLE_KINDS.values() for k in ks}
    asking = {k for k in NT.KINDS if NT.klass(k) != NT.INFORM}
    with_buttons = set()
    for f, _l, a in _sends():
        if isinstance(a, ast.Constant): with_buttons.add(a.value)
    need = (asking | (with_buttons & {k for k in sent if NT.klass(k) != NT.INFORM})) | set(PL.DASH_KINDS)
    return sorted(k for k in need if k not in table)

def test_every_kind_that_can_ask_him_has_plain_words():
    assert _missing(PL.TABLE) == []
    cut = dict(PL.TABLE); cut.pop("special_ready"); cut.pop("merge")
    assert _missing(cut) == ["merge", "special_ready"]                                              # the build fails on a kind with no entry

def test_inform_kinds_with_buttons_are_the_pipelines_own_and_never_asked():
    """The two kinds of class "inform" sent with buttons (a decision's Undo, a desk answer) are the pipeline's own decisions: neither list shows them."""
    assert all(NT.klass(k) == NT.INFORM for k in NT.INFORM_KINDS)

def test_three_plain_lines_carry_his_figures():
    aid = _card("special_ready", [("Approve", "SPECIAL APPROVE S1"), ("Remake", "SPECIAL REMAKE short")], hours=22, ep="S1", default="it goes public by itself")
    core.store().append("Specials", [{"id": "S1", "kind": "short", "status": "AWAITING_APPROVAL", "title": "What if lightning hit your yard?"}])
    w = PL.words(_row(aid))
    assert w["title"] == "'What if lightning hit your yard?' is ready" and w["tap"] == "Approve or Remake" and w["rank"] == PL.APPROVE
    assert w["leave"].startswith("at ") and w["leave"].endswith(": it goes public by itself") and "Remake makes a new one" in w["cost"]      # the time first, then what runs
    assert PL.words(_row(_card("replan", [("Approve all", "REPLAN GO")])))["rank"] == PL.OPEN                  # no deadline: last
    assert PL.words(_row(_card("replan", [("Approve all", "REPLAN GO")], hours=5)))["rank"] == PL.DEADLINE

# ------------------------------------------------------------------ the entry rule
def test_only_what_his_tap_changes_enters_needs_you(on):
    ins = {"alarm": _card("risk_lock", [("Open the uploads", "RISK OPEN v1")]),
           "hold": _card("contract_hold", [("Approve", "APPROVE EP1"), ("Keep it private", "HOLDREVIEW EP1")], hours=10, ep="EP1"),
           "link": _card("api_audit", text="Send the form: https://support.google.com/youtube/contact/yt_api_form"),
           "nolink": _card("api_audit", text="Send the form.")}      # G2: with the one rule a step only he can do is on his list, address or not (it was hidden before: REPORT_ASKS)
    outs = {"seen": _card("clip_price", [("OK", "OK")], hours=10), "talk": _card("advisor", [("Discuss", "DISCUSS advisor"), ("OK", "OK")]),
            "decision": _card("strategy", [("Undo", "STRATEGY UNDO x")]), "desk": _card("desk", [("Read", "DESK x")]),
            "closed": _card("push", [("Start", "PUSH START")], status="ANSWERED"), "stale": _card("push", [("Start", "PUSH START")], hours=-100),      # G2 (22 Dec 2026): of a kind that asks when it is open (a changed plan is the pipeline's own now)
            "own": _card("replan", [("Approve all", "REPLAN GO")])}
    got = {n["id"] for n in D._needs_list(True)}
    assert set(ins.values()) <= got and not (set(outs.values()) & got), (got, ins, outs)
    info = {i["id"] for i in D._info_list(True, D._needs_list(True))[0]}
    assert outs["seen"] in info and outs["talk"] in info
    assert not ({outs["decision"], outs["desk"], outs["closed"], outs["stale"]} & info)                      # the pipeline's own and the desk's never reach either list

def test_information_shows_five_newest_and_the_rest_under_settled(on):
    ids = [_card("clip_price", [("OK", "OK")], created=NOW - dt.timedelta(hours=h)) for h in range(1, 9)]
    needs = D._needs_list(True); shown, older = D._info_list(True, needs)
    assert [i["id"] for i in shown] == ids[:5] and [i["id"] for i in older] == ids[5:]
    assert [s["id"] for s in D._settled_list(True, older) if s["why"] == "for your information"] == ids[5:]

def test_the_order_is_his(on, monkeypatch):
    on("NEEDS_WEEK_AIM", "0")      # G2 (22 Dec 2026): seven asks at once are one line with the one rule (notify.joined, tests/test_asks_22dec.py); here their order is pinned
    monkeypatch.setattr(D, "_balance_rows", lambda: [{"id": "fal", "name": "fal.ai", "state": "LOW", "until": "2026-12-20", "url": "https://fal.ai/dashboard/billing"},
                                                     {"id": "google", "name": "Google", "state": "OK", "until": "", "url": ""}])
    late = _card("push", [("Start", "PUSH START")], hours=30, key="push|late")      # G2 (22 Dec 2026): his money - a changed plan and an idea are the pipeline's own now
    soon = _card("push", [("Start", "PUSH START")], hours=3, key="push|soon")
    free = _card("push", [("Start", "PUSH START")], key="push|free")
    ok2 = _card("special_ready", [("Approve", "SPECIAL APPROVE S2")], hours=20, ep="S2")
    ok1 = _card("special_ready", [("Approve", "SPECIAL APPROVE S1")], hours=8, ep="S1")
    alarm = _card("risk_lock", [("Open the uploads", "RISK OPEN v1")])
    order = [n["id"] for n in D._needs_list(True)]
    assert order == [alarm, ok1, ok2, "bal:fal", soon, late, free], order
    low = next(n for n in D._needs_list(True) if n["id"] == "bal:fal")
    assert low["fund"] == "fal" and low["links"] == ["https://fal.ai/dashboard/billing"] and low["rank"] == PL.MONEY

def test_a_recharge_card_rides_on_its_balance_row(on, monkeypatch):
    monkeypatch.setattr(D, "_balance_rows", lambda: [{"id": "fal", "name": "fal.ai", "state": "EMPTY", "until": "", "url": "https://fal.ai/dashboard/billing"}])
    aid = _card("recharge", [("Seen", "SEEN")], key="recharge|fal", text="fal.ai ran out: https://fal.ai/dashboard/billing")
    ids = [n["id"] for n in D._needs_list(True)]
    assert ids == ["bal:fal"] and aid not in {i["id"] for i in D._info_list(True, D._needs_list(True))[0]}
    monkeypatch.setattr(D, "_balance_rows", list)
    assert [n["id"] for n in D._needs_list(True)] == [aid]                                                 # no balance row: the card itself, with its link

def test_the_switch_off_leaves_home_as_before(on):
    on("NEEDS_LIST_ON", "FALSE"); _card("risk_lock", [("Open the uploads", "RISK OPEN v1")])
    snap = D.build_snapshot()
    assert snap.get("needs") is None and "docket" in snap
    on("NEEDS_LIST_ON", "TRUE"); snap = D.build_snapshot()
    assert isinstance(snap["needs"], list) and snap["needs"] and isinstance(snap["info"], list) and isinstance(snap["settled"], list)

# ------------------------------------------------------------------ settled by any route leaves by itself
def test_a_merge_card_leaves_when_github_merged_it_even_when_check_runs_are_refused(on, monkeypatch):
    a = _card("build_ready", [("Merge", "MERGE #41"), ("Reject", "REJECT #41")], text="Change #41 is ready.")
    b = _card("build_ready", [("Merge", "MERGE #42"), ("Reject", "REJECT #42")], text="Change #42 is ready.")
    c = _card("build_ready", [("Merge", "MERGE #43"), ("Reject", "REJECT #43")], text="Change #43 is ready.")
    d = _card("build_ready", [("Merge", "MERGE #44"), ("Reject", "REJECT #44")], text="Change #44 is ready.")
    def refused(n): raise RuntimeError("could not read check-runs: GitHub said 403")
    monkeypatch.setattr(BD, "pr_state", refused)                                                            # the token may not read check runs
    BD.FAKE_GH["pulls"].update({"41": {"state": "closed", "merged": True}, "42": {"state": "closed", "merged": False}, "43": "refused", "44": "refused"})
    BD.FAKE_GH["main"] = ["Mend the gate (#43)\n\nbody", "Merge pull request #4 from x"]
    assert BD.sweep() == 3
    assert [(_row(x)["status"], _row(x)["answer"]) for x in (a, b, c)] == [("ANSWERED", "merged on GitHub"), ("ANSWERED", "closed on GitHub"), ("ANSWERED", "its change is already in main")]
    assert _row(d)["status"] == "OPEN"                                                                     # #44 never matches #4: it stays (could not look)
    BD.FAKE_GH["main"] = "refused"; assert BD.pr_settled("44") == ""

def test_each_kind_asks_its_own_test_at_the_tick(on, monkeypatch):
    core.store().append("Episodes", [{"episode_id": "EP7", "status": "LIVE", "yt_id": "y7", "title": "Seven"}, {"episode_id": "EP8", "status": "KILLED", "title": "Eight"},
                                     {"episode_id": "EP9", "status": "UPLOADED", "yt_id": "y9", "title": "Nine"}])
    core.store().append("Specials", [{"id": "S7", "kind": "short", "status": "POSTED", "yt_id": "s7", "title": "Short seven"}])
    pub = _card("prepublic", [("Done", "DONE")], ep="EP7"); dead = _card("contract_hold", [("Approve", "APPROVE EP8")], ep="EP8")
    up = _card("contract_hold", [("Approve", "APPROVE EP9")], ep="EP9"); notyet = _card("prepublic", [("Done", "DONE")], ep="EP9")
    short = _card("special_ready", [("Approve", "SPECIAL APPROVE S7")], ep="S7")
    from whatifs import drift as DR
    monkeypatch.setattr(DR, "_current", lambda: {"gem_tts": "voice-2", "writer": "w-1"})
    newer = _card("model_new", [("Use the new one", "USENEW gem_tts")], key="drift|avnew|gem_tts|voice-2")
    older = _card("model_new", [("Use the new one", "USENEW writer")], key="drift|avnew|writer|w-2")
    monkeypatch.setattr(D, "_balance_rows", lambda: [{"id": "fal", "name": "fal.ai", "state": "OK"}, {"id": "claude", "name": "Claude", "state": "EMPTY"}])
    fal = _card("recharge", [("Seen", "SEEN")], key="recharge|fal"); cl = _card("recharge", [("Seen", "SEEN")], key="recharge|anthropic")
    on("API_AUDIT_STATUS", "sent"); audit = _card("api_audit", text="Send the form: https://support.google.com/x")
    on("KOKORO_REVISION", ""); kok = _card("api_drift", [("Noted", "NOTED")], text="put the old version back on the line KOKORO_REVISION in your Sheet's Settings tab.")
    NT.tick()
    closed = {x: _row(x)["answer"] for x in (pub, dead, up, short, newer, fal, audit) if _row(x)["status"] == "ANSWERED"}
    assert closed == {pub: "closed by itself: the video is public", dead: "closed by itself: the video was dropped", short: "closed by itself: the video is public", newer: "closed by itself: the newer version is already in use",
                      fal: "closed by itself: fal.ai reads enough again", audit: "closed by itself: the audit form is marked sent in your Sheet"}, closed
    assert all(_row(x)["status"] == "OPEN" for x in (notyet, up, older, cl, kok))                             # not settled: each stays (uploaded and private waits for his Approve)
    on("KOKORO_REVISION", "abc123"); NT.tick(); assert _row(kok)["answer"] == "closed by itself: your Sheet holds it now"
    settled = {s["id"]: s["why"] for s in D._settled_list(True, [])}
    assert settled[pub] == "closed by itself: the video is public" and settled[kok] == "closed by itself: your Sheet holds it now"

def test_the_settle_switch_off_closes_nothing(on):
    on("SETTLE_ON", "FALSE")
    core.store().append("Episodes", [{"episode_id": "EP7", "status": "LIVE", "yt_id": "y7", "title": "Seven"}])
    pub = _card("prepublic", [("Done", "DONE")], ep="EP7"); NT.tick()
    assert _row(pub)["status"] == "OPEN" and SE.run() == 0
    on("SETTLE_ON", "TRUE"); assert SE.run() == 1 and _row(pub)["status"] == "ANSWERED"

def test_a_card_answered_on_whatsapp_or_mail_leaves_and_says_how(on):
    aid = _card("push", [("Start", "PUSH START"), ("Not now", "PUSH KEEP")], hours=10)      # G2 (22 Dec 2026): a kind that asks (it was a changed plan)
    assert aid in {n["id"] for n in D._needs_list(True)}
    NT.answer(aid, "PUSH KEEP")                                                                            # his WhatsApp or e-mail answer (channel "owner")
    assert aid not in {n["id"] for n in D._needs_list(True)}
    assert {s["id"]: s["why"] for s in D._settled_list(True, [])}[aid] == "you answered Not now"
    d = _card("replan", [("Approve all", "REPLAN GO")], status="DEFAULTED", answered_at=_iso(NOW), answer="the plan you have stays")
    assert {s["id"]: s["why"] for s in D._settled_list(True, [])}[d] == "ran by default: the plan you have stays"

# ------------------------------------------------------------------ a balance's word comes from what is left now
def _reading(left, reserve=5.0, tag=""):
    return {"left": left, "reserve": reserve, "tag": tag}

def test_the_github_word_is_what_is_left_now(setting, monkeypatch):
    on = setting; on("MACHINE_HELD_BUILDS", "[]")
    assert D.github_state(_reading(20.0, tag="Held")) == "OK"                                              # a "held" message earlier this month no longer keeps it EMPTY
    assert D.github_state(_reading(3.0)) == "LOW" and D.github_state(_reading(0.0)) == "EMPTY"
    on("MACHINE_HELD_BUILDS", json.dumps([{"kind": "build"}])); assert D.github_state(_reading(20.0)) == "EMPTY"      # a job of his waits now
    on("MACHINE_HELD_BUILDS", "[]")
    from whatifs import machine_time as MT
    monkeypatch.setattr(MT, "reading", lambda now=None: {"left": 20.0, "reserve": 5.0, "tag": "Held", "fresh": True, "used": 10.0, "limit": 30.0, "wall": None, "src": "x"})
    assert next(b for b in D._balance_rows() if b["id"] == "github")["state"] == "OK"                     # the real balance rows read it
    monkeypatch.setattr(MT, "reading", lambda now=None: {"left": 2.0, "reserve": 5.0, "tag": "", "fresh": True, "used": 28.0, "limit": 30.0, "wall": None, "src": "x"})
    assert next(b for b in D._balance_rows() if b["id"] == "github")["state"] == "LOW"

# ------------------------------------------------------------------ the page draws the one list (the meaning of the older Home's pins, on the new Home)
def test_home_draws_the_one_list_first_with_three_lines_and_its_buttons(monkeypatch, setting, tmp_path):
    import re

    from tests.test_v12_owner_face import _full, _min_height, _render, _style
    snap = _full(monkeypatch, setting)
    assert isinstance(snap.get("needs"), list) and snap["needs"], "the switch is on by default"
    snap["needs"].append({"id": "four", "kind": "advisor", "title": "Four answers", "tap": "x", "cost": "nothing", "leave": "y", "rank": 5, "due": "", "created": "",
                          "verbs": {f"Answer {i}": f"ACT|four|{i}" for i in range(4)}, "links": [], "text": "A card with four answers."})
    bad = "A" * 300 + "<script>alert(1)</script>"
    snap["needs"][0]["title"] = bad; snap["info"] = snap["info"] + [{"id": "i1", "kind": "budget_pct", "text": bad, "at": "", "links": []}]
    home = _render(snap, tmp_path, "one")["home"]
    assert re.findall(r"<h2[^>]*>([^<]*)</h2>", home)[0] == "Needs you" and "data-alarm=" not in home          # the list is the first thing; no second alarm strip
    first = home.split("<article")[1].split("</article>")[0]
    assert [n["rank"] for n in snap["needs"]] == sorted(n["rank"] for n in snap["needs"])                     # his order, top first
    assert "Production paused" in home.split('id="hx-stops"')[1].split('id="published"')[0]                # an alarm with no tap is never lost: 1 Jan 2027, it stands open right under what needs him, no longer in the folded notes
    for w in ('class="nd-line nd-say"', "If you do nothing:"): assert w in first      # HAND1: one sentence, the button, what happens if he does nothing
    assert "Your tap:" not in first
    assert "<script" not in home.lower() and "&lt;script&gt;" in home and home.count("A" * 300) >= 2           # shown, as text, in the list and in the information
    assert f'<span class="nd-count">{len(snap["needs"])}</span>' in home                                       # the count is the list's length
    four = home.split('id="case-four"')[1].split("</article>")[0]
    assert four.count("<option") == 4 and four.count("data-chosen=") == 1 and "data-verb=" not in four          # four answers = one list and one Send
    assert "For your information" in home and ", no tap" in home and "NaN" not in home      # 1 Jan 2027: the notes stand folded under that name, their number beside it
    assert _min_height(_style(), ".nd-btns .btn") >= 44 and _min_height(_style(), ".btn") >= 44
