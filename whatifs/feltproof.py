"""The proof of the felt machine (D14): ONE film of one ordeal, started by hand, written and made by the pipeline alone, kept privately with all its takes. See docs/CURRENT/SYSTEM.md."""
# FELTK 7 (23 Dec 2026): calibrate.yml, mode felt_film (a new workflow file cannot be started from a side branch). It switches the form's cells on for its OWN process (core.FORCED: the Sheet keeps every
# cell as it is), makes one film of the topic given, prints its takes and its bill, and publishes nothing. The log of a job is public: no title, no script and no line of the film is printed.
import json, os, sys
from whatifs import core, governor as G, takes as TK      # noqa: F401 (G: the proof's own money stop is asked in shorts2.run)
from whatifs.core import S, log, now_utc, store

KEYS = ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET")
TOPICS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "felt_topics.json")
CELLS = {"FELT_FORM_ON": "TRUE", "FELT_LONG_ON": "FALSE", "FELT_FREE_PICTURES_ON": "TRUE", "FELT_TRIES_ON": "TRUE", "FELT_STATES_ON": "TRUE", "FELT_EYE_ON": "TRUE", "FELT_REFUSE_ON": "TRUE", "SHORT_FACTS_ON": "TRUE", "FREE_MOTION_ON": "TRUE"}      # on for this process alone


def topics():
    with open(TOPICS, encoding="utf-8") as f: return json.load(f)

def today(premise):
    """The ids of today's Shorts of this premise: what an earlier, broken try of the proof cost counts in its stop (governor.trial_starts)."""
    d = f"{now_utc():%Y-%m-%d}"; return {str(r.get("id")) for r in store().rows("Specials") if str(r.get("ts") or "")[:10] == d and str(r.get("premise") or "").strip().lower() == premise.strip().lower()}

def no_keys():
    gone = [k for k in KEYS if not os.environ.get(k)]; return f"{' and '.join(gone)} {'are' if len(gone) > 1 else 'is'} missing from the secrets of this repository" if gone else ""

def machines():
    """The free machines' own proof (freemotion.proof_felt: two scenes, one edit, a clip and one that goes on from it, at most USD 0.95 of their credit). It writes FREE_MOTION_PROOF and makes no film. It is here because
    free_motion.yml is not on main yet, and GitHub starts no workflow file that main does not hold."""
    from whatifs import freemotion as FM
    ok = FM.proof_felt(); print("The free machines " + ("have passed their proof: a film can be asked of them (mode felt_film)." if ok else "have NOT passed their proof: no film is asked of them. The reason stands in the lines above and in the cell FREE_MOTION_PROOF.")); core.flush_log(); return 0 if ok else 1

def why_not(name):
    """Why the proof is not begun ('' = it is), asked before a word is written: the keys, the topic, the parts in the tree, the free machines' stops for a whole film."""
    if no_keys(): return no_keys()
    if name not in {t["id"] for t in topics()}: return f"'{name[:40]}' is no topic of the proof (it may be {', '.join(t['id'] for t in topics())})"
    from whatifs import publicdoor as DOOR
    why = TK.shut("", "FELT_TRIES_ON", S("FELT_FILM_USD", float)); return why + "; start this workflow with the mode felt_machines first" if "no passed proof" in why else why or DOOR.felt_lock("D")

def hear(ep):
    """The breath a film may have under it (ordeal.breath, about Rs 1), bought beside this one and laid under nothing: it is heard first, then the cell FELT_BREATH_ON lays it under the next film."""
    from whatifs import ordeal as ORD
    core.FORCED["FELT_BREATH_ON"] = "TRUE"
    try: p = ORD.breath(os.path.join(core.WORK, ep, TK.FOLDER), ep)
    finally: core.FORCED.pop("FELT_BREATH_ON", None)
    print("SOUND: his heart alone is under this film; its breath is " + ("kept beside the takes as breath.wav: listen to it before FELT_BREATH_ON is turned on" if p else "not there (the reason stands in the lines above)"))

def table(wd):
    """Every take of the film: which shot, what was wrong with it, which one is used and why. No word of the film."""
    p = os.path.join(wd, TK.FILE); print("THE TAKES")
    if not os.path.isfile(p): print("none is on record"); return
    with open(p, encoding="utf-8") as f: st = json.load(f)
    for r in st["table"]: print(" | ".join([f"shot {r['shot']}", r["what"], f"take {r['take']}", "USED" if r["used"] else "yes" if r["ok"] else "no", ", ".join(r["why"]) or "-", r.get("chosen") or "-"]))
    print(TK.says(st))

def bill(ep):
    """What this film cost, by seller: cash, the Claude credit while its lane is open, the free machines' credit."""
    core.flush_costs(); by = {}
    for r in store().rows("Cost_Log"):
        if str(r.get("episode_id")) == ep and r.get("basis") != "summary": by[str(r.get("provider"))] = by.get(str(r.get("provider")), 0.0) + float(r.get("inr") or 0)
    from whatifs.org import finance as FIN
    lane = FIN.lane(); print("THE BILL")
    for k, v in sorted(by.items()): print(f"{k}: Rs {v:.2f}" + ((" (the Claude credit pays it: its lane is open)" if lane else " (cash: no lane of the Claude credit is open)") if k == "anthropic" else " (cash)"))
    try: print(f"the free machines: USD {TK.used(ep):.2f} of their free credit, no cash")
    except Exception as e: print(f"the free machines: not counted ({type(e).__name__})")

def main(argv):
    if len(argv) != 2 or argv[0] not in ("felt_film", "felt_machines"): print("usage: python -m whatifs.feltproof felt_film|felt_machines <topic>"); return 2
    if argv[0] == "felt_machines" and not no_keys(): return machines()
    core.FORCED.update(CELLS); why = no_keys() or why_not(argv[1])
    if why: print(f"The proof is not begun: {why}. Nothing was made and nothing was paid."); return 1
    from whatifs import shorts2 as SH
    t = next(x for x in topics() if x["id"] == argv[1]); ep = f"SHF{now_utc():%Y%m%d%H%M}"; r = SH.run(force=True, publish=False, episode_id=ep, rehearse={"premise": t["premise"], "origin": "proof"}) or {}
    made = bool(r.get("made")); print("THE FILM: " + (f"made, {float(r.get('sec') or 0):.0f} s, kept privately as {ep}, status {r.get('status')}" if made else f"not made: {core.scrub(r.get('why') or r.get('skipped') or r.get('status') or 'no reason was given')[:300]}"))
    if made and not S("FELT_BREATH_ON", bool): hear(ep)
    table(os.path.join(core.WORK, ep)); bill(ep); core.flush_log(); return 0 if made else 1


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
