"""Saves and restores an episode's expensive state (plan, assets) in the owner's Drive so a retry never pays twice. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os, re, json, zipfile
from whatifs.core import log, store, S, scrub
from whatifs import publish as PUB

ORDER = ("voice", "plan", "assets", "hold")      # JOINB J5 (TV-a): "voice" - the narration banked the moment it is final, so a resume never voices it again
_PATTERNS = {
    "voice": [r"^voice[^/]*\.(wav|json)$"],      # the narration's files and voice_stage.json (the draw, the room's script, the plan, the take)
    "plan": [r"^plan\.json$", r"^hooks\.json$"],
    "assets": [r"^assets\.json$", r"^img\d+\.jpg$", r"^clip\d+\.mp4$"],
    "hold": [r"^thumb[^/]*\.jpg$", r"^cover\d(_raw)?\.jpg$", r"^reel\d\.mp4$", r"^thumb_raw\.jpg$"],
}
_PATTERNS["assets"].append(r"^csnd_[0-9a-f]{24}\.flac$")      # TOOLS S1: a clip's own sound (clipsound), named by the clip's hash: a resumed film never buys it again
def _key(stage): return f"_ckpt_{stage}.zip"

def attempts(row):
    """How many production attempts this episode row has had (kept in its notes as 'attempts=N'; rows from older versions count as 1)."""
    m = re.search(r"attempts=(\d+)", str((row or {}).get("notes") or "")); return int(m.group(1)) if m else 1

def set_attempts(notes, n):
    t = re.sub(r"\s*\|?\s*attempts=\d+", "", str(notes or "")).strip(" |")
    return (t + " | " if t else "") + f"attempts={n}"

def outside(row):
    """JOB 19 (2): how many of this row's tries failed on an OUTSIDE service (an outage, a provider's empty balance or refused key): the mark
    'outside=N' its failures write, or, on a failed row written before the mark, 1 when its failure reads as an outside one (steward.outside_cause)."""
    n = str((row or {}).get("notes") or ""); m = re.search(r"outside=(\d+)", n)
    if m: return int(m.group(1))
    if (row or {}).get("status") != "FAILED": return 0
    from whatifs.steward import outside_cause
    return 1 if outside_cause(re.sub(r"\s*\|?\s*attempts=\d+", "", n)) else 0

def set_outside(notes, n):
    t = re.sub(r"\s*\|?\s*outside=\d+", "", str(notes or "")).strip(" |")
    return (t + " | " if t else "") + f"outside={n}" if n else t

def counted(row):
    """JOB 19 (2): the tries that count against the slot's two: every try but those an outside service failed (switch OUTAGE_FREE_TRIES_ON; FALSE =
    `attempts`, as before). DUET 20 (2): at most OUTAGE_FREE_TRIES_MAX free tries a SLOT, shared with the slot's earlier failed rows."""
    if not S("OUTAGE_FREE_TRIES_ON", bool): return attempts(row)
    left = max(0, S("OUTAGE_FREE_TRIES_MAX", int) - _outside_before(row))
    return max(0, attempts(row) - min(outside(row), left))

def _outside_before(row):
    """DUET 20 (2): the outside-failed tries the slot's OTHER failed rows used before this one (Sheet order; a row not on the Sheet comes after
    them all): a try that failed before the first checkpoint starts a new row, so a cap per row alone would never stop an on-and-off outage."""
    slot = str((row or {}).get("slot_et") or ""); ep = str((row or {}).get("episode_id") or ""); n = 0
    if not slot: return 0
    try: eps = store().rows("Episodes")
    except Exception as e: log(f"the slot's earlier tries were not read ({scrub(e)[:120]}) - this row's own cap holds", "WARN"); return 0
    for e in eps:
        if ep and str(e.get("episode_id") or "") == ep: break
        if e.get("slot_et") == slot and e.get("status") == "FAILED": n += outside(e)
    return n

def _assets_of(row):
    a = row.get("assets") or {}
    return a if isinstance(a, dict) else json.loads(a or "{}")

def has(row): return any(_key(s) in _assets_of(row) for s in ORDER)

def save(out, ep, stage, state=None):
    """Zip the files of this stage and every earlier one; replace the previous checkpoint of the same stage. Never raises. Returns the Drive id or None."""
    if not S("CHECKPOINT_ON", bool): return None
    try:
        if state:
            for name, obj in state.items(): json.dump(obj, open(os.path.join(out, name), "w", encoding="utf-8"), default=str)
        want = [p for s in ORDER[: ORDER.index(stage) + 1] for p in _PATTERNS[s]]
        zp = os.path.join(out, _key(stage))
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_STORED) as z:
            for f in sorted(os.listdir(out)):
                if any(re.match(p, f) for p in want): z.write(os.path.join(out, f), f)
        fid, _ = PUB.drive_upload(zp, f"{ep}{_key(stage)}", public=False); os.remove(zp)
        st = store(); row = next((r for r in st.rows("Episodes") if r["episode_id"] == ep), None)
        if row is not None:
            a = _assets_of(row); old = [a.get(_key(stage))] + [a.pop(_key(s), None) for s in ORDER[: ORDER.index(stage)]]    # earlier stages are subsets of this one
            a[_key(stage)] = fid
            st.update("Episodes", "episode_id", ep, {"assets": a})
            for o in old:
                if o and o != fid: PUB.drive_delete(o)
        return fid
    except Exception as e:
        log(f"checkpoint '{stage}' not saved ({scrub(e)[:160]}) - the episode continues without it", "WARN"); return None

def restore(ep, out):
    """Download and unpack the newest checkpoint into out. Returns the stage name or None."""
    st = store(); row = next((r for r in st.rows("Episodes") if r["episode_id"] == ep), None)
    if row is None: return None
    a = _assets_of(row)
    for stage in reversed(ORDER):
        fid = a.get(_key(stage))
        if not fid: continue
        try:
            zp = os.path.join(out, _key(stage)); PUB.drive_download(fid, zp)
            with zipfile.ZipFile(zp) as z: z.extractall(out)
            os.remove(zp)
            return stage                                   # a later stage's zip already contains the earlier files
        except Exception as e: log(f"checkpoint '{stage}' could not be restored ({scrub(e)[:160]})", "WARN")
    return None

def clear(ep):
    """The episode is finished: remove its checkpoints from Drive (older ones are also cleaned by DRIVE_ARCHIVE_KEEP for masters)."""
    try:
        st = store(); row = next((r for r in st.rows("Episodes") if r["episode_id"] == ep), None)
        if row is None: return
        a = _assets_of(row)
        for s in ORDER:
            fid = a.pop(_key(s), None)
            if fid: PUB.drive_delete(fid)
        st.update("Episodes", "episode_id", ep, {"assets": a})
    except Exception as e: log(f"checkpoint clean-up skipped: {scrub(e)[:120]}", "WARN")
