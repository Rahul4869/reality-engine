"""What a fresh reader of pull request 63 found (23 Dec 2026): the one rule of the cards had made four things silent that are his, and one figure of his was
written over. A repair that waits for his Merge, a hit and Google's audit answer reach him; the evening list counts as said only when it went out."""
import datetime as dt
import types

import pytest

from tests.test_asks_22dec import EVENING, GO, _card, _evening, _flat, _row, on, sent  # noqa: F401  (the two fixtures)
from tests.test_repair_hears_shorts import BLD, _bench, _fail
from whatifs import core, settle, dash as D, digests as DG, notify as NT, publish as PUB, wa as WA
from whatifs.org import duties as DUT

def _asked(aid): return aid in _flat(D._needs_list(True)) and aid in _flat(WA._decisions())
def _kind(k): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == k]

# ------------------------------------------------------------------ 1. a repair that waits for his Merge
def test_a_repair_that_waits_for_his_merge_is_a_card_and_a_mail_until_it_is_merged(on, sent, monkeypatch):
    import tools.repair as RP
    RP._tell_owner("whatifs/premise.py", "AUTO_MERGE_REPAIRS is FALSE", "https://github.com/me/re/pull/7")
    row = _kind("repair_waiting")[0]; assert _asked(row["id"]) and [s for s, _h in sent["mails"]] == ["A code repair is waiting for you"]
    assert not row["expires_at"] and not _kind("card_rule")                                          # no clock takes it away
    state = {"state": "open"}; monkeypatch.setattr(BLD, "_pull", lambda n: state if str(n) == "7" else {})
    assert settle.settled(row) == ""
    state.update(state="closed", merged=True); assert settle.settled(row) == "merged on GitHub"       # his Merge on GitHub closes it by itself

def test_a_fault_that_was_not_repaired_and_the_monthly_look_reach_him(on, sent, monkeypatch, tmp_path):
    RP, _calls, _sent = _bench(monkeypatch, tmp_path)
    RP.main_failed("the repair did not pass its tests; it is not tried again by itself")
    monkeypatch.setenv("WF_NAME", "Look Ahead"); RP._ahead("LOOK AHEAD 2027-02-03\nFAILED tests/test_x.py::test_y\n")
    rows = _kind("repair_waiting"); assert len(rows) == 2 and all(_asked(r["id"]) for r in rows) and [s for s, _h in sent["mails"]] == ["Not repaired: Special reel", "Not repaired: Look Ahead"]
    NT.answer(rows[0]["id"], "OK"); assert not _asked(rows[0]["id"])                                  # his Done takes it away

@pytest.mark.parametrize("taken", (True, False))
def test_a_repair_the_bot_merged_itself_asks_nothing_and_one_github_refused_does(on, sent, monkeypatch, tmp_path, taken):
    RP, calls, _sent = _bench(monkeypatch, tmp_path, {"REPAIR_ENGINE": "api", "AUTO_MERGE_REPAIRS": "TRUE", "REPAIR_READ_ON": "FALSE"}); monkeypatch.setattr(RP, "_suite_green", lambda br: True); run = RP.subprocess.run      # the second reader has its own test (test_k1_repairread.py)
    monkeypatch.setattr(RP.subprocess, "run", lambda cmd, *a, **k: (calls.append(list(cmd)), types.SimpleNamespace(returncode=0 if taken else 1, stdout=""))[1] if list(cmd)[:3] == ["gh", "pr", "merge"] else run(cmd, *a, **k))
    _fail("boom"); assert RP.main() == 0 and [c for c in calls if c[:3] == ["gh", "pr", "merge"]]
    assert len(_kind("repair_waiting")) == len(sent["mails"]) == (0 if taken else 1)

# ------------------------------------------------------------------ 2. the evening list is said only when it went out
def _channels(monkeypatch, push, mail):
    out = []
    def go(name, ok): out.append(name); return ("wamid.1" if name == "push" else True) if ok[0] else ("" if name == "push" else False)
    monkeypatch.setattr(WA, "push", lambda kind, row=None, now=None, text="": go("push", push)); monkeypatch.setattr(PUB, "email", lambda subject, html, **k: go("mail", mail))
    return out

def test_an_evening_on_which_nothing_went_out_is_said_again(on, monkeypatch):
    push, mail = [False], [False]; out = _channels(monkeypatch, push, mail); _card("budget", GO, hours=None)
    assert DG.needs_tick(now=EVENING) is False and out == ["push", "mail"] and not core.S("NEEDS_SAID") and not core.S("NEEDS_SENT")
    assert DG.needs_tick(now=EVENING + dt.timedelta(minutes=30)) is False                             # the next tick of the same evening tries again
    mail[0] = True; assert DG.needs_tick(now=_evening(1)) is True and core.S("NEEDS_SENT")            # and the next evening
    assert DG.needs_tick(now=_evening(2)) is False and len(out) == 6                                   # said once: no repeat

@pytest.mark.parametrize("push,mail", ((True, False), (False, True)))
def test_one_of_the_two_is_enough_and_an_error_counts_as_not_sent(on, monkeypatch, push, mail):
    _channels(monkeypatch, [push], [mail]); _card("budget", GO, hours=None)
    if not push: monkeypatch.setattr(WA, "push", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no net")))
    assert DG.needs_tick(now=EVENING) is True and DG.needs_tick(now=_evening(1)) is False

# ------------------------------------------------------------------ 3. a hit is told: one message, one mail
STOP = [("Stop it", "BREAKOUT NO SHH")]
def _hit(): return NT.send("breakout", "Your Short 'Two moons' is taking off: it is at 20000 views after 9 hours. Nothing to do; Stop it means no follow-up is made.", STOP, tier="now", urgent=True, default="the follow-up is made",
                           expires_h=24, dedupe_key="breakout|ytH")

def test_a_hit_is_one_message_and_one_mail_and_never_a_repeat(on, sent, monkeypatch):
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); aid = _hit()
    assert len(sent["texts"]) == 1 and "taking off" in sent["texts"][0] and len(sent["mails"]) == 1 and sent["mails"][0][0].startswith("Your Short 'Two moons' is taking off")
    assert PUB.mail_state(*sent["mails"][0]) != "act"                                                  # good news is not dressed as an emergency
    assert not _asked(aid) and [r["verbs"] for r in D._groups(True)["plan"] if r["id"] == aid] == [{"Stop it": f"ACT|{aid}|0"}]      # his Stop stands on the dashboard under "Plan and changes", never under "Needs you"
    _hit(); core.store().update("Owner_Actions", "id", aid, {"status": "DEFAULTED"}); _hit()           # the same hit once more, its row open and closed
    assert len(sent["texts"]) == len(sent["mails"]) == 1 and DG.needs_tick(now=EVENING) is False

def test_a_hit_of_the_night_waits_for_the_morning_and_one_that_did_not_go_is_tried_again(on, monkeypatch):
    night = [True]; monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: night[0]); push, mail = [False], [False]; out = _channels(monkeypatch, push, mail)
    aid = _hit(); assert out == [] and _row(aid)["status"] == "QUEUED"
    night[0] = False; NT.flush(); assert sorted(out) == ["mail", "push"] and _row(aid)["status"] == "QUEUED"      # neither went: not told yet
    push[0] = True; assert NT.flush() == 1 and _row(aid)["status"] == "OPEN"; NT.flush(); assert len(out) == 4

# ------------------------------------------------------------------ 4. Google's audit answer is his to write down
def test_the_wait_for_googles_audit_asks_him_until_he_wrote_it(on, sent, monkeypatch):
    from whatifs import launch as LA, manage as MG
    monkeypatch.setattr(LA, "lock_state", lambda *a: "on"); on("API_AUDIT_STATUS", "sent"); MG.audit_nudge([{"yt_id": "x"}])
    row = _kind("api_audit_wait")[0]; assert _asked(row["id"]) and [s for s, _h in sent["mails"]] == ["Waiting for the YouTube API audit"] and settle.settled(row) == ""
    on("API_AUDIT_STATUS", "approved"); assert settle.settled(row)

# ------------------------------------------------------------------ 5. a price he typed is his
NEW_YEAR = dt.datetime(2027, 1, 1, 9, tzinfo=dt.UTC)
@pytest.mark.parametrize("have,then", (("0.75", 1.5), ("0.750", 1.5), ("0.9", 0.9), ("1.5", 1.5)))
def test_the_new_price_goes_only_over_the_old_shipped_one(setting, monkeypatch, have, then):
    said = []; monkeypatch.setattr(DUT, "log", lambda m, *a: said.append(m)); setting("PRICE_GEM_FLASH_IN", have); setting("PRICE_GEM_FLASH_OUT", "3.75")
    done = DUT._flash_step({"date": "2027-01-01", "what": "x"}, NEW_YEAR, core.store())
    assert done and core.S("PRICE_GEM_FLASH_IN", float) == then and core.S("PRICE_GEM_FLASH_OUT", float) == 7.5
    assert bool([m for m in said if "PRICE_GEM_FLASH_IN" in m and "0.9" in m]) is (have == "0.9"), said
