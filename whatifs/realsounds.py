"""REAL SOUNDS (23 Dec 2026): one fixed shelf of real recordings for the felt films - a man's breath, gasps and cries, water, ice, wind - all in the public domain (CC0), fetched without a key. See docs/CURRENT/SYSTEM.md."""
import hashlib, json, os, sys, urllib.request
from whatifs.core import WORK, log

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
with open(os.path.join(DATA, "sounds", "list.json"), encoding="utf-8") as _f: SET = json.load(_f)
SHELF = {c["name"]: c for c in SET["clips"]}                                          # name -> the clip as the list has it: maker, licence, what it is, seconds, loudness, checksum. man1-..., man2-... = one man each
BASE = f"https://huggingface.co/datasets/{SET['repo']}/resolve/{SET['revision']}/"    # one fixed state of the set: what lies there cannot change under us
CC0 = "http://creativecommons.org/publicdomain/zero/1.0/"

def _get(url, most=60_000_000):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python"}), timeout=30) as r: return r.read(most)

def path(name):
    """The file of a sound of the shelf, fetched once and kept; None = there is no such sound, or it did not come as the list knows it (never raised: a film goes on without it)."""
    c = SHELF.get(name)
    if not c: return None
    if c.get("file"): return os.path.join(DATA, *c["file"].split("/"))
    p = os.path.join(WORK, "real_sounds", f"{c['id']}.wav"); right = lambda b: hashlib.sha256(b).hexdigest() == c["sha256"]
    try:
        if os.path.isfile(p):
            with open(p, "rb") as f:
                if right(f.read()): return p
        for _try in (0, 1):
            try: b = _get(f"{BASE}clips/{c['split']}/{c['id']}.wav")
            except OSError: b = b""
            if right(b): break
        else: log(f"real sounds: {name} did not come as the list knows it", "WARN"); return None
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".new", "wb") as f: f.write(b)
        os.replace(p + ".new", p); return p
    except OSError as e: log(f"real sounds: {name} could not be kept ({type(e).__name__})", "WARN"); return None

def read(name, sr=48000, wd=None):
    """(its samples, one channel at `sr`; what to say of it), or None. With the film's work folder `wd` its use is written down there (sounds_used.json), for the credits."""
    p = path(name)
    if not p: return None
    import numpy as np, soundfile as sf
    x, was = sf.read(p, dtype="float64"); x = x if x.ndim == 1 else x.mean(1); x = x if was == sr else np.interp(np.arange(int(len(x) * sr / was)) * was / sr, np.arange(len(x)), x)
    if wd: names = sorted({*used(wd), name}); f = open(os.path.join(wd, "sounds_used.json"), "w", encoding="utf-8"); json.dump(names, f); f.close()
    return x, f"a real recording ({SHELF[name]['what']}); no ear has heard it yet"

def used(wd):
    try:
        with open(os.path.join(wd, "sounds_used.json"), encoding="utf-8") as f: return [n for n in json.load(f) if n in SHELF]
    except (OSError, ValueError, TypeError): return []

def credit(names):
    """The line that the description must carry when one of these sounds comes out of the set (its curation is CC BY 4.0, the clips themselves ask for nothing); '' = none does."""
    return SET["credit"] if any("id" in SHELF.get(n, {}) for n in names) else ""

def check():
    """The list against the set's own metadata, clip by clip, and every file against its checksum: what is wrong, [] = nothing. By hand (python -m whatifs.realsounds), before the list is ever changed."""
    bad, meta = [], {s: json.loads(_get(f"{BASE}metadata/{s}_clips_info_FSD50K.json")) for s in ("dev", "eval")}
    for n, c in SHELF.items():
        m = meta[c["split"]].get(c["id"], {}) if "id" in c else {"license": c["licence"], "uploader": c["maker"]}
        bad += [f"{n}: {w}" for w, no in (("its licence is not CC0", not m.get("license") == c["licence"] == CC0), ("another maker", m.get("uploader") != c["maker"]), ("its file", not path(n))) if no]
    return bad

if __name__ == "__main__": _bad = check(); print("\n".join(_bad) or f"all {len(SHELF)} sounds are CC0 in the set's metadata and came as the list knows them"); sys.exit(bool(_bad))
