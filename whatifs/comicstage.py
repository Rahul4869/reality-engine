"""THE STAGE'S SHELL: a long film drawn by our own stage (whatifs/stage, three.js in a headless browser), called like comicshots.film. See docs/CURRENT/SYSTEM.md."""
# `film` replaces comicshots.film for such films: the rows in a row with one place are a scene, a scene is its own file, a later run draws only what is missing or changed, and the scenes are joined without coding again. The rows' form: stagerows.py.
from __future__ import annotations

import glob, hashlib, json, os, re, shutil, subprocess, tempfile

from whatifs import comicshots as CS, stagerows as SR
from whatifs.core import S

STAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage")
LAST = {"drawn": [], "kept": [], "notes": [], "rows": {}, "lacks": {}}      # what the last film() did: the scenes it drew, the scenes it found made, what it noted, the drawer's note of each row, the places and spots a scene lacked (by its first row)

SHAPE = "scale=in_range=full:out_range=limited,format=yuv420p,setparams=colorspace=unknown"      # a JPEG is full range; the other pieces of a film are not, and they are joined as they are
scenes = CS.scenes      # [[row indices]]: the rows in a row with one place


class NotDrawn(RuntimeError):
    """The stage could not draw it; the words say why."""


def _rare_eyes(rows, sp, fps):
    """The rows as they are drawn: a shot of the eyes within two minutes of the last one becomes a face. The rows given stay as they are."""
    out, last = [], None
    for r, (a, _) in zip(rows, sp):
        c = r.get("camera") or {}
        if c.get("size") == "eyes":
            if last is not None and a / fps - last < SR.EYES_EVERY_S: r = dict(r, camera=dict(c, size="face"))
            else: last = a / fps
        out.append(r)
    return out


def _reads(r):
    """Has this shot words or a number to read (an insert, a thing with words on it)?"""
    return r.get("kind") == "insert" or bool(r.get("insert")) or any(str(t.get("text") or "").strip() for t in r.get("things") or [])


def protected(r, a, b, fps=SR.FPS):
    """[[first frame, frame after the last, whom it keeps still]] of the protected holds of a shot that runs from frame a to frame b, in time order; none runs past its shot."""
    got = [(a + int(at * (b - a) + 1e-9), secs, who) for at, secs, who in SR.holds(r)]      # never after its beat: what the beat changes waits for the end of the hold
    return sorted([x, min(b, x + round(secs * fps)), who] for x, secs, who in got if x < b)


def _dead(r, clock):
    """Everybody in this shot only stands or sits, and nobody in it speaks its line."""
    who = r.get("who") or []; L = clock.get("lines") or []; k = int(r.get("line") or 0); says = L[k].get("who") if k < len(L) else None
    return all(p.get("action") in SR.CALM and not p.get("to_spot") and p.get("person") != says for p in who)


def _count(rows): return sum(1 for r in rows if not r.get("own"))


def push_size(n, fps=SR.FPS):
    """How much of the picture a push of n frames goes in on: PUSH_RATE a frame for the first PUSH_S, half of it after that."""
    m = round(SR.PUSH_S * fps); return SR.PUSH_RATE * (min(n, m) + 0.5 * max(0, n - m))


def pushes(rows, clock, fps=SR.FPS):
    """{row: (first frame, frame after the last)} of the slow push in, laid by code on PUSH_SHARE of the shots (a moment typed by hand has a camera of its own and is not counted): first where the picture would
    stand dead (_dead), the rest spread evenly over those that may have one: not while words or a number are read beside a person, not in a held picture, not in the last picture, not where the camera moves already."""
    sp = CS.spans(rows, clock, fps); held = [(round(x * fps), round(y * fps)) for x, y in clock.get("held") or []]; free, sure = {}, {}
    held += [(x, y) for r, (a, b) in zip(rows, sp) for x, y, _who in protected(r, a, b, fps)]      # no push in a protected hold either
    for i, (r, (a, b)) in enumerate(zip(rows, sp)):
        thing = not r.get("who") and r.get("kind") != "insert" and not r.get("insert")
        if i == len(rows) - 1 or r.get("own") or _reads(r) and not thing or (r.get("camera") or {}).get("move") != "still": continue
        for x, y in sorted(h for h in held if h[0] < b and h[1] > a):      # before the held picture, else after it
            if x - a >= SR.PUSH_SHORT_S * fps: b = x; break
            a = max(a, y)
        if b - a >= SR.PUSH_SHORT_S * fps: (sure if thing or _dead(r, clock) else free)[i] = (a, b if thing or _dead(r, clock) else min(b, max(a + round(SR.PUSH_S * fps), b - round(SR.PUSH_STAND_S * fps))))
    want = min(1.0, max(0.0, SR.PUSH_SHARE * _count(rows) - len(sure)) / len(free)) if free else 0.0; out, owed = dict(sure), 0.5
    for i, x in free.items():
        owed += want
        if owed >= 1.0 - 1e-9: owed -= 1.0; out[i] = x
    return dict(sorted(out.items()))


def pushed_share(rows, clock, fps=SR.FPS):
    """What part of the shots has the slow push in."""
    return len(pushes(rows, clock, fps)) / max(1, _count(rows))


def paper(rows, clock, k, fps=SR.FPS):
    """What the drawer needs of scene k. Frames are rounded on the film's clock and then counted from the scene's first, so the scenes add up to the film's length exactly."""
    g = scenes(rows)[k]; sp = CS.spans(rows, clock, fps); rows = [SR.clean(r) for r in _rare_eyes(rows, sp, fps)]; a, b = sp[g[0]][0], sp[g[-1]][1]; t0, t1 = a / fps, b / fps
    shots = [dict(rows[i], row=i, **{"from": sp[i][0] - a, "to": sp[i][1] - a}) for i in g]
    for s in shots:      # a thing under another name is the stage's thing (stagerows.thing_name, as stagewrite.norm reads it): a row drawn straight, without the writer's norm, is read the same
        if isinstance(s.get("things"), list): s["things"] = [dict(t, what=SR.thing_name(t.get("what"))) if isinstance(t, dict) else t for t in s["things"]]
        if isinstance(s.get("who"), list):
            s["who"] = [dict(p, holds=SR.thing_name(p.get("holds")), target=SR.thing_name(p.get("target"))) if isinstance(p, dict) else p for p in s["who"]]
        if isinstance(s.get("camera"), dict): s["camera"] = dict(s["camera"], on=SR.thing_name(s["camera"].get("on")))
        if isinstance(s.get("beats"), list): s["beats"] = [dict(b, faces=SR.thing_name(b.get("faces"))) if isinstance(b, dict) else b for b in s["beats"]]
    for x, y in clock.get("held") or []:      # the held picture of a big moment, in the shot it begins in
        x, y = round(x * fps) - a, round(y * fps) - a; s = next((s for s in shots if s["from"] <= x < s["to"]), None)
        if s and min(y, s["to"]) > x: s.setdefault("held", []).append([x, min(y, s["to"])])
    nxt = rows[g[-1] + 1] if g[-1] + 1 < len(rows) else None      # a whip into the next scene (another place): this scene's last shot turns away too (paper.js: whip_out)
    if shots and (nxt or {}).get("camera", {}).get("join"): shots[-1]["whip_out"] = nxt["camera"]["join"]
    for i, (x, y) in pushes(rows, clock, fps).items():
        if i in g: shots[i - g[0]]["push"] = [x - a, y - a, round(push_size(y - x, fps), 5)]      # from, to, how much of the picture in all
    kept, pending = [], None      # a number card for no number (stagerows.number_card_ok) is left out: the shot before, else the next, goes on over its seconds
    for s in shots:
        ins = s.get("insert") if s.get("kind") == "insert" else None
        if isinstance(ins, dict) and ins.get("what") == "number" and not SR.number_card_ok(ins.get("text")):
            if kept: kept[-1]["to"] = s["to"]
            elif pending is None: pending = s["from"]
            continue
        if pending is not None: s["from"] = pending; pending = None
        kept.append(s)
    if kept: shots = kept
    for n, s in enumerate(shots):      # the protected holds (shot.js paused); a whip's four frames stay the camera's
        turns_in = 4 if (s.get("camera") or {}).get("join") else 0
        turns_out = 4 if ((shots[n + 1].get("camera") or {}).get("join") if n + 1 < len(shots) else s.get("whip_out")) else 0
        got = [[max(x, s["from"] + turns_in), min(y, s["to"] - turns_out), who] for x, y, who in protected(s, s["from"], s["to"], fps)]
        if got := [h for h in got if h[1] > h[0]]: s["protect"] = got
    said = []
    for w, ln in zip(clock.get("words") or [], CS._line_of(clock)):
        who = None if ln is None else clock["lines"][ln].get("who")      # the narrator has no name here: he moves no mouth
        if who and w["t1"] > t0 and w["t0"] < t1: said.append({"who": who, "w": w.get("w") or "", "t0": round(max(w["t0"], t0) - t0, 3), "t1": round(min(w["t1"], t1) - t0, 3)})
    return {"fps": fps, "place": rows[g[0]].get("set") or rows[g[0]].get("place"), "frames": b - a, "t0": t0, "shots": shots, "said": said, "leads": 1 if S("LIGHT_LEADS_ON", bool) else 0, **SR.life([rows[i] for i in g])}      # its "crowd" stands in every shot that has none of its own (people_crowd.js)


def ready():
    """Said before the first frame: what this machine lacks."""
    if not shutil.which("node"): raise NotDrawn("node is not installed on this machine, and the stage draws with it")
    if not os.path.isdir(os.path.join(STAGE, "node_modules", "three")): raise NotDrawn("three.js is not installed: run npm ci in whatifs/stage")


def run_draw(paper, out, a, b, procs=2, gl="", limit=5000, size=(), more=()):
    """Frames a to b of a scene paper into the folder out, by draw.mjs; its last line says how it went."""
    ready()
    cmd = ["node", os.path.join(STAGE, "draw.mjs"), f"paper={paper}", f"out={out}", f"from={a}", f"to={b}", f"procs={procs}", f"limit={limit}", *([f"gl={gl}"] if gl else []), *([f"w={size[0]}", f"h={size[1]}"] if size else []), *more]
    try: r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=limit + 120)      # a little more: the drawer stops itself first
    except subprocess.TimeoutExpired: raise NotDrawn(f"the drawer did not end within {limit + 120} seconds")
    lines = [x for x in (r.stdout or "").splitlines() if x.strip()]
    try: got = json.loads(lines[-1]); missing, black = int(got["missing"]), int(got["black"])
    except (IndexError, KeyError, TypeError, ValueError): raise NotDrawn(f"the drawer gave no report: {((r.stderr or '').strip() or (lines[-1] if lines else 'it said nothing'))[-600:]}")
    if missing: raise NotDrawn(f"{missing} frames are missing: {got.get('why') or 'no reason given'}")
    if black: raise NotDrawn(f"{black} black pictures")
    return got


def stage_mark(place):
    """What draws a scene of this place: a change in it draws the scene anew; another place's room does not."""
    h = hashlib.md5()
    for f in sorted(glob.glob(os.path.join(glob.escape(STAGE), "*.js")), key=os.path.basename):
        n = os.path.basename(f)
        if n == "cover.js" or n.startswith("place_") and n != f"place_{place}.js" or n.startswith("own_"): continue      # the cover's drawer draws no scene; a moment typed by hand: own_mark
        with open(f, "rb") as s: h.update(n.encode() + b"\0" + s.read() + b"\0")
    return h.hexdigest()[:12]


def own_mark(shots):
    """The files of the moments typed by hand that these shots name, and those they take from (own_stop_again.js is own_stop.js come back to): only their scenes are drawn anew when one changes, comes or goes."""
    h = hashlib.md5(); names = SR.own_names(shots); todo = list(names)
    for n in todo:                                                             # todo grows by what each file takes from
        f = os.path.join(STAGE, f"own_{n}.js"); h.update(n.encode() + b"\0")
        if os.path.isfile(f):
            with open(f, "rb") as s: b = s.read()
            h.update(b + b"\0"); todo += [m for m in re.findall(r"from './own_([a-z0-9_]+)\.js'", b.decode("utf-8", "replace")) if m not in todo]
    return h.hexdigest()[:12] if names else ""


def files(rows, clock, fps=SR.FPS, size=()):
    """The file name of each scene: the same name = the same pictures (its paper and the drawer's code are in it)."""
    P = [paper(rows, clock, k, fps) for k in range(len(scenes(rows)))]
    tag = "" if not size or tuple(size) == (1920, 1080) else f"|{size[0]}x{size[1]}"
    return [f"scene{k:03d}_" + hashlib.md5((json.dumps(p, sort_keys=True) + stage_mark(p["place"]) + own_mark(p["shots"]) + tag).encode()).hexdigest()[:12] + ".mp4" for k, p in enumerate(P)]


def shares(rows, clock, n, fps=SR.FPS):
    """[the scenes of machine 0, of machine 1, ...]: the longest first, each to the machine with the fewest frames so far; the same answer on every machine."""
    frames = [paper(rows, clock, k, fps)["frames"] for k in range(len(scenes(rows)))]; load, whose = [0] * n, [set() for _ in range(n)]
    for i in sorted(range(len(frames)), key=lambda i: (-frames[i], i)): m = load.index(min(load)); load[m] += frames[i]; whose[m].add(i)
    return whose


def draw(rows, clock, k, path, fps=SR.FPS, size=()):
    """Scene k alone, into path. size = drawn smaller and enlarged to the film's own shape (where a machine's minutes are counted)."""
    _draw_scene(paper(rows, clock, k, fps), path, None, **({"size": size} if size else {}))


def code_words(fps, size=()):
    """ffmpeg's words between a scene's pictures and its file: the one shape all film pieces have."""
    if not size or tuple(size) == (1920, 1080): scale = ""
    elif size[1] > size[0]: scale = f"scale={size[0]}:{size[1]}:flags=lanczos,"
    else: scale = "scale=1920:1080:flags=lanczos,"
    return ["-vf", scale + SHAPE, *CS._code(fps)]


def note_file(p, got, path):
    """A scene's notes beside its film, by film row."""
    with open(path[:-4] + ".json", "w", encoding="utf-8", newline="\n") as f: json.dump({str(p["shots"][int(i)]["row"]) if i.isdigit() else i: v for i, v in got.items()}, f)


def _draw_scene(p, path, procs, size=()):
    """One scene as its own file, in the one shape all film pieces have: written beside, then put in its place, so a stopped run leaves no half scene. Its notes lie beside it, by film row."""
    tmp = tempfile.mkdtemp(prefix="stage_"); part = path + ".part.mp4"
    try:
        sheet = os.path.join(tmp, "paper.json"); frames = os.path.join(tmp, "frames")
        with open(sheet, "w", encoding="utf-8", newline="\n") as f: json.dump(p, f)
        run_draw(sheet, frames, 0, p["frames"], **({} if procs is None else {"procs": procs}), **({"size": size} if size else {}))
        noted = os.path.join(frames, "notes.json"); got = {}
        if os.path.isfile(noted):
            with open(noted, encoding="utf-8") as f: got = json.load(f)
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{p['fps']:g}", "-i", os.path.join(frames, "f%05d.jpg"), *code_words(p["fps"], size), part], capture_output=True, text=True, errors="replace")
        if r.returncode: raise NotDrawn(f"its file could not be written: {(r.stderr or '').strip()[-600:]}")
        note_file(p, got, path)
        os.replace(part, path)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        if os.path.exists(part): os.remove(part)


def film(rows, places, clock, out, lib=None, fps=SR.FPS, procs=None, notes=None, share=None, size=()):
    """The film without sound, as long as the clock's end, to the frame. A scene whose file is there for the same paper and the same drawer is not drawn again, so a later run goes on where one stopped. share=(k, n): only the scenes of
    machine k of n are drawn, nothing is joined and "" comes back. places and lib are not needed here (the rooms are the stage's own); they keep comicshots.film's call."""
    sz = () if not size or tuple(size) == (1920, 1080) else tuple(size)
    notes = notes if notes is not None else []; parts = out + ".scenes"; os.makedirs(parts, exist_ok=True)
    LAST.update(drawn=[], kept=[], notes=notes, rows={}, lacks={})
    papers = [paper(rows, clock, k, fps) for k in range(len(scenes(rows)))]; names = files(rows, clock, fps, size=sz); paths = [os.path.join(parts, n) for n in names]
    mine = range(len(papers)) if share is None else shares(rows, clock, share[1], fps)[share[0]]
    for k, (p, path) in enumerate(zip(papers, paths)):      # one after another: draw.mjs itself uses two browsers
        if k not in mine: continue
        if os.path.isfile(path): LAST["kept"].append(k)
        else:
            try: _draw_scene(p, path, procs, size=sz)
            except NotDrawn as e: raise NotDrawn(f"scene {k} ({p['place']}): {e}") from e
            LAST["drawn"].append(k)
            for n in os.listdir(parts):
                if n.startswith(f"scene{k:03d}_") and not n.startswith(names[k][:-4]): os.remove(os.path.join(parts, n))      # what earlier rows or an earlier drawer made of this scene
        if os.path.isfile(path[:-4] + ".json"):
            with open(path[:-4] + ".json", encoding="utf-8") as f: got = json.load(f)
            lacked = got.pop("lacks", None) or {}
            for x in lacked:      # drawn with a plain stand-in
                if f"the stage lacks {x}" not in notes: notes.append(f"the stage lacks {x}")
            wrong = sorted(x for x in lacked if x.startswith(("place ", "spot ")))      # a room or a spot that is not there makes a wrong film: comiccheck fails it
            if wrong: LAST["lacks"][str(p["shots"][0]["row"])] = wrong
            for x in got.values():      # which run the drawer filmed from another view than written (paper.js, the good side)
                if isinstance(x, dict) and x.get("side") and f"the stage's side, {x['side']}" not in notes: notes.append(f"the stage's side, {x['side']}")
            LAST["rows"].update(got)
    if share is not None: return ""
    lst = out + ".list.txt"
    with open(lst, "w", encoding="utf-8", newline="\n") as f: f.write("".join(f"file '{os.path.abspath(x)}'\n".replace("\\", "/") for x in paths))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "copy", "-an", "-movflags", "+faststart", out], check=True, timeout=900)
    return out
