import os,sys,json; os.environ["WI_FAKE"]="1"; sys.path.insert(0,os.getcwd())
from whatifs import storyshort as ST, storypics as SP
st=ST.read(json.loads(ST._file("first/shoes.json"))); n=len(ST.shots(st)); own=ST.pictures(st); film=ST.filmed(st)
out={"branch":"desk/shoesmend-24dec","pictures":{str(k):SP.picture_words(st,k) for k in range(1,n+1)},"clips":{str(k):SP.clip_words(st,k) for k in range(1,n+1)},"seconds":{str(k):ST.shots(st)[k-1]["seconds"] for k in range(1,n+1)},"drawn":own,"filmed":film,"laid":[k for k in range(1,n+1) if ST.laid(st,k)]}
for p in sys.argv[1:]: open(p,"w",encoding="utf-8",newline="\n").write(json.dumps(out,indent=1))
print(own,film,out["laid"]); print(SP._sign(st,5)); print(out["pictures"]["1"]); print(out["clips"]["1"])
