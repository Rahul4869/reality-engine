"""The breakout teacher's proofs (D14): the watcher's exam on our own films, the blind test of scripts with and without the recipe, the exam that comes back in the learn job. See docs/CURRENT/SYSTEM.md."""
# TEACHER T6 (22 Dec 2026). The desk starts the first two by hand (calibrate.yml, mode teacher_exam, then mode teacher_help); each writes what it paid for as it goes, so a new
# start goes on where the last one stopped and never pays twice. No premise, title or id of a film is in a log line (the log of a job is public): counts and question ids only.
import hashlib, json, math, os, re, shutil, sys, tempfile, time
from whatifs.core import S, log, store, now_utc, iso, parse_iso, scrub, set_setting
from whatifs import core, models as M, teacher as T
from whatifs.org import finance as FIN

STAGE = "teacher"
EXAM, PAIR, HELP = "teacher_exam", "help_pair", "teacher_help"          # Feature_Ledger: one row an exam, one a pair, one a verdict; EXAM and HELP are also the Cost_Log roles of their watches
FILMS, RIGHT, PASS_MIN, CORE = 8, 7, 12, ("p1", "w3", "c3")             # eight films, each watched twice; right on seven, the same twice on seven; twelve questions pass, these three among them
EXAM_INR = 80.0
PAIRS, WIN_P, DECIDED_MIN, ISSUES_MORE = 20, 0.05, 16, 3                # twenty premises; the recipe wins by a one-sided binomial at 5 % (15 of 20) on at least 16 decided; its scripts' measured faults at most 3 more
HELP_INR, HELP_USD, PAIR_USD = 180.0, 25.0, 1.0                         # the watches (and the second family's looks); the writer on the Claude credit alone; what a pair is counted at before one is measured
AGAIN, AGAIN_PCT, AGAIN_MIN, RETRY_D = 2, 80.0, 10, 7                   # the monthly exam: two films, 80 % right, over at least ten answers; a failed one is tried again after a week
CLOCK_STOP_S = 100 * 60                                                 # nothing new is started this long after the job started (JUDGE_T0), inside its 120 minutes


def _late(): return time.time() - _T0 > CLOCK_STOP_S
try: _T0 = float(os.environ.get("JUDGE_T0") or time.time())
except ValueError: _T0 = time.time()

def _put(feature, status, sid, **ev):
    row = {"ts": iso(), "episode_id": sid, "stage": STAGE, "feature": feature, "status": status, "evidence": json.dumps(ev, sort_keys=True, separators=(",", ":")), "promise": "a proof of the breakout teacher: a record, never a hold"}
    store().append("Feature_Ledger", [row]); return row

def _sha(text, n=10): return hashlib.sha1(str(text).encode("utf-8")).hexdigest()[:n]


# ------------------------------------------------------------------ what is kept of a Short of ours, as the sheet asks it: {question: the right answer}; what nothing says is left out
_IS = {"first_words": r"voice starts (?P<w1>[\d.]+) s, first sentence ends (?P<w3>[\d.]+) s", "first_change": r"first change (?P<c1>[\d.]+) s; (?P<c2>\d+) by", "pictures": r"(?P<c3>\d+) shots",
       "pace": r"longest (?P<c4>[\d.]+) s", "last_shot": r"last shot (?P<e2>[\d.]+) s"}
_COUNTS = {"countdown": "countdown", "years": "time_passed", "days": "time_passed", "minutes": "time_passed"}          # formats.count_kind's own names; what else it counts is not told apart

def truth(row, beats, seconds, cuts=None):
    """The right answers for one Short of ours. `beats` = its beat sheet's rows (first look, first word, changes, shots by second 9, last shot) - [] for a Short made before the sheet:
    its line times (line_map) and `cuts`, the scene changes code reads on the file. The script says the first sentence and the count, the bench the family. Pure but for the bench."""
    from whatifs import beat as BEAT
    from whatifs.org import shortseat as SEAT
    out, seen = {}, float(S("TEACH_SECONDS", int)); whole = seconds <= seen + 0.5
    for r in beats or []:
        m = re.search(_IS.get(r.get("row"), r"(?!)"), str(r.get("is") or ""))
        if m: out.update({k: float(v) for k, v in m.groupdict().items()})
        if r.get("row") == "first_picture":
            is_ = str(r.get("is") or ""); mo = is_.split(",")[0]
            if mo in BEAT.FIRST_MOMENTS: out["p1"] = mo
            sz = next((z for z in BEAT.FIRST_SIZES if f", {z} of the height" in is_), None)
            if sz: out["p2"] = sz
        if r.get("row") == "last_shot" and m and whole and not any("not the first" in a for a in r.get("aims") or []): out["e1"] = "loop_to_first"
    if "c2" in out: out["c2"] += 1                                     # the sheet counts the first picture too
    if not beats:
        try: u = json.loads(row.get("line_map") or "[]")[0]; out["w1"], out["w3"] = float(u[0]), float(u[1])
        except (IndexError, KeyError, TypeError, ValueError): pass
        if cuts:
            at = [0.0] + [float(c) for c in cuts if c < min(seconds, seen)]; end = min(seconds, seen); gaps = [b - a for a, b in zip(at, at[1:] + [end])]
            out.update(c1=at[1] if len(at) > 1 else 30.0, c2=sum(a <= 3 for a in at), c3=sum(a < 9 for a in at), c4=max(gaps), e2=gaps[-1])
    if not whole: out.pop("e2", None)
    out["e3"] = min(seconds, seen)
    first = SEAT.hook({"beats": [{"line": (str(row.get("script") or "").split("\n") or [""])[0]}]}).strip()
    if first:
        out["w2"] = len(first.split()); out["w5"] = bool(re.search(r"\byou(?:r|rs|rself|'\w+)?\b", first.lower().replace("\u2019", "'")))
        w4 = "question" if first.endswith("?") else ("condition_and_answer" if "," in first else "condition_only") if first.lower().startswith("if ") else None
        if w4: out["w4"] = w4
    k1 = _COUNTS.get(dict(p.split("=", 1) for p in str(row.get("turns") or "").split(";") if "=" in p).get("count"))
    if k1: out["k1"] = k1
    p = " ".join(str(row.get("premise") or "").lower().split())
    fam = next((str(b.get("family") or "") for b in store().rows("Premise_Bench") if p and " ".join(str(b.get("premise") or "").lower().split()) == p), "")
    if fam in T.FAMILIES: out["f1"] = fam
    return {q: (int(round(out[q])) if T.QUESTIONS[q]["kind"] == "num" else out[q]) for q in T.QUESTIONS if q in out}


def _film(row, work):
    """One kept master of ours: (its small copy on this machine, what is right about it). The beat sheet's rows count only when they were written for this very file."""
    from whatifs import publish as PUB, release as REL, render as RD, shortab as AB, stranger as ST
    big = os.path.join(work, _sha(row["id"]) + "_m.mp4"); PUB.drive_download(str(row["file"])[6:], big); secs = float(RD.probe_dur(big)); beats = []
    for r in store().rows("Feature_Ledger"):
        if r.get("episode_id") != row["id"] or r.get("feature") != "beat_sheet": continue
        try: e = json.loads(r.get("evidence") or "{}")
        except (TypeError, ValueError): continue
        if e.get("file") == REL.sha(big): beats = e.get("rows") or []
    t = truth(row, beats, secs, None if beats else AB.cuts_of(big, min(secs, S("TEACH_SECONDS", float))))
    small = ST.small_copy(big, os.path.join(work, _sha(row["id"]) + ".mp4"), S("TEACH_SECONDS", float)); os.remove(big); return small, t


def version():
    """What the exam was held on: the words, the seconds and the pictures a second. Another one is another exam."""
    return _sha(f"{T.SYSTEM}|{T.prompt()}|{S('TEACH_SECONDS', int)}|{S('TEACH_FPS', int)}")

def _exam_id(sid, n): return "TCX" + _sha(f"{version()}|{sid}|{n}")

def _exam_rows(): return {str(r["id"]): r for r in store().rows(T.TAB) if r.get("kind") == "exam"}

def _kept(have):
    """Our Shorts whose finished file is still kept, those already watched for this exam first, then the newest."""
    rows = [r for r in store().rows("Specials") if r.get("kind") == "short" and r.get("made") and str(r.get("file") or "").startswith("drive:") and len(str(r["file"])) > 6]
    return sorted(sorted(rows, key=lambda r: str(r.get("made")), reverse=True), key=lambda r: not any(_exam_id(r["id"], n) in have for n in (0, 1)))

def _ready(rows, n, work):
    """The first `n` of `rows` that can be fetched and read: [(row, path, truth)]. Nothing is paid here."""
    out = []
    for r in rows:
        if len(out) == n: break
        try: out.append((r,) + tuple(_film(r, work)))
        except Exception as e: log(f"the teacher's exam: one of our films could not be read ({type(e).__name__}) - the next one is taken", "WARN")
    return out


# ------------------------------------------------------------------ PROOF 1 (calibrate.yml, mode teacher_exam): may the watcher be believed, and on which questions?
def _same(q, a, b): return a is not None and b is not None and (abs(a - b) <= 1 if T.QUESTIONS[q]["kind"] == "num" else a == b)

def graded(films):
    """(the questions trusted, those of them nothing of ours could confirm). films = [(what is right, sheet 1, sheet 2)]: a question is trusted when it was right on RIGHT of the films
    (both answers; seconds and counts within one; where nothing says what is right, the two watches alone) and answered the same twice on RIGHT of them."""
    ok, alone = [], []
    for q in T.QUESTIONS:
        same = [_same(q, a.get(q), b.get(q)) for _t, a, b in films]
        right = [s if q not in t else _same(q, a.get(q), t[q]) and _same(q, b.get(q), t[q]) for s, (t, a, b) in zip(same, films)]
        if sum(right) >= RIGHT and sum(same) >= RIGHT:
            ok.append(q)
            if not any(q in t for t, _a, _b in films): alone.append(q)
    return ok, alone

def exam_verdict(trusted):
    gone = [q for q in CORE if q not in trusted]
    if gone: return "fail", f"{' and '.join(gone)} {'is' if len(gone) == 1 else 'are'} not among them"
    n = len(set(trusted)); return ("pass", "") if n >= PASS_MIN else ("fail", f"{n} questions trusted, at least {PASS_MIN} are needed")


def exam(now=None):
    """THE EXAM: FILMS of our own finished Shorts, each watched twice as a breakout is (the same words, seconds and pictures a second; sent inside the request, never uploaded), graded
    against what is kept of them. Every watch is filed (tab Teach, kind exam) as it is paid. One row on Feature_Ledger: pass, fail, void (films or answers are missing: start it again) or
    stopped (EXAM_INR, the AI cap, the clock). It switches nothing on: after a pass, and only then, the log says the line to paste into teacher.TRUSTED."""
    now = now or now_utc(); have = _exam_rows(); work = tempfile.mkdtemp(prefix="teacher_exam_"); stop = ""; made = 0
    try:
        with T.till(EXAM, EXAM_INR):
            films = _ready(_kept(have), FILMS, work)
            if len(films) < FILMS: return _done(EXAM, "void", f"only {len(films)} of our films are kept with their file, the exam needs {FILMS}: nothing was watched", rupees=round(T.spent(), 2))
            for n in (0, 1):
                for r, path, _t in films:
                    i = _exam_id(r["id"], n)
                    if stop or T._sheet_of(have.get(i) or {}): continue
                    if _late(): stop = "time: the job's minutes are up"; continue
                    sheet, inr, why = T._watch(path, "TCX-exam")
                    if why in (T.NO_MONTH, T.AI_CAP): stop = "money: " + (f"the next watch could pass the exam's stop of Rs {EXAM_INR:g}" if why == T.NO_MONTH else "the month's AI cap is reached"); continue
                    made += 1; was = have.get(i)
                    have[i] = {"id": i, "ts": iso(), "ring": "own", "kind": "exam", "of": r["id"], "family": "", "sheet": json.dumps(sheet) if sheet else "", "inr": round(inr + (T._num(was.get("inr")) if was else 0), 2), "state": "watched" if sheet else T.NO_ANSWER, "video_id": "", "purged": ""}
                    store().update(T.TAB, "id", i, have[i]) if was is not None else store().append(T.TAB, [have[i]])
            got = [(t, *(T._sheet_of(have.get(_exam_id(r["id"], n)) or {}) for n in (0, 1))) for r, _p, t in films]; gone = sum(not s for g in got for s in g[1:]); rupees = round(T.spent(), 2)
            log(f"the teacher's exam: {made} watch(es) made now, {gone} still missing, Rs {rupees:g} this month")
            if stop: return _done(EXAM, "stopped", stop + f" ({2 * FILMS - gone} of {2 * FILMS} watches are on file; a new start goes on from there)", rupees=rupees)
            if gone: return _done(EXAM, "void", f"{gone} watch{'es' if gone > 1 else ''} gave no answer: start it again, the others are on file", rupees=rupees)
            ok, alone = graded(got); st, why = exam_verdict(ok); row = _done(EXAM, st, why, trusted=ok, alone=alone, rupees=rupees)
            if st == "pass": log("the teacher's exam: the line to paste into whatifs/teacher.py: TRUSTED = (" + ", ".join(f'"{q}"' for q in ok) + ("," if len(ok) == 1 else "") + ")")
            return row
    finally: shutil.rmtree(work, ignore_errors=True)


def _done(feature, status, why, **ev):
    row = _put(feature, status, "TEACHER-" + ("exam" if feature == EXAM else "help"), version=version() if feature == EXAM else help_version(), why=why, run=os.environ.get("GITHUB_RUN_ID", ""), **ev)
    log(f"the teacher's {'exam' if feature == EXAM else 'blind test'}: {status}" + (f" - {why}" if why else "") + (f"; right on {len(ev['trusted'])} of {len(T.QUESTIONS)} questions, {len(ev['alone'])} of them on the two watches alone" if "trusted" in ev else ""), "INFO" if status == "pass" else "WARN"); return row


# ------------------------------------------------------------------ PROOF 2 (mode teacher_help): do scripts written with the recipe win, blind?
RUBRIC = ("You are shown the openings of two short vertical videos about the same idea: the first spoken sentence, what the first picture shows, and the scenes up to second 10. A stranger is "
          "scrolling on a phone. Which opening makes him stop and keep watching? Judge only that.")

def help_verdict(won, decided, off, on):
    """(pass | fail | void, why): the recipe's wins of the decided pairs by a one-sided binomial (15 of 20), and its scripts' measured faults (`on`) against the others' (`off`)."""
    if decided < DECIDED_MIN: return "void", f"only {decided} of the pairs were decided, at least {DECIDED_MIN} are needed"
    p = sum(math.comb(decided, k) for k in range(won, decided + 1)) / 2 ** decided
    if p > WIN_P: return "fail", f"the recipe won {won} of {decided} decided pairs: chance alone does that {100 * p:.0f} times in 100"
    if on > off + ISSUES_MORE: return "fail", f"its scripts break the form more often: {on} measured faults against {off}"
    return "pass", ""

def help_version(): return _sha(json.dumps([T.HEAD, T.PHRASES, T.LINES, T.TRUSTED, RUBRIC], default=str, sort_keys=False))

def _judges():
    """The first judge of each model family of the writers' own jury (room2.JURY): [(role, name)]."""
    from whatifs import room2 as R2
    out = {}
    for role, name in R2.JURY: out.setdefault(name.split()[0], (role, name))
    return list(out.values())

def _judge_exam():
    from whatifs.org import exam as EX
    try:
        r = EX.newest("short_script"); own = f"exam of {str(r.get('ts'))[:10]}: {r.get('score_code_pct')} % of the pairs code planted" if r else "never examined"
    except Exception as e: own = f"its exam could not be read ({type(e).__name__})"
    return "; ".join(f"{name}: " + (own if role == EX.CARDS["short_script"]["judge"] else "never examined") for role, name in _judges())

def opening(sc):
    """What a judge is shown of a script: its first sentence, its first picture's words, its scenes up to second 10 at the voice's own pace."""
    from whatifs.org import shortseat as SEAT
    beats = [b for b in (sc or {}).get("beats") or [] if isinstance(b, dict)]; wps = S("SHORT_WPS", float) or 2.9; said, out = 0, []
    for k, b in enumerate(beats):
        if said / wps >= 10: break
        out.append(f"{k + 1}. says: {str(b.get('line') or '').strip()} | shows: {str(b.get('picture') or '').strip()}"); said += len(str(b.get("line") or "").split())
    return f"FIRST SENTENCE: {SEAT.hook(sc)}\nFIRST PICTURE: {str((beats or [{}])[0].get('picture') or '').strip()}\nSCENES TO SECOND 10:\n" + "\n".join(out)

def _look(role, name, a, b, premise, pid):
    """One judge, one order: which of the two it puts first (0 or 1), None = no look (no answer, or another family answered for it). Claude is asked on the credit's own door."""
    from whatifs import room2 as R2
    fam = "gemini" if name.startswith("Gemini") else "claude"; M.forget_call()
    try:
        with core.cost_mark(HELP): rk, _ = R2._jury_ask(role, RUBRIC, [a, b], premise, f"{FIN.WIDE_PREFIX}-{HELP}-{pid}-look" if fam == "claude" else f"TCHELP-{pid}", strict=True)
    except Exception as e: log(f"the teacher's blind test: one look failed ({type(e).__name__}: {scrub(e)[:80]})", "WARN", public="the teacher's blind test: one look failed"); return None
    return "AB".index(rk[0]) if M.last_call().get("provider") == fam else None

def _pair(topic, fmt, n, hist, now):
    """One premise written twice by the Short's own writer (shorts2.write), without and with the recipe - the same form, hook and earlier Shorts -, then shown to both judges in both orders.
    {status: recipe | plain | undecided, ...} or {why} when no breakout teaches it (nothing is written)."""
    from whatifs import formats as FMT, shorts2 as SH
    from whatifs.org import shortseat as SEAT
    pid = _sha(topic["premise"]); ep = {a: f"{FIN.WIDE_PREFIX}-{HELP}-{pid}-{a}" for a in ("off", "on")}; core.quiet(topic)          # the job's log is public: no line carries a premise's or a script's words
    r = T.recipe(topic, ep["on"], now)
    if r["why"]: return {"why": r["why"]}
    before = _usd(); hook = SH.hook_for(fmt, hist, pid)["level"]
    with FMT.short_using(fmt): sc = {a: SH.write(dict(topic), fmt, hook, ep[a], hist) for a in ("off", "on")}
    txt = {a: opening(sc[a]) for a in sc}; looks = []
    for role, name in _judges():
        for order in (("off", "on"), ("on", "off")):
            k = _look(role, name, txt[order[0]], txt[order[1]], topic["premise"], pid); looks.append("" if k is None else order[k])
    st = next((s for a, s in (("on", "recipe"), ("off", "plain")) if looks.count(a) >= 3), "undecided")
    return {"status": st, "p": pid, "looks": looks, "off": len(SEAT.script_issues(sc["off"], fmt, hist)), "on": len(SEAT.script_issues(sc["on"], fmt, hist)), "taught": T.row_text(r), "usd": round(_usd() - before, 3)}

def _usd():
    """What the blind test's credit-only calls cost so far, in dollars at list price (Cost_Log: the ids that start CRD-teacher_help; the rows not yet written counted)."""
    with core._clock: rows = [dict(r) for r in core._cost_buf]
    return sum(T._num(r.get("inr")) for r in store().rows("Cost_Log") + rows if str(r.get("episode_id") or "").startswith(f"{FIN.WIDE_PREFIX}-{HELP}-") and r.get("basis") != "summary") / (S("USD_INR", float) or 117.0)

def _pairs_done():
    out = {}
    for r in store().rows("Feature_Ledger"):
        if r.get("feature") != PAIR or r.get("stage") != STAGE: continue
        try: e = json.loads(r.get("evidence") or "{}")
        except (TypeError, ValueError): continue
        if e.get("version") == help_version(): out[e.get("p")] = dict(e, status=r.get("status"))
    return out

def _premises(fmt, done):
    """The next premises of the bench as pick_topic would take them (no viewer's question, none a Short has used, those that fit the form first), without the pairs already made."""
    from whatifs import premise as PRM, shorts2 as SH
    made, dropped = SH._spent_premises(); used = made | dropped
    rows = [b for b in PRM.bench_rows(mark_stale=False) if str(b.get("premise") or "").strip() and str(b["premise"]).strip().lower() not in used and str(b.get("src") or "") != "comment" and _sha(b["premise"]) not in done]
    return [{"premise": b["premise"], "origin": "bench", "bench_id": b.get("bench_id")} for b in sorted(rows, key=lambda b: SH._unfit(fmt, b))]

def _credit_left(now):
    """Rupees left of today's share of the credit's wide lanes (finance.wide_run's own sum), asked again before every pair."""
    day = now.strftime("%Y-%m-%d"); FIN.forget(); return FIN.wide_day(now) - sum(T._num(r.get("inr")) for r in FIN.wide_rows(now) if FIN._day_of(r) == day)

def help_run(now=None):
    """THE BLIND TEST: PAIRS premises of the bench, two scripts each, four looks each. Paid by the Claude credit alone (the credit's own door: finance.wide_run, ids that start CRD - shut
    while the pipeline is paused, without an open credit line or his true zero); the watches and the second family's looks stop at HELP_INR. Every pair is a row as it is made."""
    from whatifs import formats as FMT, shorts2 as SH
    now = now or now_utc(); done = _pairs_done(); usd = lambda: round(_usd(), 2)
    if not T.TRUSTED: return _done(HELP, "stopped", "the watcher's exam comes first: no question is trusted yet (teacher.TRUSTED is empty)")
    hist = SH.history(); fmt = SH._judged_form(FMT.short_pick("TCHELP", [h["format"] for h in hist])); todo = _premises(fmt, done)
    def go():
        for topic in todo:
            if len(done) >= PAIRS: return ""
            most = max([PAIR_USD] + [float(d.get("usd") or 0) for d in done.values()]); left = _credit_left(now)
            if _usd() + most > HELP_USD: return f"money: the next pair could pass the stop of USD {HELP_USD:g}"
            if most * S("USD_INR", float) > left: return f"money: today's share of the Claude credit has Rs {max(0.0, left):.0f} left"
            if _late(): return "time: the job's minutes are up"
            r = _pair(topic, fmt, len(done), hist, now)
            if r.get("why") == T.NO_ANSWER: continue                   # no film near it gave an answer: no pair, the next premise is taken
            if r.get("why"): return ("money: the watches' stop" if r["why"] == T.NO_MONTH else "no recipe") + f" ({r['why']})"
            _put(PAIR, r["status"], "TEACHER-help", version=help_version(), form=fmt, **{k: v for k, v in r.items() if k != "status"}); done[r["p"]] = r
            log(f"the teacher's blind test: pair {len(done)} of {PAIRS} is {r['status']}; USD {usd():g} of the credit so far")
        return "" if len(done) >= PAIRS else f"the bench has only {len(done)} premises for it, {PAIRS} are needed"
    stop = ""
    if len(done) < PAIRS:
        with T.till(HELP, HELP_INR, on=True): how, stop = FIN.wide_run(HELP, PAIR_USD * S("USD_INR", float), go, now)
        if how != "ran": stop = {"closed": "the credit's own door is shut: ", "failed": "the run broke: ", "no room": "money: ", "quota": "money: "}.get(how, "") + str(stop)
    with T.till(HELP, HELP_INR): rupees = round(T.spent(), 2)
    n = lambda k: sum(d.get("status") == k for d in done.values()); won, decided = n("recipe"), n("recipe") + n("plain"); off, on = (sum(int(d.get(a) or 0) for d in done.values()) for a in ("off", "on"))
    st, why = ("stopped", f"{stop} ({len(done)} of {PAIRS} pairs are on file; a new start goes on from there)") if stop else help_verdict(won, decided, off, on)
    return _done(HELP, st, why, pairs=len(done), decided=decided, won=won, issues={"off": off, "on": on}, rupees=rupees, usd=usd(), form=fmt, judge=" and ".join(n_ for _r, n_ in _judges()) + ", both orders, blind", judge_exam=_judge_exam())


# ------------------------------------------------------------------ THE EXAM THAT COMES BACK (manage.learn, daily; it asks itself whether it is due)
def _due(now):
    s = T.exam_state(); past = lambda key, days: parse_iso(str(s.get(key) or "")) is None or (now - parse_iso(str(s[key]))).total_seconds() >= 86400 * days - 3600          # an hour's grace: the job's own start drifts
    return past("at", S("TEACH_EXAM_DAYS", int) if s.get("ok") else RETRY_D) and past("tried", RETRY_D)          # "tried" = watches were paid and gave no answer: not again every day

def reexam(now=None):
    """Every TEACH_EXAM_DAYS days, inside the teacher's own month: AGAIN kept films of ours are watched once more and the trusted answers compared with what is kept (or with the first
    exam's, where nothing of ours says it). Under AGAIN_PCT % right the teacher teaches nothing ('watcher failed its exam') until it passes; a failed one is tried again after RETRY_D
    days. {ok, right, of} or None (not due, off, paused, or it could not be held: then the step is red, what the last exam said stands, and it is tried again - tomorrow when nothing
    was paid, else after RETRY_D days). Never raises."""
    from whatifs import costguard as CG, manage as MG
    now = now or now_utc()
    try:
        if not S("TEACH_ON", bool) or not T.TRUSTED or MG.paused() or not _due(now): return None
        have = _exam_rows(); work = tempfile.mkdtemp(prefix="teacher_again_"); right = of = paid = 0
        try:
            fits = T.spent() + CG.total(CG.lines("teacher_exam")) <= S("TEACH_CAP_INR", float)          # room for the whole of it, or none of it is paid
            for r, path, t in _ready(_kept(have), AGAIN, work) if fits else []:
                sheet, inr = T.watch(path, f"TCX-{now:%Y%m%d}"); paid += inr
                if not sheet: continue
                old = [T._sheet_of(have.get(_exam_id(r["id"], n)) or {}) for n in (0, 1)]
                for q in T.TRUSTED:
                    want = t[q] if q in t else old[0].get(q) if _same(q, old[0].get(q), old[1].get(q)) else None
                    if want is not None: of += 1; right += _same(q, sheet.get(q), want)
        finally: shutil.rmtree(work, ignore_errors=True)
        if of < AGAIN_MIN:
            said = "the monthly exam could not be held: no kept film of ours, no answer or no room; tried again " + (f"in {RETRY_D} days" if paid else "tomorrow")
            if paid: set_setting("TEACH_EXAM_STATE", json.dumps(dict(T.exam_state(), tried=iso(now)), sort_keys=True))
            log(f"the teacher: {said}", "WARN"); core.status(EXAM, False, said); return None
        ok = 100.0 * right / of >= AGAIN_PCT; out = {"at": iso(now), "ok": ok, "right": right, "of": of}; set_setting("TEACH_EXAM_STATE", json.dumps(out, sort_keys=True)); said = f"{right} of {of} trusted answers right"
        log(f"the teacher's monthly exam: {said}" + ("" if ok else f" - under {AGAIN_PCT:g} %: no breakout is taught until it passes (tried again in {RETRY_D} days)"), "INFO" if ok else "WARN"); core.status(EXAM, ok, said); return out
    except Exception as e: log(f"the teacher's monthly exam broke ({type(e).__name__}: {scrub(e)[:100]})", "WARN"); return None


def _cli(argv):
    """python -m whatifs.teacherproof teacher_exam | teacher_help (calibrate.yml, the two teacher modes). 0 = passed, 1 = not, 2 = no such mode."""
    mode = argv[1] if len(argv) > 1 else ""; run = {EXAM: exam, HELP: help_run}.get(mode)
    if run is None: print("usage: python -m whatifs.teacherproof teacher_exam | teacher_help"); return 2
    row = run(); print(mode, row["status"]); return 0 if row["status"] == "pass" else 1


if __name__ == "__main__":
    import signal
    from whatifs.cli import _on_stop
    signal.signal(signal.SIGTERM, _on_stop); signal.signal(signal.SIGINT, _on_stop); code = 2
    try: code = _cli(sys.argv)
    finally: core.flush_costs(); core.flush_log()
    sys.exit(code)
