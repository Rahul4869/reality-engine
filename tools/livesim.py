"""LIVESIM: the pipeline's real jobs live day by day (26 Dec 2026 to 5 Mar 2027) against a simulated outside world, and every break is written down. No network, no key, Rs 0. See docs/CURRENT/SYSTEM.md."""
# How it works, in five lines. (1) The clock: datetime and time are replaced BEFORE whatifs is imported, so every clock call of the pipeline reads the life's
# own time and no line of the pipeline is changed. (2) The wire: requests' one sender goes to tools/livesim_world.py; the pipeline runs with WI_FAKE off, so its
# real request code, retries and error roads run. (3) The jobs: each workflow's own command (python -m whatifs.cli ...) runs in a process of its own, with the
# environment its yml gives it; jobs that overlap on GitHub overlap here: the one that is earliest on the life's clock moves. (4) Heavy film work (DRAWN below) gives
# a ready film with a measured record behind it. (5) Every day the promises of CHECKS are held against the store, the videos and his messages.
# One pair of lives proves no difference in money under about Rs 1,800: the same untouched code booked Rs 4,086 and Rs 5,834 for one January (24 Dec 2026). Compare the bills line by line, or many seeds.
#   python tools/livesim.py --life a [--days 70] [--money before|after] [--ref <git ref>] [--out <file>] | --life all --out DUET | --life s
from __future__ import annotations
import base64, argparse, calendar, collections, copy, heapq, io, json, os, re, shutil, subprocess, sys, tempfile, traceback
import threading, queue, concurrent.futures, socket, ssl, select, signal, random, uuid, email, http.client      # their own clock is bound here, before the life's
import time as _time
import datetime as _dt
from multiprocessing import Pipe

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
REAL = {"time": _time.time, "monotonic": _time.monotonic, "sleep": _time.sleep, "datetime": _dt.datetime, "date": _dt.date, "perf": _time.perf_counter}
UTC = _dt.timezone.utc
def at(s): return calendar.timegm(REAL["datetime"].strptime(s, "%Y-%m-%dT%H:%M").timetuple())
def day_of(t): return REAL["datetime"].fromtimestamp(t, UTC).strftime("%Y-%m-%d")
def iso(t): return REAL["datetime"].fromtimestamp(t, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
def t_of(s):
    try: return calendar.timegm(REAL["datetime"].strptime(str(s)[:19], "%Y-%m-%dT%H:%M:%S").timetuple())
    except ValueError: return 0
def clock_of(t): return REAL["datetime"].fromtimestamp(t, UTC).strftime("%Y-%m-%d %H:%M")
START, END = at("2026-12-26T00:00"), at("2027-03-06T00:00")      # the life's first and last minute
RESUME = at("2026-12-26T05:30")                                  # his one tap: Resume, 11:00 India time
SHOPS = ("api.anthropic.com", "generativelanguage.googleapis.com", "queue.fal.run")      # who is paid for an answer
BASE = 1000.0                                                    # monotonic at a job's start: a fresh machine


# ------------------------------------------------------------------ the clock of a life
def held_for_a_fault(crash):
    """The words of the hold when the job's record says that no film was made because a picture or clip kept its fault after its tries (silence.NO_FILM, storypics.Spoilt); "" for a crash and for every other NO FILM."""
    try:
        with open(crash, encoding="utf-8", errors="replace") as f: line = f.readline().strip()
    except OSError: return ""
    return line if re.match(r"NO FILM: a fault stays in the (picture|clip) of shot", line) else ""


class Clock:
    """The main thread's time, and a time of its own for each worker thread (they wait side by side, as on a real machine; the main thread takes the latest)."""
    def __init__(self, t): self.main = self.top = self.t0 = float(t); self.tls = threading.local(); self.lock = threading.Lock()
    def _mine(self):
        if threading.current_thread() is threading.main_thread(): self.main = max(self.main, self.top); return None
        if not hasattr(self.tls, "t"): self.tls.t = self.main
        return self.tls
    def now(self): x = self._mine(); return self.main if x is None else x.t
    def go(self, s):
        x = self._mine(); s = max(0.0, float(s))
        if x is None: self.main += s; self.top = max(self.top, self.main)
        else:
            x.t += s
            with self.lock: self.top = max(self.top, x.t)
CLOCK = Clock(START)
def begin_on(day):
    """--start: the life's first day is another one (before a line of the pipeline is read): Setup, seed and his Resume lie round it as they do round 26 Dec."""
    global START, RESUME
    try: START = at(f"{day}T00:00")
    except ValueError: raise SystemExit(f"--start {day}: a day, as 2028-02-20")
    RESUME = START + 5 * 3600 + 1800; CLOCK.main = CLOCK.top = CLOCK.t0 = float(START)
OWN_SLEEP = ("subprocess", "concurrent", "multiprocessing", "threading", "selectors")      # their waits are on real things

class _Is(type):
    """isinstance and issubclass answer as before the change (a plain datetime is a datetime)."""
    def __instancecheck__(cls, x): return isinstance(x, cls.real)
    def __subclasscheck__(cls, c): return issubclass(c, cls.real)

class LifeDate(REAL["date"], metaclass=_Is):
    real = REAL["date"]
    @classmethod
    def today(cls): return REAL["datetime"].fromtimestamp(CLOCK.now(), UTC).date()

class LifeDatetime(REAL["datetime"], metaclass=_Is):
    real = REAL["datetime"]
    @classmethod
    def now(cls, tz=None): return cls.fromtimestamp(CLOCK.now(), tz) if tz else cls.fromtimestamp(CLOCK.now(), UTC).replace(tzinfo=None)
    @classmethod
    def utcnow(cls): return cls.now()
    @classmethod
    def today(cls): return cls.now()

def install_clock():
    _dt.datetime, _dt.date = LifeDatetime, LifeDate
    def sleep(s):
        if str(sys._getframe(1).f_globals.get("__name__", "")).split(".")[0] in OWN_SLEEP: return REAL["sleep"](s)
        CLOCK.go(s)
    _time.time = CLOCK_time; _time.monotonic = lambda: BASE + CLOCK.now() - CLOCK.t0; _time.perf_counter = _time.monotonic; _time.sleep = sleep; _time.time_ns = lambda: int(CLOCK_time() * 1e9)
    g, l, s = _time.gmtime, _time.localtime, _time.strftime
    _time.gmtime = lambda x=None: g(CLOCK.now() if x is None else x); _time.localtime = lambda x=None: l(CLOCK.now() if x is None else x)
    _time.strftime = lambda f, x=None: s(f, _time.localtime() if x is None else x)
def CLOCK_time(): return CLOCK.now()


# ------------------------------------------------------------------ the hours GitHub really gave (this repository's run history, read 22 Dec 2026: event "schedule")
TICKS = """0011 0749 1716 2344|0657 1601 2235|0325 1139 1903 2344|0628 1449 2059|0131 0940 2158|0552 1727|0131 1021 2005|0245 1212 2151|0403 1343 2236|0411 1329 2113|0233 1054 1907|0134 1030 2337|1549|1345|1627|0859 1752|0050 0855 1753 2357|0711 1632 2253|0409 1603|0456 1630|0203 1439|0537 2223|1144|0544 2157|0932|0117 1617|1257|0626 1730 2331|0328 1025 1651 2105|0025 0549 1228 1750 2149|0109 0652 1304 1732 2028 2322|0215 0840 1510 1931 2242|0157 0842 1849""".split("|")
LEARNS = "1923 1524 1508 1555 1600 1936 1530 1659 1717 1629".split()         # cron 09:41
WEEKLY, MONTHLY = "1307", "1315"                                             # trends (Mondays), brief (the 1st)
KEEPS, AHEAD = {1: "2012", 15: "2226"}, "0940"                                # Keep Alive (cron 03:00: its hours of 1 and 15 Dec 2026), Look Ahead (cron 02:40 on the 3rd: it has not run yet, the hour is a guess)
BACKUP_MIN = 50                                                              # --backup: the watchdog's repository_dispatch, every 50 minutes (29 a day on 21 Dec 2026)


# ------------------------------------------------------------------ a job of a run, in its own process
def yml(root, name):
    import yaml
    with open(os.path.join(root, ".github", "workflows", name), encoding="utf-8") as f: return yaml.safe_load(f)

def env_of(Y, job):
    """The environment the yml gives a job: its literals, and a stand-in for each secret and variable it names (a key the yml forgot is missing here too)."""
    out = {}; J_ = Y["jobs"][job]
    for e in [Y.get("env")] + [J_.get("env")] + [s.get("env") for s in J_.get("steps") or []]:
        for k, v in (e or {}).items():
            v = str(v)
            if "secrets." in v or "vars." in v or "github.token" in v: out[k] = base64.b64encode(bytes(range(32))).decode() if k == "WA_RELAY_KEY" else "stand-in-" + k.lower().replace("_", "-")
            elif "${{" not in v: out[k] = v
    return out

class Job:
    n = 0
    def __init__(self, run, name, argv, group="", timeout=60, slim=False, lead=30, then=None): Job.n += 1; self.id = Job.n; self.run, self.name, self.argv, self.group, self.timeout, self.slim, self.lead, self.then = run, name, argv, group, timeout, slim, lead, then


class Answer(io.TextIOWrapper):
    """A check's printed channel: what it prints stands in the log, and alone in <log>.answer, which is what its workflow reads (tail -n 1 of the printed channel, never of the error channel)."""
    beside = ""
    def write(self, s):
        with open(self.beside, "a", encoding="utf-8") as f: f.write(s)
        return super().write(s)

def streams(fd, log_path, argv):
    """(the printed channel, the error channel) of a job, both into its log."""
    check = isinstance(argv, list) and "--check" in argv; kw = dict(write_through=True, encoding="utf-8", errors="replace"); out = (Answer if check else io.TextIOWrapper)(os.fdopen(fd, "wb", 0), **kw)
    if check: out.beside = log_path + ".answer"
    return out, io.TextIOWrapper(os.fdopen(fd, "wb", 0, closefd=False), **kw)


def child(conn, life, job, t, work, log_path, env):
    """This process IS the job: `python -m whatifs.cli <argv>`, on the life's clock, with the wire going to the world."""
    global CLOCK
    CLOCK = Clock(t); signal.alarm(0); lock = threading.RLock(); started = REAL["time"]()
    os.environ.clear(); os.environ.update({"PATH": life.path, "HOME": work, "TZ": "UTC", "LANG": "C.UTF-8", "PYTHONUTF8": "1"}); os.environ.update(env)
    fd = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND); os.dup2(fd, 1); os.dup2(fd, 2); sys.stdout, sys.stderr = streams(1, log_path, job.argv)
    for x in os.listdir(life.root):                             # the checkout as the job finds it, writable beside it
        if x not in (".git", "work") and not os.path.lexists(os.path.join(work, x)): os.symlink(os.path.join(life.root, x), os.path.join(work, x))
    os.chdir(work); random.seed(f"{life.name}|{job.id}"); rnd = random.Random(f"{life.name}|{job.id}|u")
    uuid.uuid4 = lambda: uuid.UUID(int=rnd.getrandbits(128), version=4)
    from tools import livesim_world as W, livesim_film as F
    spent, last = collections.Counter(), [CLOCK.now()]
    def call(method, url, headers, body):
        hint = life.hint(method, url, body); f, fr = sys._getframe(1), []
        if method == "POST" and url.split("/")[2] in SHOPS: hint["ep"] = F.film_of(f)
        while f is not None:                                    # where in the pipeline this question comes from: file:line, the innermost first
            n = f.f_globals.get("__name__", "")
            if n.startswith("whatifs."): fr.append(f"{n[8:]}:{f.f_lineno}")
            f = f.f_back
        hint["at"] = next((x for x in fr if x.split(":")[0] not in ("core", "http")), "?"); spent[hint["at"]] += max(0.0, CLOCK.now() - last[0]); last[0] = CLOCK.now()      # what was waited since the question before
        if life.trace_on:
            print(f"TRACE {CLOCK.now() - CLOCK.t0:.0f} {method} {url[:90]} < {' < '.join(fr[:7])}")
        with lock:
            conn.send(("req", CLOCK.now(), method, url, headers, body, hint)); r = conn.recv()
        if r[0] == "stop":
            print(f"LIVESIM CUT at {' < '.join(fr[:6])}; minutes: " + ", ".join(f"{k} {v / 60:.1f}" for k, v in spent.most_common(6))); sys.stdout.flush()
            os.kill(os.getpid(), signal.SIGTERM); REAL["sleep"](0.2); os._exit(143)
        if r[0] == "die": os._exit(137)
        if r[0] == "wire": CLOCK.go(r[2]); raise W.Wire(r[1], "the connection failed in the simulated world")
        if r[0] == "full": disk.append(1)
        CLOCK.go(r[4]); return r[1:]
    W.install_wire(call)
    import builtins, errno; disk, op, box = [], builtins.open, os.path.realpath(work) + os.sep
    def stage(name):                                            # a moment of the job that no question marks (livesim_ready): the world may take its machine here too
        with lock:
            conn.send(("stage", CLOCK.now(), name)); r = conn.recv()
        if r[0] == "die": os._exit(137)
    def full(file, mode="r", *a, **k):                          # a machine whose disk is full: nothing new is written in its work folder, but for the log and the words it leaves for the step after it
        if disk and set(str(mode)) & set("wax") and isinstance(file, (str, os.PathLike)) and os.path.abspath(file).startswith(box) and os.path.basename(file) not in ("out.txt", "last_error.txt"): raise OSError(errno.ENOSPC, "No space left on device", str(file))
        return op(file, mode, *a, **k)
    life._stage, builtins.open = stage, full
    for m in [m for k, m in list(sys.modules.items()) if m is not None and k.split(".")[0] == "whatifs"]:      # each job starts on a machine of its own: the work folder of this one
        for k, v in list(vars(m).items()):
            if isinstance(v, str) and v.startswith(life.workdir): setattr(m, k, work + v[len(life.workdir):])
    os.makedirs(os.path.join(work, "work"), exist_ok=True)
    if job.slim:                                                # GitHub's small machine carries no ffmpeg
        w0, r0, p0 = shutil.which, subprocess.run, subprocess.Popen
        shutil.which = lambda c, *a, **k: None if os.path.basename(str(c)) in ("ffmpeg", "ffprobe") else w0(c, *a, **k)
        def run(a, *x, **k):
            if isinstance(a, (list, tuple)) and os.path.basename(str(a[0])) in ("ffmpeg", "ffprobe"): raise FileNotFoundError(2, "No such file or directory", str(a[0]))
            return r0(a, *x, **k)
        subprocess.run = run
    gm = os.path.getmtime; os.path.getmtime = lambda p: CLOCK.now() if gm(p) >= started else gm(p)
    F.install(life, job, CLOCK)
    code = 0
    try:
        if "setup" not in str(job.argv):                         # long films: not before the Sheet has its cells
            from tools import livesim_long as LL; LL.install(life, job, CLOCK)
        if os.environ.get("X_PROFILE") or life.profile:
            import cProfile; pr = cProfile.Profile(REAL["perf"]); pr.enable(); import atexit
        if callable(job.argv): job.argv()
        else:
            import runpy
            sys.argv = ["whatifs.cli"] + list(job.argv); runpy.run_module("whatifs.cli", run_name="__main__", alter_sys=False)
    except SystemExit as e: code = e.code if isinstance(e.code, int) else 0 if e.code is None else 1
    except BaseException: traceback.print_exc(); code = 1
    if life.profile:
        import pstats; pr.disable(); pstats.Stats(pr, stream=sys.stdout).sort_stats("cumtime").print_stats(60)
    sys.stdout.flush()
    with lock: conn.send(("exit", CLOCK.now(), code))
    os._exit(0)


# ------------------------------------------------------------------ a life
class Life:
    """One life: its world, its calendar, its troubles, its findings."""
    def __init__(self, name, root, days=70, money="after", out="", backup=False, keep="", seed="1"):
        from tools import livesim_world as W
        self.name, self.root, self.days, self.money, self.backup, self.seed = name, root, days, money, backup, seed
        self.dir = keep or tempfile.mkdtemp(prefix=f"livesim_{name}_"); self.logs = os.path.join(self.dir, "logs"); os.makedirs(self.logs, exist_ok=True)
        self.kit = W.Kit(os.path.join(tempfile.gettempdir(), "livesim_kit_4")); self.world = W.World(self, self.kit, f"{seed}{name[0]}"); self.path = os.environ.get("PATH", "")
        self.workdir = os.path.join(self.dir, "base", "work"); os.makedirs(self.workdir, exist_ok=True)
        self.heap, self.seq, self.procs, self.busy, self.wait = [], 0, [], {}, {}; self.breaks = collections.OrderedDict(); self.lines = []; self.jobs_run = collections.Counter(); self.red = []; self.end = START + days * 86400
        self.busy_s = 0.0      # the jobs' real seconds since the last day was closed
        self.special, self.stash = dict(LIVES[name[0]]), threading.local(); self.money = self.special.get("money", money); self.ymls = {}; self.t = START - 39 * 3600; self.world.pushed = START; self.seen = {}; self.profile = os.environ.get("LIVESIM_PROFILE") == "1"; self.trace_on = os.environ.get("LIVESIM_TRACE") == "1"

    # --- views and troubles of this life
    def total(self, world, v, t): return self.special["views"](self, world, v, t)

    # --- what the offline words are for a call (asked in the child, before it is sent)
    def hint(self, method, url, body):
        from tools import livesim_film as F
        return F.hint(method, url, body)

    # --- the calendar
    def put(self, t, fn, *a): self.seq += 1; heapq.heappush(self.heap, (t, self.seq, fn, a))
    def plan(self):
        for d in range(self.days + 1):
            t0 = START + d * 86400; D = REAL["datetime"].fromtimestamp(t0, UTC); hm = lambda s: t0 + int(s[:2]) * 3600 + int(s[2:]) * 60
            for x in TICKS[d % len(TICKS)].split(): self.put(hm(x), self.start_run, "pipeline.yml", "schedule", {})
            if self.backup and (self.backup is True or d >= self.backup):      # a number: from that day on
                for k in range(86400 // (BACKUP_MIN * 60)): self.put(t0 + 600 + k * BACKUP_MIN * 60, self.start_run, "pipeline.yml", "repository_dispatch", {})
            self.put(hm(LEARNS[d % len(LEARNS)]), self.start_run, "learn.yml", "schedule", {})
            if D.weekday() == 0: self.put(hm(WEEKLY), self.start_run, "trends.yml", "schedule", {})
            if D.day == 1: self.put(hm(MONTHLY), self.start_run, "brief.yml", "schedule", {})
            if D.day in KEEPS: self.put(hm(KEEPS[D.day]), self.start_run, "keepalive.yml", "schedule", {})
            if D.day == 3: self.put(hm(AHEAD), self.start_run, "lookahead.yml", "schedule", {})
            self.put(t0 + 86399, self.close_day, d)

    def trouble(self, tr, on):
        """One trouble begins or ends; a trouble that waits for its moment (a make, an upload) is armed and strikes in `serve`."""
        w = self.world; f = w.faults; met = len([1 for r in w.runs if r["wf"] == "special.yml" and r["event"] == "workflow_dispatch" and r["start"] and r["start"] > tr.get("since", 0)])
        if on: tr["since"] = self.t
        elif not met and tr.setdefault("late", 0) < 6 and tr.get("make", True): tr["late"] += 1; self.put(self.t + 28800, self.trouble, tr, False); return      # no Short was made under it yet: it stays, two days at most
        self.say_log(f"trouble {'on' if on else 'off'}: {tr['name']}"); self.seen.setdefault("troubles", []).append((clock_of(self.t), tr["name"], "on" if on else "off"))
        if callable(tr.get("do")): tr["do"](self, on)
        for k, v in (tr.get("set") or {}).items():
            if on: f[k] = copy.deepcopy(v)
            else: f.pop(k, None)
    def strike(self, job, m, stage=""):
        """A trouble that waits for its moment: the sixth clip of a make is ordered, or an upload has just landed. True = the machine is lost at once, "full" = its disk is. arm = (moment, what, n): the moment comes when more than n pieces of
        that kind ("voice", "picture", "clip") are home in one job, or a film is put together ("cut")."""
        f = self.world.faults; arm = f.get("arm"); land, self.world.landed = self.world.landed, ""
        if not arm: return False
        if len(arm) == 3:
            if stage != arm[0] and (stage or len([1 for a in self.world.asks if a["job"] == job.id and a["role"] == arm[0] and a["home"] is not None and a["home"] <= self.t]) <= arm[2]): return False
            f.pop("arm"); self.say_log(f"trouble strikes: {arm[1]} at the {arm[0]}, in {job.run['wf']} {job.name} #{job.id}"); self.seen.setdefault("struck", []).append((self.t, job.id, arm[0], arm[1])); return True if arm[1] == "kill" else "full"
        if stage: return False
        if m[2] == "POST" and "queue.fal.run" in m[3] and "video" in m[3]: job.clips = getattr(job, "clips", 0) + 1
        if not (land if arm[0] == "upload" else getattr(job, "clips", 0) >= 6): return False
        f.pop("arm"); self.say_log(f"trouble strikes: {arm[1]} at the {arm[0]}, in {job.run['wf']} {job.name} #{job.id}")
        if arm[1] == "kill": return True
        f["sheet"] = arm[1]; self.put(self.t + 3600, lambda: (f.pop("sheet", None), self.say_log("trouble off: the Sheet answers again"))); return False
    def say_log(self, s):
        with open(os.path.join(self.dir, "life.log"), "a", encoding="utf-8") as f: f.write(f"{clock_of(self.t)} {s}\n")

    # --- runs of workflows, as GitHub starts them
    def flow(self, wf):
        """A workflow's own file, read once ({} = there is none)."""
        if wf not in self.ymls:
            try: self.ymls[wf] = yml(self.root, wf)
            except OSError: self.ymls[wf] = {}
        return self.ymls[wf]
    def start_run(self, wf, event, inputs):
        W = self.world
        if event == "schedule" and not W.private(self.t) and self.t - W.pushed > 60 * 86400: return self.brk("job", "GitHub switched every schedule off: nothing was pushed to the public repository for 60 days")
        r = {"id": 5000000 + len(W.runs), "wf": wf, "event": event, "inputs": inputs, "at": self.t, "start": None, "end": None, "concl": None, "open": 0, "title": self.flow(wf).get("name") or wf}; W.runs.append(r); T = self
        if W.shut(self.t):                                          # no payment method, no budget: GitHub fails each run at once, the repair bot's too
            r.update(start=self.t, end=self.t + 5, concl="failure"); m = W.month(self.t); m["shut"] = m["shut"] or self.t; return self.brk("job", "GitHub started no job: the month's machine money for the private code is used up")
        add = lambda *a, **k: T.queue(Job(r, *a, **k))
        if wf == "pipeline.yml":
            def after(job, code, out):
                if code == 0:
                    if out.get("inbox") != "0": T.queue(Job(r, "owner_inbox", ["dash_drain"], "owner-actions", 10, True))
                    if out.get("slot"): T.queue(Job(r, "produce", ["produce", out["slot"]], "produce", 340, lead=150))
                    if out.get("action", "").startswith("release"): T.queue(Job(r, "release", [out["action"], out.get("episode", "")], "release", 60, lead=60))
            add("tick", ["tick"], "tick", 15, True, 25, after)
        elif wf == "special.yml":
            kind = inputs.get("kind") or ""; g = "special-" + ("compilation" if kind == "compilation" else "film" if kind == "set" else "reel")
            h_ = inputs.get("rehearse") or ""; argv = ["special", "--kind", kind] + (["--rehearse"] if h_ == "true" else ["--rehearse", "--own", h_[4:]] if h_.startswith("own ") else ["--skip-wait"] if inputs.get("skip_wait") == "true" else []) if kind else ["special", "--kind", "special", "--if-due"]
            add("special", argv, g, self.special.get("short_min", 60), False, 170)
        elif wf == "ownmove.yml":      # 1 Jan 2027: the machines that move our paintings, side by side as the file's own matrix says, each a job of its own
            for k in self.flow(wf)["jobs"]["move"]["strategy"]["matrix"]["part"]: add("move", ["ownpart", str(inputs.get("film") or ""), str(k)], "", 60, False, 150)
        elif wf == "kit3d.yml":      # 2 Jan 2027: the machines of our own 3D kit, as the file's own matrix says
            for k in self.flow(wf)["jobs"]["draw"]["strategy"]["matrix"]["part"]: add("draw", ["kit3d", str(inputs.get("film") or ""), str(k)], "", 90, False, 150)
        elif wf == "preprod.yml":
            add("due", ["preprod", "--check"], "", 10, True, 25, lambda job, code, out: T.queue(Job(r, "preprod", ["preprod"], "preprod", 330, lead=150)) if code != 0 or self.last_line(job) == "yes" else None)
        elif wf in ("learn.yml", "trends.yml", "brief.yml"): add("run", [wf[:-4]], "sheet-heavy", 30 if wf == "trends.yml" else 60, False, 120)
        elif wf == "keepalive.yml" and not inputs.get("drill"): r.update(start=self.t + 8, end=self.t + 18, concl="success"); W.pushed = self.t; W.machine_off(W.machine_on(r, "keep", self.t + 8, False), self.t + 18, "success"); self.jobs_run["keepalive/keep"] += 1      # one commit and its push: all this job does
        elif wf == "lookahead.yml" and self.special.get("ahead"):
            s = self.t + 60; j = W.machine_on(r, "ahead", s, False); code = look_ahead(self); e = s + 17 * 60; r.update(start=s, end=e, concl="failure" if code else "success"); W.machine_off(j, e, r["concl"]); self.jobs_run["lookahead/ahead"] += 1      # 17 minutes: its file's own words
            if code: self.brk("job", "lookahead.yml ahead ended red: a check of ours fails on a day still to come", why=self.seen.get("ahead", "")); self.repair(r)
        else: r.update(start=self.t + 30, end=self.t + 60, concl="skipped"); self.seen.setdefault("not_lived", collections.Counter())[f"{wf} {json.dumps(inputs)[:80]}"] += 1      # nothing ran here, so nothing may be believed of it: never a success
    def repair(self, r):
        """repair.yml starts by itself behind a red run of the workflows it names."""
        on = self.flow("repair.yml"); on = (on.get(True) or on.get("on") or {}).get("workflow_run") or {}
        if r["concl"] == "failure" and self.flow(r["wf"]).get("name") in (on.get("workflows") or ()): self.put(self.t + 20, self.start_run, "repair.yml", "workflow_run", {"of": r["wf"]})
    def last_line(self, job):
        try:
            with open(job.log + ".answer" if os.path.exists(job.log + ".answer") else job.log, encoding="utf-8", errors="replace") as f: return ([x.strip() for x in f if x.strip()] or [""])[-1]
        except OSError: return ""

    def queue(self, job):
        r = job.run; r["open"] += 1
        if job.group and job.group in self.busy:
            old = self.wait.get(job.group)
            if old: self.finish_run(old, "cancelled")      # GitHub keeps ONE waiting job a group: the older one is cancelled
            self.wait[job.group] = job; return
        if job.group: self.busy[job.group] = job
        if r["start"] is None: r["start"] = self.t + 8
        self.put(self.t + job.lead, self.launch, job)
    def launch(self, job):
        r = job.run; Y = self.ymls.setdefault(r["wf"], yml(self.root, r["wf"])) if r["wf"].endswith(".yml") else {"jobs": {job.name: {}}}
        work = os.path.join(self.dir, f"j{job.id}"); os.makedirs(work, exist_ok=True); job.work, job.t0 = work, self.t - job.lead; job.log = os.path.join(self.logs, f"{job.id:05d}_{clock_of(self.t).replace(' ', '_').replace(':', '')}_{r['wf'].split('.')[0]}_{job.name}.log"); job.out = os.path.join(work, "out.txt")
        env = env_of(Y, job.name if job.name in Y["jobs"] else "run") if r["wf"].endswith(".yml") else env_of(self.ymls.setdefault("pipeline.yml", yml(self.root, "pipeline.yml")), "tick"); env.update(GITHUB_OUTPUT=job.out, WI_CRASH_FILE=os.path.join(work, "last_error.txt"), GITHUB_RUN_ID=str(r["id"]), GITHUB_REF="refs/heads/main", GITHUB_SHA=sha_of(self.root), GITHUB_RUN_ATTEMPT="1", GITHUB_REPOSITORY="o/r", GH_REPO="o/r", GITHUB_ACTIONS="true", GITHUB_WORKFLOW=r["wf"], SHORT_T0=str(int(job.t0 + 5)), JUDGE_T0=str(int(job.t0 + 5)), PRODUCE_T0=str(int(job.t0 + 5)), SPECIAL_KIND=r["inputs"].get("kind", ""))
        a, b = Pipe(); sys.stdout.flush(); sys.stderr.flush(); pid = os.fork()
        if pid == 0:
            a.close()
            for p in self.procs: p.conn.close()
            try: child(b, self, job, self.t, work, job.log, env)
            finally: os._exit(1)
        b.close(); job.conn, job.pid, job.msg, job.killed = a, pid, None, False; job.real, job.asks, job.hosts, job.began = 0.0, 0, collections.Counter(), self.t; self.procs.append(job); job.box = self.world.machine_on(r, job.name, job.t0, job.slim) if r["wf"].endswith(".yml") else None; self.jobs_run[f"{r['wf'].split('.')[0]}/{job.name}"] += 1; self.pull(job)
    def pull(self, job):
        r0 = REAL["time"]()
        try: job.msg = job.conn.recv()
        except EOFError: job.msg = ("exit", getattr(job, "at", self.t), 143 if job.killed else 137)
        job.at = job.msg[1]; job.real += REAL["time"]() - r0; job.asks += 1
    def serve(self, job):
        self.t = max(self.t, job.at); m = job.msg
        if m[0] == "exit": return self.exit(job, m[2])
        if m[0] == "stage":
            if self.strike(job, None, m[2]): self.lost(job)
            else: job.conn.send(("ok",))
            return self.pull(job)
        if job.killed or job.at > job.t0 + job.timeout * 60:
            if not job.killed: job.killed = "clock"; job.conn.send(("stop",)); job.at += 5; return self.pull(job)
            job.grace = getattr(job, "grace", 0) + 1
            if job.grace > 25: job.conn.send(("die",)); return self.pull(job)
        from tools import livesim_world as W
        job.hosts[(m[3].split("/")[2].split(".")[0] + ("?" if m[2] == "GET" else "!"))] += 1
        self.world.free = job.name == "observer"
        try:
            st, hd, data, wait = self.world.handle(job.at, job, *m[2:])
            hit = self.strike(job, m)
            if hit is True: self.lost(job); return self.pull(job)
            job.conn.send((hit or "ok", st, hd, data, wait))
        except W.Wire as e: job.conn.send(("wire", e.name, 60.0 if "Read" in e.name else 10.0))
        while self.world.dispatched:
            t, wf, inputs, _j = self.world.dispatched.pop(0); self.put(t + 20 + 60 * W.h01("q", t, wf), self.start_run, wf, "workflow_dispatch", inputs)
        self.pull(job)
    def lost(self, job): self.brk("job", f"{job.run['wf']} {job.name}: the machine was lost in the middle (the life's own trouble)", job, own=True); job.killed = True; job.conn.send(("die",))
    def exit(self, job, code):
        self.busy_s += job.real; self.procs.remove(job); job.conn.close(); os.waitpid(job.pid, 0); out = {}
        try:
            with open(job.out, encoding="utf-8") as f: out = dict(x.rstrip("\n").split("=", 1) for x in f if "=" in x)
        except OSError: pass
        crash = os.path.join(job.work, "last_error.txt"); red = code != 0 or os.path.exists(crash)
        if job.killed == "clock":
            with open(job.log, encoding="utf-8", errors="replace") as f: where = next((x.strip()[12:] for x in f if x.startswith("LIVESIM CUT")), "")
            self.brk("job", f"{job.run['wf']} {job.name}: cut by its {job.timeout}-minute clock", job, why=where)
        if red and not job.killed:
            if held := held_for_a_fault(crash): self.brk("held", f"{job.run['wf']} {job.name}: a film was held for a fault that stayed in it", job, why=held)      # a decision of the pipeline's, no crash (28 Dec 2026)
            else: self.brk("job", f"{job.run['wf']} {job.name} ended red", job, why=self.why(job, crash))
        self.say_log(f"{job.run['wf']} {job.name} #{job.id}: {(self.t - job.began) / 60:.1f} min, exit {code}{' RED' if red else ''}, {job.asks} asks, {job.real:.1f} s real, {dict(job.hosts.most_common(6))}")
        shutil.rmtree(job.work, ignore_errors=True); g = job.group
        if job.box: self.world.machine_off(job.box, self.t, "failure" if red else "success")
        if job.then: job.then(job, code, out)
        self.finish_run(job, "failure" if red else "success")
        if g and self.busy.get(g) is job:
            del self.busy[g]; nx = self.wait.pop(g, None)
            if nx: nx.run["open"] -= 1; self.queue(nx)
    def finish_run(self, job, concl):
        r = job.run; r["open"] -= 1; r["concl"] = concl if r["concl"] in (None, "success") else r["concl"]
        if r["open"] <= 0: r["end"] = self.t; self.repair(r) if r["wf"].endswith(".yml") else None
        if concl == "cancelled": self.seen.setdefault("cancelled", collections.Counter())[f"{r['wf']} {job.name}"] += 1
    def why(self, job, crash):
        txt = ""
        for p in (crash, job.log):
            try:
                with open(p, encoding="utf-8", errors="replace") as f: txt = f.read()
            except OSError: continue
            if "Traceback" in txt: break
        fr = re.findall(r'File "[^"]*?((?:whatifs|tools)/[\w/]+\.py)", line (\d+), in (\w+)', txt.split("Traceback")[-1]); last = [x for x in txt.strip().splitlines() if re.match(r"^\w[\w.]*(Error|Exception|Exit|Failed|Dead|Closed|Held|Gone|Interrupt)\b", x)]
        return (f"{fr[-1][0]}:{fr[-1][1]} {fr[-1][2]}: " if fr else "") + (last[-1][:200] if last else txt.strip()[-160:].replace("\n", " "))

    # --- the findings
    def brk(self, kind, what, job=None, why="", own=False):
        k = (kind, re.sub(r"\d{4}-\d\d-\d\d\S*|\b[A-Z]{2,5}\d{6,}\w*|\d+(?:\.\d+)?", "#", what + "|" + why)); b = self.breaks.get(k)
        if b: b["n"] += 1; b["last"] = day_of(self.t); return
        self.breaks[k] = {"day": day_of(self.t), "at": clock_of(self.t), "kind": kind, "what": what, "why": why, "n": 1, "last": day_of(self.t), "log": os.path.basename(job.log) if job is not None and hasattr(job, "log") else "", "own": own}
    def close_day(self, d):
        from tools import livesim_checks as C
        r = {"id": 1, "wf": "observer", "event": "", "inputs": {}, "at": self.t, "start": self.t, "end": None, "concl": None, "open": 1}
        def after(job, code, out):
            try: pr = json.loads(self.last_line(job).split("PROBE ", 1)[1])
            except Exception: pr = {}; self.brk("observer", "the day's figures could not be read", job)
            C.day(self, d, pr); (d + 1) % 5 or self.save()      # a look into the life while it runs
        self.launch(Job(r, "observer", C.probe, lead=0, then=after))

    def save(self):
        """The world's memory as the life left it, for a look afterwards (python -c "import pickle; ...")."""
        import pickle
        w = self.world
        for r in w.runs: r.pop("then", None)
        w.closing(min(self.t, self.end))
        for v in w.videos.values(): v["job"] = getattr(v.get("job"), "id", v.get("job"))
        keep = {k: getattr(w, k) for k in ("tabs", "cols", "videos", "mails", "wa", "runs", "public_log", "paid", "unknown", "issues", "looks", "vars", "roles", "asks", "posts", "bill", "no_price", "machine", "private_from", "gh_budget")}
        keep.update(breaks=self.breaks, lines=self.lines, jobs=self.jobs_run, seen=self.seen, name=self.name, said=self.special["said"], days=self.days, seed=self.seed, code=getattr(self, "code", "?"), resume=RESUME, end=min(self.t, self.end))
        whole = os.environ.get("LIVESIM_WHOLE") == "1"      # the day of a Merge with films half made: the other code takes up everything, orders on their way too (tools/alone60.py goon)
        if whole: keep["more"] = {k: getattr(w, k) for k in ("batches", "jobs", "files", "kv", "uploads", "playlists", "calls", "n")}
        if whole or sum(len(x.get("data") or b"") for x in w.drive.values()) < 5_000_000: keep["drive"] = w.drive      # a life that goes on from this one (--after) finds the folders its cells name
        with open(os.path.join(self.dir, "world.pkl"), "wb") as f: pickle.dump(keep, f)
    def run(self, until=None):
        self.plan(); end = until or self.end
        for tr in self.special.get("troubles", ()):
            t0 = START + tr["day"] * 86400 + tr.get("hour", 0) * 3600; self.put(t0 + 60, self.trouble, tr, True)
            if tr.get("days"): self.put(t0 + 60 + int(tr["days"] * 86400), self.trouble, tr, False)
        while self.heap or self.procs:
            p = min(self.procs, key=lambda x: x.at) if self.procs else None; e = self.heap[0] if self.heap else None
            if e and (p is None or e[0] <= p.at):
                if e[0] >= end and p is None: break
                if e[0] >= end: self.heap.clear(); continue
                heapq.heappop(self.heap); self.t = max(self.t, e[0]); e[2](*e[3])
            else: self.serve(p)
        return self


# ------------------------------------------------------------------ the lives
def steady(lo, hi):
    from tools import livesim_world as W
    return lambda life, w, v, t: int(lo + (hi - lo) * W.h01("views", v["sha"], life.seed))
def _views_b(life, w, v, t):
    if t >= START + 8 * 86400 and not life.seen.get("hit"): life.seen["hit"] = v["film"] or v["sha"][:8]; v["hit"] = True; return 25000      # day 9 of the life: the first Short public on or after it
    return steady(200, 900)(life, w, v, t)
SCRIPTS = {"cold": "15,3,0,11,15,850,1600", "early-hit": "400,25000/1,120", "late-hit": "300,300,300,300+12:25000,300"}      # the three viewers of the watched run 3: five films shown to nobody and then two that are; a hit at once and flops after it; a quiet film that is found on its day 12
def scripted(words):
    """--views: what each public film gets, in the order they go public, the last entry for all that follow. "850" = 850 views by its 48th hour and then nobody; "25000/1" = within one day; "300+12:25000" = 25,000 more from its day 12."""
    s = SCRIPTS.get(words, words); wave = r"(\d+)(?:/(\d+))?"
    if not re.fullmatch(rf"{wave}(\+\d+:{wave})*(,{wave}(\+\d+:{wave})*)*", s): raise SystemExit(f"--views {words}: a number for each film, as 1600,15,300+12:25000, or one of {', '.join(SCRIPTS)}")
    films = [[(int(a or 0), int(n), int(d or 2)) for a, n, d in re.findall(r"(?:(\d+):)?(\d+)(?:/(\d+))?", x)] for x in s.split(",")]
    return lambda life, w, v, t: films[min(len(films), sum(1 for x in w.videos.values() if x.get("public_at"))) - 1]
def _empty_bank(life, on):
    """Every free idea is spent: the bench, the old grid bank and the launch slate's rows (a slate row is spent once its id stands on a Short's row)."""
    w = life.world
    for tab in ("Premise_Bench", "Premises"):
        rows = w.tabs.get(tab) or [[]]; i = rows[0].index("status") if rows[0] else 0; w.enc.pop(tab, None)
        for r in rows[1:]:
            if len(r) > i and r[i] in ("READY", "FRESH", "RESERVE"): r[i] = "USED"
def _untold(life, on):
    """G2: the cell that says how much is loaded on Google is empty (and told again when it heals)."""
    rows = life.world.tabs.get("Settings") or [[]]; k, v = rows[0].index("key"), rows[0].index("value"); life.world.enc.pop("Settings", None)
    for r in rows[1:]:
        if len(r) > v and r[k] == "GEMINI_FUNDED_USD": r[v] = "" if on else "1000"
def _retire(role, tail):
    def do(life, on):
        """The model behind a role leaves the seller's list (its newest name of that line): every call to it answers 404 from this minute."""
        w = life.world
        if on: life.seen["retired"] = [n for n in (x["name"].split("/")[-1] for x in w.google_models()) if tail in n and "tts" not in n and "image" not in n][:1]; w.retired |= set(life.seen["retired"])
        else: w.retired -= set(life.seen.get("retired", ()))
    return do
def tops():
    from whatifs import filmjudge as FJ
    return {t["id"] for t in FJ.load_set()["tops"][:FJ.PUBLISH_TOPS]}
def _gone(life, on):
    if on: life.world.faults["gone"] = {sorted(tops())[0]}
    else: life.world.faults.pop("gone", None)
T = lambda name, day, days=0, hour=0, **k: dict(name=name, day=day, days=days, hour=hour, **k)
# One at a time, each on its own day; days = how long it holds (0 = it strikes once, or it never heals). "--trouble NAME" gives a life with that one alone, never healed.
TROUBLES = [T("mail is down", 2, 1, make=False, set={"mail": 1}), T("the Sheet is slow for an hour in a make", 4, 0, set={"arm": ("make", "slow")}), T("Google asks double from 1 January", 6, 0, set={"google_double": 1}),
            T("the clip maker answers 404", 9, 2, set={"clip404": 1}), T("the picture maker answers 404", 12, 2, set={"picture404": 1}), T("the Claude credit has ended", 15, 3, 0, set={"anthropic": "credit"}),
            T("the voice service has a new version", 19, 2, set={"voice_new": 1}), T("an upload is cut off half-way", 22, 0, set={"cut": 1}), T("the Sheet refuses writes for an hour right behind an upload", 24, 0, set={"arm": ("upload", "nowrite")}),
            T("a job is killed in the middle of a make", 27, 0, set={"arm": ("make", "kill")}), T("a job is killed right behind its upload", 29, 0, set={"arm": ("upload", "kill")}), T("the film judge says no five times", 31, 0, set={"judge_no": {"n": 5, "films": set()}}),
            T("the topic bank is empty", 38, 0, do=_empty_bank), T("the models answer rubbish for a day", 41, 1, set={"rubbish": 1}), T("WhatsApp is down", 43, 2, make=False, set={"wa": 1}), T("Google's monthly cap is reached", 46, 3, set={"gemini": "cap"}),
            T("the prepaid money at Google is zero", 50, 2, set={"gemini": "zero"}), T("the prepaid money at fal is zero", 53, 2, set={"fal_zero": 1}), T("the GitHub key answers 401", 56, 3, set={"github401": 1}),
            T("one of the judge's five top Shorts is gone", 60, 2, do=_gone), T("the film judge's model is retired", 63, 2, do=_retire("gem_pro", "pro")), T("the YouTube sign-in is refused once", 66, 0, set={"yt_once": 1}),
            T("the YouTube sign-in is refused for good", 67, 0, set={"yt_dead": 1})]
ALONE = [T("the whole Google sign-in has ended", 9, 0, set={"google_dead": 1}), T("the film judge's model gives way to a newer one", 9, 0, do=_retire("gem_pro", "pro"), set={"successor": 1}),
         T("Google's balance is not told", 9, 0, do=_untold)]      # YouTube, the Sheet, Drive and Gmail in one: after it nothing else could be seen, so it is no day of life d
# 25 Dec 2026: what is paid must outlive its job. Each is lived alone: --life g --days 4 --day 0 --trouble "<part of its name>"
HARD = [T(f"a job is killed: {what}", 0, 0, make=False, set={"arm": (at_, "kill", n)}) for at_, n, what in (("voice", 0, "its voice has just come"), ("picture", 8, "in the middle of its pictures"), ("clip", 3, "in the middle of its clips"), ("cut", 0, "while its film is put together"))] + [
        T("the disk of a job is full", 0, 0, make=False, set={"arm": ("picture", "full", 8)}), T("the channel's list is six hours late", 0, 0, make=False, set={"yt_list_late": 6 * 3600}),
        T("each card is answered twice", 0, 0, make=False, do=lambda life, on: on and [life.put(life.t + (16 + 24 * d) * 3600, life.queue, Job({"id": 4400000 + d, "wf": "his taps", "event": "", "inputs": {}, "at": life.t, "start": None, "end": None, "concl": None, "open": 0}, "tap", tap_twice, "", 10, True, 0)) for d in range(3)])]
NOES = [T(f"the film judge says no to one film ({i})", day, 0, set={"judge_no": {"n": 1, "films": set()}}) for i, day in enumerate((5, 10, 21, 33, 46, 60), 1)]      # the story road's ordinary losses: one film in ten or so, on known days
OLD_ROAD = {"STORY_ON": "FALSE", "STORY_NEW_TITLE_ON": "FALSE", "FREE_MOTION_ON": "TRUE", "MAKER_LINE_ON": "TRUE", "PROGRAM_UPLOADS_ON": "TRUE"}      # what ships is the story road (24 Dec 2026); a life without "story" names the older one (tools/rehearsal.py has the same four)

AWAY = [(0, 19), (26, 999)]      # a person puts the finished films' files on the channel every evening, but not on six days in a row: then five films wait and no other is made. "forgets": the how manieth film is never put up: after POST_BY_HAND_H hours the pipeline uploads it itself (cell POST_BY_HAND_H)

def cells_of(special):
    """The cells a life begins with, beside what ships."""
    return dict({"STORY_3D_ON": "TRUE"} if special.get("story") else OLD_ROAD, **dict(special.get("cells", ())))

LIVES = {"a": {"said": "quiet: 200 to 900 views a Short", "views": lambda *a: steady(200, 900)(*a)},
         "b": {"said": "one Short takes off at day 9: 25,000 views", "views": _views_b},
         "c": {"said": "no Short over 300 views", "views": lambda *a: steady(20, 300)(*a)},
         "d": {"said": "every trouble of the brief, one at a time", "views": lambda *a: steady(200, 900)(*a), "troubles": TROUBLES},
         # the open rows, row 19 (23 Dec 2026): he is away. "taps": the days on which he answers every card that waits, with its first button; the older lives name none and he answers nothing in them after his Rs 20,000 tap
         "e": {"said": "he taps Resume, and then nothing at all", "views": lambda *a: steady(200, 900)(*a), "taps": 0, "money": "before", "story": True, "short_min": 90},
         "f": {"said": "he answers every card for nine days, and from day 10 nothing", "views": lambda *a: steady(200, 900)(*a), "taps": 10, "person": [(0, 9)], "story": True, "short_min": 90},
         # the story road (24 Dec 2026): what ships since then, his Sheet with nothing helped along; everything else as life a. short_min: special.yml's own clock since that road (the older lives keep the hour they were lived with)
         "g": {"said": "the story road: every Short is a story between people", "views": lambda *a: steady(200, 900)(*a), "story": True, "person": AWAY, "forgets": 6, "short_min": 90, "troubles": NOES},
         "h": {"said": "the story road with the free machines at work; a stranger does not understand two of the first pictures", "views": lambda *a: steady(200, 900)(*a), "story": True, "person": AWAY, "machine": True, "missed": {"read-minds": 1, "boss": 2}, "short_min": 90, "cells": {"FREE_MOTION_ON": "TRUE", "FREE_MOTION_PROOF": "24 Dec 2026 pass livesim"}},
         "i": {"said": "the story road with every trouble of the brief, one at a time", "views": lambda *a: steady(200, 900)(*a), "story": True, "person": AWAY, "short_min": 90, "troubles": TROUBLES},
         "k": {"said": "the story road, a file put up every evening; Google answers every second call with 503 for four days", "views": lambda *a: steady(200, 900)(*a), "story": True, "person": [(0, 999)], "short_min": 90, "troubles": [T("Google is overloaded: every second call", 5, 4, make=False, set={"gemini": "busy"})]},
         "s": {"said": "the short life of the ordinary checks: two troubles", "views": lambda *a: steady(200, 900)(*a), "troubles": [T("the clip maker answers 404", 1, 1, set={"clip404": 1}), T("a job is killed in the middle of a make", 3, 0, set={"arm": ("make", "kill")})]}}


def place(root):
    """The folder whose code lives comes first (its whatifs, its tools); this tool's own parts always come from the folder it lies in."""
    import importlib.util as iu
    sys.path[:] = [root] + [p for p in sys.path if os.path.abspath(p or ".") not in (root, ROOT, HERE)]; me = sys.modules.get("tools.livesim") or sys.modules["__main__"]
    for k in [k for k in sys.modules if k == "tools" or k.startswith("tools.")]: del sys.modules[k]
    import tools; sys.modules["tools.livesim"] = tools.livesim = me
    for n in ("livesim_world", "livesim_words", "livesim_ready", "livesim_film", "livesim_checks", "livesim_sheet"):
        sp = iu.spec_from_file_location("tools." + n, os.path.join(HERE, n + ".py")); m = iu.module_from_spec(sp); sys.modules["tools." + n] = m; sp.loader.exec_module(m); setattr(tools, n, m)


def load(root, workdir):
    """The pipeline's modules, once, on the life's clock (each job is a fork of this untouched copy: a fresh process as on GitHub)."""
    for k in [k for k in os.environ if k.startswith(("WI_", "GH_", "GITHUB_"))]: os.environ.pop(k)
    os.environ["WI_WORK"] = workdir
    place(root)
    import numpy, cv2, requests, PIL.Image, soundfile      # noqa: F401 - their clocks are bound before the life's
    install_clock(); import importlib
    for p in sorted(os.listdir(os.path.join(root, "whatifs"))) + ["org/" + x for x in sorted(os.listdir(os.path.join(root, "whatifs", "org")))]:
        if p.endswith(".py") and not p.endswith("__init__.py") and p != "cli.py":
            try: importlib.import_module("whatifs." + p[:-3].replace("/", "."))
            except ImportError as e: print(f"not loaded: {p} ({e})")
    from whatifs.org import registry as REG, palace as PAL; from whatifs import truth as TR      # three scans of the code's own text are the same in every job: read once here, kept
    def once(mod, name):
        real, kept = getattr(mod, name), {}
        def f(*a, **k):
            q = repr((a, sorted(k.items())))
            if q not in kept: kept[q] = real(*a, **k)
            return copy.deepcopy(kept[q])
        setattr(mod, name, f)
        try: f()
        except Exception as e: print(f"{name} was not read ahead ({type(e).__name__})")
    if not os.path.abspath(TR.__file__).startswith(os.path.join(os.path.abspath(root), "")): raise SystemExit(f"the code that lives is not {root}'s but {TR.__file__}")
    once(REG, "entry_issues"); TR.unread_settings()
    for dp, _dn, fn in os.walk(os.path.join(root, "whatifs")):
        for x in fn:
            if x.endswith(".py"): PAL._defs(os.path.join(dp, x))


def checkout(ref):
    """A git ref's files in a folder of their own (git archive: the working tree is not touched)."""
    d = tempfile.mkdtemp(prefix="livesim_ref_"); a = subprocess.Popen(["git", "-C", ROOT, "archive", ref], stdout=subprocess.PIPE); subprocess.run(["tar", "-x", "-C", d], stdin=a.stdout, check=True)
    if a.wait(): raise SystemExit(f"git archive {ref} failed")
    with open(os.path.join(d, ".livesim_sha"), "w") as f: f.write(subprocess.run(["git", "-C", ROOT, "rev-parse", ref], capture_output=True, text=True).stdout.strip())
    return d

SHA = {}
def sha_of(root):
    """The version a job on GitHub says it runs (GITHUB_SHA): the work that is done once for one Merge is asked by it (cellmoves.first_job)."""
    if root not in SHA:
        p = os.path.join(root, ".livesim_sha"); SHA[root] = open(p).read().strip() if os.path.exists(p) else subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() or "0" * 40
    return SHA[root]


def seed_sheet(money, cells=()):
    """Runs as a job of its own before the life: what stands on his Sheet at the Resume that the code's defaults do not give (the desk's papers of 22 Dec 2026), and the proof rows the paid
    proving runs of that day wrote. His own taps go through the pipeline's own answers."""
    from whatifs import core as C, publicdoor as D, filmjudge as FJ, stillsproof as SP, push as PU, allin as AI, notify as NT
    C.set_setting("OPERATOR_EMAIL", "owner@example.com"); C.set_setting("PREVIEW_ALLOWED_ROLES", "gem_pro"); __import__("whatifs.models").models.discover_models(); C.set_setting("IG_USER_ID", "2"); C.set_setting("FB_PAGE_ID", "1"); C.set_setting("WA_LAST_INBOUND_AT", C.iso())
    C.set_setting("YT_CHANNEL_OURS", "UCours")      # update 2: the id of our channel is written down before its key is used (publish.mark_channel); the code before it does not ask
    for k in ("FAL_FUNDED_USD", "ANTHROPIC_FUNDED_USD"): C.set_setting(k, "")      # his balances are not known here: "not told" (governor.fund_told); an empty balance is a trouble of life d
    C.set_setting("GEMINI_FUNDED_USD", "1000")      # G2 (22 Dec 2026): Google's balance is told and enough - no Short starts without it (publicdoor.google_short); never told is a trouble of its own (ALONE)
    D._put("JUDGE-D", D.CALIBRATED, "pass", {"form": "D", "version": FJ.version(), "mark": 0, "marks": [], "rupees": 0, "run": "livesim"})
    D._put("JUDGE-D-design", FJ.DESIGN_FEATURE, "pass", {"form": "D", "door_version": FJ.version(), "design_version": FJ.design_version(), "marks": "test", "rupees": 0, "run": "livesim"})
    D._put(D.STILLS_EP, D.STILLS_PROOF, "pass", {"version": SP.version(), "marks": "test", "rupees": 0, "run": "livesim"})
    PU.start(); ov = PU._parse(C.S("MONTH_CAP_OVERRIDES")); ov["2027-01"] = "9260"; C.set_setting("MONTH_CAP_OVERRIDES", PU._join(ov))      # the push is on and January's cell says 9260 (WALK_22DEC B1)
    if not AI.says_it() and not str(C.S("BUDGET_ALL_CARD_AT")): AI.card()
    sent = "2026-12-20T15:39:21Z"; C.set_setting("BUDGET_ALL_CARD_AT", sent); row = next((r for r in C.store().rows("Owner_Actions") if r.get("kind") == AI.KIND), None)
    if row: C.store().update("Owner_Actions", "id", row["id"], {"created": sent})
    if money == "after" and row: print("the Rs 20,000 tap:", NT.answer(row["id"], AI.CHOICE, who="dash"))
    C.set_setting("PAUSED", "TRUE"); C.set_setting("PAUSED_UNTIL", "")
    C.set_setting("MIX_LISTEN_ON", "FALSE")      # the stand-in voices are not speech: nobody can listen to them, and no model is fetched here to try
    for k, v in dict(cells).items(): C.set_setting(k, v)      # the cells of this life alone
    print("judge ready:", D.judge_ready("D"), "| caps:", C.S("MONTH_CAP_OVERRIDES"), "| the card:", bool(row))

def resume():
    """His one tap of the base life: Resume, through the dashboard's own answer. Before it he has felt a joined scene (item 1081: publicdoor.felt_lock starts no Short without that word)."""
    from whatifs import caretaker as CT, core as C
    if not C.S("STORY_ON", bool): C.set_setting("SCENE_FELT_OK", "TRUE")      # his own cell stands on FALSE: a story asks for it nowhere, and its life must run without it
    print(CT._policy_answer({}, "RESUME"))


def tap_all():
    """He answers every card that waits for him with its first button that is no link, through the dashboard's own answer (row 19)."""
    from whatifs import notify as NT
    for r in NT.needs():
        v = next((b[1] for b in json.loads(r.get("buttons") or "[]") if not str(b[1]).startswith("http")), "")
        if v: print("he taps", r.get("kind"), v, "->", NT.answer(r["id"], v, who="dash"))

def tap_twice():
    """The same button pressed on the dashboard and, in the same second, on WhatsApp: GitHub runs the two one after another."""
    from whatifs import notify as NT
    for r in NT.needs():
        v = next((b[1] for b in json.loads(r.get("buttons") or "[]") if not str(b[1]).startswith("http")), "")
        for who in ("dash", "wa") if v else (): print("he taps twice", r.get("kind"), v, who, "->", NT.answer(r["id"], v, who=who))

def his_days(life, put):
    """His evenings of a life with "taps": 21:30 India time, from the day of his Resume to the day before he is away."""
    for d in range(life.special.get("taps", 0)): put(START + d * 86400 + 16 * 3600, "setup.yml", "his taps", tap_all)

def files_up(life):
    """The person who puts the finished films' files on the channel, 22:00 India time, on the days of the life on which there is one ("person": first day, last day, both counted from 0)."""
    for a, b in life.special.get("person", ()):
        for d in range(a, min(b, life.days) + 1): life.put(START + d * 86400 + 16 * 3600 + 1800, lambda: life.world.put_up(life.t, life.special.get("forgets", 0)))

BY_HAND = {"learn": ("learn.yml", {}), "trial": ("special.yml", {"kind": "short", "rehearse": "true"}), "own": ("special.yml", {"kind": "short", "rehearse": "own 500"})}      # what the desk starts by hand while he has it paused

def go_on(life, folder):
    """--after: this life begins on the Sheet and the Drive another one left, so that a Merge can be lived: Setup by the older code, then this code's first jobs."""
    import pickle; w = life.world
    with open(os.path.join(folder, "world.pkl"), "rb") as f: old = pickle.load(f)
    w.tabs, w.cols = old["tabs"], dict(old["cols"]); w.sheet_ids = {t: n + 1 for n, t in enumerate(w.tabs)}; w.drive = old.get("drive") or {}; w.born = len(w.drive)
    s = w.tabs["Settings"]; k, v = s[0].index("key"), s[0].index("value")
    for key, x in (life.special.get("cells") or {}).items():
        row = next((r for r in s[1:] if r and r[k] == key), None) or s.append([key] + [""] * (len(s[0]) - 1)) or s[-1]; row += [""] * (len(s[0]) - len(row)); row[v] = str(x)

def by_hand(life, names, after=""):
    """A life without his Resume: the named jobs one after the other, an hour apart from 09:00 on its first day, on a Sheet of its own Setup or on the one of --after."""
    if after: go_on(life, after)
    else:
        mk = lambda t, name, argv: life.put(t, lambda: (life.world.runs.append(r := {"id": 4000000 + len(life.world.runs), "wf": "setup.yml", "event": "workflow_dispatch", "inputs": {}, "at": life.t, "start": None, "end": None, "concl": None, "open": 0}), life.queue(Job(r, name, argv, "", 600))))
        mk(START + 3600, "setup", ["setup"]); mk(START + 2 * 3600, "seed", lambda: seed_sheet(life.money, cells_of(life.special)))
    for n, x in enumerate(names.split(",")): wf, inputs = BY_HAND[x]; life.put(START + (9 + n) * 3600, life.start_run, wf, "workflow_dispatch", inputs)
    return life

def begin(life):
    """Setup, the seed, two learning runs without a clock (his Sheet has had December's monthly work), his Resume: in order, before the first scheduled minute counts."""
    mk = lambda t, wf, name, argv: life.put(t, lambda: (life.world.runs.append(r := {"id": 4000000 + len(life.world.runs), "wf": wf, "event": "workflow_dispatch", "inputs": {}, "at": life.t, "start": None, "end": None, "concl": None, "open": 0}), life.queue(Job(r, name, argv, "", 600))))
    mk(START - 38 * 3600, "setup.yml", "setup", ["setup"]); mk(START - 73 * 1800, "setup.yml", "seed", lambda: seed_sheet(life.money, cells_of(life.special))); mk(START - 33 * 3600, "learn.yml", "warm-up", ["learn"]); mk(START - 9 * 3600, "learn.yml", "warm-up", ["learn"]); mk(RESUME, "setup.yml", "resume", resume); his_days(life, mk); files_up(life)
    return life


def ahead_says(log):
    """The checks that were red, by name, and the rehearsal's last word: what somebody needs who never sees the log."""
    red = re.findall(r"^(?:FAILED|ERROR) (\S+)", log, re.M); last = (log.strip().splitlines() or [""])[-1][:200]; done = re.split(r"^\d+ (?:passed|failed).* in .*$", log, maxsplit=1, flags=re.M)
    return "; ".join(red[:12] + ([f"the free rehearsal ended with: {last}"] if len(done) > 1 and done[1].strip() else [] if red else [last]))

def look_ahead(life):
    """Look Ahead's own two steps on the day it looks at (the last of next month, 19:00 UTC), as its file writes them: programs of their own under Ubuntu's libfaketime, about 17 real minutes. 0 = green."""
    import glob; lib = (sorted(glob.glob("/usr/lib/*/faketime/libfaketimeMT.so.1")) or [""])[0]; D = REAL["datetime"].fromtimestamp(life.t, UTC); y, m = divmod(D.year * 12 + D.month + 1, 12); day = calendar.timegm((y, m + 1, 1, 0, 0, 0)) - 5 * 3600; log_ = os.path.join(life.dir, "look_ahead.log")
    J_ = life.flow("lookahead.yml")["jobs"]["ahead"]; env = {"PATH": life.path, "HOME": life.dir, "LANG": "C.UTF-8", "PYTHONUTF8": "1", "LD_PRELOAD": lib, "FAKETIME": f"{day - REAL['time']():+.0f}", "FAKETIME_DONT_FAKE_MONOTONIC": "1", "NO_FAKE_STAT": "1", "FAKE_UTIME": "0", "WI_CRASH_FILE": os.path.join(life.dir, "ahead_error.txt")}
    with open(log_, "a", encoding="utf-8") as f:
        f.write(f"LOOK AHEAD from {day_of(life.t)} to {clock_of(day)}\n"); f.flush()
        if not lib: life.seen["ahead"] = "libfaketime is not on this machine: nothing was looked at"; f.write(life.seen["ahead"] + "\n"); return 1
        code = max(subprocess.run([sys.executable, "-m", "pytest", *J_["env"]["BITTEN"].split(), "-q"], cwd=life.root, env=env, stdout=f, stderr=f).returncode,
                   subprocess.run([sys.executable, "-m", "whatifs.cli", "rehearsal"], cwd=life.root, env=dict(env, WI_FAKE="1", WI_SMALL="1", WI_WORK=os.path.join(life.dir, "rh")), stdout=f, stderr=f).returncode)
    with open(log_, encoding="utf-8", errors="replace") as f: life.seen["ahead"] = ahead_says(f.read())
    return code


def one(name, days=70, money="after", ref="", out="", backup=False, keep="", seed="1", trouble="", day=9, cells=(), views="", start="", private="", budget=0.0, ahead=False, hand="", after=""):
    """One life from its first setup to its last day; returns it with its breaks, its lines and its world."""
    root = checkout(ref) if ref else ROOT; keep = keep or tempfile.mkdtemp(prefix=f"livesim_{name}_"); wd = os.path.join(keep, "base", "work"); os.makedirs(wd, exist_ok=True)
    if start: begin_on(start)
    t0 = REAL["time"](); load(root, wd); life = Life(name, root, days, money, out, backup, keep, seed); life.world.gh_budget = budget
    if private: life.world.private_from = at(f"{private}T00:00"); life.special["said"] += f"; the code private from {private}"
    if ahead: life.special["ahead"] = True
    life.code = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", ref or "HEAD"], capture_output=True, text=True).stdout.strip() or "?"
    if cells: life.special.update(cells=dict(life.special.get("cells", ()), **{k: v for x in cells for k, v in (json.load(open(x[1:], encoding="utf-8")).items() if x[:1] == "@" else [x.split("=", 1)])}), said=f"{life.special['said']}; cells of this life alone: {', '.join(cells)}")
    if views: life.special.update(views=scripted(views), said=f"{life.special['said']}; views by the script {views}")
    if trouble:
        tr = [x for x in TROUBLES + ALONE + HARD if trouble in x["name"]]
        life.special.update(troubles=[dict(x, day=day + 6 * i, days=0) for i, x in enumerate(tr)], said=f"quiet, with '{trouble}' from day {day} and never healed")
    by_hand(life, hand, after) if hand else begin(life)
    life.run(); print(f"{name}: {REAL['time']() - t0:.0f} s real; {life.dir}"); life.save()
    from tools import livesim_checks as C, livesim_sheet as O
    for p, s in [(os.path.join(life.dir, "sheet.md"), O.sheet(life.dir))] + ([(out, C.table(life)), (os.path.splitext(out)[0] + "_sheet.md", O.sheet(life.dir))] if out else []):      # the table for the desk, the observer's sheet for one who built none of it
        with open(p, "w", encoding="ascii", newline="\n") as f: f.write(s)
    return life

def show(life):
    print(json.dumps(life.jobs_run)); print("unknown roads:", json.dumps(life.world.unknown))
    for b in life.breaks.values(): print(f"{b['at']} | {b['n']} times, last {b['last']} | {b['kind']} | {b['what']} | {b['why']} | {b['log']}" + (" | (the life's own trouble)" if b["own"] else ""))

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--life", default="a", help="a, b, c, d, e (he taps nothing), f (he taps nothing from day 10), g (the story road), h (the same with the free machines), i (the same with every trouble), k (the same with four days of an overloaded Google), 's' (the short life: 10 days, two troubles) or 'all' (a to d side by side, one process each)"); ap.add_argument("--days", type=int, default=0, help="70; the short life 10"); ap.add_argument("--money", default="after", help="before or after his Rs 20,000 tap")
    ap.add_argument("--ref", default="", help="a git ref to live on (else the folder this tool lies in)"); ap.add_argument("--out", default="", help="the table's file ('all': a folder)"); ap.add_argument("--backup", action="store_true", help="the backup clock's tick every 50 minutes beside GitHub's own")
    ap.add_argument("--keep", default="", help="the folder of the life's logs"); ap.add_argument("--seed", default="1"); ap.add_argument("--trouble", default="", help="a life with this trouble alone (part of its name), never healed"); ap.add_argument("--day", type=int, default=9, help="the day of --trouble"); ap.add_argument("--cell", action="append", default=[], metavar="KEY=VALUE", help="a cell of the Sheet that is set otherwise in this life (more than once: more cells; @file.json: all of a file)"); ap.add_argument("--views", default="", help="how many views each film gets: 1600,15,300+12:25000 (see scripted), or cold, early-hit, late-hit"); ap.add_argument("--start", default="", metavar="DAY", help="the life's first day (else 2026-12-26)"); ap.add_argument("--private-from", default="", metavar="DAY", help="from this day the repository is private and GitHub bills its machines"); ap.add_argument("--gh-budget", type=float, default=0.0, help="USD a month GitHub may bill beyond the 12 the plan holds (0 = no payment method: then no job starts)"); ap.add_argument("--ahead", action="store_true", help="Look Ahead runs its real tests on its day (17 real minutes each, Linux with faketime); without it it is listed as not lived")
    ap.add_argument("--by-hand", default="", metavar="JOBS", help="paused, no Resume: " + ", ".join(BY_HAND) + " (one or more, with commas) started by hand on the first day"); ap.add_argument("--after", default="", metavar="FOLDER", help="begin on the Sheet that another life left in its --keep folder: the day of a Merge")
    a = ap.parse_args(argv)
    if os.environ.get("PYTHONHASHSEED") != "0": os.environ["PYTHONHASHSEED"] = "0"; os.execv(sys.executable, [sys.executable, os.path.abspath(__file__)] + (argv or sys.argv[1:]))
    a.days = a.days or (10 if a.life == "s" else 70)
    if a.life == "all":
        base = [sys.executable, os.path.abspath(__file__), "--days", str(a.days), "--money", a.money, "--ref", a.ref, "--seed", a.seed] + ["--backup"] * a.backup + [y for x in a.cell for y in ("--cell", x)] + ["--views", a.views] * bool(a.views) + ["--start", a.start] * bool(a.start) + ["--private-from", a.private_from] * bool(a.private_from) + ["--gh-budget", str(a.gh_budget)] + ["--ahead"] * a.ahead
        ps = [subprocess.Popen(base + ["--life", x] + (["--out", os.path.join(a.out, f"LIVESIM_{x}.md")] if a.out else [])) for x in "abcd"]; return sys.exit(max(p.wait() for p in ps))
    show(one(a.life, a.days, a.money, a.ref, a.out, a.backup, a.keep, a.seed, a.trouble, a.day, a.cell, a.views, a.start, a.private_from, a.gh_budget, a.ahead, a.by_hand, a.after))

if __name__ == "__main__":
    sys.path.insert(0, ROOT); sys.modules["tools.livesim"] = sys.modules["__main__"]; main()
