"""T22 of the mends plan (F65), as the desk settled it on 18 Dec (reader 2's runs): the money door before the plan is guarded already
(tests/test_v12_money.py, tests/test_audit_15dec.py); this file adds the one guard that was missing - a Short whose FINISHED FILE fails a check the
file mend cannot mend is held at its file (FILE_HELD), its place is owed to the month, and he gets one row that asks nothing. Green on the code as
it is; switching the hold off (`if gf is not None and not gf["ok"]:` in shorts2.run made `if False:`) turns it red. Fake mode only."""
import datetime as dt

from whatifs import contract as CON, core, makeup as MU, notify as NT, publish as PUB, shorts2 as SH

NOW = dt.datetime(2026, 12, 16, 6, 0, tzinfo=dt.timezone.utc)


def test_a_file_the_gate_fails_is_file_held_and_its_place_owed(monkeypatch, setting):
    from tests.conftest import OLD_CLIPS, OLD_MOTION
    for c in list(OLD_CLIPS) + list(OLD_MOTION): setting(c, core.DEFAULTS[c][0])
    setting("SHORTS_REVIEW_FIRST_N", "0")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    core.store().append("Premise_Bench", [{"bench_id": "B0", "premise": "What if the Moon left tonight?", "headline": "What if the Moon left tonight?",
                                           "family": "", "ptype": "collective", "status": "READY", "claude_score": 9, "gemini_score": 9, "combined": 9,
                                           "added": core.iso()}])
    assert "short_sound" not in SH.FILE_MEND_CHECKS                      # a check the file mend cannot mend
    real = CON.run
    def run(stage, ctx, ep, *a, **k):
        r = real(stage, ctx, ep, *a, **k)
        if stage == "short_file": r = dict(r, ok=False, failed=list(r.get("failed") or []) + [("short_sound", "no sound in its first frame")])
        return r
    monkeypatch.setattr(CON, "run", run)
    sid = "SH202612160631"; SH.run(force=True, now=NOW, episode_id=sid)
    row = [r for r in core.store().rows("Specials") if r.get("id") == sid]
    assert len(row) == 1 and SH._made(row[0]) and SH._file_held(row[0]) and not row[0].get("yt_id"), row
    assert MU.short_lost(NOW.strftime("%Y-%m")) == 1 and MU.short_made(NOW.strftime("%Y-%m")) == 0
    held = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"special|{sid}"]
    assert len(held) == 1 and "it is not posted" in str(held[0].get("text") or ""), held
