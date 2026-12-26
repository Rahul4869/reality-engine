"""Tests for protection rules that no existing test noticed when broken (mutation audit on 882f4503, WI_FAKE=1)."""
import datetime as dt
import pytest
from whatifs import builds, comicwrite as CW, core, release as REL

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 26, 12, 0, tzinfo=UTC)


def test_rule_02_best_reuses_saved_choice_without_remaking_other_versions(tmp_path):
    """Rule #2 (whatifs/comicwrite.py:772): once choose_<what> is saved in Book, best() returns the winning version without calling make() for every other version."""
    book = CW.Book(str(tmp_path / "book"))
    purse = CW.Purse("EP_SEEN_02", stop=240.0)
    book.get("choose_hook", purse, lambda: {"won": 2, "reads": []})
    called = []

    def make(k, prev):
        called.append(k)
        return {"v": k}

    out = CW.best("hook", 3, make, lambda v: str(v), purse, lambda *a, **k: ("", 0.0), book)
    assert out == {"v": 2}
    assert called == [2], f"best() remade non-winning versions instead of reusing saved choice: {called}"


def test_rule_23_release_claim_refuses_while_another_run_is_sending():
    """Rule #23 (whatifs/release.py:447): _claim() itself refuses to claim a Short and leaves the active SENDING mark untouched when another run is already sending it."""
    sid = "SH_SEEN_23"
    other_note = REL._stamp("other-run-12345678")
    now = core.now_utc()      # the note carries the real minute, so the claim is asked at the real minute too
    REL._save(sid, "youtube", now - dt.timedelta(minutes=5), state=REL.SENDING, sha="deadbeef", note=other_note)

    mark, have = REL._claim(sid, "deadbeef", now)
    assert mark is None, f"_claim() claimed a Short already being sent by another run: mark={mark!r}"
    assert REL._fresh(sid)["youtube"]["note"] == other_note


def test_rule_36_repair_look_never_returns_go_for_a_red_repair_pr(monkeypatch, setting):
    """Rule #36 (whatifs/builds.py:990): a waiting repair PR with red checks returns 'card' (never 'go') and repairs_in() opens a manual Merge card instead of merging it."""
    setting("AUTO_MERGE_REPAIRS", "TRUE")
    setting("PAUSED", "FALSE")
    pr_num = "9876"
    monkeypatch.setattr(builds, "pr_state", lambda n: {
        "state": "open", "merged": False, "cross": False, "checks": "red", "head": "abc123", "files": 1,
    })

    do, why, sig = builds._repair_look(pr_num, {}, NOW)
    assert do == "card" and "check failed" in why and sig == "", (do, why, sig)

    merged, cards = [], []
    builds._live_put({"waits": {pr_num: core.iso(NOW)}, "went": {}})
    monkeypatch.setattr(builds, "merge_pr", lambda n, *a, **k: (merged.append(n), (True, "ok"))[1])
    monkeypatch.setattr(builds, "_merge_card", lambda n, kind, note="": cards.append((n, kind, note)))
    builds.repairs_in(NOW)
    assert merged == [], f"repairs_in() tried to merge a red repair PR: {merged}"
    assert len(cards) == 1 and cards[0][0] == pr_num and "check failed" in cards[0][2], cards


@pytest.mark.parametrize("bad", ["#REF!", "#VALUE!", "maybe"])
def test_rule_38_core_S_treats_unreadable_paused_cell_as_paused(setting, bad):
    """Rule #38 (whatifs/core.py:2257): core.S('PAUSED', bool) fails closed (True) when PAUSED holds an unreadable value."""
    setting("PAUSED", bad)
    core._settings_cache = None
    assert core.S("PAUSED", bool) is True
