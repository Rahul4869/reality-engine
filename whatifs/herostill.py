"""Hero-still reels, per-character cinematic grammar and the courtroom composition (code only). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, json, math, os, subprocess
import numpy as np
import cv2
from whatifs.core import S, log, set_setting, FAKE

GRAMMAR = {"SKEPTIC": {"tilt": 6.0, "handheld": 2.5, "push": 0.10, "crop": 0.80, "grade": (0.92, 0.95, 1.12), "under": 0.18},
           "DIRECTOR": {"tilt": 0.0, "handheld": 0.0, "push": 0.05, "crop": 0.92, "grade": (1.10, 1.04, 0.90), "under": 0.0},
           "JUDGE": {"tilt": 0.0, "handheld": 0.0, "push": 0.0, "drift": 0.03, "crop": 0.95, "grade": (0.86, 1.00, 1.14), "under": 0.0},
           "WITNESS": {"tilt": 0.0, "handheld": 0.5, "push": 0.02, "crop": 0.9, "grade": (1.0, 0.95, 0.9), "under": 0.1}}

def grammar(speaker):
    """Render parameters for a speaker (BGR grade gains). The Characters tab's 'grammar_json' cell overrides the defaults when it is valid JSON."""
    g = dict(GRAMMAR.get(speaker, GRAMMAR["DIRECTOR"]))
    try:
        from whatifs import show as SHOW
        row = next((c for c in SHOW.characters() if c.get("speaker") == speaker), {})
        over = json.loads(row.get("grammar_json") or "{}")
        if isinstance(over, dict): g.update({k: v for k, v in over.items() if k in g})
    except Exception: pass
    return g

def apply_grammar(img, speaker, t):
    """One portrait / cutaway frame through the character's grammar. Deterministic in t. Never changes the image size."""
    g = grammar(speaker); h, w = img.shape[:2]
    jx = g["handheld"] * (math.sin(t * 7.3) + 0.5 * math.sin(t * 13.1)); jy = g["handheld"] * (math.cos(t * 6.1) + 0.5 * math.sin(t * 11.7))
    z = 1.0 / max(0.5, g["crop"]) * (1 + g["push"] * (0.5 - 0.5 * math.cos(min(t, 6.0) / 6.0 * math.pi)))
    dx = w * g.get("drift", 0.0) * math.sin(t * 0.4)
    M = cv2.getRotationMatrix2D((w / 2, h / 2), g["tilt"], z); M[0, 2] += jx + dx; M[1, 2] += jy
    out = cv2.warpAffine(img, M, (w, h), borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    out *= np.array(g["grade"], np.float32)[None, None, :]
    if g["under"]:                                                                  # underlight: the lower half brighter, the top darker
        ramp = np.linspace(1 - g["under"], 1 + g["under"], h, dtype=np.float32)[:, None, None]; out *= ramp
    return np.clip(out, 0, 255).astype(np.uint8)

def courtroom(set_img, portraits, speaker, t):
    """THEATER_STYLE = courtroom: the locked set with the bench (Rosa, top centre), the lectern (Grimm, left) and the defence table (Vale, right);
    a deterministic cut: the speaking character is shown large (grammar applied), the others small in place."""
    H, W = set_img.shape[:2]; out = set_img.copy()
    spots = {"JUDGE": (0.5, 0.28, 0.30), "SKEPTIC": (0.22, 0.62, 0.34), "DIRECTOR": (0.78, 0.62, 0.34)}
    for sp, (cx, cy, sc) in spots.items():
        im = portraits.get(sp)
        if im is None: continue
        big = sp == speaker; hh = int(H * sc * (1.25 if big else 0.8)); ww = int(im.shape[1] * hh / im.shape[0])
        p = cv2.resize(apply_grammar(im, sp, t) if (big and S("CHAR_GRAMMAR_ON", bool)) else im, (ww, hh))
        x0 = int(W * cx - ww / 2); y0 = int(H * cy - hh / 2)
        x0, y0 = max(0, min(W - ww, x0)), max(0, min(H - hh, y0))
        out[y0:y0 + hh, x0:x0 + ww] = p
    return out

# ---------------------------------------------------------------- hero-still reels
