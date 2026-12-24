import cv2,numpy as np,os,time,sys
from rembg import new_session,remove
os.makedirs("out",exist_ok=True)
def flood(g):
    """by code alone: the flat ground, from the rim inwards"""
    h,w=g.shape[:2]; q=cv2.bilateralFilter(g,7,18,7); m=np.zeros((h+2,w+2),np.uint8)
    for x in range(0,w,max(1,w//24)):
        for y in (2,h-3):
            if not m[y+1,x+1]: cv2.floodFill(q.copy(),m,(x,y),(0,0,0),(5,5,5),(5,5,5),4|(255<<8)|cv2.FLOODFILL_MASK_ONLY)
    for y in range(0,h,max(1,h//24)):
        for x in (2,w-3):
            if not m[y+1,x+1]: cv2.floodFill(q.copy(),m,(x,y),(0,0,0),(5,5,5),(5,5,5),4|(255<<8)|cv2.FLOODFILL_MASK_ONLY)
    a=255-m[1:-1,1:-1]; a=cv2.morphologyEx(a,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); return cv2.GaussianBlur(cv2.erode(a,np.ones((3,3),np.uint8)),(0,0),1.0)
def clean(g,a):
    """the ground's colour out of the soft rim: each rim pixel takes the colour of the nearest one that is wholly inside"""
    solid=(a>250).astype(np.uint8); 
    if solid.sum()==0: return g
    _d,lab=cv2.distanceTransformWithLabels(1-solid,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.where(solid>0); idx=np.zeros(lab.max()+1,np.int64); idx[lab[ys,xs]]=np.arange(len(ys)); k=idx[lab]; o=g.copy(); rim=(a>0)&(a<=250); o[rim]=g[ys[k[rim]],xs[k[rim]]]; return o
M={"isnet":new_session("isnet-general-use"),"birefnet":new_session("birefnet-general")}
for f in sorted(os.listdir("in")):
    g=cv2.imread("in/"+f); n=f[:-4]; t=time.time(); A={"code":flood(g)}; T={"code":time.time()-t}
    for k,s in M.items():
        t=time.time(); A[k]=np.array(remove(cv2.cvtColor(g,cv2.COLOR_BGR2RGB),session=s,only_mask=True)); T[k]=time.time()-t
    for k,a in A.items(): cv2.imwrite(f"out/{n}_{k}.png",np.dstack([clean(g,a),a]),[cv2.IMWRITE_PNG_COMPRESSION,9])
    print(n,g.shape,{k:round(v,1) for k,v in T.items()},{k:round(float((a>127).mean()),3) for k,a in A.items()},flush=True)
