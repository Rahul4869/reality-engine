"""27 Dec 2026, read before the last merge: what a half-price order and a cut answer truly cost. Offline."""
import pytest
from whatifs import core, models as M
from tests.test_halfprice_26dec import Seller, books, seller, visit      # noqa: F401  (seller is a fixture)


def test_a_settled_order_takes_its_true_price_in_dollars_too(seller, tmp_path):
    """The row kept the dollars of the dearest answer for good: the seller's balance and the free credit (core.row_usd) fell by more than was billed."""
    visit(tmp_path, seller); before = books(); assert before and all(float(r["usd"]) > 0 for r in before)
    seller.answer(); visit(tmp_path, seller); row = next(r for r in books() if r["cid"] == before[0]["cid"]); rate = core.S("USD_INR", float)
    assert row["basis"] == "measured_batch" and float(row["inr"]) < float(before[0]["inr"]) and abs(core.row_usd(row) * rate - float(row["inr"])) < 0.02


@pytest.fixture
def claude(monkeypatch, setting):
    """A stand-in for Claude whose whole answer needs 60,000 tokens of room. -> the room of each paid call"""
    seen = []
    def say(r, system, prompt, mt, temp, search, ep=None, eff="", fanout=False, task="", **k):
        room = min(M.OUT_CEILING, int(mt) + M.think_cap(task, eff)); seen.append(room)
        if room < 60000: raise M.Truncated("cut")
        return '{"ok": true}'
    monkeypatch.setattr(M, "FAKE", False); monkeypatch.setattr(M, "_claude", say); monkeypatch.setattr(M, "model", lambda r: "claude-opus-5-6"); monkeypatch.setattr("whatifs.governor.monthly_cap_reached", lambda **k: False)
    monkeypatch.setattr("whatifs.governor.claude_allowed", lambda *a, **k: True); monkeypatch.setattr("whatifs.governor.opus_allowed", lambda *a, **k: True); monkeypatch.setattr(M.time, "sleep", lambda s: None); setting("LEVEL_EXAM_ON", "TRUE"); return seen

def _ask(): return M.ask("story_writer", "s", "p", max_tokens=16000)

def test_a_role_cut_twice_in_a_row_starts_with_the_room_that_was_enough(claude):
    for _ in range(4): assert _ask() == {"ok": True}
    assert len(claude) == 6 and claude[4:] == [claude[1]] * 2      # paid twice, twice, then once each: before, every call was paid twice for good

def test_more_room_at_the_start_too_only_when_the_films_stop_holds_it(claude, monkeypatch):
    _ask(); _ask(); small = claude[0]; monkeypatch.setattr(M, "ROOM_GATE", lambda out: False); del claude[:]
    with pytest.raises(RuntimeError): _ask()
    assert claude and max(claude) <= small

def test_when_the_wider_answer_does_not_fit_the_month_the_usual_one_is_still_asked(claude, monkeypatch):
    from whatifs.governor import NoRoom
    _ask(); _ask(); small = claude[0]; del claude[:]
    def tight(r, system, prompt, mt, *a, **k):
        if mt > 16000: raise NoRoom("the month holds no more")
        claude.append(small); return '{"ok": true}'
    monkeypatch.setattr(M, "_claude", tight); assert _ask() == {"ok": True} and claude == [small]
