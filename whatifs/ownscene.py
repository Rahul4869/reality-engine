"""Writes hand-typed-style own scenes for a stage film's great moments: pick, brief, guard, try in node, mend once, lay or leave plain. See docs/CURRENT/SYSTEM.md."""
import json, math, os, re, shutil, subprocess, tempfile

from whatifs import stagerows as SR

STAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage")
FPS = 25
ASK_USD = 0.02
LOOK_USD = 0.01
MAX_JS = 9000
MIN_SEC, MAX_SEC = 1.5, 6.0
_LISTED_IMPORTS = ("./motion.js", "./daykit.js", "./rope.js", "./shapes.js", "./kit.js", "./things.js",
                   "./things_big.js", "./animals.js", "./people_crowd.js", "./own_leaf.js", "./own_pad.js")
ALLOWED_IMPORTS = tuple(x for x in _LISTED_IMPORTS if os.path.isfile(os.path.join(STAGE, os.path.basename(x))))
_CALM = {"idle", "listen", "hold", "sit", "talk"}
_SYN = {"grab": "take", "grabs": "take", "grabbed": "take", "snatch": "take", "snatches": "take", "snatched": "take",
        "seize": "take", "seizes": "take", "seized": "take", "shut": "shut", "shuts": "shut", "shutting": "shut",
        "close": "shut", "closes": "shut", "closed": "shut", "tips": "tip", "tipped": "tip", "tipping": "tip",
        "melt": "melt", "melts": "melt", "melting": "melt", "melted": "melt", "age": "age", "ages": "age",
        "aged": "age", "aging": "age", "ageing": "age", "jump": "jump", "jumps": "jump", "jumped": "jump",
        "leap": "jump", "leaps": "jump", "leaped": "jump", "sink": "sink", "sinks": "sink", "sank": "sink",
        "sinking": "sink", "fall": "fall", "falls": "fall", "fell": "fall", "falling": "fall", "slip": "fall",
        "slips": "fall", "slipped": "fall", "tear": "tear", "tears": "tear", "tore": "tear", "torn": "tear",
        "fly": "fly", "flies": "fly", "flew": "fly", "scatter": "scatter"}
_ACT_WORDS = set(SR.ACTIONS) | set(_SYN)


def _plain(w):
    return "".join(c for c in str(w or "").lower() if c.isalnum())


def _say_words(lines, i):
    if not isinstance(lines, list) or not (0 <= i < len(lines)) or not isinstance(lines[i], dict):
        return []
    return str(lines[i].get("say") or "").split()


def _clock_words(lines, clock):
    """Words of the clock with their line and speaker; estimated at 0.34 s a word where the clock has none."""
    words = []
    if isinstance(clock, dict) and isinstance(clock.get("words"), list) and clock["words"]:
        ranges = clock.get("lines") if isinstance(clock.get("lines"), list) else []
        for k, w in enumerate(clock["words"]):
            ln = next((i for i, r in enumerate(ranges) if isinstance(r, dict) and r.get("first") is not None and int(r["first"]) <= k <= int(r["last"])), None)
            who = ""
            if ln is not None and 0 <= ln < len(lines or []) and isinstance(lines[ln], dict):
                who = str(lines[ln].get("who") or "").lower()
            elif isinstance(ranges[ln], dict) if ln is not None else False:
                who = str(ranges[ln].get("who") or "").lower()
            try:
                words.append({"w": str(w.get("w") or ""), "t0": float(w["t0"]), "t1": float(w["t1"]), "line": ln, "who": who})
            except (TypeError, ValueError, KeyError):
                continue
        if words:
            return words
    t = 0.0
    for i, ln in enumerate(lines or []):
        who = str(ln.get("who") or "").lower() if isinstance(ln, dict) else ""
        for w in _say_words(lines, i):
            words.append({"w": w, "t0": round(t, 3), "t1": round(t + 0.34, 3), "line": i, "who": who}); t += 0.34
    return words


def _line_span(words, lines, i):
    mine = [w for w in words if w.get("line") == i]
    if mine:
        return mine[0]["t0"], mine[-1]["t1"]
    if 0 <= i < len(lines or []):
        prev = [w["t1"] for w in words if w.get("line") is not None and w["line"] < i]
        a = prev[-1] if prev else 0.0
        return a, a + 0.34 * max(1, len(_say_words(lines, i)))
    return 0.0, 0.0


def _spans(rows, lines, clock):
    """[(from, to)] seconds of every row on the clock: a row starts on its word, the last ends at the clock end."""
    words = _clock_words(lines, clock)
    end = words[-1]["t1"] if words else 0.0
    starts = []
    for r in rows or []:
        if not isinstance(r, dict):
            starts.append(end); continue
        li = r.get("line")
        if not isinstance(li, int) or not (0 <= li < len(lines or [])):
            starts.append(words[-1]["t0"] if words else 0.0); continue
        a, _b = _line_span(words, lines, li)
        mine = [w for w in words if w.get("line") == li]
        wd = r.get("word") if isinstance(r.get("word"), int) else 0
        starts.append(mine[min(max(wd, 0), len(mine) - 1)]["t0"] if mine and wd < len(mine) else a)
    out = []
    for i, a in enumerate(starts):
        b = starts[i + 1] if i + 1 < len(starts) else end
        out.append((round(a, 3), round(max(b, a), 3)))
    return out, words


def _moments_of(spine):
    if not isinstance(spine, dict):
        return []
    got = spine.get("moments") or (spine.get("paper") or {}).get("moments") if isinstance(spine.get("paper"), dict) else spine.get("moments")
    return [m for m in got or [] if isinstance(m, dict)]


def _marks(lines, spine):
    """{line: tier-1 score} from the paper's moments and the lines' own marks (stagesound.moments, filmlaws.named)."""
    score = {}
    try:
        from whatifs import stagesound as SS
        every = SS.moments(spine) if isinstance(spine, dict) else []
    except Exception:
        every = _moments_of(spine)
    for m in every:
        if isinstance(m.get("line"), int):
            score[m["line"]] = score.get(m["line"], 0) + 10
    for i, ln in enumerate(lines or []):
        if not isinstance(ln, dict):
            continue
        s = 0
        if ln.get("climax"):
            s += 8
        if isinstance(ln.get("moment"), dict) or ln.get("moment") is True or ln.get("big"):
            s += 7
        if ln.get("strike"):
            s += 6
        if ln.get("answer"):
            s += 3
        if ln.get("story_end"):
            s += 3
        if ln.get("opening"):
            s += 2
        if ln.get("stake") or ln.get("power"):
            s += 2
        if s:
            score[i] = score.get(i, 0) + s
    if isinstance(spine, dict):
        paper = spine.get("paper") if isinstance(spine.get("paper"), dict) else spine
        for key, pts in (("climax", 8), ("answer", 3), ("story_end", 3)):
            if isinstance(paper.get(key), int):
                score[paper[key]] = score.get(paper[key], 0) + pts
        opening = paper.get("opening")
        if isinstance(opening, dict):
            for v in opening.values():
                if isinstance(v, int):
                    score[v] = score.get(v, 0) + 2
    return score, every


def _phrase_map():
    out = {}
    for alias, canon in SR.THING_ALIASES.items():
        out[alias.lower()] = canon
    for name in SR.STAGE_THINGS:
        spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", str(name)).lower()
        out[spaced] = name
        out[str(name).lower()] = name
    return out


def _named_things(text):
    low = " " + re.sub(r"[^a-z0-9 ]", " ", str(text or "").lower()) + " "
    low = re.sub(r"\s+", " ", low)
    got = []
    for phrase, canon in sorted(_phrase_map().items(), key=lambda kv: -len(kv[0])):
        if f" {phrase} " in low or f" {phrase}s " in low:
            if canon not in got:
                got.append(canon)
    return got


def _named_acts(text):
    toks = [re.sub(r"[^a-z]", "", w.lower()) for w in str(text or "").split()]
    got = []
    for w in toks:
        if w in _ACT_WORDS:
            canon = _SYN.get(w, w)
            if canon not in [g[1] for g in got]:
                got.append((w, canon))
    return got


def _shown(row):
    things = set()
    for t in row.get("things") or []:
        if isinstance(t, dict) and t.get("what"):
            things.add(SR.thing_name(t["what"]))
    for p in row.get("who") or []:
        if isinstance(p, dict):
            for k in ("holds", "target"):
                if p.get(k):
                    things.add(SR.thing_name(p[k]))
            if p.get("faces") and p["faces"] not in ("you",) + tuple(SR.GAZE_WORDS):
                things.add(SR.thing_name(p["faces"]))
    cam = row.get("camera") if isinstance(row.get("camera"), dict) else {}
    if cam.get("on") and cam["on"] != "all":
        things.add(SR.thing_name(cam["on"]))
    try:
        e = SR.catalogue().get(row.get("set") or row.get("place") or "") or {}
        things |= set(e.get("things") or [])
    except Exception:
        pass
    acts = set()
    for p in (row.get("who") or []) + (row.get("beats") or []):
        if isinstance(p, dict) and p.get("action"):
            acts.add(SR.ACTION_ALIASES.get(p["action"], p["action"]))
    return things, acts


def _row_fault_bonus(rows, lines):
    """stagewrite.row_faults naming a target, face or camera subject that is not in the picture: a named-not-shown tell."""
    bonus = [0] * len(rows)
    try:
        from whatifs import stagewrite as SW
        rooms, seen = [], set()
        for r in rows:
            if isinstance(r, dict) and r.get("place") and r["place"] not in seen:
                seen.add(r["place"]); rooms.append({"place": r["place"], "set": r.get("set") or r["place"]})
        people = set(SR.CAST_TEXT) | {str(p.get("person") or "").lower() for r in rows if isinstance(r, dict) for p in r.get("who") or [] if isinstance(p, dict)}
        people |= {str(ln.get("who") or "").lower() for ln in lines or [] if isinstance(ln, dict) and ln.get("who")}
        for i, r in enumerate(rows):
            if not isinstance(r, dict):
                continue
            for f in SW.row_faults(r, lines, people, rooms):
                if "is not in the picture" in f or "is not in the picture or the room" in f:
                    bonus[i] += 2
    except Exception:
        pass
    return bonus


def _first_sentence(text):
    t = " ".join(str(text or "").split()).strip()
    if not t:
        return ""
    m = re.search(r"[.!?](\s|$)", t)
    if m:
        t = t[:m.start() + 1]
    if t[-1] not in ".!?":
        t += "."
    elif t.endswith(("!", "?")):
        t = t[:-1] + "."
    return t


def _word_time(words, line_i, mark):
    mine = [w for w in words if w.get("line") == line_i]
    if not mine:
        return None
    if isinstance(mark, dict):
        mark = mark.get("word")
    if isinstance(mark, str) and mark.strip() and not mark.strip().isdigit():
        hit = next((w["t0"] for w in mine if _plain(w["w"]) == _plain(mark)), None)
        return hit if hit is not None else mine[-1]["t1"]
    if isinstance(mark, int) and 0 <= mark < len(mine):
        return mine[mark]["t0"]
    return mine[0]["t0"]


def pick(rows, lines, clock, spine, most=6):
    """The film's great moments by code alone: paper hits and turns first, then a named thing or act the row does not show, then the biggest gag."""
    try:
        return _pick(rows, lines, clock, spine, most)
    except Exception:
        return []


def _pick(rows, lines, clock, spine, most=6):
    rows = list(rows or []); lines = list(lines or [])
    spans, words = _spans(rows, lines, clock)
    marks, every = _marks(lines, spine)
    moment_at = {m["line"]: m for m in every if isinstance(m.get("line"), int)}
    bonus = _row_fault_bonus(rows, lines)
    cands = []
    for i, r in enumerate(rows):
        if not isinstance(r, dict) or r.get("own") or r.get("kind") == "insert" or not (r.get("who") or []):
            continue
        for group in ((i,), (i, i + 1)):
            if group[-1] >= len(rows):
                continue
            if any(not isinstance(rows[g], dict) or rows[g].get("own") or rows[g].get("kind") == "insert" or not (rows[g].get("who") or []) for g in group):
                continue
            a, b = spans[group[0]][0], spans[group[-1]][1]
            dur = b - a
            if not (MIN_SEC - 1e-6 <= dur <= MAX_SEC + 1e-6):
                continue
            if len(group) == 2:
                g0, g1 = rows[group[0]], rows[group[1]]
                if g0.get("place") != g1.get("place") or (g0.get("set") or g0.get("place")) != (g1.get("set") or g1.get("place")):
                    continue
                p0 = {p.get("person") for p in g0.get("who") or [] if isinstance(p, dict)}
                p1 = {p.get("person") for p in g1.get("who") or [] if isinstance(p, dict)}
                if not p0 or p0 != p1:
                    continue
            line_ids = []
            for g in group:
                li = rows[g].get("line")
                if not isinstance(li, int) or not (0 <= li < len(lines)) or li not in line_ids:
                    if isinstance(li, int) and 0 <= li < len(lines):
                        line_ids.append(li)
            if not line_ids or any(isinstance(lines[li], dict) and lines[li].get("still") for li in line_ids):
                continue
            t1 = sum(marks.get(li, 0) for li in line_ids)
            named_t, named_a, t2 = [], [], bonus[group[0]] + sum(bonus[g] for g in group[1:])
            for li in line_ids:
                ln = lines[li] if isinstance(lines[li], dict) else {}
                shown_t, shown_a = set(), set()
                for g in group:
                    if rows[g].get("line") == li or len(group) == 1:
                        st, sa = _shown(rows[g]); shown_t |= st; shown_a |= sa
                for canon in _named_things(" ".join(str(ln.get(k) or "") for k in ("say", "seen", "shown"))):
                    if canon not in shown_t and canon not in named_t:
                        named_t.append(canon)
                for _w, canon in _named_acts(" ".join(str(ln.get(k) or "") for k in ("say", "seen"))):
                    if canon not in shown_a and canon not in [c for _x, c in named_a]:
                        named_a.append((_w, canon))
            t2 += 2 * min(3, len(named_t)) + 2 * min(3, len(named_a))
            t3 = 0
            for li in line_ids:
                ln = lines[li] if isinstance(lines[li], dict) else {}
                joke = ln.get("joke") if isinstance(ln.get("joke"), int) else 0
                if joke:
                    t3 += 5 + joke
                if str(ln.get("felt") or "").lower() in ("wonder", "warm"):
                    t3 += 2
                if ln.get("hurt"):
                    t3 += 1
                acts = {p.get("action") for g in group for p in rows[g].get("who") or [] if isinstance(p, dict)}
                if acts & {"fall", "jump", "hit", "run", "dive", "throw", "panic", "celebrate", "stop_short"}:
                    t3 += 2 if joke or ln.get("felt") else 0
            if len(group) == 2 and sum(marks.get(li, 0) for li in line_ids) >= 6:
                t1 += 1
            if t1:
                tier, score = 1, t1
            elif t2:
                tier, score = 2, t2
            elif t3:
                tier, score = 3, t3
            else:
                continue
            persons = []
            for g in group:
                for p in rows[g].get("who") or []:
                    if isinstance(p, dict) and p.get("person") and p["person"] not in persons:
                        persons.append(p["person"])
            subject = None
            for li in line_ids:
                who = str((lines[li] or {}).get("who") or "").lower()
                subject = next((p for p in persons if p.lower() == who), None)
                if subject:
                    break
            if not subject:
                on = (rows[group[0]].get("camera") or {}).get("on")
                subject = on if on in persons else (persons[0] if persons else "hero")
            hit = None
            for li in line_ids:
                if li in moment_at:
                    hit = _word_time(words, li, moment_at[li]); break
                if marks.get(li):
                    hit = _word_time(words, li, (lines[li] or {}).get("moment")); break
            if hit is None and named_a:
                w0 = named_a[0][0]
                for li in line_ids:
                    hit = next((w["t0"] for w in words if w.get("line") == li and _plain(w["w"]) == _plain(w0)), None)
                    if hit is not None:
                        break
            if hit is None:
                hit = a
            cands.append({"rows": list(group), "lines": line_ids, "tier": tier, "score": score, "start": a, "dur": dur,
                          "hit": min(max(hit - a, 0.0), dur), "subject": subject, "named_t": named_t, "named_a": named_a})
    cands.sort(key=lambda c: (c["tier"], -c["score"], c["start"], -len(c["rows"])))
    chosen, used_rows, used_lines = [], set(), set()
    for c in cands:
        if len(chosen) >= max(0, int(most or 0)):
            break
        if any(g in used_rows or (g - 1) in used_rows or (g + 1) in used_rows for g in c["rows"]):
            continue
        if any(li in used_lines for li in c["lines"]):
            continue
        chosen.append(c); used_rows.update(c["rows"]); used_lines.update(c["lines"])
    chosen.sort(key=lambda c: c["start"])
    out = []
    for n, c in enumerate(chosen, 1):
        say = " ".join(str((lines[li] or {}).get("say") or "").strip() for li in c["lines"])
        must = ""
        for li in c["lines"]:
            must = _first_sentence((lines[li] or {}).get("seen") or "")
            if must:
                break
        if not must:
            for g in c["rows"]:
                w = str(rows[g].get("wants") or "").strip()
                if len(w) >= 12:
                    must = _first_sentence(w); break
        if not must and (c["named_t"] or c["named_a"]) and say.strip():
            must = f"The viewer sees this happen: {_first_sentence(say)}"
        if not must and c["named_t"]:
            must = f"The viewer sees the {c['named_t'][0]} in full view while the line is spoken."
        if not must:
            act = next((p.get("action") for g in c["rows"] for p in rows[g].get("who") or [] if isinstance(p, dict) and p.get("action") not in _CALM), "talk")
            must = f"The viewer sees {c['subject']} do {act} while the line is spoken."
        out.append({"name": f"w{n}", "rows": c["rows"], "say": " ".join(say.split()), "must": _first_sentence(must),
                    "sec": round(c["dur"], 3), "hit": round(c["hit"], 3), "subject": c["subject"]})
    return out


_PLACES = {}
_HEIGHTS = {}

def _fmt_xy(v):
    try:
        return "[" + ", ".join("%g" % float(x) for x in v) + "]"
    except Exception:
        return str(v)


def _node_place(setname):
    if setname in _PLACES:
        return _PLACES[setname]
    got = None
    place_file = os.path.join(STAGE, f"place_{setname}.js")
    if shutil.which("node") and os.path.isfile(place_file):
        stub = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?1:k==='height'?1:k==='measureText'?()=>({width:10}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
                "globalThis.document={createElement:()=>({width:2,height:2,getContext:()=>stub(),style:{},addEventListener(){}})};")
        pc_uri = json.dumps("file://" + os.path.join(STAGE, "people_crowd.js"))
        place_uri = json.dumps("file://" + place_file)
        code = (stub + "const PC=await import(" + pc_uri + ");"
                " const M=await import(" + place_uri + "); const K=M.place();"
                " const atOf=w=>w&&(w.at||(w.root&&w.root.position?w.root.position.toArray():null));"
                " const seats=[]; for(const [n,s] of Object.entries(K.spots||{})) if(s.seat) seats.push({name:n,at:s.seat,yaw:s.yaw||0});"
                " try{ for(const s of PC.seatsOf(" + json.dumps(setname) + ")) seats.push({name:'seat',at:[s.x,s.y,s.z],yaw:s.yaw||0}); }catch(e){}"
                " console.log(JSON.stringify({spots:K.spots||{},views:Object.fromEntries(Object.entries(K.views||{}).map(([n,v])=>[n,{p:v.p,look:v.look,fov:v.fov}])),"
                " put:K.put||{},walls:K.walls||{},things:Object.fromEntries(Object.entries(K.things||{}).map(([n,w])=>[n,{at:atOf(w),root:!!w.root,open:typeof w.open==='function'}])),inside:K.inside||null,seats}));")
        try:
            r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60, cwd=STAGE)
            if r.returncode == 0 and r.stdout.strip():
                got = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            got = None
    if got is None:
        try:
            e = SR.catalogue().get(setname) or {}
        except Exception:
            e = {}
        xy = e.get("xy") or {}
        got = {"spots": {n: {"x": xy.get(n, [0, 0])[0], "z": xy.get(n, [0, 0])[1], "yaw": 0, "what": (e.get("spots") or {}).get(n, "")} for n in (e.get("spots") or {})},
               "views": {}, "put": {n: None for n in e.get("put") or []}, "walls": {n: None for n in e.get("walls") or []},
               "things": {n: {"at": None, "root": False, "open": False} for n in e.get("things") or []}, "inside": e.get("inside"), "seats": []}
    _PLACES[setname] = got
    return got


def _heights(names):
    want = [n for n in dict.fromkeys(names) if n not in _HEIGHTS]
    if want and shutil.which("node"):
        stub = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?1:k==='height'?1:k==='measureText'?()=>({width:10}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
                "globalThis.document={createElement:()=>({width:2,height:2,getContext:()=>stub(),style:{},addEventListener(){}})};")
        code = (stub + f"const P=await import({json.dumps('file://' + os.path.join(STAGE, 'people.js'))});"
                f" try{{ await import({json.dumps('file://' + os.path.join(STAGE, 'people_more.js'))}); }}catch(e){{}}"
                " const out={}; for(const n of D.names){ try{ const f=P.person(n); out[n]={{k:f.k,eyeY:f.eyeY,height:1.82*f.k}}; }catch(e){} } console.log(JSON.stringify(out))")
        code = code.replace("D.names", json.dumps(want))
        try:
            r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60, cwd=STAGE)
            if r.returncode == 0 and r.stdout.strip():
                for n, v in json.loads(r.stdout.strip().splitlines()[-1]).items():
                    _HEIGHTS[n] = v
        except Exception:
            pass
    fallback = {"hero": 1.0, "you": 1.0, "nina": 0.955, "grubb": 1.1, "driver": 0.945, "lady": 0.8, "father": 1.03,
                "brother": 1.05, "girl": 0.68, "doctor": 0.99, "hero_old": 0.97, "plain": 0.98, "mayor": 1.03}
    for n in want:
        if n not in _HEIGHTS:
            k = fallback.get(str(n).split("#")[0], 1.0)
            _HEIGHTS[n] = {"k": k, "eyeY": 1.49 * k, "height": 1.82 * k}
    return {n: _HEIGHTS[n] for n in names if n in _HEIGHTS}


def _system():
    parts = []
    for name in ("own_rules.txt", "own_example.js", "own_chair.js", "own_boat.js", "own_fish.js"):
        with open(os.path.join(STAGE, name), encoding="utf-8") as f:
            parts.append("\n".join(l for l in f.read().strip("\n").split("\n") if not l.startswith("export const pictures")))      # painted pictures are never the writer's to export (the guard refuses them)
    return "\n\n".join(parts) + "\n"


def brief(moment, rows, lines, clock, place):
    """(system, user) for one moment: the cached rules and examples, then the words, the must, the people, the room, the plain deed, the seconds and the row camera."""
    rows = list(rows or []); lines = list(lines or [])
    spans, words = _spans(rows, lines, clock)
    grp = [g for g in moment.get("rows") or [] if isinstance(g, int) and 0 <= g < len(rows)]
    if not grp:
        grp = [0] if rows else []
    start = spans[grp[0]][0] if grp else 0.0
    end = spans[grp[-1]][1] if grp else start + float(moment.get("sec") or 0)
    setname = place if isinstance(place, str) and place else ((rows[grp[0]].get("set") or rows[grp[0]].get("place")) if grp else "kitchen")
    pd = _node_place(setname)
    persons = []
    for g in grp:
        for p in rows[g].get("who") or []:
            if isinstance(p, dict) and p.get("person") and p["person"] not in persons:
                persons.append(p["person"])
    heights = _heights(persons)
    out = []
    out.append("THE WORDS SPOKEN (seconds counted from the moment's start)")
    said = [w for w in words if start - 1e-6 <= w["t0"] < end - 1e-9 or (w.get("line") in {rows[g].get("line") for g in grp} and start <= w["t0"] < end)]
    if not said:
        said = [w for w in words if start <= w["t0"] < end]
    for w in said:
        out.append(f"{w['t0'] - start:.2f}-{w['t1'] - start:.2f} {w.get('who') or 'narrator'}: {w['w']}")
    if not said:
        out.append(moment.get("say") or "")
    out.append(f"\nWHAT MUST BE SEEN\n{moment.get('must') or ''}")
    out.append("\nWHO IS IN IT (id, height, start spot in metres)")
    for name in persons:
        h = heights.get(name) or {}
        first = next((rows[g] for g in grp if any(isinstance(p, dict) and p.get("person") == name for p in rows[g].get("who") or [])), None)
        bits = []
        if first:
            mine = next((p for p in first.get("who") or [] if isinstance(p, dict) and p.get("person") == name), {})
            spot = mine.get("spot"); s = (pd.get("spots") or {}).get(spot) or {}
            where = f"spot {spot} at ({'%g' % s.get('x', 0)}, {'%g' % s.get('z', 0)}) yaw {'%g' % s.get('yaw', 0)}" if spot else "spot unknown"
            bits.append(where)
            if mine.get("to_spot"):
                ts = (pd.get("spots") or {}).get(mine["to_spot"]) or {}
                bits.append(f"to spot {mine['to_spot']} at ({'%g' % ts.get('x', 0)}, {'%g' % ts.get('z', 0)})")
            bits.append(f"plain deed {mine.get('action')} target {mine.get('target')} holds {mine.get('holds')}")
        out.append(f"- {name}: height about {'%g' % round(h.get('height', 1.82), 2)} m (k {'%g' % h.get('k', 1)}), " + "; ".join(bits))
    out.append(f"\nTHE PLACE {setname} (spots, surfaces and seats with coordinates)")
    for n, s in (pd.get("spots") or {}).items():
        seat = f" seat {_fmt_xy(s['seat'])}" if isinstance(s, dict) and s.get("seat") else ""
        out.append(f"spot {n}: x {'%g' % s.get('x', 0)}, z {'%g' % s.get('z', 0)}, yaw {'%g' % s.get('yaw', 0)}, what {s.get('what') or ''}{seat}")
    for n, v in (pd.get("put") or {}).items():
        out.append(f"surface {n}: {_fmt_xy(v) if v is not None else '(named in the place file)'}")
    for n, v in (pd.get("walls") or {}).items():
        if isinstance(v, dict) and v.get("x") is not None:
            out.append(f"wall {n}: [{'%g' % v.get('x')}, {'%g' % v.get('y', 0)}, {'%g' % v.get('z', 0)}] yaw {'%g' % v.get('yaw', 0)}")
        else:
            out.append(f"wall {n}")
    for s in pd.get("seats") or []:
        out.append(f"seat {s.get('name')}: {_fmt_xy(s.get('at'))} yaw {'%g' % s.get('yaw', 0)}")
    if not (pd.get("seats")):
        out.append("seats: none named for this place")
    if pd.get("inside"):
        out.append(f"inside box [x0,x1,y0,y1,z0,z1]: {_fmt_xy(pd['inside'])} (the front at z1 is open)")
    out.append("\nTHINGS IN REACH (by the names the stage knows)")
    reach = []
    for g in grp:
        for t in rows[g].get("things") or []:
            if isinstance(t, dict) and t.get("what"):
                c = SR.thing_name(t["what"])
                if c not in reach:
                    reach.append(c)
        for p in rows[g].get("who") or []:
            if isinstance(p, dict):
                for k in ("holds", "target"):
                    if p.get(k):
                        c = SR.thing_name(p[k])
                        if c not in reach:
                            reach.append(c)
    for n in (pd.get("things") or {}):
        if n not in reach:
            reach.append(n)
    for n in list((pd.get("put") or {})) + list((pd.get("walls") or {})):
        if n not in reach:
            reach.append(n)
    out.append(", ".join(reach) or "none")
    out.append("\nTHE ROW'S PLAIN DEED (the fallback if your file is not used)")
    for gi, g in enumerate(grp):
        r = rows[g]
        who_txt = "; ".join(f"{p.get('person')} {p.get('action')} from {p.get('spot')}" + (f" to {p.get('to_spot')}" if p.get("to_spot") else "") + f" target {p.get('target')} holds {p.get('holds')} faces {p.get('faces')} face {p.get('face')}" for p in r.get("who") or [] if isinstance(p, dict))
        things_txt = ", ".join(f"{t.get('what')} at {t.get('at')}" + (f" text {t.get('text')!r}" if t.get("text") else "") for t in r.get("things") or [] if isinstance(t, dict))
        out.append(f"row {gi} (at {spans[g][0] - start:.2f} s): {who_txt}; things: {things_txt or 'none'}; wants: {r.get('wants')}")
    out.append(f"\nSECONDS\nDuration {end - start:.2f} seconds (the moment's sec is {moment.get('sec')}). Rows start at " + ", ".join(f"{spans[g][0] - start:.2f} s" for g in grp) + ".")
    out.append("\nTHE CAMERA THE ROW WOULD HAVE")
    for gi, g in enumerate(grp):
        r = rows[g]; cam = r.get("camera") if isinstance(r.get("camera"), dict) else {}
        view = (pd.get("views") or {}).get(cam.get("view") or "front") or {}
        view_txt = f"; place view p {_fmt_xy(view['p'])} look {_fmt_xy(view['look'])} fov {view.get('fov')}" if view.get("p") else ""
        out.append(f"row {gi}: view {cam.get('view')} on {cam.get('on')} size {cam.get('size')} move {cam.get('move')}{view_txt}")
    return _system(), "\n".join(out) + "\n"


def clean(answer):
    """The JS in an answer: out of its code fence, and out from under the words around it."""
    if not isinstance(answer, str):
        return ""
    text = answer.strip("\r\n")
    blocks = re.findall(r"```[A-Za-z0-9_-]*[^\S\n]*\n([\s\S]*?)(?:```|$)", text)
    if blocks:
        pick_block = next((b for b in blocks if "export" in b), blocks[0])
        return pick_block.strip("\n").strip() + "\n"
    lines = text.splitlines()
    def codey_after(line):
        s = line.strip()
        return s.startswith(("import ", "import{", "export ", "export{", "const ", "let ", "var ", "function ", "//", "/*"))
    def codey_tail(line):
        s = line.strip()
        if not s:
            return False
        return s.startswith(("import ", "import{", "export ", "export{", "const ", "let ", "var ", "function ", "//", "/*", "}", ")", "]")) or s.endswith((";", "}", ")", "]", "{")) or ("=" in s and "(" in s)
    first = next((i for i, l in enumerate(lines) if codey_after(l)), None)
    if first is None:
        return text.strip() + ("\n" if text.strip() else "")
    last = len(lines) - 1
    while last > first and not codey_tail(lines[last]):
        last -= 1
    return "\n".join(lines[first:last + 1]).rstrip() + "\n"


_BANNED = [
    (r"\bimport\s*\(", "a dynamic import() is not allowed: import only at the top from the listed files"),
    (r"\beval\b", "eval is not allowed: write plain scene maths only"),
    (r"\bFunction\b", "the Function constructor is not allowed: write plain scene maths only"),
    (r"\bfetch\b", "fetch is not allowed: the scene draws from c alone"),
    (r"\bXMLHttpRequest\b", "XMLHttpRequest is not allowed: the scene draws from c alone"),
    (r"\bWebSocket\b", "WebSocket is not allowed: the scene draws from c alone"),
    (r"\bwindow\b", "window is not allowed: use only c.t and the helpers"),
    (r"\bdocument\b", "document is not allowed: use only c.t and the helpers"),
    (r"\bglobalThis\b", "globalThis is not allowed: keep no kept state"),
    (r"\bself\b", "self is not allowed: use only c.t and the helpers"),
    (r"\bnavigator\b", "navigator is not allowed: use only c.t and the helpers"),
    (r"\blocalStorage\b", "localStorage is not allowed: keep no kept state"),
    (r"\bprocess\b", "process is not allowed: use only c.t and the helpers"),
    (r"\brequire\b", "require is not allowed: import only at the top from the listed files"),
    (r"\bsetTimeout\b", "setTimeout is not allowed: the scene is a pure function of c.t"),
    (r"\bDate\b", "Date is not allowed: use only c.t, never an outside clock"),
    (r"\bperformance\b", "performance is not allowed: use only c.t, never an outside clock"),
    (r"Math\s*\.\s*random\s*\(", "Math.random() is not allowed: the same second must give the same answer"),
    (r"while\s*\(\s*true\s*\)", "while(true) is not allowed: end every loop by its count"),
]
_ADDRESS = [
    (r"https?://", "an address (a URL) is not allowed in a scene file"),
    (r"www\.", "an address (a URL) is not allowed in a scene file"),
    (r"://", "an address (a URL) is not allowed in a scene file"),
    (r"\b[\w.+-]+@[\w-]+\.[\w.-]+", "an address (an e-mail) is not allowed in a scene file"),
    (r"\b(?:sk|pk|rk|api)[-_][A-Za-z0-9_-]{8,}\b", "text that looks like a key is not allowed in a scene file"),
    (r"\bAIza[A-Za-z0-9_-]{8,}\b", "text that looks like a key is not allowed in a scene file"),
    (r"\bgh[pousr]_[A-Za-z0-9]{8,}\b", "text that looks like a key is not allowed in a scene file"),
    (r"['\"][0-9a-fA-F]{32,}['\"]", "text that looks like a key is not allowed in a scene file"),
    (r"\b[A-Za-z0-9_-]{40,}\b", "text that looks like a key is not allowed in a scene file"),
]


def guard(js):
    """Strict text check before anything runs: '' if the file may run, else one plain reason."""
    if not isinstance(js, str) or not js.strip():
        return "the file is empty: write make and scene"
    if len(js) > MAX_JS:
        return f"the file is {len(js)} characters, over {MAX_JS}: cut it down"
    if "```" in js:
        return "a code fence is still in the file: give the bare JS only"
    if re.search(r"\bimport\s*\(", js):
        return "a dynamic import() is not allowed: import only at the top from the listed files"
    for m in re.finditer(r"import\b[^;]*;", js, re.S):
        stmt = m.group(0)
        if "(" in stmt.split("from")[-1] and "import(" in stmt.replace(" ", ""):
            continue
        specs = re.findall(r"['\"]([^'\"]+)['\"]", stmt)
        if not specs:
            return "an import has no file named: import only from the listed files"
        spec = specs[-1]
        if spec not in ALLOWED_IMPORTS:
            return f"import from '{spec}' is not allowed: import only from {', '.join(ALLOWED_IMPORTS)}"
    names = []
    for m in re.finditer(r"export\s+(default\b|const\s+([A-Za-z_$][\w$]*)|let\s+([A-Za-z_$][\w$]*)|var\s+([A-Za-z_$][\w$]*)|function\s+([A-Za-z_$][\w$]*)|async\s+function\s+([A-Za-z_$][\w$]*)|class\s+([A-Za-z_$][\w$]*)|\{([^}]*)\}|\*\s+as\s+([A-Za-z_$][\w$]*)|\*)", js):
        if m.group(1).startswith("default") or m.group(1) == "*":
            return "exports must be exactly make and scene: no default or star export"
        if m.group(8) is not None:
            for part in m.group(8).split(","):
                part = part.strip()
                if not part:
                    continue
                names.append(part.split(" as ")[-1].strip())
        elif m.group(9):
            names.append(m.group(9))
        else:
            names.append(next(g for g in m.groups()[1:9] if g))
    if sorted(names) != ["make", "scene"]:
        return f"exports are {', '.join(names) or 'none'}, not exactly make and scene: export only make and scene"
    for pat, why in _BANNED:
        if re.search(pat, js):
            return why
    for pat, why in _ADDRESS:
        if re.search(pat, js):
            return why
    return ""


_HARNESS = r"""
import fs from 'node:fs';
const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?1:k==='height'?1:k==='measureText'?()=>({width:10}):k==='measure'?()=>({width:10}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});
globalThis.document={createElement:()=>({width:2,height:2,getContext:()=>stub(),style:{},addEventListener(){},getBoundingClientRect:()=>({width:1,height:1})})};
globalThis.window=globalThis;
const ctx=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const faults=[]; const seenFault=new Set();
const add=(key,msg)=>{ if(!seenFault.has(key)){ seenFault.add(key); faults.push(msg); } };
const stageDir=ctx.stageDir, uri=p=>'file://'+stageDir+'/'+p;
let OWN, DEEDS, PEOPLE, SHOT, PCROWD, K=null, CAND=null;
try{ OWN=await import(uri('own.js')); }catch(e){ console.log(JSON.stringify({faults:[`the checker cannot load own.js (${String(e.message||e).slice(0,120)}): fix the stage files.`]})); process.exit(0); }
try{ DEEDS=(await import(uri('actions.js'))).DEEDS; }catch(e){ DEEDS={}; }
try{ PEOPLE=await import(uri('people.js')); try{ await import(uri('people_more.js')); }catch(e){} }catch(e){ PEOPLE=null; }
try{ SHOT=await import(uri('shot.js')); }catch(e){ SHOT=null; }
try{ PCROWD=await import(uri('people_crowd.js')); }catch(e){ PCROWD=null; }
try{ const M=await import(uri('place_'+ctx.set+'.js')); K=M.place(); }catch(e){ try{ K=(await import(uri('place_kitchen.js'))).place(); }catch(e2){ K=null; } }
try{ CAND=await import('file://'+ctx.candidate); }
catch(e){ console.log(JSON.stringify({faults:[`the file does not load (${String(e.message||e).slice(0,160)}): fix the import or the syntax so make and scene load.`],avgMs:0,frames:0})); process.exit(0); }
if(typeof CAND.scene!=='function') add('scene',"scene is not a function: export function scene(c) that answers for every second.");
if(typeof CAND.make!=='function') add('make',"make is not a function: export const make = () => ({}) for the things this moment has.");
try{ const made=CAND.make?CAND.make():{}; if(!made||typeof made!=='object') add('make2',"make() gives back no object: return {} or {name:{root,...}} for your own things."); }
catch(e){ add('makefail',`make() fails (${String(e.message||e).slice(0,140)}): fix make() so it builds your own things quietly.`); }
const NAMES={hero:'you',he:'you',boss:'grubb'};
const figs={};
const figFor=n=>{ const base=String(n||'hero').split('#')[0]; if(!figs[base]){ try{ figs[base]=PEOPLE?PEOPLE.person(NAMES[base]||base):null; if(figs[base]) figs[base].seed=1.7; }catch(e){ figs[base]=null; } } return figs[base]; };
const deedCache={}, deedOf=(name,who,o)=>{ const key=JSON.stringify([name,who,o||{}]); if(!deedCache[key]){ const fig=figFor(who); const alias={hug:'comfort',pull:'pull_resist',cry_c3:'cry',laugh_c3:'laugh'}[name]||name; const fn=DEEDS[alias]; try{ deedCache[key]=fn?fn({fig,seed:fig?fig.seed||1:1,target:null,to:null,holds:null,...(o||{})}):(()=>({})); }catch(e){ deedCache[key]=()=>({}); } } return deedCache[key]; };
const spots=K?K.spots||{}:{};
const atMap={...(K?K.put||{}:{})};
if(K){ for(const [n,w] of Object.entries(K.walls||{})) atMap[n]=[w.x,w.y,w.z]; for(const [n,w] of Object.entries(K.things||{})) atMap[n]=w.at||(w.root&&w.root.position?w.root.position.toArray():null); for(const [n,s] of Object.entries(spots)) if(!atMap[n]) atMap[n]=[s.x,1.3,s.z]; }
const solveName=(row,name,not)=>{ if(!name||name==='you') return null; const p=(row.persons||[]).find(x=>x.person===name&&name!==not); if(p){ const s=spots[p.spot]||Object.values(spots)[0]||{x:0,z:0}; const f=figFor(name); return [s.x,(f?f.eyeY||1.49:1.49),s.z]; }
 const t=(row.things||[]).find(x=>x.what===name); if(t){ if(K&&K.put&&K.put[t.at]) return K.put[t.at]; if(K&&K.walls&&K.walls[t.at]){ const m=K.walls[t.at]; return [m.x,m.y,m.z]; } const s=spots[t.at]; if(s) return [s.x+0.5,0,s.z-0.15]; }
 if(K&&K.things&&K.things[name]&&K.things[name].at) return K.things[name].at; if(K&&K.walls&&K.walls[name]){ const m=K.walls[name]; return [m.x,m.y,m.z]; }
 if(K&&K.put&&K.put[name]) return K.put[name]; if(spots[name]) return [spots[name].x,1.3,spots[name].z]; return null; };
const standPose=(fig,from)=>{ const w=0.088; const foot=(k,a)=>({p:[from.x+k*w*Math.cos(from.yaw)+(0.035+a)*Math.sin(from.yaw),0,from.z-k*w*Math.sin(from.yaw)+(0.035+a)*Math.cos(from.yaw)],yaw:from.yaw+k*0.2,pitch:0,toe:0});
 return {x:from.x,z:from.z,yaw:from.yaw,fL:foot(1,0),fR:foot(-1,0),lean:0.02,hp:0,hy:0,dy:0,aL:{sw:0.05,out:0.13,el:0.34},aR:{sw:0.05,out:0.13,el:0.34},gL:{curl:[0.3,0.4,0.4,0.4,0.4],spread:0.12},gR:{curl:[0.3,0.4,0.4,0.4,0.4],spread:0.12}}; };
const baseFor=(segIdx,row,ps,tRow)=>{
 const s0=spots[ps.spot]||Object.values(spots)[0]||{x:0,z:0,yaw:0};
 const from={x:s0.x,z:s0.z,yaw:s0.yaw||0};
 let Q=null; const fig=figFor(ps.person);
 try{ const toS=ps.to_spot&&ps.to_spot!==ps.spot?spots[ps.to_spot]:null;
  const tg=solveName(row,ps.target,ps.person);
  const alias={hug:'comfort',pull:'pull_resist',cry_c3:'cry',laugh_c3:'laugh'}[ps.action]||ps.action||'idle';
  const key=`${segIdx}|${ps.person}|${alias}|${ps.spot}|${ps.to_spot||''}|${ps.target||''}|${ps.holds||''}`;
  if(!baseFor.cache) baseFor.cache={};
  if(!baseFor.cache[key]) baseFor.cache[key]=DEEDS[alias]?DEEDS[alias]({fig,from,to:toS?{x:toS.x,z:toS.z,yaw:toS.yaw||0}:null,target:tg,seat:s0.seat||null,holds:ps.holds||null,d:row.dur,seed:fig?fig.seed||1:1}):null;
  const fn=baseFor.cache[key]; Q=fn?{...fn(Math.max(tRow,0))}:standPose(fig,from);
 }catch(e){ Q=standPose(fig,from); }
 if(!Q||typeof Q!=='object') Q=standPose(fig,from);
 if(Q.x===undefined){ Q.x=from.x; Q.z=from.z; Q.yaw=from.yaw; }
 Q.face=ps.face||'calm'; return Q; };
const camOf=(row,segIdx,tRow,base)=>{ const spec=row.camera||{}; const view=(K&&K.views&&(K.views[spec.view]||K.views.front))||{p:[0,1.45,5.6],look:[0,1.15,0],fov:38};
 try{ if(SHOT&&SHOT.camera){ const people={}; for(const [n,p] of Object.entries(base)){ const f=figFor(n); people[n]={x:p.x,z:p.z,k:f?f.k:1,y:p.y||0,fixed:true}; }
  const c=SHOT.camera(spec,K.views,people,{},16/9,row.dur>0?tRow/row.dur:0,null,null,K?K.inside||null:null); if(c&&c.p&&c.look) return c; } }catch(e){}
 return {p:[...view.p],look:[...view.look],fov:view.fov||38}; };
const cFor=t=>{ let seg=ctx.segs.length-1; for(let i=0;i<ctx.segs.length;i++){ if(t<ctx.segs[i].start+ctx.segs[i].dur||i===ctx.segs.length-1){ seg=i; break; } }
 const row=ctx.segs[seg], tRow=Math.max(0,Math.min(t-row.start,row.dur)); const base={};
 for(const ps of row.persons||[]) base[ps.person]=baseFor(seg,row,ps,tRow);
 const c={t,dur:ctx.dur,row:seg,rowAt:row.start,base,camera:camOf(row,seg,tRow,base),upright:false,spots,at:atMap,says:ctx.says||[],words:(row.things||[]).map(x=>x.text).filter(Boolean),deed:deedOf,carry:OWN.carry};
 return {c,row,seg,tRow}; };
const solids=[];
if(K&&PCROWD&&PCROWD.solidsOf){ try{ for(const b of PCROWD.solidsOf(K.root).boxes){ const dx=b.max.x-b.min.x,dy=b.max.y-b.min.y,dz=b.max.z-b.min.z;
 if((dx>0.3&&dz>0.3&&dy>0.2)||(((dx<0.25&&dz>0.8)||(dz<0.25&&dx>0.8))&&dy>0.5)) solids.push({min:b.min.toArray(),max:b.max.toArray()}); } }catch(e){} }
const inside=(K&&K.inside)||ctx.inside||null;
const fps=ctx.fps||25, total=Math.max(1,Math.round(ctx.dur*fps));
let frames=[], times=[], readBad=false, failed=false;
const askScene=t=>CAND.scene(cFor(t).c);
for(let n=0;n<total&&!failed;n++){ const t=n/fps; let c,row,seg,tRow;
 try{ const built=cFor(t); c=built.c; row=built.row; seg=built.seg; tRow=built.tRow; }catch(e){ add('base',`the plain row itself cannot be built at ${t.toFixed(2)} s (${String(e.message||e).slice(0,100)}): fix the row, not the scene.`); failed=true; break; }
 const t0=performance.now(); let r;
 try{ r=CAND.scene(c); }catch(e){ add('throw',`scene(c) fails at ${t.toFixed(2)} s (${String(e.message||e).slice(0,140)}): fix that second so every frame answers.`); failed=true; break; }
 times.push(performance.now()-t0);
 try{ r=OWN.read(r); }catch(e){ if(!readBad){ readBad=true; add('read',`scene(c) at ${t.toFixed(2)} s gives back the wrong form (${String(e.message||e).slice(0,140)}): return {people,things,camera} with finite numbers only.`); } continue; }
 frames.push({t,row,seg,tRow,cam:r.camera?{...c.camera,...r.camera}:c.camera,res:r}); }
const avgMs=times.length?times.reduce((a,b)=>a+b,0)/times.length:0;
if(times.length&&avgMs>4) add('slow',`scene(c) takes ${avgMs.toFixed(1)} ms a frame on average: keep it under 4 ms a frame with plain maths on c.t.`);
if(typeof CAND.scene==='function'&&!failed){ try{ const probes=[0,Math.min(1,ctx.dur/2),Math.max(0,ctx.dur-0.05)];
 for(const t of probes){ const a=JSON.stringify(OWN.read(askScene(t))); const b=JSON.stringify(OWN.read(askScene(t))); if(a!==b&&!seenFault.has('pure')){ add('pure',`scene(c) at ${t.toFixed(2)} s changes when asked again: make it a pure function of c.t with nothing kept from the call before.`); break; } } }
 catch(e){ if(!seenFault.has('throw')) add('throw',`scene(c) fails when asked again (${String(e.message||e).slice(0,120)}): keep every second answering.`); } }
const overlaps=b=>!!(b&&b[1]>0&&b[0]<1&&b[3]>0&&b[2]<1);
const inFramePt=b=>!!(b&&b[0]>=0&&b[1]<=1&&b[2]>=0&&b[3]<=1);
const dist3=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2]);
const awayOf=p=>p&&(Math.abs((p.x||0))<0.01&&(p.z||0)<-20||(p.z||0)<-15);
const series=[];
let prevByPerson={};
for(const fr of frames){ const {t,row,seg,cam,res}=fr; const asp=16/9;
 if(inside&&cam&&cam.p){ const [x0,x1,y0,y1,z0]=inside; const p=cam.p;
  if(p[0]<x0-1e-6||p[0]>x1+1e-6||p[1]<y0-1e-6||p[1]>y1+1e-6||p[2]<z0-1e-6)
   add('camroom',`the camera at ${t.toFixed(2)} s is outside the room (${p[0].toFixed(2)}, ${p[1].toFixed(2)}, ${p[2].toFixed(2)}): keep it inside the room box on the open-front side.`); }
 const pts={};
 for(const ps of row.persons||[]){ const name=ps.person, pose=res.people[name], fig=figFor(name), k=fig?fig.k:1;
  const mk={x:0,z:0,k,y:0}; pts[name]={body:null,head:null,handL:null,handR:null};
  if(!pose){ add('missing:'+name,`${name} is missing at ${t.toFixed(2)} s: put him in people or call unseen(c, people) to send him away.`); continue; }
  mk.x=pose.x; mk.z=pose.z; mk.y=(pose.y||0)+(pose.dy||0)+(pose.sit?((pose.sit.h-0.745*k)*(pose.sit.k??1)):0);
  const bodyPt=[pose.x,(pose.y||0)+(pose.sit?(pose.sit.h+0.45)*k:1.05*k)+(pose.dy||0),pose.z];
  pts[name].body=bodyPt;
  try{ const hp=fig?fig.at('head',pose):null; if(hp) pts[name].head=hp.toArray?hp.toArray():hp; }catch(e){}
  if(!pts[name].head) pts[name].head=[pose.x,(pose.y||0)+1.55*k+(pose.dy||0),pose.z];
  let J=null; try{ J=fig?fig.joints(pose):null; }catch(e){ J=null; }
  for(const side of ['L','R']){ const key='h'+side; const entries=pose[key]?[].concat(pose[key]):[];
   let resolved=null;
   for(const en of entries){ if(!en||en.w===0||!en.p) continue; let target=en.p;
    if(en.rel&&J){ const frame=en.rel==='hip'?[J.hip,J.qHip,1]:en.rel==='head'?[J.headPos,J.qH,fig?fig.hk:1]:[J.nb,J.qC,1];
     try{ const THREE_V=frame[0].clone(); const v=J.qHip; }catch(e){}
     target=null;
     try{ const rot=frame[1]; const vv=en.p; const q=rot;
      const x=vv[0]*frame[2],y=vv[1]*frame[2],z=vv[2]*frame[2];
      const m=q; const vx=x*m.elements[0]+y*m.elements[4]+z*m.elements[8]; const vy=x*m.elements[1]+y*m.elements[5]+z*m.elements[9]; const vz=x*m.elements[2]+y*m.elements[6]+z*m.elements[10];
      target=[(frame[0].x+vx)*k,(frame[0].y+vy)*k,(frame[0].z+vz)*k]; }catch(e){ target=en.p; } }
    if(!target) continue;
    if(!resolved) resolved=target;
    try{ const shFig=fig?fig.at('sh'+side,pose):null; const sh=shFig?(shFig.toArray?shFig.toArray():shFig):[pose.x,(pose.y||0)+1.35*k,pose.z];
     const d=dist3(target,sh);
     if(d>0.72) add('hand:'+name+side,`${name}'s ${side} hand is ${d.toFixed(2)} m from its shoulder at ${t.toFixed(2)} s: keep every hand within 0.72 m of its shoulder, lean in or step in instead.`); }catch(e){} }
   if(resolved) pts[name]['hand'+side]=resolved;
   else { try{ const hp2=fig?fig.at('hand'+side,pose):null; if(hp2) pts[name]['hand'+side]=hp2.toArray?hp2.toArray():hp2; }catch(e){} } }
  if(awayOf(pose)) continue;
  if(SHOT&&SHOT.personBox){ const box=SHOT.personBox(cam,mk,asp); if(!overlaps(box)) add('frame:'+name,`${name} is outside the picture at ${t.toFixed(2)} s: frame him in your camera or call unseen(c, people) to send him away.`); }
  for(const b of solids){ const p=bodyPt; if(p[0]>b.min[0]+0.02&&p[0]<b.max[0]-0.02&&p[1]>b.min[1]+0.02&&p[1]<b.max[1]-0.02&&p[2]>b.min[2]+0.02&&p[2]<b.max[2]-0.02){
   add('solid:'+name,`${name} stands inside furniture or a wall at ${t.toFixed(2)} s: move his body centre clear of desks, benches and walls.`); break; } }
  if(inside){ const [x0,x1,y0,y1,z0]=inside; const p=bodyPt;
   if(p[0]<x0+0.03||p[0]>x1-0.03||p[2]<z0+0.03) add('wall:'+name,`${name} is inside a wall at ${t.toFixed(2)} s: keep his body centre inside the room, clear of the walls.`); }
  const thrown=Math.abs(pose.pitch||0)>0.7||(row.persons||[]).some(x=>['fall','dive','throw','jump'].includes(x.action));
  for(const f of ['fL','fR']){ const foot=pose[f]; if(!foot||!foot.p) continue;
   if(foot.p[1]<-0.001) add('foot:'+name+f,`${name} has a foot under the floor at ${t.toFixed(2)} s: keep every foot on the floor or on what he stands on.`);
   const pk=name+':'+f; const prev=prevByPerson[pk];
   if(prev&&prev.seg===seg&&!thrown){ const d=dist3(foot.p,prev.p); if(d>0.5) add('jump:'+pk,`${name} jumps ${d.toFixed(2)} m in one frame at ${t.toFixed(2)} s: land him on the floor in steps, or throw him on purpose.`); }
   prevByPerson[pk]={p:foot.p,seg}; }
  const pk=name+':body'; const prevB=prevByPerson[pk];
  if(prevB&&prevB.seg===seg&&!thrown){ const d=dist3(bodyPt,prevB.p); if(d>0.5) add('jump:'+pk,`${name}'s body jumps ${d.toFixed(2)} m in one frame at ${t.toFixed(2)} s: move him in steps a viewer can follow.`); }
  prevByPerson[pk]={p:bodyPt,seg};
  if(name===ctx.subject&&SHOT&&SHOT.personBox&&SHOT.pointBox){ const headBox=SHOT.personBox(cam,mk,asp,'head');
   let eyePt=null; try{ const ep=fig?fig.at('eyes',pose):null; eyePt=ep?(ep.toArray?ep.toArray():ep):null; }catch(e){}
   if(!eyePt) eyePt=pts[name].head;
   const eyeBox=eyePt?SHOT.pointBox(cam,eyePt,asp,0.03):null;
   if(!overlaps(headBox)||!overlaps(eyeBox)) add('head',`the head or eyes of ${name} are cut off at ${t.toFixed(2)} s: pull the camera back or re-aim so his whole head and at least one eye stay in the picture.`); } }
 series.push({t,pts}); }
if(!failed&&frames.length>=Math.max(2,total*0.9)){
 const keys=['body','head','handL','handR'];
 let maxTravel=0; const travel={};
 for(const fr of series){ for(const [name,pp] of Object.entries(fr.pts||{})){ for(const key of keys){ const pt=pp[key]; if(!pt) continue; const kk=name+':'+key; travel[kk]=travel[kk]||{prev:null,total:0};
  if(travel[kk].prev) travel[kk].total+=dist3(pt,travel[kk].prev); travel[kk].prev=pt; maxTravel=Math.max(maxTravel,travel[kk].total); } } }
 if(maxTravel<0.15) add('still',`nothing visibly moves: give a hand, the head or the body a clear travel of at least 0.15 m on the word.`);
 const W=5, vels=[];
 for(let i=0;i+W<series.length;i++){ let v=0; for(const [name,pp] of Object.entries(series[i].pts||{})){ const q=series[i+W].pts[name]; if(!q) continue; for(const key of keys){ if(pp[key]&&q[key]) v=Math.max(v,dist3(pp[key],q[key])); } }
  vels.push({t:series[i].t+(W/fps)/2,v}); }
 if(vels.length&&maxTravel>=0.15){ const mx=Math.max(...vels.map(x=>x.v)); const best=vels.find(x=>x.v===mx);
  const strong=vels.filter(x=>x.v>=0.85*mx); const hit=ctx.hit||0;
  if(mx>0&&!strong.some(x=>Math.abs(x.t-hit)<=0.4)) add('timing',`the strongest movement lands at ${best.t.toFixed(2)} s, not on the word at ${hit.toFixed(2)} s: put the big move within 0.4 s of the word.`); } }
console.log(JSON.stringify({faults,avgMs,frames:frames.length}));
"""

_STUB = ("const stub=()=>new Proxy(function(){},{get:(t,k)=>k==='width'?1:k==='height'?1:k==='measureText'?()=>({width:10}):k===Symbol.toPrimitive?()=>0:stub(),set:()=>true,apply:()=>stub()});"
         "globalThis.document={createElement:()=>({width:2,height:2,getContext:()=>stub(),style:{},addEventListener(){}})};")


def _try_context(moment, paper):
    fps = 25
    shots = []
    if isinstance(paper, dict):
        fps = int(paper.get("fps") or 25)
        shots = paper.get("shots") or paper.get("rows") or []
    elif isinstance(paper, list):
        shots = paper
    mrows = [g for g in moment.get("rows") or [] if isinstance(g, int)]
    if not mrows:
        mrows = [0]
    sel = []
    by_row = {s.get("row"): s for s in shots if isinstance(s, dict) and isinstance(s.get("row"), int)}
    for g in mrows:
        if g in by_row:
            sel.append(by_row[g])
        elif isinstance(g, int) and 0 <= g < len(shots) and isinstance(shots[g], dict):
            sel.append(shots[g])
        elif shots:
            sel.append(shots[min(len(sel), len(shots) - 1)])
    if not sel:
        subj = moment.get("subject") or "hero"
        sel = [{"place": moment.get("place") or moment.get("set") or "kitchen", "set": moment.get("set") or moment.get("place") or "kitchen",
                "who": [{"person": subj, "spot": "front", "to_spot": None, "action": "talk", "target": None, "faces": "you", "face": "calm", "holds": None}],
                "things": [], "camera": {"view": "front", "on": subj, "size": "waist", "move": "still"}, "line": 0}]
    segs, start = [], 0.0
    for s in sel:
        dur = None
        if isinstance(s.get("from"), (int, float)) and isinstance(s.get("to"), (int, float)) and s["to"] > s["from"]:
            dur = (s["to"] - s["from"]) / fps
        elif s.get("dur") is not None:
            dur = float(s["dur"])
        if dur is None or dur <= 0:
            dur = float(moment.get("sec") or 3.0) / max(1, len(mrows))
        persons = []
        for p in s.get("who") or []:
            if isinstance(p, dict) and p.get("person"):
                persons.append({"person": p["person"], "spot": p.get("spot") or "front", "to_spot": p.get("to_spot"),
                                "action": p.get("action") or "idle", "target": SR.thing_name(p.get("target")) if p.get("target") else None,
                                "faces": p.get("faces"), "face": p.get("face") or "calm", "holds": SR.thing_name(p.get("holds")) if p.get("holds") else None})
        things = [{"what": SR.thing_name(t.get("what")), "at": t.get("at"), "text": t.get("text") or ""} for t in s.get("things") or [] if isinstance(t, dict) and t.get("what")]
        segs.append({"start": round(start, 3), "dur": round(dur, 3), "persons": persons, "things": things,
                     "camera": s.get("camera") if isinstance(s.get("camera"), dict) else {"view": "front", "on": persons[0]["person"] if persons else "all", "size": "waist", "move": "still"}})
        start += dur
    dur = round(start, 3) if segs else float(moment.get("sec") or 3.0)
    if moment.get("sec"):
        pass
    setname = (paper.get("place") if isinstance(paper, dict) else None) or (sel[0].get("set") or sel[0].get("place")) or moment.get("set") or moment.get("place") or "kitchen"
    if not os.path.isfile(os.path.join(STAGE, f"place_{setname}.js")):
        setname = "kitchen"
    offset = 0.0
    if sel and isinstance(sel[0].get("from"), (int, float)):
        offset = sel[0]["from"] / fps
    said = []
    raw_said = paper.get("said") if isinstance(paper, dict) else None
    for w in raw_said or []:
        if not isinstance(w, dict):
            continue
        try:
            t0, t1 = float(w["t0"]) - offset, float(w["t1"]) - offset
        except (KeyError, TypeError, ValueError):
            continue
        if t1 <= 0 or t0 >= dur:
            continue
        said.append({"who": w.get("who") or "", "w": w.get("w") or "", "t0": round(max(t0, 0.0), 3), "t1": round(min(t1, dur), 3)})
    subject = moment.get("subject")
    if subject not in {p["person"] for s in segs for p in s["persons"]}:
        on = (sel[0].get("camera") or {}).get("on")
        allp = [p["person"] for s in segs for p in s["persons"]]
        subject = on if on in allp else (allp[0] if allp else "hero")
    hit = moment.get("hit")
    if hit is None:
        hit = moment.get("word_at") or 0.0
    try:
        inside = (SR.catalogue().get(setname) or {}).get("inside")
    except Exception:
        inside = None
    ctx = {"set": setname, "fps": fps, "dur": dur, "segs": segs, "says": said, "subject": subject,
           "hit": float(hit or 0.0), "inside": inside, "stageDir": STAGE}
    return ctx


def try_out(js, moment, paper):
    """Run one candidate file in node frame by frame: [] if it is good, else plain faults that say what to change."""
    moment = moment if isinstance(moment, dict) else {}
    js = js if isinstance(js, str) else ""
    if not js.strip():
        return ["the file is empty: write make and scene so every frame answers."]
    if not shutil.which("node"):
        return ["node is not installed on this machine: the scene cannot be tried here."]
    tmp = None
    try:
        ctx = _try_context(moment, paper)
        tmp = tempfile.mkdtemp(prefix="owntry_")
        for name in os.listdir(STAGE):
            if name.endswith(".js"):
                try:
                    os.symlink(os.path.join(STAGE, name), os.path.join(tmp, name))
                except OSError:
                    pass
        nm = os.path.join(STAGE, "node_modules")
        if os.path.isdir(nm):
            try:
                os.symlink(nm, os.path.join(tmp, "node_modules"))
            except OSError:
                pass
        candidate = os.path.join(tmp, "candidate.js")
        with open(candidate, "w", encoding="utf-8", newline="\n") as f:
            f.write(js if js.endswith("\n") else js + "\n")
        ctx["candidate"] = candidate
        ctx_path = os.path.join(tmp, "ctx.json")
        with open(ctx_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(ctx, f)
        harness = os.path.join(tmp, "run.mjs")
        with open(harness, "w", encoding="utf-8", newline="\n") as f:
            f.write(_HARNESS)
        r = subprocess.run(["node", harness, ctx_path], capture_output=True, text=True, timeout=180, cwd=tmp)
        lines = [x for x in (r.stdout or "").splitlines() if x.strip()]
        if not lines:
            return [f"the file does not run in node: {((r.stderr or '').strip() or 'no answer')[-240:]} fix the import or the syntax so make and scene load."]
        got = json.loads(lines[-1])
        faults = [str(x) for x in got.get("faults") or []]
        return [f if f.endswith(".") else f + "." for f in faults]
    except Exception as e:
        return [f"the file could not be tried ({str(e)[:160]}): fix the file so make and scene run in node."]
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def _can(purse, usd):
    if purse is None:
        return True
    fn = getattr(purse, "can", None)
    if not callable(fn):
        return True
    try:
        got = fn(usd)
    except Exception:
        return False
    if isinstance(got, (tuple, list)):
        return bool(got[0]) if got else False
    return bool(got)


def _try_paper(moment, rows, lines, clock):
    spans, words = _spans(rows, lines, clock)
    grp = [g for g in moment.get("rows") or [] if isinstance(g, int) and 0 <= g < len(rows)]
    if not grp:
        return {"fps": FPS, "place": "kitchen", "shots": [], "said": []}
    start = spans[grp[0]][0]
    shots, said = [], []
    frame = 0
    for g in grp:
        dur_f = max(1, round((spans[g][1] - spans[g][0]) * FPS))
        shots.append(dict(rows[g], row=g, **{"from": frame, "to": frame + dur_f}))
        frame += dur_f
    for w in words:
        if spans[grp[0]][0] - 1e-6 <= w["t0"] < spans[grp[-1]][1]:
            said.append({"who": w.get("who") or "", "w": w.get("w") or "", "t0": round(w["t0"] - start, 3), "t1": round(w["t1"] - start, 3)})
    setname = rows[grp[0]].get("set") or rows[grp[0]].get("place") or "kitchen"
    return {"fps": FPS, "place": setname, "shots": shots, "said": said}


def write(paper, rows, lines, clock, ask, look, purse, most=6, draw=None):
    """For each picked moment: brief, ask, clean, guard, try, one mend for faults, one look at three stills, one mend for a NO. Never raises; a moment that fails stays plain."""
    notes, files, usd = [], {}, 0.0
    out_rows = [dict(r) if isinstance(r, dict) else r for r in (rows or [])]
    try:
        moments = pick(out_rows, lines, clock, paper, most=most)
    except Exception as e:
        return {"files": {}, "rows": out_rows, "notes": [f"no own scene was picked ({str(e)[:120]}): every row stays plain."], "usd": 0.0}
    for moment in moments:
        name = moment["name"]
        try:
            if not _can(purse, ASK_USD):
                notes.append(f"{name}: no money for the writer, so the plain row stays.")
                break
            grp = moment["rows"]
            setname = out_rows[grp[0]].get("set") or out_rows[grp[0]].get("place") or "kitchen"
            system, user = brief(moment, out_rows, lines, clock, setname)
            usd += ASK_USD
            answer = ask(system, user)
            js = clean(answer if isinstance(answer, str) else "")
            tp = _try_paper(moment, out_rows, lines, clock)
            reason = guard(js)
            faults = [reason] if reason else try_out(js, moment, tp)
            mended = False
            if faults and not mended:
                if not _can(purse, ASK_USD):
                    notes.append(f"{name}: stays plain, no money for a mend: {faults[0]}")
                    continue
                mend_user = (user + "\nYOUR LAST FILE\n" + js + "\nTHE FAULTS IN IT (fix every one, keep what is good)\n" +
                             "\n".join(f"- {f}" for f in faults) + "\nGive the whole corrected file only, with the same imports.\n")
                usd += ASK_USD
                try:
                    js2 = clean(ask(system, mend_user) or "")
                except Exception as e:
                    notes.append(f"{name}: stays plain, the mend failed ({str(e)[:120]}): {faults[0]}")
                    continue
                mended = True
                reason2 = guard(js2)
                faults2 = [reason2] if reason2 else try_out(js2, moment, tp)
                if faults2:
                    notes.append(f"{name}: stays plain after one mend: {faults2[0]}")
                    continue
                js = js2
            if draw is not None and look is not None:
                pictures = None
                try:
                    got_pics = draw(name)
                    if isinstance(got_pics, (list, tuple)):
                        pictures = list(got_pics)
                    elif got_pics is not None:
                        pictures = [got_pics]
                except Exception:
                    pictures = None
                if pictures:
                    if not _can(purse, LOOK_USD):
                        notes.append(f"{name}: the look was not bought, so the plain row stays.")
                        continue
                    question = (f"In one sentence: what happens here? Then answer YES or NO: does a viewer see that {moment.get('must') or ''} "
                                "Is anybody cut off, sunk into furniture, or holding nothing?")
                    usd += LOOK_USD
                    try:
                        verdict_text = str(look(pictures, question) or "")
                    except Exception:
                        verdict_text = ""
                    tokens = re.findall(r"\b(YES|NO)\b", verdict_text.upper())
                    verdict = tokens[-1] if tokens else ""
                    if verdict == "NO":
                        if mended:
                            notes.append(f"{name}: stays plain, the look said NO and the one mend was already used: {verdict_text.strip()[:160]}")
                            continue
                        if not _can(purse, ASK_USD):
                            notes.append(f"{name}: stays plain, no money for the look's mend: {verdict_text.strip()[:160]}")
                            continue
                        mend_user = (user + "\nYOUR LAST FILE\n" + js + "\nWHAT A VIEWER SAW IN THREE STILLS\n" + verdict_text.strip() +
                                     "\nFix what the viewer could not see, keep what is good. Give the whole corrected file only.\n")
                        usd += ASK_USD
                        try:
                            js2 = clean(ask(system, mend_user) or "")
                        except Exception as e:
                            notes.append(f"{name}: stays plain, the look's mend failed ({str(e)[:120]}).")
                            continue
                        mended = True
                        reason2 = guard(js2)
                        faults2 = [reason2] if reason2 else try_out(js2, moment, tp)
                        if faults2:
                            notes.append(f"{name}: stays plain after the look's mend: {faults2[0]}")
                            continue
                        js = js2
            files[name] = js
            for g in grp:
                out_rows[g] = dict(out_rows[g], own=name)
        except Exception as e:
            notes.append(f"{name}: stays plain ({str(e)[:160]}).")
            continue
    return {"files": files, "rows": out_rows, "notes": notes, "usd": round(usd, 4)}


def lay(files, folder):
    """Write own_<name>.js for every file into folder."""
    os.makedirs(folder, exist_ok=True)
    done = []
    for name, js in (files or {}).items():
        path = os.path.join(folder, f"own_{name}.js")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(js if str(js).endswith("\n") else str(js) + "\n")
        done.append(path)
    return done


def clear(folder):
    """Take w1 to w6 away again from folder; hand-typed moments are never touched."""
    gone = []
    for n in range(1, 7):
        path = os.path.join(folder, f"own_w{n}.js")
        if os.path.isfile(path):
            os.remove(path)
            gone.append(path)
    return gone
