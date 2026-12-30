"""The last join of December 2026: what goes wrong when many branches become one."""
import ast, collections, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def twice(source):
    """The names that stand more than once in the table DEFAULTS of this source; Python keeps the last of them without a word."""
    t = next(n.value for n in ast.parse(source).body if isinstance(n, ast.Assign) and any(getattr(x, "id", "") == "DEFAULTS" for x in n.targets))
    return sorted(k for k, n in collections.Counter(x.value for x in t.keys if isinstance(x, ast.Constant)).items() if n > 1)


def test_no_cell_stands_twice_in_the_settings():
    assert twice('DEFAULTS = {"A": 1, "B": 2, "A": 3}') == ["A"]
    assert twice(open(os.path.join(HERE, "whatifs", "core.py"), encoding="utf-8").read()) == []


def test_no_mark_of_an_unfinished_join_is_left_in_a_file():
    marks = ("<" * 7 + " ", ">" * 7 + " "); bad = []
    for top in ("whatifs", "tools", "tests", "docs", ".github"):
        for d, _ds, fs in os.walk(os.path.join(HERE, top)):
            if "node_modules" in d: continue
            bad += [os.path.join(d, f) for f in fs if f.endswith((".py", ".js", ".mjs", ".md", ".yml", ".json", ".html")) and any(l.startswith(marks) for l in open(os.path.join(d, f), encoding="utf-8", errors="replace"))]
    assert bad == []
