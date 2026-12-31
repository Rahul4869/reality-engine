"""People's masks (SAM 2.1, Apache-2.0). python actor/masks.py PRIVATE OUT"""
import sys, os, json, time, numpy as np, torch, cv2
P, O = sys.argv[1], sys.argv[2]; os.makedirs(O, exist_ok=True); torch.set_grad_enabled(False)
from transformers import Sam2Model, Sam2Processor
from PIL import Image
t = time.time(); pr = Sam2Processor.from_pretrained("facebook/sam2.1-hiera-large"); m = Sam2Model.from_pretrained("facebook/sam2.1-hiera-large").eval(); print("sam in", time.time() - t)
for n, B in json.load(open(P + "/boxes.json")).items():
    im = Image.open(f"{P}/{n}.png").convert("RGB"); t = time.time(); q = pr(images=im, input_boxes=[B], return_tensors="pt")
    k = pr.post_process_masks(m(**q, multimask_output=False).pred_masks, q["original_sizes"])[0].numpy(); k = k.reshape(len(B), *k.shape[-2:]); A = np.array(im)[:, :, ::-1]; u = np.zeros(A.shape[:2], "u1")
    for i, x in enumerate(k): x = (x > 0).astype("u1") * 255; cv2.imwrite(f"{O}/{n}_m{i}.png", x); u |= x
    print(n, "masks", round(time.time() - t, 1), "s")
