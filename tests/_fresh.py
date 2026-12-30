"""Every test file starts from the modules as they were first imported (30 Dec 2026).
The suite runs in parts and in four processes at once, so any file may follow any other: a money test that left "orders that are out" behind in governor made six later films
of the same process "over the budget" in one part of twelve, and none of them alone. keep() notes every module's values once; back() puts them back when a test file ends."""
import copy, os, shutil, sys, threading, types
_KEPT = {}; _ENV = {}; _WORK = set()
_LOCAL = type(threading.local()); _SIMPLE = (dict, list, set)
_LEAVE = (types.ModuleType,)


def _mods(): return [(n, m) for n, m in list(sys.modules.items()) if m is not None and (n == "whatifs" or n.startswith("whatifs."))]


def _copy(v):
    try: return copy.deepcopy(v) if len(v) <= 400 else copy.copy(v)
    except Exception: return copy.copy(v)


def _work():
    """The throw-away work folder of this run (tests/conftest.py makes it), or None: nothing else is ever emptied."""
    w = os.environ.get("WI_WORK") or ""; return w if "wi_tests_" in w and os.path.isdir(w) else None


def keep():
    _KEPT.clear(); _ENV.clear(); _ENV.update(os.environ); _WORK.clear(); _WORK.update(os.listdir(_work()) if _work() else ())
    for n, m in _mods():
        rows = {}
        for k, v in list(vars(m).items()):
            if k.startswith("__") or isinstance(v, _LEAVE): continue
            rows[k] = (v, _copy(v) if type(v) in _SIMPLE else dict(v.__dict__) if type(v) is _LOCAL else None)
        _KEPT[n] = rows


def _same(a, b):
    try: return bool(a == b)
    except Exception: return False      # what cannot be compared (pictures) counts as changed and is put back


def back():
    """The names of what had been changed, for a test of this file."""
    done = []
    for n, m in _mods():
        for k, (v, was) in _KEPT.get(n, {}).items():
            if vars(m).get(k, back) is not v: setattr(m, k, v); done.append(f"{n}.{k}")
            if was is None: continue
            now = v.__dict__ if type(v) is _LOCAL else v
            if _same(now, was): continue
            new = _copy(was); done.append(f"{n}.{k}")
            if isinstance(now, list): now[:] = new
            else: now.clear(); now.update(new)
    for k in [k for k in os.environ if k not in _ENV and not k.startswith("PYTEST_")]: del os.environ[k]
    for k, v in _ENV.items():
        if os.environ.get(k) != v and not k.startswith("PYTEST_"): os.environ[k] = v
    w = _work()
    for n in os.listdir(w) if w else ():      # a film's folder of the file before: its cast picture let a later test of the same film's id buy a cover
        if n in _WORK: continue
        p = os.path.join(w, n); shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
    return done
