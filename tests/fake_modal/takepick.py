"""The stand-in of whatifs/takepick.py (part P) inside the clip machine (tests/test_free_takes.py): it throws out the first kind["out"] takes of a shot, by the take's own number in its file name - never by the order the threaded sifts happen to finish in, which raced the chain onto a thrown-out take."""
import os, time
SEEN = {}


def code(path, kind, ref=None):
    assert os.path.isfile(path) and isinstance(kind, dict) and ref is None
    try: take = int(os.path.basename(str(path)).rsplit("_", 1)[-1].split(".")[0])
    except Exception: take = None
    if take is None:
        n = SEEN[kind["id"]] = SEEN.get(kind["id"], 0) + 1; bad = n <= kind.get("out", 0)
    else: bad = take < kind.get("out", 0)
    if take == 0 and kind.get("slow0"): time.sleep(float(kind["slow0"]))      # a slow sift of the first take: its verdict is already its own, whichever sift finishes first
    return {"ok": not bad, "why": ["broken"] if bad else [], "second": (1.0, 2.0), "m": {}}
