"""THE FILM MACHINE SAYS HOW MUCH MEMORY IT HELD (1 Jan 2027): without it nobody knows whether it may ask for less. No key, no network, no machine."""
import sys, types

from tests.test_free_takes import _clip, free      # noqa: F401 - free is a fixture
from tests.test_freemotion import cloud      # noqa: F401 - fixture
from whatifs import cloud_motion as CM, freemotion as FM


def test_the_most_of_the_machine_and_of_its_card(monkeypatch):
    res = types.SimpleNamespace(RUSAGE_SELF=0, getrusage=lambda who: types.SimpleNamespace(ru_maxrss=23 * 2 ** 20)); torch = types.SimpleNamespace(cuda=types.SimpleNamespace(max_memory_reserved=lambda: 71.26 * 2 ** 30))
    monkeypatch.setitem(sys.modules, "resource", res); monkeypatch.setitem(sys.modules, "torch", torch); assert CM.most_mem() == {"mem": {"ram": 23.0, "card": 71.3}}
    monkeypatch.setitem(sys.modules, "torch", None); assert CM.most_mem() == {"mem": {"ram": 23.0}}; monkeypatch.setitem(sys.modules, "resource", None); assert CM.most_mem() == {}


def test_a_films_order_says_it_in_its_one_line(free, tmp_path, capsys):      # noqa: F811
    free.on(meter=1.0); got = FM.takes("clip", [_clip(tmp_path, k, k, tries=1, looked=True) for k in "ab"], "SHMEM", film=4.0); line = next(l for l in capsys.readouterr().out.splitlines() if "came home in" in l)
    assert set(got) == {"a", "b"} and ("GiB of its memory" in line) is (sys.platform != "win32"), line      # the resource counter is Linux's, as the machine is
