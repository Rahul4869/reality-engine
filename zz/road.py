"""Six real shots (and one refusal) through the road itself: storypics.moved, _dressed. By hand here: the boxes the cheap look would find, and the yes of the look at the finished shot. No paid call."""
import json,os,shutil,time,glob,subprocess
import cv2,numpy as np
os.environ["WI_FAKE"]="1"
from whatifs import storycut as CUT, storyfx as FX, storylift as LIFT, storypics as SP, storytake as TK, models as M
CUT.weights=lambda:os.path.abspath("m/w.onnx"); B=json.load(open("zz/in/boxes.json")); I="zz/in/%s.jpg"; os.makedirs("out/ROAD",exist_ok=True); os.makedirs("out/fx",exist_ok=True); os.makedirs("out/both",exist_ok=True)
M.ask_vision=lambda *a,**k:{"whole":True,"clean":True,"right":True,"wrong":""}
PLACE={"the floor beside the sock":(0.02,0.62,0.44,0.86)}
SHOTS=[("1_head_rises","01_puffed_head","09_lady_up",{"lifted":[{"what":"the young man's round puffed head","of":1,"from":"below","to":"below","size":"half","how":"rises"}]},2.6),
("2_bus_flies_through","06_bus","16_giant",{"lifted":[{"what":"the yellow school bus","of":1,"from":"left","to":"right","size":"half","how":"slides"}]},2.6),
("3_dog_comes_in",None,"11_sock",{"lifted":[{"what":"the small dog","of":"BISCUIT","from":"left","to":"the floor beside the sock","size":"small","how":"slides"}]},2.6),
("4_rain",None,"08_girl_back",{"effect":"rain"},2.6),("5_dawn",None,"11_sock",{"effect":"dawn"},3.0),("6_warm_from_below",None,"18_woman_cup",{"effect":"warm from below"},3.0),
("7_refused_closer_picture","17_flower_hand","09_lady_up",{"lifted":[{"what":"the red balloon with its basket","of":1,"from":"above","to":"above","size":"small","how":"sinks"}]},2.6)]
rows={}
for name,src,on,f,secs in SHOTS:
    wd="wd/"+name; os.makedirs(wd,exist_ok=True); files=[]
    if src: shutil.copy(I%src,wd+"/f0.png"); files.append(wd+"/f0.png")
    k=len(files)+1; p=f"{wd}/f{k-1}.png"; cv2.imwrite(p,cv2.imread(I%on)); files.append(p); shutil.copy(I%"22_dog_sheet",wd+"/sheet_BISCUIT.png")
    TK.found=lambda img,what,ep=None,solid=False: PLACE.get(what) or tuple(B[src])
    st={"figures":[{"id":"BISCUIT","words":"a small dog"}],"beats":[{"shots":[{"start":"a picture","figures":[]}]*(k-1)+[{"start":"a picture","figures":[],**f}]}]}; clip=f"{wd}/c{k-1}.mp4"; SP.moved(files[-1],clip,secs+0.1,k); tally={"looked":0}; un={}; t=time.time()
    out=SP._dressed(st,k,clip,files,secs,True,wd,"ROAD",tally,un); rows[name]={"secs":round(time.time()-t,1),"uncut":un,"looks":tally["looked"],"long":round(TK.length(out),2)}; shutil.copy(out,f"out/ROAD/{name}.mp4"); print(name,rows[name],flush=True)
    for q in glob.glob(wd+"/*_both.png"): cv2.imwrite(f"out/both/{name}.jpg",cv2.imread(q),[1,85])
sheet=[]
for name,*_ in SHOTS:
    c=cv2.VideoCapture(f"out/ROAD/{name}.mp4"); fr=[]
    while (r:=c.read())[0]: fr.append(r[1])
    row=np.hstack([cv2.resize(fr[round(i*(len(fr)-1)/5)],(216,384),interpolation=cv2.INTER_AREA) for i in range(6)]); bar=np.full((34,row.shape[1],3),255,np.uint8); cv2.putText(bar,name.replace("_"," "),(8,24),0,.7,(0,0,0),2,cv2.LINE_AA); sheet+=[bar,row]
cv2.imwrite("out/ROAD/SHEET_6_FRAMES_EACH.jpg",np.vstack(sheet),[1,88]); json.dump(rows,open("out/road.json","w"),indent=1)
ON={"rain":"08_girl_back","snow":"16_giant","sparks":"17_flower_hand","squeeze":"12_man_cup","grey":"18_woman_cup","dusk":"08_girl_back","warm":"18_woman_cup","pink":"18_woman_cup","flicker":"20_him_of_two","pulse":"16_giant","shiver":"09_lady_up","white flash":"12_man_cup","into white":"14_maya_sits","goes dark":"13_man_glass","dawn":"14_maya_sits","warm from below":"17_flower_hand"}
for e,on in ON.items():
    g=cv2.resize(cv2.imread(I%on),(1080,1920)); t0=time.time(); im=[FX.frame(g,e,t,2.6) for t in (0.0,0.33,0.7,1.3,2.0,2.55)]; s=(time.time()-t0)/6; cv2.imwrite(f"out/fx/{e.replace(' ','_')}.jpg",np.hstack([cv2.resize(q,(324,576),interpolation=cv2.INTER_AREA) for q in im]),[1,85]); cv2.imwrite(f"out/fx/{e.replace(' ','_')}_full.jpg",im[3],[1,88]); print(e,round(s,3),"s a frame")
