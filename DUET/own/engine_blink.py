"""blink.py: a drawn blink. The two solid black oval eyes of every head are found in the painting, filled with the skin round them, and a short drawn lid line stands there. eyes(im, heads) -> [(x,y,rx,ry)]; shut(im, heads) -> the painting with shut eyes, or None."""
import cv2,numpy as np
def eyes(im,heads):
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
        if best: E+=[best[1][:5],best[2][:5]]
    return E
def shut(im,heads):
    E=eyes(im,heads)
    if not E: return None
    o=im.copy(); h,w=im.shape[:2]
    for x,y,rx,ry,an in E:
        m=np.zeros((h,w),np.uint8); cv2.ellipse(m,(int(x),int(y)),(int(rx+4),int(ry+4)),an,0,360,255,-1); ring=cv2.dilate(m,np.ones((7,7),np.uint8))-m; px=o[(ring>0)&(o.max(2)>90)]
        if len(px)<8: continue
        o[m>0]=np.median(px,0); o=np.where(cv2.GaussianBlur(m,(0,0),1.2)[...,None]>0,np.where(m[...,None]>0,cv2.GaussianBlur(o,(0,0),1.5),o),o)
        cv2.ellipse(o,(int(x*8),int((y+ry*.05)*8)),(int(rx*1.3*8),int(ry*.32*8)),an*.5,8,172,(14,12,14),max(3,int(rx*.42)),cv2.LINE_AA,3)
    return o
if __name__=="__main__":
    from shots import HEADS; T=[]; no=[]
    for k,H in sorted(HEADS.items()):
        im=cv2.imread(f"pic/{k}.jpg"); h,w=im.shape[:2]
        for q in H:
            s=shut(im,[q])
            if s is None: no.append((k,q[:2])); continue
            r=int(q[2]*w*1.15); c=lambda i:cv2.resize(cv2.copyMakeBorder(i,r,r,r,r,cv2.BORDER_REPLICATE)[int(q[1]*h):int(q[1]*h)+2*r,int(q[0]*w):int(q[0]*w)+2*r],(110,110)); t=np.hstack([c(im),c(s)]); cv2.putText(t,k,(2,12),0,.4,(0,255,0),1); T.append(t)
    while len(T)%8: T.append(np.zeros((110,220,3),np.uint8))
    cv2.imwrite("bl.jpg",np.vstack([np.hstack(T[i:i+8]) for i in range(0,len(T),8)])); print(len(T),"heads; none found:",no)
