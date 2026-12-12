"""LONG L2 (COMPANY_AUDIT_L B2): a try that failed and whose slot has passed is adopted by the next slot's try - its checkpoint resumed, nothing it
bought bought again; its checkpoint is kept while it can still be used; an uploaded row (AF-L2) and the launch pair are never adopted. Fake mode."""
import datetime as dt, os, shutil
from whatifs import core, checkpoint as CK, episode as EP, manage as MG

FZ = dt.datetime(2026, 11, 4, 3, 15, 7, tzinfo=dt.timezone.utc)
def _t(h): return (FZ + dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
def _row(ep, slot, status="FAILED", notes="attempts=1", **kw): return dict({"episode_id": ep, "slot_et": slot, "status": status, "notes": notes, "assets": {"_ckpt_plan.zip": "x"}}, **kw)


def test_the_newest_failed_try_whose_slot_passed_is_adopted_and_no_other(monkeypatch, setting):
    monkeypatch.setattr(EP, "now_utc", lambda: FZ)
    st = core.store(); st.append("Episodes", [_row("EPA", _t(-30)), _row("EPB", _t(-20))])
    assert EP._adoptable()["episode_id"] == "EPB" and EP._resumable(_t(10))["episode_id"] == "EPB"          # the newest; the older one never
    st.append("Episodes", [_row("EPN", _t(-10), assets={})]); assert EP._adoptable()["episode_id"] == "EPB"      # a newer failed try that bought nothing is passed over
    for ch, why in (({"yt_id": "V1"}, "AF-L2: uploaded, never made twice"), ({"notes": "attempts=2"}, "two tries used"), ({"notes": "boom | moved=1 | attempts=1"}, "moved once already"),
                    ({"slot_et": _t(5)}, "its slot is still ahead")):
        st.update("Episodes", "episode_id", "EPB", dict({"yt_id": "", "notes": "attempts=1", "slot_et": _t(-20)}, **ch)); assert EP._adoptable() is None, why
    st.update("Episodes", "episode_id", "EPB", {"yt_id": "", "notes": "attempts=1", "slot_et": _t(-20)}); assert EP._adoptable()["episode_id"] == "EPB"
    setting("SALVO_FLAGSHIP", "EPB"); assert EP._adoptable() is None; setting("SALVO_FLAGSHIP", "")      # the launch pair keeps its own road
    st.append("Episodes", [_row("EPM", _t(100), status="SCHEDULED")]); assert EP._adoptable() is None     # a film made after it: the next try was made


def test_the_checkpoint_the_next_try_can_adopt_is_kept_and_the_others_are_cleared(monkeypatch):
    cleared = []; monkeypatch.setattr(CK, "clear", lambda ep: cleared.append(ep)); monkeypatch.setattr(MG, "_CK", CK)
    now = core.now_utc(); t = lambda h: (now + dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    eps = [_row("EPOLD", t(-60)), _row("EPNEW", t(-30))]
    MG.clean_dead_checkpoints(eps); assert cleared == ["EPOLD"], cleared                                   # the newest stays: the next try adopts it
    cleared.clear(); eps[1]["notes"] = "attempts=2"; MG.clean_dead_checkpoints(eps); assert cleared == ["EPOLD", "EPNEW"], cleared      # used up: cleared as before


def test_a_try_cut_by_the_clock_keeps_its_count_and_its_mark(monkeypatch):
    monkeypatch.setattr(MG, "audit_gate", lambda eps: (False, "stop here"))
    old = (core.now_utc() - dt.timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Episodes", [{"episode_id": "EPS", "slot_et": old, "status": "VISUALS", "notes": "x | moved=1 | attempts=2", "updated": old}])
    MG._produce_slot(core.store().rows("Episodes")); r = core.store().rows("Episodes")[0]
    assert r["status"] == "FAILED" and CK.attempts(r) == 2 and "moved=1" in r["notes"] and r["notes"].startswith("timed out"), r


def test_a_failed_try_is_resumed_in_the_next_slot_and_nothing_is_bought_twice(monkeypatch, setting):
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    from whatifs import room as ROOM, publish as PUB
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    clock = {"t": FZ}; monkeypatch.setattr(EP, "now_utc", lambda: clock["t"]); monkeypatch.setattr(MG, "now_utc", lambda: clock["t"])
    real = EP._assets; boom = {"n": 0}
    def flaky(*a, **k):
        boom["n"] += 1
        if boom["n"] == 1: raise RuntimeError("fal had a bad minute")
        return real(*a, **k)
    monkeypatch.setattr(EP, "_assets", flaky)
    try:
        r1 = EP.produce(_t(10)); assert not r1.get("ok")
    except RuntimeError: pass
    rows = core.store().rows("Episodes"); ep = rows[-1]["episode_id"]
    assert len(rows) == 1 and rows[0]["status"] == "FAILED" and CK.has(rows[0]) and CK.attempts(rows[0]) == 1
    clock["t"] = FZ + dt.timedelta(days=7); s2 = _t(24 * 7 + 10)                                     # a week on: the first slot has passed
    MG.clean_dead_checkpoints(core.store().rows("Episodes")); assert CK.has(core.store().rows("Episodes")[0]), "the checkpoint the next try adopts was deleted"
    monkeypatch.setattr(ROOM, "run_room", lambda *a, **k: (_ for _ in ()).throw(AssertionError("the AI writing was paid for again")))
    real_restore = CK.restore; cut = {"n": 0}
    def restore(*a, **k):                                                                        # the adopting try fails once too: the row keeps its mark
        cut["n"] += 1
        if cut["n"] == 1: raise RuntimeError("Drive had a bad minute")
        return real_restore(*a, **k)
    monkeypatch.setattr(CK, "restore", restore)
    try:
        r2 = EP.produce(s2); assert not r2.get("ok")
    except RuntimeError: pass
    row = core.store().rows("Episodes")[0]
    assert row["episode_id"] == ep and row["slot_et"] == s2 and row["status"] == "FAILED" and CK.attempts(row) == 1 and "moved=1" in row["notes"], row
    assert EP._adoptable() is None and EP._resumable(s2)["episode_id"] == ep                              # moved once: only its own new slot resumes it
    try: r3 = EP.produce(s2)
    finally: shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)
    rows = core.store().rows("Episodes")
    assert r3["ok"] and len(rows) == 1 and rows[0]["episode_id"] == ep and rows[0]["slot_et"] == s2 and rows[0]["status"] == "SCHEDULED", (r3, rows)
