"""The library of the felt form (D14, D6): nine kinds of shots as data, the words no maker is ever sent, the afflictions code can tell apart. See docs/CURRENT/SYSTEM.md."""
# FELTK (23 Dec 2026, FELT_MACHINE 3.6). The kinds are frozen from the ten seconds the owner felt and the film made by hand around them: data/kinds.json. The writer picks and invents none (felt.misses).
from __future__ import annotations
import copy, json, os, re

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "kinds.json")
_LIB = {}

def lib():
    if not _LIB:
        with open(FILE, encoding="ascii") as f: _LIB.update(json.load(f))
    return _LIB

def names(): return [k["id"] for k in lib()["kinds"]]
def get(name):
    """The row of one kind (a copy), or None: no other kind exists."""
    return copy.deepcopy(next((k for k in lib()["kinds"] if k["id"] == str(name or "").strip()), None))

def refused(words, how="move"):
    """Why these words go to no maker, one reason each ([] = they may). how = what they are for: picture (a new one), edit (a change to a made one) or move."""
    t = str(words or "")
    return [r["says"] for r in lib()["refused"] if (how in r["where"] if r.get("where") else True) and re.search(r["rx"], t, re.I) and not (r.get("unless") and re.search(r["unless"], t, re.I))]

ZOOM_MOST, STEP_IN, STEP_SHAKE, SHAKE_MOST = 1.40, 1.04, 0.25, 3.2      # a clip that goes on: the camera goes on with it - from the framing it had reached a little closer, a little more shaken
def camera(k, before=None):
    """The code's camera over a shot of kind k: {zoom, look, roll: each from and to, shake, blur}. `before` = the camera of the shot it goes on from: it begins where that one ended, and nothing jumps."""
    if not before: return {"zoom": list(k["zoom"]), "look": copy.deepcopy(k["look"]), "roll": list(k["roll"]), "shake": k["shake"], "blur": k["blur"]}
    z, at, r = before["zoom"][1], before["look"][1], before["roll"][1]
    return {"zoom": [z, round(max(z, min(ZOOM_MOST, z * STEP_IN)), 3)], "look": [list(at), list(at)], "roll": [r, round(-0.7 * r if r else 1.5, 2)], "shake": round(min(SHAKE_MOST, before["shake"] + STEP_SHAKE), 2), "blur": 0}

def afflictions(): return copy.deepcopy(lib()["afflictions"])
def found(words):
    """The afflictions these words do to him - only what code can recognise ({"cold"}, {"cold", "heat"}, set() = none it knows)."""
    return {a["id"] for a in lib()["afflictions"] if a["rx"] and re.search(a["rx"], str(words or ""), re.I)}
