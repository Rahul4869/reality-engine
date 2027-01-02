"""WHAT THE 3D DIRECTOR IS TOLD SO THAT NO FILM LOOKS LIKE THE LAST: where viewers left our last films and what was on screen, what they showed already, and a look for everybody. See docs/CURRENT/SYSTEM.md."""
# Orders 2033/2034 (2 Jan 2027). Each film of the 3D kit keeps one small row (tab Stories, kind kitfilm): its shots [second, size, camera, place, deeds], places, sky, colours, looks and opening. The next director reads them
# beside the watching curves learning.long_curves keeps. Numbers and names of our own only; no ask, no money; nothing here ever holds a film.
from __future__ import annotations
import hashlib, json

from whatifs.core import S, log, now_utc, scrub

ROW = "kitfilm"
LAST, NOT_AGAIN, SHOTS_KEPT = 6, 5, 400      # films whose lost viewers are told; films whose places and looks are not to come again; shots kept of one film
PER_SHOT, SHOT_TOK, SPARE_TOK, LEAST_TOK = 3.0, 110, 3000, 8000      # a shot lasts about so long and takes so many tokens of the answer
COATS = ("#5c5a50", "#3f4754", "#6e5b43", "#48504a", "#57503f", "#54443c", "#45525c", "#7a3b32", "#2f4a63", "#556b4a", "#8a6d3b", "#4b3a52", "#9a8f7c", "#2e2e33")
LEGS = ("#33343a", "#3a3733", "#35363a", "#2f3036", "#4a4038", "#2b3442")
SKINS = ("#c08f74", "#cc9a7e", "#bd8a6c", "#d2a184", "#b98a70", "#8d5f45", "#e0b598")
HAIRS = ("#4a4038", "#3a2a20", "#33261f", "#6b4a2f", "#2b2422", "#8a7a66", "#1d1a19")
HATS = ("beanie", "cap", "ushanka", "hood")


def answer_tokens(seconds):
    """The room for the paper's answer, by the number of shots the story needs: never by what rupees are left, which the names of a grown kit eat."""
    return max(LEAST_TOK, int(float(seconds) / PER_SHOT) * SHOT_TOK + SPARE_TOK)

def places_of(paper):
    return [x for x in dict.fromkeys([paper.get("place"), *(s.get("in") for s in paper.get("shots") or [] if isinstance(s, dict))]) if x]

def shown(paper, v):
    """[[second, size, camera move, place, [deeds]]] of every shot: what was on screen, second by second."""
    from whatifs import kit3d as KT
    if paper.get("scene"): return []
    out = []
    for q in KT.timed(paper, KT.words_of(v), float(v["seconds"]))[0][:SHOTS_KEPT]:
        c = q["shot"].get("cam") if isinstance(q["shot"].get("cam"), dict) else {}; size = c.get("size") or ""
        out.append([round(q["a"], 1), str(size[0] if isinstance(size, list) and size else size)[:16], str(c.get("move") or "still")[:16], str(q["shot"].get("in") or paper.get("place") or "")[:40], sorted({d[2] for d in q["do"]})[:4]])
    return out

def _rows():
    """[(film, what its row holds)] of our 3D films, the newest first."""
    from whatifs import storyshort as ST
    out = []
    for r in ST.rows(ROW):
        try: d = json.loads(r.get("json") or "{}")
        except ValueError: continue
        if isinstance(d, dict): out.append((str(r.get("id")), str(r.get("ts") or ""), d))
    return [(i, d) for i, _t, d in sorted(out, key=lambda x: x[1], reverse=True)]

def keep(p, paper, v):
    """This film's row, for the directors after it."""
    from whatifs import setplan as SPL
    try:
        s = shown(paper, v); grown = (paper.get("grown") or {}).get("places") or {}
        moods = [d.get("mood") for d in grown.values() if isinstance(d.get("mood"), dict)]
        d = {"shots": s, "places": places_of(paper), "sky": sorted({f"{m.get('time')} {m.get('weather')}" for m in moods}), "colours": sorted({str(m.get("key")) for m in moods if m.get("key")}),
             "looks": [" ".join(str(x) for x in (k.get("coat"), k.get("hair"), k.get("hat")) if x) for c in (paper.get("cast") or {}).values() if isinstance(c, dict) and isinstance(k := c.get("look"), dict)][:8],
             "coats": [k.get("coat") for c in (paper.get("cast") or {}).values() if isinstance(c, dict) and isinstance(k := c.get("look"), dict) and k.get("coat")][:8], "open": [x[1:4] for x in s[:3]]}
        SPL._row(ROW, p["id"], now_utc(), json=json.dumps(d, separators=(",", ":")))
    except Exception as x: log(f"kitfresh: what this film shows was not kept ({type(x).__name__}: {scrub(x)[:100]})", "WARN", p.get("id"))

def _lost():
    """Where viewers left our last films, and what was on screen then."""
    from whatifs import longlearn as LL
    films, out = LL.films(), []
    for fid, d in _rows():
        c = LL.curve_of(films.get(fid) or {}); at = c.get("s")
        if not isinstance(at, (int, float)): continue
        on = next((x for x in reversed(d.get("shots") or []) if x[0] <= at), None)
        if not on: continue
        out.append(f"- at {LL.mmss(at)} most viewers left; on screen then: a {on[1] or 'plain'} shot, camera {on[2]}, place {on[3]}, " + (f"doing {', '.join(on[4])}" if on[4] else "nobody doing anything"))
        if len(out) >= LAST: break
    return out

def _again():
    """What our last films showed already."""
    got = [d for _i, d in _rows()[:NOT_AGAIN]]
    if not got: return []
    each = lambda k: list(dict.fromkeys(x for d in got for x in d.get(k) or []))
    out = [f"{name}: {', '.join(each(k))}" for name, k in (("places", "places"), ("time and weather", "sky"), ("light colours", "colours"), ("looks", "looks")) if each(k)]
    opens = ["a " + " then ".join(f"{s} {m} on {p}" for s, m, p in d["open"]) for d in got if d.get("open")]
    return out + ([f"opening shots: {'; '.join(opens)}"] if opens else [])

def director(p):
    """The lines for the director of this film ("" when there is nothing yet)."""
    out = []
    if S("KIT_FRESH_ON", bool): out.append(LOOKS)
    for on, head, fn in ((S("KIT_LESSONS_ON", bool), "WHERE OUR LAST FILMS LOST VIEWERS (film differently at such places: pace, camera, something happening):", _lost), (S("KIT_FRESH_ON", bool), "NOT AGAIN, our last films showed these already; choose other places, light, colours, looks and another opening:", _again)):
        if not on: continue
        try:
            got = fn()
            if got: out.append(head + "\n" + "\n".join(got))
        except Exception as x: log(f"kitfresh: the last films were not read ({type(x).__name__}: {scrub(x)[:100]})", "WARN", p.get("id"))
    return "\n\n".join(out)

def climate_lines(grown):
    """The climate of the film's own places, for its writer."""
    out = [f"{n}: " + ", ".join(f"{k} {c[k]}" for k in ("cold", "floor", "dress") if k in c) for n, d in (grown.get("places") or {}).items() if isinstance(c := d.get("climate"), dict)]
    return "CLIMATE of the places, dress and let breathe accordingly: " + "; ".join(out) if out else ""

LOOKS = "EVERY person of the film stands in the head's \"cast\" with a \"look\" (coat, legs, skin, hair, and a hat where it is cold), each one different from the others: nobody is left without."

def dress(p, paper):
    """A look is compulsory: who the writer left without one gets it here, by the film and the name, never one of the last films' coats. What the writer wrote stands."""
    if not S("KIT_FRESH_ON", bool): return paper
    grown = (paper.get("grown") or {}).get("places") or {}; cold = any(not isinstance((grown.get(n) or {}).get("climate"), dict) or grown[n]["climate"].get("cold") for n in places_of(paper))
    groups = {k: v for k, v in (paper.get("groups") or {}).items() if isinstance(v, list)}; cast = paper["cast"] if isinstance(paper.get("cast"), dict) else {}
    people = dict.fromkeys(str(n) for x in [*cast, *(k for s in paper.get("shots") or [] if isinstance(s, dict) and isinstance(s.get("who"), dict) for k in s["who"])] for n in groups.get(x, [x]) if str(n) not in (paper.get("things") or {}))
    try: old = {c for _i, d in _rows()[:3] for c in d.get("coats") or []}
    except Exception: old = set()
    coats = [c for c in COATS if c not in old] or list(COATS)
    for k, n in enumerate(people):
        h = hashlib.md5(f"{p['id']}|{n}".encode()).digest(); c = cast.get(n) if isinstance(cast.get(n), dict) else {}; look = dict(c.get("look") if isinstance(c.get("look"), dict) else {})
        if look.get("coat"): continue
        for key, pool, i in (("coat", coats, k), ("legs", LEGS, 0), ("skin", SKINS, 0), ("hair", HAIRS, 0)): look.setdefault(key, pool[(h[len(key)] + i) % len(pool)])
        if cold and h[0] % 3: look.setdefault("hat", HATS[h[1] % len(HATS)])
        cast[n] = dict(c, look=look)
    if cast: paper["cast"] = cast
    return paper
