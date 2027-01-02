import json, os, subprocess, sys, time
from whatifs import kit3d as KT, comicstage as CG, filefix as FIX, stagejob as SJ
from PIL import Image
KT.PIECE_S = 1.5; s = {"kit3d": {"scene": "ice"}, "drawer": "kit3d"}; v = {"clock": {"words": [], "lines": []}, "seconds": 3.0}; os.makedirs("out", exist_ok=True); os.makedirs("w", exist_ok=True)
segs = KT.pieces(s, v); print(segs); paths = []
for q in segs:
    t = time.time(); x = os.path.join("w", q["name"]); got = KT.draw(s["kit3d"], [], q["from"], q["to"], x); paths.append(x); print("PIECE", q["name"], SJ._shape(x), q["frames"], round(time.time() - t, 1), json.dumps(got), flush=True)
lst = "w/l.txt"; open(lst, "w").write(CG.joined_list(paths)); FIX.join(paths, "out/joined.mp4", lst); print("JOINED", SJ._shape("out/joined.mp4"), KT.SIZE)
t = time.time(); KT.short(s, v, [(2.0, 2.5, 0.8)], "out/short.mp4"); print("SHORT", SJ._shape("out/short.mp4"), round(time.time() - t, 1))
for n in ("joined", "short"): subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=codec_name,pix_fmt,width,height,r_frame_rate,color_space,color_range,nb_frames", "-of", "json", f"out/{n}.mp4"])
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "out/joined.mp4", "-vf", "select='eq(n,0)+eq(n,15)+eq(n,30)+eq(n,43)+eq(n,44)+eq(n,45)+eq(n,46)+eq(n,60)+eq(n,89)',scale=640:-1,tile=3x3", "-frames:v", "1", "out/sheet.png"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "out/short.mp4", "-vf", "select='eq(n,0)+eq(n,8)+eq(n,14)+eq(n,23)',scale=270:-1,tile=4x1", "-frames:v", "1", "out/short.png"], check=True)
