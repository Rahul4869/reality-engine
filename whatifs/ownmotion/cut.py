"""cut.py: one painting + the checked answer of ask.py -> layers: every person whole (also what the nearer one hides), the clean background, faces without eyes, brows and mouth, depth. Nothing is set by hand. See docs/CURRENT/SYSTEM.md."""
# python cut.py FOLDER NAME ... reads NAME.png, NAME.eye.json, NAME.json and writes FOLDER/layers/NAME_*  Codes and weights: SAM 2.1 (Apache-2.0), LaMa (Apache-2.0), Real-ESRGAN (BSD-3), Depth Anything V2 Small (Apache-2.0).
import sys, os, json, time, urllib.request, numpy as np, cv2, torch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ask, find
from PIL import Image
VW, VH = (int(v) for v in os.environ.get("VIEW", "1280x720").split("x")); MW, MH = (1672, 941) if VW > VH else (941, 1672); TW = int(os.environ.get("TEXW", str(2 * MW))); TH = round(TW * MH / MW); T0 = time.time(); EL = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)); torch.set_num_threads(os.cpu_count() or 2)
def say(*a): print(round(time.time() - T0), *a, flush=True)
def get(u, f):
    if not os.path.exists(f): urllib.request.urlretrieve(u, f)
    return f
def load():
    global sam, spr, lama, esr, dep
    from transformers import Sam2Model, Sam2Processor, pipeline
    from spandrel import ModelLoader
    w = os.environ.get("OWN_WEIGHTS") or ""; at = lambda name, other: os.path.join(w, name) if w else other      # our own store's files (ownmove.weights); without them the makers' pages
    sam = Sam2Model.from_pretrained(at("sam", "facebook/sam2.1-hiera-large")).eval(); spr = Sam2Processor.from_pretrained(at("sam", "facebook/sam2.1-hiera-large"))
    lama = torch.jit.load(get("https://github.com/enesmsahin/simple-lama-inpainting/releases/download/v0.1.0/big-lama.pt", at("big-lama.pt", "big-lama.pt")), map_location="cpu").eval()
    esr = ModelLoader("cpu").load_from_file(get("https://github.com/xinntao/Real-ESRGAN/releases/download/" + ("v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth" if os.environ.get("ESR") == "fine" else "v0.2.5.0/realesr-animevideov3.pth"), at("esr.pth", "esr.pth"))).eval()
    dep = pipeline("depth-estimation", model=at("depth", "depth-anything/Depth-Anything-V2-Small-hf"), device="cpu"); say("models")
@torch.no_grad()
def mask(im, box, pos, neg):
    """im as large as M (1672 on its long side); box and points in units"""
    h, w = im.shape[:2]; k = w / VW; b = [v * k for v in box]; mx, my = (b[2] - b[0]) * .10 + 10, (b[3] - b[1]) * .10 + 10; x0, y0, x1, y1 = int(max(0, b[0] - mx)), int(max(0, b[1] - my)), int(min(w, b[2] + mx)), int(min(h, b[3] + my)); c = im[y0:y1, x0:x1, ::-1].copy()
    pt = [[p[0] * k - x0, p[1] * k - y0] for p in pos + neg]; lb = [1] * len(pos) + [0] * len(neg); i = spr(images=Image.fromarray(c), input_points=[[pt]], input_labels=[[lb]], input_boxes=[[[b[0] - x0, b[1] - y0, b[2] - x0, b[3] - y0]]], return_tensors="pt")
    o = sam(**i, multimask_output=False); o = sam(**i, input_masks=o.pred_masks[:, 0].clamp(-20, 20), multimask_output=False); m = torch.nn.functional.interpolate(o.pred_masks[0].float(), size=c.shape[:2], mode="bicubic", align_corners=False)[0, 0].clamp(-12, 12).numpy(); m = cv2.GaussianBlur(m, (0, 0), max(1., 1.1 * max(c.shape[:2]) / 256)); f = np.zeros((h, w), np.float32); f[y0:y1, x0:x1] = 1 / (1 + np.exp(-1.5 * m))      # without the crumbs the model leaves along an edge it is not sure of
    return f, float(o.iou_scores.flatten()[0])
@torch.no_grad()
def fill(im, m):
    h, w = im.shape[:2]; ph, pw = (8 - h % 8) % 8, (8 - w % 8) % 8; a = cv2.copyMakeBorder(im, 0, ph, 0, pw, cv2.BORDER_REFLECT); b = cv2.copyMakeBorder(m, 0, ph, 0, pw, cv2.BORDER_REFLECT); x = torch.from_numpy(a[..., ::-1].copy()).permute(2, 0, 1)[None].float() / 255
    return np.clip(lama(x, (torch.from_numpy(b)[None, None] > 127).float())[0].permute(1, 2, 0).numpy()[:h, :w, ::-1] * 255, 0, 255).astype(np.uint8)
@torch.no_grad()
def up4(im, t=256, o=12):
    h, w = im.shape[:2]; r = np.zeros((h * 4, w * 4, 3), np.uint8); p = cv2.copyMakeBorder(im, o, o + t, o, o + t, cv2.BORDER_REFLECT_101)
    for y in range(0, h, t):
        for x in range(0, w, t):
            q = esr(torch.from_numpy(p[y:y + t + 2 * o, x:x + t + 2 * o, ::-1].copy()).permute(2, 0, 1)[None].float() / 255)[0].permute(1, 2, 0).numpy()[4 * o:4 * o + 4 * t, 4 * o:4 * o + 4 * t, ::-1]; e = r[4 * y:4 * y + 4 * t, 4 * x:4 * x + 4 * t]; e[:] = (np.clip(q[:e.shape[0], :e.shape[1]], 0, 1) * 255 + .5).astype(np.uint8)
    return r
def seam(im, F, hole):
    """the filled picture takes the tone of the painting round the hole: what differs at the rim is carried softly into it, so that no outline of the figure stays"""
    h = (hole > 0).astype(np.uint8); ring = (cv2.dilate(h, EL(9)) - h).astype(np.float32); d = (cv2.GaussianBlur(im, (0, 0), 2).astype(np.float32) - cv2.GaussianBlur(F, (0, 0), 2)) * ring[..., None]; num, den = np.zeros_like(d), np.zeros_like(ring)
    for s, w in ((4, 1.), (12, .1), (36, .01), (100, .001)): num += w * cv2.GaussianBlur(d, (0, 0), s); den += w * cv2.GaussianBlur(ring, (0, 0), s)
    return np.where(h[..., None] > 0, np.clip(F + num / (den[..., None] + 1e-9), 0, 255), im).astype(np.uint8)
def behind(im, hole):
    S = fill(im, hole); h, wd = im.shape[:2]
    if (hole > 0).mean() > .07:      # a great hole: first the whole from far, so that sky stays sky, then sharp
        s = (wd // 3 // 8 * 8, h // 3 // 8 * 8); c = fill(cv2.resize(im, s, interpolation=cv2.INTER_AREA), (cv2.resize(hole, s, interpolation=cv2.INTER_AREA) > 0).astype(np.uint8) * 255); c = cv2.resize(up4(c), (wd, h), interpolation=cv2.INTER_AREA); z = cv2.GaussianBlur(np.clip(cv2.distanceTransform((hole > 0).astype(np.uint8), 2, 5) / 45., 0, 1).astype(np.float32), (0, 0), 5)[..., None]; S = (S * (1 - z) + c * z).astype(np.uint8)
    return seam(im, S, hole)
def patch(S, F, U, m):
    """the filled picture F laid into the sharp picture U only where the hole m (size of S) is"""
    h, w = S.shape[:2]; ys, xs = np.where(m > 0)
    if not len(ys): return U
    x0, y0, x1, y1 = max(0, xs.min() - 12), max(0, ys.min() - 12), min(w, xs.max() + 13), min(h, ys.max() + 13); big = up4(F[y0:y1, x0:x1]); kx, ky = TW / w, TH / h; X0, Y0, X1, Y1 = round(x0 * kx), round(y0 * ky), round(x1 * kx), round(y1 * ky); big = cv2.resize(big, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_AREA); a = cv2.GaussianBlur(cv2.resize(m[y0:y1, x0:x1], (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_LINEAR), (0, 0), 3.)[..., None] / 255.; U = U.copy(); q = U[Y0:Y1, X0:X1]; q[:] = (q * (1 - a) + big * a).astype(np.uint8); return U
def inside(p):
    """points that surely lie on the person"""
    h = p["head"]; b = p["box"]; hx, hy = (h[0] + h[2]) / 2, (h[1] + h[3]) / 2; n, q = p["neck"], p["hip"]; P = [[hx, hy], [hx, h[1] + .2 * (h[3] - h[1])], [(n[0] + q[0]) / 2, (n[1] + q[1]) / 2], [n[0] * .2 + q[0] * .8, n[1] * .2 + q[1] * .8]]
    for a in p["arms"]:
        if a["ok"]: P += [a["elbow"], a["hand"], [(a["elbow"][0] + a["shoulder"][0]) / 2, (a["elbow"][1] + a["shoulder"][1]) / 2]]
    return [v for v in P if b[0] < v[0] < b[2] and b[1] < v[1] < b[3]]
def hairs(M, b):
    """the thin dark lines that cross in the middle of a round glass: they belong to the glass and never slide with the view. M: the sharp painting, 1672 on its long side; b in units -> mask or None"""
    k = MW / VW; c, r = ((b[0] + b[2]) / 2 * k, (b[1] + b[3]) / 2 * k), (b[2] - b[0]) / 2 * k; g = cv2.cvtColor(M, cv2.COLOR_BGR2GRAY).astype(np.int16); o = np.zeros(g.shape, np.uint8)
    for turn in (False, True):
        q, (x, y) = (g.T, c[::-1]) if turn else (g, c); a, z = int(max(0, x - .9 * r)), int(min(q.shape[1], x + .9 * r)); e = 9; Y = np.arange(max(e, int(y - .05 * r)), min(q.shape[0] - e, int(y + .05 * r))); d = np.array([np.mean(np.minimum(q[v - e, a:z], q[v + e, a:z]) - q[v, a:z] > 14) for v in Y])
        if not len(d) or d.max() < .55: continue
        on = Y[d > .30]; (o.T if turn else o)[on.min() - 2:on.max() + 3, int(max(0, x - r)):int(x + r)] = 255
    return o if o.any() else None
def soft(m):
    """the mask with the whole ink line round the figure: half a line left behind would stand in the background"""
    return cv2.GaussianBlur(cv2.dilate(np.float32(np.clip((m - .35) / .32, 0, 1)), EL(5)), (0, 0), .8)
def one(D, n):
    im = ask.frame(cv2.imread(f"{D}/{n}.png"), (VW, VH)); e = json.load(open(f"{D}/{n}.eye.json", encoding="utf-8")); w = json.load(open(f"{D}/{n}.json", encoding="utf-8")); O = f"{D}/layers/{n}"; os.makedirs(D + "/layers", exist_ok=True); t0 = time.time(); act, why = find.check(e, w["words"], (VW, VH)); rep = dict(act=act, why=why)
    def done(): rep["cut_s"] = round(time.time() - t0, 1); rep["eye"] = e; json.dump(rep, open(O + ".json", "w"), indent=1, default=float); say(n, rep["act"], rep["why"], rep["cut_s"], "s")
    if not act: return done()
    if max(im.shape[:2]) > 1344: im = cv2.resize(im, (1344, 756) if VW > VH else (756, 1344), interpolation=cv2.INTER_AREA)
    h, wd = im.shape[:2]; U = cv2.resize(up4(im), (TW, TH), interpolation=cv2.INTER_AREA); say(n, "sharp"); M = cv2.resize(U, (MW, MH), interpolation=cv2.INTER_AREA); cv2.imwrite(O + "_x.jpg", U, [1, 95]); S, hole = im.copy(), np.zeros((h, wd), np.uint8); SU = U; P = sorted(range(len(e["people"])), key=lambda i: e["people"][i]["near"]); took = np.zeros((MH, MW), np.float32); TQ = []
    hs = hairs(M, e["deed"]["thing"]["box"]) if act == "aim" else None
    if hs is not None:
        hole = (cv2.resize(hs, (wd, h), interpolation=cv2.INTER_AREA) > 20).astype(np.uint8) * 255; S = behind(im, hole); SU = patch(S, S, U, hole); M = cv2.resize(SU, (MW, MH), interpolation=cv2.INTER_AREA); L0, L1 = [v.astype(np.float32).mean(2) for v in (SU, U)]; a = np.clip((L0 - L1) / np.maximum(L0, 20) * 1.5, 0, 1) * (cv2.resize(hs, (TW, TH), interpolation=cv2.INTER_LINEAR) / 255.); cv2.imwrite(O + "_h.png", np.dstack([U, (a * 255).astype(np.uint8)])); say(n, "the lines in the glass")
    if P and act not in find.FREE:      # in every shot one face changes: a scene in which no face could be taken safely is not ours, and is refused before anything is cut
        F0 = [find.features(U, q, TW / VW) for q in e["people"]]; w0 = e["deed"].get("who") or 0
        if not find.alive(F0) and not (act == "talk" and w0 < len(F0) and any(f["kind"] == "mouth" for f in F0[w0])): rep["act"], rep["why"] = "", "no face in this scene could be moved without breaking it"; return done()
    for q in e.get("swings") or []:      # what hangs lies before the wall: cut like a person
        if find.num(q.get("box"), 4) and find.num(q.get("top"), 2) and 24 < q["box"][3] - q["box"][1] < 420: TQ.append(q)
    e["swings"] = []
    for i in P:
        p = e["people"][i]; oth = [[(q["head"][0] + q["head"][2]) / 2, (q["head"][1] + q["head"][3]) / 2] for j, q in enumerate(e["people"]) if j != i and not (p["head"][0] < (q["head"][0] + q["head"][2]) / 2 < p["head"][2] and p["head"][1] < (q["head"][1] + q["head"][3]) / 2 < p["head"][3]) and e["people"][j]["near"] > p["near"]]
        m, iou = mask(M, p["box"], inside(p), oth); least = .03
        if p.get("low") == "edge" and p["box"][3] > VH - 16:      # what comes out again under a tray, a table or a rail belongs to him too: left behind, it would stand there when he moves
            kk, hx = MW / VW, p["hip"][0]; A_ = [z["shoulder"][0] for z in p["arms"]]; wide = max(1.1 * (max(A_) - min(A_)) if len(A_) > 1 else 0, .8 * (p["head"][2] - p["head"][0])); q = [hx, VH - 10]
            if 0 < hx < VW and m[int(q[1] * kk), int(hx * kk)] < .3:
                m2, i2 = mask(M, [hx - wide / 2, p["hip"][1] if p["hip"][1] < VH - 40 else VH - 120, hx + wide / 2, VH], [q], oth); s2 = m2 > .5; xs = np.where(s2.any(0))[0]
                if i2 > .8 and len(xs) and np.ptp(xs) < 1.15 * wide * kk and .004 * (m > .5).sum() < s2.sum() < .35 * (m > .5).sum() and (s2 & (cv2.dilate(np.uint8(m > .5), EL(41)) > 0)).sum() > .05 * s2.sum(): m, least = np.maximum(m, m2), .003; say(n, i, "the piece under what he holds")
        a = soft(m); nb, lb, st, _ = cv2.connectedComponentsWithStats((a > .4).astype(np.uint8))
        if nb > 2: big = 1 + int(st[1:, 4].argmax()); a = a * ~np.isin(lb, [j for j in range(1, nb) if j != big and st[j, 4] < least * st[big, 4]])
        k = MW / VW; on = lambda q: a[int(np.clip(q[1] * k, 0, MH - 1)), int(np.clip(q[0] * k, 0, MW - 1))] > .4; b = p["box"]; share = float(a.sum() / ((b[2] - b[0]) * (b[3] - b[1]) * k * k)); near = cv2.dilate(a, EL(25)); J = [q for z in p["arms"] if z["ok"] for q in (z["elbow"], z["wrist"], z["hand"])]; out = [q for q in J if near[int(np.clip(q[1] * k, 0, MH - 1)), int(np.clip(q[0] * k, 0, MW - 1))] < .4]; say(n, i, p["who"], "iou", round(iou, 3), "share", round(share, 2), "joints outside", len(out)); p["iou"], p["share"] = iou, share
        if iou < .72 or share < .18 or not on([(p["head"][0] + p["head"][2]) / 2, (p["head"][1] + p["head"][3]) / 2]): rep["act"], rep["why"] = "", f"person {i} could not be cut out cleanly (sureness {iou:.2f}, share {share:.2f})"; return done()
        if out and i == (e["deed"].get("who") or 0) and act.endswith("_hand"): rep["act"], rep["why"] = "", "the arm that should move does not lie where it was told"; return done()
        for z in p["arms"]: z["ok"] = z["ok"] and not any(q in out for q in (z["elbow"], z["wrist"], z["hand"]))
        cv2.imwrite(f"{O}_p{i}.png", (cv2.resize(a, (TW, TH), interpolation=cv2.INTER_CUBIC).clip(0, 1) * 255).astype(np.uint8)); F = find.features(SU, p, TW / VW); T = SU
        if F:      # the bare face: eyes, brows and mouth painted over with skin, in the head's own cut-out
            x0, y0 = min(f["x0"] for f in F), min(f["y0"] for f in F); x1, y1 = max(f["x0"] + f["a"].shape[1] for f in F), max(f["y0"] + f["a"].shape[0] for f in F); hm = np.zeros((TH, TW), np.uint8)
            for f in F: q = hm[f["y0"]:f["y0"] + f["a"].shape[0], f["x0"]:f["x0"] + f["a"].shape[1]]; q |= np.uint8(f["a"] > 12) * 255
            g = max(3, int(.03 * p["size"] * TW / VW)) | 1; hm = cv2.dilate(hm, EL(g)); pad = int(.35 * (x1 - x0)); x0, y0, x1, y1 = max(0, x0 - pad), max(0, y0 - pad), min(TW, x1 + pad), min(TH, y1 + pad); c, cm = SU[y0:y1, x0:x1], hm[y0:y1, x0:x1]; s = min(1., 420 / max(c.shape[:2])); sz = (max(64, int(c.shape[1] * s)), max(64, int(c.shape[0] * s))); f_ = fill(cv2.resize(c, sz, interpolation=cv2.INTER_AREA), (cv2.resize(cm, sz, interpolation=cv2.INTER_AREA) > 0).astype(np.uint8) * 255); f_ = cv2.resize(f_, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_CUBIC); al = cv2.GaussianBlur(cm, (0, 0), 2.)[..., None] / 255.; T = SU.copy(); T[y0:y1, x0:x1] = (c * (1 - al) + f_ * al).astype(np.uint8); p["feat"] = []
            for j, f in enumerate(F): r_ = SU[f["y0"]:f["y0"] + f["a"].shape[0], f["x0"]:f["x0"] + f["a"].shape[1]]; cv2.imwrite(f"{O}_p{i}_f{j}.png", np.dstack([r_, f["a"]])); p["feat"].append({k_: v for k_, v in f.items() if k_ != "a"})
        cv2.imwrite(f"{O}_p{i}_t.jpg", T, [1, 95]); took = np.maximum(took, a); m8 = cv2.dilate((cv2.resize(a, (wd, h), interpolation=cv2.INTER_AREA) > .12).astype(np.uint8) * 255, EL(7 if max(h, wd) > 1000 else 5)); hole = np.maximum(hole, m8); S = behind(im, hole)
        SU = patch(S, S, U, hole); M = cv2.resize(SU, (MW, MH), interpolation=cv2.INTER_AREA); say(n, "behind", i)
    if act == "glide":      # the thing that moves as one whole, and what it leaves: the ground where it stood, without its shadow
        b = e["deed"]["thing"]["box"]; cx, cy, bw, bh = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, b[2] - b[0], b[3] - b[1]; m, iou = mask(M, b, [[cx, cy], [cx - .22 * bw, cy + .1 * bh], [cx + .22 * bw, cy + .1 * bh]], []); a = soft(m); share = float(a.sum() / (bw * bh * (MW / VW) ** 2))
        if iou < .8 or share < .3 or (a * took).sum() > .01 * a.sum(): rep["act"], rep["why"] = "", f"the thing that should glide could not be cut out cleanly (sureness {iou:.2f}, share {share:.2f})"; return done()
        cv2.imwrite(f"{O}_g.png", (cv2.resize(a, (TW, TH), interpolation=cv2.INTER_CUBIC).clip(0, 1) * 255).astype(np.uint8)); took = np.maximum(took, a); q = (cv2.resize(a, (wd, h), interpolation=cv2.INTER_AREA) > .12).astype(np.uint8) * 255; s = max(3, int(.10 * bh * h / VH)); q = cv2.dilate(q, EL(11)); z = q.copy(); z[s:] = np.maximum(z[s:], q[:-s]); hole = np.maximum(hole, z); say(n, "glides")
    for j, q in enumerate(TQ[:3]):
        b = q["box"]; m, iou = mask(M, b, [[(b[0] + b[2]) / 2, b[1] + .7 * (b[3] - b[1])], [(b[0] + b[2]) / 2, b[1] + .45 * (b[3] - b[1])]], []); a = soft(m)
        if iou < .85 or (a * took).sum() > .01 * a.sum() or a.sum() < .15 * (b[2] - b[0]) * (b[3] - b[1]): continue
        cv2.imwrite(f"{O}_s{len(e['swings'])}.png", (cv2.resize(a, (TW, TH), interpolation=cv2.INTER_CUBIC).clip(0, 1) * 255).astype(np.uint8)); e["swings"].append(q); hole = np.maximum(hole, cv2.dilate((cv2.resize(a, (wd, h), interpolation=cv2.INTER_AREA) > .12).astype(np.uint8) * 255, EL(9))); say(n, "swings", q["what"])
    hole = cv2.dilate(hole, EL(13 if max(h, wd) > 1000 else 11)); S = behind(im, hole) if hole.any() else im; SU = patch(S, S, U, hole); cv2.imwrite(O + "_back.jpg", SU, [1, 95])      # the last background: the painted rim of light round a figure goes with the figure
    d = np.array(dep(Image.fromarray(im[..., ::-1]))["predicted_depth"]).squeeze(); d = (d - d.min()) / max(1e-6, d.max() - d.min()); cv2.imwrite(O + "_depth.png", cv2.resize((d * 255).astype(np.uint8), (MW // 2, MH // 2))); done()
if __name__ == "__main__":
    load()
    for n in sys.argv[2:]:
        try: one(sys.argv[1], n)
        except Exception as x: import traceback; traceback.print_exc(); json.dump(dict(act="", why="the cutting broke: " + repr(x)[:200]), open(f"{sys.argv[1]}/layers/{n}.json", "w"))
