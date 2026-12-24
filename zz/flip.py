import json,os
from whatifs import storycut as C
C.weights=lambda:os.path.abspath("m/w.onnx"); R=json.load(open("zz/new/fresh.json")); os.makedirs("out/cut",exist_ok=True)
for n,v in R.items():
    for i,x in enumerate(v):
        if i and not x["why"] and v[0]["why"]: d=C.cut(f"zz/new/{n[:3]}.jpg",x["box"],f"out/cut/{n}_{i}.png"); print(n,i,d["why"] or "YES",d["open"])
