"""Road 3, step 2 online: the empty place (LaMa), the bending of one place into the other (RAFT), limbs cut with points from the found joints."""
import os, json, time, glob, sys, urllib.request, traceback
import numpy as np, cv2, torch
from PIL import Image
torch.set_num_threads(4); OUT = "out/two"; os.makedirs(OUT, exist_ok=True); T = {}; t0 = time.time()
def tick(n):
    global t0; T[n] = round(time.time()-t0, 1); print(n, T[n], flush=True); t0 = time.time()
pic = lambda n: Image.open("private/pics/%s.png" % n).convert("RGB")
part = sys.argv[1]
if part == "lama":
    urllib.request.urlretrieve("https://github.com/enesmsahin/simple-lama-inpainting/releases/download/v0.1.0/big-lama.pt", "/tmp/big-lama.pt")
    lama = torch.jit.load("/tmp/big-lama.pt", map_location="cpu").eval(); tick("load_lama"); P = {}
    for f in sorted(glob.glob("private/un/*.png")):
        n = os.path.basename(f)[:-4]; M = cv2.imread(f, 0); a = np.array(pic(n)); H, W = M.shape; ph, pw = -H % 8, -W % 8
        X = np.pad(a, ((0, ph), (0, pw), (0, 0)), mode="symmetric"); Q = np.pad(M, ((0, ph), (0, pw)), mode="symmetric"); x = torch.from_numpy(X).permute(2, 0, 1)[None].float()/255; q = (torch.from_numpy(Q)[None, None] > 127).float()
        with torch.inference_mode(): y = lama(x, q)[0].permute(1, 2, 0).numpy()
        P[n] = np.clip(y*255, 0, 255).astype(np.uint8)[:H, :W]; cv2.imwrite("%s/plate_%s.png" % (OUT, n), P[n][..., ::-1]); tick("lama_"+n)
    from torchvision.models.optical_flow import raft_large, Raft_Large_Weights
    r = raft_large(weights=Raft_Large_Weights.C_T_SKHT_V2).eval(); tick("load_raft")
    for a, b in (("33", "33p"), ("33p", "33"), ("47", "47p")):
        for s in (1., .5, .25):
            try:
                f = lambda im: torch.from_numpy(cv2.resize(im, (int(1672*s)//8*8, int(941*s)//8*8), interpolation=cv2.INTER_AREA)).permute(2, 0, 1)[None].float()/127.5-1
                with torch.inference_mode(): o = r(f(P[a]), f(P[b]), num_flow_updates=24)[-1][0].numpy()
                np.save("%s/flow_%s_%s_%d.npy" % (OUT, a, b, int(s*100)), o.astype(np.float16)); tick("raft_%s_%s_%s" % (a, b, s))
            except Exception as e: print("raft", s, repr(e)[:200])
else:
    from transformers import AutoProcessor, AutoModelForZeroShotObjectDetection, Sam2Processor, Sam2Model, VitPoseForPoseEstimation
    D = json.load(open("private/found.json")); CAST = {"43p": 3}
    gp = AutoProcessor.from_pretrained("IDEA-Research/grounding-dino-tiny"); gm = AutoModelForZeroShotObjectDetection.from_pretrained("IDEA-Research/grounding-dino-tiny").eval()
    pp = AutoProcessor.from_pretrained("usyd-community/vitpose-plus-large"); pm = VitPoseForPoseEstimation.from_pretrained("usyd-community/vitpose-plus-large").eval(); tick("load")
    def iou(a, b):
        w, h = min(a[2], b[2])-max(a[0], b[0]), min(a[3], b[3])-max(a[1], b[1]); return 0 if w <= 0 or h <= 0 else w*h/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-w*h)
    for n, c in CAST.items():      # the scene's order says how many act: the finder is asked again until it has them
        im = pic(n)
        for q in ("a cartoon person. a cartoon character.", "a cartoon girl. a cartoon child.", "a person."):
            i = gp(images=im, text=q, return_tensors="pt")
            with torch.no_grad(): o = gm(**i)
            r = gp.post_process_grounded_object_detection(o, i.input_ids, threshold=.12, text_threshold=.1, target_sizes=[im.size[::-1]])[0]
            for b, s in sorted(zip(r["boxes"].tolist(), r["scores"].tolist()), key=lambda z: -z[1]):
                if len(D[n]["people"]) < c and (b[3]-b[1]) > 200 and (b[2]-b[0]) < 700 and all(iou(b, d["b"]) < .3 for d in D[n]["people"]): D[n]["people"].append(dict(b=b, s=s, l=q)); print(n, "found", b, s, flush=True)
        B = [d["b"] for d in D[n]["people"]]; bx = np.array([[b[0], b[1], b[2]-b[0], b[3]-b[1]] for b in B], np.float32); i = pp(im, boxes=[bx], return_tensors="pt")
        with torch.no_grad(): o = pm(**i, dataset_index=torch.zeros(len(B), dtype=torch.long))
        for d, q in zip(D[n]["people"], pp.post_process_pose_estimation(o, boxes=[bx])[0]):
            k = np.zeros((17, 3)); lab = q["labels"].numpy(); k[lab, :2] = q["keypoints"].numpy(); k[lab, 2] = q["scores"].numpy(); d["k"] = k.round(3).tolist()
    # the same find for the girl turned the other way round and for whole-body points of hands and feet
    json.dump(D, open(OUT+"/found.json", "w")); tick("people"); del gm, pm
    sp = Sam2Processor.from_pretrained("facebook/sam2.1-hiera-large"); sm = Sam2Model.from_pretrained("facebook/sam2.1-hiera-large").eval(); tick("load_sam")
    LIMB = dict(armL=(5, 7, 9), armR=(6, 8, 10), legL=(11, 13, 15), legR=(12, 14, 16))
    for n in D:
        im = pic(n); i0 = sp(images=im, return_tensors="pt")
        with torch.no_grad(): E = sm.get_image_embeddings(i0["pixel_values"])
        def ask(**k):
            i = sp(images=im, return_tensors="pt", **k)
            with torch.no_grad(): o = sm(image_embeddings=E, multimask_output="input_points" in k and "input_boxes" not in k, **{a: i[a] for a in ("input_boxes", "input_points", "input_labels") if a in i})
            return sp.post_process_masks(o.pred_masks, i["original_sizes"], binarize=False)[0].numpy()[0], o.iou_scores[0].numpy().ravel()
        sv = lambda t, m: cv2.imwrite("%s/%s_%s.png" % (OUT, n, t), (np.clip(m*18+128, 0, 255)).astype(np.uint8))
        for j, d in enumerate(D[n]["people"]):
            m, _ = ask(input_boxes=[[d["b"]]]); sv("p%d" % j, m[0]); k = np.array(d["k"]); bone = {}
            for l, (a, b, c) in LIMB.items(): bone[l] = [(k[a, :2]*(1-t)+k[b, :2]*t) for t in (.45, .8)]+[(k[b, :2]*(1-t)+k[c, :2]*t) for t in (.2, .55, .9)]
            mid = lambda a, b: (k[a, :2]+k[b, :2])/2
            sh, hp = mid(5, 6), mid(11, 12); bone["torso"] = [sh*(1-t)+hp*t for t in (.15, .5, .85)]; bone["head"] = [k[:5, :2].mean(0)]
            for l in list(LIMB)+["torso"]:
                pos = bone[l]; neg = [p for q in bone if q != l for p in (bone[q][1:4] if q != "head" else bone[q]) if min(np.hypot(*(p-z)) for z in pos) > 28]
                pts = [[float(v) for v in p] for p in pos+neg]; m, s = ask(input_points=[[pts]], input_labels=[[[1]*len(pos)+[0]*len(neg)]]); g = int(np.argmax(s)); sv("p%d_%s" % (j, l), m[g]); sv("p%d_%s_b" % (j, l), m[(g+1) % 3])
        tick("sam_"+n)
json.dump(T, open(OUT+"/times_%s.json" % part, "w"))
