"""A stand-in film of 96 pieces through the real road from the step scenes to the finished file. No Drive, no key, no Sheet, no upload."""
import json, os, random, resource, shutil, subprocess, threading, time
import numpy as np, soundfile as sf

PIECES, TOTAL, RATE = 96, 830.0, 48000
WORDS = "the old man walked down the long road and saw a small light in the window of the house near the river where his brother once lived before the winter came and nobody spoke about it again until this morning".split()


def rss():
    """The memory of this process and its children now, in MB."""
    kids, out = {}, 0
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                s = open(f"/proc/{d}/stat").read().rsplit(")", 1)[1].split(); kids[int(d)] = (int(s[1]), int(s[21]) * 4096)
            except Exception: pass
    todo = [os.getpid()]
    while todo:
        x = todo.pop(); out += kids.get(x, (0, 0))[1]; todo += [k for k, (pp, _m) in kids.items() if pp == x]
    return out / 1e6


def test_standin(tmp_path, monkeypatch, setting):
    from whatifs import comicfilm as CF, comicstage as CG, paintfilm as PF, paintplan as PP, paintshot as PS, setfilm as SF, stagejob as SJ, voiceheard as VH, release as REL
    for k, x in {"PAINTED_ON": "TRUE", "PAINT_FLOW_ON": "TRUE", "STAGE_OUT_FPS": "30"}.items(): setting(k, x)
    from whatifs import core as C
    import tests.conftest as TC
    old = sorted({k for d in vars(TC).values() if isinstance(d, dict) for k in d if isinstance(k, str) and k in C.DEFAULTS and any(w in k for w in ("LUFS", "PEAK", "BED_UNDER", "SHORT_END", "SOUND", "PHONE", "BREATH", "MUSIC"))} - {"SOUND_NEW_ON", "LINECUT_ON"})
    for k in old: setting(k, str(C.DEFAULTS[k][0]))      # the sound as it ships, not as the old tests hold it
    print("STANDIN cells put to what ships:", old)
    monkeypatch.setattr(VH, "FAKE", False); rnd = random.Random(7); wd = str(tmp_path / "film"); os.makedirs(wd); say = lambda *a: print("STANDIN", *a, flush=True)
    peak = {"mb": 0.0, "disk": 0.0, "at": "", "step": "", "by": {}}; stop = threading.Event(); free0 = shutil.disk_usage(wd).free
    def watch():
        while not stop.wait(1.0):
            m, d = rss(), (free0 - shutil.disk_usage(wd).free) / 1e6; b = peak["by"].setdefault(peak["step"], [0, 0]); b[0], b[1] = max(b[0], m), max(b[1], d)
    threading.Thread(target=watch, daemon=True).start(); T = {}
    def timed(name, fn): peak["step"] = name; t = time.time(); got = fn(); T[name] = round(time.time() - t, 1); say(name, T[name], "s", [round(x) for x in peak["by"].get(name, [0, 0])], "MB memory, disk"); return got
    # --- the voice: 96 sentences by a free speaker, every word with its time
    def voice():
        wave, units, at = [np.zeros(int(.3 * RATE), np.float32)], [], .3
        for i in range(PIECES):
            goal = TOTAL / PIECES * rnd.uniform(.55, 1.45) - .35; text = " ".join(rnd.choice(WORDS) for _ in range(max(4, int(goal * 2.5)))).capitalize() + "."
            subprocess.run(["espeak-ng", "-v", "en-us", "-s", "150", "-w", "/tmp/one.wav", text], check=True); x, r = sf.read("/tmp/one.wav", dtype="float32"); x = np.interp(np.arange(0, len(x) / r, 1 / RATE), np.arange(len(x)) / r, x).astype(np.float32) * .8
            ws = text.split(); n = sum(len(w) + 1 for w in ws); t = at; words = []
            for w in ws: d = len(x) / RATE * (len(w) + 1) / n; words.append({"w": w, "s": round(t, 3), "e": round(t + d, 3)}); t += d
            units.append({"line": i, "who": "narrator", "text": text, "start": round(at, 3), "end": round(t, 3), "words": words}); gap = np.zeros(int(.35 * RATE), np.float32); wave += [x, gap]; at += (len(x) + len(gap)) / RATE
        y = np.concatenate(wave); sf.write(os.path.join(wd, "voice.wav"), y, RATE); return units, len(y) / RATE
    units, sec = timed("voice", voice); clock = CF.clock_of(units); v = {"seconds": round(sec, 3), "clock": clock, "units": units}
    lines = [{"who": "narrator", "say": u["text"], "place": "yard", "seen": "a yard", "size": "whole"} for u in units]; starts = [0.0] + [u["start"] for u in units[1:]] + [v["seconds"]]
    shots = [{"n": i + 1, "lines": [i + 1], "t0": starts[i], "t1": starts[i + 1], "secs": starts[i + 1] - starts[i], "camera": "still", "layers": [{"piece": "sky", "cover": True}], "hits": [{"t": starts[i] + .5, "what": "door_slam"}] if i % 12 == 5 else []} for i in range(PIECES)]
    rows = [{"line": i, "word": 0, "kind": "pair", "place": "yard", "set": "yard", "light": "day", "who": [], "camera": {"size": "whole", "on": "all", "move": "still"}, "sound": "", "words": "", "beats": []} for i in range(PIECES)]
    plan = {"title": "Stand in", "wish": "a light", "engine": "grows", "palette": "warm"}; script = {"drawer": "stage", "plan": plan, "lines": lines, "rows": rows, "painted": {"shots": shots, "plans": [PP.plan(s, {}) for s in shots]}}
    p = {"id": "SCSTANDIN", "idea": "i", "title": "Stand in", "next": "", "step": "scenes", "jobs": 1, "rounds": 0, "plan": dict(plan), "own_mend": True}; CF._keep(p)
    segs, names = PF.segments(script, v), PF.files(script, v); frames = sum(g["frames"] for g in segs); say("seconds", v["seconds"], "pieces", len(segs), "frames", frames, "fps", segs[0]["fps"], "shortest", min(g["frames"] for g in segs), "longest", max(g["frames"] for g in segs))
    parts = os.path.join(wd, "silent.mp4.scenes"); os.makedirs(parts); real = {7, 50, len(segs) - 1}; voice_ = PF._voice_data(wd, v)
    def scene(k):      # a flat colour that says which piece it is, a bar that says which picture of it; three are drawn by the film's own drawer
        g = segs[k]; dest = os.path.join(parts, names[k])
        if k in real: PF._draw_segment(dict(g, plan=PS.film([PS.piece("sky")], secs=g["frames"] / g["fps"], fps=g["fps"])), dest, wd, voice_); return
        q = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", str(g["fps"]), "-i", "pipe:0", *CG.code_words(g["fps"]), dest], stdin=subprocess.PIPE)
        im = np.zeros((1080, 1920, 3), np.uint8)
        for b in range(7): im[:540, b * 274:(b + 1) * 274] = 210 if k >> b & 1 else 40
        for n in range(g["frames"]):
            im[540:] = 90; x = int(n / max(1, g["frames"] - 1) * 1800); im[600:1000, x:x + 120] = (40, 160, 230); q.stdin.write(im.tobytes())
        q.stdin.close(); assert q.wait() == 0
    def draw():
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(3) as ex: list(ex.map(scene, range(len(segs))))
    timed("stand-in scenes", draw)
    timed("kept in the store", lambda: [SF._store(p, f"pscene{k:03d}", wd, [os.path.join("silent.mp4.scenes", n)], {"file": n, "shot": segs[k]["shot"]}) for k, n in enumerate(names)])
    sizes = sum(os.path.getsize(os.path.join(parts, n)) for n in names) / 1e6; shutil.rmtree(parts)      # a new job begins: an empty disk, everything out of the store
    silent = timed("scenes: back and joined", lambda: CF.scenes(p, script, v, wd)); info = REL.probe(silent); say("joined", info, "pieces MB", round(sizes))
    assert PF.LAST["drawn"] == [] and len(PF.LAST["kept"]) == len(segs)
    made = timed("sound", lambda: CF.sound(p, script, v, wd)); film = made["path"]; say("heard", made["heard"], "missed", made["missed"][:5], "sounds", len(made["sounds"]))
    def rest():
        rec = CF.record(p, script, v, made); json.dump(rec, open(os.path.join(wd, "comic.json"), "w")); SF._store(p, "rec", wd, ["comic.json"]); SF._store(p, "film", wd, ["film.mp4", "comic.json"], {"missed": made["missed"]}); return CF._srt(p["id"], wd)
    srt = timed("record, captions, kept", rest); t = open(srt, encoding="utf-8").read(); last = [x for x in t.splitlines() if "-->" in x][-1]; say("captions", t.count("-->"), "last", last)
    # --- what came out
    info = REL.probe(film); say("film", info, "MB", round(os.path.getsize(film) / 1e6))
    raw = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", film, "-vf", "scale=64:36:flags=area,format=gray", "-f", "rawvideo", "-"], stdout=subprocess.PIPE).stdout.read(); a = np.frombuffer(raw, np.uint8).reshape(-1, 36, 64); bad = []; n = 0
    for k, g in enumerate(segs):
        for j in range(g["frames"]):
            if n < len(a) and k not in real:
                seen = sum((int(a[n][4:14, int((b + .5) * 64 / 7) - 1:int((b + .5) * 64 / 7) + 2].mean()) > 125) << b for b in range(7))
                if seen != k: bad.append((n, k, seen, j))
            n += 1
    say("pictures", len(a), "planned", n, "wrong", len(bad), bad[:8])
    pts = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time", "-of", "csv=p=0", film], capture_output=True, text=True).stdout.replace(",", "").split(); d = np.diff(sorted(map(float, pts))); say("gaps between pictures", round(float(d.min()), 4), round(float(d.max()), 4))
    st = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,start_time,duration,sample_rate,pix_fmt,level", "-of", "json", film], capture_output=True, text=True).stdout; say("streams", " ".join(st.split()))
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", film, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.split("Summary:")[-1]; say("loudness", " ".join(e.split()))
    w = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", film, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout; x = np.frombuffer(w, np.float32); db = lambda z: round(20 * np.log10(float(np.sqrt(np.mean(z ** 2))) + 1e-9), 1)
    say("last seconds dB, tenths", [db(x[len(x) - int(16000 * (20 - i) / 10):len(x) - int(16000 * (19 - i) / 10) or None]) for i in range(20)], "last picture mean", float(a[-1].mean()), "sound s", round(len(x) / 16000, 2))
    joins = [n0 / segs[0]["fps"] for n0 in np.cumsum([g["frames"] for g in segs])[:-1]]; jump = [float(np.abs(np.diff(x[int(t * 16000) - 80:int(t * 16000) + 80])).max()) for t in joins]; say("loudest step of the sound at a join", round(max(jump), 3))
    os.makedirs("out", exist_ok=True); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-sseof", "-12", "-i", film, "-vf", "scale=640:-2", "out/end.mp4"]); shutil.copy(srt, "out/words.srt")
    stop.set(); say("TIMES", json.dumps(T)); say("PEAKS MB", json.dumps({k: [round(y) for y in z] for k, z in peak["by"].items()})); say("machine", os.cpu_count(), "processors")
    assert abs(info["sec"] - v["seconds"]) < .2 and len(a) == n and not bad
