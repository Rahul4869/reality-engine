import os, sys, shutil
sys.path.insert(0, os.getcwd()); from whatifs import clickrules as CK
os.makedirs("out", exist_ok=True)
for n, (o, wall) in enumerate([(dict(line=0, hero="hero", hero_face="fear", other="grubb", other_face="angry", thing="clock", words="NOBODY MOVES"), CK.WALLS[0]),
                               (dict(line=0, hero="hero", hero_face="sly", other="nina", other_face="love", thing="note", words="YOU WROTE IT. NOW OBEY"), CK.WALLS[1])]):
    for asp in ("9:16", "16:9"):
        try: got = CK.draw_cover(o, wall, f"out/c{n}_{asp[0]}", aspect=asp); print(n, asp, got[1], got[2]); shutil.copy(got[0], f"out/cover{n}_{asp.replace(':', 'x')}.png")
        except Exception as e: print(n, asp, "BROKE", type(e).__name__, str(e)[:300])
