import copy, json, os, tempfile
from whatifs import kit3d as KT, facewhole as FW
SAY = ["A woman finds a door in the ice.", "She kneels and knocks twice.", "Far below somebody knocks back.", "She runs for the shore."]
W, L = [], []
for i, s in enumerate(SAY):
    ws = s.split(); L.append({"first": len(W), "last": len(W) + len(ws) - 1, "who": ""})
    for k, w in enumerate(ws): W.append({"w": w, "t0": round(i * 4 + k * .4, 2), "t1": round(i * 4 + k * .4 + .35, 2)})
V = {"clock": {"words": W, "lines": L}, "seconds": 16.0}
def paper(a, b): return {"place": "road", "cast": {"ann": {}, "ben": {}}, "shots": [
    {"from": "+0", "who": {"ann": {"at": "yard", "as": "stand", "face": a, "look": "camera"}, "ben": {"at": "yard_back", "as": "stand", "face": b, "look": "ann"}}, "cam": {"size": "waist", "on": "ann"}},
    {"from": "She kneels", "who": {"ann": {}, "ben": {"look": "camera"}}, "cam": {"size": "bust", "on": "ben"}},
    {"from": "Far below", "who": {"ann": {"look": "ben"}, "ben": {}}, "cam": {"size": "face", "on": "ann"}},
    {"from": "She runs", "who": {"ann": {"do": [["run", "+0.2", "step_off", "fast"]]}, "ben": {}}, "cam": {"size": "full", "on": "ann"}}]}
os.makedirs("out", exist_ok=True)
for n, (a, b, word) in enumerate([("fear", "shock", "Who knocked?"), ("shock", "hard", "Run")], 1):
    s = {"kit3d": paper(a, b)}; print("faults", KT.check(s["kit3d"], KT.words_of(V), 16.0)[:6])
    KT.cover(s, V, 1.0 if n == 1 else 9.0, word, f"out/cover{n}.jpg"); print("cover", n)
s = {"kit3d": paper("fear", "shock")}
KT.short(s, V, [(0.0, 8.0, 8.0)], os.path.abspath("out/silent.mp4"), act=True)
print("faces", len(json.load(open("out/silent.mp4" + FW.SEEN))), json.load(open("out/silent.mp4" + FW.SEEN))[:3])
