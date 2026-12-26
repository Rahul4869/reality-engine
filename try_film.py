"""The made-up scene twice (two scenes of one place each would be one: the second half is said to be another room of the same kind) by the real road."""
import json, os, sys, time
sys.argv = [sys.argv[0], sys.argv[1]]
from whatifs import comicstage as CG
L = [("", "One word on this note and nobody in town can move"), ("hero", "It says stop, so stop"), ("", "His sister walks in from the left"), ("nina", "Who ate my cake"), ("hero", "Nobody, nobody at all"), ("", "She has eleven minutes left"), ("nina", "Give me that note right now"), ("", "He runs for the door"), ("nina", "You are not going anywhere tonight"), ("hero", "Oh no")]
ws, ls = [], []
t = 0.0
for who, say in L:
    a = len(ws)
    for w in say.split(): ws.append({"w": w, "t0": round(t, 3), "t1": round(t + 0.27, 3)}); t += 0.3
    ls.append({"first": a, "last": len(ws) - 1, "who": who}); t += 0.1
clock = {"words": ws, "lines": ls}
p = lambda person, spot, action="idle", face="calm", faces=None, to=None, target=None, holds=None: {"person": person, "spot": spot, "to_spot": to, "action": action, "target": target, "faces": faces, "face": face, "holds": holds}
r = lambda line, view, on, size, who, move="still", kind="scene", insert=None, beats=(), things=(): {"line": line, "word": 0, "kind": kind, "place": "kitchen", "light": "evening", "camera": {"view": view, "on": on, "size": size, "move": move}, "who": who, "things": list(things), "insert": insert, "beats": list(beats), "wants": "", "sound": ""}
rows = [r(0, "front", "hero", "whole", [p("hero", "back", "hold", "sly", "you", holds="note")], beats=[{"at": 0.6, "who": 0, "face": "surprised"}]),
        r(1, "left", "hero", "face", [p("hero", "back", "talk", "sly", "you")]),
        r(2, "front", "all", "whole", [p("hero", "back", "idle", "scared", "nina"), p("nina", "left", "walk", "angry", "hero", to="front")]),
        r(3, "right", "nina", "waist", [p("nina", "front", "talk", "angry", "hero"), p("hero", "back", "listen", "scared", "nina")]),
        r(4, "left", "hero", "waist", [p("hero", "back", "shrug", "happy", "nina"), p("nina", "front", "listen", "angry", "hero")], beats=[{"at": 0.7, "who": 0, "face": "scared", "faces": "you"}]),
        r(5, "front", "", "thing", [], kind="insert", insert={"what": "number", "text": "11 minutes"}),
        r(6, "front", "nina", "eyes", [p("nina", "front", "talk", "angry", "you")]),
        r(7, "right", "hero", "whole", [p("hero", "back", "sneak", "scared", None, to="back_left")], move="follow"),
        r(8, "left", "all", "waist", [p("nina", "left", "point", "sly", "hero", target="hero"), p("hero", "back_left", "panic", "scared", "nina")]),
        r(9, "front", "hero", "face", [p("hero", "back_left", "idle", "scared", "you")], move="push_in", beats=[{"at": 0.5, "who": 0, "face": "sad"}])]
notes = []; t = time.time(); CG.film(rows, {}, clock, sys.argv[1], notes=notes); print("drew", round(time.time() - t), "s", CG.LAST["drawn"], notes)
t = time.time(); CG.film(rows, {}, clock, sys.argv[1]); print("again drew", round(time.time() - t), "s", CG.LAST["drawn"], CG.LAST["kept"])
