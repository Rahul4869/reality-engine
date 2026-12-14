"""A Short's first line scored by the hook lab's own judge before any voice is bought; under the bar rewritten, the best kept, never a hold. See docs/CURRENT/SYSTEM.md."""
# UPDATE2 H2 (his order, 13 Dec 2026 07:09 UTC: "Yes, add it"): a Short's FIRST LINE is scored by the hook lab's OWN judge and rubric (hooks._judge:
# the critic role with prompts.HOOK_SCORE; hooks.combine, 0 to 10) right after its script is written (shorts2.write) and BEFORE any voice, still or
# clip is bought. Under the bar (CONTRACT_HOOK_MIN_SCORE, the same 0-10 scale) the opening line ALONE is rewritten by the lab's own writer (role
# "hooks") and scored again, at most SHORT_HOOK_TRIES times; the best-scoring version is kept and the Short goes on. Never a hold, never a dead end:
# after the tries the best one posts, as yesterday's code would have posted it (today's rule: new numbers aim and record). A rewrite is taken only
# when the viewer's seat finds the changed script no worse (shortseat.script_issues: the hook's length, the hand-back word of the loop) - the rest of
# the script is never touched. A judge or rewrite call that fails never stops the Short: the script goes on as written and the row says "hook not
# scored". The score and the tries used go on the Short's row (Specials hook_score, hook_tries) for the learning. SHORT_HOOK_SCORE_ON FALSE =
# yesterday's path: nothing is called and nothing is written.
from whatifs.core import S, log, scrub
from whatifs import formats as FMT

NOT_SCORED = "hook not scored"
REWRITE = ("You rewrite ONLY the FIRST sentence of a YouTube Short (the hook); every other line stays as it is. The new first sentence: at most {aim} "
           "words, the stake to YOU (the viewer), no lead-in (never 'Imagine', 'So', 'Have you ever'); it keeps the idea and the promise of the lines "
           "below, and it keeps any word it shares with the LAST line (the loop). Return JSON only: {{\"line\": \"<one sentence>\"}}")


def on(): return S("SHORT_HOOK_SCORE_ON", bool)


def _first(sc):
    lines = FMT.short_lines(sc)
    return lines[0] if lines else ""


def _with_first(sc, line):
    ch = dict(sc); ch["beats"] = [dict(b) if isinstance(b, dict) else b for b in (sc.get("beats") or [])]
    ch["beats"][0]["line"] = line
    return ch


JUDGE_ROLE = "flash"      # THE ONE PR (the desk's ruling (b), 13 Dec): the Short's first-line judge runs on the cheapest Gemini text chain the code routes
                          # (gem_flash first; the route gives no per-call thinking switch) - the same rubric (prompts.HOOK_SCORE), the same bar; priced by
                          # costguard.hook_call_inr("judge") from the Flash price cells

def score(sc, ep):
    """The first line's combined score by the hook lab's own judge (0-10), or None when the judge gave it no score. Raises when the call fails."""
    from whatifs import hooks as HK
    from whatifs.models import ask
    got = HK._judge("\n".join(FMT.short_lines(sc)), [{"id": "h1", "line": _first(sc)}], ask, ep, role=JUDGE_ROLE).get("h1")
    return None if got is None else HK.combine(got)


def rewrite(sc, ep, fmt, was):
    """ONE new first sentence from the hook lab's own writer ('' when it gave none). Raises when the call fails."""
    from whatifs.models import ask
    aim = min(S("SHORT_HOOK_WORDS_AIM", int), S("SHORT_HOOK_WORDS_MAX", int))
    out = ask("hooks", REWRITE.format(aim=aim), f"SHORT FORMAT: {fmt}\nTHE SHORT'S LINES:\n" + "\n".join(FMT.short_lines(sc))
              + f"\nITS FIRST SENTENCE SCORED {was:g} OF 10 WITH THE HOOK JUDGE; THE BAR IS {S('CONTRACT_HOOK_MIN_SCORE', float):g}.",
              episode=ep, fake_key="challenger_line", max_tokens=300, temperature=0.8)
    return str((out or {}).get("line") or "").strip() if isinstance(out, dict) else ""


def before_spend(sc, fmt, ep, hist, rec, wait=None):
    """The one call of shorts2.run, right after the script is written and before its voice: the script to make (the best-scoring first line).
    A kept script of a second try (wait) is never scored again: its row's score and tries are carried. Never raises."""
    if not on() or not isinstance(sc, dict): return sc
    if wait:
        rec.update(hook_score=wait.get("hook_score") or "", hook_tries=wait.get("hook_tries") or ""); return sc
    try:
        from whatifs.org import shortseat as SEAT
        if not _first(sc) or not isinstance((sc.get("beats") or [None])[0], dict): rec.update(hook_score=NOT_SCORED, hook_tries=0); return sc
        best = score(sc, ep)
        if best is None: rec.update(hook_score=NOT_SCORED, hook_tries=0); return sc
        bar = S("CONTRACT_HOOK_MIN_SCORE", float); most = max(0, S("SHORT_HOOK_TRIES", int)); tries = 0; keep = sc
        while best < bar and tries < most:
            tries += 1
            try:
                new = rewrite(keep, ep, fmt, best)
                if not new or new == _first(keep): continue
                ch = _with_first(keep, new); was = set(SEAT.script_issues(keep, fmt, hist))
                if [i for i in SEAT.script_issues(ch, fmt, hist) if i not in was]: continue      # the seat finds it worse: the line is not taken
                s = score(ch, ep)
                if s is not None and s > best: best, keep = s, ch
            except Exception as e:
                log(f"Short {ep}: a hook rewrite or its score failed ({scrub(e)[:120]}) - the best line so far is kept", "WARN", ep); break
        rec.update(hook_score=round(best, 2), hook_tries=tries)
        if tries: log(f"Short {ep}: its first line scored {best:g} after {tries} rewrite(s) (bar {bar:g}) - the best one is kept", "INFO", ep)
        return keep
    except Exception as e:
        log(f"Short {ep}: {NOT_SCORED} ({scrub(e)[:120]}) - the script goes on as written", "WARN", ep)
        rec.update(hook_score=NOT_SCORED, hook_tries=0); return sc
