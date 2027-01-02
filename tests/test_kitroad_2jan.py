"""THE COLD READING OF THE 3D ROAD (2 Jan 2027): what of it was true, each with the case that showed it. No key, no network, no browser."""
import copy, datetime as dt, json, os
import pytest
from tests.test_kit3d_2jan import PAPER, V, _kitfilm, film, world      # noqa: F401 (the film of the kit in the making)
from tests.test_kitgaps_2jan import drawn, misfit      # noqa: F401
from tests.test_stagejob import NOW
from whatifs import comicfilm as CF, comicstage as CG, kit3d as KT, machine_time as MT, setfilm as SF, stagejob as SJ


def test_a_no_that_names_a_second_mends_that_shot_of_a_3d_film_and_does_not_hold_it():
    ev = {"mend": [{"second": 41, "why": "the boat is gone"}]}; p = {"id": "SC1", "again": 1, "anew": True}
    assert CF._more(p, ev) is False, "a painted film knows no seconds: as ever"
    assert CF._more(dict(p, kit3d_drawn=True), ev) and not CF._more(dict(p, kit3d_drawn=True, again=CF.AGAINS), ev) and not CF._more(dict(p, kit3d_drawn=True, kit3d_back="x"), ev)

def test_only_the_named_second_is_mended_and_not_the_whole_film(drawn, monkeypatch):
    got = []; monkeypatch.setattr(CF, "mend", lambda p, script, ev, wd: got.append(ev["mend"]) or 0.0)
    from whatifs import publicdoor as DOOR; monkeypatch.setattr(DOOR, "verdict", lambda *a: ("void", {})); drawn.p["kit3d_drawn"] = True
    assert CF._again(drawn.p, _kitfilm(), drawn.job, {"mend": [{"second": 41, "why": "the boat is gone"}]}) is True and got == [[{"second": 41, "why": "the boat is gone"}]] and not drawn.p.get("anew")

def test_a_job_killed_right_after_the_new_shots_are_kept_never_takes_the_old_film(drawn, monkeypatch):
    seen = []; was = SF._store
    def store(p, what, wd, names, note=None): was(p, what, wd, names, note); seen.append((what, p.get("filmed"))); raise KeyboardInterrupt
    monkeypatch.setattr(SF, "_store", store)
    with pytest.raises(KeyboardInterrupt): KT.mend(drawn.p, _kitfilm(), {"mend": [{"second": 36.0, "why": "dark"}]}, drawn.job)
    assert seen == [("script", -1)]

def test_new_shots_that_could_not_be_kept_are_not_waited_for(drawn, monkeypatch):
    """The store failed: the log said the film stands, and the job went on with the new shots while the machines read the old ones."""
    def store(*a, **k): raise OSError("the store is away")
    monkeypatch.setattr(SF, "_store", store); s = _kitfilm(); KT.mend(drawn.p, s, {"mend": [{"second": 36.0, "why": "dark"}]}, drawn.job)
    assert s["kit3d"] == PAPER and "kit3d_was" not in s and json.load(open(os.path.join(drawn.job, "script.json"), encoding="utf-8"))["kit3d"] == PAPER

def _kept_film(drawn):
    for n in ("film.mp4", "comic.json"): open(os.path.join(drawn.job, n), "w").write("{}")
    SF._store(drawn.p, "film", drawn.job, ["film.mp4", "comic.json"], {"missed": [], "of": CF._of(drawn.p)})

def test_a_mend_that_cannot_be_drawn_gives_the_kept_film_back_as_this_rounds_own(drawn):
    """One of two mended pieces had come home and lay in the place of the old one: the old film was no longer whole and no start was left: it was painted."""
    _kept_film(drawn); s = _kitfilm(); s["kit3d_was"] = copy.deepcopy(PAPER); s["kit3d"] = dict(copy.deepcopy(PAPER), shots=[*PAPER["shots"][:6], drawn.new]); drawn.p.update(rounds=1, kit_ever=KT.EVER, filmed=-1)
    drawn.kept["kscene000"] = ({}, {"file": "another.mp4"})
    with pytest.raises(SF.Waits, match="as it was"): KT.scenes(drawn.p, s, V, drawn.job, NOW + dt.timedelta(hours=9))
    assert s["kit3d"] == PAPER and "kit3d_was" not in s and drawn.p["filmed"] == 1 and drawn.kept["film"][1]["of"] == CF._of(drawn.p) == "1.0" and not drawn.p.get("kit3d_back")

def test_no_machine_time_for_a_mend_does_not_cost_the_film_its_3d_pictures(drawn, monkeypatch):
    _kept_film(drawn); monkeypatch.setattr(MT, "repo_public", lambda: False); monkeypatch.setattr(MT, "reading", lambda now: {"fresh": True, "used": 1, "limit": 9, "left": 10.0, "reserve": 8.0}); s = _kitfilm()
    with pytest.raises(SF.Waits, match="as it was"): misfit(drawn.p, s, drawn.job)
    kept = json.loads(drawn.kept["script"][0]["script.json"]); assert kept["kit3d"] == PAPER and "kit3d_was" not in kept and not drawn.p.get("kit3d_back") and drawn.sent == []

def test_black_pictures_between_bright_ones_are_found(tmp_path):
    from PIL import Image
    for n in range(40): Image.new("RGB", (64, 36), (200, 190, 180) if n % 10 == 0 else (0, 0, 0)).save(tmp_path / f"f{n:05d}.jpg")
    assert KT._black(str(tmp_path), 0, 40) == 36

def test_all_wrong_pieces_are_named_at_once(film, monkeypatch):
    """Three of them used up the three starts one after the other, and the film was painted."""
    wd = film.wd("j"); os.makedirs(wd)
    with pytest.raises(SF.Waits): KT.scenes(film.p, _kitfilm(), V, wd, NOW)
    [KT.part("SC1", k, NOW) for k in range(KT.MACHINES)]; monkeypatch.setattr(SJ, "_shape", lambda x: (*KT.SIZE, 7)); rows = []; monkeypatch.setattr(SF.SPL, "_row", lambda tab, key, **k: rows.append(key))
    with pytest.raises(SF.Waits, match="3 pieces came home wrong"): KT.scenes(film.p, _kitfilm(), V, wd, NOW)
    assert rows == ["SC1|kscene000", "SC1|kscene001", "SC1|kscene002"]
