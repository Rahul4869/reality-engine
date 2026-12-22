"""FELT (23 Dec 2026): with FELT_FORM_ON at FALSE, as it ships, a whole form-D Short is written, priced, planned, drawn, cut and heard without one line of the new form."""
import types
from whatifs import felt as FELT
from tests.test_cuts_22dec import _film


def test_a_whole_short_of_today_never_reaches_the_new_form(monkeypatch, tmp_path, setting):
    def no(name):
        def f(*a, **k): raise AssertionError(f"felt.{name} was reached with FELT_FORM_ON at FALSE")
        return f
    for k, f in vars(FELT).items():
        if isinstance(f, types.FunctionType) and f.__module__ == FELT.__name__ and k != "on": monkeypatch.setattr(FELT, k, no(k))
    pl, m, got = _film(monkeypatch, tmp_path, setting, "SHFELTOFF"); assert "felt" not in pl and not [s for s in pl["shots"] if "felt" in s or "cam" in s] and got["m"]["clips"] and m["cuts"]
