"""THE STORY ROAD, a figure or a thing cut out of one of the film's own pictures, clean enough to lie on another of them. See docs/CURRENT/SYSTEM.md."""
# THE CUTTER is BiRefNet (Zheng and others, MIT), the light file of its own release page, run by onnxruntime in a process of its own, one a picture: what it takes of the machine's memory is given back before the
# film is joined. As it comes it asks for 6.9 GB; its twenty bending convolutions, spelled out there in gather tables, are put back as ONNX's own DeformConv (_bent): the same cut to the dot in 2.3 GB and a third of the time
# (GitHub's machine, 24 Dec 2026, 23 pictures of ours). Its file lies in our own store in Drive and is checked against the sum below on every machine (weights).
# A cut is then asked for its faults without any model (measured, check): one that is not clean is never shown, and the caller hears why.
from __future__ import annotations
import hashlib, os, subprocess, sys

WEIGHTS = {"name": "cutter_birefnet_lite_1024.onnx", "sha256": "5600024376f572a557870a5eb0afb1e5961636bef4e1e22132025467d0f03333",
           "from": "https://github.com/ZhengPeng7/BiRefNet/releases/download/v1/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx"}
MARGIN, WIDER = 0.10, 0.5       # so much of the box is seen round it, for the cutter needs the ground to know the thing; and on a side where the thing goes on
MOST_S = 240                    # one cut takes the machine about six seconds; past this it hangs
LOOK_SIDE = 640                 # the longer side at which a cut is asked for its faults
SIDES = ("left", "top", "right", "bottom")
PATCH, STRANGE = (0.00005, 0.004), 10      # a patch that is no part of the thing: so small a share of it, and so far in color from everything in it (tidied)
PART = 0.05                     # a second piece smaller than this beside the thing is no part of it: a crumb, a stranger's hand
LEAST, MORE, OTHER, BESIDE, SOFT, RIM, LOOSE, HOLES, GHOST = 0.12, 1.2, 0.35, 0.035, 0.012, 3.4, 0.06, 0.012, 0.12      # where a cut is no longer clean (check): set on 23 pictures of ours looked at one by one, 24 Dec 2026


# ------------------------------------------------------------------ the cutter, in its own process
def _bent(path):
    """The cutter's file with its bending convolutions as ONNX's own, as bytes."""
    import onnx
    from onnx import helper as H
    m = onnx.load(path); g = m.graph; of = lambda n: n.name.split("/atrous_conv/")[0] if "/atrous_conv/" in n.name else ""; new, keep = {}, ("offset_conv/Conv", "modulator_conv/Conv", "atrous_conv/Sigmoid", "atrous_conv/Constant", "atrous_conv/Mul"); size = {i.name: i.dims for i in g.initializer}; by = {}
    for n in g.node: by.setdefault(of(n), {})[n.name.rsplit("/atrous_conv/", 1)[-1]] = n
    for k, ns in by.items():
        if k: last, o = ns["Conv"], ns["offset_conv/Conv"]; side = size[last.input[1]][2]; new[last.name] = H.make_node("DeformConv", [o.input[0], last.input[1], o.output[0], *(last.input[2:] or [""]), ns["Mul"].output[0]], list(last.output), kernel_shape=[side, side], pads=list(next(a.ints for a in o.attribute if a.name == "pads")), strides=[1, 1], dilations=[1, 1], group=1, offset_group=1)
    out, past = [], set()
    for n in g.node:
        k = of(n)
        if n.name in new: past.add(k)
        if not k or k in past or n.name.endswith(keep): out.append(new.get(n.name, n))
    if len(new) != 20: raise RuntimeError(f"the cutter's file is another one: {len(new)} bending convolutions")
    for n in out:      # what the newer language asks for besides
        if n.op_type == "Split" and len(n.input) < 2: n.attribute.append(H.make_attribute("num_outputs", len(n.output)))
    del g.node[:], g.value_info[:]; g.node.extend(out); m.opset_import[0].version = 19; m.ir_version = max(m.ir_version, 9); return m.SerializeToString()

def _mask(pic, out, weights):
    """The child's whole work: how solid each dot of `pic` is, 0 to 255."""
    import cv2, numpy as np, onnxruntime as ort
    o = ort.SessionOptions(); o.enable_cpu_mem_arena = o.enable_mem_pattern = False; o.intra_op_num_threads = min(4, os.cpu_count() or 2); o.inter_op_num_threads = 1; o.log_severity_level = 3
    s = ort.InferenceSession(_bent(weights), o, providers=["CPUExecutionProvider"]); i = s.get_inputs()[0]; h, w = (int(v) for v in i.shape[2:]); g = cv2.imread(pic)
    x = (cv2.resize(g, (w, h), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32) / 255 - np.float32([0.485, 0.456, 0.406])) / np.float32([0.229, 0.224, 0.225])
    a = s.run(None, {i.name: x.transpose(2, 0, 1)[None]})[-1].astype(np.float32).squeeze()
    if a.min() < -0.01 or a.max() > 1.01: a = 1 / (1 + np.exp(-a))
    cv2.imwrite(out, (cv2.resize(a, (g.shape[1], g.shape[0]), interpolation=cv2.INTER_CUBIC).clip(0, 1) * 255 + 0.5).astype(np.uint8))

def masked(pic, out):
    """The cutter over one picture file, in a process of its own: `out` is its mask. Raises when it brings none."""
    r = subprocess.run([sys.executable, "-m", "whatifs.storymask", pic, out, weights()], capture_output=True, text=True, timeout=MOST_S, env={**os.environ, "PYTHONPATH": os.path.dirname(os.path.dirname(os.path.abspath(__file__)))})
    if r.returncode or not os.path.exists(out): raise RuntimeError(f"the cutter brought nothing: {(r.stderr or '').strip().splitlines()[-1:]}")
    return out


# ------------------------------------------------------------------ its file: our own store, checked
def _right(path):
    if not os.path.exists(path): return False
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest() == WEIGHTS["sha256"]

def _in_store(name=WEIGHTS["name"], starts=False):
    """The files of this name (the cutter's) in the pipeline's Drive folder, newest first; starts = those whose name begins with it."""
    from whatifs import core, publish as PUB
    if core.FAKE and starts: d = PUB._fake_drive(); return sorted((x for x in os.listdir(d) if x.startswith(name)), key=lambda x: -os.path.getmtime(os.path.join(d, x)))
    if core.FAKE: return [name] if os.path.exists(os.path.join(PUB._fake_drive(), name)) else []
    import requests
    home = core.S("DRIVE_FOLDER_ID"); r = requests.get("https://www.googleapis.com/drive/v3/files", headers=core.gdrive_headers(), params={"q": f"name {'contains' if starts else '='} '{name}' and trashed = false" + (f" and '{home}' in parents" if home else ""), "fields": "files(id,name)", "orderBy": "createdTime desc", "pageSize": 200 if starts else 3}, timeout=30); r.raise_for_status(); return [f["id"] for f in r.json().get("files") or [] if not starts or str(f.get("name")).startswith(name)]

def _fetched(path):
    """Once, from its makers' own release page."""
    from whatifs import core
    if core.FAKE: raise RuntimeError("fake mode: the cutter's file is not fetched")
    import requests
    with requests.get(WEIGHTS["from"], stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(path, "wb") as f:
            for c in r.iter_content(1 << 20): f.write(c)
    return path

def weights():
    """The cutter's file on this machine: from our own store; when it is not there, fetched once from the pinned address and put there. A file with another sum is never run. Raises when neither gives the right one."""
    from whatifs import core, publish as PUB
    d = os.path.join(core.WORK, "cutter"); os.makedirs(d, exist_ok=True); p = os.path.join(d, WEIGHTS["name"]); new = p + ".new"
    if _right(p): return p
    try: ids = _in_store()
    except Exception as e: core.log(f"the store was not asked for the cutter's file ({core.scrub(e)[:100]})", "WARN"); ids = None
    for i in ids or []:
        try:
            PUB.drive_download(i, new)
            if _right(new): os.replace(new, p); return p
            core.log("a cutter's file in the store has another sum: it is not used", "WARN")
        except Exception as e: core.log(f"the cutter's file did not come out of the store ({core.scrub(e)[:100]})", "WARN")
    _fetched(new)
    if not _right(new): raise RuntimeError("the cutter's file at its own address is no longer the one we know: nothing is cut")
    os.replace(new, p)
    if ids is not None and len(ids) < 3:
        try: PUB.drive_upload(p, WEIGHTS["name"])
        except Exception as e: core.log(f"the cutter's file was not put into the store ({core.scrub(e)[:100]}): it is fetched once more next time", "WARN")
    return p


# ------------------------------------------------------------------ the mask made ready
def _filled(on):
    import cv2, numpy as np
    cs, _ = cv2.findContours(on, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); full = np.zeros_like(on); cv2.drawContours(full, cs, -1, 1, -1); return full

def whole(a, box=None):
    """The mask without its crumbs, without what stands beside the box that was asked for, and its few half-seen spots inside filled: a cutter doubts an eye or a collar."""
    import cv2, numpy as np
    n, lab, st, _ = cv2.connectedComponentsWithStats(np.uint8(a > 0.5))
    if n < 2: return a
    big = st[1:, 4].max(); keep = np.zeros(n, np.uint8)
    for i in range(1, n):
        x, y, w, h, area = st[i]; keep[i] = area >= PART * big and (area == big or box is None or max(0, min(box[2], x + w) - max(box[0], x)) * max(0, min(box[3], y + h) - max(box[1], y)) > 0.7 * w * h)
    a = a * cv2.dilate(keep[lab], np.ones((9, 9), np.uint8)); full = _filled(np.uint8(a > 0.5)); r = max(3, round(max(a.shape) / 110)); core = cv2.erode(full, np.ones((2 * r + 1,) * 2, np.uint8)); spot = (core > 0) & (a > 0.04) & (a < 0.97)
    return np.where(spot & (a > 0.25), 1.0, a).astype(np.float32) if spot.sum() < SOFT * full.sum() else a

def tidied(g, a):
    """The mask without the small patches that stick out of its edge in a color found nowhere else in the thing: a child's pink shirt under a cheek, a red finger under a chin. A tiny true part of such a color (a pencil behind an ear) goes with them:
    nobody misses it, and a crumb everybody sees."""
    import cv2, numpy as np
    on = np.uint8(a > 0.35); r = max(4, round(max(a.shape) / 70)); disc = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1,) * 2); body = cv2.morphologyEx(on, cv2.MORPH_OPEN, disc(r)); inner = cv2.erode(body, disc(max(1, r // 6))) > 0
    if not inner.any(): return a
    c = cv2.cvtColor(cv2.GaussianBlur(g, (0, 0), 1.5), cv2.COLOR_BGR2LAB).astype(np.float32); own = c[inner]; own = own[:: max(1, len(own) // 1500)]; strange = lambda q: np.concatenate([np.linalg.norm(v[:, None] - own[None], axis=2).min(1) for v in np.array_split(q, len(q) // 1500 + 1)]) > STRANGE; out = np.uint8((on > 0) & (cv2.dilate(body, disc(max(2, r // 5))) == 0)); n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(out, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))); a = a.copy()
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if not PATCH[0] * on.sum() < area < PATCH[1] * on.sum(): continue
        k = 2 * r; box = np.s_[max(0, y - k):y + h + k, max(0, x - k):x + w + k]; m = lab[box] == i
        heart = cv2.erode(np.uint8(m), np.ones((3, 3), np.uint8), borderValue=0) > 0      # its rim is half the old ground's color anyway
        if heart.sum() < 10 or strange(c[box][heart]).mean() < 0.6: continue
        near = (cv2.dilate(np.uint8(m), disc(r)) > 0) & (a[box] > 0.02); all_ = np.uint8(m); all_[near] |= np.uint8(strange(c[box][near])); all_ = cv2.morphologyEx(all_, cv2.MORPH_CLOSE, disc(3)); _n, parts = cv2.connectedComponents(all_); a[box] = np.minimum(a[box], 1 - np.minimum(1, 2 * cv2.GaussianBlur(np.float32(cv2.dilate(np.uint8(np.isin(parts, np.unique(parts[m]))), disc(2))), (0, 0), 1.0)))      # with it whatever of its color lies beside it, up to the thing itself
    return a

def bare(g, a):
    """The picture without the old ground's color in the thing's rim: each half-seen dot takes the color of the nearest one that is wholly the thing's."""
    import cv2, numpy as np
    solid = cv2.erode(np.uint8(a > 0.98), np.ones((3, 3), np.uint8))
    if not solid.any(): return g
    _d, near = cv2.distanceTransformWithLabels(1 - solid, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); of = np.zeros((near.max() + 1, 3), np.float32); of[near[solid > 0]] = g[solid > 0]; c = cv2.GaussianBlur(of[near], (0, 0), 1.2); m = np.clip((1.0 - a) * 3 + 0.35, 0, 1)[:, :, None] * (solid == 0)[:, :, None]; return np.uint8(np.clip(g * (1 - m) + c * m, 0, 255))


# ------------------------------------------------------------------ is the cut clean? Asked without any model
def measured(g, a, box=None):
    """What the eye would mind in a cut, in numbers. g = the picture, a = its mask (0 to 1), box = where the thing was to be (dots of g: left, top, right, bottom)."""
    import cv2, numpy as np
    s = LOOK_SIDE / max(g.shape[:2]); g = cv2.resize(g, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); a = cv2.resize(a, (g.shape[1], g.shape[0]), interpolation=cv2.INTER_AREA); on = np.uint8(a > 0.5); area = int(on.sum())
    if area < 150: return {"share": 0.0, "open": []}
    st = cv2.connectedComponentsWithStats(on)[2]; x, y, bw, bh = cv2.boundingRect(on); l, t, r, b = (v * s for v in box) if box is not None else (x, y, x + bw, y + bh); both = max(0, min(r, x + bw) - max(l, x)) * max(0, min(b, y + bh) - max(t, y)); L, T, R = (int(max(0, v)) for v in (l, t, r))
    d = {"share": area / max(1.0, (r - l) * (b - t)), "same": both / max(1.0, (r - l) * (b - t) + bw * bh - both), "beside": float(1 - on[T:, L:R + 1].sum() / area), "loose": float(1 - np.sort(st[1:, 4])[-2:].sum() / area)}
    cs, _ = cv2.findContours(on, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); full = _filled(on); core = cv2.erode(full, np.ones((13, 13), np.uint8)) > 0
    d["soft"] = float(((a > 0.04) & (a < 0.9) & core).sum() / max(1, core.sum())); d["rim"] = float(((a > 0.1) & (a < 0.9)).sum() / max(1, sum(len(c) for c in cs)) / max(1.0, s))      # a small picture drawn larger has no more fog than before
    d["open"] = [q for q, v in zip(SIDES, (a[:, :3].max(1), a[:3].max(0), a[:, -3:].max(1), a[-3:].max(0))) if (v > 0.5).mean() > 0.01]
    c = cv2.cvtColor(g, cv2.COLOR_BGR2LAB).astype(np.float32); far = lambda p, q: float(np.median(np.linalg.norm(p[:: max(1, len(p) // 60), None] - q[None, :: max(1, len(q) // 400)], axis=2).min(1)))
    out = (cv2.dilate(full, np.ones((61, 61), np.uint8)) > 0) & (cv2.dilate(full, np.ones((5, 5), np.uint8)) == 0); hn, hl, hs, _ = cv2.connectedComponentsWithStats(np.uint8((full > 0) & (on == 0))); bad = 0
    for i in range(1, hn):      # a gap between arm and body shows the ground; a hole in a shirt shows the shirt
        m = hl == i; ring = (cv2.dilate(np.uint8(m), np.ones((9, 9), np.uint8)) > 0) & (a > 0.9)
        if hs[i, 4] >= 12 and ring.sum() > 8 and out.sum() > 50 and far(c[m], c[ring]) < far(c[m], c[out]): bad += int(hs[i, 4])
    d["holes"] = bad / area
    def pull(k): _d, z = cv2.distanceTransformWithLabels(np.uint8(~k), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); of = np.zeros((z.max() + 1, 3), np.float32); of[z[k]] = c[k]; return of[z]
    deep, off = cv2.erode(on, np.ones((23, 23), np.uint8)) > 0, cv2.dilate(on, np.ones((9, 9), np.uint8)) == 0; sure = np.uint8(a > 0.9); edge = (sure > 0) & (cv2.erode(sure, np.ones((3, 3), np.uint8)) == 0)      # the outermost dots that are drawn wholly
    if deep.sum() > 50 and off.sum() > 50 and edge.sum() > 20: i, o = pull(deep), pull(off); d["ghost"] = float((edge & (np.linalg.norm(c - o, axis=2) < 14) & (np.linalg.norm(c - i, axis=2) > 34)).sum() / edge.sum())
    return d

def check(d):
    """"" when the cut is clean, else the first thing that is wrong with it, in plain words. A side on which the thing was cut off (open) is no fault here: whoever lays it keeps that side outside the picture (storylift)."""
    v = lambda k, none=0.0: d.get(k, none)
    return next((say for bad, say in ((v("share") < LEAST, "nearly nothing of the thing was found"), (v("same", 1) < OTHER, "something else than the thing was found"), (v("beside") > BESIDE or v("share") > MORE, "something that stands beside it came with it"), (v("holes") > HOLES, "there are holes in it"),
        (v("soft") > SOFT, "one sees through it"), (v("rim") > RIM, "its edge is a fog"), (v("loose") > LOOSE, "it is in pieces"), (v("ghost") > GHOST, "the old ground hangs on its edge")) if bad), "")


# ------------------------------------------------------------------ the whole way
def cut(pic, box, out):
    """The thing in `box` (left, top, right, bottom as shares of the picture; None = the one thing the picture shows) as a picture with a see-through ground. {"file": `out`, or "" when there is no clean cut, "why": the reason then,
    "open": the sides on which it was cut off by the picture's or the crop's edge, "at": where it lay in the picture, "numbers"}. Never raises: a cut never stops a film."""
    import cv2, numpy as np
    from whatifs.core import log, scrub
    no = lambda why, d=None: {"file": "", "why": why, "open": [], "at": [0, 0, 1, 1], "numbers": d or {}}
    try:
        g = cv2.imread(pic); H, W = g.shape[:2]; l, t, r, b = box or (0, 0, 1, 1); more = dict.fromkeys(SIDES, MARGIN)
        for again in (False, True):
            x0, y0, x1, y1 = max(0, int((l - more["left"] * (r - l)) * W)), max(0, int((t - more["top"] * (b - t)) * H)), min(W, int((r + more["right"] * (r - l)) * W + 1)), min(H, int((b + more["bottom"] * (b - t)) * H + 1)); c = g[y0:y1, x0:x1]; crop, mask = out[:-4] + "_crop.png", out[:-4] + "_mask.png"
            if os.path.exists(mask): os.remove(mask)
            cv2.imwrite(crop, c); masked(crop, mask); at = (l * W - x0, t * H - y0, r * W - x0, b * H - y0) if box else None
            a = tidied(c, whole(cv2.imread(mask, 0).astype(np.float32) / 255, at)); d = measured(c, a, at); past = [s for s, end in zip(SIDES, (x0 == 0, y0 == 0, x1 == W, y1 == H)) if s in d["open"] and not end]
            if again or not past: break
            for s in past: more[s] = WIDER      # it goes on there: once more, with more of the picture
        if why := check(d): return no(why, d)
        x, y, w, h = cv2.boundingRect(np.uint8(a > 0.02)); im = np.dstack([bare(c, a), np.uint8(a * 255 + 0.5)])[y:y + h, x:x + w]; cv2.imwrite(out, im)
        return {"file": out, "why": "", "open": d["open"], "at": [(x0 + x) / W, (y0 + y) / H, (x0 + x + w) / W, (y0 + y + h) / H], "numbers": d}
    except Exception as e: log(f"a thing could not be cut out ({type(e).__name__}: {scrub(e)[:160]})", "WARN"); return no("the cutter could not work")


if __name__ == "__main__": _mask(*sys.argv[1:4])
