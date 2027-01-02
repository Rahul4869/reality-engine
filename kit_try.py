import json, os, subprocess, time
import numpy as np, soundfile as sf
from whatifs import kit3d as KT, comicstage as CG, filefix as FIX, stagejob as SJ
P = json.loads('{"place": "ice_street", "groups": {"three": ["bo", "carl", "dag"]}, "things": {"gun2": {"is": "rifle", "of": "gunner"}}, "shots": [{"from": "+0", "who": {"tom": {"at": "ice_far", "do": [["run", "-0.4", "ice_near"]]}}, "cam": {"move": "track", "on": "tom", "size": "full", "side": "left"}}, {"from": "three", "who": {"tom": {"do": [["fall_shot", "+0.2", "gunner"]]}}, "cam": {"move": "track", "on": "tom", "size": "full", "side": "left"}}, {"from": "six", "who": {"tom": {}}, "cam": {"move": "push", "on": "tom", "size": ["waist", "bust"], "high": "high"}}, {"from": "eight", "who": {"bo": {"at": "wall2", "face": "fear", "look": "dag"}, "carl": {"at": "wall3", "do": [["call", "+0.5"]]}, "dag": {"at": "wall4", "look": "bo"}}, "cam": {"on": "three", "size": "full", "side": "front_right"}}, {"from": "ten", "who": {"emil": {"at": "yard_back", "as": "stand", "look": [["camera", "+0.3"]], "face": "strain"}}, "cam": {"on": "emil", "size": "full"}}, {"from": "twelve", "who": {"gunner": {"at": "window", "do": [["fire", "+0.5", "tom"]]}}, "cam": {"move": "push", "on": "gunner", "size": ["waist", "bust"], "side": "front_left"}}]}')
W = [{"w": w, "t0": t, "t1": round(t + .4, 3)} for t, w in json.loads('[[0.2, "one"], [0.8, "two"], [1.4, "three"], [1.9999999999999998, "four"], [2.6, "five"], [3.2, "six"], [3.8, "seven"], [4.4, "eight"], [5.0, "nine"], [5.6, "ten"], [6.2, "eleven"], [6.8, "twelve"], [7.3999999999999995, "thirteen"], [8.0, "fourteen"], [8.6, "fifteen"], [9.2, "sixteen"]]')]
v = {"clock": {"words": W, "lines": [{"first": 0, "last": len(W) - 1}]}, "seconds": 9.9, "units": [{"t0": W[0]["t0"], "t1": W[-1]["t1"], "line": 0}]}; s = {"kit3d": P, "drawer": "kit3d"}; os.makedirs("out", exist_ok=True); os.makedirs("w", exist_ok=True)
print("CHECK", KT.check(P, KT.words_of(v), 9.9)); print("PIECES", [(q["from"], q["to"]) for q in KT.pieces(s, v)])
t = time.time(); got = KT._walked(s, v); print("WALK", round(time.time() - t, 1), json.dumps(got)[:900])
n = int(9.9 * 48000); voice = np.zeros(n); tt = np.arange(n) / 48000
for w in W: voice[int(w["t0"] * 48000):int(w["t1"] * 48000)] = .3
voice *= np.sin(2 * np.pi * 180 * tt); sf.write("w/mix.wav", np.stack([voice] * 2, 1).astype("float32"), 48000); sf.write("w/voice.wav", voice.astype("float32"), 48000)
t = time.time(); L = KT.own_sounds("w/mix.wav", s, v, "w/voice.wav"); print("SOUNDS", L[:30], round(time.time() - t, 1))
paper, words, paths = KT.closed(P, v), KT.words_of(v), []
for a, b in ((36, 60), (60, 84)):
    t = time.time(); x = f"w/p{a}.mp4"; got = KT.draw(paper, words, a, b, x); paths.append(x); print("PIECE", a, b, SJ._shape(x), round(time.time() - t, 1), json.dumps(got), flush=True)
open("w/l.txt", "w").write(CG.joined_list(paths)); FIX.join(paths, "out/joined.mp4", "w/l.txt"); print("JOINED", SJ._shape("out/joined.mp4"))
t = time.time(); KT.short(s, v, [(1.3, 1.7, .5), (6.9, 7.3, .4)], "out/short.mp4"); print("SHORT", SJ._shape("out/short.mp4"), round(time.time() - t, 1))
V = ["ffmpeg", "-y", "-loglevel", "error", "-i"]
subprocess.run([*V, "out/joined.mp4", "-vf", "select='eq(n,0)+eq(n,6)+eq(n,12)+eq(n,18)+eq(n,22)+eq(n,23)+eq(n,24)+eq(n,25)+eq(n,47)',scale=640:-1,tile=3x3", "-frames:v", "1", "out/sheet.png"], check=True)
subprocess.run([*V, "out/short.mp4", "-vf", "select='eq(n,0)+eq(n,8)+eq(n,16)+eq(n,24)',scale=270:-1,tile=4x1", "-frames:v", "1", "out/short.png"], check=True)
