# one picture, one process: python one.py <model> <HxW> <picture> <box or -> <out mask> [threads]
import sys,time,json,resource,numpy as np,cv2,onnxruntime as ort
f,size,pic,box,out=sys.argv[1:6]; th=int(sys.argv[6]) if len(sys.argv)>6 else 2; H,W=(int(v) for v in size.split("x")); t0=time.time()
g=cv2.imread(pic); h,w=g.shape[:2]
if box!="-":
    l,t,r,b=json.loads(box); m=0.08; bw,bh=(r-l),(b-t); x0,x1=int(max(0,l-m*bw)*w),int(min(1,r+m*bw)*w); y0,y1=int(max(0,t-m*bh)*h),int(min(1,b+m*bh)*h); g=g[y0:y1,x0:x1]
o=ort.SessionOptions(); o.enable_cpu_mem_arena=False; o.enable_mem_pattern=False; o.intra_op_num_threads=th; o.inter_op_num_threads=1; o.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL; o.add_session_config_entry("session.use_env_allocators","0")
s=ort.InferenceSession(f,o,providers=["CPUExecutionProvider"]); t1=time.time()
i=s.get_inputs()[0]; x=cv2.resize(g,(W,H),interpolation=cv2.INTER_AREA)[:,:,::-1].astype(np.float32)/255; x=((x-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype(np.float16 if "16" in i.type else np.float32)
a=s.run(None,{i.name:x})[-1].astype(np.float32).squeeze()
if a.min()<-0.01 or a.max()>1.01: a=1/(1+np.exp(-a))
a=cv2.resize(a,(g.shape[1],g.shape[0]),interpolation=cv2.INTER_CUBIC).clip(0,1); cv2.imwrite(out,np.uint8(a*255+.5))
print("ONE",f.split("/")[-1],size,pic.split("/")[-1][:-4],"load",round(t1-t0,1),"run",round(time.time()-t1,1),"MB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024,flush=True)
