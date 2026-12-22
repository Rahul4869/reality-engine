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
# ---- the model (its licence, OpenMDW-1.1, allows this use), pinned to one commit; the weights are the one thing kept over there
MODEL = "nvidia/Cosmos3-Super-Image2Video-4Step"
COMMIT = "a92356b72a2f252056ffa3366f4d3c93d93c06ed"
MARK = f"cosmos.{COMMIT}.ok"                # written beside the weights once all of them are there
AT = os.environ.get("FREE_MOTION_WEIGHTS") or "/w"


def frames_of(secs): return 4 * round((float(secs) + 0.2) * FPS / 4) + 1            # the model makes 4n+1 frames: 5 s = 125
def least_of(secs): return int(float(secs) * FPS)                                  # a clip with fewer is too short for its shot
def clip_s(j): return GEN[(int(j["w"]), int(j["h"]))] * frames_of(j["secs"]) / FPS
def need_s(jobs): return BOOT + LOAD_S + sum(clip_s(j) for j in jobs)              # machine seconds, when nothing goes wrong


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


def _make(p, j, im, seed):
    import numpy as np, torch
    w, h = int(j["w"]), int(j["h"]); words = {"temporal_caption": j["text"], "duration": f"{float(j['secs']):g}s", "fps": float(FPS), "resolution": {"H": h, "W": w}, "aspect_ratio": "9,16"}
    v = p(prompt=json.dumps(words), image=im, num_frames=frames_of(j["secs"]), height=h, width=w, fps=float(FPS), add_resolution_template=False,
          add_duration_template=False, generator=torch.Generator("cuda").manual_seed(seed), output="videos")
    v = v[0] if isinstance(v[0], (list, tuple)) else v
    return [np.asarray(f.convert("RGB")) for f in v]


def _mp4(v):
    import tempfile
    import imageio.v2 as imageio
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "clip.mp4")
        with imageio.get_writer(p, fps=FPS, codec="libx264", quality=None, macro_block_size=1, pixelformat="yuv420p", output_params=["-crf", "12", "-preset", "fast"]) as wr:
            for f in v: wr.append_data(f)
        with open(p, "rb") as f: return f.read()


def film(p):
    """Every clip of one Short on this machine, sent home one by one as it is made (nothing is written down here). p = {jobs, allow (USD), until (the
    clock time after which nobody waits), drop}. It says when it starts, so a second start by itself is seen at home. The money: a clip that could
    pass `allow` is not begun, and a watch ends the machine at `allow` whatever it is doing. A faulty clip is made once more, with another seed."""
    from PIL import Image
    usd = lambda more=0.0: (time.time() - T0 + BOOT + more) * RATE
    yield {"hello": round(time.time() - T0, 1)}
    if usd(LOAD_S) > p["allow"] or time.time() > p["until"]: yield {"end": "stop"}; return
    def watch():
        while usd() < p["allow"] and time.time() < p["until"]: time.sleep(0.25)
        os._exit(9)
    threading.Thread(target=watch, daemon=True).start()
    pipe = _load(); yield {"loaded": round(time.time() - T0, 1)}
    for n, j in enumerate(p["jobs"]):
        if usd(clip_s(j) * 1.3) > p["allow"]: yield {"end": "stop"}; return
        im = Image.open(io.BytesIO(base64.b64decode(j["png"]))).convert("RGB")
        for take in (0, 1):
            v = _make(pipe, j, im, int(j["seed"]) + take); bad = fault(v, im, least_of(j["secs"]), p["drop"])
            if not bad or usd(clip_s(j) * 1.3) > p["allow"]: break
        yield {"i": j["i"], "takes": take + 1, "fault": bad, "mp4": b"" if bad else _mp4(v)}
        if bad == "flat" and not n: yield {"end": "flat"}; return                     # the first one is an even grey twice: the rest would be paid for nothing
    yield {"end": ""}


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

    @app.function(image=_get, cpu=(2, 4), memory=(32 * 512, 32 * 1024), volumes={"/w": W}, timeout=2400, **_one)
    def fetch_weights(): fetch()


# ------------------------------------------------------------------ at home, in a process of its own whose output goes nowhere
CODES = {"AuthError": "refused", "PermissionDeniedError": "refused", "ResourceExhaustedError": "credit", "ConnectionError": "net", "ServiceError": "net", "FunctionTimeoutError": "stop"}


class Run:
    """One run seen from home: it asks for the one machine, writes each clip down as it comes, counts the money by the clock on the wall (never
    lower than what is billed) and closes the run at its most, at a second start, when no machine comes, or when its time is over. Everything it
    says is in report.json, in codes and the names of error classes: an error's own words can hold the name of his workspace."""
    def __init__(self, d):
        self.d, self.t0, self.end = d, time.time(), None
        with open(os.path.join(d, "in.json")) as f: self.p = json.load(f)
        self.up = self.get = self.got = self.ask = self.hello = 0.0; self.since, self.starts = 0.0, 0
        self.r = {"why": "", "err": "", "closed": False, "usd": 0.0, "starts": 0, "clips": {}}; self.save()      # on disk before anything is asked for: no report = no machine

    def usd(self):
        now = self.end or time.time(); u = ((self.up or now) - self.t0) * FETCH_RATE
        if self.get: u += ((self.got or now) - self.get + BOOT) * FETCH_RATE
        if self.ask: u += (max(now - self.ask, now - self.hello + self.since + BOOT if self.hello else 0) + TAIL + BOOT * max(0, self.starts - 1)) * RATE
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
        if MARK not in {e.path.strip("/") for e in W.listdir("/")}: self.get = time.time(); fetch_weights.remote(); self.got = time.time()
        if time.time() + need_s(self.p["jobs"]) > self.t0 + self.p["limit"] and self.get: return "time"      # the weights took it: they are there for the next Short
        self.ask = time.time()
        for x in film_it.remote_gen({k: self.p[k] for k in ("jobs", "allow", "drop")} | {"until": self.t0 + self.p["limit"]}):
            if "hello" in x:
                self.starts += 1; self.since, self.hello = (float(x["hello"]), time.time()) if self.starts == 1 else (self.since, self.hello)
                if self.starts > 1: return "restart"                                # Modal starts an interrupted run again by itself: it would be paid twice
                if self.usd() + self.p["ahead"] * RATE > self.p["allow"]: return "stop"      # so long in coming that the money no longer reaches to the last clip
            elif "i" in x:
                if x["mp4"]:
                    with open(os.path.join(self.d, f"c{x['i']}.mp4"), "wb") as f: f.write(x["mp4"])
                self.r["clips"][str(x["i"])] = {"fault": x["fault"], "takes": x["takes"]}; self.save()
            elif "end" in x: return x["end"]
        return ""

    def go(self):
        signal.signal(signal.SIGINT, signal.default_int_handler); threading.Thread(target=self.guard, daemon=True).start()
        def said(e): self.r["err"] = type(e).__name__[:40]; return CODES.get(self.r["err"], "crash")
        inside = left = False
        try:
            with app.run():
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


if __name__ == "__main__": Run(sys.argv[1]).go()
