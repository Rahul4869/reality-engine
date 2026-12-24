"""BUILD LIST row 5b (24 Dec 2026): a shot's "like" = an earlier shot whose picture is the second reference of its own: one giant, one size, the same place with one change."""
import json, os
import pytest
from whatifs import freemotion as FM, samplekinds as SK, storypics as SP, storyshort as ST
from tests.test_story_pics import Maker, eye, first, road      # noqa: F401 (fixtures)


def _alike(k, m, st=None):
    st = st or first(); ST.shots(st)[k - 1]["like"] = m; return st

def _two(st): return next(k for k in ST.pictures(st) if k > 5 and ST.shots(st)[k - 1]["figures"]), next(k for k in ST.pictures(st) if k > 5 and not ST.shots(st)[k - 1]["figures"])

class Seen(Maker):
    """A stand-in maker that keeps the references of each picture."""
    def __init__(self, *a, **k): super().__init__(*a, **k); self.refs = {}
    def pictures(self, st, want, refs): self.refs.update({w[0]: refs.get(w[0]) for w in want}); return super().pictures(st, want, refs)

@pytest.fixture
def by(road, monkeypatch, tmp_path):
    def go(st, **k):
        _by, run = road(st); m = [Seen("machine", tmp_path), Seen("stand-in", tmp_path)]; m[0].gone |= k.get("gone", set()); m[1].gone |= k.get("gone", set()); monkeypatch.setattr(SP, "makers", lambda ep, wd: m); run(); return m
    return go

def test_a_picture_like_an_earlier_one_is_drawn_after_it_and_from_it(by):
    st = first(); k, _n = _two(st); _alike(k, 4, st); m = by(st)[0]; asks = [w for what, w in m.asked if what == "pictures"]
    assert [w[0] for w in asks[-1]] == [k] and 4 in [w[0] for w in asks[0]] and k not in [w[0] for w in asks[0]]
    page, four = m.refs[k]; assert page.endswith(".jpg") and "_4_" in os.path.basename(four) and not isinstance(m.refs[4], list)

def test_a_picture_without_people_has_the_earlier_one_as_its_only_reference(by):
    st = first(); _k, n = _two(st); _alike(n, 2, st); m = by(st)[0]; assert len(m.refs[n]) == 1 and "_2_" in os.path.basename(m.refs[n][0])

def test_like_of_a_like_waits_for_both(by):
    st = first(); a, b, c = [k for k in ST.pictures(st) if k > 2][:3]; _alike(b, a, st); _alike(c, b, st); m = by(st)[0]; order = [w[0] for what, ws in m.asked if what == "pictures" for w in ws]; assert order.index(a) < order.index(b) < order.index(c) and f"_{b}_" in os.path.basename(m.refs[c][-1])

def test_an_earlier_picture_that_was_not_made_is_left_out(by, monkeypatch):
    st = first(); k, _n = _two(st); _alike(k, 4, st); m = by(st, gone={("p", 4)})[0]; assert isinstance(m.refs[k], str)      # its own sheet alone, as without "like"

def test_the_first_picture_that_waited_is_a_reference_too(road, monkeypatch, tmp_path):
    st = first(); k, _n = _two(st); _alike(k, 1, st); m = [Seen("machine", tmp_path), Seen("stand-in", tmp_path)]; _by, run = road(st); monkeypatch.setattr(SP, "makers", lambda ep, wd: m)
    from PIL import Image
    p = str(tmp_path / "first.png"); Image.new("RGB", (48, 85), (90, 90, 90)).save(p); monkeypatch.setattr(SP, "_waits", lambda st, wd: (p, {"faults": [], "appeal": 7, "draw": ""}, {"looked": 1, "again": 0})); run(); assert m[0].refs[k][-1] == p and 1 not in m[0].refs

def test_the_words_say_what_the_second_reference_is_for():
    st = first(); k, n = _two(st); plain, bare = SP.picture_words(st, k), SP.picture_words(st, n); _alike(k, 4, st); _alike(n, 4, st)
    for short in (False, True):
        w, z = SP.picture_words(st, k, short=short), SP.picture_words(st, n, short=short)
        assert "The second reference picture is an earlier picture of this film" in w and "The reference picture is an earlier picture of this film" in z and "same size" in w and len(SP.picture_words(st, k, short=True)) <= SK.text_most("pic_google") and w.isascii()
        assert FM._words({"words": w}, "edit")[1] == "" and FM._words({"words": z}, "edit")[1] == ""
    assert "earlier picture" not in plain + bare

def test_both_makers_hand_every_reference_on(monkeypatch, tmp_path):
    st = first(); got = {}; m = SP.Machine.__new__(SP.Machine); m.ep = "SHX"; m._ask = lambda what, jobs: got.update({what: jobs}) or {}; m.pictures(st, [(1, "words", 1), (2, "words", 1), (3, "words", 1)], {1: "sheet.jpg", 2: ["sheet.jpg", "one.png"]})
    assert [j["refs"] for j in got["edit"]] == [["sheet.jpg"], ["sheet.jpg", "one.png"]] and got["scene"][0]["refs"] == []
    b = SP.StandIn("SHX", str(tmp_path)); seen = {}; monkeypatch.setattr(b, "_buy", lambda kind, key, words, ext, start=None, refs=(), p=None: seen.update({key: list(refs)})); b.pictures(st, [(1, "w", 1), (2, "w", 1), (3, "w", 1)], {1: "sheet.jpg", 2: ["sheet.jpg", "one.png"]}); assert seen == {1: ["sheet.jpg"], 2: ["sheet.jpg", "one.png"], 3: []}

def test_a_scripts_like_must_point_back_and_never_stands_beside_same():
    raw = first(); x = raw["beats"][2]["shots"][0]; n = sum(len(b["shots"]) for b in raw["beats"][:2]) + 1; x.pop("same", None)
    x["like"] = 2; assert ST.shots(ST.read(raw))[n - 1]["like"] == 2
    x["like"] = n
    with pytest.raises(ST.Unread, match="like"): ST.read(raw)
    x.update(like=2, same=1); y = ST.shots(ST.read(raw))[n - 1]; assert y["same"] == 1 and "like" not in y      # it starts from that very picture: nothing is drawn

def test_the_giant_of_film_two_keeps_one_size():
    """Version 10: his head in the clouds is drawn from the first picture (the same roof on the same curls), his sneeze and his palm from that one, beside Lily who is no bigger than his nose; the last row IS the first picture."""
    st = ST.read(json.loads(ST._file(os.path.join("first", "hundred-feet-tall.json")))); assert {k: ST.like(st, k) for k in ST.pictures(st) if ST.like(st, k)} == {2: 1, 5: 2, 11: 2}
    for k in (2, 5, 11): assert len(SP.picture_words(st, k, short=True)) <= SK.text_most("pic_google") and "second reference picture" in SP.picture_words(st, k, short=True)
