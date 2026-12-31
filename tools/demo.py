"""v12 B10 step 12 (c): `cli demo` - one long video and one Short made offline, with no key, into a folder (demo/ unless --out says another). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os, shutil, datetime as dt

def out_dir(argv: list) -> str:
    """The folder of the two videos: `--out <folder>`, else `demo`."""
    return argv[argv.index("--out") + 1] if "--out" in argv and argv.index("--out") + 1 < len(argv) else "demo"

def child_env(base, out: str) -> dict:
    """The environment the demo runs in: no provider key and no sheet (every secret name the workflows read is taken out), the small size, a work folder of its own inside `out`."""
    from tools.package import SECRET_NAMES
    env = {k: v for k, v in dict(base).items() if k not in SECRET_NAMES}
    env["WI_SMALL"] = "1"; env["WI_WORK"] = os.path.join(out, "work"); env["WI_DEMO_CHILD"] = "1"
    return env

def prepare(out: str) -> None:
    """A clean folder: the last demo's videos and work folder are removed first, nothing else."""
    shutil.rmtree(os.path.join(out, "work"), ignore_errors=True)
    for name in ("long_video.mp4", "short.mp4"):
        try: os.remove(os.path.join(out, name))
        except OSError: pass
    os.makedirs(out, exist_ok=True)

def own_sheet() -> None:
    """The demo's own Sheet (fake mode): set up as a new owner's, then its cells: no voice pick to wait for; no Short with numbers to wait for (the
    ladder has its own rehearsal); THIRD PR: no whole-story Short (format C, about 2:20). The first Short of a Sheet is drawn by its id (formats.short_pick),
    so a third of the minutes drew C, longer than the demo's small long video (tests/test_v12_b10.py: one long video and one Short). The rehearsal
    makes the whole story; the owner's own Sheet keeps its share."""
    from whatifs.core import set_setting, store
    from whatifs import cellmoves as CELLS, manage as MG
    from tools.rehearsal import OLD_ROAD, PRETEND_CHANNEL; store().ensure_tabs(); [set_setting(k, v) for k, v in OLD_ROAD.items()]; set_setting("STANDARDS_DONE", CELLS.stamped()); set_setting("YT_CHANNEL_OURS", PRETEND_CHANNEL); MG.setup()      # the road first: Setup fills the older road's bench only when it is on; the pretend channel's id stands in its cell before Setup, which marks it as it marks a real one
    set_setting("SCENE_FELT_OK", "TRUE"); set_setting("VOICE", "C"); set_setting("LADDER_ON", "FALSE"); set_setting("TOPIC_ROAD_ON", "FALSE"); set_setting("SHORT_SHARE_C", "0")

def run(out: str) -> dict:
    """Make ONE long video and ONE Short (the paths the rehearsal walks, on a Sheet of their own in fake mode), copy them to `out`, print their two paths and
    `DEMO: GREEN` - or `DEMO: RED - <why>` and exit 1. Returns {long, short} (the copies) and {work_long, work_short} (the files in the work folder)."""
    from whatifs.core import FAKE, now_utc
    if not FAKE: print("DEMO: RED - the demo runs in fake mode only"); raise SystemExit(1)
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    from whatifs import episode as EP, shorts2 as SH
    real = V.KokoroBackend; V.KokoroBackend = lambda blend: ToneVoice()
    import contextlib; undo = contextlib.ExitStack()
    try:
        own_sheet()
        from tools.rehearsal import stand_in_judge; stand_in_judge(undo)      # JOB 26 T12: nothing is made without a calibrated film judge - the demo's offline stand-in
        from whatifs.org import craftbook as CARDS; CARDS.seed()          # FX-G2: the production job's late daily pass lays the craft cards' seed before the gate (DESIGN_F309 step 1 point 6); this call goes to EP.produce directly, on a Sheet of its own
        r = EP.produce((now_utc() + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        s = SH.run(force=True, publish=False)
    finally: V.KokoroBackend = real; undo.close()
    src = {"long_video.mp4": str(r.get("master") or ""), "short.mp4": str(s.get("path") or "")}
    bad = [] if r.get("ok") else ["the long video was not made: " + str(r.get("problems") or r.get("skipped") or r.get("why") or "no reason given")[:160]]
    bad += [] if s.get("ok") else ["the Short was not made: " + str(s.get("problems") or s.get("why") or "no reason given")[:160]]
    bad += [f"{n} is not a file" for n, p in src.items() if not os.path.isfile(p) or os.path.getsize(p) == 0]
    if bad:
        print("DEMO: RED - " + "; ".join(bad)); raise SystemExit(1)
    done = {}; os.makedirs(out, exist_ok=True)
    for name, p in src.items():
        done[name] = os.path.abspath(os.path.join(out, name)); shutil.copyfile(p, done[name])
    print("long video: " + done["long_video.mp4"]); print("short: " + done["short.mp4"]); print("DEMO: GREEN")
    return {"long": done["long_video.mp4"], "short": done["short.mp4"], "work_long": src["long_video.mp4"], "work_short": src["short.mp4"]}
