"""Order 2040 ("3D is the one we're concerned with now"): a film of the 3D kit never goes back to the painted road. What fails is drawn simpler, what is away is waited for, one letter says so."""
import copy, datetime as dt, json, os, subprocess
import pytest, types
from tests.test_stagejob import world      # noqa: F401
from tests.test_kit3d_2jan import NOW, PAPER, SAY, V, _kitfilm, _python, _script, film      # noqa: F401
from whatifs import builds as BLD, comicfilm as CF, comicstage as CG, comicwrite as CW, kit3d as KT, notify as NT, paintfilm as PF, setfilm as SF

@pytest.fixture
def only(setting, monkeypatch):
    """The shipped rule, the kit on; the letters are caught."""
    setting("KIT_ONLY_ON", "TRUE"); setting("KIT3D_ON", "TRUE"); sent = []
    monkeypatch.setattr(NT, "send", lambda kind, text, **k: sent.append((text, k.get("dedupe_key")))); return sent

def test_no_long_film_is_begun_with_the_kit_off(setting):
    setting("KIT_ONLY_ON", "TRUE"); setting("KIT3D_ON", "FALSE")
    assert KT.shut() and CF.begin(NOW) is None and CF.may_begin(NOW) is False and CF._line_part(NOW)["ok"] is False
    setting("KIT3D_ON", "TRUE"); assert KT.shut() is False
    setting("KIT_ONLY_ON", "FALSE"); setting("KIT3D_ON", "FALSE"); assert KT.shut() is False

def test_the_checker_s_failing_shots_are_made_simpler_and_no_other(only, monkeypatch):
    def check(paper, words, end):
        s = paper["shots"][1]
        return ['shot 2 ("She kneels"): there is no camera move "swoop".'] if "cam" in s else []
    monkeypatch.setattr(KT, "check", check); p = {"id": "SC1"}; paper = copy.deepcopy(PAPER)
    got = KT.simpler(p, paper, V, "the checker")
    assert "cam" not in got["shots"][1] and [got["shots"][i] for i in (0, 2)] == [PAPER["shots"][i] for i in (0, 2)] and p["kit_simple"] == {"2": 1}
    assert len(only) == 1 and "shot 2" in only[0][0] and "never painted" in only[0][0]      # more than one shot in ten

def test_a_paper_still_wrong_after_its_one_mend_is_not_painted(only, world, monkeypatch):
    monkeypatch.setattr(KT, "check", lambda paper, words, end: ['shot 2 ("She kneels"): there is no camera move "swoop".'] if "cam" in paper["shots"][1] else [])
    monkeypatch.setattr(PF, "_purse", lambda p, after="", extra=0: types.SimpleNamespace(ep=p["id"], spent=lambda e: 0.0, keep=0.0, stop=1000.0, usual=0.0, top=0.0))
    _python(monkeypatch); asked = []
    def ask(role, prompt, system="", max_tokens=0, episode=None, step="", most_inr=None):
        asked.append(step); return copy.deepcopy(PAPER) if step == "kit_paper" else {"shots": {"2": PAPER["shots"][1]}}
    p = world.p = {"id": "SC1"}; script = _script(None)
    assert KT.take(p, script, V, world.wd("a"), ask=ask) and script["drawer"] == "kit3d" and "cam" not in script["kit3d"]["shots"][1] and "kit3d_back" not in p
    assert asked == ["kit_paper", "kit_paper_mend"] and p["kit_simple"] == {"2": 1}

def test_the_kit_s_own_checker_accepts_what_code_made_simpler(only):
    p = {"id": "SC1"}; paper = copy.deepcopy(PAPER); paper["place"] = "raod"; paper["shots"][1] = {"from": "no such words", "who": {"ann": {"do": [["teleport", "+0"]], "face": "purple"}}, "cam": {"move": "swoop"}, "zoom": 1}
    got = KT.simpler(p, paper, V, "the checker")
    assert not [x for x in KT.check(got, KT.words_of(V), float(V["seconds"])) if KT.BROKEN.search(x)] and got["place"] == "road" and len(got["shots"]) == len(PAPER["shots"])

def test_a_writer_whose_paper_cannot_be_read_costs_no_film_and_no_second_writer(only, world, monkeypatch):
    _python(monkeypatch); asked = []
    def written(p, script, v, wd, ask=None): asked.append(1); raise CW.Held("kit_paper: no reply could be read")
    monkeypatch.setattr(KT, "_written", written); p = world.p = {"id": "SC1"}; script = _script(None)
    assert KT.take(p, script, V, world.wd("a")) and script["drawer"] == "kit3d" and len(script["kit3d"]["shots"]) >= 2 and "kit3d_back" not in p and len(only) == 1
    assert KT.take(p, script, V, world.wd("a")) and len(asked) == 1

def test_money_stops_it_and_a_fault_of_ours_waits_neither_paints(only, world, monkeypatch):
    p = world.p = {"id": "SC1"}
    for x, kind in ((CW.Held("money: Rs 9 is over Rs 5"), SF.Waits), (OSError("the store is away"), SF.Waits)):      # a money stop waits too
        def written(p, script, v, wd, ask=None, x=x): raise x
        monkeypatch.setattr(KT, "_written", written); script = _script(None)
        with pytest.raises(kind): KT.take(p, script, V, world.wd("a"))
        assert "kit3d" not in script and "kit3d_back" not in p
    assert p["kit_wait_n"] == 1 and p["after"]

def test_machines_away_are_waited_for_1_2_4_8_hours_with_one_letter_after_a_day(only, film, monkeypatch):
    monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: False); s, t, hours = _kitfilm(), NOW, []
    for _n in range(7):
        with pytest.raises(SF.Waits): KT.scenes(film.p, s, V, film.wd("w"), t)
        hours.append(int((KT.parse_iso(film.p["after"]) - t).total_seconds() // 3600)); t = KT.parse_iso(film.p["after"])
    assert hours == [1, 2, 4, 8, 8, 8, 8] and s["kit3d"] and s["drawer"] == _kitfilm()["drawer"] and "kit3d_back" not in film.p
    assert {key for _t, key in only} == {"kit_still|SC1"} and "24 hours" in only[0][0]

def test_a_run_that_brought_nothing_waits_and_asks_again(only, film):
    s = _kitfilm()
    with pytest.raises(SF.Waits, match="drawn"): KT.scenes(film.p, s, V, film.wd("r"), NOW)
    assert KT.done("SC1", NOW) is True      # the last machine: the film's own job looks
    with pytest.raises(SF.Waits, match="tried again in 1 h"): KT.scenes(film.p, s, V, film.wd("r"), NOW + dt.timedelta(minutes=30))
    with pytest.raises(SF.Waits, match="drawn"): KT.scenes(film.p, s, V, film.wd("r"), NOW + dt.timedelta(hours=2))
    assert len([x for x in film.sent if x[0] == "kit3d.yml"]) == 2

def test_a_shot_that_cannot_be_drawn_is_made_simpler_that_shot_only(only, film, monkeypatch):
    s = _kitfilm(); before = copy.deepcopy(s["kit3d"]["shots"]); segs = KT.pieces(s, V)
    rows, said = SF._rows, {"name": segs[1]["name"], "shots": [3], "why": "3 pictures are missing"}      # the row a machine leaves for a shot it could not draw
    monkeypatch.setattr(SF, "_rows", lambda p: {**rows(p), "kbad001": {"json": json.dumps(said)}})
    with pytest.raises(SF.Waits, match="drawn"): KT.scenes(film.p, s, V, film.wd("s"), NOW)
    after = s["kit3d"]["shots"]; assert "cam" not in after[2] and [x for i, x in enumerate(after) if i != 2] == [x for i, x in enumerate(before) if i != 2] and film.p["kit_simple"] == {"3": 1}
    now = [x["name"] for x in KT.pieces(s, V)]; assert now[0] == segs[0]["name"] and now[1] != segs[1]["name"]      # the pieces already drawn stand

def test_a_failed_piece_is_tried_shot_by_shot(monkeypatch, tmp_path):
    s = _kitfilm(); seg = KT.pieces(s, V)[0]; Q = KT.timed(s["kit3d"], KT.words_of(V), float(V["seconds"]))[0]; bad = int(round(Q[1]["a"] * KT.FPS))
    def run_draw(paper, words, out, a, b, **k):
        if a == bad: raise CG.NotDrawn("1 pictures are missing")
    monkeypatch.setattr(KT, "run_draw", run_draw); assert KT._probe(s, V, seg, str(tmp_path)) == [2]
    def never(*a, **k): raise CG.NotDrawn("no browser")
    monkeypatch.setattr(KT, "run_draw", never); assert KT._probe(s, V, seg, str(tmp_path)) == []      # all of them: the machine, not the shots

def test_one_piece_that_never_comes_has_its_shots_drawn_plain_once(only, film, monkeypatch):
    def never(*a, **k): raise CG.NotDrawn("no browser")
    monkeypatch.setattr(KT, "run_draw", never)      # the machine, not a shot: nothing can be named
    s = _kitfilm(); before = copy.deepcopy(s["kit3d"]["shots"]); segs = KT.pieces(s, V); film.broken = {(segs[1]["from"], segs[1]["to"])}; t = NOW
    for _n in range(12):
        with pytest.raises(SF.Waits): KT.scenes(film.p, s, V, film.wd("p"), t)
        if film.p.get("kit_bare"): break
        [KT.part("SC1", k, t) for k in range(KT.MACHINES)]; t += dt.timedelta(hours=9)
    assert film.p["kit_bare"] == 1 and film.p["kit_simple"] and set(film.p["kit_simple"].values()) == {3} and "cam" not in s["kit3d"]["shots"][int(min(film.p["kit_simple"])) - 1]
    assert s["kit3d"]["shots"][0] == before[0] and s["drawer"] == _kitfilm()["drawer"]

def test_machines_that_cannot_be_started_end_at_the_twelfth_time_on_the_old_road(setting, film, monkeypatch):
    setting("KIT_ONLY_ON", "FALSE"); sent = []; monkeypatch.setattr(NT, "send", lambda kind, text, **k: sent.append(text)); monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: False)
    s = _kitfilm(); wd = film.wd("q"); os.makedirs(wd, exist_ok=True)
    for n in range(1, 12):
        with pytest.raises(SF.Waits, match="did not start"): KT.scenes(film.p, s, V, wd, NOW)
    assert len(sent) == 1
    with pytest.raises(SF.Waits, match="painted from its next job"): KT.scenes(film.p, s, V, wd, NOW)
    assert s["kit3d"] is None
