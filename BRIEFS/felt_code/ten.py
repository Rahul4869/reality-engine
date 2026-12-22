"""Stills and clips on Modal's free credit. Every function stops itself (timeout = money cap / price per second)."""
import io, json, os, sys, time
import modal

RATE = {"H100": 4.29, "RTX-PRO-6000": 3.39, "B200": 7.49, "L40S": 1.99, None: 0.0}   # USD/hour, modal billing rates
def box(gpu, usd, cpu, ram):
    r = RATE[gpu] / 3600 + cpu * 0.0473 / 3600 + ram * 0.008 / 3600
    return dict(gpu=gpu, cpu=(cpu / 2, cpu), memory=(ram * 512, ram * 1024), max_containers=1, min_containers=0,
                scaledown_window=2, single_use_containers=True, retries=0, startup_timeout=900, timeout=int(usd / r))

app = modal.App("ten")
W = modal.Volume.from_name("still-to-clip-weights", version=2)
OUT = modal.Volume.from_name("still-to-clip-out", version=2)
RO = W.with_mount_options(read_only=True)

REPOS = {
    "ming": ("inclusionAI/Ming-Image-0.2-Design", "0d203f806e99f4979d26ea3d19f60a7bd4f2292b", ["assets/*"]),
    "qwen": ("Qwen/Qwen-Image-2512", "25468b98e3276ca6700de15c6628e51b7de54a26", ["assets/*"]),
    "qedit": ("Qwen/Qwen-Image-Edit-2511", "6f3ccc0b56e431dc6a0c2b2039706d7d26f22cb9", ["assets/*"]),
    "zturbo": ("Tongyi-MAI/Z-Image-Turbo", "f332072aa78be7aecdf3ee76d5c247082da564a6", ["assets/*"]),
}
dl_image = modal.Image.debian_slim(python_version="3.12").pip_install("huggingface_hub==2.8.0")
cosmos_image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("torch==2.11.0", "torchvision==0.26.0", "diffusers==0.43.0", "transformers==5.27.1",
                 "accelerate==1.16.0", "safetensors==0.8.0", "imageio==2.39.0", "imageio-ffmpeg==0.8.2", "av")
    .env({"HF_ENABLE_PARALLEL_LOADING": "YES", "HF_HUB_OFFLINE": "1"})
)
ming_image = (
    modal.Image.debian_slim(python_version="3.11").apt_install("git")
    .pip_install("torch==2.6.0", "torchvision==0.21.0", "transformers==4.57.1", "diffusers==0.36.0", "accelerate==1.13.0",
                 "safetensors==0.7.0", "tokenizers==0.22.2", "huggingface-hub==0.34.0", "peft==0.17.0", "numpy==1.23.5",
                 "Pillow==10.4.0", "requests==2.32.3", "tqdm==4.67.1")
    .run_commands("git clone https://github.com/inclusionAI/Ming-Image /opt/ming && cd /opt/ming && git checkout 041945f5c36d20cbf0fc6debc0a810a747e19644")
    .env({"HF_HUB_OFFLINE": "1"})
)

@app.function(image=dl_image, volumes={"/w": W}, **box(None, 0.25, 4, 16))
def fetch(name):
    from huggingface_hub import snapshot_download
    repo, sha, skip = REPOS[name]
    if os.path.exists(f"/w/{name}.ok"):
        return name, "already there"
    t = time.time()
    snapshot_download(repo, revision=sha, local_dir=f"/w/{name}", ignore_patterns=skip)
    open(f"/w/{name}.ok", "w").write(sha or "main"); W.commit()
    return name, f"{time.time()-t:.0f} s"

def keep(run, im, name):
    os.makedirs(f"/out/ten/{run}", exist_ok=True)
    im.convert("RGB").save(f"/out/ten/{run}/{name}.jpg", quality=95, subsampling=0)

@app.function(image=ming_image, volumes={"/w": RO, "/out": OUT}, **box("H100", 1.0, 8, 64))
def ming(run, jobs):
    """jobs: [name, prompt, seed, w, h]"""
    from types import SimpleNamespace as NS
    from pathlib import Path
    import torch
    sys.path.insert(0, "/opt/ming"); os.chdir("/opt/ming")
    import infer
    t = time.time(); d = Path("/w/ming")
    a = NS(processor=None, dtype="bfloat16", attn_implementation="eager", device="cuda:0", device_map="balanced", num_gpus=1)
    model, proc = infer.load_model_and_processor(d, a)
    prof = infer.load_checkpoint_capabilities(d); s = prof.resolve_sampling_parameters(steps=None, cfg=None)
    print(f"ming loaded {time.time()-t:.0f} s")
    for name, prompt, seed, w, h in jobs:
        t = time.time()
        try:
            im = infer.run_generation(model, proc, prof, task="text-to-image", prompt=prompt, input_image=None, resolution=2048,
                                      width=w, height=h, sampling=s, seed=seed, num_layers=1, dtype=torch.bfloat16)[0]
            keep(run, im, name)
        except Exception as ex:
            print("FAILED", name, repr(ex)[:300]); continue
        print(name, im.size, f"{time.time()-t:.1f} s")
    OUT.commit()

@app.function(image=cosmos_image, volumes={"/w": RO, "/out": OUT}, **box("RTX-PRO-6000", 1.2, 8, 72))
def pics(run, model, jobs):
    import torch
    from PIL import Image
    t = time.time()
    if model == "zturbo":
        from diffusers import ZImagePipeline as P
        kw = dict(num_inference_steps=9, guidance_scale=0.0)
    elif model == "qwen":
        from diffusers import QwenImagePipeline as P
        kw = dict(num_inference_steps=32, true_cfg_scale=4.0)
    else:
        from diffusers import QwenImageEditPlusPipeline as P
        kw = dict(num_inference_steps=25, true_cfg_scale=4.0, guidance_scale=1.0)
    p = P.from_pretrained(f"/w/{model}", torch_dtype=torch.bfloat16).to("cuda")
    print(f"{model} loaded {time.time()-t:.0f} s")
    neg = "cartoon, illustration, 3D render look, plastic skin, posed, calm, smiling, extra legs, extra fingers, deformed hands, blurry, low quality, text, watermark"
    for j in jobs:
        name, prompt, seed, w, h = j[:5]; t = time.time()
        k = dict(kw)
        if model != "zturbo": k["negative_prompt"] = neg
        if model == "qedit": k["image"] = [Image.open(io.BytesIO(b)).convert("RGB") for b in j[5]]
        try:
            im = p(prompt=prompt, width=w, height=h, generator=torch.Generator("cuda").manual_seed(seed), **k).images[0]
            keep(run, im, name)
        except Exception as ex:
            print("FAILED", name, repr(ex)[:300]); continue
        print(name, im.size, f"{time.time()-t:.1f} s")
    OUT.commit()

@app.function(image=cosmos_image, volumes={"/w": RO, "/out": OUT}, **box("B200", 2.2, 8, 160))
def clips(run, jobs):
    """jobs: name, jpg bytes, words, seed, h, w, frames, fps"""
    import numpy as np, torch, shutil
    import imageio.v2 as imageio
    from PIL import Image
    from diffusers import Cosmos3DistilledModularPipeline
    t = time.time(); big = ("transformer", "vae")
    p = Cosmos3DistilledModularPipeline.from_pretrained("/w/cosmos")
    p.load_components(dtype=torch.bfloat16, device_map={k: "cuda" for k in big}, disable_mmap={k: True for k in big})
    if [k for k in big if getattr(p, k, None) is None]:
        raise RuntimeError("parts did not load")
    p.disable_safety_checker()
    print(f"cosmos loaded {time.time()-t:.0f} s")
    os.makedirs(f"/out/ten/{run}", exist_ok=True)
    for name, img, words, seed, h, w, n, fps in jobs:
        t = time.time()
        try:
            op = lambda b: Image.open(io.BytesIO(b)).convert("RGB").resize((w, h), Image.LANCZOS)
            if isinstance(img, dict) and "cont" in img: src = dict(video=[op(b) for b in img["cont"]], condition_frame_indexes_vision=(0, 1), condition_video_keep="first")   # goes on from the last five frames
            elif isinstance(img, dict):                             # from the first picture to the last one
                A, B = op(img["first"]), op(img["last"]); src = dict(video=[Image.blend(A, B, min(1, k / (n - 5))) for k in range(n)], condition_frame_indexes_vision=(0, (n - 1) // 4), condition_video_keep="first")
            else: src = dict(image=op(img))
            prompt = {"temporal_caption": words, "duration": f"{round(n/fps)}s", "fps": float(fps), "resolution": {"H": h, "W": w}, "aspect_ratio": "9,16"}
            v = p(prompt=json.dumps(prompt), **src, num_frames=n, height=h, width=w, fps=float(fps), add_resolution_template=False,
                  add_duration_template=False, generator=torch.Generator("cuda").manual_seed(seed), output="videos")
            v = v[0] if isinstance(v[0], (list, tuple)) else v
            with imageio.get_writer("/tmp/c.mp4", fps=fps, codec="libx264", quality=None, macro_block_size=1, pixelformat="yuv420p",
                                    output_params=["-crf", "10", "-preset", "fast"]) as wr:
                for f in v: wr.append_data(np.asarray(f.convert("RGB")))
            shutil.copy("/tmp/c.mp4", f"/out/ten/{run}/{name}.mp4")
        except Exception as ex:
            print("FAILED", name, repr(ex)[:300]); continue
        print(name, len(v), f"{time.time()-t:.1f} s"); OUT.commit()

cut_image = modal.Image.debian_slim(python_version="3.11").pip_install("rembg[cpu]==2.0.67", "pillow")

@app.function(image=cut_image, volumes={"/out": OUT}, **box(None, 0.20, 8, 24))
def cut(run, jobs):
    from rembg import new_session, remove
    from PIL import Image
    ses = new_session("birefnet-general"); os.makedirs(f"/out/ten/{run}", exist_ok=True)
    for name, img in jobs:
        t = time.time()
        remove(Image.open(io.BytesIO(img)).convert("RGB"), session=ses, only_mask=True).save(f"/out/ten/{run}/{name}.png")
        print(name, f"{time.time()-t:.1f} s")
    OUT.commit()

REL = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/"
up_image = (
    modal.Image.debian_slim(python_version="3.12").apt_install("curl")
    .pip_install("torch==2.11.0", "torchvision==0.26.0", "spandrel==0.4.2", "opencv-python-headless", "imageio==2.39.0", "imageio-ffmpeg==0.8.2", "numpy")
    .run_commands(f"mkdir -p /m && curl -sL -o /m/a.pth {REL}realesr-general-x4v3.pth && curl -sL -o /m/b.pth {REL}realesr-general-wdn-x4v3.pth")
)

@app.function(image=up_image, volumes={"/out": OUT}, **box("L40S", 0.40, 8, 32))
def up(run, jobs):
    """jobs: [name, bytes, "mp4"|"img", width, height]; sharper copies, 65 parts model and 35 parts plain resize"""
    import cv2, numpy as np, torch, imageio
    from spandrel import ModelLoader
    a, b = (torch.load(f"/m/{k}.pth", map_location="cpu", weights_only=True) for k in "ab"); a, b = a.get("params", a), b.get("params", b)
    net = ModelLoader().load_from_state_dict({k: a[k] * 0.5 + b[k] * 0.5 for k in a}).model.eval().half().cuda()
    os.makedirs(f"/out/ten/{run}", exist_ok=True)
    def one(f, w, h):
        with torch.no_grad(): o = net(torch.from_numpy(f.copy()).cuda().permute(2, 0, 1)[None].half() / 255).clamp(0, 1)[0].permute(1, 2, 0).float().cpu().numpy() * 255
        o = cv2.resize(o, (w, h), interpolation=cv2.INTER_AREA); c = cv2.resize(f, (w, h), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        return np.clip(o * 0.65 + c * 0.35, 0, 255).astype(np.uint8)
    for name, data, kind, w, h in jobs:
        t = time.time(); q = f"/tmp/{name}." + ("png" if kind == "img" else kind); open(q, "wb").write(data)
        if kind == "img": imageio.imwrite(f"/out/ten/{run}/{name}.png", one(imageio.imread(q)[:, :, :3], w, h)); n = 1
        else:
            r = imageio.get_reader(q); fps = r.get_meta_data()["fps"]
            wr = imageio.get_writer(f"/out/ten/{run}/{name}.mp4", fps=fps, codec="libx264", macro_block_size=1, output_params=["-crf", "9", "-preset", "fast", "-pix_fmt", "yuv420p"]); n = 0
            for f in r: wr.append_data(one(f, w, h)); n += 1
            wr.close()
        print(name, n, f"{time.time()-t:.1f} s")
    OUT.commit()

cpu_image = modal.Image.debian_slim(python_version="3.12").apt_install("ffmpeg").pip_install("numpy", "opencv-python-headless", "pillow")

@app.function(image=cpu_image, volumes={"/out": OUT}, **box(None, 0.30, 32, 48))
def render(run, files, cmd, n, parts):
    """our own renderer on a many-core machine: the frame numbers are dealt out over the parts, frames become one mp4"""
    import subprocess
    os.makedirs("/job", exist_ok=True); os.chdir("/job"); t = time.time()
    for k, v in files.items(): os.makedirs(os.path.dirname(k) or ".", exist_ok=True); open(k, "wb").write(v)
    P = [subprocess.Popen([sys.executable] + cmd + ["fr", "1"] + [str(i) for i in range(q, n, parts)]) for q in range(parts)]
    assert not any([p.wait() for p in P]), "a part failed"
    os.makedirs(f"/out/ten/{run}", exist_ok=True)
    subprocess.check_call(f"ffmpeg -v error -y -framerate 30 -i fr/%04d.jpg -c:v libx264 -crf 8 -preset medium -pix_fmt yuv420p /out/ten/{run}/{run}.mp4", shell=True)
    print("rendered", n, f"{time.time()-t:.1f} s"); OUT.commit()

def home(run, to):
    from pathlib import Path
    to = Path(to); to.mkdir(parents=True, exist_ok=True)
    for e in OUT.listdir(f"/ten/{run}", recursive=True):
        q = to / e.path.split("/")[-1]
        if not q.exists():
            with open(q, "wb") as f:
                for part in OUT.read_file(e.path): f.write(part)

@app.local_entrypoint()
def main(step: str, run: str = "", model: str = "", jobs: str = ""):
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if step == "fetch":
        for r in fetch.map(model.split(","), return_exceptions=True): print(r)
        return
    J = json.load(open(jobs, encoding="utf-8")) if jobs else []
    need = "cosmos.a92356b72a2f252056ffa3366f4d3c93d93c06ed.ok" if step == "clips" else f"{model}.ok"
    if step in ("pics", "clips") and need not in {e.path.lstrip("/") for e in W.listdir("/")}:
        raise SystemExit("weights missing: " + need)
    rd = lambda f: open(os.path.join(here, f), "rb").read()
    try:
        if step == "pics" and model == "ming": ming.remote(run, J)
        elif step == "pics":
            for j in J:
                if len(j) > 5: j[5] = [rd(f) for f in j[5]]
            pics.remote(run, model, J)
        elif step == "cut":
            cut.remote(run, [[n, rd(f)] for n, f in J])
        elif step == "render":
            render.remote(run, {f: rd(f) for f in J["files"]}, J["cmd"], J["n"], J.get("parts", 12))
        elif step == "up":
            up.remote(run, [[n, rd(f), k, w, h] for n, f, k, w, h in J])
        elif step == "clips":
            for j in J:
                if isinstance(j[1], dict) and "cont" in j[1]:
                    import subprocess, tempfile
                    q = os.path.join(here, j[1]["cont"]); e = j[1].get("at", 97)
                    with tempfile.TemporaryDirectory() as d:
                        subprocess.check_call(["ffmpeg", "-v", "error", "-i", q, "-vf", f"select=between(n\\,{e-5}\\,{e-1})", "-vsync", "0", d + "/%d.png"])
                        j[1] = {"cont": [open(f"{d}/{k}.png", "rb").read() for k in range(1, 6)]}
                elif isinstance(j[1], dict): j[1] = {k: rd(v) for k, v in j[1].items()}
                else: j[1] = rd(j[1])
            clips.remote(run, J)
    finally:
        home(run, os.path.join(here, "out", step, run))
