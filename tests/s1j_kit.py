"""Helpers for the film judge's tests: tiny vertical films made by ffmpeg (no network, no key)."""
import os, subprocess

def make_film(path, seconds=60.0, shot=1.6, fade=False, dark=False, size="180x320"):
    """A film of `seconds`, one new bright colour every `shot` seconds (so a cut every `shot`), with silence as its sound."""
    cols = ["0xF0E060", "0x2040A0", "0xE0F0F0", "0x802020", "0xF0A0A0", "0x104010"] if not dark else ["0x101010", "0x202020", "0x080808"]
    n, parts, t = int(seconds / shot + 0.999), [], 0.0
    for i in range(n):
        d = min(shot, seconds - t)
        if d <= 0: break
        parts.append(f"color=c={cols[i % len(cols)]}:s={size}:r=15:d={d:.3f}"); t += d
    inputs = []
    for p in parts: inputs += ["-f", "lavfi", "-i", p]
    inputs += ["-f", "lavfi", "-i", f"anullsrc=r=22050:cl=mono:d={seconds}"]
    k = len(parts); chain = "".join(f"[{i}:v]" for i in range(k)) + f"concat=n={k}:v=1:a=0[v]"
    if fade: chain += f";[v]fade=t=out:st={seconds - 1.0:.2f}:d=1.0[v]"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", chain, "-map", "[v]", "-map", f"{k}:a", "-t", f"{seconds}", "-pix_fmt", "yuv420p", "-shortest", str(path)],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-300:]
    return str(path)

def make_clip(path, parts, rate=30, size="180x320"):
    """A clip of plain colours, no sound: parts = [(colour, seconds), ...] (JOB 35 P4: a film whose last shot is brighter than its usual)."""
    ins = []
    for c, d in parts: ins += ["-f", "lavfi", "-i", f"color=c={c}:s={size}:r={rate}:d={d:.3f}"]
    k = len(parts); chain = "".join(f"[{i}:v]" for i in range(k)) + f"concat=n={k}:v=1:a=0[v]"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", chain, "-map", "[v]", "-pix_fmt", "yuv420p", str(path)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-300:]
    return str(path)

def frame_mean(path, t, w=None):
    """Mean grey (0-255) of the picture at second t."""
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t}", "-i", str(path), "-frames:v", "1", "-vf", "scale=32:56,format=gray", "-f", "rawvideo", "-"], capture_output=True, timeout=60)
    b = r.stdout; return sum(b) / max(1, len(b))

def words(n): return " ".join(["word"] * n)

GOOD = {"length_s": 60.0, "median_shot_s": 1.6, "longest_shot_s": 4.0, "third_rate_per_10s": [6.0, 6.2, 6.1], "first_change_s": 1.5, "last_shot_s": 2.0,
        "frame0_light": 120.0, "fade": False, "words_per_s": 2.9}      # a FIXTURE inside every gate - the tops' real recorded numbers are the desk's to put in whatifs/data/judge_set.json
