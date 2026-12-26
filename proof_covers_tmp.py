import json, os, shutil
from whatifs import clickrules as CK
# two invented orders, not of any story of ours: a boy who can stop time and his angry teacher; a girl whose coins double and her neighbour
O = {"time_a": ({"hero": "hero", "hero_face": "sly", "other": "boss", "other_face": "angry", "thing": "clock", "words": "ONE SECOND"}, "#3f6fc4"),
     "time_b": ({"hero": "hero", "hero_face": "calm", "other": "boss", "other_face": "scared", "thing": "note", "words": "DON'T BLINK"}, "#2f8f9d"),
     "coin_a": ({"hero": "nina", "hero_face": "sly", "other": "driver", "other_face": "surprised", "thing": "money", "words": "IT DOUBLES"}, "#7a55b5"),
     "coin_b": ({"hero": "nina", "hero_face": "calm", "other": "lady", "other_face": "love", "thing": "phone", "words": "KEEP IT"}, "#d8604a")}
os.makedirs("out", exist_ok=True); said = {}
for name, (o, wall) in O.items():
    path, notes, faults = CK.draw_cover(o, wall, os.path.join("work_proof", name))
    shutil.copy(path, os.path.join("out", name + ".jpg")); said[name] = {"notes": notes, "faults": faults, "draws": len(os.listdir(os.path.join("work_proof", name)))}
    print(name, json.dumps(said[name]))
with open("out/said.json", "w") as f: json.dump(said, f)
