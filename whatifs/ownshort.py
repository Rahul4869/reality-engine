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
FIRST_OK = 3                            # so many wait for his OK before any goes out by itself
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
            (f"the machine, {PA.SHORT_USD:g} dollars", round(PA.SHORT_USD * S("USD_INR", float), 2)),
            ("the viewer's look and its one mend", round(2 * float(STR.look_inr()), 2))]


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
        if room < price_inr(): return False, f"Rs {room:.0f} left after the films to come, their first Shorts and the reserve; an own Short costs Rs {price_inr():.0f}"
        if PA.by_machine() and G.long_first() and PA.month_usd_left()[1] - usd < PA.SHORT_USD - 1e-9: return False, "the month's machine is the films' and their first Shorts'"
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
    sheets = cast + FP.scene_sheets(flow["scenes"], flow["people"], tall=True, power=flow.get("power_look")); FP.of_kind(sheets, script.get("paper"))
    pay = buy or (lambda kind, text, _ep, path, refs=(): SL.buy(kind, text, ep, path, refs=refs))      # booked on its own id
    for sh in sheets:
        if up["tried"].get(sh["id"], 0) >= 2 or all(f["name"] in up["fields"] for f in sh["fields"]): sh["ready"] = sh["id"] in up.get("ready", []); continue
        if not fits(ep, PB.sheet_inr()): log(f"own Short {ep}: no room for the sheet {sh['id']} under its stop", "WARN", ep); break
        up["tried"][sh["id"]] = up["tried"].get(sh["id"], 0) + 1; keep()
        with_ = FP.refs(ep, wd, sh, sheets) if sh.get("flow") != "cast" else []
        rec = PB.sheet_ready(ep, dict(sh, text=FP.order(sh, [c for c, _f in with_]), refs=[("", f) for _c, f in with_]), wd, buy=pay, pays=lambda need: fits(ep, need), look=look, tally=(up, keep))
        if rec.get("ready"):
            sh["ready"] = True; up.setdefault("ready", []).append(sh["id"]); up["tried"][sh["id"]] = 2
            up["fields"].update({f["name"]: os.path.relpath(f["file"], wd).replace(os.sep, "/") for f in rec.get("fields") or [] if f.get("ok")}); keep()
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
    if why: return {"ok": False, "skipped": why}
    st = state(); p = st["now"]
    if not p:
        ok, why = may_begin(now)
        if not ok: log(f"own Short: none is begun: {why}", "INFO"); return {"ok": False, "skipped": "no room", "why": why}
        topic = _topic(now)
        if not topic: return {"ok": False, "skipped": "no waiting idea"}
        p = st["now"] = {"ep": f"OS{now:%Y%m%d%H%M%S}", "idea": topic[0].get("id"), "topic": {k: topic[1].get(k) for k in ("title", "tell_kind")}, "tries": 0, "since": iso(now)}; _keep(st, now)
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
    if not p.get("story"): p["story"] = write(ep, p["topic"], ask, now); keep()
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
    one = {"ep": ep, "tries": p["tries"]}; fit = lambda inr: fits(ep, inr)
    plain = copy.deepcopy(ups); moved = PA.phone(one, ups, script, wd, keep, fit, take=take)
    if moved < 1.0:      # every scene moves: what stands is asked once more, then it waits
        more = copy.deepcopy(plain); got = PA.phone(one, more, script, wd, keep, fit, take=take, again=True)
        if got >= moved: ups, moved = more, got
    if moved < 1.0: return {"ok": False, "id": ep, "waits": f"only {moved:.0%} of it moves"}
    silent = os.path.join(wd, "silent.mp4"); PC.draw(ups, wd, wd, silent)
    first = first_faults(silent, script)
    made = CF.sound(film, script, v, wd)      # music and hits as the film road lays them; every word heard
    said = said_of(v); total = v["seconds"]
    hook = story["hook"]; png = os.path.join(wd, "hook.png"); SC.hook_overlay(hook, png)
    ass = SC.captions(said, os.path.join(wd, "captions.ass"))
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
        rec.update(SH._hand_over(rec, {"title": title, "beats": [{"line": u["text"]} for u in said]}, out, cov, len(_good(st)) if len(_good(st)) >= FIRST_OK else 0, now, gates=(g, gf)))      # the first three wait for his OK (SHORTS_REVIEW_FIRST_N's road)
    p["about"] = about
    return _closed(st, p, now, {"ok": not held, "id": ep, "path": out, "status": rec.get("status"), "seconds": rec["sec"], **({"why": "its finished file did not pass: held for him, not posted"} if held else {})}, failed=held)


def _closed(st, p, now, out, failed=False):
    rec = {"ep": p["ep"], "at": iso(now), "lid": ROW, "idea": p.get("idea"), **({"about": p["about"]} if isinstance(p.get("about"), dict) else {})}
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
