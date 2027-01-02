"""THE PROGRAM THAT DRAWS OUR OWN MOVEMENT: one finished painting, its depth, a hard camera, parts of it that act, light and weather. Called by wholemove.draw. See docs/CURRENT/SYSTEM.md."""
# A scene is a list of shots: {"at": second, "cam": [[share, x, y, times, turn, ease], ...], "acts", "fx", "hits", "rumble", "whip", "blink", "to", "par", "drift", "hand"} (recipes.plan). Places are shares of the painting's
# width and height; sizes are shares of its width. Width, height and pictures a second are values of one Drawing: a wide and an upright scene run side by side. First made for our first film, 1 January 2027.
from __future__ import annotations
import math, os, random, subprocess

import cv2, numpy as np

from whatifs import truecolour as TC      # job 117 lesson 7: coded by BT.709 and said so; ownmove's last coding keeps these numbers
from whatifs import facewhole as FW, greatdeeds as GD
from whatifs.paintmove import ease, view

SHARP_FILE, DEPTH_FILE = "realesr-animevideov3.pth", "depth_anything_v2_small.onnx"      # ownmove.WEIGHTS brings them, checked; without them a scene is softer and flatter, and still acts
SHARP_WIDE, SHARP_TALL = 3344, 1882      # a painting is drawn from a copy so wide
_NET, _SAID = {}, set()


def sm(x): return np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
def sm1(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def noise(t, s=0): return (math.sin(t * 2.1 + s * 1.7) + math.sin(t * 3.7 + s * 2.9 + 1) + math.sin(t * 5.3 + s * .7 + 2)) / 3


def _without(what, e):
    """Said once a process: the drawing goes on without this file."""
    if what not in _SAID: _SAID.add(what); print(f"{what}: {type(e).__name__}: {str(e)[:120]}", flush=True)


# ------------------------------------------------------------------ the two nets
def sharpened(im, width, height, folder):
    """The painting larger and crisp (Real-ESRGAN animevideov3, BSD-3, on the plain processor); as it is where the file or the library is not there."""
    if im.shape[1] >= width: return im
    try:
        import torch
        from torch import nn
        from torch.nn import functional as F
        if "sharp" not in _NET:
            d = torch.load(os.path.join(folder, SHARP_FILE), map_location="cpu", weights_only=True); L = [nn.Conv2d(3, 64, 3, 1, 1), nn.PReLU(64)]
            for _ in range(16): L += [nn.Conv2d(64, 64, 3, 1, 1), nn.PReLU(64)]
            net = nn.Module(); net.body = nn.ModuleList(L + [nn.Conv2d(64, 48, 3, 1, 1)]); net.load_state_dict(d.get("params", d)); net.eval(); _NET["sharp"] = net
        with torch.no_grad():
            x = torch.from_numpy(im[..., ::-1].copy()).permute(2, 0, 1)[None].float() / 255; y = x
            for layer in _NET["sharp"].body: y = layer(y)
            y = F.pixel_shuffle(y, 4) + F.interpolate(x, scale_factor=4, mode="nearest"); y = F.interpolate(y, size=(height, width), mode="area").clamp(0, 1)
            return (y[0].permute(1, 2, 0).numpy() * 255).round().astype(np.uint8)[..., ::-1].copy()
    except Exception as e: _without("not sharpened", e); return im


def depth_of(im, folder):
    """How near each place of the painting is, 0 to 1, 960 x 540 (Depth Anything V2 small, Apache-2.0); a plain slope from top to bottom where the file or the library is not there."""
    try:
        import onnxruntime as ort
        if "depth" not in _NET: _NET["depth"] = ort.InferenceSession(os.path.join(folder, DEPTH_FILE), providers=["CPUExecutionProvider"])
        net = _NET["depth"]; x = cv2.cvtColor(cv2.resize(im, (686, 392), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype(np.float32) / 255; x = ((x - [.485, .456, .406]) / [.229, .224, .225]).astype(np.float32).transpose(2, 0, 1)[None]
        d = net.run(None, {net.get_inputs()[0].name: x})[0].squeeze(); d = (d - d.min()) / (d.max() - d.min() + 1e-6); d = cv2.dilate(d.astype(np.float32), np.ones((5, 5))); return cv2.GaussianBlur(cv2.resize(d, (960, 540)), (0, 0), 9)
    except Exception as e: _without("no depth", e); return np.repeat(np.linspace(.2, .9, 540, dtype=np.float32)[:, None], 960, 1)


# ------------------------------------------------------------------ a drawn blink
def _bare(im,e):
    """Is there nothing but even skin round this eye (no white, no lid line)?"""
    x,y,p,q=e[:4]; a=[im[min(im.shape[0]-1,max(0,int(round(y+(q*1.5+2)*math.sin(t))))),min(im.shape[1]-1,max(0,int(round(x+(p*1.7+2)*math.cos(t)))))].astype(int) for t in np.linspace(0,2*np.pi,16,endpoint=False)]
    a=np.array(a); m=np.median(a,0); return float((np.abs(a-m).max(1)>34).mean())<=.25


def eyes(im, heads):
    """The two solid black oval eyes of every older round head: [(x, y, rx, ry, lean)]. The small natural eyes of 2 January have a white and a lid round them: shut() closes those whole (facewhole.natural), a filled pupil would be a hole in the face."""
    h,w=im.shape[:2]; mx=im.max(2); E=[]
    for hx,hy,hr in heads:
        x,y,r=hx*w,hy*h,hr*w; x0,y0,x1,y1=[int(v) for v in(max(0,x-r*1.15),max(0,y-r*1.15),min(w,x+r*1.15),min(h,y+r*1.15))]; best=None
        for th in (45,62,34,80):
            m=(mx[y0:y1,x0:x1]<th).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); C=[]
            for c in cv2.findContours(m,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0]:
                if len(c)<8: continue
                s=cv2.contourArea(c); (cx,cy),(p,q),an=cv2.fitEllipse(c); cx+=x0; cy+=y0; an=an if an<90 else an-180                       # q = the long side, an = its lean from upright
                if s<.0025*r*r or s>.15*r*r or np.hypot(cx-x,cy-y)>.95*r or not 1.15<q/max(1,p)<3.4 or abs(an)>38 or not .9<s/(np.pi*p*q/4)<1.12: continue
                C.append((cx,cy,p/2,q/2,an,s))
            P=[(abs(np.log(a[5]/b[5]))+abs(a[1]-b[1])/r+abs(a[4]-b[4])/60-.6*np.sqrt(a[5]*b[5])/(.05*r*r)*.5,a,b) for i,a in enumerate(C) for b in C[i+1:] if abs(np.log(a[5]/b[5]))<.9 and abs(a[1]-b[1])<.42*r and .14*r<abs(a[0]-b[0])<1.35*r and abs(a[4]-b[4])<24]
            if P: best=min(P,key=lambda p:p[0]); break
        if best and all(_bare(im,e) for e in best[1:]): E+=[best[1][:5],best[2][:5]]
    return E


def shut(im, heads):
    """The painting with its eyes shut: each eye filled with the skin round it, a short drawn lid line there. Small natural eyes: both of the largest face they are surely found on. None where no eyes are found."""
    E=eyes(im,heads)
    if not E: return closed(im,FW.natural(im))
    o=im.copy(); h,w=im.shape[:2]
    for x,y,rx,ry,an in E:
        m=np.zeros((h,w),np.uint8); cv2.ellipse(m,(int(x),int(y)),(int(rx+4),int(ry+4)),an,0,360,255,-1); ring=cv2.dilate(m,np.ones((7,7),np.uint8))-m; px=o[(ring>0)&(o.max(2)>90)]
        if len(px)<8: continue
        o[m>0]=np.median(px,0); o=np.where(cv2.GaussianBlur(m,(0,0),1.2)[...,None]>0,np.where(m[...,None]>0,cv2.GaussianBlur(o,(0,0),1.5),o),o)
        cv2.ellipse(o,(int(x*8),int((y+ry*.05)*8)),(int(rx*1.3*8),int(ry*.32*8)),an*.5,8,172,(14,12,14),max(3,int(rx*.42)),cv2.LINE_AA,3)
    return o


def closed(im, E):
    """Natural eyes shut: the whole eye, white and iris, in the skin round it, and one thin lid line. None where E is empty or no skin lies round an eye."""
    o=im.copy()
    for x,y,rx,ry in E:
        m=np.zeros(im.shape[:2],np.uint8); cv2.ellipse(m,(int(round(x)),int(round(y))),(int(rx+2),int(ry+2)),0,0,360,255,-1); k=2*max(2,int(rx*.35))+1; px=im[(cv2.dilate(m,np.ones((k,k),np.uint8))>m)&(im.max(2)>90)&(cv2.cvtColor(im,cv2.COLOR_BGR2HSV)[...,1]>45)]
        if len(px)<8: return None
        soft=cv2.GaussianBlur(m,(0,0),max(.8,rx*.1)).astype(np.float32)[...,None]/255; o=(o*(1-soft)+np.median(px,0)*soft).astype(np.uint8)
        cv2.ellipse(o,(int(x*8),int((y-ry*.2)*8)),(int(rx*1.05*8),int(ry*.75*8)),0,15,165,(24,18,22),max(1,int(round(rx*.17))),cv2.LINE_AA,3)
    return o if E else None


# ------------------------------------------------------------------ what acts: a place of the painting that moves stiffly in its middle and softly at its rim
def k_of(w, t):
    """How far an act has gone at second t, by its own clock."""
    c=w[0]
    if c=="go": return ease((t-w[1])/max(1e-3,w[2]-w[1]),w[3] if len(w)>3 else "io")
    if c=="pop": u=(t-w[1])/w[2]; return math.sin(math.pi*min(1,max(0,u))**.6) if 0<u<1 else 0
    if c=="swing": return math.sin(2*math.pi*w[1]*t+(w[2] if len(w)>2 else 0))
    if c=="talk": return sm1((t-w[1])/.08)*sm1((w[2]-t)/.08)*(.5+.5*math.sin(t*2*math.pi*4.3+math.sin(t*9.1)*1.4))
    if c=="said":                                                                                   # the real voice, a digit for each 24th of a second: 1 = the mouth is shut, below 0 = it is wide open
        d=w[3]; x=min(len(d)-1.001,max(0,(t-w[1])*24)); i=int(x); loud=(int(d[i])*(1-x+i)+int(d[min(len(d)-1,i+1)])*(x-i))/9; return sm1((t-w[1]+.04)/.06)*sm1((w[2]-t)/.08)*(1-1.35*loud)
    if c=="shake": return (sm1((t-w[1])/.1)*sm1((w[2]-t)/.25))*(.6*math.sin(61*t)+.4*math.sin(97*t+1))
    if c=="beat": return sum(math.sin(math.pi*min(1,max(0,(t-b)/w[2]))) for b in w[1])
    if c=="on": return 1.
    raise ValueError("when? "+str(c))


def bend(gx, gy, acts, t, A, heads=()):
    """gx, gy = places in the painting (in widths); gives back the places it is read from while its parts act"""
    for a in acts:
        k=k_of(a["w"],t) if a["k"]!="wave" else 1
        if abs(k)<1e-4: continue
        x,y=a["at"][0],a["at"][1]*A; r=a["r"]; rx,ry=(r,r) if not isinstance(r,(tuple,list)) else r; q=np.sqrt(((gx-x)/rx)**2+((gy-y)/ry)**2); w=1-sm((q-a.get("core",.55))/(1-a.get("core",.55)))
        if not a.get("head") and a["k"] in("pull","turn","size","wave"):
            for hx,hy,hr in heads:                                                           # beside a head it stops; a whole body takes its head along
                if (a.get("water") or math.hypot((hx-x)/rx,(hy*A-y)/ry)>.45) and math.hypot(hx-x,hy*A-y)<rx+ry+hr*2: w=w*sm((np.sqrt((gx-hx)**2+(gy-hy*A)**2)/hr-1.05)/.5)
        if a["k"]=="pull": gx,gy=gx-a["d"][0]*k*w,gy-a["d"][1]*A*k*w
        elif a["k"]=="turn": an=-math.radians(a["deg"])*k*w; px,py=a["pin"][0],a["pin"][1]*A; X,Y=gx-px,gy-py; c,s=np.cos(an),np.sin(an); gx,gy=px+X*c-Y*s,py+X*s+Y*c
        elif a["k"]=="size": z=1+a["s"]*k*w; gx,gy=x+(gx-x)/z,y+(gy-y)/z
        elif a["k"]=="flat": z=np.maximum(.04,1-a["s"]*k*w); yy=y+a.get("foot",0)*A; gy=yy+(gy-yy)/z       # pressed flat: a mouth that shuts, an eye that blinks, a flame that goes out
        elif a["k"]=="wave": an=a.get("dir",0); c,s=math.cos(an),math.sin(an); f=np.sin(2*np.pi*(a.get("f",.5)*t-(gx*c+gy*s)/a["len"]))*a["amp"]*w; gx,gy=gx-f*s,gy-f*c
    return gx,gy


EDGE_MOST = .02      # so much of the painting's height may lie open at its edge while a body moves away from it


def inside(gx, gy, bx, by, A, heads=()):
    """A body that moves away from the painting's edge opens a strip that was never painted. It stays narrow, narrower still where a face touches that edge, and it is filled from the painting's own last row, never mirrored: a second head stood there on 1 January 2027."""
    share = 1.0
    for far, side in ((-float(by.min()), lambda x, y, r: y - r), (float(by.max()) - A, lambda x, y, r: A - y - r), (-float(bx.min()), lambda x, y, r: x - r), (float(bx.max()) - 1, lambda x, y, r: 1 - x - r)):
        most = A * (.004 if any(side(x, y * A, r) < .1 * r for x, y, r in heads) else EDGE_MOST)
        if far > most: share = min(share, most / far)
    if share < 1: bx, by = gx + (bx - gx) * share, gy + (by - gy) * share
    return np.clip(bx, 0, 1), np.clip(by, 0, A)


FACE_LIT = .12       # after its first picture a flash lights a face no more than this


def faces_kept(lit, was, heads):
    """A blow's light makes a head white for one picture, no longer: after it the faces are lit by FACE_LIT at most, with a soft edge, while everything round them still flares. heads = (x, y, radius) in pixels."""
    h, w = was.shape[:2]; m = np.zeros((h // 4 + 1, w // 4 + 1), np.float32)
    for x, y, r in heads:
        if r > 2 and -r < x < w + r and -r < y < h + r: cv2.circle(m, (int(x / 4), int(y / 4)), max(1, int(r * 1.05 / 4)), 1, -1)
    if not m.any(): return lit
    m = cv2.resize(cv2.GaussianBlur(m, (0, 0), max(1.0, w / 480)), (w, h))[..., None]; return (lit * (1 - m) + np.clip(was * (1 + 1.5 * FACE_LIT), 0, 255) * m).astype(np.uint8)


def birds(o, fx, seen, v, t, W, A):
    """A few birds fly across a light: dark, small, each with its own beat."""
    for f in fx:
        for j in range(f["n"]):
            u = (t + f["from"]) / f["dur"]; x = f["at"][0] + f["r"] * (-1.25 + 2.5 * u - .2 * (j % 3) - .09 * j); y = f["at"][1] + (f["r"] * (-.25 + .13 * ((j * 7) % 5) - .25 * u) + .004 * math.sin(3 * t + j)) / A
            X, Y = seen(v, x, y); s = W * v["z"] * f["r"] * (.085 + .012 * (j % 3)); b = math.sin(2 * math.pi * (1.9 + .13 * j) * t + j * 1.7)
            for d in (-1, 1):
                P = [(0, -.10), (d * .5, -.22 - .30 * b), (d, .02 - .62 * b), (d * .48, .02 - .22 * b), (0, .12)]
                cv2.fillPoly(o, [np.int32([((X + p * s) * 16, (Y + q * s) * 16) for p, q in P])], (58, 34, 20), cv2.LINE_AA, 4)
            cv2.ellipse(o, (int(X), int(Y)), (max(1, int(s * .26)), max(1, int(s * .1))), -8, 0, 360, (58, 34, 20), -1, cv2.LINE_AA)
    return o


def open_of(w, t):
    """How wide a drawn mouth is open at second t: 0 shut, 1 wide. Shut outside its words and between them."""
    if not w[1]<=t<w[2]: return 0.0
    env=sm1((t-w[1]+.04)/.06)*sm1((w[2]-t)/.08)
    if w[0]=="said": return env*min(1.0,max(0.0,1-k_of(w,t)/max(.02,env)))
    return env*(.5+.5*math.sin(t*2*math.pi*4.3+math.sin(t*9.1)*1.4))


def said_open(im, A, at, wide):
    """A mouth that was painted shut, drawn open over its own line: ink, a dark inside, a tongue. wide = 0 to 1. Gives back what stood there, so that the painting is whole again after the picture."""
    w = im.shape[1]; x, y, r = at[0] * w, at[1] * w * A, max(3.0, at[2] * w); rx, ry = r * (.62 + .25 * wide), r * (.22 + .78 * wide); ink = max(1.5, r * .17)
    x0, x1, y0, y1 = (int(v) for v in (max(0, x - r * 1.5), min(w, x + r * 1.5) + 1, max(0, y - r * 1.5), min(im.shape[0], y + r * 1.5) + 1)); part = im[y0:y1, x0:x1]; was = part.copy()
    if part.size == 0: return None
    f = 16; c = (int((x - x0) * f), int((y + ry * .35 - y0) * f)); ax = lambda a, b: (max(1, int(a * f)), max(1, int(b * f)))
    cv2.ellipse(part, c, ax(rx + ink, ry + ink), 0, 0, 360, (14, 10, 16), -1, cv2.LINE_AA, 4); cv2.ellipse(part, c, ax(rx, ry), 0, 0, 360, (30, 18, 26), -1, cv2.LINE_AA, 4)
    if wide > .3:
        m = np.zeros(part.shape[:2], np.uint8); cv2.ellipse(m, c, ax(rx, ry), 0, 0, 360, 255, -1, cv2.LINE_AA, 4); t = np.zeros_like(m); cv2.ellipse(t, (c[0], c[1] + int(ry * .75 * f)), ax(rx * .72, ry * .6), 0, 0, 360, 255, -1, cv2.LINE_AA, 4)
        m = (np.minimum(m, t).astype(np.float32) / 255)[..., None]; part[:] = (part * (1 - m) + np.float32([100, 92, 248]) * m).astype(np.uint8)
    return y0, y1, x0, x1, was


class Drawing:
    """One scene's drawing: its size, its pictures a second, its painting and who stands in it."""
    gr = 2      # the places are reckoned for every second point and filled in between

    def __init__(self, folder, own, heads, W, H, FP, weights):
        self.folder, self.own, self.heads, self.W, self.H, self.FP, self.A, self.weights, self.pics = folder, own, heads, W, H, FP, H / W, weights, {}; self.parts = {}
        self.big = (SHARP_WIDE if W > H else SHARP_TALL) if max(W, H) > 400 else 0      # the very small drawings that only measure need no larger copy
        gr = self.gr; Y, X = np.mgrid[0:H // gr, 0:W // gr].astype(np.float32); self.X2, self.Y2 = (X * gr + gr / 2 - W / 2) / W, (Y * gr + gr / 2 - H / 2) / W

    def read(self, k):
        im = cv2.imread(os.path.join(self.folder, k))
        if im is None: raise ValueError("the painting cannot be opened")
        return im

    def sharp(self, im): return sharpened(im, self.big, round(self.big * self.A), self.weights)

    def pic(self, k, shut_=False):
        """[the painting at two or three sizes], its depth; shut_ = the same painting with its eyes shut (a drawn blink), the open one where no eyes are found"""
        A = self.A
        if shut_:
            if k+"~" not in self.pics:
                im=shut(self.read(k),self.heads if k==self.own else ())
                if im is None: return self.pic(k)
                h,w=im.shape[:2]; hh=round(w*A); im=cv2.copyMakeBorder(im,0,max(0,hh-h),0,0,cv2.BORDER_REPLICATE)[:hh]; d=self.pic(k)[1]; b=self.sharp(im); self.pics[k+"~"]=([b]+[cv2.resize(b,(w2,round(w2*A)),interpolation=cv2.INTER_AREA) for w2 in (2500,1980) if b.shape[1]>w2*1.1],d)
            return self.pics[k+"~"]
        if k not in self.pics:
            im=self.read(k); h,w=im.shape[:2]; hh=round(w*A); im=cv2.copyMakeBorder(im,0,max(0,hh-h),0,0,cv2.BORDER_REPLICATE)[:hh]; d=depth_of(im,self.weights); b=self.sharp(im); L=[b]
            for w2 in (2500,1980):
                if b.shape[1]>w2*1.1: L.append(cv2.resize(b,(w2,round(w2*A)),interpolation=cv2.INTER_AREA))
            while len(self.pics)>6: self.pics.pop(next(iter(self.pics)))
            self.pics[k]=(L,d)
        return self.pics[k]
    def grid(self,v,d):
        W,gr,X2,Y2=self.W,self.gr,self.X2,self.Y2
        c,s=math.cos(math.radians(v["r"]))/v["z"],math.sin(math.radians(v["r"]))/v["z"]; x,y=X2*c+Y2*s,-X2*s+Y2*c; x0,y0=v["cx"]+x,v["cy"]+y
        e=cv2.remap(d,x0*960,y0*960,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)-.45; ux,uy=-e*(v["gx"]+x*v["gz"]),-e*(v["gy"]+y*v["gz"]); k=W/gr*v["z"]; most=max(float(np.abs(np.diff(m,axis=i)).max()) for m in (ux*k,uy*k) for i in (0,1))/1
        q=min(1,.30/max(1e-6,most)); return x0+ux*q,y0+uy*q
    def seen(self,v,x,y): W,H,A=self.W,self.H,self.A; X,Y=x-v["cx"],y*A-v["cy"]; c,s=math.cos(math.radians(v["r"]))*v["z"],math.sin(math.radians(v["r"]))*v["z"]; return (X*c-Y*s)*W+W/2,(X*s+Y*c)*W+H/2
    def light(self,o,L):
        """lights are added at a quarter of the size: soft"""
        if L is None: return o
        return cv2.add(o,np.clip(cv2.resize(L,(self.W,self.H),interpolation=cv2.INTER_LINEAR),0,255).astype(np.uint8))
    def lit(self,o,fx,v,t,n):
        """Light, weather and flying things over the picture."""
        W,H,A,seen=self.W,self.H,self.A,self.seen
        q=4; L=np.zeros((H//q,W//q,3),np.float32); yy,xx=np.mgrid[0:H//q,0:W//q].astype(np.float32); K=W/1920; used=False
        for i,f in enumerate(fx):
            c=f.get("col",(255,214,120)); c=(c[2],c[1],c[0]); k=f["k"]; t0,t1=f.get("t0",-9),f.get("t1",99)
            if k=="gloss":                                                                       # the painting's own bright parts glow and breathe, its colours are a little fuller, its rim a little deeper; a face never glows
                s=cv2.resize(o,(W//q,H//q),interpolation=cv2.INTER_AREA).astype(np.float32); m=sm((s.max(2)-205)/45)
                for hx,hy,hr in self.heads: x,y=seen(v,hx,hy); r=hr*v["z"]*W*1.15; m=m*(1-.97*np.exp(-(((xx*q-x)**2+(yy*q-y)**2)/(r*r))**2))
                m=m*(.8+.3*noise(t*1.7,i))
                for lx,ly,lr in f.get("lamps",[]): x,y=seen(v,lx,ly); r=max(lr,.04)*v["z"]*W*1.4; m=m*(1+(.9+.6*noise(t*3.1,lx*9))*np.exp(-((xx*q-x)**2+(yy*q-y)**2)/(r*r)))
                b=s*m[...,None]; L+=(cv2.GaussianBlur(b,(0,0),16*K)*.8+cv2.GaussianBlur(b,(0,0),5*K)*.45)*f.get("a",.3); used=True
                c2=f.get("full",.12); g3=np.float32([.114,.587,.299])*c2; o=cv2.transform(o,np.eye(3,dtype=np.float32)*(1+c2)-np.stack([g3]*3))
                if not hasattr(self,"rim"): gx2,gy2=np.meshgrid(np.linspace(-.5,.5,W,dtype=np.float32),np.linspace(-.5,.5,H,dtype=np.float32)); self.rim=cv2.merge([np.uint8(255*(1-.26*sm((np.sqrt(gx2**2+(gy2*.9)**2)-.3)/.42)))]*3)
                o=cv2.multiply(o,self.rim,scale=1/255)
            elif k=="glow":
                a=f.get("a",.6)*sm1((t-t0)/max(.01,f.get("in",.12)))*sm1((t1-t)/max(.01,f.get("out",.2)))*(1+f.get("fl",.12)*noise(t*4,i))
                if a>0: x,y=seen(v,*f["at"]); r=f["r"]*v["z"]*W; L+=np.float32(c)*(a*np.exp(-((xx*q-x)**2+(yy*q-y)**2)/(2*(r*.6)**2)))[...,None]; used=True
            elif k=="ring":                                                                     # a ring of light that runs out from one place
                for b in f.get("t",[0]):
                    u=(t-b)/f.get("dur",.6)
                    if 0<=u<=1:
                        x,y=seen(v,*f["at"]); r=(f.get("r0",.01)+(f["r1"]-f.get("r0",.01))*(1-(1-u)**2))*v["z"]*W; th=max(2,int(f.get("th",14)*K*(1-u*.7))); l=np.zeros_like(o); d=f.get("go",(0,0)); x+=d[0]*u*v["z"]*W; y+=d[1]*u*v["z"]*W*A
                        cv2.ellipse(l,(int(x),int(y)),(max(1,int(r*f.get("wide",1))),max(1,int(r*f.get("high",1)))),v["r"]+f.get("deg",0),0,360,c,th,cv2.LINE_AA); g=cv2.GaussianBlur(cv2.resize(l,(W//q,H//q),interpolation=cv2.INTER_AREA),(0,0),7*K); o=cv2.addWeighted(o,1,l,(1-u)*f.get("a",.95),0); f.get("core") and cv2.ellipse(o,(int(x),int(y)),(max(1,int(r*f.get("wide",1))),max(1,int(r*f.get("high",1)))),v["r"]+f.get("deg",0),0,360,(245,252,255),max(1,int(th*.35*(1-u))),cv2.LINE_AA); L+=g.astype(np.float32)*2.2*(1-u); used=True
            elif k=="rain":
                rs=random.Random(i+5); st=f.get("stop",1e9); tt=min(t,st); hang=t>st; an=f.get("ang",14); l=np.zeros((H,W),np.uint8)
                if f.get("away") and t>f["away"]: hang=True
                for j in range(f.get("n",170)):
                    near=.4+.9*rs.random(); sp_=(1.5+1.2*near)*H; x0,y0=rs.random()*1.3-.15,rs.random(); y=((y0*1.3*H+tt*sp_)%(1.3*H))-.15*H; x=x0*W-math.tan(math.radians(an))*y; ln=(46*near if not hang else 5*near)*K
                    if hang:
                        if f.get("away") and t>f["away"]: u=(t-f["away"]); dx,dy=x-W/2,y-H/2; x+=dx*u*u*9; y+=dy*u*u*9
                        cv2.circle(l,(int(x),int(y+2*math.sin(t*2+j))),max(2,int(4.5*near*K)),int(110+80*near),-1,cv2.LINE_AA)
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
                        zz=v["z"]**.8; per=1.25; y=((a+t*f.get("v",.18)*(.5+b))%per-.12)*H; x=((c3*1.3-.15)+f.get("side",0)*t*(.5+b)+.02*math.sin(t*(1.2+d4)+j))*W; x=(x+.15*W)%(1.3*W)-.15*W; al=1; ro=a*9+t*(1+3*b)*(1 if e5>.5 else -1); size*=zz
                        if t0>-9: al=sm1((t-t0)/.3)
                    sh=f.get("shape","dot")
                    if sh=="dot":
                        if l is None: l=np.zeros_like(o)
                        cv2.circle(l,(int(x),int(y)),max(1,int(size*.5)),tuple(int(z*al) for z in c),-1,cv2.LINE_AA)
                    elif sh=="line":
                        if l is None: l=np.zeros_like(o)
                        dx,dy=(math.cos(an),math.sin(an)+2*f.get("g",.5)*u/max(.01,vv)) if k=="burst" else (f.get("side",0),f.get("v",.2)); m=math.hypot(dx,dy) or 1; cv2.line(l,(int(x),int(y)),(int(x-dx/m*size*4),int(y-dy/m*size*4)),tuple(int(z*al) for z in c),max(1,int(size*.35)),cv2.LINE_AA)
                    else:                                                                          # paper and petals: flat, inked, they turn
                        w2,h2=(size*1.5,size*2.1*abs(math.cos(ro))+1) if sh=="paper" else (size,size*.6*abs(math.cos(ro))+1.5); P=np.array([(-w2,-h2),(w2,-h2),(w2,h2),(-w2,h2)] if sh=="paper" else [(w2*math.cos(z)*(1 if z<3.2 else .8),h2*math.sin(z)) for z in np.linspace(0,6.28,12)[:-1]]); an2=ro*.7; R=np.array([(math.cos(an2),math.sin(an2)),(-math.sin(an2),math.cos(an2))]); P=np.int32(P@R+[x,y]); cv2.fillPoly(o,[P],c,cv2.LINE_AA); cv2.polylines(o,[P],True,(30,24,34),max(1,int(1.6*K)),cv2.LINE_AA)
                if l is not None: o=cv2.add(o,l); L+=cv2.GaussianBlur(cv2.resize(l,(W//q,H//q),interpolation=cv2.INTER_AREA),(0,0),4*K).astype(np.float32)*1.4; used=True
            elif k=="bolt":                                                                          # lightning that lives: a new crooked way every other picture
                if t0<=t<=t1:
                    rs=random.Random(n//2*7+i); a,b=seen(v,*f["a0"]),seen(v,*f["b0"]); m=14; P=[(a[0]+(b[0]-a[0])*z/m+(rs.random()-.5)*f.get("w",90)*K*v["z"]*(0<z<m),a[1]+(b[1]-a[1])*z/m+(rs.random()-.5)*f.get("w",90)*K*v["z"]*(0<z<m)) for z in range(m+1)]; l=np.zeros_like(o); cv2.polylines(l,[np.int32(P)],False,c,max(2,int(f.get("th",9)*K)),cv2.LINE_AA); g=cv2.GaussianBlur(cv2.resize(l,(W//q,H//q),interpolation=cv2.INTER_AREA),(0,0),6*K); cv2.polylines(l,[np.int32(P)],False,(255,255,255),max(1,int(f.get("th",9)*.45*K)),cv2.LINE_AA); o=cv2.add(o,l); L+=g.astype(np.float32)*3; used=True
            elif k=="gauge":                                                                       # the thing the voice names changes: its number, its level, its hands
                o,g=GD.gauge(o,f,v,t,seen,A)
                if g: L+=np.float32((g[4][2],g[4][1],g[4][0]))*(g[3]*np.exp(-((xx*q-g[0])**2+(yy*q-g[1])**2)/(2*g[2]**2)))[...,None]; used=True
            elif k=="run":                                                                         # a force runs round somebody, behind and before him, or along a way
                o,g=GD.run(o,f,v,t,seen,W,A)
                if g is not None: L+=g; used=True
            elif k=="dark":                                                                        # the light goes; "keep" stays lit
                a=f["a"]*sm1((t-t0)/max(.01,f.get("in",.1)))*sm1((t1-t)/max(.01,f.get("out",.2)))
                if a>0:
                    m=np.full((H//q,W//q),1-a,np.float32)
                    if f.get("keep") and isinstance(f["keep"][0],(list,tuple)):                 # everybody and everything that is told stays lit, only what is between them dims
                        m=np.full((H//q,W//q),a,np.float32)
                        for kx,ky,kr in f["keep"]: x,y=seen(v,kx,ky); r=kr*v["z"]*W; m*=1-np.exp(-(((xx*q-x)**2+(yy*q-y)**2)/(2*r*r))**2)
                        m=1-m
                    elif f.get("keep"): x,y=seen(v,*f["keep"][:2]); r=f["keep"][2]*v["z"]*W; m=1-a*(1-np.exp(-((xx*q-x)**2+(yy*q-y)**2)/(2*r*r)))
                    o=(o*cv2.resize(m,(W,H))[...,None]).astype(np.uint8)
            elif k=="shade":                                                                       # a cloud passes before the light: the whole picture darkens softly and comes back, no edge runs over a face
                u=(t-t0)/(t1-t0); o=(o*(1-min(.42,f.get("a",.6))*math.sin(math.pi*min(1,max(0,u)))**2)).astype(np.uint8)
            elif k=="flash":
                u=(t-f["t"])/f.get("dur",.28); was=o if 0<=u<1 and t-f["t"]>.9/self.FP and f.get("a",.6)*(1-u)**1.6>FACE_LIT else None
                if 0<=u<1 and f.get("screen"): a=f.get("a",.6)*(1-u)**1.6; o=cv2.add(cv2.convertScaleAbs(o,alpha=1+1.5*a),np.full_like(o,[int(z*a*.14) for z in c]))      # everything is lit harder, in its own colour: no grey veil
                elif 0<=u<1: a=f.get("a",.6)*(1-u)**1.6; o=cv2.addWeighted(o,1-a,np.full_like(o,c),a,0)
                if was is not None: o=faces_kept(o,was,[(*seen(v,hx,hy),hr*v["z"]*W) for hx,hy,hr in self.heads])
            elif k=="lines":
                if t0<=t<=t1:
                    rs=random.Random(n//2*13); l=o.copy(); tall=.72 if W>H else .8*H/W; A2=max(W,H)*1.5; x,y=seen(v,*f["at"]) if f.get("at") else (W/2,H/2)
                    for _ in range(f.get("n",54)):
                        an=rs.random()*6.2832; w2=.004+rs.random()*.013; r0=(.34+.2*rs.random())*W; ca,sa=math.cos(an),math.sin(an)*tall; r0=max(r0,.72*min(((W if ca>0 else 0)-x)/ca if abs(ca)>1e-6 else 1e9,((H if sa>0 else 0)-y)/sa if abs(sa)>1e-6 else 1e9)); cv2.fillPoly(l,[np.int32([(x+math.cos(an)*r0,y+math.sin(an)*r0*tall),(x+math.cos(an-w2)*A2,y+math.sin(an-w2)*A2),(x+math.cos(an+w2)*A2,y+math.sin(an+w2)*A2)])],(255,255,255),cv2.LINE_AA)
                    o=cv2.addWeighted(l,f.get("a",.55),o,1-f.get("a",.55),0)
        return self.light(o,L if used else None)
    def part(self,k,great,width):
        """The great thing of a painting taken out of it, once a scene: the ground and its own outline at this width, or None."""
        key=(k,tuple(great["at"]))
        if key not in self.parts: self.parts[key]={0:GD.parted(self.read(k),great,self.heads,great.get("hands",()))}
        P=self.parts[key]
        if P[0] is None: return None
        if width not in P: hh=round(width*self.A); P[width]=tuple(cv2.resize(m,(width,hh),interpolation=cv2.INTER_CUBIC) for m in P[0])
        return P[width]
    def frame(self,x,n,N):
        W,H,FP,A,pic,grid=self.W,self.H,self.FP,self.A,self.pic,self.grid
        """picture n of N of shot x"""
        # one quiet blink, only in a view that stands over 2 s
        t=n/FP; k,cam,o=self.own,[tuple(c) for c in x["cam"]],x; to=o.get("to"); lid=N>2*FP and any(b<=t<b+.14 for b in o.get("blink",[])[:1]); L,d=pic(k,lid and not(to and t>=to["t"])); z=math.sqrt(min(c[3] for c in cam)*max(c[3] for c in cam)); im=next((i for i in reversed(L) if i.shape[1]>=W*z*.98),L[0]); keys=[list(c)+[0,"io"][len(c)-4:] for c in cam]
        s=dict(cam=keys,hits=o.get("hits",[]),rumble=o.get("rumble",[]),par=o.get("par",.055),drift=o.get("drift",.12))
        def at(tt):
            u=min(1,max(0,tt*FP/max(1,N-1))); v=view(s,u,tt,n,W/H); e=o.get("hand",1)*.0022/v["z"]**.5; v["cx"]+=e*noise(tt*.9,3); v["cy"]+=e*noise(tt*.9,8); v["r"]+=.12*o.get("hand",1)*noise(tt*.7,5); return v
        H_=[float(h[0]) for h in o.get("hits") or []]; lo,hi=max([h for h in H_ if h<=t+1e-6],default=-9),min([h for h in H_ if h>t+1e-6],default=1e9); within=lambda q:min(hi-1e-4,max(lo,q))      # a picture never mixes the moment before a blow with the moment after it: brows and mouth would stand double
        v=at(t); w=at(within(t+.5/FP)); w0=at(within(t-.5/FP)); fast=max(abs(w["cx"]-w0["cx"])*v["z"]*W,abs(w["cy"]-w0["cy"])*v["z"]*W,abs(w["z"]/w0["z"]-1)*W/2); sub=1 if fast<5 else min(24,math.ceil(fast*.5/(2*W/1920)));  # as many copies as the speed needs: never two more than 2 pixels apart, or a viewer sees double lines
        acc=None; to=o.get("to"); mouths=[]
        for q in o.get("say",[]) if not(to and t>=to["t"]) else []:
            tq=n//2*2/FP; wide=open_of(q["w"],tq)      # a drawn mouth changes every second picture
            if wide>.12: mouths.append(said_open(im,A,q["at"],wide))
        for i in range(sub):
            tt=within(t+(i-(sub-1)/2)/sub*.5/FP); vv=at(tt) if sub>1 else v; gx,gy=grid(vv,d); bx,by=inside(gx,gy,*bend(gx,gy,o.get("acts",[]),tt,A,self.heads),A,self.heads); up=lambda m,s:cv2.resize(m,(W,H),interpolation=cv2.INTER_LINEAR)*s
            go=o.get("leaves"); P=self.part(k,go,im.shape[1]) if go else None
            if go and P is None: bx,by=inside(gx,gy,*bend(gx,gy,[*o.get("acts",[]),*go.get("else",[])],tt,A,self.heads),A,self.heads)      # it cannot be taken out cleanly: it only comes nearer, or draws back
            g=cv2.remap(im if P is None else P[0],up(bx,im.shape[1]),up(by,im.shape[1]),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
            if P is not None:
                dx,dy,line=GD.where(go,tt); mx,my=up(bx-dx,im.shape[1]),up(by-dy*A,im.shape[1]); a=cv2.remap(P[1],mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
                if line is not None: a=a*up(1-sm((by/A-line)/.012),1).astype(np.float32)
                if a.max()>.004: g=(g*(1-a[...,None])+cv2.remap(im,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)*a[...,None]).astype(np.uint8)
            if to and tt>=to["t"]:                                                                    # the second painting of the same view comes: at once, or running out from one place, or from one side
                u=(tt-to["t"])/to.get("dur",.5); L2,_=pic(to["pic"],lid); j=next((i for i in reversed(L2) if i.shape[1]>=W*z*.98),L2[0]); cx,cy=inside(gx,gy,*bend(gx,gy,to.get("acts",[]),tt,A,()),A); g2=cv2.remap(j,up(cx,j.shape[1]),up(cy,j.shape[1]),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
                if u>=1 or to.get("how","ring")=="now": g=g2
                else:
                    if to.get("how","ring")=="ring": e=np.hypot(gx-to["at"][0],gy-to["at"][1]*A)-to.get("r1",1.05)*sm1(u)**1.2
                    else: e=gx+.18*gy-1.25*u+.02*np.sin(gy*60+tt*20)
                    m=1-sm((e+.012)/.024); g=(g*(1-up(m,1)[...,None])+g2*up(m,1)[...,None]).astype(np.uint8); rim=np.exp(-(e/.016)**2)*(1-u*.5); c=to.get("col",(255,226,150)); g=cv2.add(g,np.clip(up(rim,1)[...,None]*np.float32([c[2],c[1],c[0]]),0,255).astype(np.uint8))
            acc=g.astype(np.float32) if acc is None else acc+g
        for y0,y1,x0,x1,was in [q for q in mouths[::-1] if q]: im[y0:y1,x0:x1]=was
        g=(acc/sub).astype(np.uint8) if sub>1 else g; w=o.get("whip",0)
        if w and t<.17: l=int(w*W/1920*(1-t/.17))|1; g=cv2.blur(g,(l,1) if o.get("dir","x")=="x" else (1,l)) if l>2 else g
        fx=list(o.get("fx",[]))
        for i,f in enumerate(fx):
            if f["k"]=="gauge" and not f.get("drawn"): a,b=np.float32([[f["at"][0]]]),np.float32([[f["at"][1]*A]]); c,d2=bend(a,b,o.get("acts",[]),t,A,self.heads); fx[i]={**f,"at":[float(2*a-c),float(2*b-d2)/A,*f["at"][2:]]}      # it goes with the hand that holds it
        if not fx: return g
        fly=[f for f in fx if f["k"]=="birds"]; return birds(self.lit(g,[f for f in fx if f["k"]!="birds"],v,t,n),fly,self.seen,v,t,W,A)

    def scene(self, shots, frames, out):
        """All shots one after the other into one file, `frames` pictures long."""
        FP = self.FP; st = [round(s["at"] * FP) for s in shots] + [frames]
        if st != sorted(st) or st[0] != 0 or len(set(st)) != len(st): raise ValueError(f"the shots do not follow each other: {st}")
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{self.W}x{self.H}", "-r", str(FP), "-i", "-", "-vf", TC.CODED, "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "13", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
        try:
            for i, s in enumerate(shots):
                for n in range(st[i], st[i + 1]): p.stdin.write(self.frame(s, n - st[i], st[i + 1] - st[i]).tobytes())
        finally: p.stdin.close(); bad = p.wait()
        if bad: raise RuntimeError("the pictures could not be written")
