"""ONE NAME, ONE THING (25 Dec 2026): a second function of the same name in a file silently takes the place of the first. storyshort.laid was written twice, and the shoe film would have bought 16 pictures instead of 10. Reads the files only."""
import ast, collections, glob, json, os
from whatifs import storyshort as ST

HERE = os.path.dirname(ST.__file__)

def twice(text): return sorted(k for k, n in collections.Counter(x.name for x in ast.parse(text).body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))).items() if n > 1)

def test_no_name_is_defined_twice_in_one_file():
    files = sorted(glob.glob(os.path.join(HERE, "**", "*.py"), recursive=True)); assert len(files) > 100
    bad = {}
    for f in files:
        with open(f, encoding="utf-8") as h: got = twice(h.read())
        if got: bad[os.path.relpath(f, HERE)] = got
    assert bad == {}
    assert twice("def laid(st, k): return 1\ndef other(): pass\ndef laid(kind, id_): return 2\n") == ["laid"]      # the fault itself is seen

def test_the_shoe_film_keeps_its_laid_shots_and_buys_ten_pictures():
    st = ST.read(json.loads(ST._file("first/shoes.json"))); assert [k for k in range(1, len(ST.shots(st)) + 1) if ST.laid(st, k)] == [7, 8, 9, 10, 12, 15, 16] and len(ST.pictures(st)) == 10
