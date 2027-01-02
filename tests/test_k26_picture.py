"""JOB K26, the picture: the early look, the lessons of our viewers, animals, places, third deeds, views, kinds. Offline, made-up stories only."""
import pytest
from whatifs import core, flowplan as FP, paintalive as PA, tellkind as TK
from tests import test_madegood_30dec as MG


# 1 -------------------------------------------------------------- the early look of a love film
class Young(MG.Eye):
    def __call__(self, system, prompt, images, episode=None, **k):
        got = super().__call__(system, prompt, images, episode, **k)
        return dict(got, child=[True] * 4) if "ok" in got else got


class Grown(MG.Eye):
    def __call__(self, system, prompt, images, episode=None, **k):
        got = super().__call__(system, prompt, images, episode, **k)
        return dict(got, child=[False] * 4) if "ok" in got else got


def _love(tmp_path, monkeypatch, setting, eye):
    from whatifs import paintbuy as PB
    p, script, v, wd, bought = MG.flowing(tmp_path, monkeypatch, setting, eye)
    setting("TELL_KINDS_ON", "TRUE"); script["paper"]["tell_kind"] = "LOVE"; seen = []; real = PB.sheet_ready
    monkeypatch.setattr(PB, "sheet_ready", lambda ep, sheet, *a, **k: seen.append(sheet) or real(ep, sheet, *a, **k))
    return p, script, v, wd, seen


def test_the_early_look_of_a_love_film_paints_with_its_light_and_the_grown_up_check(tmp_path, monkeypatch, setting):
    p, script, v, wd, seen = _love(tmp_path, monkeypatch, setting, Young(weak=[3, 1])); was = MG.paintings(script)
    MG.EL().step(p, script, v, wd)
    assert seen and all(s.get("film_light") and s.get("grown") and "THE LIGHT of this film" in s["text"] for s in seen), [sorted(s) for s in seen]
    assert MG.paintings(script) == was, "a repaint the eye calls a child never replaces the first"


# 2 -------------------------------------------------------------- the early look is asked of the one viewer
def test_the_early_look_is_the_one_viewer_and_its_price_counts_him(tmp_path, monkeypatch, setting):
    from whatifs import earlylook as EL
    systems = []; priced = []; eye = Grown(weak=[3, 1]); real = EL.inr
    def heard(system, *a, **k): systems.append(system); return eye(system, *a, **k)
    p, script, v, wd, _b = MG.flowing(tmp_path, monkeypatch, setting, heard)
    setting("TELL_KINDS_ON", "TRUE")
    script["paper"]["tell_kind"] = "LOVE"; del systems[:]
    monkeypatch.setattr(EL, "inr", lambda system, *a: priced.append(system) or real(system, *a))
    EL.step(p, script, v, wd); his = TK.one({"tell_kind": "LOVE"}).removeprefix("THE ONE VIEWER. ")
    asked = [s for s in systems if "not moving yet" in s or "painted twice" in s]
    assert len(asked) == 2 and all(his in s and s.count("LEAVES") == 1 for s in asked), [s[:200] for s in asked]
    assert priced and all(his in s for s in priced)


def test_one_weak_scene_alone_is_painted_again(tmp_path, monkeypatch, setting):
    p, script, v, wd, bought = MG.flowing(tmp_path, monkeypatch, setting, MG.Eye(weak=[1])); was = MG.paintings(script)
    MG.EL().step(p, script, v, wd)
    assert len(bought) == 1 and MG.paintings(script)[1] != was[1], "four fields of one scene had one file name between them"


# 3 -------------------------------------------------------------- the director hears the viewers' curves
def test_the_director_hears_where_our_viewers_left_first_three_lines_in_all(monkeypatch):
    from whatifs import longlearn as LL
    monkeypatch.setattr(LL, "lessons", lambda: [("turn:x", "Another wish."), ("film:a", "OUR LONG FILM 'One' lost most of its viewers at 2:10, on the line 'The bell stops.'. A line of this story that would lose them for the same reason is mended.")])
    class Tab:
        def rows(self, name): return [{"applies_to": "light", "lesson": f"too dark {k}"} for k in range(5)]
    monkeypatch.setattr(FP, "store", lambda: Tab())
    said = [x for x in FP.told({"paper": {}}).split("LEARNED FROM OUR OWN FILMS\n")[1].splitlines()]
    assert len(said) == 3 and "viewers left at 2:10" in said[0] and "The bell stops" in said[0] and "Another wish" not in " ".join(said), said


# 4 -------------------------------------------------------------- an animal is no round-headed person
def test_an_animal_is_known_and_a_person_stays_one():
    beasts = ["the lean grey hound", "the red fox", "the old owl", "the goat", "a black crow", "the tiger", "the small octopus", "the round-headed brown dog"]
    persons = ["the man in the bear coat", "the woman with the bird brooch", "the tall woman with ghost-white hair", "the ghost-white haired woman"]
    got = FP.people_of([{"name": f"n{k}", "called": c, "clothes": "a coat"} for k, c in enumerate(beasts + persons)])
    assert all(x.get("creature") and "round-headed" not in x["called"] for x in got[:len(beasts)]), got
    assert all(not x.get("creature") and "round-headed" not in x["called"] for x in got[len(beasts):]), got


def test_a_cast_sheet_of_an_animal_alone_orders_no_attractive_people(setting):
    for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON", "FIRST_GO_ON"): setting(k, "TRUE")
    sheet = FP.cast_sheets(FP.people_of([{"name": "Bo", "called": "the shaggy brown dog", "clothes": "a red collar"}]))[0]
    said = FP.order(sheet)
    assert TK.PEOPLE not in said and "round-headed" not in said.replace(TK.LOOK, ""), said


# 5 -------------------------------------------------------------- a place seen twice
def _direct(notes=""):
    lines = ["The bell stops at once.", "Nora runs up the stairs."]; rows = [{"say": t, "place": "tower"} for t in lines]; n = iter(("a grey stone tower at dawn", "a golden tower at noon"))
    def ask(step, system, prompt, *a, **k):
        import json
        return {"people": [], "scenes": [{"n": json.loads(x)["n"], "place": next(n), "who": [], "view": "", "first": "A bell hangs still above the stairs.", "goes": [{"on": "", "does": "The bell swings hard and cracks."}]} for x in prompt.split("SCENES\n")[-1].splitlines()]}
    return FP.direct(rows, [(0, 4.5), (4.5, 9.0)], None, None, ask, notes)["scenes"]


class _NoStop:
    """The stand-in for the film's money stop (paintplan._PaintPurse): it takes what the real one takes, and its door is the ask itself."""
    def __init__(self, *a): pass
    def door(self, ask): return ask


def test_a_place_seen_twice_keeps_the_first_words(monkeypatch):
    from whatifs import comicwrite as CW, paintplan as PP
    monkeypatch.setattr(PP, "_PaintPurse", _NoStop); monkeypatch.setattr(CW, "ask_read", lambda purse, ask, step, system, prompt, reader: reader(ask(step, system, prompt)))
    assert [s["place"] for s in _direct()] == ["a grey stone tower at dawn"] * 2
    assert [s["place"] for s in _direct("THIS FILM'S KIND: TIME. Then and now.")] == ["a grey stone tower at dawn", "a golden tower at noon"]


# 6 -------------------------------------------------------------- a retold scene keeps its third deed
def test_the_director_is_told_a_retold_long_scene_is_long(monkeypatch):
    from whatifs import comicwrite as CW, paintfilm as PF, paintplan as PP
    seen = []
    def heard(purse, ask, step, system, prompt, reader): seen.append(prompt); raise RuntimeError("stop here")
    monkeypatch.setattr(PF, "paper_shots", lambda *a: [{"say": "x"}]); monkeypatch.setattr(PF, "_clock_of", lambda v: {}); monkeypatch.setattr(PF, "_purse", lambda *a: None); monkeypatch.setattr(PP, "_PaintPurse", lambda m: m); monkeypatch.setattr(CW, "ask_read", heard)
    shot = {"n": 1, "lines": [1], "t0": 0, "t1": 8, "secs": 8, "flow": {"goes": [{}, {}, {}], "who": [], "place": "p", "view": "", "first": "f"}}
    FP.again({"id": "X"}, {"paper": {}, "painted": {"flow": {"people": []}, "shots": [shot]}}, [0], "e", {}, "")
    assert '"long": true' in seen[0]


# 7 -------------------------------------------------------------- views rotate from film to film
def test_the_director_favours_another_side_in_another_film(monkeypatch):
    from whatifs import comicwrite as CW, paintplan as PP
    seen = []
    def heard(purse, ask, step, system, prompt, reader): seen.append(system); raise RuntimeError("stop here")
    monkeypatch.setattr(PP, "_PaintPurse", _NoStop); monkeypatch.setattr(CW, "ask_read", heard)
    for turn in range(6):
        with pytest.raises(RuntimeError): FP.direct([{"say": "Go."}], [(0, 4.0)], None, None, None, turn=turn)
    assert all(f"often {FP.SIDES[k]}" in s for k, s in enumerate(seen)) and all(len(s) <= len(FP.DIRECTOR + FP.asked()) + len("\nSOUNDS: " + ", ".join(PP.hit_names())) + 2 for s in seen)


# 8 -------------------------------------------------------------- the quiet kinds are no action film
def test_a_quiet_kind_is_painted_and_directed_as_itself(setting):
    sheet = lambda: FP.cast_sheets(FP.people_of([{"name": "Ann", "called": "the woman in the red coat", "clothes": "a red coat"}]))
    wide = lambda: FP.scene_sheets([{"n": 1, "place": "a yard", "view": "close", "first": "She waits at the gate.", "who": []}], [])
    for k in ("PAINTED_ON", "TELL_KINDS_ON"): setting(k, "TRUE")
    for made in (sheet, wide):
        love, power, none = (FP.order(FP.of_kind(made(), {"tell_kind": x} if x else {})[0]) for x in ("LOVE", "POWER", ""))
        assert "2D romance series" in love and "action series" not in love and "2D animated action series" in power and "2D animated action series" in none
    quiet = FP.of_order(FP.asked(), "THIS FILM'S KIND: LOVE. x")
    assert "fights, struggles" not in quiet and "slowly and closely" in quiet and len(quiet) <= len(FP.asked()) + len(FP.WINS)
    assert FP.of_order(FP.asked(), "THIS FILM'S KIND: POWER. x") == FP.asked() == FP.of_order(FP.asked(), "")
