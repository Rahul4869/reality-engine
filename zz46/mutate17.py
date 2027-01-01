"""Each rule of row 17 taken out once: its test must be red."""
import subprocess, sys
P, V = "whatifs/paintalive.py", "whatifs/movers.py"
M = [("a Short may have the next maker", P, "if (film_ or short_) and not alone else []", "if film_ and not alone else []", "stays_at_google"),
     ("the first scene by the cell", P, 'short_ and str(S("SHORT_FIRST_BY")).strip().lower() == "movers"', "False", "cells_word"),
     ("the first scene stays at Google", P, "idle and not short_ or short_ and", "idle or short_ and", "stays_at_google"),
     ("only who makes upright scenes", P, "and (not up or MV.shape(m, True))]", "]", "wide_scenes_only"),
     ("a scene too long", P, "if next_ and theirs(row[2]) or", "if next_ or", "too_long"),
     ("the film's stop", P, "pays = lambda inr: fits(", "pays = lambda inr: True or fits(", "films_stop"),
     ("booked on the film", P, "MV.make(name, some, payer, wd,", "MV.make(name, some, p, wd,", "stays_at_google"),
     ("no paper of a Short", P, "            if got and not up:", "            if got:", "stays_at_google"),
     ("no paper for its brake", P, "whys, name, not up)", "whys, name)", "brake_of"),
     ("the brake is remembered", P, 'if one.get("alive_brakes"): p["alive_brakes"]', 'if False: p["alive_brakes"]', "may_begin"),
     ("begun though the machine is shut", P, "or phone_beside(film)):", "or False):", "may_begin"),
     ("who can stand for a Short", P, "any(MV.shape(m, True) for m in MV.able(None))", "bool(MV.able(None))", "can_stand")]
bad = 0
for name, p, a, b, k in M:
    s = open(p, encoding="utf-8").read()
    if s.count(a) != 1: print("MUTATE17 NOT FOUND", s.count(a), name); bad += 1; continue
    if "--look" in sys.argv: continue
    open(p, "w", encoding="utf-8", newline="\n").write(s.replace(a, b))
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_short_movers_1jan.py", "-k", k, "--tb=line", "--show-capture=no"], capture_output=True, text=True)
    print("MUTATE17", "red" if r.returncode == 1 else f"NOT RED ({r.returncode})", "::", name, "::", r.stdout.strip().split("\n")[-1][:110], flush=True); bad += r.returncode != 1; open(p, "w", encoding="utf-8", newline="\n").write(s)
sys.exit(bool(bad))
