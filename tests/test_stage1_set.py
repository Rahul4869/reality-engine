"""STAGE 1, row 16 (23 Dec 2026): a story keeps the name of its set, from its file to its row on tab Stories. Offline."""
from whatifs import storyshort as ST
from tests.test_story_write import raw


def test_a_storys_set_is_read_and_stands_on_its_row():
    r = raw(); r["set"] = "Set-One"; st = ST.read(r); assert st["set"] == "set-one"; ST.keep(st, "SHSET1"); assert ST.set_of("SHSET1") == "set-one" and ST.set_waits("SHSET1")      # the set's own row is written with its first story: its long film is still to come

def test_a_story_of_no_set_is_as_before():
    st = ST.read(raw()); assert "set" not in st; ST.keep(st, "SHSET2"); assert ST.set_of("SHSET2") == ""
    for v in ("", None, 7, ["x"]): assert "set" not in ST.read(dict(raw(), set=v))
