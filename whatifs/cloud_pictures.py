"""FREE MOTION, the pictures' side: open models draw a felt Short's scenes and put the same man into them, each order on one rented machine that counts its own money. It stands alone beside cloud_motion.py. See docs/CURRENT/SYSTEM.md."""
import time
T0 = time.time()                    # on the machine: the moment our code starts there
import base64, io, os, sys
if __package__: modal = None; from . import cloud_motion as CM      # inside the pipeline: only this file's sums are read
else: import modal, cloud_motion as CM                              # in the client's folder and on the machine: the two files lie side by side

# ---- the models (FELTM, 23 Dec 2026), each pinned to one commit with its licence and what it costs: the ways and the numbers of the film made by hand (RECIPE.md step 2, ten.py), which the owner felt.
# usd_s = the card (modal.com/pricing), 8 cores and the memory; load_s = the model is in, from our first line there (MEASURED 23 Dec 2026: Ming 35 to 46 s, Qwen 28 to 56 s); take_s = one picture of `px` (MEASURED 2.9 and 44.0 s);
# ref_s = what each reference picture after the first adds (MEASURED: an edit that reads two takes 68.4 s);
# first_s = what the first one takes more; most = one start's most in USD
MODELS = {
    "scene": {"name": "ming", "repo": "inclusionAI/Ming-Image-0.2-Design", "commit": "0d203f806e99f4979d26ea3d19f60a7bd4f2292b", "licence": "MIT",
              "code": ("https://github.com/inclusionAI/Ming-Image", "041945f5c36d20cbf0fc6debc0a810a747e19644"),
              "usd_s": 4.29 / 3600 + 8 * CM.CORE + 64 * CM.GIB, "load_s": 55, "first_s": 1, "take_s": 3.1, "px": 1152 * 2048, "most": 0.70},
    "edit": {"name": "qedit", "repo": "Qwen/Qwen-Image-Edit-2511", "commit": "6f3ccc0b56e431dc6a0c2b2039706d7d26f22cb9", "licence": "Apache-2.0",
             "usd_s": 3.39 / 3600 + 8 * CM.CORE + 72 * CM.GIB, "load_s": 75, "first_s": 17, "take_s": 44.0, "ref_s": 24.5, "px": 928 * 1664, "most": 1.60}}
MARKS = {f"{m['name']}.ok": m["commit"] for m in MODELS.values()}      # a file beside the weights holds the commit they are of: the marks the film made by hand left there
STEPS, CFG = 25, 4.0                        # Qwen's (Ming keeps its own)
NOT_THIS = "cartoon, illustration, 3D render look, plastic skin, posed, calm, smiling, extra legs, extra fingers, deformed hands, blurry, low quality, text, watermark"      # Qwen's negative words, as by hand
MING_AT = os.environ.get("FREE_MOTION_MING") or "/opt/ming"


def take_s(make, j): m = MODELS[make]; return max(1.0, (m["take_s"] + m.get("ref_s", 0) * max(0, len(j.get("refs") or []) - 1)) * int(j["w"]) * int(j["h"]) / m["px"])
def pictures_s(make, jobs, tries=True):
    """Machine seconds of an order: one picture of every job, or (tries) all that are asked."""
    m = MODELS[make]; return CM.BOOT + m["load_s"] + m["first_s"] + sum(take_s(make, j) * (j["tries"] if tries else 1) for j in jobs)


# ------------------------------------------------------------------ on the machine
def _ming():
    """Ming-Image's own code (MIT), its own default steps: words -> a new picture."""
    from pathlib import Path
    from types import SimpleNamespace
    import torch
    sys.path.insert(0, MING_AT); os.chdir(MING_AT)
    import infer
    d = Path(CM.AT) / "ming"; model, proc = infer.load_model_and_processor(d, SimpleNamespace(processor=None, dtype="bfloat16", attn_implementation="eager", device="cuda:0", device_map="balanced", num_gpus=1))
    prof = infer.load_checkpoint_capabilities(d); s = prof.resolve_sampling_parameters(steps=None, cfg=None)
    return lambda j, refs, seed: infer.run_generation(model, proc, prof, task="text-to-image", prompt=j["words"], input_image=None, resolution=2048, width=int(j["w"]), height=int(j["h"]), sampling=s, seed=seed,
                                                      num_layers=1, dtype=torch.bfloat16)[0]


def _qwen():
    """Qwen-Image-Edit: words + the pictures they speak of (picture 1, picture 2) -> the changed picture."""
    import torch
    from diffusers import QwenImageEditPlusPipeline
    p = QwenImageEditPlusPipeline.from_pretrained(os.path.join(CM.AT, "qedit"), torch_dtype=torch.bfloat16).to("cuda")
    return lambda j, refs, seed: p(prompt=j["words"], image=refs, width=int(j["w"]), height=int(j["h"]), generator=torch.Generator("cuda").manual_seed(seed), num_inference_steps=STEPS, true_cfg_scale=CFG,
                                   guidance_scale=1.0, negative_prompt=j.get("no") or NOT_THIS).images[0]


def draw(p):
    """One order of pictures on this machine, sent home one by one. p = {make, jobs, files, allow, until}; a job = {i, words, refs, tries, w, h, seed}. The first try of every job comes before the second of any:
    when the money or the time ends, each shot has its picture. A picture that breaks costs itself alone; two in a row end the start."""
    import numpy as np
    from PIL import Image
    make = p["make"]; m = MODELS[make]; fits = lambda s: (time.time() - T0 + CM.START_S + s) * m["usd_s"] <= p["allow"] and time.time() + s <= p["until"]
    yield {"hello": round(time.time() - T0, 1), "me": CM.ME}; CM.watch(p, m["usd_s"], T0, CM.START_S)
    if make not in CM.HELD:
        if not fits(m["load_s"] - time.time() + T0): yield {"end": "stop"}; return
        CM.HELD[make] = _ming() if make == "scene" else _qwen(); yield {"loaded": round(time.time() - T0, 1)}
    maker = CM.HELD[make]
    pic = {k: Image.open(io.BytesIO(base64.b64decode(b))).convert("RGB") for k, b in p["files"].items()}; broke = 0
    for k in range(max((j["tries"] for j in p["jobs"]), default=0)):
        for j in p["jobs"]:
            if k >= j["tries"]: continue
            if not fits(take_s(make, j) * 1.3): yield {"end": "stop", **CM.laid(p)}; return
            t = time.time(); seed = int(j["seed"]) + k; x = {"i": j["i"], "take": k, "seed": seed, "err": "", "fault": "", "jpg": b""}
            try:
                im = maker(j, [pic[r] for r in j["refs"]], seed).convert("RGB"); b = io.BytesIO(); im.save(b, "JPEG", quality=95, subsampling=0); x["jpg"] = b.getvalue(); broke = 0
                if np.asarray(im.resize((90, 160))).std() < 4: x["fault"] = "flat"
            except Exception as e: x["err"] = type(e).__name__[:40]; x["fault"] = "none"; broke += 1
            CM.shelve(p, j, x, "jpg"); yield dict(x, s=round(time.time() - t, 1))
            if broke > 1: yield {"end": "crash", **CM.laid(p)}; return
    yield {"end": "", **CM.laid(p)}


def fetch(names):
    from huggingface_hub import snapshot_download
    for m in MODELS.values():
        if m["name"] not in names: continue
        snapshot_download(m["repo"], revision=m["commit"], local_dir=os.path.join(CM.AT, m["name"]), ignore_patterns=["assets/*"])
        with open(os.path.join(CM.AT, m["name"] + ".ok"), "w") as f: f.write(m["commit"])
        CM.W.commit()


# Every library by its number (whatifs/cloud_motion.py FILM says why); the picture editor's machine is the clip machine's.
SCENE = tuple(
    "accelerate==1.13.0 anyio==4.16.0 certifi==2026.11.20 charset-normalizer==3.5.3 diffusers==0.36.0 filelock==4.7.0 fsspec==2026.9.0 h11==0.16.0 hf-xet==1.8.2 httpcore==1.0.9 "
    "httpx==0.29.0 huggingface-hub==0.34.0 idna==3.22 importlib-metadata==10.2.0 jinja2==3.1.6 lazy-importer==0.1.0 markupsafe==3.0.4 mpmath==1.3.0 networkx==3.6.1 numpy==1.23.5 "
    "nvidia-cublas-cu12==12.4.5.8 nvidia-cuda-cupti-cu12==12.4.127 nvidia-cuda-nvrtc-cu12==12.4.127 nvidia-cuda-runtime-cu12==12.4.127 nvidia-cudnn-cu12==9.1.0.70 "
    "nvidia-cufft-cu12==11.2.1.3 nvidia-curand-cu12==10.3.5.147 nvidia-cusolver-cu12==11.6.1.9 nvidia-cusparse-cu12==12.3.1.170 nvidia-cusparselt-cu12==0.6.2 nvidia-nccl-cu12==2.21.5 "
    "nvidia-nvjitlink-cu12==12.4.127 nvidia-nvtx-cu12==12.4.127 packaging==26.4 peft==0.17.0 pillow==10.4.0 psutil==7.2.2 pyyaml==6.0.5 regex==2026.12.19 requests==2.32.3 "
    "safetensors==0.7.0 sympy==1.13.1 tokenizers==0.22.2 torch==2.6.0 torchvision==0.21.0 tqdm==4.67.1 transformers==4.57.1 triton==3.2.0 typing-extensions==4.16.0 urllib3==2.8.1 "
    "zipp==4.1.2 "
    "".split())
if modal:
    app = modal.App("free-pictures")
    _scene = (modal.Image.debian_slim(python_version="3.11").apt_install("git")
              .pip_install(*SCENE)
              .run_commands("git clone {0} /opt/ming && cd /opt/ming && git checkout {1}".format(*MODELS["scene"]["code"]))
              .env({"HF_HUB_OFFLINE": "1"}).add_local_python_source("cloud_motion"))
    _edit = (modal.Image.debian_slim(python_version="3.12")
             .pip_install(*CM.FILM)
             .env({"HF_ENABLE_PARALLEL_LOADING": "YES", "HF_HUB_OFFLINE": "1"}).add_local_python_source("cloud_motion"))
    _box = lambda make, gpu, gib: dict(gpu=gpu, cpu=(4, 8), memory=(gib * 512, gib * 1024), volumes={"/w": CM.W.with_mount_options(read_only=True), "/t": CM.T},
                                       timeout=max(1, int(CM.ALLOW / MODELS[make]["usd_s"] - CM.START_S)), **CM._stay)

    @app.function(image=_scene, **_box("scene", "H100", 64))
    def scenes_it(p): yield from CM.stay(draw(p))

    @app.function(image=_edit, **_box("edit", "RTX-PRO-6000", 72))
    def edits_it(p): yield from CM.stay(draw(p))

    @app.function(image=CM._get.add_local_python_source("cloud_motion"), cpu=(2, 4), memory=(32 * 512, 32 * 1024), volumes={"/w": CM.W}, timeout=2400, **CM._one)
    def fetch_pictures(names): fetch(names)


# ------------------------------------------------------------------ at home
class Pictures(CM.Run):
    """One order of pictures seen from home (cloud_motion.Run): each is written down as it comes, t<job>_<take>.jpg."""
    told, boot = ("make", "jobs", "files", "allow"), CM.START_S
    @property
    def rate(self): return MODELS[self.p["make"]]["usd_s"]
    def app(self): return app
    def lacks(self):
        n = MODELS[self.p["make"]]["name"]; mark = n + ".ok"
        if mark not in {e.path.strip("/") for e in CM.W.listdir("/")}: return [n]
        return [] if b"".join(CM.W.read_file(mark)).decode().strip() == MARKS[mark] else [n]      # weights of another commit are not these
    def bring(self, lacks): fetch_pictures.remote(lacks)
    def need(self): return pictures_s(self.p["make"], self.p["jobs"], tries=False)
    def ask_it(self, told): return (scenes_it if self.p["make"] == "scene" else edits_it).remote_gen(told)
    def keep(self, x):
        if x["jpg"]:
            with open(os.path.join(self.out, f"t{x['i']}_{x['take']}.jpg"), "wb") as f: f.write(x["jpg"])
        self.r.setdefault("takes", []).append({k: x[k] for k in ("i", "take", "seed", "s", "err", "fault")})


if __name__ == "__main__": (type("WarmPictures", (CM.Warm, Pictures), {}) if CM.WAIT else Pictures)(sys.argv[1]).go()
