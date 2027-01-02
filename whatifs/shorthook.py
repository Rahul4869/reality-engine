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
    from whatifs.org import shortseat as SEAT
    aim = min(S("SHORT_HOOK_WORDS_AIM", int), S("SHORT_HOOK_WORDS_MAX", int))
    out = ask("hooks", REWRITE.format(aim=aim), f"SHORT FORMAT: {fmt}\nTHE SHORT'S LINES:\n" + "\n".join(FMT.short_lines(sc))
              + f"\nITS FIRST SENTENCE SCORED {was:g} OF 10 WITH THE HOOK JUDGE; THE BAR IS {S('CONTRACT_HOOK_MIN_SCORE', float):g}." + SEAT.hook_ask(fmt),
              episode=ep, fake_key="challenger_line", max_tokens=300, temperature=0.8)
    return str((out or {}).get("line") or "").strip() if isinstance(out, dict) else ""


def before_spend(sc, fmt, ep, hist, rec, wait=None):
    """The one call of shorts2.run, right after the script is written and before its voice: the script to make (the best-scoring first line).
    A kept script of a second try (wait) is never scored again: its row's score and tries are carried. Never raises."""
    turns = str((wait or {}).get("turns") or "") or (FMT.turns_text(sc, fmt) if isinstance(sc, dict) else "")      # DESK B3+: its row says the stake and the count it had, for the next Short to keep away from
    if isinstance(sc, dict) and "open_kind=" not in turns:
        from whatifs import breakout as BR
        b0 = (sc.get("beats") or [{}])[0]; turns = BR.turns_with_open_kind(turns, BR.open_kind(b0.get("picture") if isinstance(b0, dict) else "", _first(sc)))
    if turns: rec["turns"] = turns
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
                if [i for i in FMT.rota_free(SEAT.script_issues(ch, fmt, hist)) if i not in was]: continue      # the seat finds it worse: the line is not taken - never for its kind of opening alone (the desk, 22 Dec)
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


# ------------------------------------------------------------------ T10 (job 26, rulings 4 and 8): no money before any free check; the line voiced is the line checked
TEXT_ONLY = ("short_plain", "short_kept", "short_story")      # the short gate's checks that read the script alone (read one by one: plain_report and tells_report,
                                                              # short_kept_report, story_report); the others need the real voice or the plan, or are paid tags


class FreeHeld(RuntimeError):
    """A rewritten Short's script failed a free check before its voice: nothing was paid for it (the road keeps the version before it)."""


def free_text(sc, fmt, ep, hist=(), arch=""):
    """[] = the Short may spend; else [(check, why)]: the time and pause stops, the short gate's text-only checks (never written to the ledger) and the
    hook's words against T2's ONE hook number. Asked on the chosen script before its first paid call and again right before every voice. Never pays."""
    from whatifs import shorts2 as S2, contract as CON
    from whatifs.manage import paused
    left = S2.time_left_min()
    if left is not None and left < S2.MAKE_MIN: return [("time", f"the job's time ran out before its voice: {left:.0f} minutes were left, {S2.MAKE_MIN} are needed; nothing paid")]
    if ep not in S2._TRIAL and paused(): return [("paused", "the engine was paused while it was written: nothing paid")]
    return hard_text(sc, fmt, ep, hist, arch)


def hard_text(sc, fmt, ep, hist=(), arch=""):
    """THE HARD RULES (open rows, row 4, 23 Dec 2026), read on the script alone: what a later gate holds the film for. The short gate's text checks (numbers, expert words, AI
    phrases: short_plain; the format's beats and ending, one voice, no courtroom, no earlier Short again: short_kept; the story its title asks: short_story), the first
    sentence (short_open), the words that hurt us (short_words: wordcheck.hard), and of short_shape what no voice and no picture can mend: an ask, and a word count no pace of the judge fits into the format's seconds. [] = none is broken."""
    from whatifs import contract as CON
    probes = [p for fid, stg, p, _w in CON.FEATURES if stg == "short" and fid in TEXT_ONLY]
    g = CON.run("short", {"ep": ep, "short": {"script": sc, "format": fmt, "hook": arch, "last": list(hist or ()), "text_only": True}}, ep, write=False, only=probes)
    out = list(g["failed"]) if not g["ok"] else []
    from whatifs.org import shortseat as SEAT
    if SEAT.on() and S("CONTRACT_ON", bool) and CON.enabled("short_open"):            # the gate's own hook rule on the text, with T2's number in place of the voice's clock
        o = SEAT.open_report(sc); hw = SEAT.hook_words(); p = list(o["problems"])      # the desk, 22 Dec: a slate's judged sentence keeps the gate's own words limit (open_report) but not this estimate - the short gate measures it on the real voice
        if o["hook"] and o["hook_words"] > hw and not FMT.slate_mark(sc): p.append(f"the hook has {o['hook_words']} words, more than the {hw} said inside {o['hook_by_s']:g} s at the guide's pace")
        if p: out.append(("short_open", "; ".join(p)[:380]))
    if SEAT.on() and S("CONTRACT_ON", bool) and CON.enabled("short_shape") and S("SHORT_NEXT_BEST_ON", bool) and fmt in FMT.SHORTS:
        r = SEAT.shape_report(sc, fmt); p = [f"an ask in a Short: {', '.join(repr(a) for a in r['asks'][:4])}"] if r["asks"] else []
        if FMT.pace(fmt):
            from whatifs import filmjudge as FJ
            (a, b), (lo, hi) = FJ.GATES["words_per_s"], r["band"]
            if not lo * a <= r["words"] <= hi * b: p.append(f"the Short has {r['words']} words: at {a:g} to {b:g} words a second it cannot last {lo:g} to {hi:g} s")
        if p: out.append(("short_shape", "; ".join(p)[:380]))
    from whatifs import wordcheck as WC                               # row 7: unsafe words that stayed after their one rewrite
    w = WC.hard(sc) if WC.on(fmt) else []
    if w: out.append(("short_words", "; ".join(f"{k}: {x}" for k, x in w)[:380]))
    return out


def topic_held(sc, ep, topic=None, kind="short"):
    """JOB 30 E9 (D-TG): [] = the topic gate lets this first line be voiced; else [("topic_gate", why)] - it failed, the script is held - or
    [("topic_void", why)] - no verdict could be had, and nothing is voiced unjudged. Step 0 is free; the model half is paid once for a card
    (topicgate.judge keeps its fingerprint) and only once the gate is proven. JOB 34 Z7: until it is proven the gate holds nothing - its word
    (topicgate.ADVICE) is written by the judge and the answer here is []."""
    from whatifs import topicgate as TPG
    t = topic if isinstance(topic, dict) else {"premise": str(topic or "")}
    st, why = TPG.judge(str(t.get("premise") or sc.get("title") or ""), _first(sc), kind, title=str(sc.get("title") or ""), family=str(t.get("family") or sc.get("family") or ""), episode=ep)
    return [] if st in ("pass", TPG.ADVICE) else [("topic_gate" if st == "fail" else "topic_void", str(why)[:300])]


def pre_voice(sc, fmt, ep, hist=(), arch="", topic=None):
    """Right before EVERY paid voice of a Short, after its last text change: the free checks once more, then the topic gate on the first line
    (JOB 30 E9) - the line voiced is the line checked and judged. Raises FreeHeld with the checks that failed."""
    held = free_text(sc, fmt, ep, hist, arch) or topic_held(sc, ep, topic)
    if held: raise FreeHeld("a free check held the script before its voice: " + "; ".join(f"{f}: {str(e)[:120]}" for f, e in held))
    return sc
