"""24 Dec 2026: a breath, a gasp, a laugh is another recording in the next film, never one file again and again. In the library a line with "of" is one more recording of that sound: the writer
never reads its name, the code gives each story one of them."""
import json, os
from whatifs import storyproof as PROOF, storyshort as ST, storysound as SS
from whatifs.storyshort import first_list      # as they ship (tests/conftest.py)

TOLD = [n[:-5] for n in json.loads(ST._file("first.json"))["stories"]]
def lib(monkeypatch, *lines): monkeypatch.setattr(SS, "library", lambda: {x["name"]: x for x in lines})

def test_films_told_one_after_the_other_never_share_a_breath_and_one_film_has_one(monkeypatch):
    lib(monkeypatch, {"name": "gasp"}, *({"name": f"gasp_{k}", "of": "gasp"} for k in (2, 3, 4)), {"name": "thud"})
    got = [SS.recording("gasp", n) for n in TOLD]; assert set(got) == {"gasp", "gasp_2", "gasp_3", "gasp_4"} and all(len({*got[k:k + 4]}) == 4 for k in range(len(got) - 3)), got
    assert SS.recording("thud", TOLD[0]) == "thud" and SS.recording("stop", TOLD[0]) == "stop" and SS.recording("gasp", TOLD[3]) == got[3]
    new = [SS.recording("gasp", f"a story of its own {k}") for k in range(40)]; assert set(new) == set(got)      # a story the pipeline finds itself: by its name

def test_the_writer_reads_the_sound_once_and_a_film_lists_what_it_plays(monkeypatch):
    lib(monkeypatch, {"name": "gasp", "maker": "a"}, {"name": "gasp_2", "of": "gasp", "maker": "b"}); assert SS.placed() == ["gasp", "stop", "go"]
    st = next(st for st in first_list() if any(h["what"] == "gasp" for b in st["beats"] for h in b["sound"]["hits"])); mine = SS.recording("gasp", st["id"])
    clock = SS.plain_clock(st); heard = {w for _t, w in SS.score(st, clock, clock[-1]["end"])["hits"]}; assert mine in heard and not {"gasp", "gasp_2"} - {mine} & heard and [x["name"] for x in PROOF._sounds(st)] == [mine]

def test_the_shipped_library_has_several_of_each_breath_each_by_another_maker():
    L = SS.library(); kin = {}
    for n, x in L.items():
        if x.get("of"): assert n.startswith(x["of"] + "_") and x["of"] in L and not L[x["of"]].get("of") and not x.get("place"), n; kin.setdefault(x["of"], []).append(n)
        if x.get("of"): assert os.path.exists(os.path.join(SS.RECORDED, n + ".ogg")), n
    for base in ("breath_in", "gasp", "breath_out", "sigh"): assert len(kin.get(base, ())) >= 2, (base, kin)      # of a short laugh no second free one was found
    assert all(len({L[n]["from"] for n in [b, *v]}) == 1 + len(v) for b, v in kin.items())
