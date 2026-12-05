"""v12 V4c step 4: the script doctor reads a finished long script once on the credit, offers single-line edits and keeps one only when code and a blind pair agree; it never holds a video. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, json, re
from whatifs.core import S, log, store, iso, now_utc, scrub

NUMBER_WORDS = ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
                "seventeen", "eighteen", "nineteen", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety", "hundred", "thousand", "million",
                "billion", "trillion", "half", "third", "quarter", "double", "twice", "triple", "dozen", "percent")
TAB = "Doctor"
CARD = "long_script"          # the exam card whose pass opens the gate and whose judge decides the pair (RULINGS_U3l 1)

def _rows(st=None): return (st or store()).rows(TAB)

def _won(r): return str(r.get("won")).strip().upper() == "TRUE"

def _errored(r):
    """A row whose read, apply or judge raised, or whose pair judge gave no answer (RULINGS_U3ab NR1): it was read (read-once holds) but it is no loss."""
    try: return any(isinstance(x, list) and len(x) == 2 and str(x[1]).startswith("error: ") for x in json.loads(r.get("refused") or "[]"))
    except (TypeError, ValueError, AttributeError): return False

def _in_line(r, line):
    from whatifs.org import finance as FIN                                                         # v12 V4c step 18: the line's day is a day (a day typed without its zero is the same day)
    a = FIN._day(r.get("line")); return (a == FIN._day(line)) if a is not None else (str(r.get("line")) == str(line))

def ident(script, ep=""):
    """ONE id for the share's hash, the Doctor row and the read-once rule: the episode id where the script carries one, else "S" + 12 hex of the sha1 of its text."""
    ep = str(ep or "").strip()
    return ep if ep and not ep.startswith("DRAFT") else "S" + hashlib.sha1(str(script).encode("utf-8")).hexdigest()[:12]

def _line_now(now):
    from whatifs.org import finance as FIN
    op = FIN._open_lines(now)
    return str(op[-1].get("until")) if op else ""

def _spoken(lines):
    return [i for i, l in enumerate(lines) if l.strip() and not l.strip().startswith(("#", "[SFX", "[MUSIC", "("))]

def _new_facts(new, script):
    """True when `new` holds a digit sequence, a number word or a capitalised name that the WHOLE original script does not hold (no new number, no new source)."""
    low = str(script).lower(); words = set(re.findall(r"[a-z']+", low)); nums = set(re.findall(r"\d+", str(script))); caps = set(re.findall(r"\b[A-Z][A-Za-z]+", str(script)))
    if any(d not in nums for d in re.findall(r"\d+", new)): return True
    if any(w in NUMBER_WORDS and w not in words for w in re.findall(r"[a-z']+", new.lower())): return True
    for m in re.finditer(r"\b[A-Z][A-Za-z]+", new):
        start = m.start() == 0 or re.search(r"[.!?:]\s*$", new[:m.start()]) is not None
        if m.group(0) in caps or (start and m.group(0).lower() in words): continue
        return True
    return False

def _checks(text):
    """The code-only checks a script is held to in the room: the Banned list (`room._banned_hit`) and the re-hook cadence (`growth.retention_issues`) - names of the ones it FAILS (with _kept: RULINGS_U3l 3)."""
    from whatifs import room as ROOM, growth as GR
    bad = set()
    if ROOM._banned_hit(text, [r["phrase"] for r in store().rows("Banned")]): bad.add("banned")
    if GR.retention_issues(text, None, S("WPM_ESTIMATE", float), None).get("issues"): bad.add("retention")
    return bad

def _kept(original, doctored):
    """The room's own two-text code checks of a rewrite (RULINGS_U3l 3): the speaker labels survive and no show-tag issue is added."""
    from whatifs import format_engine as FE, show as SHOW, room as ROOM
    if not FE.labels_preserved(original, doctored): return False
    return not (ROOM.SHOW_ON() and len(SHOW.check_tags(doctored, {})) > len(SHOW.check_tags(original, {})))

def due(sid, now=None):
    """The doctor reads this script now: the wide lanes open, the switch on, the id's hash under the share, the gate open and no Doctor row for the id yet."""
    from whatifs.org import finance as FIN
    now = now or now_utc()
    if not S("DOCTOR_ON", bool) or not FIN.wide_open(now): return False
    if int(hashlib.sha1(str(sid).encode("utf-8")).hexdigest(), 16) % 100 >= FIN.boost_wide("DOCTOR_SHARE_PCT", now): return False
    if any(str(r.get("id")) == str(sid) or str(r.get("episode")) == str(sid) for r in _rows()): return False
    return open_gate(now)

class Edits(list):
    """FX-E (MG-E SF 4): the edits of one reply; `readable` False = the reply held no edits list (another shape, a broken fragment) - the doctor could not be read, never a clean script."""
    readable = True


def read(script, playbook="", ep=""):
    """ONE call, role "doctor", a credit-only id: {"edits": [{line, old, new, why, drive}]} - a line's words only."""
    from whatifs.org.learning import NOTE_TYPES
    from whatifs import models as M
    pb = str(playbook or "")
    if not pb:
        try:
            from whatifs.org import palace as PAL
            got = PAL.playbook("D4", "write", record=False); pb = str(got[0] if isinstance(got, tuple) else got or "")
        except Exception: pb = ""
    n = S("DOCTOR_EDITS_MAX", int)
    system = (f"You are the script doctor. Read the finished script once and offer at most {n} edits. An edit may only REPLACE the words of ONE line: never add a number, "
              "a source or a name the script does not hold, never lengthen a line by more than a quarter, never touch the first two spoken lines. "
              "Name each edit's TYPE, the one name of the list that says what it mends: logic_hole (the logic does not hold), slow_beat (a beat that drags), unpaid_setup "
              "(a question opened and never answered), unsourced_claim (a claim with no source); \"other\" when none fits. Return JSON only: "
              '{"edits": [{"line": <n>, "old": "<the line exactly>", "new": "<the line>", "why": "<one reason>", "type": "<' + "|".join(NOTE_TYPES + ("other",)) + '>", "drive": "<the viewer feeling it serves>"}]}\n\nPLAYBOOK:\n' + pb[:6000])
    body = "\n".join(f"{i + 1}: {l}" for i, l in enumerate(str(script).split("\n")))
    out = M.ask("doctor", system, "SCRIPT (numbered lines):\n" + body[:60000], episode=ep, fake_key="doctor", max_tokens=3000, temperature=0.3)
    ed = out.get("edits") if isinstance(out, dict) else None
    got = Edits(e for e in (ed or []) if isinstance(e, dict)); got.readable = isinstance(ed, list)
    return got

def _notes(ep, edits):
    """v12 B8b step 4: ONE call after the doctor's reply - also when it holds no edit (a doctored script with no note is counted) - inside its own fail-open guard:
    a log that fails never stops a script. The note is the edit's `why`; its type is the edit's `type` (a type the list does not hold is stored "other")."""
    try:
        from whatifs.org import learning as LRN
        from whatifs import models as M
        LRN.notes(str(ep), [{"type": e.get("type"), "note": e.get("why"), "beat": e.get("line")} for e in edits], M.route("doctor")[0])
    except Exception as e: log(f"script doctor: its notes were not logged ({scrub(e)[:120]})", "WARN")

def apply(script, edits):
    """-> (new script, taken, refused as [(line, reason)]): at most DOCTOR_EDITS_MAX; refused when `old` is not the line exactly, K1, a line grown over DOCTOR_GROW_MAX_PCT, or one of the first two spoken lines."""
    lines = str(script).split("\n"); protect = set(_spoken(lines)[:2]); taken, refused = [], []
    for e in (edits or [])[:max(0, S("DOCTOR_EDITS_MAX", int))]:
        try: n = int(e.get("line")); old = str(e.get("old")); new = str(e.get("new"))
        except (TypeError, ValueError): refused.append((e.get("line") if isinstance(e, dict) else None, "the edit is not well formed")); continue
        if not 1 <= n <= len(lines) or lines[n - 1] != old: refused.append((n, "old is not that line exactly")); continue
        if n - 1 in protect: refused.append((n, "one of the first two spoken lines is never the doctor's")); continue
        if _new_facts(new, script): refused.append((n, "it adds a number, a number word or a name the script does not hold")); continue
        if len(new) > len(old) * (1 + S("DOCTOR_GROW_MAX_PCT", int) / 100.0): refused.append((n, "it grows the line by more than the limit")); continue
        if new == old: refused.append((n, "no change")); continue
        lines[n - 1] = new; taken.append(n)
    return "\n".join(lines), taken, refused

def _pair(a, b, ep):
    from whatifs.org import exam as EX
    card = EX.CARDS[CARD]; return card["ask"](a, b, ep, card["judge"])          # the examined card's own judge (RULINGS_U3l 1): the exam that opens the gate examined this pair judge

def judge(original, doctored, ids=("", "")):
    """-> (won, why). The checks the original passed (code only) must still pass; then two blind calls, both orders, each naming "original" or "doctored"."""
    if not _checks(doctored) <= _checks(original): return False, "the doctored script fails a check the original passed"
    if not _kept(original, doctored): return False, "the doctored script drops a speaker label or adds a show-tag problem"
    s1 = _pair(original, doctored, ids[0]); s2 = _pair(doctored, original, ids[1])
    if s1 not in ("first", "second") or s2 not in ("first", "second"): raise RuntimeError("the pair judge gave no answer")          # RULINGS_U3ab NR1: mute is no verdict
    a_then_b = {"first": "original", "second": "doctored"}.get(s1, "none"); b_then_a = {"first": "doctored", "second": "original"}.get(s2, "none")
    won = a_then_b == "doctored" and b_then_a == "doctored"
    return won, f"{a_then_b} / {b_then_a}"

def open_gate(now=None):
    """Closed after DOCTOR_WINDOW rows of the PRESENT line with fewer than DOCTOR_MIN_WINS wins; closed while the pair judge cannot see (its exam card not passed)."""
    now = now or now_utc(); line = _line_now(now); rows = [r for r in _rows() if not _errored(r)]          # RULINGS_U3ab NR1: an error is no loss
    mine = [r for r in rows if _in_line(r, line)][-S("DOCTOR_WINDOW", int):]
    if len(mine) >= S("DOCTOR_WINDOW", int) and sum(1 for r in mine if _won(r)) < S("DOCTOR_MIN_WINS", int): return False
    from whatifs.org import exam as EX
    return bool(EX.passes(CARD, now))

def _cost(ids):
    try: return round(sum(float(r.get("inr") or 0) for r in store().rows("Cost_Log") if r.get("episode_id") in ids), 2)
    except Exception: return 0.0

def run(script, ep="", playbook="", now=None):
    """The one function a call site calls: the doctored script only when it won; on any failure the ORIGINAL script goes on (it never holds a video)."""
    try:
        from whatifs.org import finance as FIN
        now = now or now_utc(); sid = ident(script, ep)
        if not due(sid, now): return script
        base = 3 * sum(1 for r in _rows() if str(r.get("ts", ""))[:10] == now.strftime("%Y-%m-%d"))
        ids = [FIN.wide_id("doctor", now, base + k) for k in range(3)]
        def job():
            offered, taken, refused, won, out, err = 0, [], [], False, script, ""
            try:
                edits = read(script, playbook, ids[0]); offered = len(edits)
                if getattr(edits, "readable", True): _notes(ep, edits)      # FX-E (MG-E SF 4): an unreadable reply files no "none" row (it would push the note-rate exam toward a false "held")
                else: log(f"doctor: the reply for {ep} held no edits list - not counted as a clean script", "WARN", ep)
                new, taken, refused = apply(script, edits)
                if taken:
                    won, _why = judge(script, new, (ids[1], ids[2]))
                    if won: out = new
            except Exception as e:
                err = "error: " + type(e).__name__; raise
            finally:
                store().append(TAB, [{"id": sid, "episode": str(ep), "line": _line_now(now), "edits_offered": offered, "edits_taken": len(taken),
                                      "refused": json.dumps(list(refused) + ([[None, err]] if err else [])), "won": "TRUE" if won else "FALSE", "cost_inr": _cost(set(ids)), "ts": iso()}])
            return out
        status, res = FIN.wide_run("doctor", S("DOCTOR_EST_INR", float), job, now)
        return res if status == "ran" and isinstance(res, str) and res else script
    except Exception as e: log(f"script doctor: failed open - the original script goes on ({scrub(e)[:120]})", "WARN"); return script
