"""THE OWN SHORT: an upright painted Short that is a story of its own, written, voiced, painted, moved and checked on the long films' road, never a cut of a film. See docs/CURRENT/SYSTEM.md."""
# Cell OWN_SHORTS_ON (FALSE = nothing of it runs and nothing else changes), OWN_SHORTS_MONTH (so many a month at most). The road of one, each step kept on its state row (tab Stories, kind "ownshort") before the next is paid:
# a topic of the waiting ideas -> one writer call, three whole stories -> one judge call, the one a stranger would send on -> its voices (comicfilm.speak) -> its flowing scenes (flowplan.direct, cut by flowplan.cut)
# -> its upright sheets (flowplan.scene_sheets tall, paintbuy.sheet_ready) -> one painting a scene, every scene moved by the machine (paintalive.phone) -> drawn (paintcut.draw) -> music and hits (comicfilm.sound)
# -> captions, the big words, the file (scenecut) -> the checks of a scene Short, one viewer look, one mend -> its row on Specials, the first three for his OK -> Publishing (shorts2._hand_over, release).
from __future__ import annotations
import calendar, copy, datetime as dt, json, math, os, re

from whatifs.core import S, WORK, iso, log, now_utc, parse_iso, scrub, store

KIND = "ownshort"                       # its one row on tab Stories (id ROW): {"made": [its Shorts], "now": the one in the making}, as scenecut keeps its own
ROW = "own"
MARK = "own_short"                      # a made one's `turns` cell on tab Specials: "own_short=<its id>"; the readers of scene Shorts read it under this mark
SECONDS = (22.0, 40.0)                  # its voices, all of them
SCENES = (5, 8)                         # its flowing scenes
STOP_TIMES = 1.4                        # its own stop: so many times its own price (no cell: never raised)
FIRST_WAIT_H = 48                       # job 92: only the very first own Short waits for a look, so many hours at most; checked and unanswered it goes by the ordinary road. Every later one waits for nobody
HEYGEN = "clip_heygen_768_5s"           # job 92 (1): the mover of cell OWN_SHORTS_MOVER 'heygen' (samplekinds.KINDS), bought through the sellers' door and booked on the Short's own id
CLIPS_COUNTED = 8                       # job 92: an own Short's money is counted for eight clips of five seconds
TRIES = 3                               # so many visits may try one; then it is laid aside
WRITE_STEP, PICK_STEP, LOOK_STEP = "own_story", "own_pick", "own_look"      # the steps' names: the fake replies (fakes.fake_reply "comic_<step>") and tellkind.STEPS know them
WRITE_ROLE, PICK_ROLE = "story_writer", "story_reader"
WRITE_TOKENS, PICK_TOKENS, LOOK_TOKENS = 4000, 600, 600
DIRECT_ASKS = 2                         # the scenes are asked once; one answer that cannot be read is asked once more (comicwrite.ask_read)
LOOK_PICS = 6                           # the viewer looks at so many frames of the finished file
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
         '"lines": [{"who": "narrator or a name", "say": "what is spoken", "seen": "what the picture shows", "place": "where", "hit": "the word the power works on, or empty"}]}]}')
PICK = ("You scroll Shorts at night. Of the stories below, numbered from 0, which one would you send to a friend? Judge only the story as it would play on a phone, the first second above all. "
        'Answer ONLY with this JSON: {"pick": 0, "why": "a few words"}.')
LOOK = ("You see frames of a finished upright Short in their order, and its words. Say where it is weak for a stranger (a picture that does not tell its line, a still moment, words that cover a face) and whether it is "
        'broken or dangerous to show (indecent, hateful, a real person, a picture that is broken). Answer ONLY with this JSON: {"weak": [{"frame": 1, "why": "a few words"}], "broken": false, "dangerous": false, "why": ""}.')


def on():
    """Is the own Short's road on (cell OWN_SHORTS_ON, shipped FALSE)?"""
    try: return bool(S("OWN_SHORTS_ON", bool))
    except Exception: return False


def mover():
    """Job 92 (1): how its scenes are moved (cell OWN_SHORTS_MOVER): 'heygen' = one HeyGen clip a scene through the sellers' door, the month's machine neither asked nor counted;
    'machine' = the month's film machine, as the patch had it. Anything else = 'heygen'."""
    v = str(S("OWN_SHORTS_MOVER") or "").strip().lower()
    return "machine" if v == "machine" else "heygen"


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
def _most(role, system, prompt_letters, tokens):
    from whatifs import comicwrite as CW
    return CW.most(role, system, "x" * int(prompt_letters), tokens)


def price_lines():
    """[(what, rupees)] of one own Short at today's prices and the live cells: the two story calls, the scenes' director, the voices at their most, its upright sheets with their looks (one in five made again)
    and the look at its clips (flowplan.short_inr: three sheets, as a film's Short), the machine (paintalive.SHORT_USD), the viewer's look and its one mend."""
    from whatifs import comicfilm as CF, flowplan as FP, paintalive as PA, paintbuy as PB, paintfilm as PF, paintplan as PP, storyrun as STR
    sheets = 3 * 1.2 * (PB.sheet_inr() + float(STR.look_inr()))
    return [("the writer: three stories", round(_most(WRITE_ROLE, WRITE, 1200, WRITE_TOKENS), 2)),
            ("the judge: the one to send on", round(_most(PICK_ROLE, PICK, 6000, PICK_TOKENS), 2)),
            ("the scenes' director", round(DIRECT_ASKS * PF.ask_usual(PP.SHOTS_STEP), 2)),
            (f"the voices, {SECONDS[1]:g} s at most with their re-takes", round(CF.voice_inr(SECONDS[1], most=True), 2)),
            ("three upright sheets and their looks, one in five again", round(sheets, 2)),
            ("the look at its clips", round(FP.short_inr() - sheets, 2)),
            (f"the machine, {PA.SHORT_USD:g} dollars", round(PA.SHORT_USD * S("USD_INR", float), 2)) if mover() == "machine" else
            (f"{CLIPS_COUNTED} HeyGen clips of five seconds", round(CLIPS_COUNTED * _heygen_usd() * S("USD_INR", float), 2)),
            ("the viewer's look and its one mend", round(2 * float(STR.look_inr()), 2))]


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


class _Purse:
    """The money stop of one own Short's model calls (comicwrite.ask_read and flowplan.direct take it): what is spent + the most this call can cost <= its own stop; no room = comicwrite.Held."""
    keep = 0.0; all_usual = 0.0
    def __init__(self, ep, paper=None):
        self.ep, self.film, self.stop, self.usual, self.top, self.at = ep, paper, stop_inr(), 0.0, 0.0, None
    def spent(self, ep): return _spent(ep)
    def call(self, ask, step, system, prompt, role=None):
        from whatifs import comicwrite as CW
        role = role or WRITE_ROLE; mt = {WRITE_STEP: WRITE_TOKENS, PICK_STEP: PICK_TOKENS}.get(step, WRITE_TOKENS); need = CW.most(role, system, prompt, mt)
        if _spent(self.ep) + need > self.stop: raise CW.Held(f"money: Rs {_spent(self.ep):.0f} spent + Rs {need:.0f} for {step} is over its stop Rs {self.stop:.0f}")
        self.usual += CW.price(role, (CW._in(system, prompt), mt)); self.top += need
        return ask(role, prompt, system=system, max_tokens=mt, episode=self.ep, step=step)


def _films_still_need(now):
    """(rupees, machine dollars) every long film still to come keeps this month, with its first Short and their machine: what an own Short never takes."""
    from whatifs import governor as G, paintalive as PA
    n = G.long_kept(now) if G.long_first() else 0
    return G.long_keep_inr(n) + n * G.film_short_inr(), (n * (PA.FILM_USD + PA.SHORT_USD) if PA.by_machine() and G.long_first() else 0.0)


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
        if month_inr(now) + price_inr() > cell + 1e-9: return False, f"its own line: Rs {month_inr(now):.0f} of Rs {cell:.0f} used this month; one more costs Rs {price_inr():.0f}"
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
    return {"made": d.get("made") or [], "now": d.get("now")}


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
def _topic(now):
    """(row, its json) of the waiting idea the own Shorts have used least: its topic and kind, never the idea itself (it stays the long films')."""
    from whatifs import comicfilm as CF
    used = {}
    for x in state()["made"]: used[x.get("idea")] = used.get(x.get("idea"), 0) + 1
    got = CF.ideas(now)
    return min(got, key=lambda x: used.get(x[0].get("id"), 0)) if got else None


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


def _read_three(told):
    def read(d):
        got = [s for s in d["stories"] if isinstance(s, dict)]
        good = [s for s in got if not story_faults(s, told)]
        if not good: raise ValueError("no story keeps the law: " + "; ".join(f"{k}: {', '.join(story_faults(s, told))}" for k, s in enumerate(got))[:600])
        return good[:3]
    return read


def write(ep, topic, ask=None, now=None):
    """One writer call, three stories; one judge call, the one a stranger would send on. -> the story."""
    from whatifs import comicwrite as CW, tellkind as TK
    paper = {"tell_kind": topic.get("tell_kind") or ""}; purse = _Purse(ep, paper); ask = ask or CW._door
    told = _films_told(); kind = TK.note(paper)
    prompt = f"TOPIC: {topic.get('title')}\n" + (f"{kind}\n" if kind else "") + ("NOT THESE FILMS' STORIES: " + "; ".join(sorted(told))[:800] if told else "")
    three = CW.ask_read(purse, ask, WRITE_STEP, WRITE, prompt, _read_three(told), role=WRITE_ROLE)
    if len(three) == 1: return dict(three[0], tell_kind=paper["tell_kind"])
    shown = "\n".join(f"{k}: " + json.dumps({x: s.get(x) for x in ("title", "hook", "lines")}) for k, s in enumerate(three))
    def pick(d):
        k = int(d["pick"])
        if not 0 <= k < len(three): raise ValueError("no such story")
        return k
    k = CW.ask_read(purse, ask, PICK_STEP, PICK, shown, pick, role=PICK_ROLE)
    return dict(three[k], tell_kind=paper["tell_kind"])


# ------------------------------------------------------------------ job 92: the finished stories on the shelf come first
SHELF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "first")      # 23 finished Short stories of the old stage road, read by no live road
SHELF_FIRST = ("take-back", "repair", "double", "the-reply")      # these first, then the rest by name
SHELF_PUBLIC = ()      # shelf stories already public, left out: nothing in this repository records one as posted; a story whose title stands on a public row of tab Specials is left out too
SHELF_SECONDS = (30.0, 40.0)      # each is retold ONCE, for so many seconds spoken
RETELL = (LAW + "\nRetell the finished story below ONCE as ONE story of 30 to 40 seconds spoken (75 to 100 words), in at most 8 scenes, for today's painted look. "
          "Keep its power, its rule and its ending; leave out every running joke of the old look (its props, its signs, its catchphrases). Answer ONLY with the JSON below, with ONE story in \"stories\".\n"
          + WRITE[WRITE.index('Answer ONLY with this JSON:') + len('Answer ONLY with this JSON: '):])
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


def shelf_next(now=None):
    """The shelf story to retell next, "" = none left: SHELF_FIRST first, then the rest by name; never one used, one already public, or one whose idea a planned long film has."""
    now = now or now_utc()
    try: names = sorted(f[:-5] for f in os.listdir(SHELF) if f.endswith(".json"))
    except OSError: return ""
    used = {x.get("shelf") for x in state()["made"] if x.get("shelf")}
    public = {str(r.get("title") or "").strip().lower() for r in store().rows("Specials") if str(r.get("yt_id") or "").strip() and r.get("status") == "POSTED"}
    planned = _planned_titles(now)
    for n in [x for x in SHELF_FIRST if x in names] + [x for x in names if x not in SHELF_FIRST]:
        if n in used or n in SHELF_PUBLIC: continue
        try: t = shelf_story(n).get("title")
        except Exception: continue
        if str(t or "").strip().lower() in public or any(_same_idea(t, p) for p in planned): continue
        return n
    return ""


def retell(ep, name, ask=None, now=None):
    """ONE writer call: the shelf story `name` retold once, 30 to 40 seconds, at most 8 scenes, in the present painted look. -> the story."""
    from whatifs import comicwrite as CW
    d = shelf_story(name); purse = _Purse(ep, {}); ask = ask or CW._door; told = _films_told()
    old = {"title": d.get("title"), "power": d.get("power"), "rule": d.get("rule"),
           "beats": [{"place": b.get("place"), "lines": [{"who": l.get("who"), "say": l.get("say")} for l in b.get("lines") or [] if isinstance(l, dict)]} for b in d.get("beats") or [] if isinstance(b, dict)]}
    def read(r):
        good = [x for x in _read_three(told)(r) if SHELF_SECONDS[0] <= seconds_of(x) <= SHELF_SECONDS[1]]
        if not good: raise ValueError(f"the retold story is not {SHELF_SECONDS[0]:g} to {SHELF_SECONDS[1]:g} seconds")
        return good[0]
    return dict(CW.ask_read(purse, ask, WRITE_STEP, RETELL, "THE STORY: " + json.dumps(old)[:4000], read, role=WRITE_ROLE), tell_kind="", shelf=name)


def lines_of(story):
    """The story as the films' lines: {"who", "say", "seen", "place", "face"}; the narrator speaks unnamed."""
    out = []
    for l in story["lines"]:
        who = str(l.get("who") or "").strip(); who = "" if who.lower() in ("narrator", "") else who.lower()
        out.append({"who": who, "say": " ".join(str(l["say"]).split()), "seen": str(l.get("seen") or ""), "place": str(l.get("place") or "the place"), **({"hit": str(l["hit"])} if l.get("hit") else {})})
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
    for n, s in enumerate(scenes, 1): s["n"] = n
    return scenes


def _times(clock):
    from whatifs import comicwrite as CW
    T, end = CW.times(clock); a = [0.0] + [t for t, _ in T[1:]]; return [(x, y) for x, y in zip(a, a[1:] + [end])]


def scenes_of(ep, script, v, wd, ask=None):
    """The flowing scenes (flowplan.direct, its orders and its people) of the voices: {"people", "scenes"}."""
    from whatifs import comicfilm as CF, comicwrite as CW, flowplan as FP
    clock = v["clock"]; rows = script["rows"]; T = _times(clock); scenes = cut(rows, T, clock)
    if not SCENES[0] <= len(scenes) <= SCENES[1]: raise CW.Held(f"its voices make {len(scenes)} scenes, {SCENES[0]} to {SCENES[1]}")
    cast = CF.paper_people(script.get("paper"), script.get("lines"), "")
    return FP.direct(rows, T, clock, _Purse(ep, script.get("paper")), ask or CW._door, FP.told(script), None, bool(script["paper"].get("power")), turn=FP.turn_of(ep), cast=cast, scenes=scenes)


def paint(ep, script, wd, st, keep, buy=None, look=None):
    """Its upright sheets, each bought inside its own stop (paintbuy.sheet_ready), each kept at once: {field: {"pic": its file}}."""
    from whatifs import flowplan as FP, paintbuy as PB, sellers as SL
    flow = script["painted"]["flow"]; up = st.setdefault("flow_up", {"fields": {}, "tried": {}})
    cast = FP.cast_sheets(FP.felt(flow["people"], script["rows"], (), script.get("paper")))
    sheets = cast + FP.scene_sheets(flow["scenes"], flow["people"], tall=True, power=flow.get("power_look"))
    first = FP.field(flow["scenes"][0]["n"]); alone = dict(FP.scene_sheets(flow["scenes"][:1], flow["people"], tall=True, power=flow.get("power_look"))[0], id="flow_first"); FP.of_kind(sheets + [alone], script.get("paper"))
    pay = buy or (lambda kind, text, _ep, path, refs=(): SL.buy(kind, text, ep, path, refs=refs))      # booked on its own id
    for sh in sheets + [alone]:      # K96 2: alone = only for the first picture, cut off by its field and with no other view of its scene
        if sh is alone and not (first in up.get("cut", ()) and not {first, first + "_b"} & set(up["fields"])): continue
        if up["tried"].get(sh["id"], 0) >= 2 or all(f["name"] in up["fields"] for f in sh["fields"]): sh["ready"] = sh["id"] in up.get("ready", []); continue
        if not fits(ep, PB.sheet_inr()): log(f"own Short {ep}: no room for the sheet {sh['id']} under its stop", "WARN", ep); break
        up["tried"][sh["id"]] = up["tried"].get(sh["id"], 0) + 1; keep()
        with_ = FP.refs(ep, wd, sh, sheets) if sh.get("flow") != "cast" else []
        rec = PB.sheet_ready(ep, dict(sh, text=FP.order(sh, [c for c, _f in with_]), refs=[("", f) for _c, f in with_]), wd, buy=pay, pays=lambda need: fits(ep, need), look=look, tally=(up, keep))
        if rec.get("ready"):
            sh["ready"] = True; up.setdefault("ready", []).append(sh["id"]); up["tried"][sh["id"]] = 2
            up["fields"].update({f["name"]: os.path.relpath(f["file"], wd).replace(os.sep, "/") for f in rec.get("fields") or [] if f.get("ok")}); up.setdefault("cut", []).extend(rec.get("cut") or ()); keep()
        else: log(f"own Short {ep}: its sheet {sh['id']} is not usable: {rec.get('fault')}", "WARN", ep)
    script["painted"]["sheets"] = sheets
    return {k: {"pic": v} for k, v in up["fields"].items()}


def plans(script, wd):
    """One upright view a scene, from its own painting (flowplan.shots), the camera at rest: the clip carries it."""
    from whatifs import flowplan as FP, paintshot as PS
    painted = script["painted"]; shots = FP.shots(painted["flow"], painted["fields"]); out = []
    for k, s in enumerate(shots):
        pic = painted["fields"][s["layers"][0]["place"]]["pic"]
        Q = PS.film([PS.place(pic)], secs=s["secs"], camera={"push": [1, 1]}, w=1080, h=1920, fps=30); Q["layers"][0]["shift"] = [0, FP._lower(os.path.join(wd, pic))]
        FP.marked(Q, s); Q["at"] = k; out.append(Q)
    painted["shots"], painted["plans"] = shots, copy.deepcopy(out)
    return out


# ------------------------------------------------------------------ the finished file
def said_of(v):
    """The spoken lines on the Short's clock, as scenecut.captions reads them."""
    return [{"line": u["line"], "who": u.get("who") or "", "text": " ".join(w["w"] for w in u["words"] if w["w"]), "start": u["words"][0]["s"], "end": u["words"][-1]["e"], "words": u["words"]}
            for u in v["units"] if any(w["w"] for w in u.get("words") or [])]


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
        d = (ask or M.ask_vision)(LOOK, "THE WORDS: " + " / ".join(u["text"] for u in said), pics, episode=ep)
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
        shelf = shelf_next(now)      # job 92: the finished stories on the shelf before a writer is paid for new ones
        topic = None if shelf else _topic(now)
        if not shelf and not topic: return {"ok": False, "skipped": "no waiting idea"}
        p = st["now"] = {"ep": f"OS{now:%Y%m%d%H%M%S}", "idea": "" if shelf else topic[0].get("id"), "topic": {"title": shelf_story(shelf).get("title"), "tell_kind": ""} if shelf else {k: topic[1].get(k) for k in ("title", "tell_kind")},
                         "tries": 0, "since": iso(now), **({"shelf": shelf} if shelf else {})}; _keep(st, now)
    if p["tries"] >= TRIES: return _closed(st, p, now, {"ok": False, "id": p["ep"], "why": f"{TRIES} tries did not finish it"}, failed=True)
    p["tries"] += 1; _keep(st, now)
    try: return _make(st, p, now, ask, take, buy, look, vision)
    except Exception as e:
        from whatifs import comicwrite as CW
        log(f"own Short {p['ep']}: {type(e).__name__}: {scrub(e)[:200]}", "WARN", p["ep"])
        if isinstance(e, CW.Held) and str(e).startswith("money"): return _closed(st, p, now, {"ok": False, "id": p["ep"], "why": scrub(e)[:200]}, failed=True)
        return {"ok": False, "id": p["ep"], "why": scrub(e)[:200]}


def _make(st, p, now, ask, take, buy, look, vision):
    import shutil
    from whatifs import comicfilm as CF, paintalive as PA, paintcut as PC, scenecut as SC, setfilm as SF
    ep = p["ep"]; wd = os.path.join(WORK, "ownshort", ep); os.makedirs(wd, exist_ok=True); keep = lambda: _keep(st, now)
    if not p.get("story"): p["story"] = retell(ep, p["shelf"], ask, now) if p.get("shelf") else write(ep, p["topic"], ask, now); keep()
    story = p["story"]; lines = lines_of(story)
    paper = {"tell_kind": story.get("tell_kind") or "", "title": story["title"], "power": story.get("power"), "people": [{"name": x.get("name"), "called": x.get("called"), "sex": x.get("sex")} for x in story.get("people") or [] if isinstance(x, dict)]}
    script = {"drawer": "paint", "paper": paper, "plan": {"title": story["title"], "palette": "night" if paper["tell_kind"] in ("MYSTERY", "UNCANNY") else "warm"}, "lines": lines, "rows": rows_of(lines), "painted": {}}
    film = {"id": ep, "title": story["title"], "flags": {}, "step": "own"}
    v = CF.speak(film, lines, wd, people=paper["people"], now=now, paper=paper, pays=lambda _p, what, need, _after: _pays(ep, what, need))      # one voice in one take a speaker, the road of the films
    if not SECONDS[0] - 2 <= v["seconds"] <= SECONDS[1] + 2: raise RuntimeError(f"its voices are {v['seconds']:.1f} s")
    painted = script["painted"]
    painted["flow"] = p.get("flow") or scenes_of(ep, script, v, wd, ask); p["flow"] = painted["flow"]; keep()
    painted["fields"] = paint(ep, script, wd, p, keep, buy, look)
    ups = plans(script, wd)
    if len(ups) < SCENES[0]: raise RuntimeError(f"{len(ups)} scenes have their painting")
    if any(not os.path.isfile(os.path.join(wd, u["layers"][0]["pic"])) for u in ups): raise RuntimeError("a painting is not there")
    one = p.setdefault("move", {}); one.update(ep=ep, tries=p["tries"]); fit = lambda inr: fits(ep, inr)      # job 104 (1): the move's state lives on the paper, so a later visit never buys a clip again
    plain = copy.deepcopy(ups); move = PA.phone if mover() == "machine" else heygen_move      # job 92 (1): HeyGen asks no machine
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
    ass = SC.captions(said, os.path.join(wd, "captions.ass"), small=[end_line(total)])      # job 92 (4): its own whole ending, then one line on screen for the channel
    out = SC.join(silent, made["path"], ass, os.path.join(wd, f"{ep}.mp4"), total, hook_png=png, back=True)
    eye = viewer(ep, out, said, total, wd, vision)
    if eye.get("weak") and not p.get("mended"):      # ONE mend of the weak place, nothing bought: words over a face are taken off it; any other weakness goes on its record and stops nothing
        p["mended"] = True; keep(); weak = " ".join(str(w.get("why") or "") for w in eye["weak"] if isinstance(w, dict))
        log(f"own Short {ep}: the viewer found it weak ({scrub(weak)[:160]}): it is mended once", "INFO", ep)
        if COVERS_FACE.search(weak): out = SC.join(silent, made["path"], ass, os.path.join(wd, f"{ep}.mp4"), total, hook_png=None, back=True); p["mend"] = "the big words are taken off"
        else: p["mend"] = "noted: " + weak[:120]
        keep()
    shutil.rmtree(os.path.join(wd, "paint_frames"), ignore_errors=True)
    return _finish(st, p, now, script, v, wd, out, silent, said, total, made, eye, first)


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


def _finish(st, p, now, script, v, wd, out, silent, said, total, made, eye, first):
    """The checks of a scene Short on this file, its row on Specials, the first three for his OK, then Publishing."""
    from whatifs import comicfilm as CF, handback as HB, ladder as LAD, publicdoor as DOOR, scenecut as SC, shorts2 as SH, storyrun as STR, storyshort as ST
    ep = p["ep"]; story = p["story"]; text = "\n".join(u["text"] for u in said)
    shot = os.path.join(wd, "cover.png"); import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{SC.cover_second(silent, total, wd):.3f}", "-i", silent, "-frames:v", "1", shot], check=True, timeout=300)
    cov = SC.cover(shot, story["hook"], os.path.join(wd, "cover.jpg"))
    title = SC._fit60(story["title"]) or "A story of its own"
    rec = {"ts": iso(now), "id": ep, "kind": "short", "title": title, "format": STR.FORM, "ask": "", "yt_id": "", "ig": "", "fb": "", "status": "MADE", "views_7d": "", "file": "", "premise": str(story.get("power") or "")[:300], "hook": "story",
           "script": text, "sec": round(total, 2), "slate": f"{ST.MARK}{ep}", "turns": f"{MARK}={ep}",
           "line_map": json.dumps([[round(u["start"], 2), round(u["end"], 2), u["line"], "", False, u["text"][:40]] for u in said], separators=(",", ":"))}
    g = STR.gate(ep, "short", [("story_script", "; ".join(story_faults(story, _films_told())), "a story of its own, written for a phone", "a whole story of its own, never a cut of a film")])
    bad, found = STR.seen({"path": out}, text, ep)
    lost = list(made.get("missed") or []) or CF.missed(out, os.path.join(wd, "voice.wav"), said)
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
