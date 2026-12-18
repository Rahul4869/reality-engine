"""Job 26 T18 (F48): in a pause no paid job starts - every special kind and `produce <slot>` print "paused - nothing to do" and buy nothing,
unless he starts it by hand with --force. Fake mode."""
import sys
from whatifs import cli, core, specials as SP, shorts2 as SH2, spinoff as SPO, episode as EP


def _plant(monkeypatch):
    ran = []
    monkeypatch.setattr(SP, "run", lambda *a, **k: ran.append(("special", k.get("kind"))) or "made")
    monkeypatch.setattr(SH2, "run", lambda *a, **k: ran.append(("short",)) or {"ok": False})
    monkeypatch.setattr(SPO, "run", lambda *a, **k: ran.append(("casefiles",)) or {})
    monkeypatch.setattr(SPO, "compile_month", lambda *a, **k: ran.append(("compilation",)) or {})
    monkeypatch.setattr(EP, "produce", lambda slot: ran.append(("produce", slot)) or {"ok": False})
    for f in ("research_catch_up", "council_catch_up", "strategy_catch_up", "learning_catch_up"):
        monkeypatch.setattr(cli, f, lambda *a, **k: ran.append((f,)))
    return ran


def _run(monkeypatch, capsys, *argv):
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", *argv]); cli.main()
    return capsys.readouterr().out


def test_a_dispatched_paid_kind_in_a_pause_buys_nothing(setting, monkeypatch, capsys):
    ran = _plant(monkeypatch); setting("PAUSED", "TRUE")
    cost0 = len(core.store().rows("Cost_Log"))
    for argv in (("special", "--kind", "short"), ("special", "--kind", "short", "--skip-wait"), ("special", "--kind", "special"), ("special", "--kind", "cast_intro"),
                 ("special", "--kind", "casefiles"), ("special", "--kind", "compilation"), ("special", "--kind", "special", "--if-due"), ("produce", "2026-12-19T13:30:00Z")):
        out = _run(monkeypatch, capsys, *argv)
        assert "paused - nothing to do" in out, (argv, out)
    assert ran == [], ran
    assert len(core.store().rows("Cost_Log")) == cost0


def test_a_hand_run_with_force_still_runs_in_a_pause(setting, monkeypatch, capsys):
    ran = _plant(monkeypatch); setting("PAUSED", "TRUE")
    _run(monkeypatch, capsys, "special", "--kind", "short", "--force")
    _run(monkeypatch, capsys, "produce", "2026-12-19T13:30:00Z", "--force")
    assert ("short",) in ran and ("produce", "2026-12-19T13:30:00Z") in ran, ran
    setting("PAUSED", "FALSE"); ran.clear()                                                     # guard: unpaused, the jobs run as before
    _run(monkeypatch, capsys, "special", "--kind", "short"); _run(monkeypatch, capsys, "produce", "2026-12-19T13:30:00Z")
    assert ("short",) in ran and ("produce", "2026-12-19T13:30:00Z") in ran, ran
