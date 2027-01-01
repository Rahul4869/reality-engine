"""The program that draws our own movement must be in this repository (1 Jan 2027): with a stand-in that reads a folder of one computer, every scene falls back to a slow camera over a still painting, and only a log line says so."""
import io, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_while_our_own_movement_ships_its_engine_is_here_and_no_stand_in():
    from whatifs import core
    with io.open(os.path.join(ROOT, "whatifs", "wholemove.py"), encoding="utf-8") as f: text = f.read()
    assert core.DEFAULTS["MOVERS"][0] == "own" and not ("STAND-IN" in text or "OWN_ENGINE" in text), "the engine of our own movement is not home"      # this file is on conftest.OWN_MOVE_FILES: it reads what ships


def test_both_models_of_the_engine_are_fetched_by_name_and_sum():
    """1 Jan 2027: the list held the sharpener alone; without the depth model every scene is drawn flat and only a printed line says so."""
    from whatifs import ownmove as OM
    assert any(w["as"].endswith(".pth") for w in OM.WEIGHTS) and any(w["as"].endswith(".onnx") for w in OM.WEIGHTS), "a model of the engine is not on the list"
    assert all(len(w["sha256"]) == 64 and w["from"].startswith("https://") and "/main/" not in w["from"] for w in OM.WEIGHTS)      # a pinned file, never whatever stands there today
    with io.open(os.path.join(ROOT, ".github", "workflows", "ownmove.yml"), encoding="utf-8") as f: assert "own-weights-v2" not in f.read(), "the kept files of before would be taken without the new model"
