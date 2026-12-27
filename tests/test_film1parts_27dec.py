"""The added small parts and the hand-made scenes of the first long film: every name is known on every side, every scene has its two parts. See docs/CURRENT/SYSTEM.md."""
import glob, os, re

from whatifs import comicfilm as CF, stagerows as SR

STAGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "stage")
read = lambda name: open(os.path.join(STAGE, name), encoding="utf-8").read()
MORE = re.findall(r"^  (\w+): of\(", read("people_more.js"), re.M)

def test_every_added_part_has_words_and_a_voice():
    assert MORE == ["referee", "player", "player2", "teacher", "mum"]
    for n in [*MORE, "mayor", "waiter", "barber", "gymman", "oldman", "firechief", "nurse"]:
        assert n in SR.CAST_TEXT and SR.in_cast(n), n
        assert n in CF.CAST_VOICE, n

def test_the_drawer_loads_the_added_parts():
    assert "import './people_more.js'" in read("paper.js")

def test_every_hand_made_scene_has_both_parts_and_its_source():
    files = [os.path.basename(f) for f in glob.glob(os.path.join(STAGE, "own_*.js"))]
    assert len(files) > 30
    for f in files:
        s = read(f)
        assert SR.OWN.fullmatch(f[4:-3]), f
        assert re.search(r"export (const|function) make|export \{ make", s) and re.search(r"export (const|function) scene|export \{ make, scene \}", s), f
        for src in re.findall(r"from '\./(own_\w+\.js)'", s): assert os.path.exists(os.path.join(STAGE, src)), (f, src)

def test_a_scene_that_goes_on_in_another_starts_at_a_picture_that_exists():
    for f in glob.glob(os.path.join(STAGE, "own_*.js")):
        s = open(f, encoding="utf-8").read(); m = re.search(r"from '\./(own_\w+)\.js'.*row: c\.row \+ (\d+)", s, re.S)
        if m: assert re.search(rf"\br === {m[2]}\b|\br >= {m[2]}\b", read(m[1] + ".js")), (os.path.basename(f), m[2])
