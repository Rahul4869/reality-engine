"""Can this machine draw the flat 2D sample in time (LONG_RULING 1.1, 1.2): `look` says whether skia-python imports as the machine is; no word draws it twice. See docs/CURRENT/SYSTEM.md."""
import os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
BAR_S, STOP_S = 120.0, 200.0          # typed before any number was read: 120 s for 20 s of film = an hour for a ten-minute one; over 200 s no flat film is started


def verdict(all_s, two_s):
    """(word, what it means): the wall time with every core and with two (a private repository's machine)."""
    if all_s > STOP_S or two_s > STOP_S: return "stop", "no flat film is started until it is drawn cheaper"
    if all_s > BAR_S: return "slim", "the still layers are kept, 24 pictures a second, and it is measured again"
    return "go", "under the bar"


def report(n):
    word, why = verdict(n["wall_all"], n["wall_two"])
    return (f"FLAT PROBE | cores {n['cores']} | skia {n['skia']} | {n['frames']} frames, {n['s_frame']:.3f} s a frame of one process | wall {n['wall_all']:.1f} s on every core, "
            f"{n['wall_two']:.1f} s on 2 | {n['mb']:.1f} MB | bar {BAR_S:.0f} s: {word} ({why})")


def look():
    p = subprocess.run([sys.executable, "-c", "import skia; print(skia.__version__)"], capture_output=True, text=True)
    print("skia imports: " + (f"yes, {p.stdout.strip()}" if p.returncode == 0 else f"NO - {(p.stderr.strip().splitlines() or ['no reason given'])[-1]}"))


def main(out):
    sys.path.insert(0, HERE); import skia, sun_at_noon as SUN
    cores = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count(); os.makedirs(out, exist_ok=True)
    t = 0.0
    for k, (_, d) in enumerate(SUN.SHOTS):          # one process alone: what each shot's picture costs without the encoder
        i = round((t + d * 0.6) * SUN.FPS); SUN.frame(i - 1); t0 = time.time(); [SUN.frame(i + j) for j in range(4)]; print(f"shot {k + 1}: {(time.time() - t0) / 4:.3f} s a frame, drawn alone"); t += d
    wall, s_frame, mb = SUN.main(cores, os.path.join(out, "sun_at_noon_20s.mp4"))
    two, _, _ = SUN.main(2, os.path.join(out, "two.mp4")); os.remove(os.path.join(out, "two.mp4"))
    line = report({"cores": cores, "skia": skia.__version__, "s_frame": s_frame, "wall_all": wall, "wall_two": two, "mb": mb, "frames": SUN.NF}); print(line)
    if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(line + "\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["look"]: look()
    else: main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out"))
