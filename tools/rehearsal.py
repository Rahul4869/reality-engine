"""Full offline rehearsal: setup -> voices -> tick -> produce -> release -> trends -> learn -> brief with fake models, images and voice; proves every stage connects at zero cost. See docs/CURRENT/SYSTEM.md."""
import os, re, json, shutil, contextlib, datetime as dt
import numpy as np
from whatifs import checkpoint as CK

# U1Q-256 (V4 audit F10): the rehearsal month's decision (rule SHORT_ARMS: metric shorts_engaged_first_days, board shorts, up) as he must read it - typed here,
# never read from strategy.text_of, so a text_of that drops or garbles the sentence fails the rehearsal and tests/test_v12_u1fix_256.py
STRATEGY_TOLD_TAIL = ". It should move the Shorts views that count: the views a Short holds in its first days up. Nothing to do - tap Undo to take it back."

PRETEND_CHANNEL = "ours"      # the offline stand-in's channel (publish.channel_print): every walk writes it into YT_CHANNEL_OURS before Setup, which marks it
OLD_ROAD = {"STORY_ON": "FALSE", "STORY_NEW_TITLE_ON": "FALSE", "FREE_MOTION_ON": "TRUE", "MAKER_LINE_ON": "TRUE", "PROGRAM_UPLOADS_ON": "TRUE"}      # NAMED test settings (24 Dec 2026): the story road is what ships; the rehearsal, the demo, the sweep and the simulator's older lives walk the older road beside it (tests/test_ships_24dec.py)

class ToneVoice:
    SR = 24000
    def __init__(self): self.packs = {"NARRATOR": 150}; self.pack = 150
    def register_speaker(self, speaker, blend): self.packs[str(speaker).upper()] = {"DIRECTOR": 110, "SKEPTIC": 210}.get(str(speaker).upper(), 150)    # two different pitches stand in for two voices
    def synth(self, text, speed, speaker="NARRATOR"):
        f0 = self.packs.get(str(speaker).upper(), 150)
        n = int(max(0.4, len(text) * 0.058 / speed) * self.SR); t = np.arange(n) / self.SR
        a = (0.25 * np.sin(2 * np.pi * f0 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.3 * t))).astype(np.float32)
        a = np.concatenate([np.zeros(1800, np.float32), a, np.zeros(2400, np.float32)])
        ws = text.split(); d = (n / self.SR) / max(1, len(ws))
        return a, [{"w": x, "s": 0.075 + i * d, "e": 0.075 + (i + 1) * d} for i, x in enumerate(ws)]

from whatifs.core import S, TABS

def near_a_hit(rows, now=None):
    """List 2, row 4 (23 Dec 2026): the offline world has a live hit of others too - these bench rows answer it, so the topic road (whatifs/topicroad.py) puts them first while its judge
    has no proof. The families stay as they are."""
    from whatifs.core import now_utc, store
    now = now or now_utc(); vid = "standinhit1"
    if not any(r.get("video_id") == vid for r in store().rows("Small_Watch")):
        store().append("Small_Watch", [{"id": "SWstandin", "ts": iso_of(now), "ring": "seed", "channel": "stand-in", "video_id": vid, "title": "Stand-in hit", "length_s": 50, "age_d": 9, "views": 3000000, "published": iso_of(now - dt.timedelta(days=9))}])
    return [dict(r, demand_json=json.dumps({"video_id": vid, "views": 3000000})) for r in rows]

def iso_of(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def stand_in_judge(stack=None, hold=()):
    """JOB 26 T11/T12: the offline stand-in of the film judge (fake mode only - the real judge is its own job). It writes the calibration row the
    starts ask for (form "stand-in") and, at the door, a pass for the cut about to go out, unless the film is in `hold` (that film meets the door with
    no verdict and must be held). Undone by `stack` (an ExitStack) when given."""
    from whatifs import core as C, publicdoor as D, release as R
    assert C.FAKE, "the stand-in judge exists in fake mode only"
    from whatifs import formats as F
    from whatifs import filmjudge as FJ_D          # JOB 39: the design row below
    for f in [x for x in F.SHORTS if x != "D"] + ["D"]:      # STAGE 1 D12: a Short asks the judge of its OWN form - the stand-in is calibrated for every form of the table (form D's row the newest)
        D._put("JUDGE-" + f, D.CALIBRATED, "pass", {"form": "stand-in", "version": D._judge_version() or "stand-in", "mark": 0, "marks": [], "rupees": 0, "run": "rehearsal"})
        D._put(f"JUDGE-{f}-design", FJ_D.DESIGN_FEATURE, "pass", {"form": f, "door_version": D._judge_version(), "design_version": FJ_D.design_version(), "marks": "test", "rupees": 0, "run": "rehearsal"})          # JOB 39: the M4 caller patch - the door also needs a passing design row (filmjudge.design_ready)
    from whatifs import stillsproof as SPF_R; D._put(D.STILLS_EP, D.STILLS_PROOF, "pass", {"version": SPF_R.version(), "marks": "test", "rupees": 0, "run": "rehearsal"})      # MOVED BY JOB 45: the door also needs a passing stills proof row
    kinds = D.JUDGED_KINDS; D.JUDGED_KINDS = kinds + tuple(k for k in ("long", "compilation", "casefiles") if k not in kinds)      # C2: the stand-in passes every kind at the door, so every kind may start here
    if stack is not None: stack.callback(setattr, D, "JUDGED_KINDS", kinds)
    C.set_setting("GEMINI_FUNDED_USD", "1000")      # G2 (22 Dec 2026): the offline Sheet has told Google's balance; the door with an empty one has its own tests (tests/test_google_balance_22dec.py)
    real = D.may_go_public
    def door(film_id, road, path=None, kind="short", now=None, vid=""):
        fid = str(film_id or "")
        if fid and fid not in hold and not fid.startswith(D.SAMPLE) and not D.his_refusal(fid) and not D._rows(fid, D.VERDICT) and kind != "carousel":
            try: dig = R.sha(path) if path else D.sent_digest(fid, vid)
            except Exception: dig = ""
            if dig: D.record(fid, "pass", {"judge": "stand-in"}, dig, "stand-in")
        return real(film_id, road, path, kind, now, vid)
    D.may_go_public = door
    if stack is not None: stack.callback(setattr, D, "may_go_public", real)
    return real

DOOR_REAL = [None]        # JOB 26 T11: the real door while the stand-in judge stands in front of it

STRATEGY_SAID = []        # v12 V4: the CEO's month as the rehearsal walked it - the sweep's rehearsal branch takes these words

def eye_good(st, sid, when=None, hours=None, who="dash"):
    """PART O O3 at the tools join (the desk's ruling): with SHORT_EYE_ON a checked Short is handed to his eye, not to Publishing. With the switch on
    this asserts it - status AWAITING_APPROVAL, ONE ready card (Good / Don't publish and the line of what his silence does after `hours`, by default
    SHORT_EYE_WAIT_H), nothing on any platform (no release record, no YouTube id, nothing in the offline uploader) - then answers Good through the
    product's own answer route (notify.answer: the function a dashboard or WhatsApp tap reaches), Publishing's clock at `when` (the moment he taps,
    as SH.run's `now` is the moment it was made; None = now). Off, or no Short: nothing is done. Returns the answer's words ("" when nothing)."""
    from whatifs import notify as NT, release as REL, touches as TO
    from whatifs.core import WORK, parse_iso
    if not sid or not TO.eye_on(): return ""
    row = next((x for x in st.rows("Specials") if x.get("id") == sid), {})
    cards = [x for x in st.rows("Owner_Actions") if x.get("episode_id") == sid and x.get("kind") == "special_ready"]
    t0 = parse_iso(cards[0].get("created")) if len(cards) == 1 else None      # the uploader's files of this id written since his card (a folder shared with an earlier Sheet may hold an older one)
    up = os.path.join(WORK, "_platform"); sent = [f for f in (os.listdir(up) if os.path.isdir(up) else []) if sid in f and (t0 is None or os.path.getmtime(os.path.join(up, f)) >= t0.timestamp())]
    line = f"If you do nothing for {float(S('SHORT_EYE_WAIT_H', float) if hours is None else hours):g} hours it is posted by your silence"
    assert row.get("status") == "AWAITING_APPROVAL" and not row.get("yt_id") and not REL.records(sid) and not sent, ("O3: the checked Short was not handed to his eye, or something of it is out already", sid, row.get("status"), row.get("yt_id"), sent)
    assert len(cards) == 1 and json.loads(cards[0].get("buttons") or "[]") == [["Good", f"SPECIAL GOOD {sid}"], ["Don't publish", f"SPECIAL STOP {sid}"]] and line in str(cards[0].get("text")), \
        ("O3: not ONE ready card with Good / Don't publish and its silence line", sid, [(c.get("buttons"), str(c.get("text"))[:240]) for c in cards])
    real = REL.now_utc
    if when is not None: REL.now_utc = lambda: when      # the rehearsal's time travel, as SH.run(now=...): Publishing releases at the moment of his tap
    try: return str(NT.answer(cards[0]["id"], f"SPECIAL GOOD {sid}", who=who))
    finally: REL.now_utc = real

def desk_late(now=None):
    """v12 B9 (step 9): a late input of his walked end to end by the CAP's road (the second of desk.LATE's reasons needs no failing model): with
    DESK_MONTHLY_CAP_INR at 0 the input waits for the 1st; one tick past its hour (and its grace) he is told ONCE on "Needs you", a second tick tells
    nothing more, and check owner_memos_honoured finds nothing. The cap is put back as it was. Returns the report line."""
    from whatifs.core import set_setting, store, now_utc, parse_iso
    from whatifs.org import desk as DESK
    if not DESK.clock_on():
        return "desk: the clock is off (" + (", ".join(c for c in ("STRATEGY_ON", "DESK_CLOCK_ON", "TWO_SCREENS_ON") if not S(c, bool)) or "DESK_CLOCK_ON") + " FALSE) - the late input is not walked"      # CODEREVIEW_B9_2 A: names the cell(s) that are off (as contract.py:888 does); the caller prints the line, never a blank
    t0 = now or now_utc()
    def row(n): return next(r for r in store().rows("Owner_Desk") if str(r.get("n")) == str(n))
    old = S("DESK_MONTHLY_CAP_INR")
    try:
        set_setting("DESK_MONTHLY_CAP_INR", "0")
        n, line = DESK.take("Rehearsal: make the next Short about the deep sea", "sheet", now=t0)
        assert "You will have the answer with the morning message of" in line, line
        t1 = parse_iso(row(n)["due"]) + dt.timedelta(hours=S("DESK_LATE_GRACE_H", float), minutes=1)
        DESK.tick(t1); DESK.tick(t1 + dt.timedelta(minutes=30))
        told = [a for a in store().rows("Owner_Actions") if a.get("kind") == "desk_late" and f"Your input {n} " in str(a.get("text"))]
        assert len(told) == 1 and "this month's money" in told[0]["text"], told
        assert DESK.issues(t1) == [], DESK.issues(t1)
        t2 = t1 + dt.timedelta(hours=DESK.LATE_SLACK_H + 1); assert DESK.issues(t2) == [], DESK.issues(t2)      # FIX-B9a (CR-B9 item 12): past the check's slack too - only there can the "not told" rule fail
    finally: set_setting("DESK_MONTHLY_CAP_INR", old)
    return f"desk: input {n} waited for this month's money, he was told once on Needs you, check owner_memos_honoured PASS"

def gate_tick(slot):
    """v12 B-OWNER (step 10d, CD-11): the clock of the ONE planted tick of the long video's gate - thirty minutes before its slot, never before the
    slot's India midnight: his window speaks on the slot's India day only, and the rehearsal's slot is its start + 10 hours (00:00 to 00:29 India
    time for a start at 08:30 to 08:59 UTC). Always UTC."""
    from whatifs import notify as NT
    day = slot.astimezone(NT.IST).replace(hour=0, minute=0, second=0, microsecond=0)
    return max(slot - dt.timedelta(minutes=30), day).astimezone(dt.timezone.utc)

STAND_IN_EP = "EP209901010900"      # desk A3 (22 Dec): the long episode's id when none is given - tools/sweep.py's own first id (START), future-dated, so the same fake film at any hour (tests/test_a3_clock.py pins both)

def episode_id(ep_id=None):
    """The rehearsal's long episode id: the fixed one it is given (the sweep), else the one fixed stand-in. Never the run's clock: the fake pipeline is seeded
    by the id, so an id of the minute made a pull request red or green by the hour (PR #35, 20 Dec: EP202612200902 held at the final gate)."""
    return str(ep_id or STAND_IN_EP)

@contextlib.contextmanager
def replaying(ep_id):
    """U1 J 202 (#230): a REPLAY of a past id (its own minute is EARLIER than now) is judged as made on this Sheet. `runner.born_under_org` exempts an
    older, half-made episode on a real Sheet; in a replay's fresh store the whole film IS made under the organisation - only its stamp is old. For the
    length of the run this one id is "born under the organisation" (every other id asks the real function; restored in a `finally`). The wrap can
    only ADD judgement (N/A becomes judged). An id that is not in the past, or none, wraps nothing. `ORG_SINCE` is never moved (it would move every
    check that counts time since the install) and no production file changes."""
    from whatifs.org import runner as RUN
    from whatifs.core import now_utc
    m = re.match(r"^EP(\d{12})", str(ep_id or ""))
    try: t = dt.datetime.strptime(m.group(1), "%Y%m%d%H%M").replace(tzinfo=dt.timezone.utc) if m else None
    except ValueError: t = None
    if t is None or t >= now_utc().replace(second=0, microsecond=0):
        yield
        return
    real = RUN.born_under_org
    RUN.born_under_org = lambda ep: True if str(ep or "") == str(ep_id) else real(ep)
    print(f"REPLAY of a past id {ep_id}: the organisation's checks judge it as made on this Sheet.")
    try: yield
    finally: RUN.born_under_org = real

def observatory_week():
    """v12 V5 step 9 point 3 (redesign 10.9): THE OBSERVATORY'S WEEK, walked whole on A SHEET OF ITS OWN - a fresh LocalStore in the rehearsal's
    work folder, founded as setup founds one (the Palace seeded, the departments installed); the main Sheet's store and cells are put back in a
    finally. One trial at a time is V4's rule and the rehearsal month has used the slot on the main Sheet: the week is not bent around that rule.
    The organisation, Strategy and the engine on as tools/sweep.py:_strategy_of sets them (with its round (d)'s hand on the four keys a round may
    move, so the trial opens); seven channels watched, twelve pairs a week; one policy rule put into the Palace by "build". Returns its words."""
    from whatifs import core, observatory as OBS
    from whatifs.org import runner as ORG, board as BRD, strategy as STR, palace as PAL, memos as MEM
    core.flush_log(); keep = (core._store, core._settings_cache)          # FIX-V5a (CR 6): the log buffer too (flush_log flushes costs): no line crosses between the Sheets
    path = os.path.join(os.environ.get("WI_WORK", "rh"), "observatory_week.json")
    if os.path.exists(path): os.remove(path)
    try:
        core._store = core.LocalStore(path); core._store.ensure_tabs(); core._settings_cache = None
        st = core.store(); PAL.maintain(st); ORG.install(st)
        for k, v in (*OLD_ROAD.items(), ("STRATEGY_ON", "TRUE"), ("ARM_STAND_IN_ON", "TRUE"), ("PLAYBOOK_ON", "TRUE"), ("SHORT_FORMAT_FORCE", ""), ("SHORT_SHARE_S1", "40"), ("SHORT_SHARE_S2", "40"), ("SHORT_SHARE_S3", "20"), ("SHORT_SHARE_D", "0"),
                     ("OBSERVATORY_ON", "TRUE"), ("OBS_WATCHLIST", "lane:UCobs01,lane:UCobs02,near:UCobs03,near:UCobs04,far:UCobs05,far:UCobs06,far:UCobs07"),
                     ("OBS_PAIRS_PER_WEEK", "12")): core.set_setting(k, v)
        url = "https://support.google.com/youtube/answer/1311392"
        seed = next(x for x in PAL.seed_items()[0] if x.get("kind") == "policy_rule" and any(e.get("url") == url for e in x.get("evidence") or []))
        PAL.add({k: v for k, v in seed.items() if k != "id"}, "build", status="accepted", st=st)
        res = ORG.run("D2", "observe", OBS.run, budget="org"); out = getattr(res, "output", res)
        ORG.run("D3", "assess", BRD.assess, budget="org")
        for k in ("THINK_BOOST_VARIANTS", "STANDARD_MAX_LONG_PER_MONTH", "SHORTS_PER_MONTH", "SHORTS_PER_WEEK"): STR.hand(k, core.S(k))
        ORG.run("D1", "review", STR.review); STR.tell(); core.flush_costs()
        ps = st.rows(OBS.TAB); chans = {p.get("chan") for p in ps}
        assert len(ps) == 12 and len(chans) == 6 and "UCobs07" not in chans, f"the week did not collect 12 pairs from 6 channels and none from UCobs07: {len(ps)} pair(s) from {sorted(chans)}"
        assert all(p.get("state") == "watched" and p.get("sheet_hit") not in ("", "{}") and p.get("sheet_sib") not in ("", "{}") for p in ps), "a pair of the week has a sheet left empty"
        assert not [k for p in ps for k in p if "view" in k.lower()], "a row of the week holds a view count"
        cs = OBS.count(st, core.now_utc()); t29 = cs.get("t29") or {}
        assert out.get("patterns") == ["t29"] and (t29.get("a"), t29.get("n")) == (10, 10) and OBS.is_pattern(t29), f"the week did not find the one pattern camera_moving 10 of 10 from 6 channels: {out.get('patterns')}, t29 {t29}"
        assert out.get("refused") == [{"trait": "t18", "why": "7 differing pair(s): 10 are needed"}], f"the week did not refuse t18 for too few pairs: {out.get('refused')}"
        bs = [m["body"] if isinstance(m["body"], dict) else json.loads(m["body"] or "{}") for m in MEM.find(st) if m["type"] == "assessment_memo"]
        assert len(bs) == 1 and bs[0].get("verdict") == "test" and str(bs[0].get("canary") or "").startswith("rejected by"), f"the Board's verdict on the pattern memo is not test with its canary rejected: {[(b.get('verdict'), b.get('canary')) for b in bs]}"
        cd = [r for r in st.rows(STR.CAND) if r.get("filed_by") == "observatory"]
        assert len(cd) == 1 and json.loads(cd[0].get("policy") or "{}").get("url", "").startswith("https://support.google.com/youtube/"), f"the week did not file one candidate with a policy reading: {[(r.get('title'), r.get('policy')) for r in cd]}"
        tr = [r for r in st.rows("Decisions") if r.get("rule") == "TRIAL"]
        assert len(tr) == 1 and json.loads(tr[0].get("prediction") or "{}").get("metric") and not tr[0].get("observed") and not tr[0].get("scored"), f"the week did not open one trial with its prediction written before any result: {[(r.get('key'), r.get('prediction'), r.get('observed')) for r in tr]}"
        sa = [a for a in st.rows("Owner_Actions") if a.get("kind") == "strategy"]
        assert len(sa) == 1 and sa[0]["text"].startswith("Seen:") and '"Undo"' in str(sa[0].get("buttons")), f"the week did not send one line beginning Seen: with its Undo button: {[(a['text'][:80], a.get('buttons')) for a in sa]}"
        au = [a for a in st.rows("Org_Audit") if a.get("dept") == "D2" and a.get("trigger") == "observe"]
        assert au and all(a.get("budget") == "org" for a in au), f"the Observatory's runs are not on the organisation's budget: {[a.get('budget') for a in au]}"
        return "the Observatory's week held: 12 pairs, 1 pattern, 1 refused, 1 trial, 1 line"
    finally:
        core.flush_log(); core._store, core._settings_cache = keep

def month_shorts(epid, b4, cands):
    """v12 V4 THE REHEARSAL MONTH's twelve planted Shorts (RULING_B10H). Each reads ABOVE every real candidate of the run on all four measures the promote
    rule ranks (ladder.MEASURES), so the month's four promotions never take the run's own real Short: the first long video after the trial is made about
    it (RULING_B10D (1), rehearsal 486). Their numbers come from the candidates' own at run time - the fake readings differ run to run (B10P's month left
    SH, B10Q's took SHB at rank sum 19) - and stay under 99% watched, the share the K8b block plants for that Short. No format: the CEO's arm rules never count them."""
    from whatifs.core import iso
    top = max([1000] + [int(float(x.get("engaged") or 0)) for x in cands])
    w = min(98.0, max([50.0] + [float(x.get("watched") or 0) for x in cands]))
    out = []
    for i4 in range(12):
        e4 = 2 * top + 37 * i4
        out.append({"id": f"RM{i4:02d}{epid[-8:]}", "topic": f"rehearsal month topic {i4} {epid}", "title": f"Month topic {i4}", "premise": f"What if month topic {i4}?",
                    "state": "READ", "evidence": "measured", "posted": iso(b4 + dt.timedelta(hours=6 * i4)), "engaged": str(e4), "views": str(2 * e4),
                    "watched": str(round(w + (99.0 - w) * (i4 + 1) / 14, 1)), "subs": str(e4 // 5), "shares": str(e4 // 4), "days": "3"})
    return out

def run(ep_id=None):
    """ep_id = a fixed id for the long episode (the sweep); else the one fixed stand-in id (episode_id). The Shorts' ids are derived from it, so one id reproduces the whole run."""
    assert os.environ.get("WI_FAKE") == "1", "rehearsal needs WI_FAKE=1"
    work = os.environ.get("WI_WORK", "rh"); shutil.rmtree(work, ignore_errors=True); os.makedirs(work, exist_ok=True)
    import whatifs.voice as V
    real = V.KokoroBackend
    V.KokoroBackend = lambda blend: ToneVoice()
    replay = contextlib.ExitStack()
    try:
        from whatifs.core import store, set_setting, now_utc, flush_costs, iso as iso_now
        def st_rows(t): flush_costs(); return store().rows(t)
        from whatifs import manage as MG, episode as EP
        from whatifs.voice_lab import main as voices
        replay.enter_context(replaying(ep_id))                               # U1 J 202: a past id is judged as made on this Sheet (nothing for a new id)
        store().ensure_tabs(); set_setting("YT_CHANNEL_OURS", PRETEND_CHANNEL)      # nothing is uploaded on an unmarked channel: written down before Setup, which marks it
        MG.setup(); print("setup ok")
        for k, v in OLD_ROAD.items(): set_setting(k, v)
        from whatifs import publicdoor as PD81; assert PD81.felt_lock(), "a new Sheet lets a Short be paid before he felt a scene"
        set_setting("SCENE_FELT_OK", "TRUE"); assert not PD81.felt_lock()      # his own act (item 1081): the rehearsal's owner felt one, or it would make no Short
        DOOR_REAL[0] = stand_in_judge(replay); print("stand-in film judge ok")             # JOB 26 T11/T12: no start without a calibrated judge, nothing public without its pass
        for k, v in (("A", "50"), ("B", "50"), ("C", "0"), ("D", "0")): set_setting("SHORT_SHARE_" + k, v)      # PART B C: the rehearsal's Shorts as proven, A and B turn by turn (setup's first-run move now writes the decided mix A 42 / B 25 / C 33, proven by tests/test_format_c.py; a whole story in the rehearsal is described, not built - the desk's ruling)
        from whatifs import allin as AI34, notify as NT34, governor as G34      # JOB 34 Z2 (the desk, 19 Dec 2026): at Rs 117 a dollar the seed limit no longer carries the month's plan, so the rehearsal's month runs on the figures AFTER his Rs 20,000 tap - made here as a tap is made (the one card, then his answer on the dashboard). Before the tap the pipeline plans inside the old cells and makes what fits: tests/test_s1z_fit.py
        tap34 = AI34.card(); assert tap34 and not NT34.answer(tap34, AI34.CHOICE, who="dash").startswith(NT34.UNDONE) and AI34.done(), "his Rs 20,000 tap was not made"
        print("his Rs 20,000 tap ok: this month's cap is Rs", round(G34.cap_inr()))
        set_setting("DUTIES_ON", "FALSE")                                                     # v12 B10 (RULING_B10D (4)): the dated duties are proven by their own tests; the run's cards stay the run's
        from whatifs import research as RS92                                  # v9.2: the research brief is a BACKGROUND job (learning / research workflow),
        RS92.save_brief(RS92.run_research()); print("research brief (background) ok")      # never made inside a preview or production
        voices(backend=ToneVoice()); print("voices ok")
        set_setting("LONG_FIRST_FREE", "FALSE")                                      # NAMED test setting (list 2, row 10): the rehearsal walks the ladder, so its long video waits for a promoted Short as the second of a month does; set before the first tick, which asks the same gate
        a = MG.tick()["action"]; assert a == "waiting_for_voice_pick", a          # v7.2: nothing is made before the voice pick
        set_setting("VOICE", "C")
        a = MG.tick()["action"]; assert a in ("idle", "produce"), a
        # v12 V1c: HIS VERDICT AND HIS LINE - the two opening ticks set OWNER_VERDICT_SINCE to now (the day his verdicts are counted from); the Shorts below are
        # made "a week ago", so the day is set eight days back. A verdict row is made only when its ask is sent, one a day: for its day the rehearsal allows
        # nine asks and nine "act now" places (NAMED test settings), so that both Shorts have their rows before a line is typed.
        t0_10 = now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")                              # v12 B10: the chain is of THIS run
        set_setting("OWNER_VERDICT_SINCE", (now_utc() - dt.timedelta(days=8)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        set_setting("OWNER_VERDICT_ASK_MAX_PER_DAY", "9"); set_setting("NOTIFY_NOW_MAX_PER_DAY", "9")
        slot = (now_utc() + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
        epid = episode_id(ep_id)
        # v12 V2c-b: THE LADDER - every topic starts as a Short. (1) With no Short, no long video starts and nothing is spent. (2) Two topics are made as
        # Shorts a week ago - each written in its Short format by the Shorts Studio (D14), voiced, planned by code, judged by the viewer's seat for a
        # Short BEFORE any picture was paid, then made, posted and put on the ladder with its kept footage (WI_SHORT_FORMAT forces S1, S2 or S3).
        # (3) The learning job reads their numbers - the offline YouTube is as late as the real one: a Short's first three days exist when it is
        # about five days old. (4) The long video below must be about the Short the promote rule takes.
        from whatifs import ladder as LAD12, shorts2 as SH12, formats as FMT12, brain as BR12
        from whatifs.org import craftbook as CARDS; CARDS.seed(store())          # FX-RS (as FX-G2 in tools/demo.py): the production job's late daily pass lays the craft cards' seed before the gate (DESIGN_F309 step 1 point 6); the rehearsal goes to EP.produce directly, on its fresh Sheet
        st = store(); r0 = EP.produce(slot, episode_id=epid)
        assert r0.get("skipped") == "ladder" and not st.rows("Episodes") and not [c for c in st_rows("Cost_Log") if (c.get("item"), c.get("episode_id"), c.get("role")) not in (("whatsapp", "owner", "morning"), ("whatsapp", "owner", "needs"))] and any(x.get("kind") == "ladder" for x in st.rows("Owner_Actions")), ("a long video started without a promoted Short", r0, {"episodes": len(st.rows("Episodes")), "rows counted": [(c.get("item"), c.get("episode_id"), c.get("role"), c.get("inr")) for c in st_rows("Cost_Log") if (c.get("item"), c.get("episode_id"), c.get("role")) not in (("whatsapp", "owner", "morning"), ("whatsapp", "owner", "needs"))], "ladder row": any(x.get("kind") == "ladder" for x in st.rows("Owner_Actions"))})      # v12 B-OWNER (R1-112, R1-136): nothing is spent ON A VIDEO, and only the owner's two clock pushes pass - the morning message and the "Needs you" list (wa._bill: item "whatsapp", episode "owner", role "morning" or "needs"); an alarm's row counts
        st.append("Premise_Bench", near_a_hit([{"bench_id": f"BREH{i}", "premise": p, "headline": h, "family": f, "ptype": "collective", "status": "READY", "claude_score": 9.7 - i / 10, "gemini_score": 9.5 - i / 10, "combined": 9.6 - i / 10, "added": iso_now()}
                                    for i, (p, h, f) in enumerate((("What if your shadow arrived one second late?", "Your Shadow Is Late", "F08_rules"),
                                                                   ("What if rain fell upward for an hour?", "The Rain Goes Up", "F06_nature"),
                                                                   ("What if every mirror showed tomorrow?", "The Mirror Shows Tomorrow", "F01_body"),
                                                                   ("What if the wind kept every word you said?", "The Wind Remembers", "F09_space")))], now_utc() - dt.timedelta(days=7)))
        set_setting("SHORTS_REVIEW_FIRST_N", "0")                                   # the owner's Approve of the first Shorts has its own test; here each waits SHORT_EYE_WAIT_H for his eye (PART O O3) and goes out by his Good
        set_setting("HD_GATE_ON", "TRUE")                                           # v12 B-OWNER (R22 (11)): the gate is FALSE as shipped; the rehearsal walks it - its Shorts go up private and out through the gate
        t12 = now_utc() - dt.timedelta(days=7)
        ah12 = str(S("LOCALIZE_AFTER_HIT_ON") or "FALSE"); set_setting("LOCALIZE_AFTER_HIT_ON", "FALSE")      # 23 Dec 2026: no Short is translated before the channel's first hit; both lanes are walked here as they run after it (the wait itself: tests/test_shortlearn_23dec.py)
        ho12 = str(S("SHORT_LOCALIZE_HOLDOUT") or "0")      # v12 F314 (RULING_U3I C4): a Short's first release pass runs inside SH12.run (shorts2.py 710), so the lane is set for each run - "1" holds out EVERY id (SH), "0" none (SHB): both branches are walked in every run, whatever minute it starts
        set_setting("SHORT_LOCALIZE_HOLDOUT", "1"); rs12 = SH12.run(force=True, publish=True, now=t12, episode_id="SH" + epid[2:])
        said12 = eye_good(st, rs12.get("id") if rs12.get("ok") else "", when=t12)      # PART O O3 (the desk's ruling at the tools join): handed to his eye, nothing out; his Good through the answer route
        assert not said12 or said12.startswith("posted"), ("his Good did not post the Short", said12)      # - its release pass runs at his tap (the lane above holds), then the checks below, as before
        set_setting("SHORT_LOCALIZE_HOLDOUT", "0"); rs12b = SH12.run(force=True, publish=True, now=t12 + dt.timedelta(hours=48), episode_id="SHB" + epid[2:])
        said12b = eye_good(st, rs12b.get("id") if rs12b.get("ok") else "", when=t12 + dt.timedelta(hours=48))
        assert not said12b or said12b.startswith("posted"), ("his Good did not post the second Short", said12b)
        set_setting("SHORT_LOCALIZE_HOLDOUT", "1")          # for the check after the release sheet below, which asks the lane again; put back as it was there
        assert rs12.get("ok") and os.path.exists(str(rs12.get("path") or "")) and rs12b.get("ok"), ("the rehearsal's Shorts were not made", {k: v for k, v in rs12.items() if k != "script"}, {k: v for k, v in rs12b.items() if k != "script"})
        sl12 = {r["feature"]: r["status"] for r in st_rows("Feature_Ledger") if r.get("episode_id") == rs12["id"] and r.get("stage") not in ("public_door", "reach")}
        door12 = {r["feature"]: r["status"] for r in st_rows("Feature_Ledger") if r.get("episode_id") == rs12["id"] and r.get("stage") == "public_door"}
        assert door12.get("film_verdict") == "pass" and door12.get("sent") == "sent", ("JOB 26 T11: the Short went out without the film judge's pass on record, or its cut was not recorded", door12)      # the door's own rows (the stand-in judge)
        from whatifs import shortab as AB12, contract as CON12; AB12_ROWS = ("short_story", "short_type", "short_open_move", "short_scenes", "short_bed")      # JOB 3: the checks of a scenes Short
        from whatifs.org import shortseat as SEAT12          # PR14: short_sights judges a format whose camera is cut (an S3 Short keeps its one move: N/A); short_first any Short with SHORT_SIGHTS_ON
        assert sl12 == {**{k: "PASS" for k in ("short_open", "short_plain", "short_shape", "short_kept", "short_contract", "short_psyche", "short_moving", "short_sound", "short_look", "release_sheet", "short_stranger")}, "short_variety": "N/A", "short_sights": "PASS" if SEAT12.sights_on(rs12["format"]) else "N/A", "short_first": "PASS" if SEAT12.sights_on() else "N/A",
                        **{k: "PASS" if AB12.on(rs12["format"]) else "N/A" for k in AB12_ROWS if any(f[0] == k for f in CON12.FEATURES)}}, ("the short gate, the gate of the Short's finished file or the release gate did not pass", sl12)      # JOB 3: a Short of format A or B passes its own checks; another's rows are not part of it
        ss12 = [(s["dept"], s["trigger"], s["status"]) for s in st.rows("Sessions") if s.get("episode_id") == rs12["id"]]
        assert ss12 == [("D14", "write", "ok"), ("D7", "short_voice", "ok"), ("D13", "short_seat", "ok"), ("D8", "short_gate", "ok"), ("D14", "make", "ok"), ("D13", "short_look", "ok"), ("D8", "short_file_gate", "ok"), ("D9", "short_publish", "ok"), ("D8", "release_gate", "ok")] + ([("D13", "verdict", "ok")] if said12 else []), ("a department run of the Short is missing or broken", ss12)      # PART O O3: his Good is also his verdict up (touches.eye_good: verdicts.record)
        # v12 V2c-b2: THE PLATFORMS - the Short went out as three native uploads of ONE master file under Publishing's own run, and every row of its release
        # sheet was read back from the (offline) platform: kept, or sent where a platform shows nothing back. The record says MADE in a field of its own.
        from whatifs import release as REL12
        rl12 = {x["platform"]: x for x in REL12.records(rs12["id"])}; sp12 = next(x for x in st.rows("Specials") if x["id"] == rs12["id"])
        assert set(rl12) == set(REL12.PLATFORMS) and all(x["state"] == REL12.DONE and x["native_id"] and x["sha"] == sp12["sha"] and x["checked"] for x in rl12.values()), ("a platform did not get the Short, or not its master", {k: (v["state"], v["note"]) for k, v in rl12.items()})
        assert sp12["made"] and sp12["status"] == "POSTED" and sp12["yt_id"] == rl12["youtube"]["native_id"] and sp12["file"].startswith("drive:") and sp12["cover"], ("the Short's record is incomplete", sp12)
        assert all(k in rl12[p]["receipts"] for p in REL12.PLATFORMS for k in REL12.rows_of(p)) and not [v for p in rl12.values() for v in p["receipts"].values() if v[0] not in REL12.GOOD], "a row of the release sheet has no good receipt"
        from whatifs import hours as HR12                   # v12 F314 (RULING_U3I C4; CODEREVIEW_U3I 4): the held-out lane and the language watch are walked, and judged, in both of their branches
        rlb12 = {x["platform"]: x for x in REL12.records(rs12b["id"])}; spb12 = next(x for x in st.rows("Specials") if x["id"] == rs12b["id"])
        tr12, trb12 = rl12["youtube"]["receipts"]["translations"], rlb12["youtube"]["receipts"]["translations"]
        held12 = any(r.get("yt_id") == sp12["yt_id"] and str(r.get("ok")).upper() == "HOLDOUT" for r in st_rows("Localizations"))
        assert (tr12[0] == REL12.OFF and tr12[1].startswith("held out")) == held12 == HR12.held_out(rs12["id"]), ("the held-out lane and the Short's receipt disagree", tr12)
        assert held12 and not any(r.get("yt_id") == spb12["yt_id"] and str(r.get("ok")).upper() == "HOLDOUT" for r in st_rows("Localizations")) and trb12[0] == REL12.KEPT, ("SH was not held out, or SHB was not translated", tr12, trb12)
        set_setting("SHORT_LOCALIZE_HOLDOUT", ho12); set_setting("LOCALIZE_AFTER_HIT_ON", ah12)
        lag12 = max(0, int(S("LANGUAGE_WATCH_LAG_DAYS") or 0))      # CODEREVIEW_U3I 3 (coordinator's note): the cell is read by name - its default 3 once T-F314d is applied, 0 before it
        HR12.watch_tick(now_utc() + dt.timedelta(days=1 + lag12))   # SH (made 7 days ago) is then 8 + lag days old and ripe; the offline YouTube answers US 60, IN 20, BR 5
        HR12.watch_tick(now_utc() + dt.timedelta(days=2 + lag12))   # a day later SHB (made 48 hours after SH) is 7 + lag days old and ripe too: both arms are read
        lw12 = {r["yt_id"]: r for r in st_rows("LanguageWatch")}
        assert lw12.get(sp12["yt_id"], {}).get("arm") == "held out" and lw12.get(spb12["yt_id"], {}).get("arm") == "translated" and all(float(lw12[k]["minutes"]) == 85.0 for k in (sp12["yt_id"], spb12["yt_id"])), ("the language watch did not read the rehearsal's two Shorts, each in its arm", lw12)
        lo12, hi12 = FMT12.short_len(rs12["format"]); assert lo12 <= float(rs12["sec"]) <= hi12 and SH12._loop_diff(rs12["path"]) <= SH12.LOOP_MAX, ("the Short has the wrong length or does not loop", rs12["sec"])
        print("short:", rs12["id"], "format", rs12["format"], "(" + FMT12.short_name(rs12["format"]) + "), hook", rs12["hook"], ",", rs12["sec"], "s; short gate 6 / 6; its finished file 3 / 3 (every half second moves, sound from the first frame, the look bar); release sheet 1 / 1 on", len(rl12), "platforms; 9 department runs")
        lad12 = {x["id"]: x for x in LAD12.rows()}
        assert set(lad12) == {rs12["id"], rs12b["id"]} and all(x["state"] == "POSTED" and x["yt_id"] and x["footage"] for x in lad12.values()), ("a Short is not on the ladder, not posted or its footage was not kept", lad12)
        from whatifs.org import verdicts as VER1c                                       # v12 V1c (3.2, 3.3): both public Shorts are asked about - his verdict, and the second message: his line
        VER1c.sync(); vr1c = {x["ref"]: x for x in st.rows("Owner_Verdicts")}
        assert set(vr1c) == {rs12["id"], rs12b["id"]} and all(x["kind"] == "short" and x["action_id"] for x in vr1c.values()), ("a public Short was not asked about", sorted(vr1c))
        assert {x.get("episode_id") for x in st.rows("Owner_Actions") if x.get("kind") == "maker_line"} == set(vr1c), "the second message (his line) was not sent for both Shorts"
        from whatifs import notify as NT1c
        lines1c = {rs12["id"]: "I would keep it for one day, then beg for gravity back.", rs12b["id"]: "Not for one hour."}      # he types one line for each Short: "LINE <ref> <his words>" through
        for ref1c, line1c in lines1c.items():                                                                                      # the second message's link (maker._answer: a writer of the tab)
            NT1c.answer(next(x["id"] for x in st.rows("Owner_Actions") if x.get("kind") == "maker_line" and x.get("episode_id") == ref1c), f"LINE {ref1c} {line1c}")
        VER1c.sync(); assert all(x["line_seen"] and x["maker_line"] == lines1c[x["ref"]] for x in st.rows("Owner_Verdicts") if x["ref"] in lines1c), "a line he typed was not kept as he typed it"
        ok12, why12, _x12 = LAD12.gate(); assert not ok12 and "no numbers yet" in why12, ("a Short without numbers was promoted", why12)
        assert BR12.ingest_shorts() == 2 and all(BR12.reading_complete(a) and a.get("first_json") not in ("", "{}") for a in st.rows("Analytics")), "the Shorts' numbers were not read over their first three processed days"
        an4 = sorted(str(x.get("episode_id") or "") for x in st.rows("Analytics")); assert len(an4) == len(set(an4)) == 2 and all(an4), ("the two Shorts' Analytics rows are not two keys", an4)      # FIX2-U2REH (SF F3): the keys of the rows read at the line above name the "own data" source of the tk4 item
        from whatifs.org import memos as OMEM4, execute as EXE4          # v12 B4: one decision of the organisation is carried from ticket to ledger proof inside the rehearsal
        tk4 = OMEM4.write({"type": "ticket", "from_dept": "C", "to_depts": ["D6"], "subject": "Rehearsal: serve Visual Production one new technique",
                           "body": {"lever_class": "A", "target": "palace:rehearsal-b4-knowledge-lever", "acceptance_test": "a later shot plan of Visual Production is served the item and cites it with a quote from its shots", "rollback": "retire the item", "case": {"number": "shorts_engaged_90d", "by": "a later shot plan of Visual Production is served the item and cites it", "evidence": ["tools/rehearsal.py: the B4 rehearsal of the Execution Engine"], "cost_inr": 0, "test": "the next shot plan of Visual Production cites the item", "kill": "retire the item when the number does not rise", "read_on": (now_utc() + dt.timedelta(days=30)).strftime("%Y-%m-%d")},
                                    "value": {"kind": "technique", "title": "Rehearsal item: a slow push in over the city", "departments": ["D6"], "stages": ["visual"], "topic_tags": ["camera"],
                                              "summary": "Rehearsal item of the Execution Engine: hold a slow push in on the floating object over the city, the camera drifting, instead of a locked frame.",
                                              "evidence": [{"source": "tools/rehearsal.py", "date": now_utc().strftime("%Y-%m-%d"), "type": "build record", "finding": "written by the rehearsal to prove the engine end to end"},
                                                           {"source": "Analytics:" + ",".join(an4), "date": now_utc().strftime("%Y-%m-%d"), "type": "own data", "finding": "the channel's own numbers, read above over the Shorts' first three processed days"}]}},      # RUL-U2REH: a lever rests on its own data - a build record alone (0.7) ranks below the 13 founding visual items that fill D6's playbook
                           "done_when": "a later shot plan of Visual Production was served the item and cited it"})
        OMEM4.write({"type": "decision_memo", "from_dept": "C", "to_depts": ["D6"], "subject": "Rehearsal decision: one knowledge lever for Visual Production",
                     "body": {"decision": "DO: serve Visual Production the rehearsal technique.", "why": "The rehearsal must prove that a decision becomes a verified change.", "memos_cited": [tk4["id"]],
                              "lever_class": "A", "tickets": [tk4["id"]], "owner_approval": False}})
        set_setting("DRAWN_ARM_FORCE", epid); set_setting("DRAWN_FREE_SHARE_PCT", "100")      # v12 DRAWN (RUL-GJ2 J4-2): the rehearsal's long video is in the drawn arm; the month stays at the shipped share, whose plan pays the hero with the blind judge's line (share 100 does not: measured); every drawn moment tries a free form (B8 step 15 sends at most two a call) - RUL-GJ2 J5-2: the rehearsal walks the free road through both looks
        from whatifs import publish as PUB                                          # v12 B7 step 8: the fake Drive's faults (this file imported no publish before)
        PUB.FAKE_FAULTS["drive"] = {"download_fail": 1}          # v12 B7: ONE forced failure - the Short's archive cannot be fetched the first time
        r = EP.produce(slot, episode_id=epid); print("produce ok", json.dumps(r, default=str)[:400])
        assert r.get("ok"), ("the long video was held or not made - what held it:", r.get("problems"), r.get("skipped"), r.get("why"))      # v12 V2d-b red 1: never a KeyError on a held video (open issue 179)
        rm7 = OMEM4.find(live=False, type="repair_memo", episode_id=epid)          # v12 B7 step 8 (03 line 123): the ONE forced failure above was repaired by itself and proven by the gate
        assert len(rm7) == 1 and (rm7[0]["resolution"] or {}).get("kind") == "repair_verified" and str((rm7[0]["resolution"] or {}).get("ref")).endswith(":PASS"), ("the forced failure was not repaired and proven", rm7)
        pm7 = OMEM4.get(rm7[0]["links"]["problem"]); assert (pm7["resolution"] or {}).get("kind") == "repair_memo" and (pm7["resolution"] or {}).get("ref") == rm7[0]["id"], ("the problem was not closed by its repair", pm7)
        fl7 = {x["feature"]: x.get("status") for x in st_rows("Feature_Ledger") if x.get("episode_id") == epid and x.get("feature") in ("opening_footage", "problem_loop_closed")}
        assert fl7 == {"opening_footage": "PASS", "problem_loop_closed": "PASS"} and not [x for x in store().rows("Owner_Actions") if x.get("kind") == "contract_hold" and x.get("episode_id") == epid and str(x.get("dedupe_key") or "").startswith("contract|") and x.get("status") == "OPEN"], ("the repaired video failed a check or was held", fl7)
        assert PUB.FAKE_FAULTS["drive"]["download_fail"] == 0, ("the forced failure was never met", PUB.FAKE_FAULTS["drive"])
        assert os.path.exists(r["master"]) and "reels" not in r, "missing outputs, or a cut-down reel was made"
        lad12 = {x["id"]: x for x in LAD12.rows()}; used12 = [x for x in lad12.values() if x["state"] == "USED"]; e12 = store().rows("Episodes")[-1]
        assert len(used12) == 1 and used12[0]["episode_id"] == epid == e12["episode_id"] and e12["premise"] == used12[0]["premise"] and used12[0]["evidence"] == "measured", ("the long video is not about the promoted Short's topic", used12, e12.get("premise"))
        assert sorted(x["state"] for x in lad12.values()) == ["READ", "USED"] and json.loads(e12["draw_json"]).get("ladder") == used12[0]["id"], ("the ladder's record is wrong", {k: v["state"] for k, v in lad12.items()})
        tl12 = next((x for x in st_rows("Feature_Ledger") if x.get("episode_id") == epid and x.get("feature") == "topic_ladder"), {})
        assert tl12.get("status") == "PASS" and used12[0]["id"] in str(tl12.get("evidence")), ("check topic_ladder did not pass on the promoted Short", tl12)
        pr12 = [x for x in store().rows("Sessions") if x.get("dept") == "D10" and x.get("trigger") == "promote"]
        assert pr12 and all(x["status"] == "ok" for x in pr12) and any(x.get("kind") == "ladder" and "Next long video" in str(x.get("text")) for x in store().rows("Owner_Actions")), "the promote rule did not run as Growth and Learning's run, or the owner was not told"
        print("ladder:", used12[0]["id"], "promoted ->", epid, "|", str(used12[0]["score"])[:150], "| the other Short stays a candidate | topic_ladder PASS")
        # v12 V2c-b2b: THE OPENING - the long video about the promoted Short opens on that Short's kept footage (laid by code under its first sentences, cut
        # from the archive, shown through the window) and its first spoken line is the Short's own hook; both checks must PASS - 'not applicable' is a failure here.
        op12 = {x["feature"]: x for x in st_rows("Feature_Ledger") if x.get("episode_id") == epid and x.get("feature") in ("opening_footage", "opening_shown", "hook_lab")}
        assert all((op12.get(k) or {}).get("status") == "PASS" for k in ("opening_footage", "opening_shown", "hook_lab")) and used12[0]["id"] in str(op12["opening_shown"].get("evidence")) \
            and "hook of Short " + used12[0]["id"] in str(op12["hook_lab"].get("evidence")), ("the long video does not open on its Short's footage or its hook", {k: (v.get("status"), v.get("evidence")) for k, v in op12.items()})
        print("opening:", str(op12["opening_shown"]["evidence"])[:240], "| first line:", "the lab's line, then the Short's hook" if "follows it" in str(op12["hook_lab"].get("evidence")) else "the Short's hook")
        # v12 V2d: THE MONEY - the hero clip model is the one the clip market picks, every clip was bought by the second, and what each run really paid
        # for pictures and clips is set against the lines of its estimate (the long video and both Shorts): nothing paid without a line, no counted line exceeded.
        from whatifs import clips as CL12, governor as G12, core as core12
        from tools.sweep import money_of as money12
        pk12 = CL12.choice(); sp12 = G12.split()
        assert CL12.on() and pk12 and pk12["row"]["id"] == S("FAL_HERO_MODEL") and pk12["fits"], ("the hero clip model is not the clip market's pick", pk12 and pk12["why"], S("FAL_HERO_MODEL"))
        y12 = G12.yields()                                       # the tools join part B (h2, h8): at the seed limit (the standing need) no tool he hears yields - with the tools on or off
        assert not (y12["off"] - {"sound_variety"}) and y12["fits"] is not False, ("at the seed limit a tool he hears yields", sorted(y12["off"]), y12["line"])
        ok12, said12 = money12(core12, [epid] + [x["id"] for x in st_rows("Ladder") if str(x.get("id", "")).startswith("SH")])
        assert ok12 and f"{epid} (ladder)" in said12, ("the cost model and what was paid do not agree", said12)
        print("money:", pk12["row"].get("name"), "at USD", CL12.usd_s(pk12["row"]), "a second (the plan can pay", round(G12.line_usd_s(), 3), "); a long video Rs", round(G12.full_episode_inr(), 0),
              ", a Short Rs", round(G12.short_inr(), 0), ";", sp12["fit"], "of", sp12["plan"], "Shorts fit this month; yields:", ",".join(sorted(y12["off"])) or "nothing",
              "(sound line USD", y12["variety_usd"], ") |", said12[:330])
        # v12 V2d-b: THE LADDER'S RULES - the living model is a row of the clip market with a commercial licence; the finished film was MEASURED: the share that
        # really moves is over the floor and the seconds of clip it paid for are on screen and moving; real footage kept its rules; nobody was drawn without
        # approved art. All three checks must PASS - 'not applicable' here would mean the new path was not walked.
        from tools.sweep import motion_of as motion12
        lv12 = CL12.living(); ok12, said12 = motion12(core12, epid, [x["id"] for x in st_rows("Ladder") if str(x.get("id", "")).startswith("SH")])
        assert lv12 and lv12.get("lic") == "commercial" and lv12["id"] == S("FAL_LIVING_MODEL"), ("the living model is not a licensed row of the clip market", lv12)
        assert ok12, ("the motion ladder, the stock rules or the character rule did not hold", said12)
        print("motion:", said12[:420])
        # v12 V2b: INSIDE THE FORMAT - the voice speaks to YOU now (viewer_inside), the ending is the format's (format_ending) and, where the camera travels
        # (F1, F3), one place per act, eye level, one direction, judged on the render's own record (camera_path, camera_shown) - as the sweep judges them.
        from tools.sweep import inside_of as inside12
        ok12, said12 = inside12(core12, epid); assert ok12, ("the inside of the format did not hold", said12)
        from tools.sweep import drawn_of as drawn12                                # v12 DRAWN: THE DRAWN SCENES - in the arm, both checks PASS, as the sweep judges them
        okd12, saidd12 = drawn12(core12, epid); assert okd12 and "not in the drawn arm" not in saidd12, ("the drawn scenes did not hold", saidd12)      # AFD F6: its own names - "inside the format:" below prints the inside rule's words
        print("drawn:", saidd12[:300])
        from whatifs import living as LV12                                         # v12 DRAWN-b (B1): THE CAST - the rehearsal plants no art (its film stays as accepted):
        bent12 = [u for u in LV12.USED if float(u.get("shape_err") or 0) > 0.01]   # whatever cutaway a record names is the art at its own shape
        assert not bent12, ("a cutaway drew the approved art out of its own shape", bent12)
        print("cast:", len(LV12.USED), "cutaway record(s)", [(u.get("character"), u.get("size"), u.get("shape_err"), u.get("mouth_rule")) for u in LV12.USED][:4])
        fmt2b = str(json.loads(e12["draw_json"]).get("format") or "")                 # the long video's format: what the older asserts below expect follows it
        own2b = S("ENDINGS_ON", bool) and FMT12.ending(fmt2b) != "tease"               # a format with its own ending carries its own asks (3.3)
        voices2b = set(FMT12.FORMATS[fmt2b]["voices"]) if fmt2b in FMT12.FORMATS and len(FMT12.FORMATS[fmt2b]["voices"]) == 1 else {"DIRECTOR", "SKEPTIC"}      # F3: one voice
        assert said12.startswith("inside the format held:"), ("the line 'inside the format:' would print another judge's words", said12[:120]); print("inside the format:", said12[:420])
        from tools.sweep import look_of as look12                                  # v12 DRAWN-b (L1c): THE LOOK BAR - both Shorts of the rehearsal were looked at blind beside his sheets and PASSED, as the sweep judges them
        okl12, saidl12 = zip(*(look12(core12, epid, short=s + epid[2:]) for s in ("SH", "SHB")))
        assert all(okl12) and all(x.startswith("the look bar judged: ") for x in saidl12), ("a Short of the rehearsal did not pass the look bar", saidl12)
        print("look:", " | ".join(x[:200] for x in saidl12))
        okb12, saidb12 = look12(core12, epid, long=True)                        # v12 DRAWN-b (L3): the rehearsal's long video passed its own look bar too (R16 (b))
        assert okb12 and saidb12.startswith("the look bar judged: "), ("the rehearsal's long video did not pass the look bar", saidb12)
        print("look (long):", saidb12[:200])
        # v12 V1c: THE FLOOR, HIS LINE, ONE STORY - two first-time viewers of two model families named the long video over the stand-in of the video he rejected
        # (offline the stand-in itself), the film ends on the line he typed for the topic the ladder USED, and its thumbnail is the picture it opens on (3.10).
        from tools.sweep import floor_of as floor1c
        from whatifs.org import floor as FL1c
        from whatifs import contract as CON1c
        ok1c, said1c = floor1c(core12, epid, climbed=True); assert ok1c, ("the floor, his line or one story did not hold", said1c)
        led1c = {x["feature"]: (x["status"], str(x["evidence"])) for x in st_rows("Feature_Ledger") if x.get("episode_id") == epid and x.get("stage") not in ("public_door", "reach")}
        line1c = lines1c[used12[0]["id"]]; row1c = next(x for x in st.rows("Owner_Verdicts") if x["ref"] == used12[0]["id"])
        assert all(led1c.get(k, ("missing",))[0] == "PASS" for k in ("viewer_floor", "one_story", "makers_line")), {k: led1c.get(k) for k in ("viewer_floor", "one_story", "makers_line")}
        assert led1c["makers_line"][1].startswith(f'the film ends on his own line, word for word: "{line1c}"') and json.loads(row1c["line_used"]) == {"ep": epid, "line": line1c}, \
            ("the film does not end on the line of the row the ladder used", led1c["makers_line"], row1c.get("line_used"))
        # THE FLOP CASE, ending at the CHECK (3.10, and the memo's change (9)): a session on the stand-in of a flop computes to "fail"; while the viewers are not measured the check REPORTS it (N/A),
        # and once the pilot armed the hold the check FAILS on it (RULING_F10)
        can1c, twin1c = FL1c.kit(os.path.join(work, "flop_kit"))
        flop1c = FL1c.session("S-flop-" + epid, "flop", FL1c.stand_in(os.path.join(work, "flop.mp4"), "flop"), can1c, twin1c, [], [], "FLOP" + epid[2:])
        vr1c = CON1c.p_viewer_floor({"floor": flop1c})
        assert flop1c["status"] == "fail" and not FL1c.fail_holds() and vr1c[0] == CON1c.NA and vr1c[1].startswith("reported, not held: ranked beside the rejected video"), ("the unmeasured floor did not report the flop", flop1c["status"], vr1c)
        set_setting("VIEW_FLOOR_FAIL_HOLDS", "TRUE")
        try: vf1c = CON1c.p_viewer_floor({"floor": flop1c})
        finally: set_setting("VIEW_FLOOR_FAIL_HOLDS", "FALSE")
        assert vf1c[0] == CON1c.FAIL and vf1c[1].startswith("ranked beside the rejected video"), ("the floor did not refuse the flop", flop1c["status"], vf1c)
        # HIS TAP "VERDICT <episode> UP" (played through the verdict's own handler: the long video's ask is sent when it is LIVE, by a later tick): the row,
        # D13's run `verdict`, `agree` against the floor's prediction - and the video becomes a reference of the next film's floor
        out1c = VER1c._answer({"episode_id": epid}, f"VERDICT {epid} UP"); vrow1c = next(x for x in st.rows("Owner_Verdicts") if x["ref"] == epid)
        ses1c = [x for x in st.rows("Sessions") if x.get("dept") == "D13" and x.get("trigger") == "verdict" and x.get("episode_id") == epid]
        assert vrow1c["kind"] == "long" and VER1c.read(vrow1c["verdict"]) == "up" and vrow1c["via"] == "tap" and vrow1c["floor"] == "up" and vrow1c["agree"] == "TRUE" and ses1c and ses1c[-1]["status"] == "ok", \
            ("his tap was not kept or not scored", {k: vrow1c.get(k) for k in ("verdict", "via", "floor", "agree")}, [x.get("status") for x in ses1c])
        assert [x for x, _v in VER1c.references("EP" + "0" * 12)] == [epid], "his thumbs-up did not make the video a reference"
        print("floor:", said1c[:300], "| his line, as he typed it:", line1c, "| the flop stand-in, viewers not measured:", vr1c[0], vr1c[1][:60], "| viewers measured:", vf1c[0], vf1c[1][:50], "|", out1c[:110])
        # v12 V4: THE REHEARSAL MONTH (memo 3.10, redesign section 6) - twelve Shorts with readings ("tested"; no format, so the CEO's arm rules do not
        # count them), four promotions by ladder.promote - one before each of four long-video slots, each topic then used - and the CEO's month on this
        # Sheet (sweep.strategy_of: one judgement, one decision told to the owner word for word with its Undo, executed and undone, the trial, the lock).
        from tools.sweep import strategy_of as strat4
        from whatifs.org import strategy as STR4
        from whatifs import scoreboard as SB4
        t4 = now_utc(); b4 = t4 - dt.timedelta(days=9)
        LAD12.read(t4); st.append("Ladder", month_shorts(epid, b4, LAD12.candidates()))      # RULING_B10H: the month's twelve read above the run's own real Short on all four measures, so its four promotions never take it (B10Q red at 486: SHB taken at rank sum 19)
        prom4 = []
        for k4 in range(4):
            s4 = t4 + dt.timedelta(days=7 * k4)
            r4 = LAD12.promote(s4); assert r4 and r4.get("state") == "PROMOTED", ("no promotion before long-video slot", k4 + 1, LAD12.why_not(s4))
            prom4.append(r4["id"]); assert LAD12.use(r4["id"], f"EPRM{k4}{epid[-8:]}", s4), ("a promoted topic was not used", r4["id"])
        ok4, said4 = strat4(core12, epid, org=True); assert ok4, ("the CEO's month did not hold", said4)
        dec4 = next(x for x in st.rows("Decisions") if x.get("key") == "SHORT_SHARE_S2" and x.get("state") == "undone")
        act4 = next(a for a in st.rows("Owner_Actions") if a.get("kind") == "strategy" and dec4["id"] in str(a.get("buttons")))
        assert act4["text"] == STR4.text_of(dec4), ("the owner was not told the decision word for word", act4["text"][:200], STR4.text_of(dec4)[:200])
        assert act4["text"].startswith("Strategy decided: Short format S2: 20% of the Shorts instead of 40%. Why: ") and dec4["key"] not in act4["text"] and "->" not in act4["text"] and act4["text"].endswith(STRATEGY_TOLD_TAIL), \
            ("the decision was not told against the words typed here (V4 audit F10: text_of compared with itself)", act4["text"][-220:])      # U1Q-256: an independent source. JOIN4: REVIEW1 A8's words typed here - no cell name, no old -> new
        n4 = sum(1 for x in st.rows("Decisions") if x.get("rule") not in ("HAND", "WATCH", "RISK", "PROMISE", "SAVING") and x.get("state") not in ("judged", "hand", "watch"))
        u4 = sum(1 for x in st.rows("Decisions") if x.get("state") == "undone")
        STRATEGY_SAID[:] = [said4]                                                           # the sweep's rehearsal branch takes these words (a second walk would plant twice)
        print("strategy:", sum(1 for x in st.rows("Ladder") if str(x.get("id", "")).startswith("RM")), "Shorts tested,", len(prom4), "promoted,", n4,
              "decisions (" + dec4["key"] + " " + dec4["old"] + " -> " + dec4["new"] + ", told word for word; the trial),", u4, "undo | scoreboard:", SB4.line()[:200])
        b8 = now_utc() - dt.timedelta(days=60)                                             # v12 B10 K8b-3: twelve long videos' readings for Strategy's rule ARMS - four of F1 (100 watch hours each), then eight of F2 (5 each); the channel's PAST (RULING_K8c section 0): dates 60 .. 38 days back, ids "EPARM", only the columns production and the analytics intake write
        st.append("Episodes", [{"episode_id": f"EPARM{i8:02d}{epid[-8:]}", "status": "LIVE", "slot_et": iso_now(b8 + dt.timedelta(days=2 * i8)), "draw_json": json.dumps({"format": "F1" if i8 < 4 else "F2"}), "premise": f"a planted long video {i8}"} for i8 in range(12)])
        st.append("Analytics", [{"episode_id": f"EPARM{i8:02d}{epid[-8:]}", "ripe_at": iso_now(b8 + dt.timedelta(days=2 * i8 + 28)), "ripe_views": "1000" if i8 < 4 else "100", "ripe_sec": "360" if i8 < 4 else "180"} for i8 in range(12)])
        from whatifs import cli as CLI8                                                    # v12 B10 K8b-3: class B through Strategy's own rule, review and door - nothing hand-made
        wf8 = os.environ.pop("WI_FORMAT", None)                                            # RULING_B10F: the pair's forced long format belongs to its production, not to Strategy's rule ARMS - while it is set strategy.effect reads every FORMAT_SHARE_ value as the cells and the rule never moves (V4's finish C22, the Short's twin); it comes back after the verifying round
        CLI8.strategy_round()                                                              # the real clock first: the watch book's memo of this hour leaves (under a planted day its evidence date is in the future and the whole run breaks at EMIT)
        real8 = STR4.now_utc; STR4.now_utc = lambda: real8() + dt.timedelta(days=2)        # one decision a UTC day: the Undo's is today's, the trial's tomorrow's (sweep._strategy_of (d))
        try: CLI8.strategy_round()
        finally: STR4.now_utc = real8
        dec8 = next((x for x in st.rows("Decisions") if x.get("rule") == "ARMS" and x.get("state") != "judged"), None)
        assert dec8 and (dec8["key"], dec8["old"], dec8["new"]) == ("FORMAT_SHARE_F2", "20", "10") and OMEM4.get(dec8["ticket"], st), ("Strategy's rule ARMS did not decide on the long videos' readings", dec8)
        EXE4.engine_tick(st); CLI8.strategy_round(); EXE4.engine_tick(st)                  # applied; Strategy's next real review is the complete D1 run that verifies it
        if wf8 is not None: os.environ["WI_FORMAT"] = wf8                                  # RULING_B10F: back for the rest of the pair (the long videos after the trial are made in its format)
        row8 = next((x for x in st.rows("Tickets") if x.get("id") == dec8["ticket"]), {})
        assert row8.get("state") == "verified" and row8.get("lever_class") == "B" and row8.get("from_dept") == "D1" and "(D1 review) finished a complete run" in str(row8.get("proof")), ("Strategy's own decision did not become a verified change", row8.get("state"), row8.get("note"), row8.get("proof"))
        print("strategy, class B:", dec8["key"], dec8["old"], "->", dec8["new"], "| ticket", row8["id"], "->", row8["state"], "|", str(row8.get("proof"))[:110])
        # v12 V4b (step 12 (4)): THE APPETITE PLAN of the long video - frozen before the final gate, its JSON hashing to its sha; a planted hour-48 reading goes through
        # appetite.fire (V4's 48-hour rule) and the fire's act e orders ONE follow-up Short. No Part 2 and no production is added.
        from tools.sweep import appetite_of as app13
        from whatifs.org import appetite as APP13, runner as ORG13
        from whatifs import ladder as LAD13
        if ORG13.on() and APP13.on():
            ok13, said13 = app13(core12, epid, True); assert ok13, ("the appetite plan did not hold", said13)
            y13 = str(e12.get("yt_id") or "") or "VREH" + epid[-8:]; APP13.uploaded(epid, y13)
            st.append("Appetite", [{"ts": iso_now(t4), "ep": epid, "yt_id": y13, "h": "48", "views": "1200", "likes": "40", "comments": "6", "askers": "1", "line": "800", "fired": "TRUE"}])
            n13 = sum(1 for x in st.rows("Appetite") if x.get("ep") == epid)
            assert APP13.fire(epid, y13, 1200.0, 800.0, 48, "the 48-hour rule"), "V4's 48-hour rule did not fire the plan"
            o13 = [x for x in st.rows(LAD13.QUEUE) if x.get("video_key") == epid]
            assert APP13.plan_row(epid)["state"] == "fired" and len(o13) == 1, ("the fire left no single order", APP13.plan_row(epid).get("state"), len(o13), APP13.acts(APP13.plan_row(epid)))
            print(f"appetite: plan frozen, {n13} reading(s), fired at hour 48 by V4's rule, {len(o13)} order")
        print(desk_late())                                                                   # v12 B9 (step 9): a late input of his, walked by the cap's road
        # v7.2 independent checks on the real rendered files
        from whatifs import qc as QC
        from whatifs.render import probe_dur
        ok, info = QC.check_video(r["master"], probe_dur(r["master"])); assert ok, info
        assert probe_dur(r["master"]) >= 20, "runtime floor not enforced"
        imgs = [c for c in st_rows("Cost_Log") if c["item"] == "image"]
        print("rehearsal images logged:", len(imgs))
        st = store(); e = next(x for x in st.rows("Episodes") if x.get("episode_id") == epid)
        if e["status"] == "AWAITING_APPROVAL":                 # v10.2: the first videos wait for the owner; the rehearsal plays the owner's Approve tap
            from whatifs import contract as CON
            assert any(r.get("kind") == "creative_review" for r in st.rows("Owner_Actions")), "review card missing"
            led = [r for r in st.rows("Feature_Ledger") if r.get("episode_id") == e["episode_id"]]
            assert led and not [r for r in led if r["status"] == "FAIL"], ("contract ledger", [r for r in led if r["status"] == "FAIL"])
            assert any(r["feature"] == "docs_current" and r["status"] == "PASS" for r in led), "truth hygiene check (docs_current) did not run"
            assert any(r["feature"] == "palace_health" and r["status"] == "PASS" for r in led), "Knowledge Palace check (palace_health) did not run"
            print("contract ledger:", len(led), "checks,", sum(1 for r in led if r["status"] == "PASS"), "pass; review card sent; approving as the owner")
            CON.approve(e["episode_id"]); e = next(x for x in st.rows("Episodes") if x.get("episode_id") == epid)
        assert e["status"] == "SCHEDULED", e
        # v12 B-OWNER (step 10; the designer of record's answer to step 10's QUESTION 1): THE LONG VIDEO'S GATE AND HIS WINDOW, walked once in a whole
        # production - its upload wrote its time, nothing moved its time, ONE planted tick of the gate thirty minutes before its slot finds it ready and
        # leaves the slot standing, and his window card is sent on its day. Here, while the row reads SCHEDULED: a later block sets its slot in the past.
        from whatifs import hdgate as HG10, notify as NT10
        from whatifs.core import parse_iso as piso10
        def ep10(): return next(x for x in store().rows("Episodes") if x["episode_id"] == e["episode_id"])
        e10 = ep10(); slot10 = e10["slot_et"]
        assert str(e10.get("uploaded_at") or "").strip(), "the long video's upload time is not on record"
        assert not str(e10.get("public_at") or "").strip(), "the gate moved a video's time before any tick"
        HG10.tick(now=gate_tick(piso10(slot10)))                 # CD-11: thirty minutes before the slot, never before its India midnight
        e10 = ep10(); assert e10["slot_et"] == slot10 and not str(e10.get("public_at") or "").strip(), "a ready long video was moved off its slot"
        assert len([x for x in NT10.open_rows() if x.get("kind") == "prepublic" and x.get("episode_id") == e["episode_id"]]) == 1, "his window card was not sent for a ready long video on its day"
        print("long gate: ready before its slot - the slot stands; his window card sent")
        from whatifs.org import palace as PAL                    # v12: the Knowledge Palace holds the founding knowledge, mirrors the show records and feeds a bounded playbook
        dly = PAL.daily(st); pal = PAL.rows(st); pb = PAL.playbook("D4", topic=e.get("premise", ""))
        assert len(pal) >= len(PAL.seed_items()[0]) > 50 and not PAL.seed_issues(), "Knowledge Palace not seeded"
        assert dly.get("canon") is not None and sum(1 for x in pal if x["kind"] == "world_canon") >= 4, ("world canon not mirrored", dly)
        assert pb["playbook_id"] and pb["tokens"] <= pb["cap"] and any(r.get("playbook_id") == pb["playbook_id"] for r in st.rows("Palace_Playbooks")), "writers' playbook out of bounds or not recorded"
        hp = PAL.health(st); assert hp["ok"], hp["problems"]
        print("knowledge palace:", len(pal), "items, version", hp["stats"]["version"], "; writers' playbook", pb["playbook_id"], pb["tokens"], "of", pb["cap"], "tokens")
        from whatifs.org import runner as ORGR, registry as OREG, memos as OMEM          # v12: the long video ran under the department contract, step by step
        from whatifs.core import S as _S12
        ep12 = e["episode_id"]; ses12 = {(s["dept"], s["trigger"]): s for s in st.rows("Sessions") if s.get("episode_id") == ep12}
        need12 = set(OREG.EPISODE_RUNS["final"]) | {("D8", "final_gate"), ("D9", "publish")}
        assert need12 <= set(ses12) and all(s["status"] == "ok" and not ORGR.verify(s) for s in ses12.values()), ("a department run is missing, broken or unproven", {k: v["status"] for k, v in ses12.items()})
        led12 = {r["feature"]: r["status"] for r in st.rows("Feature_Ledger") if r.get("episode_id") == ep12 and r.get("stage") not in ("public_door", "reach")}
        assert led12.get("dept_contract") == "PASS" and led12.get("takeaways_written") == "PASS", ("the organisation's checks did not pass", led12.get("dept_contract"), led12.get("takeaways_written"))
        seat12 = [led12.get(k) for k in ("viewer_promise", "viewer_breath", "viewer_numbers")]     # v12 V1: the viewer's seat judged this episode before pictures were paid
        assert ("D13", "seat") in ses12 and seat12 == ["PASS"] * 3, ("the viewer's seat did not run or did not pass", seat12)
        lay12 = [led12.get(k) for k in ("viewer_plain", "viewer_probe")]                           # v12 V1b: the layman test - everyday words, and the promise line-up
        assert ("D13", "probe") in ses12 and lay12 == ["PASS"] * 2, ("the layman test did not run or did not pass", lay12)
        tk12 = [t for t in st.rows("Takeaways") if t.get("episode_id") == ep12]
        assert len(tk12) >= len(need12) and not any(ORGR._takeaway_problems(t) for t in tk12), "a department run wrote no valid takeaway"
        wd12 = OMEM.watchdog(st); oh12 = ORGR.health(st); assert oh12["ok"] and _S12("ORG_WATCHDOG_AT") and _S12("ORG_SINCE"), oh12["problems"]
        assert not [m for m in OMEM.rows(st) if m["status"] in ("open", "escalated") and m["type"] == "problem_memo" and m["episode_id"] == ep12], "a problem memo of the scheduled episode is still open"
        print("organisation:", len(ses12), "department runs,", len(tk12), "takeaways,", oh12["stats"]["live"], "live memos; watchdog checked", wd12["checked"])
        assert led12.get("decisions_executed") == "PASS" and led12.get("lever_verified") == "PASS", ("the Execution Engine's checks did not pass", led12.get("decisions_executed"), led12.get("lever_verified"))
        from whatifs import models as M6r; from whatifs.org import wraps as WR6r          # v12 B6a: the director now cites what it applied - the NEXT shot plan proves the knowledge lever
        ORGR.work("D6", "plan", "", lambda b: M6r.ask("director", "DIRECTOR RULES", "Shot list for the next case.", fake_key="director").get("shots", []), measure=WR6r.m_shots, key="rehearsal: the next shot plan")
        EXE4.engine_tick(st); row4 = next((x for x in st.rows("Tickets") if x.get("id") == tk4["id"]), {}); log4 = [x["action"] for x in st.rows("Lever_Changes") if x.get("ticket_id") == tk4["id"]]
        assert row4.get("state") == "verified" and log4 == ["intent", "applied", "verified"], ("the rehearsal's decision did not become a verified change", row4.get("state"), row4.get("note"), log4)
        assert (OMEM4.get(tk4["id"], st)["resolution"] or {}).get("kind") == "lever_verified" and not EXE4.lever_issues(st)[0] and not EXE4.decision_issues(st)[0], "the ticket was not closed on the ledger"
        prm4 = next((x for x in st.rows("Decisions") if x.get("id") == "PRM-" + tk4["id"]), {})
        assert prm4.get("rule") == "PROMISE" and prm4.get("state") == "open" and prm4.get("key") == "shorts_engaged_90d", ("the lever's promise row (execute._promise_start) was not written", prm4)      # FIX2-U2REH (SF F2): _promise_start swallows its own errors
        print("execution engine: ticket", tk4["id"], "->", row4["state"], "|", " > ".join(log4), "|", str(row4.get("proof"))[:110])
        from whatifs import cli as CLI5, contract as CON5                 # v12 B5: the learning job's research round, run for real: agenda -> research memo -> blind Board -> the Council's level
        from whatifs.org import rnd as RND5, board as BRD5
        CLI5.research_round()
        rs5 = {(s["dept"], s["trigger"]): s["status"] for s in st.rows("Sessions") if s.get("dept") in ("D2", "D3")}
        assert rs5.get(("D2", "daily")) == "ok" and rs5.get(("D2", "weekly")) == "ok" and rs5.get(("D3", "assess")) == "ok", ("R&D or the Review Board did not finish a clean run", rs5)
        rm5 = [m for m in OMEM.rows(st) if m["type"] == "research_memo"]; am5 = [m for m in OMEM.rows(st) if m["type"] == "assessment_memo"]
        assert rm5 and all(m["status"] == "resolved" and (m["resolution"] or {}).get("kind") == "assessment_memo" for m in rm5), "a research memo was not assessed"
        assert len(am5) == len(rm5) and all(not BRD5.assessment_issues(m) for m in am5), [BRD5.assessment_issues(m) for m in am5]
        assert all((m.get("links") or {}).get("verified") == "rnd.verify" and RND5.ceiling_of(m) >= m["body"]["evidence_ceiling"] for m in rm5), "a research memo without code-verified sources"
        bl5 = st.rows("Board_Log"); assert {r["family"] for r in bl5} == {"claude", "gemini"} and {r["verdict"] for r in bl5 if r["canary"]} == {"canary"}, "the Board was not two families or missed its canary"
        since5 = _S12("ORG_SINCE"); set_setting("ORG_SINCE", (now_utc() - dt.timedelta(hours=72)).strftime("%Y-%m-%dT%H:%M:%SZ"))   # the check waits 48 h on a new Sheet: age it to judge the cycle just run
        rc5 = CON5.p_research_cadence({}); set_setting("ORG_SINCE", since5); assert rc5[0] == "PASS", rc5
        print("R&D + Review Board:", len(rm5), "research memo(s) ->", ", ".join(f"{m['body']['kind']}:{m['body']['verdict']}" for m in am5), "| canary rejected by both families |", rc5[1][:120])
        from whatifs.org import council as COUNCIL11, schemas as SC11      # v12 B6b: the learning job's Council round, run for real after the Board; no Strategy round follows (a trial it files is taken in a later round)
        cm10 = OMEM.write({"type": "creative_memo", "from_dept": "D6", "to_depts": ["C"], "subject": "Rehearsal: his input as a picture idea",      # v12 B10 K8.1: the cycle's creative memo - after the Board's assessment, before the Council sits
                           "body": {"idea": "Rehearsal idea of the organisation's cycle: open the deep-sea Short on the light going out, not on the title.", "kind": "idea",
                                    "rationale": "Written by the rehearsal after the Review Board's assessment, so that the Council's session has a creative memo of this run to take up."}})
        CLI5.council_round(); st11 = store()
        cs11 = [s for s in st11.rows("Sessions") if s.get("dept") == "C" and s.get("trigger") == "session"]
        assert cs11 and cs11[-1]["status"] == "ok", ("the Council did not sit a clean session", [(s.get("status"), s.get("error")) for s in cs11])
        sid11 = cs11[-1]["id"]; by11 = {m["id"]: m for m in OMEM.rows(st11)}
        dm11 = [m for m in by11.values() if m["type"] == "decision_memo" and m["from_dept"] == "C" and (m.get("links") or {}).get("session") == sid11]
        for a11 in [m for m in by11.values() if m["type"] == "assessment_memo"]:
            r11 = a11.get("resolution") or {}; d11 = by11.get(str(r11.get("ref") or "")) or {}
            assert (a11["status"] == "resolved" and r11.get("kind") == "decision_memo" and d11.get("from_dept") == "C") or (a11["status"] in SC11.LIVE and "C" in OMEM.holders(a11)), ("an assessment the Council neither decided nor holds", a11["id"], a11["status"], r11)
        assert all(COUNCIL11.decision_issues(d11, by11, st11) == [] for d11 in dm11), [(d11["id"], COUNCIL11.decision_issues(d11, by11, st11)) for d11 in dm11]
        jl11 = [x for x in st11.rows("Council_Log") if x.get("session_id") == sid11 and x.get("kind") == "judge"]; fams11 = sorted({x["family"] for x in jl11})
        assert COUNCIL11._void_memo(st11) is None, ("the Council's jury was void: its void memo is open (code review 1, finding 16; READERS_B6b_sf 1)", [x["family"] for x in jl11])
        if jl11: assert fams11 == ["claude", "gemini"] and all(any(x.get("canary") == "TRUE" for x in jl11 if x["family"] == f11) for f11 in fams11), ("the Council's jury was not both families with the canary rejected (code review 1, finding 16: a void jury fails)", fams11)
        assert not EXE4.decision_issues(st11)[0] and COUNCIL11.schedule_issues(st11, now_utc()) == [], (EXE4.decision_issues(st11)[:2], COUNCIL11.schedule_issues(st11, now_utc()))
        ms11 = next((t.get("measures") for t in st11.rows("Takeaways") if t.get("session_id") == sid11), None) or {}; ms11 = json.loads(ms11) if isinstance(ms11, str) else ms11
        print("council:", len(dm11), "decision(s) |", sum(len(d11["body"].get("tickets") or []) for d11 in dm11), "ticket(s),", sum(1 for d11 in dm11 if (d11.get("links") or {}).get("candidate")), "filed with Strategy,",
              sum(1 for d11 in dm11 if d11["body"].get("lever_class") == "none"), "no change | jury:", "+".join(fams11) or "not needed", "| canary", "rejected" if jl11 and COUNCIL11._void_memo(st11) is None else "-",
              "| options", ms11.get("options", 0), "stood", ms11.get("stood", 0), "| Rs", round(sum(float(x.get("cost_inr") or 0) for x in st11.rows("Org_Audit") if x.get("run_id") == sid11 and x.get("budget") == "org"), 2))
        rm10 = next((m for m in by11.values() if m["type"] == "research_memo" and (m["body"].get("gap") or {}).get("source") == "owner"), None)      # v12 B10 K8-R2 (M3): the chain's own decision - the Council's, on his input
        assert rm10, ("the store holds no research memo of his input", sorted({m["type"] for m in by11.values()}))
        dc10 = next((d11 for d11 in dm11 if (d11.get("links") or {}).get("item") == "memo:" + str((rm10.get("resolution") or {}).get("ref"))), None); assert dc10, ("the Council took no decision on his input", rm10["id"], rm10.get("resolution"))
        tk10 = [by11[i10] for i10 in dc10["body"].get("tickets") or [] if i10 in by11]; assert tk10, ("the Council's decision on his input names no ticket", dc10["id"], dc10["body"].get("decision"))
        dep10 = tk10[0]["to_depts"][0]; assert dep10 in OREG.PROMPT, ("the ticket is to a department with no creative run to prove it by", dep10, tk10[0]["id"])      # the run is of the ticket's own department, its trigger and key from the registry (REG.PROMPT)
        trig10, spec10 = next(iter(OREG.PROMPT[dep10].items())); key10 = spec10["key"]
        assert key10 == "director", ("the Council's ticket left the shot plan's department: its fake is not the director (RULING_K8b K8b-2 maps the owner's gap to D6)", dep10, key10)      # v12 B10 RUL-B10B
        EXE4.engine_tick(store())                                                    # the engine takes the ticket up (a knowledge item is applied now)
        ORGR.work(dep10, trig10, "", lambda b: M6r.ask(key10, key10.upper() + " RULES", "Shot list for the next case.", fake_key=key10).get("shots", []), measure=WR6r.m_shots if key10 == "director" else None, key="rehearsal: the run after the Council")
        EXE4.engine_tick(store()); rows10 = {x["id"]: x for x in store().rows("Tickets")}
        assert all((rows10.get(t10["id"]) or {}).get("state") == "verified" for t10 in tk10), ("the Council's decision on his input did not become a verified change", [(t10["id"], (rows10.get(t10["id"]) or {}).get("state"), (rows10.get(t10["id"]) or {}).get("note")) for t10 in tk10])
        assert any(str((rows10.get(t10["id"]) or {}).get("target") or "").startswith("palace:") for t10 in tk10), ("cycle link 8: the Council's decision on his input changes no palace item", [(rows10.get(t10["id"]) or {}).get("target") for t10 in tk10])
        print("org cycle: the Council's ticket", ", ".join(t10["id"] for t10 in tk10), "-> verified")
        tkE = OMEM.write({"type": "ticket", "from_dept": "D8", "to_depts": ["D12"], "subject": "Rehearsal: a build request of Quality for Operations",      # v12 B10 K8-R2: the build REQUEST only (sender D8: the registry names no sender of a lever class - measured, DESIGN_B10_K8d part 3); Operations' own run writes the row
                          "body": {"lever_class": "E", "target": "code:rehearsal-b10-build-request", "acceptance_test": "the new test fails without the change and passes with it", "rollback": "revert the pull request",
                                   "value": {"spec": "Rehearsal request: add one check that a planted fault is named in the run log.", "files": ["whatifs/qc.py"], "tests_to_add": ["tests/test_rehearsal_build_request.py::test_the_planted_fault_is_named"],
                                             "acceptance": "the new test fails without the change and passes with it", "kind": "feature", "max_turns": 10, "max_minutes": 10}},
                          "done_when": "Operations planned the build or wrote down why not"})
        EXE4.engine_tick(store()); rowE = next((x for x in store().rows("Tickets") if x.get("id") == tkE["id"]), {})
        assert rowE.get("state") == "dry" and rowE.get("dept") == "D12", ("the build request was not written down as a dry run by Operations", rowE.get("state"), rowE.get("note"))
        # v12 B10 K8d-2 (M4, K8b-4 C-1): TWO LONG VIDEOS BORN AFTER THE TRIAL - `_verify_arm` needs EXEC_ARM_OUTPUTS (2) long videos made after the change that carry
        # its arm in Video_Features; the class C trial row of Strategy ("verified") is read back below. RULING_B10D (1): the FIRST is about the run's own real Short, ranked first by
        # its slow clock's reading (class "measured", the reading the first long video's Short got), with links 9-10's ONE forced Drive failure in front of it - met by its opening
        # footage, repaired by B7's loop AFTER the run of the Council's ticket (cycle link 9's floor). The SECOND goes by his own locked topic (rule C (i)), with no fault.
        slot10a = (now_utc() + dt.timedelta(hours=34)).strftime("%Y-%m-%dT%H:%M:%SZ"); slot10b = (now_utc() + dt.timedelta(hours=58)).strftime("%Y-%m-%dT%H:%M:%SZ")
        ep10a, ep10b = ("EP" + (dt.datetime.strptime(epid[2:], "%Y%m%d%H%M") + dt.timedelta(minutes=k10)).strftime("%Y%m%d%H%M") for k10 in (1, 2))
        lad10 = LAD12.rows(); used10 = {x.get("topic") for x in lad10 if x.get("state") in LAD12.TAKEN}      # RULING_B10D (1): the run's own real Short becomes the next topic by its reading
        sh10 = next((x for x in lad10 if x["id"] in ("SH" + epid[2:], "SHB" + epid[2:]) and x.get("state") == "READ" and x.get("topic") not in used10), None); assert sh10, ("no real Short of this run is left for the first long video after the trial", {x["id"]: x.get("state") for x in lad10})
        tpl10 = next(x for x in store().rows("Analytics") if x.get("yt_id") == used12[0]["yt_id"]); top10 = max([1000] + [int(float(x.get("engaged") or 0)) for x in LAD12.candidates()])
        store().append("Analytics", [dict(tpl10, yt_id=sh10["yt_id"], episode_id=sh10["id"], views=str(20 * top10), engaged_views=str(10 * top10), avg_view_pct="99", subs=str(10 * top10), shares=str(10 * top10))])      # the slow clock's reading of that Short, in the form of the first one's
        sim10 = str(S("SCRIPT_SIMILARITY_MAX") or "0.35"); set_setting("SCRIPT_SIMILARITY_MAX", "1")      # RULING_B10G: a NAMED rehearsal setting for the two long videos after the trial only (RULING_V4bFS, as tools/sweep.py:342): the offline writer has ONE long text (whatifs/fakes.py _lines/_ending), so a later long script of this Sheet is ~81% like the first (B10P red: contract:originality); the guard must still RUN (checked below); check originality holds at its real line in tests/test_v12_b10.py
        imp10 = str(S("IMPACT_VARIETY_MAX") or "0.97"); set_setting("IMPACT_VARIETY_MAX", "1.01")      # RULING_B10I: a NAMED rehearsal setting for the same two long videos (as SCRIPT_SIMILARITY_MAX above): the offline writer's one long text gives each long video the same 10-s event pattern, so the second is 1.00 like the first (B10R red: contract:impact_map V9); p_impact holds at sim >= the line, so the named line is above 1 (a cosine is at most 1); the check must still RUN and PASS (checked below); V9 holds at its real line in tests/test_v12_b10.py
        jk10 = str(S("JOKE_EVERY_SEC_LONG") or "15"); set_setting("JOKE_EVERY_SEC_LONG", "20")      # RULING_B10K: a NAMED rehearsal setting for the same two long videos (as the two lines above): the offline writer (whatifs/fakes.py _punch_to_rule) counts ONE opening line of SHORT_HOOK_WORDS_MAX words, but a long video about a Short whose hook has no question and no 'you' opens on TWO (the lab's line, then the Short's: hooks.run_hooks), so its 6 punchlines meet a script that needs 7 (B10S F2/S2 red: contract:joke_density, a 'must' only in F2); at 20 s the need of a script under 140 s is at most 6; the check must still RUN (checked below); joke_density holds at its real line in tests/test_v12_b10.py
        PUB.FAKE_FAULTS["drive"] = {"download_fail": 1}                                  # links 9-10 (cycle _qa_problem / _repair): ONE forced failure, met by this video's opening footage, after the run of the Council's ticket
        r10a = EP.produce(slot10a, episode_id=ep10a); assert r10a.get("ok"), ("the first long video after the trial was held or not made - what held it:", r10a.get("problems"), r10a.get("skipped"), r10a.get("why"))
        assert PUB.FAKE_FAULTS["drive"]["download_fail"] == 0, ("the forced failure of the first long video after the trial was never met", PUB.FAKE_FAULTS.get("drive"))
        rm10a = OMEM4.find(live=False, type="repair_memo", episode_id=ep10a); assert len(rm10a) == 1 and (OMEM4.get(rm10a[0]["links"]["problem"])["resolution"] or {}).get("kind") == "repair_memo", ("links 9-10: the forced failure of the first long video after the Council was not repaired", rm10a)
        assert (LAD12.row(sh10["id"]) or {}).get("state") == "USED", ("the first long video after the trial is not about the run's own real Short", sh10["id"], (LAD12.row(sh10["id"]) or {}).get("state"))
        set_setting("OWNER_NEXT_PREMISE", json.dumps({"premise": "What if the moon forgot to rise for one night?", "headline": "The Moon Forgot", "brief": {"premise": "What if the moon forgot to rise for one night?"}, "brief_id": "OBREHB" + epid[-8:], "set_at": iso_now()}))
        r10b = EP.produce(slot10b, episode_id=ep10b); assert r10b.get("ok"), ("the second long video after the trial was held or not made - what held it:", r10b.get("problems"), r10b.get("skipped"), r10b.get("why"))
        set_setting("SCRIPT_SIMILARITY_MAX", sim10)                                  # RULING_B10G: the real line is back before anything else of the run (the script preview below meets it as in every earlier green run)
        set_setting("IMPACT_VARIETY_MAX", imp10)                                     # RULING_B10I: the real line is back before anything else of the run
        set_setting("JOKE_EVERY_SEC_LONG", jk10)                                     # RULING_B10K: the real line is back before anything else of the run
        fp10 = {str(x.get("episode_id") or "") for x in store().rows("Script_Fingerprints")}; og10 = {x.get("episode_id"): x.get("status") for x in st_rows("Feature_Ledger") if x.get("feature") == "originality" and x.get("episode_id") in (ep10a, ep10b)}
        assert {ep10a, ep10b} <= fp10 and og10 == {ep10a: "PASS", ep10b: "PASS"}, ("RULING_B10G: the originality guard did not run for a long video after the trial", sorted({ep10a, ep10b} - fp10), og10)
        mp10 = {str(x.get("episode_id") or "") for x in store().rows("Impact_Maps")}; im10 = {x.get("episode_id"): x.get("status") for x in st_rows("Feature_Ledger") if x.get("feature") == "impact_map" and x.get("episode_id") in (ep10a, ep10b)}
        assert {ep10a, ep10b} <= mp10 and im10 == {ep10a: "PASS", ep10b: "PASS"}, ("RULING_B10I: the Impact Map check did not run or did not pass for a long video after the trial", sorted({ep10a, ep10b} - mp10), im10)
        vp10 = {x.get("episode_id"): x.get("status") for x in st_rows("Feature_Ledger") if x.get("feature") == "viewer_probe" and x.get("episode_id") in (ep10a, ep10b)}
        assert vp10 == {ep10a: "PASS", ep10b: "PASS"}, ("RULING_B10M: the promise line-up did not run or did not pass for a long video after the trial", vp10)
        jd10 = {x.get("episode_id"): x.get("status") for x in st_rows("Feature_Ledger") if x.get("feature") == "joke_density" and x.get("episode_id") in (ep10a, ep10b)}
        fm10 = {}
        for x10 in store().rows("Episodes"):
            if x10.get("episode_id") in (ep10a, ep10b):
                dj10 = x10.get("draw_json"); dj10 = json.loads(dj10) if isinstance(dj10, str) and dj10.strip() else (dj10 or {}); fm10[x10["episode_id"]] = str(dj10.get("format") or "")
        from whatifs import formats as FMT10
        assert set(jd10) == {ep10a, ep10b} and all(jd10[e10] in (("PASS",) if FMT10.rule("joke_density", fm10.get(e10, "")) == "must" else ("PASS", "N/A")) for e10 in (ep10a, ep10b)), ("RULING_B10K: the joke rule did not run or did not pass for a long video after the trial", jd10, fm10)
        EXE4.engine_tick(store())                                                    # the engine reads the trial back: two long videos born after it carry its arm
        rowc = next((x for x in store().rows("Tickets") if x.get("lever_class") == "C" and x.get("from_dept") == "D1"), {})
        assert rowc.get("state") == "verified" and "long video(s) made after the change carry arm" in str(rowc.get("proof") or rowc.get("note")), ("the trial was not verified by two long videos born after it", rowc.get("state"), rowc.get("note"), rowc.get("proof"))
        print("trial, class C:", rowc["id"], "->", rowc["state"], "| two long videos", ep10a, ep10b, "|", str(rowc.get("proof") or rowc.get("note"))[:110])
        from whatifs.core import S as _S89; np89 = _S89("NEXT_PREMISE")      # v8.9: the scheduled video leaves its tease for the next episode (v8.9.1: only a saved plan uses it up)
        # v7.4 checks: research brief, the opening line, reviewable cut map. v12 V2c-b2b: this long video is about a promoted Short, so its first line is that
        # Short's own hook and no hook lab ran (the lab's ten lines and their rules are proven by the long video made under an override, tests/test_v12_opening_e2e.py)
        d74 = os.path.dirname(r["master"])
        from whatifs import hooks as HK74; hk = json.load(open(os.path.join(d74, "hooks.json"))); sec = hk.get("second") or {}      # V4's repair C25: a hook without a question or "you" follows the lab's line
        assert hk.get("applied") and ((hk.get("source") == "short" and hk.get("short") == used12[0]["id"] and len(hk["candidates"]) == 1 and HK74.stake(hk["candidates"][0]["line"]))
                                      or (sec.get("short") == used12[0]["id"] and not HK74.stake(sec.get("line")))), ("the opening line is neither the promoted Short's hook nor the lab's line before it", {k: hk.get(k) for k in ("source", "short", "applied", "status", "second")})
        cm = json.load(open(os.path.join(d74, "cutmap.json"))); assert cm["apply_policy"].startswith("REVIEW ONLY"), "cut map must stay review-only"
        assert st.rows("Research_Brief") and st.rows("Hook_Candidates"), "v7.4 reports missing from the store"
        print("v7.4 checks ok")
        # v8.1 checks: two recurring roles reach the timeline with their own voices, no label is ever spoken, the format is code-checked
        import glob
        from whatifs import format_engine as FE
        tl81 = json.load(open(glob.glob(os.path.join(d74, "voice*timeline*.json"))[0])); who = {u.get("speaker") for u in tl81["units"]}
        assert voices2b <= who, f"both roles must speak (F3: its one voice): {who}"                                   # v12 V2b: one voice in F3 (changed by design)
        assert not tl81.get("voice_fallback"), "a character voice fell back to the narrator"
        assert not any("[" in u["text"] or u["text"].upper().startswith(("DIRECTOR", "SKEPTIC")) for u in tl81["units"]), "a speaker label was spoken"
        with FMT12.using(fmt2b):                                                       # v12 V2b: checked in the long video's own format (F3: one voice - changed by design)
            assert FE.check_script(open(os.path.join(d74, "captions.srt")).read() and "\n".join(f"[{u['speaker']}] {u['text']}" for u in tl81["units"] if u["speaker"] != "NARRATOR"))["ok"]
        print("v8.1 checks ok")
        # v8.2 checks: final QC passed with its sync numbers, reactions were placed and recorded, checkpoints were removed after scheduling
        st82 = store(); ep82 = [e for e in st82.rows("Episodes") if e.get("yt_id")][0]
        assert ep82["status"] in ("SCHEDULED", "LIVE1", "LIVE") and not CK.has(ep82), ep82["status"]
        assert st82.rows("Reaction_Map") or "SKEPTIC" not in voices2b, "no reaction moment was recorded"            # v12 V2b: a reaction is the foil's line - F3 has none (changed by design)
        from whatifs.core import flush_log; flush_log(); runlog = " ".join(str(r.get("message", "")) for r in st82.rows("Run_Log"))
        assert "QC long video: PASS" in runlog and "audio_offsets" in runlog, "final QC did not run or did not pass"
        print("v8.2 checks ok")
        # v8.3 checks: no third voice, all three audience asks spoken, the segments were cleaned up, the first line is the Director's, the fact check ran
        from whatifs import cta as CTA83
        assert "NARRATOR" not in who, f"a third voice was used: {who}"
        if own2b:                                                                     # v12 V2b: a format with its own ending - its row's asks, recognised by code on the script (changed by design)
            sc2b = json.load(open(os.path.join(d74, "plan.json")))["room"]["script"]["script"]
            asks = [CTA83.is_ask(CTA83._peel(l)[3]) for l in sc2b.split("\n") if l.strip() and not l.startswith("##")]; asks = [k for k in asks if k]
            assert set(asks) == set(FMT12.asks(fmt2b)), f"the asks of format {fmt2b} are not its own: {asks}"      # its KINDS: a two-line ask is one ask of one kind
        else:
            asks = {CTA83.kind_of_text(u["text"]) for u in tl81["units"]} - {None}
            assert asks == {"like", "subscribe", "share"}, f"audience asks missing or doubled: {asks}"
        assert tl81["units"][0]["speaker"] == "DIRECTOR", "the opening line must be the Director's"
        assert "fact check" in runlog, "the fact check did not run"
        assert not glob.glob(os.path.join(d74, "seg*_*.mp4")), "big intermediate segments were not removed"
        print("v8.3 checks ok")
        # v8.0 checks: the optional table read (off by default) - one room run with it on, using fake models
        from whatifs import room as ROOM, tableread as TR
        from whatifs.sampler import draw as DRAW
        assert TR.active_arm("ANY", "off")[0] == "off" and e.get("draw_json"), "table read must be off by default"
        set_setting("TABLE_READ_MODE", "on"); set_setting("ROOM_MODE", "v1")      # v11: the table read belongs to room v1 (v2 drops role memos by design)
        rr = ROOM.run_room(DRAW("EPTABLE", "collective"), "EPTABLE")
        assert rr["table_read"]["arm"] == "on" and rr["director_notes"], "table read did not run"
        set_setting("ROOM_MODE", "v2")
        assert {x["kind"] for x in st.rows("Table_Read") if x["episode_id"] == "EPTABLE"} >= {"objection", "director_note"}, "Table_Read rows missing"
        set_setting("TABLE_READ_MODE", "off")
        assert "NOT ENOUGH DATA" in TR.abtest_report()["verdict"], "abtest must refuse to conclude without data"
        print("v8.0 checks ok")
        past = (now_utc() - dt.timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M:%SZ")
        st.update("Episodes", "episode_id", e["episode_id"], {"slot_et": past})
        a = MG.tick(); assert a["action"] == "release1", a; MG.release(e["episode_id"], "release1")
        assert ep10()["status"] == "LIVE","the long video's release is one step: public -> the channel comment -> LIVE"
        a = MG.tick(); assert not str(a.get("action")).startswith("release"), ("nothing else is released for a long video", a)
        # v12 V2c-b2b: THE CUT-DOWNS ARE GONE - no reel file, no reel cover, no reel on the release record, no reel strategy in the draw, no reel upload
        # on the episode's row; the only short videos that went out are the two standalone Shorts, each through Publishing's own run (tab Release_Sheet).
        rel85 = json.load(open(os.path.join(d74, "release.json"))); e85 = ep10(); dj85 = json.loads(e85["draw_json"])
        junk85 = [f for f in os.listdir(d74) if re.match(r"(reel\d|cover\d|r\d_|clean\d)", f)]
        assert not junk85 and "reels" not in rel85 and "reel_style" not in dj85 and "reel_formats" not in dj85 and "reel" not in (dj85.get("strategies") or {}), ("a cut-down reel was planned or made", junk85, sorted(rel85))
        assert not any(str(e85.get(k) or "").strip() for k in ("reel1_yt", "reel2_yt", "reel3_yt", "reel4_yt", "ig1", "fb1")), ("a cut-down reel was uploaded", e85)
        assert rel85.get("title_b") and rel85.get("thumb_b") and os.path.exists(os.path.join(d74, "thumb_b.jpg")), "packaging rescue files missing"
        assert {x.get("kind") for x in st.rows("Release_Sheet")} == {"short"} and {x.get("id") for x in st.rows("Release_Sheet")} == {x["id"] for x in lad12.values()}, "a short video went out that is not a standalone Short"
        day2 = (now_utc() - dt.timedelta(hours=27)).strftime("%Y-%m-%dT%H:%M:%SZ")
        st.update("Episodes", "episode_id", e["episode_id"], {"slot_et": day2})
        a = MG.tick(); assert not str(a.get("action")).startswith("release"), ("a day later nothing is released for the long video either", a)
        print("cut-downs: none made, none uploaded; short videos out:", len({x.get("id") for x in st.rows("Release_Sheet")}), "standalone Shorts through the release sheet")
        print("v8.5 checks ok")
        MG.trend_scout(); print("trends ok")
        old = (now_utc() - dt.timedelta(days=10)).strftime("%Y-%m-%dT%H:%M:%SZ")      # v12 V4b step 2: the rescue reads at 168-216 h; 10 days old = 'too old' (fake mode has no view counts)
        st.update("Episodes", "episode_id", e["episode_id"], {"slot_et": old})
        MG.learn(); assert st.rows("Analytics"), "no analytics"; print("learn ok")
        from whatifs import caretaker as CTK_; CTK_.backup(); CTK_.backup_proof(); assert S("BACKUP_PROVEN").endswith("|whole"), S("BACKUP_PROVEN"); print("backup ok: read back, rebuilt into an empty store, counted")      # the open rows, row 17
        assert re.search(r"too old|v9 rotation test", str(next(x for x in st.rows("Episodes") if x["episode_id"] == e["episode_id"])["pkg_check"])), "packaging check did not run"      # v9: the rotation test replaces the v8.5 rescue
        # v8.6 checks: analytics carry a diagnosis and a data note, the published title passes the click checks, lessons are routed, the tabs exist
        from whatifs import growth as GR86
        a86 = [x for x in st.rows("Analytics") if x["episode_id"] == e["episode_id"]][-1]
        assert a86.get("diagnosis") and a86.get("data_note") == "ok", a86
        e86 = next(x for x in st.rows("Episodes") if x["episode_id"] == e["episode_id"])
        assert not [i for i in GR86.title_issues(e86["title"]) if i.startswith(("long", "short"))], e86["title"]
        assert "Strategy_Log" in TABS and isinstance(st.rows("Strategy_Log"), list)
        print("v8.6 checks ok")
        # v8.7 checks: packaging-first promise, rhythm plan, retention gate record, beat map, sound textures planned, playbook seeded + weekly research vetted,
        # the maintenance reserve is inside the cap, the related-video link never points at an unreleased video
        from whatifs import governor as G87, growth as GR87
        d87 = json.loads(next(x for x in st.rows("Episodes") if x["episode_id"] == e["episode_id"])["draw_json"])
        assert (d87.get("promise") or {}).get("title") and (d87.get("rhythm_plan") or {}).get("opener") and (d87.get("retention_check") or {}).get("checked"), "v8.7 plan fields missing"
        assert d87.get("beat_map") and d87.get("duration_sec") and d87["strategies"].get("rhythm") and d87["strategies"].get("sound"), "beat map / new strategies missing"
        sh87 = json.load(open(os.path.join(d74, "plan.json")))["shots"]
        assert sum(1 for s in sh87 if s.get("sound") not in (None, "none")) >= 2, "no sound texture was planned"
        pb87 = st.rows("Playbook")
        assert sum(1 for r in pb87 if r.get("added") == "seed") >= 7 and any(r.get("status") == "trial" for r in pb87), "playbook not seeded or research not vetted"
        assert not any("sub4sub" in r.get("rule", "") or not r.get("source", "").startswith(("http", "desk:")) for r in pb87), "an unsourced or platform-gaming rule got in"
        assert abs(G87.production_room_inr() - (G87.remaining_inr() - 100 - G87.earmark_left_inr() - G87.specials_left_inr() - G87.org_left_inr())) < 1e-6, "maintenance reserve (and v9.4a/v10: the owner's earmarks) must sit inside the cap"
        assert GR87.related_episode([{"episode_id": "X", "status": "SCHEDULED", "yt_id": "abc"}]) is None, "a scheduled video must never be linked"
        print("v8.7 checks ok")
        # v8.9 checks: style lock on every paid shot prompt, a guest chosen, the next-episode tease set and spoken, the plan check ran
        lock89 = S("STYLE_LOCK")
        assert all(lock89 in (s_.get("prompt") or "") for s_ in sh87 if s_.get("type") in ("still", "living", "kling")), "style lock missing on a paid shot"
        assert d87.get("guest") and d87.get("tier") == "public", "guest / tier missing from the draw"
        if S("ENDINGS_ON", bool) and LAD12.on():                                      # v12 V2b: under the ladder no video promises a next topic (issue 101; changed by design)
            assert not (d87.get("next_tease") or {}).get("line") and not np89 and not rr["spine"].get("teased_premise"), ("a next topic was promised under the ladder", d87.get("next_tease"), np89)
        else:
            assert (d87.get("next_tease") or {}).get("line") and np89 and json.loads(np89).get("premise") == d87["next_tease"]["premise"], "next-episode tease not set when the video was scheduled"
            assert rr["spine"].get("teased_premise") == json.loads(np89)["premise"], "the next room (EPTABLE) must be handed the teased premise"
        assert S("NEXT_PREMISE") == np89, "v8.9.1: a room alone (no saved plan) must NOT use up the teased premise"
        cams = [x.get("camera") for x in sh87 if x.get("camera")]
        from whatifs.render import CAMERA_MOVES as _CM
        assert cams and all(c in _CM for c in cams) and "spin_wildly" not in cams, "Director camera suggestions must be validated (only library moves kept)"
        print("v8.9 checks ok")
        # v8.10 checks: Gemini voice with the cast, premise scores by two judges, Owner's Cut, immersion, technique library, Script Preview round trip
        if tl81.get("engine") == "eleven":                                       # the tools join part B (h3): fal's key there and the month pays it - the new voice speaks the long video (voice._eleven_wanted)
            assert voices2b <= set(tl81.get("eleven_voices", {})), f"the narration did not use the new voice's cast: {tl81.get('eleven_voices')}"
        else: assert tl81.get("engine") == "gemini" and voices2b <= set(tl81.get("gemini_voices", {})) <= {"DIRECTOR", "SKEPTIC", "JUDGE", "WITNESS"}, "the narration did not use the Gemini cast voices"      # v12 V2b: F3's one voice
        assert all(u["words"] for u in tl81["units"]), "a Gemini line has no word timings"
        from whatifs.voice_lab import cast_samples
        cs = cast_samples(os.path.join(work, "cast_samples")) if os.makedirs(os.path.join(work, "cast_samples"), exist_ok=True) is None else []
        assert len([x for x in cs if x[1]]) == 15 and re.match(r"(\d+)/\1 ", cs[0][2]) and int(cs[0][2].split("/")[0]) in (20, 24)      # v9.2: + the 4 trial characters, f"cast samples / voice check: {cs[:2]}"
        st810 = store(); flush_costs()
        assert len(st810.rows("Cast")) == 20 and st810.rows("Voice_Check"), "cast tab / voice check missing"
        ps = st810.rows("Premise_Scores"); assert ps and any(str(r["chosen"]) == "True" for r in ps) and all(r["claude_score"] and r["gemini_score"] for r in ps), "premise scores"
        assert st810.rows("Owners_Cut") and st810.rows("Technique_Library"), "Owner's Cut / technique library missing"
        assert any(c["item"] in (("gemini_tts", "eleven_tts") if tl81.get("engine") == "eleven" else ("gemini_tts",)) for c in st810.rows("Cost_Log")), "TTS cost not logged"      # the tools join part B (h3): the new voice's own cost item when it spoke
        assert any(r["grid"].startswith("llm-") and r["status"] == "FRESH" for r in st810.rows("Premises")), "the LLM premise bank was not made"
        epd = json.loads([e for e in st810.rows("Episodes") if e.get("yt_id")][0]["draw_json"]); assert epd.get("cast") and epd.get("owners_cut"), "cast / Owner's Cut not recorded"
        from whatifs import preview as PV
        pv = PV.run(); assert pv["ok"]; dr = st810.rows("Script_Previews")[-1]; assert dr["status"] == "DRAFT"
        PV.decide("APPROVE " + dr["draft_id"]); assert store().rows("Script_Previews")[-1]["status"] == "APPROVED"
        print("v8.10 checks ok")
        from whatifs.org import cite as CITE6, canon as CANON6           # v12 B6a: the Palace INSIDE the creative prompts, citations verified by quote, the show's canon
        led6 = {r["feature"]: (r["status"], r.get("evidence")) for r in st810.rows("Feature_Ledger") if r.get("episode_id") == ep12 and r.get("stage") not in ("public_door", "reach")}
        assert all(led6.get(k, ("missing",))[0] == "PASS" for k in ("palace_injected", "palace_cited", "canon_in_brief")), ("creative checks", {k: led6.get(k) for k in ("palace_injected", "palace_cited", "canon_in_brief")})
        cr6 = CITE6.creative_runs(ep12, st810)
        assert all(r6 is not None and r6.get("inject") == "prompt" and CITE6._receipt(r6, "ACT").get("applied") for _d6, _t6, r6, _h6 in cr6), "a creative run did not put its playbook into the prompts or has no verified citation"
        rec6 = PAL.get(CANON6.case_id(ep12), st=st810)
        assert rec6 and rec6["status"] == "accepted" and PAL.aired(rec6) and rec6["derived_from"], "the episode's case record did not become canon on air"
        cm6 = [m for m in OMEM.rows(st810) if m["type"] == "creative_memo"]
        assert cm6 and all(m["to_depts"] == ["C"] for m in cm6) and len({m["body"]["idea"] for m in cm6}) == len(cm6), "no distinct creative memo reached the Council's queue"
        dr6 = next(s for s in st810.rows("Sessions") if s.get("dept") == "D4" and s.get("trigger") == "draft" and s.get("episode_id") == dr["draft_id"])
        ld6, ac6 = CITE6._receipt(dr6, "LOAD"), CITE6._receipt(dr6, "ACT"); room6 = PV._unpack(store().rows("Script_Previews")[-1]["room_json"])["room"]
        aired6 = [PAL.get(CANON6.case_id(x6), st=st810) for x6 in (ep12, ep10a, ep10b)]      # RULING_B10J: this run aired THREE long videos before this draft (B10 K8d-2: ep10a, ep10b after the trial); the debt is the NEWEST aired case (canon.must_cite: one id), never the trial's by name
        assert all(a6 and a6["status"] == "accepted" and PAL.aired(a6) and a6["derived_from"] for a6 in aired6), ("RULING_B10J: a long video of this run did not become canon on air", [(x6, (a6 or {}).get("status")) for x6, a6 in zip((ep12, ep10a, ep10b), aired6)])
        top6 = max(PAL.aired(a6) for a6 in aired6); due6 = [a6["id"] for a6 in aired6 if PAL.aired(a6) == top6]      # the newest on air (a tie inside one minute of the aired tag: either id is the newest)
        assert dr6["status"] == "ok" and len(ld6.get("must") or []) == 1 and ld6["must"][0] in due6, ("the next script was not given the continuity debt to the newest aired case", dr6["status"], ld6.get("must"), due6)
        q6 = next((c.get("where") for c in ac6.get("citations") or [] if c.get("id") == ld6["must"][0]), "")
        assert room6.get("org_session") == dr6["id"] and CITE6.found(q6, CITE6.tokens(room6["script"]["script"])), ("the callback to the newest aired case is not in the next draft's script", q6)
        print("creative departments:", ", ".join(f"{d6} {t6} {len(CITE6._receipt(r6, 'ACT').get('applied') or [])} verified" for d6, t6, r6, _h6 in cr6),
              f"| case {rec6['id']} on air | debt {ld6['must'][0]} (the newest of {len(aired6)} aired) | {len(cm6)} creative memo(s) | next draft paid its debt: '{q6[:60]}'")
        # v8.11 checks: prompt caching recorded per episode, the opening Kling hook + the impact clips, measured-vs-estimated AI cost row,
        # the Premise_Bench refilled by the learning job and used first by the next room, below-the-bar never skips
        flush_costs(); from whatifs.core import flush_log as _fl; _fl()
        cs811 = [r for r in store().rows("Cache_Stats") if r["episode_id"] == e["episode_id"]]
        assert cs811 and float(cs811[0]["hit_ratio"] or 0) > 0 and int(cs811[0]["cache_read_tok"]) > 0, f"prompt cache not used: {cs811[:1]}"
        kl811 = [i for i, s_ in enumerate(sh87) if s_.get("type") == "kling" and not s_.get("short")]      # v12 V2c-b2b: the video's OWN planned animated shots (the opening is the Short's footage, paid already)
        ft811 = [i for i, s_ in enumerate(sh87) if s_.get("short")]                          # the opening hook IS the footage now: the plan's own opening clip may lie under it (then one paid shot fewer is planned)
        assert ft811 and ft811[0] == 0 and S("KLING_CLIPS", int) - 1 <= len(kl811) <= S("KLING_CLIPS", int) and sum(1 for i in kl811 if sh87[i].get("opening_hook")) <= 1 and any(sh87[i].get("impact") for i in kl811), \
            f"Kling placement: {[(i, sh87[i].get('opening_hook'), sh87[i].get('impact')) for i in kl811]} after the footage shots {ft811}"
        sm811 = [r for r in store().rows("Cost_Log") if r["item"] == "ai_per_video_summary" and r["episode_id"] == e["episode_id"]]
        assert sm811 and sm811[0]["inr"] == "0" and float(sm811[0]["est_inr"]) > 0, "measured-vs-estimated AI cost row missing"
        from whatifs import premise as PR811, room as ROOM811
        np811 = S("NEXT_PREMISE"); set_setting("NEXT_PREMISE", "")          # a teased premise would (rightly) win over the bench; tested without one
        set_setting("LADDER_ON", "FALSE")                                    # v12 V2c-b: and so would a promoted Short - the bench is what a long video draws from with the ladder off or under an override
        if not PR811.bench_rows(): PR811.refill_bench(force=True)
        assert PR811.bench_rows(), "the Premise_Bench was not filled"
        sp811 = ROOM811.scout_and_pick({"strategies": {"family": "F09_space"}, "playbook": {}}, ROOM811.context(), "EPBENCH")
        assert sp811.get("from_bench") and any(r["status"] == "USED" for r in store().rows("Premise_Bench")), "the scout did not draw from the bench"
        set_setting("NEXT_PREMISE", np811); set_setting("LADDER_ON", "TRUE")
        assert not S("SKIP_IF_BELOW_BAR", bool) and S("OWNERS_CUT_JUDGE") == "gemini"
        print("v8.11 checks ok")
        # v9 checks (stages 1-2): the Show Plan was logged, the character bible seeded, the trial tags reached the voiced timeline as data (never spoken),
        # the render devices ran (teacup placements logged, not before 30 s), no tag text reached the captions
        st9 = store(); ep9 = next(x for x in st9.rows("Episodes") if x["episode_id"] == e["episode_id"]); cups9 = json.loads(ep9.get("teacup_json") or "[]")
        dj9 = ep9.get("draw_json"); dj9 = json.loads(dj9) if isinstance(dj9, str) and dj9.strip() else (dj9 or {}); fmt9 = str(dj9.get("format") or "")
        trial9 = fmt9 in ("", "F2")                                    # v12 V2a: the trial's own artefacts are asserted for a trial only (formats as data)
        assert (st9.rows("Show_Log") or not trial9) and len(st9.rows("Characters")) == 4, "Show_Log / Characters missing"
        u9 = tl81["units"]
        assert (any(u.get("show") for u in u9) or not trial9) and not any("[" in u.get("text", "") for u in u9), "show tags not carried as data / spoken"
        assert all(c["t"] >= 30 for c in cups9), f"teacup placements: {cups9}"
        srt9 = [os.path.join(dp, f) for dp, _, fs in os.walk(d74) for f in fs if f.endswith(".srt")]
        assert srt9 and not any(re.search(r"\[(METER|EXHIBIT|JURY|/?CLIPBAIT)", open(x).read()) for x in srt9), "a show tag reached the captions"
        pk9 = [r for r in st9.rows("Packaging_Tests") if r["episode_id"] == e["episode_id"]]
        assert 1 <= len(pk9) <= 3 and any(r["status"] in ("LIVE", "WINNER") for r in pk9) and (st9.rows("Season") or not trial9) and st9.rows("Experiments"), "packaging pairs / Season / Experiments missing"
        led9 = {r["feature"]: r["status"] for r in st9.rows("Feature_Ledger") if r.get("episode_id") == e["episode_id"] and r.get("stage") not in ("public_door", "reach")}
        assert led9.get("format_kept") == "PASS" and (trial9 or (led9.get("exhibits") == "N/A" and not dj9.get("show_plan"))), ("the episode is not what its format says", fmt9, led9.get("format_kept"))
        print("v9 checks ok (format " + (fmt9 or "none") + ")")
        # v9.1 checks: the Atmosphere Pack ran inside its time budget with the pulse caps intact, render minutes were logged
        ep91 = next(x for x in store().rows("Episodes") if x["episode_id"] == e["episode_id"])
        if S("ATMOSPHERE_ON", bool) and not S("V91_SAFE_MODE", bool):
            a91 = json.loads(ep91.get("atmos_json") or "{}")
            assert a91 and float(ep91.get("render_min") or 0) > 0, f"atmosphere / render minutes not logged: {ep91.get('atmos_json')}"
        print("v9.1 checks ok")
        MG.money_check(); MG.monthly_brief(); print("brief ok")
        # v7.3 checks: Revenue_Log months/amounts, pause hold + resume, KILL, stuck release never blocks, release is idempotent
        from whatifs.governor import month_key, money_num
        for raw, want in (("2027-03", "2027-03"), ("2027-03-01", "2027-03"), ("3/1/2027", "2027-03"), ("01/03/2027", "2027-03"), ("Mar 2027", "2027-03"), ("46447", "2027-03")):
            assert month_key(raw) == want, (raw, month_key(raw))
        assert money_num("₹ 1,234.50") == 1234.5 and money_num("") == 0
        def row(i): return next(x for x in st.rows("Episodes") if x["episode_id"] == i)
        fut = (now_utc() + dt.timedelta(hours=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
        st.append("Episodes", [{"episode_id": "EPHOLD", "slot_et": fut, "status": "SCHEDULED", "yt_id": "FAKE_HOLD", "updated": iso_now()}])
        from whatifs import publish as PUB73; PUB73._fake_put("youtube", "FAKE_HOLD", sent={"snippet": {"title": "Planted"}, "status": {"privacyStatus": "private", "publishAt": fut}})      # QUIET1 (2 Jan 2027): a video YouTube does not show is left alone, so the stand-in YouTube knows this planted one, as the real one would
        from whatifs import publicdoor as PD73
        PD73.record_sent("EPHOLD", "planted", "FAKE_HOLD"); PD73.record("EPHOLD", "pass", {"judge": "stand-in"}, "planted", "stand-in")      # JOB 30 E10 (on job 26's T11): a scheduled video is a cut that was sent and that the film judge passed - with no pass the DOOR takes this planted one off the clock first (R10), and the pause and the re-schedule after it are never tried
        set_setting("PAUSED", "TRUE"); assert MG.tick()["action"] == "paused"
        assert row("EPHOLD")["status"] == "HELD", "pause did not hold the scheduled video"
        set_setting("PAUSED", "FALSE"); MG.tick()
        assert row("EPHOLD")["status"] == "SCHEDULED", "held video not re-scheduled"
        st.update("Episodes", "episode_id", "EPHOLD", {"kill": "KILL"}); set_setting("PAUSED", "TRUE"); MG.tick(); set_setting("PAUSED", "FALSE")
        assert row("EPHOLD")["status"] == "KILLED", "KILL ignored while paused"
        old2 = (now_utc() - dt.timedelta(hours=40)).strftime("%Y-%m-%dT%H:%M:%SZ")
        st.append("Episodes", [{"episode_id": "EPSTUCK", "slot_et": old2, "status": "LIVE1", "yt_id": "FAKE_STUCK", "updated": iso_now()}]); PUB73._fake_put("youtube", "FAKE_STUCK", sent={"snippet": {"title": "Planted"}, "status": {"privacyStatus": "public"}})
        a = MG.tick(); assert a.get("episode") != "EPSTUCK", a
        assert row("EPSTUCK")["status"] == "LIVE", "stuck release not closed"
        MG.release(e["episode_id"], "release1"); assert row(e["episode_id"])["status"] == "LIVE", "release1 ran twice"
        print("v7.3 checks ok")
        # v12 B-OWNER (PART 9, R17 (11 c), R22 (11)): HIS TWO SCREENS AND THE HD GATE, as the sweep judges them - every message of the run is of a kind the
        # register knows, WhatsApp started its three kinds only and nothing was refused at the wire, the planted morning (09:05) and evening (18:05) of the
        # next India day each sent their one message; both Shorts went up private and out through the gate. Last, so that the planted clock moves nothing above.
        from tools.sweep import screens_of as screens9b, hd_of as hd9b
        okw9b, saidw9b = screens9b(core12, [epid]); assert okw9b, ("his two screens did not hold", saidw9b)
        sh9b = [rs12["id"], rs12b["id"]]; okh9b, saidh9b = hd9b(core12, sh9b); assert okh9b, ("the HD gate did not hold", saidh9b)
        print("owner road:", saidw9b.replace("the owner's road held: ", "", 1) + f"; HD gate: {len(sh9b)} of {len(sh9b)} uploads")
        print(observatory_week())                      # v12 V5 step 9 point 3: the Observatory's week, last, on a Sheet of its own
        from whatifs.org import learning as LRN10                 # v12 B8 step 10: the rehearsal says what the learning loop learned (read, never assumed)
        print(LRN10.said())
        from whatifs.org import cycle as CY10                                  # v12 B10 K8.1: the organisation's whole cycle, link by link - all fourteen or the rehearsal is red
        res10 = CY10.walk(store(), since=t0_10); bad10 = [(n10, ev10) for n10, ok10, ev10 in res10 if not ok10]
        assert len(res10) == 14 and not bad10, ("the organisation's cycle is broken at", bad10[:1])
        print(f"ORG REHEARSAL: {len(res10)} / 14 links GREEN")
        from whatifs import firstrun as FR10; red10 = [r10 for r10 in FR10.check(store()) if not r10["ok"]]
        assert not red10, ("the first-run check is red on the rehearsal's own store", red10[:1])
        # THIRD PR T3 (C-a): ONE WHOLE-STORY SHORT (format C, "The whole story") is made and gated with the stand-ins, LAST - so no step above, no count of
        # Shorts and none of the three long-film ids (the clock minute, +1, +2) moves. Its format is forced for this one run and put back; it goes to his eye
        # and out by his Good as the others; YouTube and Instagram take it, Facebook skips it with a plain note (a Facebook Reel is 3 to 90 s).
        import time as T3C
        t3c = T3C.time(); fz3c = str(S("SHORT_FORMAT_FORCE") or ""); set_setting("SHORT_FORMAT_FORCE", "C")
        try: rsc = SH12.run(force=True, publish=True, now=t12 + dt.timedelta(hours=96), episode_id="SHC" + epid[2:])
        finally: set_setting("SHORT_FORMAT_FORCE", fz3c)
        saidc = eye_good(st, rsc.get("id") if rsc.get("ok") else "", when=t12 + dt.timedelta(hours=96))
        assert rsc.get("ok") and rsc.get("format") == "C" and os.path.exists(str(rsc.get("path") or "")), ("the whole-story Short was not made", {k: v for k, v in rsc.items() if k != "script"})
        assert not saidc or saidc.startswith("posted"), ("his Good did not post the whole-story Short", saidc)
        slc = {r["feature"]: r["status"] for r in st_rows("Feature_Ledger") if r.get("episode_id") == rsc["id"] and r.get("stage") not in ("public_door", "reach")}
        assert slc == {**{k: "PASS" for k in ("short_open", "short_plain", "short_shape", "short_kept", "short_contract", "short_psyche", "short_moving", "short_sound", "short_look", "release_sheet", "short_stranger")}, "short_variety": "N/A", "short_sights": "PASS" if SEAT12.sights_on("C") else "N/A", "short_first": "PASS" if SEAT12.sights_on() else "N/A",
                       **{k: "PASS" for k in AB12_ROWS if any(f[0] == k for f in CON12.FEATURES)}}, ("a check of the whole-story Short did not pass", slc)
        loc, hic = FMT12.short_len("C"); assert loc <= float(rsc["sec"]) <= hic, ("the whole-story Short has the wrong length", rsc["sec"])
        rlc = {x["platform"]: x for x in REL12.records(rsc["id"])}
        assert all(rlc[k]["state"] == REL12.DONE for k in ("youtube", "instagram", "facebook")) and "page video" in str(rlc["facebook"].get("receipts") or ""), ("YouTube and Instagram did not take the whole story, or Facebook did not take it as a page video (K65: over 90 s it is no Reel)", {k: (v["state"], v["note"]) for k, v in rlc.items()})
        print("whole story:", rsc["id"], "format C (" + FMT12.short_name("C") + "),", rsc["sec"], f"s; its checks {sum(v == 'PASS' for v in slc.values())} PASS; YouTube and Instagram took it, Facebook as a page video (over 90 s); made in {T3C.time() - t3c:.0f} s")
        from whatifs import publicdoor as DOOR26                               # JOB 26 T11: the door itself (not the stand-in) holds a film with no verdict and a cut it did not judge
        assert DOOR_REAL[0]("SHN" + epid[2:], "R1", None, "short") == (False, "YouTube Short: no film verdict"), "a film with no verdict was not held at the door"
        other = os.path.join(work, "other_cut.mp4"); open(other, "wb").write(b"not the judged cut")
        assert DOOR_REAL[0](rsc["id"], "R1", other, "short") == (False, "YouTube Short: the pass is for another cut"), "a cut the judge never saw was not held"
        print("REHEARSAL: GREEN")
    finally:
        V.KokoroBackend = real; replay.close()                                      # U1 J 202: a replay's wrap is undone

