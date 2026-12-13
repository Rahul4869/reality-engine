"""JOB 19 item 9 (job 15 F12): THE DASHBOARD'S STORE BEING DOWN IS TOLD ONCE - after DASH_DOWN_TELL_AFTER refused writes in a row, one mail and its
row; a write that goes clears the count, so a later outage is told again; 0 = never told. The red case of job 15 is
tests/test_duet_outage_messages.py. Fake mode, a planted network (nothing leaves the machine)."""
import pytest
from whatifs import core, dash as DS
from tests import duet_outage_kit as K


@pytest.fixture
def board(monkeypatch):
    K.real(monkeypatch, DS)
    for k in ("CF_ACCOUNT_ID", "CF_KV_NAMESPACE_ID", "CF_KV_TOKEN"): monkeypatch.setenv(k, "x")
    core.set_setting("DASH_ON", "TRUE")
    monkeypatch.setattr(DS, "build_snapshot", lambda: {"at": "now"})
    state = {"code": 401}
    K.install(monkeypatch, lambda m, u, kw: K.Resp(state["code"], {"success": state["code"] < 300}))
    return state


def _told(): return [r for r in K.owner_rows() if "dashboard" in str(r.get("text")).lower()]


def test_two_refusals_tell_nothing_the_third_tells_once(board):
    DS.publish(); DS.publish(); assert not _told()
    for _ in range(10): DS.publish()
    t = _told(); assert len(t) == 1 and t[0]["kind"] == "dash_down"
    assert "If you do nothing" in t[0]["text"] and "401" not in t[0]["text"]


def test_a_write_that_goes_clears_the_count_and_a_later_outage_is_told_again(board):
    for _ in range(3): DS.publish()
    assert len(_told()) == 1
    board["code"] = 200; assert DS.publish() is True and core.S("DASH_DOWN_COUNT", int) == 0
    for r in core.store().rows("Owner_Actions"):
        if r.get("kind") == "dash_down": core.store().update("Owner_Actions", "id", r["id"], {"status": "DONE"})
    board["code"] = 503
    for _ in range(3): DS.publish()
    assert len(_told()) == 2


def test_zero_never_tells(board):
    core.set_setting("DASH_DOWN_TELL_AFTER", "0")
    for _ in range(6): DS.publish()
    assert not _told()
