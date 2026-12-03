"""Guide check: reads a guide paper and returns every fault - a step without its CHECK, a name the code does not hold, a quoted output line the code never prints. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import ast, functools, os, re, sys

if __package__ in (None, ""): sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools import package as PK

ROOT = PK.ROOT
GUIDES = ("docs/CURRENT/SETUP_GUIDE.md", "docs/CURRENT/FIRST_RUN.md", "docs/CURRENT/DAILY_ROUTINE.md")       # the three guides a buyer follows, step by step
WORDS = ("TRUE", "FALSE", "GREEN", "RED")                                                                     # the capital words a guide may show without a cell behind them
EXTS = (".py", ".md", ".yml", ".json", ".js", ".txt")
STEP_RE = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?\d+\.\s")                                                   # "n. WHO | DO: ... | CHECK: ... | IF RED: ..." - the one form of a step
TICK_RE = re.compile(r"`([^`\n]+)`")
TAB_RE = re.compile(r"\btabs?\s*$", re.I)
CLI_RE = re.compile(r"cli\s+(\w+)(?:\s.*)?")
KEY_RE = re.compile(r"[A-Z][A-Z0-9_]{3,}")


def _cli_commands(root):
    """The commands of `cli.main`: every string `cmd` is compared with (`cmd == "x"`, `cmd in ("x", "y")`), read with ast, never run."""
    with open(os.path.join(root, "whatifs", "cli.py"), encoding="utf-8") as f: tree = ast.parse(f.read())
    out = set()
    for fn in ast.walk(tree):
        if not (isinstance(fn, ast.FunctionDef) and fn.name == "main"): continue
        for n in ast.walk(fn):
            if isinstance(n, ast.Compare) and isinstance(n.left, ast.Name) and n.left.id == "cmd":
                for c in n.comparators:
                    out |= {x.value for x in ([c] if isinstance(c, ast.Constant) else getattr(c, "elts", [])) if isinstance(x, ast.Constant) and isinstance(x.value, str)}
    return out

def _constants(root):
    """Every string constant of `whatifs/` and `tools/` - the fixed parts of an f-string included - so a line a guide quotes can be found in code."""
    out = []
    for top in ("whatifs", "tools"):
        for dp, dn, fn in os.walk(os.path.join(root, top)):
            dn[:] = sorted(d for d in dn if d != "__pycache__")
            for name in sorted(fn):
                if not name.endswith(".py"): continue
                try:
                    with open(os.path.join(dp, name), encoding="utf-8") as f: tree = ast.parse(f.read())
                except (OSError, SyntaxError, ValueError): continue
                docs = {id(b.body[0].value) for b in ast.walk(tree) if isinstance(b, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and b.body and isinstance(b.body[0], ast.Expr) and isinstance(b.body[0].value, ast.Constant)}
                out += [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]
    return out

def _paths(root):
    """The tracked files, and the files git would add (not ignored): a paper typed beside the file it names stands before the commit."""
    out = set(PK.tracked(root, strict=False))
    if os.path.exists(os.path.join(root, ".git")):
        try: out |= {p for p in PK._git(root, "ls-files", "-o", "--exclude-standard", "-z").decode("utf-8").split(chr(0)) if p}
        except PK.PackageError: pass
    return out

@functools.lru_cache(maxsize=4)
def _known(root):
    """What the guides may name: commands, cells, secrets, tabs, tracked paths, string constants. One read of the code per folder."""
    from whatifs import core
    return {"cli": _cli_commands(root), "keys": set(core.DEFAULTS) | set(PK.SECRET_NAMES) | set(WORDS), "tabs": set(core.TABS),
            "paths": _paths(root), "consts": _constants(root)}

def _path_ok(text, paths):
    t = text.rstrip("/")
    return text in paths or t in paths or any(p.startswith(t + "/") for p in paths)

def _lookup(text, before, K):
    """The fault for one backticked text, or "". Looked up only in the shapes of the memo (step 12 (f) 2); anything else is a value."""
    if TAB_RE.search(before):                                                      # (iv) the backticked word after "tab"
        return "" if text in K["tabs"] else f"`{text}` is not a tab of TABS"
    m = CLI_RE.fullmatch(text)
    if m:                                                                          # (i) `cli <word>`
        return "" if m.group(1) in K["cli"] else f"`{text}` is not a command of cli.main"
    if KEY_RE.fullmatch(text):                                                     # (ii) a cell, a secret or one of the four words
        return "" if text in K["keys"] else f"`{text}` is not a key of DEFAULTS, a secret a workflow reads, or one of {', '.join(WORDS)}"
    if re.search(r"\s", text) or "://" in text: return ""                          # a sentence or a link is a value
    if "/" in text or text.endswith(EXTS):                                         # (iii) a path
        return "" if _path_ok(text, K["paths"]) else f"`{text}` is not a tracked path"
    return ""

def _quoted(line):
    """The quoted output lines of a line: the text after each `->` up to the first ` (` (or the next ` | `), its backticks and quotes taken off."""
    out = []
    for part in line.split("->")[1:]:
        q = re.split(r" \(| \| ", part, maxsplit=1)[0].strip().strip("`\"'").strip()
        if q: out.append(q)
    return out

def check(path, root=None):
    """Every fault of one guide, as "<file>:<line>: <what>" - an empty list means the guide names only what exists and every step has its check."""
    root = root or ROOT
    K = _known(root)
    with open(path, encoding="utf-8") as f: lines = f.read().split("\n")
    faults, name, fenced, opened = [], os.path.basename(path), False, 0
    for n, line in enumerate(lines, 1):
        if line.lstrip().startswith("```"): fenced = not fenced; opened = n if fenced else 0; continue
        if fenced: continue
        where = f"{name}:{n}: "
        if STEP_RE.match(line) and "CHECK:" not in line: faults.append(where + "a step line without CHECK:")            # (1)
        for m in TICK_RE.finditer(line):                                                                                 # (2)
            why = _lookup(m.group(1).strip(), line[:m.start()], K)
            if why: faults.append(where + why)
        for q in _quoted(line):                                                                                          # (3)
            if not any(q in c for c in K["consts"]): faults.append(where + f"the line \"{q}\" is printed by no code of whatifs/ or tools/")
    if fenced: faults.append(f"{name}:{opened}: an unclosed ``` fence: nothing after line {opened} is checked")
    return faults

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv) or [os.path.join(ROOT, g) for g in GUIDES]
    faults = [f"{p}: the guide is missing" for p in argv if not os.path.exists(p)] + [x for p in argv if os.path.exists(p) for x in check(p)]
    for x in faults: print(x)
    print(f"GUIDE CHECK: {'RED' if faults else 'GREEN'} ({len(faults)} faults, {len(argv)} papers)")
    return 1 if faults else 0

if __name__ == "__main__": sys.exit(main())
