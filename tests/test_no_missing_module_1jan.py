"""A file of ours that is asked for and was never written is found here, not on a paid machine: every import in whatifs/ and tools/ (inside functions and try blocks too) and every file laid beside a machine's
program must be there. The program is 14 MB and a whole parse of it takes 20 seconds: the words of every file are searched first, and each file with a doubt in it is then read with ast, which alone decides."""
import ast, glob, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# {a module of ours that is not there: why nothing breaks without it}. An entry whose file is there by now, or that nobody asks for any more, is red too.
MISSING = {"whatifs.ownmove": "our own movement comes with the next update; movers asks without it and goes to the machine",
           "whatifs.wave": "the wave board comes with another job; besidehit says so in the log and looks at other hits",
           "whatifs.filmtools": "an old agent's own look; freemotion falls back to the pipeline's picture eye"}
# What is not ours and is installed (here, or in a machine's image; infer = the picture model's own program). A bare name that is not here, not Python's own and not a file of ours is red.
OUTSIDE = set("PIL cryptography cv2 diffusers dill faster_whisper huggingface_hub imageio infer kokoro modal numpy onnx onnxruntime requests skia soundfile time_machine torch transformers yaml".split())
LAYS = ("_beside", "add_local_python_source")      # the calls that lay a file of ours beside a machine's program, by its bare name

WORD = re.compile(r"(?:^|[:;])[ \t]*(?:from[ \t]+([.\w]+)[ \t]+import[ \t]*(\([^)]*\)|[^\n;#]*)|import[ \t]+([^\n;#(]*))|(?:import_module|__import__)\([ \t]*[\"']([\w.]+)[\"']|add_local_python_source\(|dirname[^\n]*__file__[^\n]*\.py[\"']", re.M)
HINTS = ("import", "add_local_python_source", "__file__")      # only the lines with one of these are read with WORD: plain words are found a hundred times faster


def _names(text): return [w.split()[0] for w in re.sub(r"#[^\n]*", "", text).strip("() \t\n").replace("\\", " ").split(",") if w.split()]


class Tree:
    def __init__(self, root):
        self.root = root; self.files = [f for d in ("whatifs", "tools") for f in glob.glob(os.path.join(root, d, "**", "*.py"), recursive=True)]; self.inits, self.seen = {}, {}

    def has(self, *parts):
        if parts not in self.seen: p = os.path.join(self.root, *parts); self.seen[parts] = os.path.isfile(p + ".py") or os.path.isdir(p)
        return self.seen[parts]

    def asked(self, path, mod, names=(), level=0):
        """The modules of ours that `from mod import names` (or `import mod`) asks for and that are not there."""
        if level: at = os.path.relpath(os.path.dirname(path), self.root).split(os.sep); mod = ".".join(at[:len(at) - level + 1] + ([mod] if mod else []))
        top = mod.split(".")[0]
        if top not in ("whatifs", "tools", "tests"):
            near = os.path.relpath(os.path.dirname(path), self.root)
            return [] if top in OUTSIDE or top in sys.stdlib_module_names or any(self.has(d, top) for d in (near, "tools", "")) else [f"{near.replace(os.sep, '.')}.{top}"]
        parts = mod.split(".")
        for n in range(1, len(parts) + 1):
            if not self.has(*parts[:n]): return [".".join(parts[:n])] if n < 3 or not self._says(parts[:n - 1], parts[n - 1]) else []
        if os.path.isfile(os.path.join(self.root, *parts) + ".py"): return []      # a file: what it gives is not asked here (data.py stands beside the folder data)
        return [f"{mod}.{n}" for n in names if n != "*" and not self.has(*parts, n) and not self._says(parts, n)]

    def _says(self, parts, name):
        """Does the package's own __init__ give this name?"""
        p = os.path.join(self.root, *parts, "__init__.py")
        if p not in self.inits: self.inits[p] = open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
        return bool(re.search(rf"(?m)^(?:def |class )?{re.escape(name)}\b", self.inits[p]))

    def doubt(self, path, text):
        done = 0
        for h in sorted(m.start() for w in HINTS if w in text for m in re.finditer(w, text)):
            if h < done: continue
            a = text.rfind("\n", 0, h) + 1; done = text.find("\n", h) % (len(text) + 1)
            if "(" in text[h:done] and ")" not in text[h:done]: done = text.find(")", done) % (len(text) + 1) + 1      # names in brackets over several lines
            if any(self._bad(path, *m.groups()) for m in WORD.finditer(text[a:done])): return True
        return False

    def _bad(self, path, frm, what, plain, dyn):
        """Does this piece of a line ask for something that is not there, or for a file by its name (that one ast reads)?"""
        if frm: lev = len(frm) - len(frm.lstrip(".")); return self.asked(path, frm[lev:], _names(what), lev)
        if plain is not None: return [b for n in _names(plain) if re.fullmatch(r"[\w.]+", n) for b in self.asked(path, n)]
        return self.asked(path, dyn) if dyn else True

    def missing(self):
        """{module: [file:line that asks for it]}"""
        out = {}
        for path in self.files:
            with open(path, encoding="utf-8") as f: text = f.read()
            if not self.doubt(path, text): continue
            here = os.path.dirname(path); rel = os.path.relpath(path, self.root).replace(os.sep, "/"); note = lambda ms, n: [out.setdefault(m, []).append(f"{rel}:{n.lineno}") for m in ms]
            for n in ast.walk(ast.parse(text)):
                if isinstance(n, ast.Import): [note(self.asked(path, a.name), n) for a in n.names]
                elif isinstance(n, ast.ImportFrom): note(self.asked(path, n.module or "", [a.name for a in n.names], n.level), n)
                elif isinstance(n, ast.Call):
                    who = getattr(n.func, "attr", getattr(n.func, "id", "")); said = [a.value for a in n.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                    if who in ("import_module", "__import__") and said and not said[0].startswith("."): note(self.asked(path, said[0]), n)
                    elif who in LAYS: note([f"{os.path.relpath(here, self.root).replace(os.sep, '.')}.{s}" for s in said if not os.path.isfile(os.path.join(here, s + ".py"))], n)
                    elif who == "join" and said and said[-1].endswith(".py") and "__file__" in (first := ast.unparse(n.args[0])):
                        up = path
                        for _ in range(first.count("dirname(")): up = os.path.dirname(up)
                        if not os.path.isfile(p := os.path.join(up, *said)): note([os.path.relpath(p, self.root).replace(os.sep, ".")[:-3]], n)
        return out


def faults(root, allowed):
    gone = Tree(root).missing(); return [f"{m} is asked for and is not there: {', '.join(at)}" for m, at in sorted(gone.items()) if m not in allowed] + [f"{m} is there by now, or nobody asks for it: take it off the list" for m in sorted(allowed) if m not in gone]


def test_every_file_of_ours_that_is_asked_for_is_there():
    assert not (bad := faults(ROOT, MISSING)), "\n".join(bad)


def _plant(tmp_path, files):
    for name, text in files.items(): p = tmp_path / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding="utf-8", newline="\n")
    return str(tmp_path)


def test_each_way_of_asking_for_a_file_that_is_not_there_is_seen(tmp_path):
    root = _plant(tmp_path, {
        "whatifs/__init__.py": "GIVEN = 1\n", "whatifs/core.py": "S = 1\n", "whatifs/org/__init__.py": "def stages(): pass\n", "whatifs/org/desk.py": "", "tools/near.py": "",
        "whatifs/a.py": "def f():\n    try: from whatifs import core as C, lost_try\n    except ImportError: pass\n    import lost_bare\n",
        "whatifs/b.py": "from whatifs import (core,   # a word, and a comma\n                     lost_lines)\nfrom whatifs.lost_from import x\nimport whatifs.lost_plain as P\n",
        "whatifs/c.py": "import importlib\nA = importlib.import_module('whatifs.lost_called')\nfrom . import lost_dot\n",
        "whatifs/d.py": "import os\nL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lost_laid.py')\n_beside(im, 'lost_beside'); im.add_local_python_source('core')\n",
        "whatifs/org/e.py": "from whatifs.org import desk, lost_org\nfrom . import stages\nfrom .. import GIVEN, core\n",
        "tools/g.py": "import near, lost_tool, json, numpy.linalg\nfrom whatifs.core import S, anything\n"})
    assert sorted(Tree(root).missing()) == sorted(["tools.lost_tool", "whatifs.org.lost_org"] + ["whatifs.lost_" + k for k in "bare try lines from plain called dot laid beside".split()])


def test_words_in_a_text_are_no_import_and_an_old_entry_is_red(tmp_path):
    root = _plant(tmp_path, {"whatifs/__init__.py": "", "whatifs/core.py": "", "whatifs/a.py": 'SAY = """from whatifs import never_was\nimport never_was"""      # import never_was\nfrom whatifs import core, late\n'})
    assert faults(root, {}) == ["whatifs.late is asked for and is not there: whatifs/a.py:3"] and not faults(root, {"whatifs.late": "why"})
    (tmp_path / "whatifs" / "late.py").write_text("")
    assert "take it off the list" in faults(root, {"whatifs.late": "why"})[0]
