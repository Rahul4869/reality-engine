"""T21 (F53, plan 18 Dec v3.1): a bookkeeping raise never loses a paid Short. After make() the Short is paid for; its footage archive (LAD.keep),
its brain tag (BR.tag), its forecast (BR.forecast), its dashboard picture (dash.put_thumb) and its ladder step (LAD.enter) are bookkeeping. Before,
each ran bare inside run()'s try: a raise there wrote the paid Short FAILED (run's except), or - after its row was put made - skipped its
hand-over, so it was never handed to Publishing nor held. Each case: one real offline Short, the one call raising as a Sheet write does."""
import datetime as dt
import pytest
from whatifs import core, shorts2 as SH, ladder as LAD, publish as PUB, notify as NT

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 16, 6, 0, tzinfo=UTC)          # a Wednesday (as tests/test_v12_release.py)

def _shipped_cells(setting):
    from tests.conftest import OLD_CLIPS, OLD_MOTION
    for k in list(OLD_CLIPS) + list(OLD_MOTION): setting(k, core.DEFAULTS[k][0])      # the file gate runs and passes (tests/test_v12_release.py K1)

def _bench(premise):
    core.store().append("Premise_Bench", [{"bench_id": "B0", "premise": premise, "headline": premise, "family": "", "ptype": "collective", "status": "READY",
                                           "claude_score": 9, "gemini_score": 9, "combined": 9, "added": core.iso()}])

@pytest.mark.parametrize("mod, name, i", [("brain", "tag", 1), ("brain", "forecast", 2), ("ladder", "keep", 3), ("dash", "put_thumb", 4), ("ladder", "enter", 5)])
def test_a_bookkeeping_raise_keeps_the_made_short(monkeypatch, setting, mod, name, i):
    import importlib
    sid = f"SH20261216060{i}"
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    _shipped_cells(setting); setting("SHORTS_REVIEW_FIRST_N", "0"); _bench("What if the Moon left tonight?")
    handed = []; real_hand = SH._hand_over
    monkeypatch.setattr(SH, "_hand_over", lambda rec, *a, **k: handed.append(rec["id"]) or real_hand(rec, *a, **k))
    logs = []; real_log = SH.log
    monkeypatch.setattr(SH, "log", lambda msg, *a, **k: logs.append((str(msg), a[0] if a else k.get("level", ""))) or real_log(msg, *a, **k))
    monkeypatch.setattr(importlib.import_module("whatifs." + mod), name, lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the Sheet hiccuped")))
    r = SH.run(force=True, now=NOW, episode_id=sid)
    rows = [x for x in core.store().rows("Specials") if x.get("id") == sid]
    assert len(rows) == 1, rows
    row = rows[0]
    assert not str(row.get("status") or "").startswith("FAILED"), (name, row.get("status"))          # RED before T21: "FAILED (the Sheet hiccuped)" - run's except
    assert r["ok"] and SH._made(row) and row.get("sha") and str(row.get("file") or "").startswith("drive:"), (name, r, row)      # made, and its master kept in Drive
    assert handed == [sid], (name, handed, row.get("status"))                                         # RED before T21 (LAD.enter): made, but never handed over
    assert [m for m, lv in logs if "the Short is kept" in m and lv == "WARN" and "the Sheet hiccuped" in m], (name, logs[-6:])
    if name == "keep": assert LAD.row(sid) and not LAD.row(sid).get("footage") and "footage not kept" in LAD.row(sid)["note"]      # no archive: the ladder says so
    if name != "enter": assert LAD.row(sid)                                                            # every other raise: the Short still takes its ladder step
