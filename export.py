# the MIT weights of BiRefNet, written as ONNX once more, for a smaller side and with ONNX's own DeformConv in place of the old gather tables
import sys,torch,numpy as np,os,time
from transformers import AutoModelForImageSegmentation
from torch.onnx import register_custom_op_symbolic, symbolic_helper as sh
import torchvision
@sh.parse_args("v","v","v","v","i","i","i","i","i","i","i","i","b")
def dc(g,x,w,off,mask,b,sh_,sw,ph,pw,dh,dw,groups=None,n_off=None,use_mask=None): raise RuntimeError
def deform(g,input,weight,offset,mask,bias,stride_h,stride_w,pad_h,pad_w,dil_h,dil_w,n_weight_grps,n_offset_grps,use_mask):
    c=lambda v: sh._maybe_get_const(v,"i"); k=weight.type().sizes()[2:]
    a=[input,weight,offset]; a.append(bias if not sh._is_none(bias) else g.op("Constant",value_t=torch.zeros(weight.type().sizes()[0])))
    if c(use_mask): a.append(mask)
    return g.op("DeformConv",*a,strides_i=[c(stride_h),c(stride_w)],pads_i=[c(pad_h),c(pad_w)]*2,dilations_i=[c(dil_h),c(dil_w)],group_i=c(n_weight_grps),offset_group_i=c(n_offset_grps),kernel_shape_i=k)
register_custom_op_symbolic("torchvision::deform_conv2d",deform,19)
repo,rev,tag=sys.argv[1:4]
import warnings; warnings.filterwarnings("ignore"); m=AutoModelForImageSegmentation.from_pretrained(repo,revision=rev,trust_remote_code=True).eval().float()
class One(torch.nn.Module):
    def __init__(s,m): super().__init__(); s.m=m
    def forward(s,x): r=s.m(x); return torch.sigmoid(r[-1] if isinstance(r,(list,tuple)) else r)
for size in sys.argv[4:]:
    h,w=(int(v) for v in size.split("x")); x=torch.randn(1,3,h,w); f=f"m/{tag}_{size}.onnx"; t=time.time()
    with torch.no_grad(): net=One(m).eval(); y=net(x).numpy(); torch.onnx.export(net,x,f,opset_version=19,input_names=["x"],output_names=["a"],do_constant_folding=True)
    import onnxruntime as ort
    z=ort.InferenceSession(f,providers=["CPUExecutionProvider"]).run(None,{"x":x.numpy()})[0]; print("EXPORT",f,round(os.path.getsize(f)/1e6),"MB",round(time.time()-t),"s differs most",float(np.abs(y-z).max()),flush=True)
