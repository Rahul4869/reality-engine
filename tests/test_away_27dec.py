"""AWAY FOR A MONTH (27 Dec 2026): nobody answers a card for 35 days.

The judge card (judge_small) shut every Short out: the new judge model missed
two planted faults, the card asked him to pay for the full check, and silence
did nothing - the card lapsed at 15 days, its 30-day clock never ran. His
silence now runs that same check by itself after 7 days (the sum the card
names, asked of the money door inside the check's own job; no cap raised).

The planted month also proves the cards that truly need him stay stopped in
the right place only: a held film is never posted by silence, his money
ceiling is never raised by silence, a tweak still merges after its checks
pass, a lever nobody approves stays refused.
"""
import datetime as dt
import json

import pytest

from whatifs import core, notify as NT

NOW = core.now_utc()


def _iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _row(rid):
    return next(r for r in core.store().rows("Owner_Actions") if r["id"] == rid)


@pytest.fixture(autouse=True)
def screens(setting):
    setting("TWO_SCREENS_ON", "TRUE")
    setting("CARDS_RULE_ON", "TRUE")
    setting("PAUSED", "FALSE")
    setting("QUIET_HOURS_IST", "00:00-00:00")      # no quiet hours: a card made at night in India is QUEUED, not OPEN, and the run was red by the clock
    setting("CARDS_OLD_CLOSED", "2026-01-01T00:00:00Z")


def _judge_card(monkeypatch):
    """The card smallproof sends after two misses, with its dispatch captured."""
    from whatifs import drift as DR, smallproof as SMP

    sent = []
    monkeypatch.setattr(SMP, "tries", lambda role: [{"status": "fail", "evidence": '{"rupees": 10}'}] * 2)
    monkeypatch.setattr(SMP, "_mod", lambda role: type("M", (), {"version": lambda self: "v9"})())
    monkeypatch.setattr(DR, "_proof_inr", lambda role: 600)
    SMP._tell("gem_pro")
    row, = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "judge_small"]
    return row, sent


def test_the_judge_card_runs_the_full_check_by_itself_after_7_days(monkeypatch):
    from whatifs import builds as BLD

    sent = []
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, **k: sent.append((wf, inputs)) or True)
    row, _ = _judge_card(monkeypatch)
    created, expires = core.parse_iso(row["created"]), core.parse_iso(row["expires_at"])
    assert created and expires and expires - created == dt.timedelta(days=7), row
    assert "by itself" in row["text"] and "full check runs" in (row["default_action"] or "")
    NT.expire_defaults(now=created + dt.timedelta(days=6))
    assert sent == [] and _row(row["id"])["status"] == "OPEN"          # a week to tap first
    NT.expire_defaults(now=created + dt.timedelta(days=7, hours=1))
    assert sent == [("calibrate.yml", {"form": "D", "mode": "door"})], sent
    r = _row(row["id"])
    assert r["status"] == "DEFAULTED" and "full check" in r["answer"], r


def test_the_judge_card_never_dispatches_twice_in_a_planted_month(monkeypatch):
    from whatifs import builds as BLD

    sent = []
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, **k: sent.append((wf, inputs)) or True)
    row, _ = _judge_card(monkeypatch)
    t0 = core.parse_iso(row["created"])
    for d in range(36):                                                # 35 days, nobody answers
        NT.expire_defaults(now=t0 + dt.timedelta(days=d, hours=2))
    assert sent == [("calibrate.yml", {"form": "D", "mode": "door"})], sent
    assert _row(row["id"])["status"] == "DEFAULTED"                    # and it stays decided


def test_a_month_without_answers_posts_no_held_film_and_raises_no_cap(monkeypatch, setting):
    from whatifs import builds as BLD

    setting("BUDGET_CEILING_INR", "5800")
    st = core.store()
    st.append("Episodes", [{"episode_id": "EP1", "title": "Held film", "status": "HOLD_QC", "yt_id": "vid1", "slot_et": _iso(NOW)}])
    rows = [
        # his money ceiling: never decided by silence, the same card comes again
        {"id": "CAP", "kind": "budget_all", "text": "Rs 20,000?", "buttons": json.dumps([["Set Rs 20,000", "BUDGETALL"]]),
         "default_action": "the present caps stay", "expires_at": ""},
        # a film a check refused: silence keeps it private, never posts it
        {"id": "HELD", "kind": "floor_hold", "episode_id": "EP1", "text": "Held: a first-time viewer would leave.",
         "buttons": json.dumps([["Publish anyway", "FLOOR GO EP1"], ["Drop it", "FLOOR DROP EP1"]]),
         "default_action": "the video stays where it is", "expires_at": ""},
    ]
    for r in rows:
        st.append("Owner_Actions", [dict(r, created=_iso(NOW), tier="now", status="OPEN", answered_at="", answer="", channel="",
                                         delivered_at=_iso(NOW), dedupe_key=f"{r['kind']}|{r['id']}", urgent="", episode_id=r.get("episode_id", ""))])
    merged = []
    monkeypatch.setattr(BLD, "merge_pr", lambda n, why="": merged.append(n) or (True, f"merged #{n}"))
    monkeypatch.setattr(BLD, "pr_files", lambda n: [{"filename": "whatifs/x.py"}])
    monkeypatch.setattr(BLD, "pr_state", lambda n: {"merged": False, "state": "open", "checks": "green"})
    BLD.ensure_registered()
    aid = BLD.build_ready("77", "tweak")                               # a tweak whose checks pass
    for d in range(36):
        NT.expire_defaults(now=NOW + dt.timedelta(days=d, hours=2))
    cap, held = _row("CAP"), _row("HELD")
    assert cap["status"] == "OPEN" and core.S("BUDGET_CEILING_INR", str) == "5800", cap      # never raised
    assert held["status"] == "LAPSED", held                            # closed with nothing done
    ep, = st.rows("Episodes")
    assert ep.get("status") == "HOLD_QC", ep                           # still private, not posted, not deleted
    assert merged == ["77"] and _row(aid)["status"] == "DEFAULTED"     # the tweak went in by its checks
