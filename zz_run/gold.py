from tests.test_movers_1jan import *      # noqa
def test_print(film, monkeypatch, setting, tmp_path): print("GOLD", machine_alone(film, monkeypatch, setting, tmp_path))
