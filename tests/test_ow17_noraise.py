"""The open rows, row 9 (23 Dec 2026; his items 814, 830): no card ever asks him for more money. A Short owed is made when the month's money allows, waits through the next month, then lapses with
one line in the weekly mail. Offline."""
import glob, os, re

from tests.test_m_p1_owed import T, _december_of, _his_december, clock, his_plan      # noqa: F401 (its month, its made Shorts)
from whatifs import core, digests, governor as G, makeup as MU, notify as NT, shorts2 as SH

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def said(): return [str(r.get("text") or "") + str(r.get("buttons") or "") for r in core.store().rows("Owner_Actions")]


def test_no_line_of_the_code_offers_him_a_raise():
    for f in glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True):
        assert not re.search(r"[\"'(]f?[\"']?Add Rs|OWEDMONEY|\"owed_money\"\)?,? text", open(f, encoding="utf-8").read()), f
    assert "owed_money" not in NT.KINDS and not hasattr(MU, "owed_card")


def test_shorts_the_money_does_not_pay_wait_and_no_card_is_sent(his_plan, monkeypatch):
    core.set_setting("SPLIT_ON", "TRUE"); core.set_setting("SHORT_MOTION_ON", "FALSE"); _his_december(); monkeypatch.setattr(G, "split", lambda now=None: {"fits": False, "fit": 0, "plan": 18, "days_left": 8, "free_inr": 0.0})
    ok, why = SH.cadence(T("2026-12-24 12:00")); assert not ok and "money pays" in why and "your word" not in why and not [t for t in said() if "Rs" in t]


def test_an_owed_short_is_carried_once_and_then_lapses_with_one_weekly_line(his_plan):
    _december_of(13); his_plan["fits"] = False; jan = T("2027-01-01 02:00")
    assert MU.turn(jan)[0] == 5 and not [t for t in said() if "Rs" in t] and MU.lapse_line(jan) == []      # January owes them beside its own
    core.store().append("Specials", [{"kind": "short", "id": f"J{i}", "ts": core.iso(T(f"2027-01-{i + 2:02d} 12:00")), "status": "POSTED", "made": core.iso(T(f"2027-01-{i + 2:02d} 12:00"))} for i in range(3)])
    feb = T("2027-02-01 02:00"); own = MU.month_count("2027-01", jan) - 5; assert MU.turn(feb)[0] == own      # three of the five were made; two lapse; January's own are carried once
    (line,) = MU.lapse_line(feb); assert "2 Shorts" in line and "December" in line and line in digests.own_lines(feb)
    assert MU.lapse_line(T("2027-02-09 02:00")) == []                                                     # said in the month's first week, once


def test_an_open_card_of_before_is_closed_by_itself():
    core.store().append("Owner_Actions", [{"id": "A1", "created": core.iso(), "kind": "owed_money", "status": "OPEN", "dedupe_key": "owed_money|2026-12", "text": "Add"}]); MU.close_old()
    assert core.store().rows("Owner_Actions")[0]["status"] == "ANSWERED"
