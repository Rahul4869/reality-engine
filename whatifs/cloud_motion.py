"""FREE MOTION, the machine's side: an open model turns a Short's pictures into clips on one rented machine that counts its own money. It stands alone. See docs/CURRENT/SYSTEM.md."""
import time
T0 = time.time()                    # on the machine: the moment our code starts there
import base64, io, json, os, re, signal, sys, threading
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
GEN = {(480, 832): 1.88, (832, 480): 1.88, (720, 1280): 4.09, (1280, 720): 4.09}      # the wide one MEASURED 30 Dec 2026 over 13 clips: 3.7, counted as the upright one of as many points
FPS = 24
# ---- THE TAKES OF A FELT SHORT (FELTM, 23 Dec 2026): several tries a shot in one start. MEASURED 23 Dec 2026 over 9 starts of the film made by hand: the model is in after 39 to 86 s, the
# first clip of a start takes 17 s more than the ones after it, 97 frames at 720 x 1280 take 15.5 s
START_S = 15                                # what a felt start counts for the seconds nobody sees: the bill of 23 Dec 2026 shows 3 on each of three starts (what is ASKED keeps BOOT: the wait for a machine)
TAKES_LOAD_S, FIRST_S = 105, 17
TAKES_USD_MOST = 2.60                       # one start's most: eight shots, 19 takes of 125 frames and 4 made again
WHOLE_USD_MOST = 5.50                       # one start's most for a painted film in which every view moves (30 Dec 2026): about 330 short clips
# ---- THE SHARPENER of drawn clips: the model makes them at 832 x 480, the size its makers recommend for these four steps, and this small open net made for drawn films (Real-ESRGAN
# animevideov3, BSD-3) brings them to 1920 x 1080 on the same card. Seen 30 Dec 2026: crisper than the same clip made at 1280 x 720, at less than half its machine time
SHARP_URL = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-animevideov3.pth"
SHARP_SHA, SHARP_AT, SHARP_W, SHARP_H = "b8a8376811077954d82ca3fcf476f1ac3da3e8a68a4f4d71363008000a18b75d", "realesr-animevideov3.pth", 1920, 1080
SHARP_S = 0.3                               # machine seconds counted for sharpening one second of clip (an estimate, high)
# ---- THE PICTURES BETWEEN (cloud_smooth.py): a clip of 24 a second goes home with SMOOTH_FPS, so a film of 60 shows 60 pictures and a Short of 30 every second one of them: none twice
SMOOTH_FPS = 60
SMOOTH_S = 0.2                              # machine seconds counted for the pictures between of one second of clip (an estimate: a 5 s clip about 1 s, USD 0.0026)
SLOW_X, SLOW_OF = 1.2, 3                    # from SLOW_OF clips on: should they together take so many times their counted seconds, the clips after them go home as they were made (USD 0.003 a clip)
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
def take_s(j): return (GEN[(int(j["w"]), int(j["h"]))] + (SHARP_S if j.get("sharp") else 0) + (SMOOTH_S if j.get("smooth", j.get("sharp")) else 0)) * int(j["n"]) / FPS      # a sharpened clip is counted with its in-betweens unless the order says no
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
    words = {"temporal_caption": text, "duration": dur, "fps": float(FPS), "resolution": {"H": h, "W": w}, "aspect_ratio": "16,9" if w > h else "9,16"}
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


def _sharpener():
    """The sharpener on the card: seventeen plain layers, their picture four times as large laid on the picture itself."""
    import torch
    from torch import nn
    body = [nn.Conv2d(3, 64, 3, 1, 1), nn.PReLU(64)]
    for _ in range(16): body += [nn.Conv2d(64, 64, 3, 1, 1), nn.PReLU(64)]
    net = nn.Module(); net.body = nn.ModuleList(body + [nn.Conv2d(64, 48, 3, 1, 1)])
    d = torch.load(os.path.join(AT, SHARP_AT), map_location="cpu", weights_only=True); net.load_state_dict(d.get("params", d))
    return net.eval().half().to("cuda")


def sharpen(net, v, w=SHARP_W, h=SHARP_H, lot=8):
    """A clip's pictures (h, w, 3, whole numbers) at w x h, drawn lines crisp."""
    import numpy as np, torch
    from torch.nn import functional as F
    out, where = [], next(net.parameters())
    with torch.no_grad():
        for a in range(0, len(v), lot):
            x = torch.from_numpy(np.stack([np.asarray(f) for f in v[a:a + lot]])).to(where.device).permute(0, 3, 1, 2).to(where.dtype) / 255; y = x
            for layer in net.body: y = layer(y)
            y = F.pixel_shuffle(y, 4) + F.interpolate(x, scale_factor=4, mode="nearest")
            y = F.interpolate(y.float(), size=(h, w), mode="area").clamp(0, 1)
            out += list((y * 255).round().byte().permute(0, 2, 3, 1).cpu().numpy())
    return out


def _smooth_mod():
    """cloud_smooth.py: beside this file on the machine and in the client's folder, inside the pipeline a module of the package."""
    import importlib
    return importlib.import_module(("whatifs." if __package__ else "") + "cloud_smooth")


def smooth(v, big, secs_counted):
    """A take's pictures at SMOOTH_FPS, or (None, why): then it goes home as it was made. What failed or was too slow once is not tried again on this machine."""
    if HELD.get("rough"): return None, HELD["rough"]
    try:
        CS = _smooth_mod(); warm = "between" in HELD
        if not warm: HELD["between"] = CS.load(AT)
        t = time.time(); out = CS.smooth(HELD["between"], v, big, SMOOTH_FPS)[0]
        if warm:      # the first one of a machine warms the card up and is not judged
            was = HELD.get("took", (0.0, 0.0, 0)); took = HELD["took"] = (was[0] + time.time() - t, was[1] + secs_counted, was[2] + 1)
            if took[2] >= SLOW_OF and took[0] > SLOW_X * took[1]: HELD["rough"] = "not smoothed (slow)"      # this one is made and goes home; the next ones are not
        return out, ""
    except Exception as e:
        HELD["rough"] = f"not smoothed ({type(e).__name__})"[:40]; return None, HELD["rough"]


# coded by the numbers of high definition, and it says so (whatifs/truecolour.py, which does not lie on this machine): silent and coded the old way, a scene changed its colours where its painting began to move
COLOURS = ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
def _mp4(v, crf="12", fps=FPS):
    import tempfile
    import imageio.v2 as imageio
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "clip.mp4")
        with imageio.get_writer(p, fps=fps, codec="libx264", quality=None, macro_block_size=1, pixelformat="yuv420p", output_params=[*COLOURS, "-crf", crf, "-preset", "fast"]) as wr:
            for f in v: wr.append_data(f)
        with open(p, "rb") as f: return f.read()


def watch(p, rate, t0=T0, boot=BOOT):
    """The machine ends itself at its money (`allow`) or its time (`until`), whatever it is doing; and one that stays up for a film's next order (p["wait"] seconds) when nobody asked for that long, whoever
    is gone. One watch for its whole life: each order gives it new figures. (Both machines' watch: cloud_pictures.py's too.)"""
    LIFE.update(allow=p["allow"], until=p["until"], wait=p.get("wait") or 0, free=0.0)
    if LIFE["on"]: return
    LIFE["on"] = True
    def look():
        while (time.time() - t0 + boot) * rate < LIFE["allow"] and time.time() < LIFE["until"] and not (LIFE["wait"] and LIFE["free"] and time.time() > LIFE["free"] + LIFE["wait"] + SPARE): time.sleep(0.25)
        os._exit(9)
    threading.Thread(target=look, daemon=True).start()


# ---- a machine that serves several orders of ONE film (FILM_AGENT_BUILD, 23 Dec 2026): what it holds in its memory stays there between them
SPARE = 5                                   # seconds after the wait at which a machine ends itself, should nobody have closed it
ME, HELD, LIFE = os.urandom(6).hex(), {}, {"on": False, "allow": 0.0, "until": 0.0, "wait": 0, "free": 0.0}
SHELF = os.environ.get("FREE_MOTION_SHELF") or "/t"      # where the volume of the takes hangs on the machine

def stay(orders):
    """One order on a machine that may get another: when it is over, or broke, or nobody listens any more, the wait begins."""
    try: yield from orders
    finally: LIFE["free"] = time.time()

def shelve(p, j, x, ext):
    """A take laid on the shelf of this film as well (p["shelf"], a folder of the volume): one that cannot be written loses nothing, it goes home all the same."""
    if not p.get("shelf") or not x.get(ext): return
    try:
        d = os.path.join(SHELF, *p["shelf"].split("/")); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, f"{p['name']}_{_plain(j['key'])}_s{x['take'] + 1}{'_' + x['fault'] if x['fault'] else ''}.{ext}"), "wb") as f: f.write(x[ext])
        p["laid"] = p.get("laid", 0) + 1
    except OSError: pass

def laid(p):
    """The shelf made fast before the machine says that it is done: how many takes lie there."""
    if not p.get("laid"): return {}
    try: T.commit(); return {"laid": p["laid"]}
    except Exception: return {}

def _plain(x): return re.sub(r"[^A-Za-z0-9-]+", "-", str(x))[:40] or "x"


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


def _sift(v, still, j, drop, path, big=None, between=None):
    """What code says of a take before the next one hangs on it, and the take as a file: cloud_motion's own faults first, then takepick.code (part P; not there = nothing is thrown out by it).
    between = the take with its pictures between: it is judged at 24 a second as ever, and a sound one goes home smooth."""
    if len(v) < 2: return {"fault": "none", "ok": False, "why": [], "mp4": b""}
    bad = fault(v, still, int(j["n"]) - 4, drop); mp4 = _mp4(big, "20") if big else _mp4(v)      # big = the same clip sharpened: it is judged as it was made and goes home as it is shown
    if bad: return {"fault": bad, "ok": False, "why": [bad], "mp4": mp4}
    try:
        with open(path, "wb") as f: f.write(mp4)
        import takepick
        r = takepick.code(path, {"words": j.get("words") or "", **(j.get("kind") or {})}); said = {"fault": "", "ok": bool(r["ok"]), "why": [str(x) for x in r["why"]], "mp4": mp4}
    except Exception as e: said = {"fault": "", "ok": True, "why": [f"not sifted ({type(e).__name__})"], "mp4": mp4}
    if between:
        try: said["mp4"] = _mp4(between, "20", SMOOTH_FPS)
        except Exception as e: said["why"] = said["why"] + [f"not smoothed ({type(e).__name__})"]
    return said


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
    yield {"hello": round(time.time() - T0, 1), "me": ME}; watch(p, RATE, T0, START_S)
    if "clip" not in HELD:
        if not fits(TAKES_LOAD_S - time.time() + T0): yield {"end": "stop"}; return
        HELD["clip"] = _load(); yield {"loaded": round(time.time() - T0, 1)}
    pipe = HELD["clip"]
    pic = {k: Image.open(io.BytesIO(base64.b64decode(b))).convert("RGB") for k, b in p["files"].items()}
    jobs, made, line, d, hand = p["jobs"], {j["i"]: [] for j in p["jobs"]}, [], tempfile.mkdtemp(), ThreadPoolExecutor(3); on = {j["after"] for j in jobs}; left, broke, end = p["remakes"], 0, ""
    stands = lambda i: [x for x in made[i] if x["said"].result()["ok"]]                                        # waits until the takes of this shot are sifted
    more = lambda j: len(made[j["i"]]) < j["tries"] + SHOT_REMAKES
    def shoot(j, go):
        nonlocal broke
        k = len(made[j["i"]]); t = time.time(); tail = [Image.fromarray(f) for f in go["end"]] if go else None; first = tail[0] if tail else pic[j["first"]]; err = ""
        try: v = _shoot(pipe, j, first, pic.get(j.get("last")), tail, int(j["seed"]) + k); broke = 0
        except Exception as e: v, err = [], type(e).__name__[:40]; broke += 1
        big = None
        if v is not None and len(v) and j.get("sharp"):
            try:
                if "sharp" not in HELD: HELD["sharp"] = _sharpener()
                big = sharpen(HELD["sharp"], v, *((SHARP_W, SHARP_H) if j["w"] > j["h"] else (SHARP_H, SHARP_W)))      # a phone's clip stands upright
            except Exception as e: err = f"not sharpened ({type(e).__name__})"[:40]
        between = None
        if v is not None and len(v) and j.get("smooth"):
            between, why = smooth(v, big or v, SMOOTH_S * len(v) / FPS); err = err or why
        x = {"i": j["i"], "take": k, "seed": int(j["seed"]) + k, "from": go["take"] if go else None, "s": round(time.time() - t, 1), "err": err, "end": v[-GOES_ON:]}
        x["said"] = hand.submit(_sift, v, first, j, p["drop"], os.path.join(d, f"{j['i']}_{k}.mp4"), big, between); made[j["i"]].append(x); line.append(x)
    def home(wait=False):
        while line and (wait or line[0]["said"].done()):
            x = line.pop(0); x = {k: x[k] for k in ("i", "take", "seed", "from", "s", "err")} | x["said"].result(); shelve(p, next(j for j in jobs if j["i"] == x["i"]), x, "mp4"); yield x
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
    yield from home(wait=True); yield {"end": end, **laid(p)}


def fetch_sharp():
    """The sharpener's two and a half megabytes, by their own fingerprint: anything else is not kept."""
    import hashlib, urllib.request
    b = urllib.request.urlopen(SHARP_URL, timeout=120).read()
    if hashlib.sha256(b).hexdigest() != SHARP_SHA: raise RuntimeError("the sharpener is not the one that was tried")
    with open(os.path.join(AT, SHARP_AT), "wb") as f: f.write(b)


def fetch():
    if not os.path.isfile(os.path.join(AT, MARK)):
        from huggingface_hub import snapshot_download
        snapshot_download(MODEL, revision=COMMIT, local_dir=os.path.join(AT, "cosmos"), ignore_patterns=["assets/*", "*.mp4"])
        with open(os.path.join(AT, MARK), "w") as f: f.write(COMMIT)
    if not os.path.isfile(os.path.join(AT, SHARP_AT)): fetch_sharp()
    try:
        CS = _smooth_mod()
        if not os.path.isfile(os.path.join(AT, CS.AT)): CS.fetch(AT)
    except Exception: pass                                                          # without it the clips go home at 24 a second, each said so
    W.commit()


ALLOW = float(os.environ.get("FREE_MOTION_ALLOW") or 0) or USD_RUN_MOST            # what this run may cost at most: Modal's own time-out is made of it
WAIT = float(os.environ.get("FREE_MOTION_WAIT") or 0)                              # seconds a machine stays up for a film's next order; 0 = one order and it is gone
# What the rented machines install, every library by its number, pulled-in ones too (1 Jan 2027: one that nobody had named came out anew in the night and broke the speech reader). The numbers are those of 23 December 2026,
# the day these images were written; a changed line here builds the image anew at the next start. Chosen by tools/lock.py (WISH), which also says whether they still go together.
GET = tuple(
    "anyio==4.16.0 click==8.5.1 filelock==4.7.0 fsspec==2026.9.0 h11==0.16.0 hf-xet==1.8.2 httpcore2==2.18.1 httpx2==2.18.1 huggingface-hub==2.8.0 idna==3.22 packaging==26.4 "
    "pyyaml==6.0.5 tqdm==4.70.2 truststore==0.10.5 typing-extensions==4.16.0 "
    "".split())
FILM = tuple(
    "accelerate==1.16.0 annotated-doc==0.0.7 annotated-types==0.8.0 anyio==4.16.0 av==19.1.0 certifi==2026.11.20 charset-normalizer==3.5.3 click==8.5.1 cuda-bindings==13.5.1 "
    "cuda-pathfinder==1.10.2 cuda-toolkit==13.0.2 diffusers==0.43.0 filelock==4.7.0 fsspec==2026.9.0 h11==0.16.0 hf-xet==1.8.2 httpcore2==2.18.1 httpx2==2.18.1 huggingface-hub==2.8.0 "
    "idna==3.22 imageio==2.39.0 imageio-ffmpeg==0.8.2 importlib-metadata==10.2.0 jinja2==3.1.6 kernels==0.19.3 lazy-importer==0.1.0 markdown-it-py==4.4.0 markupsafe==3.0.4 mdurl==0.1.2 "
    "mpmath==1.3.0 networkx==3.7 numpy==2.5.5 nvidia-cublas==13.1.0.3 nvidia-cuda-cupti==13.0.85 nvidia-cuda-nvrtc==13.0.88 nvidia-cuda-runtime==13.0.96 nvidia-cudnn-cu13==9.19.0.56 "
    "nvidia-cufft==12.0.0.61 nvidia-cufile==1.15.1.6 nvidia-curand==10.4.0.35 nvidia-cusolver==12.0.4.66 nvidia-cusparse==12.6.3.3 nvidia-cusparselt-cu13==0.8.0 nvidia-nccl-cu13==2.28.9 "
    "nvidia-nvjitlink==13.0.88 nvidia-nvshmem-cu13==3.4.5 nvidia-nvtx==13.0.85 packaging==26.4 pillow==13.0.0 psutil==7.2.2 pydantic==2.14.4 pydantic-core==2.50.5 pygments==2.21.1 "
    "pyyaml==6.0.5 regex==2026.12.19 requests==2.34.2 rich==15.0.0 safetensors==0.8.0 setuptools==81.0.0 shellingham==1.5.4 sympy==1.14.0 tokenizers==0.23.3 tomlkit==0.15.3 "
    "torch==2.11.0 torchvision==0.26.0 tqdm==4.70.2 transformers==5.27.1 triton==3.6.0 truststore==0.10.5 typer==0.29.5 typing-extensions==4.16.0 typing-inspection==0.4.5 urllib3==2.8.1 "
    "zipp==4.1.2 "
    "".split())
if modal:
    app = modal.App("free-motion")
    W = modal.Volume.from_name("still-to-clip-weights", create_if_missing=True, version=2)
    T = modal.Volume.from_name("felt-takes", create_if_missing=True, version=2)     # the shelf: a folder a film, every take in it
    _beside = lambda image, name: image.add_local_python_source(name) if os.path.isfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py")) else image      # a file of ours laid beside this one
    _get = _beside(modal.Image.debian_slim(python_version="3.12").pip_install(*GET), "cloud_smooth")
    _film = (modal.Image.debian_slim(python_version="3.12")
             .pip_install(*FILM)
             .env({"HF_ENABLE_PARALLEL_LOADING": "YES", "HF_HUB_OFFLINE": "1"}))
    _one = dict(max_containers=1, min_containers=0, scaledown_window=2, single_use_containers=True, startup_timeout=300)      # one machine, no spare, closed at once; no retry is the client's default (it refuses the word itself beside a function that streams)

    _stay = dict(_one, scaledown_window=int(WAIT) + 2 * SPARE, single_use_containers=False) if WAIT else _one      # Modal's own end of an idle machine: the last of three (the client's clock, the machine's, this)

    @app.function(image=_film, gpu="B200", cpu=(4, 8), memory=(192 * 512, 192 * 1024), volumes={"/w": W.with_mount_options(read_only=True)},
                  timeout=max(1, int(ALLOW / RATE - BOOT)), **_one)
    def film_it(p): yield from film(p)

    _takes = _film.pip_install("opencv-python-headless==4.13.0.92")                 # the sift reads the takes with it (whatifs/takepick.py, laid beside this file by whatifs/freemotion.py `_child`)
    _takes = _beside(_beside(_takes, "takepick"), "cloud_smooth")                   # our own files last: the client refuses a build step after one of them

    @app.function(image=_takes, gpu="B200", cpu=(4, 8), memory=(192 * 512, 192 * 1024), volumes={"/w": W.with_mount_options(read_only=True), "/t": T},
                  timeout=max(1, int(ALLOW / RATE - START_S)), **_stay)
    def takes_it(p): yield from stay(takes(p))

    @app.function(image=_get, cpu=(2, 4), memory=(32 * 512, 32 * 1024), volumes={"/w": W}, timeout=2400, **_one)
    def fetch_weights(): fetch()


# ------------------------------------------------------------------ at home, in a process of its own whose output goes nowhere
CODES = {"AuthError": "refused", "PermissionDeniedError": "refused", "ResourceExhaustedError": "credit", "ConnectionError": "net", "ServiceError": "net", "FunctionTimeoutError": "stop"}


def meter():
    """What the month has used of the free credit: the bill before the credit, less what is free beside it. The gigabytes that lie there are free and were counted as used: seven dollars of the thirty (30 Dec 2026)."""
    s = modal.Workspace.from_context().billing.summary(); free = getattr(s, "adjustments", None) or {}
    return float(s.metered_cost) + sum(min(0.0, float(x)) for k, x in dict(free).items() if str(k) != "Credits")

def read_meter(d):
    """The account's own meter, no machine asked: report.json says the month's dollars, or null."""
    try: usd = meter()
    except Exception: usd = None
    with open(os.path.join(d, "report.json"), "w") as f: json.dump({"usd": usd}, f)

def meter_full(p):
    """Has the account's own meter of this month's credit no room for this run? It counts what the Sheet cannot know (every run made by hand). None = the client may not read it: then the Sheet's count
    stands, and where there is no Sheet (a film's own job, p["alone"]) nothing is started."""
    if not p.get("stop"): return False
    try: gone = meter()
    except Exception: return None
    return gone + p["allow"] - p.get("spent", 0.0) > p["stop"]


def _break_off():
    """The main thread is interrupted, wherever it is (a PC without real signals: at its next step; there a signal to oneself is a kill, and a killed client closes nothing)."""
    if os.name == "nt": import _thread; _thread.interrupt_main()
    else: os.kill(os.getpid(), signal.SIGINT)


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
            with open(os.path.join(self.out, f"c{x['i']}.mp4"), "wb") as f: f.write(x["mp4"])
        self.r["clips"][str(x["i"])] = {"fault": x["fault"], "takes": x["takes"]}

    def __init__(self, d):
        self.d, self.out, self.t0, self.end = d, d, time.time(), None; self.t1 = self.t0      # t1 = when the order came that is worked on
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

    def over(self, now):
        return ("stop" if self.usd() >= self.p["allow"] else "time" if now > self.t1 + self.p["limit"] else
                "busy" if self.ask and not self.hello and now - self.ask > self.p["busy"] else "")

    def guard(self):
        """The watch: a reason to stop is written down, the run is interrupted once (that closes the machine), and 15 seconds later this process ends."""
        why = ""
        while not why:
            time.sleep(0.2); now = time.time()
            if self.end: return
            why = self.over(now)
        self.r["why"] = self.r["why"] or why; self.save(); _break_off(); time.sleep(15)
        if not self.end: self.save(); os._exit(3)

    def work(self):
        full = meter_full(self.p)
        if full or full is None and self.p.get("alone"): return "credit" if full else "meter"
        lacks = [] if self.starts else self.lacks()
        if lacks: self.get = time.time(); self.bring(lacks); self.got = time.time()
        if time.time() + self.need() > self.t1 + self.p["limit"] and self.get: return "time"      # the weights took it: they are there for the next Short
        self.ask, end = time.time(), ""
        for x in self.ask_it({k: self.p[k] for k in self.told} | {"until": self.t1 + self.p["limit"]}):
            if "hello" in x:
                why = self.hi(x)
                if why: return why
            elif "i" in x: self.keep(x); self.save()
            elif "loaded" in x: self.r["load_s"] = x["loaded"]
            elif "end" in x: self.r["laid"], end = x.get("laid", 0), x["end"]        # heard to its own end: a call that is let go of early is cancelled over there, and may take the machine with it
        return end

    def hi(self, x):
        """A machine says that it is there: why the order ends here all the same, or ''."""
        self.starts += 1; self.since, self.hello = (float(x["hello"]), time.time()) if self.starts == 1 else (self.since, self.hello)
        if self.starts > 1: return "restart"                                        # Modal starts an interrupted run again by itself: it would be paid twice
        return "stop" if self.usd() + self.p["ahead"] * self.rate > self.p["allow"] else ""      # so long in coming that the money no longer reaches to the last clip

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
    def lacks(self):
        there = {e.path.strip("/") for e in W.listdir("/")}
        ours = ([SHARP_AT] if any(j.get("sharp") for j in self.p["jobs"]) else []) + ([_smooth_mod().AT] if any(j.get("smooth") for j in self.p["jobs"]) else [])
        return ([] if MARK in there else [MODEL]) + [x for x in ours if x not in there]
    def ask_it(self, told): return takes_it.remote_gen(told)
    def keep(self, x):
        if x["mp4"]:
            with open(os.path.join(self.out, f"t{x['i']}_{x['take']}.mp4"), "wb") as f: f.write(x["mp4"])
        self.r.setdefault("takes", []).append({k: x[k] for k in ("i", "take", "seed", "from", "s", "err", "fault", "ok", "why")})


class Warm:
    """The same run for a film that asks several times (laid over Takes or Pictures): one machine takes order after order, as long as the next one comes inside the wait. It is closed when the wait is over,
    when the job lets go of us or is gone (our standard input ends, however it went), when an order ends with a reason, and at the film's money. The machine keeps the same three clocks itself.
    THE COUNT: from the machine's first line, with the wait in it; the time before a machine answers is not billed (MEASURED 23 Dec 2026: three starts, the bill 3 s over the machine's own clock)."""
    def __init__(self, d):
        self.gone = self.born = self.free = 0.0; self.me, self.left, self.on, self.n = "", False, True, 0
        super().__init__(d); self.told = tuple(self.told) + ("wait", "shelf", "name"); self.place()
        self.hold = os.dup(0); no = os.open(os.devnull, os.O_RDONLY); os.dup2(no, 0); os.close(no); threading.Thread(target=self.leash, daemon=True).start()      # the leash is ours alone: whatever process the client starts finds an empty input

    def leash(self):
        try:
            while os.read(self.hold, 64): pass
        except OSError: pass
        self.left = True

    def place(self): self.out = os.path.join(self.d, str(self.n)); os.makedirs(self.out, exist_ok=True); self.r.update(takes=[], why="", err="", load_s=0.0, laid=0, n=self.n)      # n: whose takes the report lists

    def usd(self):
        now = self.end or time.time(); u = self.gone + ((self.up or now) - self.t0) * FETCH_RATE
        if self.get: u += ((self.got or now) - self.get + BOOT) * FETCH_RATE
        if self.born: u += (now - self.born + self.boot + TAIL) * self.rate
        elif self.ask: u += min(now - self.ask, self.boot + TAIL) * self.rate
        return u

    def over(self, now):
        if self.usd() >= self.p["allow"]: return "stop"
        return "" if not self.on else "left" if self.left else "time" if now > self.t1 + self.p["limit"] else "busy" if self.ask and not self.hello and now - self.ask > self.p["busy"] else ""

    def hi(self, x):
        if self.hello: return "restart"
        same = x["me"] == self.me
        if self.born and not same: self.gone += (min(time.time(), self.free + self.p["wait"] + SPARE) - self.born + self.boot + TAIL) * self.rate      # the one we knew was taken away while nobody asked: it is counted to the end of its wait
        if not same: self.me, self.born = x["me"], time.time() - float(x["hello"]); self.starts += 1
        self.hello = time.time(); return "stop" if self.usd() + (self.p["ahead"] - (self.p["load"] if same else 0)) * self.rate > self.p["allow"] else ""

    def work(self):
        while True:
            self.on, self.t1, self.ask, self.hello = True, time.time(), 0.0, 0.0; why = super().work(); self.on, self.free = False, time.time()
            if why: return why
            self.save(); p = os.path.join(self.d, f"done_{self.n}.json")
            with open(p + ".new", "w") as f: json.dump(self.r, f)
            os.replace(p + ".new", p); self.n += 1
            if not self.next(): return ""

    def next(self):
        """The film's next order, taken in; False = there is none."""
        p = os.path.join(self.d, f"order_{self.n}.json")
        while not self.left and time.time() < self.free + self.p["wait"]:
            if os.path.isfile(p):
                with open(p) as f: self.p = json.load(f)
                os.replace(p, p + ".taken"); self.place(); return True
            time.sleep(0.05)
        return False


def shelf(d):
    """The shelf from home, no machine asked: a film's folder brought here (in.json's get) or files laid there (its put). report.json says how many."""
    with open(os.path.join(d, "in.json")) as f: p = json.load(f)
    n, err = 0, ""
    try:
        if p.get("put"):
            with T.batch_upload(force=True) as b:
                for q in p["put"]: b.put_file(q, f"/{p['run']}/{os.path.basename(q)}"); n += 1
        else:
            for e in T.listdir(p["run"]):
                with open(os.path.join(p["get"], os.path.basename(e.path)), "wb") as f:
                    for b in T.read_file(e.path): f.write(b)
                n += 1
    except Exception as e: err = type(e).__name__[:40]
    with open(os.path.join(d, "report.json"), "w") as f: json.dump({"n": n, "err": err}, f)


if __name__ == "__main__":
    with open(os.path.join(sys.argv[1], "in.json")) as _f: _in = json.load(_f)
    if _in.get("what") in ("shelf", "meter"): (shelf if _in["what"] == "shelf" else read_meter)(sys.argv[1])
    else: (type("WarmTakes", (Warm, Takes), {}) if WAIT else Takes if _in.get("what") == "clip" else Run)(sys.argv[1]).go()
