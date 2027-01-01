"""The program that draws our own movement must be in this repository (1 Jan 2027): with a stand-in that reads a folder of one computer, every scene falls back to a slow camera over a still painting, and only a log line says so."""
import io, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_while_our_own_movement_ships_its_engine_is_here_and_no_stand_in():
    from whatifs import core
    with io.open(os.path.join(ROOT, "whatifs", "wholemove.py"), encoding="utf-8") as f: text = f.read()
    assert core.DEFAULTS["MOVERS"][0] == "own" and not ("STAND-IN" in text or "OWN_ENGINE" in text), "the engine of our own movement is not home"      # this file is on conftest.OWN_MOVE_FILES: it reads what ships
