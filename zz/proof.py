"""FLOAT with every shot a standing picture (its hardest case: six of them are filmed in truth), before and after storylife."""
import json, os, re, subprocess, sys, time, numpy as np, cv2
from whatifs import core, storycam as CAM, storylife as LIFE, storylayer as LAY, storymask as MASK, storytake as TK, storyshort as ST, filmjudge as FJ
d=os.path.join(core.WORK,"cutter"); os.makedirs(d,exist_ok=True); os.replace("m/w.onnx",os.path.join(d,MASK.WEIGHTS["name"]))
os.makedirs("out",exist_ok=True); wd="wk"; os.makedirs(wd,exist_ok=True)
BASE={1:("1",.5,.5,1),2:("1",.32,.22,2),3:("3",.5,.5,1),4:("4",.5,.5,1),5:("1",.4,.4,1.15),6:("4",.5,.45,1.15),7:("7",.5,.5,1),8:("8",.5,.5,1),9:("8",.45,.24,2.1),10:("8",.5,.5,1),11:("12",.5,.4,1.25),12:("12",.5,.5,1),13:("12",.5,.33,1.6),14:("14",.5,.5,1),15:("3",.5,.33,1.5),16:("16",.5,.5,1),17:("16",.47,.24,2.1)}
st=ST.read(json.load(open("whatifs/data/story/first/float.json",encoding="utf-8"))); xs=ST.shots(st); rows=[]; t=0.0
for x in xs: rows.append({"start":t,"end":t+x["seconds"]}); t+=x["seconds"]
pl={"shots":rows,"seconds":t}; hits=[]; units=[]; k=0
for b in st["beats"]:
    s0=rows[k]["start"]; n=len(b["shots"]); s1=rows[k+n-1]["end"]
    for y in b["sound"]["hits"]: hits.append((round(rows[k+min(n,max(1,y["shot"]))-1]["start"]+y["at"],2),y["what"]))
    w=[len(l["say"].split())+1 for l in b["lines"]]; a=s0
    for l,c in zip(b["lines"],w): units.append({"speaker":l["who"],"start":round(a+.1,2)}); a+=(s1-s0)*c/sum(w)
    k+=n
clips=[]; t0=time.time()
for k,x in enumerate(xs,1):
    n,ax,ay,z=BASE[k]; x.pop("layers",None); s=x["seconds"]; p=f"{wd}/c{k}.mp4"; g=cv2.imread(f"zz/in/float_{n}.jpg"); W,H=1080,1920; f=max(W/g.shape[1],H/g.shape[0]); g=cv2.resize(g,None,fx=f,fy=f,interpolation=cv2.INTER_CUBIC); ox,oy=(g.shape[1]-W)//2,(g.shape[0]-H)//2; pic=f"{wd}/p{k}.png"; cv2.imwrite(pic,g[oy:oy+H,ox:ox+W])
    LAY.film({"view":TK.moves(x.get("move"),{"at":[ax,ay],"zoom":z},s),"pieces":[]},pic,s+.1,s+.1,p); clips.append(p)
print("clips made",round(time.time()-t0),"s",flush=True)
ST.filmed=lambda st:[]
shown=CAM.over(st,pl,clips,hits,wd,"S1"); t0=time.time(); print("starts",{k:LIFE._starts(x,s,hits,units) for k,(x,s) in enumerate(zip(xs,rows),1)})
stage={}; real=LIFE.made
after=LIFE.mended(st,pl,clips,shown,hits,units,wd,"S1"); print("mended in",round(time.time()-t0),"s"); print({k:s.get("life") for k,s in enumerate(rows,1)})
for name,cs in (("before",shown),("after",after)):
    open("l.txt","w").write("".join(f"file '{os.path.abspath(c)}'\nduration {s['end']-s['start']:.3f}\n" for c,s in zip(cs,rows))); parts=[]
    for i,(c,s) in enumerate(zip(cs,rows)): q=f"{wd}/{name}{i}.mp4"; subprocess.run(["ffmpeg","-y","-loglevel","error","-i",c,"-t",f"{s['end']-s['start']:.3f}","-r","30","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",q],check=True); parts.append(q)
    open("l.txt","w").write("".join(f"file '{os.path.abspath(c)}'\n" for c in parts)); subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i","l.txt","-c","copy",f"out/float_{name}.mp4"],check=True)
    calm=CAM.still(st,pl); print(name,"still",FJ.still_time(f"out/float_{name}.mp4",calm),"stands",CAM.stands(f"out/float_{name}.mp4",calm),flush=True)
for i in (7,8): os.path.exists(f"{wd}/life{i}.png") and os.system(f"cp {wd}/life{i}.png out/")
