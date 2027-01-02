"""THE UPRIGHT SCENE: a Short, an Instagram reel and a Facebook reel are one scene of a public film of our stage, drawn again by an upright camera, never cut out of the wide picture. See docs/CURRENT/SYSTEM.md."""
# Up to three scenes a public film (setting SCENE_SHORTS, 0 to 3, default 3; posted on its own day, 2 and 4 days after the film, never waiting for views; YouTube gets the best two, Instagram and Facebook all). Its words, voices and sound are the film's own; at most one small story look picks two of the best three
# (booked in the film's own stop; code picks alone if it fails or money is short). Its hook words and title are written per Short by one small call of the film's writer (hook_words, booked in the same stop), picked by code law, else the film's wish shortened by code.
# The road of one scene, each step kept before the next: chosen (tab Stories, kind "scenecut") -> drawn (1080 x 1920, kept in Drive) -> sound + hook + captions -> Specials -> Publishing.
from __future__ import annotations
import copy, datetime as dt, itertools, json, os, re, shutil, statistics, subprocess
import requests

from whatifs.core import S, WAIT_D, WORK, _swallowed, cap_words, iso, log, now_utc, our_fault, parse_iso, scrub, store, whole_words
from whatifs import comicshots as CS, comicstage as CG, direction as DIR, kit3d as KT, setfilm as SF, setplan as SPL, stagerows as SR, storyshort as ST, truecolour as TC

KIND = "scenecut"                      # its rows on tab Stories, one a long film (id = the film's): {"made": [its scenes], "now": the scene in the making, "plan": [queued picks], "no": why none can be cut of it}
FPS = SR.FPS
SIZE = (1080, 1920)
TOP, RIGHT, LOW = 180, 120, 390        # nothing the scene hangs on lies in these rows and this column: the apps' own buttons and words stand there
RUN_S = (20.0, 45.0)                   # a scene: a run of whole lines in one or two places, by the voices' clock
SHORT_S = (26.5, 59.0)                 # the whole Short: the door holds a story under 26 s (storyshort.HOLD_S) and over 59.5 s
TAIL_S = 2.5                           # it ends at most so long after the answer
WHATIF_PAUSE = 0.25                    # between the film's "What if ..." and the scene
EDGE = 164                             # words on the moving picture keep this far from either side: the right 15 per cent holds the apps' buttons
HOOK_TOP, HOOK_FOOT = 1020, 1300      # the hook's rows: under a face, over the captions
FLASH_S = 1.0                          # brief moving flash of the strongest shot when it is not already shot 0
SCENES_TRIED = 3                       # so many scenes of one film are tried for a Short whose upright picture holds everybody who matters
UPRIGHT_NO = "no scene of it holds everybody in the phone picture"
HOOK_S = 2.5                           # how long the opening hook stands on the first frames
SECOND_BY_S = 2.0                      # a second person or creature is in the picture by then
AGAIN_VIEWS = 1500                     # the first scene of a film passed: a second one may be cut early (lifetime.STEP_PASSED)
LEARN_MIN, LEARN_SIDE, FREE_EVERY = 6, 3, 4      # shown scene Shorts before the choice leans, Shorts a side a lean needs, every fourth pick stays free
TURN_N, TURN_MAX_S = 5, 32.0                     # five shown and none passed: the next five cut the other way, the consequence way at most so many seconds
FIRST_AFTER_D, SECOND_AFTER_D, THIRD_AFTER_D = 1, 3, 5   # 2 Jan 2027: days after the long film goes public (never nearer to it than LONG_SHORT_GAP_H)
AFTER_D = (FIRST_AFTER_D, SECOND_AFTER_D, THIRD_AFTER_D)      # where the cell SCENE_AFTER_D cannot be read
MOST = 3                               # Job 88: so many pieces a film at most (SCENE_SHORTS 0 to 3)
YT_PIECES = 2                          # Job 88: YouTube gets the best so many of a film's pieces, Instagram and Facebook all of them
NO_YT = "no_youtube=1"                 # the mark in a piece's turns cell: it goes to Instagram and Facebook only
ROOM_REST_H = 6                         # so many hours a Short that found no room steps back behind the others
FIRST_FILM_S = 60.0                     # a scene that begins in the film's first minute is a Short only where there is no other: who comes to the film from it would see it again at once
UP_SCENES = 8                           # the clips of one upright Short, as paintalive.SHORT_USD counts them
NOT_PUBLIC = "its film is not public yet"
PIC_INR = 4.2                           # the most the look at the three pictures of each scene adds: one answer of the quick model at its whole room
TRIES = 3                              # so many tries to draw and finish one scene
LOOK_ROLE, LOOK_TOKENS = "flash", 900      # the cheap reading's own role: models.chain "flash" (its first model is the cheap Gemini); a model name is no role a call can name
HOOK_STEP, HOOK_ROLE, HOOK_INR = "hookwords", "story_writer", 4.0      # the film's writer, at a small step's rupees (stagewrite.ROOMS_INR's size), through the film's own stop
STRONG = ("scared", "surprised", "angry", "laugh", "sad")
QUIET = (None, "", "idle", "talk", "listen", "sit", "stand_up")      # what is no deed
HOT_TONES = frozenset("shout panic urgent whisper sharp gasp scream tense cold shocked frantic yell".split())
EXPLAIN_TONES = frozenset("explain lecture neutral flat".split())
EXPLAIN_RX = re.compile(r"(?i)\b(because|that'?s why|that is why|the reason|this means|which means|in other words|to explain|you see,)\b")
BAN_RX = re.compile(r"(?i)\bwatch\s+the\s+full\s+(video|story|film)\b")

LOOK_SYS = (
    "Of these film scenes pick up to three Shorts, best first: one strong deed anybody understands without the film, with its own end, never the film's last turn; of equals, a face that hides one truth. "
    "Answer ONLY with the JSON shown."
)

HOOKWORDS_SYS = (
    "You write the words on the picture and the title of ONE upright Short cut from a long film. "
    'Answer ONLY with this JSON: {"hooks": ["2 to 6 words", "2 to 6 words", "2 to 6 words"], "titles": ["at most 60 letters", "at most 60 letters", "at most 60 letters"], "open": "question of 3-8 words"}. '
    "Each hook stands big on the first frame: it names the impossible thing or the danger in this Short so a stranger who has not seen the film understands it alone. "
    "It holds you or a person and a deed; it opens on the thing itself and is a new one. No question the first picture already answers and no stock filler words; a hook never begins with Then, So, And, But or Wait and never quotes a line outside this Short; a title has at least two words. "
    "Each title is one short line of at most 60 letters, not the long film's title and not the same words as its hook."
)


def limit():
    """How many scene Shorts (0 to 3) may be cut per public long film, read from Sheet setting SCENE_SHORTS."""
    try: n = S("SCENE_SHORTS", int)
    except Exception: n = 2
    return max(0, min(MOST, n))

def after_d(nth):
    """The days after its long film for the nth Short of it (cell SCENE_AFTER_D)."""
    try: days = [int(x) for x in str(S("SCENE_AFTER_D")).split(",") if x.strip()] or list(AFTER_D)
    except Exception: days = list(AFTER_D)
    return days[min(max(nth, 1), len(days)) - 1]

def free_most():
    """How many Shorts of a film may be made of its own scenes that already move (cell FREE_SHORTS_FILM, 0 to 3, never above limit()): nothing is painted or moved anew for them."""
    from whatifs import paintalive as PA
    try: n = S("FREE_SHORTS_FILM", int)
    except Exception: n = 0
    if PA.own_only(): n = max(n, limit() - 1)      # our own movement: the first Short gets upright paintings of its own, every further one is staged from those its film has; the cell at 3 stages the first one so too
    return max(0, min(limit(), n))

def upright_fields():
    """How many pictures of a further Short are painted upright (cell FREE_UPRIGHT_FIELDS: its first, then its deeds'); 0 = none. Only with our own movement: nothing else stages a Short from the wide paintings (free_most)."""
    from whatifs import paintalive as PA
    try: n = int(S("FREE_UPRIGHT_FIELDS", int))
    except Exception: return 0
    return max(0, n) if PA.own_only() else 0

def upright_pays(lid, inr, shorts, now):
    """THE MONEY GATE of those pictures: may `inr` rupees, the price of ALL their pages, be spent? Only what nothing else is counted on: the film's stop keeps what each of its `shorts` Shorts still to be made asks,
    the month keeps its reserve, every long film still to come its whole price with its Shorts, and every Short that films made already still wait for. What cannot be read is a no: the Short is then made as before."""
    try:
        from whatifs import comicfilm as CF, governor as G, paintalive as PA, shorts2 as SH
        if G.costs_unread() or CF._had(lid) + inr + shorts * G.SHORT_ASKS_INR > _film_stop(lid) + 1e-9: return False
        if not SH._budget_ok(inr + G.SHORT_ASKS_INR, now, free=True)[0]: return False
        if not (G.long_first() and PA.planned()): return True
        n = G.long_kept(now); each, made = G.furthers_inr(now)
        over = G.film_room_inr(now=now) - G.reserve_left_inr(now) - G.long_keep_inr(n) + G.paid_ahead_inr(n, now) - G.firsts_owed_inr(now) - made - n * (G.film_short_inr() + each)
        return inr <= over + 1e-9
    except Exception as x: log(f"whether the upright openings of {lid} are paid for could not be read ({type(x).__name__}: {scrub(x)[:80]}): they are not bought", "WARN", lid); return False

def _upright_openings(lid, st, script, voice, ups, src, lost, now):
    """A further Short, staged from the wide paintings, gets its first picture and its deed's painted upright (flowplan.openings), on pages it shares with the further Shorts the film has chosen already: (its views, who would still be lost)."""
    from whatifs import flowplan as FP, paintcut as PC
    p = st["now"]; k = upright_fields()
    if not k or not FP.on() or not FP.of(script): return ups, lost
    try:
        good = sum(1 for x in st["made"] if not x.get("failed")); stood = list(PC.STOOD); others = []
        for c in st["plan"][:max(0, limit() - good - 1)]:
            try: others.append(painted_cut(script, voice, c, src))
            except Exception as x: log(f"scene of {lid}: a Short chosen for later could not be laid out ({type(x).__name__}): its pictures are painted on its own day", "WARN", lid)
        PC.STOOD[:] = stood      # what stood plainest in those is not this Short's
        return FP.openings(lid, script, p, st.setdefault("free_up", {}), [ups, *others], src, lost, k, lambda: _keep(lid, st, now), lambda inr: upright_pays(lid, inr, max(1, limit() - good), now))
    except Exception as x: log(f"scene of {lid}: its upright openings were not painted ({type(x).__name__}: {scrub(x)[:120]}): it is made as before", "WARN", p["ep"]); return ups, lost

def free_short(p):
    """Is this Short made of its film's own moved scenes alone? p["new"] names the pictures that must be painted or moved anew; an empty list = none. Nobody has said it = no."""
    return bool(free_most() and isinstance(p, dict) and isinstance(p.get("new"), list) and not p["new"])

def room(now, lid=""):
    """How many Shorts a film may bring now: by the machine and the month's count (_room_new), and never fewer than may be made of its own moved scenes (free_most), which need neither."""
    return max(free_most(), _room_new(now, lid))

def _room_new(now, lid=""):
    """limit(), and one alone while five long films a week are made or once the month has SCENE_SHORTS_MONTH scene Shorts (K21, 29 Dec 2026: 20 films gave up to 40 Shorts, planned and paid for were 20). Every film keeps its first. lid = for this film: the machine's dollars do not hold its second where carried() says that it is paid otherwise."""
    n = limit()
    if n < 2: return n
    try:
        from whatifs import comicfilm as CF, paintalive as PA
        if PA.own_only(): return 1 if _month_made(now) >= S("SCENE_SHORTS_MONTH", int) else n      # no machine is shared and the week's pace says nothing of money: the month's count alone
        if CF.week_most(now) >= S("COMIC_WEEK_THEN", int) > S("COMIC_WEEK_FIRST", int): return 1
        from whatifs import governor as G, paintalive as PA      # a second Short only from the machine left once every film to come has its own first Short
        if PA.by_machine() and G.long_first() and PA.spare_usd() < (n_ := 1 + G.long_kept(now)) * PA.SHORT_USD and not _bought_back(n_) and not (lid and carried(lid, now)): return 1
        if _month_made(now) >= S("SCENE_SHORTS_MONTH", int): return 1
    except Exception as x: log(f"scene Shorts: the month could not be counted ({type(x).__name__}), one a film", "WARN"); return 1
    return n

def on(): return S("SCENE_ON", bool) and limit() > 0

def _month_made(now):
    """How many scene Shorts this month (UTC) has."""
    m = iso(now)[:7]
    return sum(1 for i in {str(r.get("id")) for r in ST.rows(KIND)} for x in _state(i)["made"] if not x.get("failed") and str(x.get("at") or "").startswith(m))

def _bought_back(shorts):
    """Do so many Shorts get their machine dollars because a bought maker (cell MOVERS) makes the films' scenes in their place, with no film lost for it (paintalive.short_usd)? Never while the machine is named alone."""
    from whatifs import movers as MV, paintalive as PA
    return MV.stands_now() and PA.short_usd(shorts) >= PA.SHORT_USD - 1e-9

def short_eps():
    """The Shorts made or in the making (their records' ids): what they took of the month's machine is theirs, never the long films'."""
    try: return {str(x.get("ep")) for i in {str(r.get("id")) for r in ST.rows(KIND)} for st in [_state(i)] for x in st["made"] + [st.get("now") or {}] if x.get("ep")}
    except Exception as x: log(f"the Shorts of the month were not read ({type(x).__name__})", "WARN"); return set()

def made_eps():
    """The finished Shorts' records' ids, the oldest first."""
    try: return [str(x.get("ep")) for i in dict.fromkeys(str(r.get("id")) for r in ST.rows(KIND)) for x in _state(i)["made"] if x.get("ep")]
    except Exception as x: log(f"the finished Shorts were not read ({type(x).__name__})", "WARN"); return []

def _free_up(lid, script, voice, p):
    """Can our own movement carry this chosen scene for nothing (paintalive.free_up, asked with the scene's own shots before a painting of it is ordered)? Where there is none, or it cannot be read: no."""
    from whatifs import paintalive as PA, paintcut as PC
    try:
        ask = getattr(PA, "free_up", None); shots = (script.get("painted") or {}).get("shots") or []
        if not ask or not shots: return False
        at = times(voice); a, b = PC.slice_for_window(shots, at[p["w"]][0] if p.get("pre") and p.get("w") in at else p["t0"], p["t1"]); return ask(lid, shots[a:b]) is True
    except Exception as x: log(f"whether our own movement can carry a Short of {lid} could not be read ({type(x).__name__}): it does not", "WARN", lid); return False

def phone_inr():
    """The most one upright Short's own scenes cost in rupees where a bought maker makes them: its one bought first scene, and the others with one in five made again at the dearest maker that stands ready. None = nobody does."""
    from whatifs import movers as MV, paintalive as PA
    kinds = [k for k in (MV.shape(m, True) for m in MV.able(None)) if k]
    return PA.great_inr(PA.sold(5.0, True)) + (UP_SCENES * 1.2 - 1) * max(map(PA.great_inr, kinds)) if kinds else None

def _made_states(now):
    """What is kept of the Shorts of every film of this month that is made already or public."""
    public = {str(r["id"]) for r in films(now)}; m = iso(now)[:7]
    mine = {str(r.get("id")) for r in store().rows("Specials") if r.get("kind") == SF.KIND and r.get("format") == "comic" and str(r.get("ts") or "").startswith(m) and not str(r.get("status") or "").upper().startswith(("HELD", "FILE_HELD", "FAILED"))}
    return [_state(i) for i in mine | public]

def _first_owed(now):
    """How many films of this month, made already or public, still wait for their first Short (one nothing can be cut of, or that had its tries, waits for none; the films still to come are counted by governor.long_kept)."""
    n = 0
    for st in _made_states(now):
        tried = [x for x in st["made"] if not str(x.get("failed") or "").startswith("upright")]
        n += not st["no"] and all(x.get("failed") for x in st["made"]) and len(tried) < max(2, limit())
    return n

def _further_owed(now):
    """How many second and third Shorts the films made already still wait for."""
    return sum(max(0, limit() - max(1, sum(1 for x in st["made"] if not x.get("failed")))) for st in _made_states(now) if not st["no"])

def _after_firsts(now):
    """What is left for ONE Short more once every film still to come is whole and every film begun, made or still to come has its first Short: (the films still to come, those first Shorts, do the machine's
    dollars reach for all of them and this one, its machine in rupees, the month's rupees left for it). 1 Jan 2027: nothing is bought back here; a film takes what dollars it finds, and one second Short had cost the month's last film its first."""
    import calendar
    from whatifs import flowplan as FP, governor as G, paintalive as PA
    days = calendar.monthrange(now.year, now.month)[1]; n = G.long_kept(now); owed = _first_owed(now); firsts = max(n, int(bool(G._begun_fid()))) + owed
    free, all_ = PA.month_usd_left(); usd = n * PA.FILM_USD + firsts * PA.SHORT_USD; paid = lambda x: max(0.0, x - free) * S("USD_INR", float)
    over = G.film_room_inr(now=now) - max(0.0, S("MONTH_RESERVE_INR", float)) * (days - now.day + 1) / days - (1 + owed) * G.first_paint_inr() - (firsts + 1) * G.film_short_inr() - G.long_keep_inr(n) + G.paid_ahead_inr(n, now)
    return n, firsts, usd + PA.SHORT_USD <= all_ + 1e-9, paid(usd + PA.SHORT_USD) - paid(n * PA.FILM_USD), over

def carried(lid, now=None):
    """Is the month's next long film paid for, its movement with it, when this film gets one Short more? THE ONE QUESTION before every further Short, whoever watches and by whichever way it is asked for (1 Jan 2027: due, room, a follow-up, a film that takes its Shorts along); a film's first Short is never asked.
    Its movement: the month's machine has it left over, or a bought maker of upright scenes stands ready. Its rupees: every film still owed keeps its whole price, its machine and its own first Short, the month its reserve, and its own film's stop holds it: what is left over waits for a further film first, and becomes second Shorts once none can be paid. Films begun or made that have no Short yet keep theirs as well (_after_firsts). What cannot be read is a no: no further Short now."""
    import calendar
    from whatifs import comicfilm as CF, flowplan as FP, governor as G, paintalive as PA
    now = now or now_utc()
    try:
        if G.long_first() and free_most() and PA.planned():      # a Short of its film's own paintings asks no dollar and no painting, only its few rupees (governor.SHORT_ASKS_INR): they must be over once every film still to come keeps its whole price, and those without one their first Short
            _n, firsts, _m, _i, over = _after_firsts(now)
            if PA.own_only(): over += (firsts - _first_owed(now)) * G.film_short_inr()      # 1 Jan 2027, seen in a lived week: what was kept for the Shorts of films not even begun held every second Short. The first Shorts owed by films that are made are inside the count of films (governor.film_lacks), one not made yet has its own inside its price (flowplan.usual_inr)
            if not G.costs_unread() and over + G.first_paint_inr() >= -1e-9 and CF._had(lid) + G.SHORT_ASKS_INR <= _film_stop(lid) + 1e-9: return True
            if PA.own_only(): return False
        if not (PA.by_machine() and G.long_first()): return True
        left = calendar.monthrange(now.year, now.month)[1] - now.day + 1; n, firsts, moves, inr, over = _after_firsts(now); ways = []
        if 0 < n < min(G.long_kept(now, pace=False), G._pace_left(now, left)): return False      # the month still wants a film more than its money carries: what is over is that film's; once none can be paid (n = 0) it is second Shorts
        if G.costs_unread() or G.short_held(now): return False
        if moves: ways.append((0.0, inr))      # (rupees under its film's stop, rupees of the month: this Short's and those of the first Shorts still to come)
        beside = getattr(PA, "phone_beside", None)
        if beside and beside(lid) and (one := phone_inr()) is not None: ways.append((one, (firsts + 1) * one))
        under = _film_stop(lid) - CF._had(lid) - FP.short_inr()
        return any(own <= under + 1e-9 and month <= over + 1e-9 for own, month in ways)
    except Exception as x: log(f"whether a second Short of {lid} is carried could not be read ({type(x).__name__}: {scrub(x)[:80]}): none is begun now", "WARN", lid); return False

def _painted(script):
    """Who draws this film's Short: the painted road (whatifs/paintcut.py) only while PAINTED_ON stands and the long film has script["painted"]; else the stage's road, unchanged."""
    try:
        from whatifs import paintcut as PC
        return bool(PC.on() and isinstance((script or {}).get("painted"), dict) and "plans" in (script.get("painted") or {}))
    except Exception:
        return False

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

def no_youtube(row):
    """Job 88: is this piece of a film one beyond its best YT_PIECES (Instagram and Facebook only)? Its turns cell says so."""
    return NO_YT in str((row or {}).get("turns") or "").split(";")

def turns_of(lid, p):
    """The turns cell of a piece's row: its film and scene, an ordered follow-up, and Job 88's mark when it goes to Instagram and Facebook only."""
    from whatifs import breakout as BR
    raw = f"story_scene_of={lid};story_scene={p['scene']}" + (f";follow_up={p['follow_up']}" if p.get("follow_up") else "") + (f";{NO_YT}" if p.get("yt") is False else "")
    return BR.turns_with_open_kind(raw, p.get("open_kind") or (p.get("about") or {}).get("open_kind") or "")

def with_yt(picked, good_n=0):
    """Job 88: the picks in the look's order (best first) with "yt": the best YT_PIECES of the film (counting the good_n made already) go to YouTube too; those first."""
    out = [dict(c, yt=(good_n + k) < YT_PIECES) for k, c in enumerate(picked or [])]
    return sorted(out, key=lambda x: not x["yt"])

def _yt_count(st):
    """Job 105: how many good pieces of a film really went to YouTube as one of its best YT_PIECES; an ordered follow-up and a follow7 extra are not counted.
    A record kept before 1 Jan 2027 is read from its piece's row."""
    n = 0
    for x in st["made"]:
        if x.get("failed") or x.get("free"): continue
        if "yt" in x: n += bool(x["yt"]); continue
        row = next((r for r in store().rows("Specials") if str(r.get("id")) == str(x.get("ep"))), None) or {}
        n += "follow_up=" not in str(row.get("turns") or "") and not no_youtube(row)
    return n

def _yt_turn(st, p, cap):
    """Job 105: decided when a piece BEGINS, never when it was picked: an ordered follow-up and a follow7 extra (the film's own pieces all made) go to YouTube
    and are not counted; any other piece goes there while fewer than YT_PIECES good pieces of the film did."""
    free = bool(p.get("follow_up")) or sum(1 for x in st["made"] if not x.get("failed")) >= cap
    p["yt"] = free or _yt_count(st) < YT_PIECES
    if free: p["free"] = True
    else: p.pop("free", None)
    return p

def long_of(row):
    """The video id of a scene Short's long film (its related video and its first comment lead there), "" = no scene, or the film is not on record."""
    lid = scene_of(row)
    return next((str(r.get("yt_id") or "") for r in store().rows("Specials") if str(r.get("id")) == lid), "") if lid else ""

IG_SEARCH_STAGE, IG_VERDICT_STAGE = "ig_search", "ig_search_verdict"      # their rows on tab Feature_Ledger, kept as seo.long_list keeps its own
IG_LINE_PREFIX = "Whole story on YouTube, search: "

def _search_title(row):
    """A long film's public title as the Instagram line and the search carry it: one line of words, no question mark at its end."""
    t = " ".join(str((row or {}).get("title") or "").split())
    return t[:-1].strip() if t.endswith("?") else t

def found_by_name(lid, now=None):
    """True only when YouTube's own search (search.list, type video, q = the film's title, maxResults 5) has this film's video id among the first five. Asked at most once a day a film, the answer kept on tab Feature_Ledger; through the project's YouTube door and its daily allowance (drift.yt_allowed, counted before the request as every other search). No allowance, an error or no answer = False: nothing here ever stops or fails a post."""
    now = now or now_utc(); lid = str(lid or "")
    row = next((r for r in store().rows("Specials") if str(r.get("id")) == lid), None)
    vid = str((row or {}).get("yt_id") or "").strip(); title = _search_title(row)
    if not row or not vid or not title: return False
    kept = [x for x in store().rows("Feature_Ledger") if str(x.get("episode_id")) == lid and x.get("stage") == IG_SEARCH_STAGE]
    if kept:
        last = max(kept, key=lambda x: str(x.get("ts") or ""))
        t = parse_iso(last.get("ts"))
        if t and (now - t).total_seconds() < 86400: return str(last.get("status")) == "found"
    from whatifs import drift as DR
    if not DR.yt_allowed("search", now): return False
    DR.yt_spend("search", None, "search", now)
    status, evidence = "error", ""
    try:
        from whatifs import publish as PUB
        try: headers = PUB.gheaders()
        except Exception: headers = {}
        r = requests.get(PUB.YT + "search", headers=headers, params={"part": "snippet", "q": title, "type": "video", "maxResults": 5}, timeout=30)
        try: DR.yt_seen(r, "search", now)
        except Exception: pass
        if int(getattr(r, "status_code", 200) or 200) >= 400: raise RuntimeError(f"YouTube search {r.status_code}")
        data = r if isinstance(r, dict) else r.json()
        if isinstance(data, dict) and data.get("error"): raise RuntimeError("YouTube search gave an error")
        ids = []
        for i in (data or {}).get("items") or []:
            if isinstance(i, dict):
                v = i.get("id")
                ids.append(str(v.get("videoId") or "") if isinstance(v, dict) else str(v or i.get("videoId") or ""))
        found = vid in ids[:5]; status = "found" if found else "notfound"; evidence = vid
    except Exception as e:
        evidence = scrub(e)[:200]; log(f"scene of {lid}: YouTube search by the long film's name was not answered ({evidence}): no search line", "WARN", lid)
    try: store().append("Feature_Ledger", [{"ts": iso(now), "episode_id": lid, "stage": IG_SEARCH_STAGE, "feature": "ig_search", "status": status, "evidence": evidence, "promise": ""}])
    except Exception as e: log(f"scene of {lid}: the search answer was not kept ({scrub(e)[:100]})", "WARN", lid)
    return status == "found"

def _ig_stopped():
    """Did the line's verdict ever stop it (a stop row on tab Feature_Ledger)?"""
    try: return any(x.get("stage") == IG_VERDICT_STAGE and str(x.get("status")) == "stop" for x in store().rows("Feature_Ledger"))
    except Exception: return False

def ig_search_line(row, now=None):
    """The Instagram line of a scene Short, or "": the cell on, a scene of a public long film, its turn (the first film's first scene, the second film's second scene, and so on, by the film's place among films() and the scene's place among its siblings), the line not stopped by its verdict, and YouTube search really finding the film by its name."""
    if not S("IG_SEARCH_LINE_ON", bool): return ""
    lid, n = mark(row)
    if not lid or _ig_stopped(): return ""
    now = now or now_utc()
    ids = [str(r.get("id")) for r in films(now)]
    if lid not in ids: return ""
    sibs = sorted((r for r in store().rows("Specials") if scene_of(r) == lid), key=lambda r: (str(r.get("ts") or ""), str(r.get("id") or "")))
    si = next((k for k, r in enumerate(sibs) if str(r.get("id")) == str((row or {}).get("id"))), None)
    if si is None:
        try: si = int(n) - 1
        except (TypeError, ValueError): si = 0
    if (ids.index(lid) + si) % 2: return ""
    if not found_by_name(lid, now): return ""
    title = _search_title(next((r for r in store().rows("Specials") if str(r.get("id")) == lid), {}))
    return f"{IG_LINE_PREFIX}{title}" if title else ""

def _ig_num(v):
    try: return float(v)
    except (TypeError, ValueError): return None

def _ig_parsed(r, now=None):
    """(carried the line, Instagram views, at least 7 days old) of one row for line_verdict, each None when the row does not say it. Pure."""
    if not isinstance(r, dict): return None, None, None
    carried = None
    for k in ("line", "has_line", "ig_line", "ig_search_line", "carried", "with_line", "search_line"):
        if k in r and r[k] is not None:
            v = r[k]
            carried = v if isinstance(v, bool) else bool(v) if isinstance(v, (int, float)) else str(v).strip().lower() in ("true", "yes", "1", "kept", "sent", "carried", "with")
            break
    if carried is None:
        rc = r.get("receipts")
        if isinstance(rc, str):
            try: rc = json.loads(rc)
            except ValueError: rc = {}
        if isinstance(rc, dict) and "ig_search_line" in rc:
            v = rc.get("ig_search_line")
            state = str(v[0]) if isinstance(v, (list, tuple)) and v else str(v or "")
            detail = str(v[1]).lower() if isinstance(v, (list, tuple)) and len(v) > 1 else ""
            carried = state.upper() not in ("SKIPPED", "OFF") and "no search line" not in detail
    if carried is None:
        for k in ("sent", "got"):
            v = r.get(k)
            if isinstance(v, str):
                try: v = json.loads(v)
                except ValueError: v = None
            if isinstance(v, dict):
                for tk in ("caption", "description"):
                    if isinstance(v.get(tk), str) and v.get(tk): carried = IG_LINE_PREFIX in v[tk]; break
            if carried is not None: break
    if carried is None:
        for k in ("caption", "text"):
            if isinstance(r.get(k), str) and r.get(k): carried = IG_LINE_PREFIX in r[k]; break
    views = None
    for k in ("views", "ig_views", "ig_plays", "views_ig"):
        if _ig_num(r.get(k)) is not None: views = _ig_num(r.get(k)); break
    if views is None:
        p = r.get("plays")
        if isinstance(p, str):
            try: p = json.loads(p)
            except ValueError: p = None
        if isinstance(p, dict):
            for k in ("now", "48", "24"):
                if _ig_num(p.get(k)) is not None: views = _ig_num(p.get(k)); break
        elif _ig_num(p) is not None: views = _ig_num(p)
    old = None
    for k in ("age_days", "days_old", "age", "days"):
        v = _ig_num(r.get(k))
        if v is not None: old = v >= 7; break
    if old is None:
        for k in ("posted", "published", "at", "ts", "made", "when"):
            if r.get(k):
                t = parse_iso(r.get(k))
                if t: old = ((now or now_utc()) - t).total_seconds() >= 7 * 86400
                break
    return carried, views, old

def line_verdict(rows, now=None):
    """Pure: True = the Instagram search line stops. With at least 6 scenes with the line and 6 without, each at least 7 days old, it stops when the median Instagram views of those with the line are under 0.6 of those without; else it stays."""
    with_, without = [], []
    for r in rows or []:
        carried, views, old = _ig_parsed(r, now)
        if carried is None or views is None or views < 0 or old is False: continue
        (with_ if carried else without).append(views)
    if len(with_) < 6 or len(without) < 6: return False
    return statistics.median(with_) < 0.6 * statistics.median(without)

def ig_line_rows(now=None):
    """Our scene Reels with what Instagram read of them: {id, line, views, at} from tab Release_Sheet's receipts and plays (the numbers breakout.reels keeps), oldest first."""
    from whatifs import release as REL
    specials = {str(r.get("id")): r for r in store().rows("Specials")}
    out = []
    for rec in REL.records():
        if rec.get("platform") != "instagram": continue
        sp = specials.get(str(rec.get("id")))
        if not sp or not mark(sp)[0]: continue
        carried, views, _old = _ig_parsed(rec, now)
        if carried is None or views is None: continue
        when = parse_iso(rec.get("ts")) or parse_iso(sp.get("made")) or parse_iso(sp.get("ts"))
        out.append({"id": str(rec.get("id")), "line": carried, "views": views, "at": iso(when) if when else ""})
    return sorted(out, key=lambda r: (r["at"], r["id"]))

def ig_line_watch(now=None):
    """Once a week at most, where Instagram's numbers are read anyway (breakout.reels): the line stops when line_verdict says so, kept on tab Feature_Ledger with one line in the log and no card to the owner; True when it is stopped. A stay with both sides on record is kept too, so the reading is weekly."""
    now = now or now_utc()
    if not S("IG_SEARCH_LINE_ON", bool): return False
    kept = [x for x in store().rows("Feature_Ledger") if x.get("stage") == IG_VERDICT_STAGE]
    if any(str(x.get("status")) == "stop" for x in kept): return True
    if kept:
        t = parse_iso(max(kept, key=lambda x: str(x.get("ts") or "")).get("ts"))
        if t and (now - t).total_seconds() < 7 * 86400: return False
    rows = ig_line_rows(now)
    elig = [r for r in rows if _ig_parsed(r, now)[2] is not False]
    n_with = sum(1 for r in elig if r.get("line"))
    if not n_with or not len(elig) - n_with: return False
    stop = line_verdict(rows, now)
    try: store().append("Feature_Ledger", [{"ts": iso(now), "episode_id": "ig_search", "stage": IG_VERDICT_STAGE, "feature": "ig_search_line", "status": "stop" if stop else "stay",
                                            "evidence": json.dumps({"with": n_with, "without": len(elig) - n_with, "stop": stop}, sort_keys=True), "promise": ""}])
    except Exception as e: log(f"the Instagram search line verdict was not kept ({scrub(e)[:100]})", "WARN"); return stop
    if stop: log("the Instagram search line stops: scenes with the line that are 7 days old have under 0.6 of the median Instagram views of scenes without it", "INFO")
    return stop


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

def _all_tell(rows, ks, script=None):
    """TELLS (27 Dec 2026, switch MOVE_LAW_ON): a Short is cut only from rows that tell - a deed the
    viewer (without words) named for the row (script["told"], written by the viewer's step), or, before
    any viewer looked, a row that is not quiet (a deed beyond standing, sitting or talking, or life
    behind it)."""
    from whatifs import moves as MV
    if not MV.on() or (isinstance(script, dict) and script.get("rows_by_code") and script.get("told") is None): return True      # RULES 48: a row made by code tells nothing of its painted shot
    told = (script or {}).get("told") if isinstance(script, dict) else None
    if told is not None:
        named = {int(r) for r in told if isinstance(r, int) or str(r).isdigit()}
        free = {int(r) for r in (script.get("told_unasked") or []) if isinstance(r, int)}
        return any(k in named for k in ks) and all(k in named or k in free for k in ks)
    return all(MV.row_moves(rows[k]) for k in ks)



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
CLAUSE_SPLIT_RX = re.compile(r"(?<!\d)[,:]|[,:](?!\d)|[;!?]|\b(?:and|as|while|before|until|because)\b", re.I)      # "$1,000" and "07:00" are never split

HOOK_OPEN_MORE = frozenset("i you he she they we it just even ever so very really".split())      # ... and words a hook that was cut never ends on

def _clean_hook(text, max_words=6):
    """Clean hook of at most max_words words; strips banned phrases and dangling tail stopwords."""
    s = BAN_RX.sub("", str(text or "")).strip()
    s = re.sub(r"[^A-Za-z0-9'?!$%,.\u00a3\u20ac\u20b9\-\s]|[,.](?!\d)", " ", s.replace(chr(8217), "'"))      # a price, a share and a number stay whole
    said = [x for x in s.split() if x]; w = said[:max_words]
    if len(said) > max_words:      # cut: never left in mid-phrase
        while len(w) > 2 and (w[-1].lower().strip("?!.,") in COVER_OPEN | HOOK_OPEN_MORE or w[-1].lower().endswith("'s")): w.pop()
    while len(w) > 2 and w[-1].upper().rstrip("?!.") in DANGLE:
        w.pop()
    return " ".join(w).upper()

PERSON_WORDS = frozenset("you your yours yourself he she they him her his hers who man woman boy girl guy lady gentleman mother father mom dad sister brother friend boss teacher doctor hero everyone everybody nobody somebody anyone anybody every cat dog baby child kid king queen prince soldier".split())
DEED_BASE = "move fall drop fly freeze stop turn break open close run hide tell lie steal catch save obey follow chase throw push pull lift float rise scream laugh cry whisper shout point jump walk dance sing read write eat drink pour carry hold watch look see hear touch hit kick bite climb swim drive ride sit stand sleep wake wait stay leave arrive escape attack fight win lose buy sell give take make go come put set cut happen happen".split()
_GENERIC = frozenset("this watch happens see one moment impossible moments happen".split())
_DANGER = frozenset(("danger", "trap", "fire", "crash", "fall", "collapse", "explosion"))
STOP_WORDS = frozenset(w.lower() for w in DANGLE) | frozenset("what if when where who then so with from into over under about there here these those will would could can shall should may might must was were been being have has had does did one two all any just now today really very".split())
QUESTION_STARTERS = frozenset("who what where when why how can could will would is are did do does".split())

def _stem(w):
    """A crude stem for matching a hook word against the film's own words (drops/drop, falling/fall, flies/fly)."""
    w = re.sub(r"[^a-z0-9']", "", str(w or "").lower()).strip("'")
    if len(w) > 4 and w.endswith("ies"): w = w[:-3] + "y"
    elif len(w) > 4 and re.search(r"(ches|shes|sses|xes|zes)$", w): w = w[:-2]
    elif len(w) > 5 and w.endswith("ing"):
        w = w[:-3]
        if len(w) > 2 and w[-1] == w[-2]: w = w[:-1]
    elif len(w) > 4 and w.endswith("ed"):
        w = w[:-2]
        if len(w) > 2 and w[-1] == w[-2]: w = w[:-1]
    elif len(w) > 3 and w.endswith("s") and not w.endswith("ss"): w = w[:-1]
    return w

_DEED_STEMS = frozenset(_stem(w) for w in DEED_BASE)

def _norm_words(text): return re.findall(r"[a-z0-9']+", str(text or "").lower())

def _content_stems(text):
    return {_stem(w) for w in _norm_words(text) if len(_stem(w)) >= 3 and w not in STOP_WORDS}

def hook_faults(hook, title="", wish="", seen="", short_text="", outside_text="", persons=(), deeds=(), recent=()):
    """The hook law, each fault one plain sentence; [] = the hook may stand. Pure: every word is matched against the film's wish, this Short's lines and its first picture."""
    faults = []; raw = str(hook or ""); clean = _clean_hook(raw, 99); toks = [w.lower().strip("?!.") for w in clean.split()]
    norm = " ".join(toks)
    if not 2 <= len(toks) <= 6: faults.append(f"hook has {len(toks)} words, not 2 to 6")
    stock = any(p in f" {norm} " for p in (" watch this ", " this happen ", " impossible moment ")) or (len(toks) >= 2 and set(toks) <= _GENERIC)
    if stock: faults.append("stock words say nothing a stranger can name")
    if not any(t in PERSON_WORDS or t in {str(p).lower() for p in persons} for t in toks): faults.append("no you and no person in it")
    if not any(_stem(t) in _DEED_STEMS or _stem(t) in {_stem(str(d)) for d in deeds} for t in toks): faults.append("no deed in it")
    grounded = _content_stems(" ".join(x for x in (wish, seen, short_text) if x))
    if not any(_stem(t) in grounded for t in toks) and not any(_stem(t) in _DANGER for t in toks):
        faults.append("names no impossible thing or danger from the film or its first picture")
    is_question = raw.strip().endswith("?") or clean.endswith("?") or (toks and toks[0] in QUESTION_STARTERS)
    if is_question and len({_stem(t) for t in toks if t not in STOP_WORDS} & _content_stems(seen)) >= 2:
        faults.append("a question the first picture already answers")
    if toks and toks[0] in ("then", "so", "and", "but", "wait"):
        faults.append("a quote that needs the film before it")
    elif outside_text and norm and norm in " ".join(_norm_words(outside_text)):
        faults.append("a quote from the film outside this Short")
    if title:
        tn = " ".join(_norm_words(title))
        if norm and (norm == tn or set(toks) == set(tn.split())): faults.append("the same words as its title")
    if norm and norm in {" ".join(_norm_words(r)) for r in recent}: faults.append("a recent hook, one of the last ten Shorts' hooks")
    return faults

def _fit60(s):
    s = " ".join(str(s or "").split()).strip(" ?!.:;,\"'")
    if len(s) <= 60: return s
    return whole_words(s, 60).rstrip(" ,;:!?")

def _title_ok(raw, long_title="", hook=""):
    """A title by law: 2+ words, at most 60 letters, not the long film's, not the hook's words. '' = no."""
    s = " ".join(BAN_RX.sub("", str(raw or "")).split()).strip("\"' ")
    if not s or len(s) > 60 or len(s.split()) < 2: return ""
    if s.lower() == str(long_title or "").strip().lower(): return ""
    hn, tn = " ".join(_norm_words(hook)), " ".join(_norm_words(s))
    if hn and (hn == tn or set(hn.split()) == set(tn.split())): return ""
    return s[0].upper() + s[1:]

def wish_text(script):
    """The film's wish in one line: the paper's wish, its plan's, its want, else its title."""
    plan = script.get("plan") if isinstance(script.get("plan"), dict) else {}
    for src in (script.get("wish"), plan.get("wish"), script.get("want"), script.get("title")):
        if str(src or "").strip(): return " ".join(str(src).strip().splitlines()[0].split())
    return ""

def wish_hook(script, lines, i, j, w_idx=-1, seen=""):
    """The film's own wish shortened by code to 2 to 6 words (the what-if lead off, the first clause that stands whole). '' when no source holds two words."""
    sources = []
    for src in (wish_text(script), script.get("title") or ""):
        if src: sources.append(str(src))
    if 0 <= w_idx < len(lines): sources.append(_said(lines[w_idx]))
    sources += [_said(lines[k]) for k in (i, j) if 0 <= k < len(lines)]
    if seen: sources.append(str(seen))
    for src in sources:
        core = WHATIF_LEAD_RX.sub("", str(src)).strip(" ?!.")
        for cl in CLAUSE_SPLIT_RX.split(core):
            h = _clean_hook(cl, 6)
            if 2 <= len(h.split()) <= 6: return h
    return ""

def _premise_hook(script, lines, i, j, w_idx):
    """The provisional hook of a candidate: the film's wish shortened by code (hook_words writes the standing one per Short)."""
    return wish_hook(script, lines, i, j, w_idx)

SONG_BY_FACE = {"angry": "intense action drums", "scared": "suspense tension", "sad": "sad piano", "surprised": "mystery reveal", "laugh": "funny comedy", "sly": "sneaky funny", "happy": "upbeat happy"}      # in this order where two faces stand alike often

def song_words(lines, i, j):
    """31 Dec 2026 (C1-3): two or three words that find a song of the scene's own mood (the face its lines i..j wear most), for the hand card."""
    faces = [str(l.get("face") or "").strip().lower() for l in lines[i:j + 1]]
    best = max(SONG_BY_FACE, key=faces.count)
    return SONG_BY_FACE[best] if best in faces else "cinematic tension"


def loops_into(lines, i, j):
    """31 Dec 2026 (C1-2): how the last words of the run lines[i..j] lead into its first ones, so that a viewer who sees it come round again hears the start answer or double the end: the words both hold, and an open close. 0 = they do not."""
    end = _said(lines[j])
    return len(_content_stems(_said(lines[i])) & _content_stems(end)) + bool(re.search(r"(\?|\.\.\.|\b(and|but|so|because|until|then)\W*)$", str(lines[j].get("say") or "").strip(), re.I))


def _turn_end(lines, i, j, big):
    """True when line j ends on a genuine turn, payoff, climax, or laugh (stronger than a mid-scene strike)."""
    l = lines[j]; face = str(l.get("face") or "").strip().lower()
    return bool(j in big or l.get("joke") or face == "laugh" or l.get("pay") or l.get("climax") or l.get("decides") or _answer(lines, i, j))

def _clean_title(text, long_title="", fallback=""):
    """Clean Short title of at most 60 letters, distinct from the long film's title and free of banned phrases."""
    s = _fit60(BAN_RX.sub("", str(text or "")))
    if not s or s.lower() == str(long_title or "").strip().lower():
        s = _fit60(BAN_RX.sub("", str(fallback or "")))
    if not s or s.lower() == str(long_title or "").strip().lower():
        base = _fit60(long_title or "")
        s = (whole_words(base, 52).rstrip(" ,;:!?") + " - scene") if base and base.lower() == str(long_title or "").strip().lower() else base
    if not s: s = "A strange scene"
    return s[0].upper() + s[1:]

def _does(script, lines, start=0.0):
    """[the first deed of the painted scenes that show one of these lines (counted from 1) that happens at or after the film's second `start` (the Short's beginning), cut at a word], else []."""
    painted = script.get("painted") if isinstance(script.get("painted"), dict) else {}
    for s in painted.get("shots") or []:
        if not isinstance(s, dict) or not set(s.get("lines") or ()) & lines: continue
        goes = [g for g in (s.get("flow") or {}).get("goes") or [] if isinstance(g, dict)]
        said = " ".join(str(next((g for g in goes if float(s.get("t0") or 0) + float(g.get("at") or 0) >= start - 1e-6), {}).get("does") or "").split())      # a deed's "at" counts on its scene's clock
        if said: return [said if len(said) <= 100 else said[:101].rsplit(" ", 1)[0].rstrip(" ,;:.")]
    return []

def _seen_people(script, voice, c):
    """(what is seen in the Short's first two seconds, its people, its deeds): the paper's own first shots - who stands there doing what, the lines' seen/shown words and the things held."""
    if KT.is_kit(script) and S("KIT_SEEN_ON", bool): return KT.seen_people(script, voice, c)      # a 3D film shows what its paper says, not what the stand-in rows say
    rows = script.get("rows") or []; lines = script.get("lines") or []
    i, j = int(c.get("i") or 0), int(c.get("j") or 0)
    try:
        sheet = paper(script, voice, c); shots = [s for s in sheet.get("shots") or [] if int(s.get("from") or 0) < 2 * FPS]
    except Exception:
        shots = []
    if not shots:
        first_lines = ([int(c["w"])] if c.get("pre") and str(c.get("w") or "").lstrip("-").isdigit() else []) + [i]
        shots = [{"row": k} for k, r in enumerate(rows) if int(r.get("line", k)) in first_lines]
    parts, persons, actions = [], set(), set(); made = bool(script.get("rows_by_code")); first = set()      # a row made by code names a person and shows no deed
    def take(r, keep):
        for p in r.get("who") or []:
            if p.get("person"): persons.add(str(p["person"]).lower())
            if p.get("action"): actions.add(str(p["action"]).lower())
            if keep and not made and p.get("person") and str(p.get("action") or "idle") != "idle": parts.append(f"{p['person']} {p['action']}")
        for b in r.get("beats") or []:
            if b.get("person"): persons.add(str(b["person"]).lower())
            if b.get("action"): actions.add(str(b["action"]).lower())
        if keep and not made:
            for t in r.get("things") or []:
                name = str(t.get("name") or "") if isinstance(t, dict) else str(t or "")
                if name.strip(): parts.append(name.strip())
    for sh in shots:
        k = int(sh.get("row") or 0); r = rows[k] if 0 <= k < len(rows) else {}
        ln = int(r.get("line", k)) if r else k
        line = lines[ln] if 0 <= ln < len(lines) else {}; first.add(ln + 1)
        for fld in ("seen", "shown"):
            if str(line.get(fld) or "").strip(): parts.append(str(line[fld]).strip())
        take(r, True)
    if not parts: parts = _does(script, first, float(c.get("t0") or 0))      # nothing written on the lines: what the director had the painted scene do
    for r in rows:      # the people and deeds of the whole Short stand beside the first picture
        if i <= int(r.get("line", 0)) <= j: take(r, False)
    return "; ".join(dict.fromkeys(parts)), persons, actions

def recent_hooks(n=10):
    """The hooks of our last n made scene Shorts, newest first (their made records on tab Stories): a new hook is never one of these."""
    out = []
    try: got = ST.rows(KIND)
    except Exception: return []
    for r in reversed(got):
        try: d = json.loads(r.get("json") or "{}")
        except Exception: continue
        for m in reversed(d.get("made") or []) if isinstance(d, dict) else []:
            if not isinstance(m, dict): continue
            h = str(((m.get("about") or {}).get("hook") if isinstance(m.get("about"), dict) else "") or m.get("hook") or "").strip()
            if h: out.append(h)
            if len(out) >= n: return out
    return out

class _HookPurse:
    """The film's money stop for the hook-words step, which comicwrite's price table does not hold (stagewrite._Small's way): sized at HOOK_INR, refused before the ask when the film's own stop has no room."""
    INR = HOOK_INR
    def __init__(self, lid): self.ep = str(lid); self.usual = self.top = 0.0; self.keep = 0.0

    def call(self, ask, step, system, prompt, role=None):
        from whatifs import comicfilm as CF, comicwrite as CW
        role = role or HOOK_ROLE; mt = CW.sized(role, self.INR, system, prompt); need = CW.most(role, system, prompt, mt)
        had = float(CF._had(self.ep) or 0); stop = _film_stop(self.ep)
        if had + need + self.keep > stop: raise CW.Held(f"money: Rs {had:.0f} spent + Rs {need:.0f} at most for {step} is over Rs {stop:.0f}")
        self.usual += CW.price(role, (CW._in(system, prompt), mt)); self.top += need
        return ask(role, prompt, system=system, max_tokens=mt, episode=self.ep, step=step)

def _sibling_titles(lid):
    """The titles the other Shorts of this long film carry, lower case: two Shorts under one title look like copies."""
    try: return {str(r.get("title") or "").strip().lower() for r in store().rows("Specials") if r.get("kind") == "short" and str(lid) == scene_of(r)} - {""}
    except Exception: return set()

def _fallback_title(script, lines, c, hook, long_title="", taken=()):
    """A lawful title when the writer gave none: the wish, then the hook's own words, then the Short's first line (with a sibling's title taken: also its later lines)."""
    i = int(c.get("i") or 0); more = [_said(lines[k]) for k in range(i + 1, min(len(lines), int(c.get("j") or 0) + 1))] if taken else []
    for cand in [wish_text(script), cap_words(hook), _said(lines[i]) if lines else "", *more]:
        t = _title_ok(_fit60(cand), long_title, hook)
        if t and t.lower() not in taken: return t
    return _clean_title(str(hook or "") or wish_text(script), long_title, _said(lines[int(c.get("i") or 0)]) if lines else "")

def hook_words(script, voice, c, lid, long_title="", ask=None, recent=None):
    """The Short's hook and title: ONE small call of the film's writer (comicwrite's purse, one more try on an unreadable reply, its fake), given the film's wish in one line, this Short's own lines and what its first two seconds show; code picks the first hook and title that hold the law.
    The writer away, no room in the film's stop or the month, the switch off, or every hook breaking the law: the film's wish shortened by code stands, never stock words. Returns {"hook", "title", "words_by"}."""
    lines = script.get("lines") or []; i, j = int(c.get("i") or 0), int(c.get("j") or 0); w = int(c.get("w") or 0)
    short_idx = ([w] if c.get("pre") and 0 <= w < len(lines) else []) + [k for k in range(i, j + 1) if 0 <= k < len(lines)]
    short_text = " ".join(_said(lines[k]) for k in short_idx)
    outside_text = " ".join(_said(l) for k, l in enumerate(lines) if k not in set(short_idx))
    seen, persons, actions = _seen_people(script, voice, c)
    wish = wish_text(script) or (_said(lines[w]) if 0 <= w < len(lines) else "")
    fb_hook = wish_hook(script, lines, i, j, w if c.get("pre") else -1, seen=seen)
    sib = _sibling_titles(lid)
    def fallback(): return {"hook": fb_hook, "title": _fallback_title(script, lines, c, fb_hook, long_title, sib), "words_by": "wish"}
    try: on = bool(S("SCENE_HOOKWORDS_ON", bool))
    except Exception: on = True
    if not on or not fb_hook and not wish: return fallback()
    rec = list(recent) if recent is not None else recent_hooks()
    prompt = ("THE FILM'S WISH (one line): " + wish + "\nTHE SHORT'S LINES:\n" + "\n".join(_said(lines[k]) for k in short_idx)
              + (f"\nSEEN IN ITS FIRST TWO SECONDS: {seen}" if seen else "") + f"\nLong film title: {long_title or script.get('title') or ''}"
              + "\nHooks already used by our last ten Shorts (do not repeat): " + "; ".join(rec)
              + "\nopen: what this Short leaves open and the film answers, in the film's own words.")
    if missing := str(c.get("missing") or "").strip():      # 1 Jan 2027: what a stranger who read this scene alone did not understand; the words on the picture supply just that
        before = " ".join(_said(l) for l in lines[:i])[-900:]
        prompt += f"\nA STRANGER WHO SAW ONLY THIS SHORT MISSED THIS FACT: {missing}\nAt least one hook and one title say it, in words of your own." + (f"\nThe film just before it, only to get that fact right: {before}" if before else "")
        wish = f"{wish} {missing}"
    from whatifs import firsttry as FT
    if said := FT.taught("hook"): prompt = f"{prompt}\n{said}"
    from whatifs import craft as CR
    if seen_there := CR.hints(1): prompt = f"{prompt}\nAn opening device from others' hits (a hint, never their words): " + seen_there[0].split("; ")[0].split(": ", 1)[1]
    from whatifs import comicwrite as CW, governor as G
    from whatifs import tellkind as TK
    words_sys = TK.at_head(HOOKWORDS_SYS, script.get("paper"), craft="title")
    try: need = CW.most(HOOK_ROLE, words_sys, prompt, CW.sized(HOOK_ROLE, HOOK_INR, words_sys, prompt))
    except Exception: need = 0.0
    if need:
        try: ok, why = G.extras_allowed(need, kind="film", ref=str(lid))
        except Exception as e: ok, why = False, f"{type(e).__name__}: {scrub(e)}"
        if not ok:
            log(f"scene of {lid}: its hook words skipped ({scrub(why)[:120]}); the film's wish shortened stands", "INFO", lid); return fallback()
    def read(d):
        if not isinstance(d, dict): raise ValueError("the reply is not an object")
        hooks, titles = d.get("hooks"), d.get("titles")
        if not isinstance(hooks, list) or not isinstance(titles, list): raise ValueError("hooks and titles must be lists")
        hooks = [str(h) for h in hooks if str(h).strip()]; titles = [str(t) for t in titles if str(t).strip()]
        if not hooks or not titles: raise ValueError("hooks and titles are empty")
        return hooks, titles, d.get("open")
    try:
        hooks, titles, open_ = CW.ask_read(_HookPurse(lid), ask or CW._door, HOOK_STEP, words_sys, prompt, read, role=HOOK_ROLE)
    except Exception as e:
        log(f"scene of {lid}: its hook words were not written ({type(e).__name__}: {scrub(e)[:120]}); the film's wish shortened stands", "INFO", lid); return fallback()
    title = ""
    for t in titles:
        title = _title_ok(t, long_title)
        if title.lower() in sib: title = ""
        if title: break
    from whatifs import scenemend as MEND
    lawful = list(dict.fromkeys(_clean_hook(h, 6) for h in hooks if not hook_faults(h, title=title, wish=wish, seen=seen, short_text=short_text, outside_text=outside_text, persons=persons, deeds=actions, recent=rec)))
    if lawful:      # of all that hold the law the one that says what the stranger missed; of equals the first
        need_ = _content_stems(missing); lawful.sort(key=lambda h: -len(_content_stems(h) & need_))
        if need_ and not _content_stems(f"{lawful[0]} {title}") & need_: _worse(lid, "what a stranger misses in its Short is not said on it")
        return {"hook": lawful[0], "title": title or _fallback_title(script, lines, c, lawful[0], long_title, sib), "words_by": "writer", "open": MEND.held_to_film(open_, script, short_text), "titles": [x for x in dict.fromkeys(_title_ok(t, long_title, lawful[0]) for t in titles) if x and x != title and x.lower() not in sib], **({"hooks": lawful[1:3]} if lawful[1:] else {})}      # hooks: the other lawful ones, for the look beside real Shorts (clothes)
    FT.refused("hook", "; ".join(hook_faults(hooks[0], title=title, wish=wish, seen=seen, short_text=short_text, outside_text=outside_text, persons=persons, deeds=actions, recent=rec)[:2]), lid, "fallback")
    log(f"scene of {lid}: every written hook broke the law; the film's wish shortened stands", "INFO", lid)
    return fallback()

# ------------------------------------------------------------------ Job 88: the little stories a long film's paper marks
PIECE_S = (25.0, 45.0)                 # a little story: whole lines, so long by the voice's clock
MARKS_MOST = 4                         # so many little stories a film's paper holds at most
MARK_SHARE = 1 / 3                     # two marks of one film never share more than this part of their lines
MARK_KEYS = ("who", "can", "deed", "turn", "ends")      # who it is about, what he can do, the deed, the turn, how it ends
MARK_ENDS = ("laugh", "shock", "reversal")              # the kind of its end
MARK_STEP, MARK_ROLE, MARK_INR = "piecemarks", "story_writer", 4.0      # the film's writer, at a small step's rupees, through the film's own stop
MARKS_TRIES = 3                        # Job 105: a film whose marking was refused or failed is asked again when its next piece is chosen, so many times in all; then the present search cuts
JOIN_RX = re.compile(r"(?i)^\W*(and|but|so|then|because|which|or|also|too|still|anyway)\b")      # a line that opens so goes on from the line before it
HANG_RX = re.compile(r"(\.\.\.|[,;:\u2014-])\W*$")      # a line that stops so is cut in the middle

MARKS_SYS = (
    "You mark the LITTLE STORIES of a finished long film: up to four runs of its whole lines, each a story a stranger understands alone. "
    "Each starts where an event starts and ends on a laugh, a shock or a reversal of its own. Each lasts 25 to 45 seconds by the times given. "
    "Its first line does not begin with And, But, So, Then, Because, Which, Or, Also, Too, Still or Anyway, and the line before it in the same place neither asks a question nor breaks off. "
    "Its last line asks nothing and does not trail off, and the line after it in the same place does not begin with one of those words. who, can, deed, turn and ends are each filled, at most 160 letters. "
    "Two little stories never share more than a third of their lines; none holds the film's own end. Answer ONLY with JSON: "
    '{"marks": [{"first": 0, "last": 0, "who": "who it is about", "can": "what he can do", "deed": "what he does", "turn": "what turns", "ends": "how it ends", "end_kind": "laugh|shock|reversal"}]}.'
)

def marks_on():
    """Are the little stories marked and cut whole (cell PIECE_MARKS_ON, shipped TRUE)? Off = the present search of the film's lines."""
    try: return bool(S("PIECE_MARKS_ON", bool))
    except Exception: return True

def _film_end(lines): return {k for k, l in enumerate(lines) if l.get("answer") or l.get("story_end")} | ({len(lines) - 1} if lines else set())

def mark_faults(script, voice, m, kept=()):
    """Why a little story's mark is refused, [] = it stands: its lines, its length by the voice's clock (PIECE_S), a start in the middle of an event,
    an end that is no end, the film's own end, its words (MARK_KEYS, MARK_ENDS), and more than MARK_SHARE of its lines shared with a mark kept before it."""
    lines = script.get("lines") or []; at = times(voice); out = []
    if not isinstance(m, dict): return ["it is not a mark"]
    i, j = m.get("first"), m.get("last")
    if not all(isinstance(v, int) and not isinstance(v, bool) for v in (i, j)) or not 0 <= i <= j < len(lines): return ["its first and last lines are not lines of the film"]
    for k in MARK_KEYS:
        v = " ".join(str(m.get(k) or "").split())
        if not v or len(v) > 160: out.append(f"it says nothing of {k}" if not v else f"its {k} is longer than 160 letters")
    if str(m.get("end_kind") or "").strip().lower() not in MARK_ENDS: out.append(f"its end is none of {', '.join(MARK_ENDS)}")
    if i not in at or j not in at: out.append("its first or last line is not spoken")
    else:
        from whatifs import calls as CALL
        dur = at[j][1] - at[i][0] - CALL.added(voice, at[i][0], at[j][1])      # the silence a call lies in is no length of the telling
        if not PIECE_S[0] <= dur <= PIECE_S[1]: out.append(f"it lasts {dur:.1f} s, not {PIECE_S[0]:g} to {PIECE_S[1]:g}")
    before = lines[i - 1] if i > 0 else None; same = lambda a, b: str(a.get("place") or "") == str(b.get("place") or "")
    if JOIN_RX.match(_said(lines[i])): out.append("it starts in the middle of an event: its first line goes on from the one before")
    elif before is not None and same(before, lines[i]) and (_asks(before) or HANG_RX.search(_said(before))): out.append("it starts in the middle of an event: the line before it asks or breaks off")
    if _asks(lines[j]) or HANG_RX.search(_said(lines[j])): out.append("its end is no end: its last line asks or breaks off")
    elif j + 1 < len(lines) and same(lines[j], lines[j + 1]) and JOIN_RX.match(_said(lines[j + 1])): out.append("its end is no end: the next line goes on with it")
    if any(i <= k <= j for k in _film_end(lines)): out.append("it holds the film's own end")
    for o in kept:
        a, b = max(i, o["first"]), min(j, o["last"])
        if b >= a and (b - a + 1) > MARK_SHARE * min(j - i + 1, o["last"] - o["first"] + 1) + 1e-9: out.append(f"it shares more than a third of its lines with lines {o['first']} to {o['last']}")
    return out

def lawful_marks(script, voice, marks):
    """(the marks that stand, in their order, at most MARKS_MOST; [(mark, its faults)] refused)."""
    kept, refused = [], []
    for m in list(marks or [])[:MARKS_MOST * 2]:
        why = mark_faults(script, voice, m, kept)
        if why or len(kept) >= MARKS_MOST: refused.append((m, why or [f"the film holds {MARKS_MOST} already"])); continue
        kept.append({**{k: " ".join(str(m.get(k) or "").split()) for k in MARK_KEYS}, "first": m["first"], "last": m["last"], "end_kind": str(m["end_kind"]).strip().lower()})
    return kept, refused

def _paper_marks(script):
    got = script.get("pieces") if isinstance(script.get("pieces"), list) else (script.get("paper") or {}).get("pieces")
    return got if isinstance(got, list) else None

class _MarkPurse(_HookPurse):
    """The film's money stop for the marking step: sized at MARK_INR, refused before the ask when the film's own stop has no room."""
    INR = MARK_INR

def marks_of(script, voice, lid, long_title="", ask=None):
    """The film's lawful little stories: those its paper holds (the writer's), else ONE small call of the same writer marks them (booked in the film's own stop, one more try
    on an unreadable reply, its fake); each refused mark is logged with its reason. [] = none stand, or the switch is off: the present search cuts. None = no answer (the film's stop refused
    the call, or it failed): the present search cuts this time and the film is asked again (Job 105, MARKS_TRIES)."""
    if not marks_on(): return []
    from whatifs import storymix as MX
    if planned := MX.marks(script, voice): return planned      # 2 Jan 2027: this film's turn to be cut from the reels its writer planned with the story; no call
    lines = script.get("lines") or []; at = times(voice)
    have = _paper_marks(script); by = "paper"
    if have is None:
        by = "writer"
        listing = "\n".join(f"[{k}] ({l.get('place') or ''}, {at[k][0]:.1f}-{at[k][1]:.1f} s) {_said(l)}" + (" (THE FILM'S END)" if k in _film_end(lines) else "") for k, l in enumerate(lines) if k in at)
        prompt = f"Long film title: {long_title or script.get('title') or ''}\nITS LINES (number, place, seconds by the voice, words):\n{listing}"
        from whatifs import comicwrite as CW, governor as G
        try: need = CW.most(MARK_ROLE, MARKS_SYS, prompt, CW.sized(MARK_ROLE, MARK_INR, MARKS_SYS, prompt))
        except Exception: need = 0.0
        if need:
            try: ok, why = G.extras_allowed(need, kind="film", ref=str(lid))
            except Exception as e: ok, why = False, f"{type(e).__name__}: {scrub(e)}"
            if not ok: log(f"scene of {lid}: its little stories were not marked ({scrub(why)[:120]}); the present search cuts", "INFO", lid); return None
        def read(d):
            if not isinstance(d, dict) or not isinstance(d.get("marks"), list): raise ValueError("the reply holds no list of marks")
            return d["marks"]
        try: have = CW.ask_read(_MarkPurse(lid), ask or CW._door, MARK_STEP, MARKS_SYS, prompt, read, role=MARK_ROLE)
        except Exception as e: log(f"scene of {lid}: its little stories were not marked ({type(e).__name__}: {scrub(e)[:120]}); the present search cuts", "INFO", lid); return None
    kept, refused = lawful_marks(script, voice, have)
    for m, why in refused: log(f"scene of {lid}: a little story is refused ({'; '.join(why)[:200]})", "INFO", lid)
    return [dict(m, by=by) for m in kept]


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
    from whatifs import breakout as BR
    return {"opens": "consequence" if trouble else "deed" if deed else "talk", "open_kind": BR.open_kind(dict(first, deed=bool(deed)), first),
            "first_tone": str(first.get("tone") or "").strip().lower(), "seconds": sec,
            "length": "short" if sec <= TURN_MAX_S else "long", "people": len(people),
            "place": pl[0] if pl else "", "places": pl, "ends": ends, "hook": hook, "hook_words": hook.split(),
            "kind": _kind_of(script), "rank": int(c.get("rank") or 0), "first_face": first_face, "first_deed": bool(deed),
            "tail_s": tail, "turned": str(c.get("turned") or ""), "lean": str(c.get("lean") or "free"),
            **piece_kinds(c)}

LEARN_DIMS = ("opens", "length", "ends", "opener", "end_kind")      # Job 88: what the learning reads of a piece; a value a row does not have ("") is no side

def piece_kinds(c):
    """Job 88: what a piece's row keeps for the learning: "piece" (a writer's little story, "mark", or the search's run), "opener" (the film's What-if line before it, or its own first line), "end_kind" (the mark's laugh, shock or reversal; "" = not marked)."""
    mk = c.get("mark") if isinstance(c.get("mark"), dict) else {}
    return {"piece": ("reel" if mk.get("by") == "reel" else "mark") if mk else "search", "opener": "whatif" if c.get("pre") else "own_line", "end_kind": str(mk.get("end_kind") or "")}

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
    for dim in LEARN_DIMS:
        for v in {_dim(h["about"], dim) for h in hs} - {""}:
            grp = [float(h["views"]) for h in hs if _dim(h["about"], dim) == v]
            if len(grp) < LEARN_SIDE or len(hs) - len(grp) < LEARN_SIDE: continue
            gm = statistics.median(grp)
            if gm > med: out[(dim, v)] = 1
            elif gm < med: out[(dim, v)] = -1
    return out

def _lean_tier(about, weights):
    """-5..5: the small bonus/malus of one scene's opening, length and ending together, and Job 88's opener and kind of end (0 = no lean)."""
    return sum(weights.get((d, _dim(about, d)), 0) for d in LEARN_DIMS) if weights else 0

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

def pick_scenes(script, voice, taken=(), n=3, learned=None, now=None, marks=None):
    """Pure scene picker: whole lines, 20 to 45 s, one place or two, starts on an impossible act or threat, rising tension, stops on a turn or laugh, never an explanation, never the film's final answer.
    Returns up to n non-overlapping best candidates using the paper's own marks (strike, face, tone, pushes, places).
    Each carries its record ("about", scene_about) and its lean: from six shown scene Shorts of ours the choice leans a little (lean_bonus tier
    after the first three marks, marks move only among scenes already passing), every fourth pick free; after five shown with none passing the
    next five are cut the other way when a scene that way passes. `learned` = the shown history ([] = the plain choice, as before).
    Job 88: `marks` = the film's lawful little stories (mark_faults): then only they are candidates, each whole as its writer marked it (no start, end or rise law of the
    search; the drawing's laws stand), and each carries its mark."""
    from whatifs import calls as CALL, viewer as VW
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
    cands = []; short_runs = 0      # runs that passed every other law but are too short whole: the door would hold them, so they are never chosen
    def judge(i, j, mk=None):
        """A candidate of lines i to j, or why not: "break" (no longer j can pass), "short", None. mk = a little story's mark: its own length law, no search law."""
        nonlocal short_runs
        if any(not (j < a or i > b) for a, b in taken_ranges): return "break"
        pl = [str(lines[k].get("place") or "") for k in range(i, j + 1) if lines[k].get("place")]
        if len(set(pl)) > 2: return "break"
        sc_set = sorted({scene[k] for k in range(i, j + 1)})
        if any(sc in taken_scenes for sc in sc_set): return None
        t0, end = at[i][0], at[j][1]
        after = min((v[0] for k, v in at.items() if k > j), default=end + TAIL_S)
        t1 = CALL.last(voice, end, end + min(TAIL_S, max(0.0, after - 0.05 - end)), after)
        dur = t1 - t0
        ts = [_line_tension(lines[k], [rows[r] for r in by_line.get(k, ())], any(r in push_rows for r in by_line.get(k, ())), k in big) for k in range(i, j + 1)]
        mid = max(1, len(ts) // 2)
        first_avg, second_avg = sum(ts[:mid]) / mid, sum(ts[mid:]) / max(1, len(ts) - mid)
        rise = round(second_avg - first_avg, 3)
        if mk is None:
            if dur > RUN_S[1]: return "break"
            if dur < RUN_S[0]: return None
            if not _good_end(lines, i, j, big): return None
            if rise <= 0 and not (max(ts[mid:]) > max(ts[:mid]) and ts[-1] >= ts[0]) and not (lines[i].get("strike") and _turn_end(lines, i, j, big)): return None
        a, b = round(t0 * FPS), round(t1 * FPS); ks = _within(sp, a, b)
        if not ks: return None
        s = strongest(rows, ks)
        if rows[s].get("kind") != "scene": return None
        if not _all_tell(rows, ks, script): return None
        push_n = sum(1 for k in ks if k in push_rows)
        marks_n = sum(1 for k in range(i, j + 1) if lines[k].get("strike") or lines[k].get("danger") or lines[k].get("joke") or str(lines[k].get("face") or "") in STRONG or str(lines[k].get("tone") or "").lower() in HOT_TONES)
        big_one = any(i <= k <= j for k in big)
        ends_big = j in big
        ends_turn = _turn_end(lines, i, j, big)
        clean_start = (i == 0 or scene[i] != scene[i - 1] or bool(lines[i].get("strike") or lines[i].get("danger")))
        pre = bool(has_whatif and i != w_idx and (wlen + dur) <= SHORT_S[1])
        total = (wlen + dur) if pre else dur
        if total > SHORT_S[1]: return None
        if total < SHORT_S[0]: short_runs += 1; return "short"      # the WHOLE Short (scene, hook line, end) by the voice's clock: under the door's line it takes the next whole line (j grows) or another scene, never this run
        if VW.on() and (VW.begins_in(t0, script.get("lame") or []) or (pre and VW.begins_in(at[w_idx][0], script.get("lame") or []))): return None      # 27 Dec 2026 (the viewer): a Short never begins in a stretch the viewer named lame
        hook = _premise_hook(script, lines, i, j, w_idx if has_whatif else -1)
        title = _clean_title(_said(lines[j]) if (j in big or lines[j].get("joke") or lines[j].get("pay") or lines[j].get("climax")) else (_answer(lines, i, j) or _said(lines[j])), long_title=script.get("title") or "", fallback=_said(lines[i]))
        early_price = price_early(lines, at, i)
        score = (i != w_idx, ends_big, ends_turn, big_one, len(set(pl)) == 1, clean_start, marks_n + push_n, round(min(rise, 2.0), 2), deeds([rows[k] for k in ks]), early_price, round(-abs(dur - 32.0), 2))
        cand = {
            "i": i, "j": j, "scene": scene[i], "scenes": sc_set, "places": list(dict.fromkeys(pl)),
            "t0": round(t0, 3), "t1": round(t1, 3), "pre": pre, "flash": False, "w": w_idx if pre else 0, "s": s,
            "seconds": round(total, 2), "question": _answer(lines, i, j), "hook": hook, "title": title, "score": score,
            "price_early": early_price, "send": any(lines[k].get("send") for k in range(i, j + 1)), "loops": loops_into(lines, w_idx if pre else i, j),
        }
        if mk is not None: cand["mark"] = dict(mk)
        cand["about"] = scene_about(script, voice, cand); return cand
    if marks:
        for mk in marks:
            i, j = int(mk["first"]), int(mk["last"])
            got = judge(i, j, mk) if i in at and j in at and not any(k in kept for k in range(i, j + 1)) and scene[i] not in taken_scenes else None
            if isinstance(got, dict): cands.append(got)
            else: log(f"scene picker: the little story of lines {i} to {j} cannot be drawn upright as it stands ({got or 'its drawing laws'}): left out")
    else:
        for i in range(len(lines)):
            if i not in at or i in kept or scene[i] in taken_scenes: continue
            if not _strong_start(lines[i], [rows[k] for k in by_line.get(i, ())]): continue
            for j in range(i + 1, len(lines)):
                if j in kept: break
                if j not in at: continue
                got = judge(i, j)
                if got == "break": break
                if isinstance(got, dict): cands.append(got)
    weights, free, turn = _learn_plan(_history(learned, now), _made_count() if learned is None else len(_history(learned, now)))
    late = _later(cands); early = [c for c in cands if all(c is not x for x in late)]; cands = _apply_learn(late, weights, free, turn, now)
    if len(cands) == len(late): cands = [*cands, *_apply_learn(early, weights, free, turn, now)]      # those of the film's first minute stand behind every other: another one where the film has no more
    cands.sort(key=lambda c: (c["send"], c["t0"] >= FIRST_FILM_S, c["score"][:3], c["lean_bonus"], c["score"][3:], c["loops"] > 0, -c["i"], -c["j"]), reverse=True)      # V1: a scene that holds the send-on moment comes first
    out = []
    for c in cands:
        if any(not (c["j"] < x["i"] or c["i"] > x["j"]) for x in out): continue
        c["about"]["rank"] = len(out); out.append(c)
        if len(out) >= n: break
    if any(l.get("send") for l in lines) and not any(c["send"] for c in out): log("scene picker: no lawful scene holds the send-on moment: the best without it is cut")
    if not out and short_runs: log(f"scene picker: no scene is long enough whole (at least {SHORT_S[0]:g} seconds from the voices' clock): none chosen, nothing drawn")
    return out

_STILL = frozenset(_stem(w) for w in "sit stand look watch see hear wait stay sleep read come go put set make take give happen".split())


def _seen(script, c): return " / ".join(t for k in range(c["i"], c["j"] + 1) if (t := " ".join(str(script["lines"][k].get("seen") or "").split())))


def _deed(script, c):
    """How much is done in a candidate: the deeds of its rows (a row made by code tells none), then the deed words of what is seen."""
    rows = [] if script.get("rows_by_code") else script.get("rows") or []
    return deeds(rows[c["i"]:c["j"] + 1]), sum(_stem(w) in _DEED_STEMS - _STILL for w in _norm_words(_seen(script, c)))


def _code_pick(script, cands, n=2, long_title=""):
    """Deterministic code-only provisional picks when the small story look fails or money is short: the wish shortened by code, replaced per Short by hook_words before anything is finished."""
    out = []
    for c in sorted(cands, key=lambda c: (bool(c.get("send")), _deed(script, c)), reverse=True)[:n]:      # one strong deed before talk; equals keep their order
        hook = _clean_hook(c.get("hook") or "", 6) or _premise_hook(script, script["lines"], c["i"], c["j"], -1)
        title = _clean_title(c.get("title") or c.get("question") or _said(script["lines"][c["j"]]), long_title=long_title, fallback=_said(script["lines"][c["i"]]))
        out.append(dict(c, hook=hook, title=title, picked_by="code"))
    return out

def _film_stop(lid):
    """The film's own rupee stop (COMIC_FILM_MAX_INR, or comicfilm.stop when its paper is on record)."""
    from whatifs import comicfilm as CF
    cap = CF.cap_inr()
    r = next((x for x in ST.rows(CF.PAPER) if str(x.get("id")) == str(lid)), None)
    if r:
        try: return min(cap, CF.stop(json.loads(r.get("json") or "{}")))
        except Exception: pass
    return cap

def look_pick(script, voice, cands, lid, limit=2, ask=None, long_title="", film="", see=None, boards=None):
    """ONE small existing story look over up to 3 best candidates: picks up to limit (<=3) by index only, best first (Job 88: the first two go to YouTube too). The hook and title of each Short are written later, per Short, by hook_words.
    Its price is booked in the film's own stop (episode=lid); if it fails or money is short, code picks alone, and the pick says so ("unjudged").
    1 Jan 2027: it reads each scene whole, with three pictures of it from the finished film (`film`), tells it back in a sentence and names what a stranger misses; one that is whole by itself goes before one that is not. see = the asker with pictures; boards = one board a candidate, where the finished film does not stand yet."""
    if not cands or limit <= 0: return []
    top = list(cands[:3]); fb = [dict(c, unjudged=True) for c in _code_pick(script, top, limit, long_title)]
    from whatifs import comicfilm as CF, comicwrite as CW, governor as G, models as M, scenemend as MEND
    items = []
    for idx, c in enumerate(top):
        excerpt = " / ".join(_said(script["lines"][k]) for k in range(c["i"], c["j"] + 1))
        seen = _seen(script, c)
        items.append(f"[{idx}] places={','.join(c.get('places') or [])} sec={c['seconds']}s: {excerpt[:1400]}" + (f" SEEN: {seen[:900]}" if seen else ""))
    prompt = f"Long film title: {long_title or 'untitled'}\nPick up to {limit} scenes:\n" + "\n".join(items) + MEND.TELL
    from whatifs import breakout as BR
    if open_note := BR.opening_line(): prompt += "\n" + open_note
    from whatifs import tellkind as TK
    system = DIR.head(TK.at_head(LOOK_SYS, script.get("paper"), be=True))
    try: need = CW.most(LOOK_ROLE, system, prompt, LOOK_TOKENS)
    except Exception: need = CW.price(LOOK_ROLE, LOOK_TOKENS)
    pages = list(boards) if boards and len(boards) == len(top) else (MEND.boards(top, film, os.path.dirname(film)) if film and os.path.isfile(film) else [])
    if pages: need += PIC_INR
    if CF._had(lid) + need > _film_stop(lid) + 1e-9:
        log(f"scene of {lid}: film stop reached (Rs {CF._had(lid):.1f} + {need:.1f} > {_film_stop(lid):.1f}); code picks alone", "INFO", lid)
        return fb
    ok, why = G.extras_allowed(need, kind="film", ref=lid)
    if not ok:
        log(f"scene of {lid}: story look skipped ({scrub(why)[:120]}); code picks alone", "INFO", lid)
        return fb
    try:
        data = None
        if pages:
            import base64
            with_pics = lambda p: ("image/jpeg", base64.b64encode(open(p, "rb").read()).decode())
            data = (see or M.ask_vision)(system, prompt, [with_pics(p) for p in pages], lid, roles=("gem_flash",), think=1000)
            if not isinstance(data, dict) or not isinstance(data.get("picks"), list): data = None; log(f"scene of {lid}: nobody answered with the pictures before them; the scenes are read by their words alone", "WARN", lid)
        raw = data if data is not None else ask(LOOK_ROLE, system, prompt, episode=lid) if ask else M.ask(LOOK_ROLE, system, prompt, want_json=True, max_tokens=LOOK_TOKENS, temperature=0.2, episode=lid, fake_key="sceneshort_look")
        data = M.parse_json(raw) if isinstance(raw, str) else raw
        picks = data.get("picks") if isinstance(data, dict) else None
        if not isinstance(picks, list): return fb
        out, used = [], set(); told = MEND.told_of(data, len(top)); top = [dict(c, **told.get(k, {})) for k, c in enumerate(top)]
        if picks and any(c.get("alone") is True for c in top):      # one a stranger follows by itself goes first, also where the look named the other
            named = [p["index"] for p in picks if isinstance(p, dict) and isinstance(p.get("index"), int) and 0 <= p["index"] < len(top)]
            picks = [{"index": k} for k in sorted(dict.fromkeys([*named, *(k for k, c in enumerate(top) if c.get("alone") is True)]), key=lambda k: top[k].get("alone") is not True)]
        for p in picks:
            if not isinstance(p, dict): continue
            idx = p.get("index")
            if not isinstance(idx, int) or not (0 <= idx < len(top)) or idx in used: continue
            used.add(idx)
            out.append(dict(top[idx], picked_by="look"))
            if len(out) >= limit: break
        sent = next((c for c in top if c.get("send")), None)      # V1: the Short of the film is built on its send-on moment, whatever the look picks
        if sent is not None and all(c["i"] != sent["i"] for c in out): out = [dict(sent, picked_by="moment"), *out][:limit]
        return out or fb
    except Exception as e:
        log(f"scene of {lid}: story look failed ({type(e).__name__}: {scrub(e)[:120]}); code picks alone", "WARN", lid)
        return fb

# ------------------------------------------------------------------ Job 88: the last look, by somebody who does not know the film
STRANGER_TOKENS = 300
STRANGER_SYS = (
    "You have never seen the film this short video comes from. Read only its words and say, each in a few words: who it is about, what happens, how it ends. "
    'Where you cannot say, write "". Answer ONLY with JSON: {"who": "", "what": "", "ends": ""}.'
)
STRANGER_LOST = "a stranger could not say who it is about, what happens or how it ends"
_UNSURE = re.compile(r"(?i)^\W*(|unknown|unclear|not sure|no idea|cannot say|can't say|n/?a|none|\?+)\W*$")

def look_on():
    """Is every piece read by a stranger before it is made (cell PIECE_LOOK_ON, shipped TRUE)? Off = it goes on as today."""
    try: return bool(S("PIECE_LOOK_ON", bool))
    except Exception: return True

def piece_words(script, c):
    """The words a stranger hears of this piece: the film's What-if line when it opens on it, then its own lines."""
    lines = script.get("lines") or []; idx = ([int(c["w"])] if c.get("pre") and 0 <= int(c.get("w") or 0) < len(lines) else []) + list(range(int(c["i"]), int(c["j"]) + 1))
    return [_said(lines[k]) for k in idx if 0 <= k < len(lines) and _said(lines[k])]

def stranger_look(script, c, lid, ask=None):
    """Job 88: ONE cheap look (LOOK_ROLE) by a reader given only this piece's words: who is it, what happens, how does it end. ("told" | "lost" | "unasked", why).
    Booked in the film's own stop like the story look; no room or a failed call = "unasked": the piece goes on as today and the reason is logged."""
    from whatifs import comicfilm as CF, comicwrite as CW, governor as G, models as M, tellkind as TK
    prompt = "THE SHORT VIDEO'S WORDS:\n" + "\n".join(piece_words(script, c))
    system = TK.at_head(STRANGER_SYS, script.get("paper"), be=True)      # he is the viewer the film is for, and is told nothing of the film (no direction)
    try: need = CW.most(LOOK_ROLE, system, prompt, STRANGER_TOKENS)
    except Exception: need = CW.price(LOOK_ROLE, STRANGER_TOKENS)
    if CF._had(lid) + need > _film_stop(lid) + 1e-9: return "unasked", "the film's own stop has no room for the stranger's look"
    ok, why = G.extras_allowed(need, kind="film", ref=lid)
    if not ok: return "unasked", f"the stranger's look was not allowed ({scrub(why)[:120]})"
    try:
        raw = ask(LOOK_ROLE, system, prompt, episode=lid) if ask else M.ask(LOOK_ROLE, system, prompt, want_json=True, max_tokens=STRANGER_TOKENS, temperature=0.2, episode=lid, fake_key="sceneshort_stranger")
        d = M.parse_json(raw) if isinstance(raw, str) else raw
    except Exception as e: return "unasked", f"the stranger's look failed ({type(e).__name__}: {scrub(e)[:120]})"
    if not isinstance(d, dict): return "unasked", "the stranger's look gave no answer"
    lost = [k for k in ("who", "what", "ends") if _UNSURE.match(" ".join(str(d.get(k) or "").split()))]
    return ("lost", f"{STRANGER_LOST} (no {', no '.join(lost)})") if lost else ("told", "")

def mend_for_stranger(script, voice, c):
    """The one mend of a piece a stranger could not follow: the film's What-if line before it, when the whole still fits SHORT_S. None = no mend there is."""
    lines = script.get("lines") or []; at = times(voice); w = what_if(lines, at)
    if c.get("pre") or w not in at or not re.match(r"\W*what if\b", _said(lines[w]), re.I) or int(c["i"]) <= w <= int(c["j"]): return None
    total = float(c.get("seconds") or 0) + at[w][1] - at[w][0] + WHATIF_PAUSE
    return dict(c, pre=True, w=w, seconds=round(total, 2)) if total <= SHORT_S[1] else None


def _later(cands, want=1):
    """The scenes that begin after the film's first minute, and the one that holds its send-on moment; all of them where those are fewer than the `want` Shorts to be cut."""
    got = [c for c in cands if c["t0"] >= FIRST_FILM_S or c.get("send")]; return got if len(got) >= want else cands

def candidates(script, voice, taken=(), loose=False):
    """Every run of lines that may be a Short, each {"i", "j", "scene", "t0", "t1", "pre", "s", "seconds", "question", "score"}. taken = the numbers of the film's scenes a Short was cut from already (places)."""
    from whatifs import calls as CALL, viewer as VW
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
            t1 = CALL.last(voice, end, end + min(TAIL_S, max(0.0, after - 0.05 - end)), after)
            if t1 - t0 > RUN_S[1]: break
            ask = _answer(lines, i, j)
            if t1 - t0 < RUN_S[0] or not (ask or loose): continue
            a, b = round(t0 * FPS), round(t1 * FPS); ks = _within(sp, a, b)
            if not ks or len({rows[k].get("set") or rows[k].get("place") for k in ks}) != 1: continue      # one room
            if not (loose or _all_tell(rows, ks, script)): continue
            pre = i != w and w in at; total = (wlen if pre else 0.0) + t1 - t0
            if not SHORT_S[0] <= total <= SHORT_S[1]: continue
            if not loose and VW.on() and (VW.begins_in(t0, script.get("lame") or []) or (pre and VW.begins_in(at[w][0], script.get("lame") or []))): continue      # 27 Dec 2026 (the viewer): never begin in a named stretch
            s = strongest(rows, ks)
            early = [rows[s]] if pre else [rows[k] for k in ks if sp[k][0] < a + SECOND_BY_S * FPS]
            if not loose and ((len(set().union(*[_people(r) for r in early])) < 2 and not script.get("rows_by_code")) or rows[s].get("kind") != "scene"): continue
            big_one = any(i <= k <= j for k in big)
            cand = {"i": i, "j": j, "scene": scene[i], "t0": round(t0, 3), "t1": round(t1, 3), "pre": pre, "w": w, "s": s, "seconds": round(total, 2), "question": ask,
                    "places": [lines[i].get("place")], "hook": "", "price_early": price_early(lines, at, i), "loops": loops_into(lines, w if pre else i, j),
                    "score": (big_one, deeds([rows[k] for k in ks]), price_early(lines, at, i), -abs(total - 35.0))}
            cand["about"] = scene_about(script, voice, cand); out.append(cand)
    return out

def choose(script, voice, taken=(), learned=None, now=None):
    """The one scene to cut, or None: one that holds a big moment before every other, then the lean (as in pick_scenes), then the one with the most deeds, then the one whose first 5 s hold a "loss" or "price" line, then the one nearest 35 s; of equals the earliest."""
    got = _later(candidates(script, voice, taken))
    if not got: return None
    hist = _history(learned, now)
    weights, free, turn = _learn_plan(hist, _made_count() if learned is None else len(hist))
    got = _apply_learn(got, weights, free, turn, now)
    best = max(got, key=lambda c: (c["score"][:1], c["lean_bonus"], c["score"][1:], c["loops"] > 0, -c["i"], -c["j"]))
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
    cell = CG.out_fps(); out = cell
    film_rate = script.get("out_fps") if isinstance(script, dict) else None
    try: film_rate = int(str(film_rate).strip())
    except (TypeError, ValueError): film_rate = None
    if film_rate not in CG.OUT_OK: film_rate = cell
    if film_rate != cell:
        from whatifs import cloud_stage as CD
        own_usd = CD.film_usd([{"frames": CG.out_count(0, b - a + lead, cell), "paper": {"out_fps": cell, "fps": FPS}}])
        out = cell if own_usd < 0.15 else film_rate
    return {"fps": FPS, "out_fps": out, "out0": 0, "out_frames": CG.out_count(0, b - a + lead, out), "t_ref": 0.0, "place": rows[c["s"]].get("set") or rows[c["s"]].get("place"), "frames": b - a + lead, "t0": a / FPS, "shots": shots, "said": said, "leads": 1 if S("LIGHT_LEADS_ON", bool) else 0, "effects": 1 if S("STAGE_EFFECTS_ON", bool) else 0}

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

def _act_first(shots, hit, a, b):
    """(the view, the film's second, how long) of the act a reel begins with, None = as it is cut."""
    from whatifs import acting as AC
    if not AC.on(): return None
    got = AC.strongest_act(shots, [(max(a, v[0]), min(b, v[1]), v[2]) for v in hit]); return got and (*got, AC.FIRST_ACT_S)


def painted_cut(script, voice, c, folder=None):
    """The upright painted views under the Short's own sound (pieces): each view cut to the seconds its sound covers; under "What if ..." the strongest shot stands, as in paper()."""
    from whatifs import calls as CALL, paintalive as PA, paintcut as PC, paintfilm as PF
    painted = script.get("painted") or {}; shots = painted.get("shots") or []; plans = painted.get("plans"); fields = painted.get("fields") or {}
    ts = PF.shot_times(script, voice)
    if shots and all(isinstance(s, dict) and s.get("t0") is None and isinstance(s.get("start"), (int, float)) for s in shots):      # the older form of a shot's time
        ts = [(float(s["start"]), float(s["start"]) + PC._shot_secs(s)) for s in shots]
    views = []      # (film second it begins, ends, shot, view)
    for k, (a, b) in enumerate(ts[:len(shots)]):
        es = PC._entries(plans, k); at = a
        for n, e in enumerate(es):
            z = b if n == len(es) - 1 else min(b, at + float((e or {}).get("secs") or 0))
            if z > at: views.append((at, z, k, n))
            at = z
    cut = pieces(voice, c); a, b, _n = cut[-1]
    fps = PC.FPS; made = {}
    def up(k, n):
        if k not in made: made[k] = PA.upright(PC.upright(plans, shots, fields, k, k + 1, folder=folder), script)      # RULES 81: and what moves in the wide film moves here
        return copy.deepcopy(made[k][min(n, len(made[k]) - 1)])
    def piece(v, x, length, mouth=True):
        P = up(v[2], v[3]); n = max(1, round(length * fps))
        P["trim"] = {"skip": round(x - v[0], 4), "whole": float(P.get("secs") or 0) if x - v[0] + n / fps <= float(P.get("secs") or 0) + .1 else round(x - v[0] + n / fps, 4), **({"at": round(x, 4)} if mouth else {}), **({"calls": said_} if mouth and (said_ := CALL.over(voice, x, x + length, shots[v[2]], PF._row_for_shot(script, script.get("lines") or [], v[2]))) else {})}
        P["secs"] = n / fps; return P
    hit = [v for v in views if v[1] > a and v[0] < b]
    if not hit:      # nothing of the painted film meets this window: as slice_for_window answers
        first, last = PC.slice_for_window(shots, a, c["t1"])
        return PC.upright(plans, shots, fields, first, last, folder=folder)
    edges = [a] + [v[0] for v in hit[1:]] + [b]
    if len(hit) > 1 and edges[1] - a < 1 / 3: del hit[0], edges[1]
    if len(hit) > 1 and b - edges[-2] < 1 / 3: del hit[-1], edges[-2]
    out = []; edges = [round(e * fps) for e in edges]
    if c.get("pre"):
        rows = script.get("rows") or []; sp = _spans(script, voice) if rows else []
        s = c.get("s"); t = max(a, sp[s][0] / FPS) + .05 if isinstance(s, int) and 0 <= s < len(sp) else a
        v = next((v for v in views if v[0] <= t < v[1]), hit[0])
        out.append(piece(v, v[0], cut[0][2], mouth=False))
    if not c.get("pre") and (first := _act_first(shots, hit, a, b)) and (edges[1] - edges[0]) / fps > first[2] + .5:      # 2 Jan 2027 (P28): its strongest act in its first second, over the words it begins with; then it goes on from its beginning
        P = piece(hit[first[0]], first[1], first[2], mouth=False); P["layers"][0]["first_act"] = True; out.append(P); edges[0] += round(first[2] * fps)
    for v, x, y in zip(hit, edges, edges[1:]): out.append(piece(v, max(v[0], x / fps), (y - x) / fps))
    return out

def cut_sound(src, parts, out, loud=False, slap=False):
    """The named pieces of a recording, one after another, each filled with silence to its length; a short fade at every seam.
    counted on 23 films, 27 Dec 2026: `slap` no longer lays a made-up slap at t=0 (the first piece already begins at the first word, at its full level); loud = brought to the Shorts' loudness (SHORT_LUFS)."""
    f = []; files = []
    for k, part in enumerate(parts):
        (x, y, n), own = part, getattr(part, "own", {}).get(os.path.basename(str(src)))
        if own:      # a line the film does not hold (reelclose): its own file
            files += ["-i", own]; f.append(f"[{len(files) // 2}:a]aresample=48000,aformat=channel_layouts=mono,asetpts=PTS-STARTPTS,apad=whole_dur={n:.4f},atrim=0:{n:.4f}[a{k}]")
        elif y <= x:
            f.append(f"anullsrc=r=48000:cl=mono,atrim=0:{n:.4f},asetpts=PTS-STARTPTS[a{k}]")
        else:
            f.append(f"[0:a]atrim={x:.4f}:{y:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={max(0.0, y - x - 0.06):.4f}:d=0.06,apad=whole_dur={n:.4f},atrim=0:{n:.4f}[a{k}]")
    f.append("".join(f"[a{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1,aresample=48000[out]")
    raw = out + ".raw.wav" if loud else out
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, *files, "-filter_complex", ";".join(f), "-map", "[out]", raw], check=True, timeout=600)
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

FIND_TOP, FIND_SIZE = 264, 34          # the small writing's row, the highest the apps leave free, and its letters

def extras_on():
    """Cell SHORT_EXTRAS_ON, FALSE as it ships (2 January 2027): a Short carries its hook and its captions and nothing else; no standing question, no small writing at its end, and it ends on its own last picture."""
    return S("SHORT_EXTRAS_ON", bool)

def small_writing(script, ep, long_title, silent, total, opens="", standing=False):
    """31 Dec 2026 (C1-5): what else stands small on a Short, [(from, to, words, x, y, anchor)]: over the last seconds what the film still answers and where the whole of it is. A Short asks nobody to subscribe:
    its one wish is the film. Cell SMALL_WRITING_ON off: nothing. 1 Jan 2027: no search words any more; beside the hook and the captions they were a third thing to read.
    standing = the Short's own question stands at the top to the last picture (Job 96): then the film's name stands low, over the captions, and no second question is asked beside it."""
    from whatifs import filmteaser as TEASE, scenemend as MEND
    if not S("SMALL_WRITING_ON", bool) or not extras_on(): return []
    out = []
    try:
        if end := MEND.end_rows(long_title, "" if standing else opens): out.append((round(total - MEND.QUESTION_S, 3), total, end, SIZE[0] // 2, *((TEASE.WORDS_Y, 2) if standing else (FIND_TOP, 8))))
    except Exception as x: log(f"Short {ep}: its small writing was left out ({type(x).__name__}: {scrub(x)[:100]})", "WARN", ep)
    return out

def _two_rows(s):
    """A line broken once near its middle, between two words."""
    k = min((i for i, c in enumerate(s) if c == " "), key=lambda i: abs(i - len(s) / 2)); return s[:k] + "\\N" + s[k + 1:]

def hero_names(script):
    """The names the hero of this film speaks under."""
    people = [q for q in ((script or {}).get("paper") or {}).get("people") or [] if isinstance(q, dict) and str(q.get("name") or "").strip()]; first = str(people[0]["name"]).strip() if people else ""
    who = {str(l.get("who") or "").strip().lower() for l in (script or {}).get("lines") or []}; return ("hero",) if {"hero", first.lower()} <= who else ("hero", first)      # both speak: the one listed first is somebody else (as the voices are cast)

def captions(said, path, small=(), hero=(), hook="", eyes=(), hook_box=None):
    """The spoken words (two or three, large, in their speaker's colour: shortread), between the free column and its mirror, low: just above the apps' own rows, under a face. hero = the names the hero speaks under; hook = what
    already stands on the picture for its first HOOK_S, in hook_box; eyes = where the eyes of the faces are (shortread.eyes): no caption stands on them."""
    from whatifs import shortab as AB, shortread as RD
    W, H = SIZE; m = AB.measure(H); cap = AB.sizes(H, m)["Cap"]; edge = max(3, cap // 9); room = W - 2 * EDGE; least = AB.least_size(H, m)
    foot = LOW + 40; ev = RD.events(said, lambda t: AB._width(t, least, W, H, m) / room, lambda t, most: AB._fit(t, most, room, W, H, m), cap, hero, hook, HOOK_S, S("SHORT_CAPTION_LIT_ON", bool),
                                    (lambda rows: [(0 if f == H - foot else int(H - f), s) for f, s in RD.off_eyes(rows, eyes, lambda t, s: AB._width(t, s, W, H, m), H - foot, hook_box, HOOK_S)]) if eyes else None)
    if eyes: small = [(a, e, t, x, next((q for q in (y, *range(RD.TOP_ROW, RD.LOW_ROW, 24)) if an != 8 or not any(a - .3 <= at <= e + .3 and RD._meets([x - AB._width(t, FIND_SIZE, W, H, m) / 2, q, x + AB._width(t, FIND_SIZE, W, H, m) / 2, q + FIND_SIZE], b) for at, b in eyes)), y), an) for a, e, t, x, y, an in small]
    if eyes: small = _foot_off_eyes(small, eyes)
    ev += [f"Dialogue: 0,{AB._ts(a)},{AB._ts(e)},Small,,0,0,0,,{{\\an{an}\\pos({x},{y})}}{words}" for a, e, words, x, y, an in small]
    head = (f"[Script Info]\nScriptType: v4.00+\nWrapStyle: 2\nPlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\n" + AB._STYLE_FMT
            + f"Style: Cap,{AB.FONT},{cap},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,1,{edge},3,2,{EDGE},{EDGE},{foot},1\n"
            + f"Style: Small,{AB.FONT},{FIND_SIZE},&H30FFFFFF,&H30FFFFFF,&H40000000,&H64000000,1,0,0,0,100,100,1,0,1,3,0,7,0,0,0,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write(head + "\n".join(ev) + "\n")
    return path

def _foot_off_eyes(small, eyes):
    """Words that stand on their foot (anchor 2: the teaser's and the standing end words) go up together until no row lies on eyes."""
    from whatifs import shortab as AB, shortread as RD
    W, H = SIZE; m = AB.measure(H); blocks, moved = {}, {}
    for r in small:
        if r[5] == 2: blocks.setdefault((r[0], r[1]), []).append(r)
    for (a, e), rows in blocks.items():
        boxes = []
        for _a, _e, t, x, y, _an in rows:
            px = max([int(n) for n in re.findall(r"\\fs(\d+)", t)] or [FIND_SIZE]); said = re.sub(r"\{[^}]*\}", "", re.sub(r"\{\\p1\}.*?\{\\p0\}", "", t)).split("\\N")
            wide = max(AB._width(s, px, W, H, m) for s in said); boxes.append([x - wide / 2, y - px * 1.25 * len(said), x + wide / 2, y])
        near = [q for at, q in eyes if a - .3 <= at <= e + .3]; top = min(b[1] for b in boxes)
        up = next((d for d in range(0, int(top - RD.TOP_ROW) + 1, 24) if not any(RD._meets([b[0], b[1] - d, b[2], b[3] - d], q) for b in boxes for q in near)), None)
        if up is None: log("the Short's end words have no row clear of eyes: they keep their place", "WARN")
        for r in rows: moved[r] = r[:4] + (r[4] - (up or 0), r[5])
    return [moved.get(r, r) for r in small]

def hook_overlay(text, path):
    """Render an opening hook (<=6 words, no banned phrases) as a 1080x1920 transparent PNG inside clickrules.UPRIGHT_BAND, clear of app buttons. Returns (clean_text, [x0, y0, x1, y1])."""
    from PIL import Image, ImageDraw
    from whatifs import clickrules as CK, drawn as DR
    W, H = SIZE; clean = _clean_hook(text, 6)
    if not clean:
        Image.new("RGBA", SIZE, (0, 0, 0, 0)).save(path); return "", [0.0, 0.0, 0.0, 0.0]
    words = clean.split()
    lines = [clean] if len(words) <= 3 else [" ".join(words[:(len(words) + 1) // 2]), " ".join(words[(len(words) + 1) // 2:])]
    im = Image.new("RGBA", SIZE, (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    max_w = W - 2 * EDGE - 24; size = 128
    def tall(s):
        f = DR.font(s); bs = [dr.textbbox((0, i * int(s * 1.18)), x, font=f, stroke_width=max(4, s // 14)) for i, x in enumerate(lines)]
        return max(b[3] for b in bs) - min(b[1] for b in bs) + 32
    while size > 56:
        f = DR.font(size); sw = max(4, size // 14)
        if max(dr.textlength(x, font=f) + 2 * sw for x in lines) <= max_w and tall(size) <= HOOK_FOOT - HOOK_TOP: break
        size -= 4
    font = DR.font(size); sw = max(4, size // 14); step = int(size * 1.18)
    lo, hi = CK.UPRIGHT_BAND[0] * H / CK.UPRIGHT_SIZE[1], CK.UPRIGHT_BAND[1] * H / CK.UPRIGHT_SIZE[1]
    y = int(HOOK_TOP + 16 - min(dr.textbbox((0, i * step), x, font=font, stroke_width=sw)[1] for i, x in enumerate(lines)))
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

STAND_TOP, STAND_SIZE, STAND_LEAST, STAND_MOST = 330, 60, 40, 72      # Job 96: the standing question's first row (where the big hook stood, above a staged head's eyes at .32 of the height), its size, its least size, its letters at most

def stand_texts(p):
    """Job 96: the words that may stand on a piece once its big hook is gone, to its last picture: its little story's question, else its hook. What is longer than STAND_MOST letters is never torn, it does not stand."""
    return [t for t in (" ".join(str(p.get(k) or "").split()) for k in ("question", "hook")) if t and len(t) <= STAND_MOST]

def stand_top(box, eyes):
    """The first row of the standing question: its own (STAND_TOP), or one near it in the upper third on which it covers clearly fewer of the brows and eyes seen while it stands."""
    from whatifs import shortread as RD
    E = [b for t, b in eyes if t >= HOOK_S]; x0, y0, x1, y1 = box; hit = lambda top: sum(RD._meets([x0, y0 + top - STAND_TOP, x1, y1 + top - STAND_TOP], b) for b in E); own = hit(STAND_TOP)
    if not own: return STAND_TOP
    best = min(range(RD.TOP_ROW + 12, 481, 12), key=lambda top: (hit(top), abs(top - STAND_TOP))); return best if hit(best) < .5 * own else STAND_TOP

def stand_overlay(text, path, top=None):
    """Job 96: the standing question as a 1080x1920 transparent PNG: at most two short lines at the top (from STAND_TOP), inside clickrules.UPRIGHT_BAND, clear of the apps'
    right column (RIGHT) and the edges (EDGE), above where a staged face stands. Returns (its lines, [x0, y0, x1, y1]); no text, or one that does not fit whole = an empty picture and no box."""
    from PIL import Image, ImageDraw
    from whatifs import clickrules as CK, drawn as DR
    W, H = SIZE; im = Image.new("RGBA", SIZE, (0, 0, 0, 0)); text = " ".join(str(text or "").split())
    if not text: im.save(path); return [], [0.0, 0.0, 0.0, 0.0]
    dr = ImageDraw.Draw(im); room = W - 2 * max(EDGE, RIGHT); words = text.split()
    def split(f):
        if dr.textlength(text, font=f) <= room: return [text]      # one line if it fits, else the most even break into two
        best = None
        for k in range(1, len(words)):
            a, b = " ".join(words[:k]), " ".join(words[k:]); w = max(dr.textlength(a, font=f), dr.textlength(b, font=f))
            if w <= room and (best is None or w < best[0]): best = (w, [a, b])
        return best[1] if best else None
    size = STAND_SIZE
    while True:
        f = DR.font(size); got = split(f)
        if got: break
        if size > STAND_LEAST: size -= 2; continue
        im.save(path); return [], [0.0, 0.0, 0.0, 0.0]
    sw = max(3, size // 14); step = int(size * 1.18); y = STAND_TOP if top is None else top
    boxes = [dr.textbbox(((W - dr.textlength(x, font=f)) / 2, y + i * step), x, font=f, stroke_width=sw) for i, x in enumerate(got)]
    pad = 12; box = [min(b[0] for b in boxes) - pad, min(b[1] for b in boxes) - pad, max(b[2] for b in boxes) + pad, max(b[3] for b in boxes) + pad]
    dr.rounded_rectangle(box, radius=14, fill=(20, 14, 26, 150))
    for i, x in enumerate(got): dr.text(((W - dr.textlength(x, font=f)) / 2, y + i * step), x, font=f, fill=(255, 255, 255, 255), stroke_width=sw, stroke_fill=(23, 15, 28, 255))
    im.save(path)
    if CK.upright_faults(SIZE, [("the question", box)]): log(f"the standing question crosses the upright band: {box}", "WARN")
    return got, [float(v) for v in box]

LOOP_BACK_S = 0.6      # the last part of a Short turns into its first picture (never longer than cell SHORT_LOOP_S)

def hook_on(text, silent, path, eyes=()):
    """The hook high and free (shortread.hook); where a face stands in those rows, in its old place under it; never on anybody's eyes: then in the highest rows that are free of them, smaller where there are few."""
    from whatifs import shortread as RD
    E = [b for t, b in eyes if t <= HOOK_S + .3]; hit = lambda got: any(RD._meets(got[1], b) for b in E)
    got = hook_overlay(text, path) if RD.face_up_there(silent, HOOK_S) else RD.hook(text, path)
    if not hit(got): return got
    for other in (RD.hook, hook_overlay):
        if not hit(now := other(text, path)): return now
    for tall in (192, 140, 100):
        if (foot := RD.free_foot(E, SIZE[0] - 2 * EDGE, tall, 0, sky=True)) is not None: return RD.hook(text, path, (foot - tall, foot))
    return RD.hook(text, path, (RD.TOP_ROW, RD.TOP_ROW + 100))

def join(silent, sound, ass, out, seconds, hook_png=None, back=False, stand_png=None, stand_to=None, cuts=(), loops=False):
    """The drawn picture, the opening hook, the words on it and the sound: the Short's file. back = its words do not lead into its start: its last moment turns into its first picture (31 Dec 2026, C1-2), so that it comes round without a jump; nothing runs backwards."""
    from whatifs import shortab as AB, shorts2 as SH
    fd = AB.fonts_dir()
    if os.name == "nt": ass, fd = (x and "'" + x.replace("\\", "/").replace(":", "\\:") + "'" for x in (ass, fd))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", sound]
    rate = 0.0
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate", "-of", "csv=p=0", silent], capture_output=True, text=True, timeout=60)
        num, den = (int(x) for x in r.stdout.strip().split("/")); rate = num / den if den else 0.0
    except Exception: pass
    hook = bool(hook_png and os.path.isfile(hook_png)); from whatifs import shortread as RD
    push = RD.first_push(silent, rate); push = TC.lead(silent) + ("," + push if push else ""); lead = push + ","      # a first moment in which nothing moves is moved in on
    if hook: cmd += ["-i", hook_png]
    stand = bool(stand_png and os.path.isfile(stand_png)); si = 3 if hook else 2      # Job 96: the standing question takes the big hook's rows the moment it is gone, so that one line stands there and never two
    if stand: cmd += ["-i", stand_png]
    when = "*".join(([f"gt(t,{HOOK_S:g})"] if hook else []) + ([f"lt(t,{stand_to:.3f})"] if stand_to is not None else []))      # stand_to = the second the film's teaser begins: the question is the story's, and ends with it
    stands = (lambda a: f"[{a}];[{a}][{si}:v]overlay=0:0" + (f":enable='{when}'" if when else "")) if stand else (lambda a: "")
    turn = min(LOOP_BACK_S, S("SHORT_LOOP_S", float)) if back and rate and seconds > 3 and extras_on() else 0.0
    if turn > 0:      # the first frame, held, comes up over the last moment; it is whole two frames before the end
        chain = (f"[0:v]{lead}split[m][f];[f]trim=end_frame=1,loop=loop=-1:size=1:start=0,setpts=N/({rate:g}*TB),format=yuva420p,fade=t=in:st={seconds - turn:.3f}:d={max(.05, turn - 2 / rate):.3f}:alpha=1[first];"
                 f"[m][first]overlay=0:0:shortest=1" + (f"[b];[b][2:v]overlay=0:0:enable='between(t,0,{HOOK_S:g})'" if hook else "") + stands("s") + (f",ass={ass}:fontsdir={fd}" if ass else "") + "[v]")
        cmd += ["-filter_complex", chain, "-map", "[v]", "-map", "1:a"]
    elif hook:
        vf = (f"[0:v]{push}[p];[p]" if push else "[0:v]") + f"[2:v]overlay=0:0:enable='between(t,0,{HOOK_S:g})'" + stands("s") + (f",ass={ass}:fontsdir={fd}" if ass else "") + "[v]"
        cmd += ["-filter_complex", vf, "-map", "[v]", "-map", "1:a"]
    elif stand:
        cmd += ["-filter_complex", (f"[0:v]{push}" if push else "[0:v]null") + stands("s") + (f",ass={ass}:fontsdir={fd}" if ass else "") + "[v]", "-map", "[v]", "-map", "1:a"]
    else:
        cmd += (["-vf", f"{lead}ass={ass}:fontsdir={fd}"] if ass else ["-vf", push] if push else []) + ["-map", "0:v", "-map", "1:a"]
    coding = ["-b:v", "16M", "-maxrate", "16M", "-bufsize", "32M", "-level", "4.2"] if rate >= 50 else ["-crf", "19"]      # at 50 or 60 a second: held to what 1080p60 asks, as comicstage.code_words
    cmd += ["-t", f"{seconds:.3f}", "-c:v", "libx264", "-preset", "veryfast", *coding, *TC.TAGS, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", *SH.CLEAN, "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True, timeout=900)
    from whatifs import shortab as AB
    AB.level(out, (*SH.CLEAN, "-movflags", "+faststart"))      # RULES 7
    from whatifs import filefix as FIX      # K86: loops = its words lead into its own start: only then is its end held to its start; every other Short goes softly out (end_fade)
    if "the loop's end" in FIX.finish(out, cuts=cuts, loops=loops): AB.level(out, (*SH.CLEAN, "-movflags", "+faststart"))      # the mended end moved the loudness: measured again
    return out

COVER_OPEN = frozenset(w.lower() for w in DANGLE) | frozenset("can could will would shall should may might must is are am was were be been being have has had do does did got every each any some no between when while if than then only who what which how because about over under after before until without through like".split())      # words a cover never ends on when its title went on

def cover_words(title):
    """Two or three words of the film's title, without its "What if you could"; where its first three end in mid-phrase, its last two words."""
    from whatifs import growth as GR
    core = re.sub(r"(?i)^\s*(what\s+(if|happens\s+(if|when)|would\s+happen\s+if)\s+((you|your)\s+)?((could|can|were|was|woke\s+up\s+and)\s+)?)+", "", str(title or "")).strip(" ?!.") or str(title or "")
    core = re.sub(r"(?i)^(?:a|an|the)\s+(?=\S+\s+\S)", "", core)      # Job 122: no cover spends one of its few words on "A" or "The" ("A YARD")
    w = GR.thumb_words(core, 3).split()
    if len(w) < len(core.split()) and w and (w[-1].lower().strip(",") in COVER_OPEN or w[-1].lower().endswith(("'s", "\u2019s"))): w = []
    end = str(title or "").strip(" ?!.").split()[-2:]
    return " ".join(w if len(w) >= 2 else end[1:] if len(end) == 2 and end[0].lower() in ("a", "an", "the") else end).upper()

COVER_STRONG = frozenset("stop wait sit stay run leave go look listen hide quiet silence move drop come back hold no never not don't won't can't couldn't wouldn't shouldn't refuse cannot".split())
COVER_FILLER = frozenset("hi hey hello oh ah uh um yeah yes okay ok well".split())
COVER_NEAR_S = 2.5


def _cover_bare(w):
    return re.sub(r"[^a-z0-9']+", "", str(w or "").lower()).strip("'")


def spoken_cover(said, hero=(), names=(), at=None):
    """Strongest 1-4 word spoken line (else up to 6 words, else a whole sentence of up to 6) for a Short's cover, never the last line and never a name alone ("" = use title words).
    When `at` is given, prefers a line within COVER_NEAR_S of that second before falling back to all candidates."""
    said = [u for u in said or () if not u.get("tease")]      # the teaser's sentence stands behind the story: its last line is still the last
    if len(said) < 2: return ""
    hero_low = {str(h or "").strip().lower() for h in (hero or ()) if str(h or "").strip()}
    name_set = {_cover_bare(x) for x in (*hero_low, *(names or ()), *(u.get("who") or "" for u in said)) if _cover_bare(x)}
    total_end = max((float(u.get("end") or 0.0) for u in said), default=0.0)
    half = total_end / 2.0
    cands, whole = [], [" ".join(str(u.get("text") or "").split()) for u in said[:-1]]
    tries = [(4, [(i, t) for i, t in enumerate(whole)]), (6, [(i, t) for i, t in enumerate(whole)]), (6, [(i, x) for i, t in enumerate(whole) for x in re.split(r"(?<=[.!?])\s+", t)])]      # a short line, else a longer one, else one whole sentence
    for tier, most, idx, u, text in ((tier, m, i, said[i], t.strip().strip('"\'\u201c\u201d\u2018\u2019')) for n, (m, texts) in enumerate(tries) for i, t in texts for tier in [n]):
        if cands and tier != cands[0][3]: break
        ws = text.split()
        if not 1 <= len(ws) <= most: continue
        bares = [_cover_bare(w) for w in ws]
        if not any(bares): continue
        if len(ws) == 1 and bares[0] in name_set: continue
        if all(b in name_set | COVER_FILLER or not b for b in bares): continue
        st_ = float(u.get("start") or 0.0); en_ = float(u.get("end") or st_)
        near = at is not None and (st_ - COVER_NEAR_S <= float(at) <= en_ + COVER_NEAR_S)
        is_hero = 1 if str(u.get("who") or "").strip().lower() in hero_low else 0
        first_half = 1 if st_ <= half else 0
        cmd = 2 if any(b in COVER_STRONG for b in bares) else (1 if text.endswith(("!", "?")) else 0)
        score = (is_hero and first_half, is_hero, first_half, cmd, -len(ws), -idx)
        cands.append((near, score, text, tier))
    if not cands: return ""
    near_cands = [c for c in cands if c[0]]
    pool = near_cands if near_cands else cands
    return max(pool, key=lambda c: c[1])[2]


def _cover_key_word(words):
    """Index of the word to paint yellow in a spoken Short cover line."""
    for i, w in enumerate(words):
        if _cover_bare(w) in COVER_STRONG: return i
    cands = [(len(_cover_bare(w)), i) for i, w in enumerate(words) if _cover_bare(w) and _cover_bare(w) not in (COVER_OPEN | DANGLE)]
    return max(cands)[1] if cands else max(0, len(words) - 1)


def _boxes_hit(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def cover(frame, title, path, said=None, hero=(), names=(), eyes=(), at=None):
    """The strongest frame with the strongest short spoken line (capitals, no quotation marks, key word yellow) or two/three title words,
    between row 260 and row 1660 and inside the free width, avoiding known eyes."""
    from PIL import Image, ImageDraw, ImageEnhance
    from whatifs import clickrules as CK, coverquiet as CQ, drawn as DR, loudcover as LC
    spoken = spoken_cover(said, hero, names, at=at) if said else ""
    frame = CQ.frame(frame, LC.BUSY_MOST)      # 1 Jan 2027: a crowded ground gets less light before the words are laid on it
    W, H = SIZE; im = ImageEnhance.Color(Image.open(frame).convert("RGB").resize(SIZE, Image.LANCZOS)).enhance(1.15); dr = ImageDraw.Draw(im)
    if not spoken:
        w = cover_words(title).split(); size = 240
        if len(w) > 2: w = [" ".join(w[:2]), w[2]] if len(w[0] + w[1]) <= len(w[1] + w[2]) else [w[0], " ".join(w[1:])]
        wide = lambda: max(dr.textlength(x, font=DR.font(size)) + 2 * (size // 14) for x in w)
        while size > 70 and (wide() > W - 2 * RIGHT or int(size * 1.12) * len(w) > 480): size -= 6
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
    # Spoken line: capitals, no quotation marks, key word yellow, rest white, thick black edge.
    raw_ws = re.sub("[\"\u201c\u201d]", "", spoken).upper().split()
    key_i = _cover_key_word(raw_ws)
    tokens = [(tok, i == key_i) for i, tok in enumerate(raw_ws)]
    if len(tokens) > 4:      # two even rows
        split = min(range(1, len(tokens)), key=lambda k: max(len(" ".join(t[0] for t in tokens[:k])), len(" ".join(t[0] for t in tokens[k:])))); lines = [tokens[:split], tokens[split:]]
    elif len(tokens) > 2:
        split = 2 if len("".join(t[0] for t in tokens[:2])) <= len("".join(t[0] for t in tokens[1:])) else 1
        lines = [tokens[:split], tokens[split:]]
    else:
        lines = [tokens]
    line_text = lambda ln: " ".join(t[0] for t in ln)
    size = 220
    while size > 64 and (max(dr.textlength(line_text(ln), font=DR.font(size)) + 2 * max(4, size // 12) for ln in lines) > W - 2 * RIGHT or int(size * 1.12) * len(lines) > 480):
        size -= 6
    lo, hi = CK.UPRIGHT_BAND[0] * H / CK.UPRIGHT_SIZE[1], CK.UPRIGHT_BAND[1] * H / CK.UPRIGHT_SIZE[1]
    eye_boxes = [list(e[1] if isinstance(e, (list, tuple)) and len(e) == 2 and isinstance(e[1], (list, tuple)) else e) for e in (eyes or ()) if e]
    from whatifs import shortread as RD
    eye_boxes = [[x0 - .15 * r, y0 - .3 * r, x1 + .15 * r, max(y1, y0 + (RD.EYE_UP + 1.3) * r)] for x0, y0, x1, y1 in eye_boxes for r in [(x1 - x0) / (2 * RD.EYE_X)]]      # the whole face, mouth and chin too
    font = DR.font(size); step = int(size * 1.12); sw = max(4, size // 12); y = 1620 - step * len(lines)
    def box_at(yy, fnt, stp, stroke):
        ys = [dr.textbbox(((W - dr.textlength(line_text(ln), font=fnt)) / 2, yy + i * stp), line_text(ln), font=fnt, stroke_width=stroke) for i, ln in enumerate(lines)]
        return [min(b[0] for b in ys), min(b[1] for b in ys), max(b[2] for b in ys), max(b[3] for b in ys)]
    while True:
        box = box_at(y, font, step, sw)
        if not CK.upright_faults((W, H), [("the words", box)]) and not any(_boxes_hit(box, eb) for eb in eye_boxes): break
        cands = [int(hi) - int(box[3] - y) - 2, int(lo) - int(box[1] - y) + 2]
        for eb in eye_boxes:
            cands += [int(eb[1]) - int(box[3] - y) - 18, int(eb[3]) - int(box[1] - y) + 18]
        picked = None
        for cy in cands:
            cb = box_at(cy, font, step, sw)
            if not CK.upright_faults((W, H), [("the words", cb)]) and not any(_boxes_hit(cb, eb) for eb in eye_boxes):
                picked = cy; break
        if picked is not None: y = picked; break
        if box[3] > hi: y -= int(box[3] - hi) + 1
        elif box[1] < lo: y += int(lo - box[1]) + 1
        if size <= 64:
            if any(_boxes_hit(box_at(y, font, step, sw), eb) for eb in eye_boxes): log("the cover's line has no room clear of the faces", "WARN")
            break
        size = max(64, size - 6); font = DR.font(size); step = int(size * 1.12); sw = max(4, size // 12)
        y = max(int(lo), min(int(hi) - step * len(lines), y))
    for ln in lines:
        full = line_text(ln); x = (W - dr.textlength(full, font=font)) / 2
        for k, (tok, is_key) in enumerate(ln):
            piece = tok + (" " if k < len(ln) - 1 else "")
            dr.text((x, y), piece, font=font, fill=(255, 210, 63) if is_key else (255, 255, 255), stroke_width=sw, stroke_fill=(23, 15, 28))
            x += dr.textlength(piece, font=font)
        y += step
    im.save(path, quality=92); return path

def draw(sheet, wd, out):
    """The paper drawn upright (draw.mjs, 1080x1920) and coded as one silent film. Handles 1 or 2 places cleanly."""
    shots = sheet.get("shots") or []; fps = sheet["fps"]; out_fps = sheet.get("out_fps", fps)
    groups = []
    for s in shots:
        pl = s.get("set") or s.get("place") or sheet.get("place")
        if groups and groups[-1][0] == pl: groups[-1][1].append(s)
        else: groups.append((pl, [s]))
    if len(groups) <= 1:
        frames = os.path.join(wd, "frames"); shutil.rmtree(frames, ignore_errors=True); js = os.path.join(wd, "paper.json")
        with open(js, "w", encoding="utf-8", newline="\n") as f: json.dump(sheet, f)
        CG.run_draw(js, frames, 0, sheet.get("out_frames", sheet["frames"]), size=SIZE)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{out_fps:g}", "-i", os.path.join(frames, "f%05d.jpg"), *CG.code_words(out_fps, SIZE), out], check=True, timeout=1800)
        shutil.rmtree(frames, ignore_errors=True)
        return out
    parts = []
    for idx, (pl, g) in enumerate(groups):
        a, b = g[0]["from"], g[-1]["to"]; t0, t1 = a / fps, b / fps
        sub_shots = [dict(copy.deepcopy(s), **{"from": s["from"] - a, "to": s["to"] - a}) for s in g]
        sub_said = [dict(w, t0=round(max(w["t0"], t0) - t0, 3), t1=round(min(w["t1"], t1) - t0, 3)) for w in sheet.get("said") or [] if w["t1"] > t0 and w["t0"] < t1]
        sub = dict(sheet, place=pl, frames=b - a, shots=sub_shots, said=sub_said, out_fps=out_fps, out0=CG.out_count(0, a, out_fps), out_frames=CG.out_count(a, b, out_fps), t_ref=a / fps)
        p_out = os.path.join(wd, f"part_{idx}.mp4"); frames = os.path.join(wd, f"frames_{idx}"); js = os.path.join(wd, f"paper_{idx}.json")
        shutil.rmtree(frames, ignore_errors=True)
        with open(js, "w", encoding="utf-8", newline="\n") as f: json.dump(sub, f)
        CG.run_draw(js, frames, 0, sub["out_frames"], size=SIZE)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{out_fps:g}", "-i", os.path.join(frames, "f%05d.jpg"), *CG.code_words(out_fps, SIZE), p_out], check=True, timeout=1800)
        shutil.rmtree(frames, ignore_errors=True)
        parts.append(p_out)
    lst = os.path.join(wd, "parts.list.txt")
    with open(lst, "w", encoding="utf-8", newline="\n") as f: f.write("".join(f"file '{os.path.abspath(x)}'\n".replace("\\", "/") for x in parts))
    from whatifs import filefix as FIX
    FIX.join(parts, out, lst)
    for x in parts + [lst]:
        if os.path.exists(x): os.remove(x)
    return out


# ------------------------------------------------------------------ which film is next & posting schedule
def _state(lid):
    r = next((r for r in ST.rows(KIND) if r.get("id") == lid), None)
    try: d = json.loads((r or {}).get("json") or "{}")
    except ValueError: d = {}
    return {"made": d.get("made") or [], "now": d.get("now"), "plan": d.get("plan") or [], "no": d.get("no") or "", **{k: d[k] for k in ("picks", "rest", "wait", "said", "marks_tries", "free_up") if d.get(k)}, **({"marks": d["marks"]} if isinstance(d.get("marks"), list) else {})}      # marks: Job 88's little stories, asked once a film ([] = none stood)      # picks: visits that broke while its scene was chosen; rest: put aside until then by a fault of our own

def _rests(st, now): return any((t := parse_iso(st.get(k))) and now < t for k in ("rest", "wait"))

def _no_room(lid, st, p, now):
    """1 Jan 2027: a Short that the money or the machine has no room for now is no lost one: its days do not run, and for ROOM_REST_H hours the other films' Shorts are asked first."""
    p["since"] = iso(now); st["wait"] = iso(now + dt.timedelta(hours=ROOM_REST_H)); _keep(lid, st, now)

def _step_back(lid, now):
    """K79: a service that did not answer, or a painting that could not be bought today, is no try of the Short: it is given back, and for ROOM_REST_H hours the other films' Shorts are asked first. Its days run on, so that it ends."""
    st = _state(lid); p = st["now"]
    if p: p["tries"] = max(0, int(p.get("tries") or 0) - 1)
    st["wait"] = iso(now + dt.timedelta(hours=ROOM_REST_H)); _keep(lid, st, now)

def _ours(lid, now):
    """30 Dec 2026: a visit our own code broke is no try of the Short: it is given back, and the film rests a day, so that the others get theirs meanwhile."""
    st = _state(lid); p = st["now"]
    if p: p["tries"] = max(0, int(p.get("tries") or 0) - 1)
    elif st.get("picks"): st["picks"] -= 1
    st["rest"] = iso(now + dt.timedelta(days=1)); _keep(lid, st, now)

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

def learn_rows(now=None, kind=KIND, marked=None):
    """What came of our scene Shorts, from the numbers read anyway (no new request): one {"ep", "lid", "about", "views", "glance", "at3",
    "watched_pct", "at"} a scene Short at least 7 days public whose record and row stand, oldest first. Only our own Shorts, only ones really
    shown to strangers and tested by YouTube
    (lifetime.judged: tested or passed) (storycold._unshown, the measure turns.py uses; a row YouTube says nothing of falls back to that same feed line on
    its Lifetime row, or to views_7d alone). The share that stayed is lifetime.standin's (glance/at3) and the average watched from its days.
    A lost or empty record, a deleted or private one (no address, no row): skipped, nothing stops. kind, marked = another road's rows and mark, read alike (ownshort)."""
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
    marked = marked or (lambda sp: mark(sp)[0])
    try: story_rows = ST.rows(kind)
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
                if not sp or not str(sp.get("yt_id") or "").strip() or not marked(sp): continue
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
                if LIFE.judged(v, pub) not in LIFE.COUNTS: continue      # K45: under the owner's line (900 views) YouTube has not tested it: it teaches nothing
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

def out_from(pub, nth):
    """The hour from which the nth Short of a film that went public at `pub` may be posted: its day (SCENE_AFTER_D), never nearer to the film than LONG_SHORT_GAP_H (also where a person posts it)."""
    return pub + max(dt.timedelta(days=after_d(nth)), dt.timedelta(hours=S("LONG_SHORT_GAP_H", float)))

def post_wait(row, now=None):
    """'' when a scene Short may post now, else why it waits: long film must be public on YouTube; the 1st, 2nd and 3rd Short go out 1, 3 and 5 days after it (AFTER_D, out_from); never views."""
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
    if "follow_up=" in str(row.get("turns") or ""): return ""      # an ordered follow-up does not wait the days of an ordinary scene
    sibs = sorted([r for r in store().rows("Specials") if scene_of(r) == lid], key=lambda r: (str(r.get("ts") or ""), str(r.get("id") or "")))
    nth = next((idx + 1 for idx, r in enumerate(sibs) if str(r.get("id")) == str(row.get("id"))), 1)
    need_d = after_d(nth)
    ready_at = out_from(pub, nth)
    if now < ready_at:
        return f"scene Short #{nth} waits until {ready_at:%d %b %H:%M} UTC ({need_d}d after long film)"
    if nth >= 2 and now < pub + dt.timedelta(days=APART_MOST_D) and _last_post_is_sibling(lid, sibs, now) and _another_ready(lid, now):      # job 95 (2): never two Shorts of ONE long film in a row while another film's lies ready; an empty day is worse
        return f"scene Short #{nth} waits until another post is out, at most until {pub + dt.timedelta(days=APART_MOST_D):%d %b %H:%M} UTC"
    return ""

APART_MOST_D = 6      # job 95 (2): the second Short of a film waits for another post at most until this day after the film

def _another_ready(lid, now):
    """Does a finished Short that is not of this long film lie ready to go out: a story of its own, or a scene of another film whose own day has come?"""
    from whatifs import shorts2 as SH, shown as SHOWN
    rows = store().rows("Specials"); films = {str(r.get("id")): r for r in rows if r.get("kind") == "setfilm"}; nth = {}
    for r in sorted((r for r in rows if scene_of(r)), key=lambda r: (str(r.get("ts") or ""), str(r.get("id") or ""))): nth.setdefault(scene_of(r), []).append(str(r.get("id")))
    for r in SH.on_way(rows, now):
        other = scene_of(r)
        if other == lid: continue
        if not other: return True
        long_ = films.get(other) or {}; pub = SHOWN.public_hour(long_, now) if long_.get("status") == "POSTED" and str(long_.get("yt_id") or "").strip() else None
        if pub and now >= out_from(pub, nth[other].index(str(r.get("id"))) + 1): return True
    return False

def _last_post_is_sibling(lid, sibs, now):
    """Job 95 (2): is our newest post on YouTube (tab Specials, POSTED, public by its hour) a Short of this same long film?"""
    from whatifs import shown as SHOWN
    rows = [r for r in store().rows("Specials") if r.get("status") == "POSTED" and str(r.get("yt_id") or "").strip()]
    hours = SHOWN.public_hours(rows, now); out = [(t, str(r.get("id"))) for r in rows if (t := hours.get(str(r.get("id")))) and t <= now]
    if not out: return False
    newest = max(out)[1]
    return newest != lid and newest in {str(r.get("id")) for r in sibs}

def due(now=None, but=()):
    """The long film a scene job would work on now, "" = none. Respects SCENE_SHORTS (0..3).
    1st Short when public; the 2nd and 3rd when SCENE_SHORTS allows them and their posting day has come (AFTER_D: 3 and 5 days after the film went public), OR the 1st passed AGAIN_VIEWS. A further Short by any way only while the next long film is paid for (carried)."""
    if not on(): return ""
    from whatifs import manage as MG, shown as SHOWN
    if MG.paused(): return ""
    now = now or now_utc()
    try:
        from whatifs import longcold as LC
        lid = LC.scene_for()      # JOB K15 door 0, first change: a scene Short of the film nobody was shown, with its link, before the standing order
        if lid and lid not in but and lid in {str(r["id"]) for r in films(now)}:
            st = _state(lid)      # a film with nothing left to cut must not hold up every other; the extra Shorts it earned keep their own guards below
            good = sum(1 for x in st["made"] if not x.get("failed"))
            if not _rests(st, now) and (st["now"] or not st["no"] and good < room(now) and (not good or carried(lid, now))): return lid
    except Exception: pass
    cap = room(now)
    all_ = {str(r.get("id")) for r in ST.rows(KIND)}; rows = [r for r in films(now) if str(r["id"]) not in but and not _rests(_state(str(r["id"])), now)]
    got = [str(r["id"]) for r in rows]; by_id = {str(r["id"]): r for r in rows}
    begun = next((i for i in all_ if i not in but and (st := _state(i))["now"] and not _rests(st, now)), "")
    if begun: return begun
    if (lid := follow_due(now)) and lid not in but: return lid      # a scene that took off: its film's next scene before the standing order
    for lid in got:
        st = _state(lid)
        if not st["no"] and not any(not x.get("failed") for x in st["made"]) and sum(1 for x in st["made"] if not str(x.get("failed") or "").startswith("upright")) < max(2, cap) + SCENES_TRIED - 1: return lid      # a scene put aside for the phone picture is no try
    from whatifs import monday as MON
    if limit() >= 2 and MON.second_ok():      # YouTube shows our Shorts to nobody and no other place is connected: no second one is made
        for lid in got:
            st = _state(lid); good = [x for x in st["made"] if not x.get("failed")]
            if st["no"] or not 1 <= len(good) < limit(): continue
            pub = SHOWN.public_hour(by_id[lid], now); old = pub is not None and now >= pub + dt.timedelta(days=after_d(len(good) + 1))
            if (old or views(good[0]["ep"]) >= AGAIN_VIEWS) and carried(lid, now) and room(now, lid) > len(good): return lid      # 1 Jan 2027: one door for every further Short: is the next long film paid for (carried)?
    from whatifs import follow7 as F7
    for lid in got:      # 29 Dec 2026: the Shorts beyond the limit that a film that runs has earned, never more than one a day
        st = _state(lid); good = sum(1 for x in st["made"] if not x.get("failed"))
        more = F7.extra(lid)
        if not more or good and not carried(lid, now): continue
        cap = room(now, lid)
        ran = [i for i, x in enumerate(st["made"]) if not x.get("failed")]      # one failed try AFTER the ordinary Shorts is made up for, no more
        lost = sum(1 for x in st["made"][ran[cap - 1] + 1 if 0 < cap <= len(ran) else 0:] if x.get("failed"))
        if not st["no"] and cap <= good < cap + more and lost <= 1 and not any(str(x.get("at") or "").startswith(iso(now)[:10]) for x in st["made"]) and F7.public(by_id[lid].get("yt_id")): return lid
    return ""


# ------------------------------------------------------------------ a scene that takes off gets its follow-up (K45)
def _special(key): return next((r for r in store().rows("Specials") if str(r.get("id")) == str(key)), None) or {}

def follow_order(now=None, lid=""):
    """The follow-up that is served now (tab Breakout_Queue, written by ladder.order_followup): the oldest open order of a scene Short whose film is
    public - one hit at a time; with `lid`, only if it is that film's. None = none."""
    from whatifs import ladder as LAD, shorts2 as SH
    public = None
    for q in LAD.open_orders():
        of = scene_of(_special(q.get("video_key")))
        if not of or SH.given_up(q): continue
        public = {str(r["id"]) for r in films(now)} if public is None else public
        if of in public: return q if not lid or of == lid else None
    return None

def follow_due(now):
    """The film whose next scene an order waits for, "" = none. A follow-up is one Short more: a full month (SCENE_SHORTS_MONTH) or a next
    long film that is not paid for (carried) holds it, as the pause and every door hold every Short."""
    q = follow_order(now)
    if not q or not free_most() and _month_made(now) >= S("SCENE_SHORTS_MONTH", int): return ""      # one made of the film's own moved scenes takes neither; whether it is one is asked before it begins (run)
    lid = scene_of(_special(q.get("video_key")))
    if not carried(lid, now): return ""
    return "" if _rests(_state(lid), now) else lid

def hurried(now=None):
    """Is a follow-up's scene owed and not tried lately? Then the sets' job draws it before the next step of a long film: its order has a clock."""
    from whatifs import manage as MG, shorts2 as SH
    now = now or now_utc()
    if not on() or MG.paused(): return False
    lid = due(now); q = follow_order(now, lid) if lid and lid == follow_due(now) else None
    if not q: return False
    plan = str(q.get("plan") or ""); tried = parse_iso(plan.split("last try ", 1)[1][:20]) if "last try " in plan else None
    return not tried or (now - tried).total_seconds() >= SH.ORDER_WAIT_H * 3600

def took_off(key, hours, now):
    """A scene Short took off: the waiting idea nearest to its film goes first (follow7). Returns the plain words of what happens, for his card;
    "" = `key` is no scene Short (the order is then not of this road)."""
    lid = scene_of(_special(key))
    if not lid: return ""
    from whatifs import follow7 as F7, publicdoor as DOOR
    first = F7._first_idea(lid, now)
    idea = ("No waiting idea is near it, so the long films keep their order." if not first else
            f"The written story '{first[1]}' now goes first." if first[0] == "paper" else f"The waiting idea '{first[1]}' now goes first for a long film.")
    st = _state(lid); st["said"] = dict(st.get("said") or {}, **{str(key): idea}); _keep(lid, st, now)
    if not on() or st["no"] and not st["now"]:
        why = "No unused scene is left in its film" if on() else "Scene Shorts are switched off"
        _close_order(key, "", now)
        return f"{why}, so no follow-up Short is made. {idea} Nothing to do."
    shut = "No Short is made before a joined ten-second scene made you feel it, this one too. " if DOOR.felt_lock() else ""
    return (f"The next unused scene of the same film is to be cut as your next Short within {int(hours)} hours, from the same money and in the same slots as every "
            f"Short; a pause, a full month or a shut door holds it as they hold every Short, and if no unused scene is left, none is made. {shut}{idea} "
            "Nothing to do; Stop it means no follow-up Short is cut.")

def _close_order(key, ep, now):
    from whatifs import ladder as LAD
    LAD.order_done(key, ep, now)
    if not ep: store().update(LAD.QUEUE, "video_key", key, {"plan": "1 follow-up Short; no unused scene: only the waiting idea goes first"})

def _say_done(key, lid, words):
    """His open card of this hit says what was done, in its own place: no second message."""
    from whatifs import notify as NT
    row = _special(key); yt = str(row.get("yt_id") or "")
    card = next((c for c in NT.open_rows() if c.get("dedupe_key") == f"breakout|{yt}"), None)
    if card: store().update("Owner_Actions", "id", card["id"], {"text": f"Your Short '{row.get('title') or key}' took off. {words} {(_state(lid).get('said') or {}).get(str(key), '')} Nothing to do. https://youtu.be/{yt}",
                                                                  "buttons": json.dumps([["OK", "OK"]])})

def _no_follow(q, lid, now):
    """The film has no unused scene: the order is closed with the idea alone."""
    key = q["video_key"]; _close_order(key, "", now)
    _say_done(key, lid, "No unused scene is left in its film, so no follow-up Short is made.")
    log(f"scene of {lid}: no unused scene for the follow-up of {key}: only the waiting idea goes first", "INFO", lid)
    return {"ok": False, "why": "no unused scene is left for the follow-up", "id": lid}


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
        from whatifs import ladder as LAD, scenemend as MEND
        MEND.tidy(now)
        q = follow_order(now, lid)
        if q and _state(lid)["no"] and not _state(lid)["now"]: return _no_follow(q, lid, now)
        out = _run(lid, now)
        if q and follow_order(now, lid):      # still owed: nothing left to cut closes it, a try that made nothing is written down with its reason
            st = _state(lid)
            if st["no"] and not st["now"]: _no_follow(q, lid, now)
            elif not out.get("ok") and (out.get("why") or out.get("waits")): LAD.order_tried(q["video_key"], str(out.get("why") or out.get("waits")), now)
        if out.get("skipped") == NOT_PUBLIC and (other := due(now, (*but, lid))): return run(other, now, (*but, lid))      # one that is private or taken away keeps no other from its Short
        return out
    except Exception as x:
        from whatifs import comicstage as CG
        if isinstance(x, CG.NotDrawn):      # our machine drew nothing: no try of the Short; the film rests a day, its WAIT_D days run on
            try: _ours(lid, now)
            except Exception as e: log(f"scene of {lid}: its try was not given back: {scrub(e)[:120]}", "WARN")
        elif said := our_fault(x):
            _swallowed(said)
            try: _ours(lid, now)
            except Exception as e: log(f"scene of {lid}: its try was not given back: {scrub(e)[:120]}", "WARN")
        else:
            from whatifs import drift as DR
            try:
                if DR.away(x) and (_state(lid)["now"] or {}).get("tries"): _step_back(lid, now)      # a service that did not answer
            except Exception as e: log(f"scene of {lid}: it did not step back: {scrub(e)[:120]}", "WARN")
        log(f"scene of {lid}: the job broke: {type(x).__name__}: {scrub(x)[:200]}", "WARN"); return {"ok": False, "why": scrub(x)[:200], "id": lid}

def _load(path):
    with open(path, encoding="utf-8") as f: return json.load(f)

def _run(lid, now):
    from whatifs import governor as G, publicdoor as DOOR, publish as PUB, shorts2 as SH, storyrun as STR
    st = _state(lid); p = st["now"]
    if p:      # a scene begun and not finished in WAIT_D days (its film taken away, a painting that never comes) is left out: it never holds the next one back
        since = parse_iso(p.get("since"))
        if not since: p["since"] = iso(now); _keep(lid, st, now)
        elif now - since >= dt.timedelta(days=WAIT_D):
            from whatifs import notify as NT
            NT.send("special_held", f"A scene Short of one of your films was not finished in {WAIT_D} days and is left out.", (), tier="now", episode=p["ep"], dedupe_key=f"special_held|waited|{p['ep']}")
            return _closed(lid, st, p, now, {"ok": False, "id": p["ep"], "why": f"it was not finished in {WAIT_D} days"}, failed=True)
    long_ = next((r for r in films(now) if str(r["id"]) == lid), None)
    if not long_: return {"ok": False, "skipped": NOT_PUBLIC, "id": lid}
    if PUB.yt_status(long_["yt_id"]) != "public": return {"ok": False, "skipped": NOT_PUBLIC, "id": lid}
    st = _state(lid); cap = room(now, lid)
    good = [x for x in st["made"] if not x.get("failed")]
    from whatifs import follow7 as F7, ladder as LAD
    p = st["now"]
    if p and p.get("follow_up") and not any(o.get("video_key") == p["follow_up"] for o in LAD.open_orders()):      # his Stop, or its clock ran out
        if p.pop("for_order", None):      # begun for that order alone: left; the ordinary rules may cut it in their own time
            st["now"] = None; _keep(lid, st, now); return {"ok": False, "skipped": "its follow-up was stopped", "id": lid}
        p.pop("follow_up"); _yt_turn(st, p, cap); _keep(lid, st, now)      # Job 105: no longer a follow-up: its YouTube turn is decided again
    owed = follow_order(now, lid) if follow_due(now) == lid else None
    if not st["now"] and not owed and len(good) >= cap + F7.extra(lid): return {"ok": False, "skipped": "limit reached", "id": lid}
    film = {"id": lid}; wd = os.path.join(WORK, f"{lid}_scene"); src = os.path.join(wd, "film"); os.makedirs(src, exist_ok=True)
    have = SF._back(film, src, "script"); have.update(SF._back(film, src, "voice"))
    if not {"script", "voice"} <= set(have): st.update(no="its script and voices are not kept", now=None); _keep(lid, st, now); return {"ok": False, "why": st["no"], "id": lid}
    script, voice = _load(os.path.join(src, "script.json")), _load(os.path.join(src, "voice.json")); p = st["now"]
    if p and not isinstance(p.get("about"), dict):      # a scene chosen before its record: computed now, before anything is drawn
        try: p["about"] = scene_about(script, voice, p)
        except Exception: pass
    if not p:
        if _refused(st) >= SCENES_TRIED: return {"ok": False, "why": st["no"] or UPRIGHT_NO, "id": lid}
        taken = [s for x in st["made"] for s in (x.get("scenes") or [x["scene"]])]
        if script.get("drawer") != "stage" and not _painted(script) and not KT.is_kit(script): st["no"] = "it was not drawn by our stage"
        elif S("PAINTED_ON", bool) and not _painted(script) and not KT.is_kit(script): st["no"] = "it is a film of an older look"
        elif int(st.get("picks") or 0) >= TRIES:      # a day's rest and asked again: never "no Short of this film for good"
            st.pop("picks"); st["rest"] = iso(now + dt.timedelta(days=1)); _keep(lid, st, now); return {"ok": False, "skipped": "rests a day", "why": f"{TRIES} visits broke while its scene was chosen", "id": lid}
        else:
            st["picks"] = int(st.get("picks") or 0) + 1; _keep(lid, st, now)      # counted before the choice: one that breaks here never holds the other films' Shorts up for ever
            c = None
            from whatifs import onestart as ONE, samestory as SAME
            queued = [x for x in ONE.still(script, voice, st.get("plan") or []) if x.get("scene") not in taken] if "marks" in st or not marks_on() else []      # Job 105: while the film's marks are owed, its next piece asks for them again
            if queued:
                c = queued[0]; st["plan"] = queued[1:]
            else:
                if "marks" not in st and marks_on():      # Job 88: the film's little stories, from its paper or ONE small call of its writer, kept so it is asked once
                    got = marks_of(script, voice, lid, long_title=str(long_.get("title") or ""))      # Job 105: only an answer is kept; no answer is asked again, MARKS_TRIES times in all
                    if got is not None or int(st.get("marks_tries") or 0) + 1 >= MARKS_TRIES: st["marks"] = got or []; st.pop("marks_tries", None)
                    else: st["marks_tries"] = int(st.get("marks_tries") or 0) + 1
                    _keep(lid, st, now)
                cands = pick_scenes(script, voice, taken=taken, n=3, now=now, marks=st.get("marks") or None) if marks_on() else []
                if not cands: cands = pick_scenes(script, voice, taken=taken, n=3, now=now)      # no little story can be drawn upright: the present search
                cands = _later(cands, 3 if _refused(st) else max(1, cap - len(good)))
                if cands:
                    if not _refused(st):
                        try: SF._back(film, src, "film")      # its pictures: the scenes are told back with them
                        except Exception as x: log(f"scene of {lid}: its film did not come down for the choice ({type(x).__name__}): the scenes are read without pictures", "WARN", lid)
                    picked = [dict(c, unjudged=True) for c in cands] if _refused(st) else look_pick(script, voice, cands, lid, limit=max(1, cap - len(good)), long_title=str(long_.get("title") or ""), film=os.path.join(src, "film.mp4"))      # after a scene that lost somebody nothing is asked again
                    picked = with_yt(sorted(picked or [], key=lambda x: (not x.get("send"), x.get("t0", FIRST_FILM_S) < FIRST_FILM_S, x.get("alone") is False, not x.get("loops"))), len(good))      # 31 Dec 2026 (C1-2): of the cuts chosen, one whose last words lead into its first ones goes first; the others follow
                    picked = SAME.openings(script, voice, picked, SAME.kept_of(st))      # K80: the film's Shorts open differently
                    if picked: c, st["plan"] = picked[0], picked[1:]
                if c is None:
                    c = choose(script, voice, taken, now=now); c = c and SAME.openings(script, voice, [dict(c, unjudged=True)], SAME.kept_of(st))[0]
            st.pop("picks", None)
            if not c and not st["made"]: c = max(candidates(script, voice, taken, loose=True), key=lambda x: (x["score"], -x["i"], -x["j"]), default=None)      # the best run of lawful length
            if not c and _refused(st): return _no_upright(lid, st, long_, now)
            if not c: st["no"] = "no run of its lines holds a question and its answer with two in the picture" if not st["made"] else "no second scene can be cut of it"
            else:
                if not isinstance(c.get("about"), dict):
                    try: c["about"] = scene_about(script, voice, c)
                    except Exception: pass
                from whatifs import paintalive as PA
                p = st["now"] = _yt_turn(st, dict(c, ep=f"SH{now:%Y%m%d%H%M%S}", tries=0, since=iso(now), **({"follow_up": owed["video_key"], "for_order": True} if owed else {})), cap)      # Job 105: YouTube or not is decided now, as the piece begins
                if PA.own_only() and len(good) >= limit() - free_most(): p["new"] = []      # the film's further Shorts are staged from the paintings the film has: nothing is painted for them (FREE_SHORTS_FILM)
        _keep(lid, st, now)
        if not p: log(f"scene of {lid}: no Short can be cut of this film: {st['no']}", "INFO", lid); return {"ok": False, "why": st["no"] or "no second scene can be cut of it", "id": lid}
    if owed and not p.get("follow_up"): p["follow_up"] = owed["video_key"]; _yt_turn(st, p, cap); _keep(lid, st, now)      # Job 105: an ordered follow-up goes to YouTube
    ep = p["ep"]
    made_row = next((r for r in store().rows("Specials") if str(r.get("id")) == ep), None)
    if made_row and made_row.get("made"): return _closed(lid, st, p, now, {"ok": True, "id": ep, "did": "was made"}, wd=wd)      # its row stands: Publishing and shorts2.hand_again have it from here
    ok, why = DOOR.may_start("short", now, form=STR.FORM, scene=True)
    own = free_short(p) or KT.is_kit(script)      # our own 3D kit stages it anew for the phone: nothing is painted or bought
    if ok: ok, why = SH._budget_ok(G.SHORT_ASKS_INR, now, free=True) if own else SH._budget_ok(0.0, now)      # a scene costs no rupee of its own; the month's room for a Short is asked as for every Short
    if ok and not own and free_most() and not p.get("alive_asked") and (_month_made(now) >= S("SCENE_SHORTS_MONTH", int) if p.get("follow_up") else len(good) >= _room_new(now) + F7.extra(lid)): ok, why = False, "it needs new pictures, and the month has no place for one more Short of that kind"      # a hit's next scene is one Short more than its film's own, but never one more than the month's (follow_due leaves that to this line while the cell stands)
    if ok and not own and not p.get("alive_asked"):      # fewer Shorts, never still ones: none is begun whose pictures the machine could not move
        from whatifs import governor as G, onestart as ONE, paintalive as PA
        beside = getattr(PA, "phone_beside", None)      # 1 Jan 2027: a bought maker that may be asked now moves this Short while the machine is shut or its dollars are the films'
        if PA.by_machine() and G.long_first() and PA.short_usd() < PA.SHORT_USD - 1e-9 and not ONE.waiting(p) and not (beside and beside(lid)) and not _free_up(lid, script, voice, p): ok, why = False, "the month's machine money is the long films': no moving Short today"; _waits(lid, ep, long_)
    if ok and good and not p["tries"] and not carried(lid, now): ok, why = False, "the month's next long film is not paid for yet"
    if not ok: _no_room(lid, st, p, now); log(f"scene of {lid}: no room for a Short now: {scrub(why)[:200]}", "INFO", lid); return {"ok": False, "skipped": "no room", "why": str(why)[:200], "id": ep}
    if p["tries"] >= TRIES: return _closed(lid, st, p, now, {"ok": False, "id": ep, "why": f"{TRIES} tries did not finish it"}, failed=True, wd=wd)
    p["tries"] += 1; _keep(lid, st, now)
    if look_on() and p.get("unjudged") and not p.get("told"):      # Job 88: before anything is drawn, a stranger reads a piece that code chose alone (look_pick tells the others back already); one mend, then it is left out and the next piece goes on
        said, why = stranger_look(script, p, lid)
        from whatifs import samestory as SAME
        if said == "lost" and not p.get("mended") and (m := mend_for_stranger(script, voice, p)) and SAME.free_whatif(script, SAME.kept_of(st)):      # K80: never a second What-if opening
            p.update(m, mended=True); _keep(lid, st, now); said, why = stranger_look(script, p, lid)
        if said == "lost": _worse(lid, f"a stranger could not tell its scene back: {why}")      # a note: the Short is made
        if said == "unasked": log(f"scene of {lid}: {why}; the piece goes on as today", "INFO", ep)
        p["told"] = said; _keep(lid, st, now)
    ups = None
    from whatifs import paintcut as PC0; PC0.STOOD.clear()
    if _painted(script) and "silent" not in SF._rows({"id": ep}):      # composed and measured before a word is paid for or a frame is drawn
        ups, lost = _upright_views(lid, script, voice, p, src)
        from whatifs import comicfilm as CF, flowplan as FP
        if not own: ups, lost = FP.short(lid, script, p, ups, src, lost, lambda: _keep(lid, st, now), lambda inr: CF._had(lid) + inr <= _film_stop(lid) + 1e-9 and SH._budget_ok(inr, now)[0])      # a flowing film's scenes are painted anew for the phone, never cut out of the wide picture
        else: ups, lost = _upright_openings(lid, st, script, voice, ups, src, lost, now)      # a further Short: at least its first picture and its deed upright (FREE_UPRIGHT_FIELDS); without the money it is made as before
        if lost and not own and FP.on() and FP.of(script): _keep(lid, st, now); _step_back(lid, now); return {"ok": False, "waits": "its upright paintings are not all there yet", "id": ep}      # no scene is put aside for a painting that could not be bought today: it is asked again until its days are over
        if lost:
            log(f"scene of {lid}: scene {p['scene']} is not drawn, somebody would be outside the phone picture: {'; '.join(lost[:3])}", "WARN", ep)
            st["made"].append({"ep": ep, "scene": p["scene"], "at": iso(now), "lid": lid, "failed": "upright: somebody would be outside the phone picture"}); st["now"] = None
            _keep(lid, st, now)
            return _no_upright(lid, st, long_, now) if _refused(st) >= SCENES_TRIED else _run(lid, now)
    if not p.get("words_done"):      # once per Short, kept before anything is drawn: its hook words and title by the film's writer, or the wish shortened
        p.update(hook_words(script, voice, p, lid, long_title=str(long_.get("title") or ""))); p["words_done"] = True
        if p.get("words_by") == "wish" and S("SCENE_HOOKWORDS_ON", bool): _worse(lid, "its title and first words are the film's wish, shortened by code")
        if p.get("unjudged"): _worse(lid, "its scene was chosen by code: nobody told it back as a stranger")
        if isinstance(p.get("about"), dict): p["about"]["hook"] = p["hook"]
        spare_titles(p, now); _keep(lid, st, now)
    one = {"id": ep}; silent = os.path.join(wd, "silent.mp4")
    if "silent" in SF._rows(one): SF._back(one, wd, "silent")
    elif _painted(script):
        from whatifs import comicfilm as CF, paintalive as PA, paintcut as PC
        plain = copy.deepcopy(ups)      # phone() tells a view without a clip by the one beside it: a second try starts from the views as they were staged
        moved = PA.phone(p, ups, script, src, lambda: _keep(lid, st, now), lambda inr: CF._had(lid) + inr <= _film_stop(lid) + 1e-9, film=lid, voice=voice)      # every view moves here too, staged for the phone and not cut out of the wide film
        if PA.on() and PA.ready() and moved < PA.MOVING_LEAST:
            p.pop("alive_asked", None); _keep(lid, st, now); return {"ok": False, "waits": f"only {moved:.0%} of the phone version really moves", "id": ep}      # no slideshow goes out as a Short: the next job asks again, TRIES times
        if PA.on() and PA.ready() and moved < 1.0 and not p.get("alive_again"):      # K37: before the worse views go out, the better way once more
            p["alive_again"] = True; _keep(lid, st, now)
            more = copy.deepcopy(plain); got = PA.phone(p, more, script, src, lambda: _keep(lid, st, now), lambda inr: CF._had(lid) + inr <= _film_stop(lid) + 1e-9, film=lid, voice=voice, again=True)
            if got >= moved: ups, moved = more, got
        if PA.on() and moved < 1.0: _worse(lid, f"{1 - moved:.0%} of its views have no clip of their own")
        from whatifs import facewhole as FW, finish as FIN
        PC.draw(FIN.first_light(FW.known(ups, [q.get("at") for q in ups], script), [sum(q["secs"] for q in ups[:i]) for i in range(len(ups))], script), src, wd, silent)      # its first seconds readable in daylight (1 Jan 2027)
        from whatifs import shotjump as SJ; SJ.short(lid, p, ups, script, voice, src, silent)      # 1 Jan 2027: as in the long film
        if PC.STOOD: _worse(lid, f"{len(set(PC.STOOD))} shot(s) drawn in their plainest form")
        SF._store(one, "silent", wd, ["silent.mp4"] + [n for n in ("silent.mp4" + FW.SEEN,) if os.path.exists(os.path.join(wd, n))])      # with where its faces stand: no letter is laid on their eyes
    elif KT.is_kit(script): KT.short(script, voice, pieces(voice, p), silent, act=not p.get("pre")); SF._store(one, "silent", wd, ["silent.mp4"] + [n for n in ("silent.mp4.faces.json",) if os.path.exists(os.path.join(wd, n))])      # our own 3D kit: the same deeds staged anew for the phone
    else:
        with CG.laid_own(script):      # the film's written own scenes, laid for this drawing and taken away after: an upright cut of a moment draws it as the film drew it
            draw(paper(script, voice, p), wd, silent)
        SF._store(one, "silent", wd, ["silent.mp4"])
    if _painted(script) or KT.is_kit(script): _clothes(lid, st, p, silent, wd, now, long_, sum(n for _a, _b, n in pieces(voice, p)))      # before the hook is laid on: its words are chosen with its picture
    return _finish(lid, st, p, long_, script, voice, wd, src, silent, now)

def _worse(lid, what):
    """K37: what the Short of this long film has from a worse way, in one line on the film's record."""
    from whatifs import worse as WS
    WS.add_to_film(lid, "short", what)


def _upright_views(lid, script, voice, p, src):
    """The scene's painted shots composed upright, and who they would lose (paintcut.report), [] = nobody."""
    from whatifs import paintcut as PC, paintfilm as PF
    painted = script.get("painted") or {}
    SF._back({"id": lid}, src, "film")
    PF.fetch_fields(script, src, {"id": lid})
    at = times(voice); a = at[p["w"]][0] if p.get("pre") and p.get("w") in at else p["t0"]
    first, last = PC.slice_for_window(painted.get("shots") or [], a, p["t1"])
    fields = painted.get("fields") or {}
    for k, x in enumerate((painted.get("shots") or [])[first:last], first):      # a fault from outside: this try only, no scene is put aside for it
        away = [name for name, _pic, _kind in PC._named(x, fields) if not os.path.isfile(PC._resolve(PC._field(fields, name)["pic"], src))]
        if away: raise RuntimeError(f"shot {k + 1}: no painted picture for {', '.join(dict.fromkeys(away))}: it could not be fetched")
    ups = painted_cut(script, voice, p, src)      # each view cut to its own sound (last86); composed by paintcut.upright, everybody staged (U1b)
    shots = painted.get("shots") or []
    of = [shots[P["at"]] if isinstance(P, dict) and isinstance(P.get("at"), int) and 0 <= P["at"] < len(shots) else {} for P in ups]
    return ups, PC.report(ups, of, painted.get("fields") or {}, folder=src, only_lost=True)

def _refused(st):
    """How many scenes in a row were put aside because the upright picture would lose somebody."""
    n = 0
    for x in reversed(st["made"]):
        if not str(x.get("failed") or "").startswith("upright"): break
        n += 1
    return n

def _waits(lid, ep, long_):
    """The long films come first: this Short is not given up and no try is counted; it waits for machine dollars no film needs, and its owner sees that once."""
    from whatifs import notify as NT
    try: NT.send("slot_skipped", f"The Short of the film '{long_.get('title') or lid}' waits: this month's film machine is kept for the long films still to come. It is made by itself as soon as something is left, at the latest when the new month begins. Nothing to do.", dedupe_key=f"shortwaits|{ep}")
    except Exception as e: log(f"that the Short of {lid} waits was not put on a card ({type(e).__name__})", "WARN", lid)

def _no_upright(lid, st, long_, now):
    """Every scene tried would lose somebody: no Short, said in the log and on his card in plain words."""
    from whatifs import notify as NT
    st.update(no=UPRIGHT_NO, now=None); _keep(lid, st, now)
    log(f"scene of {lid}: no Short: {UPRIGHT_NO} (scenes tried: {_refused(st)})", "WARN", lid)
    NT.send("slot_skipped", f"No Short was made from the film '{long_.get('title') or lid}': in every scene tried, somebody who matters would have been outside the upright phone picture. The long film is not touched. Nothing to do.",
            dedupe_key=f"upright|{lid}")
    return {"ok": False, "why": UPRIGHT_NO, "id": lid}

def _closed(lid, st, p, now, out, failed=False, wd=None):
    rec = {"ep": p["ep"], "scene": p["scene"], "at": iso(now), "lid": lid}      # its record of what the scene is (and how it was leaned/turned) stays with it, for learn_rows
    if isinstance(p.get("about"), dict): rec["about"] = p["about"]
    if p.get("lean"): rec["lean"] = p["lean"]
    if len(p.get("scenes") or []) > 1: rec["scenes"] = list(p["scenes"])
    if not failed: rec["kept"] = {k: v for k, v in p.items() if k != "about"}      # until the film judge has spoken: what a mend of it is made from (scenemend)
    if not failed: rec["opens"] = {k: p[k] for k in ("i", "w", "pre") if k in p}      # stays when "kept" goes: the film's other Shorts open on other words (samestory.kept_of)
    if "yt" in p: rec["yt"] = bool(p["yt"])      # Job 105: whether it really had a YouTube turn, and whether it counts against the best two
    if p.get("free"): rec["free"] = True
    st["made"].append({**rec, **({"failed": str(out.get("why"))[:120]} if failed else {})}); st["now"] = None; _keep(lid, st, now)
    try: SF.clean(p["ep"]) if failed else None
    except Exception as x: log(f"scene of {lid}: its steps stay on the Drive: {scrub(x)[:120]}", "WARN", p["ep"])
    if wd:
        clean_work(wd, keep={os.path.basename(out["path"])} if out.get("path") else ())
    log(f"scene of {lid}: {out.get('why') or out.get('did') or 'made'} ({p['ep']})", "WARN" if failed else "INFO", p["ep"])
    if key := p.get("follow_up"):
        from whatifs import ladder as LAD
        if failed: LAD.order_tried(key, ("held: " if out.get("path") else "") + str(out.get("why")), now)      # a file our checks stopped counts as a held try
        else:
            _close_order(key, p["ep"], now)
            _say_done(key, lid, f"The next unused scene of the same film was cut as a Short: '{_special(p['ep']).get('title') or p['ep']}'; it goes the way of every Short.")
    return out

def title_of(long_title, p):
    """The Short's own title of at most 60 letters, never its long film's (two uploads under one title are taken for copies): the written title, else the scene's question, else the hook's words."""
    t = " ".join(BAN_RX.sub("", str(p.get("title") or "")).split()).strip("\"' ")
    if t and 6 <= len(t) <= 60 and t.lower() != str(long_title).strip().lower(): return t[0].upper() + t[1:]
    q = " ".join(str(p.get("question") or "").split()).strip("\"' ")
    if q.endswith("?") and 12 <= len(q) <= 60 and q.lower() != str(long_title).strip().lower(): return q[0].upper() + q[1:]
    h = _fit60(cap_words(p.get("hook")))
    if h and h.lower() != str(long_title).strip().lower(): return h
    base = _fit60(long_title or "")
    if base and base.lower() != str(long_title).strip().lower(): return base
    tail = " - scene" + (f" {p['scene']}" if p.get("scene") else "")
    return whole_words(base, 60 - len(tail)).rstrip(" ,;:!?") + tail if base else "A strange scene"

SPARE = "shorttitles"      # a Short's other lawful titles, and the day its title was looked up again


def spare_titles(p, now=None):
    """Keeps the Short's other written titles for the day it goes out (free_title)."""
    if p.get("titles"): SPL._row(SPARE, p["ep"], now, json=SPL._js({"titles": list(p["titles"])[:2]}))


def free_title(row, now=None):
    """The row of a Short about to go out: its title is looked up once more on its day, as a long film's is (demand.day_title). When others have practically the same one by now it goes out under its other title: a written one of a film's Short, the
    story's own second one of a told Short. Written on its row first, so a second try sends the same. Never a hold."""
    from whatifs import besidehit as BH, demand as DM, storycold as COLD
    ep, title = str(row.get("id") or ""), str(row.get("title") or "")
    if not BH.shelf_on() or not title: return row
    try:
        kept = next((json.loads(r.get("json") or "{}") for r in ST.rows(SPARE) if str(r.get("id")) == ep), {})
        if kept.get("searched"): return row
        SPL._row(SPARE, ep, now, json=SPL._js(dict(kept, searched=iso(now or now_utc()))))
        more = list(kept.get("titles") or []) or [t for t in [COLD.second_title(ep, title)] if t]; ours = {str(r.get("title") or "").strip().lower() for r in store().rows("Specials") if str(r.get("id")) != ep}
        new = DM.day_title(ep, title, more, lambda t: t.strip().lower() not in ours)
        if new == title: return row
        store().update("Specials", "id", ep, {"title": new}); return dict(row, title=new)
    except Exception as x: log(f"Short {ep}: its title was not looked up again ({scrub(x)[:100]}): it stays", "WARN", ep); return row


def own_title(title, lid, ep):
    """A title another Short of this film has already gets a number: two uploads under one title are taken for copies."""
    have = {str(r.get("title") or "").strip().lower() for r in store().rows("Specials") if str(r.get("id")) != ep and mark(r)[0] == lid}
    t, n = title, 2
    while t.strip().lower() in have: t = f"{whole_words(title, 50).rstrip(' ,;:!?.')} - part {n}"; n += 1
    return t

def _shape(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=60)
    return r.stdout.strip()

FRONT_PAD_S, FRONT_LEAST_S = 0.02, 0.05      # JOB 119 (1): a hush at the front is cut so that the first word or blow stands this near the first frame; a lead under FRONT_LEAST_S is no hush worth a cut

def _meta_fault(path, text, ep):
    """K85: what is wrong with the file for Instagram and Facebook, "" = nothing: the free looks the master gets (its picture, its shape, its loudness: shortab.loudness inside LUFS_BAND). An unread meter is no fault."""
    from whatifs import shortab as AB, storyrun as STR
    lu = AB.loudness(path)[0]
    return STR.seen({"path": path}, text, ep)[0] or ("" if _shape(path) == f"{SIZE[0]},{SIZE[1]}" else "it is not upright") or ("" if lu is None or AB.LUFS_BAND[0] <= lu <= AB.LUFS_BAND[1] else f"it is {lu:g} LUFS loud")

def hush(path):
    """JOB 119 (1): None = the finished Short sounds from its first frame AS A PHONE PLAYS IT (sound.first_second, the law of contract.p_short_sound: SHORT_SOUND_BY_S, SHORT_SOUND_MIN_DB); else why not, in words."""
    from whatifs import sound as SD
    r = SD.first_second(path); by, mn = S("SHORT_SOUND_BY_S", float), S("SHORT_SOUND_MIN_DB", float)
    if r["onset_s"] is None: return "on a phone it is silent in its first second and a half"
    if r["onset_s"] > by + 1e-6: return f"on a phone its first sound comes at {r['onset_s']:g} s (inside {by:g} s)"
    if r["db_200"] < mn - 1e-6: return f"on a phone its first fifth of a second is only {r['db_200']:g} dBFS loud (at least {mn:g}): it fades in"
    return None

def first_sound_s(path, upto=60.0):
    """JOB 119 (1): the second at which a sound file first sounds AS A PHONE PLAYS IT (the band and the level of sound.first_second), None = never inside `upto` seconds."""
    import math
    import numpy as np
    from whatifs import sound as SD
    sr = 16000
    raw = subprocess.run(["ffmpeg", "-v", "error", "-t", f"{upto:g}", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-af", f"highpass=f={SD.PHONE_HZ},highpass=f={SD.PHONE_HZ}", "-f", "s16le", "-"], capture_output=True, timeout=300).stdout
    x = np.frombuffer(raw, "<i2").astype(np.float64) / 32768.0; hop = sr // 100
    for k in range(0, max(0, len(x) - hop), hop):
        if 20 * math.log10(max(1e-6, float(np.sqrt(np.mean(x[k:k + hop] ** 2))))) >= SD.ONSET_DB: return round(k / sr, 3)
    return None

def front(silent, mix, voices, said, total, wd):
    """JOB 119 (1): the hush at the start of a scene Short mended by code, before it is a fault: the first spoken word or the first blow (whichever sounds first on a phone) is
    moved to the front - the picture, the sound and the voices lose the same lead, the words' clock moves with them. (silent, mix, voices, said, total, lead); lead 0 = nothing was cut."""
    word = min((float(u["start"]) for u in said if u.get("start") is not None), default=None); blow = first_sound_s(mix)
    at = min([t for t in (word, blow) if t is not None], default=None)
    if at is None: return silent, mix, voices, said, total, 0.0
    lead = round(max(0.0, at - FRONT_PAD_S), 3)
    if lead < FRONT_LEAST_S or total - lead < SHORT_S[0] * 0.5: return silent, mix, voices, said, total, 0.0
    from whatifs import truecolour as TC      # job 117 lesson 7
    def cut(src, out, video=False):
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{lead:.3f}", "-i", src] + (["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", *TC.TAGS] if video else ["-vn"]) + [out]
        subprocess.run(cmd, check=True, timeout=900); return out
    silent2 = cut(silent, os.path.join(wd, "front_silent.mp4"), video=True); mix2 = cut(mix, os.path.join(wd, "front_mix.wav")); voices2 = cut(voices, os.path.join(wd, "front_voice.wav"))
    moved = [dict(u, start=round(u["start"] - lead, 3), end=round(u["end"] - lead, 3), words=[dict(w, s=round(max(0.0, w["s"] - lead), 3), e=round(max(0.0, w["e"] - lead), 3)) for w in u.get("words") or []]) for u in said]
    log(f"scene Short: a hush of {lead:g} s at its front was cut, so that its first word or blow opens it", "INFO")
    return silent2, mix2, voices2, moved, round(total - lead, 3), lead

COVER_TRIES = 12      # JOB 119 (2): so many moments of the file are ranked when the chosen cover frame is dark, empty or unreadable on a phone

def readable(png):
    """JOB 119 (2): {ok, why} of a cover frame: bright and spread enough for a phone in daylight (shortseat.light, the law of frame 1) and its picture still holding something at phone size (art.phone_check, the spread at 168 x 94)."""
    from whatifs import art as ART
    from whatifs.org import shortseat as SEAT
    from PIL import Image
    r = SEAT.light_of(png)
    with Image.open(png) as im: small = ART.phone_check(im.convert("RGB"))
    why = [] if r["ok"] else [f"it is too dark or too empty for a phone (grey {r['luma']:g}, at least {r['luma_min']:g}; spread {r['contrast']:g}, at least {r['contrast_min']:g})"]
    if small < r["contrast_min"] - 1e-9: why.append(f"at phone size it reads as nothing (spread {small:.1f}, at least {r['contrast_min']:g})")
    return {"ok": not why, "why": "; ".join(why)}

def strong_seconds(silent, total, wd, n=COVER_TRIES):
    """JOB 119 (2): moments of the whole file, the strongest frame first (the measure of cover_second: edges and colour)."""
    import numpy as np
    from PIL import Image
    f = os.path.join(wd, "cover_rank.png"); got = []
    for k in range(n):
        t = round(0.1 + (max(0.2, float(total) - 0.3)) * k / max(1, n - 1), 3)
        if os.path.exists(f): os.remove(f)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", silent, "-frames:v", "1", f], timeout=120)
        if not os.path.exists(f): continue
        with Image.open(f) as im: a = np.array(im.convert("RGB").resize((180, 320)), float)
        got.append((np.abs(np.diff(a.mean(2), axis=0)).mean() + np.abs(np.diff(a.mean(2), axis=1)).mean() + 0.1 * a.std(2).mean(), t))
    return [t for _v, t in sorted(got, key=lambda x: -x[0])]

def child_seen(script, said, t):
    """45, the long cover's rule: is a child the main face at second t of the Short? The one the camera is on, else who speaks there, by the paper's ages (clickrules.children_of)."""
    from whatifs import clickrules as CK, paintfilm as PF
    if not said: return False
    k = min(said, key=lambda u: max(u["start"] - t, t - u["end"], 0.0))["line"]; lines = script.get("lines") or []; row = PF._row_for_line(script, k)
    who = [str(w.get("person") if isinstance(w, dict) else w) for w in row.get("who") or ()]; on = str((row.get("camera") or {}).get("on") or "")
    main = on if on in who else str((lines[k] if 0 <= k < len(lines) else {}).get("who") or ""); kids = CK.children_of(script.get("paper"))
    return CK.is_child(main, kids) if main else bool(who) and all(CK.is_child(w, kids) for w in who)


def cover_frame(silent, total, wd, at, shot, child=lambda t: False):
    """JOB 119 (2): the cover frame of a scene Short, written to `shot`: the frame at `at`, unless it is dark, empty or unreadable on a phone - then the next strong frame that reads. (second, why the first was replaced or "")."""
    def grab(t): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", silent, "-frames:v", "1", shot], check=True, timeout=300)
    grab(at); first = readable(shot)
    why = "a child is its main face" if child(at) else "" if first["ok"] else first["why"]
    if not why: return at, ""
    for t in [*strong_seconds(silent, total, wd), *(k + 0.5 for k in range(int(total)) if child(at))]:      # total = where the Short's own story ends
        if abs(t - at) < 0.05 or child(t): continue
        grab(t)
        if readable(shot)["ok"]:
            log(f"scene Short: its cover frame at {at:g} s was replaced by the frame at {t:g} s ({why})", "INFO"); return t, why
    grab(at); return at, why + " (no other frame reads better: the first stays)"


CHOSEN = "cover_second.txt"      # beside the silent file: what _clothes chose, for cover_second


def cover_second(silent, total, wd=None):
    """The second _clothes chose for this Short's cover, else the clearest strong moment of a drawn file, never out of its last third (shortread.cover_seconds gives the best three for whoever looks). Always inside the file."""
    from whatifs import shortread as RD
    try:
        with open(os.path.join(wd or "", CHOSEN), encoding="ascii") as f: return min(float(f.read()), max(0.0, float(total) - 0.1))
    except (OSError, ValueError): return RD.cover_seconds(silent, total)[0]


def _still(silent, t, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", silent, "-frames:v", "1", out], check=True, timeout=300); return out


def _clothes(lid, st, p, silent, wd, now, long_, total):
    """_choose, and its second laid beside the file, where cover_second finds it. Never holds a Short."""
    at = _choose(lid, st, p, silent, wd, now, long_, total)
    with open(os.path.join(wd, CHOSEN), "w", encoding="ascii") as f: f.write(f"{at:.3f}")
    return at


END_BED_S, END_BED_DB, END_LEAST_DB, END_STEP_S, END_OVER_S = 1.5, -31.0, -38.0, 0.25, 0.6      # 1 Jan 2027 (clip one of film one): a Short comes round; where its end falls silent the turn is heard as a hole
def _ordered_hush(script, voice, p):
    """Does the story itself order silence at this Short's end (the hush before a blow, a world that stands still)?"""
    cut = pieces(voice, p)[-1]; b = cut[1]; a = b - END_BED_S; clock = voice.get("clock") or {}
    if any(float(x) < b and float(y) > a for _i, x, y in clock.get("alone") or []): return True
    rows = script.get("rows") or []
    try: return any(isinstance(r, dict) and r.get("still_world") is True and x / FPS < b and y / FPS > a for r, (x, y) in zip(rows, _spans(script, voice)))
    except Exception: return False

END_FADE_S, END_TAIL_ZERO_S, END_WORD_STOP_S = 0.35, 0.1, 0.1  # fade out ringing tail before end_bed lays the place recording


def end_fade(path, said, script, voice, p):
    """Fade everything softly out over the last END_FADE_S (quarter sine) to zero for the last END_TAIL_ZERO_S,
    starting no earlier than the end of the last spoken word. Ordered hush or a word into the last END_WORD_STOP_S: untouched."""
    import numpy as np, soundfile as sf
    if _ordered_hush(script, voice, p): return False
    info = sf.info(str(path)); x, r = sf.read(str(path), dtype="float64", always_2d=True); n = len(x)
    if n < 2 or r <= 0: return False
    dur = n / float(r)
    last_end = max(
        (float(w.get("e", w.get("t1", u.get("end", 0.0)))) for u in (said or ()) if isinstance(u, dict) for w in (u.get("words") or [u]) if isinstance(w, dict)),
        default=0.0,
    )
    if last_end > dur - END_WORD_STOP_S: return False
    start = max(n - int(round(END_FADE_S * r)), int(round(last_end * r)))
    if start >= n: return False
    stop = max(start, n - int(round(END_TAIL_ZERO_S * r)))
    if stop > start:
        x[start:stop] *= np.cos(np.linspace(0.0, 0.5 * np.pi, stop - start, dtype=np.float64))[:, None]
    if stop < n:
        x[stop:n] = 0.0
    out = x[:, 0] if info.channels == 1 else x
    sf.write(str(path), out, r, subtype=info.subtype)
    return True


def end_bed(path, said, script, voice, p, seed="end", faded=False):
    """The place goes on under a Short's last second and a half to its very last sample: where a quarter of a second there lies under END_LEAST_DB, the place's own recording is laid under it from the last word on, unfaded at
    its end, and the same recording goes on over the first END_OVER_S, so that end and beginning are one place. The story's own hush stays. "" = it is there, or was laid; else why not (a note, never a hold)."""
    import numpy as np, soundfile as sf
    from whatifs import stagesound as SO, storysound as SS
    x, r = sf.read(path, dtype="float64", always_2d=True); n = len(x); step = int(END_STEP_S * r); first = max(0, n - int(END_BED_S * r))
    quiet = lambda y: [i for i in range(first, max(first + 1, n - step + 1), step) if 10 * np.log10(np.mean(y[i:min(n, i + step)] ** 2) + 1e-12) < END_LEAST_DB]
    if n < step or (not faded and not quiet(x)) or _ordered_hush(script, voice, p): return ""
    was = [i for i in quiet(x) if not faded or i + step <= n - int(END_FADE_S * r)]      # quiet before end_fade touched it
    rows = script.get("rows") or []; k = p.get("s"); row = rows[k] if isinstance(k, int) and 0 <= k < len(rows) and isinstance(rows[k], dict) else {}
    place, _less, wall = SO._recorded(SO._room(dict(row, kind="scene")) or "outside", row.get("set")); m = n - (max(0, min(first, int((max([float(u["end"]) for u in said] + [0.0])) * r))) if was else first); z = SS.room(place or "wind_leaves", int((m + (o := min(first, int(END_OVER_S * r)))) * SS._SR / r) + 2, SS._rng(seed, "end")) if m > 1 else None
    if z is None: return "no recording of its place"
    z = np.asarray(z, np.float64); z = SO._through_a_wall(z, SS._SR) if wall else z; z = np.interp(np.arange(m + o) * SS._SR / r, np.arange(len(z)), z); h = max(1, step // 2); e = np.sqrt(np.convolve(z ** 2, np.ones(h) / h, "same") + 1e-12); z = z / np.maximum(e, np.median(e) * .3) * 10 ** (END_BED_DB / 20)      # held even: a gap between two waves is no hole
    up = min(m, int(.4 * r)); z[:up] *= np.linspace(0, 1, up); x[n - m:] += z[:m, None]; x[:o] += (z[m:] * np.linspace(1, 0, o))[:, None]; peak = np.abs(x).max(); sf.write(path, x / max(1.0, peak / .98), r); return "it stayed quiet" if quiet(x) else ""

def _line_map(said): return json.dumps([[round(u["start"], 2), round(u["end"], 2), u["line"], "", False, u["text"][:40]] for u in said], separators=(",", ":"))

def _choose(lid, st, p, silent, wd, now, long_, total):
    """The second of a painted Short's cover, and its hook: its best pictures, each in a lawful hook, looked at once among real Shorts (besidehit.short_of); the tapped pair goes up, in doubt the first picture with the first hook. Once a Short, kept."""
    from whatifs import besidehit as BH, comicfilm as CF, shortread as RD, storyrun as STR
    if "cover_s" in p: return p["cover_s"]
    at = RD.cover_seconds(silent, total); hooks = [h for h in [p.get("hook"), *(p.get("hooks") or [])] if h] or [str(long_.get("title") or "")]; k = 0
    p["cover_s"] = at[0]; _keep(lid, st, now)      # said first: a job killed in the look never pays it twice
    q = {"id": lid, **({"tell_kind": long_["tell_kind"]} if isinstance(long_, dict) and long_.get("tell_kind") else {})}
    try:
        if len(at) > 1 and BH.shelf_on() and CF._had(lid) + STR.look_inr() <= _film_stop(lid) + 1e-9:
            pairs = [(cover(_still(silent, t, os.path.join(wd, f"try{n}.png")), hooks[n % len(hooks)], os.path.join(wd, f"try{n}.jpg")), hooks[n % len(hooks)]) for n, t in enumerate(at)]
            k = BH.short_of(q, [(c, "") for c, _h in pairs]); p["cover_s"] = at[k]
            if p.get("hook"): p["hook"] = hooks[k % len(hooks)]
            if isinstance(p.get("about"), dict): p["about"]["hook"] = p.get("hook")
        elif len(at) > 1: q["unjudged"] = {"its cover and hook beside real ones": "switched off or no room in its money"}
    except Exception as x: q["unjudged"] = {"its cover and hook beside real ones": scrub(x)[:120]}
    if q.get("unjudged"): p["unjudged"] = q["unjudged"]
    _keep(lid, st, now); return p["cover_s"]

def _finish(lid, st, p, long_, script, voice, wd, src, silent, now, joined=False):
    """The sound, the words, the opening hook, the cover, the checks of the file, its row, the door. joined = its file alone is wanted, for a mend (scenemend.again): (file, units, text, lines not heard, what is wrong with it)."""
    from whatifs import comicfilm as CF, ladder as LAD, publicdoor as DOOR, shorts2 as SH, storyrun as STR
    ep = p["ep"]
    if not joined: SF._back({"id": lid}, src, "film")
    from whatifs import scenemend as MEND
    from whatifs import firsttry as FT
    said = units(script, voice, p); said = MEND.captions_anew(said) if p.get("anew") or FT.taught("captions") else said; parts = pieces(voice, p); total = sum(n for _a, _b, n in parts); lead = 0.0
    from whatifs import calls as CALL, reelclose as CLOSE; silent, said, parts, total = CLOSE.lay(lid, p, script, voice, wd, src, silent, said, parts, total)      # 2 Jan 2027: a planned reel ends on the line that closes it
    mix = cut_sound(os.path.join(src, "film.mp4"), parts, os.path.join(wd, "mix.wav"), loud=True)
    voices = cut_sound(os.path.join(src, "voice.wav"), parts, os.path.join(wd, "voice.wav"))
    if (early := hush(mix)):      # JOB 119 (1): as a phone plays it; a hush at the front is cut before anything is timed on the file: the teaser, the captions and the cover stand on the shorter one
        try: silent, mix, voices, said, total, lead = front(silent, mix, voices, said, total, wd)
        except Exception as x: log(f"Short {ep}: {early}, and its front could not be cut ({type(x).__name__}: {scrub(x)[:80]}): it goes on as it is", "WARN", ep)
    try:      # a black strip goes before the teaser is added: its full-width frame would hide the story's strip from the last look at the file
        from whatifs import filefix as FIX
        if os.path.isfile(silent) and any(got := FIX.mend_strips(silent)): log(f"Short {ep}: edge strips {got} cut off before the teaser", "INFO", ep)
    except Exception as x: log(f"Short {ep}: its edge strips were not checked ({type(x).__name__}: {scrub(x)[:80]})", "WARN", ep)
    from whatifs import filmteaser as TEASE; silent, mix, voices, said, total = TEASE.add(lid, st, p, long_, script, voice, wd, src, silent, mix, voices, said, parts, total, keep=None if joined else (lambda: _keep(lid, st, now)), now=now)      # JOB 109: after the story's own end, the film's teaser
    from whatifs import voiceheard as VH
    VH.duck_file(mix, voices, said); chk = VH.check_file(mix, voices, said)      # the scene as cut, held to the same law as the film it came from
    if chk and chk["fail"]:
        VH.duck_file(mix, voices, said, extra_db={ln: VH.LISTEN_DOWN_DB for ln in chk["bad_lines"]})
        chk = VH.check_file(mix, voices, said) or chk
    if chk: SH._STEPS_SEEN.setdefault(ep, {})["heard"] = chk["line"]
    SH._STEPS_SEEN.setdefault(ep, {})["song"] = song_words(script.get("lines") or [], p["i"], p["j"])
    try:
        faded = not p.get("loops") and end_fade(mix, said, script, voice, p)      # a Short that runs on into its own beginning does not fade
        why = end_bed(mix, said, script, voice, p, ep, faded=faded)
    except Exception as x: why = f"{type(x).__name__}: {scrub(x)[:80]}"
    if why: log(f"Short {ep}: the bed of its place does not reach its last moment ({why}): it goes on as it is", "WARN", ep)
    from whatifs import comiccheck as CC
    try:
        rows_sc = script.get("rows") or []; k_sc = p.get("s")
        row_sc = rows_sc[k_sc] if isinstance(k_sc, int) and 0 <= k_sc < len(rows_sc) and isinstance(rows_sc[k_sc], dict) else {}
        q_sc = [(0.0, total)] if _ordered_hush(script, voice, p) else []
        if not q_sc:
            off = -lead      # the seconds the paper orders silent, on the Short's own clock
            for pa, _pb, pn in parts:
                for q0, q1 in CF.quiet_windows(script, voice["clock"]):
                    if q1 > pa and q0 < pa + pn and off + min(pn, q1 - pa) > 0: q_sc.append((round(max(0.0, off + max(0.0, q0 - pa)), 3), round(off + min(pn, q1 - pa), 3)))
                off += pn
        CC.fill_holes(mix, script, voice["clock"], rows=[row_sc] if row_sc else [], spans=[(0, int(round(total * FPS)))] if row_sc else [], units=said, quiet=q_sc, seed=ep, fps=FPS, least_s=CC.SHORT_HOLE_S)
    except Exception as x: log(f"Short {ep}: holes were not filled ({type(x).__name__}: {scrub(x)[:80]})", "WARN", ep)
    try:
        if not p.get("loops"): CC.soft_end(mix, said, total)      # a Short that runs on into its own beginning does not fade
    except Exception as x: log(f"Short {ep}: its end was not faded ({type(x).__name__}: {scrub(x)[:80]})", "WARN", ep)
    from whatifs import shortread as RD
    hook_png = hook_box = None; eyes = RD.eyes(silent, total)
    if p.get("hook"):
        hook_png = os.path.join(wd, "hook.png")
        _hook, hook_box = hook_on(p["hook"], silent, hook_png, eyes)
    stand_png, stood = None, []
    film_line = TEASE.small(p); told = film_line[0][0] if film_line else total      # with a teaser its one line names the film; without one the last two seconds do (small_writing): never both. What stands, stands to the last picture of the story
    if S("SCENE_QUESTION_ON", bool) and extras_on():      # Job 96: what this is about stands to the last picture, on the row of its place where it covers the fewest eyes
        for q in stand_texts(p):
            got, box = stand_overlay(q, os.path.join(wd, "stand.png"))
            if got and eyes and (top := stand_top(box, eyes)) != STAND_TOP: got, box = stand_overlay(q, os.path.join(wd, "stand.png"), top)
            if got: stand_png = os.path.join(wd, "stand.png"); stood = [(HOOK_S + t / 2, box) for t in range(int(max(0.0, told - HOOK_S) * 2) + 1)]; break
    def letters(place="youtube"):      # K85: YouTube's file and Meta's (Instagram, Facebook) differ in the letters of the last seconds alone; Meta's true row is never the film's name instead
        low = TEASE.small(p, place); low = low if low or place == "meta" else small_writing(script, ep, str(long_.get("title") or ""), silent, total, MEND.last_words(script, p, long_.get("title")), standing=bool(stand_png))
        return captions(CALL.captions(said, voice, parts, lead), os.path.join(wd, "captions.ass" if place == "youtube" else "captions_meta.ass"), small=low, hero=hero_names(script), hook=p.get("hook") or "", eyes=eyes and eyes + stood, hook_box=hook_box)
    ass = letters()
    if not joined: FT.captioned(ep)      # K96: counted, so that the captions' lesson can leave again
    joins = lambda place="youtube": join(silent, mix, ass if place == "youtube" else letters(place), os.path.join(wd, f"{ep}.mp4" if place == "youtube" else f"{ep}_meta.mp4"), total, hook_png=hook_png, back=not p.get("loops"), stand_png=stand_png, stand_to=film_line[0][0] if film_line else None,
                                         loops=bool(p.get("loops")), cuts=[*(c - lead for c in itertools.accumulate(n for _a, _b, n in parts[:-1])), *([film_line[0][0]] if film_line else [])])
    out = joins()
    def for_meta():
        """K85: Instagram and Facebook get a file of their own, from the same picture and sound: no look, no money. Could it not be made, YouTube's file goes everywhere, so its last words are made true everywhere. True = that happened."""
        q = p.get("tease") or {}; q.pop("meta_file", None); q.pop("meta_sha", None)
        if not TEASE.needs_meta_file(p): return False
        try:
            other = joins("meta"); bad = _meta_fault(other, "\n".join(u["text"] for u in said), ep)
            if bad: raise ValueError(bad)
            kept = SH._keep_master(f"{ep}_meta", other, "", now)
            if not kept.get("file"): raise ValueError("Drive took no copy of it")
            q.update(meta_file=kept["file"], meta_sha=kept["sha"]); return False
        except Exception as x:
            log(f"Short {ep}: the file for Instagram and Facebook was not made ({type(x).__name__}: {scrub(x)[:120]}): one file goes everywhere, its last words true on all", "WARN", ep)
            q["end"] = "all"; return True
    if joined:
        if for_meta(): ass = letters(); out = joins()
        text = "\n".join(u["text"] for u in said); lost = CF.missed(out, voices, said)
        return out, said, text, sorted({*lost, *(chk["bad_lines"] if chk and chk["fail"] else ())}), STR.seen({"path": out}, text, ep)[0]
    title = own_title(title_of(long_["title"], p), lid, ep); shot = os.path.join(wd, "cover.png")
    if not _painted(script) and not KT.is_kit(script): sheet = paper(script, voice, p); k = next((k for k, r in enumerate(sheet["shots"]) if r["row"] == p["s"]), 0); mid = (sheet["shots"][k]["from"] + sheet["shots"][k]["to"]) / 2 / FPS      # the middle of the strongest shot
    else: mid = cover_second(silent, total, wd)      # the painted file is not timed by the stage paper
    kid = lambda t: child_seen(script, said, t); mid, _dark = cover_frame(silent, told, wd, mid, shot, **({"child": kid} if any(kid(u["start"]) for u in said) else {}))      # JOB 119 (2): a dark, empty or unreadable frame gives way to the next strong one, never one of the teaser
    names = [str(q.get("name")) for q in ((script.get("paper") or {}).get("people") or []) if isinstance(q, dict) and q.get("name")]
    cover_eyes = [b for t, b in (eyes or ()) if abs(t - mid) <= 0.6]
    cov = cover(shot, p.get("hook") or long_["title"], os.path.join(wd, "cover.jpg"), said=said, hero=hero_names(script), names=names, eyes=cover_eyes, at=mid)
    text = "\n".join(u["text"] for u in said)
    rec = {"ts": iso(now), "id": ep, "kind": "short", "title": title, "format": STR.FORM, "ask": "", "yt_id": "", "ig": "", "fb": "", "status": "MADE", "views_7d": "", "file": "", "premise": str(long_["title"])[:300], "hook": "story",
           "script": text, "sec": round(total, 2), "slate": f"{ST.MARK}{lid}.{p['scene']}", "turns": turns_of(lid, p) + TEASE.turns(p),
           "line_map": _line_map(said)}
    g = STR.gate(ep, "short", [("story_script", "", f"a scene of the public film {lid}, lines {p['i']} to {p['j']}, in the words its voices spoke", "a scene of ours that is whole and cut once")])
    from whatifs import handback as HB
    bad, found = STR.seen({"path": out}, text, ep)
    lost = CF.missed(out, voices, said)
    if chk and chk["fail"]: log(f"Short {ep}: the words read back differ in lines {chk['bad_lines']} ({chk['line']}): a note, no Short is held for a count", "WARN", ep)
    size = _shape(out); wrong = bad or ("" if size == f"{SIZE[0]},{SIZE[1]}" else f"its picture is {size or 'not read'}, not upright")
    from whatifs import badsecond as BAD, remake as RE
    if BAD.on() and (lost or BAD.SHORT_WRONG.search(wrong)):      # one more go at what is wrong, for nothing, before it is held (cell COVER_OVER_ON)
        if lost: BAD.louder(mix, voices, said, lost); RE.note(ep, "its unheard lines mixed once more")
        if BAD.SHORT_WRONG.search(wrong):
            BAD.redraw({"id": ep}, wd, silent, total, wrong); RE.note(ep, "drawn once more by our own movement"); SF._store({"id": ep}, "silent", wd, [n for n in sorted(os.listdir(wd)) if n.startswith("silent.mp4") and os.path.isfile(os.path.join(wd, n))])      # with where its faces stand
        out = joins(); bad, found = STR.seen({"path": out}, text, ep); size = _shape(out)
        wrong = bad or ("" if size == f"{SIZE[0]},{SIZE[1]}" else f"its picture is {size or 'not read'}, not upright")
        chk = VH.check_file(out, voices, said); lost = sorted(CF.missed(out, voices, said))
    if for_meta(): ass = letters(); out = joins()
    rec["turns"] = turns_of(lid, p) + TEASE.turns(p)      # with the name and the checksum of Meta's own file
    quiet = hush(out) if out and os.path.isfile(str(out)) else None
    if quiet: log(f"Short {ep}: {quiet}: a note, no Short is held for it", "WARN", ep)
    gf = STR.gate(ep, "short_file", [("story_film", wrong, found, "an upright film of a story's length that moves and does not end in the dark"),
                                      ("story_sound", f"lines {lost} are not heard in the file ({chk['line']})" if lost and chk else f"lines {lost} are not heard in the file" if lost else "", "every line is heard; " + (quiet or "it sounds from its first frame on a phone"), "every spoken line is heard")])
    DOOR.record_stills(ep, "void", {"why": "NOT CHECKED: drawn by our stage, no model looked at these stills", "judge_looks": True, "long": lid})      # nobody looked, so no pass is written: the door's paid judge looks at the figures too
    rec.update(SH._keep_master(ep, out, cov, now))
    if not SH._not_checked((g, gf)): rec["checks"] = "pass"
    if not str(rec.get("file") or ""): return {"ok": False, "id": ep, "why": "its file was not kept in Drive: the next job makes it again"}      # no row: the drawn pictures are kept, only this step is made again
    SH._put(rec)
    try: LAD.enter(rec, hook_line=said[0]["text"] if said else "")      # 27 Dec 2026: without its step a file a person put up was passed over and its numbers were never read
    except Exception as x: log(f"Short {ep}: its ladder step was not written ({scrub(x)[:120]}) - the Short is kept", "WARN", ep)
    held = not gf["ok"]
    if held: rec.update(SH._file_hold(rec, gf, True)); SH._put(rec)
    elif HB.by_hand(rec): rec["status"] = SH.HAND_WAITS; SH._put(rec)
    else:
        reviewed = sum(1 for r in SH._rows() if not SH._unmade(r) and not SH._kept(r))
        rec.update(SH._hand_over(rec, {"title": title, "beats": [{"line": u["text"]} for u in said]}, out, cov, reviewed, now, gates=(g, gf)))
    done = {"id": ep, "path": out, "status": rec.get("status"), "seconds": rec["sec"]}
    said_ = _closed(lid, st, p, now, {"ok": False, "why": "its finished file did not pass: held for him, not posted", **done} if held else {"ok": True, **done}, failed=held, wd=wd)      # a held scene is no success of the day and never counts among the film's made scenes
    if held and BAD.on() and sum(1 for x in _state(lid)["made"] if x.get("failed") and str(x.get("at"))[:10] == iso(now)[:10]) < SCENES_TRIED:      # its place goes the same day to the next best scene of the film
        try:
            if (nxt := _run(lid, now + dt.timedelta(seconds=1))).get("ok"): return nxt      # a second later: a Short is named after its second
        except Exception as x: log(f"scene of {lid}: no other scene took the held one's place today ({type(x).__name__}: {scrub(x)[:100]})", "WARN", lid)
    return said_
