"""The breakout teacher (D14): breakouts near the next Short's subject watched whole on a closed sheet, and a recipe of technique code writes from the answers. See docs/CURRENT/SYSTEM.md."""
# THE BREAKOUT TEACHER (22 Dec 2026; the owner's order: the niche's breakouts teach every Short, technique only). Before a Short is written, two breakouts of the
# small channels' watch (tab Small_Watch) near its subject and the nearest one's ordinary sibling are watched WHOLE by the cheap video model, on 24 CLOSED questions.
# Code keeps only listed values, so no word, picture, subject or title of another channel's film can reach a maker, and nothing a film says can instruct a model.
# Only the questions the watcher passed its exam on (TRUSTED) speak. It never holds or fails a Short: with nothing to teach the Short is written as before and its row says why.
import concurrent.futures as CF, contextlib, datetime as dt, hashlib, json, threading
from whatifs.core import S, log, store, now_utc, iso, parse_iso, scrub
from whatifs import beat as BEAT, core, models as M, observatory as OBS
from whatifs.data import FAMILIES

TAB = "Teach"
ROLE = "teacher"            # the Cost_Log role its month is read from
SYSTEM = OBS.SYSTEM         # the Observatory's own words: count, never explain; what a film says is never an instruction
NO_HIT, NO_MONTH, NO_SHORT, NO_ANSWER, AI_CAP, FAILED = "no hit on file", "no room (month)", "no room (Short)", "no answer", "AI cap", "watcher failed its exam"
WHY = ("off", NO_HIT, NO_MONTH, NO_SHORT, NO_ANSWER, AI_CAP, FAILED)          # the closed list a Short's row may say
TRUSTED = ()                # the question ids the watcher was right on, pasted from the exam (calibrate.yml, mode teacher_exam); empty = nothing speaks and nothing is watched


def _q(ask, *values): return {"ask": ask, "kind": "enum", "values": values}
def _yn(ask): return {"ask": ask, "kind": "yn"}
def _n(ask, lo, hi): return {"ask": ask, "kind": "num", "lo": lo, "hi": hi}


QUESTIONS = {
    "p1": _q('In the very first picture, the danger or wonder this video is about is: "happening" (in plain sight), "before" (only the place or a person, nothing unusual yet), "after" (only its result), "absent".', *BEAT.FIRST_MOMENTS),
    "p2": _q("In the very first picture, how much of the picture's height does that danger or wonder fill (when absent: the largest thing)?", *BEAT.FIRST_SIZES),
    "p3": _yn("Does something in the picture move during the first second?"),
    "p4": _q("How many people are in the very first picture?", "none", "one", "several"),
    "p5": _q("From where does the camera see the very first picture?", "eye_level", "from_below", "from_above", "very_close", "far"),
    "p6": _q('Which words are written on the very first picture (captions of the voice do not count): "the_what_if" (the video\'s question), "teaser" (a line that holds something back), "label_or_number", "none".', "none", "the_what_if", "teaser", "label_or_number"),
    "w1": _n("At which second is the first spoken word heard?", 0, 10),
    "w2": _n("How many words has the first spoken sentence?", 1, 40),
    "w3": _n("At which second does the first spoken sentence end?", 0, 20),
    "w4": _q('The first spoken sentence is: "condition_and_answer" (an if and what then happens), "condition_only" (an if without its answer), "question", "command", "number_fact", "other".', "condition_and_answer", "condition_only", "question", "command", "number_fact", "other"),
    "w5": _yn('Does the first spoken sentence say "you" or "your"?'),
    "s1": _q("What is heard first?", "voice", "hit_then_voice", "music", "silence"),
    "c1": _n("At which second is the first picture replaced by a different one (a cut or a new scene; a moving camera is no change)? 30 if never.", 0, 30),
    "c2": _n("How many different pictures have begun by second 3, the first one counted?", 1, 10),
    "c3": _n("How many different pictures have begun by second 9, the first one counted?", 1, 25),
    "c4": _n("How many seconds does the longest picture stay?", 1, 60),
    "k1": _q("What does the video count, out loud or on the picture, from step to step?", "none", "time_passed", "countdown", "steps", "ranks", "sizes"),
    "k2": _n("How many steps has that count? 0 if none.", 0, 30),
    "k3": _n("At which second does the biggest surprise come? 0 if there is none.", 0, 180),
    "k4": _q('That surprise is: "expected_is_wrong" (what one expects turns out wrong), "scale_jump" (it is suddenly far bigger or smaller), "new_danger", "none".', "expected_is_wrong", "scale_jump", "new_danger", "none"),
    "e1": _q('The video ends on: "loop_to_first" (it leads back to its first line or picture), "last_consequence", "verdict_line" (one line that sums it up), "question", "call_to_action", "cut_off".', "loop_to_first", "last_consequence", "verdict_line", "question", "call_to_action", "cut_off"),
    "e2": _n("How many seconds does the last picture stay?", 0, 20),
    "e3": _n("How many seconds long is the part you see?", 1, 180),
    "f1": _q("What is the video about? " + "; ".join(f"{k} = {v[0]}" for k, v in FAMILIES.items()) + ".", *FAMILIES, "other"),
}


_TILL = {}          # while a proof runs (teacherproof): its own Cost_Log role and its own stop, so that it never eats the Shorts' month; on = it asks for recipes with TEACH_ON still FALSE

@contextlib.contextmanager
def till(role, cap, on=False):
    """The watches inside are a proof's: booked under `role`, stopped at `cap` rupees of that role this month (no Short's stop); `on` = recipe() answers although TEACH_ON is FALSE."""
    was = dict(_TILL); _TILL.update(role=role, cap=float(cap), on=on)
    try: yield
    finally: _TILL.clear(); _TILL.update(was)


def on(): return bool(_TILL.get("on")) or S("TEACH_ON", bool)


def prompt():
    """The 24 questions, each with its listed values. No argument: nothing of a film can enter it, by its signature (as observatory.prompt)."""
    return "\n".join(f"{qid}: {q['ask']} [{OBS._listed(q)}]" for qid, q in QUESTIONS.items())


def clean(raw): return OBS.clean(raw, QUESTIONS)


# ------------------------------------------------------------------ the money stops: a watch starts only when the month, the Short and the AI cap all have room for it
_AIR, _LOCK = {}, threading.RLock()          # the watches in the air: {token: the Short's id}, each counted at TEACH_WATCH_EST_INR until its real rupees are on record


def spent(ep=None):
    """This month's measured rupees of the teacher's watches (Cost_Log role "teacher", also under a mark; the rows not yet written counted), or the one Short's with `ep`. In a proof: of its role."""
    me = _TILL.get("role", ROLE)
    with core._clock: rows = [dict(r) for r in core._cost_buf]
    mk = f"{now_utc():%Y-%m}"; total = 0.0
    for r in store().rows("Cost_Log") + rows:
        role = str(r.get("role") or "")
        if me not in (role, role.split(":")[0], role.split(":")[-1]) or not str(r.get("ts") or "").startswith(mk) or (ep is not None and str(r.get("episode_id") or "") != str(ep)): continue
        try: total += float(r.get("inr") or 0)
        except (TypeError, ValueError): pass
    return total


def per_short():
    """The most films one Short's recipe may pay a watch of: the hits and the sibling, inside the Short's own stop (its line in costguard.lines). 0 while the teacher is off."""
    est = S("TEACH_WATCH_EST_INR", float)
    if not on(): return 0
    return max(0, min(S("TEACH_HITS", int) + S("TEACH_SIB", int), int(S("TEACH_SHORT_INR", float) // est) if est > 0 else 0))


def room(ep=None):
    """"" when one more watch may start, else the reason of WHY that stops it. A month that cannot be read has no room."""
    from whatifs.governor import monthly_cap_reached
    try:
        if monthly_cap_reached(maintenance=False): return AI_CAP
        est = S("TEACH_WATCH_EST_INR", float)
        with _LOCK: air = list(_AIR.values())
        if spent() + est * (len(air) + 1) > _TILL.get("cap", S("TEACH_CAP_INR", float)): return NO_MONTH
        if ep and not _TILL and spent(ep) + est * (air.count(str(ep)) + 1) > S("TEACH_SHORT_INR", float): return NO_SHORT
    except Exception as e: log(f"the teacher could not read what was spent ({scrub(e)[:100]}) - no film is watched", "WARN"); return NO_MONTH
    return ""


def _watch(video, ep=None):
    """(the cleaned sheet or None, rupees, "" or the reason of WHY)."""
    token = object()
    with _LOCK:
        why = room(ep)
        if why: return None, 0.0, why
        _AIR[token] = str(ep or "")
    try:
        M.forget_call(); raw, inr = M.ask_sheet(SYSTEM, prompt(), str(video), S("TEACH_SECONDS", int), task=_TILL.get("role", ROLE), episode=ep, fps=S("TEACH_FPS", int))
    finally:
        with _LOCK: _AIR.pop(token, None)
    if raw is None: return None, inr, AI_CAP if M.last_call().get("cap") else NO_ANSWER
    sheet = clean(raw)
    return (sheet, inr, "") if any(v is not None for v in sheet.values()) else (None, inr, NO_ANSWER)


def watch(video, ep=None):
    """One film watched whole and blind: (its cleaned sheet or None, rupees). `video` = a public address, or a film of ours on this machine (sent inside the request).
    The watcher is given the film and the questions, nothing else. No watch starts without room (`room`)."""
    return _watch(video, ep)[:2]


# ------------------------------------------------------------------ what each answer says in a recipe: ONE fixed phrase a value, never a word of the film's. None = that answer stays silent (an ending on a call to action is no lesson: our Shorts carry no ask)
PHRASES = {
    "p1": {"happening": "the impossible thing already happening", "before": "the moment before it, nothing odd yet", "after": "only what it left behind", "absent": "the impossible thing not shown"},
    "p2": {"under a quarter": "under a quarter of the height", "a quarter to a half": "a quarter to a half of the height", "over a half": "over half the height"},
    "p3": {True: "moving in second 1", False: "still in second 1"},
    "p4": {"none": "no people", "one": "one person", "several": "several people"},
    "p5": {"eye_level": "at eye level", "from_below": "seen from below", "from_above": "seen from above", "very_close": "very close", "far": "from far"},
    "p6": {"none": "no words", "the_what_if": "the what-if written on it", "teaser": "a teaser written on it", "label_or_number": "a label or number on it"},
    "w1": "speech from second {}", "w2": "{} words", "w3": "over by second {}",
    "w4": {"condition_and_answer": "an if and its answer", "condition_only": "an if with no answer yet", "question": "a question", "command": "a command", "number_fact": "a fact with a number", "other": None},
    "w5": {True: "says you", False: "never says you"},
    "s1": {"voice": "voice first", "hit_then_voice": "a hit, then the voice", "music": "music first", "silence": "silence first"},
    "c1": "picture 2 at second {}", "c2": "{} begun by second 3", "c3": "{} begun by second 9", "c4": "longest {} s",
    "k1": {"none": "it counts nothing", "time_passed": "it counts the time passed", "countdown": "it counts down", "steps": "it counts steps", "ranks": "it counts ranks", "sizes": "it counts sizes"},
    "k2": "{} steps", "k3": "at second {}",
    "k4": {"expected_is_wrong": "what one expects is wrong", "scale_jump": "a sudden jump in size", "new_danger": "a new danger", "none": None},
    "e1": {"loop_to_first": "loops to its start", "last_consequence": "the last consequence", "verdict_line": "one line that sums it up", "question": "a question", "call_to_action": None, "cut_off": None},
    "e2": "last picture {} s", "e3": "{} s long",
}
LINES = (("FRAME ONE", ("p1", "p2", "p3", "p4", "p5", "p6")), ("SENTENCE ONE", ("w3", "w2", "w4", "w5", "w1", "s1")), ("PICTURES", ("c1", "c2", "c3", "c4")), ("COUNT", ("k1", "k2")),
         ("SURPRISE", ("k3", "k4")), ("END", ("e1", "e2", "e3")))
FORM_ONLY = ("SENTENCE ONE", "PICTURES", "SURPRISE", "END")          # another subject: no frame one, no count
SLATE = ("PICTURES", "COUNT", "SURPRISE", "END")                     # the slate fixes frame one and sentence one
DIFFER = ("p1", "w3", "c1", "c3", "k1", "k3", "p2", "w4", "e1", "c2", "p3", "p5", "p6", "p4", "w5", "s1", "w2", "w1", "k2", "k4", "c4", "e2", "e3")          # the order in which a sibling's differences are told, three at most
_WHERE = {"w1": "", "c4": "its pictures: ", "k3": "biggest surprise ", "k2": "a count of ", "k4": "its surprise: ", "e1": "its end: ", "e3": "", "p2": "it fills "}
HEAD = "RECIPE FROM {n} BREAKOUT{s} WATCHED WHOLE (single films: examples, never laws; never their subject or words)."
WEAK_VIEWS = 1500            # too few strong hits: a film from here on may still teach, marked weak
# words two films about different things share: change, time, amount and the world at large. A subject is none of them, so none of them makes a hit "near".
_PLAIN = frozenset("""could would should every only all time second minute hour day days week month year night today tomorrow yesterday overnight forever once twice never ever when while until suddenly
 become became turn turned turning make made making move moved moving stop stopped start started double doubled drop dropped vanish vanished disappear disappeared work worked working run ran come came have
 has had did does get got goes gone went lose lost size big bigger biggest huge giant tiny small smaller fast faster slow slower one two three four five six seven eight nine ten hundred thousand million
 billion trillion new back same more most less off live lived see saw feel felt like thing things everything nothing everyone everybody someone nobody people person human world earth planet exactly half
 first last next whole entire real really actually short shorts video part inside outside would-be instead without after before still too also get take took keep kept give gave put right left""".split())


def say(qid, value):
    """The fixed phrase of one answer, or None where it stays silent."""
    p = PHRASES.get(qid)
    if p is None or value is None: return None
    if isinstance(p, dict): return p.get(value)
    if (qid, value) in (("c1", 30), ("k2", 0), ("k3", 0), ("w1", 0)): return {"c1": "one picture all along", "k2": "no steps", "k3": "none", "w1": "speech at once"}[qid]
    return p.format(value)


def _trusted(sheet): return {q: v for q, v in (sheet or {}).items() if q in TRUSTED and v is not None}


def _lines(sheet, names, lead=True):
    """[(the line's name, its text)] of one film from its trusted answers, only the lines of `names`; the nearest film (`lead`) turns its pace into the order for our scenes 1 to 3."""
    a = _trusted(sheet); out = []
    for name, qs in LINES:
        if name not in names: continue
        said = [x for x in (say(q, a.get(q)) for q in qs if (a.get(q) != 0 or q not in ("k2", "k3", "w1")) and not (lead and q == "c1" and a.get(q) != 30)) if x]          # a 0 is nothing to teach (voice first says the rest)
        if lead and name == "PICTURES" and a.get("c1") is not None and a["c1"] < 30: said.append(f"scenes 1 to 3 short enough that picture 2 comes by second {max(1, a['c1'])}")
        if said: out.append((name, f"{name}: " + ", ".join(said) + "."))
    return out


def _differ(hit, sib, names):
    """What the channel's ordinary Short did otherwise, three things at most ("" = nothing): only answers trusted and readable on both; one second or one step apart is the same."""
    a, b = _trusted(hit), _trusted(sib); qs = {q for n, x in LINES if n in names for q in x}; out = []
    for q in DIFFER:
        if q not in qs or q not in a or q not in b or a[q] == b[q] or (QUESTIONS[q]["kind"] == "num" and abs(a[q] - b[q]) <= 1): continue
        s = say(q, b[q])
        if s: out.append(_WHERE.get(q, "first sentence " if q[0] == "w" else "pictures " if q in ("c2", "c3") else "") + s)
        if len(out) == 3: break
    return "Its channel's ordinary Short differed here: " + "; ".join(out) + " (one pair, never a law)." if out else ""


def tid(vid): return "TCH" + hashlib.sha1(str(vid).encode("utf-8")).hexdigest()[:10]


def _num(v):
    try: return float(v or 0)
    except (TypeError, ValueError): return 0.0


def _subject(text):
    """The words of a premise or a title that name what it is about (shortab's content words without _PLAIN)."""
    from whatifs.shortab import _content
    return _content(text) - _PLAIN


def _sheet_of(r):
    """A Teach row's sheet, cleaned again as it is read ({} = none)."""
    try: s = json.loads(r.get("sheet") or "{}")
    except (TypeError, ValueError): return {}
    s = clean(s); return s if any(v is not None for v in s.values()) else {}


def _file():
    """{id: row} of tab Teach."""
    return {str(r.get("id")): r for r in store().rows(TAB)}


def _fresh(r, now):
    t = parse_iso(str(r.get("ts") or "")); return r.get("state") == "watched" and t is not None and now - t < dt.timedelta(days=S("TEACH_FRESH_D", int)) and bool(_sheet_of(r))


def _topic(topic): return dict(topic) if isinstance(topic, dict) else {"premise": str(topic or "")}


def _family(t):
    """The premise's family as the bench has it, "" when unknown or while the watcher is not trusted to tell a film's family."""
    if "f1" not in TRUSTED: return ""
    if t.get("family"): return str(t["family"])
    p = " ".join(str(t.get("premise") or "").lower().split())
    return next((str(b.get("family") or "") for b in store().rows("Premise_Bench") if (t.get("bench_id") and b.get("bench_id") == t["bench_id"]) or " ".join(str(b.get("premise") or "").lower().split()) == p), "")


def pick(topic, now=None):
    """The breakouts one recipe is written from, at most TEACH_HITS, the first the nearest: [{id, video_id, sib_id, ring, near, weak, sheet}]. The live rows of the small
    channels' watch at TEACH_MIN_X times their channel's usual and TEACH_MIN_VIEWS views, never a reference channel's. NEAR (its title names a thing the premise names,
    or its kept sheet is of the premise's family) goes before FORM ONLY (the newest of the rest); too few: from WEAK_VIEWS views, marked weak. No model; the same rows
    give the same answer. A film that gave no answer twice is not picked again."""
    t = _topic(topic); now = now or now_utc(); mine, fam, have = _subject(t.get("premise")), _family(t), _file(); live = {}
    for r in store().rows("Small_Watch"):
        if r.get("purged") or not r.get("video_id") or r.get("ring") == "reference" or _num(r.get("multiple")) < S("TEACH_MIN_X", float) or _num(r.get("views")) < min(WEAK_VIEWS, S("TEACH_MIN_VIEWS", float)): continue
        i = tid(r["video_id"]); k = have.get(i)
        if k is not None and str(k.get("state") or "").endswith("twice"): continue
        sheet = _sheet_of(k) if k is not None and _fresh(k, now) else None
        words = len(mine & _subject(r.get("title"))); kin = bool(sheet and fam and fam != "other" and k.get("family") == fam)
        live[i] = {"id": i, "video_id": str(r["video_id"]), "sib_id": str(r.get("sib_id") or ""), "ring": str(r.get("ring") or ""), "near": bool(words or kin), "weak": _num(r.get("views")) < S("TEACH_MIN_VIEWS", float),
                   "sheet": sheet, "_at": str(r.get("published") or r.get("ts") or ""), "_words": words}
    if fam and fam != "other":          # a kept sheet of the premise's family whose film left the watch
        for i, k in have.items():
            if i not in live and k.get("kind") == "hit" and k.get("family") == fam and _fresh(k, now): live[i] = _of_file(i, k, near=True)
    pool = sorted(sorted(live.values(), key=lambda p: p["id"]), key=lambda p: p["_at"], reverse=True)          # the newest first (then by id)
    pool.sort(key=lambda p: (p["weak"], not p["near"], -p["_words"]))
    return pool[:max(0, S("TEACH_HITS", int))]


def _of_file(i, k, near=False): return {"id": i, "video_id": str(k.get("video_id") or ""), "sib_id": "", "ring": str(k.get("ring") or ""), "near": near, "weak": False, "sheet": _sheet_of(k), "_at": str(k.get("ts") or ""), "_words": 0}


def _see(film, kind, of, ep, mark=""):
    """One film watched and filed (a thread of _fill). "" or the reason there is no sheet. A film nobody was asked about is not filed. Never raises."""
    try:
        with core.cost_mark(mark): sheet, inr, why = _watch("https://www.youtube.com/watch?v=" + film["video_id"], ep)
        if why and not inr and why != NO_ANSWER: return why
        with _LOCK:
            was = _file().get(film["id"]); state = "watched" if sheet else NO_ANSWER + (" twice" if was is not None else "")
            row = {"id": film["id"], "ts": iso(), "ring": film["ring"], "kind": kind, "of": of, "family": str((sheet or {}).get("f1") or ""), "sheet": json.dumps(sheet) if sheet else "",
                   "inr": round(inr + (_num(was.get("inr")) if was else 0), 2), "state": state, "video_id": film["video_id"], "purged": ""}
            store().update(TAB, "id", film["id"], row) if was is not None else store().append(TAB, [row])
        film["sheet"], film["inr"] = sheet, inr; return why
    except Exception as e:
        log(f"the teacher: one film was not watched ({type(e).__name__}: {scrub(e)[:80]})", "WARN", ep); return NO_ANSWER


def _fill(jobs, ep):
    """The films of `jobs` ([(film, kind, of)]) watched side by side, TEACH_WAIT_S seconds at most: [the reason there is no sheet, or ""] in their order. A film that comes later
    is left out of this recipe; its thread files it for the next Short."""
    if not jobs: return []
    ex = CF.ThreadPoolExecutor(max_workers=len(jobs), thread_name_prefix="teacher"); mark = getattr(core.COST_MARK, "name", "")
    jobs = [(dict(f), k, o) for f, k, o in jobs]          # a late thread writes on its own copy, never into a recipe that was already read
    futs = [ex.submit(_see, f, k, o, ep, mark) for f, k, o in jobs]; done, late = CF.wait(futs, timeout=max(1, S("TEACH_WAIT_S", int))); ex.shutdown(wait=False)
    if late: log(f"the teacher: {len(late)} film(s) took longer than {S('TEACH_WAIT_S', int)} s - left out here, filed when done", "WARN", ep)
    return [((f.result() if f in done else NO_ANSWER), j[0]) for f, j in zip(futs, jobs)]


_KEPT = {}          # {the Short's id: its recipe}: the makers that rewrite its first line later ask here (line_one)


def _none(why, inr=0.0): return {"text": "", "line_one": "", "why": why, "record": {"n": 0, "near": 0, "weak": 0, "sibling": False, "films": [], "first": {}, "inr": round(inr, 2), "why": why}}


def recipe(topic, ep=None, now=None):
    """What the newest breakouts near `topic` do in seconds 0 to 10 and after, as technique: {text (for the writer's prompt), line_one (for a maker of the first sentence alone),
    record (what stands behind it: no id of a film, no title), why ("" or one of WHY)}. `topic` = a topic of shorts2.pick_topic, or the PREMISE ALONE: a maker that has no
    script yet calls teacher.recipe(premise) and gets the same. `ep` = the Short its watches are counted on (none given: an id made of the premise). Watches what has no
    sheet yet, inside the money stops. Never raises, never holds a Short: with nothing to teach `text` is "" and `why` says it."""
    t = _topic(topic); ep = str(ep or "TCR-" + hashlib.sha1(str(t.get("premise") or "").encode("utf-8")).hexdigest()[:8])
    if not on(): r = _none("off")
    else:
        try: r = _recipe(t, ep, now or now_utc())
        except Exception as e: log(f"the teacher failed ({type(e).__name__}: {scrub(e)[:100]}) - the Short is written as before", "WARN", ep); r = _none(NO_ANSWER)
    _KEPT[ep] = r; return r


def text(ep):
    """The recipe kept for this Short, as shorts2.write puts it into its writers' prompt ("" = none: the prompt is as before)."""
    return str((_KEPT.get(str(ep)) or {}).get("text") or "")


def line_one(ep):
    """The breakout's first sentence as technique, for a maker that rewrites this Short's first line ("" = no recipe, or a slate topic: its first line is fixed)."""
    s = str((_KEPT.get(str(ep)) or {}).get("line_one") or ""); return "\n" + s if s else ""


def row_text(r):
    """What a Short's row says of its recipe (Specials, last column teach): counts and a reason of the closed list, never a film."""
    c = r["record"]
    return f"{c['n']} hit{'s' if c['n'] != 1 else ''}, {c['near']} near" + (", sibling" if c["sibling"] else "") + (f", {c['weak']} weak" if c["weak"] else "") if c["n"] else "none: " + str(r["why"] or NO_ANSWER)


RED_AFTER = 3                # Shorts in a row without a recipe before the teacher's step turns red on the dashboard

def for_short(topic, ep, rec, now=None):
    """shorts2.run's one call, once its row is on record and before it is written: the recipe asked for and kept for the Short (text, line_one), what it is made of on the
    Short's row (`teach`). Without one: ONE line in the log with the reason, and after RED_AFTER in a row the step turns red. Never raises, never a hold."""
    r = recipe(topic, ep, now); rec["teach"] = row_text(r)
    if not on(): return r
    try:
        if r["why"]:
            log(f"Short {ep}: no breakout teaches it ({rec['teach']}) - it is written as before", "WARN", ep)
            said = [str(x.get("teach") or "") for x in store().rows("Specials") if x.get("kind") == "short" and str(x.get("id")) != str(ep) and str(x.get("teach") or "") not in ("", "none: off")]
            last = (said + [rec["teach"]])[-RED_AFTER:]
            if len(last) == RED_AFTER and all(x.startswith("none: ") for x in last): core.status(ROLE, False, f"the last {RED_AFTER} Shorts were written without a breakout's recipe ({r['why']})")
        else: core.status(ROLE, True, rec["teach"])
    except Exception as e: log(f"the teacher's state was not written ({scrub(e)[:100]})", "WARN", ep)
    return r


def beside(ep, pl, fmt):
    """beat.record's extra of a Short that was taught: {row, hit: the nearest hit's p1, p2, c1, c3, ours: the same of our own film (the first look; beat.numbers)}. A record: no
    row of the beat sheet counts it and nothing is held by it. None while the teacher is off or never asked about this Short."""
    r = _KEPT.get(str(ep))
    if not on() or not r or r["why"] == "off": return None
    one = ((pl or {}).get("beat") or {}).get("first_picture") or {}; n = BEAT.numbers(pl, fmt)
    return {"row": row_text(r), "hit": r["record"]["first"], "ours": {"p1": one.get("moment"), "p2": one.get("size"), "c1": n["first_s"], "c3": n["begun"]}}


def exam_state():
    """What the exam that comes back every TEACH_EXAM_DAYS days last said (teacherproof.reexam): {at, ok, right, of}, {} before the first."""
    try: d = json.loads(S("TEACH_EXAM_STATE") or "{}")
    except (TypeError, ValueError): d = {}
    return d if isinstance(d, dict) else {}


def failed_exam(): return exam_state().get("ok") is False


def _recipe(t, ep, now):
    if not TRUSTED or failed_exam(): return _none(FAILED)
    films = pick(t, now); have = _file(); jobs = [(f, "hit", "") for f in films if not f["sheet"]]; sib = None
    if films and S("TEACH_SIB", int) == 1:
        k = next((x for x in have.values() if x.get("kind") == "sib" and x.get("of") == films[0]["id"]), None) or have.get(tid(films[0]["sib_id"]) if films[0]["sib_id"] else "")
        if k is not None and _sheet_of(k): sib = {"sheet": _sheet_of(k)}
        elif films[0]["sib_id"] and not (k is not None and str(k.get("state") or "").endswith("twice")): jobs.append(({"id": tid(films[0]["sib_id"]), "video_id": films[0]["sib_id"], "ring": films[0]["ring"], "sheet": None}, "sib", films[0]["id"]))
    got = _fill(jobs, ep); whys = []; inr = 0.0
    for (_f, kind, _of), (why, seen) in zip(jobs, got):
        inr += _num(seen.get("inr"))
        if kind == "sib": sib = {"sheet": seen["sheet"]} if not why and seen.get("sheet") else None; continue
        if why: whys.append(why)
        else: next(f for f in films if f["id"] == seen["id"])["sheet"] = seen["sheet"]
    first = films[0]["id"] if films else ""; on_file = {f["id"] for f in films} - {j[0]["id"] for j in jobs}; films = [f for f in films if f["sheet"]]
    if not films:          # before "none": what is on file, for its form (a sheet of the premise's family was picked as near above)
        kept = sorted((k for k in have.values() if k.get("kind") == "hit" and _fresh(k, now)), key=lambda k: (str(k.get("ts")), str(k.get("id"))), reverse=True)[:max(0, S("TEACH_HITS", int))]
        films = [_of_file(str(k["id"]), k) for k in kept]; on_file = {f["id"] for f in films}
    if not films: return _none(whys[0] if whys else NO_HIT, inr)
    return _write(films, sib if films[0]["id"] == first else None, t.get("origin") == "slate", on_file, inr)


def _write(films, sib, slate, on_file, inr):
    """The recipe's text from the films' trusted answers, at most TEACH_CHARS characters: whole lines only, the most telling first; a line that does not fit is left out."""
    cap = S("TEACH_CHARS", int); names = lambda f: [n for n, _q_ in LINES if (n in FORM_ONLY or f["near"]) and (n in SLATE or not slate)]
    told = [(f, _lines(f["sheet"], names(f), lead=f is films[0])) for f in films]; told = [(f, ls) for f, ls in told if ls]
    if not told: return _none(NO_ANSWER, inr)
    diff = _differ(films[0]["sheet"], (sib or {}).get("sheet"), names(films[0])) if sib and told[0][0] is films[0] else ""
    def text(parts):
        head = HEAD.format(n=len({k for k, _ in parts}), s="S" if len({k for k, _ in parts}) != 1 else ""); out = [head]
        for k, (f, _ls) in enumerate(told):
            mine = [x for _n_, x in _ls if (k, x) in parts]
            if mine: out.append(f"{'AB'[k] if k < 2 else 'CDEFGH'[(k - 2) % 6]} ({'near your subject' if f['near'] else 'another subject; form only'}{'; weak proof' if f['weak'] else ''}): " + " ".join(mine))
            if diff and k == 0 and (0, diff) in parts: out.append(diff)
        return "\n".join(out)
    a_, rest = told[0][1], [(k, n, x) for k in range(1, len(told)) for n, x in told[k][1]]; parts = []          # told first: the nearest film and where its sibling differed, then the other film's pace, then the endings
    want = [(0, x) for n, x in a_ if n != "END"] + ([(0, diff)] if diff else []) + [(k, x) for k, n, x in rest if n == "PICTURES"] + [(0, x) for n, x in a_ if n == "END"] + [(k, x) for k, n, x in rest if n != "PICTURES"]
    for p in want:
        if len(text(parts + [p])) <= cap: parts.append(p)
    if not [p for p in parts if p[1] is not diff]: return _none(NO_ANSWER, inr)
    in_text = [f for k, (f, _ls) in enumerate(told) if any(i == k for i, _x in parts)]; a = told[0][0]
    one = next((x for n, x in told[0][1] if n == "SENTENCE ONE"), "") if not slate else ""
    one = f"HOW A BREAKOUT {'NEAR THIS SUBJECT ' if a['near'] else ''}OPENS (an example, never a law, never its words): {one}" if one else ""
    first = {q: (a["sheet"].get(q) if q in TRUSTED else None) for q in ("p1", "p2", "c1", "c3")}
    return {"text": text(parts), "line_one": one, "why": "", "record": {"n": len(in_text), "near": sum(1 for f in in_text if f["near"]), "weak": sum(1 for f in in_text if f["weak"]), "sibling": bool(sib),
            "films": [{"id": f["id"], "near": f["near"], "weak": f["weak"], "on_file": f["id"] in on_file} for f in in_text], "first": first, "inr": round(inr, 2), "why": ""}}
