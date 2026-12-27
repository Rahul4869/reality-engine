"""PRACTICE, never to be merged: a desk film from its paper to the finished file, stand-in voices, no key, no paid call. film.py draw K = machine K's share of the scenes; film.py join = the film's own road to its end."""
import json, os, shutil, sys, time, types
os.environ["WI_FAKE"] = "1"; os.environ.setdefault("WI_WORK", os.path.abspath("work")); sys.path.insert(0, os.getcwd()); T0 = time.time()
import numpy as np, soundfile as sf
from whatifs import core, comiccheck as CC, comicfilm as CF, comicstage as CG, comicwrite as CW, publicdoor as DOOR, publish as PUB, release as REL, setfilm as SF, stagejob as SJ, storyvoice as SV
from tools import paper_rows as PR
WHAT, K = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0; NOW = core.now_utc(); RATE = 48000; TIMES = {}; FILM = {}
for k, v in {"LONG_ALONE": "comic practice voices 200", "PAUSED": "TRUE", "COMIC_ON": "FALSE", "COMIC_DRAWER": "stage", "COVER_PAINTED_ON": "FALSE", "PUBLIC_GAP_H": "0"}.items(): core.set_setting(k, v)
raw = json.load(open("private/paper.json", encoding="utf-8"))
for r in PR.paper_rows("comicown", "practice", json.dumps(raw)): core.store().append("Stories", [dict(r, ts=core.iso(NOW))])

HEARD = {q["say"]: q for q in json.load(open("private/lines.json", encoding="utf-8"))} if os.path.exists("private/lines.json") else {}      # stand-in voices made on the desk: a line's sound and how long the paper reckons it
def said(l):
    q = HEARD.get(" ".join(l["say"].split())); y, r = sf.read(f"private/v/{q['i']}.ogg", dtype="float32", always_2d=True) if q else (None, 0)
    if y is None: return None, None
    y = y.mean(axis=1); on = np.where(np.abs(y) > 0.01)[0]; y = y[on[0]:on[-1] + 1] if len(on) else y; m = int(len(y) * RATE / r); y = np.interp(np.arange(m) * r / RATE, np.arange(len(y)), y).astype(np.float32); return 0.62 * y / (np.abs(y).max() or 1), max(m / RATE, q["d"])

def speak(st, ep, wd):      # each line as the desk's stand-in voice says it, else a tone as long as the pipeline reckons its words
    os.makedirs(wd, exist_ok=True); units, t = [], 0.0; lines = [b["lines"][0] for b in st["beats"]]
    for l in lines:
        ws = l["say"].split(); a = t + 0.05; u = {"text": l["say"], "start": round(a, 3), "words": []}
        y, long = said(l); u["y"] = y; full = sum(0.16 + 0.03 * len(w) for w in ws)
        for w in ws: d = (0.16 + 0.03 * len(w)) * (long / full if long else 1); u["words"].append({"w": w, "s": round(a, 3), "e": round(a + d - 0.02, 3)}); a += d
        u["end"] = round(a - 0.02, 3); units.append(u); t = a + 0.15
    n = int(t * RATE); y = np.zeros(n, np.float32)
    for j, u in enumerate(units):
        v = u.pop("y")
        if v is not None: i = int(u["start"] * RATE); v = v[:n - i]; y[i:i + len(v)] += v; continue
        for w in u["words"]: i, e = int(w["s"] * RATE), int(w["e"] * RATE); x = np.arange(e - i) / RATE; y[i:e] = 0.25 * np.sin(2 * np.pi * (150 + 40 * (j % 4)) * x) * np.hanning(e - i)
    p = os.path.join(wd, "voice.wav"); sf.write(p, y, RATE); return {"wav": p, "seconds": n / RATE, "timeline": {"units": units}, "clock": []}
SV.speak = speak; UP = []
PUB.yt_upload = lambda path, title, desc, tags, **k: UP.append((k.get("privacy"), title, desc, tags)) or "vidPRIV"; PUB.yt_thumbnail = lambda *a, **k: None
LOOKED = []; CC.looks = lambda *a, **k: LOOKED.append(1) or []; real_judge = CF.judge
def judge(rec, path):
    t = time.time(); st, ev = real_judge(rec, path); TIMES["check"] = round(time.time() - t, 1); FILM.setdefault("checks", []).append([st, {k: ev.get(k) for k in ("why", "faults", "mend", "measures", "not_checked")}]); shutil.copy(path, "out/film.mp4"); json.dump(rec, open("out/comic.json", "w"))
    return "pass", {"why": "practice: the road goes on", "faults": [], "mend": [], "not_checked": []}      # what the real check said stands in report.json
CF.judge = judge; DOOR.judge_ready = lambda form=None: (True, ""); DOOR._judge = lambda: (lambda fid, kind, path: ("pass", {"digest": REL.sha(os.path.join(CF.WORK, fid, "film.mp4"))}))
os.makedirs("out", exist_ok=True); os.makedirs("keep", exist_ok=True)
class Drawn(BaseException): pass

def scenes(p, script, v, wd, now=None):
    rows, clock = script["rows"], v["clock"]; names = CG.files(rows, clock); G = CG.scenes(rows); FILM.update(scenes=len(G), rows=len(rows), seconds=v["seconds"], same_rows=rows == raw["rows"])
    if WHAT == "draw":
        rep = []
        for n in sorted(CG.shares(rows, clock, SJ.MACHINES)[K]):
            q = CG.paper(rows, clock, n); t = time.time(); why = ""
            try: CG.draw(rows, clock, n, os.path.join("keep", names[n]))
            except CG.NotDrawn as x: why = str(x)[:600]
            rep.append({"scene": n, "place": q["place"], "own": sorted({s.get("own") for s in q["shots"] if s.get("own")}), "frames": q["frames"], "s": round(time.time() - t, 1), "why": why}); print(rep[-1], flush=True)
        json.dump(rep, open(f"keep/machine{K}.json", "w")); raise Drawn()
    d = os.path.join(wd, "silent.mp4.scenes"); os.makedirs(d, exist_ok=True); got = [n for n in os.listdir("keep") if n.startswith("scene")]
    for n in got: shutil.copy(os.path.join("keep", n), d)
    FILM["missing"] = [n for n in names if n not in got]
    if FILM["missing"]: raise CF.Waits(f"{len(FILM['missing'])} scenes are missing")
    t = time.time(); notes = []; out = CG.film(rows, {}, clock, os.path.join(wd, "silent.mp4"), notes=notes); FILM["notes"] = notes; FILM["drawn_again"] = list(CG.LAST["drawn"]); TIMES["join"] = round(time.time() - t, 1); return out
SJ.scenes = scenes
for n in ("sound", "covers"):
    def timed(f, n=n):
        def go(*a, **k):
            t = time.time(); r = f(*a, **k); TIMES[n] = round(time.time() - t, 1)
            if n == "covers": [shutil.copy(c, f"out/cover{i + 1}.jpg") for i, c in enumerate(r)]
            else: FILM["sounds"] = r["sounds"]; FILM["missed"] = r["missed"]
            return r
        return go
    setattr(CF, n, timed(getattr(CF, n)))
r = SF.run(NOW, by_hand=True); print("voices:", {k: r.get(k) for k in ("ok", "did", "why", "skipped")}, flush=True)
if not r.get("ok"): sys.exit(1)
core.set_setting("LONG_ALONE", "comic practice")
try: r = SF.run(NOW, by_hand=True)
except Drawn: print(f"machine {K} is done after {time.time() - T0:.0f} s", flush=True); sys.exit(0)
FILM.update(times=TIMES, result={k: str(v)[:300] for k, v in r.items() if k in ("ok", "why", "waits", "status", "sent", "sec", "skipped", "id")}, up=UP, looks_asked=len(LOOKED), all_s=round(time.time() - T0, 1)); json.dump(FILM, open("out/report.json", "w"), indent=1, default=str)
print("film:", FILM["result"], TIMES, "missing", len(FILM.get("missing", [])), flush=True); sys.exit(0 if r.get("ok") else 1)
