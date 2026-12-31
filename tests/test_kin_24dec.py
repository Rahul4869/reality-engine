"""24 Dec 2026: a breath, a gasp, a laugh is another recording in the next film, never one file again and again. In the library a line with "of" is one more recording of that sound: the writer
never reads its name, the code gives each story one of them."""
import copy, json, os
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

def test_a_story_of_its_own_has_eight_sounds_on_their_action_and_the_writer_knows_it(monkeypatch):
    monkeypatch.setattr(ST, "first_list", first_list)
    st = copy.deepcopy(first_list()[1]); left = ST.HITS_LEAST - 1
    for b in st["beats"]: keep = b["sound"]["hits"][:left]; b["sound"]["hits"] = keep; left -= len(keep)
    assert ST.HITS_LEAST == 8 and any(c == "few" for c, _s in ST.faults(st)) and not any(c == "few" for c, _s in ST.faults(first_list()[1])) and "few" not in ST.BROKEN and "at least 8" in ST.form()

def test_a_sound_nobody_has_is_told_in_the_film_s_note(monkeypatch, tmp_path):
    import numpy as np, soundfile as sf
    from whatifs import shortab as AB, storyrun as STR
    rng = np.random.default_rng(1); snd = {"voice": 0.1 * rng.standard_normal(48000), "bed": 0.001 * rng.standard_normal(48000)}      # sounds with a shape: a flat line is no voice, and the finished film is asked for its voice
    for n in snd: sf.write(str(tmp_path / f"{n}.wav"), snd[n], 48000)
    monkeypatch.setattr(STR.subprocess, "run", lambda cmd, **k: sf.write(cmd[-1], snd["voice"] + snd["bed"], 48000)); monkeypatch.setattr(AB, "loudness", lambda p: (-14.0, -1.0))
    made = {"path": str(tmp_path / "f.mp4"), "stems": {n: str(tmp_path / f"{n}.wav") for n in ("voice", "bed")}, "score": {"silences": []}, "left_out": ["cat_purr", "lift"]}
    bad, found = STR.heard(made, [{"start": 0.1, "end": 0.9, "text": "one"}]); assert not bad and "no recording of cat_purr, lift" in found
    assert "no recording" not in STR.heard(dict(made, left_out=[]), [{"start": 0.1, "end": 0.9, "text": "one"}])[1]
