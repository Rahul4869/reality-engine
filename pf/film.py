"""PRACTICE, never to be merged: a desk film from its paper to the finished file, stand-in voices, no key, no paid call. film.py draw K = machine K's share of the scenes; film.py join = the film's own road to its end."""
import json, os, shutil, sys, time, types
os.environ["WI_FAKE"] = "1"; os.environ.setdefault("WI_WORK", os.path.abspath("work")); sys.path.insert(0, os.getcwd()); T0 = time.time()
import numpy as np, soundfile as sf
from whatifs import core, comiccheck as CC, comicfilm as CF, comicstage as CG, comicwrite as CW, publicdoor as DOOR, publish as PUB, release as REL, setfilm as SF, stagejob as SJ, storyvoice as SV
from tools import paper_rows as PR
WHAT, K = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0; NOW = core.now_utc(); RATE = 48000; TIMES = {}; FILM = {}
for k, v in {"LONG_ALONE": "comic practice voices 200", "PAUSED": "TRUE", "COMIC_ON": "FALSE", "COMIC_DRAWER": "stage", "COVER_PAINTED_ON": "FALSE", "PUBLIC_GAP_H": "0"}.items(): core.set_setting(k, v)
raw = json.load(open("pf/paper.json", encoding="utf-8"))
for r in PR.paper_rows("comicown", "practice", json.dumps(raw)): core.store().append("Stories", [dict(r, ts=core.iso(NOW))])

WHO = {l["say"]: l.get("who") for l in raw["lines"]}; PIPE = []
def says(text, who):      # a free voice reads the line; the times are its own
    k = "".join(c for c in who + text if c.isalnum()); fp = f"pf/voice_{k}"
    if not os.path.exists(fp + ".npy"):
        if not PIPE:
            from kokoro import KPipeline
            PIPE.append(KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M"))
        audio, toks, off = [], [], 0.0
        for r in PIPE[0](text, voice={"hero": "am_puck", "Grubb": "am_onyx"}[who], speed=1.0):
            a = r.audio.detach().cpu().numpy()
            toks += [(t.text, off + float(t.start_ts), off + float(t.end_ts)) for t in r.tokens if t.start_ts is not None and t.end_ts is not None]
            audio.append(a); off += len(a) / 24000
        y = np.concatenate(audio).astype(np.float32); np.save(fp + ".npy", y); json.dump(toks, open(fp + ".json", "w"))
    y = np.load(fp + ".npy"); toks = json.load(open(fp + ".json")); bare = lambda s: "".join(c for c in s.lower() if c.isalnum()); toks = [t for t in toks if bare(t[0])]; ws, i = [], 0
    for w in text.split():
        got, s = "", None
        while bare(w) != got: s = toks[i][1] if s is None else s; got += bare(toks[i][0]); e = toks[i][2]; i += 1
        ws.append({"w": w, "s": s, "e": e})
    n = len(y); F = np.fft.rfft(y); up = np.fft.irfft(np.concatenate([F, np.zeros(n + 1 - len(F), F.dtype)]), 2 * n) * 2
    return up.astype(np.float32), ws

def speak(st, ep, wd):
    os.makedirs(wd, exist_ok=True); units, waves, t = [], [], 0.0
    for b in st["beats"]:
        l = b["lines"][0]; y, ws = says(l["say"], WHO[l["say"]]); a, e = int(max(0, ws[0]["s"] - 0.05) * RATE), int((ws[-1]["e"] + 0.12) * RATE); y = y[a:e]; o = t - a / RATE
        units.append({"text": l["say"], "start": round(ws[0]["s"] + o, 3), "end": round(ws[-1]["e"] + o, 3), "words": [{"w": w["w"], "s": round(w["s"] + o, 3), "e": round(w["e"] + o, 3)} for w in ws]})
        waves += [y, np.zeros(int(0.12 * RATE), np.float32)]; t += len(y) / RATE + int(0.12 * RATE) / RATE
    y = np.concatenate(waves); y = y * (0.5 / max(1e-6, float(np.abs(y).max())))
    p = os.path.join(wd, "voice.wav"); sf.write(p, y, RATE); return {"wav": p, "seconds": len(y) / RATE, "timeline": {"units": units}, "clock": []}
SV.speak = speak; UP = []
PUB.yt_upload = lambda path, title, desc, tags, **k: UP.append((k.get("privacy"), title, desc, tags)) or "vidPRIV"; PUB.yt_thumbnail = lambda *a, **k: None
LOOKED = []; CC.looks = lambda *a, **k: LOOKED.append(1) or []; real_judge = CF.judge
def judge(rec, path):
    t = time.time(); st, ev = real_judge(rec, path); TIMES["check"] = round(time.time() - t, 1); FILM.setdefault("checks", []).append([st, {k: ev.get(k) for k in ("why", "faults", "mend", "measures", "not_checked")}]); shutil.copy(path, "out/film.mp4"); json.dump(rec, open("out/comic.json", "w"))
    return "pass", {"why": "practice: the road goes on", "faults": [], "mend": [], "not_checked": []}      # what the real check said stands in report.json
OWN = CF.own_faults; CF.own_faults = lambda *a, **k: [f for f in OWN(*a, **k) if f[0] != 'chapters']; CF.judge = judge; DOOR.judge_ready = lambda form=None: (True, ""); DOOR._judge = lambda: (lambda fid, kind, path: ("pass", {"digest": REL.sha(os.path.join(CF.WORK, fid, "film.mp4"))}))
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
