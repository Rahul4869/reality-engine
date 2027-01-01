"""NO DEAD END WITHOUT A PERSON (1 Jan 2027; whatifs/wayout.py): a painted film whose scenes are refused finds its own way out, in a fixed number of visits. No key, no network, no machine; everybody here is invented."""
import datetime as dt, hashlib, json, os, shutil

import pytest

from tests.test_alive_asks_1jan import T0, Moved, drive, on_table, visits
from tests.test_dead_ends_1jan import books, braked      # noqa: F401 - books is a fixture
from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing, shot      # noqa: F401 - flowing is a fixture
from whatifs import comicfilm as CF, core, lookfirst as LF, paintalive as PA, wayout as WO

NEW = "lifts both arms high over the head"


class Way(Moved):
    """The machine, its judge and the writer: hard = the scenes (by their number) whose clips are refused; those in cured pass once their order holds the writer's new deed."""
    def __init__(self, wd, painted, hard, cured=(), writes=True):
        super().__init__(wd, painted, None); self.of = {c + hashlib.sha256(r[1].encode()).hexdigest()[:10]: r[3][0] + 1 for r in PA.wanted(painted) for c in "vo"}; self.hard, self.cured, self.writes, self.told, self.letters, self.seen_ = set(hard), set(cured), writes, {}, [], []
        self.no = lambda n, go: n in self.hard and not (n in self.cured and NEW in self.told[n])
    def take(self, what, jobs, ep, film=None, watch=None):
        for j in jobs: self.told[self.of.get(j["key"], 0)] = j["words"]
        return super().take(what, jobs, ep, film, watch)
    def ask(self, system, prompt, images, ep):
        if WO.MARK not in prompt: return super().ask(system, prompt, images, ep)
        rows = [json.loads(x) for x in prompt[prompt.rindex(WO.MARK) + len(WO.MARK):].splitlines() if x.startswith("{")]; self.letters.append(rows); self.seen_.append(len(images))
        if not self.writes: raise RuntimeError("the writer does not answer")
        return {"rows": [{"n": r["n"], "acts": 1, "deed": NEW} for r in rows]}


@pytest.fixture
def road(flowing, quiet, monkeypatch, setting):      # noqa: F811
    from whatifs import paintfilm as PF
    setting("WAY_OUT_ON", "TRUE"); monkeypatch.setattr(PF, "fetch_fields", lambda *a, **k: None); monkeypatch.setattr(PA, "_nearer", lambda *a: None); monkeypatch.setattr(PA, "_smooth", lambda path: False); drive(monkeypatch); on_table(monkeypatch)
    monkeypatch.setattr(PA, "picture", lambda x, wd, path: shutil.copyfile(os.path.join(wd, (x.get("was") or x["layers"])[0]["pic"]), path))      # drawn at its full size each time it took most of the test
    def go(n, hard, cured=(), writes=True, most=12, shots=None, change=lambda p, s: None):
        p, s, wd = flowing(shots or [shot(k) for k in range(1, n + 1)]); change(p, s); desk = Way(wd, s["painted"], hard, cured, writes)
        try: at, said = visits(monkeypatch, p, s, wd, desk.take, desk.ask, most); why = ""
        except CF.Unmoved as x: at, said, why = [], [], str(x)
        return p, s, desk, at, why
    return go


# ------------------------------------------------------------------ (a) the refused scenes' orders are written anew, once
def test_a_braked_film_gets_new_orders_from_what_its_judge_said_and_goes_on(road):
    p, s, desk, at, why = road(30, range(1, 9), range(1, 9))
    assert not why and at == [0, 2] and not p.get("still") and "alive_held" not in p and "alive_brake" not in p      # until 1 Jan 2027 it lay aside until somebody wrote its orders otherwise
    letter, = desk.letters; assert [r["failed"] for r in letter] == ["somebody vanishes"] * 8 and all(r["asked"] and r["words"] for r in letter) and desk.seen_ == [2]      # with the judge's reason, what was asked, the words over it, and the paintings themselves
    assert desk.numbers[2][:8] == list(range(1, 9)) and all(NEW in desk.told[n] for n in range(1, 9)) and PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1.0


def test_a_film_whose_scenes_fail_again_is_given_up_with_its_reason_and_asks_for_nothing_more(road):
    p, s, desk, _at, why = road(30, range(1, 31))
    assert len(desk.letters) == 1 and [len(x) for x in desk.made] == [17, 12, 17, 12] and "of its scenes move" in why and p["alive_days"] == 2      # two visits, each one start that is ended at the look and the twelve once more: never a third
    assert not p.get("still") and "alive_held" not in p


@pytest.mark.parametrize("how", ["silent", "poor", "blind"])
def test_without_the_writer_the_way_goes_on_and_not_round(road, monkeypatch, how):
    if how == "poor": monkeypatch.setattr(WO, "most_inr", lambda n: 1e9)
    p, _s, desk, _at, why = road(30, range(1, 31), writes=how != "silent", change=(lambda p, s: core.set_setting("LOOK_FIRST_ON", "FALSE")) if how == "blind" else lambda p, s: None)
    assert why and p["alive_days"] == 1 and [len(x) for x in desk.made] == [17, 12] and len(desk.letters) == (how == "silent")


def test_a_film_past_its_brake_has_its_last_refused_scenes_written_anew_too(road):
    p, s, desk, at, why = road(40, range(20, 30), range(20, 30))      # a quarter of it is refused, none of the first twelve
    assert not why and len(desk.letters) == 1 and len(desk.letters[0]) == 10 and PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1.0 and len(at) <= 6 and not p.get("still")


# ------------------------------------------------------------------ (b) the next maker on the list
def test_while_another_maker_can_be_asked_the_brake_does_not_stop_the_film(road, monkeypatch):
    monkeypatch.setattr(WO, "makers", lambda p: ["another"] if int(p.get("alive_days") or 0) < 3 else [])
    p, _s, desk, _at, why = road(30, range(1, 31), most=14); assert why and 3 <= p["alive_days"] <= 7      # its turn comes inside the ordering (whatifs/movers.py); here: as long as it stands behind, nothing is given up, and still it ends


# ------------------------------------------------------------------ (c) what is left is held, and the program's camera moves over it
def test_scenes_nobody_can_move_are_held_in_hard_cuts_of_their_own_painting(road):
    p, s, desk, at, why = road(40, (24, 25)); assert not why and not p.get("still"), why
    held = [x for x in s["painted"]["plans"] if (x.get("cover") or {}).get("held")]; assert [x["layers"][0]["pic"] for x in held] == ["fields/s24.png", "fields/s25.png"]
    for x in held:
        got = PA.covered(x, 4.5); assert len(got) == 3 and abs(sum(q["secs"] for q in got) - 4.5) < .01
        assert all(q["layers"][0]["pic"] == x["layers"][0]["pic"] and not q["layers"][0]["fields"] and "film" not in q["layers"][0] for q in got)      # its own painting and nothing bent in it: no face is touched
        zooms = [[1 + .45 * (z - 1) for z in q["cam"]["push"]] for q in got]; assert all(abs(b - a) >= .04 for a, b in zooms) and all(abs(a[1] - b[0]) > .1 for a, b in zip(zooms, zooms[1:]))      # the camera moves in each, and each cut is a cut
    assert [x["cover"] for x in held] == [x["cover"] for x in s["painted"]["plans"] if (x.get("cover") or {}).get("held")] and len(s["painted"]["alive"]["held"]) == 2


def test_a_held_painting_with_rain_in_it_rains(road, monkeypatch):
    from tests import test_lookfirst_31dec as T
    monkeypatch.setattr(T, "DEED", T.DEED); real = T.row; monkeypatch.setattr(Way, "see", property(lambda self: lambda rows: [real(r["n"], light="a harbour at night in heavy rain") for r in rows], lambda self, x: None), raising=False)
    _p, s, _desk, _at, why = road(40, (24, 25)); assert not why
    assert all(q["rain"]["n"] > 0 for x in s["painted"]["plans"] if (x.get("cover") or {}).get("held") for q in PA.covered(x, 4.5))


@pytest.mark.parametrize("hard, great, word", [((2, 3), (), "first minute"), ((20,), (20,), "great"), (range(20, 30), (), "of its scenes move")])
def test_a_film_whose_opening_great_deed_or_share_does_not_move_is_given_up(road, hard, great, word):
    p, _s, _desk, _at, why = road(40, hard, change=lambda p, s: [s["lines"][n - 1].update(climax=True) for n in great])
    assert word in why and not p.get("still") and p["alive_days"] <= 7


def test_a_wrong_painting_is_never_held(road, monkeypatch):
    known = {"wrong": {"x": "somebody is missing"}, "held": {"x": {"at": [.3, .4]}, "y": {"at": [.3, .4]}}}; x = {"secs": 4.5, "w": 1920, "h": 1080, "layers": [{"pic": "fields/s1.png", "near": 0, "fields": [], "flow": "f"}], "cam": {"push": [1, 1]}}
    monkeypatch.setattr(PA, "name_of", lambda q: "x"); assert WO.hold([x], known) == 0 and "cover" not in x
    monkeypatch.setattr(PA, "name_of", lambda q: "y"); assert WO.hold([x], known) == 1 and x["cover"]["held"]


# ------------------------------------------------------------------ given up: everything kept, its place free, and back only when something is new
def test_a_film_given_up_keeps_what_was_paid_and_leaves_its_place(books, monkeypatch, setting):      # noqa: F811
    P, I, cards = books; setting("WAY_OUT_ON", "TRUE"); I.append({"id": "I1", "short_id": "", "json": json.dumps({"title": "A", "state": "taken"})})
    p = {"id": "SC1", "idea": "I1", "title": "A", "step": "scenes", "begun": core.iso(T0), "alive_days": 2, "anew": "x"}; P.append({"id": "SC1", "short_id": "", "json": json.dumps(p)})
    got = CF._given_up(p, "only 13% of its scenes move", T0); assert not got["ok"] and P[0]["short_id"].startswith("none: given up: only 13%") and CF.current() is None
    row = json.loads(I[0]["json"]); assert row["kept"] == "SC1" and row["laid"] and not CF.ideas(T0 + dt.timedelta(days=40)), "it came back to the same end"
    (key, line), = cards; assert "SC1" in key and "13%" in line and "next film goes on by itself" in line and "kept" in line
    monkeypatch.setattr(WO, "sign", lambda: "another way"); (r, d), = CF.ideas(T0 + dt.timedelta(days=1)); q = CF._revive((r, d), T0)      # its orders are written otherwise, or another maker stands on the list
    assert q["id"] == "SC1" and not q.get("anew") and not q.get("unmoved") and int(q.get("alive_asks") or 0) == 0 and q["alive_days"] == 1      # alive_days: by it the paid clips come down again


def test_two_given_up_in_a_row_let_one_film_a_week_begin(books, setting):      # noqa: F811
    P, _I, cards = books; setting("WAY_OUT_ON", "TRUE")
    for k in (1, 2): CF._given_up({"id": f"SC{k}", "idea": "", "title": "A", "begun": core.iso(T0)}, "only 13% of its scenes move", T0 + dt.timedelta(days=k))
    assert CF._brake_row() and cards.rang == [CF.ROW_CARD]


def test_a_film_laid_aside_by_the_brake_before_takes_the_way_out_once(books, setting):      # noqa: F811
    P, I, _cards = books; old = {"id": "SC1", "idea": "", "brake_again": 2, "alive_brake": braked(), "closed": core.iso(T0)}; P.append({"id": "SC1", "short_id": "none: laid aside: x", "json": json.dumps(old)})
    d = {"title": "A", "state": "waiting", "kept": "SC1", "laid": core.iso(T0)}; later = T0 + dt.timedelta(days=40)
    setting("WAY_OUT_ON", "FALSE"); assert not CF._its_turn_again(d, later)
    setting("WAY_OUT_ON", "TRUE"); assert CF._its_turn_again(d, later)
    P[0]["json"] = json.dumps(dict(old, unmoved=WO.sign())); assert not CF._its_turn_again(d, later)


def test_the_switch_off_leaves_the_old_way(road, setting, monkeypatch, flowing):      # noqa: F811
    setting("WAY_OUT_ON", "FALSE"); p, s, wd = flowing([shot(k) for k in range(1, 31)]); desk = Way(wd, s["painted"], range(1, 31))
    _at, said = visits(monkeypatch, p, s, wd, desk.take, desk.ask, 3, ends=False); assert "waits for a mend" in said[0] and p["alive_held"] and not desk.letters
