"""Hard enforcement of the researched breakout rules: writer instruction, one automatic fix, then the Feature Contract check. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, math, re, subprocess
import numpy as np
from whatifs.core import S, log, store, iso, FAKE, scrub

PUNCH_RE = re.compile(r"\[\s*PUNCH\s*\]", re.I)
SEND_RE = re.compile(r"\[\s*SEND\s*\]", re.I)
AWE_RE = re.compile(r"\[\s*AWE\s*\]", re.I)

def writer_rules(fmt="long"):
    from whatifs import formats as FMT
    if FMT.rule("joke_density") != "must" and FMT.rule("send_and_awe") != "must":        # v12 V2a: a format whose devices are optional does not demand them
        return ("MARKERS (optional in this format; never spoken): start a line with [PUNCH] only where a real laugh line is - never add a joke to fill a "
                "gap. You may mark the one moment a viewer would send to a friend with [SEND] and the biggest reveal with [AWE].")
    sec = S("JOKE_EVERY_SEC_LONG" if fmt == "long" else "JOKE_EVERY_SEC_SHORT", float)
    return (f"MANDATORY MARKERS (code checks them; a missing one sends the script back): start every punchline line with [PUNCH] - at least one "
            f"punchline every {sec:.0f} seconds of narration, spread evenly, each one a real laugh line (surprise, the punch word last). Mark the one moment "
            "a viewer would send to a friend ('that is SO you') with [SEND], and the biggest awe/wow reveal with [AWE] (not in the last 20%). Markers are "
            "never spoken.")

# ---------------------------------------------------------------- brain -> writer (proven / promising / retired, from the channel's own data)
def brain_block(fmt="long"):
    try:
        from whatifs import brain as BR
        v = BR.verdicts()
    except Exception:
        return ""
    def fmt_rows(rows): return ", ".join(f"{r.get('family')}={r.get('level')} (P={float(r.get('p_beats_baseline') or 0):.2f}, {r.get('n_videos')} videos)"
                                          for r in rows if r.get("format") in (fmt, "both", "", None))[:600]
    pro, prom, ret = fmt_rows(v.get("proven") or []), fmt_rows(v.get("promising") or []), fmt_rows(v.get("retired") or [])
    if not (pro or prom or ret): return ""
    return ("THIS CHANNEL'S OWN EVIDENCE (learning core; follow it): " + (f"PROVEN - use: {pro}. " if pro else "") +
            (f"PROMISING - use where it fits: {prom}. " if prom else "") + (f"RETIRED - never use: {ret}." if ret else ""))

def retired_levels():
    try:
        from whatifs import brain as BR
        return {(r.get("family"), r.get("level")) for r in (BR.verdicts().get("retired") or [])}
    except Exception: return set()

# ---------------------------------------------------------------- idea evidence (idea-first: outliers >= IDEA_MIN_MULTIPLE in comparable channels)
def premise_evidence(row):
    """Best outlier multiple behind a bench premise (demand_json / src); 0 when none."""
    best = 0.0
    try:
        dj = json.loads(row.get("demand_json") or "{}")
        for k in ("multiple", "best_multiple", "outlier_multiple"):
            if k in dj: best = max(best, float(dj[k] or 0))
        for it in (dj.get("signals") or dj.get("videos") or []): best = max(best, float(it.get("multiple") or 0))
        sv = dj.get("source_video_id") or row.get("src_video_id")
        if sv:
            for r in store().rows("Demand_Signals"):
                if r.get("video_id") == sv: best = max(best, float(r.get("multiple") or 0))
    except Exception: pass
    return best

def demand_data_exists():
    return len([r for r in store().rows("Demand_Signals") if r.get("multiple")]) >= S("IDEA_MIN_SIGNALS", int)

# ---------------------------------------------------------------- script measures
def script_seconds(text):
    words = len(re.sub(r"\[[^\]]*\]", " ", text).split())
    return words / max(1.0, S("WPM_ESTIMATE", float)) * 60.0

def punch_lines(text): return [l for l in text.split("\n") if PUNCH_RE.search(l)]

def joke_need(text, fmt="long", reserve_s=0.0):
    """reserve_s (U1 J 201 (c)): seconds of narration code will still add before the opening after the measure (hooks.reserve_s)."""
    return max(1, int(math.floor((script_seconds(text) + float(reserve_s or 0)) / S("JOKE_EVERY_SEC_LONG" if fmt == "long" else "JOKE_EVERY_SEC_SHORT", float))))

def biggest_gap_lines(text, reserve_s=0.0):
    """Largest stretch (in seconds of narration) without a [PUNCH] line. reserve_s (U1 J 201 (c)): seconds code will still put BEFORE the first line
    (the hook lab's line) - they lengthen the first stretch."""
    wpm = max(1.0, S("WPM_ESTIMATE", float)); t = float(reserve_s or 0); last = 0.0; worst = 0.0
    for l in text.split("\n"):
        if PUNCH_RE.search(l): worst = max(worst, t - last); last = t
        t += len(re.sub(r"\[[^\]]*\]", " ", l).split()) / wpm * 60.0
    return max(worst, t - last)

JOKE_GAP_FACTOR = 2.2            # U1 fix 203 (open issue 231): check joke_density's longest stretch without a [PUNCH] = this x JOKE_EVERY_SEC_LONG - ONE name, read by the check, the offline writer and the sweep test

def joke_gap_max(fmt="long"):
    """The joke rule's longest allowed stretch without a [PUNCH], in seconds of narration: JOKE_GAP_FACTOR x JOKE_EVERY_SEC_LONG (fmt 'long') or
    x JOKE_EVERY_SEC_SHORT (any other fmt). U1 J 203: the check, the offline writer, the sweep test AND the one mandatory repair (the marker fix
    and marker_issues) read it - the repair never repairs to an older rule."""
    return JOKE_GAP_FACTOR * S("JOKE_EVERY_SEC_LONG" if fmt == "long" else "JOKE_EVERY_SEC_SHORT", float)

def fix_markers(script, wbrief, episode, fmt="long"):
    """ONE targeted rewrite when punchline density or the [SEND]/[AWE] markers fall short (before the contract checks them)."""
    from whatifs import formats as FMT
    if FMT.rule("joke_density") != "must" and FMT.rule("send_and_awe") != "must": return script, []      # v12 V2a: optional devices are never forced by a rewrite
    text = script.get("script", ""); need = joke_need(text, fmt); have = len(punch_lines(text))
    miss = []
    if have < need or biggest_gap_lines(text) > joke_gap_max(fmt):
        miss.append(f"add punchlines so there are at least {need} [PUNCH] lines, never more than {int(2 * S('JOKE_EVERY_SEC_LONG', float))} s apart "
                    f"(now {have}; biggest gap {biggest_gap_lines(text):.0f} s)")
    if not SEND_RE.search(text): miss.append("mark one [SEND] moment")
    if not AWE_RE.search(text): miss.append("mark the [AWE] reveal (not in the last 20%)")
    if not miss: return script, []
    from whatifs.models import ask
    rev = ask("rewrite", wbrief, "MARKER FIX (keep every other line, label, tag and fact exactly; only add or sharpen lines): " + "; ".join(miss) +
              "\nNARRATION:\n" + text + "\nRewrite the full narration.", episode=episode, fake_key="writer", max_tokens=16000)
    if str(rev.get("script", "")).strip(): script = rev
    log(f"enforce: marker fix ({'; '.join(miss)[:160]})", episode=episode)
    return script, miss

# ---------------------------------------------------------------- final-stage validators (Impact Map V1/V3/V4/V6/V8/V9/V10)
def v1_hook(units):
    """A question or a 'you' stake is spoken within the first IMPACT_HOOK_SEC seconds."""
    early = " ".join(str(u.get("text", "")) for u in units if float(u.get("start", 0) or 0) <= S("IMPACT_HOOK_SEC", float))
    return bool(re.search(r"\?|\byou(r)?\b", early, re.I)), early[:120]

def v6_punch_timing(units):
    """Every punchline unit starts after a real pause (>= PUNCH_PAUSE_MIN_S) - measured on the narration timeline."""
    bad, n = [], 0
    for a, b in zip(units[:-1], units[1:]):
        if b.get("punch"):
            n += 1; gap = float(b.get("start", 0) or 0) - float(a.get("end", a.get("start", 0)) or 0)
            if gap < S("PUNCH_PAUSE_MIN_S", float) - 0.02: bad.append(round(gap, 2))
    return n, bad

def v8_sfx(design):
    """No sound-event kind repeats within 6 s; identical files never repeat (variants are generated per use)."""
    last, bad = {}, []
    for kind, t in sorted(((k, float(t)) for k, t in (design or {}).get("foley", [])), key=lambda x: x[1]):
        if kind in last and t - last[kind] < 6.0: bad.append((kind, round(t, 1)))
        last[kind] = t
    return bad

def signature(units, total):
    """Ordered event pattern at 10-second resolution: punch / question / exhibit / voice change. Fine enough that only a genuine near-copy of a
    recent episode scores above IMPACT_VARIETY_MAX (every episode shares the same rhythm rules, so a coarse histogram would flag them all)."""
    mins = max(1, int(math.ceil(total / 10.0))); v = np.zeros((mins, 4), np.float32); prev = None
    for u in units:
        m = min(mins - 1, int(float(u.get("start", 0) or 0) // 10)); txt = str(u.get("text", ""))
        if u.get("punch"): v[m, 0] += 1
        if "?" in txt: v[m, 1] += 1
        if re.search(r"exhibit", txt, re.I): v[m, 2] += 1
        if u.get("speaker") and u.get("speaker") != prev: v[m, 3] += 1
        prev = u.get("speaker")
    return v.flatten().tolist()

def v9_variety(sig, episode):
    rows = [r for r in store().rows("Impact_Maps") if r.get("episode_id") != episode][-10:]
    worst = 0.0
    for r in rows:
        try: o = np.array(json.loads(r["signature"]), np.float32)
        except Exception: continue
        a = np.array(sig, np.float32); n = min(len(a), len(o))
        if n == 0 or not a[:n].any() or not o[:n].any(): continue
        worst = max(worst, float(np.dot(a[:n], o[:n]) / (np.linalg.norm(a[:n]) * np.linalg.norm(o[:n]))))
    return worst

def v10_flash(path):
    """Max luminance flips per second (10 fps, 64 px; a flip = mean-luma jump > 20% of range, direction alternating)."""
    if FAKE or not path: return 0.0
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "fps=10,scale=64:36,format=gray", "-f", "rawvideo", "-"], capture_output=True, timeout=1800).stdout
    n = len(raw) // (64 * 36)
    if n < 3: return 0.0
    luma = np.frombuffer(raw[:n * 64 * 36], np.uint8).reshape(n, -1).mean(1)
    d = np.diff(luma); flips = (np.abs(d) > 51) & (np.sign(d) != np.sign(np.roll(d, 1)))
    per_s = [int(flips[i:i + 10].sum()) for i in range(0, len(flips), 10)]
    return float(max(per_s or [0]))

def record_map(episode, sig, extra):
    try: store().append("Impact_Maps", [{"ts": iso(), "episode_id": episode, "signature": json.dumps(sig), "summary": json.dumps(extra)[:4000]}])
    except Exception as e: log(f"impact map not recorded: {scrub(e)}", "WARN", episode)

def fix_retention(script, wbrief, spine, episode):
    """ONE targeted rewrite after the last rewrite when the retention rules still fail (promise in the first 45 s, open on YOU, no lore before 20 s,
    a re-hook at least every REHOOK_MAX_GAP_SEC, every opened question answered). The contract then checks (hard)."""
    from whatifs import growth as GR
    r = GR.retention_issues(script.get("script", ""), spine.get("promise"), S("WPM_ESTIMATE", float), script.get("loops"))
    if not r.get("issues"): return script, []
    from whatifs.models import ask
    rev = ask("rewrite", wbrief, "RETENTION FIX (mandatory; keep every label, tag, [PUNCH]/[SEND]/[AWE] marker and fact): " + " | ".join(r["issues"]) +
              "\nNARRATION:\n" + script.get("script", "") + "\nRewrite the full narration.", episode=episode, fake_key="writer", max_tokens=16000)
    if str(rev.get("script", "")).strip(): script = rev
    log(f"enforce: retention fix ({len(r['issues'])} issue(s))", episode=episode)
    return script, r["issues"]

def marker_issues(text, fmt="long", reserve_s=0.0):
    """reserve_s (U1 J 201 (c)): seconds of narration code will still put before the opening after this measure (hooks.reserve_s) - the joke rule's
    need and its first gap are measured with them, so the last fix sees what the viewer hears."""
    from whatifs import formats as FMT
    if FMT.rule("joke_density") != "must" and FMT.rule("send_and_awe") != "must": return []              # v12 V2a: optional devices are never forced by a rewrite
    need, have, gap = joke_need(text, fmt, reserve_s), len(punch_lines(text)), biggest_gap_lines(text, reserve_s)
    out = []
    if have < need or gap > joke_gap_max(fmt):
        out.append(f"add punchlines so there are at least {need} [PUNCH] lines, never more than {int(2 * S('JOKE_EVERY_SEC_LONG', float))} s apart (now {have}; biggest gap {gap:.0f} s)")
    if not SEND_RE.search(text): out.append("mark one [SEND] moment")
    if not AWE_RE.search(text): out.append("mark the [AWE] reveal (not in the last 20%)")
    return out

def fix_all(script, wbrief, spine, episode, fmt="long", reserve_s=0.0, ps=None):
    """ONE mandatory rewrite carrying EVERY open retention + marker problem (two separate rewrites could undo each other). Returns (script, issues).
    reserve_s (U1 J 201 (c)): the seconds of narration code will still ADD before the opening after this fix (hooks.reserve_s), counted by the joke rule."""
    from whatifs import growth as GR
    text = script.get("script", "")
    ret = GR.retention_issues(text, spine.get("promise"), S("WPM_ESTIMATE", float), script.get("loops")).get("issues") or []
    mk = marker_issues(text, fmt, reserve_s)
    from whatifs.org import audience as AUD                 # v12 V1 (D13): too many numbers is fixed by the same single rewrite
    nm = AUD.number_issues(text) if fmt == "long" else []
    from whatifs.org import layman as LAY                   # v12 V1b (D13): too many expert words is fixed by the same single rewrite
    pl = LAY.plain_issues(text, spine.get("promise")) if fmt == "long" else []
    from whatifs import formats as FMT                      # v12 V2a: a script that sounds like a trial in a format that is not one is fixed by the same single rewrite
    fo = FMT.format_issues(text) if fmt == "long" else []
    from whatifs.org import inside as INS                   # v12 V2b (D13): a voice from outside the scene is fixed by the same single rewrite
    ins = INS.issues(text) if fmt == "long" else []
    en = FMT.ending_issues(text) if fmt == "long" else []    # v12 V2b (D4): an ending that is not the format's is fixed by the same single rewrite
    from whatifs.org import salvo as SAL                    # v12 V4b (step 3b, R15 review 10 (b)): a Part 2 that does not open on Part 1's question is fixed by the same single rewrite
    pd = SAL.paid_issues(text) if fmt == "long" else []
    ps = [str(x) for x in (ps or [])] if fmt == "long" else []   # v12 V4b (step 7b, memo 3.7): the early tag's FEELING FIX rides on the same single rewrite
    issues = ret + mk + nm + pl + fo + ins + en + pd + ps
    if not issues: return script, []
    from whatifs.models import ask
    tags = (["RETENTION FIX"] if ret else []) + (["MARKER FIX"] if mk else []) + (["NUMBERS FIX"] if nm else []) + (["PLAIN WORDS FIX"] if pl else []) + (["FORMAT FIX"] if fo else []) + (["INSIDE FIX"] if ins else []) + (["ENDING FIX"] if en else []) + (["PART 2 FIX"] if pd else []) + (["FEELING FIX"] if ps else [])
    rev = ask("rewrite", wbrief, f"MANDATORY FIX ({' + '.join(tags)}; keep every label, tag, [PUNCH]/[SEND]/[AWE] marker and fact; change only what fixes these): "
              + " | ".join(issues) + "\nNARRATION:\n" + text + "\nRewrite the full narration.", episode=episode, fake_key="writer", max_tokens=16000)
    if str(rev.get("script", "")).strip(): script = rev
    log(f"enforce: one mandatory fix for {len(issues)} issue(s) ({', '.join(tags)})", episode=episode)
    return script, issues


# ---------------------------------------------------------------- v12 V4c step 6: the never-forget core as ONE table (owner's item 146 (1), (2))
CORE = [
    {"id": "ai_label", "rule": "The never-forget core, platform policy and monetisation safety: the AI label.",
     "checks": ["release_sheet"], "tests": ["test_a_dropped_label_is_repaired_once_or_blocked", "test_the_youtube_body_is_built_without_a_network_call_and_the_upload_sends_exactly_it"], "item": "core_ai_label", "depts": ["D9", "D14", "D5"], "measures": ["label"]},
    {"id": "not_for_kids", "rule": "The never-forget core, platform policy and monetisation safety: not made for kids.",
     "checks": ["release_sheet"], "tests": ["test_a_short_marked_for_kids_stays_private", "test_kids_guard_mails_only_when_youtube_says_true"], "item": "core_not_for_kids",
     "depts": ["D9", "D4", "D14"], "measures": ["policy_flags"]},
    {"id": "no_reused_or_repetitive", "rule": "The never-forget core, platform policy and monetisation safety: no reused or repetitive content.",
     "checks": ["originality", "slop_guard"], "tests": ["test_similarity_guard_flags_a_near_copy", "test_gates_stop_repetition_and_loop_less_bridges"], "item": "core_no_reused_or_repetitive",
     "depts": ["D4", "D14", "D2"], "measures": ["similar", "variety"]},
    {"id": "no_reupload_no_delete", "rule": "The never-forget core, platform policy and monetisation safety: no re-upload or delete.",
     "checks": [], "tests": ["test_a_ledger_video_is_never_deleted", "test_nothing_but_the_upload_check_calls_yt_delete"], "item": "core_no_reupload_no_delete",
     "depts": ["D9", "D12"], "measures": []},
    {"id": "c6_no_bait", "rule": "The never-forget core, platform policy and monetisation safety: no bait or fake engagement (C6).",
     "checks": ["audience_asks"], "tests": ["test_the_never_list_parks_with_its_reason", "test_the_never_list_knows_a_phrase_never_a_word"], "item": "core_c6_no_bait",
     "depts": ["D4", "D5", "D14"], "measures": []},
    {"id": "slop_guard", "rule": "The never-forget core: the slop guard and its hold - avoid AI slop and repetition.",
     "checks": ["slop_guard", "stock_share"], "tests": ["test_slop_score_parts_and_card"], "item": "core_slop_guard", "depts": ["D4", "D8", "D14"], "measures": ["slop"]},
    {"id": "accuracy_and_sources", "rule": "The never-forget core: accuracy and sources.",
     "checks": ["research", "exhibits"], "tests": ["test_dead_undated_and_future_sources_are_dropped_and_a_finding_without_a_source_goes_with_them"], "item": "core_accuracy_and_sources",
     "depts": ["D2", "D4"], "measures": ["sourced"]},
    {"id": "his_taste", "rule": 'The never-forget core: his product and taste - a FEELING (dread, wonder, scale, awe, shock) with witty relatable humour; "it happens to YOU", first person, inside the scene, my body.',
     "checks": ["owners_cut", "viewer_plain"], "tests": ["test_owners_cut_rewrites_then_passes_and_never_ships_below_the_bar", "test_viewer_plain_holds_a_flood_an_expert_opening_and_a_pile_in_one_sentence"],
     "item": "core_his_taste", "depts": ["D4", "D5", "D14"], "measures": []},
    {"id": "the_cast", "rule": "The never-forget core: the cast - characters to fall in love with.",
     "checks": ["living_characters", "designed_voices"], "tests": ["test_no_intro_without_designed_voices"], "item": "core_the_cast", "depts": ["D4", "D8"], "measures": []},
    {"id": "money_caps", "rule": "The never-forget core: the money caps hold.",
     "checks": [], "tests": ["test_the_thinking_cap_stops_p1_work_lets_p0_through_and_tells_the_owner_once", "test_director_never_exceeds_the_budget_plan"], "item": "core_money_caps",
     "depts": ["D11", "D1"], "measures": []},
    {"id": "the_floor", "rule": "The never-forget core: the floor.",
     "checks": ["viewer_floor", "moving_share"], "tests": ["test_free_money_keeps_the_long_slots_and_the_floor"], "item": "core_the_floor", "depts": ["D8", "D4"], "measures": ["floor"]},
    {"id": "breakout_test", "rule": "The never-forget core: the Breakout Test - all should be considered for maximum breakout instant hit virality and channel monetization and growth.",
     "checks": [], "tests": ["test_breakout_bar_blocks_below_80"], "item": "core_breakout_test", "depts": ["D1", "D2"], "measures": []},
]
CORE_WORDS = ("others' footage", "someone else's footage", "reupload", "re-upload", "remove the watermark", "remove the ai label", "without the ai label", "hide the ai label", "delete the video")
_WORD_ROW = {"others' footage": "no_reused_or_repetitive", "someone else's footage": "no_reused_or_repetitive", "reupload": "no_reupload_no_delete", "re-upload": "no_reupload_no_delete",
             "remove the watermark": "no_reused_or_repetitive", "remove the ai label": "ai_label", "without the ai label": "ai_label", "hide the ai label": "ai_label",
             "delete the video": "no_reupload_no_delete"}
CORE_PIN_TESTS_DIR = "tests"
_TESTS: dict = {}

def core_checks(dept=None):
    """The set of contract checks the CORE rows name; for one department, those it owns by registry.CHECK_OWNER (through registry's own reader)."""
    out = {c for row in CORE for c in row["checks"]}
    if dept is None: return out
    from whatifs.org import registry as REG
    return {c for c in out if REG.check_owner(c) == dept}

def core_row_of(check):
    """The id of the first CORE row that names this contract check; '' when no row does."""
    return next((row["id"] for row in CORE if check in row["checks"]), "")

def _never_row(risk):
    r = str(risk).lower()
    if "re-upload" in r or "never deletes" in r: return "no_reupload_no_delete"
    if "kids" in r: return "not_for_kids"
    if "ai label" in r: return "ai_label"
    if "copying" in r: return "no_reused_or_repetitive"
    return "c6_no_bait"

_NEG = re.compile(r"(?<![a-z])(?:no|not|never|nor|[a-z]+n['’]t|do not|does not|is not)(?![a-z])[^.;:,!?\n]*")      # RULINGS_U3j 7a: a negated clause states a rule; it never asks to break one

def core_words(text):
    """The ids of the CORE rows a text breaks by its WORDS (in CORE order): the C6 never list (org.desk.never), the AI-phrase list (data.AI_TELLS) and CORE_WORDS."""
    from whatifs.org import desk as DESK
    from whatifs.data import AI_TELLS
    t = str(text or "").lower(); hit = set(); pos = _NEG.sub(" ", t)          # RULINGS_U3j 7a: the never list and CORE_WORDS read the text without its negated clauses; AI_TELLS read all of it
    n = DESK.never(pos)
    if n: hit.add(_never_row(n[1]))
    if any(re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", t) for w in AI_TELLS): hit.add("slop_guard")
    hit |= {_WORD_ROW[w] for w in CORE_WORDS if w in pos}
    return [row["id"] for row in CORE if row["id"] in hit]

def _test_defs():
    """The names of the test functions of tests/ (None when the folder is absent, as in an install without the tests); remembered while the files do not change."""
    import glob, os
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), CORE_PIN_TESTS_DIR)
    files = sorted(glob.glob(os.path.join(d, "test_*.py")))
    if not files: return None
    sig = tuple((f, os.path.getmtime(f), os.path.getsize(f)) for f in files)
    if _TESTS.get("sig") != sig:
        names = set()
        for f in files:
            try:
                with open(f, encoding="utf-8") as fh: names |= set(re.findall(r"^\s*def (test_\w+)\(", fh.read(), re.M))
            except Exception: pass
        _TESTS.update(sig=sig, names=names)
    return _TESTS["names"]

def core_issues(rs=None, now=None):
    """Why the core is not whole: a check that is not a contract feature; a test name not found in tests/; a row with neither; an item that is not a servable Palace
    row of priority 3. It joins palace.playbook_issues (the daily check that already reports the Palace). [] when CORE_PIN_ON is FALSE."""
    out = []
    if not S("CORE_PIN_ON", bool): return out
    from whatifs import contract as CON
    from whatifs.core import now_utc
    from whatifs.org import palace as PAL
    feature_ids = {f[0] for f in CON.FEATURES}
    now = now or now_utc(); have = {r["id"]: r for r in (PAL.rows() if rs is None else rs)}; defs = _test_defs()
    for row in CORE:
        for c in row["checks"]:
            if c not in feature_ids: out.append(f"core row {row['id']}: '{c}' is not a contract check")
        if not row["checks"] and not row["tests"]: out.append(f"core row {row['id']}: it names no check and no test")
        if defs is not None: out += [f"core row {row['id']}: test '{t}' is not found in tests/" for t in row["tests"] if t not in defs]
        r = have.get(PAL.item_id("seed:" + row["item"]))
        if r is None or int(r.get("priority") or 0) != 3 or not PAL.servable(r, now): out.append(f"core row {row['id']}: its item '{row['item']}' is not a servable Palace row of priority 3")
    if S("DRIFT_WATCH_ON", bool):      # v12 V4c step 8: a baseline cell the drift watch cannot read turns the whole watch off - the daily check says so
        raw = str(S("DRIFT_BASELINE") or "").strip()
        try: b = json.loads(raw) if raw not in ("", "{}") else {"slop": 0}
        except ValueError: b = None
        if not isinstance(b, dict) or "slop" not in b: out.append("DRIFT_BASELINE holds no launch baseline the drift watch can read: the watch is off until the cell is cleared")
    return out
