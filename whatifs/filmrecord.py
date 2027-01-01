"""THE RECORD OF EACH FILM (job 119): how it was made, kept in the Drive for good, for an appeal. See docs/CURRENT/SYSTEM.md."""
# YouTube takes the money from channels whose films look made by the yard. Every version of a film's paper, who judged it, every voice take, its paintings with their orders and its cutting list
# show the work that went into it. Which films are too near to each other is asked before any voice or picture is bought: samestory.py.
from __future__ import annotations
import json, os

from whatifs.core import S, iso, log, scrub


def record(p, script, v, wd):
    """The film's record for an appeal, no personal detail: every version of its paper (the writing book), who judged it and what it said, every voice take,
    the paintings with their orders, the cutting list. A dict."""
    book_dir = os.path.join(wd, "write"); versions, judged = [], []
    for n in sorted(os.listdir(book_dir)) if os.path.isdir(book_dir) else ():
        if not n.endswith(".json") or n.endswith(".order.json"): continue
        try:
            with open(os.path.join(book_dir, n), encoding="utf-8") as f: d = json.load(f)
        except (OSError, ValueError): continue
        key = n[:-5]; res = d.get("result") if isinstance(d, dict) else d
        (judged if any(w in key for w in ("read", "judge", "listener", "stranger", "pick", "choose", "bored", "weak")) else versions).append({"step": key, "said": res})
    takes = []
    for n in sorted(os.listdir(wd)) if os.path.isdir(wd) else ():
        if n.startswith("voice") and n.endswith(".json"):
            try:
                with open(os.path.join(wd, n), encoding="utf-8") as f: d = json.load(f)
            except (OSError, ValueError): continue
            takes.append({"file": n, "units": [{k: u.get(k) for k in ("line", "who", "text", "start", "end", "take") if k in u} for u in (d.get("units") or (d.get("timeline") or {}).get("units") or []) if isinstance(u, dict)]})
    painted = (script or {}).get("painted") if isinstance((script or {}).get("painted"), dict) else {}
    paintings = [{k: s.get(k) for k in ("id", "kind", "of", "look", "fields", "ready") if k in s} for s in painted.get("sheets") or () if isinstance(s, dict)]
    shots = [{k: s.get(k) for k in ("n", "lines", "t0", "t1", "secs", "camera", "layers", "what") if k in s} for s in painted.get("shots") or () if isinstance(s, dict)]
    cutting = {"shots": shots, "lines": (v or {}).get("clock", {}).get("lines") if isinstance((v or {}).get("clock"), dict) else []}
    return {"id": p.get("id"), "title": p.get("title"), "made": iso(), "kept": "for good: no code of ours deletes it", "paper": versions, "judged": judged,
            "script": {"lines": [{k: l.get(k) for k in ("who", "say", "tone") if k in l} for l in (script or {}).get("lines") or () if isinstance(l, dict)]},
            "voice_takes": takes, "paintings": paintings, "cutting": cutting, "runs": p.get("shape") or {}}


def keep_record(p, script, v, wd, now=None):
    """PROVENANCE_ON: the record written beside the film and kept in the Drive for good (its id on the film's steps, row '<id>|record'). Never holds a film: None when it could not be kept."""
    if not S("PROVENANCE_ON", bool): return None
    from whatifs import publish as PUB, setfilm as SF, setplan as SPL
    try:
        rec = record(p, script, v, wd); path = os.path.join(wd, f"{p['id']}_record.json")
        with open(path, "w", encoding="utf-8", newline="\n") as f: json.dump(rec, f, ensure_ascii=True, default=str)
        fid, _link = PUB.drive_upload(path, os.path.basename(path))
        SPL._row(SF.MADE, f"{p['id']}|record", now, short_id=str(fid), json=SPL._js({"kept": rec["kept"], "paper": len(rec["paper"]), "judged": len(rec["judged"]), "voice_takes": len(rec["voice_takes"]), "paintings": len(rec["paintings"])}))
        return rec
    except Exception as x: log(f"film {p.get('id')}: its record was not kept ({scrub(x)[:160]})", "WARN", p.get("id")); return None
