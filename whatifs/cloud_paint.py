"""PAINTED SEGMENTS ON MODAL'S ORDINARY PROCESSORS, the machine's side: a segment's plan and pictures go over, its film comes back; it counts its own money and stands alone beside cloud_stage.py. See docs/CURRENT/SYSTEM.md."""
import time
T0 = time.time()                    # on the machine: the moment our code starts there
import json, os, subprocess, sys, tempfile
if __package__: modal = None; from . import cloud_motion as CM      # inside the pipeline: only this file's sums are read
else: import modal, cloud_motion as CM                              # in the client's folder and on the machine: the files lie side by side

# ---- the money and the time. One machine = 4 of their cores (8 threads: twice a free machine of GitHub's) and up to 16 GiB, no card; its LIMITS are counted, so the count is high, never low (cloud_stage's own figures)
CORES, GIBS, MACHINES = 4, 16, 20
RATE = CORES * CM.CORE + GIBS * CM.GIB
SHIPPED = 0.15                      # seconds one painted picture takes, as shipped (cell PAINT_FRAME_S carries the same figure at home; the machine copy knows no Sheet)
START_S = 40                        # a machine's start
LIMIT_S, USD_MOST = 2700, 2.0       # the longest an order may take, and the most one may cost (cloud_stage's own)
HERE = os.path.dirname(os.path.abspath(__file__))
PAINT_MODULES = ("paintlive", "paintseat", "paintband", "paintmove", "poses", "paintshot", "skyfx", "skyfx2", "skyfx3", "skyfx4", "skyfx5", "finish", "truecolour", "wordplace", "facewhole")     # the drawing laid beside this file for the machine (stagejob._cloud_paint)


def frame_s():
    """Seconds one painted picture takes on their processors: the cell PAINT_FRAME_S at home (clamped sane), else the shipped figure."""
    if not __package__: return SHIPPED
    try:
        from whatifs.core import S
        v = float(S("PAINT_FRAME_S", float))
    except Exception:
        return SHIPPED
    return min(2.0, max(0.01, v)) if v > 0 else SHIPPED


def machines(jobs):
    """How many of the processors an order spreads over, by its pictures' rate: 8 at 25 a second, 20 at 60 (and never more than the jobs), as cloud_stage.machines."""
    if not jobs: return 1
    out = max((j.get("fps") or 25) for j in jobs)
    return max(1, min(-(-8 * int(out) // 25), len(jobs)))


def order_s(jobs):
    """How long an order takes: the segments side by side, or the longest one alone."""
    t = [START_S + j["frames"] * (frame_s() + (float(j.get("finish") or 0) / CORES)) for j in jobs]; return max(max(t), 1.3 * sum(t) / machines(jobs))


def film_usd(jobs): return order_s(jobs) * machines(jobs) * RATE


# ------------------------------------------------------------------ on the machine
def _set_mouth(layers, factor):
    """One frame's mouth opening on the layers: the same walk paintfilm._apply_mouth does with the voice's level (the factors are counted at home from the same voice)."""
    for layer in (x for y in layers or () for x in (y if isinstance(y, list) else [y])):
        subs = [layer] + [q.get("layer") for q in getattr(layer, "P", []) or () if isinstance(q, dict)]
        for one in subs:
            for g in getattr(one, "F", []) or []:
                f = g.get("f") if isinstance(g, dict) else None
                if isinstance(f, dict) and f.get("_mouth"):
                    base = f.get("_base_d") or f.get("d") or [0, 0]
                    f["d"] = [round(float(base[0]) * factor, 6), round(float(base[1]) * factor, 6)]; f["when"] = {}


def paint_segment(p):
    """One segment as its own film, its pictures laid from p["pics"] (base64), its frames piped to ffmpeg. p = {i, plan, seg, frames, fps, code, pics, mouth, allow, until}."""
    import base64, shutil
    t = time.time(); CM.watch(p, RATE, T0, START_S); d = tempfile.mkdtemp(prefix="paint_"); proc = None
    try:
        for rel, b64 in (p.get("pics") or {}).items():
            dest = os.path.join(d, rel); os.makedirs(os.path.dirname(dest) or d, exist_ok=True)
            with open(dest, "wb") as f: f.write(base64.b64decode(b64))
        from whatifs import paintlive as PL
        plan, seg = p["plan"], p["seg"]; fps = int(p.get("fps") or seg.get("fps") or plan.get("fps") or 30)
        layers = PL.stage({**plan, "w": int(plan.get("w") or 1920), "h": int(plan.get("h") or 1080)}, d)      # the stage of a single picture (see paintfilm._draw_segment)
        from whatifs import facewhole as FW, wordplace as WP
        FW.settle(plan, layers)
        WP.settle(plan, lambda n: PL.draw(plan, layers, n))
        factors = p.get("mouth") or []; base = int(seg.get("from", 0)) - int(seg.get("shot_from", 0)); w, h = int(plan.get("w") or 1920), int(plan.get("h") or 1080); film, cube = os.path.join(d, "s.mp4"), ""; bare = fault = ""
        from whatifs import truecolour as TC
        if p.get("finish"):
            from whatifs import finish as FIN
            cube = FIN.scene(plan, lambda n: PL.draw(plan, layers, n), max(base + int(p["frames"]), int(round(float(plan.get("secs") or 0) * fps))), d, os.path.join(d, "s.cube"))
            if not cube and FIN.scene.why: bare = f"without its finish ({FIN.scene.why})"
        for lost, code in ([("", FIN.words(p["code"], cube, w, h))] if cube else []) + [("without its finish", p["code"]), (TC.NO_COLOURS, TC.plain(p["code"]))]:      # with its finish; where that fails, without it, and it is said at home
            if lost == TC.NO_COLOURS and not TC.cannot(fault): raise RuntimeError(fault)
            if lost and (cube or lost == TC.NO_COLOURS): bare = "; ".join(x for x in (bare, f"{lost} ({fault[-120:]})") if x)
            errf = tempfile.TemporaryFile()
            proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{fps:g}", "-i", "pipe:0", *code, film], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errf)
            try:
                for n in range(int(p["frames"])):
                    if n < len(factors): _set_mouth(layers, factors[n])
                    proc.stdin.write(PL.draw(plan, layers, base + n))
                proc.stdin.close()
            except OSError: pass
            proc.wait()
            if not proc.returncode: break
            errf.seek(0); fault = errf.read().decode("utf-8", "replace").strip()[-300:]
        else: raise RuntimeError(fault)
        errf.close()
        with open(film, "rb") as f: return {"i": p["i"], "fault": "", "bare": bare, "mp4": f.read(), "s": round(time.time() - t, 1)}
    except Exception as e:
        return {"i": p["i"], "fault": type(e).__name__[:40], "mp4": b"", "s": round(time.time() - t, 1)}
    finally:
        if proc is not None and proc.poll() is None: proc.kill()
        shutil.rmtree(d, ignore_errors=True)


if modal:
    app = modal.App("free-paint")
    _draws = (modal.Image.debian_slim(python_version="3.12").apt_install("ffmpeg")
              .pip_install("opencv-python-headless==4.13.0.92", "numpy>=1.26,<2.1", "pillow>=10,<13")
              .env({"PYTHONPATH": "/pkg"})
              .add_local_dir(os.path.join(HERE, "whatifs"), "/pkg/whatifs", copy=True)
              .add_local_python_source("cloud_motion"))

    @app.function(image=_draws, cpu=(CORES, CORES), memory=(GIBS * 512, GIBS * 1024), timeout=LIMIT_S, max_containers=MACHINES, min_containers=0, scaledown_window=2, startup_timeout=600)
    def paint_it(p): return paint_segment(p)


# ------------------------------------------------------------------ at home
class Segments(CM.Run):
    """An order of painted segments seen from home (cloud_motion.Run): each film is written down as it comes, c<segment>.mp4, whole or not at all. THE COUNT: every machine of the order from the asking to the end of the last, whether it draws or not."""
    boot, told = START_S, ("jobs", "allow")
    @property
    def rate(self): return RATE * machines(self.p["jobs"])
    def app(self): return app
    def lacks(self): return []
    def need(self): return order_s(self.p["jobs"])
    def ask_it(self, told):
        for x in paint_it.map([dict(j, allow=told["allow"], until=told["until"]) for j in told["jobs"]], order_outputs=False, return_exceptions=True):
            if isinstance(x, KeyboardInterrupt): raise x
            if isinstance(x, BaseException):
                if type(x).__name__ in CM.CODES and CM.CODES[type(x).__name__] in ("refused", "credit"): raise x
                self.r["err"] = type(x).__name__[:40]; continue
            yield x
        yield {"end": ""}
    def keep(self, x):
        self.r.setdefault("segments", {})[str(x["i"])] = {**{k: x[k] for k in ("fault", "s")}, **({"bare": x["bare"]} if "bare" in x else {})}
        if not x["mp4"]: return
        p = os.path.join(self.out, f"c{x['i']}.mp4")
        with open(p + ".new", "wb") as f: f.write(x["mp4"])
        os.replace(p + ".new", p)


if __name__ == "__main__": Segments(sys.argv[1]).go()
