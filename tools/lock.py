"""THE EXACT VERSIONS EVERY MACHINE INSTALLS (constraints.txt), made on a fresh machine and proven by listening there. See docs/CURRENT/SYSTEM.md.
    python tools/lock.py make OUT        everything requirements.txt and the workflows name, and all it pulls in, as pip chooses it today: OUT/constraints.txt
    python tools/lock.py hear WAV        what the pipeline's own speech reader hears in a file; exit 1 when it hears nothing
    python tools/lock.py speak FLAC      two seconds of speech by the pipeline's own voice model (the spoken test file)
    python tools/lock.py gate            before a job's first install: the cell LOCK_ON FALSE empties the list on this machine (.github/actions/lock)
It changes nothing in the repository by itself. Python's standard library only, so that it runs before anything is installed."""
import glob, os, re, subprocess, sys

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
        if '"pytest"' in open(os.path.join(ROOT, f), encoding="utf-8").read() and "tests/conftest.py" not in out:      # a program of ours that starts the tests itself (tools/bitten.py)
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
    _pip("--upgrade", "requests>=2.31,<3"); print("::notice::LOCK_ON is FALSE: this machine installs the newest version inside our bounds, as before 1 January 2027", flush=True); return False


def _run(*a, **k): print("$", " ".join(a)[:300], flush=True); return subprocess.run(list(a), check=True, text=True, **k)


def _room(at, python=sys.executable): _run(python, "-m", "venv", at); return os.path.join(at, "bin", "python")


def _freeze(py):
    got = {}
    for l in _run(py, "-m", "pip", "freeze", "--all", stdout=subprocess.PIPE).stdout.splitlines():
        if m := re.match(r"([A-Za-z0-9_.\-]+)==(\S+)", l): got[plain(m[1])] = m[2].split("+")[0]
        else: print("not by its number:", l, flush=True)
    got.pop("pip", None); return got


def make(out):
    """Installs as a film's machine does, in a room of its own, and writes down what came. The client of the rented machines goes into a second room under the same versions."""
    os.makedirs(out, exist_ok=True); all_ = named(); spec = lambda n: n + ",".join(sorted(all_[n])); tmp = os.environ.get("RUNNER_TEMP") or out; py = _room(os.path.join(tmp, "film"))
    _run(py, "-m", "pip", "install", "-q", spec("torch"), "--index-url", CPU)
    _run(py, "-m", "pip", "install", "-q", "--prefer-binary", "-r", os.path.join(ROOT, "requirements.txt"), *[spec(n) for n in sorted(all_) if n not in ("torch", CLIENT)])
    got = _freeze(py); first = os.path.join(out, "film_only.txt"); _write(first, got)
    two = _room(os.path.join(tmp, "client")); _run(two, "-m", "pip", "install", "-q", spec(CLIENT), "-c", first); more = _freeze(two)
    if bad := {n: (got[n], v) for n, v in more.items() if n in got and got[n] != v and n != "setuptools"}: sys.exit(f"the client wants other versions: {bad}")
    got = {**more, **got}; _write(os.path.join(out, FILE), got)
    print(f"{len(got)} libraries; {len([n for n in got if n not in all_])} of them nobody had named", flush=True); return py


def _write(path, got):
    with open(path, "w", encoding="utf-8", newline="\n") as f: f.write("# The exact version of everything our machines install, direct or pulled in (Python 3.11). Made by tools/lock.py make on a fresh machine; never by hand.\n" + "".join(f"{n}=={got[n]}\n" for n in sorted(got)))


def hear(wav):
    sys.path.insert(0, ROOT); from whatifs import voiceheard as VH
    words = " ".join(w for _a, _b, w in VH._whisper_words(wav) or []); print("heard:", words or "NOTHING", flush=True); return 0 if words else 1


def speak(wav):
    import numpy as np, soundfile as sf; from kokoro import KPipeline
    x = np.concatenate([np.asarray(a) for _g, _p, a in KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")(SAID, voice="am_michael")]); n = int(len(x) * 16000 / 24000)
    sf.write(wav, np.interp(np.arange(n) * 1.5, np.arange(len(x)), x), 16000, subtype="PCM_16"); print("spoken:", round(n / 16000, 2), "s", flush=True)


if __name__ == "__main__":
    do, at = (sys.argv[1:] + ["", ""])[:2]
    if do == "make": make(at)
    elif do == "hear": sys.exit(hear(at))
    elif do == "speak": speak(at)
    elif do == "gate": gate()
    else: sys.exit(__doc__)
