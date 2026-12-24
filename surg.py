# the official file, its spelled-out bending convolutions put back as ONNX's own DeformConv, in memory
import sys,time,json,resource,numpy as np,cv2,onnx,onnxruntime as ort
from onnx import helper as H, numpy_helper as N, version_converter
def bent(path):
    m=onnx.load(path); g=m.graph; by={}; out=[]; key=lambda n: n.name.split("/atrous_conv/")[0] if "/atrous_conv/" in n.name else ""
    init={i.name:i for i in g.initializer}; print("ops",{k:sum(n.op_type==k for n in g.node) for k in ("Split","ReduceMean","ReduceMax","ReduceSum","Resize","Pad","BatchNormalization","Einsum","AveragePool")})
    for n in g.node:
        if key(n): by.setdefault(key(n),[]).append(n)
    end={}
    for k,ns in by.items():
        last=[n for n in ns if n.op_type=="Conv" and n.name.endswith("atrous_conv/Conv")][0]; W=last.input[1]; o=[n for n in ns if n.name.endswith("offset_conv/Conv")][0]; mod=[n for n in ns if n.name.endswith("atrous_conv/Mul")][0]; side=init[W].dims[2]; at=next(a for a in o.attribute if a.name=="pads").ints
        end[last.name]=H.make_node("DeformConv",[o.input[0],W,o.output[0],"" if len(last.input)<3 else last.input[2],mod.output[0]],[last.output[0]],name=last.name+"_bent",kernel_shape=[side,side],pads=list(at),strides=[1,1],dilations=[1,1],group=1,offset_group=1)
    keep=("offset_conv/Conv","modulator_conv/Conv","atrous_conv/Sigmoid","atrous_conv/Constant","atrous_conv/Mul"); done=set()
    for n in g.node:
        k=key(n)
        if not k or n.name.endswith(keep): out.append(n)
        elif n.name in end: out.append(end[n.name]); done.add(k)
        elif k in done: out.append(n)
    del g.node[:]; g.node.extend(out)
    return m,len(end)
f,pic,box,to,th=sys.argv[1:6]; t0=time.time(); m,n=bent(f)
if len(sys.argv)>6: m=version_converter.convert_version(m,19)
else:
    m.opset_import[0].version=19
    for x in list(m.graph.node):
        ax=next((a for a in x.attribute if a.name=="axes"),None)
        if x.op_type in("ReduceMean","ReduceMax","ReduceMin") and ax:
            c=N.from_array(np.int64(ax.ints),x.name+"_axes"); m.graph.initializer.append(c); x.input.append(c.name); x.attribute.remove(ax)
        if x.op_type=="Split" and len(x.input)<2 and not any(a.name=="num_outputs" for a in x.attribute): x.attribute.append(H.make_attribute("num_outputs",len(x.output)))
    del m.graph.value_info[:]
m.ir_version=max(m.ir_version,9); raw=m.SerializeToString(); del m; print("bent",n,"in",round(time.time()-t0,1),"s MB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024,flush=True)
o=ort.SessionOptions(); o.enable_cpu_mem_arena=False; o.enable_mem_pattern=False; o.intra_op_num_threads=int(th); o.inter_op_num_threads=1; o.log_severity_level=3
s=ort.InferenceSession(raw,o,providers=["CPUExecutionProvider"]); del raw; t1=time.time(); g=cv2.imread(pic); h,w=g.shape[:2]
if box!="-":
    l,t,r,b=json.loads(box); q=0.08; bw,bh=(r-l),(b-t); g=g[int(max(0,t-q*bh)*h):int(min(1,b+q*bh)*h),int(max(0,l-q*bw)*w):int(min(1,r+q*bw)*w)]
i=s.get_inputs()[0]; x=cv2.resize(g,(1024,1024),interpolation=cv2.INTER_AREA)[:,:,::-1].astype(np.float32)/255; x=((x-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype(np.float32)
a=s.run(None,{i.name:x})[-1].astype(np.float32).squeeze()
if a.min()<-0.01 or a.max()>1.01: a=1/(1+np.exp(-a))
a=cv2.resize(a,(g.shape[1],g.shape[0]),interpolation=cv2.INTER_CUBIC).clip(0,1); cv2.imwrite(to,np.uint8(a*255+.5)); print("ONE bent 1024",pic.split("/")[-1][:-4],"all",round(t1-t0,1),"run",round(time.time()-t1,1),"MB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024,flush=True)
