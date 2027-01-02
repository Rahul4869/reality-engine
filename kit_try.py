import json, os, subprocess, time
import numpy as np, soundfile as sf
from whatifs import kit3d as KT, comicstage as CG, filefix as FIX, stagejob as SJ
P = json.loads('{"place": "ice_street", "groups": {"three": ["bo", "carl", "dag"]}, "things": {"gun2": {"is": "rifle", "of": "gunner"}}, "shots": [{"from": "+0", "who": {"tom": {"at": "ice_far", "do": [["run", "-0.4", "ice_near"]]}}, "cam": {"move": "track", "on": "tom", "size": "full", "side": "left"}}, {"from": "three", "who": {"tom": {"do": [["fall_shot", "+0.2", "gunner"]]}}, "cam": {"move": "track", "on": "tom", "size": "full", "side": "left"}}, {"from": "six", "who": {"tom": {}}, "cam": {"move": "push", "on": "tom", "size": ["waist", "bust"], "high": "high"}}, {"from": "eight", "who": {"bo": {"at": "wall2", "face": "fear", "look": "dag"}, "carl": {"at": "wall3", "do": [["call", "+0.5"]]}, "dag": {"at": "wall4", "look": "bo"}}, "cam": {"on": "three", "size": "full", "side": "front_right"}}, {"from": "ten", "who": {"emil": {"at": "yard_back", "as": "stand", "look": [["camera", "+0.3"]], "face": "strain"}}, "cam": {"on": "emil", "size": "full"}}, {"from": "twelve", "who": {"gunner": {"at": "window", "do": [["fire", "+0.5", "tom"]]}}, "cam": {"move": "push", "on": "gunner", "size": ["waist", "bust"], "side": "front_left"}}]}')
W = [{"w": w, "t0": t, "t1": round(t + .4, 3)} for t, w in json.loads('[[0.2, "one"], [0.8, "two"], [1.4, "three"], [1.9999999999999998, "four"], [2.6, "five"], [3.2, "six"], [3.8, "seven"], [4.4, "eight"], [5.0, "nine"], [5.6, "ten"], [6.2, "eleven"], [6.8, "twelve"], [7.3999999999999995, "thirteen"], [8.0, "fourteen"], [8.6, "fifteen"], [9.2, "sixteen"]]')]
v = {"clock": {"words": W, "lines": [{"first": 0, "last": len(W) - 1}]}, "seconds": 9.9, "units": [{"t0": W[0]["t0"], "t1": W[-1]["t1"], "line": 0}]}; s = {"kit3d": P, "drawer": "kit3d"}; os.makedirs("out", exist_ok=True); os.makedirs("w", exist_ok=True)
import threading
low, peak = [10 ** 9], {}
def watch():
    while True:
        low[0] = min(low[0], int(subprocess.run("free -m | awk 'NR==2{print $7}'", shell=True, capture_output=True, text=True).stdout or 10 ** 9))
        time.sleep(1)
threading.Thread(target=watch, daemon=True).start()
paper, words = KT.closed(P, v), KT.words_of(v)
for procs in (3, 2):
    low[0] = 10 ** 9; t = time.time(); d = f"w/o{procs}"
    try: got = KT.run_draw(paper, words, d, 36, 96, procs=procs, limit=100)
    except Exception as x: got = str(x)[:400]
    print("PROCS", procs, round(time.time() - t, 1), "least free MB", low[0], json.dumps(got), flush=True)
print(subprocess.run("sudo dmesg | grep -iE 'oom|killed|segfault' | tail -5; nproc; free -m | head -2; df -h /dev/shm | tail -1", shell=True, capture_output=True, text=True).stdout)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-start_number", "36", "-framerate", "30", "-i", "w/o3/f%05d.jpg", "-vf", "select='not(mod(n,7))',scale=480:-1,tile=3x3", "-frames:v", "1", "out/sheet.png"])
