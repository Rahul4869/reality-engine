"""THE FILM'S TEASER: every upright Short cut out of a long film ends with 3 to 5 seconds that make a stranger want that whole film. See docs/CURRENT/SYSTEM.md."""
# JOB 109 (1 Jan 2027, the owner's order): today a Short simply stops and nobody learns that a whole film exists. Here, after the little story's own end (never shortened for it), comes a teaser of
# SCENE_TEASER_S seconds: a scene of the same film the Short did not show, the film's own sound coming up under the story's last ring, at most one sentence the film's narrator already speaks in the
# finished film (cut whole at word borders, never a bought voice), and (JOB 116) no label: its question in letters to the last picture, a pointer to the Related video under it. Then the last picture turns into the first one as before (scenecut.join, back).
# It buys no painting, no clip and no voice; its one cheap look (role flash, at most LOOK_TOKENS, booked in the film's own stop) picks the sentence once and is kept on the Short's paper (p["tease"]),
# so a job killed at any second makes the same teaser again without a second look. Only while the film is public; a Short of a story of its own (storyshort.py) has no film and gets none.
# The ways of its picture, in this order: "a" an upright moving scene made for another Short of the film, "b" a tall painting of another one with the program's slow push (paintshot.film),
# "c" the film's own moving scene WHOLE across the width as a window, the same scene large, blurred and dark behind it. Never a wide scene cropped to upright.
from __future__ import annotations
import itertools, json, os, re, subprocess

from whatifs.core import S, iso, log, now_utc, parse_iso, scrub

LEAST_S, MOST_S, LEARNED_S = 3.0, 5.0, 2.0      # the teaser: 3 to 5 seconds; less than LEAST_S left under TOTAL_MOST = none; LEARNED_S where strangers leave at its first second
TOTAL_MOST = 58.0                                 # story and teaser together at most so long
SAY_S = (1.2, 4.5)                                # the narrator's sentence, by the voices' clock
EARLY = 0.8                                       # nothing of the teaser from the film's last fifth (its answer lives there)
LEAD_S, TAIL_S = 0.4, 0.3                         # the sentence begins so long into the teaser and ends at least so long before its end
HUSH_S = 0.9                                      # K86: before a line of the film's next danger nothing is said for so long
RING_S = 0.25                                     # the film's sound comes up so long before the story's last frame, under its ring
HUSH_BED_DB = -26.0                               # K86: under a danger line the film's own sound is air alone: its words there are not heard
BED_DB, BED_ALONE_DB = -14.0, -4.0                # the film's own sound under the sentence; where no sentence is said
LOOK_ROLE, LOOK_TOKENS, LOOK_MOST = "flash", 300, 5
MOVE_LEAST = 1.5                                  # mean change of grey level between pictures a quarter second apart: under it the window does not move clearly (ESTIMATED on drawn test pictures)
WENT_DAYS = 7                                     # who goes on from a Short to its film is counted for so many days
LEAVE_N, LEAVE_SHARE = 5, 0.5                     # five shown Shorts in a row where most who reached the teaser left within its first second: it becomes LEARNED_S
WORDS_Y, WORDS_PX, PTR_PX, ROW_GAP, LINE_H = 1285, 96, 64, 16, 1.25      # the last row's foot (under a face, over the captions, inside the free width), the large row's largest size, the pointer's, the room between them, a row's height per size
ASK_WORDS, TOLD_MOST, REST_MOST = 8, 900, 1500    # the question in letters: its most words (it stands to the last picture); the letters of this Short's own text and of the film's other lines the look reads
POINTERS = {"p1": "THE ANSWER IS ONE TAP DOWN", "p2": "ONE TAP DOWN: WHAT HAPPENS"}      # JOB 116: the one thing a viewer can tap in a Short is the Related video under the channel's name: the last words point there, by turns, with a drawn arrow
POINTER_CUT = {"p1": "THE ANSWER IS\\NONE TAP DOWN", "p2": "ONE TAP DOWN:\\NWHAT HAPPENS"}      # where a pointer breaks when one row would be set under what a phone reads
ASK_ROW = 18                                      # a question longer than so many letters stands in two rows
THEN_WORDS = 5                                    # JOB 116: what happens next in the film, over the pointer where its narrator's sentence is said: at most so many words
LEARN_KIND, LEARN_ID = "filmteaser", "length"     # its row on tab Stories: {"short": true, "since": the hour it was said}
DANGER = frozenset("danger dangerous trap fire burn burning crash fall falling collapse explode explosion drown drowning dying die dies dead kill killed storm flood poison bomb monster hunt hunted chase chased caught lost trapped alone dark sink sinking".split())
SOLVED = frozenset("safe saved solved fixed over finally rescued escaped survived answer because".split())
PRONOUN = frozenset("he she it that him her his its they them their this".split())
COMMON = frozenset(("who what why when where how which whose whom will would can could should shall may might must do does did is are was were be been being am has have had not no yes never ever "
                    "a an the and or but if of in on at to from for with without by into onto out off up down over under after before about than then so as "
                    "i me my we us our you your yours he she it they him her his hers its them their theirs this that these those one ones "
                    "only just still really even again next first last left else more most much many all any some every other another own same now here there "
                    "anyone anybody everyone everybody someone somebody nobody nothing something anything everything "
                    "know knows known happen happens happened cost costs pay pays paid say says said tell tells told want wants take takes took get gets got make makes made "
                    "go goes went gone come comes came keep keeps find finds found mean means need needs stop stops let lets give gives gave truth secret price real true").split())      # what is no name and no thing: the rest of a question must stand in the film
LOOK_SYS = ("A stranger has just seen this Short out of a film and nothing else. From the numbered lines the film's narrator speaks, pick the ONE that raises a NEW question for that stranger: understood alone, "
            "a question or a danger it does not solve, and not one the Short has already answered. When none does, write \"line\" yourself: ONE question of at most 8 words in simple English that the Short leaves open and the film "
            "answers (who, what it costs, what nobody knows), made only of people and things in the film's lines below, the answer not given away, not the film's title. "
            "When you picked a line, also write \"then\": what happens NEXT in the film right after that line, as a plain fact of at most 5 words, not how it ends and not the answer, made only of people and things "
            "in the film's lines below (an invented example of the form only: \"THEN THE DRAWING MOVED.\"); empty when you are not sure. "
            'Answer ONLY with JSON: {"pick": the number or null, "line": "the question, or empty when you picked", "then": "what happens next, or empty"}.')


def on(): return S("SCENE_TEASER_ON", bool)


def _narrator(who):
    from whatifs import breath as BR
    return BR._narrator(who)


# ------------------------------------------------------------------ when it is true
def true_now(long_, now=None, short_at=None, status=None):
    """The teaser's words are true: the film is public now, or its public hour lies before the Short's. A film taken back or held: never."""
    st = str((long_ or {}).get("status") or "").upper()
    if any(w in st for w in ("HELD", "TAKEN", "REMOVED", "DELETED", "BACK")): return False
    try:
        from whatifs import publish as PUB
        yt = status if status is not None else (PUB.yt_status(long_["yt_id"]) if str(long_.get("yt_id") or "").strip() else "")
    except Exception: yt = ""
    if yt == "public": return True
    at, then = parse_iso((long_ or {}).get("publish_at")), parse_iso(short_at) if isinstance(short_at, str) else short_at
    return bool(yt in ("private", "unlisted", "") and at and then and at <= then and "publish_at" in long_)


# ------------------------------------------------------------------ how long
def length(now=None):
    """The teaser's seconds: cell SCENE_TEASER_S (2 to 5), or LEARNED_S once strangers were seen to leave at its first second."""
    try: s = float(S("SCENE_TEASER_S", float) or 4.0)
    except (TypeError, ValueError): s = 4.0
    s = min(MOST_S, max(LEARNED_S, s))
    return LEARNED_S if learned_short(now) else s


def leaves(held):
    """From one Short's reading of where people leave ({"tease": [second, share there, share a second later]}): True = most who reached the teaser left within its first second, None = not read."""
    try: d = json.loads(held) if isinstance(held, str) else (held or {})
    except Exception: return None
    t = d.get("tease") if isinstance(d, dict) else None
    if not isinstance(t, list) or len(t) < 3 or t[1] is None or t[2] is None: return None
    try: at, after = float(t[1]), float(t[2])
    except (TypeError, ValueError): return None
    return at > 0 and after < LEAVE_SHARE * at


def learned_short(now=None, rows=None):
    """TRUE when the last LEAVE_N shown Shorts with a teaser each lost most of its viewers in its first second; said once in the log, never a card."""
    from whatifs import lifetime as LIFE
    from whatifs.core import safe_rows
    try: rows = rows if rows is not None else [r for r in safe_rows(LIFE.TAB) if r.get("kind") == "short"]
    except Exception: rows = []
    got = [(str(r.get("published") or ""), leaves(r.get("held"))) for r in rows]
    got = [x for x in sorted(got) if x[1] is not None][-LEAVE_N:]
    short = len(got) >= LEAVE_N and all(x[1] for x in got)
    try:
        from whatifs import setplan as SPL, storyshort as ST
        was = next((json.loads(r.get("json") or "{}") for r in ST.rows(LEARN_KIND) if str(r.get("id")) == LEARN_ID), {})
        if bool(was.get("short")) != short:
            SPL._row(LEARN_KIND, LEARN_ID, now or now_utc(), json=json.dumps({"short": short, "since": iso(now or now_utc())}))
            if short: log(f"Shorts: in the last {LEAVE_N} shown Shorts most who reached the teaser left within its first second: the teaser is now {LEARNED_S:g} seconds", "INFO")
    except Exception: pass
    return short


def went(key, rows, specials=None):
    """How many went on from this Short to its film: the film's views through the link in the Shorts player (SHORTS_CONTENT_LINKS, read day by day for every film already), from this Short's public day to the next Short of the
    same film, at most WENT_DAYS days. None = the film's sources are not read, or it has none. YouTube counts that link only where it is set on the Short in Studio: without it this is 0, whatever the teaser does."""
    from whatifs import brain as BR, scenecut as SC
    from whatifs.core import safe_rows
    sp = {str(r.get("id")): r for r in (specials if specials is not None else safe_rows("Specials"))}; lid = SC.scene_of(sp.get(str(key)) or {}); day = lambda r: BR.pacific_date(parse_iso(r.get("published")))
    film = next((r for r in rows if lid and str(r.get("video_key")) == lid), None); own = next((r for r in rows if str(r.get("video_key")) == str(key)), None)
    if not film or not own or not str(film.get("sources") or "").strip() or not parse_iso(film.get("published")) or not parse_iso(own.get("published")): return None
    a = (day(own) - day(film)).days; later = [(day(r) - day(film)).days for r in rows if r is not own and r.get("kind") == "short" and parse_iso(r.get("published")) and SC.scene_of(sp.get(str(r.get("video_key"))) or {}) == lid]
    b = min([a + WENT_DAYS, *(d for d in later if d > a)])
    return sum(int(d[1]) for d in json.loads(film["sources"]).get("SHORTS_CONTENT_LINKS") or [] if a <= int(d[0]) < b)


LEARN_EACH = 6                                    # JOB 116: after so many read Shorts of each pointer, the one that sends more on to the film gets two turns of three, never all
END_WORDS = {**POINTERS, "sub": "SUBSCRIBE.", "follow": "FOLLOW."}


def end_reading(rows, specials=None, mark="tease_end"):
    """JOB 116: per last row (turns tease_end), of 1,000 views of its read Shorts how many went on to the film (went: the film's views through the Shorts player's link) and how many subscribed
    (subscribersGained of that Short, day by day in its Lifetime row's days): {end: {"n", "went" (None = no film's sources read), "subs"}}."""
    from whatifs.core import safe_rows
    specials = specials if specials is not None else safe_rows("Specials"); turn = {str(r.get("id")): str(r.get("turns") or "") for r in specials}; got = {}
    for r in rows:
        m = re.search(rf"(?:^|;){mark}=(\w+)", turn.get(str(r.get("video_key")), ""))
        if not m or r.get("kind") not in (None, "", "short"): continue
        try:
            days = json.loads(r.get("days") or "[]"); v = sum(float(d[1]) for d in days); subs = sum(float(d[5]) for d in days if len(d) > 5)
            n = json.loads(r.get("held") or "{}").get("went")
        except (ValueError, TypeError, AttributeError, IndexError): continue
        if n is None:
            try: n = went(r.get("video_key"), rows, specials)
            except Exception: n = None
        if v: got.setdefault(m[1], []).append((n, subs, v))
    out = {}
    for e, x in got.items():
        seen = [(n, v) for n, _s, v in x if n is not None]
        out[e] = {"n": len(x), "went": 1000 * sum(n for n, _v in seen) / sum(v for _n, v in seen) if seen else None, "subs": 1000 * sum(s for _n, s, _v in x) / sum(v for _n, _s, v in x)}
    return out


def better_pointer(reading):
    """The pointer that sends more viewers on to the film once LEARN_EACH Shorts of each are read (more subscribers break a tie), None = not yet or alike."""
    a, b = reading.get("p1"), reading.get("p2")
    if not a or not b or min(a["n"], b["n"]) < LEARN_EACH: return None
    key = lambda e: (e["went"] or 0.0, e["subs"])
    return None if key(a) == key(b) else "p1" if key(a) > key(b) else "p2"


def meta_reading(release=None, specials=None):
    """K85: each place apart: per last row of Meta's own file (turns meta_end: full | rest, "" = the question alone) the middle count of plays at hour 48 on Instagram and on Facebook: {(place, end): (Shorts read, plays)}."""
    import statistics
    from whatifs.core import safe_rows
    turn = {str(r.get("id")): str(r.get("turns") or "") for r in (specials if specials is not None else safe_rows("Specials"))}; got = {}
    for r in release if release is not None else safe_rows("Release_Sheet"):
        m = re.search(r";meta_end=(\w*)", turn.get(str(r.get("id")), "")); p = r.get("platform")
        try: n = json.loads(r.get("plays") or "{}").get("48")
        except (ValueError, TypeError, AttributeError): continue
        if m and p in ("instagram", "facebook") and n is not None: got.setdefault((p, m[1]), []).append(float(n))
    return {k: (len(v), statistics.median(v)) for k, v in got.items()}


def went_line(rows):
    """The weekly mail: of 1,000 views of a Short how many went on to its film, with a question in letters on its teaser and without one; [] until LEAVE_N Shorts of each kind are read and somebody went.
    JOB 116: and per last row with LEARN_EACH read Shorts, how many went on and how many subscribed."""
    from whatifs.core import safe_rows
    specials = safe_rows("Specials"); out = []
    for e, x in sorted(end_reading(rows, specials).items()):
        if e in END_WORDS and x["n"] >= LEARN_EACH:
            out.append(f"Of 1,000 views of a Short ending on '{END_WORDS[e]}' " + (f"{x['went']:.1f} went on to its film" if x["went"] is not None else "who went on is not read") + f" and {x['subs']:.1f} subscribed ({x['n']} Shorts)")
    for (place, e), (n, plays) in sorted(meta_reading(specials=specials).items()):
        if n >= LEARN_EACH: out.append(f"On {place.capitalize()} a Short ending on " + {"full": f"'{META_FULL}'", "rest": f"'{META_FOLLOW}'", "send": "the send line"}.get(e, "its question alone") + f" had {plays:,.0f} plays after two days ({n} Shorts)")
    turn = {str(r.get("id")): str(r.get("turns") or "") for r in specials}; got = {"1": [], "0": []}
    for r in rows:
        m = re.search(r"(?:^|;)tease_ask=([01])", turn.get(str(r.get("video_key")), ""))
        try: n = json.loads(r.get("held") or "{}").get("went"); v = sum(float(d[1]) for d in json.loads(r.get("days") or "[]"))
        except (ValueError, TypeError, AttributeError): continue
        if m and n is not None and v: got[m[1]].append((n, v))
    if min(map(len, got.values())) < LEAVE_N or not any(n for x in got.values() for n, _v in x): return out
    per = {k: 1000 * sum(n for n, _v in x) / sum(v for _n, v in x) for k, x in got.items()}
    return [f"Of 1,000 views of a Short {per['1']:.1f} went on to its film where its teaser asks a question in letters, {per['0']:.1f} where it does not"] + out


def start(video_key):
    """The second a Short's teaser begins, from its row (turns tease_at), 0 = it has none."""
    try:
        from whatifs.core import safe_rows
        r = next((r for r in safe_rows("Specials") if str(r.get("id")) == str(video_key)), {})
        m = re.search(r"(?:^|;)tease_at=([0-9.]+)", str(r.get("turns") or ""))
        return float(m[1]) if m else 0.0
    except Exception: return 0.0


# ------------------------------------------------------------------ the sentence
def _words(t): return re.findall(r"[A-Za-z']+", str(t or ""))


def alone(text, names=()):
    """Understood without the film: no he, she, it or that before its person is named in it."""
    w = _words(text); named = {str(n).lower() for n in names if n}
    from whatifs import scenecut as SC
    for i, x in enumerate(w):
        lw = x.lower()
        if lw in PRONOUN and not any(y.lower() in SC.PERSON_WORDS or y.lower() in named or (k > 0 and y[:1].isupper() and y.lower() not in PRONOUN) for k, y in enumerate(w[:i])): return False
    return True


def opens_up(line):
    """It ends on a question, or on a danger it does not solve."""
    said = str(line.get("say") or "").strip().rstrip("\"')]} ")
    if line.get("answer") or line.get("pay"): return False
    if said.endswith("?"): return True
    w = {x.lower() for x in _words(said)}
    return bool((w & DANGER or line.get("danger")) and not w & SOLVED)


def sentences(script, voice, p, used=(), film_s=None, most=SAY_S[1]):
    """The narrator's lines a teaser may say, best first (at most LOOK_MOST): [{"line", "t0", "t1", "text"}]."""
    from whatifs import scenecut as SC
    lines = script.get("lines") or []; at = SC.times(voice)
    end = film_s if film_s else max([b for _a, b in at.values()] or [0.0])
    mine = set(range(int(p.get("i", 0)), int(p.get("j", -1)) + 1)) | ({p["w"]} if p.get("pre") and isinstance(p.get("w"), int) else set())
    names = [x for l in lines for x in [l.get("who")] if x and not _narrator(x)] + list((script.get("names") or []))
    out = []
    for k, (a, b) in sorted(at.items()):
        if k >= len(lines) or k in mine or k in set(used): continue
        l = lines[k]
        if not _narrator(l.get("who")) or not SAY_S[0] <= b - a <= min(SAY_S[1], most) or b > EARLY * end: continue
        if not opens_up(l) or not alone(l.get("say"), names): continue
        out.append({"line": k, "t0": round(a, 3), "t1": round(b, 3), "text": str(l.get("say") or "").strip()})
    out.sort(key=lambda c: (not c["text"].rstrip("\"')]} ").endswith("?"), -len({x.lower() for x in _words(c["text"])} & DANGER), c["t0"]))
    return out[:LOOK_MOST]


def _root(w):
    """A word without its ending, so that kettle's and kettles are the kettle."""
    w = re.sub(r"'s?$", "", w.lower()); w = w[:-3] + "y" if w.endswith("ies") and len(w) > 4 else re.sub(r"(?<=\w{3})(ing|ed|es|s)$", "", w); return w.rstrip("e") or w


def told(script, p):
    """What this Short itself says, in a few lines."""
    lines = script.get("lines") or []; mine = [p["w"]] if p.get("pre") and isinstance(p.get("w"), int) else []; mine += [k for k in range(int(p.get("i", 0)), int(p.get("j", -1)) + 1) if k not in mine]
    return "\n".join(str(lines[k].get("say") or "").strip() for k in mine if 0 <= k < len(lines))


def _open_lines(script, voice, film_s=None):
    """The numbers of the film's lines a teaser may lean on: the first four fifths, none that gives its answer."""
    from whatifs import scenecut as SC
    at = SC.times(voice); end = film_s or max([b for _a, b in at.values()] or [0.0])
    return [k for k, l in enumerate(script.get("lines") or []) if k in at and at[k][1] <= EARLY * end and not (l.get("answer") or l.get("pay") or l.get("climax"))]


def rest(script, voice, p, film_s=None):
    """The film's other lines the look may make its question of: what follows this Short first, then what came before it, at most REST_MOST letters."""
    i, j = int(p.get("i", 0)), int(p.get("j", -1)); free = [k for k in _open_lines(script, voice, film_s) if not i <= k <= j]; out, n = [], 0
    for k in [k for k in free if k > j] + [k for k in free if k < i]:
        say = str(script["lines"][k].get("say") or "").strip(); n += len(say) + 1
        if n > REST_MOST: break
        out.append(say)
    return "\n".join(out)


def question(text, script, voice, p, title="", taken=(), film_s=None):
    """The look's own question when the program lets it stand, else "": one question of at most ASK_WORDS words, every name and thing of it in the film's first four fifths, not the title, not said in this Short, not asked by another one."""
    from whatifs import packaging as PK
    q = " ".join(str(text or "").split()) if isinstance(text, str) else ""; w = _words(q); bare = lambda x: " ".join(_words(x)).lower()
    if not q.isascii() or not re.fullmatch(r"[A-Za-z0-9 ,'-]+\?", q) or not 3 <= len(q.split()) <= ASK_WORDS: return ""
    lines = script.get("lines") or []; has = {_root(x) for k in _open_lines(script, voice, film_s) for x in [*re.findall(r"[A-Za-z0-9']+", str(lines[k].get("say") or "")), *_words("" if _narrator(lines[k].get("who")) else lines[k].get("who"))]}
    if any(x.lower() not in COMMON and _root(x) not in has for x in re.findall(r"[A-Za-z0-9']+", q)): return ""
    if bare(q) in {bare(title), *map(bare, taken)} or f" {bare(q)} " in f" {bare(told(script, p))} " or PK.ad_risk(q): return ""
    return q if w else ""


def then_of(text, script, voice, p, title="", taken=(), film_s=None):
    """JOB 116: the look's "then" when the program lets it stand, else "": a fact of at most THEN_WORDS words in capitals, every name and thing of it in the film's first four fifths, not the title, not said in this Short, not another Short's, safe for ads."""
    from whatifs import packaging as PK
    q = " ".join(str(text or "").split()).rstrip(".") if isinstance(text, str) else ""; bare = lambda x: " ".join(_words(x)).lower()
    if not q or not q.isascii() or not re.fullmatch(r"[A-Za-z0-9 ,'-]+", q) or not 2 <= len(q.split()) <= THEN_WORDS: return ""
    lines = script.get("lines") or []; has = {_root(x) for k in _open_lines(script, voice, film_s) for x in [*re.findall(r"[A-Za-z0-9']+", str(lines[k].get("say") or "")), *_words("" if _narrator(lines[k].get("who")) else lines[k].get("who"))]}
    if any(x.lower() not in COMMON and _root(x) not in has for x in re.findall(r"[A-Za-z0-9']+", q)): return ""
    if bare(q) in {bare(title), *map(bare, taken)} or f" {bare(q)} " in f" {bare(told(script, p))} " or PK.ad_risk(q): return ""
    return q.upper() + "."


def look(cands, lid, long_title="", ask=None, told="", rest=""):
    """ONE cheap look picks the best sentence, or writes the question no sentence asks: (line or None, asked, its question or "", what happens next or ""). It reads what this Short has told. Booked in the film's own stop; no room or a failed call = neither."""
    if not cands and not rest: return None, False, "", ""
    from whatifs import comicfilm as CF, comicwrite as CW, governor as G, models as M, scenecut as SC
    prompt = (f"Film: {long_title or 'untitled'}\nThis Short tells:\n{told[-TOLD_MOST:]}\n\nThe narrator's lines to pick from:\n" + ("\n".join(f"[{n}] {c['text'][:200]}" for n, c in enumerate(cands)) or "none")
              + f"\n\nOther lines of the film:\n{rest}")
    try: need = CW.most(LOOK_ROLE, LOOK_SYS, prompt, LOOK_TOKENS)
    except Exception: need = CW.price(LOOK_ROLE, LOOK_TOKENS)
    if CF._had(lid) + need > SC._film_stop(lid) + 1e-9: log(f"teaser of {lid}: no room in the film's stop for its look: no sentence", "INFO", lid); return None, False, "", ""
    ok, why = G.extras_allowed(need, kind="film", ref=lid)
    if not ok: log(f"teaser of {lid}: no look ({scrub(why)[:100]}): no sentence", "INFO", lid); return None, False, "", ""
    try:
        raw = ask(LOOK_ROLE, LOOK_SYS, prompt) if ask else M.ask(LOOK_ROLE, LOOK_SYS, prompt, want_json=True, max_tokens=LOOK_TOKENS, temperature=0.2, episode=lid, fake_key="filmteaser_look")
        d = M.parse_json(raw) if isinstance(raw, str) else raw; d = d if isinstance(d, dict) else {}; n = d.get("pick")
        return (cands[n]["line"] if isinstance(n, int) and not isinstance(n, bool) and 0 <= n < len(cands) else None), True, d.get("line") or "", d.get("then") or ""
    except Exception as x:
        log(f"teaser of {lid}: its look failed ({type(x).__name__}: {scrub(x)[:100]}): no sentence", "WARN", lid); return None, True, "", ""


# ------------------------------------------------------------------ the picture
def motion(path, a, b, vf=None):
    """How clearly the picture moves from second a to b: the largest mean grey change between pictures a quarter second apart (0 = still or unreadable)."""
    import numpy as np
    frames = []; t = a
    while t < b - 1e-6 and len(frames) < 12:
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf", (vf + "," if vf else "") + "scale=96:96,format=gray", "-f", "rawvideo", "-"], capture_output=True, timeout=120)
        if len(r.stdout) == 96 * 96: frames.append(np.frombuffer(r.stdout, np.uint8).astype(float))
        t += 0.25
    return max([float(np.abs(x - y).mean()) for x, y in zip(frames, frames[1:])] or [0.0])


def danger_line(script, voice, p, film_s, used=(), most=MOST_S - HUSH_S - TAIL_S):
    """K86: ONE recorded line of the film's next danger: the first after this Short that the paper marks "danger" (never its answer), short enough; from the film's own voice, free. None = none."""
    from whatifs import scenecut as SC
    lines = script.get("lines") or []; spoken = {int(u["line"]) for u in voice.get("units") or [] if u.get("words")}
    for k, (a, b) in sorted(SC.times(voice).items()):
        if k <= int(p.get("j", -1)) or k >= len(lines) or k not in spoken or k in set(used): continue
        l = lines[k]
        if not l.get("danger") or l.get("answer") or l.get("pay") or l.get("climax") or b > EARLY * film_s or not 0.4 <= b - a <= most: continue
        return {"line": k, "t0": round(a, 3), "t1": round(b, 3), "who": str(l.get("who") or "")}
    return None


def hearer(script, voice, speaker, L, film_s, moves=None, film="", seen_s=(0.0, 0.0)):
    """K86: the second of the film where a face is shown that is not the speaker's: a face that hears the line. None = none is known."""
    from whatifs import scenecut as SC
    me = "" if _narrator(speaker) else str(speaker).strip().casefold(); got = []
    painted = (script.get("painted") or {}).get("shots") or []
    try:
        if painted:
            from whatifs import paintfilm as PF
            for (a, _b), s in zip(PF.shot_times(script, voice), painted):
                seen = [str(s.get("whose") or "")] + [str(x.get("name") if isinstance(x, dict) else x) for x in (s.get("flow") or {}).get("who") or []]
                if any(x.strip() and x.strip().casefold() != me for x in seen): got.append(a)
        elif isinstance(script.get("kit3d"), dict) and S("KIT_SEEN_ON", bool):      # a 3D film: the faces its paper shows
            from whatifs import kit3d as KT
            got = KT.faces_seen(script, voice, me)
        elif rows := script.get("rows") or []:
            spans = SC._spans(script, voice)
            for _k, (a, _b) in sorted(SC.times(voice).items()):
                ks = SC._within(spans, round(a * SC.FPS), round((a + L) * SC.FPS))
                if any(q.get("face") and str(q.get("person") or "").casefold() != me for i in ks[:1] for q in rows[i].get("who") or [] if isinstance(q, dict)): got.append(a)
    except Exception: return None
    for a in got:
        if a + L > EARLY * film_s or _marks(script, voice, a, a + L) < 0 or (a < seen_s[1] and a + L > seen_s[0]): continue      # never a picture this Short has just shown
        if film and moves and moves(film, a, a + L) < MOVE_LEAST: continue
        return round(a, 3)
    return None


def by_turn(rows=None, life=None):
    """K86: "danger" or "ask": by turns over the Shorts where a danger line stood ready; once LEARN_EACH of each are read, the one that sends more on to the film gets two turns of three."""
    from whatifs.core import safe_rows
    rows = rows if rows is not None else safe_rows("Specials")
    used = [m[1] for r in sorted(rows, key=lambda r: str(r.get("ts") or "")) if (m := re.search(r"(?:^|;)tease_by=(danger|ask)\b", str(r.get("turns") or "")))]
    try:
        from whatifs import lifetime as LIFE
        read = end_reading(life if life is not None else [r for r in safe_rows(LIFE.TAB) if r.get("kind") == "short"], rows, mark="tease_by")
        a, b = read.get("danger"), read.get("ask"); key = lambda e: (e["went"] or 0.0, e["subs"])
        best = None if not a or not b or min(a["n"], b["n"]) < LEARN_EACH or key(a) == key(b) else "danger" if key(a) > key(b) else "ask"
    except Exception: best = None
    if best: return ("ask" if best == "danger" else "danger") if used[-2:] == [best, best] else best
    return "ask" if used and used[-1] == "danger" else "danger"


def _marks(script, voice, a, b):
    """What the film's paper marks in seconds a to b: deeds of its shots, strong faces, lines of danger or deed; -1 where its answer lies."""
    from whatifs import scenecut as SC
    lines = script.get("lines") or []; at = SC.times(voice); score = 0.0
    for k, (x, y) in at.items():
        if y <= a or x >= b or k >= len(lines): continue
        l = lines[k]
        if l.get("answer") or l.get("pay") or l.get("climax"): return -1.0
        score += 2 * bool(l.get("danger") or l.get("strike") or l.get("hurt")) + (str(l.get("tone") or "").lower() in SC.HOT_TONES)
    try:
        rows = script.get("rows") or []; sp = SC._spans(script, voice) if rows else []
        for k in SC._within(sp, round(a * SC.FPS), round(b * SC.FPS)):
            r = rows[k]; score += SC.deeds([r]) + 2 * any(q.get("face") in SC.STRONG for q in r.get("who") or [])
    except Exception: pass
    return score


def film_windows(script, voice, p, L, film_s, taken=()):
    """[(score, start)] of windows of the film L seconds long, best first: outside this Short and the spans in `taken`, inside the first four fifths, never where its answer lies."""
    from whatifs import scenecut as SC
    at = SC.times(voice); spans = [(float(p["t0"]), float(p["t1"]))] + [tuple(x) for x in taken]; out = []
    for x in sorted({round(v[0], 2) for v in at.values()}):
        a = max(0.0, x); b = a + L
        if b > EARLY * film_s or any(b > u and a < v for u, v in spans): continue
        s = _marks(script, voice, a, b)
        if s >= 0: out.append((s, a))
    return sorted(out, key=lambda z: (-z[0], z[1]))


def choose_picture(lid, st, p, script, voice, src, L, film_s, fetch=None, moves=None):
    """Where the teaser's picture comes from: {"way": "a", "ep", "skip", "film_at"} | {"way": "b", "pic", "film_at"} | {"way": "c", "film_at"} | None."""
    from whatifs import setfilm as SF
    moves = moves or motion
    others = [x for x in st.get("made") or [] if x.get("ep") != p.get("ep") and not x.get("failed") and isinstance(x.get("kept"), dict)]
    others.sort(key=lambda x: -_marks(script, voice, float(x["kept"].get("t0", 0)), float(x["kept"].get("t1", 0))))
    for x in others:      # (a) an upright moving scene made for another Short of this film
        k = x["kept"]; t0, t1 = float(k.get("t0", 0)), float(k.get("t1", 0))
        try: there = "silent" in SF._rows({"id": x["ep"]})
        except Exception: there = False
        if not there: continue
        path = (fetch or _fetch_silent)(x["ep"], src)
        if not path: continue
        tries = sorted(((s, o) for o in [n * 1.0 for n in range(0, max(1, int(t1 - t0 - L) + 1))] if t0 + o + L <= EARLY * film_s and (s := _marks(script, voice, t0 + o, t0 + o + L)) >= 0), key=lambda z: (-z[0], z[1]))
        for _s, o in tries[:4]:
            if moves(path, o, o + L) >= MOVE_LEAST: return {"way": "a", "ep": x["ep"], "skip": round(o, 3), "film_at": round(t0 + o, 3), "path": path}
    for x in others:      # (b) a tall painting of another Short, with the slow push the program already has
        k = x["kept"]; t0 = float(k.get("t0", 0))
        if t0 + L > EARLY * film_s: continue
        pics = list(((k.get("flow_up") or {}).get("fields") or {}).values())
        for pic in pics:
            path = os.path.join(src, pic)
            if not os.path.isfile(path) and fetch is None:
                try:
                    from whatifs import skins as SK
                    os.makedirs(os.path.dirname(path), exist_ok=True); SK._fetch(os.path.basename(pic), path)
                except Exception: pass
            if os.path.isfile(path): return {"way": "b", "pic": pic, "film_at": round(t0, 3), "ep": x["ep"]}
    film = os.path.join(src, "film.mp4"); taken = [(float(x["kept"]["t0"]), float(x["kept"]["t1"])) for x in others if "t0" in x["kept"]]
    for _s, a in film_windows(script, voice, p, L, film_s, taken)[:6]:      # (c) the film's own moving scene, whole, as a window
        if moves(film, a, a + L) >= MOVE_LEAST: return {"way": "c", "film_at": round(a, 3)}
    return None


def _fetch_silent(ep, src):
    from whatifs import setfilm as SF
    d = os.path.join(src, f"tease_{ep}"); os.makedirs(d, exist_ok=True)
    try: SF._back({"id": ep}, d, "silent")
    except Exception as x: log(f"teaser: the upright scene of {ep} did not come down ({type(x).__name__})", "WARN", ep); return ""
    f = os.path.join(d, "silent.mp4"); return f if os.path.isfile(f) else ""


def _rate(path):
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60)
        n, d = (int(x) for x in r.stdout.strip().split("/")); return n / d if d else 30.0
    except Exception: return 30.0


WINDOW_VF = ("[0:v]split[b][f];[b]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=40:2,eq=brightness=-0.28:saturation=0.8[bb];"
             "[f]scale=1080:-2[ff];[bb][ff]overlay=0:(H-h)/2-140,format=yuv420p,fps={fps}[v]")      # the window sits a little above the middle: the captions and the one line stand under it


def draw(t, src, wd, fps, draw_painting=None):
    """The teaser's silent picture, 1080 x 1920, t["s"] seconds at the story's rate: its path."""
    out = os.path.join(wd, "tease.mp4"); L = float(t["s"]); way = t["way"]
    from whatifs import truecolour as TC      # job 117 lesson 7
    enc = ["-t", f"{L:.3f}", "-an", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out]
    if way == "a":
        path = t.get("path") if t.get("path") and os.path.isfile(t["path"]) else _fetch_silent(t["ep"], src)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t['skip']:.3f}", "-i", path, "-vf", TC.lead(path) + "," + f"scale=1080:1920,tpad=stop_mode=clone:stop_duration={L + 1:.2f},fps={fps:g}", *enc], check=True, timeout=600)
    elif way == "b":
        if draw_painting: draw_painting(t, src, out, fps)
        else:
            from whatifs import flowplan as FP, paintcut as PC, paintshot as PS
            Q = PS.film([PS.place(t["pic"])], secs=L, camera={"push": [1, 1]}, w=1080, h=1920, fps=round(fps) or 30)      # as flowplan.short stands an upright painting: set down, slowly pushed in
            Q["layers"][0]["shift"] = [0, FP._lower(os.path.join(src, t["pic"]))]
            PC.draw([Q], src, wd, out)
    else:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t['film_at']:.3f}", "-i", os.path.join(src, "film.mp4"), "-filter_complex", WINDOW_VF.format(fps=f"{fps:g}") + f";[v]tpad=stop_mode=clone:stop_duration={L + 1:.2f}[o]", "-map", "[o]", *enc], check=True, timeout=600)
    return out


def _join_picture(story, tease, fps, out):
    """The story's silent picture, then the teaser's: one file, no black between them."""
    from whatifs import truecolour as TC      # job 117 lesson 7
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", story, "-i", tease, "-filter_complex", f"[0:v]{TC.lead(story)},fps={fps:g},setsar=1,format=yuv420p[a];[1:v]{TC.lead(tease)},fps={fps:g},scale=1080:1920,setsar=1,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]",
                    "-map", "[v]", "-an", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], check=True, timeout=900)
    return out


# ------------------------------------------------------------------ the sound
def _pieces(t, total):
    """[(from, to, seconds)] of the film's sound: the teaser's sentence after LEAD_S, filled to its length."""
    if t.get("line") is None: return [(0.0, 0.0, t["s"])]
    lead = float(t.get("lead") or LEAD_S)
    return [(0.0, 0.0, lead), (t["t0"], t["t1"], round(t["s"] - lead, 4))]


def sound(src, parts, t, wd, total):
    """(mix, voices): the story's own pieces, then the teaser's sentence; the film's own sound of the teaser's scene comes up RING_S under the story's end. The whole at the Shorts' loudness."""
    from whatifs import scenecut as SC
    film, vo = os.path.join(src, "film.mp4"), os.path.join(src, "voice.wav")
    talk = SC.cut_sound(film, list(parts) + _pieces(t, total), os.path.join(wd, "tease_talk.wav"))
    a = max(0.0, float(t["film_at"]) - RING_S); bed = SC.cut_sound(film, [(0.0, 0.0, round(total - RING_S, 4)), (a, a + t["s"] + RING_S, round(t["s"] + RING_S, 4))], os.path.join(wd, "tease_bed.wav"))
    db = HUSH_BED_DB if t.get("lead") else BED_DB if t.get("line") is not None else BED_ALONE_DB; raw = os.path.join(wd, "tease_mix.raw.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", talk, "-i", bed, "-filter_complex",
                    f"[1:a]volume={db:g}dB,afade=t=in:st={max(0.0, total - RING_S):.3f}:d={RING_S + 0.3:.3f}[b];[0:a][b]amix=inputs=2:normalize=0:duration=first,aresample=48000[o]", "-map", "[o]", raw], check=True, timeout=600)
    mix = SC.cut_sound(raw, [(0.0, total + t["s"], total + t["s"])], os.path.join(wd, "mix.wav"), loud=True)
    voices = SC.cut_sound(vo, list(parts) + _pieces(t, total), os.path.join(wd, "voice.wav"))
    for f in (talk, bed, raw):
        try: os.remove(f)
        except OSError: pass
    return mix, voices


def unit(t, voice, script, total):
    """The teaser's sentence on the Short's clock, as scenecut.units gives a line; None = none is said."""
    if t.get("line") is None: return None
    u = next((u for u in voice["units"] if int(u["line"]) == int(t["line"]) and u.get("words")), None)
    if not u: return None
    shift = total + float(t.get("lead") or LEAD_S) - float(t["t0"]); words = [{"w": w["w"], "s": round(w["s"] + shift, 3), "e": round(w["e"] + shift, 3)} for w in u["words"]]
    return {"line": int(t["line"]), "who": u.get("who") or "", "text": str(script["lines"][int(t["line"])]["say"]), "start": words[0]["s"], "end": words[-1]["e"], "words": words, "tease": True}


def _arrow(px, m):
    """A drawn arrow pointing down, as tall as the capitals at ASS size px: an ASS drawing (libass gives it the letters' own colour and edge, no font needs a symbol for it) and its width."""
    from whatifs import shortab as AB
    h = max(8, round(float(m.get("ratio") or AB.RATIO_SAFE) * px)); w = max(6, round(h * 0.8)); s0, s1, k = round(w * 0.34), round(w * 0.66), round(h * 0.5)
    return f"{{\\p1}}m {s0} 0 l {s1} 0 l {s1} {k} l {w} {k} l {w // 2} {h} l 0 {k} l {s0} {k}{{\\p0}} ", w + round(0.3 * px)


def _letters(text, a, b, y=WORDS_Y, most=WORDS_PX, arrow=False, cut=""):
    """Words over the teaser's scene, as scenecut.captions takes a small writing: ((from, to, words, x, y, anchor), the rows' height). Each row stays inside the free width: the right 15 per cent holds the apps' buttons.
    A question longer than ASK_ROW letters, or a row that would be set under the size a phone can read (read_px), stands in two rows (three if need be); arrow = a drawn arrow down before the last row."""
    from whatifs import scenecut as SC, shortab as AB
    W, H = SC.SIZE; m = AB.measure(H); room = W - 2 * SC.EDGE; most = max(most, read_px(m)); extra = _arrow(most, m)[1] if arrow else 0      # JOB 116: never designed under what a phone reads
    fit = lambda rows: min(AB._fit(r, most, room - (extra if k == len(rows) - 1 else 0), W, H, m) for k, r in enumerate(rows))
    rows = text.split("\\N")
    if cut and fit(rows) < read_px(m): rows = cut.split("\\N")
    if len(rows) == 1 and " " in text and (len(text) > ASK_ROW and text.endswith("?") or fit(rows) < read_px(m)):
        w = text.split(); cuts = lambda n: [[" ".join(w[a:b]) for a, b in zip((0, *c), (*c, len(w)))] for c in itertools.combinations(range(1, len(w)), n - 1)]
        for n in range(2, min(3, len(w)) + 1):      # two rows, three where two would still be set under what a phone reads: the widest row as narrow as it can be
            rows = max(cuts(n), key=fit)
            if fit(rows) >= read_px(m): break
    px = fit(rows)
    if arrow: rows[-1] = _arrow(px, m)[0] + rows[-1]
    return (round(a, 3), round(b, 3), f"{{\\fs{px}\\b1\\1a&H00&\\3a&H00&\\bord5}}" + "\\N".join(rows), 540, int(y), 2), round(len(rows) * px * LINE_H)


READ_640 = 11                                     # JOB 116: a row's capitals are at least so many pixels tall on a phone picture 360 x 640


def read_px(m):
    """The least ASS size at which the capitals stand READ_640 pixels tall once the 1080 x 1920 picture is shown at 360 x 640 (the measured height of the capitals per size)."""
    from whatifs import shortab as AB
    return int(-(-READ_640 * 3 // float(m.get("ratio") or AB.RATIO_SAFE)))


def asks(t):
    """The question that stands in letters on this teaser: only where no narrator speaks, and only with the time to read it."""
    return str(t.get("ask") or "") if t.get("way") and t.get("line") is None and float(t.get("s") or 0) >= LEAST_S else ""


def pointer_turn(rows=None, life=None):
    """Which of the two pointers this Short carries: by turns over the channel's Shorts (their turns keep tease_end); once LEARN_EACH of each are read, the one that sends more on gets two turns of three, never all."""
    from whatifs.core import safe_rows
    rows = rows if rows is not None else safe_rows("Specials")
    used = [m[1] for r in sorted(rows, key=lambda r: str(r.get("ts") or "")) if (m := re.search(r"(?:^|;)tease_end=(p[12])\b", str(r.get("turns") or "")))]
    try:
        from whatifs import lifetime as LIFE
        best = better_pointer(end_reading(life if life is not None else [r for r in safe_rows(LIFE.TAB) if r.get("kind") == "short"], rows))
    except Exception: best = None
    if best: return ("p2" if best == "p1" else "p1") if used[-2:] == [best, best] else best
    return "p2" if used and used[-1] == "p1" else "p1"


def places():
    """Where this Short's one file goes (release.py sends the master, byte for byte, to every platform that is connected): YouTube, and Instagram and Facebook while Meta is."""
    try:
        from whatifs import publish as PUB
        return ("youtube", "instagram", "facebook") if PUB.meta_ready() else ("youtube",)
    except Exception: return ("youtube", "instagram", "facebook")      # not known: the words must be true everywhere


def last_row(where, then):
    """The reason to follow where no pointer is true: "SUBSCRIBE." on YouTube, "FOLLOW." on Instagram and Facebook, "" where one file serves both (neither word is true on all) or nothing follows it."""
    words = {"SUBSCRIBE." if x == "youtube" else "FOLLOW." for x in where}
    return words.pop() if then and len(words) == 1 else ""


def end_of(t):
    """JOB 116: which last row this Short's file for YouTube carries, decided once with its teaser: a pointer (p1 | p2) only where it is true - its film public at the Short's hour (no teaser otherwise: plan), its Related video
    sure to be set (cell RELATED_LINK_SURE: a person sets it in Studio); else "sub"; "follow" where it goes to Instagram and Facebook alone. K85: while Meta is connected those two get a file of their own (scenecut.for_meta),
    so YouTube keeps its pointer; only where that file could not be made does one file go everywhere: "all", no word that is not true on each."""
    if "youtube" not in places(): return "follow"
    return (t.get("ptr") or "p1") if S("RELATED_LINK_SURE", bool) else "sub"


META_FULL = "FULL FILM: LINK IN PROFILE"           # JOB K85: Meta's true row where IG_PROFILE_LINK_SURE says the link stands in the profile now
META_FOLLOW = "FOLLOW: THE REST IS COMING"          # JOB K85: Meta's true row where IG_PROFILE_LINK_SURE is not true but more is sure to come (rest_coming)
META_CUT = {META_FULL: "FULL FILM:\\NLINK IN PROFILE", META_FOLLOW: "FOLLOW:\\NTHE REST IS COMING"}


def rest_coming():
    """Is more sure to come? A hand says so (cell FOLLOW_REST_SURE), or a next long film is written, ordered or in the making on tab Stories."""
    if S("FOLLOW_REST_SURE", bool): return True
    try:
        from whatifs import comicfilm as CF
        return any(not str(r.get("short_id") or "").strip() for r, _d in CF.papers())
    except Exception: return False


def meta_row():
    """JOB K85: Meta's one true row: FULL FILM: LINK IN PROFILE only where the cell IG_PROFILE_LINK_SURE says the link stands in the profile, else FOLLOW: THE REST IS COMING only where more is sure to come
    (rest_coming), else "" (the question or the "then" stands alone). Never YouTube's own buttons (SUBSCRIBE, the Related pointer)."""
    return META_FULL if S("IG_PROFILE_LINK_SURE", bool) else META_FOLLOW if rest_coming() else ""


def needs_meta_file(p):
    """JOB K85: True only where this Short's teaser must carry a second, Meta-only file: its teaser stands (`tease.way`) and its one master would otherwise go to YouTube, Instagram and Facebook together
    (release.py sends the master, byte for byte, to every place that is connected). A Short with no teaser, or whose master goes to YouTube alone, keeps one file."""
    t = (p or {}).get("tease") or {}
    return bool(t.get("way")) and set(places()) == {"youtube", "instagram", "facebook"}


def ending_for(place, t):
    """JOB K85: the teaser's last words for one place: YouTube exactly as job 116 made it (`ending`); Meta (Instagram, Facebook, one shared file) carries the same question or "then" and, in the same
    size and place, Meta's own true row (`meta_row`) instead of YouTube's pointer/SUBSCRIBE/FOLLOW - never one of those words, never a word asking for a comment, a tag or a like."""
    if place != "meta": return ending(t)
    q = asks(t).upper(); then = str(t.get("then") or "") if t.get("line") is not None and not q else ""; row = meta_row()
    return q or then, ("full" if row == META_FULL else "send" if t.get("send") else "rest" if row else "")


def ending(t):
    """The teaser's last words: (the large row, or "", and the id of the last row that stands: p1 | p2 | sub | follow | ""). JOB 116: never a label - no FULL FILM, no channel name. The large row is its question,
    else, where its narrator's sentence is said, what happens next ("then"); with no true pointer the reason to follow goes before the "then", never alone."""
    q = asks(t).upper(); then = str(t.get("then") or "") if t.get("line") is not None and not q else ""; end = t.get("end") or end_of(t)
    if end in POINTERS: return q or then, end
    if t.get("send") and end in ("follow", "all"): return q or then, "send"      # this file is the Reel too: one ask, and it is the send line
    word = last_row({"youtube"} if end == "sub" else {"instagram", "facebook"} if end == "follow" else {"youtube", "instagram"}, then)
    if word and (joke := str(t.get("sub") or "")):      # the story's own ask in place of the bare word
        from whatifs import scenecut as SC
        joke = (joke if word == "SUBSCRIBE." else re.sub(r"(?i)\bsubscribe\b", "follow", joke)).upper(); word = SC._two_rows(joke) if len(joke) > ASK_ROW and " " in joke else joke
    return q or (f"{word}\\N{then}" if word else then), (end if word else "")


def words_line(t, total, place="youtube"):
    """The teaser's rows, from its first picture to its last, for one place (JOB K85: "youtube" | "meta"; default unchanged from job 116): the large row (its question, "then", or Meta's true row) and,
    on YouTube only, under it, smaller, the pointer with its drawn arrow; [] = nothing stands."""
    a, b = total, total + float(t["s"]); big, end = ending_for(place, t); out, y = [], WORDS_Y
    if send := str(t.get("send") or "").upper() if end == "send" or place == "meta" else "":      # 2 Jan 2027: the Reel's LAST row, under everything else
        from whatifs import scenecut as SC
        row, h = _letters(SC._two_rows(send), a, b, y, PTR_PX); out.append(row); y -= h + ROW_GAP
    if end in POINTERS:
        row, h = _letters(POINTERS[end], a, b, y, PTR_PX, arrow=True, cut=POINTER_CUT[end]); out.append(row); y -= h + ROW_GAP
    elif end in ("full", "rest"):      # Meta's true row, where YouTube's pointer stands
        row = META_FULL if end == "full" else META_FOLLOW; row, h = _letters(row, a, b, y, PTR_PX, cut=META_CUT[row]); out.append(row); y -= h + ROW_GAP
    if big: out.insert(0, _letters(big, a, b, y)[0])
    return out


def turns(p):
    """What the row keeps of it in its turns: ;tease=a|b|c;tease_at=its start second;tease_line=the film's line used ('' = none);tease_ask=1 where a question of its own stands in letters, else 0;tease_end=its last row;
    JOB K85: and, only where a second Meta file was made, ;meta_file=its kept name;meta_sha=its checksum (both names, both checksums, on the one row)."""
    t = (p or {}).get("tease") or {}
    if not t.get("way"): return _send_turn(p)
    t = dict(t, send=(p or {}).get("send") or "")
    base = f";tease={t['way']};tease_at={t['at']:.2f};tease_line={'' if t.get('line') is None else t['line']};tease_ask={1 if asks(t) else 0};tease_end={ending(t)[1]}" + (f";tease_by={t['by']}" if t.get("by") and (t.get("line") is not None or asks(t)) else "")
    return base + (f";meta_file={t['meta_file']};meta_sha={t.get('meta_sha', '')};meta_end={ending_for('meta', t)[1]}" if t.get("meta_file") else "") + _send_turn(p)


def _send_turn(p):
    """The paper's send line on the row (release.texts puts it into the Reel's caption), with or without a teaser."""
    return f";send={p['send']}" if (p or {}).get("send") else ""


def turns_again(turns, p):
    """The row's turns after a mend: what they said of the teaser and of Meta's file goes, what is true now stands."""
    return re.sub(r";(?:tease\w*|meta_(?:file|sha|end)|send)=[^;]*", "", str(turns or "")) + globals()["turns"](p)


def small(p, place="youtube"):
    """What stands in letters on the teaser, in the list scenecut.captions takes ([] = no teaser), for one place (JOB K85: "youtube" | "meta"; default unchanged from job 116)."""
    t = (p or {}).get("tease") or {}
    if not t.get("way"): return []
    return words_line(dict(t, send=p.get("send") or ""), float(t["at"]), place)


def extra(p):
    """The seconds a Short's teaser adds to its story (0 = none)."""
    t = (p or {}).get("tease") or {}
    return float(t.get("s") or 0) if t.get("way") else 0.0


# ------------------------------------------------------------------ the whole
def plan(lid, st, p, long_, script, voice, src, total, keep=None, now=None, ask=None, fetch=None, moves=None, status=None):
    """The teaser of this Short, decided once and kept on its paper (p["tease"]): {"way", "s", "at", "film_at", "line", "t0", "t1", ...} or {"no": why}."""
    if not on(): return {"no": "off"}
    if not true_now(long_, now, status=status): return {"no": "its film is not public"}      # asked every time, never kept: a film taken back or held has no teaser from then on
    room = TOTAL_MOST - total
    if room < LEAST_S: return {"no": f"only {max(0.0, room):.1f} s are left under {TOTAL_MOST:g} s"}
    t = p.get("tease") if isinstance(p.get("tease"), dict) else {}
    if t.get("no"): return t
    if t.get("way"):      # made before (a job killed after it, or a mend): the same teaser, on this story's own clock
        s = round(min(float(t["s"]), room), 3); line = t.get("line") if t.get("line") is not None and float(t["t1"]) - float(t["t0"]) + float(t.get("lead") or LEAD_S) + TAIL_S <= s + 1e-6 else None
        p["tease"] = t = dict(t, at=round(total, 3), s=s, **({} if line is not None else {"line": None, "t0": None, "t1": None}))
        return t
    def no(why): p["tease"] = dict(t, no=why); keep and keep(); log(f"Short {p.get('ep')}: no teaser: {why}", "INFO", p.get("ep")); return p["tease"]
    from whatifs import scenecut as SC
    at = SC.times(voice); film_s = max([b for _a, b in at.values()] or [0.0])
    L = min(length(now), room, MOST_S); learned = L <= LEARNED_S
    if "look" not in t:      # ONE look a Short, kept before anything else: a job killed after it never asks again
        used = [x["kept"]["tease"]["line"] for x in st.get("made") or [] if isinstance(x.get("kept"), dict) and isinstance(x["kept"].get("tease"), dict) and x["kept"]["tease"].get("line") is not None]
        cands = sentences(script, voice, p, used, film_s, most=min(room, MOST_S) - LEAD_S - TAIL_S if not learned else L - LEAD_S - TAIL_S)
        title = str(long_.get("title") or ""); k, asked, own, then = look(cands, lid, title, ask=ask, told=told(script, p), rest=rest(script, voice, p, film_s))
        kin = [x["kept"]["tease"] for x in st.get("made") or [] if x.get("ep") != p.get("ep") and isinstance(x.get("kept"), dict) and isinstance(x["kept"].get("tease"), dict)]; others = [x.get("ask") or "" for x in kin]
        c = next((c for c in cands if c["line"] == k), None)
        t = dict(t, look={"asked": asked, "of": len(cands)}, line=k if c else None, t0=c["t0"] if c else None, t1=c["t1"] if c else None, ask="" if c else question(own, script, voice, p, title, others, film_s), then=then_of(then, script, voice, p, title, [x.get("then") or "" for x in kin], film_s) if c else "")
        t["own"] = own; p["tease"] = t; keep and keep()
    if t.get("line") is not None and not learned: L = min(room, MOST_S, max(L, float(t["t1"]) - float(t["t0"]) + LEAD_S + TAIL_S))
    if t.get("line") is not None and float(t["t1"]) - float(t["t0"]) + float(t.get("lead") or LEAD_S) + TAIL_S > L + 1e-6: t = dict(t, line=None, t0=None, t1=None)
    hears, by = None, t.get("by")
    if by is None and not learned and (d := danger_line(script, voice, p, film_s)):      # K86: a line of the next danger stands ready: it and the written question take turns
        by = by_turn()
        if by == "danger":
            D = min(room, MOST_S, max(L, d["t1"] - d["t0"] + HUSH_S + TAIL_S))
            at_face = hearer(script, voice, d["who"], D, film_s, moves or motion, os.path.join(src, "film.mp4"), (float(p.get("t0") or 0), float(p.get("t1") or 0))) if d["t1"] - d["t0"] + HUSH_S + TAIL_S <= D + 1e-6 else None
            if at_face is None: by = None      # no face to hear it, or no room: the teaser stays as it was, and no turn is counted
            else: L, hears = D, {"way": "c", "film_at": at_face}; t = dict(t, line=d["line"], t0=d["t0"], t1=d["t1"], lead=HUSH_S, ask="", then="", by=by)
        else:
            q = t.get("ask") or question(t.get("own") or "", script, voice, p, str(long_.get("title") or ""), (), film_s)
            if q: t = dict(t, line=None, t0=None, t1=None, ask=q, then="", by=by)
            else: by = None
    pic = hears or choose_picture(lid, st, p, script, voice, src, L, film_s, fetch=fetch, moves=moves)
    if not pic: return no("no scene of the film that this Short did not show moves clearly")
    t = dict(t, **{k: v for k, v in pic.items() if k != "path"}, s=round(L, 3), at=round(total, 3), ptr=t.get("ptr") or pointer_turn())
    from whatifs import comicwrite as CW
    if joke := next((x for x in CW.sub_lines(script.get("paper")) if x), ""): t["sub"] = joke      # the paper's joke with Subscribe, else its ask
    t = dict(t, end=t.get("end") or end_of(t)); p["tease"] = t; keep and keep()
    if pic.get("path"): t = dict(t, path=pic["path"])
    return t


def add(lid, st, p, long_, script, voice, wd, src, silent, mix, voices, said, parts, total, keep=None, now=None):
    """scenecut._finish's one step between the story's sound and its join: (silent, mix, voices, said, total) with the teaser, or unchanged where there is none. Never raises."""
    try:
        from whatifs import comicwrite as CW
        if S("SEND_LINE_ON", bool) and (send := CW.send_of(script.get("paper"))): p["send"] = send      # no line, no send
        else: p.pop("send", None)
        t = plan(lid, st, p, long_, script, voice, src, total, keep=keep, now=now)
        if not t.get("way"):
            if isinstance(p.get("tease"), dict): p["tease"].pop("way", None)      # a film taken back since, or a story grown too long: its row and its words name no teaser it does not have; the look is kept
            return silent, mix, voices, said, total
        fps = _rate(silent); pic = draw(t, src, wd, fps)
        joined = _join_picture(silent, pic, fps, os.path.join(wd, "silent_teased.mp4"))
        mix, voices = sound(src, parts, t, wd, total)
        u = unit(t, voice, script, total)
        return joined, mix, voices, [*said, u] if u else said, round(total + float(t["s"]), 3)
    except Exception as x:
        log(f"Short {p.get('ep')}: its teaser was left out ({type(x).__name__}: {scrub(x)[:120]})", "WARN", p.get("ep"))
        if isinstance(p.get("tease"), dict): p["tease"].pop("way", None); p["tease"]["no"] = f"it broke: {type(x).__name__}"
        keep and keep()
        from whatifs import scenecut as SC
        return silent, SC.cut_sound(os.path.join(src, "film.mp4"), parts, os.path.join(wd, "mix.wav"), loud=True), SC.cut_sound(os.path.join(src, "voice.wav"), parts, os.path.join(wd, "voice.wav")), said, total
