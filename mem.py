import cv2,numpy as np,os,time,sys,resource,onnxruntime as ort
from rembg import new_session,remove
os.makedirs("out",exist_ok=True); name=sys.argv[1]; o=ort.SessionOptions(); o.enable_cpu_mem_arena=False; o.enable_mem_pattern=False; o.intra_op_num_threads=2
t=time.time(); s=new_session(name,o) if name!="plain" else None; print(name,"loaded",round(time.time()-t,1),"MB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024,flush=True)
for f in ("you.jpg","lily.jpg","s06_try1.jpg","tom_try1.jpg"):
    g=cv2.imread("in/"+f); t=time.time(); a=np.array(remove(cv2.cvtColor(g,cv2.COLOR_BGR2RGB),session=s,only_mask=True)); cv2.imwrite(f"out/{f[:-4]}_{name}.png",np.dstack([g,a])); print(name,f,round(time.time()-t,1),"s MB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024,flush=True)
print(name,"file MB",[round(os.path.getsize(os.path.join(d,x))/1e6) for d,_a,fs in os.walk(os.path.expanduser("~")) if ".u2net" in d or ".rembg" in d for x in fs])
