"""TEST ONLY, not a pipeline part: can an open model turn our stills into clips on Modal's free credit?

Order (one GPU at a time):   modal run test_modal.py --step prep      CPU only: weights + start checks
                             modal run test_modal.py --step wan       Wan 2.2 (LightWan) on RTX PRO 6000
                             modal run test_modal.py --step cosmos    Cosmos3 Super 4-step on B200
                             modal run test_modal.py --step report    free: month cost from the measured times
Only if Wan's faces melt:    modal run test_modal.py --step wan_fp8   same model, less squeezed: model or squeezing?
Never add --detach and never "modal deploy": without them everything stops when this PC goes away.

On this PC put PYTHONUTF8=1 in front (Windows cannot print Modal's ticks otherwise). Client: modal==1.7.1.
NEVER RUN YET (22 Dec 2026: no account exists). Prices: modal.com/pricing, read 22 Dec 2026.
"""
import io
import json
import os
import sys
import threading
import time

T0 = time.time()  # in the cloud: the moment our code starts in the container
import modal

# ---------------------------------------------------------------- money
CEILING = 9.00                                   # USD, ALL runs of this test together (kept in the ledger)
CAP = {"prep": 0.50, "wan": 3.00, "wan_fp8": 1.50, "cosmos": 5.00}   # USD per step and run
GPU_S = {"RTX-PRO-6000": 0.000942, "B200": 0.002081, None: 0.0}      # USD per second
CPU_S, RAM_S = 0.0000131, 0.00000222             # USD per core-second, per GiB-second (billed on top)
BOOT = 60                                        # seconds added per container for the start we cannot see
MAX_STARTS = 2                                   # a crash or interruption restarts a job by itself: once is enough
# (gpu, cores limit, RAM limit GiB). The price uses the LIMITS, so the script over-counts, never under-counts.
BOX = {"prep": (None, 4, 32), "wan": ("RTX-PRO-6000", 8, 64), "wan_fp8": ("RTX-PRO-6000", 8, 96),
       "cosmos": ("B200", 8, 192)}


def put(path, obj):
    with open(path + ".new", "w") as f:
        json.dump(obj, f, indent=1)
    os.replace(path + ".new", path)


def rate(step):
    gpu, cpu, ram = BOX[step]
    return GPU_S[gpu] + cpu * CPU_S + ram * RAM_S


def box(step):
    """Settings shared by every function: no warm container, one at a time, no retries, Modal's own stop."""
    gpu, cpu, ram = BOX[step]
    return dict(gpu=gpu, cpu=(cpu / 2, cpu), memory=(ram * 512, ram * 1024), max_containers=1, min_containers=0,
                scaledown_window=2, single_use_containers=True, retries=0, startup_timeout=600,
                timeout=int(CAP[step] / rate(step)))


# ---------------------------------------------------------------- pinned sources
LIGHTX2V = "cc9429192971815afff8368f74bd10adcc6fed48"          # github.com/ModelTC/LightX2V, 15 Oct 2026
WAN_IMAGE = "lightx2v/lightx2v@sha256:fdfebaded08f8d68f1ea86e19d3f8804206479a82076ef12dba414f58a452761"
WEIGHTS = {  # step: [(repo, commit, folder, wanted files, unwanted files)]
    "wan": [("Wan-AI/Wan2.2-I2V-A14B", "206a9ee1b7bfaaf8f7e4d81335650533490646a3", "wan",
             ["models_t5_umt5-xxl-enc-bf16.pth", "Wan2.1_VAE.pth", "google/*", "*/config.json", "configuration.json"], None),
            ("lightx2v/LightWan2.2-A14B", "f4b91eba1fd7dc2eb038191e2bca7ed33423032d", "lightwan",
             ["Wan2.2-I2V-A14B_NVFP4_Sparse_high.safetensors", "Wan2.2-I2V-A14B_NVFP4_Sparse_low.safetensors"], None)],
    "wan_fp8": [("lightx2v/Wan2.2-Distill-Models", "52699089e1dac804cbedd2400d0d2aea969577de", "wanfp8",
                 ["wan2.2_i2v_A14b_high_noise_scaled_fp8_e4m3_lightx2v_4step.safetensors",
                  "wan2.2_i2v_A14b_low_noise_scaled_fp8_e4m3_lightx2v_4step.safetensors"], None)],
    "cosmos": [("nvidia/Cosmos3-Super-Image2Video-4Step", "a92356b72a2f252056ffa3366f4d3c93d93c06ed", "cosmos",
                None, ["assets/*", "*.mp4"])],
}
WAN_CFG = {
    "wan": ("configs/wan22/extreme/wan_moe_i2v_distill_nvfp4_sparse_attn.json",
            {"high_noise_quantized_ckpt": "/w/lightwan/Wan2.2-I2V-A14B_NVFP4_Sparse_high.safetensors",
             "low_noise_quantized_ckpt": "/w/lightwan/Wan2.2-I2V-A14B_NVFP4_Sparse_low.safetensors",
             "t5_cpu_offload": False}),
    "wan_fp8": ("configs/distill/wan22/wan_moe_i2v_distill_quant.json",
                {"high_noise_quantized_ckpt": "/w/wanfp8/wan2.2_i2v_A14b_high_noise_scaled_fp8_e4m3_lightx2v_4step.safetensors",
                 "low_noise_quantized_ckpt": "/w/wanfp8/wan2.2_i2v_A14b_low_noise_scaled_fp8_e4m3_lightx2v_4step.safetensors",
                 "t5_quantized": False, "t5_quantized_ckpt": None}),
}
# (still, height, width). Vertical is asked for; what really came out is measured. "wide" = the fall-back way:
# the still is laid in the middle of a wide 832x480 frame, compare.py cuts the middle out again.
ALL = ["s4", "s1", "s2", "s5", "s3", "s6"]       # the close face first: if it melts we know it early
PLAN = {
    "wan": [(s, 1280, 720) for s in ALL] + [(s, 832, 480) for s in ["s4", "s1", "s2", "s5"]],
    "wan_fp8": [(s, 832, 480) for s in ["s4", "s1", "s5"]] + [("s4", 1280, 720)],
    "cosmos": [(s, 832, 480) for s in ALL] + [(s, 1280, 720) for s in ["s4", "s1", "s2", "s5"]] + [("s1", 480, 832)],
}
FRAMES = {"wan": (81, 16), "wan_fp8": (81, 16), "cosmos": (125, 24)}     # about 5 s each
GUESS_S = {"wan": 120, "wan_fp8": 200, "cosmos": 90}                     # first clip of a size, before we know
SEED = 42

app = modal.App("still-to-clip-test")
W = modal.Volume.from_name("still-to-clip-weights", create_if_missing=True, version=2)
OUT = modal.Volume.from_name("still-to-clip-out", create_if_missing=True, version=2)
W_RO = W.with_mount_options(read_only=True)

dl_image = modal.Image.debian_slim(python_version="3.12").pip_install("huggingface_hub==2.8.0")
wan_image = (
    modal.Image.from_registry(WAN_IMAGE)
    .run_commands(f"git clone https://github.com/ModelTC/LightX2V.git /opt/LightX2V && cd /opt/LightX2V && git checkout {LIGHTX2V}",
                  "cd /opt/LightX2V && pip install -e .",
                  "python -c \"import torch; assert torch.__version__.startswith('2.11'), torch.__version__\"")
    .env({"TOKENIZERS_PARALLELISM": "false", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
          "PYTORCH_ALLOC_CONF": "expandable_segments:True", "DTYPE": "BF16", "SENSITIVE_LAYER_DTYPE": "None",
          "HF_HUB_OFFLINE": "1"})
)
cosmos_image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("torch==2.11.0", "torchvision==0.26.0", "diffusers==0.43.0", "transformers==5.27.1",
                 "accelerate==1.16.0", "safetensors==0.8.0", "imageio==2.39.0", "imageio-ffmpeg==0.8.2", "av")
    .env({"HF_ENABLE_PARALLEL_LOADING": "YES", "HF_HUB_OFFLINE": "1"})
)


# ---------------------------------------------------------------- the meter (hard ceiling)
class Refused(Exception):
    pass


class Meter:
    """Counts money while the job runs, keeps it on the Volume, and kills the container at the cap.
    Modal restarts a crashed or interrupted job with the same input: the ledger is what stops a second bill."""

    def __init__(self, run, name, step):
        self.path, self.rate, self.lock, self.why = "/out/ledger.json", rate(step), threading.Lock(), None
        OUT.reload()
        self.led = json.load(open(self.path)) if os.path.exists(self.path) else []
        now = time.time()
        if [e for e in self.led if e["open"] and (e["run"], e["name"]) != (run, name) and now - e["beat"] < 150]:
            raise Refused("another job of this test was alive under 150 s ago: one at a time, try again in 3 minutes")
        mine = [e for e in self.led if (e["run"], e["name"]) == (run, name)]
        if len(mine) >= MAX_STARTS:
            raise Refused(f"{name} already started {len(mine)} times in {run}: read the log, then use a new --run name")
        for e in self.led:                       # a job that died without closing: charge up to one missed beat
            if e["open"]:
                e["open"], e["usd"] = False, round(e["usd"] + 30 * e["rate"], 4)
        spent = sum(e["usd"] for e in self.led)
        self.allow = min(CAP[step] - sum(e["usd"] for e in mine), CEILING - spent)
        if self.allow < 0.10:
            raise Refused(f"this step or the whole test has used its share: USD {spent:.2f} of {CEILING} counted so far")
        self.e = {"run": run, "name": name, "rate": self.rate, "open": True, "beat": now, "usd": 0.0, "why": ""}
        self.led.append(self.e)
        self.save()
        threading.Thread(target=self.watch, daemon=True).start()

    def usd(self):
        return (time.time() - T0 + BOOT) * self.rate

    def save(self):
        with self.lock:
            self.e["usd"], self.e["beat"] = round(self.usd(), 4), time.time()
            put(self.path, self.led)
            OUT.commit()

    def watch(self):
        last = time.time()
        while self.e["open"]:
            time.sleep(1)
            if self.usd() >= self.allow:
                try:
                    self.close(f"CEILING: stopped by itself at USD {self.allow:.2f}")
                finally:
                    os._exit(9)
            if time.time() - last > 30:
                last = time.time()
                try:
                    self.save()
                except Exception as ex:          # a missed save must not stop the watch
                    print("ledger save failed:", ex)

    def close(self, why):
        self.e["open"], self.e["why"] = False, why
        self.save()


def metered(run, name, step, work):
    try:
        m = Meter(run, name, step)
    except Refused as r:
        print("REFUSED:", r)
        return {"stopped": str(r)}
    try:
        res = work(m) or {}
        m.close(res.get("stopped", "done"))
        return {**res, "usd": m.e["usd"]}
    except BaseException as ex:
        m.close("error: " + repr(ex)[:300])
        raise


# ---------------------------------------------------------------- step prep (no GPU)
@app.function(image=dl_image, volumes={"/w": W, "/out": OUT}, **box("prep"))
def fetch_weights(run, step):
    def work(m):
        from huggingface_hub import snapshot_download
        done = {}
        for repo, sha, folder, want, skip in WEIGHTS[step]:
            mark = f"/w/{folder}.{sha}.ok"
            if os.path.exists(mark):
                done[folder] = "already there"
                continue
            t = time.time()
            snapshot_download(repo, revision=sha, local_dir=f"/w/{folder}", allow_patterns=want, ignore_patterns=skip)
            open(mark, "w").write(sha)
            W.commit()
            size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(f"/w/{folder}") for f in fs)
            done[folder] = f"{size / 1e9:.1f} GB in {time.time() - t:.0f} s"
        return done
    return metered(run, "fetch_" + step, "prep", work)


@app.function(image=wan_image, volumes={"/w": W_RO, "/out": OUT}, **box("prep"))
def check_wan(run):
    def work(m):                                 # a missing package shows here for a cent, not on the GPU
        os.environ["SKIP_PLATFORM_CHECK"] = "1"
        sys.path.insert(0, "/opt/LightX2V")
        try:
            from lightx2v import LightX2VPipeline  # noqa: F401
            return {"wan": "starts"}
        except ImportError as ex:
            return {"stopped": f"Wan engine lacks a package: {ex!r}"}
        except Exception as ex:                  # it may simply miss the GPU: say it, do not block
            return {"wan": f"not clear without a GPU: {ex!r}"[:400]}
    return metered(run, "check_wan", "prep", work)


@app.function(image=cosmos_image, volumes={"/w": W_RO, "/out": OUT}, **box("prep"))
def check_cosmos(run):
    def work(m):
        from diffusers import Cosmos3DistilledModularPipeline
        pipe = Cosmos3DistilledModularPipeline.from_pretrained("/w/cosmos")     # reads the small files only
        return {"cosmos": "starts", "parts": sorted(getattr(pipe, "component_names", []))}
    return metered(run, "check_cosmos", "prep", work)


# ---------------------------------------------------------------- the clips
def looks_dead(v):
    """Cheap: a flat (black, grey) or a frozen clip. It cannot see a melted face: eyes do that."""
    import numpy as np
    a, b, c = (v[i].astype("int16") for i in (0, len(v) // 2, len(v) - 1))
    if b.std() < 4:
        return "flat picture"
    if max(np.abs(a - b).mean(), np.abs(b - c).mean()) < 0.3:
        return "frozen"
    return ""


def film(m, run, step, stills, load, make):
    """load() once, then every clip of the plan; each clip is saved before the next one starts."""
    import shutil
    import imageio.v2 as imageio
    import torch
    torch.zeros(1, device="cuda")
    n, fps = FRAMES[step]
    folder, book = f"/out/{run}/{step}", f"/out/{run}/{step}.json"
    os.makedirs(folder, exist_ok=True)
    old = json.load(open(book)) if os.path.exists(book) else {"clips": []}
    rec = {"step": step, "gpu": torch.cuda.get_device_name(0), "usd_per_s": m.rate, "boot_to_load_s": round(time.time() - T0, 1),
           "clips": old["clips"], "starts": old.get("starts", 0) + 1}
    have, last = {(c["still"], c["h_asked"], c["w_asked"]) for c in rec["clips"]}, {}
    todo = [j for j in PLAN[step] if j not in have]          # clips made before an interruption are kept
    if not todo:
        return {"stopped": "every clip of this run is already made"}
    t = time.time()
    load()
    torch.cuda.synchronize()
    rec["load_s"] = round(time.time() - t, 1)
    print(f"{step}: loaded in {rec['load_s']} s, USD {m.usd():.2f}")
    for sid, h, w in todo:
        if m.usd() + last.get((h, w), GUESS_S[step]) * 1.3 * m.rate > m.allow:
            rec["stopped"] = f"next clip could pass the cap of USD {m.allow:.2f}"
            break
        torch.cuda.reset_peak_memory_stats()
        t = time.time()
        v = make(stills[sid]["png"], stills[sid]["words"], h, w, n, fps)
        gen = time.time() - t
        name = f"{sid}_{h}x{w}.mp4"
        with imageio.get_writer("/tmp/clip.mp4", fps=fps, codec="libx264", quality=None, macro_block_size=1,
                                pixelformat="yuv420p", output_params=["-crf", "12", "-preset", "fast"]) as wr:
            for f in v:
                wr.append_data(f)
        shutil.copy("/tmp/clip.mp4", f"{folder}/{name}")
        secs = len(v) / fps
        rec["clips"].append({"still": sid, "h_asked": h, "w_asked": w, "h": int(v.shape[1]), "w": int(v.shape[2]),
                             "frames": len(v), "fps": fps, "clip_s": round(secs, 2), "gen_s": round(gen, 2),
                             "all_s": round(time.time() - t, 2), "first_of_size": (h, w) not in last,
                             "gpu_s_per_clip_s": round(gen / secs, 2), "dead": looks_dead(v),
                             "vram_gb": round(torch.cuda.max_memory_allocated() / 1e9, 1), "file": f"{step}/{name}"})
        last[(h, w)] = time.time() - t
        put(book, rec)
        m.save()
        print(rec["clips"][-1], f"USD {m.usd():.2f}")
        if rec["clips"][-1]["dead"] == "flat picture" and len(rec["clips"]) == 1:
            rec["stopped"] = "the first clip is a flat picture: the rest would be paid for nothing"
            break
    put(book, rec)
    return {k: rec[k] for k in ("load_s", "stopped") if k in rec}


def wan(run, step, stills):
    def work(m):
        pipe = {}

        def load():
            sys.path.insert(0, "/opt/LightX2V")
            from lightx2v import LightX2VPipeline
            src, change = WAN_CFG[step]
            json.dump({**json.load(open("/opt/LightX2V/" + src)), **change}, open("/tmp/cfg.json", "w"))
            p = LightX2VPipeline(task="i2v", model_path="/w/wan", model_cls="wan2.2_moe")
            p.create_generator(config_json="/tmp/cfg.json")
            pipe["p"] = p

        def make(png, words, h, w, n, fps):
            open("/tmp/in.png", "wb").write(png)
            v = pipe["p"].generate(task="i2v", seed=SEED, prompt=words, image_path="/tmp/in.png", size=[h, w],
                                   num_frames=n, return_result_tensor=True)["video"]
            return (v.float().cpu() * 255).round().clamp(0, 255).byte().numpy()
        return film(m, run, step, stills, load, make)
    return metered(run, step, step, work)


@app.function(image=wan_image, volumes={"/w": W_RO, "/out": OUT}, **box("wan"))
def wan_light(run, stills):
    return wan(run, "wan", stills)


@app.function(image=wan_image, volumes={"/w": W_RO, "/out": OUT}, **box("wan_fp8"))
def wan_fp8(run, stills):
    return wan(run, "wan_fp8", stills)


@app.function(image=cosmos_image, volumes={"/w": W_RO, "/out": OUT}, **box("cosmos"))
def cosmos(run, stills):
    def work(m):
        pipe = {}

        def load():
            import torch
            from diffusers import Cosmos3DistilledModularPipeline
            big = ("transformer", "vae")
            p = Cosmos3DistilledModularPipeline.from_pretrained("/w/cosmos")
            missing = lambda: [k for k in big if getattr(p, k, None) is None]    # diffusers only warns, it does not stop
            try:                                 # straight to the card, many files at once
                p.load_components(dtype=torch.bfloat16, device_map={k: "cuda" for k in big}, disable_mmap={k: True for k in big})
            except Exception as ex:
                print("fast load failed:", repr(ex)[:300])
            if missing():                        # the model card's plain way, slower
                print("SLOW LOAD used: the load time below is not the best one")
                p.load_components(dtype=torch.bfloat16)
                p.to("cuda")
            if missing():
                raise RuntimeError(f"Cosmos parts did not load: {missing()}; see the warnings above")
            # NVIDIA's face-blurring filter is ON by default and needs a second gated download. This is the library's
            # own documented switch. The licence (OpenMDW-1.1) allows it; the card leaves the content to the user.
            p.disable_safety_checker()
            pipe["p"] = p

        def make(png, words, h, w, n, fps):
            import numpy as np
            import torch
            from PIL import Image, ImageFilter
            im = Image.open(io.BytesIO(png)).convert("RGB")
            if w > h:                            # the fall-back way: whole still in the middle of a wide frame
                mid = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
                im = im.resize((w, h)).filter(ImageFilter.GaussianBlur(30))
                im.paste(mid, ((w - mid.width) // 2, 0))
            prompt = {"temporal_caption": words, "duration": "5s", "fps": float(fps), "resolution": {"H": h, "W": w},
                      "aspect_ratio": "9,16" if h > w else "16,9"}
            v = pipe["p"](prompt=json.dumps(prompt), image=im, num_frames=n, height=h, width=w, fps=float(fps),
                          add_resolution_template=False, add_duration_template=False,
                          generator=torch.Generator("cuda").manual_seed(SEED), output="videos")
            v = v[0] if isinstance(v[0], (list, tuple)) else v
            return np.stack([np.asarray(f.convert("RGB")) for f in v])
        return film(m, run, "cosmos", stills, load, make)
    return metered(run, "cosmos", "cosmos", work)


# ---------------------------------------------------------------- on this PC
def bring_home(run, here):
    """Also after a stop or a crash: whatever is on the Volume comes down."""
    for e in OUT.listdir("/", recursive=True):
        p = e.path.lstrip("/")
        if p == "ledger.json" or (p.startswith(run + "/") and p.endswith((".mp4", ".json"))):
            to = here / "out" / p
            to.parent.mkdir(parents=True, exist_ok=True)
            with open(to, "wb") as f:
                for part in OUT.read_file(e.path):
                    f.write(part)


def weights_there(*steps):
    """Free look from this PC, so a GPU is never started without its weights."""
    there = {e.path.lstrip("/") for e in W.listdir("/")}
    lack = [f for s in steps for _, sha, f, _, _ in WEIGHTS[s] if f"{f}.{sha}.ok" not in there]
    if lack:
        raise SystemExit(f"weights missing: {lack}. Run --step prep first.")


def report(run, here):
    from statistics import median
    if not (here / "out" / "ledger.json").exists():
        raise SystemExit("nothing was run yet")
    led = json.load(open(here / "out" / "ledger.json"))
    res = {"counted_usd_all_runs": round(sum(e["usd"] for e in led), 2), "ledger": led, "models": {}}
    for step in PLAN:
        book = here / "out" / run / f"{step}.json"
        if not book.exists():
            continue
        rec = json.load(open(book))
        per = {}
        for h, w in sorted({(c["h_asked"], c["w_asked"]) for c in rec["clips"]}):
            cs = [c for c in rec["clips"] if (c["h_asked"], c["w_asked"]) == (h, w)]
            warm = [c for c in cs if not c["first_of_size"]] or cs
            s = median(c["all_s"] / c["clip_s"] for c in warm)                  # filming + saving, the GPU waits for both
            extra = max(0.0, max(c["all_s"] for c in cs if c["first_of_size"]) - s * cs[0]["clip_s"])
            start = BOOT + rec["boot_to_load_s"] + rec.get("load_s", 0) + extra
            per[f"{h}x{w}"] = {
                "came_out": sorted({f"{c['h']}x{c['w']}" for c in cs}), "vertical": all(c["h"] > c["w"] for c in cs),
                "clips": len(cs), "warm_clips": len(cs) - 1, "gpu_s_per_clip_s": round(s, 2), "seconds_per_start": round(start),
                "blow_up_to_1080x1920": round(max(1920 / cs[0]["h"], 1080 / min(cs[0]["w"], cs[0]["h"] * 9 / 16)), 2),
                "month_usd": {f"{sec}s_{n}_starts": round(rec["usd_per_s"] * (n * start + sec * s), 2)
                              for sec in (910, 1170) for n in (10, 23)}}
        res["models"][step] = {"gpu": rec["gpu"], "load_s": rec.get("load_s"), "stopped": rec.get("stopped"), "sizes": per,
                               "dead": [c["file"] for c in rec["clips"] if c["dead"]]}
    (here / "out" / run).mkdir(parents=True, exist_ok=True)
    json.dump(res, open(here / "out" / run / "results.json", "w", newline="\n"), indent=1)
    print(json.dumps(res["models"], indent=1))
    print("counted, all runs: USD", res["counted_usd_all_runs"], "- the true figure is on modal.com/settings/usage")


@app.local_entrypoint()
def main(step: str = "report", run: str = "run1"):
    from pathlib import Path
    here = Path(__file__).resolve().parent
    book = json.load(open(here / "stills.json"))
    root = here.parents[3] / book["root"]
    stills = {s["id"]: {"png": (root / s["png"]).read_bytes(), "words": s["words"]} for s in book["stills"]}
    try:
        if step == "prep":
            for w, check in (("wan", check_wan), ("cosmos", check_cosmos)):
                print(w, fetch_weights.remote(run, w))
                print(w, check.remote(run))
        elif step == "wan":
            weights_there("wan")
            print(wan_light.remote(run, stills))
        elif step == "wan_fp8":
            print(fetch_weights.remote(run, "wan_fp8"))
            weights_there("wan", "wan_fp8")
            print(wan_fp8.remote(run, stills))
        elif step == "cosmos":
            weights_there("cosmos")
            print(cosmos.remote(run, stills))
        elif step != "report":
            raise SystemExit("--step is prep, wan, cosmos, wan_fp8 or report")
    finally:
        bring_home(run, here)
    report(run, here)
