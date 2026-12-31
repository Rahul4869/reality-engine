"""JOB K58 (31 Dec 2026): a clip that is paid is never forgotten and bought once more after an asking that broke off. No key, no network."""
import json

import pytest

from tests.test_k35_faults import _fails, _paper, _step
from whatifs import comicfilm as CF, paintalive as PA, setfilm as SF

HOME = {"pics": {}, "views": {"v1": {"pic": "fields/alive_v1.mp4"}}, "great": 2, "bought": {"v2": "fields/great_v2.mp4"}, "sold": {"v2": ["a scene"]}}


def _broken(monkeypatch, tmp_path, error, store=HOME, then=None):
    """The first asking buys, keeps what came in the archive and then breaks off; every later one is noted."""
    _step(monkeypatch, tmp_path, {}, lambda *a: None); rows, had_ = {}, []
    def order(p, script, wd, take=None, ask=None, had=None, **k):
        had_.append(had)
        if len(had_) == 1: rows["alive"] = {"json": json.dumps({"alive": store})}; raise error
        return dict(then or {"pics": {}, "views": {}})
    monkeypatch.setattr(PA, "order", order); monkeypatch.setattr(SF, "_rows", lambda p: rows); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None); monkeypatch.setattr(PA, "share", lambda *a: .5)
    return had_


@pytest.mark.parametrize("error", [RuntimeError("the line broke"), CF.Waits("the machine is asked later")])
def test_the_second_asking_of_the_same_day_knows_what_is_paid(tmp_path, monkeypatch, error):
    had = _broken(monkeypatch, tmp_path, error); script = {"painted": {"plans": [[{}]]}}
    PA.step(_paper(), script, {}, str(tmp_path), take=object())
    assert len(had) == 2 and had[1]["bought"] == HOME["bought"] and had[1]["views"] == HOME["views"] and had[1]["great"] == 2, had


def test_a_second_asking_that_breaks_off_too_loses_nothing(tmp_path, monkeypatch):
    _step(monkeypatch, tmp_path, HOME, lambda *a: None); monkeypatch.setattr(PA, "order", _fails(RuntimeError("the line broke"))); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None); monkeypatch.setattr(PA, "share", lambda *a: .5)
    script = {"painted": {"plans": [[{}]]}}; PA.step(_paper(), script, {}, str(tmp_path), take=object())
    assert script["painted"]["alive"]["bought"] == HOME["bought"] and script["painted"]["alive"]["views"] == HOME["views"]


def test_what_was_bought_has_had_its_look_once_the_second_asking_came_home(tmp_path, monkeypatch):
    _broken(monkeypatch, tmp_path, RuntimeError("the line broke"), then={"pics": {}, "views": {"v1": 1, "v2": {"pic": "fields/alive_v2.mp4"}}, "great": 2}); script = {"painted": {"plans": [[{}]]}}
    PA.step(_paper(), script, {}, str(tmp_path), take=object())
    assert "bought" not in script["painted"]["alive"] and "v2" in script["painted"]["alive"]["views"]


def test_an_archive_nobody_can_read_now_decides_nothing(tmp_path, monkeypatch):
    had = _broken(monkeypatch, tmp_path, RuntimeError("the line broke")); p = _paper(); down = _fails(RuntimeError("the Sheet 503"))
    monkeypatch.setattr(SF, "_rows", lambda p: down() if had else {})      # the Sheet goes away while the machine is asked
    with pytest.raises(CF.Waits): PA.step(p, {"painted": {"plans": [[{}]]}}, {}, str(tmp_path), take=object())
    assert p["alive_asked"] is True      # the next run reads the archive before it asks anybody
