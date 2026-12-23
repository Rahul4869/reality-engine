"""FELTK, THE JOIN (23 Dec 2026): a film's orders through the three parts as they are - this part's orders (takes), part M's client, machines' code and meter (freemotion, cloud_pictures, cloud_motion), part P's
code pick at home and inside the clip machine (takepick). Only the cloud itself and the open models are stand-ins (tests/fake_modal). No key, no network, no money."""
import os
import cv2, pytest
from whatifs import core, freemotion as FM, takepick as TP, takes as TK
from tests.test_feltk_takes import _own, _plan, _the_form, wd      # noqa: F401 (the form's cells, the film's folder)
from tests.test_freemotion import _rows, _starts, cloud      # noqa: F401 - fixture


@pytest.fixture
def real(cloud, monkeypatch, tmp_path, setting):
    """The machines on (their switch, a passed proof, the keys, the stand-in client), small pictures, the real take pick laid beside the clip machine's code."""
    for n, v in (("SCENE", (288, 512)), ("EDIT", (232, 416)), ("CLIP", (480, 832))): monkeypatch.setattr(TK, n, v)
    monkeypatch.setattr(FM, "WORK", str(tmp_path / "work")); monkeypatch.setenv("FREE_MOTION_MING", str(tmp_path)); assert FM.SIFT.endswith(os.path.join("whatifs", "takepick.py")) and os.path.isfile(FM.SIFT)
    for c in ("FELT_FREE_PICTURES_ON", "FELT_TRIES_ON"): setting(c, "TRUE")
    cloud.on(); env = FM._env; monkeypatch.setattr(FM, "_env", lambda: dict(env(), FREE_MOTION_MING=str(tmp_path))); return cloud


def _through(sc, pl, wd): _own(pl, wd); st = TK.begin(sc, pl, "SHJ", wd, os.path.join(wd, "sheet.png")); TK.changes(st, sc, pl, "SHJ", wd); TK.clips(st, sc, pl, "SHJ", wd); return st


def test_a_films_pictures_changes_and_clips_come_home_through_the_three_parts(real, wd):
    sc, pl = _plan(); st = _through(sc, pl, wd); assert st["why"] == "" and len(st["raw"]) == 8 and all(r["ok"] for r in st["table"]), TK.says(st)
    assert [x["name"] for x in _starts(real)] == ["scenes_it", "edits_it", "edits_it", "takes_it"]                                              # four starts a film, every machine ends itself
    rows = _rows(); assert [(r["ep"], r["state"]) for r in rows] == [("SHJ", "closed")] * 4 and sum(float(r["usd"]) for r in rows) == pytest.approx(TK.used("SHJ")) and TK.used("SHJ") < core.S("FELT_FILM_USD", float)
    n = {w: len([r for r in st["table"] if r["what"] == w]) for w in ("scene", "edit", "last", "clip")}; assert n == {"scene": 12 * 3 + 18, "edit": 12, "last": 4, "clip": 16}, n      # more tries of the turn's picture than one job may hold
    for s in TK._shots(pl, ("chain",)): assert TK.joins(st["raw"][str(s["after"])], st["raw"][str(s["i"])]), s["i"]                              # what goes on goes on from the take that is shown before it


def test_with_a_picture_for_every_state_no_clip_waits_for_another_and_it_all_fits_in_the_films_money(real, wd, setting):
    setting("FELT_STATES_ON", "TRUE"); sc, pl = _plan(); st = _through(sc, pl, wd); assert st["why"] == "" and len(st["raw"]) == 8 and [s["src"] for s in pl["shots"]] == ["picture"] * 8 + ["loop"] and st["back"] == [1], TK.says(st)
    assert len([r for r in st["table"] if r["what"] == "state"]) == 8 and len(_starts(real)) == 4 and TK.used("SHJ") < core.S("FELT_FILM_USD", float) and sum(float(r["usd_most"]) for r in _rows()) < core.S("FELT_FILM_USD", float), [(r["run"], r["usd_most"]) for r in _rows()]


def test_a_dead_take_is_thrown_out_inside_the_machine_and_made_again_there(real, wd):
    sc, pl = _plan(); s = pl["shots"][1]; assert s["src"] == "picture" and TK._child(pl, s); s["moves"] = ["ONCEDEAD the water closes over him"]; st = _through(sc, pl, wd)
    mine = [r for r in st["table"] if r["shot"] == 2 and r["what"] == "clip"]; assert len(st["raw"]) == 8 and mine and all(TP.code(os.path.join(wd, "takes", r["file"]), TK._kind(s))["ok"] for r in mine if r["used"]), mine
    assert TK.joins(st["raw"]["1"], st["raw"]["2"]) and len(_starts(real)) == 4


def test_without_a_passed_proof_or_with_the_months_stop_reached_no_machine_starts(real, wd, setting):
    sc, pl = _plan(); setting("FREE_MOTION_PROOF", "2026-12-23T10:00:00Z fail USD 0.60"); st = _through(sc, pl, wd); assert _starts(real) == [] and st["raw"] == {} and "no passed proof" in st["why"]
    setting("FREE_MOTION_PROOF", "2026-12-23T10:00:00Z pass USD 0.60"); core.store().append(FM.TAB, [{"run": "SHOLD", "month": FM.month(), "ep": "SHOLD", "state": "closed", "usd_most": 24.5, "usd": 24.5}])
    os.remove(os.path.join(wd, TK.FILE)); st = _through(sc, pl, wd); assert _starts(real) == [] and "the month's stop" in st["why"]


def test_lake_ice_is_made_whole_by_the_real_run_and_the_three_parts(real, wd, monkeypatch, tmp_path, setting):
    """THE CHAIN: shorts2.run writes, checks, voices, plans, draws, moves, looks, cuts, renders and judges one ordeal; its pictures and clips come from part M's machines, sifted by part P's code. Nothing is bought."""
    from tests import test_feltk_film as FILM
    from whatifs import looks as LK
    bought = []; clip = LK.clip; monkeypatch.setattr(LK, "clip", lambda *a, **k: (bought.append(a[2]), clip(*a, **k))[1])
    FILM._cells(setting, monkeypatch)
    for c in ("FELT_EYE_ON", "FELT_REFUSE_ON", "FELT_FREE_PICTURES_ON", "FELT_TRIES_ON", "FELT_STATES_ON"): setting(c, "TRUE")
    pl, m, got, folder, row = FILM._run(monkeypatch, tmp_path, setting, "SHJOIN"); print("MEASURED", m); print("ROW", {k: str(row.get(k))[:300] for k in ("title", "status", "made", "why", "steps")})
    assert bought == [] and got["m"]["free"] == 8 and got["m"]["clips"] == 0 and got["m"]["pictures"] == 0, got["m"]
    assert os.path.exists(os.path.join(folder, "bed_body.wav"))      # his heart is under the film (ordeal.body through felt.score, in the real make)
    assert pl["felt"]["ordeal"] == "cold" and 26 <= m["length_s"] <= 34 and row["made"] and row["status"].startswith("FILE_HELD (") and "take_look" in row["status"], (m["length_s"], row["status"])
    assert {x["name"] for x in _starts(real)} == {"scenes_it", "edits_it", "takes_it"} and TK.used("SHJOIN") < core.S("FELT_FILM_USD", float)
