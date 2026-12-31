"""STAGE 1, row 2 (23 Dec 2026): the seven people of the first set have one sheet each and are never drawn anew; the dog is an animal and no word of a hand, a finger or an arm goes out for him; a thing that stands on
somebody's sheet is kept out of a story that has none. Stand-in makers and eyes only."""
import copy, hashlib, json, os, re
import pytest
from PIL import Image
from whatifs import storypics as SP, storyshort as ST
from tests.test_story_pics import _pic, bad, eye, fine, first, road      # noqa: F401 - fixtures
from tests.test_story_write import raw
from whatifs.storyshort import cast as shipped      # as it ships: tests/conftest.py gives the older tests the two people they were written for

@pytest.fixture(autouse=True)
def the_shipped_people(monkeypatch): monkeypatch.setattr(ST, "cast", shipped)

SEVEN = ["YOU", "MAYA", "LILY", "GRUBB", "FRANK", "BISCUIT", "LADY"]
HANDS = re.compile(r"\b(?:hands?|fingers?|arms?)\b", re.I)
def kept(i): return copy.deepcopy(next(c for c in ST.cast() if c["id"] == i))

def tale(*ids, act="he turns his head", start="stands in the park"):
    """A story of kept people whose first shot shows `ids`."""
    st = first(); st["figures"] = [{k: c.get(k, "") for k in ("id", "who", "voice", "words")} | ({"animal": True} if c.get("animal") else {}) for c in map(kept, SEVEN)]
    for x in ST.shots(st): x.update(figures=list(ids), start=" and ".join(kept(i)["who"] for i in ids) + " " + start, end="it is over", act=act)
    return st


def test_every_kept_person_has_a_whole_sheet_and_words_that_fit_a_storys_field():
    c = {x["id"]: x for x in ST.cast()}; here = os.path.join(ST.DATA, "cast"); assert list(c) == SEVEN and len({x["file"] for x in c.values()}) == 7 and [i for i in SEVEN if not c[i]["file"]] == ["GRUBB"]      # the boss has a new look since 25 Dec 2026 and no sheet yet (tests/test_newboss_25dec.py)
    for x in c.values():
        assert x["words"].isascii() and len(x["words"]) <= 700
        if not x["file"]: assert not x["sha256"]; continue
        b = open(os.path.join(here, x["file"]), "rb").read(); assert hashlib.sha256(b).hexdigest() == x["sha256"] and Image.open(os.path.join(here, x["file"])).size == (1152, 2048), x["id"]
        assert x["words"].isascii() and len(x["words"]) <= 700 and x["voice"] in (*ST.VOICES, "") and ST.read(dict(raw(), figures=[*(f for f in raw()["figures"] if f["id"] != x["id"]), {k: x[k] for k in ("id", "who", "voice", "words")}]))["figures"][-1]["words"] == x["words"], x["id"]
    assert [i for i in SEVEN if c[i].get("animal")] == ["BISCUIT"] and c["MAYA"]["voice"] == "SHE" and c["YOU"]["voice"] == "HE" and c["LILY"]["voice"] == "SHE" and not c["BISCUIT"]["voice"]      # Lily shouts one line in two films: the young woman's voice, from far away, until a girl's own is in storysound.CAST

def test_a_story_with_them_buys_and_draws_no_sheet(road, tmp_path):
    st = tale("LILY", "MAYA"); by, _go = road(st); sh = SP.sheets(st, "SHST", str(tmp_path), by); assert by[0].asked == by[1].asked == [] and set(sh) == set(SEVEN) - {"GRUBB"} and all(os.path.join("data", "story", "cast") in p for p in sh.values())      # the boss is not in this story: nobody draws him

def test_no_word_of_a_hand_goes_out_for_the_dog_in_any_of_the_five_places(eye, tmp_path, road):
    st = tale("BISCUIT"); p = _pic(tmp_path / "a.png"); eye.says("You look for faults", bad("leg", "a fifth leg", draw="four legs"), bad("arm"), bad("hand")); sheet = SP.sheet_words(next(f for f in st["figures"] if f["id"] == "BISCUIT"))
    said = SP.look(p, st, 1, _pic(tmp_path / "s.png", 5), "SHST"); w = SP.picture_words(st, 1); assert said["faults"] == [("leg", "a fifth leg")]
    out = {"sheet": sheet, "picture": w, "short": SP.picture_words(st, 1, short=True), "clip": SP.clip_words(st, 1), "look": eye.asked[0][0], "again": SP._again(w, said)}
    for k, t in out.items(): assert not HANDS.search(t) and "wo arms" not in t, (k, HANDS.search(t))
    assert "four legs" in sheet and "four legs" in w and "nose to tail" in sheet and "legs, ears" in out["look"] and [SP.look(p, st, 1, None, "SHST")["faults"] for _ in (0, 1)] == [[], []]      # an arm or a hand he has not got is no fault

def test_beside_a_person_only_the_person_has_hands(eye, tmp_path):
    st = tale("YOU", "BISCUIT"); w, c = SP.picture_words(st, 1), SP.clip_words(st, 1); SP.look(_pic(tmp_path / "a.png"), st, 1, None, "SHST"); ask = eye.asked[0][0]
    assert "The young man, ONE time in the new picture" in w and "two arms, two hands" in w and "Biscuit, ONE time" in w and "four legs" in w and "every person keeps two arms" in c and "four legs" in c and "Biscuit is an animal" in ask and "COUNT the hands" in ask
    two = tale("YOU", "MAYA"); assert "each ONE time in the new picture" in SP.picture_words(two, 1) and "animal" not in SP.picture_words(two, 1).replace("animated", "") and "everybody keeps two arms" in SP.clip_words(two, 1)      # people alone: as before

def test_the_dog_is_shown_whole_beside_somebody_and_a_person_near(tmp_path):
    a, b = _pic(tmp_path / "a.png", 1, (1152, 2048)), _pic(tmp_path / "b.png", 2, (1152, 2048)); near = SP._close(Image.open(a)); wide = round(near.width * 1100 / near.height)
    assert Image.open(SP.joined(["A", "B"], {"A": a, "B": b}, str(tmp_path / "x.jpg"), whole=("B",))).size == (wide + round(1152 * 1100 / 2048), 1100)

def test_the_bucket_on_a_sheet_stays_out_of_a_story_that_has_none(monkeypatch):
    st = tale("FRANK"); assert "No bucket in this picture." in SP.picture_words(st, 1) and "No bucket" in SP.picture_words(st, 1, short=True)
    ST.shots(st)[3]["act"] = "he puts the bucket down"; assert "No bucket" not in SP.picture_words(st, 1)      # the story has one
    assert "bucket" not in SP.picture_words(tale("YOU"), 1)

def test_the_writer_reads_who_is_an_animal(): assert '"animal"' in ST.form() and ST.read(dict(raw(), figures=[*raw()["figures"], dict(kept("BISCUIT"))]))["figures"][-1]["animal"] is True and all("animal" not in f for f in ST.read(raw())["figures"])
