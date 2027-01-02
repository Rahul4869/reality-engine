"""P77, 2 January 2027: a trial of the 3D road with a real film of the desk's, COMIC_ON FALSE. A film of the desk's that brings its 3D paper is drawn by the kit or waits, never painted; a trial is made and kept, sent nowhere, buys no cover and
counts nowhere; the writer is asked once beside it, with a stop of its own. No key, no network, no browser; the story here is invented."""
import copy, json, os, subprocess, types

import pytest

from whatifs import comicfilm as CF, comicwrite as CW, core, kit3d as KT, paintfilm as PF, setfilm as SF, stagejob as SJ
from tests.test_comicfilm import NOW, made_steps, road, row      # noqa: F401 - fixtures
from tests.test_deskparts_27dec import lay, lines, spoken, voices      # noqa: F401
from tests.test_deskvoices_27dec import desk, paper as desk_paper      # noqa: F401
from tests.test_kit3d_2jan import PAPER, V, _dump, _kitfilm, _script, film, kit      # noqa: F401
from tests.test_stagejob import world      # noqa: F401

DESK = {"id": "SC1", "desk": "kettle"}


# ------------------------------------------------------------------ never given back to the painters
@pytest.mark.parametrize("how", ["top", "paper"])
def test_a_desk_paper_is_checked_and_the_cell_is_asked_wherever_it_lies(kit, setting, how):
    s = dict(_script(None), kit3d=copy.deepcopy(PAPER)) if how == "top" else dict(_script(None), paper={"kit3d": copy.deepcopy(PAPER)})
    wrong = copy.deepcopy(s); (wrong if how == "top" else wrong["paper"])["kit3d"]["shots"][1]["from"] = "She sings"
    with pytest.raises(SF.Waits, match="never painted.*shot 2") as x: KT.take(dict(DESK), wrong, V, "x")
    assert "sings" not in str(x.value)      # a fault quotes the story's words, and the log is public
    setting("KIT3D_ON", "FALSE")
    with pytest.raises(SF.Waits, match="never painted"): KT.take(dict(DESK), s, V, "x")
    setting("KIT3D_ON", "TRUE"); p = dict(DESK); assert KT.take(p, s, V, "x") is True and s["kit3d"] == PAPER and s["drawer"] == "kit3d" and "kit3d_back" not in p


def test_its_pictures_that_do_not_come_hold_it_and_nothing_is_painted(film):
    film.p.update(desk="kettle", kit_draws=KT.STARTS); s = _kitfilm(); wd = film.wd("t"); os.makedirs(wd, exist_ok=True)
    film.p["kit_ever"] = KT.EVER
    with pytest.raises(SF.Waits, match="never painted"): KT.scenes(film.p, s, V, wd, NOW)
    assert s["kit3d"] and s["drawer"] == "kit3d" and "kit3d_back" not in film.p


# ------------------------------------------------------------------ the writer beside it
def _purse(monkeypatch, spent=0.0): monkeypatch.setattr(PF, "_purse", lambda p, after="": types.SimpleNamespace(ep="SC1", spent=lambda e: spent, keep=0.0, stop=1000.0, usual=0.0, top=0.0))

def test_the_writer_is_asked_once_and_the_film_keeps_the_desks_paper(kit, world, monkeypatch, tmp_path, capsys):
    _purse(monkeypatch); p = world.p; p.update(desk="kettle", trial=1); asked = []; wrong = copy.deepcopy(PAPER); wrong["shots"][2]["from"] = "She sings"
    def ask(role, prompt, **k): asked.append(k.get("step")); return json.dumps(wrong)
    s = lambda: dict(_script(None), kit3d=copy.deepcopy(PAPER), ask_writer=True); a = s(); assert KT.take(p, a, V, str(tmp_path), ask=ask) and a["kit3d"] == PAPER and asked == ["kit_paper"] and p["kit_asked"]
    said = capsys.readouterr().out; assert "7 shots, 1 faults" in said and "shot 3" in said and "sings" not in said
    assert KT.take(p, s(), V, str(tmp_path), ask=ask) and len(asked) == 1


def test_its_own_stop_holds_the_ask_and_never_the_film(kit, world, monkeypatch, tmp_path):
    _purse(monkeypatch); monkeypatch.setattr(CW, "most", lambda *a, **k: KT.TRIAL_ASK_INR + 1); world.p.update(desk="kettle", trial=1); s = dict(_script(None), kit3d=copy.deepcopy(PAPER), ask_writer=True)
    assert KT.take(world.p, s, V, str(tmp_path), ask=lambda *a, **k: pytest.fail("asked over its stop")) and s["drawer"] == "kit3d"


def test_a_film_that_is_no_trial_asks_nobody(kit, world, tmp_path):
    world.p["desk"] = "kettle"; assert KT.take(world.p, dict(_script(None), kit3d=copy.deepcopy(PAPER), ask_writer=True), V, str(tmp_path), ask=lambda *a, **k: pytest.fail("asked"))


# ------------------------------------------------------------------ the whole way, started by hand while COMIC_ON is FALSE
@pytest.fixture
def trial(spoken, setting, monkeypatch):
    setting("KIT3D_ON", "TRUE"); setting("COMIC_ON", "FALSE"); monkeypatch.setattr(KT, "check", lambda *a: []); spoken.kit = []
    def scenes(p, sc, v, wd, now=None):
        spoken.kit.append(sc); out = os.path.join(wd, "silent.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=640x360:r=25", "-t", f"{v['seconds']:.3f}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", out], check=True); return out
    monkeypatch.setattr(KT, "scenes", scenes); monkeypatch.setattr(PF, "prepare", lambda *a, **k: pytest.fail("painted")); return spoken


def test_a_trial_is_made_and_kept_sent_nowhere_and_counted_nowhere(trial):
    lay(rows=None, cover_order=None, kit3d=PAPER); desk_paper()["trial"] = 1; CF._keep(dict(desk_paper(), trial=1)); n = voices(trial); was = CF.begun(NOW); r = SF.run(NOW, by_hand=True); print(r)
    assert trial.kit and not trial.stage and voices(trial) == n and not trial.writer.log, "no shot is written for a paper that brings its own, and no voice is bought again"
    sc = trial.kit[0]; assert sc["rows_by_code"] and len(sc["rows"]) == len(lines()) and sc["kit3d"]["shots"] == PAPER["shots"] and sc["drawer"] == "kit3d"
    assert not trial.up and not trial.covers and CF.begun(NOW) == was == 0 and CF.unsent(NOW) is None


def test_the_last_machine_starts_its_own_job_again_by_hand(world, setting):
    world.p["desk"] = "kettle"; setting("LONG_ALONE", "comic kettle"); setting("COMIC_ON", "FALSE"); world.sent.clear(); SJ._go_on(world.p); assert world.sent == [("special.yml", {"kind": "set", "rehearse": "true"})]
    setting("LONG_ALONE", ""); world.sent.clear(); SJ._go_on(world.p); assert world.sent == [("special.yml", {"kind": "set"})]      # the cell names it no more: as before
    setting("LONG_ALONE", "comic kettle"); setting("COMIC_ON", "TRUE"); world.sent.clear(); SJ._go_on(world.p); assert world.sent == [("special.yml", {"kind": "set"})]
