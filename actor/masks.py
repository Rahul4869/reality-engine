"""People's masks (SAM 2.1, Apache-2.0) and a first filling of the holes (big-lama, Apache-2.0). python actor/masks.py PRIVATE OUT"""
import sys, os, json, time, numpy as np, torch, cv2
P, O = sys.argv[1], sys.argv[2]; os.makedirs(O, exist_ok=True); torch.set_grad_enabled(False)
from transformers import Sam2Model, Sam2Processor
from PIL import Image
t = time.time(); pr = Sam2Processor.from_pretrained("facebook/sam2.1-hiera-large"); m = Sam2Model.from_pretrained("facebook/sam2.1-hiera-large").eval(); print("sam in", time.time() - t)
la = torch.jit.load("big-lama.pt", map_location="cpu").eval()
def lama(im, h, s):
    H, W = im.shape[:2]; w2, h2 = int(W * s) // 8 * 8, int(H * s) // 8 * 8
    a = cv2.resize(im, (w2, h2), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC); b = (cv2.resize(h, (w2, h2)) > 60).astype("f4")
    r = la(torch.from_numpy(a.transpose(2, 0, 1)[None].astype("f4") / 255), torch.from_numpy(b[None, None]))[0].permute(1, 2, 0).numpy()
    return cv2.resize(np.clip(r * 255, 0, 255).astype("u1"), (W, H), interpolation=cv2.INTER_CUBIC)
for n, B in json.load(open(P + "/boxes.json")).items():
    im = Image.open(f"{P}/{n}.png").convert("RGB"); t = time.time(); q = pr(images=im, input_boxes=[B], return_tensors="pt")
    k = pr.post_process_masks(m(**q, multimask_output=False).pred_masks, q["original_sizes"])[0].numpy(); k = k.reshape(len(B), *k.shape[-2:]); A = np.array(im)[:, :, ::-1]; u = np.zeros(A.shape[:2], "u1")
    for i, x in enumerate(k): x = (x > 0).astype("u1") * 255; cv2.imwrite(f"{O}/{n}_m{i}.png", x); u |= x
    h = cv2.dilate(u, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (33, 33))); t2 = time.time()
    for s in (0.5, 0.25, 1.0): f = lama(A, h, s); K = cv2.GaussianBlur(h, (9, 9), 0)[..., None] / 255.; cv2.imwrite(f"{O}/{n}_lama{int(s*100)}.jpg", (A * (1 - K) + f * K).astype("u1"), [1, 92])
    print(n, "masks", round(t2 - t, 1), "fill", round(time.time() - t2, 1))
