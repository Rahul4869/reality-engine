"""YEARS section 8 (22 Dec 2026): what is switched off so it takes nothing for years - the weekly paid rule research, the Short formats no judge can pass, the credit's rule once
the credit ended. Offline, planted days."""
import json
import pytest
from whatifs import core, manage as MG, playbook as PB, publicdoor as PD
from whatifs.org import strategy as STR
from tests.years_kit import make, z
from tests.test_years_k2 import walk


@pytest.fixture
def year(setting, monkeypatch):
    y = make(setting, monkeypatch); yield y; y.stop()

def judged(year, key, target, held):
    core.store().append("Decisions", [{"id": f"DEC-{key}", "ts": z(year.at("2027-02-01")), "rule": "SHORT_ARMS", "key": key, "old": "0", "new": "8", "why": "not below", "state": "judged",
                                       "numbers": json.dumps({"point": 8, "target": target, "held": held, "verdict": "not below"})}])


def test_the_weekly_paid_rule_research_rests_and_the_rules_that_stand_stay(setting):
    PB.ensure_seed(); n = len(PB.rows()); asked = []
    assert PB.research(ask_fn=lambda *a, **k: asked.append(1) or {"rules": []}) == {"status": "off"} and asked == []
    MG.trend_scout(); assert len(PB.rows()) == n and PB.text_for("writer").startswith("PLAYBOOK")                    # the week's job runs without it; the seed rules are still read
    setting("PLAYBOOK_RESEARCH_ON", "TRUE"); assert PB.research(ask_fn=lambda *a, **k: asked.append(1) or {"rules": []})["status"] == "ok" and asked == [1]


def test_a_short_format_without_a_proven_judge_is_never_given_a_share(year, monkeypatch):
    """S1 held 40 of a hundred once and was judged 'not below'; its cell is 0 since form D runs alone. A share for it makes no Short at all: no judge can pass one."""
    judged(year, "SHORT_SHARE_S1", 40, 40); now = year.at("2027-02-01"); assert core.S("SHORT_SHARE_S1") == "0" and not PD.judge_ready("S1")[0]
    t = STR.targets(now); assert t["SHORT_SHARE_S1"]["target"] == "0" and "no proven judge" in t["SHORT_SHARE_S1"]["why"], t["SHORT_SHARE_S1"]
    assert not [m for m in walk(year, "2027-02-01", 14) if m[0].startswith("SHORT_SHARE_")] and not [c for c in STR.counting(now) if c.startswith(("S1 ", "A ", "B "))]
    monkeypatch.setattr(PD, "judge_ready", lambda form=None: (True, "ok")); assert STR.targets(now)["SHORT_SHARE_S1"]["target"] == "40"      # a form whose judge is proven is held as before


def test_after_the_credit_ended_its_rule_takes_none_of_the_weeks_decisions(year):
    """Read and measured (the design had not): every key of rule CREDIT does with the lane closed what it does at 0, so each is AT its target."""
    year.tapped()
    for day in ("2027-01-11", "2027-07-01", "2029-05-14"):
        now = year.at(day); t = STR.targets(now); assert all(STR.at_target(k, t[k]["target"], now) for k in STR.RULES[0]["keys"]), day
    assert not [m for m in walk(year, "2027-02-01", 14) if m[0] in STR.RULES[0]["keys"]]
