"""The craft masters of a painted film: their guides, their learned lines, their three checked asks. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import json, os, re

from whatifs.core import S

DATA = os.path.join(os.path.dirname(__file__), "data", "story", "crafts")
GUIDES = {"ACTING": "ACTING.md", "LIGHT": "LIGHT.md", "CAMERA": "CAMERA.md",
          "MOTION": "MOTION.md", "SOUND": "SOUND.md", "VOICE": "VOICE.md"}
STEP = {"ACTING": "master_acting", "LIGHT": "master_light", "SOUND": "master_sound"}
PARTS = ("feel", "whose", "eyes", "mouth", "body")
SCENE_KEYS = ("main", "against", "sky", "changes_at_line", "changes_to")
CRAFT_WORDS = {
    "acting": ("face", "faces", "eyes", "eye", "mouth", "brow", "expression", "emotion", "feel", "body", "bodies", "hand", "hands", "shoulder", "hair", "acting", "actor", "gesture", "tear", "smile"),
    "light": ("light", "sky", "colour", "color", "dark", "bright", "shadow", "shade", "glow", "sun", "sunset", "dawn", "dusk", "night", "weather", "storm", "cloud", "fill", "contrast", "lamp", "lit"),
    "camera": ("cut", "cuts", "size", "frame", "framing", "camera", "shot", "close", "wide", "angle", "view", "lens", "zoom", "pan"),
    "motion": ("move", "moves", "movement", "motion", "run", "runs", "run", "walk", "walks", "walking", "stride", "gesture", "shake", "shaking", "still", "weight", "jump", "fall", "falls", "action", "swing", "lean"),
    "sound": ("sound", "sounds", "music", "silence", "silent", "audio", "hit", "hits", "noise", "voice", "hear", "heard", "loud", "quiet", "song", "score"),
}


def on():
    """Cell MASTERS_ON: the craft guides and the three master calls stand."""
    return bool(S("MASTERS_ON", bool))


def _read_guide(name):
    key = str(name or "").strip().upper()
    if key not in GUIDES:
        key = str(name or "").strip().upper().replace(" ", "_")
    fn = GUIDES.get(key)
    if not fn:
        return ""
    try:
        with open(os.path.join(DATA, fn), encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


def _craft_of(row):
    """Which craft a lesson note belongs to, from its applies_to first and its own words after."""
    applies = str((row or {}).get("applies_to") or "").lower()
    if applies.startswith("maker:"): return applies[6:] if applies[6:] in CRAFT_WORDS else ""      # Q1: another maker's refusal is no note of a craft
    for c in CRAFT_WORDS:
        if c in applies or applies in (c, "craft:" + c, "master:" + c):
            return c
    awords = set(re.findall(r"[a-z]+", applies))
    for c in ("acting", "light", "camera", "motion", "sound"):
        if awords & set(CRAFT_WORDS[c]):
            return c
    text = " ".join(str((row or {}).get(k) or "") for k in ("lesson", "note", "why", "what", "text", "evidence")).lower()
    words = set(re.findall(r"[a-z]+", text))
    for c in ("sound", "camera", "motion", "light", "acting"):
        if words & set(CRAFT_WORDS[c]):
            return c
    return ""


def learned(craft):
    """The three newest notes of one craft on the lesson book (tab Lessons), newest first."""
    key = str(craft or "").strip().upper()
    if key not in GUIDES:
        return []
    want = key.lower()
    try:
        from whatifs import core
        rows = list(core.store().rows("Lessons") or [])
    except Exception:
        rows = []
    picked = []
    for r in rows:
        if not isinstance(r, dict) or _craft_of(r) != want:
            continue
        note = str(r.get("lesson") or r.get("note") or r.get("text") or "").strip()
        if note:
            picked.append((str(r.get("ts") or ""), note))
    picked.sort(key=lambda x: x[0], reverse=True)
    out = []
    for _ts, note in picked:
        if note not in out:
            out.append(note)
        if len(out) == 3:
            break
    return out


def book(name):
    """One guide whole, then up to three lines LEARNED FROM OUR OWN FILMS of that craft."""
    text = _read_guide(name)
    notes = learned(name)
    if notes:
        text = (text + "\n\nLEARNED FROM OUR OWN FILMS\n" + "\n".join(f"- {n}" for n in notes)).strip()
    return text


def _compact(obj):
    return json.dumps(obj, ensure_ascii=True, separators=(",", ":"))


def _sentences(v):
    return " ".join(str(v or "").split())


def _words(v):
    return len(str(v or "").split())


def _ask(name, guide, question, data, read, purse, ask):
    """One master ask: guide then question then the one JSON shape, one second try naming the faults, a single log line and None on any failure."""
    from whatifs import comicwrite as CW
    from whatifs.core import log
    step = STEP[guide]
    system = CW._prompt(book(guide), question, CW.ONLY_JSON)
    prompt = data if isinstance(data, str) else _compact(data)

    def one():
        why = ""
        if getattr(purse, "at", None): purse.direct = False
        for n in range(2):
            try:
                if getattr(purse, "at", None): purse.n = n
                body = prompt + (CW.AGAIN.format(why=why) if n else "")
                r = purse.call(ask or CW._door, step, system, body)
                if r is None:
                    raise ValueError("no answer")
                CW._quiet(r)
                d = CW._json(r)
                CW._quiet(d)
                out = read(d)
                if out is not None:
                    return out
                raise ValueError("the answer was empty")
            except Exception as e:
                if type(e).__name__ == "BatchLater":
                    raise      # an order is out: the film waits for it, nothing is asked twice
                why = str(e)[:240] or type(e).__name__
                if type(e).__name__ in ("Held", "Away"):
                    break
        raise RuntimeError(why or "the answer was empty")

    try:
        if CW.LATER is not None and getattr(purse, "ep", None):
            return CW.Book(str(purse.ep)).get(step, purse, one)
        return one()
    except Exception as e:
        if type(e).__name__ == "BatchLater":
            raise
        why = str(e)[:240] or type(e).__name__
        log(f"craft master {name} was not used: {why}", "WARN", getattr(purse, "ep", None))
        return None

def acting(paper, purse, ask=None, kind=""):
    """The acting master over the script lines: one call, checked, None on any failure."""
    from whatifs import paintplan as PP
    rows = PP._paper_shots(paper)
    script = []
    for r in rows:
        n = r.get("n")
        who = _sentences(r.get("who") or r.get("words") or "")
        say = _sentences(r.get("say") or r.get("words") or "")
        seen = _sentences(r.get("seen") or "")
        if not who and not seen:
            continue
        script.append({"line": n, "who": who, "words": say, "seen": seen})
    if not script:
        return None
    from whatifs.paintplan import FEELS
    shape = '{"lines": [{"line": 1, "feel": "one of the list", "whose": "the person", "eyes": "at most six words", "mouth": "at most six words", "body": "at most six words"}]}'
    q = ("STEP: THE ACTING MASTER. Read the lines below where a face or a body is seen and answer for each of those lines only. "
         "For each line give feel, one of: " + ", ".join(FEELS) + "; whose, the person whose face or body shows it; then eyes, mouth and body, each at most six words. "
         "Answer ONLY with this JSON:\n" + shape)

    got = {}

    def read(d):
        from whatifs import paintform as PF
        d = PF.bools(d)
        raw = d.get("lines") if isinstance(d, dict) else d
        if raw is None and isinstance(d, dict):
            raw = d.get("acting")
        if not isinstance(raw, list) or not raw:
            raise ValueError("the acting answer is no list of lines")
        want = {x["line"] for x in script}
        again = bool(got)
        out = []
        seen = set()
        for x in raw:
            n = PF.num(x.get("line")) if isinstance(x, dict) else None
            if isinstance(n, bool) or n not in want or n in seen:
                continue
            seen.add(n)
            row = {"line": n}
            for k in PARTS:
                row[k] = " ".join(_sentences(x.get(k)).split()[:6])
            row["feel"] = row["feel"].lower() if row["feel"].lower() in FEELS else ""
            out.append(row)
        got.update({x["line"]: x for x in out})      # M15: what was answered is kept; the second try is asked for the rest, and a part is taken
        if not got:      # K83: a guide for some of the lines or scenes is a guide: nobody is asked again for the rest
            missing = ", ".join(str(n) for n in sorted(want - set(got), key=str))
            raise ValueError(f"the acting answer answers {len(got)} of {len(want)} seen lines: give the lines {missing}")
        return {"lines": sorted(got.values(), key=lambda x: x["line"])}

    return _ask("acting", "ACTING", q + kind, {"lines": script}, read, purse, ask)


def _scenes_of(script, paper=None):
    from whatifs import paintplan as PP
    if isinstance(script, dict) and isinstance(script.get("scenes"), list) and script["scenes"]:
        out = []
        for i, s in enumerate(script["scenes"], 1):
            s = s if isinstance(s, dict) else {}
            out.append({"scene": int(s.get("scene") or s.get("n") or i),
                        "place": _sentences(s.get("place") or s.get("where") or ""),
                        "hour": _sentences(s.get("hour") or s.get("time") or ""),
                        "what": _sentences(s.get("what") or s.get("happens") or s.get("seen") or "")})
        return out
    rows = PP._paper_shots(script if paper is None else paper)
    out = []
    for r in rows:
        place = _sentences(r.get("place") or "")
        what = _sentences(r.get("seen") or r.get("say") or "")
        hour = _sentences(r.get("hour") or r.get("time") or "")
        if out and out[-1]["place"].lower() == place.lower() and out[-1]["hour"].lower() == hour.lower():
            if what:
                out[-1]["what"] = (out[-1]["what"] + " " + what).strip()
        else:
            out.append({"scene": len(out) + 1, "place": place, "hour": hour, "what": what})
    return out


def light(script, paper=None, purse=None, ask=None, kind=""):
    """The light master over the scenes: one call, checked, None on any failure."""
    scenes = _scenes_of(script, paper)
    if not scenes:
        return None
    shape = ('{"scenes": [{"scene": 1, "main": "from where, colour", "against": "colour", "sky": "what the sky does", '
             '"changes_at_line": 2, "changes_to": "the new light on that line"}]}')
    q = ("STEP: THE LIGHT MASTER. Read the scenes below and answer for each scene: one main light (from where and which colour), "
         "one colour against it, what the sky does, and the line at which the light changes and what it changes to. "
         "Answer ONLY with this JSON:\n" + shape)

    want = {x["scene"] for x in scenes}
    got = {}

    def read(d):
        from whatifs import paintform as PF
        d = PF.bools(d)
        raw = d.get("scenes") if isinstance(d, dict) else d
        if raw is None and isinstance(d, dict):
            raw = d.get("light")
        if not isinstance(raw, list) or not raw:
            raise ValueError("the light answer is no list of scenes")
        again = bool(got)
        out = []
        seen = set()
        for x in raw:
            k = PF.num(x.get("scene")) if isinstance(x, dict) else None
            if isinstance(k, bool) or k not in want or k in seen:
                continue
            row = {"scene": k}
            for key in ("main", "against", "sky", "changes_to"):
                row[key] = _sentences(x.get(key))
            if not all(row[key] for key in ("main", "against", "sky", "changes_to")):
                continue
            seen.add(k)
            at = PF.num(x.get("changes_at_line"))
            row["changes_at_line"] = at if isinstance(at, int) and not isinstance(at, bool) else 0
            out.append(row)
        got.update({x["scene"]: x for x in out})
        if not got:      # K83: a guide for some of the lines or scenes is a guide: nobody is asked again for the rest
            missing = ", ".join(str(n) for n in sorted(want - set(got)))
            raise ValueError(f"the light answer answers {len(got)} of {len(want)} scenes: give the scenes {missing}")
        return sorted(got.values(), key=lambda x: x["scene"])

    return _ask("light", "LIGHT", q + kind, {"scenes": scenes}, read, purse, ask)


def notes_text(notes):
    """The masters' answers as compact lines for the sheets and shots orders."""
    if not isinstance(notes, dict):
        return ""
    parts = []
    a = notes.get("acting")
    if isinstance(a, dict) and isinstance(a.get("lines"), list) and a["lines"]:
        parts.append("THE ACTING MASTER (faces, bodies and hands; a shot takes feel and whose of its line from here):\n" + "\n".join(
            f"line {x.get('line')}: feel {x.get('feel','')}; whose {x.get('whose','')}; eyes {x.get('eyes','')}; mouth {x.get('mouth','')}; body {x.get('body','')}"
            for x in a["lines"] if isinstance(x, dict)))
    l = notes.get("light")
    if isinstance(l, list) and l:
        parts.append("THE LIGHT MASTER (sky, weather and light):\n" + "\n".join(
            f"scene {x.get('scene')}: main {x.get('main','')}; against {x.get('against','')}; sky {x.get('sky','')}; changes at line {x.get('changes_at_line',0)} to {x.get('changes_to','')}"
            for x in l if isinstance(x, dict)))
    return "\n".join(parts)


def _seen_of(shot):
    seen = []
    for l in (shot or {}).get("layers") or []:
        if not isinstance(l, dict):
            continue
        for k in ("place", "alive", "face", "thing", "piece"):
            v = l.get(k)
            if isinstance(v, str) and v:
                seen.append(v)
        if isinstance(l.get("poses"), list):
            seen += [str(x) for x in l["poses"] if isinstance(x, str)]
    if (shot or {}).get("words"):
        seen.append(str(shot["words"]))
    return ", ".join(dict.fromkeys(seen))


def _views_heard(shot, t0):
    """Each view of a shot with the film second it begins, what stands in it and what really moves, for the ear."""
    out, at = [], float(t0); cuts = shot.get("cuts") if isinstance(shot.get("cuts"), list) and shot.get("cuts") else [shot]
    for v in cuts:
        if not isinstance(v, dict): continue
        moves = []
        for l in v.get("layers") or []:
            if not isinstance(l, dict): continue
            name = next((str(l[k]) for k in ("alive", "face", "thing", "stride") if isinstance(l.get(k), str)), "")
            if isinstance(l.get("poses"), list):
                when = l.get("when") if isinstance(l.get("when"), list) else []
                moves.append(" then ".join(f"{x}" + (f" at {at + float(when[i]):.2f}" if i < len(when) and isinstance(when[i], (int, float)) else "") for i, x in enumerate(l["poses"])))
            elif name and (l.get("to") or l.get("path") not in (None, "still")): moves.append(f"{name} {'crosses the picture' if l.get('to') else 'travels: ' + str(l.get('path'))}")
            elif isinstance(l.get("piece"), str): moves.append(str(l["piece"]))
        if isinstance(shot.get("flow"), dict): moves = [f"at {float(t0) + float(g.get('at') or 0):.2f} {g.get('does')}" for g in shot["flow"].get("goes") or [] if isinstance(g, dict)]      # a flowing scene: its deeds in their order
        out.append({"at": round(at, 2), "seen": _seen_of(v), "moves": "; ".join(moves)})
        at += float(v.get("secs") or 0) if isinstance(v.get("secs"), (int, float)) else 0.0
    return out


def _said_in(shot, paper):
    """The words of the lines a shot covers, or nothing."""
    rows = (paper or {}).get("shots") or (paper or {}).get("lines") or [] if isinstance(paper, dict) else paper if isinstance(paper, list) else []
    got = [str(rows[n - 1].get("say") or "") for n in shot.get("lines") or [] if isinstance(n, int) and not isinstance(n, bool) and 0 < n <= len(rows) and isinstance(rows[n - 1], dict)]
    return " ".join(x for x in got if x)[:240]


def _film_seconds(shots, by):
    """Are the times of a sound answer film seconds? Most of them lie inside their own shot then."""
    a = b = 0
    for s in shots:
        x = by.get(s.get("n")) if isinstance(s, dict) else None; t0 = float(s.get("t0") or 0) if isinstance(s, dict) else 0
        if not isinstance(x, dict) or t0 < .5: continue
        for h in x.get("hits") or []:
            t = h.get("t") if isinstance(h, dict) else None
            if isinstance(t, bool) or not isinstance(t, (int, float)): continue
            secs = float(s.get("secs") or 0); a += t0 - .06 <= t <= t0 + secs + .06; b += -.06 <= t <= secs + .06
    return a >= b and a > 0


def _sound_names():
    try:
        from whatifs import paintplan as PP
        return list(PP.hit_names())
    except Exception:
        return []


def _deed_shot(shot):
    """A shot whose hit is a deed: something flies or changes, or a figure moves through poses."""
    views = [shot] + [c for c in shot.get("cuts") or [] if isinstance(c, dict)]
    return any(isinstance(l, dict) and ("piece" in l or "poses" in l or "path" in l) for v in views for l in v.get("layers") or [])


def sound(shots, purse, ask=None, paper=None, kind=""):
    """The sound master after the shots: one call; returns the shots with checked hits, None on any failure. A fault never empties a shot: only an honest empty list does, and never on a deed."""
    if not isinstance(shots, list) or not shots:
        return None
    names = _sound_names()
    if not names:
        return None
    rows = []
    for s in shots:
        if not isinstance(s, dict):
            continue
        t0 = round(float(s.get("t0") or 0), 3); secs = round(float(s.get("secs") or 0), 3)
        rows.append({"n": s.get("n"), "t0": t0, "t1": round(t0 + secs, 3), "views": _views_heard(s, t0), "who": _sentences(s.get("words") or ""),
                     "says": _said_in(s, paper), "feel": str(s.get("feel") or ""), "hits": list(s.get("hits") or [])})
    shape = ('{"shots": [{"n": 1, "hits": [{"t": 12.4, "what": "one of the sound names"}]}]}')
    q = ("STEP: THE SOUND MASTER. Read the finished shots below. Give each shot at most three hits, each a sound name that exists "
         "and its second t in FILM seconds, between this shot's t0 and t1, on the frame where its cause is seen (views gives the second each view begins and what moves in it); nothing sounds over a short shouted word. An empty list only where the shot should truly be silent. "
         "SOUND NAMES: " + ", ".join(names) + ". Answer ONLY with this JSON:\n" + shape)

    def read(d):
        raw = d.get("shots") if isinstance(d, dict) else d
        if raw is None and isinstance(d, dict):
            raw = d.get("sound")
        if not isinstance(raw, list):
            raise ValueError("the sound answer is no list of shots")
        from whatifs import paintform as PF
        by, why = {}, None
        for x in raw:
            try:      # M15: a wrong entry costs that shot's sounds alone
                if not isinstance(x, dict):
                    raise ValueError("a sound answer is no table")
                n = PF.num(x.get("n"))
                if isinstance(n, bool) or not isinstance(n, int):
                    raise ValueError(f"sound shot {n!r}: n is no number")
                by[n] = x
            except ValueError as e:
                why = e
        if why and not by:
            raise why
        return by

    from whatifs import firsttry as FT
    by = _ask("sound", "SOUND", q + kind + (f"\n{said}" if (said := FT.taught("sound")) else ""), {"shots": rows}, read, purse, ask)
    if not isinstance(by, dict):
        return None
    dropped = []; have = set(names); film = _film_seconds(shots, by)      # the times shown are film seconds: an answer in shot seconds is still understood (28 Dec: every hit after the first shot was thrown away in silence)
    out = []
    for s in shots:
        if not isinstance(s, dict):
            out.append(s); continue
        s2 = json.loads(json.dumps(s))
        n = s2.get("n"); secs = float(s2.get("secs") or 0)
        x = by.get(n)
        if isinstance(x, dict) and isinstance(x.get("hits"), list):
            hits = []
            for h in x["hits"]:
                if not isinstance(h, dict):
                    continue
                what = str(h.get("what") or "")
                from whatifs import paintform as PF
                t = PF.num(h.get("t"))
                if what not in have or isinstance(t, bool) or not isinstance(t, (int, float)):
                    dropped.append("a hit named a sound that is not in the list")
                    continue
                t = float(t) - (float(s2.get("t0") or 0) if film else 0.0)
                if not (-.06 <= t <= secs + .06):
                    dropped.append("a hit time lay outside its shot")
                    continue
                hits.append({"t": round(float(s2.get("t0") or 0) + min(max(t, 0.0), max(0.0, secs - .02)), 3), "what": what})
                if len(hits) == 3:
                    break
            if hits or (not x["hits"] and not _deed_shot(s2)):
                s2["hits"] = hits
        out.append(s2)
    if dropped: FT.learn("sound", max(dropped, key=dropped.count), FT.film_of(purse))
    return out
