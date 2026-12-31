"""prep.py: one painting -> what the motion program needs: masks of who is where (SAM 2.1), clean plates behind them (LaMa), twice the size (Real-ESRGAN anime), depth.
Codes and weights: SAM 2.1 Apache-2.0, LaMa Apache-2.0, Real-ESRGAN BSD-3, Depth Anything V2 Small Apache-2.0."""
import sys, os, json, time, urllib.request, numpy as np, cv2, torch
from PIL import Image
P, OUT = "private/", "out/"; W = json.load(open(P + "who.json")); T0 = time.time()
def say(*a): print(round(time.time() - T0), *a, flush=True)
def get(u, f):
    if not os.path.exists(f): urllib.request.urlretrieve(u, f)
    return f
from transformers import Sam2Model, Sam2Processor, pipeline
sam = Sam2Model.from_pretrained("facebook/sam2.1-hiera-large").eval(); spr = Sam2Processor.from_pretrained("facebook/sam2.1-hiera-large")
lama = torch.jit.load(get("https://github.com/enesmsahin/simple-lama-inpainting/releases/download/v0.1.0/big-lama.pt", "big-lama.pt"), map_location="cpu").eval()
from spandrel import ModelLoader
esr = ModelLoader("cpu").load_from_file(get("https://github.com/xinntao/Real-ESRGAN/releases/download/" + ("v0.2.5.0/realesr-animevideov3.pth" if os.environ.get("ESR") == "fast" else "v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth"), "esr.pth")).eval()   # fast: the small video net, about ten times quicker
dep = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf", device="cpu")
@torch.no_grad()
def mask(im, box, pos, neg):
    h, w = im.shape[:2]; k = w / 1280; b = [v * k for v in box]; mx, my = (b[2] - b[0]) * .12 + 12, (b[3] - b[1]) * .12 + 12
    x0, y0, x1, y1 = int(max(0, b[0] - mx)), int(max(0, b[1] - my)), int(min(w, b[2] + mx)), int(min(h, b[3] + my)); c = im[y0:y1, x0:x1, ::-1].copy()
    pt = [[p[0] * k - x0, p[1] * k - y0] for p in pos + neg]; lb = [1] * len(pos) + [0] * len(neg)
    i = spr(images=Image.fromarray(c), input_points=[[pt]], input_labels=[[lb]], input_boxes=[[[b[0] - x0, b[1] - y0, b[2] - x0, b[3] - y0]]], return_tensors="pt")
    o = sam(**i, multimask_output=False); lg = o.pred_masks
    i2 = {k2: v for k2, v in i.items()}; o = sam(**i2, input_masks=lg[:, 0].clamp(-20, 20), multimask_output=False)
    m = torch.nn.functional.interpolate(o.pred_masks[0].float(), size=c.shape[:2], mode="bicubic", align_corners=False)[0, 0]
    f = np.zeros((h, w), np.float32); f[y0:y1, x0:x1] = torch.sigmoid(m * 1.5).numpy(); return f, float(o.iou_scores.flatten()[0])
@torch.no_grad()
def fill(im, m):
    h, w = im.shape[:2]; ph, pw = (8 - h % 8) % 8, (8 - w % 8) % 8; a = cv2.copyMakeBorder(im, 0, ph, 0, pw, cv2.BORDER_REFLECT); b = cv2.copyMakeBorder(m, 0, ph, 0, pw, cv2.BORDER_REFLECT)
    x = torch.from_numpy(a[..., ::-1].copy()).permute(2, 0, 1)[None].float() / 255; q = (torch.from_numpy(b)[None, None] > 127).float(); o = lama(x, q)[0].permute(1, 2, 0).numpy()[:h, :w, ::-1]
    return np.clip(o * 255, 0, 255).astype(np.uint8)
@torch.no_grad()
def up(im, t=320, o=16):
    h, w = im.shape[:2]; r = np.zeros((h * 2, w * 2, 3), np.uint8); p = cv2.copyMakeBorder(im, o, o + t, o, o + t, cv2.BORDER_REFLECT_101)
    for y in range(0, h, t):
        for x in range(0, w, t):
            c = p[y:y + t + 2 * o, x:x + t + 2 * o, ::-1].copy(); q = esr(torch.from_numpy(c).permute(2, 0, 1)[None].float() / 255)[0].permute(1, 2, 0).numpy()[..., ::-1]
            q = cv2.resize(np.clip(q, 0, 1), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)[2 * o:2 * o + 2 * t, 2 * o:2 * o + 2 * t]; e = r[2 * y:2 * y + 2 * t, 2 * x:2 * x + 2 * t]; e[:] = (q[:e.shape[0], :e.shape[1]] * 255 + .5).astype(np.uint8)
    return r
for n in sys.argv[1:]:
    im = cv2.imread(P + n + ".png"); M = {}; pl = {"": im}
    def masks():      # a thing that stands behind another is cut out of the picture from which that other was already taken away (4th entry: the plate)
        for k, (b, p, q, *on) in W[n].items():
            if k in M or (on or [""])[0] not in pl: continue
            M[k], s = mask(pl[(on or [""])[0]], b, p, q); cv2.imwrite(f"{OUT}{n}_{k}.png", (M[k] * 255).astype(np.uint8)); say(n, k, "iou", round(s, 3))
    masks()
    d = np.array(dep(Image.fromarray(im[..., ::-1]))["predicted_depth"]).squeeze(); d = (d - d.min()) / (d.max() - d.min()); cv2.imwrite(f"{OUT}{n}_depth.png", cv2.resize((d * 255).astype(np.uint8), (836, 470)))
    for k, L in W["plates"][n].items():
        masks(); m = np.max([M[x] for x in L], 0) > .3; m = cv2.dilate(m.astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19)))
        for x in L:      # what shines leaves its glow around it
            if x in ("bolt", "ribbon", "splinter", "ring"): m = np.maximum(m, cv2.dilate((M[x] > .3).astype(np.uint8) * 255, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (79, 79) if x != "splinter" else (31, 31))))
        f = fill(im, m)
        if (m > 0).mean() > .07:      # a great hole: first the whole from far away, so that sky stays sky and sea stays sea, then drawn sharp
            h, w = m.shape; s = (w // 3, h // 3); c = fill(cv2.resize(im, s, interpolation=cv2.INTER_AREA), (cv2.resize(m, s, interpolation=cv2.INTER_AREA) > 0).astype(np.uint8) * 255); c = cv2.resize(up(up(c)), (w, h), interpolation=cv2.INTER_AREA); e = cv2.GaussianBlur(np.clip(cv2.distanceTransform((m > 0).astype(np.uint8), 2, 5) / 60., 0, 1).astype(np.float32), (0, 0), 6)[..., None]; f = (f * (1 - e) + c * e).astype(np.uint8)
        a = cv2.GaussianBlur(m, (0, 0), 1.5)[..., None] / 255.; f = (im * (1 - a) + f * a).astype(np.uint8)
        pl[k] = f; cv2.imwrite(f"{OUT}{n}_plate_{k}.png", f); say(n, "plate", k); cv2.imwrite(f"{OUT}{n}_plate_{k}_x2.jpg", up(f), [1, 95]); say("up")
    masks(); cv2.imwrite(f"{OUT}{n}_x2.jpg", up(im), [1, 96]); say(n, "up")
