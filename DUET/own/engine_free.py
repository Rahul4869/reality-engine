"""free.py OUT_FOLDER SCENE...: scenes moved by our own program out of finished paintings: depth, a hard camera, parts of the painting that act, two paintings of one view that change into each other, light and weather. Plan: shots.py.
A shot: (start second in the scene, painting, camera keys [(share, x, y, times, turn, ease)...], {to, acts, fx, hits, rumble, whip, drift}). Places are shares of the picture's width and height; sizes shares of its width."""
import json,math,os,random,subprocess as sp,sys,urllib.request
import cv2,numpy as np
try: from shots import HEADS
except ImportError: HEADS={}
from paintmove import view,ease
W,H,FP=1920,1080,24; A=9/16; BIG=3344; SMALL=int(os.environ.get("SMALL","1")); W//=SMALL; H//=SMALL
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def sm1(x): x=min(1,max(0,x)); return x*x*(3-2*x)
def noise(t,s=0): return (math.sin(t*2.1+s*1.7)+math.sin(t*3.7+s*2.9+1)+math.sin(t*5.3+s*.7+2))/3
# ---- pictures: twice as large and crisp, with their depth
NET=None; PIECE={}
def sharp(im):
    """the small drawing sharpener (Real-ESRGAN animevideov3, BSD-3) on the plain processor"""
    global NET
    if im.shape[1]>=BIG or SMALL>1: return im
    try:
        import torch; from torch import nn; from torch.nn import functional as F
        if NET is None:
            f="realesr-animevideov3.pth"
            if not os.path.exists(f): urllib.request.urlretrieve("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesr-animevideov3.pth",f)
            import hashlib; assert hashlib.sha256(open(f,"rb").read()).hexdigest()=="b8a8376811077954d82ca3fcf476f1ac3da3e8a68a4f4d71363008000a18b75d"
            L=[nn.Conv2d(3,64,3,1,1),nn.PReLU(64)]
            for _ in range(16): L+=[nn.Conv2d(64,64,3,1,1),nn.PReLU(64)]
            NET=nn.Module(); NET.body=nn.ModuleList(L+[nn.Conv2d(64,48,3,1,1)]); d=torch.load(f,map_location="cpu",weights_only=True); NET.load_state_dict(d.get("params",d)); NET.eval()
        with torch.no_grad():
            x=torch.from_numpy(im[...,::-1].copy()).permute(2,0,1)[None].float()/255; y=x
            for l in NET.body: y=l(y)
            y=F.pixel_shuffle(y,4)+F.interpolate(x,scale_factor=4,mode="nearest"); y=F.interpolate(y,size=(round(BIG*A),BIG),mode="area").clamp(0,1)
            return (y[0].permute(1,2,0).numpy()*255).round().astype(np.uint8)[...,::-1].copy()
    except Exception as e: print("not sharpened:",repr(e)[:160],flush=True); return im
ORT=None
def depth(im):
    global ORT
    try:
        import onnxruntime as ort
        if ORT is None:
            f="depth.onnx"
            if not os.path.exists(f): urllib.request.urlretrieve("https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx",f)
            ORT=ort.InferenceSession(f,providers=["CPUExecutionProvider"])
        x=cv2.cvtColor(cv2.resize(im,(686,392),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB).astype(np.float32)/255; x=((x-[.485,.456,.406])/[.229,.224,.225]).astype(np.float32).transpose(2,0,1)[None]
        d=ORT.run(None,{ORT.get_inputs()[0].name:x})[0].squeeze(); d=(d-d.min())/(d.max()-d.min()+1e-6); d=cv2.dilate(d.astype(np.float32),np.ones((5,5))); return cv2.GaussianBlur(cv2.resize(d,(960,540)),(0,0),9)
    except Exception as e: print("NO DEPTH:",repr(e)[:160],flush=True); y=np.linspace(.2,.9,540,dtype=np.float32)[:,None]; return np.repeat(y,960,1)
PIC={}
def pic(k,shut_=False):
    """shut_ = the same painting with its eyes shut: a drawn blink (blink.py); the open one where no eyes are found"""
    if shut_:
        if k+"~" not in PIC:
            import blink; im=blink.shut(cv2.imread(f"pic/{k}.jpg"),HEADS.get(k,()))
            if im is None: return pic(k)
            h,w=im.shape[:2]; hh=round(w*A); im=cv2.copyMakeBorder(im,0,max(0,hh-h),0,0,cv2.BORDER_REPLICATE)[:hh]; d=pic(k)[1]; b=sharp(im); PIC[k+"~"]=([b]+[cv2.resize(b,(w2,round(w2*A)),interpolation=cv2.INTER_AREA) for w2 in (2500,1980) if b.shape[1]>w2*1.1],d)
        return PIC[k+"~"]
    if k not in PIC:
        im=cv2.imread(f"pic/{k}.jpg"); assert im is not None,k; h,w=im.shape[:2]; hh=round(w*A); im=cv2.copyMakeBorder(im,0,max(0,hh-h),0,0,cv2.BORDER_REPLICATE)[:hh]; d=depth(im); b=sharp(im); L=[b]
        for w2 in (2500,1980):
            if b.shape[1]>w2*1.1: L.append(cv2.resize(b,(w2,round(w2*A)),interpolation=cv2.INTER_AREA))
        while len(PIC)>6: PIC.pop(next(iter(PIC)))
        PIC[k]=(L,d)
    return PIC[k]
# ---- what acts: every field is one place of the painting that moves stiffly in its middle and softly at its rim
def k_of(w,t):
    c=w[0]
    if c=="go": return ease((t-w[1])/max(1e-3,w[2]-w[1]),w[3] if len(w)>3 else "io")
    if c=="pop": u=(t-w[1])/w[2]; return math.sin(math.pi*min(1,max(0,u))**.6) if 0<u<1 else 0
    if c=="swing": return math.sin(2*math.pi*w[1]*t+(w[2] if len(w)>2 else 0))
    if c=="talk": return sm1((t-w[1])/.08)*sm1((w[2]-t)/.08)*(.5+.5*math.sin(t*2*math.pi*4.3+math.sin(t*9.1)*1.4))
    if c=="shake": return (sm1((t-w[1])/.1)*sm1((w[2]-t)/.25))*(.6*math.sin(61*t)+.4*math.sin(97*t+1)) 
    if c=="beat": return sum(math.sin(math.pi*min(1,max(0,(t-b)/w[2]))) for b in w[1])
    if c=="on": return 1.
    raise SystemExit("when? "+c)
def bend(gx,gy,acts,t,heads=()):
    """gx, gy = places in the painting (in widths); gives back the places it is read from while its parts act"""
    for a in acts:
        k=k_of(a["w"],t) if a["k"]!="wave" else 1
        if abs(k)<1e-4: continue
        x,y=a["at"][0],a["at"][1]*A; r=a["r"]; rx,ry=(r,r) if not isinstance(r,(tuple,list)) else r; q=np.sqrt(((gx-x)/rx)**2+((gy-y)/ry)**2); w=1-sm((q-a.get("core",.55))/(1-a.get("core",.55)))
        if not a.get("head") and a["k"] in("pull","turn","size"):
            for hx,hy,hr in heads:                                                           # beside a head it stops; a whole body takes its head along
                if math.hypot((hx-x)/rx,(hy*A-y)/ry)>.45 and math.hypot(hx-x,hy*A-y)<rx+ry+hr*2: w=w*sm((np.sqrt((gx-hx)**2+(gy-hy*A)**2)/hr-1.05)/.5)
        if a["k"]=="pull": gx,gy=gx-a["d"][0]*k*w,gy-a["d"][1]*A*k*w
        elif a["k"]=="turn": an=-math.radians(a["deg"])*k*w; px,py=a["pin"][0],a["pin"][1]*A; X,Y=gx-px,gy-py; c,s=np.cos(an),np.sin(an); gx,gy=px+X*c-Y*s,py+X*s+Y*c
        elif a["k"]=="size": z=1+a["s"]*k*w; gx,gy=x+(gx-x)/z,y+(gy-y)/z
        elif a["k"]=="flat": z=np.maximum(.04,1-a["s"]*k*w); yy=y+a.get("foot",0)*A; gy=yy+(gy-yy)/z       # pressed flat: a mouth that shuts, an eye that blinks, a flame that goes out
        elif a["k"]=="wave": an=a.get("dir",0); c,s=math.cos(an),math.sin(an); f=np.sin(2*np.pi*(a.get("f",.5)*t-(gx*c+gy*s)/a["len"]))*a["amp"]*w; gx,gy=gx-f*s,gy-f*c
    return gx,gy
# ---- one shot
gr=2; Y2,X2=np.mgrid[0:H//gr,0:W//gr].astype(np.float32); X2,Y2=(X2*gr+gr/2-W/2)/W,(Y2*gr+gr/2-H/2)/W
def grid(v,d):
    c,s=math.cos(math.radians(v["r"]))/v["z"],math.sin(math.radians(v["r"]))/v["z"]; x,y=X2*c+Y2*s,-X2*s+Y2*c; x0,y0=v["cx"]+x,v["cy"]+y
    e=cv2.remap(d,x0*960,y0*960,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)-.45; ux,uy=-e*(v["gx"]+x*v["gz"]),-e*(v["gy"]+y*v["gz"]); k=W/gr*v["z"]; most=max(float(np.abs(np.diff(m,axis=i)).max()) for m in (ux*k,uy*k) for i in (0,1))/1
    q=min(1,.30/max(1e-6,most)); return x0+ux*q,y0+uy*q
def seen(v,x,y): X,Y=x-v["cx"],y*A-v["cy"]; c,s=math.cos(math.radians(v["r"]))*v["z"],math.sin(math.radians(v["r"]))*v["z"]; return (X*c-Y*s)*W+W/2,(X*s+Y*c)*W+H/2
def light(o,L):
    """lights are added at a quarter of the size: soft"""
    if L is None: return o
    return cv2.add(o,np.clip(cv2.resize(L,(W,H),interpolation=cv2.INTER_LINEAR),0,255).astype(np.uint8))
def draw(o,fx,v,t,n):
    q=4; L=np.zeros((H//q,W//q,3),np.float32); yy,xx=np.mgrid[0:H//q,0:W//q].astype(np.float32); K=W/1920; used=False
    for i,f in enumerate(fx):
        c=f.get("col",(255,214,120)); c=(c[2],c[1],c[0]); k=f["k"]; t0,t1=f.get("t0",-9),f.get("t1",99)
        if k=="glow":
            a=f.get("a",.6)*sm1((t-t0)/max(.01,f.get("in",.12)))*sm1((t1-t)/max(.01,f.get("out",.2)))*(1+f.get("fl",.12)*noise(t*4,i))
            if a>0: x,y=seen(v,*f["at"]); r=f["r"]*v["z"]*W; L+=np.float32(c)*(a*np.exp(-((xx*q-x)**2+(yy*q-y)**2)/(2*(r*.6)**2)))[...,None]; used=True
        elif k=="ring":                                                                     # a ring of light that runs out from one place
            for b in f.get("t",[0]):
                u=(t-b)/f.get("dur",.6)
                if 0<=u<=1:
                    x,y=seen(v,*f["at"]); r=(f.get("r0",.01)+(f["r1"]-f.get("r0",.01))*(1-(1-u)**2))*v["z"]*W; th=max(2,int(f.get("th",14)*K*(1-u*.7))); l=np.zeros_like(o); d=f.get("go",(0,0)); x+=d[0]*u*v["z"]*W; y+=d[1]*u*v["z"]*W*A
                    cv2.ellipse(l,(int(x),int(y)),(max(1,int(r*f.get("wide",1))),max(1,int(r*f.get("high",1)))),v["r"]+f.get("deg",0),0,360,c,th,cv2.LINE_AA); g=cv2.GaussianBlur(cv2.resize(l,(W//q,H//q),interpolation=cv2.INTER_AREA),(0,0),7*K); o=cv2.addWeighted(o,1,l,(1-u)*f.get("a",.95),0); L+=g.astype(np.float32)*2.2*(1-u); used=True
        elif k=="rain":
            rs=random.Random(i+5); st=f.get("stop",1e9); tt=min(t,st)+max(0,t-st)*.0; hang=t>st; an=f.get("ang",14); l=np.zeros((H,W),np.uint8)
            if f.get("away") and t>f["away"]: hang=True
            for j in range(f.get("n",170)):
                near=.4+.9*rs.random(); sp_=(1.5+1.2*near)*H; x0,y0=rs.random()*1.3-.15,rs.random(); y=((y0*1.3*H+tt*sp_)%(1.3*H))-.15*H; x=x0*W-math.tan(math.radians(an))*y; ln=(46*near if not hang else 5*near)*K
                if hang:
                    if f.get("away") and t>f["away"]: u=(t-f["away"]); dx,dy=x-W/2,y-H/2; x+=dx*u*u*9; y+=dy*u*u*9
                    cv2.circle(l,(int(x),int(y+2*math.sin(t*2+j))),max(2,int(4.5*near*K)),int(150+90*near) if False else int(110+80*near),-1,cv2.LINE_AA)
                else: cv2.line(l,(int(x),int(y)),(int(x-math.tan(math.radians(an))*ln),int(y+ln)),int(60+80*near),max(1,int(2.1*near*K)),cv2.LINE_AA)
            o=cv2.addWeighted(o,1,cv2.merge([l,(l*.94).astype(np.uint8),(l*.8).astype(np.uint8)]),f.get("a",.75),0)
        elif k in("burst","fall"):                                                             # things that fly off one place, or drift down through the picture
            rs=random.Random(f.get("seed",i+11)); l=None
            for j in range(f.get("n",40)):
                a,b,c3,d4,e5,g6=[rs.random() for _ in range(6)]; size=f.get("size",7)*K*(.5+b)
                if k=="burst":
                    u=t-f["t"]-.06*c3; life=f.get("life",.9)*(.6+.6*d4)
                    if not 0<=u<=life: continue
                    an=math.radians(f.get("dir",-90)+(a-.5)*f.get("spread",360)); vv=f.get("v",.35)*(.4+.9*b); x,y=seen(v,f["at"][0]+(e5-.5)*f.get("wide",.02),f["at"][1]+(g6-.5)*.01); x+=math.cos(an)*vv*u*W*v["z"]**.6; y+=(math.sin(an)*vv*u+f.get("g",.5)*u*u)*W*v["z"]**.6; al=1-u/life; ro=(a*9+u*8*(b-.5)*2)
                else:
                    if t<t0: continue
                    zz=v["z"]**.8; per=1.25; y=((a+(t-t0*0)*f.get("v",.18)*(.5+b))%per-.12)*H; x=((c3*1.3-.15)+f.get("side",0)*t*(.5+b)+.02*math.sin(t*(1.2+d4)+j))*W; x=(x+.15*W)%(1.3*W)-.15*W; al=1; ro=a*9+t*(1+3*b)*(1 if e5>.5 else -1); size*=zz
                    if t0>-9: al=sm1((t-t0)/.3)
                sh=f.get("shape","dot")
                if sh=="dot":
                    if l is None: l=np.zeros_like(o)
                    cv2.circle(l,(int(x),int(y)),max(1,int(size*.5)),tuple(int(z*al) for z in c),-1,cv2.LINE_AA)
                elif sh=="line":
                    if l is None: l=np.zeros_like(o)
                    dx,dy=(math.cos(an),math.sin(an)+2*f.get("g",.5)*u/max(.01,vv)) if k=="burst" else (f.get("side",0),f.get("v",.2)); m=math.hypot(dx,dy) or 1; cv2.line(l,(int(x),int(y)),(int(x-dx/m*size*4),int(y-dy/m*size*4)),tuple(int(z*al) for z in c),max(1,int(size*.35)),cv2.LINE_AA)
                else:                                                                          # paper and petals: flat, inked, they turn
                    w2,h2=(size*1.5,size*2.1*abs(math.cos(ro))+1) if sh=="paper" else (size,size*.6*abs(math.cos(ro))+1.5); P=np.array([(-w2,-h2),(w2,-h2),(w2,h2),(-w2,h2)] if sh=="paper" else [(w2*math.cos(z)*(1 if z<3.2 else .8),h2*math.sin(z)) for z in np.linspace(0,6.28,12)[:-1]]); an2=ro*.7; R=np.array([(math.cos(an2),math.sin(an2)),(-math.sin(an2),math.cos(an2))]); P=np.int32(P@R+[x,y]); cv2.fillPoly(o,[P],c,cv2.LINE_AA); cv2.polylines(o,[P],True,(30,24,34),max(1,int(1.6*K*SMALL**0)),cv2.LINE_AA)
            if l is not None: o=cv2.add(o,l); L+=cv2.GaussianBlur(cv2.resize(l,(W//q,H//q),interpolation=cv2.INTER_AREA),(0,0),4*K).astype(np.float32)*1.4; used=True
        elif k=="piece":                                                                         # a part cut out of the painting goes its own way: path [(second, x, y, turn, size)...], x and y in shares of the picture
            P=f["path"]
            if P[0][0]<=t<=f.get("t1",1e9):
                B=PIECE.setdefault(f["png"],cv2.imread(f"pic/{f['png']}.png",-1).astype(np.float32)); j=max(1,min(len(P)-1,next((z for z in range(1,len(P)) if P[z][0]>t),len(P)-1))); p0,p1=P[j-1],P[j]; u=min(1,max(0,(t-p0[0])/max(1e-3,p1[0]-p0[0]))); u=u*u if p1[5:]==("in",) else u if p1[5:]==("line",) else u*u*(3-2*u); x,y,de,s2=[p0[z]+(p1[z]-p0[z])*u for z in (1,2,3,4)]
                if t>P[-1][0]: y+=.0035*math.sin(t*4.2); de+=2.2*math.sin(t*3.1)
                X,Y=seen(v,x,y); z2=s2*v["z"]*W/f.get("of",1671); h2,w2=B.shape[:2]; M=cv2.getRotationMatrix2D((w2/2,h2/2),-(de+v["r"]),z2); M[:,2]+=[X-w2/2,Y-h2/2]; R=cv2.warpAffine(B,M,(W,H),flags=cv2.INTER_AREA if z2<1 else cv2.INTER_CUBIC); a2=(R[...,3:]/255).clip(0,1)
                if f.get("water") and y>f["water"]-.03: a2=a2*np.clip((seen(v,x,f["water"])[1]+5-np.arange(H,dtype=np.float32))/5,0,1)[:,None,None]
                o=(o*(1-a2)+R[...,:3]*a2).clip(0,255).astype(np.uint8)
        elif k=="bolt":                                                                          # lightning that lives: a new crooked way every other picture
            if t0<=t<=t1:
                rs=random.Random(n//2*7+i); a,b=seen(v,*f["a0"]),seen(v,*f["b0"]); m=14; P=[(a[0]+(b[0]-a[0])*z/m+(rs.random()-.5)*f.get("w",90)*K*v["z"]*(0<z<m),a[1]+(b[1]-a[1])*z/m+(rs.random()-.5)*f.get("w",90)*K*v["z"]*(0<z<m)) for z in range(m+1)]; l=np.zeros_like(o); cv2.polylines(l,[np.int32(P)],False,c,max(2,int(f.get("th",9)*K)),cv2.LINE_AA); g=cv2.GaussianBlur(cv2.resize(l,(W//q,H//q),interpolation=cv2.INTER_AREA),(0,0),6*K); cv2.polylines(l,[np.int32(P)],False,(255,255,255),max(1,int(f.get("th",9)*.45*K)),cv2.LINE_AA); o=cv2.add(o,l); L+=g.astype(np.float32)*3; used=True
        elif k=="dark":                                                                        # the light goes; "keep" stays lit
            a=f["a"]*sm1((t-t0)/max(.01,f.get("in",.1)))*sm1((t1-t)/max(.01,f.get("out",.2)))
            if a>0:
                m=np.full((H//q,W//q),1-a,np.float32)
                if f.get("keep"): x,y=seen(v,*f["keep"][:2]); r=f["keep"][2]*v["z"]*W; m=1-a*(1-np.exp(-((xx*q-x)**2+(yy*q-y)**2)/(2*r*r)))
                o=(o*cv2.resize(m,(W,H))[...,None]).astype(np.uint8)
        elif k=="shade":                                                                       # a great soft shadow that rolls over the picture
            u=(t-t0)/(t1-t0); e=(-.4+1.9*u)*W; m=1-f.get("a",.6)*sm((e-(xx*q+yy*q*.5))/(.22*W))*sm((( xx*q+yy*q*.5)-(e-f.get("wide",1.0)*W))/(.22*W)); o=(o*cv2.resize(m,(W,H))[...,None]).astype(np.uint8)
        elif k=="flash":
            u=(t-f["t"])/f.get("dur",.28)
            if 0<=u<1: a=f.get("a",.6)*(1-u)**1.6; o=cv2.addWeighted(o,1-a,np.full_like(o,c),a,0)
        elif k=="lines":
            if t0<=t<=t1:
                rs=random.Random(n//2*13); l=o.copy(); x,y=seen(v,*f["at"]) if f.get("at") else (W/2,H/2)
                for _ in range(f.get("n",54)):
                    an=rs.random()*6.2832; w2=.004+rs.random()*.013; r0=(.34+.2*rs.random())*W; cv2.fillPoly(l,[np.int32([(x+math.cos(an)*r0,y+math.sin(an)*r0*.72),(x+math.cos(an-w2)*W*1.5,y+math.sin(an-w2)*W*1.5),(x+math.cos(an+w2)*W*1.5,y+math.sin(an+w2)*W*1.5)])],(255,255,255),cv2.LINE_AA)
                o=cv2.addWeighted(l,f.get("a",.55),o,1-f.get("a",.55),0)
    return light(o,L if used else None)
def frame(x,n,N):
    """picture n of N of shot x"""
    t=n/FP; k,cam,o=x[1],x[2],x[3]; to=o.get("to"); lid=any(b<=t<b+.14 for b in o.get("blink",[])); L,d=pic(k,lid and not(to and t>=to["t"])); z=math.sqrt(min(c[3] for c in cam)*max(c[3] for c in cam)); im=next((i for i in reversed(L) if i.shape[1]>=W*z*.98),L[0]); keys=[list(c)+[0,"io"][len(c)-4:] for c in cam]
    s=dict(cam=keys,hits=o.get("hits",[]),rumble=o.get("rumble",[]),par=o.get("par",.055),drift=o.get("drift",.12))
    def at(tt):
        u=min(1,max(0,tt*FP/max(1,N-1))); v=view(s,u,tt,n,W/H); e=o.get("hand",1)*.0022/v["z"]**.5; v["cx"]+=e*noise(tt*.9,3); v["cy"]+=e*noise(tt*.9,8); v["r"]+=.12*o.get("hand",1)*noise(tt*.7,5); return v
    v=at(t); w=at(t+.5/FP); w0=at(t-.5/FP); fast=max(abs(w["cx"]-w0["cx"])*v["z"]*W,abs(w["cy"]-w0["cy"])*v["z"]*W,abs(w["z"]/w0["z"]-1)*W/2); sub=1 if fast<5 else min(24,math.ceil(fast*.5/(2*W/1920)));  # as many copies as the speed needs: never two more than 2 pixels apart, or a viewer sees double lines
    acc=None; to=o.get("to")
    for i in range(sub):
        tt=t+(i-(sub-1)/2)/sub*.5/FP; vv=at(tt) if sub>1 else v; gx,gy=grid(vv,d); bx,by=bend(gx,gy,o.get("acts",[]),tt,HEADS.get(k,())); up=lambda m,s:cv2.resize(m,(W,H),interpolation=cv2.INTER_LINEAR)*s
        g=cv2.remap(im,up(bx,im.shape[1]),up(by,im.shape[1]),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
        if to and tt>=to["t"]:                                                                    # the second painting of the same view comes: at once, or running out from one place, or from one side
            u=(tt-to["t"])/to.get("dur",.5); L2,_=pic(to["pic"],lid); j=next((i for i in reversed(L2) if i.shape[1]>=W*z*.98),L2[0]); cx,cy=bend(gx,gy,to.get("acts",[]),tt,HEADS.get(to["pic"],())); g2=cv2.remap(j,up(cx,j.shape[1]),up(cy,j.shape[1]),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
            if u>=1 or to.get("how","ring")=="now": g=g2
            else:
                if to.get("how","ring")=="ring": e=np.hypot(gx-to["at"][0],gy-to["at"][1]*A)-to.get("r1",1.05)*sm1(u)**1.2
                else: e=gx+.18*gy-1.25*u+.02*np.sin(gy*60+tt*20)
                m=1-sm((e+.012)/.024); g=(g*(1-up(m,1)[...,None])+g2*up(m,1)[...,None]).astype(np.uint8); rim=np.exp(-(e/.016)**2)*(1-u*.5); c=to.get("col",(255,226,150)); g=cv2.add(g,np.clip(up(rim,1)[...,None]*np.float32([c[2],c[1],c[0]]),0,255).astype(np.uint8))
        acc=g.astype(np.float32) if acc is None else acc+g
    g=(acc/sub).astype(np.uint8) if sub>1 else g; w=o.get("whip",0)
    if w and t<.17: l=int(w*W/1920*(1-t/.17))|1; g=cv2.blur(g,(l,1) if o.get("dir","x")=="x" else (1,l)) if l>2 else g
    fx=list(o.get("fx",[]))
    return draw(g,fx,v,t,n) if fx else g
def scene(k,shots,frames,out,only=None):
    st=[round(s[0]*FP) for s in shots]+[frames]; assert st==sorted(st) and st[0]==0 and len(set(st))==len(st),(k,st)
    if only is None: p=sp.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FP),"-i","-","-c:v","libx264","-preset","veryfast","-crf","13","-pix_fmt","yuv420p",out],stdin=sp.PIPE)
    for i,s in enumerate(shots):
        for n in range(st[i],st[i+1]):
            if only is None: p.stdin.write(frame(s,n-st[i],st[i+1]-st[i]).tobytes())
            elif n in only: cv2.imwrite(f"{out}_{n:03d}.jpg",frame(s,n-st[i],st[i+1]-st[i]))
    if only is None: p.stdin.close(); assert p.wait()==0
if __name__=="__main__":
    import time; from shots import S; need=json.load(open("need.json")); OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); cv2.setNumThreads(4)
    for k in sys.argv[2:]: a=time.time(); scene(k,S[k],need[k],f"{OUT}/{k}.mp4"); print(k,need[k],"pictures",len(S[k]),"shots",round(time.time()-a),"s",flush=True)
