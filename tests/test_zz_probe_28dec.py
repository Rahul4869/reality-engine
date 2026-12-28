import pytest
from tests.test_comicfilm import *      # noqa
from tests.test_comicfilm import _plan

@pytest.mark.parametrize("state", ["FALSE", "TRUE"])
def test_probe(monkeypatch, setting, state):
    setting("NO_DEAD_SECOND_ON", state)
    last = None
    for i in range(1000, 1420, 5):
        k = i / 1000
        with monkeypatch.context() as m:
            CF, p = _plan(m, k)
            try: CF._pays(p, "the script", 0.0, ""); got = str(p["flags"])
            except CF.Held as x: got = "held " + str(x)[-90:]
        if got != last: print("CUTS", state, k, got); last = got
