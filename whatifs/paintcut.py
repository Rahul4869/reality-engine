"""UPRIGHT SHORTS FROM A PAINTED FILM: the wide painted shots recomposed at 1080 x 1920 by code, never cropped. See docs/CURRENT/SYSTEM.md."""
# upright(plans, shots, fields, first, last): plans/shots are a painted film's (script["painted"], a plan may be a list of cuts),
# fields is {name: {"pic", points}}, first/last are shot indices, last excluded. The return is new paintshot plans at 1080x1920, 30 fps.
from __future__ import annotations
import copy, os, re, subprocess

from whatifs import paintplan as _PP
from whatifs import paintshot as PS
from whatifs.core import S

W, H, FPS = 1080, 1920, 30
TOP_S, LOW_S, SIDE_S = 220, 380, 90                    # rows/columns the story needs nothing in (the apps' own words stand there)
# who matters stays whole inside: 6 of 100 free at both sides, nothing under 80 of 100 of the height nor in the right 12 of 100 (the apps' buttons)
KEEP_L, KEEP_R, KEEP_FOOT = round(.06 * W), round(.88 * W), round(.80 * H)
FOOT = 1490                                             # where a whole figure's feet are laid: the slow push takes them no lower than KEEP_FOOT
SAFE_X, SAFE_Y = (SIDE_S, KEEP_R), (TOP_S, H - LOW_S)
MIGHTY = re.compile(r"\b(giant|giantess|titan|colossus|god|goddess|dragon|monster|kraken|leviathan)\b", re.I)
_DRY = False                                            # counting only: no picture is made finer
MID_X = (W // 3, 2 * W // 3)
FACE_Y = (0.22, 0.45)
WHOLE = (0.60, 0.80)
SPEAK_W = 0.40
ENLARGE_MAX = 1.6
_INFO = {}


def on():
    """The painted switch (cell PAINTED_ON): while FALSE the caller stays on the stage road and nothing here is taken."""
    return bool(S("PAINTED_ON", bool))


def _clamp(v, lo, hi): return max(lo, min(hi, v))


def _num(v, default=None):
    try: return float(v)
    except (TypeError, ValueError): return default


def _pt(v):
    if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
        return [float(v[0]), float(v[1])]
    return None


def _resolve(pic, folder=None):
    """A field picture's real file: as given, else in folder, else in folder/painted. "" stays ""."""
    pic = str(pic or "")
    if not pic: return ""
    if os.path.exists(pic): return pic
    for base in ([folder] if folder else []) + ([os.path.join(folder, "painted")] if folder else []):
        for cand in (os.path.join(base, pic), os.path.join(base, os.path.basename(pic))):
            if os.path.exists(cand): return cand
    return os.path.join(folder, pic) if folder and not os.path.isabs(pic) else pic


def _info(path, ground=None):
    """(width, height, alpha box, head width in the top strip) of a picture, cached; a missing picture reads as a plain 800 square."""
    path = str(path or "")
    try: key = (os.path.abspath(path), os.path.getmtime(path), ground)
    except OSError: key = (path, 0, ground)
    if key in _INFO: return _INFO[key]
    out = {"w": 800, "h": 800, "bbox": (0, 0, 800, 800), "head_w": 320}
    try:
        import numpy as np
        from PIL import Image
        with Image.open(path) as im:
            im.load(); w, h = im.size; arr = np.array(im.convert("RGBA"))
        out.update(w=w, h=h)
        a = arr[:, :, 3]
        if a.min() < 250:
            mask = a > 96
        elif ground in ("green", "magenta"):
            r, g, b = (arr[:, :, i].astype(float) for i in range(3))
            over = (np.minimum(r, b) - g) if ground == "magenta" else (g - np.maximum(r, b))
            mask = over <= 28
        else:
            mask = np.ones((h, w), bool)
        ys, xs = np.where(mask)
        if len(xs):
            x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
            out["bbox"] = (x0, y0, x1, y1)
            strip = mask[y0:y0 + max(1, int(.35 * (y1 - y0)))]
            widths = []
            for row in strip:
                hit = np.where(row)[0]
                if len(hit): widths.append(int(hit.max()) - int(hit.min()) + 1)
            if widths: out["head_w"] = max(widths)
    except Exception:
        pass
    _INFO[key] = out; return out


def _field(fields, name):
    """One field's file and points, from whichever shape was kept: {"pic", "points": {...}} or the points beside the pic."""
    raw = (fields or {}).get(name) if name else None
    if isinstance(raw, str): raw = {"pic": raw}
    if not isinstance(raw, dict): raw = {}
    out = {}
    if isinstance(raw.get("points"), dict): out.update(raw["points"])
    for k, v in raw.items():
        if k not in ("points",): out[k] = v
    out["pic"] = str(raw.get("pic") or raw.get("file") or raw.get("path") or "")
    return out


def _avg_pt(v):
    p = _pt(v)
    if p: return p
    if isinstance(v, (list, tuple)) and v and all(_pt(x) for x in v):
        return [sum(x[0] for x in v) / len(v), sum(x[1] for x in v) / len(v)]
    return None


def _eyes(pts):
    """Eye middle points (shares of the picture) from the measured points, in either shape they are kept."""
    out = []
    eyes = (pts or {}).get("eyes")
    def lid(v):
        if isinstance(v, dict):
            for k in ("upper", "lower", "up", "low", "top", "bottom"):
                p = _avg_pt(v.get(k))
                if p: out.append(p)
        else:
            p = _avg_pt(v)
            if p: out.append(p)
    if isinstance(eyes, dict):
        for v in eyes.values(): lid(v)
    elif isinstance(eyes, list):
        for e in eyes:
            if isinstance(e, dict) and any(k in e for k in ("up", "low", "upper", "lower")): lid(e)
            else:
                p = _avg_pt(e)
                if p: out.append(p)
    return out


def _mouth_c(pts):
    m = (pts or {}).get("mouth")
    if isinstance(m, dict) and all(k in m for k in ("x0", "y0", "x1", "y1")):
        return [(float(m["x0"]) + float(m["x1"])) / 2, (float(m["y0"]) + float(m["y1"])) / 2]
    return _avg_pt(m)


def _speaker(shot):
    for k in ("words", "who", "speaker", "says"):
        v = shot.get(k) if isinstance(shot, dict) else None
        if isinstance(v, str) and v.strip() and len(v.split()) <= 3: return v.strip().lower()
        if isinstance(v, list) and v and isinstance(v[0], str) and len(v[0].split()) <= 3: return v[0].strip().lower()
    lines = shot.get("lines") if isinstance(shot, dict) else None
    if isinstance(lines, list):
        for ln in lines:
            if isinstance(ln, dict):
                for k in ("who", "speaker"):
                    if isinstance(ln.get(k), str) and ln[k].strip(): return ln[k].strip().lower()
    return ""


def _shot_secs(shot):
    for k in ("seconds", "secs", "sec"):
        v = _num((shot or {}).get(k)) if isinstance(shot, dict) else None
        if v and v > 0: return v
    return 3.0


def slice_for_window(shots, t0, t1):
    """(first, last) shot indices whose [start, start+seconds) meets [t0, t1); the shot at/after t0 when none meets it ((0, 0) for no shots)."""
    shots = [s for s in (shots or []) if isinstance(s, dict)]
    if not shots: return (0, 0)
    t = 0.0; spans = []
    for s in shots:
        start = _num(s.get("start"), None)
        if start is None: start = _num(s.get("t0"), t)
        spans.append((start, start + _shot_secs(s))); t = spans[-1][1]
    hit = [i for i, (a, b) in enumerate(spans) if b > t0 and a < t1]
    if hit: return (hit[0], hit[-1] + 1)
    nxt = next((i for i, (a, _b) in enumerate(spans) if a >= t0), len(spans) - 1)
    return (nxt, nxt + 1)


# ------------------------------------------------------------------ the strongest part of a place
def strongest(pic):
    """The strongest part of a place picture as shares (x, y): where its detail and colour pile up, blurred wide so a lit disc reads at its middle."""
    try:
        import numpy as np
        from PIL import Image
        with Image.open(pic) as im:
            im.load(); small = im.convert("RGB"); small.thumbnail((320, 320)); arr = np.array(small).astype(float)
        gray = arr.mean(axis=2)
        gx = np.gradient(gray, axis=1); gy = np.gradient(gray, axis=0)
        sal = np.hypot(gx, gy) + 0.6 * arr.std(axis=2)
        if float(sal.max()) <= 0: return (.5, .5)
        import cv2
        b = cv2.GaussianBlur(sal.astype("float32"), (0, 0), max(2.0, min(arr.shape) / 14))
        y, x = np.unravel_index(int(np.argmax(b)), b.shape)
        return (round((x + .5) / arr.shape[1], 4), round((y + .5) / arr.shape[0], 4))
    except Exception:
        return (.5, .5)


def _enlarge(path, factor):
    """A picture made finer by the enlarger's way (storylarge where it runs, else a Lanczos sizing), by at most the factor asked; its own shape kept."""
    if _DRY or factor <= 1.001 or not path or not os.path.exists(path): return path
    folder, name = os.path.dirname(os.path.abspath(path)), os.path.basename(path)
    stem, ext = os.path.splitext(name)
    out = os.path.join(folder, f"{stem}.up{round(factor * 100)}{ext or '.png'}")
    try:
        import cv2
        im0 = cv2.imread(path)
        if im0 is None: return path
        h, w = im0.shape[:2]; size = (max(1, round(w * factor)), max(1, round(h * factor)))
        with __import__("PIL.Image", fromlist=["Image"]).open(out) as have:
            if have.size == size: return out
    except Exception:
        pass
    try:
        from whatifs import storylarge as LG
        if LG.on():
            big = out + ".src.png"; LG.larger(path, big)
            # the enlarger gives four times; size that file down to the factor asked, its part of the drawn picture laid back by storylarge itself
            from PIL import Image as _Im
            with _Im.open(big) as b:
                b.resize(size, _Im.LANCZOS).save(out)
            os.remove(big); return out
    except Exception:
        pass
    try:
        import cv2
        im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if im is None: return path
        h, w = im.shape[:2]; size = (max(1, round(w * factor)), max(1, round(h * factor)))
        interp = getattr(cv2, "INTER_LANCZOS4", cv2.INTER_CUBIC)
        if not cv2.imwrite(out, cv2.resize(im, size, interpolation=interp)): return path
        return out
    except Exception:
        return path


def _needed(w, h): return max(W / max(1, w), H / max(1, h))


def _choose_place(pic, field_name, fields, folder):
    """The place picture to fill the upright frame: enlarged to the frame's height by at most ENLARGE_MAX, else the place's closer field."""
    pic = _resolve(pic, folder)
    if not pic or not os.path.exists(pic): return pic
    inf = _info(pic); need = _needed(inf["w"], inf["h"])
    if need <= ENLARGE_MAX:
        return _enlarge(pic, need) if need > 1.001 else pic
    if _field(fields, field_name).get("moment"): return _enlarge(pic, ENLARGE_MAX)      # another field of a moment sheet is another moment
    stem = str(field_name or "").rsplit("_", 1)[0]
    pref = ("close", "near", "below", "front", "as")
    cands = []
    for name, raw in (fields or {}).items():
        if name == field_name or not stem or str(name).rsplit("_", 1)[0] != stem: continue
        cand = _resolve(_field(fields, name).get("pic", ""), folder)
        if not cand or not os.path.exists(cand): continue
        ci = _info(cand); cn = _needed(ci["w"], ci["h"])
        if cn > .93 * need: continue      # another view of the place only for a real gain: three points finer, a place seen from above became the same place seen from below (30 Dec 2026)
        suf = str(name).rsplit("_", 1)[-1]
        cands.append((round(cn, 4), pref.index(suf) if suf in pref else len(pref), str(name), cand, cn))
    if cands:
        cands.sort(); cand, cn = cands[0][3], cands[0][4]
        return _enlarge(cand, min(cn, ENLARGE_MAX)) if cn > 1.001 else cand
    return _enlarge(pic, ENLARGE_MAX)


# ------------------------------------------------------------------ reading a plan with its shot
def _descs(P, shot, fields, folder):
    """Each plan layer with its shot layer (in order), its field, its picture's box and its eye points; missing pieces stay missing."""
    shot = shot if isinstance(shot, dict) else {}
    slayers = [x for x in (shot.get("layers") or []) if isinstance(x, dict)] if isinstance(shot.get("layers"), list) else []
    by_pic = {}
    for name in sorted(fields or {}):
        pic = _field(fields, name).get("pic", "")
        if pic: by_pic.setdefault(os.path.basename(pic), name)
    speaker = _speaker(shot)
    def name_of(field_name, pic):
        return field_name or by_pic.get(os.path.basename(str(pic or "")), "")
    out, si, used = [], 0, set()
    for L in P.get("layers") or []:
        if not isinstance(L, dict): continue
        sl, found = None, None
        mine = name_of("", L.get("pic", "")) if "pic" in L and "force" not in L else ""      # its own field or piece first: what crosses a face stands behind it in the plan (29 Dec 2026)
        found = next((j for j, c in enumerate(slayers) if j not in used and (mine and mine in [c.get(k) for k in ("place", "alive", "face", "thing")] or "piece" in L and c.get("piece") == L.get("piece"))), None)
        for j in range(si, len(slayers)) if found is None else ():
            cand = slayers[j]
            ok = j not in used and (("piece" in L and "piece" in cand) or ("poses" in L and "poses" in cand) or ("change" in L and "change" in cand) or
                  ("force" in L and "force" in cand) or
                  ("pic" in L and any(k in cand for k in ("place", "alive", "face", "thing"))))
            if ok: found = j; break
        if found is not None: sl = slayers[found]; used.add(found); si = max(si, found + 1)
        if "split" in L:
            out.append({"plan": L, "shot": None, "kind": "split", "name": "", "pic": "", "info": None, "speaks": False, "whole": False})
            continue
        if "piece" in L:
            out.append({"plan": L, "shot": sl, "kind": "piece", "name": str(L.get("piece") or ""),
                        "pic": "", "info": None, "speaks": False, "whole": False})
            continue
        if "force" in L:
            nm = str((sl or {}).get("force") or L.get("force") or "")
            raw_pics = L.get("pics") if isinstance(L.get("pics"), dict) else {}
            pics = {}
            for role in ("front", "body", "close", "word", "pieces"):
                rp = raw_pics.get(role)
                if not rp and role in (fields or {}): rp = _field(fields, role).get("pic")
                if rp: pics[role] = _resolve(rp, folder)
            if not pics.get("front") and isinstance(L.get("pic"), str) and L["pic"]:
                pics["front"] = _resolve(L["pic"], folder)
            if not pics.get("front") and nm in (fields or {}):
                pics["front"] = _resolve(_field(fields, nm).get("pic", ""), folder)
            pic = pics.get("front", "")
            info = _info(pic, "green")
            out.append(_enrich({"plan": L, "shot": sl, "kind": "force", "name": nm, "pic": pic, "pics": pics, "info": info}, fields, folder)); continue
        if "poses" in L:
            poses = [q for q in L.get("poses") or [] if isinstance(q, dict)]
            first_name = ""
            if sl and isinstance(sl.get("poses"), list) and sl["poses"]: first_name = str(sl["poses"][0])
            if not first_name and poses: first_name = name_of("", poses[0].get("pic", ""))
            pic = _resolve(poses[0].get("pic", "") if poses else "", folder)
            info = _info(pic, "green" if poses and poses[0].get("green") else "magenta" if poses and poses[0].get("magenta") else None)
            d = _enrich({"plan": L, "shot": sl, "kind": "poses", "name": first_name, "pic": pic, "info": info}, fields, folder)
            d["speaks"] = bool(speaker and first_name and (speaker in first_name.lower() or first_name.lower().split("_")[0] == speaker))
            out.append(d); continue
        if "change" in L:
            ch = L.get("change") if isinstance(L.get("change"), dict) else {}
            slc = sl.get("change") if isinstance(sl, dict) and isinstance(sl.get("change"), dict) else {}
            a = ch.get("from") if isinstance(ch.get("from"), dict) else {}
            b = ch.get("to") if isinstance(ch.get("to"), dict) else {}
            na = str(slc.get("from") or "") or name_of("", a.get("pic", ""))
            nb = str(slc.get("to") or "") or name_of("", b.get("pic", ""))
            pic = _resolve((_field(fields, na).get("pic") if na else "") or a.get("pic", ""), folder)
            info = _info(pic, _field(fields, na).get("ground"))
            d = _enrich({"plan": L, "shot": sl, "kind": "change", "name": na, "pic": pic, "info": info}, fields, folder)
            d["to_name"] = nb; d["to_pic"] = _resolve((_field(fields, nb).get("pic") if nb else "") or b.get("pic", ""), folder)
            out.append(d); continue
        near = L.get("near", 0)
        if sl and "place" in sl: kind, nm = "place", str(sl.get("place") or "")
        elif sl and "face" in sl: kind, nm = "face", str(sl.get("face") or "")
        elif sl and "thing" in sl: kind, nm = "thing", str(sl.get("thing") or "")
        elif sl and "alive" in sl: kind, nm = "alive", str(sl.get("alive") or "")
        else:
            kind, nm = ("place" if not near else "alive"), name_of("", L.get("pic", ""))
        if isinstance(L.get("path"), list) and not L.get("pan"): kind = "thing"      # what crosses the picture itself is seated by its way, a being too
        nm = name_of("", L.get("pic", "")) or nm      # the plan's own picture names the field, whatever order the layers stand in
        pic = _resolve((_field(fields, nm).get("pic") if nm else "") or L.get("pic", ""), folder)
        ground = "green" if L.get("green") else "magenta" if L.get("magenta") else _field(fields, nm).get("ground")
        info = _info(pic, ground)
        d = _enrich({"plan": L, "shot": sl, "kind": kind, "name": nm, "pic": pic, "info": info}, fields, folder)
        if kind in ("alive", "face"):
            match = bool(speaker and nm and (speaker in nm.lower() or nm.lower().split("_")[0] == speaker or speaker.split()[0] in nm.lower()))
            if kind == "face" and sl and "speaks" in sl: d["speaks"] = bool(sl.get("speaks"))
            else: d["speaks"] = match or bool(sl and sl.get("speaks"))
        out.append(d)
    return out


def _enrich(d, fields, folder):
    info = d.get("info") or {"w": 800, "h": 800, "bbox": (0, 0, 800, 800), "head_w": 320}
    f = _field(fields, d.get("name", ""))
    eyes = _eyes(f)
    bx0, by0, bx1, by1 = info["bbox"]; bw, bh = max(1, bx1 - bx0), max(1, by1 - by0)
    if eyes:
        ex = sum(p[0] for p in eyes) / len(eyes); ey = sum(p[1] for p in eyes) / len(eyes)
        eye_px = (ex * info["w"], ey * info["h"])
        rel = _clamp((eye_px[1] - by0) / bh, .02, .65)
    else:
        eye_px = ((bx0 + bx1) / 2, by0 + .18 * bh); rel = .18
    d.update(field=f, eyes_share=eye_px, eye_rel=rel, whole=d["kind"] in ("alive", "poses"))
    return d


def _primary(descs):
    beings = [i for i, d in enumerate(descs) if d["kind"] in ("alive", "face", "poses")]
    if not beings: return None
    return max(beings, key=lambda i: (bool(descs[i].get("speaks")), descs[i]["kind"] == "poses", descs[i]["kind"] == "face", -i))


def _cam(P, shot):
    cam = copy.deepcopy(P.get("cam") or {})
    if not cam and isinstance(shot, dict) and shot.get("camera") in _PP.CAMERAS:
        cam = copy.deepcopy(_PP.CAMERAS[shot["camera"]][1])
    word = cam.get("word") if isinstance(cam.get("word"), str) else (shot.get("camera") if isinstance(shot, dict) else None)
    keys = cam.get("keys") if isinstance(cam.get("keys"), list) and cam.get("keys") else None
    cuts = isinstance(shot, dict) and bool(shot.get("cuts"))
    if word == "follow" and H > W and not cuts:
        secs = _num(P.get("secs"), 3.0); pts = _PP._follow_path(shot if isinstance(shot, dict) else {}, secs) or [(0, .5, .5)]
        d = _clamp(pts[-1][1] - pts[0][1], -.1, .1)
        a, b = (_PP.PL.cam_clamp(.5, .5 + s * d / 2, 1.18, 0, W, H) for s in (-1, 1))
        return {"word": "follow", "keys": [[0.0, a[0], a[1], a[2], 0.0, "io"], [secs, b[0], b[1], b[2], 0.0, "lin"]]}
    if word in _PP.NEW_CAMERAS:
        if not cuts:
            try:
                v = copy.deepcopy(shot) if isinstance(shot, dict) else {}
                tgt = _pt(cam.get("look_at")) or _pt(v.get("look_at"))
                if tgt: v["look_at"] = tgt
                secs = _num(P.get("secs"), None)
                if secs is None: secs = _num(v.get("secs"), 3.0)
                start0 = _num(P.get("t0"), None)
                if start0 is None: start0 = _num(v.get("t0"), 0.0)
                hits = P.get("hits") if isinstance(P.get("hits"), list) else v.get("hits")
                fresh = _PP._make_cam(v, word, secs, start0, hits, W, H)
                if tgt and word != "punch" and _PP._look_at_of(fresh) is None: fresh["look_at"] = list(tgt)
                if word == "rise" and H > W and fresh.get("keys") and not any(isinstance(l, dict) and any(k in l for k in ("alive", "poses", "face", "thing", "stride", "carries", "force")) for l in v.get("layers") or []):
                    fresh["keys"] = [[k[0], *_PP.PL.cam_clamp(float(k[1]), float(k[2]), min(float(k[3]), RISE_ALONE), 0, W, H)[:3], *k[4:]] for k in fresh["keys"]]      # RULES 79: the frame is already a third of the painting: risen through at 1.6 it showed a shoulder, not the crowd's faces
                return fresh
            except Exception:
                pass
        if keys and word == "rise" and H > W:
            try:
                cx = float(keys[0][1]); secs = _num(P.get("secs"), 3.0)
                fresh = _PP._make_cam({"look_at": [cx, .5]}, "rise", secs, 0.0, None, W, H)
                if fresh.get("keys"): return fresh
            except Exception:
                pass
        if keys:
            out = []
            for k in keys:
                if not (isinstance(k, (list, tuple)) and len(k) >= 4): continue
                roll = float(k[4]) if len(k) > 4 and _num(k[4], None) is not None else 0.0
                cx, cy, z = _PP.PL.cam_clamp(float(k[1]), float(k[2]), float(k[3]), roll, W, H)
                out.append([k[0], cx, cy, z, roll, k[5] if len(k) > 5 and isinstance(k[5], str) else "lin"])
            if out:
                cam["word"] = word; cam["keys"] = out
                return cam
    if keys or word in _PP.NEW_CAMERAS:
        tgt = _pt(cam.get("look_at")) or (_pt(shot.get("look_at")) if isinstance(shot, dict) else None)
        if word in _PP.NEW_CAMERAS:
            cam = {"push": list(_PP.CAMERAS[word][1]["push"])}
        cam.pop("keys", None); cam.pop("word", None); cam.pop("look_at", None)
        if tgt: cam["at"] = tgt
    push = cam.get("push") if isinstance(cam.get("push"), (list, tuple)) else [1.02, 1.08]
    a, b = _num(push[0], 1.02), _num(push[1], 1.08)
    cam["push"] = [_clamp(a, .95, 1.08), _clamp(b, .95, 1.12)]
    slide = cam.get("slide")
    if isinstance(slide, (list, tuple)) and len(slide) == 2 and _num(slide[0], 0):
        cam["slide"] = [0, float(slide[1]) + float(slide[0])]      # sideways, by the same share, becomes up or down
    return cam


def _zmid(cam):
    if isinstance(cam.get("keys"), list) and cam["keys"]:
        K = sorted([k for k in cam["keys"] if isinstance(k, (list, tuple)) and len(k) >= 4], key=lambda k: float(k[0]))
        if K:
            t = (float(K[0][0]) + float(K[-1][0])) / 2
            return float(_PP.PL.cam_at(cam, t)[2])
    p = cam.get("push") or [1, 1]
    return (float(p[0]) + float(p[1])) / 2


def _rotate_fields(L):
    for f in L.get("fields") or []:
        if isinstance(f, dict) and f.get("kind") == "pull" and isinstance(f.get("d"), (list, tuple)) and len(f["d"]) == 2:
            dx, dy = float(f["d"][0]), float(f["d"][1])
            if dx: f["d"] = [0, dy + dx]
    for q in L.get("poses") or []:
        if isinstance(q, dict): _rotate_fields(q)


def _clamp_at(obj, width_share=True):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "at":
                p = _pt(v)
                if p:
                    obj[k] = [_clamp(p[0], SIDE_S / W, 1 - SIDE_S / W),
                              _clamp(p[1], TOP_S / W if width_share else TOP_S / H, (H - LOW_S) / W if width_share else (H - LOW_S) / H)]
                    continue
            _clamp_at(v, width_share)
    elif isinstance(obj, list):
        for v in obj: _clamp_at(v, width_share)


def _half(d, h_px):
    """Half the width of a whole figure drawn h_px high."""
    x0, y0, x1, y1 = d["info"]["bbox"]
    return (x1 - x0) * h_px / max(1, y1 - y0) / 2


# ------------------------------------------------------------------ geometry
def _living_set(L, d, desired_xy, f, at, zmid):
    info = d["info"]; near = _num(L.get("near"), .6)
    pushk = 1 + (zmid - 1) * (.45 + near)
    f_cover = max(W / info["w"], H / info["h"])
    L["size"] = f / (f_cover * pushk)
    ax, ay = at
    anchor = d["eyes_share"] if d["kind"] in ("alive", "face", "poses") else ((info["bbox"][0] + info["bbox"][2]) / 2, (info["bbox"][1] + info["bbox"][3]) / 2)
    L["shift"] = [(desired_xy[0] - ax * W - (anchor[0] - ax * info["w"]) * f) / W,
                  (desired_xy[1] - ay * H - (anchor[1] - ay * info["h"]) * f) / W]


def _whole_target(d, centre_x, eye_share=0.30):
    """(height px, feet px, eyes px y) for a whole being: face in its band and feet above the apps' lowest rows, where both can stand."""
    info = d["info"]; _x0, y0, _x1, y1 = info["bbox"]; bh = max(1, y1 - y0); rel = d.get("eye_rel", .18)
    h_px = feet = None
    for share in (eye_share, .27, .25, .23, .22):
        s = _clamp((1480 - share * H) / ((1 - rel) * H), WHOLE[0], .78)
        cand_h, cand_f = s * H, share * H + (1 - rel) * s * H
        if cand_f <= FOOT: h_px, feet = cand_h, cand_f; break
    if h_px is None:
        h_px = WHOLE[0] * H; feet = .22 * H + (1 - rel) * h_px
    if d.get("speaks"):
        head_at = info["head_w"] * h_px / bh
        if head_at < SPEAK_W * W:
            s2 = min(WHOLE[1], (h_px / H) * (SPEAK_W * W) / max(1.0, head_at), (FOOT - FACE_Y[0] * H) / ((1 - rel) * H))
            if s2 * H > h_px:
                h_px = s2 * H
                feet = min(FOOT, .22 * H + (1 - rel) * h_px)
                if feet - (1 - rel) * h_px < FACE_Y[0] * H: feet = FACE_Y[0] * H + (1 - rel) * h_px
    return h_px, feet, feet - (1 - rel) * h_px


def _face_at(fields, name, pic):
    """Where the face stands that a painted moment is about (the look at the bought sheet said it), or None: another field was taken in its place, or nothing was said."""
    f = _field(fields, name); at = _pt(f.get("face"))
    return at if at and _base(pic) == _base(f.get("pic")) else None


def _held_in(info, peak, actor_xy, at, size, near, cam):
    """The shift of a place that fills the upright frame at EVERY moment of its shot (RULES 58): a camera with keys moves the finished picture, so the place is laid at its plain size; the older camera begins at its
    smallest. Reckoned at the middle of the move, the place ended inside the frame at its beginning and stood there mirrored: a hand with a second hand under it (30 Dec 2026)."""
    keyed = bool(isinstance(cam.get("keys"), list) and cam["keys"]); p = [1, 1] if keyed else (cam.get("push") or [1, 1]); s = (0, 0) if keyed else (cam.get("slide") or (0, 0))
    f = max(W / info["w"], H / info["h"]) * (1 + (min(float(p[0]), float(p[1])) - 1) * (.45 + near)) * size; ax, ay = (.5, .5) if keyed else at; out = []
    for whole, part, a, goal, top, sl in ((W, info["w"], ax, actor_xy[0], peak[0], s[0]), (H, info["h"], ay, actor_xy[1], peak[1], s[1])):
        o = goal - a * whole - (top - a) * part * f; go = abs(float(sl) * (near - .3)) * W
        lo, hi = (1 - a) * (whole - part * f) + go, a * (part * f - whole) - go
        out.append(_clamp(o, lo, hi) if lo <= hi else (lo + hi) / 2)
    return [out[0] / W, out[1] / W]


def _place_set(L, d, fields, folder, actor_xy, at, zmid, cam=None):
    chosen = _choose_place(d["pic"] or L.get("pic", ""), d.get("name", ""), fields, folder)
    if chosen: L["pic"] = chosen
    info = _info(_resolve(L.get("pic", ""), folder)); face = _face_at(fields, d.get("name"), L.get("pic")); peak = face or strongest(_resolve(L.get("pic", ""), folder))
    if face: actor_xy = (W / 2, .36 * H)
    L["shift"] = _held_in(info, peak, actor_xy, at, _num(L.get("size"), 1), _num(L.get("near"), 0), cam or {"push": [zmid, zmid]})


def _change_set(L, d, fields, folder, actor_xy, at, zmid, cam=None):
    ch = L.get("change")
    if not isinstance(ch, dict): return
    a, b = ch.get("from"), ch.get("to")
    if not isinstance(a, dict) or not isinstance(b, dict): return
    for side, field in ((a, d.get("name", "")), (b, d.get("to_name", ""))):
        chosen = _choose_place(_resolve(side.get("pic", ""), folder), field, fields, folder)
        if chosen: side["pic"] = chosen
    pic_a = _resolve(a.get("pic", ""), folder)
    if not pic_a or not os.path.exists(pic_a): return
    info = _info(pic_a); peak = strongest(pic_a)
    near = _num(L.get("near"), _num(a.get("near"), 0)); size = max(1.0, _num(a.get("size"), _num(L.get("size"), 1)))
    face = _face_at(fields, d.get("name"), a.get("pic")) or _face_at(fields, d.get("to_name"), b.get("pic"))
    for side in (a, b):      # one aim for both pictures: a place that changes before our eyes must not jump; each is held in by its own size
        other = _resolve(side.get("pic", ""), folder); own = side is b and other and os.path.exists(other)
        side["near"] = near; side["size"] = size
        side["shift"] = _held_in(_info(other) if own else info, face or peak, (W / 2, .36 * H) if face else actor_xy, at, size, near, cam or {"push": [zmid, zmid]})


def _poses_set(L, d, target, at, zmid):
    h_px, feet = target[0], target[1]; info = d["info"]
    poses = [q for q in L.get("poses") or [] if isinstance(q, dict)]
    if not poses: return
    run = L.get("stride") if isinstance(L.get("stride"), dict) and _pt(L["stride"].get("step")) else None
    was = _num(poses[0].get("size"), .7) or .7
    near = _num(L.get("near"), .5); pushk = 1 + (zmid - 1) * (.45 + near)
    bh = max(1, info["bbox"][3] - info["bbox"][1]); frac = bh / max(1, info["h"])
    size = (h_px / H) / (frac * pushk)
    f = h_px / bh
    first_to = _pt(poses[0].get("to")) or [.5, .92]
    for q in poses:
        q["size"] = size
        orig = _pt(q.get("to")) or first_to
        dx = orig[0] - first_to[0]                       # sideways travel becomes down/up by the same share
        foot = _pt(q.get("foot")) or [.5, .97]
        foot_screen_x = target[3] + (foot[0] * info["w"] - (info["bbox"][0] + info["bbox"][2]) / 2) * f
        new_y = _clamp(feet + dx * H, h_px + TOP_S + 10, FOOT + 10)
        q["to"] = [round(foot_screen_x / W, 5), round(new_y / H, 5)]
    if run:      # poses.py moves a runner by this table alone: a short run across the middle, on the new floor
        step = _pt(run["step"]); n = max(0.0, _num(run.get("travel"), 0.0) or 0.0); cx, y = poses[0]["to"]
        half = _clamp(min(cx, 1 - cx) - .25, 0.0, .2) * (1 if step[0] >= 0 else -1)
        go = abs(half) * 2 if abs(step[0]) > 1e-9 and n > 0 else 0.0
        sx = (2 * half / n) if go else 0.0; x0 = cx - half if go else cx
        bob = [round((_num(b, 0.0) or 0.0) * size / was, 6) for b in run.get("bob") or []]
        run.update(start=[round(x0, 5), y], end=[round(x0 + sx * n, 5), y], step=[round(sx, 6), 0.0], bob=bob)
        for j, q in enumerate(poses): q["to"] = [round(x0 + sx * j, 5), round(y + (bob[j] if j < len(bob) else 0), 5)]


def _already_keyed(path):
    try:
        from PIL import Image
        import numpy as np
        with Image.open(path) as im:
            if im.mode != "RGBA":
                return False
            return int(np.array(im)[:, :, 3].min()) < 250
    except Exception:
        return False


def _under_feet(P0, folder, j, ow, oh):
    """D1: the thing that lay under the being's feet in the wide picture (layer j's surface) and where on it they stood: (its layer, x, y in its own pixels), else None."""
    if not folder:
        return None
    from whatifs import paintlive as PL, paintseat as SE
    try:
        read = copy.deepcopy(P0["layers"])
        for x in read:      # a plan built here still asks for keying: a field that is cut already keeps its own transparency
            for q in [x] + list(x.get("poses") or []) if isinstance(x, dict) else []:
                if isinstance(q, dict) and isinstance(q.get("pic"), str) and _already_keyed(_resolve(q["pic"], folder)):
                    q.pop("green", None); q.pop("magenta", None)
        layers = [PL.layer(x, folder, int(ow), int(oh)) for x in read]
        box = SE._box_in_frame(layers[j], P0, 0.0, int(ow), int(oh))
        i = SE._surface(layers, j, P0, int(ow), int(oh), box)
        if i is None:
            return None
        M, _sub = SE._onto(layers[i], P0, 0.0, int(ow), int(oh))
        import numpy as np
        u, v = np.linalg.solve(M[:, :2], np.array([0.5 * (box[0] + box[2]), box[3]]) - M[:, 2])
        return i, float(u), float(v)
    except Exception:
        return None


def _run_set(L, size, feet, secs, zoom=1.0):
    """A planted runner crosses the tall picture sideways, on one line: smaller than a standing figure, so that several steps fit."""
    meta = L["stride"]
    poses = [q for q in L.get("poses") or [] if isinstance(q, dict)]
    way = -1.0 if float((meta.get("step") or [1])[0]) < 0 else 1.0
    a, b = (.5 - way * .29 / max(1.0, zoom), .5 + way * .29 / max(1.0, zoom))      # the whole figure inside the picture, pushed in or not
    rate = 3.0 if sum(not q.get("rest") for q in poses) == 2 else float(meta.get("fps") or 11)      # two pictures: few long steps, so that the drawn stride sets the step and nothing slides
    travel = max(1.0, rate * max(.5, secs) * .8)
    y = round(feet / H, 5)
    for q in poses:
        q["size"] = size * .45
        q["to"] = [a, y]
    meta.update(start=[a, y], end=[b, y], step=[round((b - a) / travel, 6), 0.0], travel=round(travel, 4), hold=None, bob=[0] * len(poses))
    if (2.6 if meta.get("pace") == "walk" else 1.3) < max(.5, secs):      # the narrow picture is crossed before the shot ends: he runs on the spot against a ground that goes by (29 Dec 2026)
        mid = round(.5 - way * .06, 5)
        meta.update(start=[mid, y], end=[mid, y], treadmill=1)
        for q in poses: q["to"], q["size"] = [mid, y], size * .8      # he need not be small to fit several steps: he crosses nothing


def _flight_set(L, oh, actor_x=None, being=False, info=None):
    """A thing that really travels (paintplan.flight) keeps its way in the tall picture: as big in points as in the wide one (a little larger), its landing place kept in the middle and off the face."""
    K = [list(k) for k in L["path"]]
    if not K: return
    land = K[-1][1:3]; ends = all(-.02 <= v <= 1.02 for v in land)
    x, y = land
    if ends:
        x = _clamp(x * W, SAFE_X[0], SAFE_X[1]); y = _clamp((.12 + .72 * y) * H, SAFE_Y[0], SAFE_Y[1])
        if actor_x is not None and abs(x - actor_x) < 260: x = actor_x + 280 if actor_x + 280 <= SAFE_X[1] else actor_x - 280
        x, y = x / W, y / H
        if info and not being:      # RULES 62: what stood on the ground of the wide picture stands on the ground here too, never in the air of a room
            under = info["bbox"][3] / max(1, info["h"]) - (_pt(L.get("pin")) or [.5, .5])[1]
            if land[1] + under * K[-1][3] >= .84: y = .95 - under * K[-1][3] * oh / H * 1.15
    n = max(1, len(K) - 1); a = K[0]; d0, d1 = land[0] - a[1], land[1] - a[2]
    for i, k in enumerate(K):
        done = max((abs(k[1] - a[1]) / abs(d0)) if abs(d0) > .01 else 0, (abs(k[2] - a[2]) / abs(d1)) if abs(d1) > .01 else 0) if abs(d0) + abs(d1) > .01 else i / n      # how much of the way is done: the landing's shift grows with it
        k[1] += (x - land[0]) * min(1, done); k[2] += (y - land[1]) * min(1, done); k[3] = round(k[3] * (.9 if being else oh / H * 1.15), 4)
        k[1], k[2] = round(k[1], 4), round(k[2], 4)
    L["path"] = K


def _thing_set(L, d, ow, oh, at, zmid, actor_x=None):
    if isinstance(L.get("path"), list): return _flight_set(L, oh, actor_x, being=bool(d.get("shot") and not d["shot"].get("thing")), info=d["info"])
    info = d["info"]; bx0, by0, bx1, by1 = info["bbox"]
    wide_share = (max(1, by1 - by0) * max(ow / info["w"], oh / info["h"]) * _num(L.get("size"), 1)) / max(1, oh)
    h_px = _clamp(wide_share, .10, .35) * H
    f = h_px / max(1, by1 - by0)
    low = (.5 + _num((L.get("shift") or [0, 0])[1], 0.0) * ow / oh) + (by1 / max(1, info["h"]) - .5) * info["h"] * max(ow / info["w"], oh / info["h"]) * _num(L.get("size"), 1) / max(1, oh)
    said = d.get("shot") if isinstance(d.get("shot"), dict) else {}; end = _pt(said.get("to")) or _pt(said.get("from")) or [.5, .5]      # the order's own words: put low (.6) it stands or has landed; in the middle (.45) it hangs, however large
    if actor_x is None and wide_share > .5 and low >= .84 and (end[1] >= .57 or wide_share > 1.25):      # RULES 62: what filled the wide picture and stood on its ground fills this one and stands: a large heap hung in the air of a room, a third as large
        f = min(1.3 * W / max(1, bx1 - bx0), .7 * H / max(1, by1 - by0)); _rotate_fields(L)
        _living_set(L, d, (W / 2, .97 * H - (by1 - by0) * f / 2), f, at, zmid); return (W / 2, .97 * H - (by1 - by0) * f / 2, [0.0, 0.0])
    _rotate_fields(L)
    disp = [0.0, 0.0]
    for fld in L.get("fields") or []:
        if isinstance(fld, dict) and fld.get("kind") == "pull" and isinstance(fld.get("d"), (list, tuple)):
            disp = [float(fld["d"][0]) * info["w"] * f, float(fld["d"][1]) * info["w"] * f]; break
    mid_x = (SAFE_X[0] + SAFE_X[1]) / 2
    if actor_x is not None:      # beside the being, never over its face
        half_w = (bx1 - bx0) * f / 2
        right = _clamp(actor_x + 280, SAFE_X[0] + half_w, SAFE_X[1] - half_w)
        mid_x = right if actor_x + 280 <= SAFE_X[1] - half_w + 1 else _clamp(actor_x - 280, SAFE_X[0] + half_w, SAFE_X[1] - half_w)
    cx, cy = mid_x - disp[0] / 2, (SAFE_Y[0] + SAFE_Y[1]) / 2 - disp[1] / 2
    cx = _clamp(cx, SAFE_X[0] - min(0, disp[0]), SAFE_X[1] - max(0, disp[0]))
    cy = _clamp(cy, SAFE_Y[0] - min(0, disp[1]), SAFE_Y[1] - max(0, disp[1]))
    _living_set(L, d, (cx, cy), f, at, zmid)      # a thing is anchored on its box centre, beside the being
    return (cx, cy, disp)


def _force_set(L, d, fields, folder):
    nm = d.get("name", "")
    raw_pics = L.get("pics") if isinstance(L.get("pics"), dict) else {}
    pics = {}
    for role in ("front", "body", "close", "word", "pieces"):
        rp = raw_pics.get(role) or (d.get("pics") or {}).get(role)
        if not rp and role in (fields or {}): rp = _field(fields, role).get("pic")
        if rp:
            q = _resolve(rp, folder)
            if q: pics[role] = q
    if not pics.get("front"):
        pic = _resolve(L.get("pic", ""), folder) or _resolve((_field(fields, nm).get("pic") if nm else ""), folder)
        if pic: pics["front"] = pic
    if not pics.get("front") and isinstance(L.get("pic"), str):
        pics["front"] = _resolve(L["pic"], folder)
    if pics:
        L["pics"] = pics; L["pic"] = pics.get("front", L.get("pic", ""))
    path = L.get("path")
    if isinstance(path, list):
        pts = []
        for p in path:
            if not (isinstance(p, (list, tuple)) and len(p) >= 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in p[:2])): continue
            q = [float(p[0]), float(p[1])]
            size = float(p[2]) if len(p) >= 3 and isinstance(p[2], (int, float)) and not isinstance(p[2], bool) and p[2] > 0 else .3
            if str(L.get("end") or "") == "at us":
                x, y = .5, .5
            else:
                x = _clamp(q[0], SIDE_S / W, KEEP_R / W)
                y = _clamp(q[1], TOP_S / H, 1 - LOW_S / H)
            pts.append([round(x, 5), round(y, 5), round(_clamp(size * .8, .01, 1.0), 5)])
        if pts: L["path"] = pts
    L.pop("width", None)


def _transform(P0, shot, fields, folder):
    if not isinstance(P0, dict) or not isinstance(P0.get("layers"), list) or not P0["layers"]:
        raise ValueError("no plan to compose")
    P = copy.deepcopy(P0)
    ow, oh = _num(P.get("w"), 1920), _num(P.get("h"), 1080)
    cam = _cam(P, shot); atp = _pt(cam.get("at")) or [.5, .5]; zmid = _zmid(cam)
    descs = _descs(P, shot, fields, folder)
    if folder is not None:
        for d in descs:
            if d["kind"] in ("alive", "face", "poses", "thing") and d["pic"] and not os.path.exists(d["pic"]):
                raise ValueError(f"no picture for the being in field '{d.get('name')}'")
            if d["kind"] == "change":
                ch = d["plan"].get("change") if isinstance(d["plan"].get("change"), dict) else {}
                for side, nm in (("from", d.get("name")), ("to", d.get("to_name"))):
                    q = ch.get(side) if isinstance(ch.get(side), dict) else {}
                    qp = _resolve(q.get("pic", ""), folder)
                    if not qp or not os.path.exists(qp):
                        raise ValueError(f"no picture for the place in field '{nm}'")
    prim = _primary(descs)
    beings = [i for i, d in enumerate(descs) if d["kind"] in ("alive", "face", "poses")]
    targets = {}
    prim_eye = (W / 2, .30 * H)
    if prim is not None:
        pd = descs[prim]
        centre_x = 400 if len(beings) > 1 else 540
        close_word = str((pd.get("shot") or {}).get("size") or (shot.get("size") if isinstance(shot, dict) else "") or "").lower() in ("face", "close", "close-up", "eyes")
        if pd["kind"] != "poses" and (pd["kind"] == "face" or close_word):
            targets[prim] = ("face", centre_x, .32 * H, .58 * W if pd.get("speaks") else .50 * W)
        else:
            h_px, feet, ey = _whole_target(pd, centre_x)
            if len(beings) > 1: centre_x = _clamp(80 + 1.05 * _half(pd, h_px), centre_x, 540)
            targets[prim] = ("whole", centre_x, h_px, feet, ey)
        prim_eye = (targets[prim][1], targets[prim][2] if targets[prim][0] == "face" else targets[prim][4])
        prim_h = targets[prim][3] if targets[prim][0] == "face" else targets[prim][2]
        prim_feet = targets[prim][2] if targets[prim][0] == "face" else targets[prim][3]
        others = [i for i in beings if i != prim]
        for k, i in enumerate(others):
            d = descs[i]; cx = 700 if k % 2 == 0 else 390
            if d["kind"] == "face":
                targets[i] = ("face", cx, _clamp(prim_eye[1] - 120, 430, 700), .30 * W)
            else:
                h_px = _clamp(.42 * prim_h, .26 * H, .38 * H)
                feet = _clamp(prim_feet - .38 * prim_h - k * 60, h_px + TOP_S + 15, FOOT)
                half = 1.05 * _half(d, h_px); cx = _clamp(cx, KEEP_L + half, max(KEEP_L + half, KEEP_R - half))
                targets[i] = ("whole", cx, h_px, feet, feet - (1 - d.get("eye_rel", .18)) * h_px)
            d["plan"]["near"] = min(_num(d["plan"].get("near"), .5), .35)          # far, behind the first
        if len(beings) > 1: pd["plan"]["near"] = max(_num(pd["plan"].get("near"), .6), .5)
    for d in descs:
        if d["kind"] == "place": _place_set(d["plan"], d, fields, folder, (prim_eye[0], 620), atp, zmid, cam)
        if d["kind"] == "change": _change_set(d["plan"], d, fields, folder, (prim_eye[0], 620), atp, zmid, cam)
    look, old = None, _pt((P0.get("cam") or {}).get("look_at")) or (_pt(shot.get("look_at")) if isinstance(shot, dict) else None)
    if cam.get("keys") and cam.get("word") in ("dive", "reveal"):      # RULES 62: the wide picture's aim is a place of the wide picture
        whole = next((d for d in descs if d["kind"] == "place" and _face_at(fields, d.get("name"), d["plan"].get("pic"))), None)
        if whole is not None:
            L = whole["plan"]; i_ = _info(_resolve(L.get("pic", ""), folder)); f_ = max(W / i_["w"], H / i_["h"]) * _num(L.get("size"), 1); s_ = L.get("shift") or [0, 0]
            put = lambda p: (.5 + s_[0] + (p[0] - .5) * i_["w"] * f_ / W, .5 + s_[1] * W / H + (p[1] - .5) * i_["h"] * f_ / H)
            look = put(old) if old and .12 <= put(old)[0] <= .88 else put(_face_at(fields, whole.get("name"), L.get("pic")))
        elif (P0.get("cam") or {}).get("on_head") and prim is not None: look = (prim_eye[0] / W, prim_eye[1] / H)
    if look: cam = _cam(dict(P, cam=dict(cam, look_at=[_clamp(look[0], 0, 1), _clamp(look[1], 0, 1)])), shot)
    for i, d in enumerate(descs):
        if i not in targets: continue
        t = targets[i]; L = d["plan"]
        if d["kind"] == "poses":
            base = (t[2], t[3], t[4], t[1]) if t[0] == "whole" else (t[2] * 1.0, t[2] + 500, t[2], t[1])
            _poses_set(L, d, base, atp, zmid)
            if isinstance(L.get("stride"), dict) and L["stride"].get("planted"):
                _run_set(L, _num((L.get("poses") or [{}])[0].get("size"), .5), base[1], _num(P.get("secs"), None) or _shot_secs(shot), zmid)
                if L["stride"].get("treadmill"):
                    for q in descs:
                        if q["kind"] == "place": q["plan"]["ground_scroll"] = 1
        else:
            info = d["info"]
            if t[0] == "face":
                f = t[3] / max(1, info["head_w"])
                if d["kind"] == "face" and i == prim and info["bbox"][3] >= .9 * info["h"]:      # a close-up ends below the frame, never as a bust that floats: larger, and at most a little lower
                    for eye in (t[2], .36 * H, .40 * H, .44 * H):
                        need = (1.08 * H - eye) / max(1, info["bbox"][3] - d["eyes_share"][1])      # 8 of 100 below: the camera's own drift showed a strip under the chest
                        if need * info["head_w"] <= .8 * W: break
                    f = max(f, need); t = (t[0], t[1], eye, t[3])
            else:
                f = t[2] / max(1, info["bbox"][3] - info["bbox"][1])
            _living_set(L, d, (t[1], t[2] if t[0] == "face" else t[4]), f, atp, zmid)
    under = None
    if prim is not None and targets[prim][0] == "whole" and any(d["kind"] == "thing" for d in descs):
        j = next((n for n, x in enumerate(P["layers"]) if x is descs[prim]["plan"]), None)
        under = _under_feet(P0, folder, j, ow, oh) if j is not None else None
    for n, d in enumerate(descs):
        if d["kind"] == "split": d["plan"]["at"] = [.5, .42]
        if under and d["plan"] is P["layers"][under[0]]:      # the surface stays under the feet, as wide as the tall picture
            info = d["info"]; bx0, by0, bx1, by1 = info["bbox"]; _i, u, v = under
            f = 1.25 * W / max(1, bx1 - bx0)
            running = isinstance(descs[prim]["plan"].get("stride"), dict)
            left = (W - (bx1 - bx0) * f) / 2 - bx0 * f if running else _clamp(targets[prim][1] - u * f, W - bx1 * f, -bx0 * f)
            top = targets[prim][3] - v * f
            _living_set(d["plan"], d, (left + (bx0 + bx1) / 2 * f, top + (by0 + by1) / 2 * f), f, atp, zmid)
            continue
        if d["kind"] == "thing": _thing_set(d["plan"], d, ow, oh, atp, zmid, actor_x=prim_eye[0] if prim is not None else None)
        if d["kind"] == "force": _force_set(d["plan"], d, fields, folder)
        if d["kind"] == "piece": _clamp_at(d["plan"], True)
    slots = [i for i, d in enumerate(descs) if d["kind"] in ("alive", "face", "poses")]
    if prim is not None and len(slots) > 1:
        ordered = [descs[i]["plan"] for i in sorted(slots, key=lambda i: (i == prim, i))]
        for slot, layer in zip(slots, ordered): P["layers"][slot] = layer
    for L in P["layers"]:
        if isinstance(L, dict): _rotate_fields(L)
    if "sweep_under" in P: P["sweep_under"] = next((i for i, L in enumerate(P["layers"]) if isinstance(L, dict) and L.get("is_face")), P["sweep_under"])
    for q in P.get("sparks") or []: _clamp_at(q, False)
    P.update(w=W, h=H, fps=FPS, secs=float(_num(P.get("secs"), None) or _shot_secs(shot)))
    P["cam"] = cam
    PS.check(P)
    return P


# ------------------------------------------------------------------ measuring back
def _measure(d, at, zmid, ow=1920, oh=1080):
    L = d["plan"]; info = d["info"]; ax, ay = at
    bx0, by0, bx1, by1 = info["bbox"]
    if d["kind"] == "poses":
        poses = [q for q in L.get("poses") or [] if isinstance(q, dict)]
        q0 = poses[0] if poses else {}
        near = _num(L.get("near"), .5); pushk = 1 + (zmid - 1) * (.45 + near)
        f = _num(q0.get("size"), .7) * H * pushk / max(1, info["h"])
        to = _pt(q0.get("to")) or [.5, .92]
        foot_s = (ax * W + (to[0] * W - ax * W) * pushk, ay * H + (to[1] * H - ay * H) * pushk)
        foot_p = _pt(q0.get("foot")) or [.5, .97]
        fx, fy = foot_p[0] * info["w"], foot_p[1] * info["h"]
        bbox = (foot_s[0] + (bx0 - fx) * f, foot_s[1] + (by0 - fy) * f, foot_s[0] + (bx1 - fx) * f, foot_s[1] + (by1 - fy) * f)
        ex, ey = d["eyes_share"]
        eyes = (foot_s[0] + (ex - fx) * f, foot_s[1] + (ey - fy) * f)
        path = [(((_pt(q.get("to")) or to)[0] * W), ((_pt(q.get("to")) or to)[1] * H)) for q in poses] or [foot_s]
        return {"kind": d["kind"], "name": d["name"], "speaks": bool(d.get("speaks")), "whole": bool(d.get("whole")),
                "bbox": tuple(round(v, 1) for v in bbox), "eyes": (round(eyes[0], 1), round(eyes[1], 1)),
                "head_w": round(info["head_w"] * f, 1), "path": [(round(x, 1), round(y, 1)) for x, y in path]}
    if d["kind"] == "thing" and isinstance(L.get("path"), list):
        k = L["path"][len(L["path"]) // 2]; e = L["path"][-1]; f = k[3] * H / max(1, info["h"]); cx, cy = k[1] * W, k[2] * H
        box = (cx + (bx0 - info["w"] / 2) * f, cy + (by0 - info["h"] / 2) * f, cx + (bx1 - info["w"] / 2) * f, cy + (by1 - info["h"] / 2) * f)
        lands = 0 <= e[1] <= 1 and 0 <= e[2] <= 1      # what flies out of the picture is meant to
        return {"kind": "thing", "name": d["name"], "speaks": False, "whole": False, "bbox": tuple(round(v, 1) for v in box), "eyes": (round(cx, 1), round(cy, 1)), "head_w": 0.0,
                "path": [(round(e[1] * W, 1), round(e[2] * H, 1))] if lands else []}
    near = _num(L.get("near"), .6 if d["kind"] != "place" else 0)
    pushk = 1 + (zmid - 1) * (.45 + near)
    f = max(W / info["w"], H / info["h"]) * pushk * _num(L.get("size"), 1)
    sh = L.get("shift") or [0, 0]
    cx, cy = ax * W + _num(sh[0], 0) * W, ay * H + _num(sh[1], 0) * W
    bbox = (cx + (bx0 - ax * info["w"]) * f, cy + (by0 - ay * info["h"]) * f, cx + (bx1 - ax * info["w"]) * f, cy + (by1 - ay * info["h"]) * f)
    ex, ey = d["eyes_share"]
    eyes = (cx + (ex - ax * info["w"]) * f, cy + (ey - ay * info["h"]) * f)
    path = []
    if d["kind"] == "thing":
        disp = [0.0, 0.0]
        for fld in L.get("fields") or []:
            if isinstance(fld, dict) and fld.get("kind") == "pull" and isinstance(fld.get("d"), (list, tuple)):
                disp = [float(fld["d"][0]) * info["w"] * f, float(fld["d"][1]) * info["w"] * f]; break
        bc = ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
        path = [(round(bc[0], 1), round(bc[1], 1)), (round(bc[0] + disp[0], 1), round(bc[1] + disp[1], 1))]
    return {"kind": d["kind"], "name": d["name"], "speaks": bool(d.get("speaks")), "whole": bool(d.get("whole")),
            "bbox": tuple(round(v, 1) for v in bbox), "eyes": (round(eyes[0], 1), round(eyes[1], 1)),
            "head_w": round(info["head_w"] * f, 1), "path": path}


def boxes(plan, shot, fields, folder=None):
    """Where each being (and flying thing) stands in an upright plan, in screen points at the middle of its push: box, eyes, head width."""
    if not isinstance(plan, dict): return []
    descs = _descs(plan, shot if isinstance(shot, dict) else {}, fields or {}, folder)
    cam = _cam(plan, shot if isinstance(shot, dict) else {}); at = _pt(cam.get("at")) or [.5, .5]
    return [_measure(d, at, _zmid(cam)) for d in descs if d["kind"] in ("alive", "face", "poses", "thing")]


def report(plans, shots, fields, folder=None, only_lost=False):
    """[] when every upright plan holds. First the sentences that lose somebody (_lost: everybody who matters whole inside the picture, nobody hidden, nobody missing,
    a wide moment seen from end to end); only_lost stops there, and only these keep a Short from being drawn. Then the older laws of the first being (middle third, face at
    22-45 of 100, a whole figure 60-80 of 100) and of what lands or flies; a shot laid above and below is not held to these."""
    faults = []
    shots = shots or []
    for i, P in enumerate(plans or []):
        if not isinstance(P, dict): faults.append(f"shot {i + 1}: no plan"); continue
        shot = P.get("seen") if isinstance(P.get("seen"), dict) else shots[i] if i < len(shots) and isinstance(shots[i], dict) else {}
        faults += [f"shot {i + 1}: {why}" for why in _lost(P, shot, fields or {}, folder)]
        if only_lost or P.get("apart"): continue
        descs = _descs(P, shot, fields or {}, folder)
        cam = _cam(P, shot); at = _pt(cam.get("at")) or [.5, .5]; zmid = _zmid(cam)
        prim = _primary(descs)
        if prim is not None:
            d = descs[prim]; b = _measure(d, at, zmid)
            if not (MID_X[0] - 3 <= b["eyes"][0] <= MID_X[1] + 3): faults.append(f"shot {i + 1}: its face is not in the middle third (x {b['eyes'][0]:.0f})")
            if not (FACE_Y[0] * H - 3 <= b["eyes"][1] <= FACE_Y[1] * H + 3): faults.append(f"shot {i + 1}: its face is not at 22 to 45 of 100 of the height (y {b['eyes'][1]:.0f})")
            if d.get("speaks") and b["head_w"] < SPEAK_W * W - 3: faults.append(f"shot {i + 1}: the speaking face is under 40 of 100 of the width ({b['head_w']:.0f})")
            if d["kind"] != "face":
                hs = (b["bbox"][3] - b["bbox"][1]) / H
                if not (WHOLE[0] - .015 <= hs <= WHOLE[1] + .015): faults.append(f"shot {i + 1}: a whole figure is not 60 to 80 of 100 of the height ({hs:.2f})")
                if b["bbox"][0] < -4 or b["bbox"][2] > W + 4: faults.append(f"shot {i + 1}: a whole figure is cut by the frame edge")
        for d in descs:
            if d["kind"] not in ("alive", "face", "poses", "thing"): continue
            b = _measure(d, at, zmid)
            for x, y in b["path"]:
                if not (SAFE_X[0] - 3 <= x <= SAFE_X[1] + 3 and SAFE_Y[0] - 3 <= y <= SAFE_Y[1] + 3):
                    faults.append(f"shot {i + 1}: what lands or flies is outside the middle (x {x:.0f}, y {y:.0f})")
    return faults


# ------------------------------------------------------------------ everybody who matters
def _base(pic): return re.sub(r"\.up\d+(?=\.\w+$)", "", os.path.basename(str(pic or "")))


def _pics_in(node, out):
    if isinstance(node, dict):
        if isinstance(node.get("pic"), str): out.add(_base(node["pic"]))
        for v in node.values(): _pics_in(v, out)
    elif isinstance(node, list):
        for v in node: _pics_in(v, out)
    return out


def _named(shot, fields):
    """[(field, its picture, kind)] of every being and thing the shot's own layers name."""
    out = []
    for L in (shot or {}).get("layers") or []:
        if not isinstance(L, dict): continue
        got = [(k, L[k]) for k in ("alive", "face", "thing") if isinstance(L.get(k), str)]
        if isinstance(L.get("carries"), str): got.append(("thing", L["carries"]))
        if isinstance(L.get("poses"), list) and L["poses"]: got.append(("poses", str(L["poses"][0])))
        out += [(name, _base(_field(fields, name).get("pic", "")), kind) for kind, name in got]
    return [x for x in out if x[1]]


def _aligned(P, shot, fields):
    """The shot with its layers in the order of this plan's layers, each matched by its painting: composing puts the first being in front, and a layer read by its place in
    the list would take another one's name."""
    left = [L for L in (shot or {}).get("layers") or [] if isinstance(L, dict)]
    out = []
    for L in P.get("layers") or []:
        pics = _pics_in(L, set())
        key = next((k for k in ("piece", "force", "poses", "change") if isinstance(L, dict) and k in L), None)
        def mine(x):
            if key == "poses": return bool(isinstance(x.get("poses"), list) and x["poses"] and _base(_field(fields, str(x["poses"][0])).get("pic", "")) in pics)      # two posing beings: each by his own painting
            if key: return key in x
            names = [x[k] for k in ("place", "alive", "face", "thing", "carries") if isinstance(x.get(k), str)]
            return any(_base(_field(fields, n).get("pic", "")) in pics for n in names)
        got = next((x for x in left if mine(x)), None)
        if got is not None: left.remove(got)
        elif key == "poses": got = {"poses": []}
        elif key: got = {key: L[key]}
        else: got = {"place": ""} if not L.get("near") else {"alive": ""}
        out.append(got)
    return dict(shot or {}, layers=out)


def _who(wide, shot, fields, folder):
    """Who matters in this view: the beings and things the film's own wide plan shows (who does, who is hit, the acting hand or thing); without a plan, the ones the shot names."""
    if isinstance(wide, dict):
        got = [(d["name"] or _base(d["pic"]), _base(d["pic"]), d["kind"]) for d in _descs(wide, shot, fields, folder) if d["kind"] in ("alive", "face", "poses", "thing") and d["pic"]]
        if got: return got
    return _named(shot, fields)


def _views_of_box(P, cam, near, box):
    """A box of the picture as the camera shows it at its start, middle and end."""
    out = []
    secs = _num(P.get("secs"), 3.0)
    for u in (.05, .5, .95):
        if isinstance(cam.get("keys"), list) and cam["keys"]:
            cx, cy, z = [float(v) for v in _PP.PL.cam_at(cam, u * secs)[:3]]
            out.append(tuple((v - (cx if i % 2 == 0 else cy) * (W if i % 2 == 0 else H)) * z + (W if i % 2 == 0 else H) / 2 for i, v in enumerate(box)))
        else:
            a, b = (cam.get("push") or [1, 1])[:2]; z = a + (b - a) * u; k = 1 + (z - 1) * (.45 + near); at = _pt(cam.get("at")) or [.5, .5]
            out.append(tuple(at[i % 2] * (W if i % 2 == 0 else H) + (v - at[i % 2] * (W if i % 2 == 0 else H)) * k for i, v in enumerate(box)))
    return out


def _seen_boxes(P, d):
    """[(whole box, face box)] of one being or thing on the upright screen, before the camera: one a pose, one a way's end."""
    L = d["plan"]; info = d["info"]
    if d["kind"] == "thing" and isinstance(L.get("path"), list):
        K = L["path"]; lands = 0 <= K[-1][1] <= 1 and 0 <= K[-1][2] <= 1
        k = K[-1] if lands else K[len(K) // 2]
        if not lands and len(K) == 2: k = [0] + [(K[0][j] + K[1][j]) / 2 for j in (1, 2, 3)]
        x0, y0, x1, y1 = info["bbox"]; f = k[3] * H / max(1, info["h"]); cx, cy = k[1] * W, k[2] * H
        box = (cx + (x0 - info["w"] / 2) * f, cy + (y0 - info["h"] / 2) * f, cx + (x1 - info["w"] / 2) * f, cy + (y1 - info["h"] / 2) * f)
        return [(box, box)]
    if d["kind"] == "poses":
        out = []
        for q in [q for q in L.get("poses") or [] if isinstance(q, dict)]:
            pic = q.get("pic", ""); pic = pic if os.path.exists(str(pic)) else d["pic"] if _base(pic) == _base(d["pic"]) else os.path.join(os.path.dirname(d["pic"]), os.path.basename(str(pic)))
            qi = _info(pic, "green" if q.get("green") else "magenta" if q.get("magenta") else None) if os.path.exists(pic) else info
            f = _num(q.get("size"), .7) * H / max(1, qi["h"]); to = _pt(q.get("to")) or [.5, .92]; foot = _pt(q.get("foot")) or [.5, .97]
            fx, fy = foot[0] * qi["w"], foot[1] * qi["h"]; x0, y0, x1, y1 = qi["bbox"]
            box = (to[0] * W + (x0 - fx) * f, to[1] * H + (y0 - fy) * f, to[0] * W + (x1 - fx) * f, to[1] * H + (y1 - fy) * f)
            mid = (box[0] + box[2]) / 2; hw = qi["head_w"] * f / 2
            out.append((box, _face_of(d, box) if L.get("towers") else (mid - hw, box[1], mid + hw, box[1] + 2 * hw)))
        return out
    m = _measure(d, _pt((P.get("cam") or {}).get("at")) or [.5, .5], 1.0)
    if L.get("towers"): return [(m["bbox"], _face_of(d, m["bbox"]))]
    hw = m["head_w"] / 2; ex, ey = m["eyes"]
    return [(m["bbox"], (ex - hw, m["bbox"][1], ex + hw, ey + 1.2 * hw))]


def _face_of(d, box):
    """The face of a being that stands behind: by the run of its head at the eyes, placed in its box on the screen."""
    a0, b0, a1, _b1 = d["info"]["bbox"]; ex, ey = d["eyes_share"]; run, top = _head(d); f = (box[2] - box[0]) / max(1, a1 - a0)
    x, y = box[0] + (ex - a0) * f, box[1] + (ey - b0) * f
    return (x - run * f / 2, box[1] + (top - b0) * f, x + run * f / 2, y + .6 * run * f)


def _lost(P, shot, fields, folder):
    """Who this upright view loses, one plain sentence each; [] when everybody who matters is whole in it."""
    descs = _descs(P, shot, fields, folder); cam = _cam(P, shot); out = []
    there = _pics_in(P.get("layers"), set())
    who = P.get("who") if isinstance(P.get("who"), list) else _named(shot, fields)
    out += [f"{name} is not in the picture" for name, pic, _kind in who if pic not in there]
    if any(isinstance(L, dict) and "force" in L for L in shot.get("layers") or []) and not any(d["kind"] == "force" for d in descs):
        out.append("the force is not in the picture")
    things = [d for d in descs if d["kind"] in ("alive", "face", "poses", "thing") and d["pic"]]
    close = len(things) == 1 and things[0]["kind"] == "face"      # a deliberate close look at one face, the shot naming one being only
    faces = []
    for d in things:
        near = _num(d["plan"].get("near"), .6); got = _seen_boxes(P, d); name = d["name"] or _base(d["pic"])
        for whole, face in got:
            if close:
                ex, ey = _views_of_box(P, cam, near, _measure(d, [.5, .5], 1.0)["eyes"] * 2)[1][:2]
                if not (KEEP_L <= ex <= KEEP_R and 0 <= ey <= KEEP_FOOT): out.append(f"{name} is outside the picture")
                continue
            tower = d["plan"].get("towers")      # it stands behind: its face is held, and the hand that acts; legs and an idle arm may leave
            box = face if d["kind"] == "face" or tower else whole
            if tower and d["kind"] == "poses":
                tip = _reach(d, tower) * (whole[2] - whole[0]) / max(1, d["info"]["bbox"][2] - d["info"]["bbox"][0])
                x = (face[0] + face[2]) / 2 + tower * tip
                if not KEEP_L - 3 <= x <= KEEP_R + 3: out.append(f"{name} is outside the picture or cut")
            if any(v[0] < KEEP_L - 3 or v[2] > KEEP_R + 3 or v[3] > KEEP_FOOT + 3 or v[1] < -3 for v in _views_of_box(P, cam, near, box)):
                out.append(f"{name} is outside the picture or cut")
        if got:
            order = next(i for i, L in enumerate(P["layers"]) if L is d["plan"])
            faces.append((order, name, d["kind"], _views_of_box(P, cam, near, got[0][0])[1], _views_of_box(P, cam, near, got[0][1])[1]))
    for i, name, what, _whole, face in faces:
        fw, fh = face[2] - face[0], face[3] - face[1]      # of a face, what must stay seen: its eyes and mouth
        core = face if what == "thing" else (face[0] + .12 * fw, face[1] + .3 * fh, face[2] - .12 * fw, face[3] - .1 * fh)
        area = max(1.0, (core[2] - core[0]) * (core[3] - core[1]))
        covered = lambda b: max(0.0, min(core[2], b[2]) - max(core[0], b[0])) * max(0.0, min(core[3], b[3]) - max(core[1], b[1])) / area
        for j, _other, kind, whole, over in faces:
            if j <= i or kind == "thing": continue
            trunk = (whole[0] + .15 * (whole[2] - whole[0]), over[3], whole[2] - .15 * (whole[2] - whole[0]), whole[3])      # its head, and its body under the head
            if max(covered(over), covered(trunk)) > (.45 if what == "thing" else .08):
                out.append(f"{name} is hidden" if what == "thing" else f"the face of {name} is hidden"); break
    for d in descs:
        if d["kind"] == "force" and isinstance(d["plan"].get("path"), list) and d["plan"]["path"] and str(d["plan"].get("end") or "") != "at us":
            x, y = d["plan"]["path"][-1][:2]
            if not (KEEP_L / W - .003 <= x <= KEEP_R / W + .003 and y <= KEEP_FOOT / H + .003): out.append("the force ends outside the picture")
        if d["kind"] == "place" and _field(fields, d["name"]).get("moment") and _wide(d["pic"]):
            K = d["plan"].get("path") if d["plan"].get("pan") else None
            half = _wide(d["pic"]) / 2
            moving = [(p, q) for p, q in zip(K or [], (K or [])[1:]) if abs(q[1] - p[1]) > 1e-6]
            if not K or max(k[1] for k in K) * W - half > 1 or min(k[1] for k in K) * W + half < W - 1 or sum(q[0] - p[0] for p, q in moving) > .6 + 1e-6:
                out.append("a wide painted moment is seen through a narrow window")
    return list(dict.fromkeys(out))


RISE_ALONE = 1.12
def _wide(pic):
    """How many points wide a picture stands at the frame's height, when that is more than the frame holds; else 0."""
    if not pic or not os.path.exists(pic): return 0.0
    info = _info(pic); w = info["w"] * H / max(1, info["h"]) * 1.004
    return w if w > 1.15 * W else 0.0


def _pan(P, shot, fields, folder, said=None):
    """The narrow frame in a wide painting (RULES 62). A painted moment with two who matter: the view goes from the doer to the one who is hit, one move of at most 0.6 s, each of them in the middle; with one, it stays on that face;
    where nothing was said of its faces it goes from one end to the other. A place nobody stands in is travelled through towards its strongest part: standing still on a third of it, it was an empty wall or a crowd like a photograph."""
    named = any(isinstance(x, dict) and any(k in x for k in ("alive", "poses", "face", "thing", "stride", "carries", "force")) for x in ((said or shot or {}).get("layers") or []))      # somebody was meant to stand here: a lost picture is no empty place
    ds = _descs(P, shot, fields, folder); alone = not named and not any(d["kind"] not in ("place", "piece") for d in ds) and sum(d["kind"] == "place" for d in ds) == 1
    for d in ds:
        f = _field(fields, d["name"]); moment = bool(f.get("moment"))
        if d["kind"] != "place" or d["plan"].get("pan") or not (moment or alone) or not _wide(d["pic"]): continue
        L = d["plan"]; secs = float(P.get("secs") or 3.0); w = _wide(d["pic"]); pic = L["pic"]
        left, right = w / 2 / W, (W - w / 2) / W      # the picture's middle when its left end, its right end, fills the frame
        on_ = lambda p: _clamp(.5 + (.5 - p[0]) * w / W, right, left)      # where that middle stands when this part is in the middle of the frame
        one, two = _face_at(fields, d["name"], pic), _pt(f.get("face2"))
        if moment:
            hit_t, hit_at = None, None
            for h in shot.get("hits") or []:
                t, at = _hit_time_point(h)
                if t is not None and hit_t is None: hit_t = t - _num(shot.get("t0"), _num(shot.get("start"), 0.0)) if t > secs else t
                if at and hit_at is None: hit_at = at
            aim = _pt((shot or {}).get("look_at")) or _pt((said or {}).get("look_at"))
            if one and not two and aim and abs(aim[0] - one[0]) * w > .5 * W:      # RULES 76: what the view was told to look at lies outside the narrow frame round the face (a joke whose point nobody saw): first that and what is beyond it, then the face
                away = 1 if aim[0] > one[0] else -1; two = (aim[0] + away * .3 * W / w, aim[1])
            if one and (not two or abs(on_(one) - on_(two)) < .12): continue      # one face, or both fit: the picture stands round it (_place_set) and the camera moves
            if one:
                a, b = on_(two), on_(one)
                if hit_at and abs(hit_at[0] - two[0]) < abs(hit_at[0] - one[0]): a, b = b, a
                if _num(shot.get("t0"), _num(shot.get("start"), 1.0)) < .05: a, b = on_(one), on_(two)      # the film's first picture is the face that matters most: it decides whether anybody stays
            else: a, b = (right, left) if hit_at and hit_at[0] < .5 else (left, right)
            move = min(.6, .6 * secs); at = hit_t if hit_t is not None and 0 < hit_t <= secs else secs / 2 + move / 2
            t0 = _clamp(at - move, .1 * secs, max(.1 * secs, secs - move - .05)); keys = [(0.0, a), (round(t0, 3), a), (round(t0 + move, 3), b), (secs, b)]
        else:
            if secs < .9: continue
            b = on_(one or strongest(_resolve(pic, folder))); far = left if left - b >= b - right else right; go = min(abs(far - b), .5 * secs)
            if go < .1: continue
            a = b + go * (1 if far > b else -1); keys = [(0.0, a), (round(max(.6, secs - .15), 3), b), (secs, b)]
        L.clear(); L.update(pic=pic, near=0, fields=[], pin=[.5, .5], pan=True, path=[[t, x, .5, 1.004, 0.0] for t, x in keys])
        P["cam"] = {"push": [1.0, 1.0]}
    return P


def _tall_in(d, ow=1920, oh=1080):
    """How much of the wide picture's height the film gave a whole being (0 for a face or a thing: their size says nothing of theirs)."""
    L = d["plan"]; info = d["info"]; bh = info["bbox"][3] - info["bbox"][1]
    if d["kind"] == "poses":
        q = next((q for q in L.get("poses") or [] if isinstance(q, dict)), {})
        return _num(q.get("size"), .7) * bh / max(1, info["h"])
    if d["kind"] == "alive": return _num(L.get("size"), 1) * max(ow / info["w"], oh / info["h"]) * bh / oh
    return 0.0


def _ranks(wide, shot, fields, folder):
    """{picture: (mighty by name, its height in the wide picture)} of the beings: who fills the top when they cannot stand side by side."""
    out = {}
    if isinstance(wide, dict):
        for d in _descs(wide, shot, fields, folder):
            if d["kind"] in ("alive", "face", "poses") and d["pic"]:
                out[_base(d["pic"])] = (bool(MIGHTY.search(str(d["name"]).replace("_", " "))), _tall_in(d))
    for name, pic, _kind in _named(shot, fields):
        out.setdefault(pic, (bool(MIGHTY.search(name.replace("_", " "))), 0.0))
    return out


def _shrunk(P, shot, fields, folder, ranks):
    """True when the upright view draws the one the film made bigger or mightier smaller than the other."""
    got = []
    for d in _descs(P, shot, fields, folder):
        if d["kind"] in ("alive", "poses") and d["pic"] and _base(d["pic"]) in ranks:
            box = _seen_boxes(P, d)
            if box: got.append((ranks[_base(d["pic"])], box[0][0][3] - box[0][0][1]))
    return any((ra[1] >= 1.3 * rb[1] > 0 or (ra[0] and not rb[0] and ra[1] >= rb[1])) and ha < hb for ra, ha in got for rb, hb in got)


def _parts(d):
    """[(pose, its picture's measure, its box from its own foot point, in its own pixels)] of a being in poses."""
    out = []
    for q in [q for q in d["plan"].get("poses") or [] if isinstance(q, dict)]:
        pic = str(q.get("pic", "")); pic = pic if os.path.exists(pic) else os.path.join(os.path.dirname(d["pic"]), os.path.basename(pic))
        qi = _info(pic, "green" if q.get("green") else "magenta" if q.get("magenta") else None) if os.path.exists(pic) else d["info"]
        foot = _pt(q.get("foot")) or [.5, .97]; fx, fy = foot[0] * qi["w"], foot[1] * qi["h"]; a0, b0, a1, b1 = qi["bbox"]
        out.append((q, qi, (a0 - fx, b0 - fy, a1 - fx, b1 - fy)))
    return out


def _span(d):
    """(width, height) in picture pixels of a being, all its poses together."""
    if d["kind"] == "poses" and (got := _parts(d)):
        return max(r[2] for *_x, r in got) - min(r[0] for *_x, r in got), max(r[3] for *_x, r in got) - min(r[1] for *_x, r in got)
    x0, y0, x1, y1 = d["info"]["bbox"]
    return x1 - x0, y1 - y0


def _fit(d, x0, y0, x1, y1, top_h=None):
    """One being laid as large as the region takes it, standing on its lower edge in its middle. -> its height on the screen."""
    L = d["plan"]; info = d["info"]; rx, rw, rh = (x0 + x1) / 2, x1 - x0, y1 - y0
    if d["kind"] == "poses":
        parts = _parts(d)
        if not parts: return None
        ux0, uy0 = min(r[0] for *_x, r in parts), min(r[1] for *_x, r in parts); ux1, uy1 = max(r[2] for *_x, r in parts), max(r[3] for *_x, r in parts)
        f = min(rw / max(1, ux1 - ux0), rh / max(1, uy1 - uy0), top_h / max(1, uy1 - uy0) if top_h else 1e9)
        for q, qi, _r in parts:
            q["size"] = f * qi["h"] / H; q["to"] = [(rx - (ux0 + ux1) / 2 * f) / W, (y1 - uy1 * f) / H]
        L.pop("stride", None)
        return (uy1 - uy0) * f
    a0, b0, a1, b1 = info["bbox"]; ex, ey = d["eyes_share"]
    if d["kind"] == "face": hw = info["head_w"] / 2; box = (ex - hw, b0, ex + hw, min(b1, ey + 1.2 * hw))
    else: box = info["bbox"]
    f = min(rw / max(1, box[2] - box[0]), rh / max(1, box[3] - box[1]), top_h / max(1, box[3] - box[1]) if top_h else 1e9)
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    anchor = (ex, ey) if d["kind"] in ("alive", "face") else ((a0 + a1) / 2, (b0 + b1) / 2)
    _living_set(L, d, (rx + (anchor[0] - cx) * f, y1 - (box[3] - box[1]) * f / 2 + (anchor[1] - cy) * f), f, [.5, .5], 1.0)
    return (box[3] - box[1]) * f


# ------------------------------------------------------------------ staged: on the ground, in depth
def _head(d):
    """(width of the head, its top row) in picture pixels: the run of the figure at its eyes, so arms spread wide are no head."""
    info = d["info"]; ex, ey = d["eyes_share"]; top, run = info["bbox"][1], info["head_w"]
    try:
        import numpy as np
        from PIL import Image
        with Image.open(d["pic"]) as im: a = np.array(im.convert("RGBA"))
        if a[:, :, 3].min() < 250: mask = a[:, :, 3] > 96
        else:
            r, g, b = (a[:, :, i].astype(float) for i in range(3)); ground = (d.get("field") or {}).get("ground")
            mask = ((np.minimum(r, b) - g) if ground == "magenta" else (g - np.maximum(r, b))) <= 28
        row = mask[int(_clamp(ey, 0, mask.shape[0] - 1))]; x = int(_clamp(ex, 0, mask.shape[1] - 1))
        if row[x]:
            gaps = np.where(~row)[0]
            left, right = gaps[gaps < x], gaps[gaps > x]
            run = (right[0] if len(right) else len(row)) - (left[-1] + 1 if len(left) else 0)
        rows = np.where(mask[:, x])[0]
        if len(rows): top = int(rows[0])
    except Exception:
        pass
    return max(1, min(run, info["head_w"])), top


def _reach(d, side):
    """How far, in picture pixels from the eyes, the figure reaches to one side above its lowest third: the acting hand on that side."""
    try:
        import numpy as np
        from PIL import Image
        info = d["info"]; y0, y1 = info["bbox"][1], info["bbox"][3]; ex = d["eyes_share"][0]; far = 0.0
        for q, qi, _r in _parts(d):
            pic = str(q.get("pic", "")); pic = pic if os.path.exists(pic) else os.path.join(os.path.dirname(d["pic"]), os.path.basename(pic))
            with Image.open(pic) as im: a = np.array(im.convert("RGBA"))[:, :, 3]
            a0, b0, a1, b1 = qi["bbox"]; cut = a[b0:b0 + max(1, (b1 - b0) * 2 // 3), a0:a1] > 96
            xs = np.where(cut.any(axis=0))[0]
            if not len(xs): continue
            tip = a0 + (xs.max() if side > 0 else xs.min()); mid = (a0 + a1) / 2 + (ex - (info["bbox"][0] + info["bbox"][2]) / 2)
            far = max(far, (tip - mid) * side)
        return far
    except Exception:
        x0, _y0, x1, _y1 = d["info"]["bbox"]
        return (x1 - x0) / 2


def _wide_x(wide, shot, fields, folder):
    """{picture: where the being stands in the wide picture, -.5 to .5}: who looks or strikes which way."""
    out = {}
    if isinstance(wide, dict):
        for d in _descs(wide, shot, fields, folder):
            L = d["plan"]
            if d["kind"] == "poses":
                to = _pt(next((q for q in L.get("poses") or [] if isinstance(q, dict)), {}).get("to"))
                if to: out[_base(d["pic"])] = to[0] - .5
            elif d["kind"] == "alive": out[_base(d["pic"])] = _num((L.get("shift") or [0, 0])[0], 0.0)
    return out


def _horizon(P, folder):
    """The row of the upright place where its ground begins: the strongest level edge of its middle; .66 of the height where none shows."""
    try:
        import numpy as np
        from PIL import Image
        L = next(L for L in P["layers"] if isinstance(L, dict) and isinstance(L.get("pic"), str) and not L.get("near"))
        with Image.open(_resolve(L["pic"], folder)) as im: a = np.array(im.convert("RGB"), float)
        h, w = a.shape[:2]; f = max(W / w, H / h) * _num(L.get("size"), 1); oy = H / 2 + _num((L.get("shift") or [0, 0])[1], 0) * W - h * f / 2
        edge = np.abs(np.diff(a.mean(axis=1), axis=0)).sum(axis=1)
        rows = [(edge[y], oy + (y + 1) * f) for y in range(len(edge)) if .45 * H <= oy + (y + 1) * f <= .8 * H]
        best, at = max(rows)
        if best > 4 * float(np.median(edge)) + 6: return at
    except Exception:
        pass
    return .66 * H


def _behind(m, others, side, horizon):
    """THE MIGHTY ONE STANDS ON THE GROUND BEHIND: its face in the upper third and as large as it may be, its body filling the middle, its legs and an idle arm free to
    leave; the small ones stand low in front, whole, at the side it looks to. -> True when all of it can be so."""
    info = m["info"]; a0, b0, a1, b1 = info["bbox"]; ex, ey = m["eyes_share"]; run, top = _head(m)
    hand = _reach(m, side) if m["kind"] == "poses" else 0.0      # a standing figure does nothing with a hand; one in poses acts
    span = KEEP_R - KEEP_L - 24
    f = min(.52 * W / run, span / max(1.0, run / 2 + max(hand, run / 2)))
    for _go in range(12):
        lowest = (ey - top) * f + 60
        highest = max(H / 3, min(.4 * H, horizon + 50 - (b1 - ey) * f))      # the upper third; a little lower only where a figure held small by its hand would float
        eye_y = _clamp(KEEP_FOOT + 40 - (b1 - ey) * f, lowest, max(lowest, highest))
        chin = eye_y + .75 * run * f; h_s = min(.34 * H, FOOT - chin - 20)
        if h_s >= .2 * H and eye_y <= highest: break
        f *= .92
    else: return False
    if eye_y + (b1 - ey) * f < horizon + 40: return False      # too short a figure to stand with its face up there
    half = run / 2 * f; lo, hi = KEEP_L + 12 + (hand * f if side < 0 else half), KEEP_R - 12 - (hand * f if side > 0 else half)
    lo, hi = max(lo, KEEP_L + 12 + half), min(hi, KEEP_R - 12 - half)
    if lo > hi: return False
    at = _clamp(W / 2 - side * 130, lo, hi)
    if m["kind"] == "poses":
        for q, qi, _r in _parts(m):
            c0, d0, c1, _d1 = qi["bbox"]; foot = _pt(q.get("foot")) or [.5, .97]
            mx, my = (c0 + c1) / 2 + (ex - (a0 + a1) / 2), d0 + (ey - b0)      # this pose's eyes, by its own box
            q["size"] = f * qi["h"] / H; q["to"] = [(at - (mx - foot[0] * qi["w"]) * f) / W, (eye_y - (my - foot[1] * qi["h"]) * f) / H]
        m["plan"].pop("stride", None)
    else: _living_set(m["plan"], m, (at, eye_y), f, [.5, .5], 1.0)
    m["plan"].update(near=.3, towers=side)
    edge = {1: KEEP_R - 12, -1: KEEP_L + 12}
    for k, d in enumerate(others):      # the first at the side it looks to, a second at the other: the middle of the big body stays free
        s = side if k % 2 == 0 else -side; w_, h_ = _span(d); tall = min(h_s, (KEEP_R - KEEP_L) * .4 * h_ / max(1, w_)); wide = w_ * tall / max(1, h_)
        if tall < .2 * H - 1: return False
        x0 = edge[s] - wide if s > 0 else edge[s]
        _fit(d, x0, FOOT - tall, x0 + wide, FOOT); edge[s] -= s * (wide + 12)
        d["plan"]["near"] = .5
    return True


def _two_alike(near, far, side, horizon):
    """TWO ALIKE, BOTH ON THE GROUND: the near one large and low at its side, the other smaller and higher toward the horizon at the other. side = where the near one stands."""
    wn, hn = _span(near); wf, hf = _span(far); span = KEEP_R - KEEP_L - 24
    feet = _clamp(horizon + 50, .55 * H, FOOT - 130)
    tall_n = .62 * H
    for _go in range(14):
        tall_f = .55 * tall_n; wide_n, wide_f = wn * tall_n / max(1, hn), wf * tall_f / max(1, hf)
        if wide_n + wide_f <= span: break
        tall_n *= .94
    if wide_n + wide_f > span or tall_n < .36 * H or feet - tall_f > H * .5: return None
    xn = KEEP_L + 12 if side < 0 else KEEP_R - 12 - wide_n
    xf = KEEP_R - 12 - wide_f if side < 0 else KEEP_L + 12
    _fit(near, xn, FOOT - tall_n, xn + wide_n, FOOT); _fit(far, xf, feet - tall_f, xf + wide_f, feet)
    near["plan"]["near"], far["plan"]["near"] = .6, .3
    return (xn + wide_n / 2, FOOT - .45 * tall_n), (xf + wide_f / 2, feet - .55 * tall_f)


def _stage(P0, wide, shot, fields, folder, ranks):
    """The beings staged in depth instead of one over the other. -> the new plan, or None where this cannot be (a close face, somebody missing, nobody clearly placed)."""
    P = copy.deepcopy(P0); P.pop("cuts", None)
    descs = _descs(P, shot, fields, folder)
    beings = [d for d in descs if d["kind"] in ("alive", "face", "poses") and d["pic"]]
    there = _pics_in(P["layers"], set())
    if len(beings) < 2 or any(d["kind"] == "face" for d in beings) or any(pic not in there for _n, pic, _k in P.get("who") or []): return None
    rank = {id(d): ranks.get(_base(d["pic"]), (False, 0.0)) for d in beings}
    order = sorted(beings, key=lambda d: rank[id(d)], reverse=True); first, rest = order[0], order[1:]
    mighty = (rank[id(first)][0] and not any(rank[id(d)][0] for d in rest)) or rank[id(first)][1] >= 1.8 * max(rank[id(d)][1] for d in rest) > 0      # a size word or two is no giant
    xs = _wide_x(wide, shot, fields, folder); x_of = lambda d: xs.get(_base(d["pic"]), 0.0)
    horizon = _horizon(P, folder); P["cam"] = {"push": [1.0, 1.0]}
    for d in descs:
        if d["kind"] == "place" and not d["plan"].get("pan"): _place_set(d["plan"], d, fields, folder, (W / 2, 620), [.5, .5], 1.0)
        if d["kind"] == "change": _change_set(d["plan"], d, fields, folder, (W / 2, 620), [.5, .5], 1.0)
    horizon = _horizon(P, folder); ways = [d for d in descs if d["kind"] == "thing" and isinstance(d["plan"].get("path"), list)]
    ends = None
    if mighty:
        side = 1 if sum(x_of(d) for d in rest) / len(rest) > x_of(first) else -1
        if not _behind(first, rest, side, horizon): return None
        ordered = [first] + rest
    elif len(beings) == 2:
        near, far = sorted(beings, key=lambda d: (bool(d.get("speaks")), d["kind"] == "poses", rank[id(d)][1]), reverse=True)
        side = -1 if x_of(near) <= x_of(far) else 1
        ends = _two_alike(near, far, side, horizon)
        if not ends: return None
        ordered = [far, near]
    else: return None
    for d in ways:      # the thrown thing flies on the line between the two, or between the mighty one's middle and the small one
        L = d["plan"]; a0, b0, a1, b1 = d["info"]["bbox"]; secs = max(.01, _num(P.get("secs"), 3.0))
        a, b = ends if ends else ((W / 2, .52 * H), (W / 2, .62 * H))
        if (L["path"][-1][1] - L["path"][0][1]) * (b[0] - a[0]) < 0: a, b = b, a
        for k in L["path"]:
            u = _clamp(k[0] / secs, 0.0, 1.0); size = min(k[3], 200 * d["info"]["h"] / max(1, b1 - b0) / H)
            k[1], k[2], k[3] = (a[0] + (b[0] - a[0]) * u) / W, (a[1] + (b[1] - a[1]) * u) / H, size
    # drawn from the back: the mighty or the far one first, what travels last
    seen = dict(zip(map(id, P["layers"]), _aligned(P, shot, fields)["layers"]))
    movers = [d["plan"] for d in ordered]; slots = [i for i, L in enumerate(P["layers"]) if any(L is x for x in movers)]
    for i, L in zip(slots, movers): P["layers"][i] = L
    for d in ways:
        P["layers"].remove(d["plan"]); P["layers"].append(d["plan"])
    P["seen"] = dict(shot, layers=[seen[id(L)] for L in P["layers"]]); P["apart"] = True
    PS.check(P)
    return P


def _apart(P0, shot, fields, folder, ranks):
    """ABOVE AND BELOW: the bigger or mightier one fills the top, the others stand at the bottom; the place behind may be cut, people and deeds never. Whoever the composed
    view lost is laid in from his own painting. -> the new plan (its "seen" shot names its layers), or None when there is nobody to lay."""
    P = copy.deepcopy(P0); P.pop("cuts", None)
    slayers = {id(d["plan"]): d["shot"] for d in _descs(P, shot, fields, folder)}
    seen = [slayers.get(id(L)) or {} for L in P["layers"]]
    there = _pics_in(P["layers"], set())
    for name, pic, kind in P.get("who") or []:
        path = _resolve(_field(fields, name).get("pic", ""), folder)
        if pic in there or not path or not os.path.exists(path): continue
        P["layers"].append(PS.living(path, near=.6)); seen.append({"face" if kind == "face" else "thing" if kind == "thing" else "alive": name}); there.add(pic)
    shot = dict(shot, layers=seen)
    descs = _descs(P, shot, fields, folder)
    beings = [d for d in descs if d["kind"] in ("alive", "face", "poses") and d["pic"]]
    things = [d for d in descs if d["kind"] == "thing" and d["pic"] and not isinstance(d["plan"].get("path"), list)]
    rank = lambda d: ranks.get(_base(d["pic"]), (False, 0.0))
    tall = lambda d: 1.0 if d["kind"] == "face" else rank(d)[1]      # a close face is as much of the picture as the film gives anybody
    most = max([tall(d) for d in beings] or [0.0])
    beings.sort(key=lambda d: (rank(d)[0], tall(d) >= .85 * most, bool(d.get("speaks")), tall(d)), reverse=True)
    members = beings + things
    if not members: return None
    if any(isinstance(d["plan"].get("stride"), dict) and d["plan"]["stride"].get("planted") for d in beings): return None      # RULES 9, 17: a runner is not laid into a box: his run and his surface stand
    ways = [d for d in descs if d["kind"] == "thing" and d["pic"] and isinstance(d["plan"].get("path"), list)]
    L_, R_, TOP, MID, BOT = KEEP_L + 14, KEEP_R - 14, 100, 780 if ways else 900, 1500
    LOW = MID + 280 if ways else MID + 40      # what travels has a band of its own between them, so it covers nobody and nobody covers it
    bust = beings[0] if len(beings) == 1 and beings[0]["kind"] == "face" and beings[0]["info"]["bbox"][3] >= .9 * beings[0]["info"]["h"] and (things or ways) and not (things and ways) else None
    if bust is not None and any(isinstance(d["plan"]["path"][0], (list, tuple)) and d["plan"]["path"][-1][2] - d["plan"]["path"][0][2] > .3 for d in ways): return None      # RULES 77: what falls down comes down behind the face, as the composed view has it; stopped above the head it hung in the air
    if bust is not None: MID, LOW = TOP - 20, int(.46 * H)      # RULES 70: a close-up that ends at the chest stands on the picture's lower edge, what it looks at is above it: laid into the upper half it hung in the air
    if bust is not None: members = things
    if bust is not None: regions = [(L_ + k * (R_ - L_) / max(1, len(things)), TOP, L_ + (k + 1) * (R_ - L_) / max(1, len(things)) - 12, LOW - 20) for k in range(len(things))]
    elif len(members) == 1: regions = [(L_, TOP, R_, MID if ways else BOT)]
    else:
        n = len(members) - 1; w = (R_ - L_ - 24 * (n - 1)) / n
        regions = [(L_, TOP, R_, MID)] + [(L_ + k * (w + 24), LOW, L_ + k * (w + 24) + w, BOT) for k in range(n)]
    P["cam"] = {"push": [1.0, 1.0]}; top_h = None
    if bust is not None:
        b0, b1 = bust["info"]["bbox"][1], bust["info"]["bbox"][3]; f = (1.08 * H - LOW) / max(1, b1 - b0)
        _living_set(bust["plan"], bust, (W / 2, LOW + (bust["eyes_share"][1] - b0) * f), f, [.5, .5], 1.0); members = members + [bust]; regions = regions + [None]
    for d, region in zip(members, regions):
        if region is None: continue
        tall = _fit(d, *region, top_h if bust is None else None)
        if tall is None: continue
        if top_h is None: top_h = .75 * tall      # the small one stays the smaller
    for d in descs:
        L = d["plan"]
        if d["kind"] == "place" and not L.get("pan"): _place_set(L, d, fields, folder, (W / 2, 620), [.5, .5], 1.0)
        if d["kind"] == "change": _change_set(L, d, fields, folder, (W / 2, 620), [.5, .5], 1.0)
        if d["kind"] == "thing" and isinstance(L.get("path"), list):      # the acting thing keeps its way, all of it inside
            a0, b0, a1, b1 = d["info"]["bbox"]
            for k in L["path"]:
                size = min(k[3], .3 * W * d["info"]["h"] / max(1, a1 - a0) / H, 230 * d["info"]["h"] / max(1, b1 - b0) / H)
                if bust is not None: size = min(.72 * W * d["info"]["h"] / max(1, a1 - a0) / H, .34 * d["info"]["h"] / max(1, b1 - b0))      # above a close-up the thing is the deed: as large as its half takes it
                hw, hh = (a1 - a0) * size * H / d["info"]["h"] / 2, (b1 - b0) * size * H / d["info"]["h"] / 2
                k[1], k[2], k[3] = _clamp(k[1] * W, L_ + hw, R_ - hw) / W, (min(k[2] * H, LOW - 10 - hh) if bust is not None else _clamp(k[2] * H, MID + 20 + hh, LOW - 10 - hh)) / H, size
        if d["kind"] == "force" and isinstance(L.get("path"), list) and L["path"]:
            L["path"][-1][0] = _clamp(L["path"][-1][0], KEEP_L / W, KEEP_R / W); L["path"][-1][1] = _clamp(L["path"][-1][1], 0, KEEP_FOOT / H)
    # the top one is drawn first: the small one stands in front of whatever of the big one reaches down
    slots = [i for i, L in enumerate(P["layers"]) if any(L is d["plan"] for d in members)]
    ordered = [d["plan"] for d in members]; names = {id(L): s for L, s in zip(P["layers"], seen)}
    for i, L in zip(slots, ordered): P["layers"][i] = L
    P["seen"] = dict(shot, layers=[names.get(id(L)) or {} for L in P["layers"]]); P["apart"] = True
    PS.check(P)
    return P


def _front(P0, shot, fields, folder, hidden):
    """A smaller figure that stands behind the first one's head steps in front of him, low: below his face, the big one stays as he was. -> the new plan."""
    P = copy.deepcopy(P0); cam = _cam(P, shot); at = _pt(cam.get("at")) or [.5, .5]; zmid = _zmid(cam)
    moved = [d for d in _descs(P, shot, fields, folder) if d["kind"] in ("alive", "poses") and d["pic"] and (d["name"] or _base(d["pic"])) in hidden]
    if not moved: return None
    for d in moved:
        x = (_measure(d, at, zmid)["eyes"][0]); h = .30 * H; half = 1.05 * _half(d, h); x = _clamp(x, KEEP_L + half, max(KEEP_L + half, KEEP_R - half))
        ey = FOOT - (1 - d.get("eye_rel", .18)) * h
        if d["kind"] == "poses": _poses_set(d["plan"], d, (h, FOOT, ey, x), at, zmid)
        else: _living_set(d["plan"], d, (x, ey), h / max(1, d["info"]["bbox"][3] - d["info"]["bbox"][1]), at, zmid)
        d["plan"]["near"] = max(_num(d["plan"].get("near"), .5), .5)
    front = [d["plan"] for d in moved]; seen = dict(zip(map(id, P["layers"]), _aligned(P, shot, fields)["layers"]))
    last = max(i for i, L in enumerate(P["layers"]) if "piece" not in L)
    P["layers"] = [L for i, L in enumerate(P["layers"]) if i <= last and L not in front] + front + [L for L in P["layers"][last + 1:] if L not in front]
    P["seen"] = dict(shot, layers=[seen[id(L)] for L in P["layers"]])
    PS.check(P)
    return P


def _everybody(made, wide, shot, fields, folder):
    """The composed view held to the rule, laid again once above and below when it loses somebody or draws the mightier one small."""
    named = shot; shot = _aligned(made, named, fields)
    made = _pan(made, shot, fields, folder, named)
    made["who"] = _who(wide, named, fields, folder)
    ranks = _ranks(wide, named, fields, folder)
    lost = _lost(made, shot, fields, folder)
    if lost and all(x.startswith("the face of ") and x.endswith(" is hidden") for x in lost) and not _shrunk(made, shot, fields, folder, ranks):
        other = _front(made, shot, fields, folder, {x[len("the face of "):-len(" is hidden")] for x in lost})
        if other is not None and not _lost(other, other["seen"], fields, folder) and not _shrunk(other, other["seen"], fields, folder, ranks): return other
    if lost or _shrunk(made, shot, fields, folder, ranks):
        try:      # staged in depth first; one over the other only where that cannot hold everybody
            other = _stage(made, wide, shot, fields, folder, ranks)
            if other is not None and not _lost(other, other["seen"], fields, folder): return other
        except Exception as e: _warn(f"an upright view could not be staged in depth ({type(e).__name__}: {str(e)[:120]})")
        try: other = _apart(made, shot, fields, folder, ranks)
        except Exception as e:
            _warn(f"an upright view could not be laid above and below ({type(e).__name__}: {str(e)[:120]})"); other = None
        if other is not None and (len(_lost(other, other["seen"], fields, folder)) < len(lost) or not _lost(other, other["seen"], fields, folder)):
            return other
    made["seen"] = shot
    return made


def _warn(words):
    from whatifs import core
    core.log(words, "WARN")


# ------------------------------------------------------------------ building a plan, and the last safe one
def _lid(v, fallback=None):
    p = _avg_pt(v)
    if p: return [[p[0] - .03, p[1]], list(p), [p[0] + .03, p[1]]]
    if isinstance(v, (list, tuple)) and v and all(_pt(x) for x in v): return [list(x) for x in v]
    return fallback


def _pp_files(shot, fields, folder):
    out = {}
    for L in (shot or {}).get("layers") or []:
        if not isinstance(L, dict): continue
        names = []
        for k in ("place", "alive", "face", "thing", "force"):
            if isinstance(L.get(k), str):
                names.append(L[k])
                if k == "force": names += [r for r in ("front", "body", "close", "word", "pieces") if r in (fields or {})]
        if isinstance(L.get("poses"), list): names += [x for x in L["poses"] if isinstance(x, str)]
        if isinstance(L.get("change"), dict):
            for k in ("from", "to"):
                v = L["change"].get(k)
                if isinstance(v, str): names.append(v)
        for name in names:
            f = _field(fields, name); rec = {"pic": _resolve(f.get("pic", ""), folder) or f.get("pic", ""), "ground": f.get("ground") or "none"}
            eyes = f.get("eyes")
            if isinstance(eyes, list) and eyes and isinstance(eyes[0], dict) and any(k in eyes[0] for k in ("up", "low", "upper", "lower")):
                rec["eyes"] = [{"up": _lid(e.get("up") or e.get("upper")), "low": _lid(e.get("low") or e.get("lower")), "skin": _avg_pt(e.get("skin")) or [.5, .4]}
                               for e in eyes if isinstance(e, dict)]
            elif isinstance(eyes, dict):
                lids = []
                for v in eyes.values():
                    if isinstance(v, dict):
                        up, low = _avg_pt(v.get("upper") or v.get("up")), _avg_pt(v.get("lower") or v.get("low"))
                        if up and low: lids.append({"up": _lid(up), "low": _lid(low), "skin": [(up[0] + low[0]) / 2, (up[1] + low[1]) / 2]})
                if lids: rec["eyes"] = lids
            elif isinstance(eyes, list):
                lids = []
                for e in eyes:
                    p = _avg_pt(e)
                    if p: lids.append({"up": _lid(p), "low": _lid(p), "skin": list(p)})
                if lids: rec["eyes"] = lids
            m = _mouth_c(f)
            if m: rec["mouth"] = m
            ch = _pt(f.get("chest"))
            if ch: rec["chest"] = ch
            hair = f.get("hair")
            if isinstance(hair, list) and hair and all(_pt(x) for x in hair): rec["hair"] = {"still": [list(x) for x in hair]}
            elif isinstance(hair, dict): rec["hair"] = hair
            out[name] = rec
    return out


def _build_plan(shot, fields, folder):
    shot = shot if isinstance(shot, dict) else {}
    built = {"n": shot.get("n") if isinstance(shot.get("n"), int) else 1, "secs": _shot_secs(shot),
             "layers": copy.deepcopy(shot.get("layers") or []),
             "camera": shot.get("camera") if shot.get("camera") in _PP.CAMERAS else "push",
             "words": _speaker(shot)}
    for k in ("size", "held", "tremble", "light", "blink"):
        if k in shot: built[k] = copy.deepcopy(shot[k])
    if built.get("camera") in _PP.NEW_CAMERAS:
        for k in ("look_at", "hits", "t0"):
            if k in shot: built[k] = copy.deepcopy(shot[k])
    return _PP.plan(built, _pp_files(shot, fields, folder))


def _safe_plan(shot, fields, folder):
    """The being alone on its place, slow push; a place alone if no being's picture stands, a drawn sky if nothing stands; a shot naming pictures none of which exists raises."""
    secs = _shot_secs(shot); layers = []; wanted = []
    raw_layers = (shot or {}).get("layers") or [] if isinstance(shot, dict) else []
    asked_sky = any(isinstance(L, dict) and L.get("piece") == "sky" for L in raw_layers)
    place_pic = being_pic = ""; change_pair = None
    for L in raw_layers:
        if not isinstance(L, dict): continue
        if not place_pic and isinstance(L.get("place"), str):
            place_pic = _resolve(_field(fields, L["place"]).get("pic", ""), folder); wanted.append(f"place '{L['place']}'")
        if not change_pair and isinstance(L.get("change"), dict):
            ch = L["change"]
            def _ch_pic(v):
                if isinstance(v, dict) and isinstance(v.get("pic"), str): return _resolve(v["pic"], folder)
                if isinstance(v, str): return _resolve(_field(fields, v).get("pic", ""), folder)
                return ""
            pa, pb = _ch_pic(ch.get("from")), _ch_pic(ch.get("to"))
            for v in (ch.get("from"), ch.get("to")):
                if isinstance(v, str): wanted.append(f"picture '{v}'")
                elif isinstance(v, dict) and isinstance(v.get("pic"), str): wanted.append(f"picture '{v['pic']}'")
            if pa and pb and os.path.exists(pa) and os.path.exists(pb):
                change_pair = (pa, pb, ch.get("way", "left"), ch.get("at", 0.0), ch.get("secs", 0.6))
            elif pa: place_pic = pa
        if not being_pic:
            for k in ("alive", "face"):
                if isinstance(L.get(k), str):
                    being_pic = _resolve(_field(fields, L[k]).get("pic", ""), folder); wanted.append(f"being '{L[k]}'")
            if isinstance(L.get("poses"), list) and L["poses"]:
                being_pic = _resolve(_field(fields, str(L["poses"][0])).get("pic", ""), folder); wanted.append(f"being '{L['poses'][0]}'")
        if not being_pic and isinstance(L.get("thing"), str):
            being_pic = _resolve(_field(fields, L["thing"]).get("pic", ""), folder); wanted.append(f"thing '{L['thing']}'")
    found = ""
    for solid in (True, False) if not place_pic else ():      # a whole picture first: a cut-out being laid over is no place
        for name in sorted(fields or {}):
            if place_pic: break
            pic = _resolve(_field(fields, name).get("pic", ""), folder)
            if pic and os.path.exists(pic) and not _field(fields, name).get("moment"):
                inf = _info(pic, _field(fields, name).get("ground") if solid else None)
                if inf["w"] >= inf["h"] and not (solid and tuple(inf["bbox"]) != (0, 0, inf["w"], inf["h"])): place_pic, found = pic, name; break
    if change_pair:
        pa, pb, way, at, csecs = change_pair
        layers.append(PS.change(PS.place(pa), PS.place(pb), way, at, csecs))
    elif place_pic and os.path.exists(place_pic): layers.append(PS.place(place_pic))
    if being_pic and os.path.exists(being_pic): layers.append(PS.living(being_pic, near=.6, size=1, shift=(0, 0)))
    if not layers:
        if wanted and not asked_sky: raise ValueError(f"shot {(shot or {}).get('n') or '?'}: no painted picture for {', '.join(dict.fromkeys(wanted))}")
        layers = [PS.piece("sky", horizon=1.03)]
    plan = PS.film(layers, secs=secs, camera={"push": [1.02, 1.08]}, w=1920, h=1080, fps=60)
    try:
        seen = shot if isinstance(shot, dict) else {}
        if found and not change_pair: seen = dict(seen, layers=[{"place": found}] + [L for L in raw_layers if isinstance(L, dict) and "place" not in L])
        return _transform(plan, seen, fields, folder)
    except Exception:
        plan.update(w=W, h=H, fps=FPS); PS.check(plan); return plan


def _hit_time_point(h): return _PP._hit_time_point(h)


def _entries(plans, idx):
    entry = None
    if isinstance(plans, (list, tuple)) and 0 <= idx < len(plans): entry = plans[idx]
    elif isinstance(plans, dict): entry = plans.get(idx, plans.get(str(idx)))
    if isinstance(entry, list): return [e if isinstance(e, dict) else None for e in entry] or [None]
    return [entry if isinstance(entry, dict) else None]


STOOD = []      # the shots of the Short at hand drawn in their plainest form or as their place alone (K37: the film's record says so); emptied by its maker (scenecut)

def upright(plans, shots, fields, first, last, folder=None, dry=False):
    """The same shots composed anew for 1080 x 1920 (never a cropped wide picture): shot indices first..last-1 of a painted film.

    plans is script["painted"]["plans"] (one plan a shot, or a list of cuts a shot), shots its shots, fields its field pictures and points.
    Missing plans are built from the shots and fields; a shot that cannot be composed upright falls back to its plainest form, which is said in the log; whoever that loses is laid back in above and below (_everybody).
    What still loses somebody says so in report(). dry = for counting only: no picture is made finer.
    """
    global _DRY
    from whatifs import paintalive as PA
    plans = PA.bared(plans)      # RULES 81: staged from its beings, not from a wide view that was made one picture
    fields = fields or {}; shots = [s if isinstance(s, dict) else {} for s in (shots or [])]
    cut_off = lambda made: (made[0].pop("bridge", None), made[-1].pop("bridge_out", None)) if made else None      # a Short neither opens nor ends half covered
    try: first = int(first)
    except (TypeError, ValueError): first = 0
    try: last = int(last)
    except (TypeError, ValueError): last = len(shots)
    first, last = _clamp(first, 0, len(shots)), _clamp(last, 0, len(shots))
    out = []
    was, _DRY = _DRY, _DRY or dry
    try:
        for idx in range(first, last):
            whole = shots[idx]; es = _entries(plans, idx); cuts = whole.get("cuts") if isinstance(whole.get("cuts"), list) else []
            for n, entry in enumerate(es):
                shot = dict(whole, **cuts[n]) if len(cuts) == len(es) and isinstance(cuts[n], dict) else whole      # each view by its own layers and size
                try:
                    plan = entry if entry is not None else _build_plan(shot, fields, folder)
                    made = _transform(plan, shot, fields, folder)
                except Exception as e:
                    _warn(f"upright shot {idx + 1} could not be composed ({type(e).__name__}: {str(e)[:120]}): it is built again from its shot")
                    try: made = _build_plan(shot, fields, folder); made = _transform(made, shot, fields, folder)
                    except Exception as e2:
                        _warn(f"upright shot {idx + 1} could not be built either ({type(e2).__name__}: {str(e2)[:120]}): its plainest form is taken")
                        made = _safe_plan(shot, fields, folder)
                        if not dry: STOOD.append(idx + 1)
                made = _everybody(made, entry, shot, fields, folder); made["at"] = idx
                out.append(made)
        cut_off(out)
    finally: _DRY = was
    return out


def draw(plans, folder, wd, out):
    """The upright plans drawn (paintlive) to one silent mp4 at their own 30 a second: frames in wd, joined by ffmpeg."""
    import cv2, json, numpy as np
    from whatifs import facewhole as FW, finish as FIN, paintalive as PA, paintlive as PL, wordplace as WP
    os.makedirs(wd, exist_ok=True)
    frames = os.path.join(wd, "paint_frames"); os.makedirs(frames, exist_ok=True)
    n = 0
    lost, voice, good, faces = [], None, 0, []
    for P0 in plans or []:
        P = PA.there(copy.deepcopy(P0), folder); trim = P.pop("trim", None) or {}; fps_ = P.get("fps") or FPS      # what lies over a living picture is taken off here too
        count, base = max(1, int(round(P["secs"] * P["fps"]))), int(round(_num(trim.get("skip"), 0.0) * fps_))
        if _num(trim.get("whole"), 0.0) > 0: P["secs"] = float(trim["whole"])      # a cut shot keeps the clock of its whole shot
        mouth = _num(trim.get("at"), None)
        for L in P.get("layers") or []:
            if not isinstance(L, dict): continue
            subs = list(L["change"].values()) if isinstance(L.get("change"), dict) else []
            subs += list(L["split"]) if isinstance(L.get("split"), list) else []
            for sub in [L] + [q for q in subs if isinstance(q, dict)]:
                if isinstance(sub.get("pic"), str):
                    sub["pic"] = _resolve(sub["pic"], folder)
                    if (sub.get("green") or sub.get("magenta")) and _already_keyed(sub["pic"]):
                        sub.pop("green", None); sub.pop("magenta", None)
                if isinstance(sub.get("mask"), str): sub["mask"] = _resolve(sub["mask"], folder)
            if isinstance(L.get("pic"), str) and (L.get("green") or L.get("magenta")) and _already_keyed(L["pic"]):
                L.pop("green", None); L.pop("magenta", None)
            if isinstance(L.get("mask"), str): L["mask"] = _resolve(L["mask"], folder)
            for q in L.get("poses") or []:
                if isinstance(q, dict) and isinstance(q.get("pic"), str):
                    q["pic"] = _resolve(q["pic"], folder)
                    if (q.get("green") or q.get("magenta")) and _already_keyed(q["pic"]):
                        q.pop("green", None); q.pop("magenta", None)
                if isinstance(q, dict) and isinstance(q.get("mask"), str): q["mask"] = _resolve(q["mask"], folder)
        def lay(Q, k0, said=None):
            layers = PL.stage(Q, folder); FW.settle(Q, layers); WP.settle(Q, lambda n: PL.draw(Q, layers, n)); known = None
            try: known = FW.seen(Q, layers); faces.extend((n / fps_ + t - k0 / fps_, *q) for t, *q in known or () if -.3 <= t - k0 / fps_ <= count / fps_ + .3)
            except Exception as e: print(f"[WARN] where the faces of a view stand was not kept ({type(e).__name__}: {str(e)[:100]})", flush=True)
            for k in range(count):
                if said is not None: PF._apply_mouth(layers, voice, said + k / fps_, trim.get("calls"))
                im = PL.draw(Q, layers, k0 + k); cv2.imwrite(os.path.join(frames, f"f{n + k:05d}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 95])
                if known is None and k % max(1, int(fps_ // 2)) == 0: faces.extend(((n + k) / fps_, *q) for q in FW.rounds(np.clip(im, 0, 255).astype(np.uint8), 175))      # several things laid over each other: our people's heads by their colour
        try:
            if mouth is not None:
                from whatifs import paintfilm as PF
                if voice is None: voice = PF._voice_data(folder, {})
            lay(P, base, mouth if mouth is not None and voice.get("wave") is not None else None); good += 1
        except Exception as e:      # one broken shot costs that shot's motion, not the Short
            from whatifs.core import log, scrub
            log(f"painted Short: shot at frame {n} could not be drawn ({type(e).__name__}: {scrub(e)[:160]}); its place alone stands in", "WARN")
            lost.append(e); STOOD.append(n); ground = [L for L in P.get("layers") or [] if isinstance(L, dict) and isinstance(L.get("pic"), str) and not L.get("near")]
            try: lay(PS.film([PS.place(ground[0]["pic"]) if ground else PS.piece("sky")], secs=P["secs"], camera={"push": [1.02, 1.08]}, w=P["w"], h=P["h"], fps=P["fps"]), base)
            except Exception: raise e
        if FIN.on(): FIN.pictures(P, folder, frames, n, count, int(P["w"]), int(P["h"]))      # one light for this scene, before the next is drawn
        n += count
    if lost and not good:
        import shutil
        shutil.rmtree(frames, ignore_errors=True); raise lost[0]
    with open(out + FW.SEEN, "w", encoding="utf-8", newline="\n") as f: json.dump([[round(float(v), 4) for v in q] for q in faces], f)
    fps = plans[0].get("fps", FPS) if plans else FPS
    from whatifs import truecolour as TC
    words = ["-vf", TC.CODED, *TC.TAGS, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    made = lambda w: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{fps:g}", "-i", os.path.join(frames, "f%05d.jpg"), *w, out], check=True, timeout=1800, stderr=subprocess.PIPE)
    try: made(words)
    except subprocess.CalledProcessError as e:
        said = (e.stderr or b"").decode("utf-8", "replace") if isinstance(e.stderr, (bytes, type(None))) else str(e.stderr)
        from whatifs.core import log, scrub
        if not TC.cannot(said): log(f"the pictures of a Short could not be joined ({scrub(said)[-160:]})", "WARN"); raise
        log(f"a Short goes in {TC.NO_COLOURS} ({scrub(said)[-160:]})", "WARN"); made(TC.plain(words))
    import shutil
    shutil.rmtree(frames, ignore_errors=True)
    return out
