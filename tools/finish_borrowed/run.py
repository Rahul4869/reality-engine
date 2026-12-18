#!/usr/bin/env python3
"""The borrowed finish of job 27: our ffmpeg makes the film, HyperFrames lays its captions over it and gives the camera moves. See docs/CURRENT/SYSTEM.md."""
# python tools/finish_borrowed/run.py --clips DIR --voice VOICE.wav --words WORDS.json --marks MARKS.json --out OUT.mp4
# Prints ONE line ("made OUT.mp4 in N s" or "not made: <why>") and exits 0 or 1. It needs no key and reads no network:
# setup.sh has put everything it uses into one folder OUTSIDE this checkout (FINISH_BORROWED_HOME, else ~/.cache/finish_borrowed),
# because the pipeline's own checks read every file under tools/ and must never meet a borrowed package there. See LICENCE_NOTE.md.
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.abspath(os.environ.get("FINISH_BORROWED_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "finish_borrowed"))
HF = os.path.join(HOME, "node_modules", "hyperframes", "bin", "hyperframes.mjs")
GSAP = os.path.join(HOME, "node_modules", "gsap", "dist", "gsap.min.js")
FONT = os.path.join(HOME, "node_modules", "@fontsource", "montserrat", "files", "montserrat-latin-800-normal.woff2")
PAGE = os.path.join(HERE, "layer", "captions.html")
TRACK = os.path.join(HOME, "camera_track.mjs")                                            # setup.sh's copy: it must stand beside node_modules to find gsap

W, H, FPS = 1080, 1920, 30
MAX_S = 15.0            # the film is never longer than this
MAX_CLIPS = 8
MOVES = ("punch", "shake", "none")
UP = 2                  # the film is enlarged this much before a camera move, so a move lands on half a pixel


class NotMade(Exception):
    pass


def tool_env():
    """The tool's own switches: nothing is sent, nothing is looked up, its files stay in this folder, its own pinned browser is used."""
    env = dict(os.environ)
    for k in ("PUPPETEER_EXECUTABLE_PATH", "CHROME_PATH", "CHROME_BIN", "HYPERFRAMES_BROWSER_PATH"):
        env.pop(k, None)
    own_node = os.path.join(HOME, "node", "bin")                               # set down by setup.sh on a machine whose Node was too old
    if os.path.isdir(own_node):
        env["PATH"] = own_node + os.pathsep + env.get("PATH", "")
    env.update({
        "HYPERFRAMES_NO_TELEMETRY": "1", "HYPERFRAMES_NO_UPDATE_CHECK": "1", "DO_NOT_TRACK": "1",
        "HYPERFRAMES_SKIP_SKILLS": "1", "HYPERFRAMES_NO_AUTO_INSTALL": "1", "CI": "1",
        "HYPERFRAMES_CACHE_DIR": os.path.join(HOME, "cache"),
        "HYPERFRAMES_CONFIG_DIR": os.path.join(HOME, "config"),
    })
    return env


def run(cmd, what, timeout, cwd=None, env=None):
    if env and cmd[0] == "node":
        cmd = [shutil.which("node", path=env.get("PATH")) or "node"] + cmd[1:]
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    except FileNotFoundError:
        raise NotMade(f"{what}: {cmd[0]} is not installed")
    except subprocess.TimeoutExpired:
        raise NotMade(f"{what}: no end after {timeout} s")
    if p.returncode != 0:
        lines = [x.strip() for x in (p.stderr.decode("utf-8", "replace") + "\n" + p.stdout.decode("utf-8", "replace")).splitlines() if x.strip()]
        why = lines[-1] if lines else "exit " + str(p.returncode)
        for i, x in enumerate(lines[:-1]):                                                 # the tool says "Render failed", then the cause, then a hint
            if "failed" in x.lower():
                why = lines[i + 1]                                                        # the last such line wins: warnings come before it
        raise NotMade(f"{what}: {why[:200].encode('ascii', 'replace').decode()}")
    return p.stdout.decode("utf-8", "replace")


def seconds_of(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path], "the voice's length", 60)
    try:
        return float(out.strip())
    except ValueError:
        raise NotMade("the voice's length cannot be read")


def read_inputs(a):
    for k in (HF, GSAP, FONT, TRACK):
        if not os.path.isfile(k):
            raise NotMade("tools/finish_borrowed/setup.sh has not been run on this machine")
    with open(TRACK, "rb") as f1, open(os.path.join(HERE, "camera_track.mjs"), "rb") as f2:
        if f1.read() != f2.read():
            raise NotMade("camera_track.mjs changed since setup.sh ran: run setup.sh again")
    if not os.path.isdir(a.clips):
        raise NotMade("the clips folder is not there")
    clips = sorted(os.path.join(a.clips, f) for f in os.listdir(a.clips) if f.lower().endswith(".mp4"))
    if not 1 <= len(clips) <= MAX_CLIPS:
        raise NotMade(f"{len(clips)} clips in the folder (1 to {MAX_CLIPS} are taken)")
    if not os.path.isfile(a.voice):
        raise NotMade("the voice file is not there")
    try:
        with open(a.words, encoding="utf-8") as f:
            words = json.load(f)
        with open(a.marks, encoding="utf-8") as f:
            marks = json.load(f)
    except (OSError, ValueError) as e:
        raise NotMade(f"the words or the marks cannot be read ({type(e).__name__})")
    secs = min(seconds_of(a.voice), MAX_S)
    if secs < 0.5:
        raise NotMade("the voice is shorter than half a second")
    secs = int(secs * FPS) / FPS                                                         # whole frames
    if not isinstance(words, list) or not isinstance(marks, list):
        raise NotMade("the words and the marks are lists")
    kept = []
    for w in words:
        if not (isinstance(w, (list, tuple)) and len(w) == 3 and isinstance(w[0], str)
                and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in w[1:])):
            raise NotMade("a word is not [word, start_seconds, end_seconds]")
        text = "".join(c for c in w[0] if c.isprintable()).strip()
        start, end = float(w[1]), min(float(w[2]), secs)
        if text and 0 <= start < end:                                                    # a word past the film's end is not shown
            kept.append([text, round(start, 3), round(end, 3)])
    for m in marks:
        if not (isinstance(m, dict) and m.get("move") in MOVES and isinstance(m.get("at"), (int, float)) and not isinstance(m.get("at"), bool)):
            raise NotMade('a mark is not {"at": seconds, "move": "punch" | "shake" | "none"}')
    return clips, kept, marks, secs


def layer(work, words, secs, env):
    """The captions, drawn by HyperFrames on nothing: a film with an alpha channel (ProRes 4444)."""
    proj = os.path.join(work, "layer")
    os.makedirs(proj)
    shutil.copyfile(GSAP, os.path.join(proj, "gsap.min.js"))
    shutil.copyfile(FONT, os.path.join(proj, "montserrat-800.woff2"))
    with open(PAGE, encoding="utf-8") as f:
        page = f.read()
    safe = json.dumps(words, ensure_ascii=True).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    page = page.replace("__WORDS__", safe).replace("__SECONDS__", f"{secs:.4f}")
    with open(os.path.join(proj, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page)
    out = os.path.join(work, "layer.mov")
    run(["node", HF, "render", proj, "--format", "mov", "--fps", str(FPS), "--workers", "1", "--quiet", "--output", out],
        "the caption layer", 900, cwd=proj, env=env)
    if not os.path.isfile(out) or os.path.getsize(out) < 1000:
        raise NotMade("the caption layer: no file came out")
    return out


def moves(marks_path, secs, env):
    """Per frame [scale, x, y] from the tool's own punch-in and sting; None when no frame moves."""
    out = run(["node", TRACK, marks_path, f"{secs:.4f}"], "the camera moves", 120, cwd=HOME, env=env)
    frames = json.loads(out)["frames"]
    return frames if any(f != [1, 0, 0] for f in frames) else None


def table(frames, value, rest):
    """An ffmpeg expression that is `rest` on a still frame and the frame's own value where the camera moves (`on` counts frames from 0)."""
    terms = [f"eq(on,{i})*({value(f) - rest:.4f})" for i, f in enumerate(frames) if abs(value(f) - rest) > 1e-4]
    return f"{rest}" + "".join("+" + t for t in terms)


def film(clips, voice, cap, frames, secs, out):
    """Our own ffmpeg render: the clips in name order cut to the voice, the camera moves, the captions on top, the voice as the only sound."""
    cmd = ["ffmpeg", "-v", "error", "-y", "-nostdin"]
    for c in clips:
        cmd += ["-i", c]
    n = len(clips)
    cmd += ["-i", cap, "-i", voice]
    g = [f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS},format=yuv420p[c{i}]" for i in range(n)]
    g.append("".join(f"[c{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,tpad=stop_mode=clone:stop_duration={MAX_S},trim=duration={secs:.4f},setpts=PTS-STARTPTS[film]")
    if frames:
        # what the frame shows is the film enlarged by `scale` about its middle and pushed by (x, y): zoompan takes the window to show
        z = table(frames, lambda f: f[0], 1)
        x = table(frames, lambda f: UP * (W / 2 - f[1] / f[0] - W / (2 * f[0])), 0)
        y = table(frames, lambda f: UP * (H / 2 - f[2] / f[0] - H / (2 * f[0])), 0)
        g.append(f"[film]format=yuv444p,scale={W * UP}:{H * UP}:flags=bicubic,zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={FPS}[cam]")
    else:
        g.append("[film]null[cam]")
    g.append(f"[cam][{n}:v]overlay=0:0:format=auto,format=yuv420p[v]")
    g.append(f"[{n + 1}:a]atrim=duration={secs:.4f},asetpts=PTS-STARTPTS,aresample=48000[a]")
    cmd += ["-filter_complex", ";".join(g), "-map", "[v]", "-map", "[a]", "-t", f"{secs:.4f}", "-r", str(FPS),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-map_metadata", "-1", "-movflags", "+faststart", out]
    run(cmd, "the film", 900)


def main():
    ap = argparse.ArgumentParser(description="The borrowed finish: clips + voice + word timings + marks -> one upright film.")
    for k in ("clips", "voice", "words", "marks", "out"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args()
    t0 = time.time()
    work = tempfile.mkdtemp(prefix="finish_borrowed_")
    try:
        clips, words, marks, secs = read_inputs(a)
        env = tool_env()
        marks_path = os.path.join(work, "marks.json")
        with open(marks_path, "w", encoding="utf-8") as f:
            json.dump(marks, f)
        frames = moves(marks_path, secs, env)
        cap = layer(work, words, secs, env)
        tmp = os.path.join(work, "out.mp4")
        film(clips, a.voice, cap, frames, secs, tmp)
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        shutil.move(tmp, a.out)
    except NotMade as e:
        print(f"not made: {e}")
        return 1
    except Exception as e:                                                                # never a traceback in place of the one line
        print(f"not made: {type(e).__name__}: {str(e)[:160]}")
        return 1
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"made {a.out} in {time.time() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
