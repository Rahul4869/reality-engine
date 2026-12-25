"""Board L66 (25 Dec 2026): a fault that comes back after its repair is repaired again, at most three times in 90 days, each time with the earlier repair shown to the builder; then he is told that he is needed, and for what. Offline: no GitHub, no money."""
import datetime as dt, json, types
import pytest
from whatifs import builds as BLD, core
from tests.test_af_L7b import _bench, _error

ago = lambda **k: core.iso(core.now_utc() - dt.timedelta(**k))
def pr(n, state="MERGED", days=20): return {"number": n, "url": f"https://github.com/o/r/pull/{n}", "state": state, "mergedAt": ago(days=days) if state == "MERGED" else None, "createdAt": ago(days=days), "title": f"Repair whatifs/plainmod.py {n}"}

@pytest.fixture
def bot(monkeypatch, tmp_path):
    RP, _calls, _told, asked = _bench(monkeypatch, tmp_path, {"REPAIR_ENGINE": "claude_code"}); old = RP.subprocess.run; b = types.SimpleNamespace(RP=RP, prs=[], specs=[], cards=[], asked=asked)
    def run(cmd, **k):
        if list(cmd)[:3] == ["gh", "pr", "list"]: return types.SimpleNamespace(returncode=0, stdout=json.dumps(b.prs if any("in:body" in c for c in cmd) else []))
        if list(cmd)[:3] == ["gh", "pr", "diff"]: return types.SimpleNamespace(returncode=0, stdout=f"-old line {cmd[3]}\n+new line {cmd[3]}\n")
        return old(cmd, **k)
    monkeypatch.setattr(RP.subprocess, "run", run); monkeypatch.setattr(BLD, "request_build", lambda spec, kind, **k: b.specs.append(spec) or True); monkeypatch.setattr(RP, "main_failed", lambda why, key="": b.cards.append(why)); monkeypatch.setattr(RP, "_paused", lambda: "")
    _error("/x/whatifs/plainmod.py"); b.sig = BLD.fault_sig(open("last_error.txt").read()); b.had = lambda *days: core.store().append("Run_Log", [{"ts": ago(days=d), "message": f"repair attempt {b.sig} whatifs/plainmod.py"} for d in days]); return b

def test_a_fault_that_comes_back_is_repaired_again_and_the_builder_sees_the_earlier_repair(bot):
    bot.had(20); bot.prs = [pr(7)]; assert bot.RP.main() == 0; spec, = bot.specs
    assert "CAME BACK" in spec and "pull/7" in spec and "+new line 7" in spec and bot.sig in spec and len(spec) < 6000 and not bot.cards

def test_a_long_log_and_a_long_repair_leave_room_for_the_tag(bot):
    e = open("last_error.txt").read(); open("last_error.txt", "w").write("x" * 9000 + "\n" + e); bot.sig = BLD.fault_sig(open("last_error.txt").read()); bot.had(20); bot.prs = [pr(7), pr(5, days=40)]
    bot.RP.main(); spec, = bot.specs; assert bot.sig in spec[:6000] and "pull/5" in spec and "pull/7" in spec

def test_the_fourth_time_in_90_days_he_is_told_that_he_is_needed_and_for_what(bot):
    bot.had(70, 40, 20); bot.prs = [pr(9), pr(7, days=40), pr(5, days=70)]; bot.RP.main(); card, = bot.cards; assert not bot.specs and "three times in 90 days" in card and "you are needed" in card and all(f"pull/{n}" in card for n in (5, 7, 9))

def test_an_older_repair_no_longer_counts(bot): bot.had(100, 95, 20); bot.RP.main(); assert len(bot.specs) == 1 and not bot.cards

def test_one_on_its_way_is_waited_for(bot):
    bot.had(2); bot.RP.main(); assert not bot.specs and not bot.cards

def test_one_that_waits_for_his_merge_is_named(bot):
    bot.had(9); bot.prs = [pr(7, "OPEN", 9)]; bot.RP.main(); card, = bot.cards; assert not bot.specs and "waits for your Merge" in card and "pull/7" in card

def test_one_that_went_in_yesterday_and_did_not_hold_is_not_waited_for_a_week(bot):
    bot.had(2); bot.prs = [pr(7, days=1)]; bot.RP.main(); assert len(bot.specs) == 1
def test_a_job_that_began_before_the_merge_counts_for_nothing(bot):
    bot.had(2); bot.prs = [dict(pr(7), mergedAt=ago(hours=2))]; bot.RP.main(); assert not bot.specs and not bot.cards

def test_the_card_of_a_check_that_stops_the_films_counts_the_same_way(bot):
    err = open("last_error.txt").read(); bot.had(70, 40); assert not BLD.had_repair(err); bot.had(20); assert BLD.had_repair(err) and (BLD.BACK_MOST, BLD.BACK_DAYS) == (bot.RP.BACK_MOST, bot.RP.BACK_DAYS) == (3, 90)
