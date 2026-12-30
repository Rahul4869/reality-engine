"""STAGE 1b, row 14 (24 Dec 2026): the free machines are proven on the story's own makers; before a film's first picture the account's own meter is read, and the whole film goes to one maker; he is told once a month when the credit has
ended. The stand-in of the client only: no key, no network, no money."""
import os
import pytest, yaml
from whatifs import core, freemotion as FM, storypics as SP, storyrun as STR
from tests.test_freemotion import _starts, cloud      # noqa: F401 - fixture
from tests.test_story_run import first, go, quick, road, spoken      # noqa: F401 - fixtures

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

@pytest.fixture
def names(tmp_path): return lambda ep: [m.name for m in SP.makers(ep, str(tmp_path))]


# ------------------------------------------------------------------ one film, one maker
def test_half_a_dollar_left_is_one_maker_and_one_line(cloud, names, monkeypatch):
    cloud.on(meter=27.0); told = []; real = FM.set_setting; monkeypatch.setattr(FM, "set_setting", lambda k, v: told.append((k, v)) or real(k, v))      # 27 of 28 are gone, by hand, and the tab knows nothing of it
    assert names("SHONE1") == ["stand-in"] and _starts(cloud) == [] and "free hours are used up" in FM.line() and "\n" not in FM.line()
    assert names("SHONE2") == ["stand-in"] and [k for k, _v in told] == ["FREE_MOTION_NOTE"]      # told once

def test_by_the_tabs_count_too_and_where_the_meter_cannot_be_read(cloud, names):
    cloud.on(); assert FM._meter() is None and names("SHONE3") == ["machine", "stand-in"] and FM.line() == ""
    FM.book("SHOTHER", 27.5); assert names("SHONE4") == ["stand-in"] and FM.line()

@pytest.mark.parametrize("gone, whole", [(28.0 - 3.6, True), (28.0 - 3.6 + 0.01, False)])      # 30 Dec 2026: the bill's free storage (the stand-in's 0.5) is no longer counted as used credit
def test_a_film_begins_on_the_free_machine_only_when_its_whole_cost_is_there(cloud, names, gone, whole):
    cloud.on(meter=gone); assert core.S("FELT_FILM_USD", float) == 3.6 and FM.credit_left() == pytest.approx(28.0 - gone) and (names(f"SHONE5{whole}")[0] == "machine") is whole

def test_it_is_settled_before_the_first_picture_and_stands_for_the_whole_film(cloud, names):
    cloud.on(meter=1.0); assert names("SHONE6")[0] == "machine"; FM.book("SHONE6", 0.4); cloud.on(meter=27.0); assert names("SHONE6")[0] == "machine" and names("SHONE7") == ["stand-in"]
    cloud.on(meter=1.0); assert names("SHONE7") == ["stand-in"]

def test_the_plan_of_a_film_and_of_the_month_counts_whole_films(setting, monkeypatch):
    setting("STORY_ON", "TRUE"); setting("FREE_MOTION_PROOF", "x pass y"); st = first(); v = spoken(st); shots = STR.plan(st, v)["shots"]; by = lambda **k: {x["key"]: x for x in STR.lines([], **k)}
    for used, part in ((24.4, 0), (24.6, 1)):      # 3.6 left, and 3.4
        monkeypatch.setattr(FM, "used_usd", lambda *a: used); L = by(shots=shots, seconds=v["seconds"]); assert (L["hero_clips"]["n"], L["pictures"]["n"]) == (part * L["hero_clips"]["most"], part * L["pictures"]["most"])
    setting("SHORTS_PER_MONTH", "10"); monkeypatch.setattr(FM, "used_usd", lambda *a: 28.0 - 3 * 3.6 - 1.0); L = by(); assert L["pictures"]["n"] == pytest.approx(L["pictures"]["most"] * 0.7, abs=0.1)      # three whole films of ten

@pytest.mark.parametrize("free, used", [(True, 27.9), (False, 0.0)])
def test_a_film_is_counted_by_the_maker_that_was_settled_for_it(setting, monkeypatch, free, used):
    """Its first picture is drawn before its voice and uses a little of the credit: counted anew after that, a film that was begun free would be priced as bought, and held for money."""
    setting("STORY_ON", "TRUE"); setting("FREE_MOTION_PROOF", "x pass y"); st = first(); v = spoken(st); shots = [dict(s, free=free) for s in STR.plan(st, v)["shots"]]; monkeypatch.setattr(FM, "used_usd", lambda *a: used)
    L = {x["key"]: x for x in STR.lines([], shots=shots, seconds=v["seconds"])}; assert (L["hero_clips"]["n"], L["pictures"]["n"]) == ((0, 0) if free else (L["hero_clips"]["most"], L["pictures"]["most"]))

def test_the_plan_of_the_film_says_who_makes_it(quick, cloud, monkeypatch, tmp_path):
    cloud.on(meter=1.0); assert SP.free("SHONE8", str(tmp_path)) is True; cloud.on(meter=27.0); assert SP.free("SHONE8", str(tmp_path)) is True and SP.free("SHONE9", str(tmp_path)) is False
    from whatifs import costguard as CG
    seen = []; real = CG.lines; monkeypatch.setattr(CG, "lines", lambda kind, **k: (seen.append(k.get("shots")), real(kind, **k))[1]); monkeypatch.setattr(SP, "free", lambda ep, wd: True)
    rest = SP.rest_inr
    def aside(*a, **k): n = len(seen); r = rest(*a, **k); del seen[n:]; return r      # what the bought makers would take for the rest is another count, always at the bought price; it may ask for other prices inside it (the month's plan), so all of its questions go
    monkeypatch.setattr(SP, "rest_inr", aside); assert go()["ok"]
    own = [x for x in seen if x]; assert own and all(s["free"] is True for x in own for s in x)

def test_the_made_film_is_held_against_the_plan_it_was_begun_with(quick, monkeypatch):
    """The film itself uses the credit up: counted again after it, its free clips would stand in the books as bought ones."""
    from whatifs import costguard as CG
    gone, seen, make = [0.0], [], SP.make; monkeypatch.setattr(SP, "free", lambda ep, wd: True); monkeypatch.setattr(FM, "used_usd", lambda *a: gone[0]); monkeypatch.setattr(SP, "make", lambda *a: (gone.__setitem__(0, 27.0), make(*a))[1])
    monkeypatch.setattr(CG, "reconcile", lambda ep, L, kind="": seen.extend(L)); assert go()["ok"]; L = {x["key"]: x for x in seen}; assert L["hero_clips"]["n"] == 0 == L["pictures"]["n"] and L["hero_clips"]["most"] > 0


# ------------------------------------------------------------------ told once a month
def test_the_ended_credit_takes_the_line_from_another_trouble_and_no_trouble_takes_it_back(cloud):
    cloud.on(); FM._tell("busy"); assert "was to be had" in FM.line(); FM._tell("credit"); one = FM.line(); assert "used up" in one and "They start again on" in one; FM._tell("busy"); FM._tell("credit"); assert FM.line() == one
    FM._tell(""); FM._tell("busy"); assert FM.line() == ""      # over is over, as before


# ------------------------------------------------------------------ the proof
def test_the_proof_is_the_storys_own_machines_unless_the_three_clips_are_named(monkeypatch):
    ran = []; monkeypatch.setattr(FM, "proof_felt", lambda: ran.append("felt") or True); monkeypatch.setattr(FM, "proof", lambda: ran.append("clips") or True)
    for argv in (["proof"], ["proof", "felt"], ["proof", "clips"]):
        with pytest.raises(SystemExit) as e: FM.main(argv)
        assert e.value.code == 0
    assert ran == ["felt", "felt", "clips"]
    with pytest.raises(SystemExit, match="proof"): FM.main(["proof", "else"])
    f = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "free_motion.yml"), encoding="utf-8")); assert f.get("on", f.get(True))["workflow_dispatch"]["inputs"]["what"]["default"] == "felt"
    run = next(s["run"] for s in f["jobs"]["proof"]["steps"] if "whatifs.freemotion proof" in str(s.get("run"))); assert run == 'python -m whatifs.freemotion proof "$WHAT"'
