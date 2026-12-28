import pytest
from tests.test_comicfilm import _plan      # noqa
from tests.test_filmroom_28dec import _walk

def test_room(setting, monkeypatch):
    r = _walk(setting, monkeypatch, 480.0, False, False)
    print("ROOM", {k: r[k] for k in ("paid","held","flags","skins","loud")})
    for l in r["log"][-6:]: print("ROOM", l[:220])

@pytest.mark.parametrize("state", ["FALSE", "TRUE"])
def test_probe(monkeypatch, setting, state):
    setting("NO_DEAD_SECOND_ON", state)
    last = None
    for i in range(1000, 1300, 5):
        k = i / 1000
        with monkeypatch.context() as m:
            CF, p = _plan(m, k)
            try: CF._pays(p, "the script", 0.0, ""); got = str(p["flags"])
            except CF.Held as x: got = "held " + str(x)[-90:]
        if got != last: print("CUTS", state, k, got); last = got
