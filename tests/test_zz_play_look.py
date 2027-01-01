"""The 60-day play of January and February, its figures told with and without the second poses; asserts nothing (a look, never merged)."""
import json, pytest
from whatifs import core
from tests.test_ahead_60days_1jan import *      # noqa: F401,F403
from tests import test_ahead_60days_1jan as T60

@pytest.mark.parametrize("poses, bill", [("8", 0), ("0", 0), ("8", 35)])
def test_look(monkeypatch, setting, poses, bill):
    setting("SECOND_POSES_FILM", poses)
    monkeypatch.setattr(T60, "LOOKS", T60.LOOKS + bill)
    p = T60.Play(monkeypatch, setting, lost=("P06",), february=515.0 + bill).run()
    from whatifs import governor as G
    print("TOLD", poses, bill, T60.LOOKS, json.dumps(p.told(), default=str), "price", G.long_price())
