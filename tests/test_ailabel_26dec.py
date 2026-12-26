"""26 Dec 2026 (BOARD L140): a long film whose second part is let go early got the row of the HD gate with "it looks real" = TRUE, whatever it was: a drawn film would have been declared to YouTube as realistic AI."""
import datetime as dt
import pytest
from whatifs import core, hdgate as HG, publish as PUB, release as REL
from whatifs.org import appetite as APT

@pytest.mark.parametrize("drawn, says", [(True, "FALSE"), (False, "TRUE")])
def test_a_part_let_go_early_is_declared_as_the_door_declares_every_long_film(monkeypatch, setting, drawn, says):
    now = dt.datetime(2026, 12, 26, 12, 0, tzinfo=dt.timezone.utc); setting("AI_LABEL_DEFAULT", "TRUE"); monkeypatch.setattr(REL, "drawn", lambda row: drawn and row.get("kind") == "long"); e = {"episode_id": "E2", "yt_id": "vid2", "status": "SCHEDULED"}; core.store().append("Episodes", [e])
    monkeypatch.setattr(PUB, "yt_read", lambda vid: {"privacy": "private"}); monkeypatch.setattr("whatifs.contract.clear_to_post", lambda *a, **k: (True, "")); monkeypatch.setattr(HG, "ready", lambda got: True); monkeypatch.setattr(HG, "go_public", lambda *a, **k: (False, "stopped here by the test"))
    assert APT._act_a({"episode_id": "E1"}, {"held": "E2"}, {"E2": e}, core.store(), now).startswith("refused") and HG.row("vid2")["ai"] == says
