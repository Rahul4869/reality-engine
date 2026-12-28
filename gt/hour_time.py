import os, sys, time, subprocess, shutil
sys.path.insert(0, os.getcwd()); os.environ["WI_FAKE"] = "1"
from whatifs import hourfilm as H, comicshots as CS
wd = "hourwd"; os.makedirs(wd, exist_ok=True); os.makedirs("out", exist_ok=True); T0 = time.time()
say = lambda *a: print(round(time.time() - T0), "s", *a, flush=True)
src = "out/places.mp4"; long_ = os.path.join(wd, "src.mp4")
pic = os.path.join(wd, "pic.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "60", "-i", src, "-t", "540", *CS._code(H.FPS), pic], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", pic, "-f", "lavfi", "-i", "anoisesrc=r=48000:a=0.2:c=pink", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", "540", long_], check=True)
say("one source film of 540 s ready", os.path.getsize(long_) >> 20, "MB"); T1 = time.time()
black = H._black(wd); seq = []; n = 540 * H.FPS
for k in range(7):
    v, a = os.path.join(wd, f"f{k}.mp4"), os.path.join(wd, f"f{k}.wav"); t = time.time(); H._picture_piece(long_, v, n); p = time.time(); H._sound_piece(long_, a, n)
    seq += [black] if k else []; seq.append({"video": v, "sound": a, "frames": n}); say("film", k, "picture", round(p - t), "s sound", round(time.time() - p), "s disk free", shutil.disk_usage(".").free >> 30, "GB")
t = time.time(); H.join(seq, "out_hour.mp4"); say("joined in", round(time.time() - t), "s", os.path.getsize("out_hour.mp4") >> 20, "MB", H._probe("out_hour.mp4"), "s long")
v = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", "out_hour.mp4"], capture_output=True, text=True).stdout or 0); a = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0", "out_hour.mp4"], capture_output=True, text=True).stdout or 0)
say("ALL", round((time.time() - T1) / 60, 1), "minutes for the hour; picture", v, "sound", a, "cores", os.cpu_count())
