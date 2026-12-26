import json, os, shutil, sys
sys.path.insert(0, os.getcwd())
from whatifs import clickrules as CK
# two tables of elements (no words) and two invented orders: a boy who can stop time and his angry teacher; a girl whose coins double
for k in "AB":
    t = json.load(open(f"proof_tmp/{k}.json", encoding="utf-8")); d = f"out/{k}"
    base, front, notes = CK.draw_table(t, d); print(k, json.dumps(notes))
O = {"time_a": ({"hero": "hero", "hero_face": "sly", "other": "boss", "other_face": "angry", "thing": "clock", "words": "ONE SECOND"}, "#3f6fc4"),
     "time_b": ({"hero": "hero", "hero_face": "calm", "other": "boss", "other_face": "scared", "thing": "note", "words": "DON'T BLINK"}, "#2f8f9d"),
     "coin_a": ({"hero": "nina", "hero_face": "sly", "other": "driver", "other_face": "surprised", "thing": "money", "words": "IT DOUBLES"}, "#7a55b5"),
     "coin_b": ({"hero": "nina", "hero_face": "calm", "other": "lady", "other_face": "love", "thing": "phone", "words": "KEEP IT"}, "#d8604a")}
for name, (o, wall) in O.items():
    path, notes, faults = CK.draw_cover(o, wall, os.path.join("work", name))
    shutil.copy(path, os.path.join("out", name + ".png")); print(name, json.dumps([notes.get("cap_px"), faults, len(os.listdir(os.path.join("work", name)))]))
