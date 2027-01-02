"""THE OWN SHORT: an upright painted Short that is a story of its own, written, voiced, painted, moved and checked on the long films' road, never a cut of a film. See docs/CURRENT/SYSTEM.md."""
# Cell OWN_SHORTS_ON (FALSE = nothing of it runs and nothing else changes), OWN_SHORTS_MONTH (so many a month at most). The road of one, each step kept on its state row (tab Stories, kind "ownshort") before the next is paid:
# a topic of the waiting ideas -> one writer call, three whole stories -> one judge call, the one a stranger would send on -> its voices (comicfilm.speak) -> its flowing scenes (flowplan.direct, cut by flowplan.cut)
# -> its upright sheets (flowplan.scene_sheets tall, paintbuy.sheet_ready) -> one painting a scene, every scene moved by our own program (ownfilm.phone, as a film's phone version;
# cell OWN_SHORTS_MOVER may still say HeyGen or the machine) -> drawn (paintcut.draw) -> music and hits (comicfilm.sound)
# -> captions, the big words, the file (scenecut) -> the checks of a scene Short, one viewer look, one mend -> its row on Specials, the first three for his OK -> Publishing (shorts2._hand_over, release).
# K97: one writer call writes six stories and one judge call orders them (tab Stories, kind ownshort_story); the scenes have a short order of their own; one upright page of six; the tick starts it (start).
from __future__ import annotations
import calendar, copy, datetime as dt, json, math, os, re

from whatifs import calls as CALL
from whatifs.core import S, WORK, iso, log, now_utc, parse_iso, scrub, store


class Spoiled(RuntimeError):
    """A page that is broken or dangerous twice: the Short ends."""

KIND = "ownshort"                       # its one row on tab Stories (id ROW): {"made": [its Shorts], "now": the one in the making}, as scenecut keeps its own
ROW = "own"
MARK = "own_short"                      # a made one's `turns` cell on tab Specials: "own_short=<its id>"; the readers of scene Shorts read it under this mark
SECONDS = (22.0, 40.0)                  # its voices, all of them
SCENES = (6, 10)                        # its flowing scenes (K97)
STOP_TIMES = 1.4                        # its own stop: so many times its own price (no cell: never raised)
FIRST_WAIT_H = 48                       # job 92: only the very first own Short waits for a look, so many hours at most; checked and unanswered it goes by the ordinary road. Every later one waits for nobody
HEYGEN = "clip_heygen_768_5s"           # job 92 (1): the mover of cell OWN_SHORTS_MOVER 'heygen' (samplekinds.KINDS), bought through the sellers' door and booked on the Short's own id
CLIPS_COUNTED = 8                       # job 92: an own Short's money is counted for eight clips of five seconds
TRIES = 3                               # so many visits may try one; then it is laid aside
WRITE_STEP, PICK_STEP, LOOK_STEP = "own_story", "own_pick", "own_look"      # the steps' names: the fake replies (fakes.fake_reply "comic_<step>") and tellkind.STEPS know them
WRITE_ROLE, PICK_ROLE = "story_writer", "story_reader"
LOOK_PICS = 6                           # the viewer looks at so many frames of the finished file
ASKED = "ownshort_asked"                # one row a day on which the writer was asked for six
STOCK, SIX = "ownshort_story", 6        # K97 (1): the stories that wait (tab Stories, a row each), and so many one writer call writes and one judge call ranks
DIRECT_STEP, JUDGE_ROLE = "own_direct", "flash"      # K97 (1): the scenes' short order goes to the cheap reader (PICK_ROLE); the six are judged by the cheaper one
# the most each call may carry: letters of its order, tokens of its answer, tokens of thought. The same three numbers price it and bound it (models.ask most_inr)
WRITE_MOST, PICK_MOST, DIRECT_MOST = (8000, 7000, 3000), (14000, 300, 2000), (6000, 3600, 4000)
PAGE, PAGE_THINK, END_INR = 6, 2000, 1.5      # pictures on the first upright page; the thought of the one look at a page; the most the look for the end may cost, rupees
VISITS = 3                              # K97 (3): the third visit whose drawing is short is the last one that counts on it
STANDS_ONE_IN = 6                       # ... and then at most one scene in so many may stand with only the camera's move
MARKS_MOST = 2                          # a story put back this many times is not taken again
FIRST_LEAST = 0.9                       # the first frame has at least so much of the detail of the strongest frame: the first second is the strongest picture
COVERS_FACE = re.compile(r"(?i)\b(?:words?|text|letters|caption)\b.*\b(?:face|head|eyes)\b|\b(?:face|head)\b.*\bcover")
BANNED = re.compile(r"(?i)\bto be continued\b|\bsubscrib\w*|\bfollow (?:us|me|for)\b|\blike and\b|\bpart (?:two|2)\b|\bwatch the (?:full|whole)\b")

LAW = ("THE LAW OF THE SHORT. Second 0: the impossible thing is already happening and the first words name it; a stranger with the sound off understands who can do what. "
       "ONE power or rule, ONE person who wants something now, and it costs or risks something real. Every line changes the situation; the narrator never says what the picture already shows. "
       "A power never works before its word or gesture: the hit lands on that word. At about two thirds a turn nobody expects, then the biggest moment, then a last line that is an answer, "
       "a joke or a reversal, complete, best when it makes one want to see the start again. Never \"to be continued\", never an ask to subscribe. "
       "Each story is its own idea for a phone: never a cut of a film, never a film's story.")
WRITE = (LAW + "\nWrite THREE whole stories of 22 to 40 seconds spoken (55 to 100 words each) about the TOPIC below, each a different idea. "
         'Answer ONLY with this JSON: {"stories": [{"title": "at most 60 letters", "hook": "2 to 6 big words: the question or promise", "power": "the one power or rule", "want": "who wants what now", '
         '"risk": "what it costs", "people": [{"name": "a first name", "called": "how he or she looks in four words", "sex": "he or she"}], '
         '"lines": [{"who": "narrator or a name", "say": "what is spoken", "seen": "what the picture shows", "place": "where", "hit": "the word the power works on, or empty"}]}]}' + CALL.ASK_OWN)
PICK = ("You scroll Shorts at night. Of the stories below, numbered from 0, which one would you send to a friend? Judge only the story as it would play on a phone, the first second above all. "
        'Answer ONLY with this JSON: {"pick": 0, "why": "a few words"}.')
WRITE_SIX = (LAW + "\nWrite SIX whole stories, one about each numbered TOPIC below in their order, each 22 to 40 seconds spoken (55 to 100 words) and each a different idea. "
             "Where a topic brings a finished story, retell THAT story once as 30 to 40 seconds spoken (75 to 100 words): keep its power, its rule and its ending, leave out every running joke of the old look. "
             + WRITE[WRITE.index("Answer ONLY with this JSON:"):].replace('{"title":', '{"topic": 0, "title":'))
PICK_SIX = ("You scroll Shorts at night. Order ALL the numbered stories below from the one you would most likely send to a friend to the least, the first second above all. "
            'Answer ONLY with this JSON: {"order": [0, 1, 2], "why": "a few words"}.')
DIRECT = ("You direct an upright phone Short in 2D, one painting a scene. Answer ONLY with this JSON: "
          '{"people": [{"name": "as the lines call them", "called": "how a stranger points them out", "look": "age, build, head, hair", "clothes": "neck to shoes with colours"}], '
          '"scenes": [{"n": 1, "place": "where, the hour, its light and colour", "who": ["name"], "view": "how near, which side", "first": "the upright painting in 2 or 3 sentences: who stands where, each face, each body just before the deed", '
          '"goes": [{"on": "", "does": "one large clear deed"}, {"on": "the spoken word it falls on", "does": "what follows"}], "hits": [{"on": "a spoken word", "what": "one of SOUNDS"}]}]} '
          'with every scene given, in order. At most 300 letters a "first" and 200 a "does". Every face is seen, the people large with their heads in the upper half, no lettering.')
LOOK = ("You see frames of a finished upright Short in their order, and its words. Say where it is weak for a stranger (a picture that does not tell its line, a still moment, words that cover a face) and whether it is "
        'broken or dangerous to show (indecent, hateful, a real person, a picture that is broken). Answer ONLY with this JSON: {"weak": [{"frame": 1, "why": "a few words"}], "broken": false, "dangerous": false, "why": ""}.')


def on():
    """Is the own Short's road on (cell OWN_SHORTS_ON, shipped FALSE)?"""
    try: return bool(S("OWN_SHORTS_ON", bool))
    except Exception: return False


def mover():
    """Job 92 (1), K92: how its scenes are moved (cell OWN_SHORTS_MOVER): 'own' = our own program on GitHub's machines, as a film's phone version (ownfilm.phone), no clip bought; 'heygen' = one HeyGen clip a scene
    through the sellers' door; 'machine' = the month's film machine. Empty or anything else = 'own'."""
    v = str(S("OWN_SHORTS_MOVER") or "").strip().lower()
    return v if v in ("heygen", "machine") else "own"


def month_inr_cell():
    """Job 92 (2): the own Shorts' OWN money line this month in rupees (cell OWN_SHORTS_INR_MONTH, shipped 0 = none may be bought, whatever the switch says)."""
    try: return max(0.0, float(S("OWN_SHORTS_INR_MONTH", float) or 0.0))
    except Exception: return 0.0


def month_inr(now=None):
    """Job 92 (2): rupees the own Shorts (ids OS...) have spent this month on tab Cost_Log; what is still out counts too (comicfilm._out)."""
    from whatifs import comicfilm as CF
    mk = iso(now or now_utc())[:7]; ids = set()
    for r in store().rows("Cost_Log"):
        ep = str(r.get("episode_id") or r.get("ep") or "").split("|")[0]      # job 104 (2): a row written "<id>|<part>" is the Short's too
        if ep.startswith("OS") and str(r.get("ts") or "").startswith(mk): ids.add(ep)
    p = state()["now"]
    if p and str(p.get("since") or "").startswith(mk): ids.add(p["ep"])
    return round(sum(_spent(i) for i in ids), 2)


def month_most():
    """How many own Shorts a month may have (cell OWN_SHORTS_MONTH, shipped 8)."""
    try: return max(0, int(S("OWN_SHORTS_MONTH", int)))
    except Exception: return 0


# ------------------------------------------------------------------ the money: its own price and its own stop, booked on its own id
def _cap(role, most):
    """Rupees one call of `role` may cost at most, from the live price table: (letters, answer tokens, thought tokens). The input is counted twice, for the price of a kept input."""
    from whatifs import comicwrite as CW
    letters, answer, think = most
    return round(CW.price(role, (int(letters / 2 + 300) * 2, answer + think)), 2)


def _look_inr():
    """The most the one look at a page can cost: six pictures and the movement's questions in, 4,000 tokens of answer and PAGE_THINK of thought out."""
    from whatifs import lookfirst as LF, models as M, recipes as R
    role = M.VISION_ROLES[0]; pin, pout = M._gem_prices(role, M.model(role))[:2]
    tin = M._gem_in_most(LF.OWN_SYSTEM, "x" * (len(R.ORDER) + 900 * PAGE), images=[("image/jpeg", "")] * PAGE)
    return (tin * float(pin) + (4000 + PAGE_THINK) * float(pout)) / 1e6 * S("USD_INR", float)


def price_lines():
    """[(what, rupees)] of one own Short at today's prices and the live cells (K97): a sixth of the writer's and the judge's call for six, the scenes' short order, the voices at their most, two upright pages with one look
    each, what moves them where that is bought ('heygen', 'machine'), the viewer's look and its one mend, and the end's look."""
    from whatifs import comicfilm as CF, paintbuy as PB, storyrun as STR
    return [("the writer: a sixth of one call that writes six stories", round(_cap(WRITE_ROLE, WRITE_MOST) / SIX, 2)),
            ("the judge: a sixth of one call that orders the six", round(_cap(JUDGE_ROLE, PICK_MOST) / SIX, 2)),
            ("the scenes' director: one short order", _cap(PICK_ROLE, _direct_most())),
            (f"the voices, {SECONDS[1]:g} s at most with their re-takes", round(CF.voice_inr(SECONDS[1], most=True), 2)),
            ("two upright pages (six pictures; four more only over six scenes)", round(PB.sheet_inr({"layout": "row6"}) + PB.sheet_inr({"layout": "row"}), 2)),
            *_acting_lines(),
            ("one look a page, for its faults and for the movement", round(2 * _look_inr(), 2)),
            *_moving_lines(),
            ("the viewer's look and its one mend", round(2 * float(STR.look_inr()), 2)),
            ("the end: one look at the newest film's lines", END_INR)]


def _direct_most():
    """DIRECT_MOST with room for the facts of every picture and for what people do, both in the order and in the answer: without it the order alone would fill the letters and the scenes would be cut off."""
    from whatifs import acting as AC
    letters, answer, think = DIRECT_MOST; return (letters + len(_acting_say()), answer + 1400, think) if AC.on() else DIRECT_MOST


def _acting_say():
    from whatifs import acting as AC, filmfacts as FA
    return f"\n{FA.say()}\n{AC.say()}" if AC.on() else ""


def _acting_lines():
    from whatifs import acting as AC, paintbuy as PB
    return [(f"at most {AC.SHORT_PAGES} pages of people who act", round(AC.SHORT_PAGES * PB.sheet_inr({"flow": "act", "layout": "act"}), 2))] if AC.on() else []


def _moving_lines():
    """The price lines of a movement that is bought. 'own' asks no clip, no machine and no seller: no line."""
    how = mover()
    if how == "own": return []
    from whatifs import paintalive as PA
    return [("the look at its clips", round(PA.looks_inr(1, True), 2)),
            (f"the machine, {PA.SHORT_USD:g} dollars", round(PA.SHORT_USD * S("USD_INR", float), 2)) if how == "machine" else
            (f"{CLIPS_COUNTED} HeyGen clips of five seconds", round(CLIPS_COUNTED * _heygen_usd() * S("USD_INR", float), 2))]


def _heygen_usd():
    from whatifs import sellers as SL
    return SL.usd(HEYGEN)


def price_inr(): return round(sum(x for _w, x in price_lines()), 2)
def stop_inr(): return round(STOP_TIMES * price_inr(), 2)


def _spent(ep):
    from whatifs import comicfilm as CF
    return CF._spent(ep) + CF._out(ep)


def fits(ep, need):
    """Does a call of `need` rupees fit under this Short's own stop, with what it has spent and has out?"""
    return _spent(ep) + float(need) <= stop_inr() + 1e-9


def _films_still_need(now):
    """(rupees, machine dollars) every long film still to come keeps this month, with its first Short and their machine: what an own Short never takes."""
    from whatifs import governor as G
    n = G.long_kept(now) if G.long_first() else 0
    rupees = G.long_keep_inr(n) + n * G.film_short_inr()
    if mover() == "own": return rupees, 0.0      # K92: our own program takes nothing of the machine's month
    from whatifs import paintalive as PA
    return rupees, (n * (PA.FILM_USD + PA.SHORT_USD) if PA.by_machine() and G.long_first() else 0.0)


def _own_movement():
    from whatifs import ownmove as OM
    return OM.on()


def films_first(now):
    """K92 (6): what of the long films still waits, "" = nothing: a long film or a film's Short waiting to be made or paid. The films' own answers, comicfilm.room's count and pace among them."""
    from whatifs import comicfilm as CF, governor as G, scenecut as SC
    if G.long_first() and (CF.current() or CF._owed() or CF.due(now)): return "a long film waits to be made or paid"
    if SC.due(now): return "a film's Short waits to be made"
    return ""


def may_begin(now=None):
    """(ok, why): is there room for one more own Short AFTER every long film still to come with its first Short, their machine, and the month's reserve? Its own price is asked of what is left."""
    from whatifs import governor as G, paintalive as PA
    now = now or now_utc()
    try:
        keep, usd = _films_still_need(now); days = calendar.monthrange(now.year, now.month)[1]
        reserve = max(0.0, S("MONTH_RESERVE_INR", float)) * (days - now.day + 1) / days
        room = G.production_room_inr() + G._begun_comic_had() - reserve - keep
        cell = month_inr_cell()      # job 92 (2): its own money line first
        if cell <= 0: return False, "OWN_SHORTS_INR_MONTH is 0: no own Short may be bought"
        if not _left():      # K97: with an empty stock the whole call for six comes first, and it is asked once a day
            if _asked_on() == f"{now:%Y-%m-%d}": return False, "no story is left and the writer was asked today already"
            if month_inr(now) + price_inr() + _six_inr() * (SIX - 1) / SIX > cell + 1e-9: return False, f"its own line: Rs {month_inr(now):.0f} of Rs {cell:.0f} used this month; six new stories and one more do not fit"
        if month_inr(now) + price_inr() > cell + 1e-9: return False, f"its own line: Rs {month_inr(now):.0f} of Rs {cell:.0f} used this month; one more costs Rs {price_inr():.0f}"
        if waits := films_first(now): return False, waits      # K92 (6)
        if mover() == "own" and not _own_movement(): return False, "OWN_MOVE_ON is FALSE: nothing would move its scenes"      # K92: never paid for and then left standing
        if room < price_inr(): return False, f"Rs {room:.0f} left after the films to come, their first Shorts and the reserve; an own Short costs Rs {price_inr():.0f}"
        if mover() == "machine" and PA.by_machine() and G.long_first() and PA.month_usd_left()[1] - usd < PA.SHORT_USD - 1e-9: return False, "the month's machine is the films' and their first Shorts'"      # job 92 (1): with HeyGen the machine is never asked
        ok, why = G.extras_allowed(price_inr(), kind="short", ref=ROW)
        return (True, "") if ok else (False, f"money: {why}")
    except Exception as e: log(f"own Short: the month could not be read ({type(e).__name__}): none is begun", "WARN"); return False, "the month could not be read"


# ------------------------------------------------------------------ its row, and the calendar
def state():
    from whatifs import storyshort as ST
    r = next((r for r in ST.rows(KIND) if r.get("id") == ROW), None)
    try: d = json.loads((r or {}).get("json") or "{}")
    except ValueError: d = {}
    return {"made": d.get("made") or [], "now": d.get("now"), **({"started": d["started"]} if d.get("started") else {})}


def _keep(st, now=None):
    from whatifs import setplan as SPL
    SPL._row(KIND, ROW, now, json=SPL._js(st))


def own_of(row):
    """The own Short's id its row of tab Specials names (turns "own_short=<id>"), "" for every other row."""
    m = re.search(rf"(?:^|;){MARK}=([^;]+)", str((row or {}).get("turns") or "")); return m.group(1) if m else ""


def _good(st): return [x for x in st["made"] if not x.get("failed")]
def month_made(now): return sum(1 for x in _good(state()) if str(x.get("at") or "").startswith(iso(now)[:7]))


def _ours_today(now):
    """Has another Short of ours been made or posted today (UTC)? Then none of these is."""
    day = iso(now)[:10]
    return any(str(r.get(k) or "").startswith(day) for r in store().rows("Specials") if r.get("kind") == "short" and not str(r.get("status") or "").startswith(("FAILED", "HELD")) for k in ("made", "ts", "posted_at"))


def due(now=None, rehearse=False):
    """"" when an own Short may be begun (or goes on) now, else why not: the cell, the pause, the month's count, spread evenly over the month, never on a day another Short of ours has."""
    from whatifs import manage as MG
    now = now or now_utc()
    if not on(): return "off"
    if MG.paused() and not rehearse: return "the pipeline is paused"
    if state()["now"]: return ""
    made, most = month_made(now), month_most()
    if made >= most: return f"the month has its {most}"
    days = calendar.monthrange(now.year, now.month)[1]
    if not rehearse and made >= math.ceil(most * now.day / days): return "spread over the month: the next one comes later"
    if not rehearse and _ours_today(now): return "another Short of ours is made today"
    return ""


# ------------------------------------------------------------------ the story
def _films_told():
    """The titles of every film paper of ours: no own story tells one of them."""
    from whatifs import comicfilm as CF
    return {str(d.get("title") or "").strip().lower() for _r, d in CF.papers() if d.get("title")}


def seconds_of(story):
    from whatifs import comicwrite as CW
    return sum(len(str(l.get("say") or "").split()) for l in story.get("lines") or []) / CW.WPS


def story_faults(story, told=()):
    """What breaks the law by code, [] = none: its length, its first words, an ask or a 'to be continued', a film's title."""
    lines = [l for l in story.get("lines") or [] if isinstance(l, dict) and str(l.get("say") or "").strip()]; out = []
    if len(lines) < 4: out.append("fewer than four lines")
    if not SECONDS[0] <= seconds_of(story) <= SECONDS[1]: out.append(f"{seconds_of(story):.0f} s spoken, {SECONDS[0]:g} to {SECONDS[1]:g}")
    words = lambda t: {w for w in re.findall(r"[a-z']{4,}", str(t).lower())}
    if lines and not words(lines[0]["say"]) & words(story.get("power")): out.append("the first words do not name the impossible thing")
    if any(BANNED.search(str(l.get("say"))) for l in lines) or BANNED.search(str(story.get("hook"))): out.append("an ask or a 'to be continued'")
    if str(story.get("title") or "").strip().lower() in told: out.append("it tells a film's story")
    if not 2 <= len(str(story.get("hook") or "").split()) <= 6: out.append("its big words are not 2 to 6 words")
    return out


# ------------------------------------------------------------------ job 92: the finished stories on the shelf come first
SHELF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "first")      # 23 finished Short stories of the old stage road, read by no live road
SHELF_FIRST = ("take-back", "repair", "double", "the-reply")      # these first, then the rest by name
SHELF_PUBLIC = ()      # shelf stories already public, left out: nothing in this repository records one as posted; a story whose title stands on a public row of tab Specials is left out too
SHELF_SECONDS = (30.0, 40.0)      # each is retold ONCE, for so many seconds spoken
_PLAIN = {"what", "if", "you", "your", "could", "the", "a", "an", "any", "every", "of", "to", "in", "on", "and", "had", "got", "came", "were", "was", "before", "near", "only", "when", "with"}


def _words_of(t): return {w for w in re.findall(r"[a-z']+", str(t or "").lower()) if w not in _PLAIN}


def _same_idea(a, b):
    """Two titles that tell one idea: most of the smaller one's own words stand in the other."""
    x, y = _words_of(a), _words_of(b)
    return bool(x and y) and len(x & y) >= max(2, math.ceil(0.6 * min(len(x), len(y))))


def _planned_titles(now):
    """The long films planned this month: every film paper not closed and every waiting idea."""
    from whatifs import comicfilm as CF
    t = [d.get("title") for r, d in CF.papers() if not str(r.get("short_id") or "").strip()]
    try: t += [d.get("title") for _r, d in CF.ideas(now)]
    except Exception: pass
    return [x for x in t if x]


def shelf_story(name):
    with open(os.path.join(SHELF, f"{name}.json"), encoding="utf-8") as f: return json.load(f)


def _shelf_left(now, used=()):
    """The shelf stories to be retold, SHELF_FIRST first, then the rest by name; never one used, one already public, or one whose idea a planned long film has."""
    try: names = sorted(f[:-5] for f in os.listdir(SHELF) if f.endswith(".json"))
    except OSError: return []
    used = {x.get("shelf") for x in state()["made"] if x.get("shelf")} | set(used)
    public = {str(r.get("title") or "").strip().lower() for r in store().rows("Specials") if str(r.get("yt_id") or "").strip() and r.get("status") == "POSTED"}
    planned = _planned_titles(now); out = []
    for n in [x for x in SHELF_FIRST if x in names] + [x for x in names if x not in SHELF_FIRST]:
        if n in used or n in SHELF_PUBLIC: continue
        try: t = shelf_story(n).get("title")
        except Exception: continue
        if str(t or "").strip().lower() in public or any(_same_idea(t, p) for p in planned): continue
        out.append(n)
    return out


def shelf_next(now=None):
    """The shelf story to retell next, "" = none left."""
    return next(iter(_shelf_left(now or now_utc())), "")


# ------------------------------------------------------------------ K97 (1): one call writes six, one call orders them, the stock feeds the Shorts
def stock():
    from whatifs import storyshort as ST
    out = []
    for r in ST.rows(STOCK):
        try: out.append((r["id"], json.loads(r.get("json") or "{}")))
        except ValueError: pass
    return out


def _left(): return sorted((x for x in stock() if x[1].get("state") == "left"), key=lambda x: (x[1].get("marks", 0), x[1].get("rank", 0), x[0]))


def _put(sid, d, now=None):
    from whatifs import setplan as SPL
    SPL._row(STOCK, sid, now, json=SPL._js(d))


def _six(now):
    """The topics of the next call, six at most: the shelf's finished stories first, then the waiting ideas the own Shorts have used least; none that waits in the stock already."""
    from whatifs import comicfilm as CF
    have = [d for _i, d in stock()]; out = []
    if shelf_next(now):
        for n in _shelf_left(now, [d.get("shelf") for d in have]):
            d = shelf_story(n)
            old = {"title": d.get("title"), "power": d.get("power"), "rule": d.get("rule"), "lines": [l.get("say") for b in d.get("beats") or [] if isinstance(b, dict) for l in b.get("lines") or [] if isinstance(l, dict)]}
            out.append({"title": d.get("title"), "shelf": n, "idea": "", "tell_kind": "", "old": json.dumps(old)[:700]})
            if len(out) == SIX: return out
    used = {}
    for x in [*state()["made"], *have]: used[x.get("idea")] = used.get(x.get("idea"), 0) + 1
    waiting = {d.get("idea") for d in have if d.get("state") == "left"}
    for r, d in sorted(CF.ideas(now), key=lambda x: used.get(x[0].get("id"), 0)):
        if r.get("id") not in waiting and len(out) < SIX: out.append({"title": d.get("title"), "idea": r.get("id"), "tell_kind": d.get("tell_kind") or ""})
    return out


def _asked(ep, ask, step, role, system, prompt, most):
    """One call that cannot cost more than _cap(role, most), under the own Short's money. -> the answer read as JSON."""
    from whatifs import comicwrite as CW, models as M
    letters, answer, _think = most; cap = _cap(role, most); prompt = prompt[:max(0, letters - len(system))]
    if _spent(ep) + cap > stop_inr() + 1e-9 and not ep.startswith("OSSTOCK"): raise CW.Held(f"money: Rs {_spent(ep):.0f} spent + Rs {cap:.0f} for {step} is over its stop Rs {stop_inr():.0f}")
    d = (ask or CW._door)(role, prompt, system=system, max_tokens=answer, episode=ep, step=step, most_inr=cap)
    return M.parse_json(d) if isinstance(d, str) else d


def _asked_on():
    """The day the writer was last asked for six, "" = never."""
    from whatifs import storyshort as ST
    return next((str(r.get("id")) for r in reversed(ST.rows(ASKED))), "")


def _six_inr(): return _cap(WRITE_ROLE, WRITE_MOST) + _cap(JUDGE_ROLE, PICK_MOST)


def fill(now=None, ask=None):
    """ONE writer call, six stories for six topics; ONE judge call that orders them; they are kept in the stock. -> how many were kept."""
    now = now or now_utc(); ep = f"OSSTOCK{now:%Y%m%d%H%M%S}"; topics = _six(now); told = _films_told()
    if not topics: return 0
    if _asked_on() == f"{now:%Y-%m-%d}": raise RuntimeError("the writer of the six was asked today already")      # once a day, also where no story of it kept the law
    if month_inr(now) + _six_inr() > month_inr_cell() + 1e-9: raise RuntimeError("the own Shorts' money line has no room for the writer's call")      # booked on OSSTOCK..., which month_inr counts
    from whatifs import setplan as SPL
    SPL._row(ASKED, f"{now:%Y-%m-%d}", now, json="{}")      # said before it is paid: a killed job never buys it twice
    prompt = "\n".join(f"{k}. TOPIC: {t['title']}" + (f"\nTHE FINISHED STORY OF TOPIC {k}: {t['old']}" if t.get("old") else "") for k, t in enumerate(topics))
    from whatifs import firsttry as FT
    if lesson := FT.taught("writer"): prompt = lesson + "\n" + prompt      # K96 4: what came back to the Shorts' writer before, a voice's trouble among it; first, so that the order's length never cuts it
    if told: prompt += "\nNOT THESE FILMS' STORIES: " + "; ".join(sorted(told))[:600]
    d = _asked(ep, ask, WRITE_STEP, WRITE_ROLE, WRITE_SIX, prompt, WRITE_MOST)
    good = []
    for k, s in enumerate([s for s in (d or {}).get("stories") or [] if isinstance(s, dict)][:SIX]):
        try: at = int(s.get("topic", k))
        except (TypeError, ValueError): at = k
        t = topics[at] if 0 <= at < len(topics) else topics[k % len(topics)]
        if not story_faults(s, told) and (not t.get("shelf") or SHELF_SECONDS[0] <= seconds_of(s) <= SHELF_SECONDS[1]): good.append((s, t))
    if not good: raise RuntimeError("no story of the call keeps the law")
    order = []
    if len(good) > 1:
        try:
            got = _asked(ep, ask, PICK_STEP, JUDGE_ROLE, PICK_SIX, "\n".join(f"{k}: " + json.dumps({x: s.get(x) for x in ("title", "hook")} | {"lines": [l.get("say") for l in s.get("lines") or [] if isinstance(l, dict)]}) for k, (s, _t) in enumerate(good)), PICK_MOST)
            order = [int(x) for x in got.get("order") or [got.get("pick")] if str(x).isdigit() and int(x) < len(good)]
        except Exception as e: log(f"own Shorts: the six were not ordered ({type(e).__name__}: {scrub(e)[:80]}): they are taken as written", "WARN", ep)
    order = list(dict.fromkeys(order + list(range(len(good)))))
    for rank, k in enumerate(order):
        s, t = good[k]
        _put(f"{now:%Y%m%d%H%M%S}_{k}", {"story": dict(s, tell_kind=t.get("tell_kind") or ""), "rank": rank, "state": "left", "marks": 0, "idea": t.get("idea") or "", **({"shelf": t["shelf"]} if t.get("shelf") else {})}, now)
    return len(good)


def _take(p, now, ask):
    """The best story left; a new call only when fewer than two are left. A story that came back brings its Short's id and what was painted and spoken under it: nothing is bought twice."""
    if len(_left()) < 2:
        try: fill(now, ask)
        except Exception as e:
            if not _left(): raise
            log(f"own Shorts: the stock was not filled ({type(e).__name__}: {scrub(e)[:100]}): the story that waits is taken", "WARN")
    left = _left()
    if not left: raise RuntimeError("no story is left in the stock")
    sid, d = left[0]
    p.update(d.get("kept") or {})
    p.update(stock=sid, story=d["story"], idea=d.get("idea"), **({"shelf": d["shelf"]} if d.get("shelf") else {}))
    _put(sid, dict(d, state="taken"), now)


def lines_of(story):
    """The story as the films' lines: {"who", "say", "seen", "place", "face"}; the narrator speaks unnamed."""
    out = []
    for l in story["lines"]:
        who = str(l.get("who") or "").strip(); who = "" if who.lower() in ("narrator", "") else who.lower()
        out.append({"who": who, "say": " ".join(str(l["say"]).split()), "seen": str(l.get("seen") or ""), "place": str(l.get("place") or "the place"), **({"hit": str(l["hit"])} if l.get("hit") else {}), **({"call": c} if (c := CALL.read(l.get("call"))) else {})})      # who calls there in words of his own (calls.py); a broken one is none
    return out


# ------------------------------------------------------------------ the pictures: upright from the start, one painting a scene, every scene moved
def rows_of(lines):
    return [{"n": i + 1, "line": i, "who": l["who"] or "narrator", "place": l["place"], "say": l["say"], "seen": l["seen"], "secs": 3.0, **({"strike": True} if l.get("hit") else {})} for i, l in enumerate(lines)]


def cut(rows, T, clock):
    """flowplan's cut of the voices, joined pairwise where it gives more than SCENES[1] scenes (a joined scene stays one unbroken shot the machine carries, at most paintalive's 8 seconds)."""
    from whatifs import flowplan as FP
    scenes = FP.cut(rows, T, clock)
    while len(scenes) > SCENES[1]:
        k = min(range(len(scenes) - 1), key=lambda i: scenes[i]["secs"] + scenes[i + 1]["secs"]); a, b = scenes[k], scenes[k + 1]
        scenes[k:k + 2] = [{**a, "lines": sorted(set(a["lines"]) | set(b["lines"])), "t1": b["t1"], "secs": round(b["t1"] - a["t0"], 3)}]
    while scenes and len(scenes) < SCENES[0]:      # K97 (1): a Short of this length has SCENES[0] scenes at least: the longest is shown from two sides
        k = max(range(len(scenes)), key=lambda i: scenes[i]["secs"]); a = scenes[k]; mid = round((a["t0"] + a["t1"]) / 2, 3)
        scenes[k:k + 1] = [{**a, "t1": mid, "secs": round(mid - a["t0"], 3)}, {**a, "t0": mid, "secs": round(a["t1"] - mid, 3)}]
    for n, s in enumerate(scenes, 1): s["n"] = n
    return scenes


def _home(ep, wd, what):
    """What an earlier visit of this Short made and kept in Drive under its own id, back on this job's disk (a job's disk is empty at its start)."""
    from whatifs import setfilm as SF
    for name in [n for n in SF._rows({"id": ep}) if n.startswith(what)]: SF._back({"id": ep}, wd, name)


def _keeper(p, wd, keep):
    """paint's keep with 'own': every painting that is new since the last time goes to Drive under the Short's id before the row says it is there, so that a later visit never paints again."""
    from whatifs import setfilm as SF
    def both():
        from whatifs import lookfirst as LF
        pics = sorted(v for v in ((p.get("flow_up") or {}).get("fields") or {}).values() if os.path.isfile(os.path.join(wd, v)))
        if pics and pics != p.get("pics_kept"): SF._store({"id": p["ep"]}, "paintings", wd, pics + [LF.FILE] * os.path.isfile(os.path.join(wd, LF.FILE))); p["pics_kept"] = pics
        keep()
    return both


def _times(clock):
    from whatifs import comicwrite as CW
    T, end = CW.times(clock); a = [0.0] + [t for t, _ in T[1:]]; return [(x, y) for x, y in zip(a, a[1:] + [end])]


def scenes_of(ep, script, v, wd, ask=None):
    """The flowing scenes of the voices, ordered by ONE short order of its own (K97: only what an upright Short needs, the cheap reader, a bounded call): {"people", "scenes"}."""
    from whatifs import acting as AC, comicfilm as CF, comicwrite as CW, filmfacts as FA, flowplan as FP, paintplan as PP
    clock = v["clock"]; rows = script["rows"]; T = _times(clock); scenes = cut(rows, T, clock)
    if not SCENES[0] <= len(scenes) <= SCENES[1]: raise CW.Held(f"its voices make {len(scenes)} scenes, {SCENES[0]} to {SCENES[1]}")
    cast = CF.paper_people(script.get("paper"), script.get("lines"), "")
    told = [{"n": s["n"], "secs": round(s["secs"], 2), "words": " ".join(w for w, _t0 in FP.said(s, rows, clock)), "seen": " ".join(rows[i - 1].get("seen") or "" for i in s["lines"] if i <= len(rows))[:160], **CALL.ordered(s, v)} for s in scenes]
    prompt = "PEOPLE " + json.dumps([{k: c.get(k) for k in ("name", "sex", "child")} for c in cast])[:600] + "\nSCENES\n" + "\n".join(json.dumps(x) for x in told)
    d = _asked(ep, ask, DIRECT_STEP, PICK_ROLE, DIRECT + _acting_say() + "\nSOUNDS: " + ", ".join(PP.hit_names()), prompt, _direct_most())
    people, got = FP.read(d, scenes, rows, clock, cast=cast)
    flow = {"people": people, "scenes": FP.sides(got, FP.turn_of(ep))}
    return FA.bloodless(FA.settled(flow, rows, clock, lambda text, level: log(f"own Short {ep}: {text}", level, ep)), script.get("paper") or {}) if AC.on() else flow      # one short order and no second: what does not fit together is settled by code


def pages(flow, paper=None):
    """K97 (1): one upright page of six, and further pages of four only for scenes over six (one of them held ten: with eleven scenes no page could be laid out)."""
    from whatifs import flowplan as FP
    n = len(flow["scenes"])
    sheets = FP.scene_sheets(flow["scenes"], flow["people"], tall=True, power=flow.get("power_look"), pages=[PAGE] + [4] * max(0, -((PAGE - n) // 4))); sheets[0]["layout"] = "row6"
    FP.of_kind(sheets, paper)
    return sheets


def look_page(ep, files, scenes, look=None):
    """THE ONE LOOK at a page: is a picture broken or dangerous, and where is everything in each (what the movement asks, so that it never asks again). -> (why it is painted again or "", [answer a picture])."""
    from whatifs import lookfirst as LF, models as M, recipes as R
    told = [LF._told({**s, "scene": s["scene"], "tall": True}, k + 1) for k, s in enumerate(scenes)]
    prompt = (R.ORDER + '\nAlso answer "broken": true where a picture is torn, half painted, crossed by lettering or holds two scenes, and "dangerous": true where one is indecent, hateful or shows a real person. '
              'A small fault is neither.\n\nSCENES\n' + "\n".join(json.dumps(x) for x in told))
    try: d = (look or M.ask_vision)(LF.OWN_SYSTEM, prompt, [LF._shown(f) for f in files], episode=ep, roles=M.VISION_ROLES[:1], think=PAGE_THINK)
    except Exception as e: log(f"own Short {ep}: nobody looked at its page ({type(e).__name__}: {scrub(e)[:80]})", "WARN", ep); d = None
    d = M.parse_json(d) if isinstance(d, str) else d
    if not isinstance(d, dict): return "", []
    items = [x for x in d.get("items") or [] if isinstance(x, dict)]
    by = {str(x.get("id")): x for x in items}
    return ("dangerous" if d.get("dangerous") else "broken" if d.get("broken") else ""), [by.get(s["scene"]) or (items[k] if len(items) == len(scenes) else None) for k, s in enumerate(scenes)]


def _seen_keep(wd, painted, answers):
    """What the page's look said of each scene, beside the movement's own record (lookfirst.places reads it there): no second look."""
    from whatifs import lookfirst as LF
    f = os.path.join(wd, LF.FILE); os.makedirs(os.path.dirname(f), exist_ok=True); known = LF._known(wd)
    known["page"] = {**(known.get("page") or {}), **{LF.page_sign(first): a for first, a in zip(painted, answers)}}
    with open(f, "w", encoding="utf-8", newline="\n") as h: json.dump(known, h)


def paint(ep, script, wd, st, keep, buy=None, look=None):
    """Its upright pages, each bought inside its own stop (paintbuy.buy_sheet: kept in the store, never bought twice), cut, and looked at once. A page is painted again only when it is broken or dangerous: {field: {"pic": its file}}."""
    from whatifs import acting as AC, flowplan as FP, paintbuy as PB, sellers as SL
    flow = script["painted"]["flow"]; up = st.setdefault("flow_up", {"fields": {}, "tried": {}})
    sheets = pages(flow, script.get("paper")); acts = AC.for_short(ep, flow, sheets) if AC.on() else []; by_field = {f["name"]: s for sh in sheets for f in sh["fields"] for s in flow["scenes"] if f["name"] == FP.field(s["n"])}
    pay = buy or (lambda kind, text, _ep, path, refs=(): SL.buy(kind, text, ep, path, refs=refs))      # booked on its own id
    for sh in sheets:
        sid = sh["id"]; why = ""
        while sid not in up.get("ready", []) and up["tried"].get(sid, 0) < 2:
            if not fits(ep, PB.sheet_inr(sh) + _look_inr()): log(f"own Short {ep}: no room for the page {sid} under its stop", "WARN", ep); break
            up["tried"][sid] = up["tried"].get(sid, 0) + 1; keep(); again = up["tried"][sid] > 1
            pic = PB.buy_sheet(ep, dict(sh, text=FP.order(sh)), wd, buy=pay, pays=lambda need: fits(ep, need), force=again, tally=(up, keep))
            cut = PB.cut(pic, sh, os.path.join(wd, "fields"), fid=ep, last=True) if pic else {"fields": []}
            files = {f["name"]: f["file"] for f in cut["fields"] if f.get("file") and os.path.isfile(f["file"])}
            if not files: why = "broken"; continue
            mine = [(n, by_field[n]) for n in files if n in by_field]
            told = [{"scene": f"s{s['n']}", "secs": s["secs"], "painted": s["first"][:300], "does": [g["does"] for g in s["goes"]], "who": [{"name": w} for w in s["who"]],
                     "said": " ".join(str(script["rows"][i - 1].get("say") or "") for i in s["lines"] if i <= len(script["rows"])).strip(), "words": []} for _n, s in mine]
            why, answers = look_page(ep, [files[n] for n, _s in mine], told, look)
            if why: log(f"own Short {ep}: its page {sid} is {why}", "WARN", ep); continue
            _seen_keep(wd, [s["first"][:300] for _n, s in mine], answers)
            up.setdefault("ready", []).append(sid); up["fields"].update({n: os.path.relpath(x, wd).replace(os.sep, "/") for n, x in files.items()}); keep()
        if why and sid not in up.get("ready", []): raise Spoiled(f"its page {sid} was {why} twice")
        sh["ready"] = sid in up.get("ready", [])
    for sh in acts:      # 2 Jan 2027: whoever acts, from the picture of that one on the page that is home now; a page that fails takes its scene's empty place with it, and the scene shows its neighbour's painting
        pics = {k: {"pic": v} for k, v in up["fields"].items()}; two = AC.refs(sh, pics, wd); home = up["fields"].get(sh["id"])
        if home and os.path.isfile(os.path.join(wd, home)): sh["ready"] = True; continue
        room = two and (sh["id"] in up["tried"] or fits(ep, PB.sheet_inr(sh))); up["tried"][sh["id"]] = up["tried"].get(sh["id"], 0) + 1; keep()
        try: got = AC.sheet_ready(ep, dict(sh, text=FP.order(sh), refs=two), wd, buy=pay, pays=lambda need: fits(ep, need), tally=(up, keep)) if room else {}
        except Exception as e: log(f"own Short {ep}: the page of somebody who acts did not come ({type(e).__name__}: {scrub(e)[:80]})", "WARN", ep); got = {}
        sh["ready"] = bool(got.get("ready"))
        if sh["ready"]: up["fields"][sh["id"]] = os.path.relpath(got["fields"][0]["file"], wd).replace(os.sep, "/"); keep()
    bad = {sh["id"] for sh in acts if not sh["ready"]}; gone = {f["name"] for sh in sheets for f in sh["fields"] if bad & set(f.get("plays") or [])}
    script["painted"]["sheets"] = sheets + acts; fields = {k: {"pic": v} for k, v in up["fields"].items() if k not in gone}
    AC.staged({"flow": flow, "sheets": script["painted"]["sheets"], "fields": fields})
    return fields


def plans(script, wd):
    """One upright view a scene, from its own painting (flowplan.shots), the camera at rest: the clip carries it."""
    from whatifs import flowplan as FP, paintshot as PS
    painted = script["painted"]; shots = FP.shots(painted["flow"], painted["fields"]); out = []
    for k, s in enumerate(shots):
        if k in (painted.get("near") or ()): s["flow"]["nearer"] = True      # something in it did not fit together: shown near (facts.near_in)
        pic = painted["fields"][s["layers"][0]["place"]]["pic"]
        Q = PS.film([PS.place(pic)], secs=s["secs"], camera={"push": [1, 1]}, w=1080, h=1920, fps=30); Q["layers"][0]["shift"] = [0, FP._lower(os.path.join(wd, pic))]
        FP.marked(Q, s); Q["at"] = k; out.append(Q)
    painted["shots"], painted["plans"] = shots, copy.deepcopy(out)
    return out


# ------------------------------------------------------------------ the finished file
def said_of(v):
    """The spoken lines on the Short's clock, as scenecut.captions reads them."""
    return CALL.captions([{"line": u["line"], "who": u.get("who") or "", "text": " ".join(w["w"] for w in u["words"] if w["w"]), "start": u["words"][0]["s"], "end": u["words"][-1]["e"], "words": u["words"]}
                          for u in v["units"] if any(w["w"] for w in u.get("words") or [])], v, [(0.0, 1e9, 0.0)])


def detail(path, t):
    """The detail of one frame at second t (edges and colour), as scenecut.cover_second measures it."""
    import subprocess
    import numpy as np
    from PIL import Image
    f = path + f".{t:.2f}.png"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", f], timeout=120)
    if not os.path.isfile(f): return 0.0
    with Image.open(f) as im: a = np.array(im.convert("RGB").resize((180, 320)), float)
    os.remove(f); g = a.mean(2)
    return float(np.abs(np.diff(g, axis=0)).mean() + np.abs(np.diff(g, axis=1)).mean() + 0.1 * a.std(2).mean())


def first_faults(silent, script):
    """The first picture is in frame 1 and is the strongest of the Short: '' or what is wrong."""
    starts = [0.0]; at = 0.0
    for s in script["painted"]["shots"][:-1]: at += float(s["secs"]); starts.append(at)
    seen = [detail(silent, t + 0.2) for t in starts]; first = detail(silent, 0.0)
    if first < 1.0: return "frame 1 is blank"
    return "" if first >= FIRST_LEAST * max(seen) else f"its first picture has {first:.1f} of detail, the strongest {max(seen):.1f}"


def viewer(ep, out, said, total, wd, ask=None):
    """One viewer look at the finished file: {"weak": [...], "broken", "dangerous"}; nobody to look = {} (no pass is written for it)."""
    import subprocess
    from whatifs import models as M
    if not fits(ep, 0.0): return {}
    pics = []
    for k in range(LOOK_PICS):
        f = os.path.join(wd, f"look_{k}.jpg"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{total * (k + .5) / LOOK_PICS:.3f}", "-i", out, "-frames:v", "1", "-vf", "scale=360:640", f], timeout=120)
        if os.path.isfile(f): pics.append(f)
    try:
        from whatifs import filmfacts as FA
        d = (ask or M.ask_vision)(LOOK if not FA.on() else LOOK.replace(' Answer ONLY', f" {FA.UNFIT_Q.replace('the second', 'the frame')} Answer ONLY", 1).replace('"broken": false', '"unfit": [{"frame": 1, "what": "a few words"}], "broken": false', 1), "THE WORDS: " + " / ".join(u["text"] for u in said), pics, episode=ep)
        d = M.parse_json(d) if isinstance(d, str) else d
        return d if isinstance(d, dict) else {}
    except Exception as e: log(f"own Short {ep}: nobody looked at it ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep); return {}


# ------------------------------------------------------------------ one own Short, step by step
def run(now=None, rehearse=False, ask=None, take=None, buy=None, look=None, vision=None):
    """One own Short as far as this job carries it; never raises. ask = the writer's and the director's ask, take = the machine, buy = the painter, look = the sheets' eye, vision = the viewer's look (the repo's fakes in a rehearsal)."""
    now = now or now_utc()
    why = due(now, rehearse)
    if why == "off" and state()["now"]:      # job 104 (3): switched off with one half made: it is laid aside once, never left lying there
        st = state(); return _closed(st, st["now"], now, {"ok": False, "id": st["now"]["ep"], "why": "the own Shorts were switched off before it was finished"}, failed=True)
    if why: return {"ok": False, "skipped": why}
    st = state(); p = st["now"]
    if not p:
        ok, why = may_begin(now)
        if not ok: log(f"own Short: none is begun: {why}", "INFO"); return {"ok": False, "skipped": "no room", "why": why}
        if not _left() and not _six(now): return {"ok": False, "skipped": "no waiting idea"}
        p = st["now"] = {"ep": f"OS{now:%Y%m%d%H%M%S}", "tries": 0, "since": iso(now)}; _keep(st, now)
    if p["tries"] >= TRIES: return _closed(st, p, now, {"ok": False, "id": p["ep"], "why": f"{TRIES} tries did not finish it"}, failed=True)
    p["tries"] += 1; _keep(st, now)
    try:
        if not p.get("story"): _take(p, now, ask); _keep(st, now)
        return _make(st, p, now, ask, take, buy, look, vision)
    except Exception as e:
        from whatifs import comicwrite as CW
        log(f"own Short {p['ep']}: {type(e).__name__}: {scrub(e)[:200]}", "WARN", p["ep"])
        if not p.get("story"): st["now"] = None; _keep(st, now); return {"ok": False, "skipped": "no story", "why": scrub(e)[:200]}      # nothing of it exists yet: it is not begun
        if isinstance(e, Spoiled) or isinstance(e, CW.Held) and str(e).startswith("money"): return _closed(st, p, now, {"ok": False, "id": p["ep"], "why": scrub(e)[:200]}, failed=True)
        return {"ok": False, "id": p["ep"], "why": scrub(e)[:200]}


def _make(st, p, now, ask, take, buy, look, vision):
    import shutil
    from whatifs import comicfilm as CF, paintalive as PA, paintcut as PC, scenecut as SC, setfilm as SF
    ep = p["ep"]; wd = os.path.join(WORK, "ownshort", ep); os.makedirs(wd, exist_ok=True); keep = lambda: _keep(st, now)
    story = p["story"]; lines = lines_of(story)
    paper = {"tell_kind": story.get("tell_kind") or "", "title": story["title"], "power": story.get("power"), "people": [{"name": x.get("name"), "called": x.get("called"), "sex": x.get("sex")} for x in story.get("people") or [] if isinstance(x, dict)]}
    script = {"drawer": "paint", "paper": paper, "plan": {"title": story["title"], "palette": "night" if paper["tell_kind"] in ("MYSTERY", "UNCANNY") else "warm"}, "lines": lines, "rows": rows_of(lines), "painted": {}}
    film = {"id": ep, "title": story["title"], "flags": {}, "step": "own"}
    how = mover()
    if how == "own": _home(ep, wd, "voice"); _home(ep, wd, "paintings")      # K92: a later visit has them; nothing is spoken or painted twice
    v = _spoken(p, film, script, wd, now, keep)
    if not SECONDS[0] - 2 <= v["seconds"] <= SECONDS[1] + 2: raise RuntimeError(f"its voices are {v['seconds']:.1f} s")
    painted = script["painted"]
    painted["flow"] = p.get("flow") or scenes_of(ep, script, v, wd, ask); p["flow"] = painted["flow"]; keep()
    painted["fields"] = paint(ep, script, wd, p, _keeper(p, wd, keep) if how == "own" else keep, buy, look)
    if p.get("near"): painted["near"] = p["near"]
    ups = plans(script, wd)
    if len(ups) < min(SCENES[0], len(painted["flow"].get("scenes") or ups)): raise RuntimeError(f"{len(ups)} scenes have their painting")
    if any(not os.path.isfile(os.path.join(wd, u["layers"][0]["pic"])) for u in ups): raise RuntimeError("a painting is not there")
    fit = lambda inr: fits(ep, inr)
    if how == "own":      # K92: a film's phone road for upright pictures. What is not home or came out still waits for the next visit, which is no try of it; a broken drawing is drawn anew there
        from whatifs import ownfilm as OF
        before = p["tries"]
        if p.get("waits"): p["tries"] = max(before, 2)      # a later visit draws in its own job what the machines did not bring
        moved = OF.phone(p, ups, script, wd, keep, fit, v=v)
        p["tries"] = before
        if moved < 1.0:      # K97 (3): never for ever
            if not p.get("own_files_since"): p["waits"] = int(p.get("waits") or 0) + 1      # a wait for a file of the drawing has its own end (ownfilm.FILES_H) and is no visit of these
            if p.get("own_files_since") or p["waits"] < VISITS: p["tries"] = before - 1; keep(); return {"ok": False, "id": ep, "waits": f"only {moved:.0%} of it moves"}
            stand = _standing(ep, ups)
            if len(stand) > len(ups) // STANDS_ONE_IN: return _ends(st, p, now, f"{len(stand)} of its {len(ups)} scenes would not move after {p['waits']} visits")
            for x in stand:
                if not x["layers"][0].get("film"): x["camera"] = {"push": [1, 1.08]}      # it stands with the camera's move
    else:
        one = p.setdefault("move", {}); one.update(ep=ep, tries=p["tries"])      # job 104 (1): the move's state lives on the paper, so a later visit never buys a clip again
        plain = copy.deepcopy(ups); move = PA.phone if how == "machine" else heygen_move      # job 92 (1): HeyGen asks no machine
        moved = move(one, ups, script, wd, keep, fit, take=take)
        if moved < 1.0:      # every scene moves: what stands is asked once more, then it waits
            more = copy.deepcopy(plain); got = move(one, more, script, wd, keep, fit, take=take, again=True)
            if got >= moved: ups, moved = more, got
        if moved < 1.0: return {"ok": False, "id": ep, "waits": f"only {moved:.0%} of it moves"}
    silent = os.path.join(wd, "silent.mp4"); PC.draw(ups, wd, wd, silent)
    first = first_faults(silent, script)
    made = CF.sound(film, script, v, wd)      # music and hits as the film road lays them; every word heard
    said = said_of(v); total = v["seconds"]
    hook = story["hook"]; png = os.path.join(wd, "hook.png"); SC.hook_overlay(hook, png)
    picture, sound, voices, said, total, small = _ending(p, wd, silent, made["path"], said, total, now); keep()      # K97 (4): to our newest public film, else the channel's name
    ass = SC.captions(said, os.path.join(wd, "captions.ass"), small=small)
    out = SC.join(picture, sound, ass, os.path.join(wd, f"{ep}.mp4"), total, hook_png=png, back=True)
    eye = p.get("eye_said") or viewer(ep, out, said, total, wd, vision)
    from whatifs import filmfacts as FA
    if how == "own" and FA.on() and "near" not in p and (unfit := FA.read_unfit([{**x, "second": x.get("frame")} for x in eye.get("unfit") or [] if isinstance(x, dict)], LOOK_PICS)):      # once, nothing bought and no second look: those scenes are drawn near by the next visit
        ends = [sum(float(s["secs"]) for s in script["painted"]["shots"][:k + 1]) for k in range(len(script["painted"]["shots"]))]
        p["near"] = sorted({next((k for k, e in enumerate(ends) if total * (x["second"] - .5) / LOOK_PICS < e), len(ends) - 1) for x in unfit}); p["eye_said"] = eye; p["tries"] = before - 1; keep()
        log(f"own Short {ep}: {len(unfit)} things do not fit together ({'; '.join(x['what'] for x in unfit)[:160]}): {len(p['near'])} scenes are shown near", "INFO", ep); return {"ok": False, "id": ep, "waits": "scenes that did not fit together are drawn near"}
    if eye.get("weak") and not p.get("mended"):      # ONE mend of the weak place, nothing bought: words over a face are taken off it; any other weakness goes on its record and stops nothing
        p["mended"] = True; keep(); weak = " ".join(str(w.get("why") or "") for w in eye["weak"] if isinstance(w, dict))
        log(f"own Short {ep}: the viewer found it weak ({scrub(weak)[:160]}): it is mended once", "INFO", ep)
        if COVERS_FACE.search(weak): out = SC.join(picture, sound, ass, os.path.join(wd, f"{ep}.mp4"), total, hook_png=None, back=True); p["mend"] = "the big words are taken off"
        else: p["mend"] = "noted: " + weak[:120]
        keep()
    shutil.rmtree(os.path.join(wd, "paint_frames"), ignore_errors=True)
    return _finish(st, p, now, script, v, wd, out, silent, said, total, made, eye, first, voices)


def _spoken(p, film, script, wd, now, keep):
    """One voice in one take a speaker, the road of the films. Words the seller would not say and that were told anew (flagged.py) stand on this Short's own paper, so that a later visit shows what its voice says."""
    from whatifs import comicfilm as CF, flagged as FG
    ep = p["ep"]
    if p.get("reworded"): film["reworded"] = p["reworded"]; FG.again(film, script)
    v = CF.speak(film, script["lines"], wd, people=script["paper"]["people"], now=now, paper=script["paper"], pays=lambda _p, what, need, _after: _pays(ep, what, need), room=lambda inr: fits(ep, inr))
    if film.get("reworded"): p["reworded"] = film["reworded"]; keep()
    return v


def _standing(ep, ups):
    """The views that would stand with only the camera's move: no clip of their own, or the barest telling."""
    from whatifs import setfilm as SF
    try: had = json.loads((SF._rows({"id": ep}).get("alive") or {}).get("json") or "{}").get("alive") or {}
    except ValueError: had = {}
    bare = {c.get("pic") for c in (had.get("views") or {}).values() if c.get("bare")}
    return [x for x in ups if not x["layers"][0].get("film") or x["layers"][0]["film"].get("pic") in bare]


def _ends(st, p, now, why):
    """K97 (3): it ends. Its story goes back into the stock, marked, with the id under which its paintings and voices lie: whoever takes it again paints and speaks nothing. Put back MARKS_MOST times, it is out."""
    d = dict(stock()).get(p.get("stock"))
    if d:
        marks = int(d.get("marks") or 0) + 1
        _put(p["stock"], dict(d, state="left" if marks < MARKS_MOST else "out", marks=marks, kept={k: p[k] for k in ("ep", "flow", "flow_up", "pics_kept") if k in p}), now)
    return _closed(st, p, now, {"ok": False, "id": p["ep"], "why": why}, failed=True)


def _tease_turns(p):
    from whatifs import filmteaser as TZ
    return TZ.turns(p.get("end") or {})


def _end_ask(ep):
    """The teaser's one look, on this Short's money and never over END_INR."""
    from whatifs import filmteaser as TZ, models as M
    return lambda role, system, prompt: M.ask(role, system, prompt, want_json=True, max_tokens=TZ.LOOK_TOKENS, temperature=0.2, episode=ep, fake_key="filmteaser_look", most_inr=END_INR)


def _after(a, b, out):
    """The sound of `a`, then of `b`: one file."""
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-i", b, "-filter_complex", "[0:a]aresample=48000,aformat=channel_layouts=mono[x];[1:a]aresample=48000,aformat=channel_layouts=mono[y];[x][y]concat=n=2:v=0:a=1[o]",
                    "-map", "[o]", "-f", "wav", out], check=True, timeout=600)
    return out


def _ending(p, wd, silent, mix, said, total, now):
    """K97 (4): the end leads to our newest public long film the way a film's own Short does (filmteaser: a moving scene of it, its sound, the words that point there); no such film, or none that can be shown = the
    channel's name on the last line. -> (picture, sound, voices, said, seconds, small writing)."""
    from whatifs import filmteaser as TZ, scenecut as SC, setfilm as SF
    voices = os.path.join(wd, "voice.wav"); plain = (silent, mix, voices, said, total, [end_line(total)]); ep = p["ep"]
    try:
        long_ = next(iter(SC.films(now)), None)
        if not long_: return plain
        lid = str(long_["id"]); src = os.path.join(wd, "end_film"); there = os.path.join(wd, "end"); both = os.path.join(wd, "end_src")
        for d in (src, there, both): os.makedirs(d, exist_ok=True)
        for what in ("script", "voice", "film"): SF._back({"id": lid}, src, what)
        script, voice = (json.load(open(os.path.join(src, f"{n}.json"), encoding="utf-8")) for n in ("script", "voice"))
        paper = p.setdefault("end", {"ep": ep, "i": 0, "j": -1, "t0": 0.0, "t1": 0.0})      # it is no cut of that film: it has told none of its lines and none of its seconds
        t = TZ.plan(ep, {"made": []}, paper, long_, script, voice, src, total, now=now, ask=_end_ask(ep))
        if not t.get("way"): return plain
        picture = TZ._join_picture(silent, TZ.draw(t, src, there, TZ._rate(silent)), TZ._rate(silent), os.path.join(wd, "silent_end.mp4"))
        _after(mix, os.path.join(src, "film.mp4"), os.path.join(both, "film.mp4")); _after(voices, os.path.join(src, "voice.wav"), os.path.join(both, "voice.wav"))      # the Short's own sound, then the film's: the teaser cuts both from one file
        moved = dict(t, film_at=float(t["film_at"]) + total, **({"t0": t["t0"] + total, "t1": t["t1"] + total} if t.get("line") is not None else {}))
        sound, voices_ = TZ.sound(both, [(0.0, total, total)], moved, there, total)
        u = TZ.unit(t, voice, script, total)
        return picture, sound, voices_, [*said, u] if u else said, round(total + float(t["s"]), 3), TZ.small(paper)
    except Exception as e:
        log(f"own Short {ep}: its way to the newest film was not made ({type(e).__name__}: {scrub(e)[:120]}): the channel's name stands", "WARN", ep)
        p.pop("end", None); return plain


# ------------------------------------------------------------------ K97 (2): alone
def start(now=None):
    """The tick: one job of special.yml (kind ownshort) when an own Short goes on or may be begun and nothing of a film waits; at most one a tick, setfilm.GAP_H apart. True when started. Never raises."""
    if not on(): return False
    from whatifs import builds as BLD, manage as MG, setfilm as SF
    now = now or now_utc()
    try:
        st = state(); last = parse_iso(st.get("started"))
        if MG.paused() or (last and (now - last).total_seconds() < SF.GAP_H * 3600) or films_first(now) or SF._minutes_held(): return False
        if not st["now"] and (due(now) or not may_begin(now)[0]): return False
        if not BLD.dispatch("special.yml", {"kind": "ownshort"}): return False
        _keep(dict(state(), started=iso(now)), now); return True
    except Exception as e: log(f"own Short: none was started ({type(e).__name__}: {scrub(e)[:120]})", "WARN"); return False


def _clip_look(paths, ep, look=None):
    """Job 92: the same clip look as our own clips get (paintalive.read, then paintalive.look): {key: ok}. A clip that cannot be read is no clip."""
    from whatifs import paintalive as PA
    rows, out = [], {}
    for key, path in paths.items():
        why, _secs, _head, pics = PA.read(path)
        if why: log(f"own Short {ep}: a clip is no clip ({why})", "INFO", ep); out[key] = False; continue
        rows.append((key, pics))
    if rows: out.update(PA.look(rows, ep, look))
    return out


def prove(one, view, wd, buy, fits_, look=None, keep=None):
    """Job 92 (3): A PROOF BEFORE THE FIRST ONE. Two test clips of ONE painted scene (the Short's first whole view), judged by our own clip look. Both pass = the cell
    OWN_SHORTS_PROOF holds the day and the Shorts go on; one LOOKED AT and refused = OWN_SHORTS_ON is put FALSE and one card says why. -> True when it passed.
    Job 104 (3): a clip the seller did not deliver is no refusal: what was bought is kept on the paper (one["proof"]), the rest is asked again at the next visit, and the
    Short's own TRIES are the end."""
    from whatifs import notify as NT, paintalive as PA
    from whatifs.core import set_setting
    ep = one["ep"]; pic = next((q.get("pic") for q, _at in PA.grounds(view) if q.get("pic")), None)
    paths = {k: x for k, x in (one.get("proof") or {}).items() if os.path.isfile(x)}; inr = (2 - len(paths)) * _heygen_usd() * S("USD_INR", float)
    if not pic or not os.path.isfile(os.path.join(wd, pic)) or not fits_(inr): return False
    for n in (1, 2):
        path = os.path.join(wd, f"proof_{n}.mp4")
        if f"proof{n}" in paths: continue
        try: buy(HEYGEN, "the painting comes alive, gentle natural movement", ep, path, start=os.path.join(wd, pic)); paths[f"proof{n}"] = path; one["proof"] = dict(paths); keep and keep()
        except Exception as e: log(f"own Short {ep}: a proof clip was not bought ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep)
    if len(paths) < 2: log(f"own Short {ep}: {2 - len(paths)} proof clip(s) did not come: asked again at the next visit", "INFO", ep); return False      # job 104 (3): not delivered is not refused
    seen = _clip_look(paths, ep, look)
    if all(seen.get(k) for k in paths): set_setting("OWN_SHORTS_PROOF", iso()); log(f"own Short {ep}: both HeyGen proof clips passed the look", "INFO", ep); return True
    one["proof_failed"] = True; keep and keep()
    why = "the clip look refused " + ("both proof clips" if not any(seen.values()) else "one of the two proof clips")
    set_setting("OWN_SHORTS_ON", "FALSE")
    NT.send("own_proof", f"The Shorts with a story of their own are switched off again: before the first one, two HeyGen test clips of one painted scene were made, and {why}. "
            "Nothing more is bought for them. To try again, set OWN_SHORTS_ON to TRUE.", tier="week", default="they stay off", dedupe_key="own_proof")
    return False


def heygen_move(one, ups, script, wd, keep, fits_, take=None, again=False, look=None):
    """Job 92 (1): every whole view of the Short moves by ONE HeyGen clip (HEYGEN, five seconds) started on its own painting, bought through the sellers' door (sellers.buy:
    the money door, the Cost_Log row on the Short's own id) while its own stop has room, judged by our own clip look, then laid in its place as the machine's clips are
    (paintalive.lay). The month's machine is neither asked nor counted. Before the very first own Short, the proof (prove). take = a stand-in buyer (kind, text, ep, path,
    start), look = a stand-in eye. The answer: how much of the Short moves."""
    import shutil
    from whatifs import paintalive as PA, sellers as SL
    buy = take or SL.buy; ep = one["ep"]; inr = _heygen_usd() * S("USD_INR", float); got, bought = {}, {}
    os.makedirs(os.path.join(wd, "fields"), exist_ok=True)
    wholes = [x for _i, _j, x in PA.views(ups) if PA.whole(x)]
    if one.get("proof_failed"): return 0.0
    if not str(S("OWN_SHORTS_PROOF") or "").strip() and wholes and not prove(one, wholes[0], wd, buy, fits_, look, keep): return 0.0      # job 104 (3): prove marks a refusal itself
    had = one.get("heygen") or {}; paid = one.setdefault("bought", {})      # job 104 (1): a clip bought on an earlier visit and not yet refused is never bought again
    for x in wholes:
        name = PA.name_of(x)
        if name in got or name in bought: continue
        rel, still = f"fields/alive_{name}.mp4", f"fields/alive_{name}.png"
        if name in had and os.path.isfile(os.path.join(wd, rel)): got[name] = had[name]; continue
        if name in paid and os.path.isfile(os.path.join(wd, rel)) and os.path.isfile(os.path.join(wd, still)): bought[name] = paid[name]; continue
        pic = next((q.get("pic") for q, _at in PA.grounds(x) if q.get("pic")), None)
        if not pic or not os.path.isfile(os.path.join(wd, pic)): continue
        if not fits_(inr): log(f"own Short {ep}: no room under its own stop for another clip", "INFO", ep); break
        try: buy(HEYGEN, str(x.get("say") or x.get("seen") or "the painting comes alive, gentle natural movement"), ep, os.path.join(wd, rel), start=os.path.join(wd, pic))
        except Exception as e: log(f"own Short {ep}: a HeyGen clip was not bought ({type(e).__name__}: {scrub(e)[:100]})", "WARN", ep); continue
        shutil.copyfile(os.path.join(wd, pic), os.path.join(wd, still)); bought[name] = paid[name] = {"pic": rel, "still": still, "secs": 5.0, "head": 0.0}; keep()      # kept after EACH bought clip
    seen = _clip_look({n: os.path.join(wd, c["pic"]) for n, c in bought.items()}, ep, look)
    got.update({n: c for n, c in bought.items() if seen.get(n)})      # a clip the look refused is not shown: the second try asks for it again
    for n in bought: paid.pop(n, None)
    one["heygen"] = got; keep()
    n = PA.lay(ups, {"pics": {}, "views": got}, retime=False); total = sum(1 for _ in PA.views(ups))
    log(f"own Short {ep}: {n} of its {total} views move by HeyGen", "INFO", ep)
    return n / max(1, total)


END_LINE_S = 1.6      # job 92 (4): the channel's one line stands so many seconds at the very end, after the story's own last line

def end_line(total):
    """Job 92 (4): (start, end, words, x, y, align) of the one line on screen for the channel at the end (scenecut.captions' small words): the channel's name only,
    never a teaser of a film it does not belong to."""
    from whatifs import scenecut as SC
    from whatifs.core import channel_name
    return (max(0.0, float(total) - END_LINE_S), float(total), channel_name(), SC.SIZE[0] // 2, int(SC.SIZE[1] * 0.9), 2)


def _pays(ep, what, need):
    """The voices' money stop (comicfilm.speak's pays): its own stop, never a film's."""
    from whatifs import comicwrite as CW
    n = need({}) if callable(need) else float(need)
    if not fits(ep, n): raise CW.Held(f"money: {what} costs Rs {n:.0f}; Rs {_spent(ep):.0f} spent; its stop is Rs {stop_inr():.0f}")


def _finish(st, p, now, script, v, wd, out, silent, said, total, made, eye, first, voices):
    """The checks of a scene Short on this file, its row on Specials, the first three for his OK, then Publishing."""
    from whatifs import comicfilm as CF, handback as HB, ladder as LAD, publicdoor as DOOR, scenecut as SC, shorts2 as SH, storyrun as STR, storyshort as ST
    ep = p["ep"]; story = p["story"]; text = "\n".join(u["text"] for u in said)
    shot = os.path.join(wd, "cover.png"); import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{SC.cover_second(silent, v['seconds'], wd):.3f}", "-i", silent, "-frames:v", "1", shot], check=True, timeout=300)
    cov = SC.cover(shot, story["hook"], os.path.join(wd, "cover.jpg"))
    title = SC._fit60(story["title"]) or "A story of its own"
    from whatifs import breakout as BR
    ok_ = BR.open_kind((script.get("lines") or [{}])[0], said[0]["text"] if said else "")
    rec = {"ts": iso(now), "id": ep, "kind": "short", "title": title, "format": STR.FORM, "ask": "", "yt_id": "", "ig": "", "fb": "", "status": "MADE", "views_7d": "", "file": "", "premise": str(story.get("power") or "")[:300], "hook": "story",
           "script": text, "sec": round(total, 2), "slate": f"{ST.MARK}{ep}", "turns": BR.turns_with_open_kind(f"{MARK}={ep}" + _tease_turns(p), ok_),
           "line_map": json.dumps([[round(u["start"], 2), round(u["end"], 2), u["line"], "", False, u["text"][:40]] for u in said], separators=(",", ":"))}
    g = STR.gate(ep, "short", [("story_script", "; ".join(story_faults(story, _films_told())), "a story of its own, written for a phone", "a whole story of its own, never a cut of a film")])
    bad, found = STR.seen({"path": out}, text, ep)
    lost = list(made.get("missed") or []) or CF.missed(out, voices, said)
    size = SC._shape(out); wrong = "; ".join(x for x in (bad, "" if size == f"{SC.SIZE[0]},{SC.SIZE[1]}" else f"its picture is {size or 'not read'}, not upright", first) if x)
    harm = "it is broken or dangerous to show: " + str(eye.get("why") or "") if eye.get("broken") or eye.get("dangerous") else ""
    gf = STR.gate(ep, "short_file", [("story_film", wrong, found, "an upright film of a story's length that moves and does not end in the dark"),
                                      ("story_sound", f"lines {lost} are not heard in the file" if lost else "", "every line is heard", "every spoken line is heard"),
                                      ("own_viewer", harm, "a viewer looked" if eye else "NOT CHECKED: no viewer looked", "a stranger's eye finds nothing broken or dangerous")])
    DOOR.record_stills(ep, "void", {"why": "NOT CHECKED here: the door's paid judge looks at the figures", "judge_looks": True})
    rec.update(SH._keep_master(ep, out, cov, now))
    if not SH._not_checked((g, gf)): rec["checks"] = "pass"
    if not str(rec.get("file") or ""): return {"ok": False, "id": ep, "why": "its file was not kept in Drive: the next job makes it again"}
    SH._put(rec)
    try: LAD.enter(rec, hook_line=said[0]["text"] if said else "")
    except Exception as x: log(f"own Short {ep}: its ladder step was not written ({scrub(x)[:120]})", "WARN", ep)
    about = {"mark": MARK, "power": story.get("power"), "hook": story["hook"], "scenes": len(script["painted"]["shots"]), "kind": story.get("tell_kind") or "", "weak": len(eye.get("weak") or [])}
    held = not gf["ok"]
    if held: rec.update(SH._file_hold(rec, gf, True)); SH._put(rec)
    elif HB.by_hand(rec): rec["status"] = SH.HAND_WAITS; SH._put(rec)
    else:
        sc = {"title": title, "beats": [{"line": u["text"]} for u in said]}
        if not _good(st) and not SH._not_checked((g, gf)):      # job 92: only the very first waits for a look, FIRST_WAIT_H at most; checked and unanswered, his silence posts it
            from whatifs import specials as SP
            store().update("Specials", "id", ep, {"checks": "pass"})
            upd = SP._await_review(out, {"title": title, "format": str(rec.get("format") or "")}, "short", ep, [{"who": "GUIDE", "line": u["text"]} for u in said], checks="pass", wait_h=FIRST_WAIT_H, fid=str(rec.get("file") or "").replace("drive:", "") or None)
            rec.update(dict(upd, checks="pass")); store().update("Specials", "id", ep, rec)
        else: rec.update(SH._hand_over(rec, sc, out, cov, 10**6, now, gates=(g, gf)))      # every later one waits for nobody: the ordinary road of a checked Short
    p["about"] = about
    return _closed(st, p, now, {"ok": not held, "id": ep, "path": out, "status": rec.get("status"), "seconds": rec["sec"], **({"why": "its finished file did not pass: held for him, not posted"} if held else {})}, failed=held)


def _closed(st, p, now, out, failed=False):
    rec = {"ep": p["ep"], "at": iso(now), "lid": ROW, "idea": p.get("idea"), **({"shelf": p["shelf"]} if p.get("shelf") else {}), **({"about": p["about"]} if isinstance(p.get("about"), dict) else {})}
    st["made"].append({**rec, **({"failed": str(out.get("why"))[:120]} if failed else {})}); st["now"] = None; _keep(st, now)
    log(f"own Short {p['ep']}: {out.get('why') or 'made'}", "WARN" if failed else "INFO", p["ep"])
    return out


# ------------------------------------------------------------------ it learns
def learn_rows(now=None):
    """What came of the own Shorts, read by the reader of the scene Shorts (scenecut.learn_rows) under their own mark."""
    from whatifs import scenecut as SC
    return SC.learn_rows(now, kind=KIND, marked=own_of)


def compare(now=None):
    """The own stories beside the scene Shorts: {"own"|"scene": {"n", "views", "stay"}}, the middle of each."""
    import statistics
    from whatifs import scenecut as SC
    def of(rows):
        st = [float(r["watched_pct"]) for r in rows if r.get("watched_pct") not in ("", None)]
        return {"n": len(rows), "views": statistics.median([r["views"] for r in rows]) if rows else 0.0, "stay": statistics.median(st) if st else None}
    return {"own": of(learn_rows(now)), "scene": of(SC.learn_rows(now))}
