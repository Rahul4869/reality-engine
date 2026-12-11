"""JOB 6 (the first real run): every command a workflow runs is read from the workflow files, and the code it can reach is walked by its SOURCE
(ast; whatifs.* and tools.* imports, imports written inside functions, the real path and the fake path both, names called or passed as values,
modules named in strings). For each job: (1) every third-party module that code imports is installed by the job's own pip lines (requirements.txt
read from the file, the packages each line brings as measured in clean environments on 11 Dec 2026); (2) every environment name it reads is
passed by the job's env blocks, or is GitHub's own, a local test switch, an alternative of a name that is passed, or judged in ACCEPTED with its
reason; (3) no wait the code itself allows (a batch's wait, pre-production's deadline) outlasts the job's timeout-minutes.
No network, no sub-process: the walk is static, so it covers paths tests/test_job_imports.py cannot run (requirements.txt jobs, real paths). It
over-approximates (a branch the data never takes is still walked): a name it finds that the job truly never needs is judged in ACCEPTED, never
dropped silently, and an entry that no longer applies is red too.
6 Dec: the first un-paused tick died on "No module named 'cv2'". 11 Dec (JOB 6): sheets.yml held no GEMINI_KEY (sheets.run draws with it);
repair.yml held no GH_REPO (its default route starts claude-build.yml through it); research.yml held no WhatsApp lines and no GH_REPO for its
cards; a dashboard or WhatsApp Approve releases a Short inline without META_PAGE_KEY (Instagram and Facebook were recorded 'not connected' and
never sent); the monthly brief's batch may wait 40 minutes in a 20-minute job, and an overhead call of the research job 20 minutes in 15."""
import ast, glob, os, re, shlex, sys, collections, copy
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKGS = ("whatifs", "tools")
WF_DIR = os.path.join(ROOT, ".github", "workflows")

# the import names each pip package makes importable, with the packages it brings (measured: pip install of exactly the job's line in a clean
# Python 3.11 environment, 11 Dec 2026). A package missing here makes the test red - name its imports, never guess them.
PROVIDES = {"requests": {"requests", "urllib3", "certifi", "charset_normalizer", "idna"}, "numpy": {"numpy"}, "pillow": {"PIL"},
            "opencv-python-headless": {"cv2", "numpy"}, "cryptography": {"cryptography", "cffi", "pycparser"},
            "soundfile": {"soundfile", "cffi", "pycparser", "numpy"}, "pytest": {"pytest", "_pytest", "pluggy", "iniconfig", "packaging", "pygments"},
            "pyyaml": {"yaml"}, "python-docx": {"docx", "lxml", "typing_extensions"}, "skia-python": {"skia"},
            "torch": {"torch", "filelock", "sympy", "networkx", "jinja2", "fsspec", "typing_extensions"},
            "kokoro": {"kokoro", "misaki", "torch", "transformers", "huggingface_hub", "tokenizers", "safetensors", "numpy", "loguru"},
            "transformers": {"transformers", "huggingface_hub", "tokenizers", "safetensors", "regex", "yaml", "tqdm", "packaging", "filelock", "numpy", "requests"}}
GITHUB_OWN = ("GITHUB_", "RUNNER_")
LOCAL = {"WI_FAKE": "offline mode: tests and the rehearsal set it, a real job never does", "WI_SMALL": "the rehearsal's small render", "WI_WORK": "a work folder; the default is used",
         "WI_FORMAT": "a test's or a sweep's forced format", "WI_SHORT_FORMAT": "a test's forced Short format", "WI_DEMO_CHILD": "the demo's own child process",
         "WHATIFS_PRESENTATION_FORMAT": "a local override; the Sheet's cell is used", "WI_CRASH_FILE": "where a crash is written; the default is used",
         "HF_HOME": "the model cache's place; the default is used", "HF_HUB_CACHE": "the model cache's place; the default is used"}
# a command whose words come from a variable: the words it can take (a new variable is red until it is named here)
VARIABLE = {"$RELEASE_ACTION": "release words the tick writes (manage.py: due.append((\"release...\"", "$SPECIAL_KIND": "free text: every kind is walked",
            "$CMD": "the step's own case patterns", "$SLOT": "an argument", "$EP": "an argument", "$RELEASE_EPISODE": "an argument", "$ISSUE_TITLE": "an argument",
            "$BUILD_REQUEST": "an argument", "$MIN": "an argument", "$STOPPED": "an argument", "$PR": "an argument", "$BUILD_KIND": "an argument", "$BUILD_BRANCH": "an argument"}
NOT_WALKED = {"python -m pytest": "the unit suite itself (its tests are its proof)", "python -": "an inline script of its own (no repo module is imported by name)"}
# names the walk finds on a job's path that the job does not pass, each judged (11 Dec 2026). Red when a name is found that is not here, and when
# an entry here is no longer found (passed now, or no longer read): this table only ever says what is true today.
ACCEPTED = {
    "GEMINI_KEY": ("a fall-back only: the owner chat and the Board route to the other family first (models.ROUTES); a tap's answer never needs it",
                   {"pipeline.yml:owner_inbox", "dash.yml:act", "whatsapp.yml:inbound", "upload_check.yml:check", "preview.yml:decide", "checks.yml:ready_mail",
                    "claude-build.yml:report", "bakeoff.yml:bake"}),
    "ANTHROPIC_KEY": ("read only by models.discover_models when tab Models is empty (setup fills it) or by the organisation's screens these jobs do not run",
                      {"sheets.yml:sheets", "upload_check.yml:check", "preview.yml:decide", "checks.yml:ready_mail", "claude-build.yml:report", "bakeoff.yml:bake"}),
    "FAL_KEY": ("read by a model fail-over's look at fal's model page (steward / scout.fal_schema), never by the job's own work",
                {"pipeline.yml:owner_inbox", "dash.yml:act", "whatsapp.yml:inbound", "research.yml:run", "upload_check.yml:check", "preview.yml:decide",
                 "checks.yml:ready_mail", "claude-build.yml:report", "repair.yml:repair"}),
    "META_PAGE_KEY": ("read only when a Short is released (publish.meta_ready); these jobs release none - the walk reaches it through release's module table",
                      {"preprod.yml:due", "preprod.yml:preprod", "research.yml:run", "sheets.yml:sheets", "upload_check.yml:check", "preview.yml:preview",
                       "preview.yml:decide", "checks.yml:ready_mail", "claude-build.yml:report", "bakeoff.yml:bake", "repair.yml:repair"}),
    "CF_ACCOUNT_ID": ("the dashboard's lines: this command writes no card that asks (tests/test_finish_7dec_b.py NEVER; repair's note is an e-mail)",
                      {"preprod.yml:due", "preprod.yml:preprod", "brief.yml:run", "setup.yml:run", "repair.yml:repair"}),
    "OWNER_WA": ("the Repair Bot tells him by e-mail (OWNER_EMAIL); its job runs model-written code and holds no WhatsApp key", {"repair.yml:repair"}),
    "AUTO_MERGE": ("unset = FALSE: a repair is never merged by itself unless his Sheet says so (AUTO_MERGE_REPAIRS)", {"repair.yml:repair"}),
}
for _n in ("CF_KV_NAMESPACE_ID", "CF_KV_TOKEN"): ACCEPTED[_n] = ACCEPTED["CF_ACCOUNT_ID"]
for _n in ("WA_TOKEN", "WA_PHONE_ID"): ACCEPTED[_n] = ACCEPTED["OWNER_WA"]
# imports the walk finds on a job's path that the job does not install, each judged (red when stale, as ACCEPTED)
ACCEPTED_IMPORTS = {top: ("the rehearsal's step sets WI_FAKE=1 (checks.yml:112): the voice is the fake one, the real Kokoro / local models are never loaded",
                          {"checks.yml:guard_and_rehearsal"}) for top in ("torch", "kokoro", "transformers", "huggingface_hub")}
MARGIN_MIN = 10
# a job whose command returns before any wait the walk finds (the walk does not follow an argument into the function it calls)
SHORT_PATH = {"preprod.yml:due": "`preprod --check` returns at whatifs/preprod.py:28, before the deadline and before any model call"}          # a job's own steps around a code wait: its installs, and the one direct call that follows a batch that ran out of time


# ------------------------------------------------------------------ the walk (static)
def _modname(path):
    rel = os.path.relpath(path, ROOT)[:-3].replace(os.sep, ".")
    return rel[:-9] if rel.endswith(".__init__") else rel


def _main_guard(n):
    t = getattr(n, "test", None)
    return isinstance(n, ast.If) and isinstance(t, ast.Compare) and isinstance(t.left, ast.Name) and t.left.id == "__name__"


class _Mod:
    def __init__(s, name, path):
        s.name, s.path = name, path
        s.tree = ast.parse(open(path, encoding="utf-8").read())
        s.defs, s.body, s.main = {}, [], None
        for n in s.tree.body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)): s.defs[n.name] = n
            elif _main_guard(n): s.main = n                        # runs only when the file is the program itself
            else: s.body.append(n)
        s.rel = os.path.relpath(path, ROOT).replace(os.sep, "/")


class Walk:
    """Units are a module's top-level code, each top-level function, each class (its methods together)."""
    def __init__(self):
        self.mods = {}
        for p in PKGS:
            for dp, dn, fn in os.walk(os.path.join(ROOT, p)):
                dn[:] = [d for d in dn if d != "__pycache__"]
                for f in fn:
                    if f.endswith(".py"): m = _Mod(_modname(os.path.join(dp, f)), os.path.join(dp, f)); self.mods[m.name] = m
        self._al = {}
        self.units = {}
        for m in self.mods.values():
            self.units[(m.name, None)] = self._info(m, m.body, {})
            for d, node in m.defs.items(): self.units[(m.name, d)] = self._info(m, [node], self.aliases(m))

    def _from(self, mod, node):
        if not node.level: return node.module or ""
        base = mod.name.split(".") if mod.path.endswith("__init__.py") else mod.name.split(".")[:-1]
        base = base[:len(base) - (node.level - 1)]
        return ".".join(base + ([node.module] if node.module else []))

    def _scan(self, mod, nodes):
        al, third, imps = {}, [], []
        for st in nodes:
            for n in ast.walk(st):
                if isinstance(n, ast.Import):
                    for a in n.names:
                        top = a.name.split(".")[0]
                        if top in PKGS: al[a.asname or top] = ("mod", a.name if a.asname else top); imps.append(a.name)
                        elif top not in sys.stdlib_module_names: third.append((top, n.lineno))
                elif isinstance(n, ast.ImportFrom):
                    src = self._from(mod, n); top = src.split(".")[0]
                    if top in PKGS:
                        imps.append(src)
                        for a in n.names: al[a.asname or a.name] = ("mod", f"{src}.{a.name}") if f"{src}.{a.name}" in self.mods else ("obj", src, a.name)
                    elif top and top != "__future__" and top not in sys.stdlib_module_names: third.append((top, n.lineno))
        return al, third, imps

    def aliases(self, m):
        if m.name not in self._al: self._al[m.name] = self._scan(m, m.body)[0]
        return self._al[m.name]

    def _info(self, mod, nodes, modal):
        al, third, imps = self._scan(mod, nodes)
        full = dict(modal); full.update(al)
        edges, envs, calls = {(i, None) for i in imps}, [], []
        alts = {}
        for st in nodes:
            for n in ast.walk(st):
                if isinstance(n, ast.BoolOp) and isinstance(n.op, ast.Or):
                    cs = [v for v in n.values if isinstance(v, ast.Call) and v.args and isinstance(v.args[0], ast.Constant) and isinstance(v.args[0].value, str)]
                    if len(cs) > 1:
                        for c in cs: alts[id(c)] = {x.args[0].value for x in cs}
        for st in nodes:
            for n in ast.walk(st):
                if isinstance(n, ast.Attribute):
                    chain, x = [], n
                    while isinstance(x, ast.Attribute): chain.append(x.attr); x = x.value
                    if isinstance(x, ast.Name) and full.get(x.id, ("",))[0] == "mod":
                        base = full[x.id][1]
                        for part in reversed(chain):
                            if f"{base}.{part}" in self.mods: base = f"{base}.{part}"; edges.add((base, None))
                            else: edges.add((base, part)); break
                elif isinstance(n, ast.Name):
                    if full.get(n.id, ("",))[0] == "obj": edges.add(full[n.id][1:])
                    elif n.id in mod.defs: edges.add((mod.name, n.id))
                elif isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in self.mods: edges.add((n.value, None))
                elif isinstance(n, ast.Tuple) and len(n.elts) == 2 and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in n.elts) and n.elts[0].value in self.mods:
                    edges.add((n.elts[0].value, n.elts[1].value))
                if isinstance(n, ast.Call):
                    f = n.func
                    tgt = full.get(f.id) if isinstance(f, ast.Name) else None
                    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and full.get(f.value.id, ("",))[0] == "mod": tgt = ("obj", full[f.value.id][1], f.attr)
                    a0 = n.args[0].value if n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str) else None
                    if tgt and tgt[0] == "obj": calls.append((tgt[1], tgt[2], a0, {k.arg for k in n.keywords}, n.lineno))
                    name = None
                    if a0 is not None:
                        if tgt == ("obj", "whatifs.core", "env"): name = a0
                        elif isinstance(f, ast.Attribute) and f.attr in ("get", "pop", "setdefault") and isinstance(f.value, ast.Attribute) and f.value.attr == "environ": name = a0
                        elif isinstance(f, ast.Attribute) and f.attr == "getenv": name = a0
                    if name: envs.append((name, n.lineno, alts.get(id(n), set())))
                if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Attribute) and n.value.attr == "environ" and isinstance(n.slice, ast.Constant) \
                        and isinstance(n.slice.value, str) and isinstance(n.ctx, ast.Load):
                    envs.append((n.slice.value, n.lineno, set()))
        return {"edges": edges, "third": third, "envs": envs, "calls": calls}

    def _targets(self, e, depth=0):
        mod, name = e
        if mod not in self.mods or depth > 8: return []
        out = [(mod, None)]
        if name is None: return out
        if name in self.mods[mod].defs: return out + [(mod, name)]
        a = self.aliases(self.mods[mod]).get(name)                 # a name the module imported and passes on
        if a and a[0] == "obj": out += self._targets(a[1:], depth + 1)
        elif a and a[0] == "mod": out += self._targets((a[1], None), depth + 1)
        return out

    def reach(self, starts, units):
        seen, todo = set(), collections.deque(starts)
        while todo:
            u = todo.popleft()
            if u in seen or u not in units: continue
            seen.add(u)
            parts = u[0].split(".")
            todo.extend((".".join(parts[:i]), None) for i in range(1, len(parts)))      # a package's own code runs first
            for e in units[u]["edges"]: todo.extend(self._targets(e))
        return seen

    # ---- the entry of a command
    def entry(self, words):
        """(units, starts): `python -m whatifs.cli <words>` = cli.main cut to the branches its words decide; `tools/x.py` = the file run as a program."""
        units = dict(self.units)
        if words[0].startswith("tools/"):
            m = self.mods[words[0][:-3].replace("/", ".")]
            starts = [(m.name, None)]
            if m.main is not None: units[(m.name, "__main__")] = self._info(m, [m.main], self.aliases(m)); starts.append((m.name, "__main__"))
            return units, starts
        m = self.mods["whatifs.cli"]
        main = copy.deepcopy(m.defs["main"]); main.body = _block(main.body, words)
        units[("whatifs.cli", "main")] = self._info(m, [main], self.aliases(m))
        return units, [("whatifs.cli", "main"), ("whatifs.cli", None)]


def _known(test, argv):
    """True / False when the command line alone decides the test (cmd == ..., "--x" in sys.argv, kind == ...), else None."""
    kind = argv[argv.index("--kind") + 1] if "--kind" in argv[:-1] else ("special" if "--kind" not in argv else None)
    if kind and kind.startswith("$"): kind = None
    if isinstance(test, ast.BoolOp):
        vals = [_known(v, argv) for v in test.values]
        if isinstance(test.op, ast.And): return False if False in vals else (True if all(v is True for v in vals) else None)
        return True if True in vals else (False if all(v is False for v in vals) else None)
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        v = _known(test.operand, argv); return None if v is None else not v
    if isinstance(test, ast.Compare) and len(test.ops) == 1:
        l, op, r = test.left, test.ops[0], test.comparators[0]
        if isinstance(l, ast.Name) and l.id in ("cmd", "kind"):
            val = argv[0] if l.id == "cmd" else kind
            consts = [r.value] if isinstance(r, ast.Constant) else [e.value for e in r.elts if isinstance(e, ast.Constant)] if isinstance(r, (ast.Tuple, ast.List, ast.Set)) else None
            if val is None or consts is None: return None
            if isinstance(op, (ast.Eq, ast.In)): return val in consts
            if isinstance(op, (ast.NotEq, ast.NotIn)): return val not in consts
        if isinstance(l, ast.Constant) and isinstance(r, ast.Attribute) and r.attr == "argv" and isinstance(op, (ast.In, ast.NotIn)):
            return (l.value in argv) == isinstance(op, ast.In)
    return None


def _block(stmts, argv):
    out = []
    for st in stmts:
        if isinstance(st, ast.If):
            k = _known(st.test, argv)
            if k is not None:
                sub = _block(st.body if k else st.orelse, argv); out += sub
                if sub and isinstance(sub[-1], (ast.Return, ast.Raise)): return out
                continue
        for f in ("body", "orelse", "finalbody"):
            v = getattr(st, f, None)
            if isinstance(v, list) and v and isinstance(v[0], ast.stmt): setattr(st, f, _block(v, argv))
        if isinstance(st, ast.Try):
            for h in st.handlers: h.body = _block(h.body, argv)
        out.append(st)
        if isinstance(st, (ast.Return, ast.Raise)): return out
    return out


# ------------------------------------------------------------------ the workflows
def _pip_packages(segment):
    """The packages of one `pip install ...` segment (requirements files read; options and their values skipped)."""
    toks, out, skip = shlex.split(segment), [], False
    for i, t in enumerate(toks):
        if skip: skip = False; continue
        if t in ("-r", "--requirement"):
            out += [l.split("#")[0].strip() for l in open(os.path.join(ROOT, toks[i + 1]), encoding="utf-8") if l.split("#")[0].strip()]; skip = True; continue
        if t in ("--index-url", "--extra-index-url", "--only-binary", "-c", "-i"): skip = True; continue
        if t.startswith("-"): continue
        out.append(t)
    return [re.match(r"[A-Za-z0-9_.\-]+", p).group(0).lower() for p in out]


def _commands(run):
    """[(position, words)] of every `python -m whatifs.cli ...` and `python tools/x.py ...` in a run text, and the NOT_WALKED ones."""
    out, skipped = [], []
    for m in re.finditer(r"python -m whatifs\.cli((?:[ \t]+(?:\"[^\"]*\"|[\w$\-.]+))*)", run): out.append((m.start(), shlex.split(m.group(1))))
    for m in re.finditer(r"python (tools/\w+\.py)", run): out.append((m.start(), [m.group(1)]))
    for k in NOT_WALKED:
        if re.search(re.escape(k) + r"(\s|$)", run): skipped.append(k)
    return out, skipped


def _release_words():
    return sorted(set(re.findall(r"due\.append\(\(\"(release\w*)\"", open(os.path.join(ROOT, "whatifs", "manage.py"), encoding="utf-8").read())))


def _expand(words, run):
    """Every command line a variable command can be."""
    if not words or not words[0].startswith("$"): return [words]
    if words[0] == "$RELEASE_ACTION": return [[w] + words[1:] for w in _release_words()]
    if words[0] == "$CMD":                                      # the step's own case patterns: firstrun|salvo|lookkit) ...
        pats = [p for m in re.finditer(r"^\s*([a-z|_]+)\)", run, re.M) for p in m.group(1).split("|")]
        return [[p] + words[1:] for p in pats]
    raise AssertionError(f"a command named by the variable {words[0]}: say in VARIABLE what it can be")


def jobs():
    """[{wf, job, timeout, cmds: [(words, packages, env)], skipped}] of every job that runs repo code."""
    out = []
    for f in sorted(glob.glob(os.path.join(WF_DIR, "*.yml"))):
        w = yaml.safe_load(open(f, encoding="utf-8")); wf = os.path.basename(f)
        for jn, j in (w.get("jobs") or {}).items():
            pkgs, cmds, skipped = [], [], []
            for s in j.get("steps") or []:
                run = str(s.get("run") or "")
                envd = {**(w.get("env") or {}), **(j.get("env") or {}), **(s.get("env") or {})}
                env, fake = set(envd), str(envd.get("WI_FAKE", "")) == "1"
                pips = [(m.start(), _pip_packages(m.group(1))) for m in re.finditer(r"pip install([^&;|\n#]*)", run)]
                found, sk = _commands(run); skipped += sk
                for pos, words in found:
                    for v in [x for x in words if x.startswith("$")]: assert v in VARIABLE, f"{wf}:{jn}: {v} - say in VARIABLE what it is"
                    have = pkgs + [p for at, ps in pips if at < pos for p in ps]
                    for ws in _expand(words, run): cmds.append((ws, list(have), env, fake))
                pkgs += [p for _, ps in pips for p in ps]
            if cmds or skipped: out.append({"wf": wf, "job": jn, "key": f"{wf}:{jn}", "timeout": j.get("timeout-minutes", 360), "cmds": cmds, "skipped": skipped})
    return out


_CACHE = {}
def _walk():
    if "w" not in _CACHE: _CACHE["w"] = Walk()
    return _CACHE["w"]


def _reached(words):
    key = tuple(words)
    if key not in _CACHE:
        w = _walk(); units, starts = w.entry(words); _CACHE[key] = (units, w.reach(starts, units))
    return _CACHE[key]


def import_faults(js):
    bad, used = [], set()
    for j in js:
        for words, pkgs, env, fake in j["cmds"]:
            unknown = sorted({p for p in pkgs if p not in PROVIDES})
            if unknown: bad.append(f"{j['key']}: name the imports of {unknown} in PROVIDES"); continue
            have = set().union(*[PROVIDES[p] for p in pkgs]) if pkgs else set()
            units, seen = _reached(words)
            for u in sorted(seen, key=str):
                for top, line in units[u]["third"]:
                    if top in have: continue
                    if top in ACCEPTED_IMPORTS and j["key"] in ACCEPTED_IMPORTS[top][1]: used.add((top, j["key"])); continue
                    bad.append(f"{j['key']} `{' '.join(words)}`: {_walk().mods[u[0]].rel}:{line} imports {top}, which no pip line of the job installs")
    stale = [f"ACCEPTED_IMPORTS[{t!r}] names {k}, where it is no longer found: take it out" for t, (_, ks) in ACCEPTED_IMPORTS.items() for k in ks if (t, k) not in used]
    return sorted(set(bad)), stale


def env_faults(js):
    bad, used = [], set()
    for j in js:
        for words, pkgs, env, fake in j["cmds"]:
            if fake: continue                                   # offline (the step sets WI_FAKE=1): every service is a fake reply and needs no name
            units, seen = _reached(words)
            for u in sorted(seen, key=str):
                for name, line, alts in units[u]["envs"]:
                    if name in env or name.startswith(GITHUB_OWN) or name in LOCAL or (alts & env): continue
                    if name in ACCEPTED and j["key"] in ACCEPTED[name][1]: used.add((name, j["key"])); continue
                    bad.append(f"{j['key']} `{' '.join(words)}`: {_walk().mods[u[0]].rel}:{line} reads {name}, which the job does not pass")
    stale = [f"ACCEPTED[{n!r}] names {k}, where it is no longer found (passed now, or no longer read): take it out" for n, (_, ks) in ACCEPTED.items() for k in ks if (n, k) not in used]
    return sorted(set(bad)), sorted(stale)


def _cells():
    """The defaults of the code's own waits, and the jobs nobody waits for (read from the files: costguard and core are not imported here)."""
    core = open(os.path.join(ROOT, "whatifs", "core.py"), encoding="utf-8").read()
    cell = lambda k: float(re.search(r'"%s": \("([\d.]+)"' % k, core).group(1))
    cg = ast.parse(open(os.path.join(ROOT, "whatifs", "costguard.py"), encoding="utf-8").read())
    consts = {t.id: ast.literal_eval(n.value) for n in cg.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name) and t.id in ("OVERHEAD", "BATCH_JOBS")}
    return {k: cell(k) for k in ("BATCH_MAX_WAIT_MIN", "ORG_BATCH_WAIT_MIN", "ROOM_BATCH_MAX_WAIT_MIN", "PREPROD_JOB_MAX_HOURS")}, consts


def time_faults(js):
    """A job's timeout-minutes against the longest wait its command's code allows itself (plus MARGIN_MIN for the job's own steps)."""
    cells, cg = _cells(); bad, rows = [], []
    for j in js:
        if not isinstance(j["timeout"], int): continue          # an expression (claude-build.yml: the builder's own clock, tests/test_v12_v4c_17.py)
        for words, pkgs, env, fake in j["cmds"]:
            if j["key"] in SHORT_PATH: continue
            units, seen = _reached(words); waits = []
            calls = [(c, u) for u in seen for c in units[u]["calls"]]
            for (mod, fn, a0, kws, line), u in calls:
                if (mod, fn) == ("whatifs.models", "ask_batch") and "max_wait_min" not in kws:
                    waits.append((cells["BATCH_MAX_WAIT_MIN"], f"{_walk().mods[u[0]].rel}:{line} ask_batch waits up to BATCH_MAX_WAIT_MIN"))
                if (mod, fn) in (("whatifs.models", "ask"), ("whatifs.models", "ask_batch")) and a0 in cg["OVERHEAD"] and words[0] in cg["BATCH_JOBS"]:
                    waits.append((cells["ORG_BATCH_WAIT_MIN"], f"{_walk().mods[u[0]].rel}:{line} overhead role {a0} in job '{words[0]}' (costguard.BATCH_JOBS) waits up to ORG_BATCH_WAIT_MIN"))
            if words[0] == "preprod" and "--check" not in words:
                waits.append((cells["PREPROD_JOB_MAX_HOURS"] * 60 - 15 + cells["ROOM_BATCH_MAX_WAIT_MIN"], "preprod.py:33 deadline PREPROD_JOB_MAX_HOURS - 15 min, then one batch of ROOM_BATCH_MAX_WAIT_MIN"))
            if not waits: continue
            need, why = max(waits)
            rows.append((j["key"], need, j["timeout"]))
            if j["timeout"] < need + MARGIN_MIN: bad.append(f"{j['key']} `{' '.join(words)}`: timeout-minutes {j['timeout']} < {need:.0f} + {MARGIN_MIN} ({why})")
    return sorted(set(bad)), rows


# ------------------------------------------------------------------ the tests
def test_every_command_of_every_workflow_is_found():
    js = jobs(); keys = {j["key"] for j in js}
    for k in ("pipeline.yml:tick", "pipeline.yml:produce", "pipeline.yml:release", "preprod.yml:preprod", "special.yml:special", "repair.yml:repair", "sheets.yml:sheets"):
        assert k in keys, k
    walked = {tuple(w) for j in js for w, _, _, _ in j["cmds"]}
    assert ("release1", "$RELEASE_EPISODE") in walked and ("nativetest", "$EP") in walked and ("salvo",) in walked, sorted(walked)
    assert [p for j in js if j["key"] == "pipeline.yml:produce" for _, p, _, _ in j["cmds"]][0][:2] == ["torch", "kokoro"]      # requirements.txt is read


def test_every_import_the_code_can_reach_is_installed_by_its_job():
    bad, stale = import_faults(jobs())
    assert not bad and not stale, "\n".join(bad + stale)


def test_every_env_name_the_code_reads_is_passed_by_its_job_or_judged():
    bad, stale = env_faults(jobs())
    assert not bad and not stale, "\n".join(bad + stale)


def test_no_wait_of_the_code_outlasts_its_job():
    bad, rows = time_faults(jobs())
    assert {k for k, _, _ in rows} >= {"brief.yml:run", "preprod.yml:preprod", "learn.yml:run"}, rows      # the waits are found where they are
    assert not bad, "\n".join(bad)


def test_the_guard_is_red_on_a_planted_fault():
    """The broken forms, one at a time: the tick's line without opencv (the 6 Dec crash), sheets.yml without GEMINI_KEY, brief.yml back at 20
    minutes, a package nobody named - each is red and names what is wrong."""
    js = jobs()
    tick = copy.deepcopy([j for j in js if j["key"] == "pipeline.yml:tick"])
    tick[0]["cmds"] = [(w, [p for p in pk if p != "opencv-python-headless"], e, f) for w, pk, e, f in tick[0]["cmds"]]
    assert any("imports cv2" in b for b in import_faults(tick)[0])
    sheets = copy.deepcopy([j for j in js if j["key"] == "sheets.yml:sheets"])
    sheets[0]["cmds"] = [(w, pk, e - {"GEMINI_KEY"}, f) for w, pk, e, f in sheets[0]["cmds"]]
    assert any("reads GEMINI_KEY" in b for b in env_faults(sheets)[0])
    brief = copy.deepcopy([j for j in js if j["key"] == "brief.yml:run"]); brief[0]["timeout"] = 20
    assert any("BATCH_MAX_WAIT_MIN" in b for b in time_faults(brief)[0])
    odd = copy.deepcopy(tick); odd[0]["cmds"] = [(w, pk + ["some-new-package"], e, f) for w, pk, e, f in odd[0]["cmds"]]
    assert any("some-new-package" in b for b in import_faults(odd)[0])


def test_a_short_path_is_still_short():
    """SHORT_PATH steps aside only while the code still returns first; the fake steps are skipped for names only while they set WI_FAKE."""
    src = open(os.path.join(ROOT, "whatifs", "preprod.py"), encoding="utf-8").read().splitlines()
    assert src[27].strip().startswith("if check_only: return"), src[27]
    assert set(SHORT_PATH) == {"preprod.yml:due"}
    fakes = {j["key"] for j in jobs() for _, _, _, f in j["cmds"] if f}
    assert fakes == {"checks.yml:guard_and_rehearsal"}, fakes
