"""Row 6a (help desk 4's rule of 24 Dec 2026): a question he has not answered for 15 days blocks nothing and stands nowhere: it goes by its own default. What only he may decide (money ceilings, the Partner Programme, a dated duty
of his such as a key) is never decided by silence: the same one card comes again, fresh, never two. Offline."""
import datetime as dt, json
import pytest
from whatifs import core, dash as DS, notify as NT

NOW = core.now_utc(); AGO = lambda d: (NOW - dt.timedelta(days=d)).strftime("%Y-%m-%dT%H:%M:%SZ")
ROWS = lambda: {r["id"]: r for r in core.store().rows("Owner_Actions")}
def SHOWN(): s = DS.build_snapshot(); return {c["id"] for c in s["docket"] + s["decided"]} | {r["id"] for g in s["groups"].values() for r in g}

def _row(rid, kind, days, default="", buttons=(("Do it", "GO"), ("Leave it", "NO")), ends="", **more):
    core.store().append("Owner_Actions", [{"id": rid, "created": AGO(days), "tier": "now", "kind": kind, "episode_id": "", "text": f"{kind} row {rid}. Tap a button.", "buttons": json.dumps([list(b) for b in buttons]), "default_action": default,
                                           "expires_at": ends, "status": "OPEN", "answered_at": "", "answer": "", "channel": "", "delivered_at": AGO(days), "dedupe_key": f"{kind}|{rid}", "urgent": "", **more}])

@pytest.fixture(autouse=True)
def screens(setting): setting("TWO_SCREENS_ON", "TRUE"); setting("PAUSED", "FALSE"); setting("CARDS_OLD_CLOSED", AGO(40))

HOLDS = ("contract_hold", "special_review", "look_hold", "floor_hold", "hd_blocked", "door_private")      # org_lever carries its own clock (ORG_ASK_EXPIRES_H)
@pytest.mark.parametrize("kind, ends", [(k, "") for k in HOLDS] + [("repair_waiting", ""), ("wa_currency", ""), ("judge_small", AGO(-14)), ("sheet_full", AGO(-12))], ids=lambda v: v if v in HOLDS or not v.startswith("20") else "dated")      # no clock in a name: two processes must list the same tests
def test_a_question_of_sixteen_days_goes_by_its_own_default_and_leaves_every_screen(kind, ends, capsys):
    _row("OLD", kind, 16, "it stays as it is", ends=ends); _row("NEW", kind, 14, "it stays as it is", ends=ends); assert "OLD" not in SHOWN() and NT.stale(ROWS()["OLD"]) and not NT.stale(ROWS()["NEW"])
    NT.expire_defaults(); r = ROWS(); assert r["OLD"]["status"] == NT.LAPSED and r["OLD"]["answer"] == ("closed after 15 days with nothing done" if kind in NT.DEFAULTS else "closed after 15 days: it stays as it is") and r["NEW"]["status"] == "OPEN", r["OLD"]      # judge_small (27 Dec 2026) carries a silence handler now, so a card already 16 days old lapses with nothing done, as special_ready does below
    said = [x for x in capsys.readouterr().out.splitlines() if "OLD" in x]; assert len(said) == 1 and kind in said[0] and "15 days" in said[0], said
    assert "OLD" not in SHOWN() and ("nothing done" if kind in NT.DEFAULTS else "it stays as it is") in NT.answer("OLD", "GO"); NT.expire_defaults(); assert len([x for x in ROWS().values() if x["kind"] == "lapsed"]) == 1

@pytest.mark.parametrize("kind", ["budget_all", "google_credit", "duty", "ypp_tier"])
def test_what_only_he_may_decide_comes_again_as_the_one_card(kind, monkeypatch):
    out = []; monkeypatch.setattr(NT, "_deliver_now", lambda r: out.append(r["id"])); _row("HIS", kind, 16, "nothing changes until you tap"); NT.expire_defaults(); r, = [x for x in ROWS().values() if x["kind"] == kind]
    assert r["id"] == "HIS" and r["status"] == "OPEN" and core.parse_iso(r["created"]) >= NOW - dt.timedelta(minutes=1) and out == ["HIS"] and "HIS" in SHOWN(), r
    NT.expire_defaults(); assert out == ["HIS"] and len([x for x in ROWS().values() if x["kind"] == kind]) == 1      # not again for another 15 days

def test_his_silence_never_runs_an_act_and_the_other_rows_keep_their_own_rule(monkeypatch):
    ran = []; monkeypatch.setitem(NT.DEFAULTS, "special_ready", lambda r: ran.append(r["id"])); _row("FILM", "special_ready", 16, "posted", ends=AGO(-2)); _row("IDEA", "idea", 60); _row("ALARM", "risk_lock", 60)
    NT.expire_defaults(); r = ROWS(); assert ran == [] and r["FILM"]["status"] == NT.LAPSED and r["FILM"]["answer"] == "closed after 15 days with nothing done" and r["IDEA"]["status"] == r["ALARM"]["status"] == "OPEN"

def test_the_cell_off_is_as_before(setting):
    setting("CARD_ASK_DAYS", "0"); _row("OLD", "look_hold", 90, "stays held"); _row("HIS", "budget_all", 90); NT.expire_defaults(); r = ROWS(); assert r["OLD"]["status"] == r["HIS"]["status"] == "OPEN" and r["HIS"]["created"] == AGO(90)
