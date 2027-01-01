import io,subprocess,sys,os
T="tests/test_movers_1jan.py"
M=[("whatifs/paintalive.py","elif not short or idle: break","elif not short: break","passed_over_buys"),
("whatifs/scenecut.py","return MV.stands_now() and","return MV.scene_inr() is not None and","while_the_maker"),
("whatifs/paintalive.py","or not MV.stands_now(): return spare","or MV.scene_inr() is None: return spare","while_the_maker"),
("whatifs/movers.py","inr(names[0]) * scenes_least()","min(map(inr, names)) * scenes_least()","begins_at_the_price"),
("whatifs/paintalive.py","if why and TP.UP.search(str(deed)) else why","if 0 else why","told_to_stand_up"),
("whatifs/paintalive.py","        why = sent_up(why, ","        sent_up(why, ","told_to_stand_up")]
if "--look" in sys.argv: print([io.open(f,encoding="utf-8").read().count(a) for f,a,b,k in M]); sys.exit()
bad=0
for f,a,b,k in M:
    s=io.open(f,encoding="utf-8",newline="").read(); assert s.count(a)==1,(f,a); io.open(f,"w",encoding="utf-8",newline="").write(s.replace(a,b))
    r=subprocess.run([sys.executable,"-m","pytest","-q","--tb=no","-p","no:cacheprovider",T,"-k",k],capture_output=True,text=True); io.open(f,"w",encoding="utf-8",newline="").write(s)
    bad+=r.returncode!=1; print("RED as it must" if r.returncode==1 else f"SURVIVED {r.returncode}",f,a[:60],r.stdout.strip().splitlines()[-1:],flush=True)
print("survived:",bad,"of",len(M))
