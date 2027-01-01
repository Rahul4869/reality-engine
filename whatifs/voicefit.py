"""DOES EACH VOICE FIT ITS PERSON: one question inside the look at the finished film, told and never a hold. See docs/CURRENT/SYSTEM.md."""
# 1 Jan 2027: a girl of nine was heard as a grown woman and no look asked for it. The question rides in the look that is paid anyway (comiccheck.WATCH_Q): no call of its own. Its answer goes onto the film's
# record (worse.SAY "voice_fit") and into the lesson book; it holds no film and redraws nothing. What mends the voices is code: storyvoice.lifts_of.
from __future__ import annotations
from whatifs.core import iso, log, scrub, store

ASK = (" Beside these two, in a third list \"voices\", name at most three people whose voice does not fit them as you see them, or who change their voice on the way: a child who sounds grown, a woman who sounds as a man, "
       "a young man who sounds old, one person heard in two voices. Put it into the same JSON: \"voices\": [{\"second\": <the second>, \"who\": \"<how he looks, a few words>\", \"is\": \"<how the voice sounds>\", \"should\": \"<how it should sound>\"}]; empty when every voice fits.")
MOST = 3
HEARD = {}      # film -> what the look said, until the film's paper takes it (worse.take)


def read(a, seconds):
    """What the look says of the voices, in plain lines, at most MOST; None = it did not answer (never taken for a yes)."""
    if isinstance(a, list) and len(a) == 1: a = a[0]
    if not isinstance(a, dict) or not isinstance(a.get("voices"), list): return None
    out = []
    for x in a["voices"]:
        try: t = float(x["second"]); who, is_, should = (" ".join(scrub(str(x.get(k) or "")).split())[:60] for k in ("who", "is", "should"))
        except (TypeError, KeyError, ValueError, AttributeError): continue
        if is_ and 0 <= t <= seconds + 1: out.append(f"at {t:.0f} s {who or 'somebody'} sounds {is_}" + (f", should sound {should}" if should else ""))
    return out[:MOST]


def note(fid, a, seconds):
    """The answer kept for the film's record and, where a voice does not fit, for the lesson book. Never raises, holds nothing."""
    try:
        got = read(a, seconds); HEARD[str(fid)] = got
        if got: store().append("Lessons", [{"ts": iso(), "lesson": f"voice: {x}", "evidence": str(fid or "")[:80], "applies_to": "voice"} for x in got])
    except Exception as e: log(f"{fid}: whether each voice fits its person was not noted ({type(e).__name__})", "WARN", fid)
