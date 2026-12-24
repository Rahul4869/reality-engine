import json,glob,os,resource,time
from whatifs import storycut as C
C.weights=lambda:os.path.abspath("m/w.onnx"); assert C._right("m/w.onnx"); B=json.load(open("zz/in/boxes.json")); os.makedirs("out/cut",exist_ok=True); rows={}
for p in sorted(glob.glob("zz/in/*.jpg")):
    n=os.path.basename(p)[:-4]; t=time.time(); b=None if "sheet" in n else B[n]; d=C.cut(p,b,f"out/cut/{n}.png"); why=d["why"]; d["secs"]=round(time.time()-t,1); rows[n]=d
    print(n,"YES" if d["file"] else "NO: "+why,"open",d["open"],"secs",d["secs"],{k:(round(v,3) if isinstance(v,float) else v) for k,v in d["numbers"].items()},"child MB",resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss//1024,flush=True)
json.dump(rows,open("out/rows.json","w"))
