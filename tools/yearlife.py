"""A coarse year of the pipeline with the real commands, a moved clock and stand-ins (WI_FAKE=1), a visit every six hours, no network. See docs/CURRENT/SYSTEM.md."""
#   python tools/yearlife.py <first day> <last day> <out folder> [films a visit, default 0: no film is made]
# The owner does nothing after Resume. Written to <out>: year.json (exceptions; the shapes of WARN/ERROR lines with the day first seen; tabs, cells and the longest cell
# at each month's end) and sheet.json. About 2 minutes a lived month without films. tools/livesim.py is the detailed life: run it round a date with --start.
import collections, datetime as dt, io, json, os, re, sys, time, traceback, contextlib, socket

first, last, out = sys.argv[1:4]; repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); out = os.path.abspath(out); os.makedirs(out, exist_ok=True)
FILMS = int(sys.argv[4]) if len(sys.argv) > 4 else 0
for k in list(os.environ):
    if k.startswith(("WI_", "GH_", "GITHUB_")): os.environ.pop(k)
for k in ("FAL_KEY", "GEMINI_KEY", "ANTHROPIC_KEY", "PEXELS_KEY"): os.environ[k] = "stand-in-" + k.lower().replace("_", "-")
os.environ.update(WI_FAKE="1", WI_SMALL="1", WI_WORK=os.path.join(out, "work"), TZ="UTC")
sys.path.insert(0, repo); os.chdir(repo)
def _no_net(*a, **k): raise OSError("yearlife: no network")
socket.socket.connect = _no_net; socket.create_connection = _no_net
import numpy, cv2, PIL.Image, requests      # bound before the clock moves
import time_machine
UTC = dt.timezone.utc
d0 = dt.datetime.fromisoformat(first).replace(tzinfo=UTC); d1 = dt.datetime.fromisoformat(last).replace(tzinfo=UTC)
trav = time_machine.travel(d0, tick=False); clock = trav.start()
time.sleep = lambda s: None

from whatifs import core, cli
core.LocalStore.save = lambda self: None      # in memory; written once at the end
ST = core.store(); core.store = lambda: ST
for m in list(sys.modules.values()):
    if getattr(m, "__name__", "").startswith("whatifs") and hasattr(m, "store"): m.store = lambda: ST
import importlib, pkgutil, whatifs
for info in pkgutil.walk_packages(whatifs.__path__, "whatifs."):
    if info.name.endswith("__main__"): continue
    try: mod = importlib.import_module(info.name)
    except Exception as e: print("not loaded", info.name, e); continue
    if hasattr(mod, "store") and callable(mod.store): mod.store = lambda: ST

errors, lines, rows_by_month = {}, collections.Counter(), []
def shape(s): return re.sub(r"\d+", "#", re.sub(r"[0-9a-f]{8,}", "H", s))[:220]
def note(job, e):
    tb = traceback.extract_tb(e.__traceback__); fr = [f for f in tb if "/whatifs/" in f.filename]
    where = f"{fr[-1].filename.split('/whatifs/')[1]}:{fr[-1].lineno} {fr[-1].name}" if fr else "?"
    k = (job, where, shape(f"{type(e).__name__}: {e}")); b = errors.get(k)
    if b: b[0] += 1; b[2] = str(dt.datetime.now(UTC).date())
    else: errors[k] = [1, str(dt.datetime.now(UTC).date()), str(dt.datetime.now(UTC).date())]

first_seen = {}
def run(*argv):
    core._settings_cache = None; buf = io.StringIO(); sys.argv = ["whatifs.cli", *argv]; os.environ.pop("GITHUB_OUTPUT", None)
    os.environ["GITHUB_OUTPUT"] = os.path.join(out, "gh_out")
    open(os.environ["GITHUB_OUTPUT"], "w").close()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf): cli.main()
    except SystemExit as e:
        if e.code not in (0, None): lines[(argv[0], f"exit {e.code}")] += 1
    except Exception as e: note(argv[0], e)
    for x in buf.getvalue().splitlines():
        if re.search(r"\[(WARN|ERROR)\]|Traceback|skipped|crashed|failed", x):
            k = (argv[0], shape(re.sub(r"^\S+ ", "", x))); lines[k] += 1; first_seen.setdefault(k, str(dt.datetime.now(UTC).date()))
    got = dict(x.split("=", 1) for x in open(os.environ["GITHUB_OUTPUT"]).read().splitlines() if "=" in x)
    for m in re.finditer(r"FAKE dispatch special\.yml (\{.*\})", buf.getvalue()):
        try: inp = json.loads(m.group(1))
        except ValueError: inp = {"kind": "short"}
        if inp.get("kind") in ("short", "special", "compilation", "set"): asked.append(inp["kind"])
    return got
asked = []
def films(n=FILMS):
    for kind in asked[:n]:
        t = time.perf_counter(); run("special", "--kind", kind); made[kind] += 1; spent[kind] += time.perf_counter() - t
    asked.clear()
made, spent = collections.Counter(), collections.Counter()

def measure(label):
    tabs = {t: len(r) for t, r in ST.d.items() if r}
    big = max(((len(str(v)), t, c) for t, rr in ST.d.items() for r in rr for c, v in r.items()), default=(0, "", ""))
    cells = sum(n * len(core.TABS.get(t, [])) for t, n in tabs.items()); chars = sum(len(str(v)) for rr in ST.d.values() for r in rr for v in r.values())
    rows_by_month.append({"at": label, "cells": cells, "chars": chars, "maxcell": big, "tabs": tabs,
        "settings_big": sorted(((len(str(r.get("value"))), r.get("key")) for r in ST.rows("Settings")), reverse=True)[:6]})

run("setup")
run("learn")
from tools import livesim as LS
with contextlib.redirect_stdout(io.StringIO()): LS.seed_sheet("after", {"STORY_3D_ON": "TRUE", "MIX_LISTEN_ON": "FALSE"})
core.set_setting("PAUSED", "FALSE"); core.set_setting("PAUSED_UNTIL", "")
day = d0; t_real = time.perf_counter()
while day <= d1:
    for hour, jobs in ((1, ["tick"]), (7, ["tick"]), (10, ["tick", "learn"]), (13, ["tick"]), (19, ["tick"])):
        at = day + dt.timedelta(hours=hour, minutes=7); clock.move_to(at)
        if hour == 10 and day.weekday() == 0: run("trends")
        if hour == 10 and day.day == 1: run("brief")
        for j in jobs:
            got = run(j)
            if j == "tick" and str(got.get("action", "")).startswith("release"): run(got["action"], got.get("episode", ""))
            if j == "tick" and got.get("slot"): lines[("tick", "a long film is asked for (produce): not made here")] += 1
        films()
    nx = day + dt.timedelta(days=1)
    if nx.month != day.month or nx > d1:
        measure(str(day.date())); r = rows_by_month[-1]
        print(day.date(), f"{time.perf_counter() - t_real:.0f}s cells={r['cells']} chars={r['chars']} maxcell={r['maxcell']} errors={len(errors)} made={dict(made)} s={ {k: int(v) for k, v in spent.items()} }", flush=True)
        json.dump({"errors": [[*k, *v] for k, v in errors.items()], "lines": [[*k, v, first_seen.get(k, "")] for k, v in lines.items()], "months": rows_by_month},
                  open(os.path.join(out, "year.json"), "w"), indent=0, default=str)
        json.dump(ST.d, open(os.path.join(out, "sheet.json"), "w"), default=str)
    day = nx
