"""THE EXACT VERSIONS EVERY MACHINE INSTALLS (constraints.txt), made on a fresh machine and proven by listening there. See docs/CURRENT/SYSTEM.md."""
import glob, os, re, subprocess, sys
USAGE = """    python tools/lock.py make OUT        everything requirements.txt and the workflows name, and all it pulls in, as pip chooses it today: OUT/constraints.txt
    python tools/lock_room.py hear WAV   what the pipeline's own speech reader hears in a file; exit 1 when it hears nothing (inside a room: tools/lock_room.py)
    python tools/lock_room.py speak FLAC two seconds of speech by the pipeline's own voice model (the spoken test file)
    python tools/lock.py attempt OUT     once a week (learn.yml, job renew_try, a machine with no key): the newest versions inside our bounds in rooms of their own, the small proof there
    python tools/lock.py settle FOUND    (job renew_settle) only if it was all green the new list goes by the road of the small repairs (when it is switched on), else one dashboard line
    python tools/lock.py renew OUT       both on one machine
    python tools/lock.py due             whether the renewal is due today (Mondays, or no mark of it for eight days)
    python tools/lock.py gate            before a job's first install: the cell LOCK_ON FALSE empties the list on this machine (.github/actions/lock)
make, gate and due need Python's standard library and the one line they run under; only renew's road changes the repository (a branch, Checks, the merge: tools/repair.py's way)."""

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FILE = "constraints.txt"
CPU = "https://download.pytorch.org/whl/cpu"
CLIENT = "modal"      # lives in a folder of its own on the machines, under the same file
SAID = "The old clock strikes seven in the morning."
SPEC = re.compile(r'"([A-Za-z0-9_.\-]+)((?:[<>=!~]=?[^"]*)?)"')
plain = lambda name: re.sub(r"[-_.]+", "-", name).lower()


def lines():
    """[(workflow, the words of one pip install)] of every workflow, comments left out."""
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")) + glob.glob(os.path.join(ROOT, ".github", "actions", "*", "action.yml"))):
        for l in open(f, encoding="utf-8").read().splitlines():
            if l.lstrip().startswith("#"): continue
            out += [(os.path.basename(f), m.strip()) for m in re.findall(r"""pip"?'? install\b((?:"[^"]*"|'[^']*'|[^&;|#"'])*)""", l)]
    return out


def named():
    """{a library: the bounds we give it} from requirements.txt, tools/judge_requirements.txt and every quoted word of a workflow's pip line."""
    got = {}
    for f in ("requirements.txt", os.path.join("tools", "judge_requirements.txt")):
        for l in open(os.path.join(ROOT, f), encoding="utf-8").read().splitlines():
            m = re.match(r"([A-Za-z0-9_.\-]+)(.*)", l.split("#", 1)[0].strip())
            if m: got.setdefault(plain(m[1]), set()).update(x.strip() for x in m[2].split(",") if x.strip())
    for _f, l in lines():
        for name, spec in SPEC.findall(l): got.setdefault(plain(name), set()).update(x.strip() for x in spec.split(",") if x.strip())
        for w in re.sub(r'"[^"]*"|-r \S+|-c \S+|--\S+ (?:https?://\S+|:all:)', "", l).split():
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9_.\-]*", w): got.setdefault(plain(w), set())
    return got


def kept(text=None):
    """{a library: its exact version} of constraints.txt."""
    text = open(os.path.join(ROOT, FILE), encoding="utf-8").read() if text is None else text
    return {plain(m[1]): m[2] for l in text.splitlines() if (m := re.match(r"([A-Za-z0-9_.\-]+)==(\S+)", l))}


# WHAT A JOB'S PYTHON NEEDS (Job 114, 1 Jan 2027): read from the code, every import of the file a job runs (inside functions too) and every import at the top of
# each of our modules it loads, so that no job's own install line can lack a library and no film wait for a run to find it
IMPORTS = {"PIL": "pillow", "cv2": "opencv-python-headless", "numpy": "numpy", "requests": "requests", "urllib3": "urllib3", "yaml": "pyyaml", "docx": "python-docx",
           "cryptography": "cryptography", "soundfile": "soundfile", "pytest": "pytest", "xdist": "pytest-xdist", "time_machine": "time-machine", "packaging": "packaging",
           "faster_whisper": "faster-whisper", "av": "av", "torch": "torch", "kokoro": "kokoro", "transformers": "transformers", "onnxruntime": "onnxruntime", "onnx": "onnx",
           "huggingface_hub": "huggingface-hub", "skia": "skia-python", "dill": "dill", "modal": "modal"}
PULLED = {"pytest": {"packaging"}, "transformers": {"huggingface-hub", "pyyaml", "packaging", "numpy", "requests"}, "faster-whisper": {"av", "huggingface-hub", "onnxruntime"},
          "kokoro": {"torch", "transformers", "huggingface-hub", "numpy"}, "requests": {"urllib3"}, "pytest-xdist": {"pytest"}}      # what a library brings that our code imports (tools/lock.py prove reads it from the machine)
RENTED = {"cloud_motion", "infer", "takepick", "diffusers", "imageio"}      # names imported only inside the rented machines' own images
_STD = set(sys.stdlib_module_names); _PARSED = {}
LATE_HERE = {"cryptography": "whatifs/dash.py"}      # a late import whose every caller runs in the jobs whose own lines carry it (the sealed taps and the clock's letter: tick, inbox, dashboard, WhatsApp)


def jobs():
    """[(workflow, job name, the job)] of every job of every workflow."""
    import yaml
    return [(os.path.basename(f), n, j) for f in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")))
            for n, j in (yaml.safe_load(open(f, encoding="utf-8")).get("jobs") or {}).items()]


def _text(job): return "\n".join(str(s.get("run") or "") for s in job.get("steps") or [])


def gives(job):
    """The libraries a job's own install lines give its Python, with what they bring that our code imports."""
    got = set()
    for l in re.findall(r"""pip"?'? install\b((?:"[^"]*"|'[^']*'|[^&;|#\n"'])*)""", _text(job)):
        for f in re.findall(r"-r\s+(\S+)", l):
            if not os.path.exists(os.path.join(ROOT, f)): continue      # a list the job writes itself (the monthly look's dry run)
            for r in open(os.path.join(ROOT, f), encoding="utf-8").read().splitlines():
                if m := re.match(r"([A-Za-z0-9_.\-]+)", r.split("#", 1)[0].strip()): got.add(plain(m[1]))
        got |= {plain(n) for n, _s in SPEC.findall(l)}
        got |= {plain(w) for w in re.sub(r'"[^"]*"|-r \S+|-c \S+|--\S+ (?:https?://\S+|:all:)|--\S+', "", l).split() if re.fullmatch(r"[A-Za-z][A-Za-z0-9_.\-]*", w)}
    while more := {p for g in got for p in PULLED.get(g, ())} - got: got |= more
    return got


def entries(job):
    """The files of ours a job's Python runs: a module, a script, an inline script (as its text), or the tests pytest reads."""
    text, out = _text(job), []
    for m in re.finditer(r"(?<![\w/$.-])python3? +(?:-m +([\w.]+)|(-) +<<'?(\w+)'?|([\w./-]+\.py))([^\n;&|]*)", text):
        mod, _dash, eof, path, rest = m.groups()
        if mod == "venv": continue
        if mod == "pytest": out += ["tests/conftest.py"] + (re.findall(r"tests/[\w/]+\.py", rest) or sorted(os.path.relpath(f, ROOT).replace(os.sep, "/") for f in glob.glob(os.path.join(ROOT, "tests", "test_*.py"))))
        elif mod == "whatifs.cli": out.append(("cli", (rest.split() or ["tick"])[0].strip("'\"")))
        elif mod: out.append(_file(mod) or mod)
        elif eof: out.append(("inline", text[m.end():].split("\n", 1)[1].split("\n" + eof)[0] if "\n" + eof in text[m.end():] else ""))
        else: out.append(path)
    for f in [e for e in out if isinstance(e, str) and e.endswith(".py") and os.path.exists(os.path.join(ROOT, e))]:
        if re.search(r'"-m", "py' + 'test"', open(os.path.join(ROOT, f), encoding="utf-8").read()) and "tests/conftest.py" not in out:      # a program of ours that starts the tests itself (tools/bitten.py)
            out += ["tests/conftest.py"] + sorted(os.path.relpath(g, ROOT).replace(os.sep, "/") for g in glob.glob(os.path.join(ROOT, "tests", "test_*.py")))
    return out


def _file(mod):
    for p in (mod.replace(".", "/") + ".py", mod.replace(".", "/") + "/__init__.py"):
        if os.path.exists(os.path.join(ROOT, p)): return p


def _cli(cmd):
    """The imports of whatifs/cli.py that the command reaches: those outside every branch of another command, and those of the helpers it calls."""
    import ast
    tree = ast.parse(open(os.path.join(ROOT, "whatifs", "cli.py"), encoding="utf-8").read()); defs = {d.name: d for d in tree.body if isinstance(d, ast.FunctionDef)}
    keep, todo, done = [n for n in tree.body if not isinstance(n, ast.FunctionDef)], ["main"], set()
    def mine(test):      # None: not a test of the command; else whether it picks this command
        tests = [c for c in ast.walk(test) if isinstance(c, ast.Compare) and isinstance(c.left, ast.Name) and c.left.id == "cmd"]
        if not tests or any(isinstance(o, (ast.NotEq, ast.NotIn)) for c in tests for o in c.ops): return None
        return any(cmd == k.value for c in tests for k in ast.walk(c) if isinstance(k, ast.Constant))
    def walk(n):
        if isinstance(n, ast.If) and (m := mine(n.test)) is not None:
            if m: [walk(c) for c in n.body]
            [walk(c) for c in n.orelse if isinstance(c, ast.If)]; return
        if isinstance(n, (ast.Import, ast.ImportFrom)): keep.append(n)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in defs: todo.append(n.func.id)
        for c in ast.iter_child_nodes(n): walk(c)
    while todo:
        if (f := todo.pop()) in done: continue
        done.add(f); [walk(c) for c in defs[f].body]
    return ast.unparse(ast.Module(body=[ast.fix_missing_locations(k) for k in keep if isinstance(k, (ast.Import, ast.ImportFrom))] +
                                       [k for k in keep if not isinstance(k, (ast.Import, ast.ImportFrom, ast.Expr, ast.Assign))][:0], type_ignores=[]))


def _imports(src, where, whole=False):
    """[(module, late, guarded, line)] of a file: late = inside a function, guarded = inside a try (a machine without it is quiet by design). The rented machines' side of a
    file (the else of `if __package__`) is left out, and a module's own script part unless it is the file the job runs (whole)."""
    if (src, where) not in _PARSED: _PARSED[(src, where)] = list(_walk(__import__("ast").parse(src), os.path.dirname(where).replace("/", "."), False, False, False))
    return [(n, late, g, l) for n, late, g, l, main in _PARSED[(src, where)] if whole or not main]


def _walk(node, pkg, late, guarded, main):
    import ast
    for n in ast.iter_child_nodes(node):
        if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) == "import_module" and n.args and isinstance(n.args[0], ast.BinOp) \
                and getattr(n.args[0].left, "value", "") == "whatifs.": yield "whatifs.*", late, guarded, n.lineno, main      # every module of ours, one by one (tests/conftest.py)
        elif isinstance(n, ast.Import): yield from ((a.name, late, guarded, n.lineno, main) for a in n.names)
        elif isinstance(n, ast.ImportFrom):
            base = n.module or ""
            if n.level: base = ".".join(pkg.split(".")[:len(pkg.split(".")) - n.level + 1] + ([base] if base else []))
            yield from ((f"{base}.{a.name}" if _file(f"{base}.{a.name}") else base, late, guarded, n.lineno, main) for a in n.names)
        if isinstance(n, ast.If) and "__package__" in ast.unparse(n.test):
            for c in n.body: yield from _walk(ast.Module(body=[c], type_ignores=[]), pkg, late, guarded, main)
            continue      # the else: the file as it lies on a rented machine
        if isinstance(n, ast.If) and "__main__" in ast.unparse(n.test):
            yield from _walk(n, pkg, late, guarded, True); continue
        yield from _walk(n, pkg, late or isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)), guarded or isinstance(n, ast.Try), main)


def needs(files, deep=False):
    """{a library's import name: the first file:line that needs it} of what a job runs: every import of the files it runs (late too), and the top imports of every module of ours they load;
    deep: the late ones of those modules too (a job that installs the whole film's list must have all of them)."""
    todo, seen, out = [(f, True) for f in files], set(), {}
    while todo:
        f, whole = todo.pop(0)
        if (f if isinstance(f, str) else id(f), whole) in seen: continue
        seen.add((f if isinstance(f, str) else id(f), whole))
        if isinstance(f, tuple) and f[0] == "cli": src, where = _cli(f[1]), "whatifs/cli.py"
        elif isinstance(f, tuple): src, where = f[1], "inline.py"
        elif os.path.exists(os.path.join(ROOT, f)): src, where = open(os.path.join(ROOT, f), encoding="utf-8").read(), f
        else: continue
        for name, late, guarded, line in _imports(src, where, whole):
            top = name.split(".")[0]
            if late and not whole or top in _STD or top == "__future__": continue
            if name == "whatifs.*": todo += [(f"whatifs/{g}", deep) for g in sorted(os.listdir(os.path.join(ROOT, "whatifs"))) if g.endswith(".py") and not g.startswith("__")]
            elif top in ("whatifs", "tools", "tests") or _file("tests." + name):
                if (p := _file(name) or _file("tests." + name)): todo.append((p, deep))
            elif not guarded: out.setdefault(top, f"{where}:{line}")
    return out


@__import__("functools").lru_cache(maxsize=None)
def _late_here(imp):
    """True when every import of the library in our code is a late one inside the one file LATE_HERE names for it."""
    if imp not in LATE_HERE: return False
    sites = [(f, late) for f in glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True) + glob.glob(os.path.join(ROOT, "tools", "*.py"))
             for name, late, _g, _l in _imports(open(f, encoding="utf-8").read(), os.path.relpath(f, ROOT).replace(os.sep, "/"), True) if name.split(".")[0] == imp]
    return bool(sites) and all(late and os.path.relpath(f, ROOT).replace(os.sep, "/") == LATE_HERE[imp] for f, late in sites)


def unmet():
    """[what a job's Python imports that its own install lines do not give, or give without an exact version] for EVERY job of EVERY workflow. A job that installs the whole
    film's list (requirements.txt) must give the late imports of every module it loads too; a job with its own short line is run import by import in tests/test_job_imports.py."""
    bad, kept_ = [], kept()
    for wf, name, job in jobs():
        g = gives(job); whole = bool(re.search(r"-r\s+requirements\.txt", _text(job)))
        for imp, at in needs(entries(job), deep=whole).items():
            dist = IMPORTS.get(imp)
            if imp in RENTED: continue
            if dist is None: bad.append(f"{wf} {name}: {imp} ({at}) - name its library in tools/lock.py IMPORTS")
            elif dist not in g and not (whole and _late_here(imp)): bad.append(f"{wf} {name}: {at} imports {imp}, and the job's own install lines do not give {dist}")
            elif dist in g and dist not in kept_: bad.append(f"{wf} {name}: {dist} has no exact version in {FILE}")
    return bad


OFF = ("FALSE", "NO", "0", "OFF")


def _cell():
    """LOCK_ON as the Sheet holds it (whatifs.core reads it; requests is the one library that needs)."""
    sys.path.insert(0, ROOT); from whatifs.core import S
    return str(S("LOCK_ON") or "TRUE")


def _pip(*a): _run(sys.executable, "-m", "pip", "install", "-q", *a)


def gate(path=None):
    """LOCK_ON (Job 114 item 3), before a job's first install: FALSE empties the list on this machine alone and takes the newest requests inside our bounds, so the machine
    installs exactly as before 1 January 2027. TRUE, no Sheet here, or no answer: the list stands. Returns whether it stands."""
    path = path or os.path.join(ROOT, FILE)
    if not os.environ.get("SHEET_ID"): print("LOCK_ON is not read on this machine (no Sheet): the exact versions are installed", flush=True); return True
    try: v = _cell()
    except Exception as e: print(f"LOCK_ON could not be read ({type(e).__name__}): the exact versions are installed", flush=True); return True
    if str(v).strip().upper() not in OFF: print("LOCK_ON: the exact versions are installed", flush=True); return True
    head = open(path, encoding="utf-8").read().splitlines()[:1]
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write("".join(l + "\n" for l in head))
    if os.path.abspath(path) == os.path.join(ROOT, FILE): subprocess.run(["git", "update-index", "--skip-worktree", FILE], cwd=ROOT, check=False)      # no commit of this machine (a repair, the builder) carries the emptied list
    _pip("--upgrade", "--upgrade-strategy", "eager", "requests>=2.31,<3"); print("::notice::LOCK_ON is FALSE: this machine installs the newest version inside our bounds, as before 1 January 2027", flush=True); return False


def _run(*a, **k): print("$", " ".join(a)[:300], flush=True); return subprocess.run(list(a), check=True, text=True, **k)


def _clean():
    """What a room's programs may see of the machine: no key, no token (a library nobody has proven runs there)."""
    return {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "RUNNER_TEMP", "HF_HOME", "XDG_CACHE_HOME", "PIP_CACHE_DIR")}


def _room(at, python=sys.executable): _run(python, "-m", "venv", at); return os.path.join(at, "bin", "python")


def _freeze(py):
    got = {}
    for l in _run(py, "-m", "pip", "freeze", "--all", stdout=subprocess.PIPE).stdout.splitlines():
        if m := re.match(r"([A-Za-z0-9_.\-]+)==(\S+)", l): got[plain(m[1])] = m[2].split("+")[0]
        else: print("not by its number:", l, flush=True)
    got.pop("pip", None); return got


def make(out, pin=None):
    """Installs as a film's machine does, in a room of its own, and writes down what came. The client of the rented machines goes into a second room under the same versions.
    pin: a list whose versions the room must take (a try of the renewal); without it pip chooses the newest inside our bounds."""
    os.makedirs(out, exist_ok=True); all_ = named(); spec = lambda n: n + ",".join(sorted(all_[n])); tmp = out; py = _room(os.path.join(tmp, "film")); c = ["-c", pin] if pin else []; e = _clean()
    _run(py, "-m", "pip", "install", "-q", spec("torch"), "--index-url", CPU, *c, env=e)
    _run(py, "-m", "pip", "install", "-q", "--prefer-binary", "-r", os.path.join(ROOT, "requirements.txt"), *[spec(n) for n in sorted(all_) if n not in ("torch", CLIENT)], *c, env=e)
    got = _freeze(py); first = os.path.join(out, "film_only.txt"); _write(first, got)
    two = _room(os.path.join(tmp, "client")); _run(two, "-m", "pip", "install", "-q", spec(CLIENT), "-c", first, *c, env=e); more = _freeze(two)
    if bad := {n: (got[n], v) for n, v in more.items() if n in got and got[n] != v and n != "setuptools"}: sys.exit(f"the client wants other versions: {bad}")
    got = {**more, **got}; _write(os.path.join(out, FILE), got)
    print(f"{len(got)} libraries; {len([n for n in got if n not in all_])} of them nobody had named", flush=True); return py


def _write(path, got):
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write("# The exact version of everything our machines install, direct or pulled in (Python 3.11). Made by tools/lock.py make on a fresh machine; never by hand.\n" + "".join(f"{n}=={got[n]}\n" for n in sorted(got)))


# THE LIST RENEWS ITSELF (Job 114 item 2, 1 Jan 2027): once a week the newest versions inside our bounds are tried in rooms of their own, with the small proof of a film's
# machine; the list changes only when all of it is green, and only by the road the program takes for its own small repairs. Never a mail, never a card, never a film held.
WAITS = "LOCK_WAITS"      # the dashboard's one line (dash._health), written here alone
PROOF = ("imports", "picture", "sound", "film", "rehearsal")
SPOKEN = os.path.join(ROOT, "tests", "data", "spoken_2s.flac")
PICTURE = ("import sys, cv2, numpy as np\nfrom PIL import Image, ImageDraw\nim = Image.new('RGB', (64, 48), (20, 30, 40)); ImageDraw.Draw(im).ellipse((8, 8, 40, 40), fill=(200, 180, 0))\n"
           "im.save(sys.argv[1]); a = cv2.imread(sys.argv[1]); assert a is not None and a.shape == (48, 64, 3) and int(a[24, 24].sum()) > 300, 'the picture did not come back'")
FILM = ("import os, subprocess, sys, cv2, numpy as np\nd = sys.argv[1]; parts = []\nfor k, c in enumerate(((0, 0, 200), (0, 200, 0))):\n"
        "    p = os.path.join(d, f'part{k}.mp4'); w = cv2.VideoWriter(p, cv2.VideoWriter_fourcc(*'mp4v'), 25, (64, 48))\n"
        "    for _ in range(25): w.write(np.full((48, 64, 3), c, np.uint8))\n    w.release(); parts.append(p)\n"
        "open(os.path.join(d, 'parts.txt'), 'w').write(''.join(f\"file '{p}'\\n\" for p in parts)); out = os.path.join(d, 'joined.mp4')\n"
        "subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(d, 'parts.txt'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', out], check=True, timeout=300)\n"
        "s = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], capture_output=True, text=True, check=True).stdout)\n"
        "assert 1.9 <= s <= 2.1, f'the joined film is {s} s'")


def _sh(args, timeout=900, **k):
    """(it ran well, all it said) of one command."""
    try: p = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=ROOT, **k); return p.returncode == 0, p.stdout + p.stderr
    except subprocess.TimeoutExpired: return False, f"it did not end within {timeout} s"


def proof(py, work):
    """[what failed] of the small proof in a room: every library our code imports that the room has, one picture written and read, two seconds of speech read by the
    speech reader, one film of two seconds joined, the free rehearsal. Nothing is paid: the rehearsal runs with its fake answers."""
    os.makedirs(work, exist_ok=True); there = _freeze(py)
    env = dict(_clean(), WI_FAKE="1", WI_SMALL="1", WI_WORK=os.path.join(work, "rh"), PYTHONPATH=ROOT)      # a proof reads no key and writes no Sheet
    steps = {"imports": [py, "-c", "import importlib, sys\nfor n in sys.argv[1:]: importlib.import_module(n)", *sorted(i for i, d in IMPORTS.items() if d in there)],
             "picture": [py, "-c", PICTURE, os.path.join(work, "one.png")], "sound": [py, os.path.join(ROOT, "tools", "lock_room.py"), "hear", SPOKEN],
             "film": [py, "-c", FILM, work], "rehearsal": [py, "-m", "whatifs.cli", "rehearsal"]}
    bad = []
    for k in PROOF:
        ok, said = _sh(steps[k], timeout=5400 if k == "rehearsal" else 900, env=env); print(f"proof {k}:", "green" if ok else "RED", flush=True)
        if not ok: bad.append(f"{k} ({(said.strip().splitlines() or ['no word'])[-1][:140]})")
    return bad


def _num(v): return tuple(int(x) for x in re.findall(r"\d+", v)[:4])


def _fits(v, bounds):
    """Whether a version stands inside our bounds (>=, <=, <, >, ==, !=), read as numbers."""
    for b in bounds:
        m = re.fullmatch(r"(>=|<=|==|!=|<|>|~=)\s*(\S+)", b.strip())
        if not m: continue
        a, w = _num(v), _num(m[2]); op = m[1]
        if op == ">=" and a < w or op == "<=" and a > w or op == "<" and a >= w or op == ">" and a <= w or op == "==" and a != w or op == "!=" and a == w: return False
    return True


def nearest(old, versions, bounds=()):
    """The versions to try for a library whose exact one is gone, nearest first (the next newer one before the next older one at the same distance), inside our bounds."""
    vs = sorted({v for v in versions if v != old and _fits(v, bounds) and re.fullmatch(r"[\d.]+", v)}, key=_num); at = sum(_num(v) < _num(old) for v in vs)
    return sorted(vs, key=lambda v: (at - vs.index(v) - 1 if _num(v) < _num(old) else vs.index(v) - at, _num(v) < _num(old)))


def _versions(name):
    """The versions the index gives today (pip's own word)."""
    ok, said = _sh([sys.executable, "-m", "pip", "index", "versions", name] + (["--index-url", CPU] if name == "torch" else []), timeout=120)
    m = re.search(r"Available versions:\s*(.+)", said); return [v.strip() for v in m[1].split(",")] if ok and m else []


def had(old):
    """The libraries of the list whose exact version the index no longer gives (taken back), found one at a time from pip's own words."""
    gone, rest, tmp = [], {n: v for n, v in old.items() if n != "torch"}, os.path.join(os.environ.get("RUNNER_TEMP") or "/tmp", "lock_had.txt")
    for _ in range(12):
        _write(tmp, rest); ok, said = _sh([sys.executable, "-m", "pip", "install", "-q", "--dry-run", "--ignore-installed", "--no-deps", "-r", tmp], timeout=600)
        m = re.search(r"No matching distribution found for ([A-Za-z0-9_.\-]+)==", said)
        if ok or not m: break
        gone.append(plain(m[1])); rest.pop(plain(m[1]), None)
    if "torch" in old:
        ok, said = _sh([sys.executable, "-m", "pip", "install", "-q", "--dry-run", "--ignore-installed", "--no-deps", f"torch=={old['torch']}", "--index-url", CPU], timeout=600)
        if not ok and "No matching distribution" in said: gone.append("torch")
    return gone


def _text_of(got): return "# The exact version of everything our machines install, direct or pulled in (Python 3.11). Made by tools/lock.py make on a fresh machine; never by hand.\n" + "".join(f"{n}=={got[n]}\n" for n in sorted(got))


def _changes(old, new): return [f"{n} {old.get(n, '-')} -> {new.get(n, '-')}" for n in sorted(set(old) | set(new)) if old.get(n) != new.get(n)]


def _on(key, default="TRUE"):
    try:
        sys.path.insert(0, ROOT); from whatifs.core import S
        return str(S(key) or default).strip().upper() not in OFF
    except Exception as e: print(f"{key} could not be read ({type(e).__name__})", flush=True); return default not in OFF


def _say(line):
    """The dashboard's one line: written only when it changes (an empty one when nothing waits). Never a mail, never a card."""
    sys.path.insert(0, ROOT); from whatifs.core import S, set_setting
    if str(S(WAITS) or "") != line: set_setting(WAITS, line)


def _mark(how):
    try:
        sys.path.insert(0, ROOT); from whatifs import decided as DC; DC.mark("LOCK_ON", "", {"list": how})
    except Exception as e: print("the renewal's mark was not written:", type(e).__name__, flush=True)


def due(now=None):
    """Mondays, or when the renewal left no mark for eight days (its first week too)."""
    import datetime as dt
    now = now or dt.datetime.now(dt.timezone.utc)
    if now.weekday() == 0: return True
    try:
        sys.path.insert(0, ROOT); from whatifs.core import store
        since = (now - dt.timedelta(days=8)).strftime("%Y-%m-%dT%H:%M:%SZ")
        return not [r for r in store().rows("Decided_Traces") if r.get("id") == "LOCK_ON" and str(r.get("ts") or "") >= since]
    except Exception as e: print("the renewal's last mark could not be read:", type(e).__name__, flush=True); return False


def road(text, changes):
    """The road the program takes for its own small repairs (tools/repair.py): a branch, the whole suite on Checks, the merge; only while AUTO_MERGE_REPAIRS is TRUE.
    True when the new list is merged; None while the road is switched off; False when it was tried and did not take the list. Either way the old list stays."""
    from tools import repair as REP
    if str(REP._setting("AUTO_MERGE_REPAIRS", "FALSE")).strip().upper() not in ("TRUE", "YES", "1", "ON"): return None
    import time
    br = f"lock-renew-{time.strftime('%Y%m%d%H%M')}"; git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, check=False).returncode == 0
    if not git("checkout", "-b", br): return False
    with open(os.path.join(ROOT, FILE), "w", encoding="utf-8", newline="\n") as f: f.write(text)
    if not (git("-c", "user.name=repair-bot", "-c", "user.email=bot@users.noreply.github.com", "commit", "-am", "renew constraints.txt: " + ", ".join(changes)[:200]) and git("push", "origin", br)): return False
    if not REP._suite_green(br): git("push", "origin", "--delete", br); return False
    subprocess.run(["gh", "pr", "create", "--title", "Renew constraints.txt", "--head", br, "--body", "The weekly renewal (tools/lock.py renew): the newest versions inside our bounds passed the "
                    "small proof (imports, a picture, the speech reader, a joined film, the free rehearsal) and the whole suite.\n\n" + "\n".join(changes[:60])], cwd=ROOT, check=False)
    if subprocess.run(["gh", "pr", "merge", br, "--squash", "--delete-branch"], cwd=ROOT, check=False).returncode: git("push", "origin", "--delete", br); return False
    return True


def attempt(out):
    """The side that runs the newest, unproven code (the machine holds no key: learn.yml job renew_try): the newest versions inside our bounds in rooms of their own, the
    small proof there; a version of today's list that is gone (taken back): that library alone goes to its nearest version that passes. Returns what it found."""
    old, got, why, new = kept(), None, "", {}
    try: py = make(os.path.join(out, "newest")); new = kept(open(os.path.join(out, "newest", FILE), encoding="utf-8").read())
    except (subprocess.CalledProcessError, SystemExit) as e: py, why = None, f"the newest versions do not install together ({str(e)[:100]})"
    if py and new != old:
        bad = proof(py, os.path.join(out, "newest", "proof")); got = None if bad else new; why = why or (f"their proof failed: {bad[0]}" if bad else "")
    gone = [] if got else had(old); bounds = named()
    if gone and not got:
        trial = dict(old)
        for name in gone:
            for k, v in enumerate(nearest(old.get(name, ""), _versions(name), sorted(bounds.get(name, ())))[:3]):
                room = os.path.join(out, f"try-{name}-{k}"); os.makedirs(room, exist_ok=True); pin = os.path.join(room, "pin.txt"); _write(pin, {**{n: x for n, x in trial.items() if n != name}, name: v})
                try: py2 = make(room, pin)
                except (subprocess.CalledProcessError, SystemExit): continue
                if not proof(py2, os.path.join(room, "proof")): trial[name] = v; break
            else: why = f"{name} {old.get(name)} is gone and no version near it passes"; trial = None; break
        got = trial
    return {"proven": bool(got and got != old), "text": _text_of(got) if got else "", "changes": _changes(old, got or new), "why": why, "gone": gone}


def settle(found):
    """The side with the Sheet and the road (learn.yml job renew_settle), which runs none of the new code: a proven list goes by the road of the small repairs (when it is
    switched on); else the old list stays and ONE line waits on the dashboard. Returns what became of the list."""
    changes, why = found.get("changes") or [], found.get("why") or ""
    if found.get("proven"):
        went = road(found["text"], changes)
        if went: _say(""); _mark("renewed"); return "renewed"
        why = why or ("proven, and the road of the small repairs is switched off (AUTO_MERGE_REPAIRS)" if went is None else "proven, and the road of the small repairs did not take it (its checks or its merge)")
    more = f" and {len(changes) - 5} more" if len(changes) > 5 else ""
    _say((f"newer versions wait: {', '.join(changes[:5])}{more} ({why})" if changes else f"newer versions wait: {why}" if why and found.get("gone") else "")[:300])
    _mark("kept"); return "kept"


def renew(out):
    """Once a week, both sides on one machine (a hand run, the tests): LOCK_ON FALSE keeps no list, so none is renewed."""
    if not _on("LOCK_ON"): print("LOCK_ON is FALSE: no list is kept, so none is renewed", flush=True); return "off"
    return settle(attempt(out))


if __name__ == "__main__":
    do, at = (sys.argv[1:] + ["", ""])[:2]
    if do == "make": make(at)
    elif do == "renew": print("renewal:", renew(at or os.path.join(os.environ.get("RUNNER_TEMP") or "/tmp", "renew")), flush=True)
    elif do == "attempt":
        import json
        os.makedirs(at, exist_ok=True); found = attempt(at); json.dump(found, open(os.path.join(at, "found.json"), "w", encoding="utf-8")); print("found:", found["proven"], found["changes"][:5], found["why"], flush=True)
    elif do == "settle":
        import json
        print("renewal:", settle(json.load(open(at, encoding="utf-8"))), flush=True)
    elif do == "due": print("due=" + ("yes" if due() and _on("LOCK_ON") else "no"), flush=True)
    elif do == "gate": gate()
    else: sys.exit(USAGE)
