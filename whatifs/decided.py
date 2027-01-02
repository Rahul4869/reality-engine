"""The pipeline checks itself against what was decided: one list, three answers, and the mends that need no hand. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, os
from whatifs import core
from whatifs.core import DEFAULTS, S, log, set_setting, store

def now_utc(): return core.now_utc()

NEW_KIND_LEAST = 2
TAB, TRACE_TAB, STATE_CELL = "Plan_Facts", "Decided_Traces", "DECIDED_STATE"
PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "decided.json")
THERE, NOT_THERE, IN_NAME_ONLY, NOT_READ = "there", "not there", "in name only", "not read"
TRUE_V = ("TRUE", "YES", "1", "ON")
FALSE_V = ("FALSE", "NO", "0", "OFF")

# Existing TRUE cells outside the laws this check watches. A new TRUE switch must be in decided.json or here with its reason.
with open(os.path.join(os.path.dirname(PATH), "decided_no_trace.json"), encoding="utf-8") as _f:
    NO_TRACE_NEEDED = json.load(_f)



def load():
    """The list of decisions, as written."""
    with open(PATH, encoding="utf-8") as f: data = json.load(f)
    return [dict(x) for x in data if isinstance(x, dict) and x.get("id")]


def entries(kind=None):
    out = load()
    return [e for e in out if not kind or e.get("kind") == kind]


def _truth(v):
    if v is None: return False
    if isinstance(v, bool): return v
    if isinstance(v, (int, float)): return v != 0
    if isinstance(v, (list, tuple, set)): return any(_truth(x) for x in v)
    if isinstance(v, dict): return any(_truth(x) for x in v.values())
    s = str(v).strip().lower()
    return s not in ("", "0", "false", "no", "off", "none", "null", "not read", "not there")


def _js(v):
    if isinstance(v, (dict, list)): return v
    if not isinstance(v, str) or not v.strip(): return {}
    try: return json.loads(v)
    except (TypeError, ValueError): return None


def _merge(dst, src):
    for k, v in (src or {}).items():
        if isinstance(v, str) and v.strip()[:1] in ("{", "["):
            parsed = _js(v)
            if parsed is not None: v = parsed
        if isinstance(v, dict) and isinstance(dst.get(k), dict): _merge(dst[k], v)
        else: dst[k] = v


def _snapshot():
    snap = {"rows": {}, "errors": set(), "films": [], "by_id": {}, "trace": [], "settings": []}
    for tab in ("Specials", "Stories", "Decided_Traces", "Settings", "Run_Log", "Small_Watch", "Lessons"):
        try: snap["rows"][tab] = store().rows(tab)
        except Exception as e:
            snap["errors"].add(tab); snap["rows"][tab] = []
            log(f"decided: tab {tab} was not read ({core.scrub(e)[:120]})", "WARN")
    snap["settings"] = snap["rows"]["Settings"]; snap["trace"] = snap["rows"]["Decided_Traces"]
    films, specials, stories = {}, {}, {}
    for r in snap["rows"]["Stories"]:
        kind, rid = str(r.get("kind") or ""), str(r.get("id") or "")
        if not rid: continue
        j = _js(r.get("json"))
        if j is None: snap["errors"].add("Stories"); continue
        if kind in ("comicrec", "comicfilm", "comicclick"):
            fid = rid.split("|", 1)[0]
        elif kind in ("setmade", "setfilm") and "|" in rid:
            fid = rid.split("|", 1)[0]
        else:
            continue
        if not isinstance(j, dict): j = {"value": j}
        ordinal = len(snap["rows"]["Stories"]) + len(snap["rows"]["Specials"])
        stories.setdefault(fid, []).append((str(r.get("ts") or ""), kind, j))
        films.setdefault(fid, {"id": fid, "ts": str(r.get("ts") or ""), "kind": kind, "ord": ordinal, "format": "comic" if kind.startswith("comic") else str(r.get("format") or "")})
        if str(r.get("ts") or "") > str(films[fid].get("ts") or ""): films[fid]["ts"] = str(r.get("ts") or "")
    for r in snap["rows"]["Specials"]:
        if str(r.get("kind") or "") != "setfilm": continue
        fid = str(r.get("id") or "")
        if not fid: continue
        specials[fid] = r
        ordinal = len(snap["rows"]["Specials"]) + len(snap["rows"]["Stories"])
        films.setdefault(fid, {"id": fid, "ts": str(r.get("ts") or ""), "kind": "setfilm", "ord": ordinal, "format": str(r.get("format") or "")})
        if str(r.get("ts") or "") > str(films[fid].get("ts") or ""): films[fid]["ts"] = str(r.get("ts") or "")
    # by_id: every record-like source for a film, merged oldest first
    for fid, f in films.items():
        d = {"id": fid, "film_id": fid, "ts": f.get("ts"), "format": f.get("format"), "kind": f.get("kind")}
        if fid in specials: _merge(d, {k: v for k, v in specials[fid].items() if k not in ("ts", "id", "kind", "format")})
        found = bool(specials.get(fid) and any(k in specials[fid] for k in ("rows", "painted", "chapters", "first_deed_s", "click_s", "thumbnails", "captions", "promise", "world")))
        for _ts, kind, j in sorted(stories.get(fid, []), key=lambda x: x[0]):
            _merge(d, j)
            if kind in ("comicrec", "comicfilm"): found = True
            if kind == "comicclick": d.setdefault("click", j)
        recs = []
        for _ts, _kind, j in stories.get(fid, []):
            if isinstance(j, dict):
                for k in ("record", "rec", "comic"):
                    if isinstance(j.get(k), dict): _merge(d, j[k])
        d["_has_record"] = found or bool(stories.get(fid))
        snap["by_id"][fid] = d
    # prefer the short films' kind for the laws: comic setfilms when any, else all setfilms
    allf = list(films.values())
    comics = [f for f in allf if f.get("format") == "comic" or f.get("kind", "").startswith("comic")]
    chosen = comics if comics else allf
    snap["films"] = sorted(chosen, key=lambda x: (str(x.get("ts") or ""), int(x.get("ord") or 0), str(x.get("id") or "")))[-5:]
    return snap


def _raw_cell(cell, snap):
    for r in reversed(snap.get("settings", [])):
        if str(r.get("key") or "") == cell: return str(r.get("value") or "").strip(), True
    return None, False


def _walk(d, keys, depth=3):
    """First truthy value of any key in d or its common nested records."""
    if depth < 0 or not isinstance(d, dict): return None
    for k in keys:
        if k in d and _truth(d[k]): return d[k]
    for k in ("plan", "script", "paper", "rec", "record", "traces", "marks", "decided", "covers", "click", "result", "data", "sound", "viewer", "inside"):
        v = d.get(k)
        if isinstance(v, dict):
            got = _walk(v, keys, depth - 1)
            if got is not None: return got
        elif isinstance(v, list):
            for x in v:
                if isinstance(x, dict):
                    got = _walk(x, keys, depth - 1)
                    if got is not None: return got
    return None


TRACE_KEYS = {
    "lesson_used": ("lesson_used", "lessons_used", "lesson_id", "lesson_tried", "trial_lessons", "lesson", "lessons"),
    "power_law": ("power_law", "is_power", "power", "law", "power_did"),
    "no_dead_second": ("no_dead_second", "dead_second", "dead_after_s", "dead_seconds", "dead", "dull", "dull_seconds", "blasts_per_min_after", "thumbs_before", "blast", "thumb"),
    "yardstick": ("yardstick", "yardstick_mark", "yardstick_score", "yardstick_did", "reading", "beside"),
    "promise": ("promise", "promise_id", "promise_text", "promise_did"),
    "mix_listen": ("mix_listen", "listened", "heard_line", "voiceheard", "heard"),
    "worlds": ("worlds", "world", "world_id", "new_world", "form", "world_did"),
    "market_eye": ("market_eye", "market_line", "market_trial", "trial_market", "market"),
    "act_layer": ("act_layer", "alive", "act", "act_every_shot", "deeds", "life", "first_deed", "first_deed_s", "shot_act"),
    "repair_read": ("repair_read", "repair_reader", "read_by", "repair_did"),
    "small_watch_grow": ("small_watch_grow", "small_watch", "grew", "grow", "added"),
    "viewer": ("viewer", "viewer_done", "viewer_strongest", "viewer_looks", "viewer_rounds", "lame", "tells"),
    "inside": ("inside", "inside_report", "voice_inside", "inside_did"),
    "cover_painted": ("cover_painted", "painted_cover", "cover_painted_did"),
    "hit_teaches": ("hit_teaches", "hit_taught", "hit", "hit_did"),
    "sound_worlds": ("sound_worlds", "world_sounds", "sound_world", "sound_did", "sounds"),
    "painted": ("painted", "painted_did"),
    "beside_hit": ("beside_hit",),
    "early_look": ("early_look",),
    "comic_film": ("comic_film",),
    "joined": ("joined", "join", "joined_film"),
    "scene_cut": ("scene_cut", "scenecut", "scene_made"),
    "auto_merge_repair": ("auto_merge_repair", "repair_merge", "auto_merged"),
    "lessons_learned": ("lessons_learned", "lesson_learned", "reader_lesson", "lesson_did"),
}


def _trace_rows(eid, trace, snap, film=None):
    ids = {str(eid), str(eid).lower(), str(trace), str(trace).lower(), str(eid).lower().removesuffix("_on"), str(eid).lower().removesuffix("_on") + "_did", str(trace).lower() + "_did"}
    for r in snap.get("trace", []):
        rid = str(r.get("id") or r.get("name") or r.get("key") or r.get("switch") or "").strip()
        if rid not in ids and rid.lower() not in ids: continue
        fm = str(r.get("film") or r.get("film_id") or r.get("episode") or "").strip()
        if film and fm and fm != film: continue
        val = next((r.get(k) for k in ("value", "mark", "answer", "day", "count", "done", "result", "trace") if r.get(k) not in (None, "")), None)
        if val is None: return True
        if _truth(val) or str(val).strip().lower() in ("there", "done", "in name only", "not read"): return True
    return False


def _stories_match(kind, snap, trace, film=None):
    for r in snap.get("rows", {}).get("Stories", []):
        if str(r.get("kind") or "") != kind: continue
        j = _js(r.get("json")) or {}
        rid = str(r.get("id") or "").split("|", 1)[0]
        blob = json.dumps(r, ensure_ascii=False)
        if film and rid != film and film not in blob: continue
        if trace == "lesson_used":
            keys = ("tried", "tried_in", "used", "used_in", "applied", "applied_in", "trial", "trials", "lessons", "lesson", "film", "films")
            if (not film and any(_truth(j.get(k)) for k in keys)) or (film and (rid == film or any(_truth(j.get(k)) for k in keys) or _truth(r.get("note")) or _truth(r.get("lesson")))): return True
        if trace == "lessons_learned":
            if _truth(j) or _truth(r.get("lesson")) or _truth(r.get("note")) or _truth(r.get("evidence")): return True
        if trace == "market_eye":
            if any(_truth(j.get(k)) for k in ("lines", "tried_in", "trial", "market", "answer", "done", "made")) or _truth(r.get("note")): return True
        if trace == "scene_cut":
            if isinstance(j.get("plan"), list): j = {**j, "plan": [x for x in j["plan"] if not (isinstance(x, dict) and x.get("early"))]}      # 1 Jan 2027: chosen together with its film and not cut yet: no Short exists
            if any(_truth(j.get(k)) for k in ("made", "plan", "short_id", "film")) or "made:" in str(r.get("short_id") or "") or str(j.get("status") or "").lower() in ("made", "done"): return True
        if trace == "joined":
            if _truth(j) or "joined" in blob: return True
    return False


def _has_trace(entry, film, snap, film_id=None):
    trace = str(entry.get("trace") or "")
    if not trace: return False
    if _trace_rows(entry.get("id"), trace, snap, film_id): return True
    if trace == "cover_painted":
        covers = film.get("covers") if isinstance(film, dict) else None
        if isinstance(covers, dict) and any(isinstance(v, dict) and _truth(v.get("painted")) for v in covers.values()): return True
        if isinstance(covers, list) and any(isinstance(v, dict) and _truth(v.get("painted")) for v in covers): return True
        if isinstance(film, dict) and (_truth(film.get("cover_painted")) or _truth(film.get("painted_cover"))): return True
        if _trace_rows(entry.get("id"), "painted_cover", snap, film_id): return True
        return False
    low = str(entry.get("id") or "").lower().removesuffix("_on")
    keys = set(TRACE_KEYS.get(trace, (trace,))) | {trace, trace + "_did", low, low + "_did", str(entry.get("id") or "").lower(), str(entry.get("id") or "").lower() + "_did"}
    got = _walk(film, keys) if isinstance(film, dict) else None
    if got is not None: return True
    if trace == "painted" and isinstance(film, dict) and str(film.get("drawer") or "").lower() == "painted": return True
    if trace == "comic_film": return bool(film_id and film_id in snap.get("by_id", {}))
    if trace == "joined":
        if isinstance(film, dict) and str(film.get("format") or "").lower() == "joined": return True
        if any(str(r.get("format") or "").lower() == "joined" for r in snap.get("rows", {}).get("Specials", []) if str(r.get("kind") or "") == "setfilm"): return True
        return _stories_match("joined", snap, trace, film_id) or _stories_match("setfilm", snap, trace, film_id)
    if trace == "market_eye" and (_stories_match("marketeye", snap, trace, film_id) or _stories_match("marketeye", snap, trace, None)): return True
    if trace == "scene_cut" and (_stories_match("scenecut", snap, trace, film_id) or _stories_match("scenecut", snap, trace, None)): return True
    if trace in ("lesson_used", "lessons_learned"):
        for kind in ("lesson", "lesson_obs", "lessontrial"):
            if _stories_match(kind, snap, trace, film_id) or (film_id is None and _stories_match(kind, snap, trace, None)): return True
        if trace == "lesson_used" and film_id is None:
            if any(_truth(r.get("lesson")) or _truth(r.get("evidence")) for r in snap.get("rows", {}).get("Lessons", [])): return True
    if trace == "small_watch_grow":
        for c in ("SMALL_WATCH_GREW", "SMALL_WATCH_ADDED"):
            if _truth(S(c)): return True
        if any("grow" in str(r.get("mark") or "").lower() or "added" in str(r.get("mark") or "").lower() for r in snap.get("rows", {}).get("Small_Watch", [])): return True
    if trace == "repair_read":
        for r in snap.get("rows", {}).get("Run_Log", []):
            msg = str(r.get("message") or "").lower()
            if "repair read" in msg or "repair_read" in msg or "second reader" in msg: return True
    if trace == "auto_merge_repair":
        raw = S("REPAIRS_LIVE")
        try:
            obj = json.loads(raw or "{}")
            if isinstance(obj, dict) and any(_truth(obj.get(k)) for k in ("went", "timeline", "live", "merges")): return True
        except (TypeError, ValueError): pass
        for r in snap.get("rows", {}).get("Run_Log", []):
            msg = str(r.get("message") or "").lower()
            if ("repair" in msg and ("merge" in msg or "auto" in msg)) or "auto merge" in msg or "auto_merged" in msg or "auto-merge" in msg: return True
    if trace == "painted":
        if isinstance(film, dict) and (str(film.get("drawer") or "").lower() == "painted" or _truth(film.get("painted"))): return True
    if trace == "yardstick":
        for r in snap.get("rows", {}).get("Lessons", []):
            txt = " ".join(str(r.get(k) or "") for k in ("lesson", "evidence", "applies_to"))
            if "against our best film" in txt.lower() or "yardstick" in txt.lower():
                if not film_id or film_id in txt or "yardstick:" in txt.lower(): return True
        for r in snap.get("rows", {}).get("Run_Log", []):
            msg = str(r.get("message") or "").lower()
            if "yardstick" in msg and (not film_id or film_id.lower() in msg or "stood beside" in msg or "reading" in msg): return True
    # any tab row or mark named after this law: the smallest mark a module can leave
    aliases = {trace.lower(), low, trace.lower() + "_did", low + "_did"}
    for r in snap.get("rows", {}).get("Stories", []):
        if str(r.get("kind") or "").lower() in aliases:
            j = _js(r.get("json")) or {}
            if _truth(j) or _truth(r.get("note")) or _truth(r.get("title")):
                if not film_id or film_id in json.dumps(r, ensure_ascii=False): return True
    for r in snap.get("rows", {}).get("Run_Log", []):
        msg = str(r.get("message") or "").lower()
        if any(a in msg for a in (trace.lower() + "_did", low + "_did", "mark " + low)):
            if not film_id or film_id.lower() in msg: return True
    return False


def _answer_switch(e, snap, restored=False):
    cell = str(e.get("cell") or e.get("id"))
    raw, present = _raw_cell(cell, snap)
    default_true = str(DEFAULTS.get(cell, ("",))[0]).strip().upper() == "TRUE"
    if e.get("conditional") and not default_true:
        if not present or raw in ("",) or raw.upper() in FALSE_V: return NOT_THERE, {"off": True}
        if raw.upper() not in TRUE_V: return NOT_READ, {}
    elif raw is not None and raw.upper() in FALSE_V: return NOT_THERE, {"owner_off": True}
    elif raw is not None and raw.strip() and raw.upper() not in TRUE_V and not restored: return NOT_READ, {}
    on = restored or raw is None or raw == "" or raw.upper() in TRUE_V
    if not on:
        if raw is None or raw.strip() == "" or raw.upper() not in FALSE_V:
            # accidental off (found by weekly, which puts it back)
            return NOT_THERE, {"accidental": True}
        return NOT_THERE, {"owner_off": True}
    films = [snap["by_id"].get(f["id"], f) for f in snap["films"]]
    hit = any(_has_trace(e, f, snap, f.get("id")) for f in films)
    if not hit: hit = _has_trace(e, {}, snap)
    if hit: return THERE, {}
    if e.get("left_out") and any(isinstance(f, dict) and e["left_out"] in (f.get("left_out") or ()) for f in films):      # an addition the film's money left out, by name, is not in name only
        return THERE, {"left_out": True}
    if any(x in snap.get("errors", set()) for x in ("Stories", "Specials", "Decided_Traces", "Settings")):
        return NOT_READ, {}
    return IN_NAME_ONLY, {}


def _switch_now(e, snap, restored=False):
    """_answer_switch, and a law the code leaves out today (_not_run) that left no mark is off, not in name only: no strike, no case for the Repair Bot."""
    ans, meta = _answer_switch(e, snap, restored=restored)
    return (NOT_THERE, {"off": True}) if ans == IN_NAME_ONLY and _not_run(e) else (ans, meta)


def _not_run(e):
    """Does the code leave this law out today, by another cell? "needs": cells that must all be TRUE for it; "not_when": cells that, all TRUE, leave it out. A mark that is there still counts."""
    if e.get("after_films"):      # it has nothing to do before so many long films are public (the making-of)
        from whatifs import makingof as MK
        if len(MK.films()) < S(e["after_films"], int): return True
    if e.get("not_own"):      # a step of the bought movement: our own program moves every film (movers.whole), and it never runs
        from whatifs import movers as MV
        if MV.whole(): return True
    off = e.get("not_when") or ()
    return any(not S(c, bool) for c in e.get("needs") or ()) or bool(off) and all(S(c, bool) for c in off)


def _answer_film(e, film):
    if not isinstance(film, dict) or not film.get("_has_record"): return NOT_READ
    fid = e.get("id")
    if fid == "FILM_FIRST_DEED_5S":
        v = film.get("first_deed_s")
        if isinstance(v, bool) or v is None:
            v = _walk(film, ("first_deed_s", "first_deed"))
        if v is None: return NOT_THERE
        try: return THERE if float(v) <= float(e.get("limit", 5)) else NOT_THERE
        except (TypeError, ValueError): return NOT_THERE
    if fid == "FILM_CLICK_KEPT_10S":
        v = film.get("click_s")
        if isinstance(v, bool) or v is None: return NOT_THERE
        try:
            t = float(v)
            return THERE if 0.0 <= t <= float(e.get("limit", 10)) else NOT_THERE
        except (TypeError, ValueError): return NOT_THERE
    if fid == "FILM_PAINTED":
        if str(film.get("drawer") or "").lower() == "painted" or _truth(film.get("painted")): return THERE
        if "painted" in film: return NOT_THERE
        return THERE if _walk(film, ("painted", "drawer")) is not None else NOT_THERE
    if fid == "FILM_TWO_THUMBNAILS":
        v = film.get("thumbnails")
        if v is None: v = _walk(film, ("thumbnails", "covers"))
        if isinstance(v, dict): v = list(v.values())
        if isinstance(v, (list, tuple)): return THERE if len(v) >= int(e.get("limit", 2)) else NOT_THERE
        try: return THERE if int(v) >= int(e.get("limit", 2)) else NOT_THERE
        except (TypeError, ValueError): return NOT_THERE
    if fid == "FILM_DARE":
        return THERE if _truth(film.get("dare")) or _walk(film, ("dare",)) is not None else NOT_THERE
    if fid == "FILM_CAPTIONS":
        for k in ("captions", "captions_made", "srt", "caption"):
            if _truth(film.get(k)): return THERE
        # a drawn film's own captions go up with it (comicfilm._went), which writes on its row when YouTube did not take them
        if str(film.get("format") or "") == "comic" and str(film.get("yt_id") or "").strip() and "captions did not upload" not in str(film.get("checks") or ""): return THERE
        return THERE if _walk(film, ("captions", "captions_made", "srt", "caption")) is not None else NOT_THERE
    if fid == "FILM_DESC_CHAPTERS":
        if _truth(film.get("desc_chapters")) and not isinstance(film.get("desc_chapters"), dict): return THERE
        desc = _truth(film.get("desc")) or _truth(film.get("description"))
        ch = film.get("chapters")
        if isinstance(ch, (list, tuple)) and len(ch) >= int(e.get("limit", 2)): return THERE if desc else NOT_THERE
        try:
            if int(ch) >= int(e.get("limit", 2)): return THERE if desc else NOT_THERE
        except (TypeError, ValueError): pass
        return NOT_THERE
    if fid == "FILM_ACT_EVERY_SHOT":
        v = film.get("act_every_shot")
        if v is not None: return THERE if _truth(v) else NOT_THERE
        v = _walk(film, ("get", "act_every_shot", "alive", "act_layer"))
        return THERE if v is not None and _truth(v) else NOT_THERE
    return NOT_THERE


def _answer_learn(e, snap):
    trace = str(e.get("trace") or "")
    if trace == "lessons_learned":
        if _trace_rows(e.get("id"), trace, snap) or _stories_match("lesson", snap, trace) or _stories_match("lesson_obs", snap, trace): return THERE
        if any(_truth(r.get("lesson")) for r in snap.get("rows", {}).get("Lessons", [])): return THERE
        return NOT_THERE
    films = [snap["by_id"].get(f["id"], f) for f in snap["films"]]
    hit = any(_has_trace(e, f, snap, f.get("id")) for f in films)
    if not hit: hit = _has_trace(e, {}, snap)
    if hit: return THERE
    if "Stories" in snap.get("errors", set()) or "Decided_Traces" in snap.get("errors", set()): return NOT_READ
    return IN_NAME_ONLY if films else NOT_THERE


def _new_films(snap):
    """The finished films of the new kind (comic) in the store."""
    return [f for f in snap["films"] if (str(f.get("format")) == "comic" or str(f.get("kind", "")).startswith("comic")) and snap["by_id"].get(f["id"], {}).get("_has_record")]


def _state():
    try: v = json.loads(S("DECIDED_STATE") or "{}")
    except (TypeError, ValueError): v = {}
    return v if isinstance(v, dict) else {}


def _put_state(v):
    raw = json.dumps(v, separators=(",", ":"), sort_keys=True)
    if str(S("DECIDED_STATE") or "") != raw: set_setting(STATE_CELL, raw)


def _restore(e, snap):
    cell = str(e.get("cell") or e.get("id"))
    if str(DEFAULTS.get(cell, ("",))[0]).strip().upper() != "TRUE": return False
    raw, present = _raw_cell(cell, snap)
    if not present: return False
    if raw is None or raw == "" or raw.upper() not in FALSE_V:
        if raw is not None and raw.upper() in TRUE_V: return False
        set_setting(cell, "TRUE")
        log(f"decided: {cell} was {raw!r} although nobody set it off: put back to TRUE")
        return True
    return False


def _fault_text(items):
    lines = ["The pipeline checks itself against what was decided (whatifs/data/decided.json).",
             "These decisions were not there, or there in name only, two checks in a row:"]
    for e, ans in items:
        lines.append(f"- {e.get('id')}: {e.get('said')} ({ans}) Look at {e.get('file')}::{e.get('function')}.")
    lines.append("Find out which it is: the switch is not wired, or the film record does not carry its mark. Mend the cause, never loosen the film.")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/"); lines.append("Traceback (most recent call last):")      # the Repair Bot mends the file named last, and only where a file is named like this
    lines += [f'  File "{root}/{e.get("file")}", line 1, in {e.get("function")}' for e, _ans in reversed(items) if e.get("file")]
    return "\n".join([*lines, f"AssertionError: {items[0][0].get('id')} was decided and is {items[0][1]}"]) + "\n"


def _fault(items, now):
    if not items: return 0
    from whatifs import badrule as BR
    try:
        if not BR.heard() or not BR._case(_fault_text(items)): log(f"decided: {len(items)} decision(s) were not there twice, and this job has no free road to the repair: they are filed at the next check", "WARN"); return 0
        log(f"decided: {len(items)} decision(s) went to the Repair Bot as not there twice")
        return len(items)
    except Exception as e:
        log(f"decided: the fault case was not written ({core.scrub(e)[:120]})", "WARN"); return 0


def _paused():
    try: return core.pause_state(core.S, core.now_utc)[0]
    except Exception: return S("PAUSED", bool)


def weekly(now=None):
    """One weekly check (called as pair 16 of facts.daily on Mondays). Returns (plan, fact, done)."""
    now = now or now_utc()
    if _paused(): return "decided check", NOT_READ, "paused"
    try: guard_switches()
    except AssertionError as e: log(f"decided: {core.scrub(e)[:160]}", "WARN")
    snap = _snapshot(); state = dict(_state()); ids = dict(state.get("ids") or {}); week = f"{now:%G-W%V}"
    out, faults, restored = {}, [], []
    early = len(_new_films(snap)) < NEW_KIND_LEAST
    for e in load():
        eid, kind = str(e["id"]), str(e.get("kind") or "")
        meta, acc_restore = {}, False
        if kind == "switch":
            # restore before answering, so a blank cell comes back and is then judged
            raw, present = _raw_cell(str(e.get("cell") or eid), snap)
            default_true = str(DEFAULTS.get(str(e.get("cell") or eid), ("",))[0]).strip().upper() == "TRUE"
            if default_true and present and (raw in (None, "") or (raw and raw.upper() not in FALSE_V + TRUE_V)):
                acc_restore = _restore(e, snap)
                if acc_restore: restored.append(eid)
        if early: continue
        if kind == "switch": ans, meta = _switch_now(e, snap, restored=acc_restore)
        elif kind == "learn": ans = _answer_learn(e, snap)
        else:
            if e.get("when") and not S(str(e["when"]), bool): continue
            f = snap["by_id"].get(snap["films"][-1]["id"]) if snap["films"] else None
            ans = _answer_film(e, f) if f else NOT_READ
            if ans != THERE and _not_run(e): continue
        out[eid] = ans
        old = ids.get(eid) if isinstance(ids.get(eid), dict) else {}
        strikes, faulted = int(old.get("strikes") or 0), bool(old.get("faulted"))
        if ans == NOT_READ:      # only said in the log: it neither counts nor wipes what was counted
            log(f"decided: {eid} was not read")
        elif ans in (NOT_THERE, IN_NAME_ONLY) and not meta.get("off") and not meta.get("owner_off"):
            if old.get("week") != week or strikes == 0: strikes += 1
        else: strikes, faulted = 0, False
        if strikes >= 2 and not faulted and ans != NOT_READ:
            faults.append((e, ans)); faulted = True
        ids[eid] = {"answer": ans, "week": week, "strikes": strikes, "faulted": faulted}
    if early:
        log("decided: too early - fewer than two finished films of the new kind are in the store, nothing is judged")
        done = f"put back {len(restored)} switch(es)" if restored else "nothing"
        return "decided check", NOT_READ, "too early; " + done
    faults_n = _fault(faults, now)
    for e, _ans in faults if not faults_n else (): ids[str(e["id"])]["faulted"] = False      # nobody heard of it: said again next week
    counts = {a: sum(1 for v in out.values() if v == a) for a in (THERE, NOT_THERE, IN_NAME_ONLY, NOT_READ)}
    fact = ", ".join(f"{a}: {counts[a]}" for a in (THERE, NOT_THERE, IN_NAME_ONLY, NOT_READ)) + f" ({len(out)} decisions)"
    done = []
    if restored: done.append(f"put back {len(restored)} switch(es)")
    if faults_n: done.append(f"{faults_n} to the Repair Bot")
    _put_state({"ids": ids, **({"film": state["film"]} if "film" in state else {})})
    return f"three answers a week: {len(load())} decisions (there, not there, in name only)", fact, "; ".join(done) or "nothing"


def off_line(now=None):
    """1 Jan 2027: once a month, in the first weekly mail (Indian time), the decided switches that stand on FALSE: one left off by a slip looks like one he wants off. Only said, nothing is switched. [] = none, or not that week."""
    now = now or now_utc()
    if (now + dt.timedelta(hours=5, minutes=30)).day > 7: return []
    snap = _snapshot(); off = []
    for e in load():
        if str(e.get("kind") or "") != "switch": continue
        cell = str(e.get("cell") or e["id"]); raw, present = _raw_cell(cell, snap); v = (raw if present and raw else str(DEFAULTS.get(cell, ("",))[0])).strip().upper()
        if v in FALSE_V: off.append(f"{cell} ({str(e.get('said') or '').rstrip('.')})")
    return [f"Decided, and switched off in the Settings: {'; '.join(off)}. Nothing for you to do if that is wanted."] if off else []


def answers(now=None):
    """The answers for all entries without acting (a read-only weekly)."""
    now = now or now_utc()
    if _paused(): return {e["id"]: NOT_READ for e in load()}
    snap = _snapshot(); out = {}
    for e in load():
        kind = str(e.get("kind") or "")
        if kind == "switch": out[e["id"]] = _switch_now(e, snap)[0]
        elif kind == "learn": out[e["id"]] = _answer_learn(e, snap)
        else:
            if e.get("when") and not S(str(e["when"]), bool): continue
            f = snap["by_id"].get(snap["films"][-1]["id"]) if snap["films"] else None
            ans = _answer_film(e, f) if f else NOT_READ
            if ans == THERE or not _not_run(e): out[e["id"]] = ans
    return out


def after_film(fid, record=None, now=None):
    """Check the film entries against one finished film's record. Returns {id: answer}."""
    now = now or now_utc()
    if _paused(): return {e["id"]: NOT_READ for e in entries("film")}
    snap = _snapshot(); film = {}
    if isinstance(record, dict):
        _merge(film, record)
        for k in ("record", "rec", "comic"):
            if isinstance(record.get(k), dict): _merge(film, record[k])
    _merge(film, snap["by_id"].get(str(fid), {}))
    film["id"] = str(fid); film.setdefault("_has_record", isinstance(record, dict))
    out = {}
    for e in entries("film"):
        if e.get("when") and not S(str(e["when"]), bool): continue
        ans = _answer_film(e, film)
        if ans != THERE and _not_run(e): continue
        out[e["id"]] = ans
    state = dict(_state()); state["film"] = {"film": str(fid), "at": core.iso(now), "answers": out}; _put_state(state)
    return out


def mark(entry_id, film="", value=True, now=None):
    """Put the smallest trace of a law on tab Decided_Traces for one film."""
    now = now or now_utc()
    row = {"ts": core.iso(now), "id": str(entry_id), "film": str(film or ""), "value": json.dumps(value) if isinstance(value, (dict, list, bool)) else str(value)}
    store().append(TRACE_TAB, [row])
    return row


def guard_switches():
    """Raise with the new TRUE switches that are in neither decided.json nor NO_TRACE_NEEDED."""
    known = {e["id"] for e in load() if e.get("kind") == "switch"}
    true_now = {k for k, (v, _n) in DEFAULTS.items() if str(v).strip().upper() == "TRUE"}
    missing = sorted(true_now - known - set(NO_TRACE_NEEDED))
    if missing: raise AssertionError("new TRUE switch(es) need an entry in decided.json or a reason in NO_TRACE_NEEDED: " + ", ".join(missing))
    return True


run = weekly
check = weekly
