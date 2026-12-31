"""Road 3, step 1 online: find people, joints, parts and masks without a hand; make the empty place."""
import os, json, time, glob, sys, urllib.request
import numpy as np, cv2, torch
from PIL import Image
torch.set_num_threads(4)
from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection, Sam2Processor, Sam2Model, VitPoseForPoseEstimation, pipeline
OUT = "out/cut"; os.makedirs(OUT, exist_ok=True)
T = {}; t0 = time.time()
def tick(n):
    global t0; T[n] = round(time.time() - t0, 1); print(n, T[n], flush=True); t0 = time.time()
pics = {os.path.splitext(os.path.basename(p))[0]: Image.open(p).convert("RGB") for p in sorted(glob.glob("private/pics/*.png"))}
gp = AutoProcessor.from_pretrained("IDEA-Research/grounding-dino-tiny"); gm = AutoModelForZeroShotObjectDetection.from_pretrained("IDEA-Research/grounding-dino-tiny").eval()
tick("load_dino")
def dino(im, text, th=0.25):
    i = gp(images=im, text=text, return_tensors="pt")
    with torch.no_grad(): o = gm(**i)
    r = gp.post_process_grounded_object_detection(o, i.input_ids, threshold=th, text_threshold=0.2, target_sizes=[im.size[::-1]])[0]
    lab = r.get("text_labels", r["labels"])
    return [dict(b=[round(float(v), 1) for v in b], s=round(float(s), 3), l=str(l)) for b, s, l in zip(r["boxes"], r["scores"], lab)]
def nms(L, t=0.6):
    L = sorted(L, key=lambda d: -d["s"]); K = []
    for d in L:
        a = d["b"]
        for k in K:
            b = k["b"]; iw = min(a[2], b[2]) - max(a[0], b[0]); ih = min(a[3], b[3]) - max(a[1], b[1])
            if iw > 0 and ih > 0 and iw * ih / ((a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - iw*ih) > t: break
        else: K.append(d)
    return K
D = {}
for n, im in pics.items():
    ppl = nms(dino(im, "a cartoon person. a cartoon character.", 0.3), 0.5)
    parts = []
    for q in ("head. face. hair.", "hand. fist.", "shoe. foot.", "crown.", "hood. jacket.", "sweater. robe. trousers.", "braid. ponytail.", "candle.", "seagull. bird.", "arm. sleeve. leg."):
        parts += nms(dino(im, q, 0.22), 0.7)
    D[n] = dict(people=ppl, parts=parts); print(n, len(ppl), len(parts), flush=True)
tick("dino"); del gm
pp = AutoProcessor.from_pretrained("usyd-community/vitpose-plus-large"); pm = VitPoseForPoseEstimation.from_pretrained("usyd-community/vitpose-plus-large").eval()
tick("load_pose")
for n, im in pics.items():
    B = [d["b"] for d in D[n]["people"]]
    if not B: continue
    bx = np.array([[b[0], b[1], b[2]-b[0], b[3]-b[1]] for b in B], np.float32)
    i = pp(im, boxes=[bx], return_tensors="pt")
    with torch.no_grad(): o = pm(**i, dataset_index=torch.zeros(len(B), dtype=torch.long))
    r = pp.post_process_pose_estimation(o, boxes=[bx])[0]
    for d, q in zip(D[n]["people"], r):
        k = np.zeros((17, 3)); lab = q["labels"].numpy() if "labels" in q else np.arange(17)
        k[lab, :2] = q["keypoints"].numpy(); k[lab, 2] = q["scores"].numpy(); d["k"] = k.round(3).tolist()
tick("pose"); del pm
sp = Sam2Processor.from_pretrained("facebook/sam2.1-hiera-large"); sm = Sam2Model.from_pretrained("facebook/sam2.1-hiera-large").eval()
tick("load_sam")
EMB = {}
def sam(n, im, **k):
    """boxes: list; points: list of point lists; labels"""
    i = sp(images=im, return_tensors="pt", **k)
    with torch.no_grad():
        if n not in EMB: EMB.clear(); EMB[n] = sm.get_image_embeddings(i["pixel_values"])
        kw = {a: i[a] for a in ("input_boxes", "input_points", "input_labels") if a in i}
        o = sm(image_embeddings=EMB[n], multimask_output=("input_points" in kw), **kw)
    m = sp.post_process_masks(o.pred_masks, i["original_sizes"], binarize=False)[0]
    return m.numpy(), o.iou_scores[0].numpy()
def save(n, tag, m): cv2.imwrite("%s/%s_%s.png" % (OUT, n, tag), (np.clip(1/(1+np.exp(-m)), 0, 1)*255).astype(np.uint8))
SK = [(5, 7), (7, 9), (6, 8), (8, 10), (11, 13), (13, 15), (12, 14), (14, 16)]
for n, im in pics.items():
    U = np.zeros((im.height, im.width), np.uint8)
    for j, d in enumerate(D[n]["people"]):
        m, s = sam(n, im, input_boxes=[[d["b"]]]); save(n, "p%d" % j, m[0, 0]); U |= (m[0, 0] > 0).astype(np.uint8)
        k = np.array(d.get("k", np.zeros((17, 3))))
        for a, b in SK:
            if min(k[a, 2], k[b, 2]) < 0.2: continue
            pts = [[float(k[a, 0]*(1-t) + k[b, 0]*t), float(k[a, 1]*(1-t) + k[b, 1]*t)] for t in (0.35, 0.55, 0.75)]
            m, s = sam(n, im, input_points=[[pts]], input_labels=[[[1, 1, 1]]])
            for q in range(3): save(n, "p%d_l%d_%d_m%d" % (j, a, b, q), m[0, q])
    for j, d in enumerate(D[n]["parts"]):
        m, s = sam(n, im, input_boxes=[[d["b"]]]); save(n, "q%d" % j, m[0, 0])
        if "gull" in d["l"] or "bird" in d["l"]: U |= (m[0, 0] > 0).astype(np.uint8)
    cv2.imwrite("%s/%s_union.png" % (OUT, n), U*255)
tick("sam_boxes")
gen = pipeline("mask-generation", model=sm, image_processor=sp.image_processor, device="cpu")
for n, im in pics.items():
    try:
        o = gen(im, points_per_batch=64, points_per_side=40, pred_iou_thresh=0.7, stability_score_thresh=0.85)
        M = o["masks"]; M = sorted([np.array(m, bool) for m in M], key=lambda m: -m.sum()); L = np.zeros((len(M), im.height, im.width), bool)
        for q, m in enumerate(M): L[q] = m
        np.savez_compressed("%s/%s_all.npz" % (OUT, n), m=np.packbits(L, axis=2), shape=L.shape)
        print(n, "all masks", len(M), flush=True)
    except Exception as e: print("gen", n, repr(e)[:300], flush=True)
tick("sam_all"); del sm, gen; EMB.clear()
json.dump(D, open(OUT + "/found.json", "w"))
u = "https://github.com/enesmsahin/simple-lama-inpainting/releases/download/v0.1.0/big-lama.pt"; urllib.request.urlretrieve(u, "/tmp/big-lama.pt")
lama = torch.jit.load("/tmp/big-lama.pt", map_location="cpu").eval(); tick("load_lama")
for n, im in pics.items():
    U = cv2.imread("%s/%s_union.png" % (OUT, n), 0); a = np.array(im)
    M = cv2.dilate(U, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (37, 37)))
    H, W = M.shape; ph, pw = -H % 8, -W % 8
    A = np.pad(a, ((0, ph), (0, pw), (0, 0)), mode="symmetric"); Q = np.pad(M, ((0, ph), (0, pw)), mode="symmetric")
    x = torch.from_numpy(A).permute(2, 0, 1)[None].float()/255; q = (torch.from_numpy(Q)[None, None] > 127).float()
    with torch.inference_mode(): y = lama(x, q)[0].permute(1, 2, 0).numpy()
    y = np.clip(y*255, 0, 255).astype(np.uint8)[:H, :W]; cv2.imwrite("%s/%s_plate.png" % (OUT, n), y[..., ::-1])
tick("lama"); json.dump(T, open(OUT + "/times.json", "w"))
