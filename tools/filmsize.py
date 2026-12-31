"""SIZE (Job 62 part 7): one whole story film with stand-ins, offline, at the film's own size: its highest memory and its minutes by step. No key, no network, Rs 0. See docs/CURRENT/SYSTEM.md."""
# Run it on a machine held to what GitHub gives a job, e.g. 7 GB and 2 processors:  taskset -c 0,1 python tools/filmsize.py [--story N] [--out file.json]
# Every seller is the offline stand-in (sellers.buy in WI_FAKE), every look the fake model; the pictures, clips, voice, film and its checks are the real code at 1080 x 1920.
# What it cannot measure: the sellers' and the free machines' own waits (a real picture takes 44 to 68 s, a clip about 16 s: storyrun.MAKE_MIN), the job's setup steps on GitHub.
from __future__ import annotations
import copy, json, os, resource, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def peak_mb():
    """The highest memory of this process and of the largest program it ran (ffmpeg), in MB (Linux counts ru_maxrss in KB)."""
    me, kids = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return round(me / 1024, 1), round(kids / 1024, 1)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    k = int(argv[argv.index("--story") + 1]) if "--story" in argv else 0
    out = argv[argv.index("--out") + 1] if "--out" in argv else ""
    work = tempfile.mkdtemp(prefix="filmsize_")
    os.environ.update({"WI_FAKE": "1", "WI_WORK": os.path.join(work, "work")}); os.environ.pop("WI_SMALL", None)
    for key in ("SHEET_ID", "G_REFRESH", "ANTHROPIC_KEY", "GEMINI_KEY", "FAL_KEY", "MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"): os.environ.pop(key, None)
    from whatifs import core, publish as PUB, storypics as SP, storyrun as STR, storyshort as ST
    core.set_setting("STORY_ON", "TRUE")
    disk = {}
    def up(p, n, **kw): disk[f"D{len(disk)}"] = open(p, "rb").read(); return f"D{len(disk) - 1}", ""
    PUB.drive_upload = up; PUB.drive_download = lambda fid, p: open(p, "wb").write(disk[fid])      # the offline Drive
    STR._pays = lambda ep, est, now: (True, "offline")
    SP.makers = lambda ep, wd: [SP.StandIn(ep, wd)]                                                 # the bought maker before the offline seller: no free machine here
    st = copy.deepcopy(ST.first_list()[k]); ep, wd = "SHSIZE1", os.path.join(work, "film"); os.makedirs(wd)
    steps, t = {}, time.monotonic()
    def step(name):
        nonlocal t
        now = time.monotonic(); steps[name] = round((now - t) / 60.0, 2); t = now
    v = _voice(st, wd); step("voice")
    pl = STR.plan(st, v); secs = v.get("secs") or [round(s["end"] - s["start"], 3) for s in pl["shots"]]; step("plan")
    got = SP.make(st, secs, ep, wd); step("pictures and clips")
    made = STR.film(st, v, pl, got, ep, wd); step("film")
    seen = STR.seen(made, ST.text(st), ep); heard = STR.heard(made, v["timeline"]["units"]); step("its checks")
    me, kids = peak_mb()
    res = {"story": st["title"], "seconds": made.get("seconds"), "minutes_by_step": steps, "minutes": round(sum(steps.values()), 2), "peak_mb": {"python": me, "largest_program": kids},
           "checks": {"film": seen[0] or "whole", "sound": heard[0] or "whole"}, "cpus": len(os.sched_getaffinity(0))}
    print(json.dumps(res, indent=1))
    if out:
        with open(out, "w", encoding="ascii") as f: json.dump(res, f, indent=1)
    return res


def _voice(st, wd):
    """The story spoken by the offline voice; where it cannot speak here, a tone of the same clock stands in (the clock of tests/test_story_run.spoken)."""
    from whatifs import storyvoice as SV
    try: return SV.speak(st, "SHSIZE1", wd)
    except Exception as e: print(f"the offline voice did not speak ({type(e).__name__}: {str(e)[:120]}): a tone of the story's clock stands in", file=sys.stderr)
    import numpy as np
    from whatifs import storyshort as ST, voice as VO
    clock, t0 = [], 0.0
    for kb, b in enumerate(st["beats"], 1):
        for _x in b["shots"]: clock.append({"beat": kb, "start": round(t0, 3), "end": round(t0 + 2.5, 3)}); t0 += 2.5
    wav = os.path.join(wd, "voice.wav"); VO._write_wav(wav, (np.sin(np.arange(int(VO.SR * t0)) / 20) * 0.3).astype(np.float32), VO.SR)
    units = [{"text": l["say"], "start": 2.5 * i, "end": 2.5 * i + 2.0, "words": [{"w": w, "s": 2.5 * i, "e": 2.5 * i + 0.3} for w in l["say"].split()[:1]]} for i, l in enumerate(ST.spoken(st)) if 2.5 * i + 2 <= t0]
    return {"wav": wav, "seconds": round(t0, 2), "clock": clock, "timeline": {"units": units, "total": t0}, "secs": [2.5] * len(clock)}


if __name__ == "__main__":
    main()
