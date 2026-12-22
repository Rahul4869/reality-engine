"""Row 6 of the open rows (23 Dec 2026): the price of writing is the true one - Rs 249, the one real bill, until three Shorts have a real bill; and the writer's
brief, the same words in every one of its calls, is cached: no word of a request changes. Offline."""
import datetime as dt

import pytest

from whatifs import core, costguard as CG, formats as FMT, models as M, prompts as P, shorts2 as SH


def _writing(f): return next(l for l in CG.lines("short", fmt=f) if l["key"] == "writing")["inr"]

def _bill(sid, inr, fmt="D"):
    t = core.iso(core.now_utc() - dt.timedelta(days=1)); core.store().append("Specials", [{"ts": t, "id": sid, "kind": "short", "format": fmt, "status": "POSTED", "made": t, "premise": sid}])
    core.store().append("Cost_Log", [{"ts": t, "episode_id": sid, "item": "claude_opus", "provider": "anthropic", "units": 1, "inr": inr, "basis": "measured", "role": "short_writer"}])


def test_the_plan_counts_the_one_real_bill_until_three_shorts_have_one(setting):
    setting("SHORT_WRITE_BILL_INR", core.DEFAULTS["SHORT_WRITE_BILL_INR"][0]); assert _writing("D") == 249.0
    before = CG.total(CG.lines("short", fmt="D")); _bill("SHB1", 200.0); _bill("SHB2", 100.0); assert _writing("D") == 249.0
    _bill("SHB3", 150.0); assert _writing("D") == pytest.approx(150.0 * CG.WRITE_MARGIN) and CG.total(CG.lines("short", fmt="D")) < before      # the mean of the real bills, with the margin the desk ruled for it
    setting("SHORT_WRITE_BILL_INR", "0"); assert CG.write_inr("A")["inr"] == core.S("REPLAN_SHORT_INR", float)      # 0 = the written allowance, as before


def test_the_shorts_money_door_asks_for_the_true_price(setting):
    setting("SHORT_WRITE_BILL_INR", "249"); L = CG.lines("short", fmt="A")      # the door's sum is the lines' sum; a month that gets too dear is bridged by its own rule (fewer clip seconds), so only the line is pinned
    assert _writing("A") == 249.0 and SH.est_inr("A") == round(CG.total(L), 1)


def test_the_writers_brief_is_cached_and_not_a_word_of_it_changes(monkeypatch):
    monkeypatch.setattr(SH, "time_left_min", lambda: None); asked = []; one, rec, toks = M.ask, M.CACHE.record, []
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, *a, **k: (asked.append((role, system)) if role == "short_writer" else None, one(role, system, prompt, *a, **k))[1])
    monkeypatch.setattr(M.CACHE, "record", lambda ep, mid, t, *a: (toks.append(dict(t)), rec(ep, mid, t, *a))[1])
    plain = []; brief = FMT.short_brief; monkeypatch.setattr(FMT, "short_brief", lambda *a, **k: plain.append(brief(*a, **k)) or plain[-1])
    SH.write({"premise": "What if a tornado crossed your road?", "family": "F01"}, "D", "plain", "SHBILL1", [])
    assert len(asked) >= 4 and all(str(s).startswith(plain[0]) and isinstance(s, P.Packed) and s.episode for _r, s in asked), len(asked)
    read, wrote = sum(t["read"] for t in toks), sum(t["w5"] + t["w1h"] for t in toks); assert wrote and read >= 3 * wrote, (read, wrote)      # written once, read by every script and every fix
