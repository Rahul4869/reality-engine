"""The same check stopped three films or three stories in a row: one alarm, and its case goes to the repair road. See docs/CURRENT/SYSTEM.md."""
# JOB 62 part 6 as ruled on 25 Dec 2026. The pipeline runs for years with nobody watching, and a broken voice or a broken check would stop every film in silence. Nothing a check stops ever goes
# out for that: no check becomes a note. The stops in a row are counted by check, the films' (storyrun.gate) apart from the stories' (storyshort._stops), and what passes ends its own run. At RUN_N the
# case (the check, what it stopped, what it found, the function that holds it) is left where the Repair Bot reads it (core.crash_file: the job ends red), once, and one card says it in plain words
# until that check passes again.
# A paper of a long film (line "paper", comicfilm._write; 27 Dec 2026) is stopped by a step of its writing. Its case goes in at the third as well, its card at the next one only: one paper a day is tried then
# (comicfilm._refused_row), so he hears of it when a day has not ended it.
from __future__ import annotations
import datetime as dt, json, os, re
from whatifs.core import S, crash_file, hushed, iso, log, scrub, set_setting, store

RUN_N = 3
KEY = "pipeline_stop|same_check|"                   # an alarm: it closes by itself
ONLY_COUNTED = ("again",)                           # a story told before: a writer that brings no other is helped by storyshort.stuck, and the stories that lie ready are filmed meanwhile
WHAT = {"story_film": "the picture of the finished film", "story_sound": "the sound of the finished film", "story_layers": "the layers its pictures are made of", "unsafe": "whether it is safe",
        "length": "whether it fits a Short", "price": "whether the money of one film carries it", "json": "whether it can be read"}
STEP = {"spine": "the plan of its story", "strangers": "whether strangers tell its story back the same way", "words": "its spoken words", "not ready": "the laws every film has to meet", "money": "the money its writing may cost"}
OUTSIDE = re.compile(r"Sheets busy after retries|credit is empty|images failed|quota|(sign-in failed \(|sheets |fal submit |claude |gemini |youtube (start|chunk) |reschedule failed |http |status[ :=]+)(401|403|429|500|502|503|504|529)\b|overloaded|rate limit|Google sign-in failed|timed out|policy risk|not public yet|uploadLimitExceeded|forbidden|monthly budget|budget cap|scout failed|all models failed|fact check|character voice|No space left|pre-flight|slot .* already has", re.I)      # word for word what repair.yml passes over as no fault of the code

KEPT = ("judges", "silent", "steps", "viewer")      # what else the cell holds: every answer, the films a judge gave none about, the steps of the learning job that fail, the one viewer beside the real curves

def _book():
    try: b = json.loads(S("BAD_RULE_BOOK") or "{}")
    except (ValueError, KeyError): b = {}
    b = b if isinstance(b, dict) else {}; return {"run": dict(b.get("run") or {}), "told": dict(b.get("told") or {}), **{k: type(b[k])(b[k]) for k in KEPT if b.get(k)}}

# JOB K17 D, the check is checked: every answer of a judge's question is counted, a no with what it refused. A question that said no to more than half of what it saw over its last LAST answers loses its
# force: whoever asks it takes its no as advice (advice), and the weekly card names it (advice_line). It gets its force back by itself when its answers do.
LAST = 12
ASKED_OF = {"look:stills": "whether a picture of the film is broken", "look:watch": "whether something is broken in the finished film", "idea:friend": "whether a friend would be told of an idea",
            "idea:loses": "whether it is plain who loses what", "idea:see": "whether an idea can be seen in pictures", "idea:stakes": "whether something high is at stake", "idea:wants": "whether an idea gives what it promises",
            "idea:sense": "whether every deed of an idea has a reason", "idea:asks": "whether a title leaves a question open", "idea:rule": "whether an idea has one plain rule", "idea:catch": "whether the rule has a catch",
            "listener:clear": "whether a listener understands the story", "listener:stay": "whether a listener stays", "strangers:same": "whether two strangers tell the same story",
            "film:paintings": "whether a painted page is right", "film:scenes": "what the scene plan gets wrong", "film:early": "which painted scenes are weak", "film:clips": "whether a moving scene broke", "film:viewer": "whether somebody would send the film on",
            "second": "the second look at a fault"}
JUDGE = {"idea": "the judge of the ideas", "listener": "the listener of the story", "strangers": "the two strangers"}      # one judge that asks several questions: blind only when it says yes to all of them

def judged(question, no, what=""):
    """One answer of one question: no = it refused `what`. Never raises."""
    judged_all([(question, no, what)])

def judged_all(answers):
    """[(question, no, what)] counted in one write of the cell. Never raises."""
    if not answers: return
    try:
        b = _book(); j = b.setdefault("judges", {})
        for question, no, what in answers: (b.get("silent") or {}).pop(question, None); j[question] = (list(j.get(question) or []) + [[1, hushed(scrub(" ".join(str(what).split())))[:80]] if no else [0, ""]])[-LAST:]
        set_setting("BAD_RULE_BOOK", json.dumps(b, separators=(",", ":"), sort_keys=True))
    except Exception as e: log(f"a judge's answer was not counted ({scrub(e)[:120]})", "WARN")

def _most_no(answers): return len(answers) >= LAST and 2 * sum(bool(x[0]) for x in answers[-LAST:]) > LAST

def advice(question):
    """Has this question lost its force? Any doubt: no."""
    try: return _most_no((_book().get("judges") or {}).get(question) or [])
    except Exception: return False

def force(question, faults, grave, second=True):
    """(what may hold the film, what only advises) of one look's faults. 1 Jan 2027: a look that lost its force still gets a hearing for a grave fault (grave(fault) True): it goes on to the closer second look,
    which decides when it answers: seen = it holds, not seen = it does not; where nobody could look again it holds (comiccheck.sure, orders 766 and 768). Every other fault of it only advises, as before. Without a second look it advises in all."""
    if not advice(question): return list(faults), []
    return [f for f in faults if second and grave(f)], [f for f in faults if not (second and grave(f))]

def _all_yes(answers): return len(answers) >= LAST and not any(x[0] for x in answers[-LAST:])

def blind(judges=None):
    """1 Jan 2027: the judges whose last LAST answers all found nothing, in plain words: one that always says yes looks perfect, and may have gone blind. Named, nothing more: its yes never stopped a film."""
    by = {}
    for q, a in sorted((_book().get("judges") or {} if judges is None else judges).items()):
        if q != "second": by.setdefault(q if q.split(":")[0] in ("film", "look") else q.split(":")[0], []).append((q, a))
    return [JUDGE.get(k) or ASKED_OF.get(k, k) for k, qs in by.items() if all(_all_yes(a) for _q, a in qs)]

def film_judged(fid, said):
    """What each judge of ONE film said, counted once a film however often its record is written: {question: (True = it found something, what)}, None in place of the pair = it gave no answer. Never raises."""
    try:
        b = _book(); was = json.dumps(b, sort_keys=True); j, silent, fid = b.setdefault("judges", {}), b.setdefault("silent", {}), str(fid)
        for q, got in said.items():
            if got is None: silent[q] = ([x for x in silent.get(q) or [] if x != fid] + [fid])[-LAST:]; continue
            silent.pop(q, None); j[q] = ([x for x in j.get(q) or [] if not str(x[1]).startswith(f"{fid}: ")] + [[1 if got[0] else 0, hushed(scrub(f"{fid}: {' '.join(str(got[1]).split())}"))[:80]]])[-LAST:]
        for k in ("judges", "silent"):
            if not b[k]: b.pop(k)
        if json.dumps(b, sort_keys=True) != was: set_setting("BAD_RULE_BOOK", json.dumps(b, separators=(",", ":"), sort_keys=True))
    except Exception as e: log(f"what the judges of a film said was not counted ({scrub(e)[:120]})", "WARN")

def second(there):
    """A closer second look at a fault a judge named: True = it is there, False = it is not (a false alarm). No answer counts nothing."""
    if isinstance(there, bool): judged("second", not there, "the fault was not there")

SILENT_N = 3      # so many films in a row without an answer of the same judge: the card names it

def advice_line():
    """The weekly card's plain words about our judges, "" = each keeps its force, finds something now and then, and answers."""
    try:
        b = _book(); j = b.get("judges") or {}; lost = [ASKED_OF.get(q, q) for q, a in sorted(j.items()) if _most_no(a) and q != "second"]; see = blind(j)
        mute = [ASKED_OF.get(q, q) for q, f in sorted((b.get("silent") or {}).items()) if len(f) >= SILENT_N]; false = j.get("second") or []
    except Exception: return ""
    return " ".join(x for x in (f"A judge now only advises, it said no to more than half of its last {LAST} answers: {'; '.join(lost)}." if lost else "",
                                f"A judge found nothing in its last {LAST} answers and may have gone blind: {'; '.join(see)}." if see else "",
                                f"A judge gave no answer about the last {SILENT_N} films or more: {'; '.join(mute)}." if mute else "",
                                f"Of the last {LAST} faults looked at twice, {sum(bool(x[0]) for x in false[-LAST:])} were false alarms." if _most_no(false) else "", viewer_line()) if x)

# 1 JAN 2027, THE ONE VIEWER BESIDE THE REAL ONES. On day 7 (org/learning.long_curves) the second he would have left and his yes or no are laid beside the second most real viewers left and the views. From VIEWER_FILMS
# films on he keeps his word only while he is right more often than a coin and a blind guess would be.
VIEWER_FILMS, NEAR_S = 6, 20.0

def _viewer_right(rows):
    """(right, what chance alone would bring, how many answers) over these films."""
    views = sorted(float(r["views"]) for r in rows if r.get("views") is not None); mid = (views[(len(views) - 1) // 2] + views[len(views) // 2]) / 2 if views else 0.0; right = luck = n = 0
    for r in rows:
        if r.get("left") is not None and float(r.get("sec") or 0) > 0:
            n += 1; luck += min(1.0, 2 * NEAR_S / float(r["sec"])); right += r.get("gone") is not None and abs(float(r["gone"]) - float(r["left"])) <= NEAR_S
        if r.get("yes") is not None and views and views[0] < views[-1]: n += 1; luck += 0.5; right += bool(r["yes"]) == (float(r.get("views") or 0) > mid)
    return right, luck, n

def viewer_met(fid, said, left, sec, views, line=""):
    """The one viewer's answer `said` about a film beside its real day 7. While he is no better than chance the next telling gets the place real viewers left in the room of his word. Never raises."""
    try:
        if not isinstance(said, dict): return None
        b = _book(); gone = said["gone"] if "gone" in said else min((x["second"] for x in said.get("leave") or []), default=None)
        b["viewer"] = ([r for r in b.get("viewer") or [] if r.get("film") != str(fid)] + [{"film": str(fid), "gone": gone, "left": left, "sec": round(float(sec or 0)), "yes": said.get("viral"), "views": views}])[-LAST:]
        set_setting("BAD_RULE_BOOK", json.dumps(b, separators=(",", ":"), sort_keys=True))
        if viewer_advises() and left is not None:
            from whatifs import direction as DIR
            DIR.note_next(fid, f"most real viewers left it at {int(left) // 60}:{int(left) % 60:02d}" + (f", at the words: {' '.join(str(line).split())[:90]}" if line else ""), real=True)
        return b["viewer"][-1]
    except Exception as e: log(f"the one viewer was not laid beside the real ones ({scrub(e)[:120]})", "WARN", fid); return None

def viewer_advises():
    """Is the one viewer no better than chance over his last films? Then nothing of a film or of the next telling follows him. Any doubt: no."""
    try: rows = _book().get("viewer") or []; right, luck, n = _viewer_right(rows); return len(rows) >= VIEWER_FILMS and n > 0 and right <= luck
    except Exception: return False

def viewer_line():
    try: rows = _book().get("viewer") or []; right, luck, n = _viewer_right(rows)
    except Exception: return ""
    return f"Our one viewer was right {right} of {n} times about the last {len(rows)} long films, a blind guess {luck:.1f} times: {'he only advises now' if right <= luck else 'he keeps his word'}." if len(rows) >= VIEWER_FILMS and n else ""

# 1 JAN 2027, THE LEARNING JOB. Each of its steps keeps its error to itself, so that one never stops the others; a fault of the code (core.FAULTS) in the same step on STEP_DAYS days in a row goes to the repair road.
STEP_DAYS = 3

def steps_failed(faults, now=None):
    """The learning job's end: [(the line, the traceback)] of the steps that failed today. Its case once, until that step has run well again. Never raises."""
    try:
        from whatifs.core import now_utc
        day = (now or now_utc()).date(); b = _book(); old = b.get("steps") or {}; new = {}; said = {}
        for line, trace in faults: said.setdefault(str(line).split(": ")[0][:80], str(trace))
        for step in said:
            o = old.get(step) or {}; last = str(o.get("day") or ""); n = int(o.get("n") or 0)
            if last != day.isoformat(): n = n + 1 if last == (day - dt.timedelta(days=1)).isoformat() else 1
            new[step] = {"day": day.isoformat(), "n": n, **({"filed": True} if o.get("filed") and n > 1 else {})}
        for step, o in new.items():
            if o["n"] < STEP_DAYS or o.get("filed") or not heard(): continue
            if _case(f"{iso()} A step of the daily learning job failed on {o['n']} days in a row, and the pipeline does not learn from it: {step}. Mend the cause, never only the message.\n{said[step]}"):
                o["filed"] = True; log(f"the learning job's step '{step}' failed {o['n']} days in a row: its case is with the repair road")
        b["steps"] = new
        if not new: b.pop("steps")
        if new != old: set_setting("BAD_RULE_BOOK", json.dumps(b, separators=(",", ":"), sort_keys=True))
    except Exception as e: log(f"the learning job's failed steps were not counted ({scrub(e)[:120]})")

def heard():
    """Does this job hand a case to the Repair Bot, and is there room for one (a job has one file)?"""
    return bool(os.environ.get("WI_CRASH_FILE", "").strip()) and not os.path.exists(crash_file())

def counted(line, what, bad, passed=(), through=False, where=None):
    # passed None = every check of this line it was told of
    """`what` met the checks of its `line` ("film" or "story"): bad = {check: what it found}, passed = the checks it met whole, through = nothing holds it any more, where = {check: the function that holds it}. Never raises."""
    try:
        from whatifs import notify as NT
        b = _book(); was = json.dumps(b, sort_keys=True); run = [r for r in b["run"].get(line, []) if r[0] != what]
        run = [] if through and not bad else (run + [[what, {c: hushed(scrub(" ".join(str(w).split())))[:200] for c, w in bad.items()}]])[-RUN_N:] if bad else run; b["run"][line] = run
        for c in [k.split("|", 1)[1] for k in b["told"] if k.startswith(f"{line}|")] if passed is None else passed:
            if b["told"].pop(f"{line}|{c}", None): NT.close_key(f"{KEY}{line}|{c}", "this check lets films through again")
        for c in bad:
            if c not in ONLY_COUNTED and len(run) == RUN_N and all(c in r[1] for r in run): _alarm(line, c, run, b["told"], (where or {}).get(c))
        if json.dumps(b, sort_keys=True) != was: set_setting("BAD_RULE_BOOK", json.dumps(b, separators=(",", ":"), sort_keys=True))
    except Exception as e: log(f"the stops of a check were not counted ({scrub(e)[:120]})", "WARN")

def _alarm(line, check, run, told, fn):
    """The case and the card, each once. A repair that could not start is asked for again at the next stop, and the card then says so."""
    from whatifs import builds as BLD, notify as NT
    k = f"{line}|{check}"; paper = line == "paper"; was = told.get(k); job = os.environ.get("WI_CRASH_FILE", "").strip()
    if was == "filed" or (job and os.path.exists(crash_file())): return      # a crash of this very job has its own record and its own repair: this one is told at the next stop
    found = run[-1][1][check]; films = line == "film"
    if any(OUTSIDE.search(r[1][check]) for r in run): why, do, waits = "what stopped them came from outside the code", "Nothing for you to do yet: it is tried again by itself", False
    elif paper and check == "money": why, do, waits = "each film's cost went over the per-film budget limit", "New long films rest for a week, then one is tried again", False
    elif not (job and fn): why, do, waits = "this job has no road to the repair", "Give this card to a coding assistant", False
    elif BLD.had_repair(case := _said(line, check, run, fn)): why, do, waits = "it was repaired three times in 90 days and came back; a repair by itself does not start again", "You are needed: give this card to a coding assistant, who has to find why the repairs did not hold", False
    else: why, do, waits = BLD.repair_shut(films)
    filed = was == "case" or (was == "wait" or not why or waits) and _case(case)
    if paper and not was: told[k] = ("wait" if why else "case") if filed else "seen"; return log(f"the step {check} refused {RUN_N} papers in a row: {'its case is with the repair road' if filed else why}", "WARN")
    if was == "case" or (was == "wait" and not waits): why = ""
    whole = "finished " if films and check != "story_layers" else ""
    head = (f"The last {RUN_N + 1} long films were refused while their words were written, each at the same step: {STEP.get(check, 'one step of the writing')}. No new long film comes until one holds; one a day is tried. " if paper else
            f"Three {whole if films else 'new '}{'films' if films else 'stories'} in a row were stopped by the same check: {WHAT.get(check, check.replace('_', ' '))} ({found.rstrip('. ').replace('. ', '; ')}). None of them {'went public' if films else 'is filmed'}. ")
    text = head + ("The pipeline is repairing it." if filed and not why else f"Its repair waits for the 1st: {why}. {do}." if filed else f"{why[0].upper() + why[1:]}. {do}." if why.startswith("it was") else f"Nobody repairs it yet: {why or 'its case could not be written'}. {do or 'Give this card to a coding assistant'}.")
    if told.get(k) and (row := next((r for r in NT.open_rows() if r.get("dedupe_key") == KEY + k), None)): store().update("Owner_Actions", "id", row["id"], {"text": text[:1500]})
    elif was not in ("told", "filed"): NT.send("pipeline_stop", text, tier="now", urgent=True, default="one new paper a day is still tried" if paper else "nothing this check stops goes out; the next ones are still tried", dedupe_key=KEY + k)
    told[k] = "wait" if filed and waits else "filed" if filed else "told"; log(f"the check {check} stopped {RUN_N} {line}s in a row: {'its case is with the repair road' if filed else why}", "WARN")

def _said(line, check, run, fn):
    """The record the Repair Bot reads (tools/repair.py mends the file named last)."""
    c = fn.__code__; path = os.path.abspath(c.co_filename).replace("\\", "/")
    return "\n".join([f"{iso()} The same check stopped {RUN_N} {line}s in a row, and nothing it stops goes out: {check} ({(STEP if line == 'paper' else WHAT).get(check, check)}).", *(f"{what}: {bad[check]}" for what, bad in run),
            "Find out which it is: the check is wrong, or what it checks is broken in every one of them. Mend the cause. A check that found a real fault is right: never loosen it, never turn it off.",
            "Traceback (most recent call last):", f'  File "{path}", line {c.co_firstlineno}, in {c.co_name}', f"AssertionError: {check} stopped {RUN_N} {line}s in a row"]) + "\n"

def _case(case):
    """It is written where the job's end finds it. True = it is."""
    try:
        with open(crash_file(), "w", encoding="utf-8") as f: f.write(case)
        return True
    except OSError as e: log(f"the case of a check was not written ({scrub(e)[:100]})", "WARN"); return False
