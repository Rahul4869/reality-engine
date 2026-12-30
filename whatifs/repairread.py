"""A repair that would go live by itself is read first by one model of another maker than the one that wrote it: ok, harm or wait. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import ast, re
from whatifs.core import log, env, store, scrub, FAKE, now_utc, parse_iso, flush_log

ROLE = "repair_read"          # models.ROUTES: the Board's own Google chain (strong, one family, no cheap fall-back) - the repairs are written by Claude
ROW = "repair read "          # Run_Log, one row a look: "repair read <head> <asked|ok|harm|wait> <fault's tag> #<pull request>: <why>" - the verdict is kept with the repair's head commit
FAULT = "repair fault "       # Run_Log: "repair fault <fault's tag>: <the traceback's end>", written by tools/repair.py beside its ATTEMPT row - the error the repair answers
AROUND, MOST, ERR_MOST = 40, 40000, 4000      # lines shown around each changed function; the most letters the reader is given; the most of them the error takes
AGAIN_H = 1                   # a reading that did not come is asked again no sooner than this many hours later (after builds.REPAIR_WAIT_H his card takes over)
ANSWER_TOKENS = 2000          # the room of its answer (its thinking comes on top: models.THINK_ROOM)
ASK = ("Does this change do harm, or does it only hide the fault? Name one harm: the file, the line, what happens to whom, and how you would show it. "
       "No style, no wishes, no 'could be clearer'. If you find none, say none.")
SYSTEM = ("You read a change to the code of a video pipeline that runs for years with no programmer. Another model wrote the change to mend the error shown, every test "
          "is green, and if you let it pass it goes live with nobody looking. Read the diff against the code shown (each line carries its number in the file). "
          'Answer in strict JSON and nothing else: {"harm": "none"} when you find no harm; else {"file": "<a file of the diff>", "line": <a line number shown to you>, '
          '"harm": "<what happens, to whom>", "show": "<how you would show it>"}.')
AGAIN = ("\n\nYOUR LAST ANSWER DID NOT COUNT: it was not the JSON asked, or it named no file of the diff, or no line number shown to you, or left out what happens or "
         "how to show it. Answer again.")
WAIT = "no second reader of another maker has read it yet: "      # the first words of every "wait" (his card says it after REPAIR_WAIT_H)
LOOK = re.compile(r"^" + ROW + r"(\S+) (asked|ok|harm|wait) (\S+) #(\S+): ?(.*)$", re.S)

def _rows_of(patch):
    """The diff's rows with their numbers: [(old line or None, new line or None, row)], and the old lines it touches (an added row: the lines on either side)."""
    out, touched, o, w = [], set(), 0, 0
    for row in str(patch or "").split("\n"):
        m = re.match(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", row)
        if m: o, w = int(m[1]), int(m[2]); out.append((None, None, row))
        elif row.startswith("-"): out.append((o, None, row)); touched.add(o); o += 1
        elif row.startswith("+"): out.append((None, w, row)); touched.update((o - 1, o)); w += 1
        elif row.startswith(" "): out.append((o, w, row)); o += 1; w += 1
        else: out.append((None, None, row))
    return out, touched

def _spans(disk, touched, py):
    """The windows of a file on disk the reader sees: each changed function whole with AROUND lines around it (a line in no function: AROUND lines around it), merged."""
    n = len(disk.split("\n")); fns = []
    if py:
        try: fns = [(min([x.lineno] + [d.lineno for d in x.decorator_list]), x.end_lineno or x.lineno) for x in ast.walk(ast.parse(disk)) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef))]
        except SyntaxError: fns = []
    win = []
    for ln in sorted({max(1, min(n, t)) for t in touched}):
        a, b = min((f for f in fns if f[0] <= ln <= f[1]), key=lambda f: f[1] - f[0], default=(ln, ln))      # the innermost function that holds the line
        win.append((max(1, a - AROUND), min(n, b + AROUND)))
    merged = []
    for a, b in sorted(win):
        if merged and a <= merged[-1][1] + 1: merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else: merged.append((a, b))
    return merged

def given(files, err=""):
    """(the text the reader is given, {file: the line numbers that are in it}): the error the repair answers, the diff, and of each changed file the changed functions
    whole with AROUND lines around them, from the file on disk (the code that runs now), each line with its number. At most MOST letters - the diff first, then the
    error, then the code - and what is cut is said."""
    from whatifs.builds import _disk, _norm_path
    out, lines, cut, left = {"diff": [], "err": [], "code": []}, {}, [], [MOST]
    def take(sec, row, p=None, nums=()):
        if len(row) + 1 > left[0]: return False
        out[sec].append(row); left[0] -= len(row) + 1
        if p is not None: lines[p].update(x for x in nums if x)
        return True
    fs = [(_norm_path((f or {}).get("filename")), f or {}) for f in files or []]
    for p, f in fs:
        lines.setdefault(p, set())
        if not take("diff", f"--- {p} ({f.get('status') or 'modified'})"): cut.append(f"the diff of {p}"); continue
        for i, (o, w, row) in enumerate(_rows_of(f.get("patch"))[0]):
            if not take("diff", row, p, (o, w)): cut.append(f"the diff of {p} from its row {i + 1} on"); break
    e = str(err or "").strip() or "(the error was not kept)"
    if len(e) > min(ERR_MOST, left[0] - 1): k = max(0, min(ERR_MOST, left[0] - 1)); cut.append(f"the error's first {len(e) - k} letters"); e = e[len(e) - k:]
    if e: take("err", e)
    for p, f in fs:
        disk = _disk(p) if p else None
        if disk is None: continue                                    # a new file: the diff is all of it
        src = disk.split("\n")
        for a, b in _spans(disk, _rows_of(f.get("patch"))[1], p.endswith(".py")):
            if not take("code", f"=== {p} lines {a} to {b} ==="): cut.append(f"{p} lines {a} to {b}"); continue
            for k in range(a, b + 1):
                if not take("code", f"{k}: {src[k - 1]}", p, (k,)): cut.append(f"{p} lines {k} to {b}"); break
    text = ("THE ERROR THE REPAIR ANSWERS:\n" + "\n".join(out["err"]) + "\n\nTHE DIFF OF THE REPAIR:\n" + "\n".join(out["diff"])
            + "\n\nTHE CODE ON DISK BEFORE THE CHANGE (each line with its number in the file):\n" + "\n".join(out["code"]))
    if cut: text += f"\n\n[CUT: you are given at most {MOST} letters, so this was left out: " + "; ".join(cut[:6]) + (f"; and {len(cut) - 6} more" if len(cut) > 6 else "") + "]"
    return text, lines

def checked(ans, lines):
    """Code reads the answer: ("ok", "") for none, ("harm", one sentence with file:line) for a harm that names a file of the diff and a line number that is in the
    text it was given, with what happens and how to show it; None = no answer that counts."""
    if not isinstance(ans, dict): return None
    h = ans.get("harm")
    if isinstance(h, str) and h.strip().strip(".").lower() == "none": return "ok", ""
    f = str(ans.get("file") or "").strip(); what, show = (" ".join(str(ans.get(k) or "").split()).rstrip(".") for k in ("harm", "show"))
    try: ln = int(ans.get("line")) if not isinstance(ans.get("line"), bool) else None
    except (TypeError, ValueError): ln = None
    if ln is None or f not in lines or ln not in lines[f] or not what or not show: return None
    return "harm", f"{f}:{ln}: {what}; it shows when {show}"[:400]

def door(times=1):
    """Why the reader is not asked now, "" = it is: its route starts on another maker than the repair's, Google's key is set, and the repairs' own money door
    (governor.build_room_inr(repair=True), the door builds._priced asks for a repair) holds its line of the cost model `times` over. A door that cannot read holds."""
    from whatifs import models as M, costguard as CG, governor as G
    try:
        if M.chain_for(ROLE)[0][0] != "g": return "its route starts on the same maker as the repair, which is no second opinion"
        if not FAKE and not env("GEMINI_KEY"): return "Google's key is not set"
        est = CG.total(CG.lines(ROLE)) * times; room = G.build_room_inr(repair=True)
        if est > room: return f"this month's money for repairs does not hold its reading (about Rs {est:,.0f}; Rs {room:,.0f} is left)"
    except Exception as e: return f"its money door could not be read ({scrub(e)[:120]})"
    return ""

def judge(files, err=""):
    """ONE model of another maker reads the repair: (verdict, why). An answer code does not take is asked once more; a second one, an outage, a cut answer, a
    refusal, or an answer of the repair's own maker or of a smaller model = "wait". Paid (models.ask writes its Cost_Log row): ask door() first."""
    from whatifs import models as M
    text, lines = given(files, err); prompt = ASK + "\n\n" + text
    for _ in range(2):
        M.forget_call()
        try: ans = M.ask(ROLE, SYSTEM, prompt, want_json=True, max_tokens=ANSWER_TOKENS, temperature=0)
        except Exception as e: return "wait", f"Google's model did not answer ({scrub(e)[:160]})"
        who = M.last_call()
        if who.get("provider") != "gemini": return "wait", "the answer came from the same maker as the repair, which is no second opinion"
        if who.get("role") != "gem_pro": return "wait", "a smaller model answered in place of the strong one"
        got = checked(ans, lines)
        if got: return got
        prompt = ASK + "\n\n" + text + AGAIN
    return "wait", "its answer named no file of the change and no line it was shown, twice"

def _looks():
    """Every look of the reader on Run_Log: [(ts, head, verdict, tag, pull request, why)], oldest first."""
    out = []
    for r in store().rows("Run_Log"):
        m = LOOK.match(str(r.get("message") or ""))
        if m: out.append((str(r.get("ts") or ""), m[1], m[2], m[3], m[4], m[5]))
    return out

def _put(head, v, sig, n, why):
    log(f"{ROW}{head} {v} {sig or '-'} #{n}: {why}"[:1400]); flush_log()

def fault(sig):
    """The error the repair of this fault answers (the newest FAULT row of tools/repair.py), "" = not kept."""
    rows = [str(r.get("message") or "") for r in store().rows("Run_Log") if str(r.get("message") or "").startswith(f"{FAULT}{sig}: ")] if sig else []
    return rows[-1][len(FAULT) + len(sig) + 2:] if rows else ""

def harms(sig):
    """[(pull request, sentence)] of this fault's repairs the reader found harmful in builds.BACK_DAYS days, one a pull request, oldest first - tools/repair.py
    _shown tells them to the next repair of the fault, and the second one is his card (builds._repair_look)."""
    import datetime as dt
    from whatifs.builds import BACK_DAYS
    from whatifs.core import iso
    since, out = iso(now_utc() - dt.timedelta(days=BACK_DAYS)), {}
    for ts, head, v, tag, n, why in _looks():
        if v == "harm" and tag == sig and ts > since and n not in out: out[n] = why
    return list(out.items())

def read(n, files, sig, now=None, head=None):
    """THE SECOND MIND: the last question before a repair goes in by itself (builds._repair_look, after _repair_held said ""): ("ok", ""), ("harm", one sentence with
    file:line) or ("wait", why). The verdict is kept with the repair's head commit (`head`; None = read from GitHub): the same commit is never paid for twice, a new
    one is read again. A reading that did not come is asked again no sooner than AGAIN_H later; nobody answering is never a yes. Never raises."""
    try:
        now = now or now_utc()
        if head is None:
            from whatifs.builds import pr_state
            head = pr_state(n).get("head")
        head = str(head or "").strip()
        if not head or re.search(r"\s", head): return "wait", WAIT + "GitHub did not name its commit"
        mine = [x for x in _looks() if x[1] == head]
        done = next((x for x in reversed(mine) if x[2] in ("ok", "harm")), None)
        if done: return done[2], done[5]
        if mine and (now - (parse_iso(mine[-1][0]) or now)).total_seconds() < AGAIN_H * 3600:
            return "wait", WAIT + (mine[-1][5] or "it was asked less than an hour ago and has not answered")
        why = door()
        if why: _put(head, "wait", sig, n, why); return "wait", WAIT + why
        _put(head, "asked", sig, n, "")                              # on the Sheet BEFORE the paid call: a job killed in it is asked again only after AGAIN_H
        v, said = judge(files, fault(sig)); _put(head, v, sig, n, said)
        return v, (WAIT + said if v == "wait" else said)
    except Exception as e:
        return "wait", WAIT + f"the reading failed ({scrub(e)[:160]})"
