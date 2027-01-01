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
        if int(p.get("rounds") or 0) > 0: reasons["check"] = 1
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
                 "retell_mend2": "paper", "chapters": "paper", "shots": "shots", "reshoot": "shots", "rooms": "shots", "paint_shots": "shots", "paint_sheets": "sheets"}      # the writer's steps that MAKE; its readers and judges are gates, not makers
ALSO_READS = {"writer": ("painter",)}      # an image model keeps no lesson: who writes its pictures reads it
SMALL = ("hook", "answers", "thumbnail", "cover")      # a short order takes one short lesson only
BAD_SHARE, FRESH_DAYS = 0.8, 4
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

def refused(maker, why, fid="", how="second"):
    """A gate refused `maker`'s work: how = "second" (it is made again) or "fallback" (something simpler stands in, or nothing). Never raises."""
    try:
        if not S("FIRST_GO_ON", bool): return
        say = _plain(why)[:200]; fid = _FILM[-1] if _FILM else str(fid or "").split("|")[0]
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
    """[(maker, why)] of the refusals a maker may still hear, oldest first: none older than TAUGHT_FROM, none of a program error."""
    out = []
    try:
        for r in C.store().rows("Lessons"):
            ev = str(r.get("evidence") or "").split(":", 2); who = str(r.get("applies_to") or ""); t = parse_iso(r.get("ts"))
            if len(ev) == 3 and ev[0] == TRY and who.startswith("maker:") and t and t >= parse_iso(TAUGHT_FROM) and not program_error(r.get("lesson")): out.append((who[6:], str(r.get("lesson") or "")))
    except Exception as e: log(f"the lesson book was not read for a maker ({scrub(e)[:100]})", "WARN")
    return out


def taught(maker):
    """What this maker's order carries from earlier films: its newest refusals, each once, "" = none."""
    if not maker or not S("FIRST_GO_ON", bool): return ""
    who = (maker, *ALSO_READS.get(maker, ())); n, most = (1, 110) if maker in SMALL else (3, 110); got = {}
    for m, why in reversed(_taught_rows()):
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
