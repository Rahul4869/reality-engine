"""facecut.py: where does the edge of the picture run through a face, between brow and mouth, for more than a third of a second? A face is whole or not there."""
import json,sys,io,contextlib,os,numpy as np
from shots import S,HEADS
need=json.load(open("need.json")); A=9/16; os.chdir("../scn"); s=open("film.py",encoding="utf-8").read(); sys.argv=["film.py","film"]
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("# ---- the picture")],globals())
os.chdir("../free"); out=[]
for k,L in S.items():
    for n,x in enumerate(L):
        end=L[n+1][0] if n+1<len(L) else need[k]/24; T=end-x[0]; f=np.array([[c[0],c[1],c[2],c[3]] for c in x[2]]); pics=[(x[1],0,T)]; to=x[3].get("to")
        if to and to.get("pic"): pics=[(x[1],0,to["t"]+to.get("dur",.5)/2),(to["pic"],to["t"]+to.get("dur",.5)/2,T)]
        for p,a,b in pics:
            for hx,hy,hr in HEADS.get(p,()):
                bad=0
                for t in np.arange(max(0,a),b,1/12):
                    u=t/max(T,1e-6); cx,cy,z=[np.interp(u,f[:,0],f[:,j]) for j in(1,2,3)]; cx=min(max(cx,.5/z),1-.5/z); cy=min(max(cy,.5/z),1-.5/z); X,Y=(hx-cx)*z+.5,(hy-cy)*z+.5; r=hr*z; ry=r/A
                    if r<.035: continue
                    inx=-r<X<1+r; iny=-ry<Y<1+ry
                    if not(inx and iny): continue
                    m=max(-(X-.62*r),X+.62*r-1,-(Y-.5*ry),Y+.62*ry-1); all_=max(-(X+.8*r),X-.8*r-1,-(Y+.75*ry),Y-.8*ry-1)
                    bad+=m>0 and all_<0
                if bad>=5: out.append((AT[k]["at"]+x[0],k,n,p,round(bad/12,1),round(T,1),(hx,hy,hr)))
for r in sorted(out): print("%d:%04.1f scene %s shot %d %s: %.1f of %.1f s, head %s"%(r[0]//60,r[0]%60,*r[1:]))
print(len(out))
