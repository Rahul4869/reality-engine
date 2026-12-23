"""FILM_AGENT (23 Dec 2026), the join of PART K and PART M: the agent's tools (whatifs/filmtools.py) through the real client and the real code of the machines (whatifs/freemotion.py, cloud_pictures.py,
cloud_motion.py). Only the rented machines and the models on them are stand-ins (tests/fake_modal). No key, no network, no money."""
import types
import pytest
from whatifs import core, filmtools as T, freemotion as FM, models as M
from tests.test_feltm_film import film                                     # noqa: F401 - fixture
from tests.test_feltm_takes import free                                    # noqa: F401 - fixture
from tests.test_freemotion import _starts, cloud                           # noqa: F401 - fixture


@pytest.fixture
def job(film, monkeypatch, tmp_path):
    cloud, _make = film; cloud.on(); looks = []; monkeypatch.setattr(core, "FORCED", {"FREE_MOTION_ON": "TRUE", "FREE_MOTION_PROOF": "x pass y"}); monkeypatch.setattr(FM, "FILMS", {})
    monkeypatch.setattr(M, "ask_watch", lambda *a, **k: looks.append(a[3][0]["frames"][0]) or {"seen": "a man", "yes": []}); wd = tmp_path / "film"; wd.mkdir()
    j = types.SimpleNamespace(wd=str(wd), script={}, topic="quicksand", ep="SHREAL", left_usd=4.0, cloud=cloud, looks=looks); yield j
    if FM.FILMS: FM.film(j).close()

def do(job, tool, **k): r = T.TOOLS[tool]["fn"](job, **k); job.left_usd -= r["usd"]; return r


def test_one_film_asks_its_machines_again_and_again_on_one_start_of_each(job):
    a = do(job, "pictures", orders=[{"name": "hold", "words": "A man held to the waist by wet sand."}, {"name": "up", "words": "The sky over the edge of a hole in the sand."}], seeds=2); assert a["ok"] and len(a["files"]) == 4 and a["usd"] > 0, a
    b = do(job, "pictures", orders=[{"name": "hold", "words": "A man held to the chest by wet sand."}], seeds=1); assert b["ok"] and b["usd"] < a["usd"] and set(b["files"]).isdisjoint(a["files"]), b
    hold = b["files"][0]; e = do(job, "edit", file=hold, words="The same man, his eyes shut.", seeds=1); assert e["ok"] and len(e["files"]) == 1, e
    c = do(job, "clips", orders=[{"name": "pull", "first": hold, "words": "From the very first frame the wet sand pulls him down.", "frames": 57}, {"name": "sky", "first": a["files"][-1], "words": "The sand slides in from above.", "frames": 57}], seeds=1); assert c["ok"] and len(c["files"]) == 2, c
    assert len(_starts(job.cloud)) == 3 and len(job.looks) == 2          # one start a machine, and one look a picture, though the machines' own code asks for it too
    end = FM.film(job).close(); assert end["ok"] and FM.film(job).usd() == pytest.approx(sum(r["usd"] for r in (a, b, e, c, end)), abs=1e-3)          # the asks' dollars and the last waits are the whole bill


def test_the_films_money_is_asked_before_a_machine(job):
    job.left_usd = 0.02; r = do(job, "pictures", orders=[{"name": "hold", "words": "A man in wet sand."}], seeds=1); assert not r["ok"] and "money" in r["note"] and r["usd"] == 0 and not _starts(job.cloud), r
