"""REVIEW1 LIST A (NOTES/LIVE_AUDIT/REVIEW1_MEND_BRIEF.md, 11 Dec 2026): what the owner sees and taps - WhatsApp cards, e-mail, the phone dashboard.
One test (or more) per item, each through the real code path, each red on ec6203f before its mend."""
import datetime as dt, json
from whatifs import core, notify as NT, dash as DS


def _cost(provider, inr, ts="2026-12-01T00:00:00Z"):
    r = {c: "" for c in core.TABS["Cost_Log"]}; r.update(ts=ts, item="probe", role="probe", provider=provider, inr=str(inr), basis="measured")
    core.store().append("Cost_Log", [r]); core.refresh_spend()

def _open(kind=None):
    return [r for r in NT.open_rows() if kind is None or r.get("kind") == kind]


# ------------------------------------------------------------------ A2: no balance from a shipped default; one wording for what he types
def test_a2_no_balance_runway_or_stop_is_built_from_a_shipped_default(monkeypatch, setting):
    from whatifs import governor as G, manage as MG, publish as PUB
    from whatifs.org import finance as FIN
    setting("USD_INR", "99"); setting("AUTO_RELOAD_ON", "FALSE"); setting("STRATEGY_ON", "FALSE")
    assert not any(r.get("key") in ("FAL_FUNDED_USD", "ANTHROPIC_FUNDED_USD") for r in core.store().rows("Settings"))      # nothing he loaded is on record
    _cost("fal", 12 * 99); _cost("anthropic", 30 * 99)                                     # USD 12 and 30 spent: above the shipped 10 and 25
    assert G._balance("fal") is None and G._balance("anthropic") is None                  # never 10 - 12 or 25 - 30
    assert G.fal_allowed() and G.claude_allowed()                                         # a number nobody typed never stops a picture or a Claude call
    assert G.runway_days("fal") == 999 and G.runway_days("anthropic") == 999
    mails = []; monkeypatch.setattr(PUB, "email", lambda subject, html, *a, **k: (mails.append((str(subject), str(html))), True)[1])
    MG.money_check()
    assert not [h for s, h in mails if "days</b> of credit left" in h or "Top-up" in s], mails     # no "runs out in N days" from a shipped default
    provs = {p["provider"]: p for p in FIN._providers()}
    assert provs["fal"].get("untold") and provs["fal"]["balance_usd"] is None, provs
    text = FIN.advice(core.now_utc())
    assert "fal: not counted yet" in text and "fal: Rs" not in text and "anthropic: Rs" not in text, text
    rows = {r["id"]: r for r in DS._balance_rows()}
    assert (rows["fal"]["state"], rows["fal"]["v"]) == ("UNTRACKED", None)                 # the dashboard and the advice agree


def test_a2_one_wording_for_what_he_types_and_the_box_takes_the_balance(monkeypatch, setting):
    from whatifs import governor as G, manage as MG
    setting("USD_INR", "99"); setting("AUTO_RELOAD_ON", "FALSE"); setting("STRATEGY_ON", "FALSE")
    one = "type the balance fal's own page shows now, in US dollars"
    assert one in {r["id"]: r for r in DS._balance_rows()}["fal"]["note"]                   # the dashboard's note
    html = MG._recharge_html([(3.0, "fal", "pictures and clips", "https://fal.ai/dashboard/billing", "about 3 days of credit left.")], [])
    assert "type the balance its own page shows now, in US dollars." in html and "type the amount" not in html, html      # the top-up mail
    page = open("mission_control/mission_control.html", encoding="utf-8").read()
    assert "USD you added" not in page and "Record USD ${v.toFixed(2)} added to" not in page                   # the box asks for the same thing
    assert "Balance its page shows, USD" in page and "Type the balance ${b.name}'s own page shows now, in US dollars: 1 to 1,000." in page
    _cost("fal", 12 * 99)
    assert DS.funded("fal", "30")[0] and abs(G._balance("fal") - 30.0) < 0.01             # first recharge: what he typed is what is left
    _cost("fal", 5 * 99)
    assert DS.funded("fal", "40")[0] and abs(G._balance("fal") - 40.0) < 0.01             # a later one too: the page's balance, never added to the old count
    lim = core.S("MACHINE_LIMIT_USD", float)
    assert DS.funded("github", "3")[0] and core.S("MACHINE_LIMIT_USD", float) == lim + 3     # "I raised it": GitHub's limit still adds the raise


# ------------------------------------------------------------------ A9: the alarm of a default that failed leaves once its card is settled
def _failing_card(monkeypatch, kind, fail):
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    def dflt(row):
        if fail[0]: raise RuntimeError("planted: the default's call failed")
    monkeypatch.setitem(NT.DEFAULTS, kind, dflt)
    aid = NT.send(kind, "Pick one", [("A", "PICK A"), ("B", "PICK B")], tier="week", default="A is used", expires_h=1)
    alarm = lambda: next(r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"pipeline_stop|default|{aid}")
    return aid, alarm

def test_a9_the_alarm_of_a_failed_default_closes_when_the_default_runs_later(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); fail = [True]; later = core.now_utc() + dt.timedelta(hours=2)
    aid, alarm = _failing_card(monkeypatch, "a9_card", fail)
    assert NT.expire_defaults(later) == 0 and alarm()["status"] == "OPEN"                          # the default raised: ONE alarm, the card open again
    assert NT.expire_defaults(later) == 0 and alarm()["status"] == "OPEN"                          # it raised again: the alarm stands
    fail[0] = False
    assert NT.expire_defaults(later) == 1
    a = alarm(); assert (a["status"], a["channel"]) == ("ANSWERED", "self") and a["answer"] == "closed by itself: the default ran at a later try", a
    assert not [r for r in NT.needs() if r["kind"] == "pipeline_stop"] and a["id"] in [r["id"] for r in NT.group_rows("decided")]      # gone from Needs you; told 48 hours under Decided

def test_a9_his_tap_on_the_card_closes_its_failed_defaults_alarm(monkeypatch, setting):
    fail = [True]; later = core.now_utc() + dt.timedelta(hours=2)                              # the switch off (as shipped): the alarm is a "now" row
    aid, alarm = _failing_card(monkeypatch, "a9_card2", fail)
    NT.expire_defaults(later); assert alarm()["status"] == "OPEN"
    NT.answer(aid, "PICK B")
    a = alarm(); assert a["status"] == "ANSWERED" and a["answer"] == "closed by itself: you answered the message", a


# ------------------------------------------------------------------ A10: the "fix request did not run to its end" card leaves when the video is no longer held
def test_a10_the_lost_fix_request_card_leaves_when_the_video_is_no_longer_held(monkeypatch, setting):
    from whatifs import manage as MG, builds as BLD, publish as PUB, contract as CON
    setting("TWO_SCREENS_ON", "TRUE"); monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setenv("GH_REPO", "him/repo")
    t6 = dt.datetime(2026, 12, 12, 10, 0, tzinfo=dt.timezone.utc)
    core.store().append("Episodes", [{"episode_id": "EPA10", "status": "HOLD_QC"}])
    issues = [{"number": 51, "title": "FIX EPA10", "created_at": core.iso(t6 - dt.timedelta(hours=5))}]
    monkeypatch.setattr(MG, "_gh", lambda path: list(issues) if path.startswith("/issues") else {"workflow_runs": []})
    monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: True)
    setting("FIX_RETRY_STATE", json.dumps({"51": [3, core.iso(t6 - dt.timedelta(hours=2))]}))
    MG.fix_sweep(t6)
    card = [r for r in _open("contract_hold") if r["dedupe_key"] == "fix_lost|51"]
    assert len(card) == 1 and card[0]["episode_id"] == "EPA10", card                                # the card names its video
    MG.fix_sweep(t6); CON.hold_sweep(); assert [r["id"] for r in _open("contract_hold")] == [card[0]["id"]]      # still held: it stays
    core.store().replace("Episodes", [{"episode_id": "EPA10", "status": "SCHEDULED"}])             # the hold ended by another road
    MG.fix_sweep(t6); CON.hold_sweep()
    assert _open("contract_hold") == [] and not NT.needs(), _open()                                 # it left by itself


def test_a10_a_card_written_before_the_mend_leaves_too(monkeypatch, setting):
    from whatifs import manage as MG
    setting("TWO_SCREENS_ON", "TRUE"); setting("FIX_RETRY_ON", "FALSE")                             # the switch off: the sweep still closes what is settled
    core.store().append("Episodes", [{"episode_id": "EPA10B", "status": "LIVE"}, {"episode_id": "EPA10C", "status": "HOLD_QC"}])
    for n, ep in ((61, "EPA10B"), (62, "EPA10C"), (63, "EPGONE")):
        NT.send("contract_hold", f"A fix request did not run to its end. Your fix request FIX {ep} was started again 3 times and did not run to its end.", dedupe_key=f"fix_lost|{n}")
    MG.fix_sweep()
    assert sorted(r["dedupe_key"] for r in _open("contract_hold")) == ["fix_lost|62", "fix_lost|63"]      # still held, and a video not on record: never closed by a guess


# ------------------------------------------------------------------ A11: a late or second tap is answered in plain words
def test_a11_a_late_tap_is_told_what_happened_in_plain_words(monkeypatch, setting):
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    later = core.now_utc() + dt.timedelta(hours=2)
    d = NT.send("a11_card", "Pick one", [("Keep it", "KEEP A11"), ("Change it", "CHANGE A11")], default="it stays as it is", expires_h=1)
    NT.expire_defaults(later)
    said = NT.answer(d, "CHANGE A11")
    assert said == "That was already settled: it ran by default (it stays as it is).", said           # never "A2026... already DEFAULTED"
    t = NT.send("a11_card", "Pick again", [("Keep it", "KEEP B11"), ("Change it", "CHANGE B11")], default="it stays", expires_h=5, dedupe_key="a11|b")
    NT.answer(t, "CHANGE B11")
    assert NT.answer(t, "KEEP B11") == 'That was already settled: you tapped "Change it".'
    c = NT.send("a11_card", "Pick a third", [("OK", "OK")], default="x", expires_h=5, dedupe_key="a11|c"); NT.close_key("a11|c", "you recorded a fal recharge")
    assert NT.answer(c, "OK") == "That was already settled: you recorded a fal recharge."
    for out in (said,): assert t not in out and d not in out and "ANSWERED" not in out and "DEFAULTED" not in out
    i = next(k for k, (l, v) in enumerate(json.loads(next(r for r in core.store().rows("Owner_Actions") if r["id"] == t)["buttons"])) if v == "KEEP B11")
    assert DS.route(f"ACT|{t}|{i}") == (False, 'That was already settled: you tapped "Change it".')        # WhatsApp and the dashboard: "Not done: That was already settled: ..."


# ------------------------------------------------------------------ A1: the title pick and the comment-reply ask ship off; no title pick for format B
def test_a1_as_shipped_no_title_card_and_no_reply_is_asked(monkeypatch, setting):
    from whatifs import packaging as PK, community as CM
    from tests.test_job4b_face import _made_short
    setting("TWO_SCREENS_ON", "TRUE"); st = core.store()
    assert core.DEFAULTS["SHORT_TITLE_PICK_ON"][0] == "FALSE" and core.DEFAULTS["COMMENT_REPLY_ASK_ON"][0] == "FALSE"
    _made_short("SH209912111101")
    st.append("Comment_Queue", [{"ts": core.iso(), "episode_id": "EPA1", "comment_id": f"a1c{i}", "text": f"Guilty {i}", "draft": "Noted for the record.", "status": "QUEUED"} for i in range(3)])
    assert PK.short_title_ready() == 0 and CM.reply_ready({"episode_id": "EPA1"}) == 0
    assert not [r for r in st.rows("Owner_Actions") if r["kind"] in ("short_title", "comment_reply")]        # nothing put to him
    setting("SHORT_TITLE_PICK_ON", "TRUE"); setting("COMMENT_REPLY_ASK_ON", "TRUE")                     # the old values: the old behaviour
    assert PK.short_title_ready() == 1 and CM.reply_ready({"episode_id": "EPA1"}) == 3

def test_a1_no_title_pick_for_a_format_b_short_even_when_on(setting):
    from whatifs import packaging as PK
    from tests.test_job4b_face import _made_short
    setting("TWO_SCREENS_ON", "TRUE"); setting("SHORT_TITLE_PICK_ON", "TRUE"); st = core.store()
    _made_short("SH209912111102", title="Your First Day On Mars (Day 3)"); _made_short("SH209912111103")
    st.update("Specials", "id", "SH209912111102", {"format": "B"}); st.update("Specials", "id", "SH209912111103", {"format": "A"})
    assert PK.short_title_ready() == 1
    assert [r["episode_id"] for r in st.rows("Owner_Actions") if r["kind"] == "short_title"] == ["SH209912111103"]      # the B Short keeps its series title


# ------------------------------------------------------------------ A3: the A/B-test note only for a film that is really public; words for his phone
def test_a3_the_ab_note_only_for_a_public_film_and_in_phone_words(setting):
    from whatifs import packaging as PK
    setting("NATIVE_TEST_REMINDER_ON", "TRUE"); st = core.store(); now = core.now_utc()
    for ep, status in (("EPA3LIVE", "LIVE"), ("EPA3KILL", "KILLED"), ("EPA3HOLD", "HOLD_QC"), ("EPA3PRIV", "STUCK_PRIVATE"), ("EPA3DOWN", "UNPOSTED")):
        st.append("Episodes", [{"episode_id": ep, "yt_id": f"v{ep}", "slot_et": (now - dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"), "status": status, "title": ep}])
        st.append("Packaging_Tests", [{"episode_id": ep, "yt_id": f"v{ep}", "variant": k, "title": f"T {k}", "thumb_file": ""} for k in "AB"])
    PK.ab_ready(now); PK.ab_ready(now); PK.ab_ready(now)
    rows = [r for r in st.rows("Owner_Actions") if r.get("kind") == "ab_ready"]
    assert [r["episode_id"] for r in rows] == ["EPA3LIVE"], [r["episode_id"] for r in rows]              # never a dead, held, private or taken-down film
    t = rows[0]["text"]
    assert "On your phone: open https://studio.youtube.com/video/vEPA3LIVE/edit in Chrome, tick Desktop site in Chrome's menu, then choose Test & Compare" in t and not t.count("On a computer"), t


# ------------------------------------------------------------------ A4: the Short's card says what it is; the dashboard gives its link, not "your e-mail"
def test_a4_the_shorts_card_is_named_your_new_short_and_the_dashboard_says_watch_it(monkeypatch, setting):
    from whatifs import specials as SP, publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); setting("PHONE_SHAPE_ON", "TRUE"); monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(PUB, "drive_upload", lambda path, name, public=False: ("f8cA4", None))
    SP._await_review("x/SHA4.mp4", {"title": "T"}, "short", "SHA4", [{"who": "GUIDE", "line": "What if the Moon stopped?"}], checks="pass")
    row = next(r for r in core.store().rows("Owner_Actions") if r.get("episode_id") == "SHA4")
    assert row["kind"] == "special_ready" and NT.phone(row).split("\n")[0] == "*Your new Short is ready*", NT.phone(row)      # never "A special is ready"
    line = DS._text(row)
    assert line == "Your new Short waits for your Approve. Remake makes a new one. Watch it: https://drive.google.com/file/d/f8cA4/view", line
    assert "e-mail" not in line and "What if the Moon stopped" not in line                                                 # no pointer to e-mail; never its script


# ------------------------------------------------------------------ A6: the first-run move of the Shorts to formats A and B is told in one Decided row
def test_a6_the_move_to_the_two_new_shapes_is_one_decided_row_that_leaves_by_itself(setting):
    from whatifs import manage as MG
    setting("TWO_SCREENS_ON", "TRUE"); st = core.store()
    assert MG.j3_short_formats(st) == ["SHORT_SHARE_A", "SHORT_SHARE_B", "SHORT_SHARE_C"] and MG.j3_short_formats(st) == []                 # once (PART B C: + C, a pin moved BY DESIGN)
    rows = [r for r in st.rows("Owner_Actions") if r.get("status") in ("OPEN", "QUEUED")]
    assert [r["text"] for r in rows] == ["From today your Shorts come in three shapes: 'If this happened to you', 'Your first day' and 'The whole story'. Nothing to do."], rows      # PART B C (a pin moved BY DESIGN)
    assert rows[0]["kind"] == "strategy" and rows[0]["expires_at"] and json.loads(rows[0].get("buttons") or "[]") == []      # no tap asked; it closes by itself
    assert [d["why"] for d in DS._decided_two()] == [rows[0]["text"]]                                                    # in "Decided for you"
    assert NT.expire_defaults(core.parse_iso(rows[0]["expires_at"])) == 1 and DS._decided_two() == []                  # and it leaves


def test_a6_the_old_screens_keep_the_log_line_only(setting):
    from whatifs import manage as MG
    setting("TWO_SCREENS_ON", "FALSE")
    assert MG.j3_short_formats(core.store()) and core.store().rows("Owner_Actions") == []


# ------------------------------------------------------------------ A7: one count of the month's long videos, told in two parts
def test_a7_the_month_shows_out_and_in_the_making_of_the_plan(setting, tmp_path):
    import shutil, subprocess
    from whatifs import governor as G
    now = core.now_utc(); slot = now.strftime("%Y-%m-%dT%H:%M:%SZ"); setting("STANDARD_MAX_LONG_PER_MONTH", "4")
    core.store().append("Episodes", [{"episode_id": f"EP{i}", "slot_et": slot, "status": s} for i, s in enumerate(("LIVE", "SCHEDULED", "VOICING", "HOLD_QC", "DROPPED"))])
    m = DS._videos()["month"]["long"]
    assert (m["done"], m["making"]) == (2, 2) and m["done"] + m["making"] == G.long_videos_this_month(now), m      # the money door's count, in two parts
    if not shutil.which("node"): return
    snap = json.loads(json.dumps(DS.build_snapshot())); snap["videos"]["month"]["long"]["plan"] = 4
    p = tmp_path / "s.json"; p.write_text(json.dumps(snap), encoding="utf-8")
    run = subprocess.run(["node", "mission_control/render_check.mjs", "mission_control/mission_control.html", str(p), "--dump"], capture_output=True, text=True, encoding="utf-8", timeout=60)
    videos = json.loads(run.stdout.strip().splitlines()[-1])["videos"]
    assert '<span>Long videos</span><span><b>2</b> <span class="of"> out, 2 in the making, of 4</span>' in videos, videos[:600]


# ------------------------------------------------------------------ A8: words he reads, never a cell name, a tab name, a kind name or a dead end
def test_a8_strategy_and_advice_speak_in_words(setting):
    from whatifs.org import strategy as STR
    r = {"key": "SHORT_SHARE_A", "old": "50", "new": "30", "why": "below", "prediction": json.dumps({"board": "shorts", "metric": "shorts_engaged_first_days", "direction": "up"})}
    t = STR.text_of(r)
    assert t.startswith("Strategy decided: Short format A: 30% of the Shorts instead of 50%. Why: below.") and "SHORT_SHARE_A" not in t and "->" not in t, t
    p = STR.plain("playbook:packager", "", "Write the thumbnail's words big.")
    assert p == "a new rule for the packager: Write the thumbnail's words big" and "playbook:" not in p, p      # TOOLS PART B (moved BY DESIGN): its own stop goes - the card puts one after it, never ".."


def test_a8_the_advice_names_no_cell(monkeypatch, setting):
    from whatifs.org import finance as FIN, strategy as STR
    setting("THINK_BOOST_VARIANTS", "2")
    monkeypatch.setattr(STR, "targets", lambda now=None: {"THINK_BOOST_VARIANTS": {"target": "0"}, "SHORT_SHARE_A": {"target": str(core.S("SHORT_SHARE_A"))}})
    t = FIN.advice()
    assert "THINK_BOOST_VARIANTS" not in t and "0 more scripts for every Short instead of 2" in t and "Short format A" not in t, t      # in words; an unmoved target is not listed


def test_a8_headlines_and_notes_say_no_kind_tab_or_dead_end(monkeypatch, setting):
    from whatifs import episode as EP
    setting("PHONE_SHAPE_ON", "TRUE")
    assert NT.phone({"kind": "desk_late", "text": "x."}).split("\n")[0] == "*About your input*"
    assert NT.phone({"kind": "similar_script", "text": "x."}).split("\n")[0] == "*A script was too alike*"
    n = EP._review_note({"candidates": [1, 2, 3], "status": "applied"}, None)
    assert n == "Its opening line was picked from 3 scored openings." and "Hook_Candidates" not in n and "status" not in n, n
    monkeypatch.setattr(DS, "decrypt", lambda p: {"id": "a8tap", "verb": "PAUSE"}); monkeypatch.setattr(DS, "publish", lambda: False)
    monkeypatch.setattr(DS, "route", lambda v: (_ for _ in ()).throw(KeyError("x")))
    assert DS.handle_action("{}") is False
    note = next(r for r in core.store().rows("Dash_Acks") if r["id"] == "a8tap")["note"]
    assert note == "not done: it stopped on an error. Tap it again in a few minutes" and "KeyError" not in note, note        # a next step, never a dead end
