"""Each rule taken out of the code once: its test must be red."""
import subprocess, sys
P = "whatifs/paintalive.py"
M = [("silent judge ends the hand-over", "if next_ and not silent: hand_over()", "if next_: hand_over()", "nobody_answers_at_the_machine"),
     ("no second lot nobody can judge", "if 2 * len(set(got) - unread) < len(got): return", "if False: return", "bought_clip_nobody"),
     ("an unjudged bought clip is kept", "if k in unread and MV.maker_of(z)}; out.update", "if False}; out.update", "bought_clip_nobody"),
     ("only its own clips lift the machine's brake", 'if not c.get("by")} for g in', "if True} for g in", "never_lift"),
     ("the next maker's brake", "if len(no) > REFUSED_FEW and made.get(name) != LF.sign(): _brake(p, some", "if len(no) > 99 and made.get(name) != LF.sign(): _brake(p, some", "brake_counts"),
     ("a film nobody may move ends", 'for j in rest_): out["why"] = NO_MONEY[0]', "for j in rest_): pass", "any_more_ends"),
     ("the film's own stop", "got = MV.make(name, some, p, wd, pays,", "got = MV.make(name, some, p, wd, lambda inr: True,", "over_the_films_own_stop"),
     ("one start a film", "came = ask_for(lot + rest, watch=watch)", "came = ask_for(lot, watch=watch)", "good_film_is_one_start"),
     ("the first named that may", "for at_, name in enumerate(next_):", "for at_, name in enumerate(next_[::-1]):", "first_named_maker"),
     ("what came good is not bought", 'left = lambda: [j for j in jobs if not good.get(j["key"]) and', "left = lambda: [j for j in jobs if", "good_film_is_one_start"),
     ("the order is watched", "bad_lot = lambda: len(no) > REFUSED_FEW or", "bad_lot = lambda: False and", "twelve_refused")]
s = open(P, encoding="utf-8").read(); bad = 0
for name, a, b, k in M:
    if s.count(a) != 1: print("MUTATE", name, "NOT FOUND", s.count(a)); bad += 1; continue
    open(P, "w", encoding="utf-8", newline="\n").write(s.replace(a, b))
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_movers_1jan.py", "-k", k, "--tb=line", "--show-capture=no"], capture_output=True, text=True)
    print("MUTATE", "red" if r.returncode == 1 else f"NOT RED ({r.returncode})", "::", name, "::", r.stdout.strip().split("\n")[-1][:120], flush=True); bad += r.returncode != 1
open(P, "w", encoding="utf-8", newline="\n").write(s); sys.exit(bool(bad))
