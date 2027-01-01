"""render.py: python render.py strip OUT.jpg t0 t1 step [cols] | video OUT.mp4 t0 t1 [part/parts]  (SHOTS folder in $STORY)"""
import sys, os, time, subprocess as sp; sys.path[:0] = [os.environ.get("STORY", "private/"), os.path.dirname(os.path.abspath(__file__))]
import numpy as np, cv2; import story as shots; from puppet import Stage; from clock import span
W, H = [int(v) for v in os.environ.get("SIZE", "1920x1080").split("x")]; OW, OH = [int(v) for v in os.environ.get("OUT", "1280x720").split("x")]; ST = Stage(W, H)
def frame(t):
    for a, b, f in shots.SHOTS:
        if a <= t < b: td = max(a, shots.D(t)); f(ST, t, td, int(round(td * 12))); return ST.out(OW, OH)
    return np.zeros((OH, OW, 3), np.uint8)
if __name__ == "__main__":
    k, out, a, b = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
    if k == "strip":
        ts = np.arange(a, b - 1e-9, float(sys.argv[5])); c = int(sys.argv[6]) if len(sys.argv) > 6 else 5; w = int(os.environ.get("TW", "384")); F = []
        for t in ts: t0 = time.time(); q = cv2.resize(frame(t + 1e-4), (w, w * 9 // 16), interpolation=cv2.INTER_AREA); cv2.putText(q, f"{t:.2f}", (5, 16), 0, .5, (0, 255, 255), 1, cv2.LINE_AA); F.append(q); print(round(t, 2), round(time.time() - t0, 2), "s", flush=True)
        while len(F) % c: F.append(F[0] * 0)
        cv2.imwrite(out, np.vstack([np.hstack(F[i:i + c]) for i in range(0, len(F), c)]), [1, 88])
    else:
        n0, n1 = span(a, b); T = time.time(); p = sp.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OW}x{OH}", "-r", "24", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:v", "libx264", "-crf", "13", "-preset", "medium", "-pix_fmt", "yuv420p", out], stdin=sp.PIPE)
        for i in range(n0, n1):
            q = frame(i / 24 + 1e-4); p.stdin.write(q.tobytes())
            if i % 5 == 0 and hasattr(shots, "REF"): import beauty; print("beauty", round(i / 24, 3), *["%s %.3f" % v for v in beauty.against(ST, q, shots.REF, i / 24).items()], flush=True)
        p.stdin.close(); p.wait(); print("frames", n1 - n0, "seconds", round(time.time() - T))
