"""A fact found wrong after publishing: a claim the fact check of a later film finds false, met in a public film of ours, is one card for him. See docs/CURRENT/SYSTEM.md."""
# The open rows, row 12 (23 Dec 2026). It buys nothing: it reads what the two fact checks that run anyway have just answered (room.fact_check for a long video, topicgate._claim for a Short's first
# words) and compares it with the spoken lines of our public Shorts (tab Specials). A long video's spoken lines stand in no tab, so none is compared.
from __future__ import annotations
import hashlib, re
from whatifs.core import S, log, store, scrub

SHARE = 0.6      # a line makes the same claim when at least 3 of its content words, and this share of them, stand in the false claim - and one of its numbers, when both name any

def _nums(text): return set(re.findall(r"\d+(?:\.\d+)?", str(text or "").replace(",", "")))

def same(claim, line):
    from whatifs import shortab as AB
    a, b = AB._content(claim), AB._content(line); both = a & b; n, m = _nums(claim), _nums(line)
    return len(both) >= 3 and len(both) >= SHARE * len(b) and (not n or not m or bool(n & m))

def found(claim, right, ep):
    """Called by a fact check that has just found `claim` false for film `ep`: one card for each public Short that says it. Never raises. Returns the cards sent."""
    n = 0
    try:
        if not S("FACT_AFTER_ON", bool) or not str(claim or "").strip(): return 0
        from whatifs import notify as NT
        for r in store().rows("Specials"):
            vid = str(r.get("yt_id") or "").strip()
            if not vid or r.get("id") == ep or not str(r.get("status") or "").startswith("POSTED"): continue
            line = next((l.strip() for l in str(r.get("script") or "").splitlines() if same(claim, l)), "")
            if not line: continue
            key = f"fact_wrong|{vid}|{hashlib.sha1(line.encode()).hexdigest()[:8]}"
            if any(x.get("dedupe_key") == key for x in store().rows("Owner_Actions")): continue      # once a line, answered or not
            NT.send("fact_wrong", f"Your public Short \"{r.get('title')}\" says: \"{line[:160]}\" A later check found this wrong: {str(right or 'no source holds it').strip()[:200]}. Take it down makes it private; nothing is deleted.",
                    [("Take it down", f"FACT DOWN {vid}"), ("Leave it", f"FACT LEAVE {vid}")], tier="now", default="it stays public", expires_h=24 * 7, episode=r.get("id"), dedupe_key=key); n += 1
    except Exception as e: log(f"a false claim was not compared with our public films: {scrub(e)[:120]}", "WARN")
    return n

def _answer(row, choice):
    """His tap: the Short goes private (never deleted), and the daily look knows it was his own act (org/risk.py); or it stays."""
    from whatifs import notify as NT, publish as PUB
    p = str(choice or "").split()
    if len(p) != 3 or p[0] != "FACT" or f"|{p[2]}|" not in str(row.get("dedupe_key") or ""): return "noted"
    if p[1] != "DOWN": return "it stays public"
    try: ok, shut, again = PUB.take_down(p[2], "Take it down, wrong fact"); ok = ok is not False
    except Exception as e: log(f"a Short was not made private: {scrub(e)[:120]}", "WARN"); ok, shut = False, ""
    if shut: return NT.UNDONE + shut      # QUIET1: our own door, not YouTube
    if not ok: return NT.UNDONE + "YouTube did not make it private - tap again, or do it in YouTube Studio"
    if again: from whatifs.org import risk as RISK; RISK.his_own(p[2])      # else take_down has written it
    return "done: it is private on YouTube; nothing was deleted"

def register():
    from whatifs import notify as NT
    NT.register("fact_wrong", on_answer=_answer)
