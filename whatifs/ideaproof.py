"""The judge of ideas proves itself: the topic gate's hits, flops and refused lines, asked blind once for each model and wording, for Rs 15 at most; under the line a stronger model judges. See docs/CURRENT/SYSTEM.md."""
import hashlib, json, re

from whatifs import comicidea as CI, direction as DIR, setplan as SPL, tellkind as KIND, topicgate as TG, worlds as W
from whatifs.core import S, log, now_utc, scrub

ROW = "idea_judge_check"      # one row a version of the judge on tab Stories (its name is also the mark the decided list reads)
STRONG_ROLE = "premise_judge"      # the stronger judge: a role whose chain starts on the strongest model; no model is named here
LINE = TG.BAR["pairs"] / len(TG.PAIRS)      # the topic gate's own line: the hit above its flop in 26 of 40
PAIRS = TG.PAIRS[::2]      # every second pair of the gate's forty: the whole set cannot be asked under the ceiling
BATCH, TOKENS = 15, 4500      # cards a call; its longest answer
CEIL_INR = 15.0      # the most the check may ever cost for one model and wording, on Google's free credit or the month's money
TRIES = 3      # a check for which nothing was paid is tried on so many days; one that was paid is never bought again


def version():
    """Everything that makes the judge THIS judge: its role, the model behind it, its wording, and the set it is asked."""
    from whatifs import models as M
    try: model = str(M.model(CI.JUDGE_ROLE) or "")
    except Exception: model = ""
    words = [CI._JUDGE_SYSTEM_NEW if W.on() else CI._JUDGE_SYSTEM_OLD, KIND.HE_IS_IN_IT["he_judge"] if KIND.one() else "",
             [c for c in CI._judge_head.__code__.co_consts if isinstance(c, str)]]      # and what is written into it when it is put together
    return hashlib.sha256(json.dumps([CI.JUDGE_ROLE, model, words, PAIRS, TG.REJECTED]).encode()).hexdigest()[:12]


def _kept(v): return next((d for r, d in CI.newest(ROW) if str(r.get("id")) == v), {})


def _keep(v, now, d): SPL._row(ROW, v, now, json=json.dumps(dict(d, at=now.strftime("%Y-%m-%d")), separators=(",", ":")))


def judge_role():
    """The role that judges ideas now: the stronger one while the check of this very judge found it under the line and one round's money holds it beside the ideas' call. Never raises."""
    try:
        from whatifs import comicwrite as CW
        if not S("IDEA_JUDGE_CHECK_ON", bool) or not _kept(version()).get("under"): return CI.JUDGE_ROLE
        size = (CI.SIZE + 800 if W.on() else CI.SIZE) + DIR.tokens()      # as comicidea._room counts a round's two calls
        return STRONG_ROLE if CW.price(CI.IDEA_ROLE, (size, CI.IDEA_TOKENS)) + CW.price(STRONG_ROLE, (size, CI.JUDGE_LEAST)) <= CI.ROUND_INR else CI.JUDGE_ROLE
    except Exception as x:
        log(f"idea judge: which model judges was not read, the usual one does ({scrub(x)[:120]})", "WARN"); return CI.JUDGE_ROLE


def _free_inr(now):
    """What Google's free credit still holds this month: the judge of ideas is a Google model, and the Claude credit pays Claude alone."""
    from whatifs.org import finance as FIN
    return max(0.0, FIN.google_credit_inr(now) - FIN.google_cover(now))


def _asked(): return CI._ASKED_NEW if W.on() else CI._ASKED_OLD


def _no(v): return v is False or bool(re.match(r"\W*(no|false)\b", str(v or ""), re.I))


def _yes(v, q): return not _no(v.get(q)) if KIND.one() else CI._yes(v.get(q))      # as comicidea.judge reads an answer


def _rank(v):
    """Higher = the judge puts it further up, in comicidea.judge's order: its yeses, then what holds the viewer, then "best"."""
    holds = v.get("holds") if isinstance(v.get("holds"), dict) else {}
    try: best = float(v.get("best") or 0)
    except (TypeError, ValueError): best = 0.0
    return (sum(_yes(v, q) for q in _asked()), sum(not _no(holds.get(q)) for q in KIND.HOLDS) if KIND.one() else 0, best)


def _cards(titles):
    """(the pairs whose two titles read, [(key, words)]): their titles and his refused lines, blind, in an order each one's own hash decides."""
    have = [(h, f) for h, f in PAIRS if str(titles.get(h) or "").strip() and str(titles.get(f) or "").strip()]
    got = [(i, " ".join(str(titles[i]).split())) for p in have for i in p] + [(f"R{k}", r) for k, r in enumerate(TG.REJECTED, 1)]
    return have, sorted(got, key=lambda c: hashlib.sha1(c[1].encode()).hexdigest())


def _plan(cards, system, left):
    """[(cards, prompt, longest answer)] of the calls, each with an equal part of what is left under the ceiling; ValueError when that holds no readable answer."""
    from whatifs import comicwrite as CW
    parts = [cards[k:k + BATCH] for k in range(0, len(cards), BATCH)]; per = CW.price(CI.JUDGE_ROLE, (0, 1000)) / 1000; plan = []
    for part in parts:
        prompt = "THE IDEAS:\n" + "\n".join(f"{n}. {t}" for n, (_k, t) in enumerate(part, 1))
        if KIND.one(): prompt += "\n\n" + KIND.hook(*[{"title": t} for _k, t in part])
        out = min(TOKENS, int((left / len(parts) - CW.price(CI.JUDGE_ROLE, (CW._in(DIR.head(system), prompt), 0))) / per))
        if out < CI.JUDGE_LEAST: raise ValueError(f"Rs {left:.0f} does not hold the check's {len(parts)} calls")
        plan.append((part, prompt, out))
    return plan


def _read(reply, part):
    """{key: its answer} of one call's reply; ValueError when a card got none."""
    from whatifs import comicwrite as CW
    d = CW._json(reply); out = {}
    for v in (d.get("ideas") if isinstance(d, dict) else d) or []:
        try: n = int(v.get("n"))
        except (TypeError, ValueError, AttributeError): continue
        if 1 <= n <= len(part): out.setdefault(part[n - 1][0], v)
    if len(out) < len(part): raise ValueError(f"{len(part) - len(out)} of {len(part)} cards got no answer")
    return out


def prove(now=None, ask=None, fetch=None):
    """From comicidea.weekly: the judge as it stands is checked once, on Google's free credit where that holds it, else on the month's money through its door, never over
    CEIL_INR in all. It decides only who judges: no idea and no film is taken or dropped by it. Titles are read at run time and never kept. Returns what was found, or None. Never raises."""
    try:
        if not S("IDEA_JUDGE_CHECK_ON", bool): return None
        from whatifs import comicwrite as CW
        now = now or now_utc(); v = version(); old = _kept(v); ep = f"CIR-judge-{v}"
        if "share" in old or old.get("done") or int(old.get("tries") or 0) >= TRIES or old.get("at") == now.strftime("%Y-%m-%d"): return None
        if _free_inr(now) < CEIL_INR:
            from whatifs import governor as G
            ok, why = G.extras_allowed(CEIL_INR, kind="extra")
            if not ok: _keep(v, now, dict(old, waits=f"the month's money: {why}"[:160])); return None
        answered = 0
        try:
            have, cards = _cards((fetch or TG.titles)([i for p in PAIRS for i in p]))
            if len(have) < len(PAIRS) * LINE: raise ValueError(f"only {len(have)} of {len(PAIRS)} pairs have both titles to read")
            system = CI._judge_system(); plan = _plan(cards, system, CEIL_INR - float(CI._spent(ep) or 0))
            purse = CI.Purse(ask or CW._door, ep, stop=CEIL_INR); got = {}
            for part, prompt, out in plan:
                reply = purse(CI.JUDGE_ROLE, prompt, system=system, max_tokens=out, step="judgecheck"); answered += 1
                got.update(_read(reply, part))
        except Exception as x:
            paid = answered > 0 or float(CI._spent(ep) or 0) > 0      # what was paid is never bought again
            _keep(v, now, {"tries": int(old.get("tries") or 0) + 1, "done": paid, "why": scrub(x)[:160]})
            log(f"idea judge: its check did not run through ({scrub(x)[:160]}): the same judge stays", "WARN"); return None
        right = sum(_rank(got[h]) > _rank(got[f]) for h, f in have)      # a tie is against, as in the topic gate
        through = sum(all(_yes(got[f"R{k}"], q) for q in _asked()) for k in range(1, len(TG.REJECTED) + 1))
        share = right / len(have)
        found = {"share": round(share, 3), "right": right, "pairs": len(have), "refused_let_through": through, "under": share < LINE or through > 0}
        _keep(v, now, found)
        log(f"idea judge: checked on known hits and flops: {right} of {len(have)} right (the line is {LINE:.0%}), {through} refused line(s) let through")
        if found["under"]: _tell(found, v)
        return found
    except Exception as x:
        log(f"idea judge: its check broke and changed nothing ({scrub(x)[:160]})", "WARN"); return None


def _tell(d, v):
    """His one line for this judge."""
    from whatifs import notify
    through = f", and it let {d['refused_let_through']} of the {len(TG.REJECTED)} lines you refused through" if d["refused_let_through"] else ""
    then = "From now on the stronger model judges the ideas." if judge_role() == STRONG_ROLE else "A round's money does not hold the stronger model, so the same judge stays."
    try: notify.send("advisor", f"The judge of our film ideas was checked on known hits and flops: it put the hit above its flop in {d['right']} of {d['pairs']} pairs{through}. {then} No film is thrown away and nothing stops.",
                     episode="IDEA-JUDGE", dedupe_key=f"advisor|IDEA-JUDGE|{v}")
    except Exception as x: log(f"idea judge: the owner's line was not sent: {scrub(x)[:120]}", "WARN")
