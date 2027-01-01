"""PART O (his items 636, 641, 645, 646): his touches - O1 his words read back before they act. Every tap is optional: no tap, no reminder,
the pipeline's own choice stands. No keys, no network: the weigher's labels are planted (the model LABELS; code decides)."""
import datetime as dt, json, os
import pytest
from whatifs import core, notify as NT
from whatifs.org import desk as DESK

T0 = dt.datetime(2026, 12, 14, 6, 0, tzinfo=dt.timezone.utc)
LABELS = {"kind": "preference", "restated": "open every Short on the moving picture", "department": "D14", "raises_breakout": True, "why": "a wish about the opening",
          "needs_code": False, "new_arm": False}

@pytest.fixture()
def o1(setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("STRATEGY_ON", "TRUE"); setting("OWNER_READBACK_ON", "TRUE")

def _labels(monkeypatch, **w):
    calls = []; monkeypatch.setattr(DESK, "weigh", lambda text: calls.append(text) or {**LABELS, **w}); return calls

def _rows(): return core.store().rows("Owner_Desk")
def _acts(): return core.store().rows("Owner_Actions")
def _act(aid): return next((r for r in _acts() if r["id"] == aid), None)
def _btns(aid): return [l for l, _v in json.loads(_act(aid)["buttons"])]
def _tap(aid, label):
    v = dict(json.loads(_act(aid)["buttons"]))[label]; return NT.answer(aid, v, who="dash")

# ------------------------------------------------------------------ O1: the read-back
def test_o1_off_is_the_desk_of_today(monkeypatch, setting):
    """OWNER_READBACK_ON FALSE: a preference is TAKEN as a standing rule with its "Take it back" row, word for word as before."""
    setting("TWO_SCREENS_ON", "TRUE"); setting("STRATEGY_ON", "TRUE"); setting("OWNER_READBACK_ON", "FALSE"); _labels(monkeypatch)
    n, line = DESK.take("Open every Short on the moving picture, never on a title card.", "dashboard", ref="o1-off")
    r = _rows()[-1]; a = _act(r["action"])
    assert r["verdict"] == "TAKEN" and r["how"].startswith("kept word for word as your standing preference") and not r.get("use"), r
    assert a["kind"] == "desk" and a["dedupe_key"] == f"desk|taken|{n}" and _btns(a["id"]) == ["Take it back"], a
    assert core.DEFAULTS["OWNER_READBACK_ON"][0] == "TRUE" and core.DEFAULTS["DESK_ASK_KEEP_H"][0] == "72"

def test_o1_a_wish_is_read_back_and_kept_for_one_video(monkeypatch, o1):
    """What was understood in one plain line, what is done with it, ONE row with Always and Not what I meant that leaves by itself; the Palace item is
    his word, live for the next Short only."""
    from whatifs.org import palace as PAL
    _labels(monkeypatch)
    n, line = DESK.take("Open every Short on the moving picture, never on a title card.", "dashboard", ref="o1-a")
    r = _rows()[-1]; a = _act(r["action"])
    assert r["verdict"] == "TAKEN" and r["use"] == "once", r
    assert line == f"Your input {n}: TAKEN - I read it as: open every Short on the moving picture. What I will do: a note for the writers of the next Short, used once - tap Always to keep it for every one.", line
    assert a["kind"] == "readback" and _btns(a["id"]) == ["Always", "Not what I meant"] and a["expires_at"] and not a["default_action"], a
    assert NT.klass("readback") == NT.INFORM and NT.group("readback") == "inputs" and a not in NT.needs(), a
    assert len([x for x in _acts() if x["status"] == "OPEN"]) == 1                                    # ONE card for one input, never a second
    assert PAL.get(PAL.item_id(f"owner_input|{n}"))["status"] == "accepted"

def _used(n, dept="D14", when=None, ep="SH202612140600"):
    """A creative run of `dept` that finished with his item in its playbook (the doorway's own records: Sessions -> Palace_Playbooks)."""
    from whatifs.org import palace as PAL
    st = core.store(); iid = PAL.item_id(f"owner_input|{n}"); t = core.iso(when or T0 + dt.timedelta(hours=2))
    st.append("Palace_Playbooks", [{"playbook_id": "PL-O1", "ts": t, "dept": dept, "item_ids": json.dumps([f"{iid}@1"])}])
    st.append("Sessions", [{"id": "S-O1", "dept": dept, "trigger": "write", "episode_id": ep, "status": "ok", "started": t, "ended": t, "playbook_id": "PL-O1", "inject": "prompt"}])

def test_o1_a_wish_is_used_once_then_leaves(monkeypatch, o1):
    from whatifs.org import palace as PAL
    _labels(monkeypatch)
    n, _l = DESK.take("Open every Short on the moving picture, never on a title card.", "dashboard", ref="o1-b", now=T0)
    aid = _rows()[-1]["action"]; DESK._tick_two(T0 + dt.timedelta(hours=1))
    assert _rows()[-1]["use"] == "once" and PAL.get(PAL.item_id(f"owner_input|{n}"))["status"] == "accepted"      # not used yet: it stays
    _used(n); DESK._tick_two(T0 + dt.timedelta(hours=3))
    r = _rows()[-1]
    assert r["use"] == "used" and "used once: in the video SH202612140600" in r["how"] and PAL.get(PAL.item_id(f"owner_input|{n}"))["status"] == "retired", r
    assert _act(aid)["status"] == "ANSWERED"                                                          # the matter is settled: its row leaves by itself

def test_o1_always_keeps_it_for_every_video(monkeypatch, o1):
    from whatifs.org import palace as PAL
    _labels(monkeypatch)
    n, _l = DESK.take("Open every Short on the moving picture, never on a title card.", "dashboard", ref="o1-c", now=T0)
    said = _tap(_rows()[-1]["action"], "Always")
    assert _rows()[-1]["use"] == "always" and "every Short" in said, (said, _rows()[-1])
    _used(n); DESK._tick_two(T0 + dt.timedelta(hours=3))
    assert _rows()[-1]["use"] == "always" and PAL.get(PAL.item_id(f"owner_input|{n}"))["status"] == "accepted"
    back = [x for x in _acts() if x["status"] == "OPEN"]
    assert len(back) == 1 and _btns(back[0]["id"]) == ["Take it back"], back                      # a standing word keeps its way back

def test_o1_not_what_i_meant_takes_it_back(monkeypatch, o1):
    from whatifs.org import palace as PAL
    _labels(monkeypatch)
    n, _l = DESK.take("Open every Short on the moving picture, never on a title card.", "dashboard", ref="o1-d", now=T0)
    said = _tap(_rows()[-1]["action"], "Not what I meant")
    r = _rows()[-1]
    assert r["verdict"] == "WITHDRAWN" and r["use"] == "withdrawn" and PAL.get(PAL.item_id(f"owner_input|{n}"))["status"] == "retired", r
    assert said == f"Taken back: nothing is done with your input {n}. Send it again in other words if you like.", said
    assert not [x for x in _acts() if x["status"] == "OPEN"]

def test_o1_an_order_for_a_count_waits_for_his_do_it(monkeypatch, o1, setting):
    """Nothing he sends moves a count by itself: the order is read back with Do it; only his tap writes the ticket."""
    tickets = []
    monkeypatch.setattr(DESK, "verdict", lambda key, value, now=None, force=False: ("ADOPTED", f"{key} 8 -> {value} as a ticket now", value))
    monkeypatch.setattr(DESK, "_ticket", lambda n, key, new, old, now, dedupe: tickets.append((key, new)) or {"id": f"TK{n}"})
    calls = _labels(monkeypatch)
    n, line = DESK.take("Make 12 Shorts a month", "dashboard", ref="o1-e")
    r = _rows()[-1]
    assert r["verdict"] == "PARKED" and not r["ticket"] and tickets == [] and calls == [], r
    assert line.startswith(f"Your input {n}: PARKED - I read it as: an order for 12 Shorts a month. Nothing changes by itself: tap Do it to make it so"), line
    assert "SHORTS_PER_MONTH" not in line and _btns(r["action"]) == ["Do it", "Not what I meant"]
    said = _tap(r["action"], "Do it")
    r = _rows()[-1]; assert tickets == [("SHORTS_PER_MONTH", 12)] and r["verdict"] == "ADOPTED" and r["ticket"] == f"TK{n}" and said.startswith("done"), (said, r)

def test_o1_a_topic_is_the_next_shorts_and_its_video_says_so(monkeypatch, o1, setting):
    from whatifs import shorts2 as SH
    _labels(monkeypatch, kind="video_idea", restated="what if the Moon stopped turning", department="none")
    n, line = DESK.take("A Short about the Moon stopping its turn", "whatsapp", ref="o1-f", now=T0)
    r = _rows()[-1]; day = SH.owner_day(0, T0)
    assert r["verdict"] == "TAKEN" and r["use"] == "topic" and f"it is the topic of the Short of about {day:%a %d %b}" in line, (line, r)
    b = [x for x in core.store().rows("Premise_Bench") if x.get("src") == "owner"]
    assert len(b) == 1 and b[0]["premise"] == "what if the Moon stopped turning" and b[0]["source"] == f"owner_input|{n}" and b[0]["status"] == "READY", b
    t = SH.pick_topic(None, T0, None)
    assert t["premise"] == "what if the Moon stopped turning" and t["origin"] == "bench" and t["owner_input"] == n, t
    from whatifs import premise as PRM
    PRM.bench_mark_used("SH202612150600", t["premise"])
    core.store().append("Specials", [{"ts": core.iso(T0), "id": "SH202612150600", "kind": "short", "title": "The Moon stops", "premise": t["premise"], "status": "POSTED", "made": core.iso(T0)}])
    from whatifs import touches as TO
    assert TO.idea_of("SH202612150600") == n and TO.idea_line("SH202612150600") == f" Made from your idea (input {n})."
    DESK._tick_two(T0 + dt.timedelta(hours=30))
    r = _rows()[-1]; assert r["use"] == "made:SH202612150600" and "made: the Short 'The Moon stops'" in r["how"] and _act(r["action"])["status"] == "ANSWERED", r
    core.store().update("Specials", "id", "SH202612150600", {"views_7d": "1234"}); DESK._tick_two(T0 + dt.timedelta(days=8))
    r = _rows()[-1]; assert r["use"] == "shown:SH202612150600" and "what came of it: 1,234 views in its first 7 days" in r["how"] and r["briefed"] == "", r

def test_o1_a_word_against_an_earlier_one_is_asked_never_guessed(monkeypatch, o1):
    from whatifs.org import palace as PAL
    _labels(monkeypatch)
    n1, _l = DESK.take("Open every Short on the moving picture, never on a title card.", "dashboard", ref="o1-g1", now=T0)
    _labels(monkeypatch, restated="open every Short on a title card", contradicts=str(n1))
    n2, line = DESK.take("Open the Shorts on a big title card", "dashboard", ref="o1-g2", now=T0)
    from whatifs import touches as TO
    assert f'HIS EARLIER WORDS: {n1}: "Open every Short on the moving picture' in TO.weigh_extra()
    r2 = _rows()[-1]; a = r2["action"]
    assert r2["verdict"] == "PARKED" and f"It goes against your input {n1}" in line and _btns(a) == ["The new one", "The earlier one", "Not what I meant"], (line, r2)
    assert PAL.get(PAL.item_id(f"owner_input|{n1}"))["status"] == "accepted" and not PAL.get(PAL.item_id(f"owner_input|{n2}"))      # nothing guessed
    _tap(a, "The new one")
    rows = {int(r["n"]): r for r in _rows()}
    assert rows[n1]["verdict"] == "WITHDRAWN" and PAL.get(PAL.item_id(f"owner_input|{n1}"))["status"] == "retired", rows[n1]
    assert rows[n2]["verdict"] == "TAKEN" and rows[n2]["use"] == "once" and PAL.get(PAL.item_id(f"owner_input|{n2}"))["status"] == "accepted", rows[n2]

DESK_SYS = []

@pytest.fixture(autouse=True)
def _keep_system(monkeypatch):
    """The weigher's system prompt as `desk.weigh` would send it, kept for the tests that read it (no model is called)."""
    from whatifs import models as M
    real = M.ask
    def ask(role, system, *a, **k):
        if role == "owner_desk": DESK_SYS.append(str(system))
        return real(role, system, *a, **k)
    monkeypatch.setattr(M, "ask", ask); del DESK_SYS[:]

def test_o1_the_earlier_words_reach_the_weigher_only_when_on(monkeypatch, o1, setting):
    """The weigher is asked for two more labels (an order; which earlier word it goes against) with his live words - and OFF, its prompt is today's."""
    DESK.take("Open every Short on the moving picture, never on a title card.", "dashboard", ref="o1-h1", now=T0)
    assert '"order": true' in DESK_SYS[-1] and "HIS EARLIER WORDS: none" in DESK_SYS[-1], DESK_SYS[-1][-400:]
    setting("OWNER_READBACK_ON", "FALSE"); DESK.take("Fewer numbers on screen in the Shorts.", "dashboard", ref="o1-h2", now=T0)
    assert DESK_SYS[-1] == DESK.WEIGH_SYSTEM

def test_o1_an_order_in_words_is_a_confirm_card(monkeypatch, o1):
    from whatifs.org import palace as PAL
    _labels(monkeypatch, order=True, restated="spend less on the pictures of the long videos", department="D6")
    n, line = DESK.take("Spend less on pictures in the long videos.", "dashboard", ref="o1-i")
    r = _rows()[-1]; a = _act(r["action"])
    assert r["verdict"] == "PARKED" and a["kind"] == "idea" and _btns(a["id"]) == ["Build it", "Not now", "Not what I meant"], (r, a)
    assert "nothing changes by itself" in line and not PAL.get(PAL.item_id(f"owner_input|{n}")), line
    said = _tap(a["id"], "Not what I meant"); assert _rows()[-1]["verdict"] == "WITHDRAWN", said

def test_o1_a_link_is_a_reference_never_copied(monkeypatch, o1):
    _labels(monkeypatch, restated="open the Shorts like the linked video does")
    n, line = DESK.take("Open the Shorts like this one https://www.youtube.com/watch?v=abc123 does", "dashboard", ref="o1-j")
    assert "The link itself is not opened by the pipeline: the writers get your words, with the link named as a reference never to copy (not its words, title or pictures)." in line, line
    from whatifs.org import palace as PAL
    it = PAL.get(PAL.item_id(f"owner_input|{n}"))
    assert "https://" not in it["summary"] and "never copy" in it["summary"], it["summary"]

def test_o1_a_wish_for_the_voice_is_told_honestly(monkeypatch, o1):
    _labels(monkeypatch, department="D7", restated="a calmer voice in the Shorts")
    n, line = DESK.take("A calmer voice in the Shorts please", "dashboard", ref="o1-k")
    assert _rows()[-1]["verdict"] == "PARKED" and "The voice and the publishing take no written notes yet, so it changes nothing" in line, line
    assert _btns(_rows()[-1]["action"]) == ["Not what I meant"]

def test_o1_the_whatsapp_reply_carries_the_button(monkeypatch, o1):
    import base64
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from whatifs import wa as WA
    _labels(monkeypatch); sent = []
    monkeypatch.setattr(WA, "_wire", lambda body: sent.append(body) or "wamid.X")
    monkeypatch.setattr(WA, "chat", lambda text, deep=False: ("Noted.", "", "feature"))
    key = base64.b64encode(bytes(range(32))).decode(); monkeypatch.setenv("WA_RELAY_KEY", key); nn = os.urandom(12)
    c = AESGCM(base64.b64decode(key)).encrypt(nn, json.dumps({"messages": [{"id": "wamid.O1", "type": "text", "text": "Open every Short on the moving picture, never on a title card."}]}).encode(), None)
    WA.handle_inbound(json.dumps({"c": base64.b64encode(c).decode(), "n": base64.b64encode(nn).decode()}))
    body = sent[-1]; aid = _rows()[-1]["action"]
    assert len(sent) == 1 and body["type"] == "interactive", sent
    assert [b["reply"]["title"] for b in body["interactive"]["action"]["buttons"]] == ["Always", "Not what I meant"]
    assert [b["reply"]["id"] for b in body["interactive"]["action"]["buttons"]] == [f"ACT|{aid}|0", f"ACT|{aid}|1"] and "I read it as:" in body["interactive"]["body"]["text"]

# ------------------------------------------------------------------ O4: two measures on his panel
T4 = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)

def _o4_rows():
    st = core.store()
    st.append("Scoreboard", [{"date": "2026-11-01", "subs": "100", "hours": "500", "shorts_90": "100000", "src": "YouTube Analytics"},
                             {"date": "2026-11-22", "subs": "200", "src": "YouTube Analytics"},
                             {"date": "2026-11-30", "subs": "260", "hours": "900", "shorts_90": "2000000", "src": "YouTube Analytics", "views_28": "5000",
                              "views_days": json.dumps([["2026-11-01", 4000], ["2026-11-29", 999]])},
                             {"date": "2026-12-19", "subs": "400", "hours": "1100", "shorts_90": "3000000", "src": "YouTube Analytics", "views_28": "6000",
                              "views_days": json.dumps([["2026-11-29", 500], ["2026-11-30", 500], ["2026-12-01", 2000], ["2026-12-02", 3000]])}])
    st.append("Specials", [{"ts": "2026-11-05T06:00:00Z", "id": "SA", "kind": "short", "status": "POSTED", "yt_id": "a", "views_7d": "1000"},
                           {"ts": "2026-11-12T06:00:00Z", "id": "SB", "kind": "short", "status": "POSTED", "yt_id": "b", "views_7d": "3000"},
                           {"ts": "2026-12-03T06:00:00Z", "id": "SC", "kind": "short", "status": "POSTED", "yt_id": "c", "views_7d": "5000"},
                           {"ts": "2026-12-15T06:00:00Z", "id": "SD", "kind": "short", "status": "POSTED", "yt_id": "d", "views_7d": ""}])
    st.append("Cost_Log", [{"ts": "2026-12-02T06:00:00Z", "role": "writer", "item": "short", "inr": "300", "provider": "anthropic"},
                           {"ts": "2026-12-09T06:00:00Z", "role": "repair", "item": "fix", "inr": "200", "provider": "anthropic"},
                           {"ts": "2026-12-10T06:00:00Z", "role": "x", "item": "x", "inr": "9999", "basis": "summary"},
                           {"ts": "2026-11-09T06:00:00Z", "role": "voice", "item": "long", "inr": "900", "provider": "google"}])
    core.set_setting("MACHINE_TIME_STATE", json.dumps({"m": "2026-12", "day": "2026-12-01", "usd": {"base": 1.0, "prod": 1.0, "test": 0.0},
                                                       "last": {"base": 2.0, "prod": 1.0, "test": 0.0}, "done": {}, "days": {}, "avg": {}}))

def test_o4_a_measure_without_a_number_says_so_never_0(setting):
    from whatifs import touches as TO
    m = TO.measures(T4)
    assert m["effect"]["text"] == ("To the Partner Programme: not measured yet. Views per Short (first 7 days) this month: not measured yet, last month: not measured yet,"
                                   " the channel's usual: not measured yet."), m
    assert m["efficiency"]["text"] == "This month: per 1,000 views not measured yet, per subscriber gained not measured yet. Last month: per 1,000 views not measured yet, per subscriber gained not measured yet.", m
    assert " 0 " not in json.dumps(m) and m["effect"]["src"] and m["efficiency"]["src"]

def test_o4_effect_and_efficiency_this_month_beside_last(setting):
    from whatifs import touches as TO
    _o4_rows(); m = TO.measures(T4); fx = core.S("USD_INR", float)
    assert m["effect"]["text"] == ("To the Partner Programme: 3,000,000 of 10,000,000 Shorts views in 90 days (the nearer gate), at this pace about 19 weeks;"      # the pace is read over a week at least (job 95 (1), scoreboard.PACE_DAYS 7, was 28): 1,000,000 in the 19 days since 30 November, 7,000,000 to go
                                   " this month down on last month. Views per Short (first 7 days) this month: 5,000, last month: 2,000, the channel's usual: 3,000."), m["effect"]
    dec, nov = 500 + 2 * fx, 900 + 3 * fx
    assert m["efficiency"]["text"] == (f"This month: {TO._rs(dec / 5)} per 1,000 views, {TO._rs(dec / 140)} per subscriber gained. "
                                       f"Last month: {TO._rs(nov / 5)} per 1,000 views, {TO._rs(nov / 160)} per subscriber gained."), m["efficiency"]

def test_o4_on_his_panel_only_when_on(setting, tmp_path):
    from whatifs import dash as DS
    import shutil, subprocess
    assert "measures" not in DS.panel({})["goal"]                           # MEASURES_ON FALSE (the older tests): the panel as before
    setting("MEASURES_ON", "TRUE"); _o4_rows(); p = DS.panel({})
    assert set(p) == {"channel", "goal", "videos", "balances", "events", "switches"} and set(p["goal"]["measures"]) == {"effect", "efficiency"}, p
    assert all(x["src"] for x in p["goal"]["measures"].values()), p["goal"]["measures"]
    page = open("mission_control/mission_control.html", encoding="utf-8").read(); assert len(page.encode("utf-8")) < 150_000 and "measuresPart()" in page
    if not shutil.which("node"): pytest.skip("node not installed")
    snap = DS.build_snapshot(); f = tmp_path / "o4.json"; f.write_text(json.dumps(snap), encoding="utf-8")
    run = subprocess.run(["node", "mission_control/render_check.mjs", "mission_control/mission_control.html", str(f), "--dump"], capture_output=True, text=True, encoding="utf-8", timeout=60)
    views = json.loads(run.stdout.strip().splitlines()[-1])
    assert any("<b>Effect.</b> To the Partner Programme:" in v and "<b>Efficiency.</b> This month:" in v for v in views.values()), run.stdout[-500:]

# ------------------------------------------------------------------ O3: his eye before it is public - ONE message a Short
def _eye(monkeypatch, setting, sid, reviewed=5, eye="TRUE"):
    from tests.test_v12_owner import _short8, _GATES8, _SC8
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid=sid)
    setting("SHORT_EYE_ON", eye); setting("OWNER_VERDICT_ON", "TRUE"); setting("RELEASE_SHEET_ON", "TRUE")
    SH._hand_over({"id": sid}, _SC8, "x.mp4", None, reviewed, core.now_utc(), gates=_GATES8)
    return SH, SP, posted, [r for r in _acts() if r.get("episode_id") == sid]

def test_o3_a_ready_short_is_one_message_and_silence_posts_it(monkeypatch, setting):
    from whatifs.org import verdicts as VER
    sid = "SH209912140600"; SH, SP, posted, c = _eye(monkeypatch, setting, sid)
    assert len(c) == 1 and c[0]["kind"] == "special_ready" and json.loads(c[0]["buttons"]) == [["Good", f"SPECIAL GOOD {sid}"], ["Don't publish", f"SPECIAL STOP {sid}"]], c
    t = c[0]["text"]; h = (core.parse_iso(c[0]["expires_at"]) - core.parse_iso(c[0]["created"])).total_seconds() / 3600
    assert t.startswith("Your new Short 'You wake up at noon' is ready, nothing is posted yet: Good posts it, Don't publish keeps it off every platform.") and abs(h - 24) < 0.05, (t, h)
    assert "If you do nothing for 24 hours it is posted by your silence" in t and "drive.google.com/file/d/f8c" in t
    v = VER._row(sid); assert v["via"] == "eye" and v["action_id"] == c[0]["id"] and not v["verdict"], v
    core.set_setting("OWNER_VERDICT_SINCE", core.iso(core.now_utc() - dt.timedelta(days=1)))
    core.store().append("Ladder", [{"id": sid, "yt_id": "y8", "posted": core.iso(), "state": "POSTED", "topic": "noon"}])
    VER.sync(); assert [r["kind"] for r in _acts() if r.get("episode_id") == sid] == ["special_ready"]          # never a second message for one Short
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=25)); assert posted == [sid], posted        # his silence posts it (item 223)

def test_o3_the_first_shorts_keep_their_longer_wait(monkeypatch, setting):
    sid = "SH209912140601"; _SH, _SP, _p, c = _eye(monkeypatch, setting, sid, reviewed=0)
    assert len(c) == 1 and "If you do nothing for 24 hours" in c[0]["text"] and json.loads(c[0]["buttons"])[1][0] == "Don't publish", c      # JOB 54 item 2: under his eye the first ones wait SHORT_EYE_WAIT_H like the rest (was 72)

def test_join_his_line_is_asked_once_when_an_eye_short_is_public_by_good_or_silence_never_when_refused(monkeypatch, setting):
    """TOOLS JOIN (the desk's ruling on V1c against O3, his item 557): the eye card makes the Short's verdict row at the card, so verdicts.sync's
    ask - and V1c's second message with it, his own last words - never came. With SHORT_EYE_ON his line is asked ONCE when the Short is public,
    by his Good or by his silence; never for a Short he refused; never twice. The row gets the public Short's url and topic (maker.for_draw
    finds his line by topic), so the long video of that topic can end on it."""
    from whatifs.org import verdicts as VER
    setting("MAKER_LINE_ON", "TRUE"); core.set_setting("OWNER_VERDICT_SINCE", core.iso(core.now_utc() - dt.timedelta(days=1)))
    lines = lambda sid: [r for r in _acts() if r.get("episode_id") == sid and r.get("kind") == "maker_line"]
    public = lambda sid, topic: core.store().append("Ladder", [{"id": sid, "yt_id": f"y{sid[-2:]}", "posted": core.iso(), "state": "POSTED", "topic": topic}])
    good = "SH209912150600"; _SH, _SP, posted, c = _eye(monkeypatch, setting, good)
    assert str(NT.answer(c[0]["id"], f"SPECIAL GOOD {good}", who="dash")).startswith("posted") and posted == [good]
    VER.sync(); assert lines(good) == []                                                                   # not public yet: nothing is asked before it is out
    public(good, "noon"); VER.sync(); VER.sync()
    assert len(lines(good)) == 1 and [r["kind"] for r in _acts() if r.get("episode_id") == good] == ["special_ready", "maker_line"], _acts()      # ONCE: the eye card + his line, as before O3 (verdict ask + line)
    assert VER._row(good)["topic"] == "noon" and VER._row(good)["url"] == "https://youtu.be/y00", VER._row(good)
    quiet = "SH209912150601"; _SH, _SP, posted, c = _eye(monkeypatch, setting, quiet)
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=25)); assert posted == [quiet], posted      # his silence posts it ...
    public(quiet, "rain"); VER.sync(); VER.sync(); assert len(lines(quiet)) == 1 and VER._row(quiet)["topic"] == "rain"      # ... and his line is asked once
    no = "SH209912150602"; _SH, _SP, posted, c = _eye(monkeypatch, setting, no)
    NT.answer(c[0]["id"], f"SPECIAL STOP {no}", who="dash"); VER.sync(); VER.sync()
    assert lines(no) == [] and posted == [], (lines(no), posted)                                           # refused: never asked
    setting("SHORT_EYE_ON", "FALSE"); VER.sync(); assert len(lines(good)) == len(lines(quiet)) == 1 and lines(no) == []      # the switch off later: nothing twice

def test_o3_dont_publish_keeps_it_off_and_one_tap_says_why(monkeypatch, setting):
    from whatifs.org import verdicts as VER
    sid = "SH209912140602"; SH, SP, posted, c = _eye(monkeypatch, setting, sid)
    said = NT.answer(c[0]["id"], f"SPECIAL STOP {sid}", who="dash")
    row = next(r for r in core.store().rows("Specials") if r["id"] == sid)
    assert row["status"] == "HELD (his word: not published)" and SH._kept(row) and SH._refused(row), (said, row)
    assert VER.read(VER._row(sid)["verdict"]) == "down"
    why = [r for r in _acts() if r["kind"] == "short_why"]
    assert len(why) == 1 and _btns(why[0]["id"]) == ["First line weak", "Confusing", "Voice", "Pictures", "Dull"] and why[0] not in NT.needs(), why
    assert NT.klass("short_why") == NT.INFORM and why[0]["expires_at"] and not why[0]["default_action"]
    NT.answer(why[0]["id"], f"SHORT WHY {sid} voice", who="dash")
    assert VER._row(sid)["text"] == "Not published by him: the voice"
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(days=30)); SP.ready_sweep(); assert posted == [], posted      # never posted by anything

def test_o3_on_whatsapp_the_answer_to_dont_publish_is_the_why_list(monkeypatch, setting):
    import base64
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from whatifs import wa as WA
    sid = "SH209912140603"; SH, SP, posted, c = _eye(monkeypatch, setting, sid)
    sent = []; monkeypatch.setattr(WA, "_wire", lambda body: sent.append(body) or "wamid.Y"); monkeypatch.setattr(WA, "in_window", lambda now=None: True)
    key = base64.b64encode(bytes(range(32))).decode(); monkeypatch.setenv("WA_RELAY_KEY", key); nn = os.urandom(12)
    msg = {"messages": [{"id": "wamid.O3", "type": "interactive", "payload": f"ACT|{c[0]['id']}|1"}]}
    ct = AESGCM(base64.b64decode(key)).encrypt(nn, json.dumps(msg).encode(), None)
    WA.handle_inbound(json.dumps({"c": base64.b64encode(ct).decode(), "n": base64.b64encode(nn).decode()}))
    assert len(sent) == 1 and sent[0]["interactive"]["type"] == "list", sent
    rows = [r["title"] for s in sent[0]["interactive"]["action"]["sections"] for r in s["rows"]]
    assert rows == ["First line weak", "Confusing", "Voice", "Pictures", "Dull"] and "Not published" in sent[0]["interactive"]["body"]["text"], sent

# ------------------------------------------------------------------ O2: one weekly pick
def _bench(n=10):
    core.store().append("Premise_Bench", [{"bench_id": f"B{i}", "added": core.iso(), "status": "READY", "premise": f"what if premise {i} happened", "headline": f"Headline {i}",
                                           "combined": f"{9.0 - 0.1 * i:.2f}", "src": "", "family": ""} for i in range(n)]
                         + [{"bench_id": "BOWN", "added": core.iso(), "status": "READY", "premise": "his own", "combined": "", "src": "owner"},      # as O1 writes his topic: no judges' score
                            {"bench_id": "BCOM", "added": core.iso(), "status": "READY", "premise": "a viewer's question", "combined": "1.0", "src": "comment"}])

def test_o2_one_row_a_week_with_the_coming_topics(setting):
    from whatifs import touches as TO
    setting("TWO_SCREENS_ON", "TRUE"); setting("WEEK_PICK_ON", "TRUE"); _bench()
    aid = TO.week_pick(T0); a = _act(aid)
    assert a["kind"] == "week_pick" and _btns(aid) == [f"Topic {i + 1}" for i in range(8)] and "week_pick" in NT.DASH_PRIVATE, a
    assert [v for _l, v in json.loads(a["buttons"])] == [f"WATCH B{i}" for i in range(8)] and "\n1. Headline 0" in a["text"] and "BOWN" not in a["buttons"]
    assert a["text"].startswith("The Short topics coming up - tap Topic 1 to Topic 8 for any you would watch (optional: with no tap the pipeline chooses).")
    assert NT.klass("week_pick") == NT.INFORM and a not in NT.needs() and a["expires_at"] and not a["default_action"], a
    assert TO.week_pick(T0 + dt.timedelta(days=1)) is None and TO.week_pick(T0 + dt.timedelta(days=7))      # once a week
    assert core.S("WEEK_PICK_WEEK") == TO._week(T0 + dt.timedelta(days=7))                              # the week it looked: no tab is read again that week
    setting("WEEK_PICK_ON", "FALSE"); assert TO.week_pick(T0 + dt.timedelta(days=14)) is None

def test_o2_his_pick_weighs_the_choice_and_no_tap_is_the_pipelines(setting):
    from whatifs import touches as TO, shorts2 as SH
    setting("TWO_SCREENS_ON", "TRUE"); setting("WEEK_PICK_ON", "TRUE"); _bench()
    assert SH.pick_topic(None, T0, None)["bench_id"] == "B0"                                       # no tap: the pipeline's own choice
    aid = TO.week_pick(T0); said = NT.answer(aid, "WATCH B3", who="dash")
    assert "B3" in TO.picks() and said == "Kept: you would watch 'Headline 3' - it weighs in the choice of the next Shorts.", said
    nxt = [r for r in _acts() if r["kind"] == "week_pick" and r["status"] == "OPEN"]
    assert len(nxt) == 1 and len(_btns(nxt[0]["id"])) == 7 and "WATCH B3" not in nxt[0]["buttons"] and nxt[0]["text"].startswith("Kept: you would watch 'Headline 3'. Any other?"), nxt
    assert SH.pick_topic(None, T0, None)["bench_id"] == "B3"                                       # his pick weighs (1.5 points on the judges' 0-10)
    setting("OWNER_PICK_WEIGHT", "0"); assert SH.pick_topic(None, T0, None)["bench_id"] == "B0"
    b = core.store().rows("Premise_Bench"); assert next(x for x in b if x["bench_id"] == "B3")["combined"] == "8.70"      # the bench itself is never written

def test_o1_the_chats_build_it_reply_carries_not_what_i_meant(monkeypatch, o1):
    import base64
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from whatifs import wa as WA
    _labels(monkeypatch, order=True, kind="change_request", department="none"); sent = []
    monkeypatch.setattr(WA, "_wire", lambda body: sent.append(body) or "wamid.Z")
    monkeypatch.setattr(WA, "chat", lambda text, deep=False: ("I can build that.", "a countdown clock on every cold open", "feature"))
    key = base64.b64encode(bytes(range(32))).decode(); monkeypatch.setenv("WA_RELAY_KEY", key); nn = os.urandom(12)
    c = AESGCM(base64.b64decode(key)).encrypt(nn, json.dumps({"messages": [{"id": "wamid.O1b", "type": "text", "text": "Add a countdown clock to every cold open."}]}).encode(), None)
    WA.handle_inbound(json.dumps({"c": base64.b64encode(c).decode(), "n": base64.b64encode(nn).decode()}))
    aid = _rows()[-1]["action"]; b = sent[-1]["interactive"]["action"]["buttons"]
    assert len(sent) == 1 and [x["reply"]["title"] for x in b] == ["Build it", "Park", "Not what I meant"] and b[2]["reply"]["id"] == f"ACT|{aid}|2", sent

# ------------------------------------------------------------------ O3a: his eye never slows the chase of a winner
def _hours(c): return (core.parse_iso(c["expires_at"]) - core.parse_iso(c["created"])).total_seconds() / 3600

def test_o3a_a_winners_follow_up_waits_3_hours_a_planned_short_24(monkeypatch, setting):
    sid = "BRK209912140600"; _SH, _SP, posted, c = _eye(monkeypatch, setting, sid)
    assert len(c) == 1 and abs(_hours(c[0]) - 3) < 0.05 and "If you do nothing for 3 hours it is posted by your silence" in c[0]["text"], c
    assert json.loads(c[0]["buttons"]) == [["Good", f"SPECIAL GOOD {sid}"], ["Don't publish", f"SPECIAL STOP {sid}"]]
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=2.5)); assert posted == []
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=3.2)); assert posted == [sid], posted          # released by his silence after 3 hours, not 24
    sid2 = "SH209912140610"; _SH, _SP, posted2, c2 = _eye(monkeypatch, setting, sid2)
    assert abs(_hours(c2[0]) - 24) < 0.05 and "If you do nothing for 24 hours" in c2[0]["text"]
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=3.2)); assert posted2 == []                   # a planned Short keeps its day
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=24.2)); assert posted2 == [sid2], posted2

def test_o3a_among_the_first_shorts_a_follow_up_takes_the_smaller_wait(monkeypatch, setting):
    _SH, _SP, _p, c = _eye(monkeypatch, setting, "BRK209912140601", reviewed=0)
    assert abs(_hours(c[0]) - 3) < 0.05 and "If you do nothing for 3 hours" in c[0]["text"], c
    _SH, _SP, _p, c = _eye(monkeypatch, setting, "SH209912140611", reviewed=0)
    assert abs(_hours(c[0]) - 24) < 0.05                                                                   # a planned one of the first three: SHORT_EYE_WAIT_H (JOB 54 item 2; was 72 hours)

def test_o3a_good_and_dont_publish_work_the_same_on_a_follow_up(monkeypatch, setting):
    from whatifs.org import verdicts as VER
    sid = "BRK209912140602"; SH, SP, posted, c = _eye(monkeypatch, setting, sid)
    NT.answer(c[0]["id"], f"SPECIAL GOOD {sid}", who="dash"); assert posted == [sid] and VER.read(VER._row(sid)["verdict"]) == "up"
    sid2 = "BRK209912140603"; SH, SP, posted2, c2 = _eye(monkeypatch, setting, sid2)
    said = NT.answer(c2[0]["id"], f"SPECIAL STOP {sid2}", who="dash")
    row = next(r for r in core.store().rows("Specials") if r["id"] == sid2)
    assert row["status"] == "HELD (his word: not published)" and posted2 == [] and [r["kind"] for r in _acts() if r.get("episode_id") == sid2] == ["special_ready", "short_why"], said

def test_o3a_off_is_the_wait_of_today(monkeypatch, setting):
    _SH, _SP, _p, c = _eye(monkeypatch, setting, "BRK209912140604", reviewed=0, eye="FALSE")       # SHORT_EYE_ON FALSE: Approve / Remake, 72 hours, as before
    assert abs(_hours(c[0]) - 72) < 0.05 and json.loads(c[0]["buttons"])[0][0] == "Approve" and c[0]["text"].startswith("Your new Short waits for your Approve"), c
    setting("SHORT_EYE_FOLLOW_H", "0"); _SH, _SP, _p, c = _eye(monkeypatch, setting, "BRK209912140605")
    assert abs(_hours(c[0]) - 24) < 0.05                                                                  # 0 = a follow-up waits as a planned Short (O3)

# ------------------------------------------------------------------ O3b: a refused Short's replacement goes through the money door
def test_o3b_a_refused_short_is_replaced_only_while_the_month_pays_and_never_trips_a_stop(monkeypatch, setting):
    """Three Shorts made and refused in a row: each replacement is asked at the doors of any Short (the month's split, _budget_ok); the third
    refusal's why row says no further Short fits; the next tick makes nothing and moves nothing; the three never trip the stop of held Shorts."""
    from tests.test_v11_shorts import _quiet, _bench
    from tests.conftest import OLD_CLIPS, OLD_MOTION
    from whatifs import shorts2 as SH, governor as G
    for k in list(OLD_CLIPS) + list(OLD_MOTION): setting(k, core.DEFAULTS[k][0])
    for k, v in (("TWO_SCREENS_ON", "TRUE"), ("SHORT_EYE_ON", "TRUE"), ("OWNER_VERDICT_ON", "TRUE"), ("RELEASE_SHEET_ON", "TRUE"), ("MONTH_RESERVE_INR", "0")): setting(k, v)
    _quiet(monkeypatch); _bench("What if the Moon left tonight?", "What if gravity doubled?", "What if the oceans froze?", "What if the Sun went out?")
    made = lambda: sum(1 for r in core.store().rows("Specials") if r.get("made"))
    monkeypatch.setattr(SH, "est_inr", lambda fmt, pl=None: 100.0); monkeypatch.setattr(G, "short_inr", lambda: 100.0)
    monkeypatch.setattr(G, "max_long_videos", lambda: 0); monkeypatch.setattr(G, "production_room_inr", lambda: 350.0 - 100.0 * made())      # the month pays three Shorts
    t, whys = dt.datetime(2026, 12, 2, 6, 0, tzinfo=dt.timezone.utc), []
    for i in range(3):
        r = SH.run(now=t + dt.timedelta(hours=25 * i)); assert r.get("ok") and r["status"] == "AWAITING_APPROVAL", r
        card = next(x for x in _acts() if x["kind"] == "special_ready" and x.get("episode_id") == r["id"])
        NT.answer(card["id"], f"SPECIAL STOP {r['id']}", who="dash")
        whys.append(next(x for x in _acts() if x["kind"] == "short_why" and x.get("episode_id") == r["id"])["text"])
    nxt = (core.now_utc().replace(day=1) + dt.timedelta(days=32)).replace(day=1)
    line = f" No further Short fits this month's limit, so none is made in its place; the next one comes in {nxt:%B}, when the new month's limit starts."
    assert [line in w for w in whys] == [False, False, True], whys
    assert whys[2] == "Not published: your new Short stays off every platform and does not count among the month's Shorts." + line + " If you like, one tap says why - the writers learn from it."
    st = core.store(); before = ({r["key"]: r["value"] for r in st.rows("Settings")}, [dict(r) for r in st.rows("Specials")], len(st.rows("Episodes")))
    r = SH.run(now=t + dt.timedelta(hours=75)); assert r == {"ok": False, "skipped": "not due"}, r          # no fourth: the month's room is spent ...
    assert "this month's money pays 0 Shorts" in SH.cadence(t + dt.timedelta(hours=75))[1]                  # ... at the money door of any Short
    assert ({r["key"]: r["value"] for r in st.rows("Settings")}, [dict(r) for r in st.rows("Specials")], len(st.rows("Episodes"))) == before      # nothing else reduced or moved
    assert made() == 3 and not [x for x in _acts() if x["kind"] == "shorts_kept"]
    monkeypatch.setattr(G, "production_room_inr", lambda: 5000.0)
    assert SH.cadence(t + dt.timedelta(hours=75)) == (True, "")                                         # three refusals in a row are no stop: the next Short is due

# ------------------------------------------------------------------ O5n: every paid part earns its place (his items 645, 646)
UNTRACED = {"D2", "observatory", "features", "auditor", "premortem"}      # T5: this list may only SHRINK - a part leaves it only when its every route to a video is on record per video

def _iso(y, m, d): return core.iso(dt.datetime(y, m, d, 9, 0, tzinfo=dt.timezone.utc))
def _at(y, m, d): return dt.datetime(y, m, d, 6, 0, tzinfo=dt.timezone.utc)
def _quiet_rows(): return [r for r in _acts() if r["kind"] == "part_quiet"]

@pytest.fixture()
def o5(setting):
    from whatifs.org import earn as EARN
    for k in ("PARTS_EARN_ON", "LIBRARIAN_ON", "ORG_ON", "COUNCIL_ON"): setting(k, "TRUE")
    EARN.register(); return EARN

def _month(y, m, dept="L", inr="6", video=True, n=1):
    """A calendar month on record: a paid run of `dept` (Org_Audit, its own thinking money) and, with `video`, one published Short with its session."""
    st = core.store(); st.append("Org_Audit", [{"ts": _iso(y, m, 10), "kind": "run", "dept": dept, "budget": "org", "cost_inr": inr}])
    if video:
        vid = f"SH{y}{m:02d}{n:02d}"
        st.append("Specials", [{"ts": _iso(y, m, 12), "id": vid, "kind": "short", "yt_id": f"y{vid}", "made": _iso(y, m, 12), "status": "POSTED"}])
        st.append("Sessions", [{"id": f"S{vid}", "dept": "D14", "episode_id": vid, "started": _iso(y, m, 11), "playbook_id": f"PB{vid}"}])

def test_o5_a_traced_part_dry_two_measured_months_goes_quiet_and_comes_back(o5):
    from whatifs import governor as G
    EARN = o5
    assert EARN.month_round(_at(2027, 1, 5)) == {"since": "2027-01"}                      # the first run judges nothing
    caps = G._org_caps_inr(); assert caps > 0
    _month(2027, 2); _month(2027, 3)
    did = EARN.month_round(_at(2027, 4, 2)); assert did["quiet"] == ["L"] and core.S("LIBRARIAN_ON", bool) is False, did
    q = _quiet_rows()
    assert len(q) == 1 and q[0]["text"] == "The Librarian: quiet since April 2027 - it reached no video for two months; Rs 6 a month is no longer spent." and _btns(q[0]["id"]) == ["Turn back on"], q
    assert NT.klass("part_quiet") == NT.INFORM and q[0] not in NT.needs() and not q[0]["default_action"]
    assert G._org_caps_inr() == caps                                                      # its money stays held: unspent room, never production's
    assert EARN.month_round(_at(2027, 4, 20)) == {} and len(_quiet_rows()) == 1           # once a month: the line is served once
    EARN.month_round(_at(2027, 5, 2)); EARN.month_round(_at(2027, 6, 2)); assert core.S("LIBRARIAN_ON", bool) is False
    did = EARN.month_round(_at(2027, 7, 2)); assert did["tried"] == ["L"] and core.S("LIBRARIAN_ON", bool) is True      # three quiet months: tried for one month
    assert all(r["status"] != "OPEN" for r in _quiet_rows())                               # settled: its line leaves by itself
    _month(2027, 7); did = EARN.month_round(_at(2027, 8, 2)); assert did["quiet"] == ["L"] and core.S("LIBRARIAN_ON", bool) is False      # its month reached nothing
    q = [r for r in _quiet_rows() if r["status"] == "OPEN"]; assert len(q) == 1 and "quiet since August 2027" in q[0]["text"]
    said = NT.answer(q[0]["id"], "PART ON L", who="dash")
    assert said == "Back on: The Librarian runs again, and it is never made quiet by this rule again." and core.S("LIBRARIAN_ON", bool) is True, said
    _month(2027, 8); _month(2027, 9); assert EARN.month_round(_at(2027, 10, 2))["quiet"] == [] and core.S("LIBRARIAN_ON", bool) is True      # his word is remembered

def test_o5_a_part_that_reached_one_video_stays(o5):
    EARN = o5; EARN.month_round(_at(2027, 1, 5)); st = core.store()
    st.append("Palace_Items", [{"id": "pi_digest_d14", "departments": json.dumps(["D14"]), "status": "accepted"}])
    st.append("Palace_Versions", [{"version": 1, "ts": _iso(2027, 2, 1), "actor": "librarian", "action": "add", "item_id": "pi_digest_d14"}])
    _month(2027, 2); _month(2027, 3)
    assert EARN.ledger("2027-02", since="2027-01")["L"] == {"inr": 6.0, "videos": 1, "measured": True}
    assert EARN.month_round(_at(2027, 4, 2))["quiet"] == [] and core.S("LIBRARIAN_ON", bool) is True and not _quiet_rows()

def test_o5_untraced_parts_holding_checks_and_the_writers_room_are_never_touched_and_the_rule_costs_nothing(o5, monkeypatch):
    from whatifs import models as M
    EARN = o5; EARN.month_round(_at(2027, 1, 5)); st = core.store()
    for m in (2, 3):
        for d in ("D2", "D3", "C"): _month(2027, m, dept=d, video=False)                # R&D (untraced), the Review Board (a holding check), the Council
        st.append("Cost_Log", [{"ts": _iso(2027, m, 10), "item": "ai", "inr": "9", "role": r} for r in ("optimizer", "auditor", "premortem", "owner_desk")])
        _month(2027, m, inr="0", n=2)                                                    # videos went out; the Librarian spent nothing
    before = {r["key"]: r["value"] for r in st.rows("Settings")}; costs = len(st.rows("Cost_Log"))
    monkeypatch.setattr(M, "ask", lambda *a, **k: (_ for _ in ()).throw(AssertionError("the rule asks no model")))
    did = EARN.month_round(_at(2027, 4, 2)); after = {r["key"]: r["value"] for r in st.rows("Settings")}
    assert did["quiet"] == [] and {k for k in after if after[k] != before.get(k)} == {"PARTS_EARN_STATE"}, did      # no switch of any of them moved
    assert len(st.rows("Cost_Log")) == costs and not _quiet_rows()                         # Rs 0, and no table is put to him
    led = json.loads(core.S("PARTS_EARN_STATE"))["ledger"]["2027-03"]
    assert led["D2"] == [6.0, None, True] and led["C"] == [6.0, None, True] and led["optimizer"] == [9.0, None, True] and led["L"] == [0.0, 0, True], led

def test_o5_nothing_goes_quiet_before_two_measured_months(o5):
    EARN = o5; EARN.month_round(_at(2027, 1, 20))                                         # the first run, mid-January: January is no whole month
    _month(2027, 1); _month(2027, 2); assert EARN.month_round(_at(2027, 3, 1))["quiet"] == [] and core.S("LIBRARIAN_ON", bool) is True
    _month(2027, 3, video=False); assert EARN.month_round(_at(2027, 4, 1))["quiet"] == []   # money spent, no video published: not measured, never dry
    _month(2027, 4); assert EARN.month_round(_at(2027, 5, 1))["quiet"] == []              # the month not measured broke the row
    _month(2027, 5); assert EARN.month_round(_at(2027, 6, 1))["quiet"] == ["L"]

def test_o5_off_weighs_nothing_and_the_learning_job_runs_it(o5, setting):
    from whatifs import cli
    EARN = o5; setting("PARTS_EARN_ON", "FALSE")
    assert EARN.month_round(_at(2027, 4, 2)) == {} and not core.S("PARTS_EARN_STATE") and EARN.held("L") is False
    cli.parts_round(); assert not core.S("PARTS_EARN_STATE")
    setting("PARTS_EARN_ON", "TRUE"); cli.parts_round(); assert json.loads(core.S("PARTS_EARN_STATE"))["since"] == core.now_utc().strftime("%Y-%m")

def test_o5_the_untraced_list_may_only_shrink_and_every_paid_part_is_in_the_trace():
    from whatifs.org import earn as EARN, registry as REG
    keys = {p["key"] for p in EARN.PARTS}
    assert {p["key"] for p in EARN.PARTS if p["state"] == "untraced"} <= UNTRACED
    assert set(REG.caps()) <= keys and {"D3", "premortem", "auditor", "optimizer", "card_replay", "features", "desk", "D1", "C", "learner", "monthly_brief"} <= keys
    assert all(p["state"] in ("traced", "untraced", "never") and p["why"] and p["writes"] and p["taken"] for p in EARN.PARTS)
    assert not [p["key"] for p in EARN.PARTS if p["state"] == "traced" and p["key"] in ("D3", "C", "D1", "desk", "optimizer", "card_replay", "learner")]
