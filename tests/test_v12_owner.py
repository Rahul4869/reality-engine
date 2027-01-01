"""v12 B-OWNER - the owner's two screens: one register of every message to him, one road for every mail, alarms that can never be muted, WhatsApp
that starts three kinds of message only, his input desk, both screens showing the same, never held by his absence, the money of his messages.
Every rule is proven both ways; the real code path is run, so an unwired call is seen. The HD gate has its own file (tests/test_v12_hdgate.py)."""
import ast, datetime as dt, json, os, shutil
import pytest, yaml
from whatifs import core, notify as NT

@pytest.fixture(autouse=True)
def before_the_law(monkeypatch):
    """These tests were written for each kind's roads of before (MESSAGES_FEW_ON FALSE) and the morning message (DAILY_BRIEF_ON TRUE). Since 1 Jan 2027 (item 1882) the law of few messages ships: tests/test_messages_1jan.py."""
    for k, v in (("MESSAGES_FEW_ON", "FALSE"), ("DAILY_BRIEF_ON", "TRUE")): monkeypatch.setitem(core.DEFAULTS, k, (v, *core.DEFAULTS[k][1:]))


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _row(aid): return next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
def _ids(rows): return {r["id"] for r in rows}

# ------------------------------------------------------------------ step 0: open issue 246 (GitHub's Checks job neared its 120-minute limit)
def test_checks_job_has_room():
    """The Checks job runs the whole suite in ONE process and the rehearsal; its unit tests ran up to 1 h 36 min on V4 (open issue 246), so the
    job's limit is at least 240 minutes - and under 360, GitHub's own ceiling for a job. No test, strictness or step is loosened by it."""
    job = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "checks.yml"), encoding="utf-8"))["jobs"]["guard_and_rehearsal"]
    assert 240 <= job["timeout-minutes"] < 360, job["timeout-minutes"]

# ------------------------------------------------------------------ step 1: THE REGISTER (PART 1) - one table of every kind of message to him
VARIABLE_KINDS = {"whatifs/contract.py": ("creative_review", "floor_eye"), "whatifs/org/verdicts.py": ("maker_line", "owner_verdict"),
                  "whatifs/drift.py": (), "whatifs/shorts2.py": ("shorts_kept",), "whatifs/unwatched.py": ("hit_lead", "studio_week"),
                  "tools/sweep.py": ("budget", "repair_waiting"), "whatifs/whowatches.py": ("who_watches",), "whatifs/lastday.py": ("film_changed", "ypp_tier", "risk_lock")}      # 27 Dec 2026: lastday.py sends the old kinds (film_changed, ypp_tier, risk_lock) through one helper, never a new kind      # the join: + the MEND list's breaker card (shorts2.BREAKER), registered      # the three calls that pass the kind as a variable; drift.alarm sends its book row's kind - none before the section that gives a row its probe (tests/test_v12_drift.py checks each is in KINDS)
ALARMS = ("kids_flag", "policy", "risk_lock", "risk_gone", "uploads_private", "money_stop", "pipeline_stop", "org_watchdog", "input_unread")      # item 180: a FIXED list; U1b finding 4 adds input_unread on purpose
HOLDS = {"contract_hold": "(a) a check of the video failed", "floor_hold": "(a) the first-time viewer floor held the film",
         "look_hold": "(a) a quality hold: the look bar held a long video after its free fix",
         "special_review": "(a) the Short's finished file failed a check; (a) a special has no check on record",
         "hd_blocked": "(a) the HD gate keeps a video private for a policy read",
         "org_lever": "(b) a lever only he may turn", "api_audit": "(b) only he can send YouTube's API audit form",
         "ypp_tier": "(b) only he can apply in Studio and accept the terms",
         "door_private": "(a) a long video with no pass from the film judge that YouTube did not take private"}      # T11 of job 26: a hold added by design      # item 150: the named hold list - (a) quality or policy, (b) what only he can lawfully do

def _sends(root=ROOT):
    """Every call `NT.send(` and `NT.mail(` under whatifs/ and tools/: (file, line, its first argument)."""
    out = []
    for top in ("whatifs", "tools"):
        for dp, _dn, fn in os.walk(os.path.join(root, top)):
            for f in sorted(fn):
                if not f.endswith(".py"): continue
                p = os.path.join(dp, f); rel = os.path.relpath(p, root).replace(os.sep, "/")
                for n in ast.walk(ast.parse(open(p, encoding="utf-8").read())):
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("send", "mail") and isinstance(n.func.value, ast.Name) \
                            and n.func.value.id == "NT" and n.args:
                        out.append((rel, n.lineno, n.args[0]))
    return out

def test_every_kind_sent_is_registered():
    """A kind that is sent and not in the register cannot be grouped, counted or kept from WhatsApp's three doors: the build fails on it."""
    sites = _sends(); assert len(sites) >= 50, len(sites)                                                       # 50 calls at d64fdcc
    bad = [f"{f}:{ln}: {a.value}" for f, ln, a in sites if isinstance(a, ast.Constant) and a.value not in NT.KINDS]
    var = sorted({f for f, _ln, a in sites if not isinstance(a, ast.Constant)})
    assert bad == [] and var == sorted(VARIABLE_KINDS), (bad, var)
    assert all(k in NT.KINDS for ks in VARIABLE_KINDS.values() for k in ks)

def test_the_lists_are_pinned():
    """The alarms and the holds are FIXED lists: a kind added to either only in the code fails here."""
    assert NT.ALARM_KINDS == ALARMS and sorted(NT.HOLD_KINDS) == sorted(HOLDS), (NT.ALARM_KINDS, NT.HOLD_KINDS)
    assert all(NT.klass(k) == NT.ALARM for k in ALARMS) and all(NT.klass(k) == NT.HOLD for k in HOLDS) and NT.klass("no_such_kind") == NT.CARD
    assert NT.INFORM_KINDS == ("strategy", "desk") and NT.STANDING_KINDS == ("strategy", "desk", "idea", "decided_post", "appetite")      # R18 (3): the older literal is not grown
    assert all(c in (NT.ALARM, NT.HOLD, NT.CARD, NT.INFORM) and g in NT.GROUPS for c, g in NT.KINDS.values())

T0 = dt.datetime(2026, 11, 20, 5, 0, tzinfo=dt.timezone.utc)

def test_the_second_inform_is_not_swallowed(monkeypatch, setting):
    """R17 (4): an inform row has no button and no expiry, so its key kept it OPEN for ever and the next week's digest reached no screen."""
    setting("CARDS_RULE_ON", "FALSE")      # G2 (22 Dec 2026): one matter is one row across weeks now, its words the newest (CARDS 5, tests/test_asks_22dec.py); this pins a row a day
    setting("TWO_SCREENS_ON", "TRUE"); monkeypatch.setattr(NT, "now_utc", lambda: T0)
    a = NT.send("comments_digest", "Weekly comments digest: 12 questions")
    assert NT.send("comments_digest", "Weekly comments digest, sent twice") == a                               # twice on one India day = one row
    monkeypatch.setattr(NT, "now_utc", lambda: T0 + dt.timedelta(days=7))
    b = NT.send("comments_digest", "The next week's digest"); assert b != a                                     # another day = a row of its own
    rows = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "comments_digest"]
    assert len(rows) == 2 and all(r["status"] == "OPEN" and r["expires_at"] for r in rows) and NT.KINDS["comments_digest"] == (NT.INFORM, "research")
    assert NT.expire_defaults(T0 + dt.timedelta(hours=NT.INFORM_KEEP_H + 1)) == 1 and _row(a)["status"] == "EXPIRED" and _row(b)["status"] == "OPEN"
    assert not _row(NT.send("strategy", "Strategy moved one lever"))["expires_at"]                              # a standing kind never gets the inform rule's expiry
    setting("TWO_SCREENS_ON", "FALSE"); assert NT.send("budget_pct", "Budget: 80%") == NT.send("budget_pct", "Budget: 90%")      # the older path, word for word

def test_needs_you_is_one_list(monkeypatch, setting):
    """R17 ADDS (C): "Needs you" has ONE definition, `notify.needs` - open holds, open cards that ask, open rows of an unknown kind - and
    the digest's "Waiting for you" is that list (the morning head, the risks count and WhatsApp's list join in step 4, the docket in step 6)."""
    from whatifs import publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); box = []
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": box.append((subj, html)) or True)
    unk = NT.send("zz_never_registered", "A message of a kind nobody registered")                               # no button: still never silent
    hold = NT.send("contract_hold", "Video held: the final check failed", episode="EP1")
    card = NT.send("budget", "Pick the clip model", [("Pick A", "PICK A"), ("Pick B", "PICK B")], default="A is used", expires_h=48)
    NT.send("budget_pct", "Budget: 80% of the cap"); NT.send("strategy", "Strategy moved one lever")
    NT.send("voice_pick", "Voice samples are in your e-mail", [("Noted", "NOTED")], default="voice A is used", expires_h=72)      # a card that asks nothing
    assert _ids(NT.needs()) == {unk, hold, card}
    assert NT.digest(force=True) and len(box) == 1
    assert all(t in box[0][1] for t in ("A message of a kind nobody registered", "Video held", "Pick the clip model")), box[0][1]
    assert not any(t in box[0][1] for t in ("Budget: 80%", "Strategy moved", "Voice samples")), box[0][1]
    # step 4: the risks' count, the morning head and WhatsApp's list read the same rows
    from whatifs import wa as WA, digests as DG
    assert any(x.startswith("3 open decisions") for x in DG._risks({})), DG._risks({})
    assert any(l.startswith("Needs you: 3") for l in DG.head("daily").splitlines()), DG.head("daily")
    bodies = _wire(monkeypatch); _window(True); assert WA.push("needs")
    assert {x["id"] for x in bodies[-1]["interactive"]["action"]["sections"][0]["rows"]} == {f"CARD|{a}" for a in (unk, hold, card)}
    # step 6: the dashboard's docket is the same list
    from whatifs import dash as DS
    assert {c["id"] for c in DS.build_snapshot()["docket"]} == {unk, hold, card}

def test_a_hold_without_a_button_can_be_closed(setting):
    """R17 ADDS (C): a hold sent without a button gets ("Done", "OK") - without it his tap could never close it and it stood under "Needs you" for ever."""
    setting("TWO_SCREENS_ON", "TRUE")
    aid = NT.send("api_audit", "Send the YouTube API audit form")
    assert json.loads(_row(aid)["buttons"]) == [["Done", "OK"]] and aid in _ids(NT.needs())
    NT.answer(aid, "OK"); assert _row(aid)["status"] == "ANSWERED" and aid not in _ids(NT.needs())
    setting("TWO_SCREENS_ON", "FALSE"); assert json.loads(_row(NT.send("api_audit", "again", episode="EP2"))["buttons"]) == []      # the older path

def test_the_tier_is_told_once(monkeypatch, setting):
    """R7's round 2 and R18 (7 e): `ypp.check` sends at every check while the numbers hold; with the Done button his tap closes the row, and the next
    check must not open a new hold - the kind `ypp_tier` stands on ANY row with its key, open or closed."""
    from whatifs import ypp as YPP
    setting("TWO_SCREENS_ON", "TRUE"); setting("YPP_WATCH_ON", "TRUE"); setting("SMALL_STEP_FROM", "")      # job 95 (3): the 500 step's card waits for its date; here it has none
    monkeypatch.setattr(YPP, "progress", lambda now=None: {"subs": 620, "hours": 3100.0, "shorts_views_90d": 0, "uploads_90d": 6, "at": core.iso()})
    YPP.check(); rows = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "ypp_tier"]
    assert len(rows) == 1 and json.loads(rows[0]["buttons"]) == [["Done", "OK"]] and rows[0]["id"] in _ids(NT.needs())
    NT.answer(rows[0]["id"], "OK"); YPP.check()
    assert [r["id"] for r in core.store().rows("Owner_Actions") if r["kind"] == "ypp_tier"] == [rows[0]["id"]] and NT.needs() == []

def test_a_card_without_a_default_gets_the_fallback_and_is_named(setting):
    """PART 7, the card rule at run time: a card with buttons and no default or no expiry is never lost and never waits for ever - it is stored with
    the fallback default and 72 hours, and one `card_rule` row a kind a day names it (the build refuses such a call: the card scan of step 2b)."""
    setting("TWO_SCREENS_ON", "TRUE")
    a = NT.send("model_dead", "The clip model is gone", [("Switch", "SWITCH X"), ("Keep", "KEEP X")], episode="EP1")
    NT.send("model_dead", "Another model is gone", [("Switch", "SWITCH Y")], episode="EP2")
    left = (core.parse_iso(_row(a)["expires_at"]) - core.now_utc()).total_seconds() / 3600
    assert _row(a)["default_action"] == NT.CARD_FALLBACK and 71.9 < left <= 72.0, (_row(a)["default_action"], left)
    told = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "card_rule"]
    assert len(told) == 1 and "model_dead" in told[0]["text"], told                                             # one row a kind a day
    b = NT.send("bakeoff", "Pick the clip model", [("Pick A", "PICK A")], default="A is used", expires_h=24); assert _row(b)["default_action"] == "A is used"
    setting("TWO_SCREENS_ON", "FALSE"); assert _row(NT.send("org_stuck", "A department is stuck", [("Look", "LOOK X")]))["default_action"] == ""      # the older path

# ------------------------------------------------------------------ step 2a: ONE ROAD (PART 2) - every mail to him goes through notify.mail
OWN_IDS = ("EP209911260900", "EP209911260930", "EP209911260945", "SHSPARSE10")          # the whole productions of this file (step 10b: the sparse clock's Short): ids no other test file uses (a test proves it)

def test_the_whole_productions_of_this_file_use_ids_no_other_test_file_uses():
    root = os.path.dirname(os.path.abspath(__file__)); here = os.path.basename(__file__)
    for f in os.listdir(root):
        if f.endswith(".py") and f != here:
            t = open(os.path.join(root, f), encoding="utf-8").read()
            for i in OWN_IDS: assert i not in t, (f, i)

def _ago(**k): return (core.now_utc() - dt.timedelta(**k)).strftime("%Y-%m-%dT%H:%M:%SZ")

# the smallest call that reaches each mail site of the table (PUB.email is replaced by a box in the test)
def _r8(mp, setting):
    from whatifs import episode as EP; EP._preflight_mail("the image key is missing")
def _r9(mp, setting):                                                          # the site is inside _finish: one whole production reaches it
    from whatifs import episode as EP, manage as MG
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    mp.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    try:
        r = EP.produce((core.now_utc() + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ"), episode_id=OWN_IDS[0]); assert r.get("ok"), r
    finally: shutil.rmtree(os.path.join(core.WORK, OWN_IDS[0]), ignore_errors=True)
def _r10(mp, setting):
    from whatifs import episode as EP
    out = os.path.join(core.WORK, "EPROW10"); os.makedirs(out, exist_ok=True)
    try: EP._hold(core.store(), "EPROW10", out, {"problems": [{"code": "aliveness", "detail": "planted"}]}, [], False)
    finally: shutil.rmtree(out, ignore_errors=True)
def _r13(mp, setting):
    from whatifs import manage as MG, launch as LA
    mp.setattr(MG.PUB, "yt_status", lambda vid: "private"); mp.setattr(LA, "lock_detected", lambda vid, issues: None)
    MG._give_up_stuck([{"episode_id": "EPROW13", "slot_et": _ago(days=10), "status": "SCHEDULED", "yt_id": "vidROW13"}])
def _r14(mp, setting):
    from whatifs import manage as MG
    setting("UPLOAD_LOCK", "on"); MG.audit_nudge([{"episode_id": "EPROW14", "yt_id": "vidROW14"}])
def _r15(mp, setting):
    from whatifs import manage as MG
    setting("UPLOAD_LOCK", "on"); setting("API_AUDIT_STATUS", "sent"); MG.audit_nudge([{"episode_id": "EPROW15", "yt_id": "vidROW15"}])
def _r16(mp, setting):
    from whatifs import manage as MG
    setting("HOLD_BLOCK_AFTER", "1")                                              # desk P2 (22 Dec): the reminder is the strict rule's only
    held = [{"episode_id": f"EPROW16{i}", "status": "HOLD_QC", "updated": core.iso()} for i in range(max(1, core.S("HOLD_BLOCK_AFTER", int)))]
    assert MG._produce_slot(held) is None
def _r17(mp, setting):
    from whatifs import manage as MG
    mp.setattr(MG.G, "can_start_episode", lambda: (False, "the month's cap is reached")); assert MG._produce_slot([]) is None
def _r18(mp, setting):
    from whatifs import manage as MG
    core.store().append("Episodes", [{"episode_id": "EPROW18", "slot_et": _ago(hours=core.S("PRIVATE_ALERT_HOURS", float) + 1), "status": "SCHEDULED", "yt_id": "vidROW18", "notes": ""}])
    mp.setattr(MG.PUB, "yt_status", lambda vid: "private"); MG.release("EPROW18")
def _r19(mp, setting):
    from whatifs import manage as MG
    core.store().append("Episodes", [{"episode_id": "EPROW19", "slot_et": _ago(hours=1), "status": "SCHEDULED", "yt_id": "vidROW19", "notes": ""}])
    mp.setattr(MG.PUB, "yt_status", lambda vid: "public"); mp.setattr(MG.PUB, "yt_comment", lambda *a, **k: None)
    mp.setattr(MG, "_fetch_release", lambda ep, assets=None: {"pinned": ""}); MG.release("EPROW19")
def _r20(mp, setting):
    from whatifs import manage as MG
    for k, v in (("GH_REPO", "me/re"), ("PR_NUMBER", "7"), ("PR_TITLE", "Better hooks"), ("PR_URL", "https://github.com/me/re/pull/7")): mp.setenv(k, v)
    assert MG.pr_ready()
def _r21(mp, setting):
    from whatifs import manage as MG, caretaker as CT
    mp.setattr(CT, "policy_rescue", lambda items: None)                      # the urgent card beside the mail is caretaker's own call, not a row of this table
    MG.guardian([{"change": "AI content is no longer monetised", "source": "https://support.google.com/youtube"}])
def _r22(mp, setting):
    from whatifs import manage as MG
    core.store().append("Episodes", [{"episode_id": f"EPROW22{i}", "status": "FAILED", "notes": "planted"} for i in range(3)]); MG.failure_watch()
def _money(mp, left=None, prop=None, days=999.0):
    from whatifs import manage as MG, costguard as CG
    mp.setattr(CG, "spend_monitor", lambda *a, **k: None); mp.setattr(CG, "weekly_deviation_mail", lambda *a, **k: None)      # costguard's own mails are rows of step 2b
    mp.setattr(MG.G, "gemini_left_usd", lambda: left); mp.setattr(MG.G, "kling4_proposal", lambda: prop); mp.setattr(MG.G, "runway_days", lambda provider: days)
    mp.setattr(MG.G, "headroom", lambda: {"spent_inr": 1200.0, "cap_inr": 5000.0, "per_video_inr": 600.0}); MG.money_check()
def _r23(mp, setting): _money(mp, prop="Room for a 4th clip: about Rs 120 a video.")
def _r24(mp, setting): setting("AUTO_RELOAD_ON", "TRUE"); _money(mp, left=0.5)
def _r25(mp, setting): setting("FAL_FUNDED_USD", "10"); _money(mp, days=3.0)      # MONEY SCREEN C2 (setup moved): a balance not told has no days left (governor.runway_days: 999), so no mail
def _r26(mp, setting):
    from whatifs import manage as MG, models as M
    mp.setattr(M, "ask_batch", lambda *a, **k: "The month in one page."); MG.monthly_brief()
# step 2b: the table's other 22 rows
def _r1(mp, setting):
    from whatifs import community as CM, publish as PUB
    mp.setattr(PUB, "yt_comment", lambda vid, t: True); assert CM.post_jury_comment({"episode_id": "EPROW1", "yt_id": "vidROW1"}, {})
def _r2(mp, setting):
    from whatifs import community as CM
    core.store().append("Comment_Queue", [{"ts": core.iso(), "episode_id": "EPROW2", "comment_id": "cROW2", "author": "Ana", "kind": "question", "text": "How high would it go?",
                                           "draft": "", "status": "QUEUED", "replied_at": ""}]); assert CM.weekly_digest()
def _r3(mp, setting):
    from whatifs import community as CM, manage as MG
    MG.setup(); CM.experiment_results("EPROW3", "vidROW3", core.now_utc() - dt.timedelta(days=8), {"views": 1000, "countries": {"IN": 0.9, "US": 0.1}})
def _r4(mp, setting):
    from whatifs import costguard as CG, governor as G
    mp.setattr(CG, "month_spend", lambda: G.cap_inr() * 0.95); assert CG.spend_monitor() == [70, 90]
def _r5(mp, setting):
    from whatifs import costguard as CG
    mp.setitem(CG._LADDER, "EPROW5", 1); assert CG.ladder_mail("EPROW5")
def _r6(mp, setting):
    from whatifs import costguard as CG
    mp.setattr(CG, "deviation_report", lambda days=7: [("visuals", 300.0, 200.0, 50)]); assert CG.weekly_deviation_mail()
def _r7(mp, setting):
    from whatifs import costguard as CG, publish as PUB
    mp.setattr(PUB, "yt_status_full", lambda vid: {"madeForKids": True}); assert CG.kids_check("vidROW7", "EPROW7") is True
def _r12(mp, setting):
    from whatifs import launch as LA
    LA.lock_detected("vidROW12", ["planted: came back private"])
def _r27(mp, setting):
    from whatifs import packaging as PK
    core.store().append("Episodes", [{"episode_id": "EPROW27", "slot_et": (core.now_utc() + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ"), "status": "SCHEDULED", "notes": ""}])
    vs = [{"key": k, "title": f"Title {k}", "thumb_text": f"Thumb {k}"} for k in "ABC"]; PK.record("EPROW27", "vidROW27", vs, {})
    left = (core.parse_iso(next(r for r in core.store().rows("Owner_Actions") if r["kind"] == "title_pick")["expires_at"]) - core.now_utc()).total_seconds() / 3600
    assert 7.9 < left <= 8.0, left                                                     # it expires at the pick deadline: the slot minus PICK_DEADLINE_BEFORE_SLOT_H
def _r28(mp, setting):
    from whatifs import packaging as PK
    PK._pick_reply("EPROW28", "applied: B")
def _r29(mp, setting):
    from whatifs import premise as PR
    assert PR.below_bar_mail("EPROW29", [{"kind": "premise", "best": 6.5, "bar": 7}], "A title")
def _r30(mp, setting):
    from whatifs import premise as PR
    PR.skip_slot("planted: nothing reached the bar", episode="EPROW30", slot="2099-11-27")
def _r31(mp, setting):
    from whatifs import preview as PV, premise as PR, ladder as LAD
    from whatifs.org import runner as ORG
    def skip(*a, **k): raise PR.SkipSlot("planted: no pitch reached the bar")
    for k in ("name", "episode"): mp.setitem(core.JOB, k, core.JOB.get(k))      # run() names the job: put it back after the test
    mp.setattr(LAD, "gate", lambda *a, **k: (True, "", None)); mp.setattr(ORG, "work", skip)
    assert PV.run()["ok"] is False
def _r32(mp, setting):                                                         # the site is the end of a whole preview: the room writes in fake mode, nothing is bought
    from whatifs import preview as PV, ladder as LAD
    for k in ("name", "episode"): mp.setitem(core.JOB, k, core.JOB.get(k))
    mp.setattr(LAD, "gate", lambda *a, **k: (True, "", None)); mp.setattr(PV, "now_utc", lambda: dt.datetime(2099, 11, 27, 9, 0, tzinfo=dt.timezone.utc))
    assert PV.run()["draft"] == "DRAFT209911270900"
def _r33(mp, setting):
    from whatifs import preview as PV
    assert PV.decide("MODE STANDARD") == "standard"
def _sheet_stubs(mp):
    from whatifs import anim as ANIM, specials as SP, publish as PUB
    mp.setattr(ANIM, "gemini_image", lambda *a, **k: None); mp.setattr(SP, "_portrait", lambda *a, **k: None)
    mp.setattr(PUB, "drive_upload", lambda *a, **k: ("fidROW", "https://drive.example/x"))
def _r34(mp, setting):
    from whatifs import sheets as SH
    _sheet_stubs(mp); mp.setattr(SH, "masters_plan", lambda: [{"character": "VALE", "expression": "master", "prompt": "p", "hash": "hROW34"}])
    assert SH.masters()["made"] == 1
def _r35(mp, setting):
    from whatifs import sheets as SH, show as SHOW
    _sheet_stubs(mp); mp.setattr(SHOW, "characters", lambda: [{"id": "VALE", "name": "Vale"}])
    core.store().append("Character_Sheets", [{"ts": core.iso(), "character": "VALE", "expression": "master", "hash": "hROW35m", "prompt": "p", "file": "drive:m", "status": "LOCKED", "approved_at": core.iso()}])
    mp.setattr(SH, "plan", lambda characters=None: [{"character": "SET", "expression": "courtroom", "prompt": "p", "hash": "hROW35"}])
    assert SH.run()["made"] == 1
def _r36(mp, setting):
    from whatifs import sheets as SH
    core.store().append("Character_Sheets", [{"ts": _ago(hours=100), "character": "VALE", "expression": "smug", "hash": "hROW36", "prompt": "p", "file": "drive:s", "status": "DRAFT", "approved_at": ""}])
    assert SH.auto_lock() == 1
def _r37(mp, setting):
    from whatifs import sheets as SH
    _sheet_stubs(mp); mp.setattr(SH, "_board", lambda grid, path: path)
    assert SH.style_samples()["ok"]
def _r38(mp, setting):                                                         # the mail sits inside `if not FAKE`: FAKE replaced, narrate / ffmpeg / Drive stubbed
    import subprocess, types
    from whatifs import voice_lab as VL, publish as PUB
    d = os.path.join(core.WORK, "ROW38"); os.makedirs(d, exist_ok=True); mp.chdir(d)
    def narr(text, blend, base, **k):
        open(base + ".wav", "wb").close(); return types.SimpleNamespace(wav_path=base + ".wav", voiceprint="vp")
    mp.setattr(VL, "narrate", narr); mp.setattr(VL, "FAKE", False); mp.setattr(VL, "cast_samples", lambda out: [])
    mp.setattr(subprocess, "run", lambda *a, **k: None); mp.setattr(PUB, "drive_upload", lambda *a, **k: ("fidROW38", "https://drive.example/v"))
    assert VL.main()
def _r39(mp, setting):
    import tools.repair as RP
    RP._tell_owner("whatifs/premise.py", "this file guards money, quality or publishing")
VOICE_TEXT = "Voice samples are in your e-mail. To choose one, type A, B, C or D in the Sheet's VOICE cell. Noted closes this message."      # JOINB J8 (W-b): its button said

# THE TABLE OF PART 2 (one table: step 2a types the 17 rows of manage.py and episode.py, step 2b the other 22):
# (#, place, kind, subject, "row" = one row of its kind / "copy" = no new row (the screens carry it through another row), its key, what else the row holds, the call)
ROAD = [
    (1, "community.py post_jury_comment", "pin_comment", "Pin this comment", "row", "pin|vidROW1",
     {"level": "info", "buttons": [["Done", "DONE"]], "default_action": "the comment stays unpinned"}, _r1),
    (2, "community.py weekly_digest", "comments_digest", "Weekly comments digest", "row", "comments_digest||{india_day}", {}, _r2),
    (3, "community.py experiment_results", "region", "One region dominates (IN 90%)", "row", "region|EPROW3", {"level": "info"}, _r3),
    (4, "costguard.py spend_monitor", "budget_pct", "Budget: 90% of this month's cap used", "row", "budget_pct|90|{month}", {}, _r4),
    (5, "costguard.py ladder_mail", "cost_overrun", "Video finished with AI-side savings", "row", "overrun|EPROW5", {}, _r5),
    (6, "costguard.py weekly_deviation_mail", "cost_check", "Weekly cost check", "row", None, {}, _r6),
    (7, "costguard.py kids_check", "kids_flag", "URGENT: YouTube marked a video as made for kids", "row", "kids|vidROW7", {}, _r7),
    (8, "episode.py _preflight_mail", "pipeline_stop", "Production paused: a health check failed", "row", "pipeline_stop|preflight|open", {}, _r8),
    (9, "episode.py _finish", "scheduled", "Video scheduled", "row", "scheduled|{ep}", {"level": "info"}, _r9),
    (10, "episode.py _hold", "contract_hold", "Video held: the final check failed", "copy", None, {}, _r10),
    (12, "launch.py lock_detected", "uploads_private", "URGENT: YouTube is keeping uploads private again", "row", "uploads_private", {}, _r12),
    (13, "manage.py _give_up_stuck", "uploads_private", "A video is stuck on Private", "row", "uploads_private|EPROW13", {}, _r13),
    (14, "manage.py audit_nudge", "api_audit", "Reminder: send the YouTube API audit form", "row", "api_audit", {"buttons": [["Done", "OK"]]}, _r14),
    (15, "manage.py audit_nudge", "api_audit_wait", "Waiting for the YouTube API audit", "row", None, {}, _r15),
    (16, "manage.py _produce_slot", "contract_hold", "Reminder: a video is waiting for your fix click", "copy", None, {}, _r16),
    (17, "manage.py _produce_slot", "money_stop", "Monthly budget reached", "row", "money_stop|{month}", {"text": "This month's money for AI and services (Rs 6,370) is used up: new videos wait for the 1st; videos already made still publish. Tap Set Rs 6,375 to go on now: it becomes your budget for this month and every month after, until you change it; Keep Rs 6,370 leaves it as it is until the 1st. {whole}"}, _r17),      # the tools join part B (W5): the row's own words carry the budget card's tap
    (18, "manage.py release", "uploads_private", "Video not public yet", "row", "uploads_private|EPROW18", {}, _r18),
    (19, "manage.py release", "live", "We're live", "row", None, {}, _r19),
    (20, "manage.py pr_ready", "build_ready", "Change ready to merge: #7", "row", "build|7",
     {"buttons": [["Merge", "MERGE #7"], ["Reject", "REJECT #7"]], "default_action": "it waits; it closes after 7 days"}, _r20),
    (21, "manage.py guardian", "policy", "Paused for 7 days (policy watch)", "row", "policy|{utc_day}", {}, _r21),
    (22, "manage.py failure_watch", "pipeline_stop", "Needs a look (3 failed tries)", "row", "pipeline_stop|fails", {}, _r22),
    (23, "manage.py money_check", "headroom", "Budget headroom: room for a 4th Kling clip", "row", None, {}, _r23),
    (24, "manage.py money_check (auto-reload)", "topup", "Top-up reminder", "row", "topup|{india_day}", {}, _r24),
    (25, "manage.py money_check", "topup", "Top-up reminder", "row", "topup|{india_day}", {}, _r25),
    (26, "manage.py monthly_brief", "monthly_brief", "Monthly brief", "row", None, {}, _r26),
    (27, "packaging.py record", "title_pick", "Pick the title + thumbnail of your next long video", "row", "title_pick|EPROW27",
     {"buttons": [["Keep A", "PICK EPROW27 A"], ["Pick B", "PICK EPROW27 B"], ["Pick C", "PICK EPROW27 C"]], "default_action": "A goes out"}, _r27),
    (28, "packaging.py _pick_reply", "pick_ack", "Your pick for your next long video: applied: B", "row", "pick_ack|EPROW28|applied: B|1", {}, _r28),
    (29, "premise.py below_bar_mail", "below_bar", "A video was made below the quality bar", "row", "below_bar|EPROW29|{india_day}", {}, _r29),
    (30, "premise.py skip_slot", "slot_skipped", "A slot was skipped", "row", "slot_skipped|EPROW30|{india_day}", {}, _r30),
    (31, "preview.py run (nothing reached the bar)", "preview_none", "Script Preview: nothing reached the bar", "row", None, {}, _r31),
    (32, "preview.py run", "script_preview", "Script Preview: ", "row", "preview|DRAFT209911270900",
     {"text": "A script for your next long video is ready: 'What If Every Pillow Floated Away?'. It opens \"YOU wake up.\": Approve makes it your next long video; Reject drops it.", "buttons": [["Approve", "APPROVE DRAFT209911270900"], ["Reject", "REJECT DRAFT209911270900"]],
      "default_action": "the draft is not used: the next slot writes its own script"}, _r32),
    (33, "preview.py decide (MODE)", "mode_ack", "Budget mode: Standard", "row", None, {}, _r33),
    (34, "sheets.py masters", "sheets_review", "New Toybox Noir character masters to approve", "row", "sheets|masters|VALE|{india_day}",
     {"buttons": [["Approve VALE", "APPROVE SHEET VALE"]], "default_action": "they lock by themselves"}, _r34),
    (35, "sheets.py run", "sheets_review", "Character sheets ready to review", "row", "sheets|expressions|{india_day}",
     {"buttons": [["Approve SET", "APPROVE SHEET SET"]], "default_action": "they lock by themselves"}, _r35),
    (36, "sheets.py auto_lock", "sheets_locked", "Character sheets locked by default", "row", None, {}, _r36),
    (37, "sheets.py style_samples", "style_pick", "Pick the look of your show", "copy", None, {"others": ["style_pick"]}, _r37),      # the card two lines above it
    (38, "voice_lab.py main", "voice_pick", "Sample voices of the older long videos", "row", None,
     {"text": VOICE_TEXT, "buttons": [["Noted", "NOTED"]], "default_action": "voice A is used"}, _r38),
    (39, "tools/repair.py _tell_owner", "repair_waiting", "A code repair is waiting for you", "row", None, {}, _r39),
]
_R17 = [r[0] for r in ROAD].index(17)      # DUET 20 (14): row 17's words say the tap holds for every later month; set by lines of their own, so the tools head's row stays whole (THIRD PR: merges into main without a conflict)
ROAD[_R17] = ROAD[_R17][:6] + ({"text": ROAD[_R17][6]["text"].replace(" to go on now (", " to go on now: it becomes your budget for this month and every month after, until you change it (", 1)},) + ROAD[_R17][7:]
assert sorted(r[0] for r in ROAD) == [n for n in range(1, 40) if n != 11], "PART 2's table: 38 rows (row 11, the Instagram audio drop, went with B10 issue 136; row 40, the one-time Google key, is the named exception)"

@pytest.mark.parametrize("site", ROAD, ids=[f"row{r[0]}" for r in ROAD])
def test_every_row_of_the_table(site, monkeypatch, setting):
    """PART 2, ONE ROAD (item 149: e-mail is only the copy): with the switch on, each mail site of the table, driven by the smallest call that reaches
    it, leaves ONE mail (the copy, his storage) AND one Owner_Actions row of its kind with the mail's words - or, where the table says copy, one mail
    and no new row. A site put back to PUB.email leaves no row; `screens` forced False in notify.mail leaves none either."""
    setting("CARDS_RULE_ON", "FALSE")      # G2 (22 Dec 2026): this pins one mail a site; what the pipeline decides itself sends none now - the next test drives the same table with the rule on
    from whatifs import publish as PUB
    n, place, kind, subject, how, key, want, drive = site
    setting("TWO_SCREENS_ON", "TRUE"); box = []
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": box.append((str(subj), str(html), kind)) or True)
    before = _ids(core.store().rows("Owner_Actions"))
    drive(monkeypatch, setting)
    mails = [m for m in box if m[0].startswith(subject)]
    assert len(mails) == 1 and mails[0][2] == want.get("level", "essential"), (place, [m[0] for m in box])
    new = [r for r in core.store().rows("Owner_Actions") if r["id"] not in before]
    if how == "copy":                                                          # no row from the mail; only the rows the site itself makes beside it (row 37: its card)
        assert sorted(r["kind"] for r in new) == sorted(want.get("others", [])) and not any(r["text"].startswith(subject) for r in new), \
            (place, [(r["kind"], r["text"][:60]) for r in new]); return
    if "{whole}" in want.get("text", ""):                                      # MONEY SCREEN (his item 1014): the running month's Rs 20,000, whole (its words: tests/test_money_screen.py)
        from whatifs import allin as AI, governor as G
        want = dict(want, text=want["text"].replace("{whole}", AI.month_sum(ai=G.cells_most_inr()))); assert "Your Rs 20,000 for " in want["text"]
    mine = [r for r in new if r["kind"] == kind]
    assert len(mine) == 1 and kind in NT.KINDS and mine[0]["text"].startswith(want.get("text", subject)), (place, [(r["kind"], r["text"][:60]) for r in new])
    if key:
        k = key.format(utc_day=core.now_utc().strftime("%Y-%m-%d"), month=core.now_utc().strftime("%Y-%m"), india_day=NT._india_day(), ep=OWN_IDS[0])
        assert mine[0]["dedupe_key"] == k, (place, mine[0]["dedupe_key"], k)
    for f, v in want.items():
        if f == "buttons": assert json.loads(mine[0]["buttons"]) == v, (place, mine[0]["buttons"])
        elif f not in ("level", "others"): assert mine[0][f] == v, (place, f, mine[0][f])
    if "text" in want: assert subject.strip() not in mine[0]["text"], (place, mine[0]["text"])      # rows 32, 38: the mail's words (a script, an unreleased premise) never reach a screen


@pytest.mark.parametrize("site", ROAD, ids=[f"row{r[0]}" for r in ROAD])
def test_every_row_of_the_table_with_the_one_rule_on(site, monkeypatch, setting):
    """G2 (22 Dec 2026): the same table as it ships (CARDS_RULE_ON): the row always stands; a mail of its own goes only where the pipeline does not decide the matter itself."""
    from whatifs import publish as PUB
    n, place, kind, subject, how, key, want, drive = site
    setting("TWO_SCREENS_ON", "TRUE"); assert core.S("CARDS_RULE_ON", bool); box = []
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": box.append(str(subj)) or True)
    before = _ids(core.store().rows("Owner_Actions")); drive(monkeypatch, setting)
    new = [r for r in core.store().rows("Owner_Actions") if r["id"] not in before and r["kind"] == kind]; mails = [m for m in box if m.startswith(subject)]
    assert new or how == "copy", place
    assert len(mails) == (0 if new and NT.own(new[-1]) else 1), (place, kind, new and NT.reason(new[-1]), box)      # "copy": the card beside the mail says whose matter it is

# ------------------------------------------------------------------ step 2b: THE MAIL SCAN and THE CARD SCAN (the build refuses what the run time would only repair)
MAIL_FILES = ("whatifs/notify.py", "whatifs/digests.py", "whatifs/publish.py")      # the copy of the morning message and of a row, and the definition
MAIL_ALLOWED = {"tools/google_signin.py": "a one-time key: never a screen", "whatifs/caretaker.py": "the outside clock calls him when nothing here runs any more: there is no screen then (24 Dec 2026)"}          # row 40 of PART 2's table, the named exception

def _py_files():
    for top in ("whatifs", "tools"):
        for dp, _dn, fn in os.walk(os.path.join(ROOT, top)):
            for f in sorted(fn):
                if f.endswith(".py"):
                    p = os.path.join(dp, f); yield os.path.relpath(p, ROOT).replace(os.sep, "/"), open(p, encoding="utf-8").read()

def _mails_outside(files):
    """Every place outside the three files and the allow-list that sends mail: a call of `.email(` / `.email_mime(`, an import of them from
    whatifs.publish, or Gmail's send address in a string."""
    bad = []
    for rel, src in files:
        if rel in MAIL_FILES or rel in MAIL_ALLOWED: continue
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("email", "email_mime"): bad.append(f"{rel}:{n.lineno}: .{n.func.attr}(")
            elif isinstance(n, ast.ImportFrom) and n.module == "whatifs.publish" and {a.name for a in n.names} & {"email", "email_mime"}: bad.append(f"{rel}:{n.lineno}: import")
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and "gmail/v1/users/me/messages/send" in n.value: bad.append(f"{rel}:{n.lineno}: Gmail")
    return bad

def test_no_mail_outside_notify():
    """PART 2 (item 149: e-mail is only the copy): outside notify, digests and publish's own definition nothing sends mail - every mail to him
    goes through `notify.mail`, so it is also a row both screens carry. PLANTED: a direct `PUB.email` in a copy of whatifs/slop.py is found."""
    files = list(_py_files()); assert len(files) > 100 and _mails_outside(files) == [], _mails_outside(files)
    care = next(src for rel, src in files if rel == "whatifs/caretaker.py"); assert [x.split(": ")[1] for x in _mails_outside([("x.py", care)])] == ["Gmail", ".email_mime("], "caretaker writes the outside clock's letter and sends nothing itself"
    slop = next(src for rel, src in files if rel == "whatifs/slop.py")
    assert _mails_outside([("whatifs/slop.py", slop + '\nPUB.email("x", "y")\n')]) == ["whatifs/slop.py:" + str(slop.count("\n") + 2) + ": .email("]
    assert _mails_outside([("tools/x.py", "from whatifs.publish import email\n")]) and _mails_outside([("tools/x.py", "U = 'https://gmail.googleapis.com/gmail/v1/users/me/messages/send'\n")])

def _cards_without_a_default(files):
    """Every `NT.send(` / `NT.mail(` of a literal kind of class CARD (not a standing kind) that passes buttons and no `default=` or no `expires_h=`."""
    bad = []
    for rel, src in files:
        for n in ast.walk(ast.parse(src)):
            if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("send", "mail") and isinstance(n.func.value, ast.Name)
                    and n.func.value.id == "NT" and n.args and isinstance(n.args[0], ast.Constant)): continue
            kind = n.args[0].value; kw = {k.arg: k.value for k in n.keywords}
            if NT.klass(kind) != NT.CARD or kind in NT.STANDING_KINDS: continue
            btn = kw.get("buttons", n.args[2] if n.func.attr == "send" and len(n.args) > 2 else (n.args[5] if n.func.attr == "mail" and len(n.args) > 5 else None))
            if btn is None or (isinstance(btn, (ast.List, ast.Tuple)) and not btn.elts): continue
            if "default" not in kw or ("expires_h" not in kw and kind not in NT.WAITS): bad.append(f"{rel}:{n.lineno}: {kind}")
    return bad

def test_every_card_has_a_default_and_an_expiry():
    """PART 7 (item 150: his absence never holds a post): every card he is sent says what his silence does and when - the build refuses one that
    does not (at run time `send` only gives it the fallback and names it). HOLD and the standing kinds are the only exemptions, and the hold list
    is pinned (test_the_lists_are_pinned). PLANTED: a card with buttons and no default is found; a hold and an inform are not."""
    files = list(_py_files()); assert _cards_without_a_default(files) == [], _cards_without_a_default(files)
    planted = 'NT.send("bakeoff", "Pick", [("A", "PICK A")], expires_h=48)\nNT.send("contract_hold", "Held", [("Fix", "FIX")])\nNT.send("budget_pct", "80%")\n' \
              'NT.mail("title_pick", "Pick", "<p>x</p>", buttons=[("A", "PICK A")], default="A goes out")\n' \
              'NT.mail("voice_pick", "Pick", "<p>x</p>", "essential", True, [("A", "PICK A")])\n'
    assert _cards_without_a_default([("whatifs/x.py", planted)]) == ["whatifs/x.py:1: bakeoff", "whatifs/x.py:4: title_pick", "whatifs/x.py:5: voice_pick"]

# ------------------------------------------------------------------ step 4: WHATSAPP SENDS THREE KINDS OF MESSAGE (PART 4) and its money (PART 8)
from whatifs import wa as WA, digests as DG

def _wire(monkeypatch):
    """The stand-in wire, recorded: every body that reached Meta (the 24-hour guard and the bill in `wa._post` still run)."""
    bodies = []; monkeypatch.setattr(WA, "_wire", lambda body: bodies.append(body) or f"wamid.T{len(bodies)}"); return bodies

def _window(open_, now=None):
    core.set_setting("WA_LAST_INBOUND_AT", core.iso((now or core.now_utc()) - dt.timedelta(hours=1)) if open_ else "")

@pytest.mark.parametrize("open_", [False, True], ids=["window_closed", "window_open"])
def test_three_days_three_kinds(open_, monkeypatch, setting):
    """PART 4 (item 150): over three days (Saturday, the Sunday, Monday) of half-hourly ticks, with five decisions and twenty inform rows open and no
    alarm, WhatsApp starts exactly ONE morning message and ONE "Needs you" list a day - Sunday's morning message is the weekly one, never a second -
    and nothing else: outside the window every one is the template, inside it none is. With nothing open the evening list is not sent at all."""
    setting("CARDS_RULE_ON", "FALSE")      # G2 (22 Dec 2026): this pins the evening list sent every day; now it goes only on a day with a reason (CARDS 5, digests._due_again: tests/test_asks_22dec.py)
    from whatifs import publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); bodies = _wire(monkeypatch); monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    start = dt.datetime(2026, 11, 20, 18, 30, tzinfo=dt.timezone.utc)                                   # Sat 21 Nov 2026, 00:00 India time
    assert DG.needs_tick(start + dt.timedelta(hours=19)) is False and not core.S("NEEDS_SENT") and bodies == []      # 19:00 India time, no decision open
    for i in range(5): NT.send("budget", f"Decision {i}", [("Pick A", f"PICK A{i}")], default="A is used", expires_h=200 + i, dedupe_key=f"bake|{i}")
    for i in range(20): NT.send(("budget_pct", "region", "comments_digest", "scheduled")[i % 4], f"Inform row {i}", episode=f"EPI{i}")
    for k in range(144):
        now = start + dt.timedelta(minutes=30 * k); _window(open_, now); DG.tick(now)
    rows = core.store().rows("WA_Outbox")
    assert sorted(r["kind"] for r in rows) == ["morning"] * 3 + ["needs"] * 3, [(r["kind"], r["status"]) for r in rows]
    assert len(bodies) == 6 and all((b["type"] == "template") != open_ for b in bodies), [b["type"] for b in bodies]

def test_no_free_text_outside_the_window(monkeypatch, setting):
    """PART 4 (S2: outside the 24-hour window Meta takes only a template - error 131047). PLANTED: free text with the window closed is not posted and
    a WA_Outbox row says "refused_window" - the stand-in refuses what Meta refuses, so a rehearsal fails where the launch would."""
    setting("TWO_SCREENS_ON", "TRUE"); bodies = _wire(monkeypatch); _window(False)
    assert WA.send_text("x") == "" and bodies == [] and [r["status"] for r in core.store().rows("WA_Outbox")] == ["refused_window"]
    assert WA.send_open("Needs you", "1 decision.", "OPEN|needs") and bodies[0]["type"] == "template"                 # the template goes
    _window(True); assert WA.send_text("y") and bodies[-1]["type"] == "text"                                         # inside the window a reply goes
    setting("TWO_SCREENS_ON", "FALSE"); _window(False); assert WA.send_text("z") and bodies[-1]["type"] == "text"     # the older path, word for word

SENDERS = ("send_text", "send_buttons", "send_list", "send_image", "send_menu", "send_section", "send_group", "send_template", "reply_answer")

def _starts_outside_wa(files):
    """Every place outside wa.py that starts a WhatsApp message: a call of `WA._post(`, a call of a sender (allowed only inside `digests._send_old`,
    the older brief), or an import of either from whatifs.wa."""
    bad = []
    for rel, src in files:
        if rel == "whatifs/wa.py": continue
        tree = ast.parse(src); allowed = set()
        if rel == "whatifs/digests.py":
            for f in tree.body:
                if isinstance(f, ast.FunctionDef) and f.name == "_send_old": allowed = {id(n) for n in ast.walk(f)}
        if rel == "whatifs/org/desk.py":                                 # the desk's answer at a tick: ONE caller of `reply_answer`, and of no other sender
            for f in tree.body:
                if isinstance(f, ast.FunctionDef) and f.name == "_tick_two":
                    allowed = {id(n) for n in ast.walk(f) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "reply_answer"}
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
                if n.func.attr == "_post" and isinstance(n.func.value, ast.Name) and n.func.value.id in ("WA", "wa"): bad.append(f"{rel}:{n.lineno}: _post")
                elif n.func.attr in SENDERS and id(n) not in allowed: bad.append(f"{rel}:{n.lineno}: {n.func.attr}")
            elif isinstance(n, ast.ImportFrom) and n.module == "whatifs.wa" and {a.name for a in n.names} & set(SENDERS + ("_post",)): bad.append(f"{rel}:{n.lineno}: import")
    return bad

def test_only_wa_starts_a_message(setting):
    """PART 4 (item 150): `wa.push` is the ONLY function that starts a message to him, of three kinds only; outside wa.py nothing calls the wire or a
    sender (the older brief `digests._send_old` keeps its words with the switch off). PLANTED: a sender and a wire call outside wa.py are found."""
    files = list(_py_files()); assert _starts_outside_wa(files) == [], _starts_outside_wa(files)
    assert _starts_outside_wa([("whatifs/x.py", "from whatifs import wa as WA\nWA.send_text('hi')\n")]) == ["whatifs/x.py:2: send_text"]
    assert _starts_outside_wa([("whatifs/x.py", "WA._post({'type': 'text'})\n")]) == ["whatifs/x.py:1: _post"]
    assert WA.PUSH_KINDS == ("morning", "needs", "alarm"); setting("TWO_SCREENS_ON", "TRUE")
    with pytest.raises(ValueError): WA.push("digest")

def test_the_template_is_what_c0b_submits(monkeypatch, setting):
    """PART 4 and S3: THE ONE TEMPLATE - its fixed words, UTILITY, one quick reply "Open", a body within 1,024 characters that neither starts nor
    ends on a variable; what is sent fills exactly its two variables (one line, at most 700 characters) and the button's payload."""
    t = WA.open_template(); body = next(c for c in t["components"] if c["type"] == "BODY")["text"]
    assert body == "Reality Engine - {{1}}. {{2}} Tap Open to see everything and to answer." == WA.OPEN_BODY and t["category"] == "UTILITY"
    assert t["name"] == core.DEFAULTS["WA_OPEN_TEMPLATE"][0] == "re_open_v1" and len(body) <= 1024 and body.count("{{") == 2
    assert not body.strip().startswith("{{") and not body.strip().endswith("}}")
    assert [c["buttons"] for c in t["components"] if c["type"] == "BUTTONS"] == [[{"type": "QUICK_REPLY", "text": "Open"}]]
    setting("TWO_SCREENS_ON", "TRUE"); bodies = _wire(monkeypatch); _window(False)
    assert WA.send_open("ALARM", "YouTube marked a video\nas made for kids.  " + "x" * 900, "OPEN|alarm|A1", kind="alarm")
    sent = bodies[0]["template"]; p = sent["components"][0]["parameters"]
    assert sent["name"] == "re_open_v1" and p[0]["text"] == "ALARM" and "\n" not in p[1]["text"] and "  " not in p[1]["text"] and len(p[1]["text"]) <= 700
    assert sent["components"][1]["parameters"][0]["payload"] == "OPEN|alarm|A1"

def test_week_and_fyi_reach_both_screens(monkeypatch, setting):
    """PART 4 (item 149, GAP 2: "week" and "fyi" rows reached only the e-mail digest): they are in the groups of the morning message on WhatsApp - the
    morning list IS the eight groups - and in its mail, which holds all eight groups in full (the dashboard's groups join in step 6)."""
    from whatifs import publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); bodies = _wire(monkeypatch); box = []
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": box.append((subj, html)) or True)
    NT.send("budget_pct", "Budget: 80% of the cap", tier="week"); NT.send("region", "One region dominates the views", tier="fyi", episode="EP7")
    assert "Budget: 80% of the cap" in WA.group_text("money") and "One region dominates" in WA.group_text("research")
    now = dt.datetime(2026, 11, 21, 4, 0, tzinfo=dt.timezone.utc); _window(True, now)
    assert DG.send("daily", now=now)["via"] == "whatsapp" and bodies[-1]["interactive"]["type"] == "list"
    assert [x["id"] for x in bodies[-1]["interactive"]["action"]["sections"][0]["rows"]] == [f"MENU|{g}" for g in NT.GROUPS]
    assert len(box) == 1 and all(t in box[0][1] for t in ("Budget: 80% of the cap", "One region dominates", "*Decided for you*")), box[0][1][:600]
    # step 6: the dashboard's groups carry the same rows
    from whatifs import dash as DS
    g = DS.build_snapshot()["groups"]
    assert any("Budget: 80% of the cap" in x["text"] for x in g["money"]) and any("One region dominates" in x["text"] for x in g["research"]), g

FILLERS = ("let's dive in", "hope this helps", "great question", "happy to help", "feel free to", "don't hesitate", "exciting news", "as an ai",
           "i hope you", "just wanted to")      # a short list beside the long video's own `data.AI_TELLS`

def _sounds_like_a_machine(files):
    from whatifs import data as D
    bad = []
    for rel, src in files:
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                bad += [f"{rel}:{n.lineno}: {t}" for t in list(D.AI_TELLS) + list(FILLERS) if t in n.value.lower()]
    return bad

def test_his_messages_do_not_sound_like_a_machine():
    """THE SLOP LINE (item 145): his messages are short, plain and varied - every fixed sentence of notify, wa, digests and the desk is scanned against
    the long video's own list of AI phrases and a short list of fillers. PLANTED: "Let's dive in" in the morning head fails."""
    files = [(rel, src) for rel, src in _py_files() if rel in ("whatifs/notify.py", "whatifs/wa.py", "whatifs/digests.py", "whatifs/org/desk.py")]
    assert len(files) == 4 and _sounds_like_a_machine(files) == [], _sounds_like_a_machine(files)
    src = dict(files)["whatifs/digests.py"]; planted = src.replace('message, {loc:%a %d %b}"', 'message, {loc:%a %d %b}. Let\'s dive in"')
    assert planted != src and _sounds_like_a_machine([("whatifs/digests.py", planted)])

def test_the_groups_carry_the_older_sections(monkeypatch, setting):
    """R18 (7 g): nothing the older menu showed is lost - each group's text opens with the older sections it replaces (`owner_view.render`), and the
    two charts go as before: numbers before Posted, money before Money; a group without a chart sends none."""
    from whatifs import owner_view as OV, charts as CH
    setting("TWO_SCREENS_ON", "TRUE"); bodies = _wire(monkeypatch); _window(True)
    png = os.path.join(core.WORK, "owner_chart_t4.png"); open(png, "wb").write(b"\x89PNG\r\n\x1a\n")
    monkeypatch.setattr(CH, "money_chart", lambda view, path=None: png); monkeypatch.setattr(CH, "numbers_chart", lambda view, path=None: png)
    try:
        for g, sec in (("money", "money"), ("posted", "numbers")):
            n = len(bodies); WA.send_group(g); txt = bodies[-1]["interactive"]["body"]["text"]
            assert [b["type"] for b in bodies[n:]] == ["image", "interactive"], [b["type"] for b in bodies[n:]]
            assert all(l in txt for l in OV.render(sec, OV.build()).splitlines()[:2]), (g, txt[:400])
        n = len(bodies); WA.send_group("needs"); assert [b["type"] for b in bodies[n:]] == ["interactive"]
    finally: os.remove(png)

def _wa_costs(): return [r for r in core.store().rows("Cost_Log") if r.get("item") == "whatsapp"]

def test_whatsapp_is_counted_and_capped(monkeypatch, setting):
    """PART 8 (item 151): every delivered message is a Cost_Log row of its own, off every video - a template at the utility price, a reply free under
    the month's free tier and at the service price after it; at WA_MONTHLY_CAP_INR the morning message and the list stop on WhatsApp (one `wa_cap` row
    says so) and an alarm still goes."""
    from whatifs import costguard as CG
    setting("TWO_SCREENS_ON", "TRUE"); setting("PRICE_WA_UTILITY_INR", "2.5"); setting("PRICE_WA_SERVICE_INR", "0.75"); bodies = _wire(monkeypatch)
    _window(False); assert WA.push("morning", text="Morning message, Sat 21 Nov")
    _window(True); assert WA.send_text("a reply")
    setting("WA_SERVICE_FREE_PER_MONTH", "1"); assert WA.send_text("a second reply")
    got = [(r["role"], r["basis"], round(float(r["inr"]), 2), r["episode_id"]) for r in _wa_costs()]
    assert got == [("morning", "template", 2.5, "owner"), ("reply", "service", 0.0, "owner"), ("reply", "service", 0.75, "owner")], got
    m = CG.owner_messages(); assert (m["templates"], m["replies"], m["spent"], m["free_left"]) == (1, 2, 3.25, 0), m
    NT.send("bakeoff", "Pick the clip model", [("Pick A", "PICK A")], default="A is used", expires_h=48)
    setting("WA_MONTHLY_CAP_INR", "3"); n = len(bodies)
    assert WA.push("morning", text="Morning message") == "" and WA.push("needs") == "" and len(bodies) == n
    assert [r["kind"] for r in core.store().rows("Owner_Actions") if r["kind"] == "wa_cap"] == ["wa_cap"]
    alarm = NT.send("kids_flag", "YouTube marked a video as made for kids", dedupe_key="kids|V1"); assert len(bodies) == n + 1      # step 3: the alarm pushes itself
    assert WA.push("alarm", _row(alarm)) and len(bodies) == n + 2                                                   # an alarm reads no cap

def test_whatsapp_is_inside_his_month(monkeypatch, setting):
    """PART 8, R17 (9 a): WhatsApp counts inside his Rs 5,000 - his own spend rises by it - and is never booked as paid by the Claude credit."""
    from whatifs import governor as G
    setting("TWO_SCREENS_ON", "TRUE"); setting("PRICE_WA_UTILITY_INR", "4.0"); _wire(monkeypatch); _window(False)
    own, cover = G.own_spend_inr(), G.credit_cover_inr()
    assert WA.push("morning", text="Morning message")
    assert round(G.own_spend_inr() - own, 2) == 4.0 and G.credit_cover_inr() == cover

def test_the_three_share_the_chat_cap(monkeypatch, setting):
    """PART 8, R17 (9 b): the chat, the desk and WhatsApp share CHAT_MONTHLY_CAP_INR (Rs 250) - at it the next chat turn is the cheap model's."""
    from whatifs import models as M
    roles = []; monkeypatch.setattr(M, "ask", lambda role, *a, **k: roles.append(role) or "ok")
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "owner", "item": i, "provider": "x", "units": 1, "inr": v, "role": i}
                                     for i, v in (("owner_chat", 100), ("owner_desk", 50), ("whatsapp", 100))])
    setting("TWO_SCREENS_ON", "FALSE"); WA.chat("how are the shorts doing?")
    setting("TWO_SCREENS_ON", "TRUE"); WA.chat("how are the shorts doing?")
    assert roles == ["owner_chat", "owner_chat_cheap"], roles

# ------------------------------------------------------------------ step 3: ALARMS CAN NEVER BE MUTED (PART 3, item 180); the paused branch (R18 (2)); R22 (9), R22 (10)
def _alarms_told(): return [r for r in core.store().rows("WA_Outbox") if r.get("kind") == "alarm" and r.get("wamid")]

def _mailbox(monkeypatch):
    from whatifs import publish as PUB
    box = []; monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": box.append(str(subj)) or True); return box

def test_an_alarm_arrives_on_both_screens_whatever_is_set(monkeypatch, setting):
    """THE PLANTED TEST OF THE BRIEF (item 180: "my AI had muted all of them at 2 a.m."): quiet hours on, the day's cap of "now" messages at 0, WhatsApp's
    money cap passed, the 24-hour window closed - a made-for-kids alarm is still pushed on WhatsApp (the one template, with a message id) and mailed
    once. (Its row in the dashboard's snapshot joins in step 6.)"""
    setting("TWO_SCREENS_ON", "TRUE"); setting("NOTIFY_NOW_MAX_PER_DAY", "0"); bodies = _wire(monkeypatch); box = _mailbox(monkeypatch); _window(False)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: True)
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "owner", "item": "whatsapp", "provider": "meta", "units": 1, "inr": 0.14, "role": "morning", "basis": "template"}] * 800)      # 22 Dec 2026: the cap counts messages, not the rupees booked
    assert NT.in_quiet_hours() and NT.now_room() <= 0 and WA.over_cap()
    aid = NT.send("kids_flag", "YouTube marked a video as made for kids", dedupe_key="kids|V9")
    told = _alarms_told(); r = _row(aid)
    assert [(x["action_id"], x["wamid"]) for x in told] == [(aid, "wamid.T1")] and bodies[-1]["type"] == "template", told
    assert box == ["URGENT: YouTube marked a video as made for kids"], box
    assert r["tier"] == "now" and r["urgent"] == "TRUE" and int(r["count"]) == 1 and r["delivered_at"] and json.loads(r["buttons"]) == [["Seen", "SEEN"]], r
    # step 6: and on the dashboard, pinned first on Home
    from whatifs import dash as DS
    al = DS.build_snapshot()["alarms"]
    assert [(a["id"], a["count"]) for a in al] == [(aid, 1)] and "made for kids" in al[0]["text"] and list(al[0]["buttons"].values()) == [f"ACT|{aid}|0"], al

def test_a_flood_is_one_alarm(monkeypatch, setting):
    """S8 and item 180 (the alert that mattered was #4,000-something): fifty firings of one key are ONE push with a count of 50 - a repeat is counted and
    shown, never a second alarm and never dropped; another alarm in the middle of the flood is its own push."""
    setting("TWO_SCREENS_ON", "TRUE"); _wire(monkeypatch); box = _mailbox(monkeypatch); _window(True)
    first = [NT.send("uploads_private", f"A video is stuck on Private ({i})", dedupe_key="uploads_private") for i in range(25)]
    lock = NT.send("risk_lock", "Uploads locked: a strike was found", dedupe_key="risk|strike")
    first += [NT.send("uploads_private", f"A video is stuck on Private ({i})", dedupe_key="uploads_private") for i in range(25, 50)]
    assert len(set(first)) == 1 and lock != first[0] and [x["action_id"] for x in _alarms_told()] == [first[0], lock]
    r = _row(first[0]); assert int(r["count"]) == 50 and r["last_text"] == "A video is stuck on Private (49)" and r["text"] == "A video is stuck on Private (0)", r
    assert len([x for x in core.store().rows("Owner_Actions") if x["kind"] in ("uploads_private", "risk_lock")]) == 2 and len(box) == 2

def test_three_days_later_it_is_said_again_and_then_once_a_week(monkeypatch, setting):
    """A repeat is pushed again only when `_owed` says so (24 Dec 2026: ALARM_REGROUP_H, then ALARM_WEEK_H; it was every 24 hours), the count in its first words; the week counts from
    that push."""
    T = dt.datetime(2026, 11, 20, 5, 0, tzinfo=dt.timezone.utc)                                          # Fri 20 Nov, 10:30 India time
    setting("TWO_SCREENS_ON", "TRUE"); bodies = _wire(monkeypatch); _mailbox(monkeypatch); _window(False)
    def at(h): monkeypatch.setattr(NT, "now_utc", lambda: T + dt.timedelta(hours=h))
    at(0); a = NT.send("money_stop", "Monthly budget reached", dedupe_key="money_stop|2026-11")
    at(1); NT.send("money_stop", "Monthly budget reached (again)", dedupe_key="money_stop|2026-11"); assert len(bodies) == 1
    at(25); assert NT.send("money_stop", "Still at the month's cap", dedupe_key="money_stop|2026-11") == a and len(bodies) == 1      # a day is no reason
    at(73); assert NT.send("money_stop", "Still at the month's cap", dedupe_key="money_stop|2026-11") == a and len(bodies) == 2
    assert bodies[-1]["template"]["components"][0]["parameters"][1]["text"].startswith("x4 since Fri 20 Nov, 10:30 am: Still at the month's cap"), bodies[-1]      # TOOLS PART B W7 (moved BY DESIGN): his India clock words
    assert [x["action_id"] for x in _alarms_told()] == [a, a] and _row(a)["delivered_at"] == core.iso(T + dt.timedelta(hours=73))
    at(150); NT.send("money_stop", "Still at the cap", dedupe_key="money_stop|2026-11"); assert len(bodies) == 2 and int(_row(a)["count"]) == 5
    at(73 + 7 * 24); NT.send("money_stop", "Still at the cap", dedupe_key="money_stop|2026-11"); assert len(bodies) == 3

EIGHT = ("TWO_SCREENS_ON", "WA_ON", "QUIET_HOURS_IST", "NOTIFY_NOW_MAX_PER_DAY", "DIGEST_DAILY_HOUR_IST", "NEEDS_HOUR_IST", "WA_MONTHLY_CAP_INR", "DASH_ON")
MUTERS = {"in_quiet_hours", "now_room", "over_cap", "ask"}

def _names(src):
    import textwrap
    t = ast.parse(textwrap.dedent(src))
    return {n.id for n in ast.walk(t) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(t) if isinstance(n, ast.Attribute)}

def test_no_lever_reaches_the_alarm():
    """Item 180: no department, lever, learned rule, cap or model can mute an alarm - the eight cells around it are his (`strategy.OWNER_ONLY`; each is
    no lever, or a lever whose every move needs his tap: the pin's own expression, tests/test_v12_strategy.py 464), and the alarm's code - `_alarm`,
    its push, its retry and the alarm branch of `wa.push` - names no quiet hours, no daily cap, no money cap and no model (`ast`). PLANTED: a function
    that asks the quiet hours is found."""
    import inspect
    from whatifs.org import strategy as STR, levers as LV
    for k in EIGHT: assert k in STR.OWNER_ONLY and k in core.DEFAULTS and (LV.owner_of(k) == "" or LV.LEVERS[k]["owner"] == "always"), k
    for fn in (NT._alarm, NT._tell, NT.alarm_retry, WA.push, WA._push_alarm):
        assert not _names(inspect.getsource(fn)) & MUTERS, (fn.__name__, _names(inspect.getsource(fn)) & MUTERS)
    assert _names("def f(row):\n    if in_quiet_hours(): return ''\n") & MUTERS == {"in_quiet_hours"}

def test_an_alarm_whatsapp_did_not_take_is_sent_again(monkeypatch, setting):
    """R17 (5 a): a WhatsApp fault in the minute of an alarm must not leave it in a mailbox he does not read - every tick pushes again each open alarm
    WhatsApp has not taken (`notify.tick` begins with `alarm_retry`), and `delivered_at` is stamped only by the push that went."""
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch); got = iter(["", "", "wamid.R3"]); kinds = []
    monkeypatch.setattr(WA, "_post", lambda body, kind="reply", now=None: kinds.append(kind) or next(got))
    aid = NT.send("pipeline_stop", "Production paused: a health check failed", dedupe_key="pipeline_stop|preflight|planted")
    assert kinds == ["alarm"] and not _row(aid)["delivered_at"] and _alarms_told() == []                     # attempt 1, at the firing: not taken
    assert NT.tick()["alarms"] == 0 and not _row(aid)["delivered_at"]                                       # attempt 2, the next tick: not taken
    assert NT.tick()["alarms"] == 1 and _row(aid)["delivered_at"]                                           # attempt 3: taken
    assert [(x["action_id"], x["wamid"]) for x in _alarms_told()] == [(aid, "wamid.R3")]
    assert NT.tick()["alarms"] == 0 and kinds == ["alarm"] * 3                                              # told: the retry never pushes it again

def test_an_alarm_through_mail_is_mailed_once(monkeypatch, setting):
    """R17 (5 c): an alarm that comes through `notify.mail` (rows 7, 8, 12, 13, 17, 18, 21 and 22 of PART 2's table) is mailed by `mail` and never a
    second time by the alarm; one sent straight through `send` is mailed by the alarm itself."""
    setting("TWO_SCREENS_ON", "TRUE"); _wire(monkeypatch); box = _mailbox(monkeypatch); _window(True)
    aid = NT.mail("money_stop", "Monthly budget reached", "<p>planted</p>", dedupe_key="money_stop|2099-01")
    assert box == ["Monthly budget reached"] and _row(aid)["kind"] == "money_stop" and [x["action_id"] for x in _alarms_told()] == [aid], box
    NT.send("kids_flag", "YouTube marked a video as made for kids", dedupe_key="kids|V2")
    assert box == ["Monthly budget reached", "URGENT: YouTube marked a video as made for kids"], box

def test_a_pause_does_not_silence_him(monkeypatch, setting):
    """R17 (11 d), typed in step 3 by R18 (2): through a seven-day policy pause he still gets the morning message, an answer to his input and the
    dashboard - the paused branch of `manage.tick` runs the desk, the briefs, the alarm retry and the snapshot before it returns. No default runs (the
    cards' defaults run at the first tick after the pause)."""
    from whatifs import manage as MG
    setting("TWO_SCREENS_ON", "TRUE"); setting("STRATEGY_ON", "TRUE"); setting("PAUSED", "TRUE"); _wire(monkeypatch); _mailbox(monkeypatch)
    D1 = dt.datetime(2026, 11, 20, 4, 0, tzinfo=dt.timezone.utc)                                         # Fri 20 Nov, 09:30 India time
    monkeypatch.setattr(NT, "now_utc", lambda: D1 - dt.timedelta(hours=2))
    card = NT.send("bakeoff", "Pick the clip model", [("Pick A", "PICK A")], default="A is used", expires_h=1, dedupe_key="bake|pause")      # expired before the first tick
    core.store().append("Owner_Input", [{"input": "more wonder please"}])
    for day in (D1, D1 + dt.timedelta(days=1)):
        monkeypatch.setattr(DG, "now_utc", lambda d=day: d); monkeypatch.setattr(NT, "now_utc", lambda d=day: d); _window(False, day)
        assert MG.tick() == {"action": "paused"}
    assert [r["kind"] for r in core.store().rows("WA_Outbox")] == ["morning", "morning"], core.store().rows("WA_Outbox")
    assert [r["verbatim"] for r in core.store().rows("Owner_Desk") if r.get("verdict")] == ["more wonder please"]
    assert _row(card)["status"] == "OPEN" and not [r for r in core.store().rows("Owner_Actions") if r["status"] == "DEFAULTED"]

def test_the_policy_alarm_keeps_his_resume_tap(monkeypatch, setting):
    """R22 (9) (step 2a's design question 1): `guardian` sends caretaker's card FIRST and the mail follows as its copy - ONE incident with the card's
    three buttons, so his "Resume now" is never lost on either screen; when the card could not be sent, the mail's own row IS the alarm and still
    carries "Resume now"."""
    from whatifs import manage as MG, caretaker as CT
    setting("TWO_SCREENS_ON", "TRUE"); _wire(monkeypatch); box = _mailbox(monkeypatch); _window(False)
    items = [{"change": "AI content is no longer monetised", "source": "https://support.google.com/youtube"}]
    MG.guardian(items)
    pol = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "policy"]
    assert len(pol) == 1 and pol[0]["status"] == "OPEN" and int(pol[0]["count"]) == 1, [(r["status"], r["count"]) for r in pol]
    assert "RESUME" in [v for _l, v in json.loads(pol[0]["buttons"])] and [x["action_id"] for x in _alarms_told()] == [pol[0]["id"]]
    assert "Paused for 7 days (policy watch)" in box and core.S("PAUSED_UNTIL")                             # the e-mail goes exactly as today
    assert NT.answer(pol[0]["id"], "RESUME") == "resumed" and not core.S("PAUSED_UNTIL")
    def boom(items): raise RuntimeError("the model did not answer")
    monkeypatch.setattr(CT, "policy_rescue", boom); MG.guardian(items)
    pol = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "policy" and r["status"] == "OPEN"]
    assert len(pol) == 1 and json.loads(pol[0]["buttons"]) == [["Resume now", "RESUME"]] and pol[0]["text"].startswith("Paused for 7 days (policy watch)"), pol

def test_a_failed_copy_still_reaches_the_screens(monkeypatch, setting):
    """R22 (10) (item 149: e-mail is only the copy; step 2a's design question 2): an e-mail that RAISES (a token refresh, a post) never takes the row with
    it - the screens he reads keep the message; an alarm whose copy raised still tries its own URGENT mail and is still pushed."""
    from whatifs import publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); _wire(monkeypatch); _window(True); tried = []
    def boom(subj, html, kind="essential"): tried.append(str(subj)); raise RuntimeError("the token refresh failed")
    monkeypatch.setattr(PUB, "email", boom)
    a = NT.mail("budget_pct", "Budget: 90% of this month's cap used", "<p>planted</p>")
    assert [r["kind"] for r in core.store().rows("Owner_Actions")] == ["budget_pct"] and _row(a)["kind"] == "budget_pct"
    k = NT.mail("kids_flag", "URGENT: YouTube marked a video as made for kids", "<p>planted</p>", dedupe_key="kids|V3")
    assert _row(k)["kind"] == "kids_flag" and [x["action_id"] for x in _alarms_told()] == [k]
    assert len(tried) == 3 and tried[-1].startswith("URGENT: YouTube"), tried                     # the alarm's own mail was still tried
    assert NT.mail("cost_check", "Weekly cost check", "<p>planted</p>", screens=False) is False
    setting("TWO_SCREENS_ON", "FALSE")
    with pytest.raises(RuntimeError): NT.mail("budget_pct", "Budget: 95%", "<p>planted</p>")              # the older path raises as today

# ------------------------------------------------------------------ step 5: HIS INPUT DESK (PART 5, items 149 and 138) - one store for both screens
from whatifs.org import desk as DESK
LABELS = {"kind": "preference", "restated": "r", "department": "D4", "raises_breakout": True, "why": "w", "needs_code": False, "new_arm": False}

def _desk_on(setting): setting("TWO_SCREENS_ON", "TRUE"); setting("STRATEGY_ON", "TRUE")
def _desk_rows(): return core.store().rows("Owner_Desk")

def _labels(monkeypatch, **w):
    """The weigher's reply, faked (the model LABELS; code decides): a preference for the writers' room that raises the breakout unless told otherwise."""
    calls = []; monkeypatch.setattr(DESK, "weigh", lambda text: calls.append(text) or {**LABELS, **w}); return calls

def _inbound(monkeypatch, mid, text):
    """One typed WhatsApp message through the real `handle_inbound` (the relay's encryption as tests/test_v94b.py does it)."""
    import base64
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = base64.b64encode(bytes(range(32))).decode(); monkeypatch.setenv("WA_RELAY_KEY", key); n = os.urandom(12)
    c = AESGCM(base64.b64decode(key)).encrypt(n, json.dumps({"messages": [{"id": mid, "type": "text", "text": text}]}).encode(), None)
    return WA.handle_inbound(json.dumps({"c": base64.b64encode(c).decode(), "n": base64.b64encode(n).decode()}))

def test_an_input_is_kept_word_for_word_once(monkeypatch, setting):
    """PART 5: his words from either screen are stored AT ONCE, word for word (up to 4,000 characters) with their channel, card and id; the same message
    twice is stored once, the same words from the other screen are a second input; every row gets the owner memo, as the tab's rows do today."""
    _desk_on(setting); calls = _labels(monkeypatch, kind="feedback")
    words = "  The last Short felt slow in its first two seconds;\nstart on the moving picture.  "
    n1, a1 = DESK.take(words, "whatsapp", ref="wamid.A")
    assert DESK.take(words, "whatsapp", ref="wamid.A") == (n1, "")
    n2, _a = DESK.take(words, "dashboard", ref="act-7", card="C9")
    rows = _desk_rows(); assert [r["verbatim"] for r in rows] == [words, words] and n2 == n1 + 1, rows
    assert [(r["channel"], r["ref"], r["card"]) for r in rows] == [("whatsapp", "wamid.A", ""), ("dashboard", "act-7", "C9")]
    assert all(r["verdict"] == "PARKED" and r["memo"] for r in rows) and len(calls) == 2 and a1.startswith(f"Your input {n1}: PARKED"), (rows, a1)
    DESK.take("y" * 4500, "dashboard", ref="act-8"); assert _desk_rows()[-1]["verbatim"] == "y" * 4000

def test_code_decides_the_verdict(monkeypatch, setting):
    """Item 138's three conditions are code: TAKEN needs all five labels (a preference, it raises the breakout, no code, no new arm, a department) -
    flip any one alone and it is PARKED; every other kind has its own plain answer, and a change he wants built is an `idea` row he can tap."""
    row = {"n": 7}
    assert DESK.decide(dict(LABELS), row)[0] == "TAKEN"
    for flip in ({"kind": "video_idea"}, {"raises_breakout": False}, {"needs_code": True}, {"new_arm": True}, {"department": "none"}):
        assert DESK.decide({**LABELS, **flip}, row)[0] == "PARKED", flip
    assert DESK.decide({**LABELS, "kind": "question"}, row)[0::2] == ("ANSWERED", "chat")
    assert "a topic" in DESK.decide({**LABELS, "kind": "video_idea"}, row)[1] and "Good / Not good" in DESK.decide({**LABELS, "kind": "feedback"}, row)[1]
    assert DESK.decide({**LABELS, "kind": "other", "restated": "he wants less red", "why": "a colour wish"}, row)[1] == "read as: he wants less red. a colour wish."
    _desk_on(setting); _labels(monkeypatch, kind="change_request", department="none")
    n, line = DESK.take("Add a countdown clock to every cold open of the long videos.", "dashboard", ref="act-1")
    idea = _row(_desk_rows()[-1]["action"]); assert "it needs a code change" in line and idea["kind"] == "idea", (line, idea)
    assert json.loads(idea["buttons"]) == [["Build it", "BUILD"], ["Not now", "PARK"]] and not idea["default_action"] and not idea["expires_at"]

def test_a_taken_input_is_his_word_in_the_palace(monkeypatch, setting):
    """R17 (10 c): a TAKEN input enters the Palace as HIS word - kind owner_preference, owner_input, accepted by the owner himself, his words (never the
    model's restatement) - and the answer says where and when, with a "Take it back" button."""
    from whatifs.org import palace as PAL
    _desk_on(setting); _labels(monkeypatch, restated="the model's own words"); words = "Open every Short on the moving picture, never on a title card."
    n, line = DESK.take(words, "dashboard", ref="act-1")
    it = PAL.get(PAL.item_id(f"owner_input|{n}")); r = _desk_rows()[-1]
    assert it["kind"] == "owner_preference" and it["owner_input"] and it["status"] == "accepted" and it["summary"] == words and it["departments"] == ["D4"], it
    assert words in json.dumps(PAL.body(it["id"])) and "the model's own words" not in json.dumps(PAL.body(it["id"])) + it["summary"]
    assert line.startswith(f"Your input {n}: TAKEN - kept word for word as your standing preference for Creative") and it["id"] in line, line
    assert r["verdict"] == "TAKEN" and json.loads(_row(r["action"])["buttons"]) == [["Take it back", f"DESK UNDO {n}"]]
    assert DESK.take("Make it calmer.", "dashboard", ref="act-2")[1].endswith("PARKED - too short to keep as a standing rule.")

def test_a_taken_item_is_served(monkeypatch, setting):
    """R17 (10 c): "proposed" never reaches a brief - his item is accepted, so the writers' room's playbook holds his words from the next script."""
    from whatifs.org import palace as PAL
    _desk_on(setting); _labels(monkeypatch); words = "Every long video ends on the feeling, never on a list of facts."
    n, _l = DESK.take(words, "whatsapp", ref="wamid.S")
    pb = PAL.playbook("D4", record=False); assert PAL.item_id(f"owner_input|{n}") in pb["items"] and words in pb["text"], pb["text"]

def test_a_taken_input_can_be_taken_back(monkeypatch, setting):
    """R17 (10 d), item 150's Undo: "Take it back" retires the item by the owner's own move and the desk row says so."""
    from whatifs.org import palace as PAL
    _desk_on(setting); _labels(monkeypatch); n, _l = DESK.take("Every long video ends on the feeling, never on a list of facts.", "dashboard", ref="act-3")
    aid = _desk_rows()[-1]["action"]; NT.register("desk", on_answer=DESK._do)
    assert NT.answer(aid, f"DESK UNDO {n}").startswith("taken back ")
    assert PAL.get(PAL.item_id(f"owner_input|{n}"))["status"] == "retired" and _desk_rows()[-1]["how"].startswith("taken back ")
    assert PAL.item_id(f"owner_input|{n}") not in PAL.playbook("D4", record=False)["items"]

def test_the_never_list_parks_with_its_reason(monkeypatch, setting):
    """LAUNCH_MAX C6: an input that asks for what this channel never does is PARKED with the words that hit and the risk - no call is paid for it."""
    _desk_on(setting); calls = _labels(monkeypatch)
    for i, t in enumerate(("Let's buy 5,000 views for the next Short.", "Just re-upload the best Short every week.", "Hide the AI label, it looks cheap.")):
        assert "which this channel never does" in DESK.take(t, "dashboard", ref=f"act-n{i}")[1]
    assert calls == [] and all(r["verdict"] == "PARKED" for r in _desk_rows())
    assert DESK.never("Show more of the night sky in every Short.") is None and DESK.never("Copy that channel's video") is not None
    for wish in ("what if escape pods failed?", "do bots watch our shorts?", "copy the pacing of our own best video", "never hide the ai label",
                 "delete the long intro from our videos", "Don’t hide the AI label in the Shorts."):        # CR-5-5 (R1-128, CA5-6): the reader's five, and his phone's apostrophe
        assert DESK.never(wish) is None, (wish, DESK.never(wish))
    risks = [risk for _rx, risk in DESK.NEVER]
    for ask, k in (("Let's buy 5,000 views for the next Short.", 0), ("Do sub for sub with other channels.", 1), ("Join an engagement pod for the first hour.", 2),
                   ("Just re-upload the best Short every week.", 3), ("Delete the old videos that flopped.", 4), ("Mark the Shorts as made for kids.", 5),
                   ("Why not hide the AI label?", 6), ("Copy another channel's best script.", 7), ("Ask them to comment for a DM with the link.", 8)):
        assert (DESK.never(ask) or ("", ""))[1] == risks[k], (ask, DESK.never(ask))                         # CA5-8: each of the nine rules has its positive

def test_an_idea_seven_days_old_is_never_parked_unanswered(monkeypatch, setting):
    """Item 149 (GAP 2): his own "Build this?" card from WhatsApp had a 7-day default of PARKED - with the switch on it has no default and no expiry: 8 days
    on `expire_defaults` leaves it OPEN and the morning group "Your inputs" lists it."""
    _desk_on(setting); _wire(monkeypatch); _labels(monkeypatch, kind="other")
    monkeypatch.setattr(WA, "chat", lambda text, deep=False: ("Good idea.", "show a countdown clock in cold opens, switch COLD_OPEN_CLOCK_ON", "tweak"))
    _inbound(monkeypatch, "wamid.I1", "add a countdown clock to cold opens")
    idea = next(r for r in core.store().rows("Owner_Actions") if r["kind"] == "idea")
    assert not idea["default_action"] and not idea["expires_at"], idea
    NT.expire_defaults(core.now_utc() + dt.timedelta(days=8)); assert _row(idea["id"])["status"] == "OPEN"
    assert idea["id"] in _ids(NT.group_rows("inputs")) and "Build this?" in WA.group_text("inputs")

def test_every_input_is_answered(monkeypatch, setting):
    """After the tick no row has an empty answer unless the call failed - and then it says so: a failed call is tried at the next two ticks, then STORED;
    above DESK_MONTHLY_CAP_INR no call is made and the answer says on which day it is read (the desk's cap case of item 146)."""
    _desk_on(setting); boom = []
    def fail(text): boom.append(text); raise RuntimeError("the model did not answer")
    monkeypatch.setattr(DESK, "weigh", fail)
    n, ack = DESK.take("More of the night sky in every Short, please.", "dashboard", ref="act-f")
    assert ack == DESK.ACK.format(n=n) and _desk_rows()[-1]["verdict"] == "" and "tried again" in _desk_rows()[-1]["how"]
    DESK.tick(); assert _desk_rows()[-1]["verdict"] == ""
    DESK.tick(); r = _desk_rows()[-1]; assert len(boom) == 3 and r["verdict"] == "STORED" and r["how"] == "it could not be read; it is kept word for word", r
    core.store().append("Owner_Input", [{"input": "Warmer colours in the Shorts, please."}]); _labels(monkeypatch); DESK.tick()
    assert all(r["verdict"] for r in _desk_rows()) and _desk_rows()[-1]["channel"] == "sheet"
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "owner", "item": "claude_board_c", "provider": "anthropic", "units": 1, "inr": 41, "role": "owner_desk"}])
    calls = _labels(monkeypatch); n, ack = DESK.take("Slower music under the hook, please.", "dashboard", ref="act-c")
    assert calls == [] and _desk_rows()[-1]["verdict"] == "" and "Rs 40" in ack and "is read on 01 " in ack, ack

def test_a_question_is_answered_once(monkeypatch, setting):
    """R17 (10 b): a question typed on WhatsApp is answered by the chat - ONE reply, no acknowledgement, no desk line - and stamped briefed, so the next
    morning does not count it again."""
    _desk_on(setting); bodies = _wire(monkeypatch); _labels(monkeypatch, kind="question", department="none", raises_breakout=False)
    monkeypatch.setattr(WA, "chat", lambda text, deep=False: ("Three Shorts went out this week.", "", "feature"))
    _inbound(monkeypatch, "wamid.Q1", "how many shorts went out this week?")
    r = _desk_rows()[-1]; texts = [b["text"]["body"] for b in bodies if b.get("type") == "text"]
    assert r["verdict"] == "ANSWERED" and r["briefed"] and texts == ["Three Shorts went out this week."], (r, texts)
    assert DESK.lines() == []

def test_talk_is_not_an_input(monkeypatch, setting):
    """R17 ADDS (D): "ok thanks" is talk - the chat answers it, nothing is stored and no strong call is paid; "more wonder please" is an input."""
    _desk_on(setting); _wire(monkeypatch); calls = _labels(monkeypatch); monkeypatch.setattr(WA, "chat", lambda text, deep=False: ("Noted.", "", "feature"))
    assert DESK.talk("Ok, thanks!") and DESK.talk("good night") and not DESK.talk("ok thanks but slower") and not DESK.talk("")
    _inbound(monkeypatch, "wamid.T1", "Ok, thanks!"); assert _desk_rows() == [] and calls == []
    _inbound(monkeypatch, "wamid.T2", "more wonder please"); assert [r["verbatim"] for r in _desk_rows()] == ["more wonder please"] and calls == ["more wonder please"]

# ------------------------------------------------------------------ step 6: both screens show the same, and he sees the learning (PART 6)
from whatifs import dash as DS

def _dash_action(monkeypatch, obj):
    """One tap of the page as the Worker forwards it (the relay's encryption, as tests/test_v94b.py does it)."""
    import base64
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = base64.b64encode(bytes(range(32))).decode(); monkeypatch.setenv("WA_RELAY_KEY", key); n = os.urandom(12)
    c = AESGCM(base64.b64decode(key)).encrypt(n, json.dumps(obj).encode(), None)
    return json.dumps({"c": base64.b64encode(c).decode(), "n": base64.b64encode(n).decode()})

def test_a_dashboard_input_reaches_his_desk_and_the_ack_never_holds_his_words(monkeypatch, setting):
    """PART 6 (item 149: "my inputs taken from either"): the page's box posts to the Worker's route api/input, which forwards the verb INPUT;
    `dash.handle_action` gives his words to `desk.take` (channel "dashboard", ref = the action's id, the card it was typed under) and the job weighs them
    at once; the Dash_Acks row holds the verb and "Saved as input N" - never his words; the same delivery twice is stored once; the snapshot shows the
    input with its verdict and its answer. With the switch off INPUT is no verb of today's dashboard."""
    _desk_on(setting); calls = _labels(monkeypatch, kind="feedback")
    words = "The thumbnails feel too dark on my phone"
    tap = _dash_action(monkeypatch, {"id": "d-1", "verb": "INPUT", "text": words, "card": "A20261120", "ts": 1, "src": "dash"})
    assert DS.handle_action(tap) and DS.handle_action(tap)                                              # the second delivery is handled once
    rows = _desk_rows()
    assert [(r["verbatim"], r["channel"], r["ref"], r["card"]) for r in rows] == [(words, "dashboard", "d-1", "A20261120")] and calls == [words], rows
    acks = core.store().rows("Dash_Acks")
    assert [(a["verb"], a["ok"], a["note"]) for a in acks] == [("INPUT", "TRUE", f"Saved as input {rows[0]['n']}")] and words not in json.dumps(acks), acks
    inp = DS.build_snapshot()["inputs"]
    assert [(x["text"], x["channel"], x["verdict"]) for x in inp] == [(words, "dashboard", "PARKED")] and inp[0]["answer"], inp
    setting("TWO_SCREENS_ON", "FALSE")
    assert DS.handle_action(_dash_action(monkeypatch, {"id": "d-2", "verb": "INPUT", "text": "x", "card": "", "ts": 2, "src": "dash"})) is False
    assert len(_desk_rows()) == 1

def test_both_screens_show_the_same_and_what_ran_by_default(monkeypatch, setting):
    """PART 6: with the switch off every new field of the snapshot exists and is empty (the older page reads them: tests/test_v94b.py 39-44); with it
    on, "Decided for you" holds the open decided rows with their Undo or "Take it down" and every row his silence decided in the last 48 hours ("ran by
    default", no button left), a desk or idea row is under his inputs and never there, the eight groups are WhatsApp's groups, and the money, the
    learning and the plan carry what lands with a later batch as a plain note."""
    setting("TWO_SCREENS_ON", "FALSE"); off = DS.build_snapshot()
    assert off["alarms"] == [] and off["inputs"] == [] and off["groups"] == {g: [] for g in NT.GROUPS}, off["groups"]
    assert off["plan"]["lines"] == [] and off["learning"]["lessons"] == [] and off["money"]["whatsapp"] == {} and off["money"]["treasury"]["note"]
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch)
    post = NT.send("decided_post", "EP3 was approved by your silence and goes public at 20:30", [("Take it down", "UNPOST EP3")], expires_h=168)
    strat = NT.send("strategy", "Strategy moved one lever")
    idea = NT.send("idea", "Build this? a slower first second", [("Build it", "BUILD"), ("Not now", "PARK")])
    card = NT.send("bakeoff", "Pick the clip model", [("Pick A", "PICK A")], default="A is used", expires_h=1)
    assert NT.expire_defaults(core.now_utc() + dt.timedelta(hours=2)) == 1 and _row(card)["status"] == "DEFAULTED"
    snap = DS.build_snapshot(); dec = {c["id"]: c for c in snap["decided"]}
    assert set(dec) == {post, strat, card}, dec
    assert dec[post]["verbs"] == {"Take it down": f"ACT|{post}|0"} and dec[card]["verbs"] == {} and dec[card]["default_label"] == "ran by default: A is used", dec
    assert [x["id"] for x in snap["groups"]["inputs"]] == [idea] and card not in {c["id"] for c in snap["docket"]}
    from whatifs import manage as MG                                                                    # the next five slots inside next_slots' 21 days (3 at one a week)
    assert snap["plan"]["slots"] and [s["at"] for s in snap["plan"]["slots"]] == [s.strftime("%Y-%m-%dT%H:%M:%SZ") for s in MG.next_slots(5)]
    assert snap["money"]["whatsapp"]["src"] and "cap" in snap["money"]["whatsapp"]
    assert snap["learning"]["appetite"]["note"].endswith("It needs nothing from you.") and "batch" not in snap["learning"]["appetite"]["note"] and snap["learning"]["department_line"]["note"] and snap["plan"]["department_line"]["note"] == ""      # DASH1 P: once, under learning      # FACE2 T5 (moved): the appetite reading has landed; never a batch name

def test_no_number_without_its_source(monkeypatch, setting):
    """PART 6 (P13's lesson: never a number without its source). PLANTED: a research item with views and no `src` is left out of the snapshot and an
    error is logged; the same kind of item with its source stays."""
    from whatifs import owner_view as OV
    setting("TWO_SCREENS_ON", "TRUE"); logged = []
    monkeypatch.setattr(DS, "log", lambda msg, level="INFO": logged.append((level, msg)))
    monkeypatch.setattr(OV, "hot_topics", lambda n=5: {"topics": [{"topic": "Glass that bends", "views": 120000},
                                                                  {"topic": "Rain that falls up", "views": 90000, "src": "Trend_Brief", "date": "2026-11-19"}], "outliers": []})
    snap = DS.build_snapshot(); topics = snap["learning"]["research"]["topics"]
    assert [t["topic"] for t in topics] == ["Rain that falls up"] and "Glass that bends" not in json.dumps(snap), topics
    assert any(lv == "ERROR" and "without a source" in m for lv, m in logged), logged
    assert DS.unsourced({"plan": {"x": {"inr": 5}}, "money": {"whatsapp": {"spent": 3, "src": "Cost_Log"}}}) == [{"inr": 5}]

def test_a_planted_secret_and_a_planted_script_do_not_show(monkeypatch, setting):
    """PART 6 (dash.py's own rule: no secrets, scripts or unreleased premises; the experiment found a special's script in the docket). PLANTED: a row
    holding a key and a `special_ready` row holding its script - neither string is in the snapshot; the special shows as its plain name with its button."""
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch); key = "fal-PLANTED-0123456789abcdef"; monkeypatch.setenv("FAL_KEY", key)
    a = NT.send("budget", f"The clip test failed with {key} in the reply", [("Pick A", "PICK A")], default="A is used", expires_h=48)
    b = NT.send("special_ready", "Script: GRIMM: the jar opens at midnight and the moon falls in", [("Approve", "APPROVE S1")],
                default="posted after 72 hours when its checks passed", expires_h=72)
    assert key in _row(a)["text"] and "GRIMM: the jar opens" in _row(b)["text"]                          # the rows hold them: the dashboard must not show them
    snap = DS.build_snapshot(); text = json.dumps(snap)
    assert key not in text and "GRIMM: the jar opens" not in text, text[:400]
    docket = {c["id"]: c for c in snap["docket"]}
    assert docket[b]["title"] == DS.SPECIAL_LINE.format(what="special")[:90] and list(docket[b]["verbs"]) == ["Approve"] and "***" in docket[a]["why"]

def test_the_card_of_a_short_says_short_and_approve(monkeypatch, setting):
    """Item 596 (7 Dec, "I don't have any card on dashboard"): the card of a Short that waits for him named neither the Short nor his Approve - it read
    "A special is ready: the text is in WhatsApp and your e-mail." (no WhatsApp on his number). PLANTED: the Short's card as specials._await_review
    sends it - the row's first words on both the docket and Needs you say "Your new Short waits for your Approve.", its two taps stay, its script never shows."""
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch)
    c = NT.send("special_ready", "New short ready for your review (nothing is posted yet). Watch: https://drive.google.com/file/d/F1/view  Script: GRIMM: the jar opens",
                [("Approve", "SPECIAL APPROVE SH1"), ("Remake", "SPECIAL REMAKE short")], tier="now", urgent=True, episode="SH1",
                default="posted after 72 hours when its checks passed", expires_h=72, dedupe_key="special|SH1")
    snap = DS.build_snapshot(); card = next(x for x in DS._optional_list(True) if x["id"] == c)      # G2 (22 Dec 2026): it posts itself, so its taps are on its own row (CARDS 6), not in "Needs you"
    assert card["text"].startswith("Your new Short waits for your Approve.") and list(card["verbs"]) == ["Approve", "Remake"], card
    assert c in json.dumps(snap) and c not in [x["id"] for x in snap["docket"]]
    setting("CARDS_RULE_ON", "FALSE"); old = DS.build_snapshot(); was = next(x for x in old["docket"] if x["id"] == c)      # the older road: both lists, the same first words
    assert was["title"].startswith("Your new Short waits for your Approve.") and list(was["verbs"]) == ["Approve", "Remake"], was
    assert next(x for x in old["groups"]["needs"] if x["id"] == c)["text"].startswith("Your new Short waits for your Approve.") and "GRIMM: the jar opens" not in json.dumps(old)
    assert "GRIMM: the jar opens" not in json.dumps(snap) and card["links"] == []

# ------------------------------------------------------------------ FINISHED BY FABLE: the corrections of the finishing pass (steps 0 to 3)
def test_a_paused_tick_retries_an_alarm(monkeypatch, setting):
    """R17 (5 a) with (11 d): through a pause an alarm WhatsApp did not take is pushed again at the paused tick. FOUND AT THE FINISH: `manage.tick` held
    a local import of notify as NT further down, which made NT a local name of the whole function - the paused branch's `NT.alarm_retry()` raised
    inside its own try and the retry never ran in a pause (the fault step 2b took out of `preview.decide`)."""
    from whatifs import manage as MG
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch); got = iter(["", "wamid.P2"])
    monkeypatch.setattr(WA, "_post", lambda body, kind="reply", now=None: next(got) if kind == "alarm" else "wamid.other")
    aid = NT.send("policy", "Paused for 7 days (policy watch)", dedupe_key="policy|planted")
    assert not _row(aid)["delivered_at"] and _alarms_told() == []                                           # the firing's own push was not taken
    setting("PAUSED", "TRUE"); assert MG.tick() == {"action": "paused"}
    assert [(x["action_id"], x["wamid"]) for x in _alarms_told()] == [(aid, "wamid.P2")] and _row(aid)["delivered_at"]

def test_two_budget_thresholds_on_one_day_are_two_rows(monkeypatch, setting):
    """R17 (4) for row 4 of PART 2's table (step 2b's design question; R1-41 (2)): "Budget: 70%" and "Budget: 90%" crossed by two calls on ONE India
    day are two rows - the inform rule's dated key swallowed the second. The key is the threshold and the month; the rule's expiry still closes each."""
    from whatifs import costguard as CG, governor as G
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch); share = [0.75]
    monkeypatch.setattr(CG, "month_spend", lambda: G.cap_inr() * share[0])
    assert CG.spend_monitor() == [70]
    share[0] = 0.95; assert CG.spend_monitor() == [90]
    rows = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "budget_pct"]; mk = core.now_utc().strftime("%Y-%m")
    assert [r["dedupe_key"] for r in rows] == [f"budget_pct|70|{mk}", f"budget_pct|90|{mk}"] and "90%" in rows[1]["text"], [(r["dedupe_key"], r["text"][:40]) for r in rows]
    assert all(r["expires_at"] and r["status"] == "OPEN" for r in rows)

def test_every_decision_has_a_plain_name():
    """PART 4 ("title the kind's plain name"; item 149: simple for a layman): every kind that can stand under "Needs you" or as an alarm has a plain
    name of its own within WhatsApp's 24 characters - never the code's word ("Floor eye", "Hd blocked", "Ypp tier"); a kind outside the table keeps
    its own word with spaces."""
    asked = [k for k, (c, _g) in NT.KINDS.items() if c in (NT.ALARM, NT.HOLD, NT.CARD)]
    # the open rows, 23 Dec 2026: row 8 brings drive_full, row 11 film_changed, row 12 fact_wrong, row 13 sheet_full, row 17 backup_bad (CARD, needs), row 9 takes owed_money away: 83 -> 87; the reader of pull request 63: + repair_waiting and api_audit_wait (CARD, his) 87 -> 89, pins moved by design
    # the years, 24 Dec 2026 (BUILD_LIST rows 25 to 29): + push_end, judge_small, month_card, posting_rest and half_year (CARD) 90 -> 95, and plan_turn (an INFORM line with a name); + money_cell (CARD) 95 -> 96; + post_film (CARD, row B22) 96 -> 97; 26 Dec 2026: + hit_lead, studio_week (job 65) and paused_bad (CARD) 97 -> 100; + end_screen (CARD, 26 Dec 2026) 100 -> 101; + cover_swap (clickrules: the second cover of a long film) 101 -> 102; + copyright_claim (27 Dec 2026) 102 -> 103
    # + phone_lost (27 Dec 2026, gap2 joined with gap0): 103 -> 104; + longcold_phone (L239, joined the same day): 105; + viewer_distress (27 Dec, viewers are answered): 106
    # + meta_key_renewal (CARD, 28 Dec 2026: a Meta publishing key that stops working or ends): 107
    assert len(asked) == 107 and "input_unread" in asked and set(NT.NAMES) == set(asked) | {"channel_text", "cold_start", "judge_void", "plan_turn", "scene_wait"}, sorted(set(asked) ^ set(NT.NAMES))      # T11/T12 of job 26: + door_private (HOLD) 80 -> 81, P1 follow-up: + owed_money (CARD, money) 81 -> 82, P1 B: + google_proof (CARD, money) 82 -> 83, 22 Dec 2026: + wa_currency (CARD) 83 -> 84, and judge_void (an INFORM line with a plain name of its own, as cold_start), pins moved by design      # 21E (Duet E1-2; DASH1 0015 took "lapsed" out of the table): cold_start (UPDATE 1 U5) is an INFORM row with a plain name of its own      # the join: + shorts_kept (the MEND list's card: Shorts are being kept), 71 -> 72; U1b finding 4: 49 -> 50; DRAWN-b L3 look_hold: 50 -> 51 (re-counted on the U1 stack, RB-U1-d)      # RB-U2-V4c: V4c adds audit_p0 (HOLD, step 13) and feature_b (CARD, step 16): 51 -> 53 (a pin moved BY DESIGN; V4c on its own base: 48 -> 50)      # RB-U3-DRIFT-1: DRIFT adds watch_blind (CARD, the outside check that could not look twice): 53 -> 54 (a pin moved BY DESIGN; DRIFT on its own base: 49 -> 50)      # RB-U3-DRIFT-2: DRIFT-2 adds text_model_new and model_preview_only (both CARD): 54 -> 56 (a pin moved BY DESIGN; DRIFT-2 on its own base: 50 -> 52)      # RB-U3-DRIFT-3: DRIFT-3 adds text_model_price (CARD): 56 -> 57 (a pin moved BY DESIGN; DRIFT-3 on its own base: 52 -> 53)      # RB-U3-DRIFT-6: DRIFT-5 adds text_model_switch, text_model_back, model_rerouted and DRIFT-6 adds api_drift, search_lost (all CARD): 57 -> 62 (a pin moved BY DESIGN; DRIFT-6 on its own base: 53 -> 58)      # RB-U3-DRIFT-7: DRIFT-7 adds yt_quota (CARD): 62 -> 63 (a pin moved BY DESIGN; DRIFT-7 on its own base: 58 -> 59)      # RB-U3-DRIFT-8: DRIFT-8 adds google_testing and token_undated (CARD): 63 -> 65 (a pin moved BY DESIGN; DRIFT-8 on its own base: 59 -> 61)      # RB-U3-DRIFT-9: DRIFT-9 adds voice_gone and clip_family_new (CARD): 65 -> 67 (a pin moved BY DESIGN; DRIFT-9 on its own base: 61 -> 63)      # RB-U3-DRIFT-10: DRIFT-10 adds google_signin_dead (CARD, a Google sign-in that stopped): 67 -> 68 (a pin moved BY DESIGN; DRIFT-10 on its own base: 63 -> 64)      # RB-B10I-3: B10 step 11 adds duty (CARD, a dated duty of his, in WAITS - whatifs/org/duties.py): 68 -> 69 (a pin moved BY DESIGN; B10 on its own base: 68 -> 69)      # JOB 4B F3: short_title 69 -> 70; F4: voice_trial 70 -> 71      # tools V5: voice_budget (CARD, the budget card of the new voice and sound): the tools join 72 -> 73 (a pin moved BY DESIGN; on its own base 71 -> 72)      # TOOLS I2 (item 630, AMENDMENT 1): build_wait (CARD, a build that waits for the 1st): the tools join 73 -> 74 (a pin moved BY DESIGN; on its own base 71 -> 72)      # ROLES B5 (item 639): push (CARD, the push's one card): the tools join 74 -> 75 (a pin moved BY DESIGN; on its own base 71 -> 72)      # JOB 19 (1): + recharge (CARD, a provider says its balance ran out): 75 -> 76 (a pin moved BY DESIGN; Duet's 847c53e on its base: 72 -> 73)      # TOOLS JOIN PART B (the join): R's recharge AND M's budget (the tools join part B h2: the one plain line while a tool waits for money) both: 76 -> 77 (a pin moved BY DESIGN at the join; each on its own base 75 -> 76)      # REST W4: + old_private (78), a pin moved by design      # T27b of job 26: + credit_pays (80), a pin moved by design; JOB 34A A1 (the desk's ruling: his ONE tap): the second tap's kind credit_pays is gone 82 -> 81; STAGE 1 ruling 9 (a): + google_credit (CARD, money: his one claim tap of the Ultra credit) 81 -> 82, a pin moved by design; group 2b (23 Dec): the kinds of both sides together, 86 of group 2 + backup_bad, drive_full, fact_wrong, film_changed, sheet_full - owed_money = 90
    for k in asked:
        n = NT.name(k); assert n == NT.NAMES[k] and 3 < len(n) <= 24 and "_" not in n and n[0].isupper(), (k, n)
    assert NT.name("floor_eye") == "Watch before it posts" and NT.name("hd_blocked") == "Video kept private" and NT.name("ypp_tier") == "Apply for monetisation"
    assert NT.name("pick_ack") == "Pick ack" and NT.name("zz_never_registered") == "Zz never registered" and len(NT.name("x" * 40)) == 24

def test_a_groups_buttons_are_whole_words(monkeypatch, setting):
    """S4 (a reply button holds 20 characters): the three buttons under a group are whole labels - "Research & observations" (23) is "Research" on a
    button, never "Research & observatio"."""
    from whatifs import charts as CH
    setting("TWO_SCREENS_ON", "TRUE"); bodies = _wire(monkeypatch); _window(True)
    monkeypatch.setattr(CH, "money_chart", lambda view, path=None: None); monkeypatch.setattr(CH, "numbers_chart", lambda view, path=None: None)
    titles = {}
    for g in NT.GROUPS:
        WA.send_group(g); titles[g] = [b["reply"]["title"] for b in bodies[-1]["interactive"]["action"]["buttons"]]
    whole = {t for _g, t in WA.MENU_GROUPS} | {"Menu", "Research", "Open the list", "Undo or take down"}
    assert titles["learned"][:2] == ["Menu", "Research"] and all(t in whole for ts in titles.values() for t in ts), titles

def test_with_the_switch_off_mail_is_the_call_of_today(monkeypatch, setting):
    """PART 2: TWO_SCREENS_ON FALSE = `PUB.email(subject, html, kind=level)`, word for word - the level reaches the mail, the mail's own answer comes
    back and no row is written."""
    from whatifs import publish as PUB
    setting("TWO_SCREENS_ON", "FALSE"); got = []
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": got.append((subj, html, kind)) or "the mail's own answer")
    assert NT.mail("scheduled", "Video scheduled", "<p>x</p>", level="info", episode="EP1", dedupe_key="scheduled|EP1") == "the mail's own answer"
    assert got == [("Video scheduled", "<p>x</p>", "info")] and core.store().rows("Owner_Actions") == []

def test_a_tap_on_a_mails_button_reaches_what_its_link_reached(monkeypatch, setting):
    """PART 2: a row made from a mail carries the mail's own links as buttons (rows 27, 32, 34 and 35 of the table). His tap on one must reach the
    function the link reaches - `notify.answer` hands PICK, APPROVE DRAFT, REJECT DRAFT and APPROVE SHEET to `preview.decide`; a verb it does not
    know would be recorded and change nothing."""
    from whatifs import preview as PV
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch); seen = []
    monkeypatch.setattr(PV, "decide", lambda title: seen.append(title) or "done")
    cases = (("title_pick", [("Keep A", "PICK EPT1 A"), ("Pick B", "PICK EPT1 B")], "PICK EPT1 B"),
             ("script_preview", [("Approve", "APPROVE DRAFT209911270900"), ("Reject", "REJECT DRAFT209911270900")], "REJECT DRAFT209911270900"),
             ("sheets_review", [("Approve VALE", "APPROVE SHEET VALE")], "APPROVE SHEET VALE"))
    for kind, btns, verb in cases:
        aid = NT.mail(kind, "Planted", "<p>x</p>", buttons=btns, default="planted", expires_h=24, dedupe_key=f"tap|{kind}")
        assert verb in [v for _l, v in json.loads(_row(aid)["buttons"])] and NT.answer(aid, verb) == "done" and _row(aid)["status"] == "ANSWERED", kind
    assert seen == [c[2] for c in cases], seen

def test_a_mails_row_keeps_the_address_he_must_open(monkeypatch, setting):
    """R1-52 (4), inside PART 2 (item 149: the screens are the road, the mail only the copy): a row made from a mail writes out the address of a link he
    must follow, as the memo writes one in a row ("<words>: <address>") - only https, never an address with a query or a fragment (a one-tap or signed
    link), never in a row whose button already is the road, never doubled when the link's words are the address, and the cut at 1,500 characters
    never leaves half of one. With the switch off nothing changes."""
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch)
    a = NT.mail("topup", "Top-up reminder", "<ul><li><b>fal.ai</b>: about 3 days left. <a href='https://fal.ai/dashboard/billing'>Top up here</a>, then add the amount.</li></ul>", dedupe_key="topup|L1")
    assert "Top up here: https://fal.ai/dashboard/billing, then add the amount." in _row(a)["text"], _row(a)["text"]
    b = NT.mail("live", "We're live", "<p>Your first video is live: <a href='https://youtu.be/abc123'>https://youtu.be/abc123</a></p>", dedupe_key="live|L2")
    assert _row(b)["text"].count("https://youtu.be/abc123") == 1
    c = NT.mail("headroom", "Planted", "<p><a href='https://github.com/me/re/issues/new?title=MERGE%20%237'>Merge it</a> or <a href='http://example.com/x'>read</a> or <a href='https://example.com/p#frag'>jump</a></p>", dedupe_key="headroom|L3")
    assert "http" not in _row(c)["text"] and "Merge it or read or jump" in _row(c)["text"], _row(c)["text"]
    d = NT.mail("build_ready", "Change ready to merge: #7", "<p><a href='https://github.com/me/re/pull/7'>Review it on GitHub first</a></p>", buttons=[("Merge", "MERGE #7"), ("Reject", "REJECT #7")],
                default="it waits", expires_h=168, dedupe_key="build|L4")
    assert "https://" not in _row(d)["text"]                                                              # the buttons are the road
    long = "<p>" + "x" * 1440 + " <a href='https://studio.youtube.com/video/vidLINK0001/edit'>open in Studio</a> and more words after it</p>"
    e = NT.mail("cost_check", "Planted", long, dedupe_key="cost_check|L5")
    assert "http" not in _row(e)["text"] and _row(e)["text"].endswith("open in Studio:") and len(_row(e)["text"]) <= 1500, _row(e)["text"][-80:]
    k = NT.mail("uploads_private", "A video is stuck on Private", "<p>Episode EP1 (<a href='https://studio.youtube.com/video/vid1/edit'>open in Studio</a>) did not become public.</p>", dedupe_key="uploads_private|L6")
    assert "(open in Studio: https://studio.youtube.com/video/vid1/edit) did not become public." in _row(k)["text"]      # an alarm's row: its only button is "Seen"
    setting("TWO_SCREENS_ON", "FALSE")
    assert NT.mail("topup", "Top-up reminder", "<a href='https://fal.ai/dashboard/billing'>Top up here</a>") is True and len(core.store().rows("Owner_Actions")) == 6

def test_a_groups_line_never_holds_half_an_address(monkeypatch, setting):
    """R1-55 (CA-7b; bound (d) of R1-52 (4)): a group's line is a row cut at 300 characters - an address is whole in it or not in it; a row without an
    address is cut exactly as before, byte for byte."""
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch)
    two = "<p>" + "a" * 200 + " <a href='https://fal.ai/dashboard/billing'>Top up here</a> and " + "b" * 4 + " <a href='https://platform.claude.com/settings/billing'>Top up here</a> then more</p>"
    NT.mail("topup", "Top-up reminder", two, dedupe_key="topup|G1"); plain = "c" * 400; NT.send("budget_pct", plain, dedupe_key="budget_pct|G2")
    lines = WA.group_text("money", cut=None).splitlines()
    top = next(l for l in lines if "Top-up reminder" in l); flat = next(l for l in lines if l.startswith("- ccc"))
    assert top.count("https://") == 1 and "https://fal.ai/dashboard/billing" in top and top.endswith("Top up here:") and len(top) <= 302, top
    assert flat == "- " + plain[:300]
    assert NT.whole("x" * 10, 4) == "xxxx" and NT.whole("go https://a.b/c now", 16) == "go https://a.b/c"
    assert NT.whole("go https://a.b/c now", 12) == "go" and NT.whole("go https://a.b/c now", 8) == "go" and NT.whole("short", 300) == "short"
    import re
    NT.send("topup", "Top-up reminder. " + "g" * 70 + " Top up here: https://fal.ai/dashboard/billing then add it.", dedupe_key="topup|G3")
    h = DG.head()                                                                     # the morning head: its top-up lines are cut at 120
    assert all(u in ("https://fal.ai/dashboard/billing", "https://platform.claude.com/settings/billing") for u in re.findall(r"https://[^\s,]+", h)), h
    bodies = _wire(monkeypatch); _window(False)
    WA.send_open("Alarm", "x" * 680 + " https://studio.youtube.com/video/vid9/edit", "OPEN|alarm|G4"); WA.send_open("Alarm", "y" * 800, "OPEN|alarm|G5")
    said = [b["template"]["components"][0]["parameters"][1]["text"] for b in bodies[-2:]]
    assert said == ["x" * 680, "y" * 700], [s[-60:] for s in said]                    # an address whole or not there; a text without one cut as before

def test_two_sheets_offers_on_one_day_are_two_cards(monkeypatch, setting):
    """R1-52 (5) (rows 34 and 35 of PART 2's table): masters and expression sheets are two offers, and `masters` makes at most `limit` portraits a call,
    so two masters offers can fall on ONE India day. With one key the later card returned the first and he never saw its buttons; the key says what
    is offered - the masters with the characters made."""
    from whatifs import sheets as SH
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch)
    _r34(monkeypatch, setting); _r35(monkeypatch, setting)
    monkeypatch.setattr(SH, "masters_plan", lambda: [{"character": "GRIMM", "expression": "master", "prompt": "p", "hash": "hCA8g"}]); assert SH.masters()["made"] == 1
    rows = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "sheets_review"]; day = NT._india_day()
    assert [r["dedupe_key"] for r in rows] == [f"sheets|masters|VALE|{day}", f"sheets|expressions|{day}", f"sheets|masters|GRIMM|{day}"], [(r["dedupe_key"], r["buttons"]) for r in rows]
    assert [json.loads(r["buttons"]) for r in rows] == [[["Approve VALE", "APPROVE SHEET VALE"]], [["Approve SET", "APPROVE SHEET SET"]], [["Approve GRIMM", "APPROVE SHEET GRIMM"]]]

# ------------------------------------------------------------------ step 8a: NEVER HELD BY HIS ABSENCE (PART 7; R22 (2), (2 b), (2 c)) - the special is step 8b's
from whatifs import contract as CON, launch as LAU, publish as PUB8
from whatifs.org import floor as FL8

def _ep8(monkeypatch, setting, ep="EP8", hours=26.0, status="AWAITING_APPROVAL", **cols):
    """A long video waiting for his approval, its slot `hours` ahead; uploads open; every yt_schedule recorded."""
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch); monkeypatch.setattr(LAU, "uploads_open", lambda: True)
    sched = []; monkeypatch.setattr(PUB8, "yt_schedule", lambda vid, at: sched.append((vid, at)) or True)
    slot = (core.now_utc() + dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:00Z")
    core.store().append("Episodes", [dict({"episode_id": ep, "status": status, "yt_id": "yt" + ep, "slot_et": slot, "title": "Title " + ep}, **cols)])
    return slot, sched

def _epi(ep): return next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep)
def _kind(k, ep=None): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == k and (ep is None or r.get("episode_id") == ep)]
def _later(h): return core.now_utc() + dt.timedelta(hours=h)

def test_silence_is_asked_twelve_hours_before(monkeypatch, setting):
    """R22 (2), (2 b): his silence is taken SILENCE_LEAD_H (12) hours before the slot, never 1.5 - a tick can be 11 hours late (measured 19 Nov 2026).
    With the switch off `floor.eye_hours` keeps its literal (V1c's own test pins 20, 8.5, 1.0): the close of F1 of V1c's audit for the shipped state."""
    slot, _s = _ep8(monkeypatch, setting)
    CON.await_approval("EP8", "ytEP8", slot, "'Title EP8'.")
    r = _kind("creative_review")[0]; h = (core.parse_iso(r["expires_at"]) - core.parse_iso(r["created"])).total_seconds() / 3600
    assert abs(h - 14) < 0.05 and r["default_action"] == "approved by your silence" and "approved by your silence from" in r["text"] and "Take it down" in r["text"]
    assert abs(FL8.eye_hours(slot) - 14) < 0.05
    setting("SILENCE_LEAD_H", "3"); slot9, _s9 = _ep8(monkeypatch, setting, ep="EP9"); CON.await_approval("EP9", "ytEP9", slot9, "s")
    assert abs(FL8.eye_hours(slot9) - 20) < 0.05                                                     # the floor's card: its own cap (VIEW_FLOOR_EYE_WAIT_H 20)
    x = _kind("creative_review", "EP9")[0]
    assert abs((core.parse_iso(x["expires_at"]) - core.parse_iso(x["created"])).total_seconds() / 3600 - 23) < 0.05
    setting("TWO_SCREENS_ON", "FALSE"); s10 = (core.now_utc() + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    assert abs(FL8.eye_hours(slot) - 20) < 0.05 and abs(FL8.eye_hours(s10) - 8.5) < 0.05             # R22 (2 b): F1's own clause - the literal stands with the switch off

def _decided(ep): return _kind("decided_post", ep)

@pytest.mark.parametrize("card", ["creative_review", "floor_eye"])
def test_a_tick_eleven_hours_late_keeps_the_slot(card, monkeypatch, setting):
    """R22 (2): the card expired and no tick came for 11 hours - the video is still SCHEDULED for its OWN slot (yt_schedule called with it), and one
    `decided_post` row says so with the Studio link and "Take it down" - for the review card and for the floor's card alike (one road, R17 (7 b))."""
    slot, sched = _ep8(monkeypatch, setting)
    if card == "creative_review": CON.await_approval("EP8", "ytEP8", slot, "s")
    else: CON.await_approval("EP8", "ytEP8", slot, "s", kind="floor_eye", default="goes public by itself", expires_h=FL8.eye_hours(slot))
    NT.expire_defaults(now=_later(14 + 11))
    assert _epi("EP8")["status"] == "SCHEDULED" and _epi("EP8")["slot_et"] == slot and sched == [("ytEP8", slot)]
    d = _decided("EP8"); assert len(d) == 1 and "approved by your silence and goes public at" in d[0]["text"] and "studio.youtube.com/video/ytEP8/edit" in d[0]["text"]
    assert json.loads(d[0]["buttons"]) == [["Take it down", "UNPOST EP8"]] and d[0]["expires_at"]

def test_a_moved_slot_is_told(monkeypatch, setting):
    """R22 (2): the first tick came 12 hours after the expiry, when its own slot had passed: SCHEDULED for the next free slot, and the row holds both slots."""
    slot, sched = _ep8(monkeypatch, setting)
    CON.await_approval("EP8", "ytEP8", slot, "s")
    late = _later(14 + 12); monkeypatch.setattr(CON, "now_utc", lambda: late)
    NT.expire_defaults(now=late)
    e = _epi("EP8"); assert e["status"] == "SCHEDULED" and e["slot_et"] != slot and sched == [("ytEP8", e["slot_et"])]
    t = _decided("EP8")[0]["text"]; assert "had passed" in t and CON._ist(slot) in t and CON._ist(e["slot_et"]) in t, t

def _ledger(ep, feature, status):
    core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": ep, "stage": "final", "feature": feature, "status": status, "evidence": "planted", "promise": "p"}])

@pytest.mark.parametrize("case", ["ai_label", "floor_hold", "kids", "uploads_closed", "slop"])
def test_a_planted_failing_check_still_holds_after_the_expiry(case, monkeypatch, setting):
    """PART 7, A DEFAULT NEVER SKIPS A CHECK (the planted test of the brief): a failed final-gate row, an open floor hold, the made-for-kids cell, closed
    uploads, an open hold of the slop check - after the expiry the video is still AWAITING_APPROVAL, nothing was scheduled and the `silence|` row says why."""
    slot, sched = _ep8(monkeypatch, setting, kids_check=(core.iso() + " True") if case == "kids" else "")
    if case == "ai_label": _ledger("EP8", "ai_label", "FAIL")
    if case == "floor_hold": NT.send("floor_hold", "held by the floor", [("Publish anyway", "CONTRACT WAIVE EP8 viewer_floor")], episode="EP8", dedupe_key="floor|EP8|hold")
    if case == "slop": NT.send("contract_hold", "EP8 is HELD at the final check: slop_guard", [("Fix", "CONTRACT FIX EP8 final")], episode="EP8", dedupe_key="contract|EP8|final")
    if case == "uploads_closed": monkeypatch.setattr(LAU, "uploads_open", lambda: False)
    CON.await_approval("EP8", "ytEP8", slot, "s"); NT.expire_defaults(now=_later(25))
    assert _epi("EP8")["status"] == "AWAITING_APPROVAL" and sched == [] and not _decided("EP8")
    h = [r for r in _kind("contract_hold", "EP8") if r["dedupe_key"] == "silence|EP8"]
    assert len(h) == 1 and "was not approved by your silence" in h[0]["text"] and "It stays private." in h[0]["text"]
    assert [b[1] for b in json.loads(h[0]["buttons"])] == ["APPROVE EP8", "HOLDREVIEW EP8"] and not h[0]["expires_at"]

def test_a_clean_video_goes_public_on_its_slot_by_silence(monkeypatch, setting):
    """PART 7: a clean video he never answered is approved by his silence (the function his tap calls) and goes public on its own slot; a ledger with a
    PASS, a WAIVED and an older FAIL whose newest row passes is clean (the newest row a feature, as `run` judged it)."""
    slot, sched = _ep8(monkeypatch, setting)
    _ledger("EP8", "titles", "PASS"); _ledger("EP8", "aliveness", "WAIVED"); _ledger("EP8", "chapters", "FAIL"); _ledger("EP8", "chapters", "PASS")
    assert CON.clear_to_post("EP8") == (True, "every check passed")
    CON.await_approval("EP8", "ytEP8", slot, "s"); NT.expire_defaults(now=_later(15))
    assert _epi("EP8")["status"] == "SCHEDULED" and sched == [("ytEP8", slot)] and len(_decided("EP8")) == 1

def test_his_hold_tap_still_holds(monkeypatch, setting):
    """PART 7: his Hold before the expiry - the video stays HELD_BY_OWNER, no default runs on the answered card, the sweep never approves it."""
    slot, sched = _ep8(monkeypatch, setting)
    CON.await_approval("EP8", "ytEP8", slot, "s"); r = _kind("creative_review")[0]
    NT.answer(r["id"], "HOLDREVIEW EP8"); NT.expire_defaults(now=_later(25)); assert CON.review_sweep() == 0
    assert _epi("EP8")["status"] == "HELD_BY_OWNER" and sched == [] and not _decided("EP8")

def test_silence_tries_again_when_the_reason_is_gone(monkeypatch, setting):
    """R17 (7 a): uploads closed at the expiry and open two ticks later = scheduled at the next sweep, and the `silence|` row is closed "cleared" (one
    road); a failed ledger row = never, at any sweep."""
    slot, sched = _ep8(monkeypatch, setting); monkeypatch.setattr(LAU, "uploads_open", lambda: False)
    CON.await_approval("EP8", "ytEP8", slot, "s"); NT.expire_defaults(now=_later(15))
    assert _epi("EP8")["status"] == "AWAITING_APPROVAL" and CON.review_sweep() == 0
    monkeypatch.setattr(LAU, "uploads_open", lambda: True); assert CON.review_sweep() == 1
    assert _epi("EP8")["status"] == "SCHEDULED" and sched == [("ytEP8", slot)]
    h = [r for r in _kind("contract_hold", "EP8") if r["dedupe_key"] == "silence|EP8"][0]; assert h["status"] == "ANSWERED" and h["answer"] == "cleared"
    slot2, _s2 = _ep8(monkeypatch, setting, ep="EP9"); _ledger("EP9", "ai_label", "FAIL")
    CON.await_approval("EP9", "ytEP9", slot2, "s"); NT.expire_defaults(now=_later(15))
    for _ in range(3): CON.review_sweep()
    assert _epi("EP9")["status"] == "AWAITING_APPROVAL"

def test_the_floors_card_takes_the_same_road(monkeypatch, setting):
    """R17 (7 b): a `floor_eye` default goes through `approve_by_silence` - a film the floor could not judge also leaves a `decided_post` row with
    "Take it down"; and a held reason keeps it private (the floor's `eye_sweep` is its retry, as before)."""
    slot, sched = _ep8(monkeypatch, setting); _ledger("EP8", "ai_label", "FAIL")
    CON.await_approval("EP8", "ytEP8", slot, "s", kind="floor_eye", default="goes public by itself", expires_h=FL8.eye_hours(slot))
    NT.expire_defaults(now=_later(15)); assert _epi("EP8")["status"] == "AWAITING_APPROVAL" and FL8.eye_sweep() == 0
    core.store().update("Feature_Ledger", "episode_id", "EP8", {"status": "PASS"}); assert FL8.eye_sweep() == 1
    assert _epi("EP8")["status"] == "SCHEDULED" and [b[1] for b in json.loads(_decided("EP8")[0]["buttons"])] == ["UNPOST EP8"]

def test_undo_is_private_never_gone(monkeypatch, setting):
    """PART 7, UNDO NEVER DELETES (R17 ADDS (B)): his "Take it down" from the dashboard (verb UNPOST|<ep>) makes the video private and HELD_BY_OWNER
    through his Hold's own function; the function never deletes or uploads, and the video keeps its id. (Step 9a adds the stand-in's read-back.)"""
    import inspect
    tree = ast.parse(inspect.getsource(CON.unpost))
    assert not {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)} & {"yt_delete", "yt_upload"}
    slot, _s = _ep8(monkeypatch, setting, status="SCHEDULED"); priv = []; real = PUB8.yt_set_privacy
    monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: priv.append((vid, p)) or True)
    ok, note = DS.route("UNPOST|EP8")
    assert ok and "is private again. Nothing was deleted." in note and priv == [("ytEP8", "private")]
    assert _epi("EP8")["status"] == "HELD_BY_OWNER" and _epi("EP8")["yt_id"] == "ytEP8"
    monkeypatch.setattr(PUB8, "yt_set_privacy", real)                       # step 9a (R18 (2)): the stand-in keeps the privacy now - its read-back is real
    vid = PUB8.yt_upload("x/EP10.mp4", "Title EP10", "d", [], now=core.now_utc())
    core.store().append("Episodes", [{"episode_id": "EP10", "status": "SCHEDULED", "yt_id": vid, "slot_et": slot, "title": "Title EP10"}])
    assert PUB8.yt_read(vid)["privacy"] == "public" and DS.route("UNPOST|EP10")[0]
    assert PUB8.yt_read(vid)["privacy"] == "private" and _epi("EP10")["yt_id"] == vid and _epi("EP10")["status"] == "HELD_BY_OWNER"
    setting("TWO_SCREENS_ON", "FALSE"); assert DS.route("UNPOST|EP8") == (False, "That action is not allowed.")

def _rehearse_to_line_56(monkeypatch, setting, tmp_path):
    """F-REH-2: the rehearsal's own opening (tools/rehearsal.py: setup, voices, the two opening ticks, the ladder skip) run in this test's store up to
    its line 56 (the first Premise_Bench row) - reaching it means line 55 held - with its two settings as the rehearsal runs them (the older tests
    run without both) and the digest's clock at 10:00 India time, planted as `test_a_pause_does_not_silence_him` plants it."""
    from tools import rehearsal as RH
    class Line56(Exception): pass
    real = core.LocalStore.append
    def append(self, tab, rows, *a, **k):
        if tab == "Premise_Bench" and rows and rows[0].get("bench_id") == "BREH0": raise Line56()
        return real(self, tab, rows, *a, **k)
    monkeypatch.setattr(core.LocalStore, "append", append); monkeypatch.setenv("WI_WORK", str(tmp_path / "rh"))
    setting("TWO_SCREENS_ON", "TRUE"); setting("LADDER_ON", "TRUE"); setting("SCENE_FELT_OK", "FALSE")      # the rehearsal begins on a new Sheet: locked until its owner felt a scene
    D = dt.datetime(2026, 11, 20, 4, 30, tzinfo=dt.timezone.utc)                                         # Fri 20 Nov, 10:00 India time: the morning message is due
    monkeypatch.setattr(DG, "now_utc", lambda: D)
    return RH, Line56

def test_the_ladder_skip_lets_the_morning_message_pass(monkeypatch, setting, tmp_path):
    """F-REH-2 (R1-136; the code reader's CR-REH-3): after 09:00 IST the rehearsal's second opening tick pushes the morning message and bills it
    (item "whatsapp", episode "owner", role "morning") - the overhead of a clock push, not a video's money: the ladder skip (line 55) holds."""
    RH, Line56 = _rehearse_to_line_56(monkeypatch, setting, tmp_path)
    with pytest.raises(Line56): RH.run()
    assert [(r.get("item"), r.get("episode_id"), r.get("role")) for r in core.store().rows("Cost_Log")] == [("whatsapp", "owner", "morning")]

def test_the_ladder_skip_is_red_on_an_alarm_of_the_opening_ticks(monkeypatch, setting, tmp_path):
    """F-REH-2 (R1-136; the code reader's CR-REH-1): only the two clock pushes (role "morning" or "needs") pass the ladder skip. An alarm WhatsApp took
    in the opening ticks bills the same item and episode with role "alarm" - on a fresh install that is a false alarm to him: red at line 55."""
    RH, Line56 = _rehearse_to_line_56(monkeypatch, setting, tmp_path)
    real, told = DG.tick, []
    def tick(now=None):
        if not told: told.append(WA._bill({"type": "template"}, "alarm"))                                # the row an alarm's push writes (wa._bill: role = its kind)
        return real(now)
    monkeypatch.setattr(DG, "tick", tick)
    with pytest.raises(AssertionError) as e: RH.run()
    tb = e.value.__traceback__
    while tb.tb_next: tb = tb.tb_next
    assert told and tb.tb_frame.f_code.co_filename.endswith("rehearsal.py") and "a long video started without a promoted Short" in str(e.value) and "'alarm'" in str(e.value), str(e.value)[:600]


# ---------------- step 8b (PART 7, THE SPECIAL; R18 (7 c)): a special is posted by his silence only with its check on record
def _sp_card(monkeypatch, setting, checks):
    """A special made and waiting (tab Specials, `checks` as given) and its card, with the switch on."""
    from whatifs import specials as SP, launch as LA, publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setattr(PUB, "drive_upload", lambda path, name, public=False: ("f8b", "u8b")); monkeypatch.setattr(LA, "uploads_open", lambda: True)
    sid = "SP209911200900"
    core.store().append("Specials", [{"ts": core.iso(), "id": sid, "kind": "special", "title": "Grimm vs Monday", "status": "AWAITING_APPROVAL", "checks": checks}])
    SP.register(); SP._await_review("x.mp4", {"title": "Grimm vs Monday"}, "special", sid, [{"who": "GRIMM", "line": "Monday is on trial"}], checks=checks)
    return SP, sid, next(r for r in core.store().rows("Owner_Actions") if r.get("episode_id") == sid)

def test_a_special_is_posted_by_silence_only_with_its_checks(monkeypatch, setting):
    from whatifs import launch as LA
    posted = []
    SP, sid, row = _sp_card(monkeypatch, setting, "pass")
    monkeypatch.setattr(SP, "approve", lambda s, replace=False: posted.append(s) or f"posted {s}")
    assert row["kind"] == "special_ready" and row["expires_at"] and "posted after 72 hours" in row["default_action"]
    assert NT.DEFAULTS["special_ready"] is SP._ready_silence
    core.store().update("Specials", "id", sid, {"checks": ""})
    assert "no check on record" in SP._ready_silence(row) and posted == []                     # planted: no check result on record - nothing is posted
    core.store().update("Specials", "id", sid, {"checks": "pass"})
    monkeypatch.setattr(LA, "uploads_open", lambda: False); assert "uploads" in SP._ready_silence(row) and posted == []
    monkeypatch.setattr(LA, "uploads_open", lambda: True); setting("PAUSED", "TRUE")
    assert "paused" in SP._ready_silence(row) and posted == []
    setting("PAUSED", "FALSE"); assert SP._ready_silence(row) == f"posted {sid}" and posted == [sid]

def test_a_special_without_a_check_waits_for_his_tap(monkeypatch, setting):
    import datetime as dt
    SP, sid, row = _sp_card(monkeypatch, setting, "")
    assert row["kind"] == "special_review" and not row["expires_at"] and "no check on record, so it waits for your tap" in row["default_action"]
    assert NT.klass("special_review") == NT.HOLD and any(r["id"] == row["id"] for r in NT.needs())
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(days=14))                                # never posted by silence, never renewed
    assert next(r for r in core.store().rows("Owner_Actions") if r["id"] == row["id"])["status"] == "OPEN"
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(days=30))                                # row 6a (24 Dec 2026): after 15 days without a tap the card leaves; the film is posted no more than before
    assert next(r for r in core.store().rows("Owner_Actions") if r["id"] == row["id"])["status"] == "LAPSED"
    assert not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "special_ready"]

def test_the_turned_special_answers_his_approve(monkeypatch, setting):
    posted = []
    SP, sid, row = _sp_card(monkeypatch, setting, "pass")
    monkeypatch.setattr(SP, "approve", lambda s, replace=False: posted.append(s) or f"posted {s}")
    assert "posted" in NT.answer(row["id"], f"SPECIAL APPROVE {sid}") and posted == [sid]          # R17 (7 d): without the register line it records and does nothing

# ------------------------------------------------------------------ step 9b: THE SWEEP WALKS HIS TWO SCREENS (PART 9, R17 (11 c); the plan's 5.6) - on a planted clock
SCREENS_FAULTS = {"unknown_kind": "a message of a kind the register does not know: made_up_kind",
                  "refused": "1 WhatsApp message(s) refused outside the 24-hour window: reply",
                  "other_kind": "WhatsApp started a message of another kind: fyi",
                  "no_morning": "no morning message went out at the planted 09:05",
                  "no_needs": "no \"Needs you\" list went out at the planted 18:05 with a decision open"}

@pytest.mark.parametrize("fault", [None] + list(SCREENS_FAULTS))
def test_the_sweep_judges_his_two_screens_on_a_planted_clock(fault, monkeypatch, setting):
    """R17 (11 c), the plan's 5.6: `tools/sweep.py:screens_of` plants one open card and the clock - `digests.tick` at 09:05 and `digests.needs_tick` at
    18:05 India time of the next India day - so its counts never hang on the hour of the run. An id is BAD, each fault alone: a message of a kind the
    register does not know; a WhatsApp message refused at the wire outside the window; a WA_Outbox kind outside morning, needs, alarm, reply; no
    morning row (the morning message switched off); no "Needs you" row (its push dropped). Walked twice it sends nothing twice. The counter
    `owner_road_ok` counts a good id only; every mode of the sweep's `one()` judges it and the rehearsal asserts it last and prints its line."""
    import inspect
    from tools import sweep as SW, rehearsal as RH
    from whatifs import publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); bodies = _wire(monkeypatch); monkeypatch.setattr(PUB, "email", lambda *a, **k: True); _window(False)
    if fault == "unknown_kind": NT.send("made_up_kind", "A message nobody registered.")
    if fault == "refused": WA.send_text("free text with the window closed")
    if fault == "other_kind": core.store().append("WA_Outbox", [{"ts": core.iso(), "wamid": "wamid.X9B", "action_id": "", "kind": "fyi", "status": "sent"}])
    if fault == "no_morning": setting("DIGEST_WA_ON", "FALSE")
    if fault == "no_needs":
        real = WA.push; monkeypatch.setattr(WA, "push", lambda kind, *a, **k: "" if kind == "needs" else real(kind, *a, **k))
    ok, words = SW.screens_of(core, ["EPS9B"])
    if fault:
        assert not ok and words == SCREENS_FAULTS[fault], words
        return
    assert ok and words == "the owner's road held: 1 rows, all registered; WhatsApp, by the two planted ticks: 1 morning, 1 needs; 0 alarm in the run", words      # U1 J 234: the planted ticks' own counts
    out = core.store().rows("WA_Outbox"); card = core.store().rows("Owner_Actions")[0]
    assert sorted(r["kind"] for r in out) == ["morning", "needs"] and len(bodies) == 2 and all(b["type"] == "template" for b in bodies)      # outside the window: the one template
    assert card["kind"] == "budget" and card["status"] == "OPEN" and card["episode_id"] == "EPS9B" and card["id"] in {r["id"] for r in NT.needs()}
    assert SW.screens_of(core, ["EPS9B"]) == (True, words) and len(bodies) == 2 and len(core.store().rows("Owner_Actions")) == 1      # walked twice: nothing sent twice
    s = SW.summary([{"id": "a", "outcome": "ok", "screens": words}, {"id": "b", "outcome": "odd", "screens": words}, {"id": "c", "outcome": "ok"}])
    assert s["owner_road_ok"] == 1 and s["bad_ids"] == ["b"]
    src = inspect.getsource(SW.one)
    assert src.count("ok_w, res[\"screens\"] = screens_of(core, [ep])") == 3 and src.count('if not ok_w: res["outcome"] = "odd"; res["problems"].append("his two screens: "') == 2
    assert 'if not ok_w: late.append("his two screens: "' in src                                    # the Short mode: a bad verdict makes the id bad
    r = inspect.getsource(RH.run)
    assert "okw9b, saidw9b = screens9b(core12, [epid]); assert okw9b" in r and 'print("owner road:"' in r and r.index("screens9b(core12") > r.index('print("v7.3 checks ok")')

# ------------------------------------------------------------------ step 10: R22 (12) - the two daily jobs at the first tick after their hour
def test_the_daily_jobs_run_once_at_the_first_tick_after_their_hour(monkeypatch, setting):
    """R22 (12): the key-expiry check (with the model switches whose date has come) and the occasion's heads-up run at the FIRST tick at or after 08:00
    and 09:00 UTC, once a UTC day - no longer only when a tick falls inside one half hour of the day (GitHub's own schedule left 7 to 11 hours between
    ticks). A day whose only ticks are at 03:10 and 14:40 UTC runs both once, at 14:40; a second tick that day runs neither; the next day runs them again."""
    from whatifs import manage as MG, caretaker as CT, steward as STWD, occasions as OC
    ran = []
    monkeypatch.setattr(CT, "ensure_expiry_seed", lambda *a, **k: None); monkeypatch.setattr(CT, "expiry_check", lambda *a, **k: ran.append("expiry"))
    monkeypatch.setattr(STWD, "apply_planned", lambda *a, **k: ran.append("switches")); monkeypatch.setattr(OC, "heads_up", lambda *a, **k: ran.append("heads_up"))
    def tick(h, m, day=16):
        t = dt.datetime(2026, 12, day, h, m, tzinfo=dt.timezone.utc); monkeypatch.setattr(MG, "now_utc", lambda: t); MG.tick(); return list(ran)
    assert tick(3, 10) == []
    assert tick(14, 40) == ["expiry", "switches", "heads_up"]
    assert tick(16, 20) == ["expiry", "switches", "heads_up"] and core.S("EXPIRY_CHECK_DAY") == "2026-12-16" and core.S("OCCASION_DAY") == "2026-12-16"
    assert tick(8, 5, day=17) == ["expiry", "switches", "heads_up", "expiry", "switches"]                        # 08:05: the check; the heads-up waits for 09:00
    assert tick(9, 0, day=17)[-1] == "heads_up" and len(ran) == 6

# ------------------------------------------------------------------ step 10b: R22 (6) - a sparse clock loses nothing
SPARSE_SHORT = "SHSPARSE10"          # a whole Short of this file (in OWN_IDS)

def test_the_sparse_clock_loses_nothing(monkeypatch, setting):
    """R22 (6): the REAL `manage.tick`, with every part in it, on the clock GitHub's own schedule gave (measured 19 Nov 2026: about four ticks a day) -
    three India days (Wed 16 to Fri 18 Dec 2026), ticks at 02:10, 09:40, 16:50 and 23:20 India time. Five cards so spread that one is open every
    evening, one Short that never reads HD (uploaded at 10:00 on day 1) and one reviewed video uploaded 27 hours before its slot (20:30 on day 3).
    WhatsApp starts ONE morning message (at the 09:40 tick) and ONE "Needs you" list (at the 23:20 tick, the first after 18:00) a day and nothing
    between 00:30 and 08:00; every card is DEFAULTED at the first tick after its expiry (the fifth, kept open for day 3's list, closes after the walk);
    the Short is public at the 16:50 tick (its cap); the video is SCHEDULED for its OWN slot - its silence was taken at the 09:40 tick of day 3
    (20:30 - SILENCE_LEAD_H 12 = 08:30). R24: the key-expiry check and the occasion's heads-up are no-ops here (this test counts whole lists)."""
    from tests.conftest import OLD_CLIPS, OLD_MOTION
    for k in list(OLD_CLIPS) + list(OLD_MOTION): setting(k, core.DEFAULTS[k][0])      # the join (the MEND list's K1): its Short is made on the SHIPPED clip and motion cells - its file gate runs
    from whatifs import manage as MG, hdgate as HG, release as REL, shorts2 as SH, caretaker as CT, steward as STWD, occasions as OC
    UTC = dt.timezone.utc
    def ist(d, h, m): return dt.datetime(2026, 12, d, h, m, tzinfo=NT.IST).astimezone(UTC)
    clock = [ist(16, 0, 0)]                                                                                      # always UTC: core.iso never converts a zone
    for mod in (NT, DG, WA, MG, HG, CON, REL): monkeypatch.setattr(mod, "now_utc", lambda: clock[0])            # every module imports now_utc by name
    for mod, fn in ((CT, "ensure_expiry_seed"), (CT, "expiry_check"), (STWD, "apply_planned"), (OC, "heads_up")): monkeypatch.setattr(mod, fn, lambda *a, **k: None)
    setting("TWO_SCREENS_ON", "TRUE"); setting("HD_GATE_ON", "TRUE"); setting("SHORTS_REVIEW_FIRST_N", "0")
    bodies = _wire(monkeypatch); _mailbox(monkeypatch); _window(False)
    monkeypatch.setattr(LAU, "uploads_open", lambda: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setitem(PUB8.FAKE_FAULTS, "youtube", {"sd": True})                                              # nothing ever reads HD
    step, sched, real = [-1], [], PUB8.yt_schedule
    monkeypatch.setattr(PUB8, "yt_schedule", lambda vid, at: sched.append((vid, at, step[0])) or real(vid, at))
    cards = [NT.send("budget", f"Decision {i}", [("Pick A", f"PICK S{i}")], default="A is used", expires_h=h, dedupe_key=f"sparse|{i}")
             for i, h in enumerate((12, 20, 29, 47.5, 72))]      # closing day 1 12:00 and 20:00, day 2 05:00 and 23:30, day 4 00:00 (India time)
    ticks = [ist(d, h, m) for d in (16, 17, 18) for h, m in ((2, 10), (9, 40), (16, 50), (23, 20))]
    out, seen, svid, vid, review, short_at_cap = [], {}, "", "", "", None
    states = []                                                                                                  # each card's status after every tick (R22's DQ4)
    slot = core.iso(ist(18, 20, 30))
    try:
        for k, t in enumerate(ticks):
            if k == 2:                                                                                           # 10:00 on day 1: the Short goes up, private
                clock[0] = ist(16, 10, 0)
                core.store().append("Premise_Bench", [{"bench_id": "B0", "premise": "What if the Moon left tonight?", "headline": "What if the Moon left tonight?",
                                                       "family": "", "ptype": "collective", "status": "READY", "claude_score": 9, "gemini_score": 9, "combined": 9, "added": core.iso()}])
                r = SH.run(force=True, now=clock[0], episode_id=SPARSE_SHORT); assert r["ok"], r
                svid = r["yt_id"]; assert HG.row(svid)["state"] == HG.WAITING
            if k == 7:                                                                                           # 17:30 on day 2: the reviewed video, 27 hours before its slot
                clock[0] = ist(17, 17, 30)
                vid = PUB8.yt_upload("x/EPSPARSE.mp4", "Title EPSPARSE", "D", [], publish_at=slot, now=clock[0])
                core.store().append("Episodes", [{"episode_id": "EPSPARSE", "slot_et": slot, "status": "UPLOADED", "yt_id": vid, "title": "Title EPSPARSE",
                                                  "uploaded_at": core.iso(clock[0])}])
                CON.await_approval("EPSPARSE", vid, slot, "'Title EPSPARSE'."); review = _kind("creative_review", "EPSPARSE")[0]["id"]
            clock[0] = t; step[0] = k; n0 = len(core.store().rows("WA_Outbox")); MG.tick()
            out += [(k, r["kind"]) for r in core.store().rows("WA_Outbox")[n0:]]
            for i in cards + ([review] if review else []):
                if i not in seen and _row(i)["status"] == "DEFAULTED": seen[i] = k
            if k == 2: short_at_cap = (HG.row(svid)["state"], HG.row(svid)["note"], PUB8.yt_read(svid).get("privacy"))
            states.append([_row(i)["status"] for i in cards])
    finally: shutil.rmtree(os.path.join(core.WORK, SPARSE_SHORT), ignore_errors=True)                           # GitHub runs every test file in one process with one work folder
    assert out == [(1, "morning"), (3, "needs"), (5, "morning"), (7, "needs"), (9, "morning"), (11, "needs")], out      # nothing at 02:10, nothing at 16:50
    assert len(core.store().rows("WA_Outbox")) == 6 and len(bodies) == 6                                        # nothing else started a message
    assert [seen.get(i) for i in cards] == [2, 3, 5, 8, None] and _row(cards[4])["status"] == "OPEN"             # each at the first tick after its expiry
    assert all(states[k][j] == "OPEN" for j, first in enumerate((2, 3, 5, 8, len(ticks))) for k in range(first)), states      # OPEN at every tick before its expiry: a card closed a tick EARLY is the fault too (R22's DQ4)
    assert short_at_cap == (HG.CAP, "public after 410 min; HD NO (the cap)", "public")                          # 10:00 -> the 16:50 tick: its cap
    assert seen.get(review) == 9 and sched[0] == (vid, slot, 9)                                                  # his silence at the 09:40 tick of day 3, on its OWN slot
    e = _epi("EPSPARSE"); assert e["status"] == "SCHEDULED" and e["slot_et"] == slot
    d = _decided("EPSPARSE"); assert len(d) == 1 and "approved by your silence and goes public at" in d[0]["text"] and "had passed" not in d[0]["text"]

# ------------------------------------------------------------------ FINISHED BY FABLE: the corrections of the finishing pass (steps 5 and 6)
def test_one_whatsapp_line_is_one_build_card(monkeypatch, setting):
    """PART 5: one input is one row. FOUND AT THE FINISH: a line the weigher reads as a change request got the desk's `idea` row AND, when the chat
    answered with a SPEC, a second `idea` row from `handle_inbound` - two cards that never expire for one line. The desk's row is the card; the chat's
    own card still comes for a line the desk made no card for."""
    _desk_on(setting); bodies = _wire(monkeypatch); _labels(monkeypatch, kind="change_request", department="none", raises_breakout=False)
    monkeypatch.setattr(WA, "chat", lambda text, deep=False: ("Good idea.", "show a countdown clock in cold opens, switch COLD_OPEN_CLOCK_ON", "tweak"))
    _inbound(monkeypatch, "wamid.B1", "add a countdown clock to cold opens")
    ideas = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "idea"]
    assert len(ideas) == 1 and ideas[0]["id"] == _desk_rows()[-1]["action"], ideas
    taps = [b for b in bodies if b.get("type") == "interactive" and b["interactive"]["type"] == "button"][-1]
    assert [x["reply"]["id"] for x in taps["interactive"]["action"]["buttons"]] == [f"ACT|{ideas[0]['id']}|0", f"ACT|{ideas[0]['id']}|1"], taps
    assert "(feature, about Rs" in taps["interactive"]["body"]["text"]      # item 630 (TOOLS I3): was "(feature, on your Claude plan"                          # the card's own kind, not the chat's
    _labels(monkeypatch, kind="other")
    _inbound(monkeypatch, "wamid.B2", "what about a clock in the corner of cold opens")
    assert len([r for r in core.store().rows("Owner_Actions") if r["kind"] == "idea"]) == 2                 # the chat's card, where the desk made none

def test_the_never_list_knows_a_phrase_never_a_word():
    """LAUNCH_MAX C6 through PART 5: the never list RECOGNISES what this channel never does. FOUND AT THE FINISH: three patterns caught a word alone
    ("pod", "bot") or any wish that held "delete ... video" or "copy ... video" - an ordinary wish was parked unweighed, with a reason that was untrue."""
    for wish in ("Put an escape pod in the next Short.", "The bot's voice is flat; make the robot funnier.", "Delete the long intro from every video.",
                 "Delete the video's intro, it drags.", "Copy the pacing of our best video for the next script."):
        assert DESK.never(wish) is None, (wish, DESK.never(wish))
    for ask in ("Join an engagement pod with other channels.", "Let's use view bots for the first hour.", "Buy some bots.", "Bots for views would help.",
                "Just delete all old videos.", "Delete that Short.", "Copy that channel's video", "Copy another channel's script."):
        assert DESK.never(ask) is not None, ask

def test_his_answer_holds_no_bookkeeping_and_one_full_stop(monkeypatch, setting):
    """PART 5 (item 145: his messages read as a person's). FOUND AT THE FINISH: the tick's own count of tries ("[tries 1]") reached the morning message
    and the dashboard, and four of `decide`'s answers ended with two full stops. The count stays on the tab; he reads the sentence."""
    _desk_on(setting)
    def fail(text): raise RuntimeError("the model did not answer")
    monkeypatch.setattr(DESK, "weigh", fail)
    DESK.take("More of the night sky in every Short, please.", "dashboard", ref="act-t")
    assert "[tries 1]" in _desk_rows()[-1]["how"]                                                         # the tab keeps the count: the next tick reads it
    told = DESK.lines(); page = DS.build_snapshot()["inputs"]
    assert len(told) == 1 and "[tries" not in told[0] and "is tried again at the next tick." in told[0], told
    assert page[0]["answer"].endswith("is tried again at the next tick.") and "[tries" not in page[0]["answer"], page
    _labels(monkeypatch, kind="video_idea", department="none", raises_breakout=False)
    _n, line = DESK.take("What if the Moon was a mirror?", "dashboard", ref="act-u")
    assert line.endswith("type it into My film idea on your dashboard.") and not line.endswith(".."), line
    assert all(".. " not in l and not l.endswith("..") for l in DESK.lines()), DESK.lines()

def test_the_desks_answer_never_wakes_him(monkeypatch, setting):
    """PART 5 with PART 4: the desk's answer at a tick is a REPLY inside his open window - and never in his quiet hours (the morning message carries
    it). FOUND AT THE FINISH: it went at any tick; and its sender was outside the scan's list. `reply_answer` has ONE caller, `desk._tick_two`."""
    _desk_on(setting); setting("QUIET_HOURS_IST", "00:30-08:00"); bodies = _wire(monkeypatch)
    night = dt.datetime(2026, 11, 20, 21, 10, tzinfo=dt.timezone.utc)                                     # 02:40 India time
    day = dt.datetime(2026, 11, 20, 6, 0, tzinfo=dt.timezone.utc)                                         # 11:30 India time
    _window(True, night); assert WA.reply_answer("Your input 1: PARKED - a topic.", night) == "" and bodies == []
    _window(True, day); assert WA.reply_answer("Your input 1: PARKED - a topic.", day) and bodies[-1]["type"] == "text"
    _window(False); assert WA.reply_answer("x", day) == "" and len(bodies) == 1
    assert _starts_outside_wa([("whatifs/x.py", "from whatifs import wa as WA\nWA.reply_answer('hi')\n")]) == ["whatifs/x.py:2: reply_answer"]
    assert _starts_outside_wa(list(_py_files())) == []

def test_the_workers_input_route_holds_its_rule():
    """PART 6: the Worker's rule for his typed words - signed in, 1 to 2,000 characters after trim, a card's id or none, forwarded only encrypted -
    proven by the node test of mission_control/test_worker.mjs. FOUND AT THE FINISH: only GitHub's Checks ran that file, so the break run could not
    see a break of worker.js. ONE node test by its name: another test of that file rewrites a tracked file and is not run here."""
    import re, subprocess
    if not shutil.which("node"): pytest.skip("node not installed")
    r = subprocess.run(["node", "--test", "--test-reporter=tap", "--test-name-pattern", r"input \(v12 B-OWNER\)", "mission_control/test_worker.mjs"],
                       capture_output=True, text=True, timeout=120, cwd=ROOT)
    out = r.stdout + r.stderr
    assert r.returncode == 0 and re.search(r"(?m)^# pass 1$", out) and re.search(r"(?m)^# fail 0$", out), out[-800:]

def test_an_after_launch_note_says_what_it_asks_of_him(setting):
    """Item 199 (R1-55 (2)): a part that comes after the launch says on his dashboard that it needs nothing from him - where that is true; the
    treasury's note, which names his own recharge, says what holds until then."""
    setting("TWO_SCREENS_ON", "TRUE"); s = DS.build_snapshot()
    assert s["learning"]["department_line"]["note"] == "The department line is built. It speaks after about ten long videos: each of its five numbers needs 4 new videos against 6 before. It needs nothing from you."
    assert s["plan"]["department_line"]["note"] == ""      # DASH1 P: the plan is its few plain lines; the note stands once, under learning (the page's own sample: line 519)
    assert s["learning"]["features"]["note"] == "The feature watch comes after the launch. It needs nothing from you."
    assert s["money"]["treasury"]["note"] == DS.NOTES["treasury_off"] == "The monthly recharge advice is switched off; the top-up reminders reach you as before."      # FACE2 T5 (moved): the treasury has landed; conftest runs RECHARGE_ADVICE_ON FALSE, so the note says what holds (its ON words: tests/test_face2.py T5)
    assert all("after the launch" not in n or "nothing from you" in n for n in DS.NOTES.values()), DS.NOTES

# ------------------------------------------------------------------ FINISHED BY FABLE: the corrections of the finishing pass (steps 0 to 4, PART A2 - the third finisher)
def test_a_video_held_by_the_final_qc_is_on_both_screens(monkeypatch, setting):
    """R1-89 (2) (the code reader's CR-2a-1; item 149): a video the final QC still fails is HELD with the gate's own card - Fix and Discuss, on both
    screens - and the e-mail is its copy. FOUND AT THE FINISH: the QC path sent the e-mail alone. 'Approve anyway' is not on it: the QC reads no waiver.
    RE-CUT (PART A3's CA3-1, R1-104): the hold comes first and the card has its own try - a card that raises never stops the hold."""
    from whatifs import episode as EP, manage as MG, contract as CON
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch); ep = OWN_IDS[1]; real = CON.owner_card
    def card(*a, **k): real(*a, **k); raise RuntimeError("planted: the card's row was written, then its delivery raised")
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    held = {"ok": False, "problems": [{"code": "black_frames", "detail": "planted"}], "info": "planted"}
    monkeypatch.setattr(EP.QC, "full_check", lambda ctx: dict(held)); monkeypatch.setattr(EP.FIX, "auto_fix", lambda job, chk, cap, again: (chk, [], 0.0))
    monkeypatch.setattr(CON, "owner_card", card)                                                        # the card raises AFTER its row is written: the hold must stand
    try:
        r = EP.produce((core.now_utc() + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ"), episode_id=ep); assert r.get("held"), r
    finally: shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)
    assert next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep)["status"] == "HOLD_QC"           # the hold's own state never waits on the card
    cards = [r for r in NT.needs() if r["kind"] == "contract_hold" and r["episode_id"] == ep]
    assert len(cards) == 1 and cards[0]["dedupe_key"] == f"contract|{ep}|quality" and CON.check_words("black_frames") in cards[0]["text"] and "black_frames" not in cards[0]["text"], cards      # FACE2 T1 (moved): plain words, never the code
    assert [v for _l, v in json.loads(cards[0]["buttons"])] == [f"CONTRACT FIX {ep} quality", f"FLOOR DROP {ep}", f"DISCUSS contract {ep}"]      # the join (FACE2 T4): Drop it, never a typed KILL
    assert "Approve anyway" not in [l for l, _v in json.loads(cards[0]["buttons"])]                       # R1-102: no waiver tap on a quality hold

def test_a_waive_typed_by_hand_on_a_quality_hold_waives_nothing(monkeypatch, setting):
    """R1-102: the final QC reads no waiver. A 'CONTRACT WAIVE' typed by hand on its card wrote one, started the paid fix run and answered
    'it continues'. It waives nothing, starts nothing, and names Fix; the card is open again."""
    from whatifs import contract as CON
    setting("TWO_SCREENS_ON", "TRUE"); started = []
    monkeypatch.setattr(CON, "_open_fix_issue", lambda ep: started.append(ep) or True)
    CON.owner_card("EPQW1", "quality", [("black_frames", "planted")], "Nothing was uploaded.")
    c = next(r for r in NT.open_rows() if r["kind"] == "contract_hold" and r["episode_id"] == "EPQW1")
    out = NT.answer(c["id"], "CONTRACT WAIVE EPQW1 black_frames")
    assert "has no waiver" in out and "Fix" in out and started == [] and "EPQW1" not in json.loads(core.S("CONTRACT_WAIVERS") or "{}"), out
    assert _row(c["id"])["status"] == "OPEN"

def test_the_scheduled_message_never_skips_the_review_gate(monkeypatch, setting):
    """R1-90 (1) (the code reader's CR-2a-2): the `scheduled` message stood before the try that holds the review gate - a raise in it (with the switch
    on it also writes a row) let a video uploaded with its slot go public without his approval. It has its own try: the gate is always asked."""
    from whatifs import episode as EP, manage as MG, contract as CON
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch); ep = OWN_IDS[2]; asked = []; real = NT.mail
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    def mail(kind, *a, **k):
        if kind == "scheduled": raise RuntimeError("planted: the row's write failed")
        return real(kind, *a, **k)
    monkeypatch.setattr(NT, "mail", mail); monkeypatch.setattr(CON, "review_needed", lambda kind="long", plus=0: True)      # AF-L2: the call now passes plus=1
    monkeypatch.setattr(CON, "await_approval", lambda e, vid, slot, summary, **k: asked.append(e))
    try:
        r = EP.produce((core.now_utc() + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ"), episode_id=ep); assert r.get("ok"), r
    finally: shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)
    assert asked == [ep]

def test_two_different_messages_of_one_kind_on_one_day_both_stand(monkeypatch, setting):
    """R1-99 (2) (the code reader's CR-2b-1, its rest): `mode_ack`, `pick_ack` and `repair_waiting` fell on the inform rule's dated key - a second,
    DIFFERENT message of one India day returned the first row, so after Runway his screens said 'Budget mode: Standard'. The key names the thing
    (`NT.said_key`): the same words as that thing's newest row are one row; other words are a new row, the newest. A, B, A on one day = three rows."""
    from whatifs import preview as PV, packaging as PK
    import tools.repair as RP
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch)
    of = lambda k: [r for r in core.store().rows("Owner_Actions") if r["kind"] == k]
    for m in ("MODE RUNWAY", "MODE STANDARD", "MODE RUNWAY", "MODE RUNWAY"): PV.decide(m)
    assert [r["text"].split(".")[0] for r in of("mode_ack")] == ["Budget mode: Runway", "Budget mode: Standard", "Budget mode: Runway"], [r["text"][:40] for r in of("mode_ack")]
    assert all(r["status"] == "OPEN" for r in of("mode_ack"))
    for t in ("applied: B", "applied: C", "applied: C"): PK._pick_reply("EP209911261100", t)
    assert [r["text"].split(". ")[0] for r in of("pick_ack")] == ["Your pick for your next long video: applied: B", "Your pick for your next long video: applied: C"]
    RP._tell_owner("whatifs/premise.py", "this file guards money, quality or publishing"); RP._tell_owner("whatifs/preview.py", "this file guards money, quality or publishing")
    assert ["premise.py" in of("repair_waiting")[0]["text"], "preview.py" in of("repair_waiting")[1]["text"]] == [True, True]
    setting("TWO_SCREENS_ON", "FALSE"); assert NT.said_key("mode_ack", "budget", "RUNWAY") is None

def test_two_previews_that_reach_nothing_are_two_rows(monkeypatch, setting):
    """R1-99 (2)'s search: `preview_none` fell on the dated key - his second Script Preview of a day that reached nothing kept the first run's reason
    on both screens. Each run is its own row: the key names the run's draft."""
    from whatifs import preview as PV, premise as PR, ladder as LAD
    from whatifs.org import runner as ORG
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch)
    for k in ("name", "episode"): monkeypatch.setitem(core.JOB, k, core.JOB.get(k))      # run() names the job: put it back after the test
    monkeypatch.setattr(LAD, "gate", lambda *a, **k: (True, "", None))
    for i, why in enumerate(("planted: no pitch reached the bar", "planted: every pitch scored under the bar")):
        def skip(*a, _w=why, **k): raise PR.SkipSlot(_w)
        monkeypatch.setattr(ORG, "work", skip); monkeypatch.setattr(PV, "now_utc", lambda _i=i: core.now_utc() + dt.timedelta(minutes=_i))
        assert PV.run()["ok"] is False
    rows = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "preview_none"]
    assert len(rows) == 2 and "every pitch scored under the bar" in rows[1]["text"] and all(r["dedupe_key"].startswith("preview_none|DRAFT") for r in rows), [(r["dedupe_key"], r["text"][:70]) for r in rows]

def test_a_second_brief_on_one_day_is_its_own_row(monkeypatch, setting):
    """B4 (ii) (the Fable consult on CA2-3; R1-104): `monthly_brief` has no guard of its own - a run by hand on the cron's day (a brief corrected after a
    fix) wrote other words that the dated key swallowed, and his screens kept the first brief. Its key names its words (`NT.said_key`): the same brief
    twice is one row; another brief is a new row, the newest."""
    from whatifs import manage as MG, models as M
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch); monkeypatch.setitem(core.JOB, "name", core.JOB.get("name"))      # the brief names the job: put it back after the test
    for words in ("The month in one page: before the fix.", "The month in one page: after the fix.", "The month in one page: after the fix."):
        monkeypatch.setattr(M, "ask_batch", lambda *a, _w=words, **k: _w); MG.monthly_brief()
    rows = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "monthly_brief"]
    assert len(rows) == 2 and "before the fix" in rows[0]["text"] and "after the fix" in rows[-1]["text"], [r["text"][:60] for r in rows]

def test_a_scored_master_is_a_draft_he_can_lock(monkeypatch, setting):
    """R1-99 (4) (the code reader's CR-2b-3; it reaches him): a master the judge scored is 'DRAFT (identity 8/10)' - his 'Approve VALE' locked nothing,
    the default lock never ran and the dashboard never offered it. A status that begins 'DRAFT' is a draft everywhere it is read."""
    from whatifs import sheets as SH, dash as DS
    setting("SHEETS_DEFAULT_LOCK_H", "72"); st = core.store()      # the switch as conftest leaves it: the portraits cards are the dashboard's own, in both states
    old = (core.now_utc() - dt.timedelta(hours=100)).strftime("%Y-%m-%dT%H:%M:%SZ")
    st.append("Character_Sheets", [{"ts": core.iso(), "character": "VALE", "expression": "master", "hash": "hA4v", "prompt": "p", "file": "drive:v", "status": "DRAFT (identity 8/10)", "approved_at": ""},
                                   {"ts": old, "character": "GRIMM", "expression": "master", "hash": "hA4g", "prompt": "p", "file": "drive:g", "status": "DRAFT (identity 7/10)", "approved_at": ""},
                                   {"ts": core.iso(), "character": "ROSA", "expression": "master", "hash": "hA4r", "prompt": "p", "file": "drive:r", "status": "DRAFT (identity 9/10)", "approved_at": ""}])
    assert {"sheets-VALE", "sheets-GRIMM", "sheets-ROSA"} <= {c["id"] for c in DS._docket()}
    assert SH.decide("APPROVE SHEET VALE") == "1 image(s) locked" and SH.auto_lock() == 1 and DS.route("LOCKSHEETS|ROSA")[0]
    assert {r["hash"]: r["status"] for r in st.rows("Character_Sheets")} == {"hA4v": "LOCKED", "hA4g": "LOCKED", "hA4r": "LOCKED"}

def test_the_masters_card_says_each_identity_score(monkeypatch, setting):
    """B3, ruled (C) by R1-104 (the Fable consult on CA2-4): silence locks a scored master (the memo's row 34), so the masters' card says each identity
    score against his approved portrait - a face that moved is seen before it locks. Nothing scored, no sentence."""
    from whatifs import sheets as SH, specials as SP
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch); _sheet_stubs(monkeypatch)
    monkeypatch.setattr(SP, "_portrait", lambda *a, **k: "his-portrait.png")                           # a portrait to compare with: the judge scores
    monkeypatch.setattr(SH, "identity_score", lambda ref, new, who: {"VALE": 8.0, "GRIMM": 3.0}[who])
    monkeypatch.setattr(SH, "masters_plan", lambda: [{"character": c, "expression": "master", "prompt": "p", "hash": f"hCA35{c}"} for c in ("VALE", "GRIMM")])
    assert SH.masters()["made"] == 2
    card = next(r for r in core.store().rows("Owner_Actions") if r["kind"] == "sheets_review")
    assert "Identity against your portrait: VALE 8/10, GRIMM 3/10. A low score means the face moved - look before it locks." in card["text"], card["text"]
    monkeypatch.setattr(SP, "_portrait", lambda *a, **k: None)                                         # no portrait: no score, no sentence
    monkeypatch.setattr(SH, "masters_plan", lambda: [{"character": "ROSA", "expression": "master", "prompt": "p", "hash": "hCA35R"}])
    assert SH.masters()["made"] == 1
    rosa = next(r for r in core.store().rows("Owner_Actions") if r["kind"] == "sheets_review" and "ROSA" in r["buttons"])
    assert "Identity against" not in rosa["text"], rosa["text"]

def test_a_repair_that_waits_for_him_is_one_tap_away(monkeypatch, setting):
    """R1-99 (4) (the code reader's CR-2b-5; item 149): a repair waiting for his Merge told him to open GitHub's Pull requests tab, with no address on
    either screen. The row holds the change's own page - one tap - as CA-7 keeps a link he must open. RE-CUT (PART A3's CA3-2): a second change of the
    same file for the same reason on one day is its own row, with its own address."""
    import tools.repair as RP
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch); why = "this file guards money, quality or publishing"
    rows = lambda: [r for r in core.store().rows("Owner_Actions") if r["kind"] == "repair_waiting"]
    RP._tell_owner("whatifs/premise.py", why, "https://github.com/me/re/pull/7")
    assert "Open the change: https://github.com/me/re/pull/7" in rows()[0]["text"], rows()[0]["text"]
    RP._tell_owner("whatifs/preview.py", why)                                                            # no address known: today's words
    assert "tab Pull requests" in rows()[-1]["text"]
    RP._tell_owner("whatifs/premise.py", why, "https://github.com/me/re/pull/8")                        # a second change of the same file, the same day, the same reason
    assert len(rows()) == 3 and "Open the change: https://github.com/me/re/pull/8" in rows()[-1]["text"], [r["text"][-60:] for r in rows()]

def test_a_pick_on_the_dashboard_closes_its_card(monkeypatch, setting):
    """R1-99 (4) (the code reader's CR-2b-7; item 149: both screens show the same): a pick made on the dashboard's own card left the `title_pick` row
    open - WhatsApp still offered "Keep A" (a tap there switched his pick back) and at the deadline it read "ran by default: A goes out"."""
    from whatifs import packaging as PK, dash as DS
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch); ep = "EP209911261200"
    core.store().append("Episodes", [{"episode_id": ep, "slot_et": (core.now_utc() + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ"), "status": "SCHEDULED", "notes": ""}])
    PK.record(ep, "vidPICK1", [{"key": k, "title": f"Title {k}", "thumb_text": f"Thumb {k}"} for k in "ABC"], {})
    card = next(r for r in NT.open_rows() if r["kind"] == "title_pick" and r["episode_id"] == ep)
    assert DS.route(f"PICK|{ep}|B")[0]
    assert _row(card["id"])["status"] == "ANSWERED" and _row(card["id"])["answer"] == f"PICK {ep} B" and not any(r["kind"] == "title_pick" for r in NT.needs())

def test_a_tap_with_a_verb_no_handler_reads_never_stops_the_process(setting):
    """R1-99 (4) (the code reader's CR-2b-9): a verb `apply_pick` cannot read raises SystemExit ('usage: ...'), which `notify.answer` let through - a
    malformed tap ended the tick. It is recorded as a handler failure, like any other."""
    setting("TWO_SCREENS_ON", "TRUE")
    aid = NT.send("title_pick", "Pick the title", [("Pick B", "PICK EPROW27 B")], default="A goes out", expires_h=24, dedupe_key="title_pick|CA27")
    out = NT.answer(aid, "PICK EPROW27 B")
    assert out.startswith("recorded (handler failed") and _row(aid)["status"] == "ANSWERED", out

def test_a_fix_that_could_not_start_leaves_his_card_open(monkeypatch, setting):
    """R1-94 (3) (the first older behaviour): his Fix tap answered 'the one-click fix is running' and closed the card even when GitHub refused to open
    the fix - the video stayed HOLD_QC with nothing on his list. The fix must START for the tap to be done; else the card is open again and he is told."""
    from whatifs import contract as CON
    setting("TWO_SCREENS_ON", "TRUE"); CON.owner_card("EPDQ6", "final", [("x", "y")])
    c = next(r for r in NT.open_rows() if r["kind"] == "contract_hold" and r["episode_id"] == "EPDQ6")
    monkeypatch.setattr(CON, "_open_fix_issue", lambda ep: False)
    out = NT.answer(c["id"], "CONTRACT FIX EPDQ6 final")
    assert "could not start" in out and _row(c["id"])["status"] == "OPEN" and c["id"] in {r["id"] for r in NT.needs()}, out
    def boom(ep): raise RuntimeError("planted: GitHub timed out")
    monkeypatch.setattr(CON, "_open_fix_issue", boom)                                                   # CA3-7: the likelier real failure - it raises
    said = "EPDQ6: the fix could not start from here - the card is open again; use the link in the e-mail, or tap again later"
    assert NT.answer(c["id"], "CONTRACT FIX EPDQ6 final") == said and _row(c["id"])["status"] == "OPEN", _row(c["id"])
    monkeypatch.setattr(CON, "_open_fix_issue", lambda ep: True)
    assert NT.answer(c["id"], "CONTRACT FIX EPDQ6 final") == "EPDQ6: the one-click fix is running" and _row(c["id"])["status"] == "ANSWERED"

def test_a_hold_raised_again_says_what_failed_now(setting):
    """R1-94 (3) (the second older behaviour): a video held again under the same key while its card was open kept the FIRST list of failed checks, and
    its 'Approve anyway' waived what failed before. RE-CUT (PART A3's CA3-6, R1-104 (2)): a WhatsApp message cannot be edited and a tapped button finds
    its verb by its place on its own row - so a changed hold is a NEW card, the old one is closed, and an old button waives nothing. The same list
    raised again stays one card."""
    from whatifs import contract as CON, dash as DS
    setting("TWO_SCREENS_ON", "TRUE")
    holds = lambda: [r for r in core.store().rows("Owner_Actions") if r["kind"] == "contract_hold" and r["episode_id"] == "EPDQ5"]
    CON.owner_card("EPDQ5", "final", [("aliveness", "first")]); CON.owner_card("EPDQ5", "final", [("exhibits", "second")])
    assert len(holds()) == 2, [(r["status"], r["text"][:60]) for r in holds()]
    first, new = holds()
    assert first["status"] == "ANSWERED" and first["answer"] == "held again - a newer card took its place" and new["status"] == "OPEN", (first, new)
    assert CON.check_words("exhibits") in new["text"] and CON.check_words("aliveness") not in new["text"] and "CONTRACT WAIVE EPDQ5 exhibits" in [v for _l, v in json.loads(new["buttons"])]
    gone = "That was already settled: held again - a newer card took its place."                     # "Approve anyway" on the FIRST message, still on his phone; REVIEW1 A11: plain words (was "<id> already ANSWERED")
    assert NT.answer(first["id"], "CONTRACT WAIVE EPDQ5 aliveness") == gone and DS.route(f"ACT|{first['id']}|1") == (False, gone)      # a late tap did nothing: "Not done: ..." (was True)
    assert "EPDQ5" not in json.loads(core.S("CONTRACT_WAIVERS") or "{}")                               # it waived nothing
    CON.owner_card("EPDQ5", "final", [("exhibits", "second")])                                         # held again with the SAME failures: still that one card
    assert [r["status"] for r in holds()] == ["ANSWERED", "OPEN"], [(r["status"], r["text"][:50]) for r in holds()]

def test_three_small_hardenings_of_the_two_screens(monkeypatch, setting):
    """The Fable consult on PART A2 (R1-104; CA3-9): a WAITS card sent without a default never gets the card rule's 72 hours back; a value holding '|'
    is never read as another value's key; and two pins - `whole` makes a string of what it is given, and a mode typed in small letters is one value."""
    from whatifs import preview as PV
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch)
    x = NT.send("org_stuck", "planted: a stuck item sent without a default", [("Keep pushing", "KEEP M9")], dedupe_key="org_stuck|M9|0")
    assert _row(x)["expires_at"] == "" and _row(x)["default_action"] == NT.CARD_FALLBACK, _row(x)                                   # (1)
    assert NT.whole(1234567, 4) == "1234"                                                                                             # (2) a pin: expected GREEN
    k = NT.said_key("mode_ack", "budget", "X|2"); NT.send("mode_ack", "planted: a value with a bar", dedupe_key=k)
    assert (k, NT.said_key("mode_ack", "budget", "X")) == ("mode_ack|budget|X/2|1", "mode_ack|budget|X|1"), k                       # (3)
    PV.decide("mode runway"); PV.decide("MODE RUNWAY")
    assert [r["dedupe_key"] for r in sorted((r for r in core.store().rows("Owner_Actions") if r["kind"] == "mode_ack"), key=lambda r: r["id"])] == ["mode_ack|budget|X/2|1", "mode_ack|budget|RUNWAY|1"]      # (4) a pin: expected GREEN

def test_through_a_pause_an_alarm_whatsapp_did_not_take_is_pushed_again(monkeypatch, setting):
    """CR-3-1 (R1-105): the paused branch of `manage.tick` called `NT.alarm_retry()` while a later line of `tick()` imported notify as NT - unbound at the
    call, logged as 'alarm retry skipped'. Through a whole pause an alarm WhatsApp did not take was pushed again by nothing (item 180)."""
    from whatifs import manage as MG
    setting("TWO_SCREENS_ON", "TRUE"); setting("PAUSED", "TRUE"); _wire(monkeypatch); _mailbox(monkeypatch); _window(False)
    def untold(ep):                                                                                  # an open alarm whose first push WhatsApp did not take: no WA_Outbox row
        aid = NT._new_id(); core.store().append("Owner_Actions", [{"id": aid, "created": core.iso(), "tier": "now", "kind": "kids_flag", "episode_id": ep, "text": f"planted: {ep}",
                                                                   "buttons": json.dumps([["Seen", "SEEN"]]), "status": "OPEN", "dedupe_key": f"kids_flag|{ep}", "urgent": "TRUE", "count": 1}]); return aid
    told = lambda aid: [r for r in core.store().rows("WA_Outbox") if r.get("action_id") == aid and r.get("kind") == "alarm" and r.get("wamid")]
    a = untold("EPA13"); assert MG.tick() == {"action": "paused"} and len(told(a)) == 1, core.store().rows("WA_Outbox")[-3:]
    b = untold("EPA13B"); NT.tick(); assert len(told(b)) == 1                                        # the road un-paused: notify.tick asks alarm_retry first (CR-3-8's first gap)

def test_an_alarm_is_mailed_only_when_its_mail_went(monkeypatch, setting):
    """CR-3-2, ruled by R1-105: for an alarm 'mailed' means the mail WENT. A copy that PUB.email answered False counted as mailed: the alarm's own URGENT
    mail was skipped and, where WhatsApp is not set up, `delivered_at` was stamped though nothing reached him."""
    from whatifs import publish as PUB, wa as WA
    setting("TWO_SCREENS_ON", "TRUE"); box = []
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": box.append(str(subj)) or len(box) > 1)        # the first mail fails (False), the next go
    monkeypatch.setattr(NT, "FAKE", False); monkeypatch.setattr(WA, "configured", lambda: False)                         # no WhatsApp: the mail is the road (R17 ADDS (F))
    NT.mail("kids_flag", "Kids flag on EPA14", "<p>planted</p>", episode="EPA14")
    row = next(r for r in core.store().rows("Owner_Actions") if r["kind"] == "kids_flag" and r["episode_id"] == "EPA14")
    assert [s.startswith("URGENT") for s in box] == [False, True] and row["delivered_at"], (box, row["delivered_at"])     # its own URGENT mail went: then, and only then, delivered
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": box.append(str(subj)) and False)               # no mail goes at all
    NT.mail("kids_flag", "Kids flag on EPA14B", "<p>planted</p>", episode="EPA14B")
    assert next(r for r in core.store().rows("Owner_Actions") if r["episode_id"] == "EPA14B")["delivered_at"] == ""       # nothing reached him: never stamped

def test_a_sheet_error_never_stops_an_alarm(monkeypatch, setting):
    """CR-3-4 (R1-105): the alarm's row was written outside any try, before its mail and its push - a Sheet error raised before anything went out. It is a
    WARN that names the kind; the mail and the push still go. A repeat whose count cannot be written is still the same incident."""
    from whatifs import wa as WA
    setting("TWO_SCREENS_ON", "TRUE"); box = _mailbox(monkeypatch); pushed, said = [], []
    monkeypatch.setattr(WA, "push", lambda kind, row, now=None: pushed.append(row["id"]) or "")          # the push is made ("" : no id, so no stamp follows)
    monkeypatch.setattr(NT, "log", lambda msg, level="INFO", *a, **k: said.append((level, str(msg))))
    Store = type(core.store()); real_append, real_update = Store.append, Store.update
    def boom(real): return lambda self, tab, *a: (_ for _ in ()).throw(RuntimeError("planted: Sheets busy")) if tab == "Owner_Actions" else real(self, tab, *a)
    monkeypatch.setattr(Store, "append", boom(real_append))
    aid = NT._alarm("kids_flag", "planted: made for kids", (), "EPA15", None, None, None)
    assert box == ["URGENT: planted: made for kids"] and pushed == [aid] and [l for l, _m in said] == ["WARN"] and "kids_flag" in said[0][1], (box, pushed, said)
    monkeypatch.setattr(Store, "append", real_append); first = NT._alarm("kids_flag", "planted: once", (), "EPA15B", None, None, None)
    monkeypatch.setattr(Store, "update", boom(real_update)); said.clear()
    assert NT._alarm("kids_flag", "planted: twice", (), "EPA15B", None, None, None) == first and [l for l, _m in said] == ["WARN"], said      # the repeat: same incident, one WARN

def test_an_alarm_meta_refused_or_a_repeat_that_did_not_go_is_said_again(monkeypatch, setting):
    """CR-3-3, ruled by R1-109: for an alarm TOLD means its last message id that Meta has not marked "failed". Any WA_Outbox row with an id counted
    as told, whatever the status webhook wrote on it later (`wa.py` 337), and a 24-hour repeat whose push returned '' was said only at a later firing.
    Now `alarm_retry` says both again, once; an alarm whose message Meta did not mark failed is not pushed a second time."""
    T = dt.datetime(2026, 11, 20, 5, 0, tzinfo=dt.timezone.utc)                                          # Fri 20 Nov, 10:30 India time
    setting("TWO_SCREENS_ON", "TRUE"); bodies = _wire(monkeypatch); _mailbox(monkeypatch); _window(False)
    def at(h): monkeypatch.setattr(NT, "now_utc", lambda: T + dt.timedelta(hours=h))
    at(0); a = NT.send("risk_lock", "Uploads locked: a strike was found", dedupe_key="risk|CA316")
    b = NT.send("kids_flag", "YouTube marked a video as made for kids", dedupe_key="kids|CA316")
    core.store().update("WA_Outbox", "wamid", next(x["wamid"] for x in _alarms_told() if x["action_id"] == a), {"status": "failed"})      # as the webhook writes it (wa.py 337)
    assert NT.alarm_retry() == 1 and [x["action_id"] for x in _alarms_told()] == [a, b, a] and len(bodies) == 3, _alarms_told()       # a, refused, is said again; b is not
    assert NT.alarm_retry() == 0 and len(bodies) == 3                                                                                 # its new message stands: told
    monkeypatch.setattr(WA, "_wire", lambda body: "")                                                                                  # WhatsApp takes nothing
    at(73); assert NT.send("kids_flag", "Still made for kids", dedupe_key="kids|CA316") == b and len(bodies) == 3                     # the reminder of the third day: its push returned ''
    monkeypatch.setattr(WA, "_wire", lambda body: bodies.append(body) or f"wamid.T{len(bodies)}")
    at(74); assert NT.alarm_retry() == 1 and bodies[-1]["template"]["components"][0]["parameters"][1]["text"].startswith("x2 since Fri 20 Nov, 10:30 am: Still made for kids"), bodies[-1]      # TOOLS PART B W7 (moved BY DESIGN)
    assert NT.alarm_retry() == 0 and len(bodies) == 4                                                                                 # said: never a third push
    monkeypatch.setattr(NT, "now_utc", core.now_utc)                                     # R1-116's bound reads WA_Outbox's `ts`, written by `iso()`: one clock
    c = NT.send("risk_gone", "planted: Meta refuses it every time", dedupe_key="gone|CA316")
    for _ in range(2):
        core.store().update("WA_Outbox", "wamid", _alarms_told()[-1]["wamid"], {"status": "failed"}); assert NT.alarm_retry() == 1
    core.store().update("WA_Outbox", "wamid", _alarms_told()[-1]["wamid"], {"status": "failed"}); n = len(bodies)
    assert NT.alarm_retry() == 0 and len(bodies) == n and [x["action_id"] for x in _alarms_told()].count(c) == 3      # three refused pushes in 24 h: the fourth tick pushes nothing

def test_each_video_stuck_on_private_is_its_own_alarm(monkeypatch, setting):
    """CR-3-5 with CR-2a-5, ruled by R1-109: every 'stuck on Private' / 'not public yet' took the ONE key `uploads_private`, so video B's alarm merged into
    video A's open incident - counted, pushed 24 h after A's push, his screens showing A's words. Each video is its own incident: the key names the
    episode, and its two wordings are one incident, counted. YouTube keeping uploads private (`launch.py`) keeps the kind's own key."""
    from whatifs import manage as MG, launch as LA
    setting("TWO_SCREENS_ON", "TRUE"); _wire(monkeypatch); _mailbox(monkeypatch); _window(True)
    monkeypatch.setattr(MG.PUB, "yt_status", lambda vid: "private"); monkeypatch.setattr(LA, "lock_detected", lambda vid, issues: None)
    MG._give_up_stuck([{"episode_id": "EPA17", "slot_et": _ago(days=10), "status": "SCHEDULED", "yt_id": "vidA17"}])
    MG._give_up_stuck([{"episode_id": "EPB17", "slot_et": _ago(days=10), "status": "SCHEDULED", "yt_id": "vidB17"}])
    up = lambda: [r for r in core.store().rows("Owner_Actions") if r["kind"] == "uploads_private"]
    assert [(r["dedupe_key"], "EPA17" in r["text"], "EPB17" in r["text"]) for r in up()] == [("uploads_private|EPA17", True, False), ("uploads_private|EPB17", False, True)], \
        [(r["dedupe_key"], r["text"][:60]) for r in up()]
    assert [x["action_id"] for x in _alarms_told()] == [r["id"] for r in up()]                                  # B told at once, not 24 h after A
    core.store().append("Episodes", [{"episode_id": "EPA17", "slot_et": _ago(hours=core.S("PRIVATE_ALERT_HOURS", float) + 1), "status": "SCHEDULED", "yt_id": "vidA17", "notes": ""}])
    MG.release("EPA17")                                                                                         # A again, in the other wording
    assert len(up()) == 2 and int(up()[0]["count"]) == 2 and up()[0]["last_text"].startswith("Video not public yet") and len(_alarms_told()) == 2, \
        [(r["dedupe_key"], r["count"], r["last_text"][:30]) for r in up()]

def test_a_policy_pause_the_weekly_check_could_not_report_is_told_by_a_paused_tick(monkeypatch, setting):
    """CR-3-6, the two-phase mark ruled by R1-113 (CA3-19 = CA3-18 re-cut): `guardian` runs only from the WEEKLY scout (its job's timeout is 30 minutes):
    it pauses 7 days, asks caretaker's model, then tells him - a job cut in the model's wait left the pause standing and him untold until the next
    Monday. The finding is marked with an "untold@<time>" element before the rescue and plain after the telling; a paused tick that finds the element
    older than 45 minutes tells him once, with "Resume now"; the ordinary road is today's card; the trim keeps 40 sigs and the element."""
    from whatifs import manage as MG, caretaker as CT
    setting("GUARDIAN_AUTO_PAUSE", "TRUE")                                                              # AF-L7c (RULING_AUDIT_2 H3, BY DESIGN): the automatic road this test proves is now his choice, no longer the default
    setting("TWO_SCREENS_ON", "TRUE"); _wire(monkeypatch); _mailbox(monkeypatch); _window(False)
    crit = {"platform": "YouTube", "change": "AI content is no longer monetised", "severity": "critical", "source": "https://support.google.com/youtube/answer/1"}
    real_ask, real_rescue, real_mail = MG.ask, CT.policy_rescue, NT.mail
    monkeypatch.setattr(MG, "ask", lambda key, *a, **k: {"platform_changes": [crit]} if key == "research" else real_ask(key, *a, **k))
    pol = lambda: [r for r in core.store().rows("Owner_Actions") if r["kind"] == "policy"]
    cell = lambda: core.S("GUARDIAN_SEEN").split("|")
    untold = lambda: [x for x in cell() if x.startswith("untold@")]
    def age(minutes):                                                                                   # the element, as if written `minutes` ago
        stamp = "untold@" + core.iso(core.now_utc() - dt.timedelta(minutes=minutes))
        core.set_setting("GUARDIAN_SEEN", "|".join([x for x in cell() if not x.startswith("untold@")] + [stamp]))
    def cut(items): raise SystemExit("planted: the job was cut in the model's wait")                    # no `except Exception` takes a cut
    monkeypatch.setattr(CT, "policy_rescue", cut)
    with pytest.raises(SystemExit): MG.trend_scout()
    assert MG.paused() and len(cell()) == 2 and len(untold()) == 1 and pol() == [], (cell(), pol())      # the pause, the sig and the element; nobody told
    age(10); assert MG.tick() == {"action": "paused"} and pol() == [] and len(untold()) == 1              # ten minutes: the job may still be alive - nothing
    age(120); day = untold()[0][7:17]; MG.tick()                                                         # two hours: the paused tick tells him
    assert len(pol()) == 1 and pol()[0]["dedupe_key"] == "policy|" + day and json.loads(pol()[0]["buttons"]) == [["Resume now", "RESUME"]], pol()
    assert pol()[0]["text"].startswith("The channel is paused") and [x["action_id"] for x in _alarms_told()] == [pol()[0]["id"]], _alarms_told()
    assert len(cell()) == 1 and untold() == [], cell()                                                   # told: the element went, the sig stays
    MG.tick(); assert len(pol()) == 1 and int(pol()[0]["count"]) == 1 and len(_alarms_told()) == 1          # a second tick: nothing
    assert NT.answer(pol()[0]["id"], "RESUME") == "resumed" and not MG.paused()                         # his tap
    crit["change"] = "Synthetic voices are no longer monetised"                                         # a second finding: the alarm's send raises
    def boom(kind, *a, **k):
        if kind == "policy": raise RuntimeError("planted: the alarm's send raised")
        return real_mail(kind, *a, **k)
    monkeypatch.setattr(CT, "policy_rescue", lambda items: ""); monkeypatch.setattr(NT, "mail", boom)
    MG.trend_scout(); assert MG.paused() and len(cell()) == 3 and len(untold()) == 1 and len(pol()) == 1, (cell(), pol())      # the job finished; untold
    monkeypatch.setattr(NT, "mail", real_mail); age(120); MG.tick()
    assert len(pol()) == 2 and pol()[1]["status"] == "OPEN" and len(cell()) == 2 and untold() == [] and len(_alarms_told()) == 2, (cell(), pol())
    assert NT.answer(pol()[1]["id"], "RESUME") == "resumed"
    crit["change"] = "Mass-produced AI videos are no longer monetised"                                  # the ordinary road: today's card, told once
    monkeypatch.setattr(CT, "policy_rescue", real_rescue); MG.trend_scout()
    card = [r for r in pol() if r["status"] == "OPEN"]
    assert len(card) == 1 and [v for _l, v in json.loads(card[0]["buttons"])] == ["BUILDFIX policy", "RESUME"], card
    assert len(cell()) == 3 and untold() == [] and len(_alarms_told()) == 3, (cell(), _alarms_told())
    MG.tick(); assert len(pol()) == 3 and len(_alarms_told()) == 3                                       # a paused tick on the ordinary road: nothing
    n = len(cell()); crit["change"] = "Reused AI clips are no longer monetised"; MG.trend_scout()       # 22 Dec 2026: a scout that meets a pause asks nothing paid and is owed (the first tick after it starts it)
    assert len(cell()) == n and core.S("TRENDS_OWED") == "TRUE" and NT.answer(card[0]["id"], "RESUME") == "resumed"
    core.set_setting("GUARDIAN_SEEN", "|".join(f"{i:010d}" for i in range(40)) + "|untold@" + core.iso())   # 40 sigs and an element
    crit["change"] = "Repetitive AI clips are no longer monetised"; monkeypatch.setattr(CT, "policy_rescue", cut)
    with pytest.raises(SystemExit): MG.trend_scout()
    assert len(cell()) == 41 and len(untold()) == 1 and cell()[-1].startswith("untold@") and cell()[0] == "0000000001", cell()      # the oldest sig cut, never the element

def test_his_word_is_never_live_without_its_undo(monkeypatch, setting):
    """CR-5-1 (R1-128, CA5-1): a TAKEN input entered the Palace BEFORE its "Take it back" card was written - a raise of that send left his words served
    while the row said STORED, and "Take it back" refuses every row not TAKEN; a raise of the answer's own write left the item live and the row open.
    Now: no card, no live item (retired at once, the row says why); an answer that cannot be written retires the item and a later tick weighs the row
    again - his word comes back with its card."""
    from whatifs.org import palace as PAL
    _desk_on(setting); calls = _labels(monkeypatch); real_send, real_set = NT.send, DESK._set
    def boom(kind, *a, **k):
        if kind == "desk": raise RuntimeError("planted: the card's write failed")
        return real_send(kind, *a, **k)
    monkeypatch.setattr(NT, "send", boom)
    n, line = DESK.take("Every Short ends on a question the viewer can answer.", "dashboard", ref="act-u1")
    r, it = _desk_rows()[-1], PAL.get(PAL.item_id(f"owner_input|{n}"))
    assert r["verdict"] == "TAKEN" or it["status"] != "accepted", (r, it)                                 # the reader's assert (today: STORED and accepted)
    assert r["verdict"] == "STORED" and it["status"] == "retired" and "Take it back card could not be written" in r["how"] and not r["action"], (r, it)
    assert it["id"] not in PAL.playbook("D4", record=False)["items"] and line.startswith(f"Your input {n}: STORED - stored word for word"), line
    monkeypatch.setattr(NT, "send", real_send)
    def lost(st, row, ch):                                                                                 # the answer's own write is refused once
        if ch.get("verdict") == "TAKEN" and not lost.done: lost.done = True; raise RuntimeError("planted: the Sheet refused the write")
        return real_set(st, row, ch)
    lost.done = False; monkeypatch.setattr(DESK, "_set", lost)
    n2, line2 = DESK.take("Every long video opens on the strangest fact it holds.", "dashboard", ref="act-u2")
    r2, it2 = _desk_rows()[-1], PAL.get(PAL.item_id(f"owner_input|{n2}"))
    assert r2["verdict"] == "" and it2["status"] == "retired" and line2 == DESK.ACK.format(n=n2), (r2, it2, line2)     # nothing live, nothing untrue said
    DESK.tick(now=core.now_utc() + dt.timedelta(minutes=11))                                               # a later tick (past CA5-4's ten minutes)
    r2, it2 = _desk_rows()[-1], PAL.get(PAL.item_id(f"owner_input|{n2}"))
    assert r2["verdict"] == "TAKEN" and it2["status"] == "accepted" and json.loads(_row(r2["action"])["buttons"]) == [["Take it back", f"DESK UNDO {n2}"]], (r2, it2)
    assert len(calls) == 3, calls

def test_a_question_is_marked_answered_only_by_the_road_that_answered_it(monkeypatch, setting):
    """CR-5-2 (R1-128, CA5-2): the desk wrote a WhatsApp question ANSWERED and briefed BEFORE the chat ran, and `take` and `chat` shared one try - a chat
    that failed left the question never answered (nor next morning) while he read "Nothing was changed", even of a word it had TAKEN; and a tick wrote
    "answered in the chat" of a question no chat had answered. Now the row is stamped only after the chat's reply went; a question no chat answered is
    answered at a tick through the chat, as a dashboard one is."""
    _desk_on(setting); bodies = _wire(monkeypatch); _labels(monkeypatch, kind="question", department="none", raises_breakout=False)
    def down(text, deep=False): raise RuntimeError("planted: the chat failed")
    said = lambda: [b["text"]["body"] for b in bodies if b.get("type") == "text"]
    monkeypatch.setattr(WA, "chat", down)
    _inbound(monkeypatch, "wamid.Q2", "how many shorts went out this week?"); r = _desk_rows()[-1]
    assert not (r["verdict"] == "ANSWERED" and r["briefed"]), r                                             # the reader's assert (today: both)
    assert r["verdict"] == "" and len(said()) == 1 and "Nothing was changed" not in said()[0] and f"kept as input {r['n']}" in said()[0], (r, said())
    later = core.now_utc() + dt.timedelta(minutes=11)                                                       # a later tick (past CA5-4's ten minutes)
    monkeypatch.setattr(WA, "chat", lambda text, deep=False: ("Three Shorts went out this week.", "", "feature")); DESK.tick(now=later)
    r = _desk_rows()[-1]; assert r["verdict"] == "ANSWERED" and r["how"] == "Three Shorts went out this week." and not r["briefed"], r
    assert any("Three Shorts went out this week." in l for l in DESK.lines(now=later)), DESK.lines(now=later)     # the morning message carries it
    def fail(text): raise RuntimeError("planted: the model did not answer")
    monkeypatch.setattr(DESK, "weigh", fail); monkeypatch.setattr(WA, "chat", down)                         # weighing AND chat fail at inbound
    _inbound(monkeypatch, "wamid.Q3", "which short did best this week?")
    _labels(monkeypatch, kind="question", department="none", raises_breakout=False); DESK.tick(now=later)
    r = _desk_rows()[-1]; assert not (r["verdict"] == "ANSWERED" and r["briefed"]) and r["verdict"] == "STORED", r     # the reader's second leg
    _labels(monkeypatch); _inbound(monkeypatch, "wamid.P1", "Every Short ends on the strangest fact it holds.")     # a TAKEN word while the chat is down
    assert "Nothing was changed" not in said()[-1] and f"Your input {_desk_rows()[-1]['n']}: TAKEN" in said()[-1], said()[-1]

def test_one_input_is_weighed_once_and_numbered_once(monkeypatch, setting):
    """CR-5-4 (R1-128, CA5-4): the inbound job (group owner-actions) and the tick (group tick) run at once: a tick arriving while the job weighed his line
    weighed it again - two paid calls, two answers into his window. A tick now leaves a WhatsApp or dashboard row that no answer has reached yet alone for
    ten minutes (its own job holds it). And an input's number is the largest + 1, never a count: a row deleted in the Sheet gave two inputs one number."""
    _desk_on(setting); calls = []
    def weigh(text):
        calls.append(text)
        if len(calls) == 1: DESK.tick()                                                                     # the tick arrives while the first line is weighed
        return dict(LABELS, kind="feedback")
    monkeypatch.setattr(DESK, "weigh", weigh)
    n, _l = DESK.take("The last Short felt slow in its first two seconds.", "dashboard", ref="act-w1")
    assert len(calls) == 1 and _desk_rows()[-1]["verdict"] == "PARKED", (calls, _desk_rows())
    core.store().append("Owner_Desk", [{"n": n + 5, "ts": core.iso(), "sha": "planted", "verbatim": "planted", "verdict": "PARKED", "how": "planted", "memo": "",
                                        "ticket": "", "action": "", "briefed": core.iso(), "channel": "dashboard", "card": "", "ref": "planted|gap"}])   # rows deleted in the Sheet
    n2, _l = DESK.take("Warmer colours in the Shorts, please.", "dashboard", ref="act-w2"); assert n2 == n + 6, (n, n2)
    core.store().append("Owner_Input", [{"input": "Slower music under the hook, please."}]); DESK.tick()
    nums = [int(r["n"]) for r in _desk_rows()]; assert nums[-1] == n + 7 and len(set(nums)) == len(nums) and len(calls) == 3, (nums, calls)

def test_a_desk_switched_off_says_so(monkeypatch, setting):
    """CR-5-3 NARROWED (R1-128, CA5-5; PART B's OB-3): with STRATEGY_ON FALSE and TWO_SCREENS_ON TRUE his line was stored with no answer and he was
    promised "The answer comes with tomorrow's morning message" - but no tick weighs it while the desk is off. Now the row says so at once."""
    setting("TWO_SCREENS_ON", "TRUE"); setting("STRATEGY_ON", "FALSE"); bodies = _wire(monkeypatch); calls = _labels(monkeypatch)
    monkeypatch.setattr(WA, "chat", lambda text, deep=False: ("Noted.", "", "feature"))
    _inbound(monkeypatch, "wamid.O1", "more wonder please"); DESK.tick()
    r = _desk_rows()[-1]; said = [b["text"]["body"] for b in bodies if b.get("type") == "text"]
    assert r["verdict"] and not any("tomorrow's morning message" in s for s in said), (r, said)            # the reader's assert
    assert r["verdict"] == "STORED" and "switched off (STRATEGY_ON)" in r["how"] and calls == [] and said[-1].endswith("so it is not weighed."), (r, said)

def test_a_label_the_model_did_not_give_is_never_a_no():
    """CR-5-6 (a) (R1-128, CA5-7): `decide` read a missing `needs_code` or `new_arm` as "no" (TAKEN) and the string "false" as "yes" (a code change with a
    Build card). Both are read with `is`, as `raises_breakout is True` is: only the JSON's own true or false counts."""
    row = {"n": 7}
    for k in ("needs_code", "new_arm"):
        assert DESK.decide({x: v for x, v in LABELS.items() if x != k}, row)[0] == "PARKED", k               # a label left out: never TAKEN
    assert DESK.decide({**LABELS, "needs_code": "false"}, row)[0::2] == ("PARKED", None)                    # a string: neither TAKEN nor a Build card
    assert DESK.decide({**LABELS, "needs_code": True}, row)[0::2] == ("PARKED", "idea") and DESK.decide(dict(LABELS), row)[0] == "TAKEN"

def test_the_desk_cap_holds_at_exactly_forty(monkeypatch, setting):
    """CR-5-7 (R1-128, CA5-8): PART 5's cap - no call AT Rs 40 (the test had only 41) - and the answer names the day it is read, with its month."""
    _desk_on(setting); calls = _labels(monkeypatch)
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "owner", "item": "claude_board_c", "provider": "anthropic", "units": 1, "inr": 40, "role": "owner_desk"}])
    now = core.now_utc(); nxt = (now.replace(day=1) + dt.timedelta(days=32)).replace(day=1)
    n, ack = DESK.take("Slower music under the hook, please.", "dashboard", ref="act-c40")
    assert calls == [] and _desk_rows()[-1]["verdict"] == "" and f"is read on {nxt:%d %b}" in ack, ack

def test_a_dashboard_question_is_answered_on_the_page(monkeypatch, setting):
    """CR-5-7 (R1-128, CA5-8): PART 5 - a question typed on the dashboard is asked of the chat once; its reply (800 characters) is the answer, stamped
    briefed (he has it on the screen he asked from). No test asked one."""
    _desk_on(setting); _labels(monkeypatch, kind="question", department="none", raises_breakout=False); asked = []
    monkeypatch.setattr(WA, "chat", lambda text, deep=False: asked.append(text) or ("Three Shorts went out this week. " * 40, "", "feature"))
    n, line = DESK.take("How many Shorts went out this week?", "dashboard", ref="act-q1"); r = _desk_rows()[-1]
    assert line == "" and asked == ["How many Shorts went out this week?"] and r["verdict"] == "ANSWERED" and r["briefed"], (line, r)
    assert r["how"] == ("Three Shorts went out this week. " * 40)[:800] and DESK.lines() == [], r

def test_a_standing_rule_needs_twenty_characters_and_keeps_four_hundred(monkeypatch, setting):
    """CR-5-7 (R1-128, CA5-8): PART 5's item - a summary under 20 characters is PARKED "too short", 20 is kept; the summary is HIS words cut at a word
    inside 400, the body all of them. No test sat on either edge."""
    from whatifs.org import palace as PAL
    _desk_on(setting); _labels(monkeypatch)
    assert DESK.take("Make it much calmer", "dashboard", ref="act-e1")[1].endswith("PARKED - too short to keep as a standing rule.")         # 19 characters
    n, line = DESK.take("Make it much calmer.", "dashboard", ref="act-e2"); assert "TAKEN" in line, line                                     # 20 characters
    words = ("Open every Short on the moving picture, never on a title card, and let the first spoken line land before the first second ends; "
             "keep the camera moving through the whole hook, cut on the beat of the music rather than at the end of a sentence, hold the strangest "
             "picture of the film for two full seconds so the eye can read it, end on the feeling instead of a list of facts, and never put more than "
             "six words of text on the screen at once.")
    n, _l = DESK.take(words, "dashboard", ref="act-e3"); it = PAL.get(PAL.item_id(f"owner_input|{n}"))
    assert len(words) > 400 and len(it["summary"]) <= 400 and words.startswith(it["summary"]) and words[len(it["summary"])] == " ", it
    assert words in json.dumps(PAL.body(it["id"])), it

def test_the_owner_memo_names_the_screen_it_came_from(monkeypatch, setting):
    """CR-5-7 (R1-128, CA5-8): every input gets the owner memo (R17 (10 e)) - a WhatsApp or dashboard input's memo said it came from the tab Owner_Input."""
    from whatifs.org import memos as MEM
    _desk_on(setting); _labels(monkeypatch, kind="feedback")
    for ch, ref, where in (("whatsapp", "wamid.M1", "WhatsApp"), ("dashboard", "act-m1", "the dashboard")):
        DESK.take("The last Short felt slow in its first two seconds.", ch, ref=ref); m = MEM.get(_desk_rows()[-1]["memo"])
        assert m["subject"].endswith(f"({where})") and m["body"]["channel"] == ch, m
    core.store().append("Owner_Input", [{"input": "Warmer colours in the Shorts, please."}]); DESK.tick()
    m = MEM.get(_desk_rows()[-1]["memo"]); assert m["subject"].endswith("(tab Owner_Input)") and m["body"]["channel"] == "Owner_Input", m

def test_a_morning_message_whose_groups_failed_is_sent_once(monkeypatch, setting):
    """R1-101 (the code reader's CR-4-1; step 4): `_send_new` built the mail's whole text OUTSIDE any try after the WhatsApp push - when a group could
    not be built the day was never stamped and every later tick pushed the morning message again, a billed template each time. The mail falls back to
    the head; the stamps stand as they stand."""
    from whatifs import publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); _wire(monkeypatch); box = []
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": box.append((subj, html)) or True)
    def broken(now=None): raise RuntimeError("planted: a group could not be built")
    monkeypatch.setattr(DG, "whole", broken)
    t = dt.datetime(2026, 11, 21, 3, 35, tzinfo=dt.timezone.utc)                                       # 09:05 India time, a Saturday (no weekly message)
    DG.tick(now=t); DG.tick(now=t + dt.timedelta(minutes=30))
    assert len([r for r in core.store().rows("WA_Outbox") if r.get("kind") == "morning"]) == 1
    assert str(core.S("DIGEST_DAILY_SENT"))[:10] == "2026-11-21" and len([b for b in box if b[0] == "Reality Engine daily brief"]) == 1

def test_a_hold_never_closes_by_time(setting):
    """DQ-CR1 (R1-94; the code reader's CR-1-1): a hold whose caller gave an expiry (`contract.owner_card` 48 h, `shorts2._file_hold` and
    `specials._await_review` 72 h) closed DEFAULTED while the video stayed held - gone from "Needs you", and his tap on it answered "already
    DEFAULTED". With the switch on a HOLD carries no expiry: it stands until his tap or until the video leaves the hold."""
    from whatifs import contract as CON
    setting("TWO_SCREENS_ON", "TRUE")
    CON.owner_card("EPDQ1", "final", [("x", "y")])
    s = NT.send("special_review", "held", [("Approve", "SPECIAL APPROVE S1"), ("Leave it", "OK")], tier="now", episode="S1", default="not posted", expires_h=72, dedupe_key="special|S1")
    c = next(r for r in NT.open_rows() if r["kind"] == "contract_hold" and r["episode_id"] == "EPDQ1")
    assert c["expires_at"] == "" == _row(s)["expires_at"] and c["default_action"] == "stays held", (c["expires_at"], _row(s)["expires_at"])
    NT.expire_defaults(core.now_utc() + dt.timedelta(days=14))                  # row 6a (24 Dec 2026): until CARD_ASK_DAYS (15); what follows then: tests/test_card15_24dec.py
    assert {c["id"], s} <= {r["id"] for r in NT.needs()} and not NT.answer(c["id"], "CONTRACT WAIVE EPDQ1 x").startswith(f"{c['id']} already")
    setting("TWO_SCREENS_ON", "FALSE"); CON.owner_card("EPDQ2", "final", [("x", "y")])                           # the older path: 48 hours, as today
    o = next(r for r in core.store().rows("Owner_Actions") if r["episode_id"] == "EPDQ2")
    assert o["expires_at"] and NT.expire_defaults(core.now_utc() + dt.timedelta(hours=49)) >= 1 and _row(o["id"])["status"] == "DEFAULTED"

def test_a_hold_that_ended_another_way_is_closed(setting):
    """DQ-CR1 (R1-94): a `contract|` hold whose video left HOLD_QC by another road (the e-mail's fix link, KILL, a run that timed out) is closed at the
    next tick by `contract.hold_sweep` - his silence never keeps a fixed video held (item 150). A video not on record is never closed by a guess."""
    import inspect
    from whatifs import contract as CON, manage as MG
    setting("TWO_SCREENS_ON", "TRUE"); st = core.store()
    st.append("Episodes", [{"episode_id": "EPDQ3", "status": "HOLD_QC", "notes": ""}])
    CON.owner_card("EPDQ3", "final", [("x", "y")]); CON.owner_card("EPDQ4", "final", [("x", "y")])                    # EPDQ4: on no record
    f = NT.send("floor_hold", "held by the floor", [("Publish anyway", "CONTRACT WAIVE EPDQ3 viewer_floor")], episode="EPDQ3", default="stays held", dedupe_key="floor|EPDQ3|hold")
    sil = NT.send("contract_hold", "what his silence did", [("OK", "OK")], episode="EPDQ3", default="noted", expires_h=24, dedupe_key="silence|EPDQ3")
    card = lambda ep: next(r for r in st.rows("Owner_Actions") if r["kind"] == "contract_hold" and r["episode_id"] == ep and r["dedupe_key"].startswith("contract|"))
    assert CON.hold_sweep() == 0 and card("EPDQ3")["status"] == "OPEN"
    st.update("Episodes", "episode_id", "EPDQ3", {"status": "SCHEDULED"})
    assert CON.hold_sweep() == 1 and card("EPDQ3")["status"] == "ANSWERED" and card("EPDQ3")["answer"] == "cleared"
    assert card("EPDQ4")["status"] == "OPEN" and _row(f)["status"] == "OPEN" == _row(sil)["status"] and card("EPDQ3")["id"] not in {r["id"] for r in NT.needs()}
    src = inspect.getsource(MG.tick); assert src.index("hold_sweep()") < src.index("review_sweep()")

def test_silence_never_posts_a_video_whose_hold_was_given_hours(setting):
    """DQ-CR1 (R1-94), memo line 1193 ("an open contract_hold of the slop check keeps clear_to_post False"): a hold sent with hours of its own stays
    OPEN past them, so `clear_to_post` still finds it and his silence posts nothing."""
    from whatifs import contract as CON
    setting("TWO_SCREENS_ON", "TRUE"); st = core.store()
    st.append("Episodes", [{"episode_id": "EPDQ8", "status": "AWAITING_APPROVAL", "yt_id": "vidDQ8", "slot_et": core.iso(), "notes": ""}])
    NT.send("contract_hold", "held", [("Fix", "CONTRACT FIX EPDQ8 final")], episode="EPDQ8", default="stays held", expires_h=48, dedupe_key="slop|EPDQ8")
    NT.expire_defaults(core.now_utc() + dt.timedelta(hours=50))
    ok, why = CON.clear_to_post("EPDQ8")
    assert not ok and "an open hold waits for you" in why, why
    assert CON.review_sweep() == 0 and next(e for e in st.rows("Episodes") if e["episode_id"] == "EPDQ8")["status"] == "AWAITING_APPROVAL"

# ------------------------------------------------------------------ FINISHED BY FABLE: the corrections of the finishing pass (step 8) - PART C
def _short8(monkeypatch, setting, on="TRUE", sid="SH209911200900"):
    """A standalone Short that is made and on record (tab Specials), the switch as given; Drive and the upload check stubbed; `approve` recorded."""
    from whatifs import shorts2 as SH, specials as SP, launch as LA, publish as PUB
    setting("TWO_SCREENS_ON", on); _mailbox(monkeypatch); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    monkeypatch.setattr(PUB, "drive_upload", lambda path, name, public=False: ("f8c", "u8c")); monkeypatch.setattr(LA, "uploads_open", lambda: True)
    core.store().append("Specials", [{"ts": core.iso(), "id": sid, "kind": "short", "title": "You wake up at noon", "status": "MADE", "made": core.iso()}])
    SP.register(); posted = []; monkeypatch.setattr(SP, "approve", lambda s, replace=False: posted.append(s) or f"posted {s}")
    return SH, SP, sid, posted

def _sp_row(sid): return next(r for r in core.store().rows("Specials") if r.get("id") == sid)
def _cards8(sid): return [r for r in core.store().rows("Owner_Actions") if r.get("episode_id") == sid]
_SC8 = {"title": "You wake up at noon", "beats": [{"line": "You wake up at noon."}]}
def _gates8(**odd):
    """LIVE_AUDIT M2: the Short's two gates as `contract.run` returns them - every row PASS unless `odd` gives a check another (status, evidence)."""
    def row(f): o = odd.get(f, (CON.PASS, "ok")); return {"feature": f, "status": o[0], "evidence": o[1], **({"part": False} if len(o) > 2 and o[2] is False else {})}      # K2: (status, evidence, False) = written not part of the run
    def gate(names): return {"ok": True, "failed": [], "rows": [row(f) for f in names]}
    return (gate(["short_open", "short_plain", "short_shape", "short_kept", "short_contract", "short_psyche"]), gate(["short_moving", "short_sound", "short_variety", "short_look"]))
_GATES8 = _gates8()

def test_what_ran_by_default_says_what_his_silence_really_did(monkeypatch, setting):
    """PART 6 ("Decided for you": "ran by default") with PART 7 (FN2-6-2, the second finisher's). FOUND AT THE FINISH: `expire_defaults` writes the
    default's label on the row before the handler runs, so a film his silence could NOT approve read "ran by default: approved by your silence" on Home
    and "(defaulted)" on WhatsApp while it stayed private. The outcome is written on the card, and both lists read it."""
    slot, sched = _ep8(monkeypatch, setting); monkeypatch.setattr(LAU, "uploads_open", lambda: False)
    CON.await_approval("EP8", "ytEP8", slot, "s"); card = _kind("creative_review", "EP8")[0]["id"]
    NT.expire_defaults(now=_later(15)); lab = lambda: {c["id"]: c for c in DS._decided_two(now=_later(15))}[card]["default_label"]
    assert _row(card)["answer"] == "it stays private: uploads are not confirmed open yet", _row(card)["answer"]
    assert lab() == "ran by default: it stays private: uploads are not confirmed open yet"
    assert "(ran by default: it stays private: uploads are not confirmed open yet)" in WA.group_text("decided", now=_later(15), cut=None)
    monkeypatch.setattr(LAU, "uploads_open", lambda: True); assert CON.review_sweep() == 1 and sched == [("ytEP8", slot)]
    assert _row(card)["answer"] == "approved by your silence" and lab() == "ran by default: approved by your silence"

def test_a_passed_short_of_the_first_three_is_posted_by_his_silence(monkeypatch, setting):
    """G8-1 (item 150: "nothing is held or not posted until quality issue"). FOUND AT THE FINISH: the first SHORTS_REVIEW_FIRST_N standalone Shorts reach
    `specials._await_review` from `shorts2._hand_over` - only a Short whose script gate and whose finished file held nothing gets there - and step 8
    made each a hold with no expiry and the words "it has no check on record": untrue of them, and with "Shorts first" his absence held the launch's
    first three posts. A passed Short carries its pass: the card is `special_ready`, his silence posts it after 72 hours, and a silence that came
    while uploads were closed is asked again at every tick (the pattern of `contract.review_sweep`). The card says what it cannot take back."""
    from whatifs import launch as LA
    SH, SP, sid, posted = _short8(monkeypatch, setting)
    upd = SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=_GATES8)      # LIVE_AUDIT M2: every check of both gates ran and passed
    c = _cards8(sid); assert len(c) == 1 and c[0]["kind"] == "special_ready" and c[0]["expires_at"] and c[0]["default_action"] == "posted after 72 hours when its checks passed", c
    assert "it is posted by your silence" in c[0]["text"] and "only your own hand in each app takes it down" in c[0]["text"] and "no check on record" not in str(c[0])
    assert upd["checks"] == "pass" and _sp_row(sid)["checks"] == "pass" and _sp_row(sid)["status"] == "AWAITING_APPROVAL"
    monkeypatch.setattr(LA, "uploads_open", lambda: False)                                       # his silence comes while uploads are not open: nothing is posted, and the card says so
    NT.expire_defaults(now=_later(73)); assert posted == [] and _row(c[0]["id"])["status"] == "DEFAULTED" and SP.ready_sweep() == 0
    assert _row(c[0]["id"])["answer"] == "not posted: uploads are not open"
    monkeypatch.setattr(LA, "uploads_open", lambda: True); assert SP.ready_sweep() == 1 and posted == [sid]      # the next tick's sweep sends it out
    assert _row(c[0]["id"])["answer"] == "posted after 72 hours when its checks passed"
    setting("TWO_SCREENS_ON", "FALSE"); assert SP.ready_sweep() == 0
    SH2, _SP2, sid2, _p2 = _short8(monkeypatch, setting, on="FALSE", sid="SH209911200901")         # the switch off: today's card and record, word for word
    upd2 = SH2._hand_over({"id": sid2}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=_GATES8); o = _cards8(sid2)
    assert [(x["kind"], x["default_action"]) for x in o] == [("special_review", "not posted")] and o[0]["expires_at"] and upd2.get("checks") == "pass" == _sp_row(sid2).get("checks")      # the join: the MEND list's K13 puts the release rule's record on EVERY fully checked Short, the switch on or off (was: no record with the switch off)

def test_m2_a_checked_short_is_released_by_his_silence_after_the_pipelines_own_wait_cell(monkeypatch, setting):
    """LIVE_AUDIT M2 (list 2; his item 223: "a checked video he has not answered goes public"; run 48455788308: SH202612100222 -> AWAITING_APPROVAL
    10 Dec 02:31, no release by 17:23). The Short's `special_ready` card closed after a 72 typed in the code, not after the pipeline's existing cell
    for how long a checked video waits for his tap (CREATIVE_REVIEW_WAIT_H). MENDED: the card's clock, its default and its words read that cell;
    no number of the mend's own. Silence past it posts the Short; before it nothing is posted."""
    SH, SP, sid, posted = _short8(monkeypatch, setting)
    setting("CREATIVE_REVIEW_WAIT_H", "20")
    SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=_GATES8)
    c = _cards8(sid); assert len(c) == 1 and c[0]["kind"] == "special_ready", c
    left = (core.parse_iso(c[0]["expires_at"]) - core.now_utc()).total_seconds() / 3600.0; assert 19.9 < left <= 20.0, left
    assert c[0]["default_action"] == "posted after 20 hours when its checks passed" and "If you do nothing for 20 hours it is posted by your silence" in c[0]["text"]
    NT.expire_defaults(now=_later(19)); assert posted == [] and _row(c[0]["id"])["status"] == "OPEN"
    NT.expire_defaults(now=_later(21)); assert posted == [sid] and _row(c[0]["id"])["status"] == "DEFAULTED"      # his silence released it
    setting("CREATIVE_REVIEW_WAIT_H", "72"); SH2, _s, sid2, _p = _short8(monkeypatch, setting, sid="SH209911200902")
    SH2._hand_over({"id": sid2}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=_GATES8); assert _cards8(sid2)[0]["default_action"] == "posted after 72 hours when its checks passed"      # the shipped cell: today's words

def test_m2_a_short_with_a_void_missing_or_failed_check_is_never_released_by_his_silence(monkeypatch, setting):
    """LIVE_AUDIT M2 as the desk changed it (10 Dec ~18:57 UTC, after he judged SH202612100222 unwatchable): his silence releases a held Short ONLY
    when every check of both its gates truly ran and passed, the look bar included. The two Shorts made so far (SH202612070132, SH202612100222)
    both had 'look bar: void (no look kit)': such a Short is NOT a checked video. JOB 4 (the desk's item 619): it is HELD and never put to him with an
    Approve - its card says in plain words which check did not pass and asks nothing (tests/test_job4_face.py); nothing posts it, whatever the wait."""
    for n, (gates, named) in enumerate(((_gates8(short_look=(CON.NA, "no look kit")), "the look of its pictures"),         # the void look of both real Shorts
                                        (_gates8(short_psyche=(CON.NA, "switched off")), "what pulls the viewer in"),       # a check that did not run
                                        (_gates8(short_sound=(CON.WAIVED, "waived")), "sound from the very first second"),  # not a pass that ran
                                        ((_GATES8[0], None), "could not run, so it is not a checked video"), (None, "could not run, so it is not a checked video"))):      # JOINB J1 (a71fb44): a gate missing, or both, is named      # a gate missing, no gates at all
        SH, SP, sid, posted = _short8(monkeypatch, setting, sid=f"SH20991120091{n}")
        upd = SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=gates)
        c = _cards8(sid); assert len(c) == 1 and c[0]["kind"] == "special_held" and not NT.asks(c[0]), c                     # item 619: no tap, no clock that posts
        assert named in c[0]["text"] and "Approve" not in c[0]["text"] and "checks" not in upd and not _sp_row(sid).get("checks"), (c, upd)
        NT.expire_defaults(now=_later(24 * 365)); SP.ready_sweep()
        assert posted == [] and _sp_row(sid)["status"].startswith("HELD ("), (posted, _sp_row(sid))      # K1 (MEND list): the kept status names its checks
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209911200919")                                                  # every check ran and passed: released by his silence
    SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=_gates8(short_variety=(CON.NA, "not part of format S2 (What would you do?)", False)))
    assert _cards8(sid)[0]["kind"] == "special_ready"; NT.expire_defaults(now=_later(73)); assert posted == [sid]                # a check not part of its format is no check of it

def test_the_tick_asks_both_silences_again(monkeypatch, setting):
    """R17 (7 a) and G8-1 (the family of CA-1: a call inside a try whose test never asked whether it RAN). The real `manage.tick` calls
    `contract.review_sweep` and `specials.ready_sweep`, each once, in that order."""
    from whatifs import manage as MG, specials as SP
    setting("TWO_SCREENS_ON", "TRUE"); _mailbox(monkeypatch); ran = []
    monkeypatch.setattr(CON, "review_sweep", lambda: ran.append("review") or 0); monkeypatch.setattr(SP, "ready_sweep", lambda: ran.append("ready") or 0)
    MG.tick(); assert ran == ["review", "ready"], ran

def test_the_held_short_still_waits(monkeypatch, setting):
    """PART 7 ("The held Short keeps `special_review` and waits for him: its file failed a check"; left untyped by step 8b) - CHANGED BY HIS ITEM
    619 (J4 of the join, job 4's gap): a Short whose FINISHED FILE failed a check is a hold with its reason that is never put to him with an Approve,
    as a Short not fully checked is not (tests/test_job4_face.py): ONE row that asks nothing, the check in plain words, and nothing posts it - no
    silence, no sweep, no clock, on either switch; it carries no pass. (Before: a `special_review` card with Approve and no expiry.)"""
    SH, SP, sid, posted = _short8(monkeypatch, setting)
    gf = {"ok": False, "failed": [("short_sound", "the first sound comes at 0.4 s")]}
    seen = []; real_send = NT.send
    monkeypatch.setattr(NT, "send", lambda kind, *a, **k: seen.append(kind) or real_send(kind, *a, **k))
    upd = SH._file_hold({"id": sid, "file": "drive:f8c"}, gf, True)
    c = _cards8(sid); assert len(c) == 1 and c[0]["kind"] == "special_held" and NT.klass(c[0]["kind"]) == NT.INFORM and not NT.asks(c[0]), c
    assert "sound from the very first second" in c[0]["text"] and "the first sound comes at 0.4 s" in c[0]["text"] and "Approve" not in c[0]["text"], c[0]["text"]
    assert upd == {"status": "FILE_HELD (short_sound)"} and not _sp_row(sid).get("checks") and not any(r["id"] == c[0]["id"] for r in NT.needs())
    NT.expire_defaults(now=core.now_utc() + dt.timedelta(days=30)); assert SP.ready_sweep() == 0 and posted == []
    SH2, _SP2, sid2, _p2 = _short8(monkeypatch, setting, on="FALSE", sid="SH209911200901")         # the switch off: the same row, no Approve either
    SH2._file_hold({"id": sid2}, gf, True); o = _cards8(sid2); assert len(o) == 1 and o[0]["kind"] == "special_held" and not NT.asks(o[0]), o
    assert seen == ["special_held", "special_held"], seen

def test_a_take_down_that_youtube_refused_is_never_reported_as_done(monkeypatch, setting):
    """PART 7, UNDO (item 150). FOUND AT THE FINISH: `publish.yt_set_privacy` answers False when YouTube refuses the change (it does not raise), and
    `unpost` did not read the answer - it told him "is private again", wrote his Hold, and the video went public on its slot all the same. A take-down
    that did not happen is said so, the video's record is not touched, and he keeps a button to try again and the Studio link."""
    slot, _s = _ep8(monkeypatch, setting, status="SCHEDULED")
    post = NT.send("decided_post", "Title EP8 was approved by your silence and goes public at Sat 21 Nov 20:30.", [("Take it down", "UNPOST EP8")], tier="week",
                   episode="EP8", expires_h=168, dedupe_key=f"decided|EP8|{slot}")
    monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: False)
    said = NT.answer(post, "UNPOST EP8")
    assert "could NOT be made private" in said and "private again" not in said and _epi("EP8")["status"] == "SCHEDULED", said
    again = [r for r in _decided("EP8") if r["status"] == "OPEN"]
    assert len(again) == 1 and "could NOT be taken down" in again[0]["text"] and "studio.youtube.com/video/ytEP8/edit" in again[0]["text"], again
    assert json.loads(again[0]["buttons"]) == [["Take it down", "UNPOST EP8"]]
    monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: (_ for _ in ()).throw(RuntimeError("YouTube does not answer")))
    ok, note = DS.route("UNPOST|EP8"); assert not ok and "could NOT be made private" in note and _epi("EP8")["status"] == "SCHEDULED"
    monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: True)
    ok, note = DS.route("UNPOST|EP8"); assert ok and "is private again. Nothing was deleted." in note and _epi("EP8")["status"] == "HELD_BY_OWNER"
    assert [json.loads(r["buttons"]) for r in _decided("EP8") if r["status"] == "OPEN"] == [[["Approve", "APPROVE EP8"]]]      # no open row still says it goes public or offers a take-down that is done; U1 J 239: the one open row is his Approve (the stand-in reads it private: never public)

def test_the_card_names_the_day_and_a_moved_slot_its_true_reason(monkeypatch, setting):
    """R22 (2), THE WORDS HE READS (two sentences made true at the finish). The card said "from <HH:MM> on" with no day, though his silence can be taken
    72 hours later; and a slot that moved because ANOTHER video stood on it was told as "had passed before the pipeline could act"."""
    import re
    slot, sched = _ep8(monkeypatch, setting, hours=120.0)
    CON.await_approval("EP8", "ytEP8", slot, "s"); t = _kind("creative_review", "EP8")[0]["text"]
    assert re.search(r"approved by your silence from [A-Z][a-z]{2} \d{1,2} [A-Z][a-z]{2}, \d{1,2}:\d{2} [ap]m on - at the pipeline's next run", t), t      # JOINB: W7 (cd7ce41) - his one clock form, "Tue 15 Dec, 6:03 pm"
    core.store().append("Episodes", [{"episode_id": "EPB", "status": "SCHEDULED", "yt_id": "ytB", "slot_et": slot, "title": "B"}])
    NT.expire_defaults(now=_later(73)); d = _decided("EP8")[0]["text"]
    assert _epi("EP8")["slot_et"] != slot and "was given to another video meanwhile" in d and "had passed" not in d and CON._ist(slot) in d, d

def test_with_the_switch_off_silence_approves_nothing(monkeypatch, setting):
    """R22 (2 c), the older path (a missing test: `contract.register` gives `creative_review` a default handler in BOTH states of the switch). With
    TWO_SCREENS_ON FALSE the card is today's - 72 hours, "stays private" - and at its expiry nothing is approved, scheduled or told; no sweep acts."""
    slot, sched = _ep8(monkeypatch, setting); setting("TWO_SCREENS_ON", "FALSE")
    CON.await_approval("EP8", "ytEP8", slot, "s"); r = _kind("creative_review", "EP8")[0]
    assert r["default_action"] == "stays private" and abs((core.parse_iso(r["expires_at"]) - core.parse_iso(r["created"])).total_seconds() / 3600 - 72) < 0.05
    assert "approved by your silence" not in r["text"]
    NT.expire_defaults(now=_later(73)); assert CON.review_sweep() == 0
    assert _epi("EP8")["status"] == "AWAITING_APPROVAL" and sched == [] and not _decided("EP8") and _row(r["id"])["status"] == "DEFAULTED"
    slot9, sched9 = _ep8(monkeypatch, setting, ep="EP9"); CON.await_approval("EP9", "ytEP9", slot9, "s")      # R1-291 (1): a card SENT with the switch on, expired after it was set FALSE
    c9 = _kind("creative_review", "EP9")[0]; assert c9["default_action"] == "approved by your silence", c9
    setting("TWO_SCREENS_ON", "FALSE"); NT.expire_defaults(now=_later(73))
    assert _epi("EP9")["status"] == "AWAITING_APPROVAL" and sched9 == [] and not _decided("EP9") and CON.review_sweep() == 0

def test_the_newest_row_is_the_last_written_even_inside_one_clock_tick(monkeypatch, setting):
    """R1-224 (G4a's pins, 20 Nov 2026): on a clock that ticks in milliseconds (Windows) two ids of one tick are ordered only by `_new_id`'s counter,
    and it wraps 99 -> 00 - the larger id is then the OLDER row. `said_key`'s newest open row is the last one written, never the largest id: with every
    new id smaller than the one before, A, B, A and a corrected brief still come out right."""
    import itertools
    c = itertools.count(10 ** 22 - 1, -1); monkeypatch.setattr(NT, "_new_id", lambda: "A" + str(next(c)).zfill(22))
    test_two_different_messages_of_one_kind_on_one_day_both_stand(monkeypatch, setting)
    test_a_second_brief_on_one_day_is_its_own_row(monkeypatch, setting)

# ------------------------------------------------------------------ FINISHED BY OPUS (PART F, R1-150): the corrections of step 8a after the third code reader (CR-8a)
def test_a_refused_take_down_from_a_screen_raises_an_alarm_and_keeps_the_button(monkeypatch, setting):
    """CR-8a-1 (PART F, CF-1, on PART C's CC-4): "Take it down" on the road the screens use - the dashboard's ACT|<id>|0 -> notify.answer ->
    contract._answer UNPOST. When YouTube refuses the change or does not answer, an ALARM tells him at once with the Studio link (CC-4's answer and
    its new row with the button stand); his word is kept as his verdict "down" (R1-153), the status untouched; the take-down that works closes that
    alarm and every decided_post row of the video."""
    from whatifs.org import verdicts as VER
    got = []; monkeypatch.setattr(VER, "record", lambda ref, v, text="", via="": got.append((ref, v, via)))
    slot, _s = _ep8(monkeypatch, setting, status="SCHEDULED")
    post = NT.send("decided_post", "Title EP8 was approved by your silence and goes public at Sat 21 Nov 20:30.", [("Take it down", "UNPOST EP8")], tier="week",
                   episode="EP8", expires_h=168, dedupe_key=f"decided|EP8|{slot}")
    alarm = lambda: [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "uploads_private|takedown|EP8"]
    monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: False)
    _ok, said = DS.route(f"ACT|{post}|0")
    assert "could NOT be made private" in said and _epi("EP8")["status"] == "SCHEDULED", said
    a = alarm(); assert len(a) == 1 and a[0]["kind"] == "uploads_private" and a[0]["status"] == "OPEN" and "studio.youtube.com/video/ytEP8/edit" in a[0]["text"], a
    assert got == [("EP8", "down", "hold")], got
    again = [r for r in _decided("EP8") if r["status"] == "OPEN"]; assert len(again) == 1 and json.loads(again[0]["buttons"]) == [["Take it down", "UNPOST EP8"]], again
    monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: (_ for _ in ()).throw(RuntimeError("YouTube does not answer")))
    _ok, said = DS.route(f"ACT|{again[0]['id']}|0")
    assert "could NOT be made private" in said and len(alarm()) == 1 and int(alarm()[0]["count"]) == 2, alarm()
    monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: True)
    retry = [r for r in _decided("EP8") if r["status"] == "OPEN"]; assert len(retry) == 1, retry
    _ok, said = DS.route(f"ACT|{retry[0]['id']}|0")
    assert "is private again" in said and _epi("EP8")["status"] == "HELD_BY_OWNER" and alarm()[0]["status"] == "ANSWERED", (said, alarm())
    assert [json.loads(r["buttons"]) for r in _decided("EP8") if r["status"] == "OPEN"] == [[["Approve", "APPROVE EP8"]]]      # U1 J 239: the one open row is his Approve (never public)

def test_a_video_youtube_kept_on_its_schedule_is_never_told_it_can_be_stopped(monkeypatch, setting):
    """CR-8a-1b (PART F, CF-1b; P33 / OC-2): `await_approval` did not read `yt_set_privacy`'s answer - a video YouTube kept on its schedule was marked
    AWAITING_APPROVAL, went public on its slot unreviewed, and the card told him "Until the slot you can still stop it". Now a hold row tells him at once
    (the Studio link; his silence waits for its Done) and the card never says he can stop it - for a refusal and for a raise."""
    slot, _s = _ep8(monkeypatch, setting, status="UPLOADED")
    monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: False)
    CON.await_approval("EP8", "ytEP8", slot, "'Title EP8'.")
    card = _kind("creative_review", "EP8")[0]; assert "you can still stop it" not in card["text"] and "(private)" not in card["text"], card["text"]
    h = [r for r in _kind("contract_hold", "EP8") if r["dedupe_key"] == "unscheduled|EP8"]
    assert len(h) == 1 and "still on YouTube's schedule" in h[0]["text"] and "studio.youtube.com/video/ytEP8/edit" in h[0]["text"] and h[0]["tier"] == "now", h
    assert CON.clear_to_post("EP8")[0] is False                                                       # his silence waits for his Done
    monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: (_ for _ in ()).throw(RuntimeError("YouTube does not answer")))
    slot9, _s9 = _ep8(monkeypatch, setting, ep="EP9", status="UPLOADED"); CON.await_approval("EP9", "ytEP9", slot9, "s")
    assert [r for r in _kind("contract_hold", "EP9") if r["dedupe_key"] == "unscheduled|EP9"] and "you can still stop it" not in _kind("creative_review", "EP9")[0]["text"]

def test_a_card_that_said_stays_private_is_never_approved_by_silence(monkeypatch, setting):
    """CR-8a-2 (PART F, CF-2): `_review_silence` and `review_sweep` never read the card's default. A creative_review card of the older path - sent while
    TWO_SCREENS_ON was FALSE, "stays private" - was approved at the first sweep once the switch was on (and at its expiry when it expired with the switch
    on). Only a card that said "approved by your silence" is ever approved by it; and a card sent with the switch on that expires with it off approves nothing."""
    slot, sched = _ep8(monkeypatch, setting); setting("TWO_SCREENS_ON", "FALSE")
    CON.await_approval("EP8", "ytEP8", slot, "s"); NT.expire_defaults(now=_later(73)); setting("TWO_SCREENS_ON", "TRUE")
    assert CON.review_sweep() == 0 and _epi("EP8")["status"] == "AWAITING_APPROVAL" and sched == [] and not _decided("EP8")
    slot9, sched9 = _ep8(monkeypatch, setting, ep="EP9"); setting("TWO_SCREENS_ON", "FALSE")
    CON.await_approval("EP9", "ytEP9", slot9, "s"); setting("TWO_SCREENS_ON", "TRUE"); NT.expire_defaults(now=_later(73))
    assert _epi("EP9")["status"] == "AWAITING_APPROVAL" and sched9 == [] and not _decided("EP9")
    slot10, sched10 = _ep8(monkeypatch, setting, ep="EP10"); CON.await_approval("EP10", "ytEP10", slot10, "s")
    setting("TWO_SCREENS_ON", "FALSE"); NT.expire_defaults(now=_later(73))
    assert _epi("EP10")["status"] == "AWAITING_APPROVAL" and sched10 == [] and not _decided("EP10")

def test_one_failing_video_never_stops_the_others_and_every_no_is_told(monkeypatch, setting):
    """CR-8a-3 (PART F, CF-3): `review_sweep` had no try a video - one video whose scheduling raised stopped the sweep at every tick for every video after
    it; `approve_by_silence` closed his "not approved" row BEFORE `approve` ran, so a raise or "no free slot found" left Needs you empty while nothing was
    approved, and such an answer was returned with no row. Now the others go out, and the one `silence|` row says the reason of the last try."""
    slot, sched = _ep8(monkeypatch, setting); slot9, sched9 = _ep8(monkeypatch, setting, ep="EP9")
    monkeypatch.setattr(LAU, "uploads_open", lambda: False)
    CON.await_approval("EP8", "ytEP8", slot, "s"); CON.await_approval("EP9", "ytEP9", slot9, "s"); NT.expire_defaults(now=_later(15))
    monkeypatch.setattr(LAU, "uploads_open", lambda: True)
    def sched_(vid, at):
        if vid == "ytEP8": raise RuntimeError("video ytEP8 not found")
        sched9.append((vid, at)); return True
    monkeypatch.setattr(PUB8, "yt_schedule", sched_)
    assert CON.review_sweep() == 1 and _epi("EP9")["status"] == "SCHEDULED" and _epi("EP8")["status"] == "AWAITING_APPROVAL"
    sil = lambda: [r for r in _kind("contract_hold", "EP8") if r["dedupe_key"] == "silence|EP8" and r["status"] == "OPEN"]
    assert len(sil()) == 1 and "approve failed" in sil()[0]["text"] and "video ytEP8 not found" in sil()[0]["text"], sil()
    assert "stays private" not in sil()[0]["text"] and "MAY ALREADY HAVE IT ON ITS SCHEDULE" in sil()[0]["text"] and "studio.youtube.com/video/ytEP8/edit" in sil()[0]["text"] and _kind("creative_review", "EP8")[-1]["answer"].startswith("not approved - YouTube may already have it on its schedule: approve failed"), (sil(), _kind("creative_review", "EP8")[-1]["answer"])      # R1-233: a raise in or after `yt_schedule` cannot tell what YouTube kept
    monkeypatch.setattr(CON, "approve", lambda ep: "no free slot found")
    assert CON.review_sweep() == 0 and len(sil()) == 1 and "no free slot found" in sil()[0]["text"], sil()
    NT.send("contract_hold", "Title EP8 is still on YouTube's schedule.", [("Done", "OK")], tier="now", urgent=True, episode="EP8", dedupe_key="unscheduled|EP8")      # CF-1b's hold, open
    assert CON.review_sweep() == 0 and len(sil()) == 1 and "STILL ON YOUTUBE'S SCHEDULE" in sil()[0]["text"] and "stays private" not in sil()[0]["text"], sil()

def test_the_no_row_tells_the_reason_of_now_and_his_approve_asks_again(monkeypatch, setting):
    """CR-8a-5 (PART F, CF-5): (a) the `silence|` row kept its FIRST reason while it was open (a later reason was swallowed by its key) and his Approve on
    it skipped every check - now a changed reason rewrites it, and his Approve asks the checks again (a "no" is told, never approved over); (b) a card
    whose video left the review by another road sent a "Needs you" row with Approve - now nothing (V1c's C12 on this road); (c) KILL typed on a video
    waiting for approval was never read (`kill_check` skips it) - now it holds."""
    slot, sched = _ep8(monkeypatch, setting); monkeypatch.setattr(LAU, "uploads_open", lambda: False)
    CON.await_approval("EP8", "ytEP8", slot, "s"); NT.expire_defaults(now=_later(15))
    sil = lambda ep="EP8": [r for r in _kind("contract_hold", ep) if r["dedupe_key"] == f"silence|{ep}" and r["status"] == "OPEN"]
    assert len(sil()) == 1 and "uploads are not confirmed open yet" in sil()[0]["text"]
    monkeypatch.setattr(LAU, "uploads_open", lambda: True); core.store().update("Episodes", "episode_id", "EP8", {"kids_check": core.iso() + " True"})
    CON.review_sweep(); s = sil()
    assert len(s) == 1 and "made for kids" in s[0]["text"] and "uploads" not in s[0]["text"], s
    said = NT.answer(s[0]["id"], "APPROVE EP8")
    assert said.startswith("Not approved: YouTube marked it made for kids") and _epi("EP8")["status"] == "AWAITING_APPROVAL" and sched == [], said
    assert len(sil()) == 1 and "made for kids" in sil()[0]["text"]
    core.store().update("Episodes", "episode_id", "EP8", {"kids_check": core.iso() + " False"})
    said = NT.answer(sil()[0]["id"], "APPROVE EP8"); assert said.startswith("approved") and _epi("EP8")["status"] == "SCHEDULED", said
    slot9, sched9 = _ep8(monkeypatch, setting, ep="EP9"); CON.await_approval("EP9", "ytEP9", slot9, "s")
    core.store().update("Episodes", "episode_id", "EP9", {"status": "SCHEDULED"})                         # it left the review by another road
    NT.expire_defaults(now=_later(15))
    assert not _kind("contract_hold", "EP9") and sched9 == [] and not _decided("EP9")
    slot10, sched10 = _ep8(monkeypatch, setting, ep="EP10", kill="KILL"); CON.await_approval("EP10", "ytEP10", slot10, "s")
    NT.expire_defaults(now=_later(15))
    assert _epi("EP10")["status"] == "AWAITING_APPROVAL" and sched10 == [] and len(sil("EP10")) == 1 and "KILL" in sil("EP10")[0]["text"]

def test_the_cards_last_sentence_survives_a_long_self_review(monkeypatch, setting):
    """CR-8a-6 (g) (PART F, CF-6): `notify.send` keeps 1,500 characters of a row's text, and the review card's LAST sentence - when his silence is taken
    and how to stop the video - was the part a long self-review cut. The self-review is cut, never that sentence or the link."""
    slot, _s = _ep8(monkeypatch, setting)
    CON.await_approval("EP8", "ytEP8", slot, "'Title EP8'. " + "x" * 2000)
    t = _kind("creative_review", "EP8")[0]["text"]
    assert len(t) <= 1500 and t.endswith("Until the slot you can still stop it: Decided for you, Take it down.") and "studio.youtube.com/video/ytEP8/edit" in t, t[-300:]

# ------------------------------------------------------------------ CF-7 (R1-162; J13's OPEN): his Hold, his KILL while YouTube still has the video on its schedule
def test_his_hold_while_youtube_kept_the_video_on_its_schedule_asks_youtube_again_and_never_says_private(monkeypatch, setting):
    """CF-7 (a) (J13, PART F's EDIT 10): while CF-1b's `unscheduled|<ep>` hold is open, his Hold on the card and "Keep it private" on the `silence|` row
    answered "<ep> stays private" and touched nothing on YouTube - the video went public at its slot. Now, on the screens' own road (ACT -> notify.answer ->
    _answer HOLDREVIEW), his Hold asks YouTube once more: refused (False or a raise) - his verdict "down" kept, the hold left open, the answer says NOT private
    with the Studio link, an alarm; agreed - today's status and answer, the hold and the alarm closed."""
    from whatifs.org import verdicts as VER
    got = []; monkeypatch.setattr(VER, "record", lambda ref, v, text="", via="": got.append((ref, v, via)))
    slot, _s = _ep8(monkeypatch, setting, status="UPLOADED")
    asked = []; monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: asked.append((vid, p)) or False)
    CON.await_approval("EP8", "ytEP8", slot, "'Title EP8'.")                                        # CF-1b: YouTube kept it - the hold is open
    hold = lambda: [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "unscheduled|EP8"]
    alarm = lambda: [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "uploads_private|hold|EP8"]
    card = _kind("creative_review", "EP8")[0]; assert json.loads(card["buttons"])[1] == ["Hold", "HOLDREVIEW EP8"]
    _ok, said = DS.route(f"ACT|{card['id']}|1")                                                    # his Hold, as the screens send it
    assert said.startswith("NOT private: YouTube still has Title EP8 on its schedule") and "studio.youtube.com/video/ytEP8/edit" in said, said
    assert asked == [("ytEP8", "private"), ("ytEP8", "private")] and _epi("EP8")["status"] == "AWAITING_APPROVAL" and got == [("EP8", "down", "hold")], (asked, got)
    a = alarm(); assert len(a) == 1 and a[0]["kind"] == "uploads_private" and a[0]["status"] == "OPEN" and "studio.youtube.com/video/ytEP8/edit" in a[0]["text"], a
    assert len(hold()) == 1 and hold()[0]["status"] == "OPEN"
    keep = lambda: NT.send("contract_hold", "Title EP8 was not approved by your silence: x. It is STILL ON YOUTUBE'S SCHEDULE.", [("Approve", "APPROVE EP8"),
                                                                                                                              ("Keep it private", "HOLDREVIEW EP8")], tier="now", episode="EP8", dedupe_key="silence|EP8")
    monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: (_ for _ in ()).throw(RuntimeError("YouTube does not answer")))
    _ok, said = DS.route(f"ACT|{keep()}|1")                                                         # "Keep it private" on the silence| row, YouTube not answering
    assert said.startswith("NOT private:") and len(alarm()) == 1 and int(alarm()[0]["count"]) == 2 and hold()[0]["status"] == "OPEN", (said, alarm())
    monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: asked.append((vid, p)) or True)
    _ok, said = DS.route(f"ACT|{keep()}|1")                                                         # YouTube takes it: today's answer, the hold and the alarm closed
    assert said == "EP8 stays private" and _epi("EP8")["status"] == "HELD_BY_OWNER" and asked[-1] == ("ytEP8", "private"), said
    assert hold()[0]["status"] == "ANSWERED" and alarm()[0]["status"] == "ANSWERED" and got == [("EP8", "down", "hold")] * 3, (hold(), alarm(), got)


def test_his_kill_counts_only_when_youtube_agreed_and_reaches_a_video_youtube_kept_on_its_schedule(monkeypatch, setting):
    """CF-7 (b): `kill_check` wrote KILLED without reading `yt_set_privacy`'s answer and reached only SCHEDULED/HELD/UPLOADED. Now KILLED only when YouTube
    agreed; a refusal raises the alarm and his KILL stays for the next tick; a video whose `unscheduled|<ep>` hold is open is reached whatever its status."""
    from whatifs import manage as MG
    slot, _s = _ep8(monkeypatch, setting, status="UPLOADED", kill="KILL")
    _ep8(monkeypatch, setting, ep="EP9", status="SCHEDULED", kill="KILL")
    asked = []; monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: asked.append(vid) or False)
    CON.await_approval("EP8", "ytEP8", slot, "s"); asked.clear()                                    # EP8: AWAITING_APPROVAL, CF-1b's hold open
    alarm = lambda ep: [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"uploads_private|kill|{ep}"]
    MG.kill_check()
    assert _epi("EP9")["status"] == "SCHEDULED" and _epi("EP8")["status"] == "AWAITING_APPROVAL" and sorted(asked) == ["ytEP8", "ytEP9"], asked
    assert all(len(alarm(ep)) == 1 and alarm(ep)[0]["status"] == "OPEN" and f"studio.youtube.com/video/yt{ep}/edit" in alarm(ep)[0]["text"] for ep in ("EP8", "EP9"))
    assert _epi("EP8")["kill"] == "KILL" and _epi("EP9")["kill"] == "KILL"                          # his KILL stays for the next tick
    monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: asked.append(vid) or True); MG.kill_check()
    assert _epi("EP8")["status"] == "KILLED" and _epi("EP9")["status"] == "KILLED" and alarm("EP8")[0]["status"] == "ANSWERED" and alarm("EP9")[0]["status"] == "ANSWERED"
    assert [r["status"] for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "unscheduled|EP8"] == ["ANSWERED"]

def test_keep_it_private_on_a_row_that_says_youtube_may_have_it_asks_youtube(monkeypatch, setting):
    """R1-234 (R1-233 (5)): a raise of `approve` - in or after `yt_schedule` - leaves a `silence|` row saying YouTube MAY already have the video on its
    schedule. His "Keep it private" on that row (`notify.answer` closes the row BEFORE `hold_review` runs) asks YouTube to make it private - it never
    answers "stays private" of a video nobody asked YouTube about."""
    slot, sched = _ep8(monkeypatch, setting); monkeypatch.setattr(LAU, "uploads_open", lambda: True)
    monkeypatch.setattr(PUB8, "yt_schedule", lambda vid, at: (_ for _ in ()).throw(RuntimeError("YouTube timed out after it took the time")))
    CON.await_approval("EP8", "ytEP8", slot, "s")
    asked = []; monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: asked.append((vid, p)) or True)
    NT.expire_defaults(now=_later(15))
    sil = [r for r in _kind("contract_hold", "EP8") if r["dedupe_key"] == "silence|EP8" and r["status"] == "OPEN"]
    assert len(sil) == 1 and "MAY ALREADY HAVE IT ON ITS SCHEDULE" in sil[0]["text"] and _epi("EP8")["status"] == "AWAITING_APPROVAL", sil
    said = NT.answer(sil[0]["id"], "HOLDREVIEW EP8")
    assert asked == [("ytEP8", "private")] and said == "EP8 stays private" and _epi("EP8")["status"] == "HELD_BY_OWNER", (asked, said)

# ------------------------------------------------------------------ PART J (R1-184; OF-6 = CF-7 (c)): a pause reaches a waiting video YouTube kept on its schedule
def test_a_pause_takes_a_waiting_video_youtube_kept_on_its_schedule_private_and_never_schedules_it(monkeypatch, setting):
    """CJ-1 (OF-6): a pause's `hold_scheduled` reached only SCHEDULED - a video waiting for his approval that YouTube kept on its schedule (CF-1b's open
    `unscheduled|<ep>` hold) went public on its slot through the pause. Now the pause asks YouTube and reads the answer: refused (False or a raise),
    nothing is touched and ONE alarm with the Studio link says so; taken private, it stays AWAITING_APPROVAL - never HELD, so the pause's end never
    schedules a video he did not approve - and the hold and the alarm close."""
    from whatifs import manage as MG
    _ep8(monkeypatch, setting); _, sched = _ep8(monkeypatch, setting, ep="EP9")                    # EP9 waits too, with no hold: YouTube took it private at its upload
    NT.send("contract_hold", "Title EP8 is still on YouTube's schedule: YouTube did not accept the change to private. Set it to Private in YouTube Studio, then "
            "tap Done: https://studio.youtube.com/video/ytEP8/edit", [("Done", "OK")], tier="now", urgent=True, episode="EP8", dedupe_key="unscheduled|EP8")   # CF-1b's hold, in await_approval's form
    asked = []; monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: asked.append((vid, p)) or False)
    rows = lambda key: [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == key]
    assert MG.hold_scheduled("paused") == 0 and asked == [("ytEP8", "private")], asked              # the pause asks YouTube of the video it kept - only of that one
    assert _epi("EP8")["status"] == "AWAITING_APPROVAL" and _epi("EP9")["status"] == "AWAITING_APPROVAL" and "made private" not in str(_epi("EP8").get("notes"))
    al = rows("uploads_private|pause|EP8")
    assert len(al) == 1 and al[0]["status"] == "OPEN" and "studio.youtube.com/video/ytEP8/edit" in al[0]["text"] and "did NOT" in al[0]["text"]
    assert [r["status"] for r in rows("unscheduled|EP8")] == ["OPEN"]                                # refused: the hold stays open
    def boom(vid, p): asked.append((vid, p)); raise RuntimeError("quota")
    monkeypatch.setattr(PUB8, "yt_set_privacy", boom)
    assert MG.hold_scheduled("paused") == 0 and len(rows("uploads_private|pause|EP8")) == 1        # a raise is a refusal too, counted on the same alarm
    assert _epi("EP8")["status"] == "AWAITING_APPROVAL" and [r["status"] for r in rows("unscheduled|EP8")] == ["OPEN"]
    monkeypatch.setattr(PUB8, "yt_set_privacy", lambda vid, p: asked.append((vid, p)) or True)
    assert MG.hold_scheduled("paused") == 1 and asked[-1] == ("ytEP8", "private")
    e = _epi("EP8"); assert e["status"] == "AWAITING_APPROVAL" and "made private: paused" in str(e.get("notes"))   # never HELD: it still waits for his approval
    assert [r["status"] for r in rows("unscheduled|EP8")] == ["ANSWERED"] and [r["status"] for r in rows("uploads_private|pause|EP8")] == ["ANSWERED"]
    MG.resume_held()
    assert sched == [] and _epi("EP8")["status"] == "AWAITING_APPROVAL"                             # the pause's end schedules nothing he did not approve
    assert MG.hold_scheduled("paused") == 0                                                          # the hold is closed: the next paused tick asks nothing
