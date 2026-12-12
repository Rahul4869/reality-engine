"""Script similarity guard: a MinHash fingerprint of every final script, compared with the last 10. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import hashlib, re
from whatifs.core import S, log, store, iso

K = 64

def _shingles(text, n=5):
    w = re.findall(r"[a-z']+", re.sub(r"\[[^\]]*\]", " ", str(text or "").lower()))
    return {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}

def signature(text):
    sh = _shingles(text)
    if not sh: return []
    return [min(int(hashlib.md5(f"{k}|{s}".encode()).hexdigest()[:12], 16) for s in sh) for k in range(K)]

def similarity(a, b):
    if not a or not b or len(a) != len(b): return 0.0
    return sum(1 for x, y in zip(a, b) if x == y) / len(a)

def title(ep, other="the new video"):
    """TOOLS PART B W6: a video as he knows it - its title in quotes (Episodes, Script_Previews, Specials), never its id; `other` when none is on record."""
    for tab, key in (("Episodes", "episode_id"), ("Script_Previews", "draft_id"), ("Specials", "id")):
        try: t = next((str(r.get("title") or "").strip() for r in store().rows(tab) if ep and str(r.get(key) or "") == str(ep) and str(r.get("title") or "").strip()), "")
        except Exception: t = ""
        if t: return f"'{t}'"
    return other

def _rewritten():
    """JOIN6: the episodes dropped for a rewrite before anything was published (contract._drop_for_rewrite: the script gate's one rewrite, his [Rewrite]
    tap, the salvo's clock) - their scripts never became a video of ours, so the slot's fresh script on the same topic is not compared with them.
    A published, scheduled or held film, and a finished film dropped on his silence, still are."""
    return {str(e.get("episode_id")) for e in store().rows("Episodes")
            if e.get("status") == "DROPPED" and not e.get("yt_id") and str(e.get("notes") or "").startswith("dropped for a rewrite")}

def check(script_text, episode=""):
    """Returns (max_similarity, most_similar_episode). Stores the signature. Raises when the tab of earlier fingerprints cannot be read (v12 V5, open issue 217): a guard that could not look never answers 0. A likeness it HAS found stands even when writing its own row or the owner's card fails (FX-B)."""
    rows = store().rows("Script_Fingerprints") if S("SIMILARITY_STRICT_ON", bool) else None      # v12 V5 step 10 (miss 194): read BEFORE the try - an unread tab raises; SIMILARITY_STRICT_ON FALSE = read inside it as built
    gone = _rewritten() if S("SIMILARITY_STRICT_ON", bool) else None                             # JOIN6: read BEFORE the try too - a guard that could not look never answers 0
    best, who = 0.0, ""          # FX-B: set BEFORE the try, so a write that fails after a near copy was found cannot throw the likeness away
    try:
        sig = signature(script_text)
        if not sig: return 0.0, ""
        rows = store().rows("Script_Fingerprints") if rows is None else rows
        gone = _rewritten() if gone is None else gone
        mine = [r for r in rows if episode and str(r.get("episode_id") or "") == str(episode)]
        for r in [r for r in rows if not (episode and str(r.get("episode_id") or "") == str(episode)) and str(r.get("episode_id") or "") not in gone][-10:]:      # v12 B6a: never compared with its OWN earlier draft; JOIN6: nor with a script dropped for a rewrite
            try: other = [int(x) for x in str(r.get("sig") or "").split(",") if x]
            except ValueError: continue
            s = similarity(sig, other)
            if s > best: best, who = s, r.get("episode_id", "")
        row = {"ts": iso(), "episode_id": episode, "sig": ",".join(str(x) for x in sig)}
        if mine: store().update("Script_Fingerprints", "episode_id", episode, row)          # a re-scripted episode replaces its fingerprint (one per episode)
        else: store().append("Script_Fingerprints", [row])
        if best > S("SCRIPT_SIMILARITY_MAX", float):
            from whatifs.core import note_degraded
            note_degraded(f"script {best:.0%} similar to {who}")
            from whatifs import notify as NT
            NT.send("similar_script", f"The script of {title(episode)} is too close to the script of {title(who, 'an earlier video')}: about {best:.0%} of their wording "
                    "is the same. YouTube holds back channels that repeat themselves, so the next video is steered to a different structure. Nothing to do.",
                    tier="now", dedupe_key=f"similar|{episode}")      # TOOLS PART B W6: the two titles and the likeness in words, never an id
        return best, who
    except Exception as e:
        log(f"similarity check skipped: {str(e)[:120]}", "WARN", episode)
        return (best, who) if S("SIMILARITY_STRICT_ON", bool) else (0.0, "")          # FX-B: strict = a near copy that WAS found stands when its own write or card fails; FALSE = answers 0 as built
