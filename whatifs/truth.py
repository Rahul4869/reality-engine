"""Truth Registry: the single statement of what is current and what is retired, and the scanner that enforces it in docs, docstrings and prompts. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import ast, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CURRENT_DIR, ARCHIVE_DIR = "docs/CURRENT", "docs/ARCHIVE"
ARCHIVE_HEADER = "> HISTORICAL - DO NOT FOLLOW"
POINTER = "docs/CURRENT/SYSTEM.md"
REQUIRED_DOCS = ("SYSTEM.md", "CONCEPT.md", "OWNER_REQUIREMENTS_LEDGER.md", "ENFORCEMENT_MATRIX.md",
                "SETUP_GUIDE.md", "FIRST_RUN.md", "DAILY_ROUTINE.md", "MANUAL.md", "BYPRODUCTS.md")      # v12 B10 step 12 (6c): the buyer's five papers are required current docs too
# v12 B10 step 12: what a buyer's package may not carry. PERSONAL is the channel's public name and handle ONLY (DATA: a buyer's fork scans its own); his own
# name and any private word are read at build time from a file outside the tree (tools/package.py build(private=...)). The baseline is the counted places that
# still hold the name: INTERNAL ones (a comment, a docstring, the docs checker's own data, a test that pins the show) - every place that SHOWS the name reads
# the cell CHANNEL_NAME. It may only shrink: an entry above the real count fails, and so does a sum above the ceiling.
PERSONAL = ("Reality on Trial", "RealityOnTrial", "What If One Day")
PERSONAL_BASELINE = {
    "docs/CURRENT/CONCEPT.md": 1,
    "docs/CURRENT/SYSTEM.md": 1,
    "tests/test_docs_current.py": 1,
    "tests/test_v12_formats.py": 2,
    "tests/test_v12_release.py": 2,
    "tests/test_v9_render.py": 1,
    "tests/test_v9_show.py": 2,
    "whatifs/core.py": 3,
    "whatifs/show.py": 1,
    "whatifs/truth.py": 3,
}
PERSONAL_BASELINE_MAX = 17
# (file, kind) -> (count, reason): a hit of the other scans (e-mail, telephone, path, key shapes) that is named and explained; may only shrink too.
SCAN_BASELINE = {
    ("tests/test_v12_drawn.py", "phone"): (8, "a count of people (eight thousand million) in a counter graphic of the tests, never a telephone"),
    ("tests/test_v12_u1fix_219.py", "phone"): (1, "a count of people (eight thousand million) in a counter graphic of a test, never a telephone"),
    ("whatifs/drawn.py", "phone"): (1, "a count of people (eight thousand million) in the drawn graphic's golden example, never a telephone"),
    ("whatifs/fakes.py", "phone"): (1, "a count of people (eight thousand million) in the fake writer's graphic, never a telephone"),
    ("tests/test_v91_insights.py", "email"): (1, "an e-mail-shaped test string (a placeholder at a fake domain), never an address"),
    ("whatifs/smallwatch.json", "channel_id"): (61, "UPDATE 1 U2: the public YouTube ids of other channels of the niche that the small-channel watch reads, never his own channel nor a secret"),
    ("whatifs/core.py", "channel_id"): (26, "the public YouTube ids of other channels: 16 of the Observatory (OBS_WATCHLIST's default, STAGE 1B item 4) and 10 whose new hits the topics are read from (TREND_CHANNELS' default), each read from the channel's own page, never his own channel nor a secret"),
}
CLAUDE_MD_MAX_LINES = 200          # Anthropic's own target for a CLAUDE.md file; a longer file is followed less reliably
I = re.I

# Every retired concept is DATA. A line that matches `pattern` is a violation unless it also matches `unless` (the context in which naming the old
# thing is true, e.g. "off", "not adopted"). `scopes`: "docs" = current docs, CLAUDE.md, build prompts and module docstrings; "prompts" = every
# string the code can send to a model or write to the Sheet. `truth` is what replaced it (shown in the failure, so the fix is never a guess).
# Later batches append here (a concept the Council retires is banned everywhere on the next run). Never delete a rule: retired stays retired.
RETIRED = [
    {"id": "brand_what_ifs", "pattern": r"\bWhat[ -]Ifs\b|\bWhatIfs\b", "flags": 0, "unless": None, "scopes": ("docs", "prompts"),
     "truth": "the brand is Reality Engine; the show's name is the cell CHANNEL_NAME"},
    {"id": "old_month_cap", "pattern": r"(?:₹|\bRs\.?|\bINR)\s?4,?[07]00\b", "flags": 0, "unless": r"top-up|approved|rest of (the month|November)", "scopes": ("docs", "prompts"),
     "truth": "the cap is Rs 6,370 a month as shipped (the tools join part B, h6: the month's standing need for a new Sheet; was Rs 5,350, his item 395); the ceiling is Rs 20,000 a month for everything, Rs 13,500 of it the pipeline's and the rest his (his items 814, 830 and 1414), and until his tap Set Rs 20,000/month the cap cells stand lower; November 2026 only: Rs 5,226"},
    {"id": "kling_v3_path", "pattern": r"kling-video/v3/standard", "flags": I, "unless": None, "scopes": ("docs", "prompts"),
     "truth": "the hero clip model is the cell FAL_HERO_MODEL, picked by value from the table CLIP_MODELS (whatifs/clips.py); that old path was never a model fal lists"},
    {"id": "kling_25_hero", "pattern": r"Kling 2\.5 Turbo|kling-video/v2\.5-turbo", "flags": I, "unless": r"ladder|fallback|candidate|bake-?off", "scopes": ("docs",),
     "truth": "the hero clip model is picked by value from the table CLIP_MODELS (whatifs/clips.py): the best-ranked model the month's plan can pay; older Kling models exist only as fallback rungs of MODEL_LADDERS"},
    {"id": "table_read_room", "pattern": r"\btable[- ]read|\brole(?:[- ]play)?[- ]memos?\b", "flags": I, "unless": r"\bv1\b|optional|off by default|\bno role|does not use", "scopes": ("docs",),
     "truth": "the writers' room is v2 (diverse drafts + blind cross-family jury + one checklist revision); the table read belongs to the optional room v1"},
    {"id": "life_layer_active", "pattern": r"LIFE_LAYER", "flags": 0, "unless": r"\boff\b|FALSE|ineffective|replaced", "scopes": ("docs",),
     "truth": "the breathing warp is OFF (measured ineffective); the world particle layer replaced it"},
    {"id": "technique_library_core", "pattern": r"Technique_Library", "flags": 0, "unless": r"outlier", "scopes": ("docs",),
     "truth": "Technique_Library is the outlier-video library; the learning core uses Technique_Evidence"},
    {"id": "case_file_you", "pattern": r"CASE FILE:? YOU", "flags": I, "unless": r"parked|not adopted|not current|R&D proposal", "scopes": ("docs", "prompts"),
     "truth": "CASE FILE: YOU is parked and may return only as an R&D proposal that wins in the Council"},
    {"id": "master_build_plans", "pattern": r"MASTER_BUILD|\bv9_2\b", "flags": 0, "unless": None, "scopes": ("docs", "prompts"),
     "truth": "the plan is the v12 Organisation build (BUILD_STATE.md of the build folder)"},
    {"id": "history_pointer", "pattern": r"KERNEL\.md|CHANGES\.md|DECISIONS\.md|PROMPT_LAPTOP_CHANGE|OWNER_LAPTOP_CHANGES", "flags": 0, "unless": r"ARCHIVE|HISTORICAL|history", "scopes": ("docs", "prompts"),
     "truth": "the only docs to follow are in docs/CURRENT (start at docs/CURRENT/SYSTEM.md)"},
    {"id": "kernel_rule_number", "pattern": r"\bK\d{1,3}[a-z]?\b", "flags": 0, "unless": None, "scopes": ("docs",),
     "truth": "the numbered kernel rules are history; current rules are the checks listed in docs/CURRENT/ENFORCEMENT_MATRIX.md"},
    {"id": "old_version_tag", "pattern": r"\bv(?:7|8|9|10)(?:\.\d+)*[a-z]?\b", "flags": 0, "unless": None, "scopes": ("docs",),
     "truth": "current docs describe what the code does now, without the history of versions 7 to 10"},
    {"id": "old_long_cadence", "pattern": r"\btwice a week\b|\b2 long videos\b|\b8 (?:long )?videos (?:a|per) month", "flags": I, "unless": None, "scopes": ("docs", "prompts"),
     "truth": "long films come first, 3 a week and 5 after three in a row pass at the first try; lines for viewers say 'every week'"},
    {"id": "no_kling_statement", "pattern": r"ffmpeg[- ]only|\bno[- ]Kling\b|without Kling", "flags": I, "unless": None, "scopes": ("docs",),
     "truth": "long films are drawn by our own stage or painted, then joined by ffmpeg; only the older long videos, which rest, buy clips"},
    {"id": "daily_shorts_cadence", "pattern": r"SHORTS_PER_DAY|SHORTS_KLING_EVERY|REPLAN_MAX_SHORTS_PER_DAY|\bShorts ?(?:per|/) ?day\b|\bdaily Shorts\b|\b1\.5 (?:standalone )?Shorts\b", "flags": I, "unless": None, "scopes": ("docs", "prompts"),
     "truth": "the Shorts cadence is set in weeks: SHORTS_PER_WEEK (3) and SHORTS_PER_MONTH (12); a Short is a scene of a long film drawn upright"},
    {"id": "cutdown_reels", "pattern": r"REELS_PER_VIDEO|REEL_STYLE\b|REEL[234]_DELAY_MIN|REEL1_SHORTS_ON|(?i:\bbridge (?:Shorts?|reels?)\b|\b(?:Shorts?|reels?) cut from (?:each|every|the|a) long video|\b[24] (?:Shorts|reels) (?:per|a|from each) (?:long )?video)",
     "flags": 0, "unless": r"\bno\b|\bnot\b|never|retired|gone|removed|history", "scopes": ("docs", "prompts"),
     "truth": "a Short is an upright scene of a long film, drawn again for the upright picture and never cut out of the wide one, each sent through whatifs/release.py; the pull from a Short to its long video is the related-video link, set by hand"},
    {"id": "presenter_silhouette", "pattern": r"(?i)\bonly as silhouettes?\b|\bpresenter silhouettes?\b|\bprocedural silhouette\b|\bfell back to a silhouette\b|\(silhouette\b|\bsilhouette behind\b|\bSilhouetted person\b",
     "flags": 0, "unless": r"\bno\b|\bnot\b|never|retired|gone|removed|deleted|history", "scopes": ("docs", "prompts"),
     "truth": "a character is drawn or absent: it appears only as its approved character art (whatifs/living.py); without approved art nobody is shown and no shape is ever drawn in its place"},
    {"id": "shorts_cut_from_it", "pattern": r"\bShorts? cut from it\b", "flags": I, "unless": r"\bno\b|\bnot\b|never|retired|gone|removed|history", "scopes": ("docs", "prompts"),
     "truth": "a Short is an upright scene of a long film, drawn again for the upright picture and never cut out of the wide one"},
]

# Ratchet baseline for the "prompts" scope: strings in code that MUST name an old value (a one-time setting move has to say what it replaces).
# (file, rule id) -> (allowed count, reason). More hits than allowed fail; fewer also fail (prune the entry), so the list can only shrink.
BASELINE = {
    ("whatifs/manage.py", "old_month_cap"): (1, "log line of the one-time cap move that already ran on the live Sheet"),
    ("whatifs/manage.py", "kling_v3_path"): (1, "the one-time correction names the wrong model id it replaces"),
    ("whatifs/manage.py", "daily_shorts_cadence"): (3, "the one-time move names the three retired cadence cells it marks on a live Sheet"),
    ("whatifs/manage.py", "cutdown_reels"): (6, "the one-time move names the six retired cut-down cells it marks on a live Sheet"),
}

_CACHE: dict = {}

def reset():
    _CACHE.clear()

def _read(path):
    with open(path, encoding="utf-8", errors="ignore") as f: return f.read()

def _rel(root, p):
    return os.path.relpath(p, root).replace(os.sep, "/")

def doc_files(root=None):
    """The files a build or setup chat is told to follow: docs/CURRENT, CLAUDE.md, README.md, the Mission Control guide and the build-workflow prompt."""
    root = root or ROOT; out = []
    for dp, _, fn in os.walk(os.path.join(root, *CURRENT_DIR.split("/"))):
        out += [os.path.join(dp, f) for f in sorted(fn) if f.endswith(".md")]
    for rel in ("CLAUDE.md", "README.md", ".github/workflows/claude-build.yml"):
        p = os.path.join(root, *rel.split("/"))
        if os.path.exists(p): out.append(p)
    mc = os.path.join(root, "mission_control")
    if os.path.isdir(mc): out += [os.path.join(mc, f) for f in sorted(os.listdir(mc)) if f.endswith(".md")]
    if os.path.isdir(mc): out += [os.path.join(mc, f) for f in sorted(os.listdir(mc)) if f.endswith(".js")]       # v12 B10 step 12: the Worker's own comments name docs too
    return out

def code_files(root=None):
    root = root or ROOT; out = []
    for d in ("whatifs", "tools"):                                   # sub-packages too (whatifs/org): an org module is a prompt source like any other
        for dp, dn, fn in os.walk(os.path.join(root, d)):
            dn[:] = sorted(x for x in dn if x != "__pycache__")
            out += [os.path.join(dp, f) for f in sorted(fn) if f.endswith(".py")]
    return out

def _is_doc(node):
    b = getattr(node, "body", None)
    return bool(b) and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) and isinstance(b[0].value.value, str)

def _code_texts(root):
    """Per code file: (rel, module docstring or None, [(line number, text) for every string constant that is not a docstring])."""
    out = []
    for p in code_files(root):
        rel = _rel(root, p); src = _read(p)
        if not src.strip(): continue
        try: tree = ast.parse(src)
        except SyntaxError: out.append((rel, None, [])); continue
        skip = set()
        for n in ast.walk(tree):
            if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and _is_doc(n): skip.add(id(n.body[0].value))
        mod_doc = tree.body[0].value.value if _is_doc(tree) else None
        strings = [(n.lineno, n.value) for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip and len(n.value) > 3]
        out.append((rel, mod_doc, strings))
    return out

def hits(line, scope):
    """The retired rules a single line breaks in a scope."""
    out = []
    for r in RETIRED:
        if scope not in r["scopes"] or not re.search(r["pattern"], line, r["flags"]): continue
        if r["unless"] and re.search(r["unless"], line, I): continue
        out.append(r)
    return out

def _scan_text(rel, text, scope, first_line=1):
    return [{"file": rel, "line": first_line + i, "rule": r["id"], "truth": r["truth"], "text": ln.strip()[:120]}
            for i, ln in enumerate(str(text).splitlines()) for r in hits(ln, scope)]

def scan(root=None):
    """Every retired concept found in the current docs, module docstrings and code strings (after the reviewed baseline). Cached per root."""
    root = root or ROOT
    if ("scan", root) in _CACHE: return _CACHE[("scan", root)]
    found = []
    for p in doc_files(root): found += _scan_text(_rel(root, p), _read(p), "docs")
    code = []
    for rel, mod_doc, strings in _code_texts(root):
        if mod_doc: found += _scan_text(rel, mod_doc, "docs")
        if rel == "whatifs/truth.py": continue                     # the registry has to name what it retires
        for ln, s in strings: code += _scan_text(rel, s, "prompts", ln)
    counts = {}
    for f in code: counts[(f["file"], f["rule"])] = counts.get((f["file"], f["rule"]), 0) + 1
    for key, (allowed, _why) in BASELINE.items():
        n = counts.get(key, 0)
        if n < allowed: found.append({"file": key[0], "line": 0, "rule": key[1], "truth": f"baseline allows {allowed} but only {n} found: lower the entry in truth.BASELINE", "text": "stale baseline"})
    found += [f for f in code if counts[(f["file"], f["rule"])] > BASELINE.get((f["file"], f["rule"]), (0, ""))[0]]
    _CACHE[("scan", root)] = found
    return found

def docstring_issues(root=None):
    """Every code module carries exactly one line: its purpose + the pointer to the current system doc. History never lives in a docstring."""
    root = root or ROOT; out = []
    for rel, mod_doc, _ in _code_texts(root):
        if mod_doc is None: out.append(f"{rel}: no module docstring (one line: purpose + 'See {POINTER}.')")
        elif len(mod_doc.strip().splitlines()) != 1 or POINTER not in mod_doc: out.append(f"{rel}: module docstring must be ONE line ending with 'See {POINTER}.'")
    return out

_PATH = re.compile(r"(?<![\w/.-])(?:docs|tools|whatifs|tests|handoff_v12|mission_control|\.github)/[\w./-]*\.(?:md|py|yml|js|mjs|html)\b")

def layout_issues(root=None):
    """docs/ = CURRENT + ARCHIVE only, plus the one generated month table (MONTH_MONEY.md, tools/gen_docs.py); ARCHIVE files are marked; CLAUDE.md is short and points only at CURRENT; every path a current doc names exists."""
    root = root or ROOT; out = []; docs = os.path.join(root, "docs")
    extra = sorted(set(os.listdir(docs)) - {"CURRENT", "ARCHIVE", "STORY_RULES_IN_LONG_FILMS.md", "MONTH_MONEY.md", "SILENT_MONTH.md", "OWNER_MONEY_DAY.md", "OWNER_IF_SOMETHING_IS_GONE.md"}) if os.path.isdir(docs) else ["(docs folder missing)"]      # the long films' story table lives at the path its test asks; MONTH_MONEY.md is the one generated month table
    if extra: out.append(f"docs/: only CURRENT and ARCHIVE may live here (the story table, the month table and the silent month excepted), found {', '.join(extra)}")
    for f in REQUIRED_DOCS:
        if not os.path.exists(os.path.join(root, *CURRENT_DIR.split("/"), f)): out.append(f"{CURRENT_DIR}/{f}: required current doc is missing")
    arch = os.path.join(root, *ARCHIVE_DIR.split("/"))
    for dp, _, fn in os.walk(arch) if os.path.isdir(arch) else []:
        for f in sorted(fn):
            if not _read(os.path.join(dp, f)).lstrip("﻿").startswith(ARCHIVE_HEADER): out.append(f"{_rel(root, os.path.join(dp, f))}: archive file must start with '{ARCHIVE_HEADER}'")
    cm = os.path.join(root, "CLAUDE.md")
    if not os.path.exists(cm): out.append("CLAUDE.md: missing")
    else:
        t = _read(cm)
        if len(t.splitlines()) > CLAUDE_MD_MAX_LINES: out.append(f"CLAUDE.md: {len(t.splitlines())} lines (max {CLAUDE_MD_MAX_LINES}; move detail into {CURRENT_DIR})")
        if CURRENT_DIR + "/" not in t: out.append(f"CLAUDE.md: must point at {CURRENT_DIR}/")
    for p in doc_files(root):
        rel = _rel(root, p)
        if not rel.endswith(".md"): continue
        for i, ln in enumerate(_read(p).splitlines(), 1):
            if ARCHIVE_DIR in ln and not re.search(r"histor|never follow|do not follow", ln, I): out.append(f"{rel}:{i}: names {ARCHIVE_DIR} without saying it is history")
            for m in _PATH.findall(ln):
                if not os.path.exists(os.path.join(root, *m.split("/"))): out.append(f"{rel}:{i}: names a file that does not exist ({m})")
    return out

def live_prompt_issues():
    """Prompt sources that change WITHOUT a merge: the owner's CONSTITUTION cell is read by every department, so it is scanned on every episode."""
    try:
        from .core import S
        return [f"Settings CONSTITUTION:{f['line']}: retired '{f['rule']}' -> {f['truth']}" for f in _scan_text("Settings CONSTITUTION", S("CONSTITUTION") or "", "prompts")]
    except Exception:
        return []

# ---------------- Settings cells that no code reads (found by the baseline re-check, 10 Nov 2026)
# A cell nothing reads is a promise nothing keeps: the Sheet and SYSTEM.md say a behaviour exists and no line of code executes it. Every cell of the
# DEFAULTS table must be named by code outside that table (as a word in a string, or by a name the code builds, e.g. f"PRICE_{F}_IN").
# The cells below were unread in every version ever pushed. key -> what is TRUE today. The list can only shrink: wire the cell and delete its entry,
# or retire it. Meanwhile its note in the table must start with NOT_ACTIVE. A NEW unread cell fails Plan Guard, the tests and check docs_current.
NOT_ACTIVE = "NOT ACTIVE"
UNREAD_SETTINGS = {
    "CACHE_ALIGN_EFFORT": "each call keeps the effort its task is routed with; two efforts on one cached prefix cost one extra cache write, logged on every run",
    "RUNTIME_HARD_MAX_SEC": "the ceiling the code enforces is RUNTIME_MAX_SEC (sampler and governor)",      # kept: a buyer's v9 Sheet (test_v91_matrix 91-92)
    "PKG_VARIANT_C_IMAGE": "the third packaging pair never gets an image of its own",      # kept: a buyer's v9 Sheet (test_v91_matrix 91-92)
    "PREMISE_BENCH_MAIL_MONTH": "no code writes or reads this bookkeeping cell",      # kept: a buyer's v9 Sheet (test_v91_matrix 91-92)
}
UNREAD_SETTINGS_MAX = 4          # ratchet: lower it with every cell that is wired or retired, never raise it
_WORD = re.compile(r"\b[A-Z][A-Z0-9_]{2,}\b")
_WILD = "[A-Z0-9_]+"
OTHER_READERS = ("mission_control", ".github/workflows")          # the dashboard Worker and the workflows may name a cell too

def _defaults_node(tree, name="DEFAULTS"):
    for n in getattr(tree, "body", []):
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets) and isinstance(n.value, (ast.Dict, ast.Tuple)): return n.value
    return None

def settings_cells(root=None):
    """{key: (line, default, note)} of the DEFAULTS table in whatifs/core.py, read from the source (no import: Plan Guard runs without packages)."""
    root = root or ROOT
    try: node = _defaults_node(ast.parse(_read(os.path.join(root, "whatifs", "core.py"))))
    except (OSError, SyntaxError): return {}
    out = {}
    for k, v in zip(node.keys, node.values) if node is not None else ():
        if not (isinstance(k, ast.Constant) and isinstance(k.value, str)): continue
        try: val = ast.literal_eval(v)
        except Exception: val = ()
        val = val if isinstance(val, tuple) else ()
        out[k.value] = (k.lineno, str(val[0]) if val else "", str(val[1]) if len(val) > 1 else "")
    return out

def _template(parts):
    """A regex for a name the code builds from constant pieces and inserted values, or None when the constant pieces are not name-like or too short."""
    const = "".join(p for p in parts if p is not None)
    if None not in parts or len(const) < 5 or not re.fullmatch(r"[A-Z0-9_]+", const): return None
    return "".join(_WILD if p is None else re.escape(p) for p in parts)

def _flat_add(n):
    return _flat_add(n.left) + _flat_add(n.right) if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) else [n]

def named_in_code(root=None):
    """(words, templates): every upper-case name in a string of the code (docstrings, comments and the DEFAULTS table itself do not count) and a
    regex for every name the code builds."""
    root = root or ROOT; words, templates = set(), set()
    for p in code_files(root):
        try: tree = ast.parse(_read(p))
        except SyntaxError: continue
        skip = set()
        for name in _LISTS.get(_rel(root, p), ()):
            table = _defaults_node(tree, name)
            if table is not None: skip |= {id(x) for x in ast.walk(table)}
        for n in ast.walk(tree):
            if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and _is_doc(n): skip.add(id(n.body[0].value))
        for n in ast.walk(tree):
            if id(n) in skip: continue
            if isinstance(n, ast.Constant) and isinstance(n.value, str): words.update(_WORD.findall(n.value))
            elif isinstance(n, ast.JoinedStr):
                t = _template([v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else None for v in n.values])
                if t: templates.add(t)
            elif isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
                t = _template([x.value if isinstance(x, ast.Constant) and isinstance(x.value, str) else None for x in _flat_add(n)])
                if t: templates.add(t)
    for d in OTHER_READERS:
        for dp, _, fn in os.walk(os.path.join(root, *d.split("/"))):
            for f in sorted(fn):
                if f.endswith((".js", ".mjs", ".html", ".yml")): words.update(_WORD.findall(_read(os.path.join(dp, f))))
    return words, templates

def unread_settings(root=None):
    """Settings cells that no code names: nothing can be reading them."""
    root = root or ROOT
    if ("unread", root) not in _CACHE:
        words, templates = named_in_code(root); pats = [re.compile(t) for t in sorted(templates)]
        _CACHE[("unread", root)] = [k for k in settings_cells(root) if k not in words and not any(p.fullmatch(k) for p in pats)]
    return list(_CACHE[("unread", root)])

def settings_issues(root=None):
    """A new unread cell, a listed cell that is read again or gone, a listed cell whose note does not say NOT ACTIVE, or a list that grew."""
    root = root or ROOT; out = []
    cells = settings_cells(root)
    if not cells: return []          # a tree without a settings table (a test fixture) has nothing to check; a test proves the real table is read in full
    unread = set(unread_settings(root))
    for k in sorted(unread - set(UNREAD_SETTINGS)):
        out.append(f"whatifs/core.py:{cells[k][0]}: Settings cell {k} is read by no code - wire it, or remove it; hard enforcement or it does not exist")
    for k in sorted(UNREAD_SETTINGS):
        if k not in cells: out.append(f"whatifs/truth.py: UNREAD_SETTINGS lists {k}, which is not a Settings cell any more - delete the entry")
        elif k not in unread: out.append(f"whatifs/truth.py: Settings cell {k} is read by code now - delete its UNREAD_SETTINGS entry and the NOT ACTIVE mark in its note")
        elif not cells[k][2].startswith(NOT_ACTIVE): out.append(f"whatifs/core.py:{cells[k][0]}: the note of the unread cell {k} must start with '{NOT_ACTIVE}'")
    for k in sorted(set(cells) - unread):
        if cells[k][2].startswith(NOT_ACTIVE) and k not in UNREAD_SETTINGS: out.append(f"whatifs/core.py:{cells[k][0]}: {k} is read by code but its note says '{NOT_ACTIVE}'")
    if len(UNREAD_SETTINGS) > UNREAD_SETTINGS_MAX: out.append(f"whatifs/truth.py: UNREAD_SETTINGS grew to {len(UNREAD_SETTINGS)} (limit {UNREAD_SETTINGS_MAX}): the list may only shrink")
    return out

# ---------------- Sheet tabs nothing uses and functions nothing calls (same re-check, same rule: built but never wired = it does not exist)
# A tab no code names stays empty for ever; a function no production code names is a feature that exists only in its own definition (and perhaps in
# a test). Each entry says what is TRUE today or which batch wires it. Both lists may only shrink; a NEW unused tab or uncalled function fails
# Plan Guard, the tests and check docs_current. A function reached only by a built name (getattr with a string) belongs on the list with that reason.
UNUSED_TABS = {
    "Repairs": "no code writes or reads it: the repair robot counts its repairs from the pull requests on GitHub",      # kept: a buyer's v9 Sheet (test_v91_matrix 91-92)
}
UNWIRED_FUNCTIONS = {
    "whatifs/models.py:aligned_effort": "never called (see UNREAD_SETTINGS, CACHE_ALIGN_EFFORT)",
}
UNUSED_TABS_MAX, UNWIRED_FUNCTIONS_MAX = 1, 1          # ratchets: lower them with every entry that is wired or removed, never raise them
_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_LISTS = {"whatifs/core.py": ("DEFAULTS", "TABS", "NEVER_READ", "OLDER_ROAD"), "whatifs/truth.py": ("UNREAD_SETTINGS", "UNUSED_TABS", "UNWIRED_FUNCTIONS", "OLD_DOORS", "NAMED_ONLY_SETTINGS", "NAMED_ONLY_FUNCTIONS")}      # tables that LIST names: being listed is not being used

def _production_text(root):
    """{rel: text} of everything that can USE a name: the code, the workflows, the dashboard. The listing tables are blanked out."""
    out = {}
    for p in code_files(root):
        rel = _rel(root, p); src = _read(p)
        if rel in _LISTS:
            try: tree = ast.parse(src)
            except SyntaxError: tree = None
            lines = src.split("\n")
            for n in getattr(tree, "body", []):
                if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in _LISTS[rel] for t in n.targets):
                    for i in range(n.lineno - 1, n.end_lineno): lines[i] = ""
            src = "\n".join(lines)
        out[rel] = src
    for d in OTHER_READERS:
        for dp, _, fn in os.walk(os.path.join(root, *d.split("/"))):
            for f in sorted(fn):
                if f.endswith((".js", ".mjs", ".html", ".yml")): out[_rel(root, os.path.join(dp, f))] = _read(os.path.join(dp, f))
    return out

def table_keys(root=None, name="TABS"):
    """The keys of a dict table in whatifs/core.py, read from the source."""
    try: node = _defaults_node(ast.parse(_read(os.path.join(root or ROOT, "whatifs", "core.py"))), name)
    except (OSError, SyntaxError): return []
    return [k.value for k in node.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)] if node is not None else []

def unused(root=None):
    """(tabs, functions): tabs of core.TABS that no code names in quotes; functions of whatifs/ whose name appears in production only where it is defined."""
    root = root or ROOT
    if ("unused", root) not in _CACHE:
        texts = _production_text(root); joined = "\n".join(texts.values()); count = {}
        for w in _IDENT.findall(joined): count[w] = count.get(w, 0) + 1
        tabs = [t for t in table_keys(root, "TABS") if ('"' + t + '"') not in joined and ("'" + t + "'") not in joined]
        defs = {}
        for rel, src in sorted(texts.items()):
            if not (rel.startswith("whatifs/") and rel.endswith(".py")): continue
            try: tree = ast.parse(src)
            except SyntaxError: continue
            for n in ast.walk(tree):
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("__"): defs.setdefault(n.name, []).append(rel)
        funcs = sorted(f"{rels[0]}:{name}" for name, rels in defs.items() if count.get(name, 0) <= len(rels))
        _CACHE[("unused", root)] = (tabs, funcs)
    return tuple(list(x) for x in _CACHE[("unused", root)])

def wiring_issues(root=None):
    """A new unused tab or uncalled function, a listed one that is used again or gone, or a list that grew."""
    root = root or ROOT
    if not table_keys(root, "TABS"): return []          # a test fixture without the tables
    tabs, funcs = unused(root); out = []
    for kind, found, listed, limit in (("Sheet tab", tabs, UNUSED_TABS, UNUSED_TABS_MAX), ("function", funcs, UNWIRED_FUNCTIONS, UNWIRED_FUNCTIONS_MAX)):
        name = "UNUSED_TABS" if kind == "Sheet tab" else "UNWIRED_FUNCTIONS"
        for x in sorted(set(found) - set(listed)): out.append(f"{x}: this {kind} is used by no production code - wire it or remove it; built but never wired does not exist")
        for x in sorted(set(listed) - set(found)): out.append(f"whatifs/truth.py: {name} lists {x}, which is used now or gone - delete the entry")
        if len(listed) > limit: out.append(f"whatifs/truth.py: {name} grew to {len(listed)} (limit {limit}): the list may only shrink")
    return out

# ---------------- PATCH2 (audit MED 4 and MED 5): reached BY A CALLER, not named somewhere. The two readers above pass a cell that stands in any string and a
# function whose name stands in any text (a comment, a help string). These are stricter: a cell must be the argument of a call, the key of a subscript, a name the
# code builds or a word of the dashboard and the workflows; a function must be loaded as a name or an attribute, or be the string argument of a call. What the
# older readers pass and these do not was measured once on this tree and is listed below: both lists may only shrink, and a NEW one fails Plan Guard, the tests
# and check docs_current. Not judged here: a name defined in several modules is cleared by a caller of any of them (a resolver is a build, not a patch).
NAMED_ONLY_SETTINGS = {
    "DRIFT_BAND_FLOOR_PCT": 1,
    "DRIFT_BAND_SIMILAR": 1,
    "DRIFT_BAND_SLOP": 1,
    "DRIFT_BAND_SOURCED_PCT": 1,
    "DRIFT_BAND_VARIETY": 1,
    "HD_GUARD_MIN": 1,
    "HD_STEP_MIN": 1,
    "INSIDE_MIN_PCT_F1": 1,
    "INSIDE_MIN_PCT_F2": 1,
    "INSIDE_MIN_PCT_F3": 1,
    "JOKE_EVERY_SEC_SHORT": 1,
    "LECTURE_MAX_F1": 1,
    "LECTURE_MAX_F2": 1,
    "LECTURE_MAX_F3": 1,
    "PIECE_MAX_SEC": 1,
    "PIECE_MAX_SEC_OPENING": 1,
    "REPLAN_FLOOR_INR": 1,
    "REPLAN_LASTWEEK_FLOOR_INR": 1,
    "SHORT_MAX_S_S1": 1,
    "SHORT_MAX_S_S2": 1,
    "SHORT_MAX_S_S3": 1,
}
NAMED_ONLY_FUNCTIONS = {
    "whatifs/cutmap.py:apply_to_timeline": 1,
    "whatifs/drift.py:probe_anth_version": 1,
    "whatifs/drift.py:probe_graph_wa": 1,
    "whatifs/drift.py:probe_page_key": 1,
    "whatifs/drift.py:probe_search_tool": 1,
    "whatifs/drift.py:probe_voices": 1,
    "whatifs/fakes.py:reset": 1,
}
NAMED_ONLY_SETTINGS_MAX, NAMED_ONLY_FUNCTIONS_MAX = 21, 7          # ratchets: the measured sizes; lower them with every entry that is wired or removed, never raise them

def caller_names(root=None):
    """(args, loads): every string that is an argument of a call or the key of a subscript, and every name the code loads (a name or an attribute). The
    listing tables (_LISTS) do not count."""
    root = root or ROOT
    if ("callers", root) not in _CACHE:
        args, loads = set(), set()
        for p in code_files(root):
            try: tree = ast.parse(_read(p))
            except SyntaxError: continue
            skip = set()
            for n in tree.body:
                if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in _LISTS.get(_rel(root, p), ()) for t in n.targets): skip |= {id(x) for x in ast.walk(n)}
            for n in ast.walk(tree):
                if id(n) in skip: continue
                if isinstance(n, ast.Call): args.update(a.value for a in list(n.args) + [k.value for k in n.keywords] if isinstance(a, ast.Constant) and isinstance(a.value, str))
                elif isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str): args.add(n.slice.value)
                elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load): loads.add(n.id)
                elif isinstance(n, ast.Attribute): loads.add(n.attr)
        _CACHE[("callers", root)] = (args, loads)
    return _CACHE[("callers", root)]

def named_only(root=None):
    """(cells, functions), each sorted: what the older readers pass and no caller reaches (the note above the two lists says what a caller is)."""
    root = root or ROOT
    if ("named_only", root) not in _CACHE:
        args, loads = caller_names(root); _words, templates = named_in_code(root); pats = [re.compile(t) for t in sorted(templates)]; other = set()
        for d in OTHER_READERS:
            for dp, _, fn in os.walk(os.path.join(root, *d.split("/"))):
                for f in sorted(fn):
                    if f.endswith((".js", ".mjs", ".html", ".yml")): other.update(_IDENT.findall(_read(os.path.join(dp, f))))
        unread = set(unread_settings(root)); old = set(unused(root)[1]); defs = {}
        cells = sorted(k for k in settings_cells(root) if k not in unread and k not in args and k not in other and not any(p.fullmatch(k) for p in pats))
        for p in code_files(root):
            rel = _rel(root, p)
            if not rel.startswith("whatifs/"): continue
            try: tree = ast.parse(_read(p))
            except SyntaxError: continue
            for n in ast.walk(tree):
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("__"): defs.setdefault(n.name, []).append(rel)
        fns = sorted(f"{sorted(rels)[0]}:{name}" for name, rels in defs.items() if name not in loads and name not in args and name not in other and f"{sorted(rels)[0]}:{name}" not in old)
        _CACHE[("named_only", root)] = (cells, fns)
    return tuple(list(x) for x in _CACHE[("named_only", root)])

def caller_issues(root=None):
    """A NEW cell or function no caller reaches (beyond the two measured lists), a listed one that is reached now or gone, or a list that grew. Judged on this
    checkout only: the lists are its own measure, a fixture tree has none."""
    root = root or ROOT
    if os.path.abspath(root) != os.path.abspath(ROOT): return []
    if not table_keys(root, "TABS"): return []          # a test fixture without the tables, though this file was copied into it (as wiring_issues)
    cells, fns = named_only(root); out = []
    for kind, found, listed, limit, name in (("Settings cell", cells, NAMED_ONLY_SETTINGS, NAMED_ONLY_SETTINGS_MAX, "NAMED_ONLY_SETTINGS"), ("function", fns, NAMED_ONLY_FUNCTIONS, NAMED_ONLY_FUNCTIONS_MAX, "NAMED_ONLY_FUNCTIONS")):
        for x in sorted(set(found) - set(listed)): out.append(f"{x}: this {kind} is named in the code but no caller reaches it - read it through a call, or remove it")
        for x in sorted(set(listed) - set(found)): out.append(f"whatifs/truth.py: {name} lists {x}, which a caller reaches now or which is gone - delete the entry")
        if len(listed) > limit: out.append(f"whatifs/truth.py: {name} grew to {len(listed)} (limit {limit}): the list may only shrink")
    return out

# ---------------- one door for every upright video (v12 V2c-b2b: counted from the code, the defaults would have posted about 38 short videos a
# month through FOUR doors, three of them with one text for every platform, an ask and nothing read back). A short video reaches a platform through
# Publishing's own run in whatifs/release.py (a receipt for every row of the release sheet) and nowhere else. The doors below are older than that
# run: each is OFF unless the owner switches it on, and each says what is true today. The list may only shrink - a door is taken off it by sending
# its upload through whatifs/release.py or by removing the track; a NEW door fails Plan Guard, the tests and check docs_current.
DOOR_HOME = ("whatifs/release.py", "whatifs/publish.py")          # Publishing's run, and the platform calls it is built from
DOOR_CALLS = ("ig_reel", "fb_reel", "fb_video")                                # a Reel on Instagram / on Facebook; and yt_upload(..., short=True): a YouTube Short
OLD_DOORS = {}                     # v12 B10 (issues 136, 137, 160): three doors are deleted and a special is made and HELD - none is left
OLD_DOORS_MAX = 0          # ratchet: lower it with every door that is rebuilt on whatifs/release.py or removed, never raise it

def short_doors(root=None):
    """Every function of whatifs/ outside Publishing's own run that uploads an upright video: it calls `ig_reel` or `fb_reel`, or `yt_upload` with
    `short` set. Returned as 'file:function' (the outermost function that holds the call), read from the source."""
    root = root or ROOT
    if ("doors", root) not in _CACHE:
        out = set()
        for p in code_files(root):
            rel = _rel(root, p)
            if not (rel.startswith("whatifs/") and rel.endswith(".py")) or rel in DOOR_HOME: continue
            try: tree = ast.parse(_read(p))
            except SyntaxError: continue
            for fn in tree.body:
                if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)): continue
                for n in ast.walk(fn):
                    if not isinstance(n, ast.Call): continue
                    name = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")
                    short = any(k.arg == "short" and not (isinstance(k.value, ast.Constant) and k.value.value is False) for k in n.keywords)
                    if name in DOOR_CALLS or (name == "yt_upload" and short): out.add(f"{rel}:{fn.name}")
        _CACHE[("doors", root)] = sorted(out)
    return list(_CACHE[("doors", root)])

def door_issues(root=None):
    """A new door for short videos, a listed one that is gone, or a list that grew."""
    root = root or ROOT
    try: home = _read(os.path.join(root, "whatifs", "publish.py"))
    except OSError: home = ""
    if "def ig_reel(" not in home: return []          # a test fixture without the platform calls: there is no door to judge
    found = short_doors(root); out = []
    for x in sorted(set(found) - set(OLD_DOORS)):
        out.append(f"{x}: uploads an upright video outside whatifs/release.py - a short video reaches a platform only through Publishing's own run (release.short), with a receipt for every row")
    for x in sorted(set(OLD_DOORS) - set(found)): out.append(f"whatifs/truth.py: OLD_DOORS lists {x}, which uploads nothing any more or is gone - delete the entry and lower OLD_DOORS_MAX")
    if len(OLD_DOORS) > OLD_DOORS_MAX: out.append(f"whatifs/truth.py: OLD_DOORS grew to {len(OLD_DOORS)} (limit {OLD_DOORS_MAX}): the list may only shrink")
    return out

# ---------------- ONE door to the public (job 26 T11): every call that can make a film public asks whatifs/publicdoor.py first, in the same function.
PUBLIC_HOME = ("whatifs/publish.py", "whatifs/publicdoor.py")     # the platform calls themselves, and the door
PUBLIC_CALLS = ("yt_upload", "yt_schedule", "yt_set_privacy", "ig_reel", "fb_reel", "fb_video", "fb_reel_finish", "_ig_finish", "drive_upload")
PUBLIC_ASKS = ("may_go_public", "ask")                             # publicdoor's two questions
PUBLIC_EXEMPT = {                                                  # may only shrink; each says why it is not a film going public
    "whatifs/voice_lab.py:main": "a public Drive link of a voice sample for his ear, not a film",
    "whatifs/voice_trial.py:_blind": "holds `up`: a voice sample's Drive link, not a film",
    "whatifs/voice_trial.py:_trial": "holds `up`: a voice sample's Drive link, not a film",
    "whatifs/voice_trial.py:up": "a voice sample's Drive link, not a film",
}
PUBLIC_EXEMPT_MAX = 4

def _public_call(n):
    """True when a call of the set can make something public: yt_upload with no privacy and no publish_at, or either one not a constant;
    yt_schedule always; yt_set_privacy and drive_upload unless their privacy is a constant that is not public; ig_reel, fb_reel, fb_video, fb_reel_finish, _ig_finish always."""
    name = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")
    if name not in PUBLIC_CALLS: return False
    kw = {k.arg: k.value for k in n.keywords if k.arg}
    const = lambda v: isinstance(v, ast.Constant)
    if name == "yt_upload":
        pv, pa = kw.get("privacy"), kw.get("publish_at")
        if pv is not None and const(pv) and pv.value not in (None, "public"): return False
        if pv is None and pa is not None and const(pa) and pa.value is None: return True
        return pv is None or not const(pv) or pv.value in (None, "public") or (pa is not None and not const(pa))
    if name == "yt_set_privacy":
        v = n.args[1] if len(n.args) > 1 else kw.get("privacy")
        return not (v is not None and const(v) and v.value != "public")
    if name == "drive_upload":
        v = kw.get("public"); return v is not None and not (const(v) and v.value is False)
    return True

def public_doors(root=None):
    """Every function of whatifs/ (outside the platform calls and the door) with a call that can make a film public, as 'file:function', with
    True when that function also asks the door (publicdoor.may_go_public or publicdoor.ask)."""
    root = root or ROOT
    if ("public", root) not in _CACHE:
        out = {}
        for p in code_files(root):
            rel = _rel(root, p)
            if not (rel.startswith("whatifs/") and rel.endswith(".py")) or rel in PUBLIC_HOME: continue
            try: tree = ast.parse(_read(p))
            except SyntaxError: continue
            for fn in [x for x in ast.walk(tree) if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef))]:
                calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call)]
                if not any(_public_call(n) for n in calls): continue
                asks = any((n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")) in PUBLIC_ASKS for n in calls)
                out[f"{rel}:{fn.name}"] = out.get(f"{rel}:{fn.name}", True) and asks
        _CACHE[("public", root)] = out
    return dict(_CACHE[("public", root)])

def public_door_issues(root=None):
    """A function that can make a film public without asking the door, an exempt entry that is gone or now asks, or an exempt list that grew."""
    root = root or ROOT
    try: home = _read(os.path.join(root, "whatifs", "publicdoor.py"))
    except OSError: home = ""
    if "def may_go_public(" not in home: return []      # a test fixture without the door: nothing to judge
    found = public_doors(root); out = []
    for x, asks in sorted(found.items()):
        if not asks and x not in PUBLIC_EXEMPT:
            out.append(f"{x}: can make a film public without asking whatifs/publicdoor.py - call may_go_public (or ask) first in the same function")
    for x in sorted(PUBLIC_EXEMPT):
        if x not in found or found[x]: out.append(f"whatifs/truth.py: PUBLIC_EXEMPT lists {x}, which no longer makes anything public without the door - delete the entry and lower PUBLIC_EXEMPT_MAX")
    if len(PUBLIC_EXEMPT) > PUBLIC_EXEMPT_MAX: out.append(f"whatifs/truth.py: PUBLIC_EXEMPT grew to {len(PUBLIC_EXEMPT)} (limit {PUBLIC_EXEMPT_MAX}): the list may only shrink")
    return out

FFMPEG_ACTION = "./.github/actions/ffmpeg"
FFMPEG_BOUNDS = ("timeout 420", "timeout 600", "archive.ubuntu.com", "ffmpeg -version > /dev/null 2>&1 && ffprobe -version", "::error title=$p could not be installed")
def workflow_issues(root=None):
    """v12 B10 (issue 94): no workflow installs a package on its own - ffmpeg comes through the one bounded action, and the action keeps its bounds."""
    base = root or ROOT; wf = os.path.join(base, ".github", "workflows"); out = []; named = False
    if not os.path.isdir(wf): return out
    for f in sorted(x for x in os.listdir(wf) if x.endswith((".yml", ".yaml"))):
        t = _read(os.path.join(wf, f))
        if re.search(r"apt-get .*install", t): out.append(f".github/workflows/{f}: installs a package on its own - use {FFMPEG_ACTION}")
        if "ffmpeg" in t and (f"uses: {FFMPEG_ACTION}" not in t or any(re.search(r"^\s*(?:- )?run:[^\n#]*\bffmpeg\b", j, re.M) and f"uses: {FFMPEG_ACTION}" not in j
                                                                   for j in re.split(r"(?m)^  (?=[\w-]+:\s*$)", t))):      # M11: each job for itself - Checks has two that need it
            out.append(f".github/workflows/{f}: names ffmpeg but does not use {FFMPEG_ACTION}")
        named = named or "ffmpeg" in t
    a = os.path.join(base, ".github", "actions", "ffmpeg", "action.yml")
    if not named and not os.path.exists(a): return out                 # no workflow needs ffmpeg (a mini repository of the truth tests): no action to keep
    t = _read(a) if os.path.exists(a) else ""
    out += [f".github/actions/ffmpeg/action.yml: the bounded install lost '{need}'" for need in FFMPEG_BOUNDS if need not in t]
    if not re.search(r"ffmpeg could not be installed[^\n]*\n\s*exit 1", t): out.append(".github/actions/ffmpeg/action.yml: a failed install no longer stops the job")
    return out

def issues(root=None, runtime=False):
    """Everything that would make a new chat (or a model prompt) act on a retired concept. Empty list = one current truth."""
    root = root or ROOT
    out = [f"{f['file']}:{f['line']}: retired '{f['rule']}' ({f['text']}) -> {f['truth']}" for f in scan(root)]
    if ("layout", root) not in _CACHE: _CACHE[("layout", root)] = docstring_issues(root) + layout_issues(root) + settings_issues(root) + wiring_issues(root) + caller_issues(root) + door_issues(root) + public_door_issues(root) + workflow_issues(root)
    out += _CACHE[("layout", root)]
    if runtime: out += live_prompt_issues()
    return out

if __name__ == "__main__":
    import sys
    bad = issues()
    print("TRUTH: " + ("GREEN" if not bad else "RED")); [print("  -", b) for b in bad]
    sys.exit(1 if bad else 0)
