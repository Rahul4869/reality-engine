"""The look guard: a fingerprint of a finished film's sampled pictures, compared with our last ten films of its kind. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import numpy as np
from whatifs import breakout as BRK
from whatifs.core import store, iso

NEAR = 6           # two pictures are near-copies when their 64-bit hashes differ in at most this many bits
KEEP = 120         # the most pictures one film's fingerprint keeps

def frame_hash(g):
    """One grey frame (H x W, uint8, as `breakout._frames` returns) as 64 bits: cut to a multiple of 8 each way, the mean over an 8 x 8 grid of blocks,
    a bit for every block above the grid's mean, the 64 bits as one int."""
    g = np.asarray(g, dtype=np.float64)
    h, w = (g.shape[0] // 8) * 8, (g.shape[1] // 8) * 8
    if h < 8 or w < 8: raise ValueError(f"a picture of {g.shape[1]} x {g.shape[0]} pixels is too small to fingerprint (8 x 8 at least)")
    blocks = g[:h, :w].reshape(8, h // 8, 8, w // 8).mean(axis=(1, 3))
    return int("".join("1" if b else "0" for b in (blocks > blocks.mean()).ravel()), 2)

def sig_of(frames):
    """The hashes of at most KEEP frames, spread evenly over the whole film."""
    fr = list(frames)
    if len(fr) > KEEP: fr = [fr[(i * len(fr)) // KEEP] for i in range(KEEP)]      # RUL-GJ J2-1: an even spread over the WHOLE film, never only its first minutes
    return [frame_hash(g) for g in fr]

def signature(path):
    """The fingerprint of a finished film: one picture every two seconds, 64 pixels wide."""
    return sig_of(BRK._frames(path, fps=0.5, width=64))

def alike(a, b):
    """K1: the share of a's pictures that are near-copies of SOME picture of b."""
    return sum(1 for x in a if any(bin(x ^ y).count("1") <= NEAR for y in b)) / len(a) if a and b else 0.0

def check(sig, episode, kind, st=None, but=()):
    """(best, who): the highest `alike` of this film with any one of the last ten films of the same kind (never itself), and whose it is. The film's own
    row is then written or replaced. It catches nothing: an unreadable tab raises, and so does a film with no picture to fingerprint (FX-B: an empty fingerprint
    is a guard that could not look - it must not answer 0 and must not replace the film's earlier row). but = films left out: refused ones of this very topic nobody saw."""
    if not sig: raise ValueError("no picture could be read from the film")          # FX-B (MG-B-CR 2, SILENTFAIL 2, TESTGAP 5): ffmpeg gave no frames (_frames never checks its return code)
    st = st or store()
    try: raw = st.rows("Look_Fingerprints")
    except Exception: st.ensure_tabs(); raw = st.rows("Look_Fingerprints")          # FX-B (MG-B-CR 3): a Sheet that predates the tab gets it once (as palace.rows); a second failed read raises
    rows = [r for r in raw if r.get("kind") == kind and str(r.get("episode_id") or "") not in {str(episode), *but}][-10:]
    best, who = 0.0, ""
    for r in rows:
        try: other = [int(x, 16) for x in str(r.get("sig") or "").split(",") if x]
        except ValueError: continue          # a row whose fingerprint cannot be read is no picture to compare with (as similarity.check)
        s = alike(sig, other)
        if s > best: best, who = s, str(r.get("episode_id") or "")
    row = {"ts": iso(), "episode_id": episode, "kind": kind, "sig": ",".join(format(x, "x") for x in sig)}
    if not (episode and st.update_where("Look_Fingerprints", {"episode_id": episode, "kind": kind}, row)):          # a film re-made under its own id replaces its fingerprint
        st.append("Look_Fingerprints", [row])
    return best, who
