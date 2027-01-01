"""One small paid proof (1 Jan 2027): may Google's yes/no model (gemini-decision-2) be the FIRST eye on a painted page, before the long look? See docs/CURRENT/SYSTEM.md."""
# python tools/decision_proof.py FOLDER          asks nobody: counts the cases and says the most it can cost
# python tools/decision_proof.py FOLDER --pay    asks, books each request as DECISION-PROOF, says PASSED, FAILED or NO VERDICT
#
# FOLDER holds cases.json and its pictures (private, never in the repo): [{"pic": "a.jpg", "truth": "good" | "real" | "built", "people": ["who must be seen", ...],
# "plan": [["a question whose right answer is yes", "what yes means", "what no means"], ...]}]. real = a fault the long look found in a bought page, built = a fault made on purpose.
# It prints numbers only. THE RULE below was written before the run and is not changed after it.
import base64, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

NAME, MODEL, URL = "DECISION-PROOF", "gemini-decision-2", "https://generativelanguage.googleapis.com/v1beta/decisions"
USD_M = 0.10                 # dollars a million tokens in, none out (Google's price page, read 1 Jan 2027)
STOP_INR = 15.0              # its own stop, whatever else is allowed
PIC_TOK, TEXT_TOK = 5000, 60 # the most one picture is counted at; what a question is counted at beside its letters
SEEN, ONCE, WRITING = 0.90, 0.80, 0.10      # sure enough: who must be there is there; is there once; there is writing in it
# THE RULE
REAL_MISSED_MOST = 0         # of the faults the long look really found none may be called clean
BUILT_MISSED_MOST = 1        # of the faults made on purpose one at most
GOOD_DOUBTED_MOST = 0.30     # of the good pictures at most this share may be doubted: past it the long look is asked nearly as often as today
SILENT_MOST = 2              # so many pictures without an answer and there is no verdict


def questions(case):
    """The questions for one picture: each asks for one thing and is put so that the wished answer is plain."""
    q = {}
    for i, who in enumerate(case.get("people") or []):
        q[f"seen_{i}"] = {"type": "noul", "instructions": f"Is {who} seen in this picture?", "criteria": {
            "true_description": "A figure that fits this description in hair, clothes and build is drawn in the picture, near or far.", "false_description": "No figure in the picture fits this description."}}
        q[f"once_{i}"] = {"type": "noul", "instructions": f"Is {who} drawn exactly once in this picture?", "criteria": {
            "true_description": "One single figure fits this description; everybody else is another person.", "false_description": "The same person is drawn two or more times, or is not drawn at all."}}
    for i, (ask, yes, no) in enumerate(case.get("plan") or []):
        q[f"plan_{i}"] = {"type": "noul", "instructions": ask, "criteria": {"true_description": yes, "false_description": no}}
    q["writing"] = {"type": "noul", "instructions": "Does this picture show written letters, words, names or numbers?", "criteria": {
        "true_description": "Writing that can be read, or half read, anywhere in it: on a ship, a sign, clothes or skin.", "false_description": "No writing at all. Ornaments, hooks, rings, buttons, cracks and lamps are no writing."}}
    q["hands"] = {"type": "noul", "instructions": "Does every open hand that is seen whole have a thumb and four fingers?", "criteria": {
        "true_description": "Each open hand seen whole has five digits, or no open hand is seen whole.", "false_description": "An open hand seen whole has fewer or more than five digits."}}      # told, never judged here: hands stay with the long look
    return q


def least(answers, seen=SEEN, once=ONCE, writing=WRITING):
    """Is the picture clean and sure by the rule's figures?"""
    for k, v in answers.items():
        if k.startswith(("seen_", "plan_")) and v < seen or k.startswith("once_") and v < once or k == "writing" and v > writing: return False
    return True


def most_usd(case):
    return (PIC_TOK + sum(TEXT_TOK + len(json.dumps(v)) / 2 for v in questions(case).values())) * USD_M / 1e6


def ask(case, folder):
    """{question: probability of yes}, or None where no whole answer came. Money is held at its most before the request and booked from Google's own count."""
    import requests
    from whatifs import governor as G
    from whatifs import core
    from whatifs.core import env, scrub
    q = questions(case); dear = most_usd(case)
    with open(os.path.join(folder, case["pic"]), "rb") as f: pic = base64.b64encode(f.read()).decode()
    body = {"model": MODEL, "input": [{"type": "image", "data": pic, "mime_type": "image/jpeg", "resolution": "high"}], "questions": q}
    try:
        with G.holding_usd(dear): r = requests.post(URL, headers={"x-goog-api-key": env("GEMINI_KEY")}, json=body, timeout=120)
    except G.NoRoom: raise
    except Exception as e:
        core.cost("gemini_decision", "google", 0, dear, NAME, role="proof", model=MODEL, basis="lost"); print(f"  no answer ({type(e).__name__})"); return None      # sent, nobody knows: counted at its most
    if r.status_code != 200: print(f"  no answer (code {r.status_code}: {scrub(r.text)[:200]})"); return None
    try: j = r.json()
    except Exception: j = {}
    tok = int((j.get("usage") or {}).get("total_input_tokens") or 0); usd = tok * USD_M / 1e6 if tok else dear
    core.cost("gemini_decision", "google", 0, usd, NAME, role="proof", model=MODEL, in_tok=tok, out_tok=0, basis="measured" if tok else "most")
    try: got = {k: float(j["answers"][k]["noul"]) for k in q}
    except Exception: print("  no whole answer"); return None
    return got


def verdict(rows):
    """("PASSED" | "FAILED" | "NO VERDICT", the plain figures) of [(truth, answers or None)]."""
    n = lambda t: [a for x, a in rows if x == t and a is not None]
    silent = sum(1 for _, a in rows if a is None)
    real, built, good = n("real"), n("built"), n("good")
    miss_r, miss_b, doubt = sum(map(least, real)), sum(map(least, built)), sum(1 for a in good if not least(a))
    said = (f"real faults called clean {miss_r} of {len(real)} (most {REAL_MISSED_MOST}), made faults called clean {miss_b} of {len(built)} (most {BUILT_MISSED_MOST}), "
            f"good pictures doubted {doubt} of {len(good)} (most {int(GOOD_DOUBTED_MOST * len(good))}), no answer {silent} (most {SILENT_MOST})")
    if silent > SILENT_MOST or not (real and built and good) or any(x == "real" and a is None for x, a in rows): return "NO VERDICT", said
    return ("PASSED" if miss_r <= REAL_MISSED_MOST and miss_b <= BUILT_MISSED_MOST and doubt <= GOOD_DOUBTED_MOST * len(good) else "FAILED"), said


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv); pay = "--pay" in a; folder = next(x for x in a if not x.startswith("--"))
    with open(os.path.join(folder, "cases.json"), encoding="utf-8") as f: cases = json.load(f)
    from whatifs.core import S, flush_costs
    rate = S("USD_INR", float); most = sum(map(most_usd, cases)) * rate
    kinds = ", ".join("%d %s" % (sum(c["truth"] == t for c in cases), t) for t in ("good", "real", "built"))
    print(f"{len(cases)} pictures ({kinds}), {sum(len(questions(c)) for c in cases)} questions, at most Rs {most:.2f}, stop Rs {STOP_INR:.0f}")
    if any(not os.path.isfile(os.path.join(folder, c["pic"])) for c in cases): print("a picture is missing: nothing is asked"); return 2
    if not pay: print("dry: nobody was asked"); return 0
    rows, held = [], 0.0
    for i, c in enumerate(cases):
        dear = most_usd(c) * rate
        if held + dear > STOP_INR: print(f"its own stop: {len(cases) - i} pictures are not asked"); rows += [(x["truth"], None) for x in cases[i:]]; break
        held += dear; got = ask(c, folder); rows.append((c["truth"], got))
        if i == 2 and not any(x for _, x in rows): print("no answer three times: the rest is not asked"); rows += [(x["truth"], None) for x in cases[3:]]; break
        if got: print(f"{i + 1:2d} {c['truth']:5s} {'clean ' if least(got) else 'doubt '} " + " ".join(f"{k}={v:.3f}" for k, v in got.items()))
    flush_costs(); word, said = verdict(rows); print(f"{word}: {said}")
    for seen in (0.5, 0.7, 0.8, 0.95, 0.98):      # only to learn from: the rule above is the rule
        got = [(t, x) for t, x in rows if x is not None]
        print(f"  with {seen:.2f}: faults called clean {sum(least(x, seen, seen - 0.1, 1 - seen) for t, x in got if t != 'good')}, good doubted {sum(not least(x, seen, seen - 0.1, 1 - seen) for t, x in got if t == 'good')}")
    return 0 if word == "PASSED" else 1


if __name__ == "__main__": sys.exit(main())
