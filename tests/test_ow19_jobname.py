"""The open rows, row 10c (23 Dec 2026): every payment's row says which workflow and which command paid it, so one made while paused is found in one look. Offline."""
from whatifs import core


def test_the_last_column_names_the_workflow_and_the_command(monkeypatch):
    assert core.TABS["Cost_Log"][-2:] == ["job", "usd"]                            # appended: his Sheet's old rows stay empty there; Job 67 part 7 put the row's own dollars after it, at the very end
    monkeypatch.setenv("GITHUB_WORKFLOW", "Pipeline"); monkeypatch.setitem(core.JOB, "name", "tick"); core.cost("tts", "fal", 1, 0.01, episode="SHJ1", role="x"); core.flush_costs()
    monkeypatch.delenv("GITHUB_WORKFLOW"); monkeypatch.setitem(core.JOB, "name", "produce"); core.cost("tts", "fal", 1, 0.01, episode="SHJ2"); core.flush_costs()
    got = {r["episode_id"]: r["job"] for r in core.store().rows("Cost_Log")}; assert got["SHJ1"] == "Pipeline: tick" and got["SHJ2"] == "by hand: produce"


def test_a_long_workflow_name_is_cut_and_never_stops_a_payment(monkeypatch):
    monkeypatch.setenv("GITHUB_WORKFLOW", "x" * 200); monkeypatch.setitem(core.JOB, "name", None); core.cost("tts", "fal", 1, 0.01, episode="SHJ3"); core.flush_costs()
    assert len(next(r for r in core.store().rows("Cost_Log") if r["episode_id"] == "SHJ3")["job"]) <= 60


def test_every_check_of_a_short_has_plain_words_on_its_card():
    from whatifs import contract as CON, specials as SP
    names = [f[0] for f in CON.FEATURES if f[1] in ("short", "short_file")] + ["short_words"]      # the free word check (wordcheck.py) names itself so on a held row
    assert not [n for n in names if n not in SP.SHORT_CHECK_WORDS]
