"""PR 3 (24 Dec 2026): a set of the hand-written first films, one hero in every set, and a set that goes on by itself. Offline only, nothing is paid."""
import copy, datetime as dt, json, os
import pytest
from whatifs import core, setfilm as SF, setjudge as SJ, setplan as SPL, storyshort as ST
from tests.test_set_plan import _hand_out, _short, _story, outline, raw_set

NOW = dt.datetime(2027, 1, 8, 12, tzinfo=dt.timezone.utc); FILMS = ("invisible", "hundred-feet-tall", "read-minds", "boss", "stop-time", "take-back")

@pytest.fixture(scope="module")
def whole(): return raw_set()
@pytest.fixture
def raw(whole): return copy.deepcopy(whole)
@pytest.fixture(autouse=True)
def _on(setting, monkeypatch):
    for k, v in (("SET_ON", "TRUE"), ("STORY_ON", "TRUE"), ("PAUSED", "FALSE"), ("SET_COST_MAX_INR", "5000")): setting(k, v)
    monkeypatch.setattr(SPL, "HERO", "MIRA")

def of_films(raw, *films):
    """The set as its file holds it when its Shorts are films of the first list: each is named, nothing of it is written twice."""
    raw["id"] = "one"; raw["shorts"] = [{"wave": 1, "leaves": "who lit the lantern", "film": n} for n in films or FILMS]; return raw
def film(name): return ST.read(json.loads(ST._file(os.path.join("first", name + ".json")))) | {"id": name}
def ended(*ids): core.store().append(ST.TAB, [{"ts": "2027-01-01T00:00:00Z", "kind": "set", "id": f"set-old{i}", "short_id": x, "json": "{}"} for i, x in enumerate(ids)])


def test_a_set_names_films_of_the_first_list(raw):
    p = SPL.read(of_films(raw)); assert p["id"] == "set-one" and [s["title"] for s in p["shorts"]] == [film(n)["title"] for n in FILMS] and p["shorts"][4]["story"]["beats"] == film("stop-time")["beats"]
    raw["shorts"][2]["film"] = "no-such-film"
    with pytest.raises(ST.Unread, match="Short 3.*no-such-film"): SPL.read(raw)

def test_the_first_list_makes_them_and_the_set_knows_each_by_its_number(raw):
    """Their stories are told by the first list, before or after SET_ON: the set hands none of them out a second time and finds the Short of each."""
    ST.keep(film("boss"), "SH1"); _short("SH1")                                                             # told while SET_ON was FALSE: the set's own row stands there with nothing in it
    assert [r["id"] for r in ST.rows("set")] == ["set-one"] and SPL.sets() == [] and SPL.current() is None and ST.set_waits("SH1")
    p = SPL.read(of_films(raw)); SPL.keep(p); assert len(ST.rows("set")) == 1 and SPL.current()["id"] == "set-one" and ST.set_waits("SH1")
    assert SPL.next_story("SH9") is None and SPL.standing(p)[4] == ("made", "SH1") and SPL.standing(p)[1] == ("open", "")
    ST.keep(film("invisible"), "SH2"); _short("SH2", made="", status="FAILED (x)"); ST.keep(film("take-back"), "SH3"); _short("SH3", made="", status="")
    assert SPL.standing(p)[1] == ("open", "") and SPL.standing(p)[6] == ("making", "SH3")
    for i in range(4, 3 + ST.FIRST_TRIES): ST.keep(film("invisible"), f"SH{i}"); _short(f"SH{i}", made="", status="FAILED (x)")
    assert SPL.standing(p)[1] == ("open", "")                                                               # update 2 (storyshort.used_up): a film stopped from outside is no fault of the story
    for i in range(3 + ST.FIRST_TRIES, 3 + ST.MOST_TRIES): ST.keep(film("invisible"), f"SH{i}"); _short(f"SH{i}", made="", status="FAILED (x)")
    assert SPL.standing(p)[1] == ("lost", "")                                                               # MOST_TRIES films that ended for any reason: the first list has passed it over, the long film no longer waits for it

def test_a_file_is_taken_although_its_first_film_was_told_before(raw, monkeypatch, tmp_path):
    ST.keep(film("boss"), "SH1"); monkeypatch.setattr(SPL, "DOOR", str(tmp_path)); (tmp_path / "one.json").write_text(json.dumps(of_films(raw))); monkeypatch.setattr(SPL, "faults", lambda p, before=(): [])
    assert SPL.from_file()["id"] == "set-one"; SPL.keep(SPL.from_file()); assert SPL.from_file() is None

def test_every_set_has_the_one_hero_and_another_question(raw, monkeypatch):
    """The desk's pick of 24 Dec 2026 (his item 1202 asked): ONE HERO in all films. What a new set may not have again is the question under it."""
    p = SPL.read(raw); q = copy.deepcopy(p); q["question"]["ask"] = "Why does the river run backwards on Sundays?"; hard = lambda *a: [c for c, _s in SPL.faults(*a) if c not in SPL.SOFT]
    assert hard(p, [q]) == [] and hard(p, [p]) == ["again"]; monkeypatch.setattr(SPL, "HERO", "YOU"); assert hard(p) == ["hero"] and "The hero is YOU" in SPL._fill(SPL.FORM) and "another hero" not in SPL._fill(SPL.FORM)

def test_an_animal_of_a_set_is_one_in_the_long_film(raw):
    raw["figures"].append({"id": "DOG", "who": "the puppy", "voice": "", "animal": True, "words": "The puppy: small and sandy brown, " + "one white ear, " * 40}); p = SPL.read(raw)
    assert SPL.head(p)["figures"][-1]["animal"] is True and len(p["figures"][-1]["words"]) > 500

def test_the_first_long_films_are_tries_and_later_ones_need_a_short_that_passed(raw, monkeypatch):
    """No person is needed for a set to go on: the first TRY_FILMS long films are made whatever their Shorts did; after them one of the first Shorts has to have passed YouTube's first test."""
    from whatifs import notify as NT
    told = []; monkeypatch.setattr(NT, "send", lambda k, t, **kw: told.append(k)); p = SPL.read(raw); SPL.keep(p); state = SPL.standing(p); assert SPL.go(p, state)[0] is True
    ended(*[f"SF2026010{i}0000" for i in range(SPL.TRY_FILMS)], "none: too few"); assert SPL.go(p, state)[0] is False                                                                # its first Shorts have no numbers yet
    [_hand_out(i) for i in range(3)]; core.store().append("Ladder", [{"id": f"SH{i}", "v48": v} for i, v in enumerate((1200, 40, 900))]); state = SPL.standing(p)
    assert SPL.go(p, state)[0] is False and "1,200" in SPL.go(p, state)[1] and SF.due(NOW) == "end" and told == []; core.store().update("Ladder", "id", "SH2", {"v48": 1600}); assert SPL.go(p, state)[0] is True and SF.due(NOW) != "end"

def test_a_set_whose_first_shorts_did_not_pass_ends_by_itself(raw):
    p = SPL.read(raw); SPL.keep(p); ended(*[f"SF2026010{i}0000" for i in range(SPL.TRY_FILMS)]); [_hand_out(i) for i in range(3)]; core.store().append("Ladder", [{"id": f"SH{i}", "v48": 300} for i in range(3)])
    assert SF.run(NOW)["ok"] is False and SPL.current() is None and "300" in SPL.sets()[-1]["over"]

def test_no_set_of_its_own_is_planned_while_a_hand_written_story_waits(raw, monkeypatch):
    monkeypatch.setattr(ST, "first_list", lambda: [film("boss")]); assert not SPL.may_plan(NOW); ST.keep(film("boss"), "SH1"); _short("SH1"); core.store().update_where(ST.TAB, {"kind": "set"}, {"short_id": "none: test"}); assert SPL.may_plan(NOW)

def test_so_many_long_films_a_month(raw, setting, monkeypatch):
    raw["shorts"] = [dict(s, wave=1) for s in raw["shorts"]]; p = SPL.read(raw); SPL.keep(p); [_hand_out(i) for i in range(6)]; monkeypatch.setattr(SJ, "proof_due", lambda *a: False); monkeypatch.setattr(SJ, "finished", lambda i: [1] * 6); monkeypatch.setattr(SJ, "may_start", lambda now=None: (True, ""))
    assert SF.due(NOW) == "film"; ended("SF202612300000", "SF202701020000"); assert SF.due(NOW) == "film"; ended("SF202701050000"); assert core.DEFAULTS["SET_FILMS_MONTH"][0] == "2" and SF.due(NOW) == "" and SF.due(NOW + dt.timedelta(days=30)) == "film"

def test_a_hand_written_film_pays_no_writer(raw, monkeypatch):
    """Help desk 4, 24 Dec: a script that came from a file is not charged a writer; one that the writer wrote is."""
    seen = []; real = SF.price; monkeypatch.setattr(SF, "price", lambda *a, **k: seen.append(k.get("writing", True)) or real(*a, **k)); p = SPL.read(raw); SPL.faults(p); p["film"]["tries"] = 1; SPL.faults(p); q = SPL.read(outline(raw)); SPL.faults(q)
    assert seen == [False, True]                                                                              # an outline is not priced: it has no shots yet
