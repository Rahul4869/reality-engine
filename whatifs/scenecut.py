"""THE UPRIGHT SCENE: a Short, an Instagram reel and a Facebook reel are one scene of a public film of our stage, drawn again by an upright camera, never cut out of the wide picture. See docs/CURRENT/SYSTEM.md."""
# Up to two scenes a public film (setting SCENE_SHORTS, 0 to 2, default 2; first posted 1 day after the film, second 3 days after). Its words, voices and sound are the film's own; at most one small story look picks two of the best three
# (booked in the film's own stop; code picks alone if it fails or money is short). The road of one scene, each step kept before the next: chosen (tab Stories, kind "scenecut") -> drawn (1080 x 1920, kept in Drive) -> sound + hook + captions -> Specials -> Publishing.
from __future__ import annotations
import copy, datetime as dt, json, os, re, shutil, statistics, subprocess

from whatifs.core import S, WORK, iso, log, now_utc, parse_iso, scrub, store
from whatifs import comicshots as CS, comicstage as CG, setfilm as SF, setplan as SPL, stagerows as SR, storyshort as ST

KIND = "scenecut"                      # its rows on tab Stories, one a long film (id = the film's): {"made": [its scenes], "now": the scene in the making, "plan": [queued picks], "no": why none can be cut of it}
FPS = SR.FPS
SIZE = (1080, 1920)
TOP, RIGHT, LOW = 180, 120, 390        # nothing the scene hangs on lies in these rows and this column: the apps' own buttons and words stand there
RUN_S = (20.0, 45.0)                   # a scene: a run of whole lines in one or two places, by the voices' clock
SHORT_S = (26.5, 59.0)                 # the whole Short: the door holds a story under 26 s (storyshort.HOLD_S) and over 59.5 s
TAIL_S = 2.5                           # it ends at most so long after the answer
WHATIF_PAUSE = 0.25                    # between the film's "What if ..." and the scene
FLASH_S = 1.0                          # brief moving flash of the strongest shot when it is not already shot 0
HOOK_S = 2.5                           # how long the opening hook stands on the first frames
SECOND_BY_S = 2.0                      # a second person or creature is in the picture by then
AGAIN_VIEWS = 1500                     # the first scene of a film passed: a second one may be cut early (lifetime.STEP_PASSED)
LEARN_MIN, LEARN_SIDE, FREE_EVERY = 6, 3, 4      # shown scene Shorts before the choice leans, Shorts a side a lean needs, every fourth pick stays free
TURN_N, TURN_MAX_S = 5, 32.0                     # five shown and none passed: the next five cut the other way, the consequence way at most so many seconds
FIRST_AFTER_D, SECOND_AFTER_D = 1, 3   # posting schedule after the long film goes public: first +1 day, second +3 days
NOT_PUBLIC = "its film is not public yet"
TRIES = 3                              # so many tries to draw and finish one scene
LOOK_ROLE, LOOK_TOKENS = "gem_flash", 400
STRONG = ("scared", "surprised", "angry", "laugh", "sad")
QUIET = (None, "", "idle", "talk", "listen", "sit", "stand_up")      # what is no deed
HOT_TONES = frozenset("shout panic urgent whisper sharp gasp scream tense cold shocked frantic yell".split())
EXPLAIN_TONES = frozenset("explain lecture neutral flat".split())
EXPLAIN_RX = re.compile(r"(?i)\b(because|that'?s why|that is why|the reason|this means|which means|in other words|to explain|you see,)\b")
BAN_RX = re.compile(r"(?i)\bwatch\s+the\s+full\s+(video|story|film)\b")

LOOK_SYS = (
    "You pick the best up to two standalone upright Shorts from three candidate scenes of a story film. "
    'Answer ONLY with JSON: {"picks": [{"index": 0, "hook": "AT MOST SIX WORDS", "title": "Short title"}]}. '
    "Rules: hook must be 2 to 6 punchy words a stranger understands immediately; never write 'watch the full video'; "
    "title must be distinct from the long film's title and under 80 chars."
)


def limit():
    """How many scene Shorts (0 to 2) may be cut per public long film, read from Sheet setting SCENE_SHORTS."""
    try: n = S("SCENE_SHORTS", int)
    except Exception: n = 2
    return max(0, min(2, n))

def on(): return S("SCENE_ON", bool) and limit() > 0

def learn_on():
    """Is the scene learning on (cell SCENE_LEARN_ON, shipped TRUE)? Off = the plain choice, the record still kept."""
    try: return bool(S("SCENE_LEARN_ON", bool))
    except Exception: return True

def mark(row):
    """(the id of its long film, which scene) of a scene Short, ("", "") for every other row: what its `turns` cell says, "story_scene_of=<id>;story_scene=<n>".
    The one reader is shown.scene_mark (branch desk/longposted-26dec); where that stands, it is asked."""
    from whatifs import shown as SHOWN
    if hasattr(SHOWN, "scene_mark"): return SHOWN.scene_mark(row)
    got = dict(p.split("=", 1) for p in str((row or {}).get("turns") or "").split(";") if "=" in p)
    return got.get("story_scene_of", "").strip(), got.get("story_scene", "").strip()

def scene_of(row): return mark(row)[0]

def long_of(row):
    """The video id of a scene Short's long film (its related video and its first comment lead there), "" = no scene, or the film is not on record."""
    lid = scene_of(row)
    return next((str(r.get("yt_id") or "") for r in store().rows("Specials") if str(r.get("id")) == lid), "") if lid else ""


# ------------------------------------------------------------------ the choice
def places(lines):
    """Which scene of the film each line is in, from 1: the lines in a row with one place are one scene."""
    out, n, last = [], 0, object()
    for l in lines:
        if l.get("place") != last: n, last = n + 1, l.get("place")
        out.append(n)
    return out

def times(voice):
    """{line: (the second its first word starts, the second its last word ends)} by the voices' real clock."""
    return {int(u["line"]): (float(u["words"][0]["s"]), float(u["words"][-1]["e"])) for u in voice["units"] if u.get("words")}

def _said(l): return str(l.get("say") or "").strip().rstrip("\"')]} ")

def _asks(l): return _said(l).endswith("?")

def what_if(lines, at):
    """The line in which the film says its "What if ...", else its first spoken line."""
    spoken = [k for k in range(len(lines)) if k in at]
    return next((k for k in spoken if re.match(r"\W*what if\b", _said(lines[k]), re.I)), spoken[0] if spoken else 0)

def moments(script):
    """The line numbers of the paper's big moments (field "moments": numbers, or {"line": number}), when the paper names them."""
    got = script.get("moments") or (script.get("paper") or {}).get("moments") or []
    out = [m.get("line") if isinstance(m, dict) else m for m in got] if isinstance(got, list) else []
    return {v for v in out if isinstance(v, int) and not isinstance(v, bool)}

def deeds(rows):
    """How much is done in these shots: every person's deed that is more than standing and talking."""
    return sum(a not in QUIET for r in rows for a in [p.get("action") for p in r.get("who") or []] + [b.get("action") for b in r.get("beats") or []])

def _people(r): return {p.get("person") for p in r.get("who") or [] if p.get("person")}

def strongest(rows, ks):
    """The shot that stands under the film's "What if ..." and on the cover: two in the picture first, nobody walking, a strong face, much done, near."""
    def rank(k):
        r = rows[k]; who = r.get("who") or []
        return (r.get("kind") == "scene" and bool(who), len(_people(r)) >= 2, not any(p.get("to_spot") for p in who), any(p.get("face") in STRONG for p in who) or any(b.get("face") in STRONG for b in r.get("beats") or []),
                deeds([r]), (r.get("camera") or {}).get("size") in ("waist", "face"), -k)
    return max(ks, key=rank)

def _spans(script, voice): return CS.spans(script["rows"], voice["clock"], FPS)

def _within(sp, a, b): return [k for k, (x, y) in enumerate(sp) if y > a and x < b and y > x]

def _answer(lines, i, j):
    """The question the run i..j holds with its answer at its end: a line that asks, answered by line j, or a thing planted in the run that line j pays. "" = none."""
    if _asks(lines[j - 1]) and not _asks(lines[j]): return _said(lines[j - 1])
    pay = str(lines[j].get("pay") or "").strip()
    return next((_said(lines[k]) for k in range(i, j) if pay and str(lines[k].get("plant") or "").strip() == pay), "")

def _is_explain(l):
    """True when a line is an explanation rather than a turn, threat or laugh."""
    if l.get("joke") or l.get("strike") or l.get("pay") or l.get("danger") or l.get("climax"): return False
    tone = str(l.get("tone") or "").strip().lower()
    return bool(l.get("fact") or tone in EXPLAIN_TONES or EXPLAIN_RX.search(_said(l)))

def _strong_start(l, line_rows):
    """True when line i starts on an impossible act or a threat a stranger understands without the film."""
    if _is_explain(l): return False
    tone = str(l.get("tone") or "").strip().lower(); face = str(l.get("face") or "").strip().lower()
    if l.get("strike") or l.get("danger") or l.get("hurt") or l.get("power") or l.get("moment") or l.get("felt") == "suspense": return True
    if face in STRONG or tone in HOT_TONES: return True
    return deeds(line_rows) > 0

def _good_end(lines, i, j, big):
    """True when line j stops on a turn or a laugh, and never on an explanation."""
    l = lines[j]
    if _is_explain(l): return False
    face = str(l.get("face") or "").strip().lower(); prev_face = str(lines[j - 1].get("face") or "").strip().lower()
    return bool(l.get("joke") or face == "laugh" or l.get("strike") or l.get("pay") or l.get("decides") or l.get("climax") or l.get("hurt") or _answer(lines, i, j) or j in big or (face in STRONG and face != prev_face))

def _line_tension(l, line_rows, is_push, is_big):
    """Tension score of one line from the paper's own marks (strike, face, tone, pushes, deeds, moments)."""
    tone = str(l.get("tone") or "").strip().lower(); face = str(l.get("face") or "").strip().lower()
    t = 0.0
    if l.get("strike"): t += 2.5
    if l.get("danger"): t += 2.5
    if l.get("hurt"): t += 2.0
    if l.get("climax") or l.get("moment") or l.get("decides"): t += 2.0
    if l.get("felt") == "suspense": t += 1.5
    if l.get("joke"): t += 1.5
    if l.get("pay"): t += 1.5
    if face in STRONG: t += 1.5
    if tone in HOT_TONES: t += 1.0
    if is_push: t += 1.0
    if is_big: t += 1.5
    if deeds(line_rows) > 0: t += 1.0
    return t

PRICE_EARLY_S = 5.0      # the price at once: a loss or a price in a candidate's first so many seconds breaks a tie

def price_early(lines, at, i):
    """True when a line that starts in the first 5 s of the run from line i carries a "loss" or "price", or says the word."""
    if i not in at: return False
    t0 = at[i][0]
    for k in range(i, len(lines)):
        if k not in at: continue
        if at[k][0] >= t0 + PRICE_EARLY_S: break
        l = lines[k]
        if l.get("loss") or l.get("price") or re.search(r"\b(loss|price)\b", _said(l), re.I): return True
    return False

DANGLE = frozenset("THE A AN ON IN AT TO OF AND OR BUT WITH FOR FROM INTO AS BY YOUR HIS HER MY OUR THEIR ITS THIS THAT ALREADY WHOLE".split())
WHATIF_LEAD_RX = re.compile(r"(?i)^\s*what\s+(if|happens\s+if|would\s+happen\s+if)\s+")
CLAUSE_SPLIT_RX = re.compile(r"[,;:!?]|\b(?:and|as|while|before|until|because)\b", re.I)

def _clean_hook(text, max_words=6):
    """Clean hook of at most max_words words; strips banned phrases and dangling tail stopwords."""
    s = BAN_RX.sub("", str(text or "")).strip()
    s = re.sub(r"[^A-Za-z0-9'?!\-\s]", " ", s)
    w = [x for x in s.split() if x][:max_words]
    while len(w) > 2 and w[-1].upper().rstrip("?!.") in DANGLE:
        w.pop()
    return " ".join(w).upper()

def _premise_hook(script, lines, i, j, w_idx):
    """A coherent <=6-word premise or danger hook, never a cut-off line of dialogue without its sense."""
    cands = []
    for raw in (script.get("title"), _said(lines[w_idx]) if 0 <= w_idx < len(lines) else ""):
        if not raw: continue
        core = WHATIF_LEAD_RX.sub("", str(raw).strip()).strip(" ?!.")
        core = re.sub(r"(?i)^(you|your)\s+(could|can|were|was|woke\s+up\s+and)\s+", "", core)
        core = " ".join(core.split())
        if core:
            if len(core.split()) <= 6: cands.append(core)      # a longer one is never shortened by code: words taken out of it leave no sense
    for k in (i, j):
        if 0 <= k < len(lines):
            for cl in CLAUSE_SPLIT_RX.split(_said(lines[k])):
                ws = [x for x in re.sub(r"[^A-Za-z0-9'\-\s]", " ", cl).split() if x]
                if 3 <= len(ws) <= 6 and ws[-1].upper() not in DANGLE:
                    cands.append(" ".join(ws))
    for raw in cands:
        h = _clean_hook(raw, 6)
        if 2 <= len(h.split()) <= 6:
            return h
    return _clean_hook(_said(lines[i]), 6) or "ONE IMPOSSIBLE MOMENT"

def _turn_end(lines, i, j, big):
    """True when line j ends on a genuine turn, payoff, climax, or laugh (stronger than a mid-scene strike)."""
    l = lines[j]; face = str(l.get("face") or "").strip().lower()
    return bool(j in big or l.get("joke") or face == "laugh" or l.get("pay") or l.get("climax") or l.get("decides") or _answer(lines, i, j))

def _clean_title(text, long_title="", fallback=""):
    """Clean Short title, distinct from the long film's title and free of banned phrases."""
    s = " ".join(BAN_RX.sub("", str(text or "")).split()).strip("\"' ")
    if not s or s.lower() == str(long_title or "").strip().lower():
        s = " ".join(BAN_RX.sub("", str(fallback or "")).split()).strip("\"' ")
    if not s or s.lower() == str(long_title or "").strip().lower():
        s = f"{' '.join(str(long_title or 'One moment').split())[:72]} (one moment)"
    return (s[0].upper() + s[1:])[:90]

def _kind_of(script):
    """The film's kind in plain words: whatifs/topickinds.py when it exists (another job builds it), else the paper's own word, else "not known"."""
    try:
        from whatifs import topickinds as TK      # not built yet: a missing module changes nothing
        got = TK.kind_of(script) if hasattr(TK, "kind_of") else ""
        if got: return str(got)
    except Exception: pass
    return str(script.get("kind") or (script.get("paper") or {}).get("kind") or (script.get("paper") or {}).get("topic_kind") or "not known")

def scene_about(script, voice, c):
    """What this scene is, in plain words computed from the paper at its first line: how it opens ("consequence" its first picture already
    shows the trouble or its result, "deed" somebody acts, else "talk"), the first line's tone, seconds, how many people, place, whether it
    ends on an answer, a question or a turn, hook words, the film's kind, its place among the picks (rank, set by the picker)."""
    lines, rows = script["lines"], script["rows"]; by = {}
    for k, r in enumerate(rows): by.setdefault(int(r.get("line", k)), []).append(k)
    i, j = int(c["i"]), int(c["j"]); first = lines[i] if 0 <= i < len(lines) else {}
    first_rows = [rows[k] for k in by.get(i, ())]
    trouble = bool(first.get("strike") or first.get("danger") or first.get("hurt") or first.get("power") or first.get("moment") or first.get("climax") or first.get("felt") == "suspense"
                   or str(first.get("face") or "").strip().lower() in STRONG or str(first.get("tone") or "").strip().lower() in HOT_TONES
                   or any(p.get("face") in STRONG for r in first_rows for p in r.get("who") or [])
                   or any(b.get("face") in STRONG for r in first_rows for b in r.get("beats") or []))
    deed = deeds(first_rows) > 0
    people = set()
    for k in range(i, j + 1):
        for rk in by.get(k, ()): people |= _people(rows[rk])
    pl = list(c.get("places") or dict.fromkeys(str(lines[k].get("place") or "") for k in range(i, j + 1) if lines[k].get("place")))
    last = lines[j] if 0 <= j < len(lines) else {}
    ends = "question" if _asks(last) else "answer" if (_answer(lines, i, j) or last.get("pay") or last.get("decides") or last.get("climax")) else "turn"
    first_face = bool(any(p.get("face") in STRONG for r in first_rows for p in r.get("who") or [])
                      or any(b.get("face") in STRONG for r in first_rows for b in r.get("beats") or [])
                      or any((r.get("camera") or {}).get("size") in ("face", "eyes") for r in first_rows))
    try: at = times(voice)
    except Exception: at = {}
    tail = round(float(c["t1"]) - at[j][1], 3) if j in at and c.get("t1") is not None else 0.0
    sec = round(float(c.get("seconds") or 0), 2); hook = str(c.get("hook") or "")
    return {"opens": "consequence" if trouble else "deed" if deed else "talk",
            "first_tone": str(first.get("tone") or "").strip().lower(), "seconds": sec,
            "length": "short" if sec <= TURN_MAX_S else "long", "people": len(people),
            "place": pl[0] if pl else "", "places": pl, "ends": ends, "hook": hook, "hook_words": hook.split(),
            "kind": _kind_of(script), "rank": int(c.get("rank") or 0), "first_face": first_face, "first_deed": bool(deed),
            "tail_s": tail, "turned": str(c.get("turned") or ""), "lean": str(c.get("lean") or "free")}

def _dim(about, dim):
    if dim == "length": return str((about or {}).get("length") or ("short" if float((about or {}).get("seconds") or 0) <= TURN_MAX_S else "long"))
    return str((about or {}).get(dim) or "")

def lean_weights(history):
    """{(opening/length/ending, value): +1/-1}: from LEARN_MIN shown scene Shorts of ours on, a value whose Shorts' median views beat our
    own overall median gets +1, below it -1, each only with at least LEARN_SIDE Shorts on both sides. No other channel's numbers ever enter."""
    hs = [h for h in (history or []) if isinstance(h, dict) and isinstance(h.get("about"), dict) and h.get("views") is not None]
    if len(hs) < LEARN_MIN: return {}
    try: med = statistics.median([float(h["views"]) for h in hs])
    except Exception: return {}
    out = {}
    for dim in ("opens", "length", "ends"):
        for v in {_dim(h["about"], dim) for h in hs} - {""}:
            grp = [float(h["views"]) for h in hs if _dim(h["about"], dim) == v]
            if len(grp) < LEARN_SIDE or len(hs) - len(grp) < LEARN_SIDE: continue
            gm = statistics.median(grp)
            if gm > med: out[(dim, v)] = 1
            elif gm < med: out[(dim, v)] = -1
    return out

def _lean_tier(about, weights):
    """-3..3: the small bonus/malus of one scene's opening, length and ending together (0 = no lean)."""
    return sum(weights.get((d, _dim(about, d)), 0) for d in ("opens", "length", "ends")) if weights else 0

def _consequence_way(about):
    """The consequence way of cutting: opens on the trouble already there, at most TURN_MAX_S seconds, a face or a deed at its opening, ends on the answer."""
    return bool((about or {}).get("opens") == "consequence" and float((about or {}).get("seconds") or 0) <= TURN_MAX_S
                and ((about or {}).get("first_face") or (about or {}).get("first_deed")) and (about or {}).get("ends") == "answer")

def _other_way(about):
    """The opposite way: opens on a deed or talk (not the consequence), runs longer, ends on a question (not the answer)."""
    return bool((about or {}).get("opens") != "consequence" and float((about or {}).get("seconds") or 0) > TURN_MAX_S and (about or {}).get("ends") == "question")

def _way_ok(about, way): return _consequence_way(about) if way == "consequence" else _other_way(about)

def _turn_info(history):
    """The last TURN_N shown scene Shorts of ours with none passing AGAIN_VIEWS: (the way the next five are cut, their ids, when the last went out) or None.
    The opposite way when those five were already cut the consequence way."""
    hs = [h for h in (history or []) if isinstance(h, dict) and h.get("views") is not None]
    if len(hs) < TURN_N: return None
    last = hs[-TURN_N:]
    try:
        if any(float(h["views"]) >= AGAIN_VIEWS for h in last): return None
    except Exception: return None
    return {"way": "other" if all(_consequence_way(h.get("about") or {}) for h in last) else "consequence",
            "ids": [str(h.get("ep") or "") for h in last], "at": str(last[-1].get("at") or "")}

def _turned_count(way, since=""):
    """How many scene Shorts were already made the turned way since the five that turned it (their records say so)."""
    n = 0
    try: got = ST.rows(KIND)
    except Exception: return 0
    for r in got:
        try: d = json.loads(r.get("json") or "{}")
        except Exception: continue
        for m in (d.get("made") or []) if isinstance(d, dict) else []:
            ab = m.get("about") or {} if isinstance(m, dict) else {}
            if ab.get("turned") == way and (not since or str(m.get("at") or "") >= since): n += 1
    return n

def _say_turn(way, ids, now=None):
    """Say the turn once: one plain sentence in the log and as one row of the lesson book (whatifs/lessons.py, kind "lesson", its own id)."""
    sentence = ("Five shown scene Shorts passed none. Next five open on the consequence, last at most 32 seconds, face or deed first, ending on the answer." if way == "consequence"
                else "Five shown scene Shorts passed none. Next five open another way, run longer, and end on a question.")
    lid = f"LSN-scene-turn-{way}"; now = now or now_utc()
    try:
        from whatifs import lessons as LS
        have = next((l for rid, l in LS.load_lessons() if rid == lid), None)
        if have and set(ids) <= set(have.get("for") or []): return
        LS.save_lesson(lid, {"say": sentence, "sign": "", "from": "ours", "for": list(ids), "against": [], "state": "trying",
                             "since": iso(now), "tried_in": []}, now=now)
    except Exception as e: log(f"scene learning: the turn was not written in the lesson book ({scrub(e)[:100]})", "WARN")
    log(sentence, "INFO")

def _history(learned, now=None):
    if not learn_on(): return []
    return [h for h in learned if isinstance(h, dict)] if learned is not None else learn_rows(now)

def _made_count():
    """How many scene Shorts stand made on record (the free pick counts picks made, shown or not)."""
    n = 0
    try: got = ST.rows(KIND)
    except Exception: return 0
    for r in got:
        try: d = json.loads(r.get("json") or "{}")
        except Exception: continue
        if isinstance(d, dict): n += sum(1 for m in (d.get("made") or []) if isinstance(m, dict) and m.get("ep"))
    return n

def _learn_plan(history, made_n):
    """(weights, free, turn): the lean for this pick. Every FREE_EVERY-th pick is free on purpose; a turn that already made its five is spent."""
    if not learn_on(): return {}, True, None
    free = (made_n % FREE_EVERY == FREE_EVERY - 1)
    turn = _turn_info(history)
    if turn and _turned_count(turn["way"], turn["at"]) >= TURN_N: turn = None
    return ({} if free else lean_weights(history)), free, turn

def _apply_learn(cands, weights, free, turn, now=None):
    """The turn first (only among scenes that already pass every gate today; none that way = the plain choice stands), then each scene's lean tier and mark."""
    if turn:
        styled = [c for c in cands if _way_ok(c.get("about") or {}, turn["way"])]
        if styled:
            cands = styled
            for c in cands: c["about"]["turned"] = turn["way"]
            _say_turn(turn["way"], turn["ids"], now)
    for c in cands:
        tier = 0 if (free or not weights) else _lean_tier(c.get("about") or {}, weights)
        c["lean_bonus"] = tier; c["lean"] = "leaned" if (weights and not free) else "free"
        if isinstance(c.get("about"), dict): c["about"]["lean"] = c["lean"]
    return cands

def pick_scenes(script, voice, taken=(), n=3, learned=None, now=None):
    """Pure scene picker: whole lines, 20 to 45 s, one place or two, starts on an impossible act or threat, rising tension, stops on a turn or laugh, never an explanation, never the film's final answer.
    Returns up to n non-overlapping best candidates using the paper's own marks (strike, face, tone, pushes, places).
    Each carries its record ("about", scene_about) and its lean: from six shown scene Shorts of ours the choice leans a little (lean_bonus tier
    after the first three marks, marks move only among scenes already passing), every fourth pick free; after five shown with none passing the
    next five are cut the other way when a scene that way passes. `learned` = the shown history ([] = the plain choice, as before)."""
    lines, rows = script["lines"], script["rows"]
    at = times(voice); sp = _spans(script, voice); big = moments(script); scene = places(lines)
    w_idx = what_if(lines, at)
    has_whatif = bool(w_idx in at and re.match(r"\W*what if\b", _said(lines[w_idx]), re.I))
    wlen = (at[w_idx][1] - at[w_idx][0] + WHATIF_PAUSE) if has_whatif else 0.0
    push_rows = CG.pushes(rows, voice["clock"], FPS)
    ans_idx = next((k for k, l in enumerate(lines) if l.get("answer") or l.get("story_end")), None)
    kept = {k for k, l in enumerate(lines) if l.get("answer") or l.get("story_end")} | {len(lines) - 1}
    if ans_idx is not None: kept |= set(range(ans_idx, len(lines)))
    taken_scenes = {x for x in taken if isinstance(x, int)}
    taken_ranges = [x for x in taken if isinstance(x, (tuple, list)) and len(x) == 2]
    by_line = {}
    for k, r in enumerate(rows): by_line.setdefault(int(r.get("line", k)), []).append(k)
    cands = []
    for i in range(len(lines)):
        if i not in at or i in kept or scene[i] in taken_scenes: continue
        if not _strong_start(lines[i], [rows[k] for k in by_line.get(i, ())]): continue
        for j in range(i + 1, len(lines)):
            if j in kept: break
            if j not in at: continue
            if any(not (j < a or i > b) for a, b in taken_ranges): break
            pl = [str(lines[k].get("place") or "") for k in range(i, j + 1) if lines[k].get("place")]
            if len(set(pl)) > 2: break
            sc_set = sorted({scene[k] for k in range(i, j + 1)})
            if any(sc in taken_scenes for sc in sc_set): continue
            t0, end = at[i][0], at[j][1]
            after = min((v[0] for k, v in at.items() if k > j), default=end + TAIL_S)
            t1 = end + min(TAIL_S, max(0.0, after - 0.05 - end))
            dur = t1 - t0
            if dur > RUN_S[1]: break
            if dur < RUN_S[0]: continue
            if not _good_end(lines, i, j, big): continue
            ts = [_line_tension(lines[k], [rows[r] for r in by_line.get(k, ())], any(r in push_rows for r in by_line.get(k, ())), k in big) for k in range(i, j + 1)]
            mid = max(1, len(ts) // 2)
            first_avg, second_avg = sum(ts[:mid]) / mid, sum(ts[mid:]) / max(1, len(ts) - mid)
            rise = round(second_avg - first_avg, 3)
            if rise <= 0 and not (max(ts[mid:]) > max(ts[:mid]) and ts[-1] >= ts[0]) and not (lines[i].get("strike") and _turn_end(lines, i, j, big)): continue
            a, b = round(t0 * FPS), round(t1 * FPS); ks = _within(sp, a, b)
            if not ks: continue
            s = strongest(rows, ks)
            if rows[s].get("kind") != "scene": continue
            push_n = sum(1 for k in ks if k in push_rows)
            marks_n = sum(1 for k in range(i, j + 1) if lines[k].get("strike") or lines[k].get("danger") or lines[k].get("joke") or str(lines[k].get("face") or "") in STRONG or str(lines[k].get("tone") or "").lower() in HOT_TONES)
            big_one = any(i <= k <= j for k in big)
            ends_big = j in big
            ends_turn = _turn_end(lines, i, j, big)
            clean_start = (i == 0 or scene[i] != scene[i - 1] or bool(lines[i].get("strike") or lines[i].get("danger")))
            pre = bool(has_whatif and i != w_idx and (wlen + dur) <= SHORT_S[1])
            total = (wlen + dur) if pre else dur
            if total > SHORT_S[1]: continue
            hook = _premise_hook(script, lines, i, j, w_idx if has_whatif else -1)
            title = _clean_title(_said(lines[j]) if (j in big or lines[j].get("joke") or lines[j].get("pay") or lines[j].get("climax")) else (_answer(lines, i, j) or _said(lines[j])), long_title=script.get("title") or "", fallback=_said(lines[i]))
            early_price = price_early(lines, at, i)
            score = (i != w_idx, ends_big, ends_turn, big_one, len(set(pl)) == 1, clean_start, marks_n + push_n, round(min(rise, 2.0), 2), deeds([rows[k] for k in ks]), early_price, round(-abs(dur - 32.0), 2))
            cand = {
                "i": i, "j": j, "scene": scene[i], "scenes": sc_set, "places": list(dict.fromkeys(pl)),
                "t0": round(t0, 3), "t1": round(t1, 3), "pre": pre, "flash": False, "w": w_idx if pre else 0, "s": s,
                "seconds": round(total, 2), "question": _answer(lines, i, j), "hook": hook, "title": title, "score": score,
                "price_early": early_price,
            }
            cand["about"] = scene_about(script, voice, cand); cands.append(cand)
    weights, free, turn = _learn_plan(_history(learned, now), _made_count() if learned is None else len(_history(learned, now)))
    cands = _apply_learn(cands, weights, free, turn, now)
    cands.sort(key=lambda c: (c["score"][:3], c["lean_bonus"], c["score"][3:], -c["i"], -c["j"]), reverse=True)
    out = []
    for c in cands:
        if any(not (c["j"] < x["i"] or c["i"] > x["j"]) for x in out): continue
        c["about"]["rank"] = len(out); out.append(c)
        if len(out) >= n: break
    return out

def _code_pick(script, cands, n=2, long_title=""):
    """Deterministic code-only fallback when the small story look fails or money is short."""
    out = []
    for c in cands[:n]:
        hook = _clean_hook(c.get("hook") or _said(script["lines"][c["i"]]), 6) or "WATCH THIS HAPPEN"
        title = _clean_title(c.get("title") or c.get("question") or _said(script["lines"][c["j"]]), long_title=long_title, fallback=_said(script["lines"][c["i"]]))
        out.append(dict(c, hook=hook, title=title, picked_by="code"))
    return out

def _film_stop(lid):
    """The film's own rupee stop (COMIC_FILM_MAX_INR, or comicfilm.stop when its paper is on record)."""
    from whatifs import comicfilm as CF
    cap = S("COMIC_FILM_MAX_INR", float)
    r = next((x for x in ST.rows(CF.PAPER) if str(x.get("id")) == str(lid)), None)
    if r:
        try: return min(cap, CF.stop(json.loads(r.get("json") or "{}")))
        except Exception: pass
    return cap

def look_pick(script, voice, cands, lid, limit=2, ask=None, long_title=""):
    """ONE small existing story look over up to 3 best candidates: picks up to limit (<=2), writes a hook (<=6 words) and title.
    Its price is booked in the film's own stop (episode=lid); if it fails or money is short, code picks alone."""
    if not cands or limit <= 0: return []
    top = list(cands[:3]); fb = _code_pick(script, top, limit, long_title)
    from whatifs import comicfilm as CF, comicwrite as CW, governor as G, models as M
    items = []
    for idx, c in enumerate(top):
        excerpt = " / ".join(_said(script["lines"][k]) for k in range(c["i"], c["j"] + 1))[:500]
        items.append(f"[{idx}] places={','.join(c.get('places') or [])} sec={c['seconds']}s: {excerpt}")
    prompt = f"Long film title: {long_title or 'untitled'}\nPick up to {limit} scenes:\n" + "\n".join(items)
    try: need = CW.most(LOOK_ROLE, LOOK_SYS, prompt, LOOK_TOKENS)
    except Exception: need = CW.price(LOOK_ROLE, LOOK_TOKENS)
    if CF._had(lid) + need > _film_stop(lid) + 1e-9:
        log(f"scene of {lid}: film stop reached (Rs {CF._had(lid):.1f} + {need:.1f} > {_film_stop(lid):.1f}); code picks alone", "INFO", lid)
        return fb
    ok, why = G.extras_allowed(need, kind="film", ref=lid)
    if not ok:
        log(f"scene of {lid}: story look skipped ({scrub(why)[:120]}); code picks alone", "INFO", lid)
        return fb
    try:
        raw = ask(LOOK_ROLE, LOOK_SYS, prompt, episode=lid) if ask else M.ask(LOOK_ROLE, LOOK_SYS, prompt, want_json=True, max_tokens=LOOK_TOKENS, temperature=0.2, episode=lid, fake_key="sceneshort_look")
        data = M.parse_json(raw) if isinstance(raw, str) else raw
        picks = data.get("picks") if isinstance(data, dict) else None
        if not isinstance(picks, list): return fb
        out, used = [], set()
        for p in picks:
            if not isinstance(p, dict): continue
            idx = p.get("index")
            if not isinstance(idx, int) or not (0 <= idx < len(top)) or idx in used: continue
            used.add(idx)
            c = top[idx]
            hook = _clean_hook(p.get("hook") or c.get("hook"), 6) or fb[min(len(out), len(fb) - 1)]["hook"]
            title = _clean_title(p.get("title") or c.get("title"), long_title=long_title, fallback=fb[min(len(out), len(fb) - 1)]["title"])
            out.append(dict(c, hook=hook, title=title, picked_by="look"))
            if len(out) >= limit: break
        return out or fb
    except Exception as e:
        log(f"scene of {lid}: story look failed ({type(e).__name__}: {scrub(e)[:120]}); code picks alone", "WARN", lid)
        return fb

def candidates(script, voice, taken=()):
    """Every run of lines that may be a Short, each {"i", "j", "scene", "t0", "t1", "pre", "s", "seconds", "question", "score"}. taken = the numbers of the film's scenes a Short was cut from already (places)."""
    lines, rows = script["lines"], script["rows"]; at = times(voice); sp = _spans(script, voice); big = moments(script); w = what_if(lines, at)
    wlen = at[w][1] - at[w][0] + WHATIF_PAUSE if w in at else 0.0
    kept = {k for k, l in enumerate(lines) if l.get("answer")} | {len(lines) - 1}      # the film's answer and its end stay for the long film
    scene = places(lines)
    out = []
    for i in range(len(lines)):
        if i not in at or i in kept or scene[i] in taken: continue
        for j in range(i + 1, len(lines)):
            if j in kept or lines[j].get("place") != lines[i].get("place"): break
            if j not in at: continue
            t0, end = at[i][0], at[j][1]; after = min((v[0] for k, v in at.items() if k > j), default=end + TAIL_S)
            t1 = end + min(TAIL_S, max(0.0, after - 0.05 - end))
            if t1 - t0 > RUN_S[1]: break
            ask = _answer(lines, i, j)
            if t1 - t0 < RUN_S[0] or not ask: continue
            a, b = round(t0 * FPS), round(t1 * FPS); ks = _within(sp, a, b)
            if not ks or len({rows[k].get("set") or rows[k].get("place") for k in ks}) != 1: continue      # one room
            pre = i != w and w in at; total = (wlen if pre else 0.0) + t1 - t0
            if not SHORT_S[0] <= total <= SHORT_S[1]: continue
            s = strongest(rows, ks)
            early = [rows[s]] if pre else [rows[k] for k in ks if sp[k][0] < a + SECOND_BY_S * FPS]
            if len(set().union(*[_people(r) for r in early])) < 2 or rows[s].get("kind") != "scene": continue
            big_one = any(i <= k <= j for k in big)
            cand = {"i": i, "j": j, "scene": scene[i], "t0": round(t0, 3), "t1": round(t1, 3), "pre": pre, "w": w, "s": s, "seconds": round(total, 2), "question": ask,
                    "places": [lines[i].get("place")], "hook": "", "price_early": price_early(lines, at, i),
                    "score": (big_one, deeds([rows[k] for k in ks]), price_early(lines, at, i), -abs(total - 35.0))}
            cand["about"] = scene_about(script, voice, cand); out.append(cand)
    return out

def choose(script, voice, taken=(), learned=None, now=None):
    """The one scene to cut, or None: one that holds a big moment before every other, then the lean (as in pick_scenes), then the one with the most deeds, then the one whose first 5 s hold a "loss" or "price" line, then the one nearest 35 s; of equals the earliest."""
    got = candidates(script, voice, taken)
    if not got: return None
    hist = _history(learned, now)
    weights, free, turn = _learn_plan(hist, _made_count() if learned is None else len(hist))
    got = _apply_learn(got, weights, free, turn, now)
    best = max(got, key=lambda c: (c["score"][:1], c["lean_bonus"], c["score"][1:], -c["i"], -c["j"]))
    best["about"]["rank"] = 0; return best


# ------------------------------------------------------------------ the paper of the upright drawing, its words, its sound
def paper(script, voice, c):
    """What the drawer needs: the film's own shot rows of the run, counted from its first frame.
    For picked scenes (pre=False), frame 0 is the strongest shot moving at once (push enabled). For legacy pre=True, the strongest shot stands under 'What if ...'."""
    rows, clock = script["rows"], voice["clock"]; sp = _spans(script, voice); at = times(voice)
    a, b = round(c["t0"] * FPS), round(c["t1"] * FPS)
    lead = round((at[c["w"]][1] - at[c["w"]][0] + WHATIF_PAUSE) * FPS) if c.get("pre") else 0
    shots = [dict(copy.deepcopy(rows[k]), row=k, **{"from": max(sp[k][0], a) - a + lead, "to": min(sp[k][1], b) - a + lead}) for k in _within(sp, a, b)]
    if len(shots) > 1 and shots[0]["to"] - shots[0]["from"] < FPS // 3: shots[1]["from"] = shots[0]["from"]; del shots[0]      # a sliver of a shot at either end goes into its neighbour
    if len(shots) > 1 and shots[-1]["to"] - shots[-1]["from"] < FPS // 3: shots[-2]["to"] = shots[-1]["to"]; del shots[-1]
    if c.get("pre") and lead:
        first = copy.deepcopy(rows[c["s"]]); cam = dict(first.get("camera") or {}, move="still")
        if len(_people(first)) > 1: cam.update(on="all", size="waist")
        shots.insert(0, dict(first, row=c["s"], camera=cam, push=[0, lead, round(SR.PUSH_RATE * min(lead, FPS * 3), 5)], **{"from": 0, "to": lead}))
    elif shots and not shots[0].get("push") and (shots[0].get("camera") or {}).get("move", "still") == "still":
        d0 = min(shots[0]["to"] - shots[0]["from"], FPS * 3)
        shots[0]["push"] = [0, d0, round(SR.PUSH_RATE * d0, 5)]
    c_lines = [dict(cl, **{k: sl.get(k) for k in ("pay", "answer", "hurt", "climax", "felt", "strike", "shown") if sl.get(k) and not cl.get(k)}) for cl, sl in zip(clock.get("lines") or [], script.get("lines") or [])]
    mv_all = CG.moves(rows, dict(clock, lines=c_lines), FPS)
    for idx_s, sh in enumerate(shots):
        if c.get("pre") and lead and idx_s == 0: continue
        if sh["row"] in mv_all: sh["cam_move"] = mv_all[sh["row"]]
    for sh in shots:
        dur_f = sh["to"] - sh["from"]; mv = sh.get("cam_move") or {}
        if dur_f > FPS * 3 and not sh.get("push") and mv.get("move") not in ("follow", "turn_round") and (sh.get("camera") or {}).get("move", "still") == "still" and not any(p.get("to_spot") and p.get("to_spot") != p.get("spot") for p in sh.get("who") or []):
            x = sh["from"] + (mv["to"] if mv.get("move") == "draw_back" else 0)      # a pull back stands still after it: the push takes the rest (its frames are the scene's, as the shot's are)
            sh["push"] = [x, sh["to"], round(SR.PUSH_RATE * min(sh["to"] - x, FPS * 3), 5)]
    said = []; cuts = ([(at[c["w"]][0], at[c["w"]][1] + 0.05, 0.0)] if c.get("pre") and lead else []) + [(c["t0"], c["t1"], lead / FPS)]
    for x, y, base in cuts:
        for w, ln in zip(clock.get("words") or [], CS._line_of(clock)):
            who = None if ln is None else clock["lines"][ln].get("who")
            if who and w["t1"] > x and w["t0"] < y: said.append({"who": who, "w": w.get("w") or "", "t0": round(max(w["t0"], x) - x + base, 3), "t1": round(min(w["t1"], y) - x + base, 3)})
    return {"fps": FPS, "place": rows[c["s"]].get("set") or rows[c["s"]].get("place"), "frames": b - a + lead, "t0": a / FPS, "shots": shots, "said": said, "leads": 1 if S("LIGHT_LEADS_ON", bool) else 0, "effects": 1 if S("STAGE_EFFECTS_ON", bool) else 0}

def pieces(voice, c):
    """[(from, to, seconds it fills)] of the film's sound the Short is made of, cut at word borders."""
    at = times(voice); a, b = round(c["t0"] * FPS) / FPS, round(c["t1"] * FPS) / FPS; out = []
    if c.get("pre"): x, y = at[c["w"]]; out.append((x, y + 0.05, round((y - x + WHATIF_PAUSE) * FPS) / FPS))
    return out + [(a, b, b - a)]

def units(script, voice, c):
    """The Short's lines on its own clock: [{"line", "who", "text", "start", "end", "words": [{"w", "s", "e"}]}]."""
    by = {int(u["line"]): u for u in voice["units"] if u.get("words")}; cut = pieces(voice, c); base = 0.0; out = []
    for n, k in enumerate(([c["w"]] if c.get("pre") else []) + list(range(c["i"], c["j"] + 1))):
        if c.get("pre") and n == 1: base = cut[0][2]
        if k not in by: continue
        shift = base - (cut[0][0] if c.get("pre") and n == 0 else cut[-1][0])
        words = [{"w": w["w"], "s": round(w["s"] + shift, 3), "e": round(w["e"] + shift, 3)} for w in by[k]["words"]]
        out.append({"line": k, "who": by[k].get("who") or "", "text": str(script["lines"][k]["say"]), "start": words[0]["s"], "end": words[-1]["e"], "words": words})
    return out

def cut_sound(src, parts, out, loud=False, slap=False):
    """The named pieces of a recording, one after another, each filled with silence to its length; a short fade at every seam.
    counted on 23 films, 27 Dec 2026: `slap` no longer lays a made-up slap at t=0 (the first piece already begins at the first word, at its full level); loud = brought to the Shorts' loudness (SHORT_LUFS)."""
    f = []
    for k, (x, y, n) in enumerate(parts):
        if y <= x:
            f.append(f"anullsrc=r=48000:cl=mono,atrim=0:{n:.4f},asetpts=PTS-STARTPTS[a{k}]")
        else:
            f.append(f"[0:a]atrim={x:.4f}:{y:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={max(0.0, y - x - 0.06):.4f}:d=0.06,apad=whole_dur={n:.4f},atrim=0:{n:.4f}[a{k}]")
    f.append("".join(f"[a{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1,aresample=48000[out]")
    raw = out + ".raw.wav" if loud else out
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-filter_complex", ";".join(f), "-map", "[out]", raw], check=True, timeout=600)
    if loud:
        lufs = S("SHORT_LUFS", float) or -14.0
        tp = S("SHORT_TRUE_PEAK_DB", float) or -1.5
        if lufs >= 0: lufs = -14.0
        if tp >= 0: tp = -1.5
        base_af = f"loudnorm=I={lufs:g}:TP={tp:g}:LRA=11"
        pr = subprocess.run(["ffmpeg", "-i", raw, "-af", f"{base_af}:print_format=json", "-f", "null", "-"], capture_output=True, text=True, timeout=600).stderr
        try:
            j = json.loads(pr[pr.rfind("{"):pr.rfind("}") + 1])
            if not all(abs(float(j[k])) < 90 for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")): raise ValueError("non-finite")
            af = f"{base_af}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']},aresample=48000"
        except Exception:
            af = f"{base_af},aresample=48000"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", af, out], check=True, timeout=600)
    elif raw != out:
        os.replace(raw, out)
    if raw != out and os.path.exists(raw): os.remove(raw)
    return out

def captions(said, path):
    """The spoken words as today's story Shorts carry them (two or three, large, the spoken one lit), between the free column and its mirror, low: just above the apps' own rows, under a face."""
    from whatifs import shortab as AB
    W, H = SIZE; m = AB.measure(H); cap = AB.sizes(H, m)["Cap"]; edge = max(3, cap // 9); room = W - 2 * RIGHT; least = AB.least_size(H, m)
    foot = LOW + 40; lit = AB.lit_colour() if S("SHORT_CAPTION_LIT_ON", bool) else ""; ev = []
    for a, e, words, starts in AB.caption_groups(said, 2, lambda t: AB._width(t, least, W, H, m) / room, times=True):
        s = AB._fit(words, cap, room, W, H, m)
        ev.append(f"Dialogue: 1,{AB._ts(a)},{AB._ts(e)},Cap,,0,0,0,,{AB._fs(s, cap)}{AB.lit_words(words, starts, a, e, lit) if lit else words}")
    head = (f"[Script Info]\nScriptType: v4.00+\nWrapStyle: 2\nPlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\n" + AB._STYLE_FMT
            + f"Style: Cap,{AB.FONT},{cap},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,1,{edge},3,2,{RIGHT},{RIGHT},{foot},1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(head + "\n".join(ev) + "\n")
    return path

def hook_overlay(text, path):
    """Render an opening hook (<=6 words, no banned phrases) as a 1080x1920 transparent PNG inside clickrules.UPRIGHT_BAND, clear of app buttons. Returns (clean_text, [x0, y0, x1, y1])."""
    from PIL import Image, ImageDraw
    from whatifs import clickrules as CK, drawn as DR
    W, H = SIZE; clean = _clean_hook(text, 6) or "WATCH THIS"
    words = clean.split()
    lines = [clean] if len(words) <= 3 else [" ".join(words[:(len(words) + 1) // 2]), " ".join(words[(len(words) + 1) // 2:])]
    im = Image.new("RGBA", SIZE, (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    max_w = W - 2 * RIGHT - 24; size = 128
    while size > 56:
        f = DR.font(size); sw = max(4, size // 14)
        if max(dr.textlength(x, font=f) + 2 * sw for x in lines) <= max_w: break
        size -= 4
    font = DR.font(size); sw = max(4, size // 14); step = int(size * 1.18)
    lo, hi = CK.UPRIGHT_BAND[0] * H / CK.UPRIGHT_SIZE[1], CK.UPRIGHT_BAND[1] * H / CK.UPRIGHT_SIZE[1]
    y = int(min(hi - step * len(lines) - 24, 1140))
    while True:
        ys = [dr.textbbox(((W - dr.textlength(x, font=font)) / 2, y + i * step), x, font=font, stroke_width=sw) for i, x in enumerate(lines)]
        box = [min(b[0] for b in ys), min(b[1] for b in ys), max(b[2] for b in ys), max(b[3] for b in ys)]
        if not CK.upright_faults(SIZE, [("the hook", box)]) and box[0] >= RIGHT and box[2] <= W - RIGHT: break
        if box[3] > hi: y -= int(box[3] - hi) + 2
        elif box[1] < lo: y += int(lo - box[1]) + 2
        elif size > 56: size = max(56, size - 4); font = DR.font(size); sw = max(4, size // 14); step = int(size * 1.18)
        else: break
    pad = 16
    bg = [max(RIGHT, int(box[0]) - pad), max(int(lo), int(box[1]) - pad), min(W - RIGHT, int(box[2]) + pad), min(int(hi), int(box[3]) + pad)]
    dr.rounded_rectangle(bg, radius=18, fill=(20, 14, 26, 175))
    for i, x in enumerate(lines):
        dr.text(((W - dr.textlength(x, font=font)) / 2, y + i * step), x, font=font, fill=(255, 210, 63, 255), stroke_width=sw, stroke_fill=(23, 15, 28, 255))
    im.save(path)
    return clean, [float(bg[0]), float(bg[1]), float(bg[2]), float(bg[3])]

def join(silent, sound, ass, out, seconds, hook_png=None):
    """The drawn picture, the opening hook, the words on it and the sound: the Short's file."""
    from whatifs import shortab as AB, shorts2 as SH
    fd = AB.fonts_dir()
    if os.name == "nt": ass, fd = ("'" + x.replace("\\", "/").replace(":", "\\:") + "'" for x in (ass, fd))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", sound]
    if hook_png and os.path.isfile(hook_png):
        cmd += ["-i", hook_png]
        vf = f"[0:v][2:v]overlay=0:0:enable='between(t,0,{HOOK_S:g})'" + (f",ass={ass}:fontsdir={fd}" if ass else "") + "[v]"
        cmd += ["-filter_complex", vf, "-map", "[v]", "-map", "1:a"]
    else:
        cmd += (["-vf", f"ass={ass}:fontsdir={fd}"] if ass else []) + ["-map", "0:v", "-map", "1:a"]
    cmd += ["-t", f"{seconds:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", *SH.CLEAN, "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True, timeout=900)
    return out

def cover_words(title):
    """Two or three words of the film's title, without its "What if you could"."""
    from whatifs import growth as GR
    core = re.sub(r"(?i)^\s*(what\s+(if|happens\s+if|would\s+happen\s+if)\s+((you|your)\s+)?((could|can|were|was|woke\s+up\s+and)\s+)?|(wait|well|so|because|it\s+is|he|she|they)\b[,\s]+)+", "", str(title or "")).strip(" ?!.") or str(title or "")
    w = GR.thumb_words(core, 3).split()
    return " ".join(w if len(w) >= 2 else str(title or "").strip(" ?!.").split()[-2:]).upper()

def cover(frame, title, path):
    """The strongest frame with two or three words on two lines at most, low in the picture and under the face, all between row 260 and row 1660 and inside the free width."""
    from PIL import Image, ImageDraw, ImageEnhance
    from whatifs import drawn as DR
    W, H = SIZE; im = ImageEnhance.Color(Image.open(frame).convert("RGB").resize(SIZE, Image.LANCZOS)).enhance(1.15); dr = ImageDraw.Draw(im); w = cover_words(title).split(); size = 240
    if len(w) > 2: w = [" ".join(w[:2]), w[2]] if len(w[0] + w[1]) <= len(w[1] + w[2]) else [w[0], " ".join(w[1:])]
    wide = lambda: max(dr.textlength(x, font=DR.font(size)) + 2 * (size // 14) for x in w)
    while size > 70 and (wide() > W - 2 * RIGHT or int(size * 1.12) * len(w) > 480): size -= 6
    from whatifs import clickrules as CK
    font = DR.font(size); step = int(size * 1.12); y = 1620 - step * len(w); lo, hi = CK.UPRIGHT_BAND[0] * H / CK.UPRIGHT_SIZE[1], CK.UPRIGHT_BAND[1] * H / CK.UPRIGHT_SIZE[1]
    while w:
        sw = size // 14; ys = [dr.textbbox(((W - dr.textlength(x, font=font)) / 2, y + i * step), x, font=font, stroke_width=sw) for i, x in enumerate(w)]
        box = [min(b[0] for b in ys), min(b[1] for b in ys), max(b[2] for b in ys), max(b[3] for b in ys)]
        if not CK.upright_faults((W, H), [("the words", box)]): break
        if box[3] > hi: y -= int(box[3] - hi) + 1
        elif box[1] < lo: y += int(lo - box[1]) + 1
        if (box[3] - box[1]) > (hi - lo) and size > 70: size = max(70, size - 6); font = DR.font(size); step = int(size * 1.12)
    for x in w:
        dr.text(((W - dr.textlength(x, font=font)) / 2, y), x, font=font, fill=(255, 210, 63), stroke_width=size // 14, stroke_fill=(23, 15, 28)); y += step
    im.save(path, quality=92); return path

def draw(sheet, wd, out):
    """The paper drawn upright (draw.mjs, 1080x1920) and coded as one silent film. Handles 1 or 2 places cleanly."""
    shots = sheet.get("shots") or []; fps = sheet["fps"]
    groups = []
    for s in shots:
        pl = s.get("set") or s.get("place") or sheet.get("place")
        if groups and groups[-1][0] == pl: groups[-1][1].append(s)
        else: groups.append((pl, [s]))
    if len(groups) <= 1:
        frames = os.path.join(wd, "frames"); shutil.rmtree(frames, ignore_errors=True); js = os.path.join(wd, "paper.json")
        with open(js, "w", encoding="utf-8", newline="\n") as f: json.dump(sheet, f)
        CG.run_draw(js, frames, 0, sheet["frames"], size=SIZE)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{fps:g}", "-i", os.path.join(frames, "f%05d.jpg"), *CG.code_words(fps, SIZE), out], check=True, timeout=1800)
        shutil.rmtree(frames, ignore_errors=True)
        return out
    parts = []
    for idx, (pl, g) in enumerate(groups):
        a, b = g[0]["from"], g[-1]["to"]; t0, t1 = a / fps, b / fps
        sub_shots = [dict(copy.deepcopy(s), **{"from": s["from"] - a, "to": s["to"] - a}) for s in g]
        sub_said = [dict(w, t0=round(max(w["t0"], t0) - t0, 3), t1=round(min(w["t1"], t1) - t0, 3)) for w in sheet.get("said") or [] if w["t1"] > t0 and w["t0"] < t1]
        sub = dict(sheet, place=pl, frames=b - a, shots=sub_shots, said=sub_said)
        p_out = os.path.join(wd, f"part_{idx}.mp4"); frames = os.path.join(wd, f"frames_{idx}"); js = os.path.join(wd, f"paper_{idx}.json")
        shutil.rmtree(frames, ignore_errors=True)
        with open(js, "w", encoding="utf-8", newline="\n") as f: json.dump(sub, f)
        CG.run_draw(js, frames, 0, sub["frames"], size=SIZE)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{fps:g}", "-i", os.path.join(frames, "f%05d.jpg"), *CG.code_words(fps, SIZE), p_out], check=True, timeout=1800)
        shutil.rmtree(frames, ignore_errors=True)
        parts.append(p_out)
    lst = os.path.join(wd, "parts.list.txt")
    with open(lst, "w", encoding="utf-8", newline="\n") as f: f.write("".join(f"file '{os.path.abspath(x)}'\n".replace("\\", "/") for x in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy", "-an", "-movflags", "+faststart", out], check=True, timeout=900)
    for x in parts + [lst]:
        if os.path.exists(x): os.remove(x)
    return out


# ------------------------------------------------------------------ which film is next & posting schedule
def _state(lid):
    r = next((r for r in ST.rows(KIND) if r.get("id") == lid), None)
    try: d = json.loads((r or {}).get("json") or "{}")
    except ValueError: d = {}
    return {"made": d.get("made") or [], "now": d.get("now"), "plan": d.get("plan") or [], "no": d.get("no") or ""}

def _keep(lid, st, now=None): SPL._row(KIND, lid, now, json=SPL._js(st))

def films(now=None):
    """Our long films of the stage's road that are public on YouTube by now, the newest first."""
    from whatifs import shown as SHOWN
    now = now or now_utc()
    out = [r for r in store().rows("Specials") if r.get("kind") == SF.KIND and r.get("format") == "comic" and str(r.get("yt_id") or "").strip() and r.get("status") == "POSTED" and (t := SHOWN.public_hour(r, now)) is not None and t <= now]
    return sorted(out, key=lambda r: str(r.get("ts") or ""), reverse=True)

def views(ep):
    """The public views of that Short, 0 while none are on record."""
    from whatifs import lifetime as LIFE
    row = next((r for r in store().rows("Specials") if str(r.get("id")) == ep), None) or {}; vid = str(row.get("yt_id") or "").strip()
    seen = [LIFE.counted(r) for r in store().rows(LIFE.TAB) if vid and str(r.get("yt_id")) == vid]
    try: seen.append(float(row.get("views_7d") or 0))
    except ValueError: pass
    return max(seen, default=0)

def learn_rows(now=None):
    """What came of our scene Shorts, from the numbers read anyway (no new request): one {"ep", "lid", "about", "views", "glance", "at3",
    "watched_pct", "at"} a scene Short at least 7 days public whose record and row stand, oldest first. Only our own Shorts, only ones really
    shown to strangers (storycold._unshown, the measure turns.py uses; a row YouTube says nothing of falls back to that same feed line on
    its Lifetime row, or to views_7d alone). The share that stayed is lifetime.standin's (glance/at3) and the average watched from its days.
    A lost or empty record, a deleted or private one (no address, no row): skipped, nothing stops."""
    if not learn_on(): return []
    from whatifs import lifetime as LIFE
    now = now or now_utc(); out, seen = [], set()
    try: specials = {str(r.get("id")): r for r in store().rows("Specials")}
    except Exception: return []
    try: life_rows = {str(r.get("video_key")): r for r in store().rows(LIFE.TAB)}
    except Exception: life_rows = {}
    unshown = {}
    try:
        from whatifs import storycold as COLD
        unshown = {str(sid): bool(u) for sid, u in COLD._unshown()}
    except Exception: unshown = {}
    try: story_rows = ST.rows(KIND)
    except Exception: return []
    for row in story_rows:
        try: d = json.loads(row.get("json") or "{}")
        except Exception: continue
        if not isinstance(d, dict): continue
        for m in d.get("made") or []:
            try:
                if not isinstance(m, dict): continue
                ep = str(m.get("ep") or ""); about = m.get("about")
                if not ep or ep in seen or m.get("failed") or not isinstance(about, dict): continue
                sp = specials.get(ep)
                if not sp or not str(sp.get("yt_id") or "").strip() or not mark(sp)[0]: continue
                lr = life_rows.get(ep) or {}
                pub = parse_iso(lr.get("published")) or parse_iso(sp.get("made")) or parse_iso(sp.get("ts")) or parse_iso(m.get("at"))
                if not pub or LIFE.old(pub) or now - pub < dt.timedelta(days=7): continue
                if sp.get("views_7d") in (None, "") and ep not in life_rows: continue
                v = views(ep)
                if ep in unshown:
                    if unshown[ep]: continue
                elif lr:
                    try:
                        from whatifs import storycold as COLD
                        if COLD.feed(lr) == "never": continue
                    except Exception: pass
                    if v < S("STORY_UNSHOWN_UNDER", float): continue
                elif v < S("STORY_UNSHOWN_UNDER", float): continue
                seen.add(ep); glance = at3 = watched = ""
                if lr:
                    try:
                        st_ = LIFE.standin(lr); glance, at3 = st_.get("glance", ""), st_.get("at3", "")
                    except Exception: glance = at3 = ""
                    try:
                        days = LIFE._js(lr.get("days") or "[]") or []
                        tot = sum(float(x[1]) for x in days if len(x) > 3); wat = sum(float(x[3]) for x in days if len(x) > 3)
                        watched = round(100 * wat / tot, 1) if tot else ""
                    except Exception: watched = ""
                out.append({"ep": ep, "lid": str(m.get("lid") or row.get("id") or ""), "about": dict(about),
                            "views": float(v), "glance": glance, "at3": at3, "watched_pct": watched, "at": iso(pub)})
            except Exception: continue
    out.sort(key=lambda r: (r["at"], r["ep"])); return out

def post_wait(row, now=None):
    """'' when a scene Short may post now, else why it waits: long film must be public on YouTube; 1st Short waits 1 day after the film, 2nd waits 3 days after."""
    lid = scene_of(row)
    if not lid: return ""
    from whatifs import publish as PUB, shown as SHOWN
    now = now or now_utc()
    long_ = next((r for r in store().rows("Specials") if str(r.get("id")) == lid), None)
    if not long_ or long_.get("status") != "POSTED" or not str(long_.get("yt_id") or "").strip():
        return "its long film is not public"
    if PUB.yt_status(str(long_["yt_id"]).strip()) != "public":
        return "its long film is not public"
    pub = SHOWN.public_hour(long_, now)
    if pub is None: return "its long film is not public"
    sibs = sorted([r for r in store().rows("Specials") if scene_of(r) == lid], key=lambda r: (str(r.get("ts") or ""), str(r.get("id") or "")))
    nth = next((idx + 1 for idx, r in enumerate(sibs) if str(r.get("id")) == str(row.get("id"))), 1)
    need_d = FIRST_AFTER_D if nth <= 1 else SECOND_AFTER_D
    ready_at = pub + dt.timedelta(days=need_d)
    if now < ready_at:
        return f"scene Short #{nth} waits until {ready_at:%d %b %H:%M} UTC ({need_d}d after long film)"
    return ""

def due(now=None, but=()):
    """The long film a scene job would work on now, "" = none. Respects SCENE_SHORTS (0..2).
    1st Short when public; 2nd Short when SCENE_SHORTS>=2 and (3 days after the film went public OR 1st passed AGAIN_VIEWS)."""
    if not on(): return ""
    from whatifs import manage as MG, shown as SHOWN
    if MG.paused(): return ""
    now = now or now_utc()
    try:
        from whatifs import longcold as LC
        lid = LC.scene_for()      # JOB K15 door 0, first change: a scene Short of the film nobody was shown, with its link, before the standing order
        if lid and lid not in but and lid in {str(r["id"]) for r in films(now)}: return lid
    except Exception: pass
    cap = limit()
    all_ = {str(r.get("id")) for r in ST.rows(KIND)}; rows = [r for r in films(now) if str(r["id"]) not in but]
    got = [str(r["id"]) for r in rows]; by_id = {str(r["id"]): r for r in rows}
    begun = next((i for i in all_ if i not in but and _state(i)["now"]), "")
    if begun: return begun
    for lid in got:
        st = _state(lid)
        if not st["no"] and not any(not x.get("failed") for x in st["made"]) and len(st["made"]) < max(2, cap): return lid
    if cap >= 2:
        for lid in got:
            st = _state(lid); good = [x for x in st["made"] if not x.get("failed")]
            if st["no"] or len(good) != 1: continue
            pub = SHOWN.public_hour(by_id[lid], now)
            if (pub is not None and now >= pub + dt.timedelta(days=SECOND_AFTER_D)) or views(good[0]["ep"]) >= AGAIN_VIEWS:
                return lid
    return ""


# ------------------------------------------------------------------ one scene, step by step
def clean_work(wd, keep=()):
    """Remove intermediate work files/folders in wd so nothing piles up across months."""
    if not wd or not os.path.isdir(wd): return
    keep_set = {str(x) for x in keep if x}
    for name in os.listdir(wd):
        if name in keep_set: continue
        p = os.path.join(wd, name)
        try:
            if os.path.isdir(p): shutil.rmtree(p, ignore_errors=True)
            else: os.remove(p)
        except OSError: pass

def run(lid, now=None, but=()):
    """The scene of film `lid` as far as this job carries it; a job that breaks off is taken up by the next. Never raises."""
    now = now or now_utc()
    if not on(): return {"ok": False, "skipped": "off"}
    try:
        out = _run(lid, now)
        if out.get("skipped") == NOT_PUBLIC and (other := due(now, (*but, lid))): return run(other, now, (*but, lid))      # one that is private or taken away keeps no other from its Short
        return out
    except Exception as x:
        log(f"scene of {lid}: the job broke: {type(x).__name__}: {scrub(x)[:200]}", "WARN"); return {"ok": False, "why": scrub(x)[:200], "id": lid}

def _load(path):
    with open(path, encoding="utf-8") as f: return json.load(f)

def _run(lid, now):
    from whatifs import publicdoor as DOOR, publish as PUB, shorts2 as SH, storyrun as STR
    long_ = next((r for r in films(now) if str(r["id"]) == lid), None)
    if not long_: return {"ok": False, "skipped": NOT_PUBLIC, "id": lid}
    if PUB.yt_status(long_["yt_id"]) != "public": return {"ok": False, "skipped": NOT_PUBLIC, "id": lid}
    st = _state(lid); cap = limit()
    good = [x for x in st["made"] if not x.get("failed")]
    if not st["now"] and len(good) >= cap: return {"ok": False, "skipped": "limit reached", "id": lid}
    film = {"id": lid}; wd = os.path.join(WORK, f"{lid}_scene"); src = os.path.join(wd, "film"); os.makedirs(src, exist_ok=True)
    have = SF._back(film, src, "script"); have.update(SF._back(film, src, "voice"))
    if not {"script", "voice"} <= set(have): st.update(no="its script and voices are not kept", now=None); _keep(lid, st, now); return {"ok": False, "why": st["no"], "id": lid}
    script, voice = _load(os.path.join(src, "script.json")), _load(os.path.join(src, "voice.json")); p = st["now"]
    if p and not isinstance(p.get("about"), dict):      # a scene chosen before its record: computed now, before anything is drawn
        try: p["about"] = scene_about(script, voice, p)
        except Exception: pass
    if not p:
        taken = [x["scene"] for x in st["made"]]
        if script.get("drawer") != "stage": st["no"] = "it was not drawn by our stage"
        else:
            c = None
            queued = [x for x in st.get("plan") or [] if x.get("scene") not in taken]
            if queued:
                c = queued[0]; st["plan"] = queued[1:]
            else:
                cands = pick_scenes(script, voice, taken=taken, n=3, now=now)
                if cands:
                    picked = look_pick(script, voice, cands, lid, limit=max(1, cap - len(good)), long_title=str(long_.get("title") or ""))
                    if picked: c, st["plan"] = picked[0], picked[1:]
                if c is None:
                    c = choose(script, voice, taken, now=now)
            if not c: st["no"] = "no run of its lines holds a question and its answer with two in the picture" if not st["made"] else "no second scene can be cut of it"
            else:
                if not isinstance(c.get("about"), dict):
                    try: c["about"] = scene_about(script, voice, c)
                    except Exception: pass
                p = st["now"] = dict(c, ep=f"SH{now:%Y%m%d%H%M%S}", tries=0)
        _keep(lid, st, now)
        if not p: log(f"scene of {lid}: no Short can be cut of this film: {st['no']}", "INFO", lid); return {"ok": False, "why": st["no"] or "no second scene can be cut of it", "id": lid}
    ep = p["ep"]
    made_row = next((r for r in store().rows("Specials") if str(r.get("id")) == ep), None)
    if made_row and made_row.get("made"): return _closed(lid, st, p, now, {"ok": True, "id": ep, "did": "was made"}, wd=wd)      # its row stands: Publishing and shorts2.hand_again have it from here
    ok, why = DOOR.may_start("short", now, form=STR.FORM)
    if ok: ok, why = SH._budget_ok(0.0, now)      # a scene costs no rupee of its own; the month's room for a Short is asked as for every Short
    if not ok: log(f"scene of {lid}: no room for a Short now: {scrub(why)[:200]}", "INFO", lid); return {"ok": False, "skipped": "no room", "why": str(why)[:200], "id": ep}
    if p["tries"] >= TRIES: return _closed(lid, st, p, now, {"ok": False, "id": ep, "why": f"{TRIES} tries did not finish it"}, failed=True, wd=wd)
    p["tries"] += 1; _keep(lid, st, now)
    one = {"id": ep}; silent = os.path.join(wd, "silent.mp4")
    if "silent" in SF._rows(one): SF._back(one, wd, "silent")
    else:
        with CG.laid_own(script):      # the film's written own scenes, laid for this drawing and taken away after: an upright cut of a moment draws it as the film drew it
            draw(paper(script, voice, p), wd, silent)
        SF._store(one, "silent", wd, ["silent.mp4"])
    return _finish(lid, st, p, long_, script, voice, wd, src, silent, now)

def _closed(lid, st, p, now, out, failed=False, wd=None):
    rec = {"ep": p["ep"], "scene": p["scene"], "at": iso(now), "lid": lid}      # its record of what the scene is (and how it was leaned/turned) stays with it, for learn_rows
    if isinstance(p.get("about"), dict): rec["about"] = p["about"]
    if p.get("lean"): rec["lean"] = p["lean"]
    st["made"].append({**rec, **({"failed": str(out.get("why"))[:120]} if failed else {})}); st["now"] = None; _keep(lid, st, now)
    try: SF.clean(p["ep"])
    except Exception as x: log(f"scene of {lid}: its steps stay on the Drive: {scrub(x)[:120]}", "WARN", p["ep"])
    if wd:
        clean_work(wd, keep={os.path.basename(out["path"])} if out.get("path") else ())
    log(f"scene of {lid}: {out.get('why') or out.get('did') or 'made'} ({p['ep']})", "WARN" if failed else "INFO", p["ep"])
    return out

def title_of(long_title, p):
    """The Short's own title, never its long film's (two uploads under one title are taken for copies): the picked title or the scene's question."""
    t = " ".join(BAN_RX.sub("", str(p.get("title") or "")).split()).strip("\"' ")
    if t and 6 <= len(t) <= 90 and t.lower() != str(long_title).strip().lower(): return t[0].upper() + t[1:]
    q = " ".join(str(p.get("question") or "").split()).strip("\"' ")
    if q.endswith("?") and 12 <= len(q) <= 90 and q.lower() != str(long_title).strip().lower(): return q[0].upper() + q[1:]
    return f"{' '.join(str(long_title).split())[:80]} (one moment)"

def _shape(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60)
    return r.stdout.strip()

def _finish(lid, st, p, long_, script, voice, wd, src, silent, now):
    """The sound, the words, the opening hook, the cover, the checks of the file, its row, the door."""
    from whatifs import comicfilm as CF, ladder as LAD, publicdoor as DOOR, shorts2 as SH, storyrun as STR
    ep = p["ep"]; SF._back({"id": lid}, src, "film")
    said = units(script, voice, p); parts = pieces(voice, p); total = sum(n for _a, _b, n in parts)
    mix = cut_sound(os.path.join(src, "film.mp4"), parts, os.path.join(wd, "mix.wav"), loud=True)
    voices = cut_sound(os.path.join(src, "voice.wav"), parts, os.path.join(wd, "voice.wav"))
    hook_png = None
    if p.get("hook"):
        hook_png = os.path.join(wd, "hook.png")
        hook_overlay(p["hook"], hook_png)
    out = join(silent, mix, captions(said, os.path.join(wd, "captions.ass")), os.path.join(wd, f"{ep}.mp4"), total, hook_png=hook_png)
    title = title_of(long_["title"], p); shot = os.path.join(wd, "cover.png")
    sheet = paper(script, voice, p); k = next((k for k, r in enumerate(sheet["shots"]) if r["row"] == p["s"]), 0); mid = (sheet["shots"][k]["from"] + sheet["shots"][k]["to"]) / 2 / FPS      # the middle of the strongest shot
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{mid:.3f}", "-i", silent, "-frames:v", "1", shot], check=True, timeout=300)
    cov = cover(shot, p.get("hook") or long_["title"], os.path.join(wd, "cover.jpg"))
    text = "\n".join(u["text"] for u in said)
    rec = {"ts": iso(now), "id": ep, "kind": "short", "title": title, "format": STR.FORM, "ask": "", "yt_id": "", "ig": "", "fb": "", "status": "MADE", "views_7d": "", "file": "", "premise": str(long_["title"])[:300], "hook": "story",
           "script": text, "sec": round(total, 2), "slate": f"{ST.MARK}{lid}.{p['scene']}", "turns": f"story_scene_of={lid};story_scene={p['scene']}",
           "line_map": json.dumps([[round(u["start"], 2), round(u["end"], 2), u["line"], "", False, u["text"][:40]] for u in said], separators=(",", ":"))}
    g = STR.gate(ep, "short", [("story_script", "", f"a scene of the public film {lid}, lines {p['i']} to {p['j']}, in the words its voices spoke", "a scene of ours that is whole and cut once")])
    from whatifs import handback as HB
    bad, found = STR.seen({"path": out}, text, ep)
    lost = CF.missed(out, voices, said)
    size = _shape(out); wrong = bad or ("" if size == f"{SIZE[0]},{SIZE[1]}" else f"its picture is {size or 'not read'}, not upright")
    gf = STR.gate(ep, "short_file", [("story_film", wrong, found, "an upright film of a story's length that moves and does not end in the dark"),
                                     ("story_sound", f"lines {lost} are not heard in the file" if lost else "", "every line is heard", "every spoken line is heard")])
    DOOR.record_stills(ep, "void", {"why": "NOT CHECKED: drawn by our stage, no model looked at these stills", "judge_looks": True, "long": lid})      # nobody looked, so no pass is written: the door's paid judge looks at the figures too
    rec.update(SH._keep_master(ep, out, cov, now))
    if not SH._not_checked((g, gf)): rec["checks"] = "pass"
    if not str(rec.get("file") or ""): return {"ok": False, "id": ep, "why": "its file was not kept in Drive: the next job makes it again"}      # no row: the drawn pictures are kept, only this step is made again
    SH._put(rec)
    try: LAD.enter(rec, hook_line=said[0]["text"] if said else "")      # 27 Dec 2026: without its step a file a person put up was passed over and its numbers were never read
    except Exception as x: log(f"Short {ep}: its ladder step was not written ({scrub(x)[:120]}) - the Short is kept", "WARN", ep)
    if not gf["ok"]: rec.update(SH._file_hold(rec, gf, True)); SH._put(rec)
    elif HB.by_hand(rec): rec["status"] = SH.HAND_WAITS; SH._put(rec)
    else:
        reviewed = sum(1 for r in SH._rows() if not SH._unmade(r) and not SH._kept(r))
        rec.update(SH._hand_over(rec, {"title": title, "beats": [{"line": u["text"]} for u in said]}, out, cov, reviewed, now, gates=(g, gf)))
    return _closed(lid, st, p, now, {"ok": True, "id": ep, "path": out, "status": rec.get("status"), "seconds": rec["sec"]}, wd=wd)
