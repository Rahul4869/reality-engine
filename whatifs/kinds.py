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

def afflictions(): return copy.deepcopy(lib()["afflictions"])
def found(words):
    """The afflictions these words do to him - only what code can recognise ({"cold"}, {"cold", "heat"}, set() = none it knows)."""
    return {a["id"] for a in lib()["afflictions"] if a["rx"] and re.search(a["rx"], str(words or ""), re.I)}
