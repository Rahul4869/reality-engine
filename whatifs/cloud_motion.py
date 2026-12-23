"""FREE MOTION, the machine's side: an open model turns a Short's pictures into clips on one rented machine that counts its own money. It stands alone. See docs/CURRENT/SYSTEM.md."""
import time
T0 = time.time()                    # on the machine: the moment our code starts there
import base64, io, json, os, signal, sys, threading
if __package__: modal = None        # inside the pipeline: only this file's sums are read, the client is never asked for (it lives in a folder of its own, whatifs/freemotion.py `_py`)
else: import modal

# ---- the money (modal.com/pricing, read 22 Dec 2026: USD a second, billed for the card, the cores and the memory together)
B200, CORE, GIB = 0.002081, 0.0000131, 0.00000222
RATE = B200 + 8 * CORE + 192 * GIB          # the machine that films; its LIMITS are counted, so the count is high, never low
FETCH_RATE = 4 * CORE + 32 * GIB            # the one without a card that brings the model's weights, and anything before a machine is asked for
USD_RUN_MOST = 1.50                         # one run's most, whatever is asked of it
BOOT, TAIL = 60, 15                         # seconds counted for the start and the end nobody sees
# ---- the time, MEASURED 22 Dec 2026 (BRIEFS/FREE_MOTION_RESULT.md): 212 s a start with BOOT in it, then machine seconds for each second of clip
LOAD_S = 152
GEN = {(480, 832): 1.88, (720, 1280): 4.09}
FPS = 24
# ---- THE TAKES OF A FELT SHORT (FELTM, 23 Dec 2026): several tries a shot in one start. MEASURED 23 Dec 2026 over 9 starts of the film made by hand: the model is in after 39 to 86 s, the
# first clip of a start takes 17 s more than the ones after it, 97 frames at 720 x 1280 take 15.5 s
START_S = 15                                # what a felt start counts for the seconds nobody sees: the bill of 23 Dec 2026 shows 3 on each of three starts (what is ASKED keeps BOOT: the wait for a machine)
TAKES_LOAD_S, FIRST_S = 105, 17
TAKES_USD_MOST = 2.60                       # one start's most: eight shots, 19 takes of 125 frames and 4 made again
REMAKES, SHOT_REMAKES = 4, 2                 # takes made again in one start, all shots together; and of one shot: a hopeless one does not eat what the others need
GOES_ON = 5                                 # a clip that goes on starts on the last five frames of the one before it
# ---- the model (its licence, OpenMDW-1.1, allows this use), pinned to one commit; the weights are the one thing kept over there
MODEL = "nvidia/Cosmos3-Super-Image2Video-4Step"
COMMIT = "a92356b72a2f252056ffa3366f4d3c93d93c06ed"
MARK = f"cosmos.{COMMIT}.ok"                # written beside the weights once all of them are there
AT = os.environ.get("FREE_MOTION_WEIGHTS") or "/w"


def frames_of(secs): return 4 * round((float(secs) + 0.2) * FPS / 4) + 1            # the model makes 4n+1 frames: 5 s = 125
def least_of(secs): return int(float(secs) * FPS)                                  # a clip with fewer is too short for its shot
def clip_s(j): return GEN[(int(j["w"]), int(j["h"]))] * frames_of(j["secs"]) / FPS
def need_s(jobs): return BOOT + LOAD_S + sum(clip_s(j) for j in jobs)              # machine seconds, when nothing goes wrong
def grid(secs): return 4 * max(1, round((float(secs) * FPS - 1) / 4)) + 1           # 125/24 s asked = 125 frames (frames_of adds 0.2 s first: that is the old order's "5 s")
def take_s(j): return GEN[(int(j["w"]), int(j["h"]))] * int(j["n"]) / FPS
def takes_s(jobs, tries=True):
    """Machine seconds of an order of takes: one of every shot, or (tries) all that are asked and the ones that may be made again."""
    return BOOT + TAKES_LOAD_S + FIRST_S + sum(take_s(j) * (j["tries"] if tries else 1) for j in jobs) + (REMAKES * max((take_s(j) for j in jobs), default=0) if tries else 0)


def fault(v, still, least, drop):
    """What is wrong with a clip (frames, of which the first, the middle and the last are read) beside the picture it starts on: 'short', 'flat',
    'frozen', 'dark' (its first frame is more than `drop` grey steps darker than its picture) - or ''."""
    import numpy as np
    if len(v) < max(2, least): return "short"
    a, b, c = (np.asarray(v[k]).astype("int16") for k in (0, len(v) // 2, len(v) - 1)); grey = np.array([0.299, 0.587, 0.114])
    if b.std() < 4: return "flat"
    if max(np.abs(a - b).mean(), np.abs(b - c).mean()) < 0.3: return "frozen"
    return "dark" if (a @ grey).mean() < (np.asarray(still) @ grey).mean() - drop else ""


# ------------------------------------------------------------------ on the machine
def _load():
    import torch
    from diffusers import Cosmos3DistilledModularPipeline
    big = ("transformer", "vae"); p = Cosmos3DistilledModularPipeline.from_pretrained(os.path.join(AT, "cosmos"))
    lack = lambda: [k for k in big if getattr(p, k, None) is None]                  # the library only warns, it does not stop
    try: p.load_components(dtype=torch.bfloat16, device_map={k: "cuda" for k in big}, disable_mmap={k: True for k in big})      # straight to the card
    except Exception: pass
    if lack(): p.load_components(dtype=torch.bfloat16); p.to("cuda")                 # the model card's plain way, slower
    if lack(): raise RuntimeError("the model did not load")
    p.disable_safety_checker()                                                     # the library's own switch: that filter blurs faces and needs a second, gated download
    torch.cuda.synchronize(); return p


def _gen(p, text, dur, n, w, h, seed, **held):
    import numpy as np, torch
    words = {"temporal_caption": text, "duration": dur, "fps": float(FPS), "resolution": {"H": h, "W": w}, "aspect_ratio": "9,16"}
    v = p(prompt=json.dumps(words), **held, num_frames=n, height=h, width=w, fps=float(FPS), add_resolution_template=False,
          add_duration_template=False, generator=torch.Generator("cuda").manual_seed(seed), output="videos")
    v = v[0] if isinstance(v[0], (list, tuple)) else v
    return [np.asarray(f.convert("RGB")) for f in v]


def _make(p, j, im, seed): return _gen(p, j["text"], f"{float(j['secs']):g}s", frames_of(j["secs"]), int(j["w"]), int(j["h"]), seed, image=im)


def _shoot(p, j, first, last, tail, seed):
    """One take of a felt shot, ordered as the film made by hand was: from its picture; on from the last five frames of the clip before it (`tail`); or from a first picture to a last one."""
    from PIL import Image
    n, w, h = int(j["n"]), int(j["w"]), int(j["h"]); ask = lambda **held: _gen(p, j["words"], f"{round(n / FPS)}s", n, w, h, seed, **held)
    if not tail and last is None: return ask(image=first)
    a, at = (list(tail), (0, 1)) if tail else ([first], (0,))
    if last is not None: a, at = a + [Image.blend(a[-1], last, min(1.0, k / (n - 5))) for k in range(len(a), n)], at + ((n - 1) // 4,)
    return ask(video=a, condition_frame_indexes_vision=at, condition_video_keep="first")


def _mp4(v):
    import tempfile
    import imageio.v2 as imageio
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "clip.mp4")
        with imageio.get_writer(p, fps=FPS, codec="libx264", quality=None, macro_block_size=1, pixelformat="yuv420p", output_params=["-crf", "12", "-preset", "fast"]) as wr:
            for f in v: wr.append_data(f)
        with open(p, "rb") as f: return f.read()


def watch(p, rate, t0=T0, boot=BOOT):
    """The machine ends itself at its money (`allow`) or its time (`until`), whatever it is doing. (Both machines' watch: cloud_pictures.py's too.)"""
    def look():
        while (time.time() - t0 + boot) * rate < p["allow"] and time.time() < p["until"]: time.sleep(0.25)
        os._exit(9)
    threading.Thread(target=look, daemon=True).start()


def film(p):
    """Every clip of one Short on this machine, sent home one by one as it is made (nothing is written down here). p = {jobs, allow (USD), until (the
    clock time after which nobody waits), drop}. It says when it starts, so a second start by itself is seen at home. The money: a clip that could
    pass `allow` is not begun, and a watch ends the machine at `allow` whatever it is doing. A faulty clip is made once more, with another seed."""
    from PIL import Image
    usd = lambda more=0.0: (time.time() - T0 + BOOT + more) * RATE
    yield {"hello": round(time.time() - T0, 1)}
    if usd(LOAD_S) > p["allow"] or time.time() > p["until"]: yield {"end": "stop"}; return
    watch(p, RATE); pipe = _load(); yield {"loaded": round(time.time() - T0, 1)}
    for n, j in enumerate(p["jobs"]):
        if usd(clip_s(j) * 1.3) > p["allow"]: yield {"end": "stop"}; return
        im = Image.open(io.BytesIO(base64.b64decode(j["png"]))).convert("RGB")
        for take in (0, 1):
            v = _make(pipe, j, im, int(j["seed"]) + take); bad = fault(v, im, least_of(j["secs"]), p["drop"])
            if not bad or usd(clip_s(j) * 1.3) > p["allow"]: break
        yield {"i": j["i"], "takes": take + 1, "fault": bad, "mp4": b"" if bad else _mp4(v)}
        if bad == "flat" and not n: yield {"end": "flat"}; return                     # the first one is an even grey twice: the rest would be paid for nothing
    yield {"end": ""}


def _sift(v, still, j, drop, path):
    """What code says of a take before the next one hangs on it, and the take as a file: cloud_motion's own faults first, then takepick.code (part P; not there = nothing is thrown out by it)."""
    if len(v) < 2: return {"fault": "none", "ok": False, "why": [], "mp4": b""}
    bad = fault(v, still, int(j["n"]) - 4, drop); mp4 = _mp4(v)
    if bad: return {"fault": bad, "ok": False, "why": [bad], "mp4": mp4}
    try:
        with open(path, "wb") as f: f.write(mp4)
        import takepick
        r = takepick.code(path, j["kind"]); return {"fault": "", "ok": bool(r["ok"]), "why": [str(x) for x in r["why"]], "mp4": mp4}
    except Exception as e: return {"fault": "", "ok": True, "why": [f"not sifted ({type(e).__name__})"], "mp4": mp4}


def takes(p):
    """A felt Short's clips on this machine: every shot's tries by seed, sent home as they are made. p = {jobs, files, remakes, allow, until, drop}; a job = {i, first, last, after, words, kind, tries, n,
    w, h, seed}, a shot before the one that goes on from it. While the card makes the next take the processor writes, sifts and sends the one before. The rules:
     - a clip that goes on waits for its parent's pick (the lowest seed code throws out nothing of) and starts on that take's last five frames; a parent with none = it is not made here;
     - the money of every later shot's first try is kept: a second try is not begun on it, and no take that could pass `allow` or `until` is begun;
     - up to `remakes` takes are made again with new seeds, two a shot at most: a parent's at once, the others' at the end, the emptiest shot first;
     - a take that breaks costs itself alone, two in a row end the start; so does a first shot of even grey."""
    import tempfile
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image
    fits = lambda s: (time.time() - T0 + START_S + s) * RATE <= p["allow"] and time.time() + s <= p["until"]
    yield {"hello": round(time.time() - T0, 1)}
    if not fits(TAKES_LOAD_S - time.time() + T0): yield {"end": "stop"}; return
    watch(p, RATE, T0, START_S); pipe = _load(); yield {"loaded": round(time.time() - T0, 1)}
    pic = {k: Image.open(io.BytesIO(base64.b64decode(b))).convert("RGB") for k, b in p["files"].items()}
    jobs, made, line, d, hand = p["jobs"], {j["i"]: [] for j in p["jobs"]}, [], tempfile.mkdtemp(), ThreadPoolExecutor(3); on = {j["after"] for j in jobs}; left, broke, end = p["remakes"], 0, ""
    stands = lambda i: [x for x in made[i] if x["said"].result()["ok"]]                                        # waits until the takes of this shot are sifted
    more = lambda j: len(made[j["i"]]) < j["tries"] + SHOT_REMAKES
    def shoot(j, go):
        nonlocal broke
        k = len(made[j["i"]]); t = time.time(); tail = [Image.fromarray(f) for f in go["end"]] if go else None; first = tail[0] if tail else pic[j["first"]]; err = ""
        try: v = _shoot(pipe, j, first, pic.get(j.get("last")), tail, int(j["seed"]) + k); broke = 0
        except Exception as e: v, err = [], type(e).__name__[:40]; broke += 1
        x = {"i": j["i"], "take": k, "seed": int(j["seed"]) + k, "from": go["take"] if go else None, "s": round(time.time() - t, 1), "err": err, "end": v[-GOES_ON:]}
        x["said"] = hand.submit(_sift, v, first, j, p["drop"], os.path.join(d, f"{j['i']}_{k}.mp4")); made[j["i"]].append(x); line.append(x)
    def home(wait=False):
        while line and (wait or line[0]["said"].done()): x = line.pop(0); yield {k: x[k] for k in ("i", "take", "seed", "from", "s", "err")} | x["said"].result()
    for n, j in enumerate(jobs):
        go = next(iter(stands(j["after"])), None) if j["after"] is not None else None
        if j["after"] is not None and not go: continue
        later = sum(take_s(x) for x in jobs[n + 1:])
        while broke < 2 and (len(made[j["i"]]) < j["tries"] or (left and j["i"] in on and more(j) and not stands(j["i"]))):
            again = len(made[j["i"]]) >= j["tries"]
            if not fits(take_s(j) * 1.3 + (later if made[j["i"]] else 0)): end = "stop"; break
            left -= again; shoot(j, go); yield from home()
        if not n and made[j["i"]] and all(x["said"].result()["fault"] == "flat" for x in made[j["i"]]): end = "flat"
        if broke > 1: end = "crash"
        if end in ("flat", "crash"): break
    while left and not end:
        q = [j for j in jobs if j["i"] not in on and made[j["i"]] and more(j) and len(stands(j["i"])) < j["tries"]]
        if not q: break
        j = min(q, key=lambda x: len(stands(x["i"])))
        if not fits(take_s(j) * 1.3): break
        left -= 1; go = next(iter(stands(j["after"])), None) if j["after"] is not None else None; shoot(j, go); yield from home()
        if broke > 1: end = "crash"
    yield from home(wait=True); yield {"end": end}


def fetch():
    from huggingface_hub import snapshot_download
    snapshot_download(MODEL, revision=COMMIT, local_dir=os.path.join(AT, "cosmos"), ignore_patterns=["assets/*", "*.mp4"])
    with open(os.path.join(AT, MARK), "w") as f: f.write(COMMIT)
    W.commit()


ALLOW = float(os.environ.get("FREE_MOTION_ALLOW") or 0) or USD_RUN_MOST            # what this run may cost at most: Modal's own time-out is made of it
if modal:
    app = modal.App("free-motion")
    W = modal.Volume.from_name("still-to-clip-weights", create_if_missing=True, version=2)
    _get = modal.Image.debian_slim(python_version="3.12").pip_install("huggingface_hub==2.8.0")
    _film = (modal.Image.debian_slim(python_version="3.12")
             .pip_install("torch==2.11.0", "torchvision==0.26.0", "diffusers==0.43.0", "transformers==5.27.1",
                          "accelerate==1.16.0", "safetensors==0.8.0", "imageio==2.39.0", "imageio-ffmpeg==0.8.2", "av")
             .env({"HF_ENABLE_PARALLEL_LOADING": "YES", "HF_HUB_OFFLINE": "1"}))
    _one = dict(max_containers=1, min_containers=0, scaledown_window=2, single_use_containers=True, startup_timeout=300)      # one machine, no spare, closed at once; no retry is the client's default (it refuses the word itself beside a function that streams)

    @app.function(image=_film, gpu="B200", cpu=(4, 8), memory=(192 * 512, 192 * 1024), volumes={"/w": W.with_mount_options(read_only=True)},
                  timeout=max(1, int(ALLOW / RATE - BOOT)), **_one)
    def film_it(p): yield from film(p)

    _takes = _film.pip_install("opencv-python-headless==4.13.0.92")                 # the sift reads the takes with it (whatifs/takepick.py, laid beside this file by whatifs/freemotion.py `_child`)
    if os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "takepick.py")): _takes = _takes.add_local_python_source("takepick")

    @app.function(image=_takes, gpu="B200", cpu=(4, 8), memory=(192 * 512, 192 * 1024), volumes={"/w": W.with_mount_options(read_only=True)},
                  timeout=max(1, int(ALLOW / RATE - START_S)), **_one)
    def takes_it(p): yield from takes(p)

    @app.function(image=_get, cpu=(2, 4), memory=(32 * 512, 32 * 1024), volumes={"/w": W}, timeout=2400, **_one)
    def fetch_weights(): fetch()


# ------------------------------------------------------------------ at home, in a process of its own whose output goes nowhere
CODES = {"AuthError": "refused", "PermissionDeniedError": "refused", "ResourceExhaustedError": "credit", "ConnectionError": "net", "ServiceError": "net", "FunctionTimeoutError": "stop"}


def meter_full(p):
    """Has the account's own meter of this month's credit no room for this run? It counts what the Sheet cannot know (every run made by hand). A meter the client may not read says no: the Sheet's count stands."""
    if not p.get("stop"): return False
    try:
        gone = float(modal.Workspace.from_context().billing.summary().metered_cost)      # before the free gigabytes are taken off: a little high, never low
    except Exception: return False
    return gone + p["allow"] > p["stop"]


class Run:
    """One run seen from home: it asks for the one machine, writes each clip down as it comes, counts the money by the clock on the wall (never
    lower than what is billed) and closes the run at its most, at a second start, when no machine comes, or when its time is over. Everything it
    says is in report.json, in codes and the names of error classes: an error's own words can hold the name of his workspace."""
    rate, boot = RATE, BOOT                                                         # USD a second of its machine; the seconds of a start nobody sees
    told = ("jobs", "allow", "drop")                                                # what the machine is told of in.json
    def app(self): return app
    def lacks(self): return [] if MARK in {e.path.strip("/") for e in W.listdir("/")} else [MODEL]      # the weights that are not over there
    def bring(self, lacks): fetch_weights.remote()
    def need(self): return need_s(self.p["jobs"])
    def ask_it(self, told): return film_it.remote_gen(told)
    def keep(self, x):
        if x["mp4"]:
            with open(os.path.join(self.d, f"c{x['i']}.mp4"), "wb") as f: f.write(x["mp4"])
        self.r["clips"][str(x["i"])] = {"fault": x["fault"], "takes": x["takes"]}

    def __init__(self, d):
        self.d, self.t0, self.end = d, time.time(), None
        with open(os.path.join(d, "in.json")) as f: self.p = json.load(f)
        self.up = self.get = self.got = self.ask = self.hello = 0.0; self.since, self.starts = 0.0, 0
        self.r = {"why": "", "err": "", "closed": False, "usd": 0.0, "starts": 0, "clips": {}}; self.save()      # on disk before anything is asked for: no report = no machine

    def usd(self):
        now = self.end or time.time(); u = ((self.up or now) - self.t0) * FETCH_RATE
        if self.get: u += ((self.got or now) - self.get + BOOT) * FETCH_RATE
        if self.ask: u += (max(now - self.ask, now - self.hello + self.since + self.boot if self.hello else 0) + TAIL + self.boot * max(0, self.starts - 1)) * self.rate
        return u

    def save(self):
        self.r.update(usd=round(self.usd(), 4), starts=self.starts); p = os.path.join(self.d, "report.json")
        with open(p + ".new", "w") as f: json.dump(self.r, f)
        os.replace(p + ".new", p)

    def guard(self):
        """The watch: a reason to stop is written down, the run is interrupted once (that closes the machine), and 15 seconds later this process ends."""
        why = ""
        while not why:
            time.sleep(0.2); now = time.time()
            if self.end: return
            why = ("stop" if self.usd() >= self.p["allow"] else "time" if now > self.t0 + self.p["limit"] else
                   "busy" if self.ask and not self.hello and now - self.ask > self.p["busy"] else "")
        self.r["why"] = self.r["why"] or why; self.save(); os.kill(os.getpid(), signal.SIGINT); time.sleep(15)
        if not self.end: self.save(); os._exit(3)

    def work(self):
        if meter_full(self.p): return "credit"
        lacks = self.lacks()
        if lacks: self.get = time.time(); self.bring(lacks); self.got = time.time()
        if time.time() + self.need() > self.t0 + self.p["limit"] and self.get: return "time"      # the weights took it: they are there for the next Short
        self.ask = time.time()
        for x in self.ask_it({k: self.p[k] for k in self.told} | {"until": self.t0 + self.p["limit"]}):
            if "hello" in x:
                self.starts += 1; self.since, self.hello = (float(x["hello"]), time.time()) if self.starts == 1 else (self.since, self.hello)
                if self.starts > 1: return "restart"                                # Modal starts an interrupted run again by itself: it would be paid twice
                if self.usd() + self.p["ahead"] * self.rate > self.p["allow"]: return "stop"      # so long in coming that the money no longer reaches to the last clip
            elif "i" in x: self.keep(x); self.save()
            elif "loaded" in x: self.r["load_s"] = x["loaded"]
            elif "end" in x: return x["end"]
        return ""

    def go(self):
        signal.signal(signal.SIGINT, signal.default_int_handler); threading.Thread(target=self.guard, daemon=True).start()
        def said(e): self.r["err"] = type(e).__name__[:40]; return CODES.get(self.r["err"], "crash")
        inside = left = False
        try:
            with self.app().run():
                self.up = time.time(); inside = True
                try: why = self.work()
                except KeyboardInterrupt: why = ""
                except BaseException as e: why = said(e)
                self.r["why"] = self.r["why"] or why
            left = True
        except KeyboardInterrupt: pass
        except BaseException as e: self.r["why"] = self.r["why"] or said(e)
        self.r["closed"] = left or not inside                                       # a run that could not be closed is counted at its most
        self.end = time.time(); self.save()


class Takes(Run):
    """A felt Short's order: every take is written down as it comes (t<shot>_<take>.mp4), with what the machine said of it."""
    told, boot = ("jobs", "allow", "drop", "files", "remakes"), START_S
    def need(self): return takes_s(self.p["jobs"], tries=False)
    def ask_it(self, told): return takes_it.remote_gen(told)
    def keep(self, x):
        if x["mp4"]:
            with open(os.path.join(self.d, f"t{x['i']}_{x['take']}.mp4"), "wb") as f: f.write(x["mp4"])
        self.r.setdefault("takes", []).append({k: x[k] for k in ("i", "take", "seed", "from", "s", "err", "fault", "ok", "why")})


if __name__ == "__main__":
    with open(os.path.join(sys.argv[1], "in.json")) as _f: _what = json.load(_f).get("what")
    (Takes if _what == "clip" else Run)(sys.argv[1]).go()
