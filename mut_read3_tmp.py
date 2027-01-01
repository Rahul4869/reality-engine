import subprocess,sys,os,io
E=dict(os.environ,WI_FAKE="1")
M=[("whatifs/breath.py"," if mark in before else mark"," if 0 else mark"),("whatifs/storyvoice.py",'next(u.mark for i in reversed(run) if (u := out[i][0]).mark))','"")'),("whatifs/storyvoice.py",'before = tuple(st.get("before") or ())','before = ()'),("whatifs/storyvoice.py",'if marks else tuple(st.get("before") or ())','if marks else ()'),("whatifs/comicfilm.py","first=k == 0, before=before","first=k == 0"),("whatifs/comicfilm.py","first=k == 1, before=before","first=k == 1"),("whatifs/breath.py","LAND_WORDS, LAND_LAST, LAND_AFTER = 6, 9, 12","LAND_WORDS, LAND_LAST, LAND_AFTER = 6, 19, 12"),("whatifs/breath.py"," and ends[i] not in ends[max(0, i - 2):i] + ends[i + 1:i + 3]",""),("whatifs/breath.py","LAND_LAST if i == len(items) - 1 else LAND_WORDS","LAND_LAST"),("whatifs/breath.py","LAND_WORDS, LAND_LAST, LAND_AFTER = 6, 9, 12","LAND_WORDS, LAND_LAST, LAND_AFTER = 6, 9, 1"),("whatifs/breath.py","LAND_WORDS, LAND_LAST, LAND_AFTER = 6, 9, 12","LAND_WORDS, LAND_LAST, LAND_AFTER = 2, 9, 12"),
("whatifs/breath.py","LAND_REST_S, LAND_DOWN_DB = 0.5, (2.0, 4.0)","LAND_REST_S, LAND_DOWN_DB = 0.2, (2.0, 4.0)"),("whatifs/breath.py","LAND_REST_S, LAND_DOWN_DB = 0.5, (2.0, 4.0)","LAND_REST_S, LAND_DOWN_DB = 0.5, (0.0, 4.0)"),("whatifs/breath.py","LAND_REST_S, LAND_DOWN_DB = 0.5, (2.0, 4.0)","LAND_REST_S, LAND_DOWN_DB = 0.5, (2.0, 14.0)"),
("whatifs/breath.py",'if items and (items[0].get("blow") or','if items and ('),("whatifs/breath.py",' and "?" not in words[-1]): return "lands"','): return "lands"'),("whatifs/breath.py","words[0][:1].isupper() and ",""),
("whatifs/breath.py",'found.append((not x.get("blow"), ','found.append((0, '),("whatifs/breath.py","i != len(items) - 1, n, i)","0, n, i)"),("whatifs/breath.py",'and _ends(items[i - 1]) and _ends(x) and "?" not in str(x["say"]): found','and _ends(x) and "?" not in str(x["say"]): found'),("whatifs/breath.py",'and _ends(x) and "?" not in str(x["say"]): found','and _ends(x): found'),
("whatifs/breath.py",'out[k] = f"[{LIGHT}]"','pass'),("whatifs/breath.py",'>= LAND_AFTER: out[k]','>= 0: out[k]'),("whatifs/breath.py",": out[k] = turned[k]",": pass"),("whatifs/breath.py","if i - 1 not in joined and ","if "),("whatifs/breath.py"," and a.split()[:2] == b.split()[:2]",""),
("whatifs/breath.py",'    if first: return brief(','    if 0: return brief('),("whatifs/breath.py",'else "turns" if items' if 0 else 'return "turns" if items and','return "turns" if 0 and'),("whatifs/breath.py",'u.get("lands") for u in g)','0 for u in g)'),("whatifs/breath.py",'(LIGHT, light, said) if w','(LIGHT, light) if w'),
("whatifs/storyvoice.py",'st["uneven"] if "uneven" in st else BR.uneven()','BR.uneven()'),("whatifs/storyvoice.py",'bool(st.get("first")) and n == 0','bool(st.get("first"))'),("whatifs/storyvoice.py",'u.text.rstrip()[:-1] + "," if j in joined else None','None'),("whatifs/storyvoice.py","rests.append(len(ws) - 1)","pass"),("whatifs/storyvoice.py",'**({"lands": True} if breath and getattr(u, "lands", False) else {})',''),
("whatifs/eleven.py",'getattr(u, "sent", None) or u.text','u.text'),("whatifs/comicfilm.py",'p["uneven"] = int(BR.uneven())','pass'),("whatifs/comicfilm.py",'uneven=bool(p.get("uneven")), first=k == 0','first=k == 0'),("whatifs/comicfilm.py",', first=k == 0',', first=True'),("whatifs/comicfilm.py",'**({"lands": True} if u.get("lands") else {})',''),
("whatifs/storyrun.py",', first=True), ep, wd)','), ep, wd)'),("whatifs/core.py",'"NARRATOR_UNEVEN_ON": ("TRUE"','"NARRATOR_UNEVEN_ON": ("FALSE"')]
if "--look" in sys.argv:
    for f,a,_b in M:
        n=io.open(f,encoding="utf-8").read().count(a)
        if n!=1: print(n,f,a)
    print(len(M)); sys.exit()
r=subprocess.run([sys.executable,"-m","pytest","-q","--tb=short","-p","no:cacheprovider","tests/test_uneven_1jan.py"],env=E,capture_output=True,text=True)
if r.returncode or " passed" not in r.stdout: print(r.stdout[-3000:]); sys.exit("NO PROOF: the new tests are not green before anything is planted")
left=0
for f,a,b in M:
    s=io.open(f,encoding="utf-8",newline="").read()
    if s.count(a)!=1: print("NO ANCHOR",f,a); left+=1; continue
    io.open(f,"w",encoding="utf-8",newline="").write(s.replace(a,b))
    r=subprocess.run([sys.executable,"-m","pytest","-q","-x","--tb=no","-p","no:cacheprovider","tests/test_uneven_1jan.py"],env=E,capture_output=True,text=True); io.open(f,"w",encoding="utf-8",newline="").write(s)
    if r.returncode!=1: left+=1
    print("caught" if r.returncode==1 else f"SURVIVED ({r.returncode})",f,a[:70],"->",b[:50],flush=True)
print("not caught:",left,"of",len(M))
sys.exit(1 if left else 0)
