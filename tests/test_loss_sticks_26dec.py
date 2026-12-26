"""THE LOSS STICKS (26 Dec 2026): the long films' law asks for a loss that stays lost, worth being selfish about, caused by the power, never the last film's kind; code reads it from one field of the spine; a desk's pitch reaches the writer."""
import json
import pytest
from whatifs import comicidea as CI, comicwrite as CW, core, setplan as SPL, storyshort as SS
from tests.test_comicwrite import IDEA, Writer, spine


@pytest.fixture(autouse=True)
def bought_drawings(setting): setting("COMIC_DRAWER", "cutout")      # this file tests the road of the cut-out drawings; the stage is the drawer as shipped

def _strict(d, **kw): return CW.read_spine(json.loads(json.dumps(d)), strict=True, **kw)
def points(): return {int(l.split(".")[0]): l for l in SS._file("LONG_LAW.md").split("THE ARC AND THE ENDS", 1)[1].splitlines() if l[:1].isdigit()}

def test_the_law_says_it_in_the_writers_words():
    pt = points(); assert list(pt) == list(range(1, 33))
    for n, w in ((8, "turns the first one round"), (17, "sentence one = the power at work on a thing of yours"), (17, "sentence two = a number or a second blow that makes one smile"), (25, "an everyday thing and an exact number"),
                 (25, "ONE mechanical catch"), (26, "a named rival and a named loved one"), (27, "gives up the win"), (28, "never gets back"), (28, "He gets the person instead"), (29, "worth being selfish about"), (29, "ten years"),
                 (30, "never bad luck"), (31, "same kind of loss")): assert w in pt[n], (n, w)

def test_the_spine_names_the_loss_in_one_field():
    assert '"gives_up"' in CW.SPINE and all(k in CW.SPINE for k in CW.LOSSES); assert _strict(spine())["gives_up"]["kind"] in CW.LOSSES
    d = spine(); d.pop("gives_up")
    with pytest.raises(ValueError, match="lacks gives_up"): _strict(d)
    assert "the spine lacks gives_up" in CW.soft_faults(d) and CW.read_spine(d)      # a paper made before is still read

@pytest.mark.parametrize("spoil, why", [(lambda g: g.update(kind="pride"), "pride"), (lambda g: g.update(what=" "), "gives up"), (lambda g: g.update(scene=3), "scene 3"), (lambda g: g.update(gets=""), "instead")])
def test_a_loss_that_is_no_loss_is_refused(spoil, why):
    d = spine(); spoil(d["gives_up"])
    with pytest.raises(ValueError, match=why): _strict(d)

def test_what_he_gave_up_is_in_nobodys_hands_of_his_again():
    d = spine(); d["scenes"][11]["has"] = {"man": "the bakery and his sister"}
    with pytest.raises(ValueError, match="gives him back"): _strict(d)
    for ok in ("no bakery, and his sister", "his sister; the bakery is sold", "his sister"): d["scenes"][11]["has"] = {"man": ok}; assert _strict(d)
    d["scenes"][11]["has"] = {"man": "his sister", "rival": "the bakery"}; assert _strict(d)      # another may have it

def test_two_films_in_a_row_never_turn_on_the_same_kind_of_loss():
    with pytest.raises(ValueError, match="last film"): _strict(spine(), last="business")
    assert _strict(spine(), last="years")

def test_the_writer_is_shown_the_last_two_losses_and_a_repeat_is_asked_again(tmp_path):
    for k, kind in enumerate(("home", "years", "business")): SPL._row(CI.REC, f"SC{k}", core.parse_iso(f"2026-12-2{k}T00:00:00Z"), json=json.dumps({"title": f"t{k}", "loss": kind}))
    assert CW.last_losses() == ["business", "years"]; seen = []
    def second(p): d = spine(); d["gives_up"]["kind"] = "work"; return d
    w = Writer(spine=[lambda p: seen.append(p) or spine(), lambda p: seen.append(p) or second(p)]); got = CW.run(IDEA, "L1", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert len(seen) == 2 and "business, years" in seen[0] and got["paper"]["gives_up"]["kind"] == "work"

def test_a_stranger_who_sees_it_come_back_sends_the_spine_to_the_mend_and_twice_holds_it(tmp_path):
    from tests.test_comicwrite import LOSS, RULE
    yes = {"retell": "a man and a kettle", "rule": RULE, "loss": LOSS, "leave": 0, "next": "", "back": True}; assert '"back"' in CW.STRANGER
    with pytest.raises(CW.Held, match="back at the end"): CW.run(IDEA, "L2", ask=Writer(strangers=[dict(yes) for _ in range(4)]), spent=lambda ep: 0.0, work=str(tmp_path))
    no = dict(yes, back=False); w = Writer(strangers=[yes, no, no, no]); assert CW.run(IDEA, "L3", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "b")) and [s for _r, s in w.log].count("mend") == 1

def test_a_desks_pitch_reaches_the_writer_whole_and_a_plain_idea_is_as_it_was(tmp_path):
    seen = []; w = Writer(spine=lambda p: seen.append(p) or spine()); CW.run(dict(IDEA, pitch="Every lie lifts you one foot; only that truth brings you down."), "L4", ask=w, spent=lambda ep: 0.0, work=str(tmp_path)); CW.run(IDEA, "L5", ask=Writer(spine=lambda p: seen.append(p) or spine()), spent=lambda ep: 0.0, work=str(tmp_path / "b"))
    assert "THE PITCH" in seen[0] and "Every lie lifts you one foot; only that truth brings you down." in seen[0] and "PITCH" not in seen[1]
    with pytest.raises(CW.Held, match="pitch"): CW.run(dict(IDEA, pitch="x" * (CW.PITCH_MOST + 1)), "L6", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "c"))

def test_the_films_road_carries_the_pitch_and_keeps_the_loss():
    from whatifs import comicfilm as CF
    SPL._row(CI.IDEA, "CI-made-up", core.now_utc(), title="What If You", json=json.dumps({"title": "What If You", "wish": "to float", "engine": "rule", "palette": "sea", "opening": "thing", "ending": "gift", "state": "waiting", "pitch": "P"}))
    assert CF.begin(core.now_utc())["plan"]["pitch"] == "P"; assert CF.short_rec({"title": "T"}, {"engine": "rule", "palette": "sea", "opening": "thing", "ending": "gift"}, {"paper": spine()})["loss"] == "business"

def test_our_own_ideas_ask_for_a_loss_that_counts(): assert "worth being selfish about" in CI.IDEA_SYSTEM and "a job" in CI.IDEA_SYSTEM
