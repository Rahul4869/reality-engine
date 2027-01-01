"""K99 (2 Jan 2027): second poses painted on purpose."""
import pytest
from whatifs import core, flowplan as FP, paintalive as PA, paintbuy as PB, paintfilm as PF, paintpage as PG
from tests.test_flowplan_30dec import LINES, answer, film

PEOPLE = [{"name": "Nora", "called": "the tall woman", "look": "a woman", "clothes": "a red coat"}]
PULLS, RUNS = "The tall woman pulls the rope hard.", "The tall woman runs across the yard."


def scenes(n, does=PULLS):
    return [{"n": k, "t0": 5.0 * (k - 1), "secs": 5.0, "lines": [k], "place": "the mill", "view": "close", "who": ["Nora"], "first": f"She stands at post {k}.", "goes": [{"at": 0.0, "does": does}], "hits": []} for k in range(1, n + 1)]


def apart(got): return all(b - a > 1 for a, b in zip(sorted(got), sorted(got)[1:]))


@pytest.fixture
def own(setting):
    setting("MOVERS", "own"); return setting


def test_the_reserve_is_8_as_it_ships_0_is_as_before_and_only_our_movement_has_one(own):
    assert FP.second_poses() == 8 and len(FP.reserved(scenes(94), 8)) == 8 and FP.reserved(scenes(94), 0) == set()
    before = FP.pages_inr(40); own("SECOND_POSES_FILM", "0"); assert FP.second_poses() == 0 and FP.pages_inr(40) < before      # the money counts their pages
    own("SECOND_POSES_FILM", "8"); own("MOVERS", "modal"); assert FP.second_poses() == 0


def test_two_lie_in_the_first_30_seconds_the_rest_over_the_film_and_never_two_side_by_side():
    S = scenes(94)
    for s in S[39:60]: s["power"] = "great"      # the strongest deeds all stand in the middle
    got = FP.reserved(S, 8)
    assert len(got) == 8 and apart(got) and sum(S[n - 1]["t0"] < 30 for n in got) >= 2 and max(got) > 70 and len([n for n in got if 40 <= n <= 60]) >= 2


def test_where_the_two_strongest_early_ones_are_neighbours_two_others_are_taken():
    S = scenes(40, RUNS)
    for k in (2, 3, 4): S[k - 1]["goes"] = [{"does": PULLS}]
    S[2]["power"] = "great"
    assert FP.reserved(S, 8) == {2, 4}


def test_with_fewer_deeds_than_8_only_those_our_mover_takes():
    S = scenes(30, RUNS)
    for k in (2, 3, 10, 17, 24, 27, 29): S[k - 1]["goes"] = [{"does": PULLS}]
    S[26]["who"] = []; S[28]["secs"] = 1.5      # nobody in it; too short for two poses
    got = FP.reserved(S, 8)
    assert len(got) == 4 and apart(got) and {10, 17, 24} < got and got & {2, 3}


def test_a_film_of_20_scenes():
    got = FP.reserved(scenes(20), 8)
    assert len(got) == 8 and apart(got) and sum(n <= 6 for n in got) >= 2


def check_pages(sheets, two, each):
    names = [f["name"] for s in sheets for f in s["fields"]]
    assert len(names) == len(set(names))
    for s in sheets: assert len(s["fields"]) == {"grid": 4, "page6": 6}[s["layout"]] and len(s["fields"]) <= each
    for n in two:
        here = [[f["name"] for f in s["fields"]] for s in sheets if any(f["name"] == FP.field(n) for f in s["fields"])]
        assert len(here) == 1 and here[0].index(FP.field(n) + FP.THEN) == here[0].index(FP.field(n)) + 1
    for s in sheets:
        for f in s["fields"]:
            if f["name"].endswith(FP.THEN): assert "THE SAME PICTURE AS FIELD" in f["in"]


@pytest.mark.parametrize("each,most,pages", [(4, 0, 24), (4, 8, 26), (6, 0, 16), (6, 8, 17)])
def test_the_pages_of_94_scenes(each, most, pages):
    S = scenes(94); two = FP.reserved(S, most)
    sheets = FP.scene_sheets(S, PEOPLE, pages=PG.sizes(94 + len(two), each), second=set(two) if most else None)
    assert len(sheets) == pages
    check_pages(sheets, two, each)


@pytest.mark.parametrize("said", ["", "6 yes SC1 {now}", "6 no SC1 {now}"])
def test_a_films_pages_keep_each_pair_together_on_trial_on_six_and_on_four(own, said):
    own("PAINT_SHEET_KIND", PB.FINE_KIND); own("PAINT_PAGE", "6"); own("PAINT_PAGE_SAID", said.format(now=core.iso(core.now_utc())))
    S = scenes(94)
    for start in range(0, 9):      # wherever the pairs fall against the pages' edges
        two = {13 + start, 15 + start, 40 + start, 63 + start}
        sheets = PG.lay(S, PEOPLE, None, two); check_pages(sheets, two, 6)
        assert sum(bool(s.get("trial")) for s in sheets) == (0 if said else 1) and [s["id"] for s in sheets] == [f"flow_{k:02d}" for k in range(1, len(sheets) + 1)]


def test_a_directed_film_keeps_its_reserve_and_says_how_many(own, tmp_path, monkeypatch, setting):
    def ask(role, prompt, step="", **k): return answer(prompt)
    p, script, v, wd, _bought = film(tmp_path, monkeypatch, setting, ask, lines=LINES * 3); own("MOVERS", "own"); said = []
    monkeypatch.setattr(FP, "log", lambda msg, *a, **k: said.append(msg))
    painted = PF.prepare(p, script, v, wd)["painted"]; two = painted["second"]
    assert two and apart(two) and any(f"{len(two)} second poses are reserved" in x for x in said)
    assert {FP.field(n) + FP.THEN for n in two} <= {f["name"] for s in painted["sheets"] for f in s["fields"]}
