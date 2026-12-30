"""Job M7: tools/livesim.py lived from 30 December 2026 to 1 April 2027 as lives A, B and C (python tools/m7_months.py A <folder>; M7_SCENE=1, M7_END, M7_BUDGET_S, which needs dill). No network, no key. See docs/CURRENT/SYSTEM.md."""
import collections, copy, heapq, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from tools import livesim as L

CELLS = {"COMIC_ON": "TRUE", "PAINTED_ON": "TRUE", "PICTURE_HALF_PRICE_ON": "TRUE", "SHORT_ANSWERS_ON": "TRUE", "FLEX_LOOKS_ON": "TRUE", "REPAIR_TAKE_BACK": "TRUE",
         "COMIC_WEEK_FIRST": "3", "COMIC_WEEK_THEN": "5", "COMIC_FILMS_MONTH": "20", "SCENE_SHORTS": "2"}
CREDIT = {"CLAUDE_CREDIT_LINES": '[{"usd": 200, "from": "2026-12-10", "until": "2027-01-10"}]', "CLAUDE_CREDIT_FROM": "2026-12-10", "CLAUDE_CREDIT_UNTIL": "2027-01-10",
          "CREDIT_TRUE_ZERO_OK": "TRUE", "CREDIT_FLOOR_INR": "990", "CREDIT_COVER_MONTH_MAX_INR": "23400"}
FIRST_DAY, DAYS = "2026-12-30", 92                       # 30 and 31 December, then 1 January to 31 March


def longs(w):
    """The public long films in the order they went public."""
    return sorted((v for v in w.videos.values() if v.get("public_at") and float(v.get("sec") or 0) > 180), key=lambda v: (v["public_at"], v["sha"]))


def flat(life, w, v, t):
    from tools import livesim_world as W
    return int(40 + 20 * W.h01("views", v["sha"], life.seed))


def hit(life, w, v, t):
    """The third long film: 200,000 views in its first four days."""
    order = longs(w)
    if len(order) > 2 and order[2] is v: life.seen["hit"] = v.get("film") or v["sha"][:8]; v["hit"] = True; return 200000
    return flat(life, w, v, t)


def down(name, value):
    def do(life, on):
        if on: life.world.faults[name] = value
        else: life.world.faults.pop(name, None)
    return do


def troubles_c():
    day = lambda d: d + 2                                # day of the life: 30 December is day 0, 1 January is day 2
    return [dict(name="one seller (Google) is down for two days", day=day(14), days=2, hour=0, make=False, set={"gemini": "busy_all"}),
            dict(name="the Claude balance is empty from 20 January", day=day(19), days=7, hour=0, make=False, set={"anthropic": "credit"})]


def rough(life):
    """Life c's two steady troubles: every tenth order at a seller fails; one job in fifteen is killed in the middle."""
    from tools import livesim_world as W
    real_handle, count = life.world.handle, collections.Counter()
    def handle(t, job, method, url, headers, body, hint):
        host = url.split("/")[2]
        if method == "POST" and host in L.SHOPS and "countTokens" not in url and "cachedContents" not in url:
            count[host] += 1
            if life.world.f("gemini") == "busy_all" and host == "generativelanguage.googleapis.com": life.seen["refused"] = life.seen.get("refused", 0) + 1; return W.gerr(503, "The model is overloaded. Please try again later.", "backendError", "UNAVAILABLE")
            if count[host] % 10 == 0: life.seen["tenth"] = life.seen.get("tenth", 0) + 1; return W.js({"error": {"type": "api_error", "message": "Internal server error", "code": 500, "status": "INTERNAL"}, "detail": "Internal server error"}, 500)
        return real_handle(t, job, method, url, headers, body, hint)
    life.world.handle = handle
    real_strike = life.strike
    def strike(job, m, stage=""):
        if job.id % 15 == 7 and job.name != "observer" and not job.killed and not stage:
            job.m7 = getattr(job, "m7", 0) + 1
            if job.m7 == 3 + int(20 * W.h01("kill", job.id)): life.seen.setdefault("killed", []).append((job.id, job.name)); return True
        return real_strike(job, m, stage)
    life.strike = strike


def writer():
    """The practice writer of livesim_long answers the steps added after it was written."""
    from tools import livesim_long as LL
    real = LL._answers
    def answers():
        base = real()
        class Now(base):
            def __call__(self, role, prompt, **kw):
                got = super().__call__(role, prompt, **kw)
                if str(kw.get("step")) == "words" and got:      # two films never say the same words: the thing of the title stands for the window, or the release rule rightly holds the second film's Short
                    thing = (str(self.idea.get("title") or "").split(" Every ") + ["window"])[1].split()[0].lower(); got = dict(got, lines=[dict(x, say=x["say"].replace("window", thing)) for x in got["lines"]])
                if str(kw.get("step")) == "reshoot" and got: got = dict(got, rows=got["rows"][:20])      # a real mend holds the few refused rows, not all 300 (the reply was cut and paid for five times)
                if str(kw.get("step")).startswith("strangers") and got: got = dict(got, pulse=[9] * 40, want=list(range(1, 30)), nonsense=[], him=[1, 2, 3], aura=[])
                return got
        return Now
    LL._answers = answers
    real_install = LL.install
    def install(life, job, clock):
        real_install(life, job, clock); painted()
    LL.install = install


def painted():
    """What is faked beyond livesim, as tests/test_realwalk_28dec.py fakes it: the painter's asks and every rendering of a long film (a ready file of its length stands), and the film's own check says pass (the door's judge stays livesim's).
    The films' writing, money gates, holds, order, release and records are the pipeline's own."""
    import numpy as np, shutil, struct, subprocess
    from whatifs import besidehit as BH, comiccheck as CC, comicfilm as CF, core, loudcover as LC, paintfilm as PF, paintbuy as PB, paintplan as PP, release as REL, viewer as VW
    def prepare(p, script, v, wd, *a, **k):
        if not PF.wanted(p, script): return None
        fx = core.S("USD_INR", float)
        if not isinstance(script.get("painted"), dict):
            CF._pays(p, "the painted pictures", PF._ask_most(PP.SHEETS_STEP) + CF.pictures_most(p) * PB.sheet_inr(), "pictures")
            half = CF.half_picture_on(p)
            core.cost("claude_sonnet", "anthropic", 1, PF.ask_usual(PP.SHEETS_STEP) / fx, p["id"])
            for _ in range(14): core.cost("image_batch" if half else "image", "google", 1, PB.sheet_inr() / fx * (0.5 if half else 1.0), p["id"])
            for _ in range(PF.shot_parts(len(script["lines"]))): core.cost("claude_sonnet", "anthropic", 1, PF.ask_usual(PP.SHOTS_STEP) / fx, p["id"])
            script["painted"] = {"sheets": [], "fields": {}, "shots": [], "plans": []}; p["painted_fields"] = 14
        return script["painted"]
    def standing(sec):
        kit = os.path.join("/tmp", "m7_kit"); os.makedirs(kit, exist_ok=True); path = os.path.join(kit, f"long_{int(round(sec))}.mp4")
        if not os.path.isfile(path):
            tmp = path + f".{os.getpid()}.mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=1920x1080:r=1", "-f", "lavfi", "-i", "sine=f=220:r=22050", "-t", str(int(round(sec))),
                            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "24k", tmp], check=True)
            os.replace(tmp, path)
        return path
    def scenes(p, script, v, wd):
        out = os.path.join(wd, "silent.mp4"); shutil.copyfile(standing(v["seconds"]), out); return out
    def sound(p, script, v, wd, under=0.0, reader=None):
        out = os.path.join(wd, "film.mp4"); note = f"M7:{p['id']}:{int(p.get('again') or 0)}".encode()
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", standing(v["seconds"]), "-i", os.path.join(wd, "voice.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "96k", "-t", f"{v['seconds']:.3f}", out], check=True)
        with open(out, "ab") as f: f.write(struct.pack(">I", 8 + len(note)) + b"free" + note)
        return {"path": out, "sounds": [], "missed": [], "heard": ""}
    PF.prepare = prepare
    PF.film = lambda p, script, v, wd, *a, **k: None
    CF.scenes, CF.sound, CF._move_mend = scenes, sound, lambda *a, **k: None
    def verdict(row, path=None, *a, **k):
        try: digest = REL.sha(path) if path else REL.master(row)[1]
        except Exception: digest = ""
        return "pass", {"why": "", "faults": [], "mend": [], "not_checked": [], "digest": digest}
    CC.verdict = verdict
    from whatifs import paintcut as PC
    PC.on = lambda: False      # an upright scene is drawn by the stage's road here (livesim's drawer): the stand-in film has no paintings
    from whatifs import stranger as ST
    ST.small_copy = REAL_SMALL[0]      # the judge's own small copy, not livesim_ready's plain one
    VW.frames_of = lambda path: [np.full((135, 240, 3), 100 + (i * 37) % 80, np.uint8) for i in range(int(600 * VW.SAMPLE_FPS))]
    BH.hit = lambda *a, **k: None
    LC.measure = lambda path, **k: ([], {})


REAL_SMALL = []      # the judges' own small copy: livesim_ready puts a plain copy in its place, and a real Short at 16 Mbit/s is then "too large to send"


def quick():
    """The first stories are read once a job, not eleven times a dashboard (the life's speed only)."""
    from whatifs import stranger as ST, storyshort as SS
    if not REAL_SMALL: REAL_SMALL.append(ST.small_copy)
    real, kept = SS.first_list, []
    def first_list():
        if not kept: kept.append(real())
        return copy.deepcopy(kept[0])
    SS.first_list = first_list


def lives():
    if os.environ.get("M7_SCENE") == "1": CELLS["SCENE_ON"] = "TRUE"      # the second set of lives: with it off (as shipped) no Short of any kind is made
    base = {"story": True, "short_min": 90, "cells": dict(CELLS, **CREDIT)}
    L.LIVES["A"] = dict(base, said="about 50 views a film, nothing grows", views=lambda *a: flat(*a))
    L.LIVES["B"] = dict(base, said="the third long film runs to 200,000 views in four days", views=lambda *a: hit(*a))
    L.LIVES["C"] = dict(base, said="every tenth order fails, Google down two days, one job in fifteen killed, credit ends 10 Jan, Claude empty from 20 Jan",
                        views=lambda *a: flat(*a), troubles=troubles_c(), rough=True)


def lived(life, budget):
    """Life.run that can stop at a quiet moment after `budget` real seconds and be taken up again (a shell call here is at most 30 minutes). True = the life is over."""
    started = L.REAL["time"]()
    while life.heap or life.procs:
        p = min(life.procs, key=lambda x: x.at) if life.procs else None; e = life.heap[0] if life.heap else None
        if budget and not life.procs and not life.wait and not life.busy and L.REAL["time"]() - started > budget and not any(getattr(x[2], "__name__", "") == "launch" for x in life.heap): return False
        if e and (p is None or e[0] <= p.at):
            if e[0] >= life.end and p is None: break
            if e[0] >= life.end: life.heap.clear(); continue
            heapq.heappop(life.heap); life.t = max(life.t, e[0]); e[2](*e[3])
        else: life.serve(p)
    return True


def keep_state(life):
    import dill
    w = life.world; drop = {k: w.__dict__.pop(k) for k in ("handle",) if k in w.__dict__}; mine = {k: life.__dict__.pop(k) for k in ("strike", "stash", "_stage") if k in life.__dict__}
    special, kit, wkit, ymls = life.special, life.kit, w.kit, life.ymls; life.special, life.kit, w.kit, life.ymls = None, None, None, {}
    try:
        with open(os.path.join(life.dir, "ckpt.pkl"), "wb") as f: dill.dump(life, f)
    finally: life.special, life.kit, w.kit, life.ymls = special, kit, wkit, ymls; w.__dict__.update(drop); life.__dict__.update(mine)


def take_up(name, path):
    import dill, tempfile, threading
    from tools import livesim_world as W
    with open(path, "rb") as f: life = dill.load(f)
    life.special, life.kit, life.stash = dict(L.LIVES[name]), W.Kit(os.path.join(tempfile.gettempdir(), "livesim_kit_4")), threading.local(); life.world.kit = life.kit; life.root = L.ROOT
    return life


def main(argv):
    name, keep = argv[0], argv[1]; days = int(argv[2]) if len(argv) > 2 else DAYS; budget = float(os.environ.get("M7_BUDGET_S") or 0)
    if os.environ.get("PYTHONHASHSEED") != "0": os.environ["PYTHONHASHSEED"] = "0"; os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)] + argv)
    lives()
    L.cells_of = lambda special: dict(special.get("cells", ()))       # what ships, and the cells of the job; nothing else helped along
    L.begin_on(FIRST_DAY); L.RESUME = L.at(f"{FIRST_DAY}T14:00")      # resumed the evening before the commit goes live
    wd = os.path.join(keep, "base", "work"); os.makedirs(wd, exist_ok=True); ckpt = os.path.join(keep, "ckpt.pkl")
    L.load(L.ROOT, wd); writer(); quick()
    if os.path.exists(ckpt): life = take_up(name, ckpt)
    else:
        life = L.Life(name, L.ROOT, days, "after", "", False, keep, "1"); life.code = "m7"; L.begin(life); life.plan()
        for tr in life.special.get("troubles", ()):
            t0 = L.START + tr["day"] * 86400 + tr.get("hour", 0) * 3600; life.put(t0 + 60, life.trouble, tr, True)
            if tr.get("days"): life.put(t0 + 60 + int(tr["days"] * 86400), life.trouble, tr, False)
    if os.environ.get("M7_END"): life.end = L.at(os.environ["M7_END"])      # a replay of one month stops there
    if life.special.get("rough"): rough(life)
    over = lived(life, budget)
    if not over: keep_state(life)
    elif os.path.exists(ckpt): os.remove(ckpt)
    life.save(); print(f"{name}: {'over' if over else 'stopped to be taken up'} at {L.clock_of(life.t)}", flush=True)
    if over: L.show(life)


if __name__ == "__main__":
    sys.modules["tools.livesim"] = L
    main(sys.argv[1:])
