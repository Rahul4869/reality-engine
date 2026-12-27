import numpy as np
from whatifs import voiceheard as VH, shortab as AB
_g, _r = VH.gain_for, AB.bed_report


def g(voice, other, sr, spans, extra_db=0.0, hits=None):
    out, before = _g(voice, other, sr, spans, extra_db, hits)
    db = 20 * np.log10(np.maximum(out, 1e-6))
    print("GAIN need", VH.need_db(), "min", round(float(db.min()), 1), "spans", [(round(s["a"], 2), round(s["b"], 2), round(float(np.median(db[int(s["a"] * sr):max(int(s["a"] * sr) + 1, int(s["b"] * sr))])), 1)) for s in VH.spans_of(spans)], "hits", hits)
    g.last = (db, sr)
    return out, before


def r(path, units, pl, sr=16000):
    out = _r(path, units, pl, sr)
    cuts = [float(s["start"]) for s in ((pl or {}).get("scenes") or [])[1:]]
    db, gsr = getattr(g, "last", (np.zeros(1), 48000))
    print("BED", {k: out.get(k) for k in ("voice_db", "bed_db", "under_db", "accents", "changes")}, "cuts and the gain there", [(round(c, 2), round(float(db[int(max(0, c - 0.04) * gsr):int((c + 0.12) * gsr)].min()), 1) if int(c * gsr) < len(db) else None) for c in cuts])
    return out


VH.gain_for, AB.bed_report = g, r
from tests.test_tools_v_eleven import *      # noqa
