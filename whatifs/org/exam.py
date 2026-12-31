"""Gold sets and exams (V4c step 3): pairs whose right answer is made, and the share of them a judge gets right - every call a credit-only call. See docs/CURRENT/SYSTEM.md."""
# A gold pair = a text that passed (`good`) and its twin with ONE planted flaw (`bad`). An exam asks a card's own judge about every live pair in both orders;
# a pair is right_both when the judge prefers the good text in both. The gate (`passes`) reads the CODE-planted pairs only: a writer's flaw is not true by construction.
from __future__ import annotations
import datetime as dt
import difflib, hashlib, json, re
from whatifs.core import S, store, now_utc, iso

TAB = "Gold"                # its tab: only this module names it (tests/test_v12_v4c_3.py, the bad-twin scan); the tick reads it in its one batch (manage)
_PAIRS_PER_JOB = 5          # the most pairs one daily gold job makes (its estimate is that many x GOLD_PAIR_EST_INR)

# ---------------------------------------------------------------- the cards: the judges the pipeline trusts, each ON A CLAUDE CHAIN (so every call is the credit's)
def _short_texts(st):
    from whatifs import shorts2 as SH, formats as FMT
    out = []
    for h in SH.history(500):
        sc = h.get("script")
        if isinstance(sc, str):
            try: sc = json.loads(sc)
            except ValueError: sc = None
        t = "\n".join(FMT.short_lines(sc)) if isinstance(sc, dict) else ""
        if t.strip(): out.append(t)
    return out

def _premise_texts(st):
    return [str(r.get("premise") or "").strip() for r in st.rows("Premise_Bench") if str(r.get("status")) == "USED" and str(r.get("premise") or "").strip()]

def _long_texts(st):
    """The long scripts production adopted (Script_Previews USED), as the doctor reads them, beats and all (RULINGS_U3l 1)."""
    from whatifs import preview as PV
    out = []
    for r in st.rows("Script_Previews"):
        if str(r.get("status")) != "USED": continue
        try: t = str((((PV._unpack(r.get("room_json")) or {}).get("room") or {}).get("script") or {}).get("script") or "")
        except Exception: t = ""
        if t.strip(): out.append(t)
    return out

def _ask_short(a, b, ep, role):
    """The Shorts jury's Claude judge, production's own `room2._jury_ask` with its own rubric, two texts: "first" | "second" | None."""
    from whatifs import room2 as R2
    rk, _ = R2._jury_ask(role, R2._rubric("drafts"), [a, b], "", ep)
    return {"A": "first", "B": "second"}.get(rk[0] if rk else "")

def _ask_premise(a, b, ep, role):
    """The premise judge, production's own `premise._judge` with its own prompt, two pitches: "first" | "second" | None (a tie is no answer)."""
    from whatifs import premise as PR
    from whatifs.data import PREMISE_CRITERIA
    got = PR._judge(role, [{"premise": a, "headline": ""}, {"premise": b, "headline": ""}], [], ep, "premise_judge_claude")
    def tot(i):
        s = got.get(f"p{i}") or {}
        try: return sum(float(s.get(c, 0) or 0) for c in PREMISE_CRITERIA)
        except (TypeError, ValueError): return 0.0
    x, y = tot(1), tot(2)
    return "first" if x > y else "second" if y > x else None

def _sig_short():
    from whatifs import room2 as R2
    return str(R2._rubric("drafts"))

def _sig_premise():
    from whatifs import prompts as P
    return str(P.PREMISE_JUDGE)

# `hook_line` (hooks._judge asks role "critic" = Gemini first) is NOT a card: its production judge is not on a Claude chain (TYPED, memo 1).
# `long_script` is the long writers' room's Claude juror (room2 jury_claude, the "drafts" rubric) - the script doctor's pair judge (RULINGS_U3l 1).
CARDS = {"short_script": {"judge": "jury_claude", "source": _short_texts, "ask": _ask_short, "sig": _sig_short},
         "premise": {"judge": "premise_judge", "source": _premise_texts, "ask": _ask_premise, "sig": _sig_premise},
         "long_script": {"judge": "jury_claude", "source": _long_texts, "ask": _ask_short, "sig": _sig_short}}
LEFT_OUT = {"hook_line": "its judge, role critic, starts on a Gemini chain: an exam would judge a Claude model in its place"}      # RULINGS_U3j 6.2, RULINGS_U3m C3: a CLOSED list, never in CARDS

# ---------------------------------------------------------------- the flaws
def _sentences(t): return [s for s in re.split(r"(?<=[.!?])\s+", str(t).strip()) if s]

def _plant_ai(t):
    from whatifs.data import AI_TELLS
    ss = _sentences(t); k = min(1, len(ss) - 1); ph = AI_TELLS[int(hashlib.sha1(str(t).encode("utf-8")).hexdigest(), 16) % len(AI_TELLS)]
    ss[k] = ph[:1].upper() + ph[1:] + ": " + ss[k]; return " ".join(ss)

def _caught_ai(t):
    from whatifs import room
    return bool(room.ai_tells(t))

def _plant_numbers(t):
    ss = _sentences(t); h = int(hashlib.sha1(str(t).encode("utf-8")).hexdigest(), 16)
    ss[-1] = ss[-1].rstrip(".!? ") + f", {1000 + h % 8000:,} of {10000 + h // 7 % 80000:,}, {10 + h // 11 % 80}.{h // 13 % 10} times the rate."; return " ".join(ss)

def _caught_numbers(t):
    from whatifs.org import audience as AUD
    return bool(AUD.numbers_report(t)["problems"])

def _plant_ask(t):
    from whatifs.specials import ASKS
    return str(t).rstrip() + " " + sorted(ASKS.values())[int(hashlib.sha1(str(t).encode("utf-8")).hexdigest(), 16) % len(ASKS)]

def _plant_repeat(t):
    ss = _sentences(t); ss.insert(1, ss[0]); return " ".join(ss)

FLAWS = {"ai_phrase": {"plant": _plant_ai, "caught": _caught_ai}, "numbers": {"plant": _plant_numbers, "caught": _caught_numbers},
         "ask": {"plant": _plant_ask, "caught": None}, "repeat": {"plant": _plant_repeat, "caught": None},
         "no_stake": {"plant": None, "caught": None}, "lecture": {"plant": None, "caught": None}}
_WRITER = {"no_stake": "take out whatever makes a listener need the answer, so that nothing is at stake any more (keep every fact)",
           "lecture": "turn one passage into a flat explanation spoken at the audience, the way a lecture reads (keep every fact)"}

def _changed_pct(a, b):
    wa, wb = str(a).split(), str(b).split()
    m = sum(x.size for x in difflib.SequenceMatcher(None, wa, wb, autojunk=False).get_matching_blocks())
    return 100.0 * (max(len(wa), len(wb)) - m) / max(1, len(wa))

# ---------------------------------------------------------------- the pairs
def _j(s):
    try: d = json.loads(s) if isinstance(s, str) and s else (s or {})
    except ValueError: d = {}
    return d if isinstance(d, dict) else {}

def _live(card, st=None):
    return [r for r in (st or store()).rows("Gold") if r.get("card") == card and r.get("state") == "live"]

def _exams(card, st=None):
    return sorted((r for r in (st or store()).rows("Exams") if r.get("card") == card), key=lambda r: str(r.get("ts")))

def newest(card):
    """The card's newest exam row or None."""
    rows = _exams(card); return rows[-1] if rows else None

def _age_d(row, now): return (now.date() - dt.date.fromisoformat(str(row.get("ts"))[:10])).days

def _full(card):
    """THE CARD'S OWN GATE: its two newest exams are both at or above 95 - it gets no more pairs."""
    rows = _exams(card)[-2:]
    try: return len(rows) == 2 and all(float(r.get("score_pct") or 0) >= 95 for r in rows)
    except (TypeError, ValueError): return False

def live_pairs(now=None):
    """The live pairs of every card (the exam's cost line)."""
    from whatifs.org import finance as FIN
    if not FIN.on() or not S("EXAM_ON", bool): return 0
    return sum(len(_live(c)) for c in CARDS)

def to_seed(now=None):
    """The pairs still to seed over the cards: GOLD_PAIRS_PER_CARD less the card's live pairs, none for a card that is full (the gold line of the cost model)."""
    from whatifs.org import finance as FIN
    if not FIN.on() or not S("EXAM_ON", bool): return 0
    return sum(0 if _full(c) else max(0, S("GOLD_PAIRS_PER_CARD", int) - len(_live(c))) for c in CARDS)

def _plant(flaw, good, now, i):
    from whatifs.org import finance as FIN
    from whatifs.models import ask
    f = FLAWS[flaw]
    if f["plant"]: return f["plant"](good), "code"
    system = ("You prepare ONE test text for a judge. Return the SAME text with exactly ONE change: " + _WRITER[flaw] + ". Change nothing else - not one other "
              "word, not the order, not the length. Return the text only, no comment.")
    out = ask("gold", system, "TEXT:\n" + good, want_json=False, max_tokens=3000, temperature=0.4, episode=FIN.wide_id("gold", now, i), fake_key="gold")
    return str(out or "").strip(), "writer"

def seed(card, now=None, limit=None):
    """Until the card holds GOLD_PAIRS_PER_CARD live pairs: the next source text not yet used, the flaw the card has least of, planted by code or by ONE
    credit-only call, then THE CONSTRUCTION CHECK (K2). -> {made, dropped, refused}; a text is used once, whatever came of it."""
    now = now or now_utc(); out = {"made": 0, "dropped": 0, "refused": 0}; dropped = 0
    from whatifs.org import finance as FIN
    if not FIN.on() or not S("EXAM_ON", bool) or _full(card): return out
    c = CARDS[card]; st = store(); rows = [r for r in st.rows("Gold") if r.get("card") == card]
    want = max(0, S("GOLD_PAIRS_PER_CARD", int)) - sum(1 for r in rows if r.get("state") == "live")
    want = min(want, limit) if limit else want
    used = {r.get("source_ref") for r in rows}; i = len(rows)
    for good in c["source"](st):
        if out["made"] >= want: break
        ref = hashlib.sha1(good.encode("utf-8")).hexdigest()[:12]
        if ref in used: continue
        used.add(ref); n = {f: sum(1 for r in rows if r.get("flaw") == f and r.get("state") in ("live", "dropped")) for f in FLAWS}; flaw = min(FLAWS, key=lambda f: n[f])
        bad, by = _plant(flaw, good, now, i); caught = FLAWS[flaw]["caught"]
        row = {"id": f"{card}-{ref}", "card": card, "flaw": flaw, "good": good, "bad": bad, "source_ref": ref, "planted_by": by, "created": iso(now), "state": "dropped"}
        i += 1; st.append("Gold", [row]); rows.append(row)
        if by == "writer" and (not bad or bad == good or _changed_pct(good, bad) > S("GOLD_EDIT_MAX_PCT", float)):
            row["state"] = "refused"; st.update("Gold", "id", row["id"], {"state": "refused"}); out["refused"] += 1; continue
        if caught is not None and not (caught(bad) and not caught(good)): dropped += 1; continue
        row["state"] = "live"; st.update("Gold", "id", row["id"], {"state": "live"}); out["made"] += 1
    out["dropped"] = dropped; return out


def plant_holdout(card, n, st, now):
    """RULING CR-R5 R1 + RUL-M3G: the holdout of a ladder arm, planted BY CODE when the arm is applied - n new live pairs of the card from its source texts
    not yet used, outside GOLD_PAIRS_PER_CARD and the card's full gate. Only the code planters run: no call, nothing spent; a text is used once, as in
    seed(). It lives here because only this module names the Gold tab (a bad twin never leaves the exam, [R1-c3]). -> the ids of the live pairs planted."""
    rows = [r for r in st.rows("Gold") if r.get("card") == card]; used = {r.get("source_ref") for r in rows}
    flaws = [f for f, d in FLAWS.items() if d["plant"]]; out = []; i = 0
    for good in CARDS[card]["source"](st):
        if len(out) >= n: break
        ref = hashlib.sha1(str(good).encode("utf-8")).hexdigest()[:12]
        if ref in used: continue
        used.add(ref); flaw = flaws[i % len(flaws)]; i += 1; f = FLAWS[flaw]; bad = f["plant"](good)
        ok = f["caught"] is None or bool(f["caught"](bad) and not f["caught"](good))
        st.append("Gold", [{"id": f"{card}-{ref}", "card": card, "flaw": flaw, "good": good, "bad": bad, "source_ref": ref, "planted_by": "code",
                            "created": iso(now), "state": "live" if ok else "dropped"}])
        if ok: out.append(f"{card}-{ref}")
    return out

# ---------------------------------------------------------------- the exam
def _judge_id(card, role=None):
    from whatifs import models as M
    c = CARDS[card]; r = role or c["judge"]
    return f"{r}:{M.route(r)[0]}:{hashlib.sha1(c['sig']().encode('utf-8')).hexdigest()[:8]}"

def run(card, now=None, chain=None):
    """For every live pair two calls of the card's judge (good first, then bad first), each credit-only (K3). A run that follows NEW pairs asks only the new
    pairs and carries the older results forward; a FULL run asks all (every EXAM_EVERY_D days, when the judge's model or prompt differs, for another chain).
    `chain` = a chain to examine in the judge's place (step 15): only one that starts on Claude (K4). -> the Exams row."""
    from whatifs.org import finance as FIN
    from whatifs import models as M
    now = now or now_utc(); c = CARDS[card]; st = store()
    if chain is not None and not isinstance(chain, str): raise ValueError("a chain to examine is a key of models.CHAINS")          # RULINGS_U3j 6.6: a list is unhashable - refused before the `in` below
    if chain is not None and chain not in M.CHAINS: raise ValueError("a chain to examine is a key of models.CHAINS")          # RULINGS_U3j 6.6: a list is not a route
    if chain and not M.starts_on_claude(chain): raise ValueError("not a Claude chain")
    role = chain if isinstance(chain, str) and chain else c["judge"]; judge = _judge_id(card, role)
    pairs = _live(card, st); prev = newest(card); got = {}
    if prev and not chain and prev.get("judge") == judge and _age_d(prev, now) < max(1, S("EXAM_EVERY_D", int)):
        got = {k: v for k, v in _j(prev.get("by_pair")).items() if k in {p["id"] for p in pairs}}
    calls = [(p, first) for p in pairs if p["id"] not in got for first in (True, False)]; ids = []; hits = {}; errs = []
    for i, (p, good_first) in enumerate(calls):
        ep = FIN.wide_id("exam", now, f"{card}.{i}")
        a, b = (p["good"], p["bad"]) if good_first else (p["bad"], p["good"]); ids.append(ep)
        try: said = c["ask"](a, b, ep, role)
        except M.LaneClosed: raise
        except Exception as e: errs.append(type(e).__name__); said = None
        hits.setdefault(p["id"], []).append(said == ("first" if good_first else "second"))
    if errs: raise RuntimeError(f"the exam of {card} lost {len(errs)} of {len(calls)} judge calls ({errs[0]}): no Exams row is written")
    for k, v in hits.items(): got[k] = "both" if all(v) else "one" if any(v) else "none"
    right_both = sum(1 for v in got.values() if v == "both"); right_one = sum(1 for v in got.values() if v == "one")
    score_pct = round(100.0 * right_both / max(1, len(pairs)), 1)
    code = [p for p in pairs if p.get("planted_by") == "code"]; code_both = sum(1 for p in code if got.get(p["id"]) == "both")
    by_flaw = {f: {"pairs": sum(1 for p in pairs if p.get("flaw") == f), "right_both": sum(1 for p in pairs if p.get("flaw") == f and got.get(p["id"]) == "both")} for f in FLAWS}
    FIN.forget(); spent = sum(float(r.get("inr") or 0) for r in st.rows("Cost_Log") if r.get("episode_id") in set(ids))
    row = {"id": f"{card}-{now:%Y%m%d%H%M%S}", "card": card, "judge": judge, "chain": chain if isinstance(chain, str) else "", "pairs": len(pairs), "right_both": right_both,
           "right_one": right_one, "score_pct": score_pct, "score_code_pct": round(100.0 * code_both / max(1, len(code)), 1) if code else 0.0,
           "by_flaw": json.dumps(by_flaw, sort_keys=True), "by_pair": json.dumps(got, sort_keys=True), "cost_inr": round(spent, 2), "ts": iso(now)}
    st.append("Exams", [row]); return row

def passes(card, now=None):
    """True while the card's newest exam scored the CODE-planted pairs at or above EXAM_PASS_PCT and is younger than max(EXAM_MAX_AGE_D, EXAM_EVERY_D + 5) days."""
    from whatifs.org import finance as FIN
    now = now or now_utc()
    if not FIN.on() or not S("EXAM_ON", bool): return False
    row = newest(card)
    if row is None or str(row.get("score_code_pct")) == "": return False
    try: score = float(row.get("score_code_pct"))
    except (TypeError, ValueError): return False
    return score >= S("EXAM_PASS_PCT", float) and _age_d(row, now) < max(S("EXAM_MAX_AGE_D", int), S("EXAM_EVERY_D", int) + 5)

def _exam_due(card, now):
    live = _live(card)
    if not live: return False
    row = newest(card)
    return (row is None or _age_d(row, now) >= max(1, S("EXAM_EVERY_D", int)) or max(str(p.get("created")) for p in live) > str(row.get("ts"))
            or row.get("judge") != _judge_id(card))

def daily(now=None):
    """Called from finance.watch: through FIN.wide_run (the one way a wide lane spends) seed each card toward its target, then examine a card whose newest
    exam is missing, older than EXAM_EVERY_D, older than its newest pair or of another judge. "off" | "closed" | {card: {lane: status}}."""
    from whatifs.org import finance as FIN
    now = now or now_utc()
    if not FIN.on() or not S("EXAM_ON", bool): return "off"
    if FIN.wide_why(now): return "closed"
    out = {}
    for card in CARDS:
        n = min(_PAIRS_PER_JOB, max(0, S("GOLD_PAIRS_PER_CARD", int) - len(_live(card))))
        if n and not _full(card):
            out.setdefault(card, {})["gold"] = FIN.wide_run("gold", S("GOLD_PAIR_EST_INR", float) * n, lambda c=card, k=n: seed(c, now, k), now)[0]
    for card in CARDS:
        if _exam_due(card, now):
            out.setdefault(card, {})["exam"] = FIN.wide_run("exam", S("EXAM_CALL_EST_INR", float) * 2 * len(_live(card)), lambda c=card: run(c, now), now)[0]
    return out
