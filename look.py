import sys, subprocess, resource, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "."); from whatifs import storypics as SP
size, fps, secs = sys.argv[1], sys.argv[2], sys.argv[3]
fs = []
for i in range(6):
    p = f"/tmp/c{i}.mp4"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=s={size}:d={secs}:r={fps}", "-pix_fmt", "yuv420p", p], check=True); fs.append(p)
base = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024; t = time.time()
with ThreadPoolExecutor(6) as ex: got = list(ex.map(SP.frames, fs))
print(f"LOOK {sys.argv[4]} {size} {fps} fps {secs} s: six clips at once, {len(got[0])} pictures each, before {base:.0f} MB, peak {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MB, {time.time() - t:.1f} s")
