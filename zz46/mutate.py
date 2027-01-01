"""Each rule of mends 4 and 6 taken out once: its test must be red."""
import subprocess, sys
M = [("the people's sheets lie beside", "whatifs/paintbuy.py", "        if pics: said.append(", "        pics = []\n        if pics: said.append(", "painters_eye"),
     ("the wide painting lies beside", "whatifs/paintbuy.py", "        if any(wide): pics.append", "        if False: pics.append", "painters_eye"),
     ("a nose is noted", "whatifs/paintbuy.py", 'if x is False: f["nose"] = True', "pass", "painters_eye"),
     ("the source is kept before the enlarger", "whatifs/paintbuy.py", 'if sheet.get("flow") in ("wide", "tall"): BS.keep(raw, final)', "pass", "every_scene_sheet"),
     ("the changed places are noted", "whatifs/paintbuy.py", '            f["changed"] = at\n', "", "buyer_keeps"),
     ("an upright one is judged", "whatifs/paintbuy.py", 'if at and sheet.get("flow") == "tall":', "if False:", "buyer_keeps"),
     ("wrong people lead the list", "whatifs/earlylook.py", '        if n in bad: out.append((0, n, "people", scrub(bad[n])[:80]))', "        if n in bad: pass", "a_wrong_person"),
     ("no opinion over a fact", "whatifs/earlylook.py", 'if x.get("fact") in ("people", "lent") and', "if False and", "a_wrong_person"),
     ("the cast lies beside the look", "whatifs/earlylook.py", "ep)) if cast else None; kind", "ep)) if False else None; kind", "a_wrong_person"),
     ("the answers are kept", "whatifs/earlylook.py", 'SF._store(p, "looked", wd, [LF.FILE]); p["early_looked"] = True', "pass", "no_second_look"),
     ("too many are not believed", "whatifs/earlylook.py", "if len(seen) >= LF.DOUBT_LEAST and len(bad) > LF.DOUBT * len(seen)", "if False", "not_believed"),
     ("a borrowed painting", "whatifs/earlylook.py", 'elif shot["flow"].get("lent"): out', 'elif False: out', "borrowed_painting"),
     ("a spare is used", "whatifs/earlylook.py", "if not e[\"weak\"] and not spare: return", "if not e[\"weak\"]: return", "second_painting"),
     ("a no lays the source back", "whatifs/earlylook.py", "if not BS.back(path, BS.source_name(path), at): continue", "if True: continue", "on_a_no_alone"),
     ("once more upright", "whatifs/flowplan.py", "    if gone:      # left out", "    if False:      # left out", "upright_painting_with"),
     ("the line between clean and spoiled", "whatifs/beside.py", "rank[m < FLOOR] = 0", "rank[m < 300] = 0", "tiles_a_smear"),
     ("the people's two sheets side by side", "whatifs/paintbuy.py", "filled = people_kept(path, str(fault)[:160], filled)", "pass", "two_faulty"),
     ("which came first is not said and still known", "whatifs/paintbuy.py", '(side == "A") != bool(swap)', '(side == "A") == bool(swap)', "two_faulty"),
     ("the better first one goes into the store", "whatifs/paintbuy.py", "shutil.copy(one, path); _keep_order(kept_name(ep, sid, key), path, key); sheet", "shutil.copy(one, path); sheet", "two_faulty"),
     ("its fault is told to the painter's eye", "whatifs/flowplan.py", "PB.STILL[path] = next(", "_no = next(", "two_faulty"),
     ("love never goes back to the first", "whatifs/paintbuy.py", 'held = None if isinstance(sheet.get("grown"), list) else _first_look', "held = _first_look", "sound_sheet"),
     ("no room, no question", "whatifs/paintbuy.py", "if one and _pays(fid, float(STR.look_inr()), pays): first, was", "if one: first, was", "sound_sheet")]
bad = 0
for name, p, a, b, k in M:
    s = open(p, encoding="utf-8").read()
    if s.count(a) != 1: print("MUTATE NOT FOUND", s.count(a), name); bad += 1; continue
    open(p, "w", encoding="utf-8", newline="\n").write(s.replace(a, b))
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests/test_beside_1jan.py", "-k", k, "--tb=line", "--show-capture=no"], capture_output=True, text=True)
    print("MUTATE", "red" if r.returncode == 1 else f"NOT RED ({r.returncode})", "::", name, "::", r.stdout.strip().split("\n")[-1][:110], flush=True); bad += r.returncode != 1; open(p, "w", encoding="utf-8", newline="\n").write(s)
sys.exit(bool(bad))
