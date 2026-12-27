"""THE STAGE ON MODAL'S ORDINARY PROCESSORS, the machine's side: a scene's paper goes over, its film comes back; it counts its own money and stands alone beside cloud_motion.py. See docs/CURRENT/SYSTEM.md."""
import time
T0 = time.time()                    # on the machine: the moment our code starts there
import json, os, subprocess, sys, tempfile
if __package__: modal = None; from . import cloud_motion as CM      # inside the pipeline: only this file's sums are read
else: import modal, cloud_motion as CM                              # in the client's folder and on the machine: the files lie side by side

# ---- the money and the time. One machine = 4 of their cores (8 threads: twice a free machine of GitHub's) and up to 16 GiB, no card; its LIMITS are counted, so the count is high, never low
CORES, GIBS, MACHINES = 4, 16, 20     # the most containers at once: 8 at 25 pictures a second, 20 at 60 (machines() below)
RATE = CORES * CM.CORE + GIBS * CM.GIB
FRAME_S = 0.32                      # MEASURED 26 Dec 2026 on one machine of GitHub's (434 frames of 1920 x 1080 in 137 s). NOT MEASURED on theirs before the free month of January: every sum is asked twice over
START_S = 40                        # a machine's start and its browsers
LIMIT_S, USD_MOST = 2700, 2.0       # the longest an order may take, and the most one may cost
HERE = os.path.dirname(os.path.abspath(__file__)); STAGE = "/stage" if os.path.isdir("/stage") else os.path.join(HERE, "stage")


def measured_values():
    """The measured seconds a picture of the last closed orders, from cell STAGE_FRAME_S (at home only; the copy on the machine knows no Sheet)."""
    if not __package__: return []
    try:
        from whatifs.core import S
        out = []
        for x in str(S("STAGE_FRAME_S") or "").split(","):
            try: out.append(float(x))
            except ValueError: pass
        return out
    except Exception: return []
def measured_frame_s():
    """The middle of the last five measured figures, clamped 0.05 to 1.0; None = none measured yet and the shipped estimate stands."""
    vals = sorted(measured_values()[-5:])
    if not vals: return None
    n = len(vals); mid = vals[n // 2] if n % 2 else (vals[n // 2 - 1] + vals[n // 2]) / 2
    return min(1.0, max(0.05, mid))
def frame_s():
    """Seconds one picture takes on their processors: the measured middle figure once orders have measured it, else FRAME_S."""
    got = measured_frame_s(); return FRAME_S if got is None else got
def order_frame_s(scenes, frames):
    """Seconds a picture of one closed order, from the report the machines brought home: each scene's reported seconds ("s") over its pictures. None = no scene came home whole."""
    tot_s = tot_f = 0.0
    for k, v in (scenes or {}).items():
        n = (frames or {}).get(int(k)) if str(k).lstrip("-").isdigit() else None
        s = (v or {}).get("s") if isinstance(v, dict) else None
        if n and not (v or {}).get("fault") and isinstance(s, (int, float)) and s > 0: tot_s += float(s); tot_f += float(n)
    return min(1.0, max(0.05, tot_s / tot_f)) if tot_f else None


def machines(jobs):
    """How many of the processors an order spreads over, by its pictures' rate: 8 at 25 a second, 20 at 60 (and never more than the jobs)."""
    if not jobs: return 1
    out = max(((j.get("paper") or {}).get("out_fps") or (j.get("paper") or {}).get("fps") or 25) for j in jobs)
    return max(1, min(-(-8 * int(out) // 25), len(jobs)))
def order_s(jobs):
    """How long an order takes: the scenes side by side, or the longest one alone."""
    t = [START_S + j["frames"] * frame_s() for j in jobs]; return max(max(t), 1.3 * sum(t) / machines(jobs))
def film_usd(jobs): return order_s(jobs) * machines(jobs) * RATE


# ------------------------------------------------------------------ on the machine
def _frames(p, sheet, out, gl):
    """'' = every frame of the paper lies in the folder out; else why not (draw.mjs's own last line)."""
    left = max(30, int(p["until"] - time.time()))
    try: r = subprocess.run(["node", os.path.join(STAGE, "draw.mjs"), f"paper={sheet}", f"out={out}", "from=0", f"to={p['frames']}", f"procs={CORES}", f"limit={left}", f"gl={gl}"], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=left + 60, env=dict(os.environ, STAGE_FONT=os.path.join(STAGE, "Anton-Regular.ttf"), STAGE_PAINTED=os.path.join(STAGE, "painted")))
    except subprocess.TimeoutExpired: return "late"
    try: got = json.loads([x for x in r.stdout.splitlines() if x.strip()][-1]); return f"{got['missing']} missing, {got['black']} black: {got.get('why') or ''}"[:200] if got["missing"] or got["black"] else ""
    except (IndexError, KeyError, TypeError, ValueError): return "no report"

def scene(p):
    """One scene as its own film. p = {i, paper, frames, code (ffmpeg's words after the pictures), allow, until}. The quick engine first, then the slow one."""
    t = time.time(); CM.watch(p, RATE, T0, START_S)
    with tempfile.TemporaryDirectory() as d:
        sheet, film = os.path.join(d, "paper.json"), os.path.join(d, "s.mp4")
        with open(sheet, "w", encoding="utf-8", newline="\n") as f: json.dump(p["paper"], f)
        for gl in ("vk", "swift"):
            out = os.path.join(d, gl); bad = _frames(p, sheet, out, gl)
            if not bad or time.time() > p["until"]: break
        if not bad: bad = "" if not subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{p['paper'].get('out_fps', p['paper']['fps']):g}", "-i", os.path.join(out, "f%05d.jpg"), *p["code"], film], capture_output=True).returncode else "not coded"
        if bad: return {"i": p["i"], "fault": bad, "mp4": b"", "notes": {}, "s": round(time.time() - t, 1), "gl": gl}
        try:
            with open(os.path.join(out, "notes.json"), encoding="utf-8") as f: notes = json.load(f)
        except (OSError, ValueError): notes = {}
        with open(film, "rb") as f: return {"i": p["i"], "fault": "", "mp4": f.read(), "notes": notes, "s": round(time.time() - t, 1), "gl": gl}


if modal:
    app = modal.App("free-stage")
    _draws = (modal.Image.debian_slim(python_version="3.12").apt_install("nodejs", "npm", "ffmpeg", "mesa-vulkan-drivers", "curl", "ca-certificates")
              .run_commands("curl -sfL --retry 4 -o /tmp/chrome.deb https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb && apt-get install -y /tmp/chrome.deb")      # the browser GitHub's machines have
              .add_local_dir(os.path.join(HERE, "stage"), "/stage", copy=True).run_commands("cd /stage && npm ci --ignore-scripts --no-audit --no-fund")
              .add_local_python_source("cloud_motion"))

    @app.function(image=_draws, cpu=(CORES, CORES), memory=(GIBS * 512, GIBS * 1024), timeout=LIMIT_S, max_containers=MACHINES, min_containers=0, scaledown_window=2, startup_timeout=600)
    def scene_it(p): return scene(p)


# ------------------------------------------------------------------ at home
class Scenes(CM.Run):
    """An order of scenes seen from home (cloud_motion.Run): each film is written down as it comes, c<scene>.mp4, whole or not at all. THE COUNT: every machine of the order from the asking to the end of the last, whether it draws or not."""
    boot, told = START_S, ("jobs", "allow")
    @property
    def rate(self): return RATE * machines(self.p["jobs"])
    def app(self): return app
    def lacks(self): return []
    def need(self): return order_s(self.p["jobs"])
    def ask_it(self, told):
        for x in scene_it.map([dict(j, allow=told["allow"], until=told["until"]) for j in told["jobs"]], order_outputs=False, return_exceptions=True):
            if isinstance(x, KeyboardInterrupt): raise x
            if isinstance(x, BaseException):
                if type(x).__name__ in CM.CODES and CM.CODES[type(x).__name__] in ("refused", "credit"): raise x
                self.r["err"] = type(x).__name__[:40]; continue
            yield x
        yield {"end": ""}
    def keep(self, x):
        self.r.setdefault("scenes", {})[str(x["i"])] = {k: x[k] for k in ("fault", "s", "gl", "notes")}
        if not x["mp4"]: return
        p = os.path.join(self.out, f"c{x['i']}.mp4")
        with open(p + ".new", "wb") as f: f.write(x["mp4"])
        os.replace(p + ".new", p)


if __name__ == "__main__": Scenes(sys.argv[1]).go()
