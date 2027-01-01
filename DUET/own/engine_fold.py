"""fold.py: before anything is drawn: where does a bent painting fold over itself or tear thin? There a viewer sees a ghost of an edge or a smear. Prints shot, second, seen at."""
import re,sys,numpy as np,math
src=open("free.py",encoding="utf-8").read(); a=src.index("# ---- what acts"); b=src.index("# ---- one shot")
A=9/16; sm=lambda x:(lambda u:u*u*(3-2*u))(np.clip(x,0,1)); sm1=lambda x:float(sm(x))
exec("\n".join(l for l in src.split("\n") if l.startswith(("def ease","sm=","def sm1"))) ,globals())
from paintmove import ease
exec(src[a:b],globals())
from shots import S,HEADS; import json; need=json.load(open("need.json")); W,H=480,270; gx,gy=np.meshgrid((np.arange(W)+.5)/W,(np.arange(H)+.5)/H*A); out=[]
for k,L in S.items():
    for n,x in enumerate(L):
        t0,pic,cam=x[0],x[1],x[2]; o=x[3] if len(x)>3 else {}; end=L[n+1][0] if n+1<len(L) else need.get(k,240)/24; acts=o.get("acts",[]); T=end-t0
        if not acts: continue
        heads=HEADS.get(pic,()); worst=(9,0,0,0)
        for t in np.linspace(0,T,max(6,int(T*8))):
            u=t/max(T,1e-6); q=[c for c in cam]; f=np.array([[c[0],c[1],c[2],c[3]] for c in q]); cx,cy,z=[np.interp(u,f[:,0],f[:,j]) for j in(1,2,3)]
            X,Y=bend(gx.copy(),gy.copy(),acts,t,heads); J=(np.gradient(X,axis=1)*np.gradient(Y,axis=0)-np.gradient(X,axis=0)*np.gradient(Y,axis=1))*W*(H/A)
            see=(abs(gx-cx)<.5/z)&(abs(gy-cy*A)<.5*A/z); J=np.where(see,J,1); m=J.min()
            if m<worst[0]: p=np.unravel_index(J.argmin(),J.shape); worst=(float(m),round(float(t),2),round((p[1]/W-cx)*z+.5,2),round((p[0]/H-cy)*z+.5,2),round(float((J<.12).mean()*100),2))
        if worst[0]<.12: out.append((worst[4],k,n,t0,pic)+worst)
for r in sorted(out,reverse=True): print("scene %s shot %d (from %.2f, %s): least %.2f at +%.2fs seen at %.2f/%.2f, %.2f %% of the picture"%(r[1],r[2],r[3],r[4],r[5],r[6],r[7],r[8],r[0]))
print(len(out),"shots fold")
