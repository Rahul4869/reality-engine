import json, os, time
from whatifs import kit3d as KT
w = [[.3, "She"], [.6, "kneels"], [1.2, "down"], [1.9, "now"]]; P = {"place": "road", "cast": {"ann": {}}, "shots": [{"from": "+0", "to": "+2", "who": {"ann": {"at": "wall1", "do": [["duck", "kneels"]]}}, "cam": {"size": "waist"}}]}
t = time.time(); got = KT.draw(P, w, 0, 60, "/tmp/p.mp4"); print("DRAWN", got, os.path.getsize("/tmp/p.mp4"), round(time.time() - t))
P["shots"][0]["who"]["ann"]["do"] = [["no_such_deed", "kneels"]]
try: KT.draw(P, w, 0, 60, "/tmp/q.mp4"); print("FAULT PASSED")
except Exception as x: print("SAID NO", type(x).__name__, str(x)[:200])
