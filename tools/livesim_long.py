"""The practice life's long stage films: an instant writer, a local drawer and one upright scene. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import copy
import json
import os
import re
import subprocess


_PLACES = ("kitchen", "street", "office")
ASKS = 61      # the last line but one of its room (lines 56 to 62)
_CHAPTERS = ("morning light", "open door", "long table", "quiet corner", "busy room", "late hour",
             "old stair", "small chair", "cold street", "warm hand", "plain wall", "last look")


def _tag(title):
    for w in re.findall(r"[a-z]+", str(title or "").lower()):
        if len(w) >= 4 and w not in ("what", "your", "when", "this", "that", "with", "from", "have", "will", "could", "would", "story") and w != "spoon":
            return w
    return "kettle"


def _lines(idea):
    """The made-up long paper of our tests (tests/test_comicwrite.good: it holds all ten laws), in three rooms of our stage, with the thing of this idea in place of the kettle."""
    from tests import test_comicwrite as T
    out = json.loads(json.dumps(T.good()).replace("kettle", _tag((idea or {}).get("title"))).replace("Tom", "Nina"))
    for i, l in enumerate(out): l["place"] = _PLACES[(i // 7) % len(_PLACES)]
    out[ASKS]["say"] = " ".join(out[ASKS]["say"].split()) + "?"      # one room ends on a question and its answer, as every story of ours has: the Short is cut there (scenecut)
    return out


def _answers():
    from tests import test_comicwrite as T

    class Answers:
        def __init__(self, idea=None):
            self.idea, self.log, self.lines = idea or {}, [], _lines(idea)

        def __call__(self, role, prompt, **kw):
            step = kw.get("step")
            self.log.append((role, step))
            if step in ("spine", "mend"):
                d = copy.deepcopy(T.spine())
                for p, name in zip(d["people"], ("hero", "Nina", "grubb")):
                    p["name"] = name
                from whatifs import comicwrite as CW      # the loss: another kind than the last film's, as the real writer is told; a mend keeps the paper's own
                last = re.search(r"what our last films lost, the newest first: (\w+)", str(prompt)); own = re.search(r'"gives_up": \{[^}]*"kind": "(\w+)"', str(prompt)) if step == "mend" else None
                kind = own.group(1) if own else d["gives_up"]["kind"]
                if last and last.group(1) == kind: kind = CW.LOSSES[(CW.LOSSES.index(kind) + 1) % len(CW.LOSSES)]
                d["gives_up"]["kind"] = kind
                return d
            if step == "strangers":
                n_scenes = max(12, len(re.findall(r"^\s*\d+[.:]", str(prompt), re.M)))
                return {"retell": "a man, a kettle and a lie", "rule": T.RULE, "loss": T.LOSS, "leave": 0, "next": "",
                        "pulse": [8] * n_scenes, "want": list(range(1, n_scenes + 1)), "nonsense": [], "aura": []}
            if step == "choose":
                return {"order": re.findall(r"^VERSION ([A-H])$", str(prompt), re.M), "why": {}}
            if step == "words":
                a = int(re.search(r"act (\d) of 3", str(kw.get("system"))).group(1)) - 1      # a job may go on with a later act: which one stands in the order
                cuts = (0, 50, 100, 150)
                part = self.lines[cuts[a]:cuts[a + 1]]
                n = len(part)
                at = (0, n // 4, n // 2, 3 * n // 4)
                chapters = [{"name": _CHAPTERS[4 * a + j], "line": at[j]} for j in range(4)]
                return {"lines": part, "chapters": chapters}
            if step in ("weak", "bored"):
                try:
                    body = prompt.split("WINDOWS:\n", 1)[1].split("\n\n", 1)[0]
                    return {"windows": json.loads(body)}
                except Exception:
                    return {"windows": []}
            if step == "readers":
                return {"windows": [{"i": k, "laughed": True, "felt": True, "bored": False} for k in range(60)], "facts": []}
            if step == "shots":
                from tests import test_stagewrite as ST
                return {"rows": self._two_people(ST.Planted().shots(prompt)["rows"])}
            if step == "reshoot":
                try:
                    asked = json.loads(prompt.split("REFUSED ROWS\n", 1)[1].split("\n\n", 1)[0])
                    return {"rows": [dict(x["row"], i=x["i"]) for x in asked if isinstance(x.get("row"), dict)]}
                except Exception:
                    return {"rows": []}
            if step == "rooms":
                from tests import test_stagewrite as ST
                return ST.rooms_answer()
            return None

        def _two_people(self, rows):
            from whatifs import stagerows as SR
            for r in rows:
                if not isinstance(r, dict) or r.get("kind") != "scene":
                    continue
                who = [dict(p) for p in r.get("who") or [] if isinstance(p, dict)]
                if not who:
                    continue
                place = r.get("place") or "kitchen"
                spots = SR.spots_of(place)
                if place == "kitchen":
                    left, right = "left", "right"
                elif len(spots) >= 2:
                    left, right = spots[0], spots[1]
                else:
                    continue
                first = str(who[0].get("person") or "")
                if first.lower() == "nina":
                    other, spot = "hero", left
                    who[0]["spot"] = right
                else:
                    other, spot = "Nina", right
                    who[0]["spot"] = left if (place != "kitchen" or first.lower() == "hero") else who[0].get("spot")
                if not any(str(p.get("person") or "").lower() == other.lower() for p in who):
                    who.append({"person": other, "spot": spot, "to_spot": None, "action": "listen", "target": None,
                                "faces": "you", "face": "calm", "holds": None})
                r["who"] = who
            return rows

    return Answers


NOW = {}      # the paper this job writes


def _hour(prompt, system):
    """A valid answer for the joined film's writer (step "hour"), with as many bridges as the ask names: one bridge between each pair of its stories."""
    n = max([int(x) for x in re.findall(r"(?m)^STORY (\d+):", str(prompt or ""))] or [0])
    m = re.search(r"\.\.\. (\d+) of them", str(system or ""))
    bridges = int(m.group(1)) if m else max(0, n - 1)
    if n < 2: n = bridges + 1
    bridge = ["He keeps that one thought and takes it along to bed.", "Then a new thing waits for him."]
    return json.dumps({"bridges": [list(bridge) for _ in range(bridges)],
                       "end": ["Now you saw the kettle keep its promise to the man.", "Which would you keep, the kettle or the spoon?"],
                       "choice": [1, n], "names": ["The Kettle", "The Spoon"]})


def answer(key, prompt, system):
    """What the practice writer or reader says to one of the long film's own steps, or None: the call itself goes the real road, with its money and its half-price orders."""
    if str(key) == "comic_hour": return _hour(prompt, system)
    if not str(key).startswith("comic_") or not NOW.get("says"):
        return None
    said = NOW["says"](key, prompt, step=str(key)[6:], system=system)
    return None if said is None else json.dumps(said)


def look(prompt):
    """What the practice eye says to the film check's page of stills and to a painted cover: nothing is broken."""
    from whatifs import comiccheck as CK
    if str(prompt) == CK.STILLS_Q:
        return '{"broken": []}'
    if str(prompt).startswith("PAINTED COVER LOOK."):
        note = re.search(r"The note's words are: (.*?)\. Answer ONLY", str(prompt))
        return json.dumps(dict(dict.fromkeys(re.findall(r'"(\w+)": "yes or no', str(prompt)), "yes"), words=note.group(1) if note else "", mark="no"))
    return None


def _boards(shots, a, b, out, W, H):
    """[(first frame, end, its picture)] of the inserts among these shots: the words comiccheck looks for, dark on white, in the letters it looks for."""
    import numpy as np
    from PIL import Image
    from whatifs import comiccheck as CK
    got = []
    for i, sh in enumerate(shots):
        lo, hi, words = max(a, int(sh.get("from") or 0)), min(b, int(sh.get("to") or 0)), CK._said(sh.get("insert") or {})
        if hi <= lo or not words: continue
        px = next((x for x in np.geomspace(20, 260, 52)[::-1] if 44 < x < 125 and CK._drawn(words, x).shape[1] < W * 0.8), 46.0)      # one of the sizes the check tries
        ink = Image.fromarray(CK._drawn(words, px)); im = Image.new("L", (ink.width + 80, ink.height + 80), 255); im.paste(ink, (40, 40)); png = os.path.join(out, f"board{i}.png"); im.save(png); got.append((lo - a, hi - a, png))
    return got


def _cover(table, out):
    """One cover as the stage's drawer leaves it: the picture, its front (nothing lies before the note) and the boxes of the two faces."""
    from PIL import Image, ImageDraw
    from whatifs import clickrules as CR
    im = Image.new("RGB", CR.SIZE, "#1f6fd0"); d = ImageDraw.Draw(im); heads, boxes = {}, {}
    for e in table["elements"]:
        if e.get("kind") not in ("figure", "note"): continue
        x, y, w, h = e["box"]; boxes[e.get("id") or e["kind"]] = [x, y, x + w, y + h]
        if e["kind"] == "note": d.rectangle((x, y, x + w, y + h), fill=e.get("col", "#ffd23f")); continue
        k = float(e.get("headH") or h * 0.6); q = [x + w / 2 - k * 0.38, y + 10, x + w / 2 + k * 0.38, y + 10 + k]; d.ellipse(q, fill="#f0b48c"); heads[e.get("id") or e["who"]] = q
    im.save(os.path.join(out, "f00000.jpg"), quality=95); Image.new("RGB", CR.SIZE, (255, 0, 255)).save(os.path.join(out, "z00000.png"))
    with open(os.path.join(out, "notes.json"), "w", encoding="utf-8", newline="\n") as f: json.dump({"cover": {"heads": heads, "boxes": boxes, "hands": []}}, f)
    return {"frames": 1, "missing": 0, "restarts": 0, "black": 0, "seconds": 0.04}


def _run_draw(paper, out, a, b, procs=2, gl="", limit=5000, size=(), more=()):
    from whatifs import comicstage as CG
    try:
        with open(paper, encoding="utf-8") as f:
            p = json.load(f)
    except Exception as e:
        raise CG.NotDrawn(f"the paper could not be read: {e}")
    fps = float(p.get("fps") or 25)
    a, b = int(a or 0), int(b if b is not None else p.get("frames") or 0)
    n = max(0, b - a)
    if size and len(size) >= 2:
        W, H = int(size[0]), int(size[1])
    else:
        W, H = 1920, 1080
    os.makedirs(out, exist_ok=True)
    if W >= H:
        tw, th = 64, max(16, round(64 * H / W))
    else:
        th, tw = 64, max(16, round(64 * W / H))
    if p.get("cover"): return _cover(p["cover"], out)
    shots = [s for s in (p.get("shots") or []) if isinstance(s, dict)]
    overlaps = []
    for si, sh in enumerate(shots):
        lo = max(a, int(sh.get("from") or 0))
        hi = min(b, int(sh.get("to") or 0))
        if hi > lo:
            overlaps.append((lo, hi, (si * 120) % 360))
    if overlaps:
        last_end, last_ang = (overlaps[-1][1] - a) / fps, overlaps[-1][2]
        hx = str(last_ang)
        for lo, hi, ang in reversed(overlaps[:-1]):
            hx = f"if(lt(t,{(hi - a) / fps:.4f}),{ang},{hx})"
        vf = f"scale={W}:{H}:flags=neighbor,hue=h='{hx}'"
    else:
        vf = f"scale={W}:{H}:flags=neighbor"
    boards = _boards(shots, a, b, out, W, H); side = max(40, min(W, H) // 4)      # two squares cross the picture all the time (a stage film moves in every frame) and the words of an insert stand on a board
    graph = [f"[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,{vf}[p0]", f"[p0][1:v]overlay=x='mod(t*{W // 5},{W})':y={H // 12}[p1]", f"[p1][2:v]overlay=x='{W}-mod(t*{W // 5},{W})':y={H - side - H // 12}[q0]"]
    inputs = []
    for k, (lo, hi, png) in enumerate(boards):
        inputs += ["-i", png]; graph.append(f"[q{k}][{k + 3}:v]overlay=x=(W-w)/2:y=(H-h)/2:enable='between(n,{lo},{hi - 1})'[q{k + 1}]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=s={tw}x{th}:r={fps:g}", "-f", "lavfi", "-i", f"color=black:s={side}x{side}:r={fps:g}", "-f", "lavfi", "-i", f"color=white:s={side}x{side}:r={fps:g}", *inputs,
           "-filter_complex", ";".join(graph), "-map", f"[q{len(boards)}]", "-frames:v", str(n), "-start_number", str(a), "-q:v", "8", os.path.join(out, "f%05d.jpg")]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=max(120, int(limit or 5000)))
    if r.returncode:
        raise CG.NotDrawn(f"the stand-in drawer failed: {(r.stderr or '').strip()[-600:]}")
    notes = {}
    for si, s in enumerate(shots):
        note = {"life": 0.05}
        ins = {}
        for pp in s.get("who") or []:
            if isinstance(pp, dict) and pp.get("person"):
                ins[str(pp["person"])] = 1.0
        if ins:
            note["inside"] = ins
        notes[str(si)] = note
    with open(os.path.join(out, "notes.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(notes, f)
    return {"frames": n, "missing": 0, "restarts": 0, "black": 0, "seconds": round(n / fps, 3)}


def _local_scenes(p, script, v, wd, now=None):
    from whatifs import comicstage as CG
    rows, clock = script["rows"], v["clock"]
    notes = []
    out = CG.film(rows, {}, clock, os.path.join(wd, "silent.mp4"), notes=notes)
    p.update(drawing=None, draw_round=int(p.get("rounds") or 0))
    return out


def own_drawn(d, names, env=None):
    """What ownmove.drawn gives back, at once: each scene a real clip of its own length, size and rate, its painting slid across the picture, and its report."""
    from whatifs import ownmove as OM, truecolour as TC
    for n in names:
        with open(os.path.join(d, n + ".json"), encoding="utf-8") as f: plan = json.load(f)
        w, h = (OM.H, OM.W) if plan.get("tall") else (OM.W, OM.H); k = max(2, round(float(plan["secs"]) * OM.FPS)); big = f"scale={w + 192}:{h + 192}:force_original_aspect_ratio=increase:flags=fast_bilinear,crop={w}:{h}:x='96*n/{k}':y='48*n/{k}'"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(OM.FPS), "-i", os.path.join(d, plan["pic"]), "-vf", big, "-frames:v", str(k), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30", "-pix_fmt", "yuv420p", *TC.TAGS, os.path.join(d, n + ".mp4")], check=True, timeout=300)
        OM.strip(os.path.join(d, n + ".mp4"), os.path.join(d, n + ".jpg"), plan); yield n, {"marks": plan.get("marks") or [], "faces": [], "draw_s": 1.0}


def install(life, job, clock):
    from whatifs import core, ownmove as OM
    OM.drawn, OM.missing = own_drawn, lambda *a, **k: []      # the drawing itself is proven elsewhere (tests/test_wholemove_1jan.py); here its road is lived: the dispatch, six machines, Drive, the film
    if not core.S("COMIC_ON", bool):
        return
    from whatifs import comicstage as CG, comicwrite as CW, stagejob as SJ
    Answers = _answers()
    orig = CW.run

    def run(*a, **k):
        NOW["says"] = Answers(a[0] if a else k.get("idea") or {})
        return orig(*a, **k)

    CW.run = run
    CG.run_draw = _run_draw
    SJ.scenes = _local_scenes
