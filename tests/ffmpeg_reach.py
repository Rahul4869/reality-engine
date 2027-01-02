"""Which jobs of the workflow files can reach a call of ffmpeg or ffprobe on a machine that has none (used by tests/test_judge_here.py). Read from the code,
nothing is run: a function reaches every whatifs function or table it NAMES (a call, a hand-over, a lambda, getattr with a word), a card's answer or
default reaches every feature's register(). A job has ffmpeg when a step of it uses .github/actions/ffmpeg (no GitHub machine of ours carries it)."""
import ast, collections, functools, glob, os, re
import yaml

# reached on purpose, and the function itself asks for ffmpeg before it asks anything else
GUARDED = {"whatifs.carousel:story_tick": "2 Jan 2027: the slides of a picture post are cut only where ffmpeg is; elsewhere judgejob.start sends for the job that has it (carousel.make_owed)",
           "whatifs.baitclip:tick": "28 Dec 2026: cell BAIT_CLIP_ON (ships FALSE): on a machine without ffmpeg no clip is cut; before the cell is TRUE it needs a job that installs it",
           "whatifs.lastday:_appeal_link": "27 Dec 2026: the appeal film is started only where ffmpeg is; elsewhere nothing is bought and the card says none could be made yet",
           "whatifs.judgejob:tick": "PR 0: on a machine without ffmpeg a film that waits for its looks is only stamped; judgejob.start sends for a job that has it"}
# reached today without ffmpeg - each told in PR 0's text with its next writer; the list only shrinks
KNOWN = {"whatifs.shorts2:relook": "the tick looks again at a kept Short: the stranger's copy and the look bar's frames need ffmpeg, and its try is counted first (shorts2.py's next writer)",
         "whatifs.storypics:_keep_deed": "a clip's look alone (look: if clip): pipeline.yml tick and preprod.yml reach it through storypics.ahead, which buys pictures and no clip",
         "whatifs.publish:_dims": "the upload reads the file's shape with ffprobe; it answers None, a WARN line says the shape was not read, the upload goes on",
         "whatifs.truecolour:shifted": "1 Jan 2027, the true colours of a moving scene: the tick and preprod.yml only check a plan (paintshot.layer_motion_faults opens its clips and asks how far they move); with no ffprobe it answers no, a clip is read as OpenCV reads it, and no picture is drawn there: every job that draws has ffmpeg",
         "whatifs.sellers:_stand_in": "offline alone (WI_FAKE): the practice picture and clip drawn by code; a real job takes the file its seller made (storypics.ahead buys pictures and no clip)",
         "whatifs.org.floor:_has_video": "floorkit.yml job firstrun, task lookkit: with no ffprobe every file is 'not a video' and the look kit is refused"}
# a job's command that is not a plain word in its step, and a look that returns before the work (cli.py: --check)
WORDS = {"$RELEASE_ACTION": ("release1",), "$CMD": ("firstrun", "salvo", "lookkit", "nativetest")}
CHECKS = {"special": "whatifs.specials:due", "preprod": "whatifs.preprod:due"}


def has_ffmpeg(job): return any("actions/ffmpeg" in str(s.get("uses") or "") for s in job.get("steps") or [])


@functools.lru_cache(maxsize=None)
def _code(root):
    """{module: tree}, {(module, name): node} of every top-level function, class and table, {module: its own imports}."""
    mods, fn = {}, {}
    for p in sorted(glob.glob(os.path.join(root, "whatifs", "**", "*.py"), recursive=True)):
        name = os.path.relpath(p, root).replace(os.sep, ".")[:-3].replace(".__init__", "")
        mods[name] = ast.parse(open(p, encoding="utf-8").read())
    for m, t in mods.items():
        for n in t.body:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)): fn[(m, n.name)] = n
            elif isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None:
                for x in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                    if isinstance(x, ast.Name): fn[(m, x.id)] = n.value
    fn.pop(("whatifs.contract", "FEATURES"), None)          # the table of every check: which are run is the caller's word, not the table's
    top = {m: _imports(mods, [n for n in t.body if isinstance(n, (ast.ImportFrom, ast.Try, ast.If))]) for m, t in mods.items()}
    return mods, fn, top


def _imports(mods, nodes):
    out = {}
    for node in nodes:
        for n in ast.walk(node):
            if isinstance(n, ast.ImportFrom) and str(n.module or "").split(".")[0] == "whatifs":
                for a in n.names:
                    full = f"{n.module}.{a.name}"; out[a.asname or a.name] = (full, None) if full in mods else (n.module, a.name)
    return out


def _named(root, m, node):
    """The (module, name) of every function and table of whatifs that `node` (code of module m) names."""
    mods, fn, top = _code(root); names = dict(top.get(m, {}), **_imports(mods, [node])); out = set()
    for n in ast.walk(node):
        k = None
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and names.get(n.value.id, (0, 0))[1] is None: k = (names[n.value.id][0], n.attr)
        elif isinstance(n, ast.Call) and getattr(n.func, "id", "") == "getattr" and len(n.args) > 1 and isinstance(n.args[0], ast.Name) and isinstance(n.args[1], ast.Constant):
            k = (names.get(n.args[0].id, ("",))[0], n.args[1].value)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load): k = names.get(n.id) or (m, n.id)
        if k in fn: out.add(k)
    return out


@functools.lru_cache(maxsize=None)
def _graph(root):
    _mods, fn, _top = _code(root); g = {k: _named(root, k[0], n) for k, n in fn.items()}
    cards = {k for k in fn if k[1] in ("register", "ensure_registered")}
    for t in ("HANDLERS", "DEFAULTS"): g[("whatifs.notify", t)] = g[("whatifs.notify", t)] | cards
    shells = {k for k, n in fn.items() if any(isinstance(x, ast.List) and x.elts and isinstance(x.elts[0], ast.Constant) and x.elts[0].value in ("ffmpeg", "ffprobe") for x in ast.walk(n))}
    return g, shells


@functools.lru_cache(maxsize=None)
def _commands(root):
    """{command: what its branch of cli.main names}."""
    _mods, fn, _top = _code(root); out = {}
    for n in ast.walk(fn[("whatifs.cli", "main")]):
        t = getattr(n, "test", None)
        if isinstance(n, ast.If) and isinstance(t, ast.Compare) and getattr(t.left, "id", "") == "cmd" and isinstance(t.ops[0], ast.Eq):
            out[t.comparators[0].value] = _named(root, "whatifs.cli", ast.Module(body=n.body, type_ignores=[]))
    return out


def jobs(root):
    """[(file, job name, job, [(what it runs, the functions it starts from)])] - every job of every workflow file that runs whatifs."""
    out = []; key = lambda s: tuple(s.split(":"))
    for p in sorted(glob.glob(os.path.join(root, ".github", "workflows", "*.yml"))):
        for name, job in (yaml.safe_load(open(p, encoding="utf-8")).get("jobs") or {}).items():
            runs = []
            for line in "\n".join(str(s.get("run") or "") for s in job.get("steps") or []).splitlines():
                for mod, rest in re.findall(r"python -m (whatifs\.\w+)([^;|&]*)", line):
                    w = [x.strip("\"')") for x in rest.split()]
                    if mod != "whatifs.cli": runs.append((mod, {(mod, k) for k in ("main", "_cli", "calibrate") if (mod, k) in _code(root)[1]})); continue
                    for cmd in WORDS.get(w[0], (w[0],)):
                        if "--check" in w: runs.append((f"{cmd} --check", {key(CHECKS[cmd])}))
                        else: runs.append((cmd, _commands(root)[cmd]))          # a command cli does not know is a KeyError: red
            if runs: out.append((os.path.basename(p), name, job, runs))
    return out


def without_ffmpeg(root, cut=(), roots=False):
    """{"file job: command": [the road to a call of ffmpeg, ...]} of every job without the ffmpeg step; nothing is followed through a function of `cut`
    ("module:name"). roots=True: the reached functions of KNOWN alone, by name (each really calls ffmpeg, itself or through what it names)."""
    g, shells = _graph(root); cut = {tuple(c.split(":")) for c in cut}; out = {}
    def walk(start):
        prev = {k: None for k in start if k not in cut}; q = collections.deque(prev)
        while q:
            k = q.popleft()
            for x in g.get(k, ()):
                if x not in prev and x not in cut: prev[x] = k; q.append(x)
        return prev
    for f, name, job, runs in jobs(root):
        if has_ffmpeg(job): continue
        for cmd, start in runs:
            prev = walk(start); found = []
            if roots: found = [c for c in KNOWN if tuple(c.split(":")) in prev and shells & set(walk({tuple(c.split(":"))}))]
            else:
                for k in sorted(shells & set(prev)):
                    road = []
                    while k: road.append(":".join(k)); k = prev[k]
                    found.append(" <- ".join(road))
            if found: out[f"{f} {name}: {cmd}"] = found
    return out


def source(root, f):
    m, name = f.split(":"); n = _code(root)[1][(m, name)]
    return ast.get_source_segment(open(os.path.join(root, *m.split(".")) + ".py", encoding="utf-8").read(), n)
