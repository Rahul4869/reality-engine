"""THE GAPS OF THE 3D ROAD (2 Jan 2027, the owner's 2033 and 2034: no gap, not the smallest). No key, no network, no browser."""
import copy, datetime as dt, inspect, json, os, re
import pytest
from tests.test_kit3d_2jan import PAPER, V, _kitfilm, film, world      # noqa: F401 (the film of the kit in the making)
from tests.test_stagejob import NOW, _dump
from whatifs import comicfilm as CF, kit3d as KT, paintplan as PP, score as SCORE, scenecut as SC, setfilm as SF, viewer as VW, worse as WS


@pytest.fixture
def drawn(film, monkeypatch, tmp_path):
    """The same film drawn, sounded and kept; what is asked anew gives shot 7 another camera."""
    import pathlib
    new = dict(PAPER["shots"][6], cam={"move": "push", "size": "face"}); film.asked = []; film.sounded = []
    monkeypatch.setattr(KT, "_ask_mend", lambda p, script, v, paper, bad, ask: film.asked.append(list(bad)) or dict(copy.deepcopy(paper), shots=[*copy.deepcopy(paper["shots"][:6]), new]))
    monkeypatch.setattr(KT, "check", lambda *a: []); monkeypatch.setattr(KT, "now_utc", lambda: NOW)      # the film's day, not today's
    for n in ("_pays", "_sent", "_back_in", "_keep"): monkeypatch.setattr(CF, n, lambda *a, **k: None)
    monkeypatch.setattr(CF, "_redraw_room", lambda *a: True); monkeypatch.setattr(PP, "fits_on", lambda: True); monkeypatch.setattr(VW, "rounds", lambda: 1); monkeypatch.setattr(VW, "on", lambda: True)
    def sound(p, script, v, wd, under):
        film.sounded.append(open(os.path.join(wd, "silent.mp4")).read()); open(os.path.join(wd, "film.mp4"), "w").write("film"); return {"path": os.path.join(wd, "film.mp4"), "missed": [], "sounds": []}
    monkeypatch.setattr(CF, "sound", sound); monkeypatch.setattr(CF, "record", lambda p, script, v, made: {"missed": []})
    wd = film.wd("job1"); os.makedirs(wd); _dump(pathlib.Path(wd), "voice.json", V); film.p.update(rounds=0, filmed=0, title="A film")
    with pytest.raises(SF.Waits): KT.scenes(film.p, _kitfilm(), V, wd, NOW)
    [KT.part("SC1", k, NOW) for k in range(KT.MACHINES)]; KT.scenes(film.p, _kitfilm(), V, wd, NOW); film.sent.clear(); film.drawn.clear(); film.job = wd; film.new = new; return film

def misfit(p, script, wd): script["misfits"] = [{"scene": 5, "why": "is calm should be running"}]; return CF._fits_redraw(p, script, {}, V, wd, {"old": True})
def viewer(p, script, wd):
    says = [{"mend": [{"rows": [5], "why": "dark"}]}, {}, {}]; return CF._viewer(p, script, V, wd, measure=lambda *a, **k: says.pop(0))


@pytest.mark.parametrize("road", [misfit, viewer])
def test_l1_a_mended_3d_film_waits_for_its_new_shots_and_is_made_of_them(drawn, road):
    """Until 2 Jan 2027 both roads swallowed the wait for the drawing machines: the film went on with the old shots while the new ones were drawn for nobody."""
    s = _kitfilm()
    with pytest.raises(SF.Waits, match="3D"): road(drawn.p, s, drawn.job)
    assert len(drawn.asked) == 1 and drawn.sent == [("kit3d.yml", {"film": "SC1"})] and drawn.sounded == []
    assert drawn.p["filmed"] == -1, "the film in the store shows the old shots: the next job may not take it as it is"
    kept = json.loads(drawn.kept["script"][0]["script.json"]); assert kept["kit3d"]["shots"][6] == drawn.new and kept["kit3d_was"] == PAPER
    [KT.part("SC1", k, NOW) for k in range(KT.MACHINES)]; assert drawn.drawn == [(1050, 1260)], "only its piece"
    wd = drawn.wd("job2"); os.makedirs(wd); assert open(KT.scenes(drawn.p, kept, V, wd, NOW)).read() == "0 465\n465 1050\n1050 1260\n"
    assert "kit3d_was" not in kept and "kit3d_was" not in json.loads(drawn.kept["script"][0]["script.json"]) and drawn.p["kit3d_drawn"] is True

def test_l1_the_viewers_round_is_not_had_twice_when_the_next_job_comes_back(drawn):
    s = _kitfilm()
    with pytest.raises(SF.Waits): viewer(drawn.p, s, drawn.job)
    assert drawn.p["viewer_rounds"] == 1; looks = []
    assert CF._viewer(drawn.p, s, V, drawn.job, measure=lambda *a, **k: looks.append(1) or {"mend": [{"rows": [5], "why": "dark"}]}) is None and looks == [1] and len(drawn.asked) == 1

@pytest.mark.parametrize("road", [misfit, viewer])
def test_l1_shots_that_cannot_be_drawn_give_the_film_back_as_it_was_never_a_painted_one(drawn, road):
    s, t = _kitfilm(), NOW
    with pytest.raises(SF.Waits): road(drawn.p, s, drawn.job)
    drawn.broken = {(1050, 1260)}; told = []; os.makedirs(drawn.wd("x"))
    for _n in range(5):
        t += dt.timedelta(hours=3); [KT.part("SC1", k, t) for k in range(KT.MACHINES)]; s = json.loads(drawn.kept["script"][0]["script.json"])
        if "kit3d_was" not in s: break
        with pytest.raises(SF.Waits): KT.scenes(drawn.p, s, V, drawn.wd("x"), t)
    assert s["kit3d"] == PAPER and s["drawer"] == "kit3d" and "kit3d_was" not in s and drawn.p["filmed"] == 0 and not drawn.p.get("kit3d_back"), told

def test_the_kits_checker_never_refuses_a_paper_for_what_the_pipeline_wrote_into_it():
    """Found on 2 January 2027: a film with a living end carries tail_to; the real checker named it as a fault, so no shot of such a film was ever mended."""
    words = KT.words_of(V); said = KT.check(dict(PAPER, tail_to=47.0, find={"at": 3.0}), words, V["seconds"]); assert len(said) == len(KT.check(PAPER, words, V["seconds"])) and not [x for x in said if "is not a key" in x], said

def test_l3_a_line_nobody_hears_lowers_the_music_and_touches_no_shot(drawn):
    s = _kitfilm(); was = copy.deepcopy(s)
    assert CF.mend(drawn.p, s, {"mend": [{"line": 3}]}, drawn.job) == 3.0 and s == was and drawn.asked == [] and drawn.sent == []
    assert CF.mend(drawn.p, s, {"mend": [{"line": 3}, {"down_db": 5}]}, drawn.job) == 5.0
    CF.mend(drawn.p, s, {"mend": [{"second": 36.0, "line": 5, "why": "nobody knows who runs"}]}, drawn.job); assert len(drawn.asked) == 1, "a fault with its second is a fault of the picture"


def test_l7_a_short_of_a_3d_film_gets_its_cover_and_hook_chosen_too():
    src = inspect.getsource(SC._run); at = src.index("_clothes(lid, st, p"); line = src[src.rindex("\n", 0, at):at]; assert "_painted(script)" in line and "KT.is_kit(script)" in line, line

def test_y7_no_comedy_music_under_a_3d_film_either(setting):
    s = dict(_kitfilm(), paper={"palette": "candy"}); assert SCORE.grown(s) is True and SCORE.grown(dict(s, kit3d=None, drawer="stage")) is False
    setting("PLAY_MUSIC_ON", "TRUE"); assert SCORE.grown(s) is False


# ------------------------------------------------------------------ Y1: a film given back is said to a person
@pytest.fixture
def told(monkeypatch):
    from whatifs import notify as NT
    class T: sent, films = [], []
    T.sent, T.films = [], []; monkeypatch.setattr(NT, "send", lambda kind, text, **k: T.sent.append((kind, text, k))); monkeypatch.setattr(CF, "papers", lambda: [({"ts": d.get("begun")}, d) for d in T.films]); monkeypatch.setattr(KT, "now_utc", lambda: NOW); return T

def paper(n, **k): return {"id": f"SC{n}", "begun": (NOW - dt.timedelta(days=9 - n)).strftime("%Y-%m-%dT%H:%M:%SZ"), **k}

def test_y1_one_film_given_back_is_one_quiet_card_and_two_in_a_row_a_loud_one(told):
    p = dict(paper(5), title="The door"); told.films = [paper(3, kit3d_drawn=True), paper(4, kit3d_drawn=True), p]
    KT.back(p, _kitfilm(), "its paper has faults"); kind, text, k = told.sent[0]
    assert "The door" in text and "its paper has faults" in text and k["tier"] == "week" and not k["urgent"] and p["worse_notes"]["kit_back"]
    q = dict(paper(6), title="The ice"); told.films.append(q); KT.back(q, _kitfilm(), "the machines brought nothing"); kind2, text2, k2 = told.sent[1]
    assert kind2 == kind and "2 films in a row" in text2 and k2["urgent"] and k2["tier"] == "now" and k2["dedupe_key"] != k["dedupe_key"]
    r = paper(7); told.films.append(r); KT.back(r, _kitfilm(), "again"); assert told.sent[2][2]["dedupe_key"] == k2["dedupe_key"], "one loud card a week, never one a film"

def test_y1_the_card_is_of_a_kind_the_pipeline_knows_and_never_stops_a_film(told, monkeypatch):
    from whatifs import notify as NT
    p = paper(5); KT.back(p, _kitfilm(), "x"); assert told.sent[0][0] in NT.NAMES
    monkeypatch.setattr(CF, "papers", lambda: (_ for _ in ()).throw(RuntimeError("the sheet does not answer"))); s = _kitfilm(); KT.back(p, s, "x"); assert s["kit3d"] is None and s["drawer"] != "kit3d"

def test_y1_the_weekly_mail_says_how_many_films_were_drawn_in_3d(told):
    told.films = [paper(1, kit3d_drawn=True), paper(5, kit3d_drawn=True), paper(6, kit3d_back="no"), paper(7)]
    assert KT.week_line(NOW) == ["Films in 3D this week: 1 drawn, 1 painted instead."] and KT.week_line(NOW)[0] in WS.week_lines(NOW); told.films = [paper(7)]; assert KT.week_line(NOW) == []
