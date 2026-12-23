"""The stand-in of whatifs/takepick.py (part P) inside the clip machine (tests/test_feltm_takes.py): it throws out the first kind["out"] takes it is shown of a kind."""
import os
SEEN = {}


def code(path, kind, ref=None):
    assert os.path.isfile(path) and isinstance(kind, dict) and ref is None
    n = SEEN[kind["id"]] = SEEN.get(kind["id"], 0) + 1; bad = n <= kind.get("out", 0)
    return {"ok": not bad, "why": ["broken"] if bad else [], "second": (1.0, 2.0), "m": {}}
