mkdir -p m out; curl -sL -o m/tiny1024.onnx https://github.com/ZhengPeng7/BiRefNet/releases/download/v1/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx; sha256sum m/tiny1024.onnx
python - <<'P'
import onnx,collections
m=onnx.load("m/tiny1024.onnx"); g=m.graph; print("opset",[(o.domain,o.version) for o in m.opset_import],"ir",m.ir_version,"producer",m.producer_name,m.producer_version,len(g.node)); print([ (i.name,[d.dim_value or d.dim_param for d in i.type.tensor_type.shape.dim]) for i in list(g.input)+list(g.output)])
c=collections.Counter(o.op_type for o in g.node); print(c.most_common(40))
S=collections.OrderedDict()
for n in g.node:
    if "atrous_conv" in n.name or "deform" in n.name.lower(): S.setdefault(n.name.split("atrous_conv")[0],[]).append(n)
print(len(S),{k:len(v) for k,v in S.items()})
k=next(iter(S)) if S else None
if k:
    for n in S[k]: print(n.op_type,n.name.replace(k,"~"),"IN",[i.replace(k,"~") for i in n.input],"OUT",[i.replace(k,"~") for i in n.output])
else:
    for n in list(g.node)[-900:-700]: print(n.op_type,n.name,list(n.input),list(n.output))
P
