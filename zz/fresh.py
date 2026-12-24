"""Pictures the check was never tuned on: each thing cut with its true box (set by eye on a grid) and with three boxes that are a little wrong."""
import json,os,random,time,cv2,numpy as np
from whatifs import storycut as C, storylift as L, models as M
C.weights=lambda:os.path.abspath("m/w.onnx"); N=json.load(open("zz/new/new.json")); os.makedirs("out/cut",exist_ok=True); os.makedirs("out/both",exist_ok=True); rng=random.Random(5); rows={}
M.ask_vision=lambda *a,**k:{"old_place":False,"missing":False,"wrong":""}
def off(b,e): w,h=b[2]-b[0],b[3]-b[1]; f=lambda v:min(1,max(0,v)); return [f(b[0]+rng.uniform(-e,e)*w),f(b[1]+rng.uniform(-e,e)*h),f(b[2]+rng.uniform(-e,e)*w),f(b[3]+rng.uniform(-e,e)*h)]
for n,(what,b) in N.items():
    p=f"zz/new/{n[:3]}.jpg"; r=[]
    for i,box in enumerate([b,off(b,.05),off(b,.1),off(b,.1)]):
        t=time.time(); d=C.cut(p,box,f"out/cut/{n}_{i}.png"); r.append({"box":box,"why":d["why"],"open":d["open"],"n":{k:round(v,3) for k,v in d["numbers"].items() if isinstance(v,float)},"s":round(time.time()-t,1)})
        if not i and d["file"]: L.seen({"what":what},p,d["at"],d["file"],d["open"],f"out/both/{n}")
        if not i:      # the refused ones too: what was refused is looked at
            m=cv2.imread(f"out/cut/{n}_0_mask.png",0); c=cv2.imread(f"out/cut/{n}_0_crop.png"); cv2.imwrite(f"out/cut/{n}_raw.png",np.dstack([c,m]))
    rows[n]=r; print(n,[x["why"] or "YES" for x in r],r[0]["open"],r[0]["n"],flush=True)
json.dump(rows,open("out/fresh.json","w"))
