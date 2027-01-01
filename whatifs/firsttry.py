"""The long film's first-try book: one row a finished or given-up film, the steps right at their first go, what was made again and what its second goes cost. See docs/CURRENT/SYSTEM.md."""
import datetime as dt
import json
import re

from whatifs import core as C, setfilm as SF, setplan as SPL, storyshort as ST
from whatifs.core import S, log, now_utc, parse_iso, scrub

KIND = "firsttry"
TAB = ST.TAB


def on():
    try: return S("FIRST_TRY_ON", bool)
    except Exception: return True


def _id(fid): return f"{fid}|{KIND}"


def rows():
    out = []
    for r in ST.rows(KIND):
        try: d = json.loads(r.get("json") or "{}")
        except (TypeError, ValueError): continue
        if isinstance(d, dict): out.append((r, d))
    return out


def _started(p):
    return bool(p.get("begun") or p.get("written") or p.get("seconds") or int(p.get("jobs") or 0) > 0)


def _sheets(fid, p):
    ids = set()
    for k in ("sheet_ids", "painted_sheets"):
        v = p.get(k)
        if isinstance(v, dict): ids.update(str(x) for x in v)
        elif isinstance(v, (list, tuple, set)): ids.update(str(x) for x in v if str(x).strip())
    for r in ST.rows("setmade"):
        if not str(r.get("id") or "").startswith(fid + "|paint-"): continue
        try: note = json.loads(r.get("json") or "{}")
        except (TypeError, ValueError): note = {}
        sid = str((note or {}).get("sheet") or str(r.get("id")).split("|paint-", 1)[1])
        if sid: ids.add(sid)
    return ids


def _sheet_again(fid):
    pre = fid + "|"
    out = []
    for r in ST.rows("sheetagain"):
        if not str(r.get("id") or "").startswith(pre): continue
        try: d = json.loads(r.get("json") or "{}")
        except (TypeError, ValueError): d = {}
        if not isinstance(d, dict): d = {}
        out.append((r, d))
    return out


def _money(row):
    for k in ("inr", "cost_inr"):
        try:
            v = float(row.get(k) or 0)
            if v: return v
        except (TypeError, ValueError): pass
    try: return float(row.get("usd") or 0) * float(S("USD_INR", float))
    except (TypeError, ValueError): return 0.0


def _how(fid, p):
    if str((p or {}).get("short_id") or "").strip(): return str(p["short_id"])
    for r in ST.rows("comicfilm"):
        if str(r.get("id") or "") == fid: return str(r.get("short_id") or "")
    return ""


def _reached(p, fid, how):
    steps = ("script", "voice", "scenes", "sound", "check", "thumbnail")
    if how.startswith("made:"): return set(steps), set()
    if how.startswith(("refused:", "broken:")) or "its script" in how: return {"script"}, {"script"}
    step = str((p or {}).get("step") or ""); v = (p or {}).get("verdict")
    status = str(v[0]) if isinstance(v, (list, tuple)) and v else ""
    if not how and not (step in ("script", "writing", "voice", "pictures", "scenes", "sound") or (step in ("check", "door") and status and status != "pass")):
        return set(steps), set()
    rows = set()
    try: rows = set(SF._rows(p))
    except Exception: pass
    reached = {"script"}
    if any(k == "voice" or k.startswith("voice") for k in rows) or (p or {}).get("seconds") is not None or step in ("pictures", "scenes", "sound", "check", "door") or v is not None or rows & {"film", "covers", "rec"}:
        reached.add("voice")
    if step == "voice": reached.add("voice")
    if "film" in rows or step in ("sound", "check", "door") or (p or {}).get("filmed") is not None or v is not None or rows & {"covers", "rec"}:
        reached.update(("scenes", "sound"))
    elif step == "scenes": reached.add("scenes")
    elif step == "sound": reached.update(("scenes", "sound"))
    if v is not None or step in ("check", "door") or rows & {"covers", "rec"}: reached.add("check")
    if rows & {"covers", "rec"} or step == "door" or (p or {}).get("mastered") is not None: reached.add("thumbnail")
    failed = set()
    if step in ("script", "writing") or "its script" in how: failed.add("script")
    elif step in ("voice", "scenes", "sound") and step in reached: failed.add(step)
    elif step == "check" and status != "pass": failed.add("check")
    elif step == "door" and how: failed.add("check")
    return reached, failed


def count(p):
    fid = str(p.get("id") or "")
    how = _how(fid, p); reached, failed = _reached(p, fid, how)
    sheets = _sheets(fid, p)
    retried = set()
    reasons = {}; money = 0.0
    for r, d in _sheet_again(fid):
        sid = str(r.get("id") or "")[len(fid) + 1:]
        if sid and sid not in retried:
            retried.add(sid); money += _money(d)
    sheets |= retried
    step = str((p or {}).get("step") or "")
    if not how or how.startswith("made:"): pass
    elif "voice" not in reached or step in ("script", "writing", "voice") or "its script" in how: sheets = set(); retried = set(); money = 0.0
    if retried: reasons["picture"] = len(retried)
    def mark(key, reason):
        nonlocal money
        if p.get(key): reasons[reason] = reasons.get(reason, 0) + 1
    mark("script_again", "script")
    if p.get("mends") or p.get("written_again"): reasons["script"] = reasons.get("script", 0) + 1
    mark("voice_again", "voice")
    mark("sound_again", "sound")
    try:
        if float(p.get("under") or 0) > 0 and "sound" not in reasons: reasons["sound"] = 1
    except (TypeError, ValueError): pass
    try:
        if int(p.get("rounds") or 0) > 0 or int(p.get("cover_tried") or 0) > 0: reasons["check"] = 1      # a no whose bad seconds were covered (K82) took no mend round, and was no first try
    except (TypeError, ValueError): pass
    try:
        if int(p.get("again") or 0) > 0 or int(p.get("viewer_rounds") or 0) > 0 or p.get("misfit_redrawn"): reasons["scenes"] = 1
    except (TypeError, ValueError): pass
    if p.get("cover_draws_failed") or p.get("cover_again") or p.get("covers_redrawn"): reasons["thumbnail"] = 1
    for k in ("script_again_inr", "voice_again_inr", "sound_again_inr", "check_again_inr", "scenes_again_inr", "thumbnail_again_inr"):
        try: money += float(p.get(k) or 0)
        except (TypeError, ValueError): pass
    try: money += float(p.get("first_try_money") or 0)
    except (TypeError, ValueError): pass
    total = len(reached) + len(sheets)
    made = sum(int(v or 0) for v in reasons.values())
    missing = sum(1 for k in failed if int(reasons.get(k) or 0) <= 0)
    return {"right": max(0, total - made - missing), "total": total, "again": made, "reasons": dict(sorted(reasons.items())), "money_inr": round(money, 2), "sheets": len(sheets)}


def _word(k, n):
    names = {"picture": ("picture sheet", "picture sheets"), "script": ("script", "scripts"), "voice": ("voice", "voices"),
             "scenes": ("scene pass", "scene passes"), "sound": ("sound", "sounds"), "check": ("check", "checks"), "thumbnail": ("thumbnail", "thumbnails")}
    one, many = names.get(k, (k, k + "s"))
    return f"{n} {one if n == 1 else many}"


def row_line(d):
    try: right, total, reasons, money = int(d.get("right") or 0), int(d.get("total") or 0), dict(d.get("reasons") or {}), float(d.get("money_inr") or 0)
    except (TypeError, ValueError): return ""
    if total <= 0: return ""
    text = f"Right at the first try: {right} of {total} steps."
    items = [k for k, v in sorted(reasons.items(), key=lambda x: (-int(x[1] or 0), x[0])) if int(v or 0) > 0]
    if items:
        text += " Made again: " + ", ".join(_word(k, int(reasons[k])) for k in items)
        rs = round(money)
        if rs: text += f", Rs {rs:.0f}"
        text += "."
    return text


def record(p, now=None, ended=False):
    if ended or (p or {}).get("closed"): tally(str((p or {}).get("id") or ""), now)      # K83: the painter's count, whatever the first-try line is set to
    if not on(): return None
    fid = str((p or {}).get("id") or "")
    if not fid or not _started(p) or (not ended and not p.get("closed")): return None
    rid = _id(fid)
    old = next((d for r, d in rows() if r.get("id") == rid), None)
    if old is not None: return old
    d = dict(count(p), id=fid)
    if S("FIRST_GO_ON", bool):
        ran = LONG if _how(fid, p).startswith("made:") else LONG[:4]      # a film given up on its way: the stages of its paper, and any that failed
        got = pieces(fid, ran); d["stages"] = got["stages"]; note_film(fid, p.get("title"), got, now)
    SPL._row(KIND, rid, now, title=str(p.get("title") or "")[:200], note=row_line(d), short_id="", json=SPL._js(d))
    return d


def line(now=None):
    since = (now or now_utc()) - dt.timedelta(days=30)
    got = [d for r, d in rows() if (parse_iso(r.get("ts")) or since) > since and d.get("total")]
    return row_line(max(got, key=lambda d: str(d.get("id") or ""))) if got else ""


def lessons(limit=10):
    got = [d for _r, d in rows()][-int(limit):]
    counts, films = {}, {}
    for d in got:
        for k, n in (d.get("reasons") or {}).items():
            if int(n or 0) <= 0: continue
            counts[k] = counts.get(k, 0) + int(n or 0)
            films.setdefault(k, set()).add(str(d.get("id") or ""))
    top = [(k, n) for k, n in sorted(counts.items(), key=lambda x: (-x[1], x[0])) if len(films.get(k) or ()) >= 2][:2]
    if not top: return ""
    return "What earlier long films made again most often: " + ", ".join(_word(k, n) for k, n in top) + "."


# ------------------------------------------------------------------ Q1 (29 Dec 2026): good at the first try
# A gate that refuses a maker's work says so here: one row on the lesson book (tab Lessons, applies_to "maker:<who>"). That maker reads it at its next film (taught), the film's record says a line a stage
# (pieces), and the evening message hears of a film only when it was bad (evening).
TRY = "first-try"
LONG = ("idea", "spine", "telling", "paper", "voice", "sheets", "shots", "sound", "title", "cover", "captions", "join")      # "phone", "posting", "answers", "results" stand only where they failed
SHORT = ("writer", "director", "voice", "painter", "sound", "title", "cover", "captions", "join")
MAKER_OF_STEP = {"spine": "spine", "mend": "spine", "telling": "telling", "telling_mend": "telling", "openings": "telling", "words": "paper", "look": "paper", "weak": "paper", "bored": "paper", "laws": "paper", "retell_mend": "paper",
                 "retell_mend2": "paper", "chapters": "paper", "shots": "shots", "reshoot": "shots", "rooms": "shots", "paint_shots": "shots", "paint_sheets": "sheets", "own_story": "writer"}      # the writer's steps that MAKE; its readers and judges are gates, not makers
ALSO_READS = {"writer": ("painter", "voice"), "telling": ("voice",), "paper": ("voice",), "idea": ("title",)}      # an image model or a voice keeps no lesson: who writes its pictures or its words reads it; the ideas bring the titles
SHORT_ID = re.compile(r"(?:SH|BRK|PSH|OS)[A-Z]*\d")      # K96: how a Short's id begins. A voice's lesson goes back to the writer of that kind of film: a Short's to "writer", a long film's to "telling" and "paper", never crosswise
SMALL = ("hook", "answers", "thumbnail", "cover", "title", "composer")      # a short order takes one short lesson only
BAD_SHARE, FRESH_DAYS = 0.8, 4
SEE = "SEE TO IT IN EVERY FIELD:"      # K83: the line a painter's order carries; paintbuy.order_key leaves it out, so that a lesson never makes a painted sheet another order
# K83: one tested sentence for each refusal, saying what IS to be: (words of the fault it stands for, the sentence)
SAY = {
    "music": (("voice", "Instruments alone carry this piece from its first second to its last."), ("silent", "The music is clearly heard from its first second to its last."), ("cut off", "The piece plays for its whole ordered length and comes to rest on a soft last note.")),
    "composer": (("", "The answer is the JSON alone, whole: the moments, the instruments and the stretches from the first second to the last."),),
    "voice": (("word|swallowed|nobody wrote", "Every sentence is made of plain everyday words that are easy to say aloud."), ("feeling|machine", "Every sentence carries one plain feeling, said the way a person says it to a friend.")),
    "sound": (("not in the list", "Every hit is named by one of the SOUND NAMES, spelled as it stands there."), ("outside its shot", "Every hit stands at a second between its own shot's t0 and t1.")),
    "title": (("begin 'What If'", 'The title begins with the words "What If".'), ("speak to YOU", "The title speaks to you, with the word You or Your."), ("characters", "The title is short: at most 60 characters."), ("vague word", "The title names one thing a viewer can picture, and what that thing does or demands."),
              ("its cover", "The title and the words on the cover are different words."), ("film we have made", "The title is new among our films."), ("no twice", "The title says what happens, in positive words."), ("sermons", "The title sounds like an adventure that happens to you.")),
    "captions": (("", "Captions carry the words exactly as the script writes them."),),
}


def sentence(maker, fault):
    """The tested sentence for this fault, "" = none: what costs nothing to see to teaches nobody."""
    return next((s for words, s in SAY.get(maker, ()) if re.search(words, str(fault or ""), re.I)), "")


def learn(maker, fault, fid="", how="second"):
    """refused() in the tested sentence, never in the fault's own words."""
    if said := sentence(maker, fault): refused(maker, said, fid, how)
_FILM = []

class of_film:
    """with firsttry.of_film(fid): the refusals inside are this film's, whatever id its calls are booked on (a paper written ahead on the free credit)."""
    def __init__(self, fid): self.fid = str(fid or "")
    def __enter__(self): _FILM.append(self.fid); return self
    def __exit__(self, *a): _FILM.pop(); return False

def _plain(why):
    """The reason without the words of the film it was found in."""
    return " ".join(re.sub(r"(?<![A-Za-z])'[^']{0,300}'(?![A-Za-z])", "'...'", str(why or "")).split())

def film_of(purse):
    """The film a step's purse pays for: its own ep, or that of the purse it wraps."""
    return getattr(purse, "ep", None) or getattr(getattr(purse, "p", None), "ep", "")

# ------------------------------------------------------------------ K83: painted sheets: counted kinds in place of copied words
_PART = r"(?:face|head|hand|finger|arm|leg|eye|mouth)s?"
_WORN = r"(?:cloth\w*|coat|jacket|shirt|dress|hat|outfit|uniform|boots|scarf|trousers)"
_NUM = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|\d+)"
# K96: clothes are told apart from people. A garment that only says WHO is meant ("the man in the red jacket is missing") is taken out first; then these words, where the garment itself is at fault, go before the table.
_ADJ = r"(?:(?!(?:with|of|on|at|by|near|beside|behind|and|from|to)\b)[\w-]+ )"      # a word between "the" and the garment: never one that leads to another thing
_NAMED_BY = r"\b({who}) (?:in|with) (?:the|a|an|his|her|their) (?:(?!(?:wrong|different)\b){adj}){{0,3}}{worn}\b(?= (?:is|are|was|were|does|has|have)\b)"
_GARMENT = (r"\b(?:not|nowhere) (?:seen |shown |dressed )?(?:in|wearing|wears?) (?:(?:his|her|its|their|the|a|an) )?{adj}{{0,3}}{worn}\b"
            r"|\b(?:wears?|wearing|in) (?:a |an |the )?(?:wrong|different|other|another) {adj}{{0,2}}{worn}\b|\bmissing (?:his|her|their) {adj}{{0,2}}{worn}\b"
            r"|\b{worn}\b (?:is |are |was |were |has |have )?(?:gone\b|missing\b|not (?:there|worn|the same)\b|turned\b|vanish\w*|disappear\w*)")
# the closed table, first match wins: (the kind as the book holds it, the words of a fault that are of this kind ({who} = a person), the one finished sentence that says what IS to be seen)
KINDS = (
    ("somebody is missing", r"\b{who}\b[^.;:]{{0,40}}\b(?:missing|absent|not (?:there|present|in (?:it|the|this|its)))\b|\bmissing {who}\b|\bnamed beings\b[^.;]*\bmissing|\bnobody in\b|\bno figure\b",
     "Everybody a field names stands in that field, whole and clear to see."),
    ("taken for somebody else", r"somebody else|wrong person|not itself|not the same|do not show the same|\bstranger\b|looks? like another",
     "Each person has exactly their own head, hair, face, clothes and colours, and is told apart at a glance."),
    ("face or hand plainly broken", r"\b{part}\b[^.;]{{0,40}}\b(?:broken|melt\w*|torn|deformed|mangled|belongs to nobody)\b|\b(?:broken|melt\w*|torn|extra|six|deformed)\b[^.;]{{0,20}}\b{part}\b|two mouths|cuts (?:through )?a head|face is seen from the side",
     "Every face is whole with both eyes clear, and every hand is a whole hand, plain against what is behind it."),
    ("the number is wrong", r"\b{num}\b[^.;:()]{{0,40}}\b(?:instead of|rather than|where(?: there (?:should|must) be)?|not)(?: only| just)? {num}\b|\bonly {num} of (?:the )?{num}\b|\bwrong (?:number|count)\b|\btoo few\b|\btwice\b|\b(?:two (?:copies of |of )?|(?:a )?second ){name}s?\b",
     "Each field shows exactly as many people and things as its words count, and each of them once."),
    ("the told deed is not seen", r"does not show (?:its deed|the deed|what)|deed (?:is )?not (?:seen|shown|done|as told)|not understood|cannot tell what happens",
     "The deed of each field fills the picture and is read at one look: who does it, to whom and with what."),
    ("looks made for children", r"made for children|childish",
     "The film is painted for grown-ups: grown bodies, strong true faces, deep light and shadow."),
    ("something came in that was not told", r"not (?:told|named|ordered|asked for)\b|from nowhere|\b(?:extra|additional|unnamed|uninvited|unknown) (?:[\w-]+ ){{0,2}}{who}\b|\b{who} too many\b|\btoo many {who}\b|\bextra (?:animal|thing|object|garment)",
     "Each field holds exactly the people, things and garments its words name, in its own place."),
    ("the clothes are wrong", r"\b{worn}\b[^.;]{{0,40}}\b(?:wrong|different|changed|instead|vanish\w*|disappear\w*)|\b(?:wrong|different|other)\b[^.;]{{0,20}}\b{worn}\b|suddenly bare",
     "Everybody wears exactly the clothes written for them, each piece in its own colour, the same in every field."),
)
KIND_NAMES = tuple(k for k, _w, _s in KINDS)
NO_KIND = "another fault of a painted sheet"      # a refusal of none of the kinds: counted under this one word; its own words can hold a story's names and are kept nowhere
TWICE_UNDER, LAST_SHEETS, IN_PCT, OUT_PCT, MOST_SAID = 20, 100, 15, 5, 3


def kind_of(why, names=()):
    """The kind of one refusal of a painted sheet, "" = none (then it is only counted: NO_KIND). names = the people of that sheet."""
    own = [re.escape(str(n)) for n in names if str(n).strip()]
    who = "(?:" + "|".join(["somebody", "someone", "person", "people", "beings?", "figures?", "characters?", "man", "men", "woman", "women", "boy", "girl", "child", *own]) + ")"
    said = re.sub(_NAMED_BY.format(who=who, worn=_WORN, adj=_ADJ), r"\1", str(why or ""), flags=re.I)
    if re.search(_GARMENT.format(worn=_WORN, adj=_ADJ), said, re.I): return "the clothes are wrong"
    return next((k for k, words, _s in KINDS if re.search(words.format(who=who, part=_PART, worn=_WORN, num=_NUM, name="(?:" + "|".join(own or ["(?!)"]) + ")"), said, re.I)), "")


def _json(r):
    try: d = json.loads(r.get("json") or "{}")
    except (TypeError, ValueError): return {}
    return d if isinstance(d, dict) else {}


def sheet(fid, sid, faults, how="second", names=(), kinded_only=False):
    """One painted sheet was looked at; faults = what was refused of it ([] = good). A fault of a kind is kept as the kind's name and nothing else. kinded_only: a viewer's own words, which hold the story's,
    are kept as their kind or not at all. Never raises."""
    try:
        if not S("FIRST_GO_ON", bool): return
        got = [(kind_of(w, names), w) for w in faults]
        if kinded_only and not any(k for k, _w in got): return
        for k, _why in got:
            if k or not kinded_only: refused("sheets", k or NO_KIND, fid, how)
        rid = f"{fid}|{sid}|sheetkind"; old = next((_json(r) for r in ST.rows("sheetkind") if r.get("id") == rid), {})
        kinds = sorted({*old.get("kinds", []), *(k for k, _w in got if k)}); bad = bool(old.get("bad") or got)
        SPL._row("sheetkind", rid, None, json=SPL._js({"kinds": kinds, "bad": bad}))
    except Exception as e: log(f"a painted sheet was not counted ({scrub(e)[:100]})", "WARN")


def tally(fid, now=None):
    """After a film one row: sheets painted, good at once, how many of each kind."""
    try:
        rid = f"{fid}|sheetkinds"
        if not fid or not S("FIRST_GO_ON", bool) or any(r.get("id") == rid for r in ST.rows("sheetkinds")): return
        got = [_json(r) for r in ST.rows("sheetkind") if str(r.get("id") or "").startswith(f"{fid}|")]
        if not got: return
        sheets = [d.get("kinds") or [] for d in got]
        d = {"painted": len(got), "good": sum(not x.get("bad") for x in got), "kinds": {k: n for k in KIND_NAMES if (n := sum(k in s for s in sheets))}, "sheets": sheets}
        SPL._row("sheetkinds", rid, now, note=f"{d['painted']} sheets painted, {d['good']} good at once", json=SPL._js(d))
    except Exception as e: log(f"the painted sheets of {fid} were not counted ({scrub(e)[:100]})", "WARN")


def active():
    """The kinds whose sentence stands in the next film's first order, the most seen first: 15 or more of the last 100 sheets puts one in, under 5 of 100 takes it out again; while fewer than 20 sheets are
    counted, a kind seen twice in one film counts."""
    counted, on_ = [], set()
    for r in ST.rows("sheetkinds"):
        film = [s for s in _json(r).get("sheets") or [] if isinstance(s, list)]; counted += film; last = counted[-LAST_SHEETS:]
        for k in KIND_NAMES:
            if len(counted) < TWICE_UNDER:
                if sum(k in s for s in film) >= 2: on_.add(k)
            elif (n := sum(k in s for s in last)) * 100 >= IN_PCT * len(last): on_.add(k)
            elif n * 100 < OUT_PCT * len(last): on_.discard(k)
    last = counted[-LAST_SHEETS:]
    return sorted(on_, key=lambda k: (-sum(k in s for s in last), KIND_NAMES.index(k)))


def _painter():
    """What a painter's order carries: the sentences of the kinds that stand, three at most; never the words of a refusal."""
    return " ".join(next(s for n, _w, s in KINDS if n == k) for k in active()[:MOST_SAID])


# ------------------------------------------------------------------ K96: captions are counted like the sheets: one row a captioned Short, so that their lesson can leave again
def captioned(ep, back=False):
    """One Short's captions were written; back = they were sent back for it. A Short counts once, and what came back stays. Never raises."""
    try:
        if not S("FIRST_GO_ON", bool) or not ep: return
        rid = f"{ep}|captioned"
        if back or not any(r.get("id") == rid for r in ST.rows("captioned")): SPL._row("captioned", rid, None, json=SPL._js({"back": back}))
    except Exception as e: log(f"the captions of {ep} were not counted ({scrub(e)[:100]})", "WARN")


def _captions_stand():
    """Their lesson stands in a Short's first making while 5 or more of the last 100 captioned Shorts came back for it; under that it is out."""
    last = [bool(_json(r).get("back")) for r in ST.rows("captioned")][-LAST_SHEETS:]
    return any(last) and sum(last) * 100 >= OUT_PCT * len(last)


# ------------------------------------------------------------------ K83: our own movement: a recipe its look called still, dark or muddy goes last for that kind of scene
DULL = re.compile(r"\b(?:still|stands|standing|dark|black|muddy|murky|smear\w*)\b", re.I)
DULL_FILMS = 5      # a recipe stays last while one of the last so many films said so


def scene_kind(scene):
    """The kind of a scene in none of the story's words: how many are in it, and whether a blow or another sound is placed in it."""
    n = len((scene or {}).get("who") or [])
    return f"{('nobody', 'one', 'two')[n] if n < 3 else 'many'}, {'loud' if (scene or {}).get('hits') else 'quiet'}"


def moved(fid, scene, recipe, kind, why=""):
    """A scene our own movement made; why = what its look said of it. Only still, dark or muddy is counted. Never raises."""
    try:
        if not S("FIRST_GO_ON", bool) or not recipe or recipe == "plain" or not DULL.search(str(why or "")): return
        SPL._row("dullmove", f"{fid}|{scene}|dullmove", None, json=SPL._js({"film": str(fid), "recipe": str(recipe), "kind": str(kind)}))
    except Exception as e: log(f"a dull scene was not counted ({scrub(e)[:100]})", "WARN")


def dull(kind, fid=""):
    """The recipes that go last for this kind of scene in film `fid`: those earlier films' looks called still, dark or muddy."""
    try:
        if not S("FIRST_GO_ON", bool): return []
        got = [d for d in (_json(r) for r in ST.rows("dullmove")) if d.get("film") != str(fid)]
        films = list(dict.fromkeys(d.get("film") for d in got))[-DULL_FILMS:]
        return sorted({d["recipe"] for d in got if d.get("film") in films and d.get("kind") == kind})
    except Exception as e: log(f"the dull recipes were not read ({scrub(e)[:100]})", "WARN"); return []


def refused(maker, why, fid="", how="second"):
    """A gate refused `maker`'s work: how = "second" (it is made again) or "fallback" (something simpler stands in, or nothing). Never raises."""
    try:
        if not S("FIRST_GO_ON", bool): return
        say = _plain(why)[:200]; fid = _FILM[-1] if _FILM else str(fid or "").split("|")[0]
        if maker == "captions": captioned(fid, True)
        row = {"lesson": say, "evidence": f"{TRY}:{'fallback' if how == 'fallback' else 'second'}:{fid}", "applies_to": f"maker:{maker}"}
        if maker and say and not any(all(str(r.get(k)) == v for k, v in row.items()) for r in C.store().rows("Lessons")):      # a resumed job replays its kept steps: once
            C.store().append("Lessons", [dict(row, ts=C.iso())])
    except Exception as e: log(f"a refused piece was not kept for its maker ({scrub(e)[:100]})", "WARN")

def _refusals():
    """[(maker, how, film, why)] as the lesson book holds them, oldest first."""
    out = []
    try:
        for r in C.store().rows("Lessons"):
            ev = str(r.get("evidence") or "").split(":", 2); who = str(r.get("applies_to") or "")
            if len(ev) == 3 and ev[0] == TRY and who.startswith("maker:"): out.append((who[6:], ev[1], ev[2], str(r.get("lesson") or "")))
    except Exception as e: log(f"the lesson book was not read for a maker ({scrub(e)[:100]})", "WARN")
    return out

TAUGHT_FROM = "2026-12-30T20:57:00Z"      # job 100 (c): rows before this hour were kept while a program error still counted as a refusal; they stay in the tab, nobody hears them
PROGRAM_ERROR = re.compile(r"list indices must be|indices must be integers|object has no attribute|is not subscriptable|not iterable|unhashable|index out of range|"
                           r"unsupported operand|takes \d+ positional|missing \d+ required|must be str|can only concatenate|NoneType|not valid JSON|valid JSON|JSONDecodeError|"
                           r"Expecting (?:value|property name|',' delimiter)|Traceback|KeyError|TypeError|AttributeError|IndexError", re.I)


def program_error(why):
    """True when the words are a program's own error, never a reader's no: such a row teaches nobody."""
    return bool(PROGRAM_ERROR.search(str(why or "")))


def _taught_rows():
    """[(maker, why, film)] of the refusals a maker may still hear, oldest first: none older than TAUGHT_FROM, none of a program error."""
    out = []
    try:
        for r in C.store().rows("Lessons"):
            ev = str(r.get("evidence") or "").split(":", 2); who = str(r.get("applies_to") or ""); t = parse_iso(r.get("ts"))
            if len(ev) == 3 and ev[0] == TRY and who.startswith("maker:") and t and t >= parse_iso(TAUGHT_FROM) and not program_error(r.get("lesson")): out.append((who[6:], str(r.get("lesson") or ""), ev[2]))
    except Exception as e: log(f"the lesson book was not read for a maker ({scrub(e)[:100]})", "WARN")
    return out


def taught(maker):
    """What this maker's order carries from earlier films: its newest refusals, each once, "" = none."""
    if not maker or not S("FIRST_GO_ON", bool): return ""
    if maker == "sheets": return _painter()
    if maker == "captions": return SAY["captions"][0][1] if _captions_stand() else ""
    who = (maker, *ALSO_READS.get(maker, ())); n, most = (1, 110) if maker in SMALL else (3, 110); got = {}
    for m, why, fid in reversed(_taught_rows()):
        if m == "voice" and bool(SHORT_ID.match(fid)) != (maker == "writer"): continue
        if m == "telling": why = re.sub(r"^((?:still )?too (?:short|long))\b.*", r"\1", why)      # K26: the teller hears one length, his order's own
        if m in who and why and not why.startswith("a listener"): got.setdefault(re.sub(r"\d+", "#", why.lower()), why[:most])
        if len(got) >= n: break
    return "LAST TIME THIS CAME BACK, get it right at once: " + " | ".join(got.values()) if got else ""

def stages(fid):
    """{stage: "second try" | "fallback used"} of one film; a stage not in it was good at the first try."""
    out = {}
    for m, how, film, _why in _refusals():
        if film == str(fid): out[m] = "fallback used" if how == "fallback" or out.get(m) == "fallback used" else "second try"
    return out

def pieces(fid, ran):
    """{"good", "of", "worst", "stages"} of one film: ran = the stages it went through; one that failed stands even when `ran` does not name it."""
    got = stages(fid); order = list(ran) + [m for m in got if m not in ran]; again = {}
    for m, _how, film, _why in _refusals():
        if film == str(fid): again[m] = again.get(m, 0) + 1
    return {"good": sum(m not in got for m in order), "of": len(order), "worst": max(again, key=again.get) if again else "", "stages": [f"{m}: {got.get(m, 'first try')}" for m in order]}

def note_film(fid, title, got, now=None):
    """One film's count, kept for the evening message."""
    say = f"{got['good']} of {got['of']} pieces good at the first try" + (f"; most second tries: {got['worst']}" if got["worst"] else "")
    SPL._row("pieces", f"{fid}|pieces", now, title=str(title or "")[:200], note=say, short_id="", json=SPL._js(got))

def evening(now=None):
    """The line of the evening message: only the films of the last days that were bad (under BAD_SHARE of their pieces good at once). "" = none."""
    since = (now or now_utc()) - dt.timedelta(days=FRESH_DAYS); out = []
    for r in ST.rows("pieces"):
        try: d = json.loads(r.get("json") or "{}")
        except (TypeError, ValueError): continue
        if (parse_iso(r.get("ts")) or since) >= since and d.get("of") and d["good"] < BAD_SHARE * d["of"]: out.append(f"{str(r.get('title') or '')[:60]}: {r.get('note')}.")
    return " ".join(out[-2:])
