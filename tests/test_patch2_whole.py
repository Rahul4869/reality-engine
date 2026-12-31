"""PATCH2 T4 and E6 (v) - whole calls in place of source pins: the script gate's three roads (written once more, the base card, a pair's own card), the
functions one whole production really calls under its department runs, and the atmosphere timing tool making its video. Fake mode, no keys, no network."""
import datetime as dt, os, shutil
import pytest
from whatifs import core, contract as CON, episode as EP, manage as MG


def _start(monkeypatch, setting):
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")

def _slot(h): return (core.now_utc() + dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")

def _made(ep, slot_h=10):
    """One EP.produce of a fixed id (the fake pipeline is seeded by it); its work folder never stays behind."""
    try: return EP.produce(_slot(slot_h), episode_id=ep)
    finally: shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)

def _row(ep): return next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep)


# ------------------------------------------------------------------ E6 (v): the atmosphere timing tool makes its video
def test_the_atmosphere_timing_tool_makes_its_video(monkeypatch):
    """tools/perf_atmosphere.py went to EP.produce on a fresh Sheet with the ladder on: no video, then an IndexError. One call of its own function."""
    from tools import perf_atmosphere as PA
    import whatifs.voice as V
    monkeypatch.setattr(V, "KokoroBackend", V.KokoroBackend); monkeypatch.setattr(EP, "now_utc", EP.now_utc); monkeypatch.setattr(core, "_store", core._store)      # the tool sets all three: put back after the test
    try: out = PA.episode_minutes("FALSE")
    finally: shutil.rmtree(os.path.join(core.WORK, "EP202611040315"), ignore_errors=True); core._settings_cache = None
    assert out["ok"] is True and out["produce_min"] > 0, out

# ------------------------------------------------------------------ T4 P4: the script gate's three roads, by whole calls
def _seat_gate(monkeypatch, setting, rewrite=None):
    """A production whose script the viewer's seat holds (check viewer_promise planted FAIL), the repair loop on; what RP.rewrite and CON.owner_card were asked."""
    from whatifs.org import repairs as RP
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE"); _start(monkeypatch, setting)
    monkeypatch.setattr(CON, "FEATURES", [(f[0], f[1], (lambda ctx: (CON.FAIL, "planted")), *f[3:]) if f[0] == "viewer_promise" else f for f in CON.FEATURES])
    seen = {"rewrite": [], "card": []}; real_rw, real_card = RP.rewrite, CON.owner_card
    monkeypatch.setattr(RP, "rewrite", lambda ep, slot, failed, est=0.0: (seen["rewrite"].append([f for f, _ in failed]), real_rw(ep, slot, failed, est) if rewrite is None else rewrite)[1])
    monkeypatch.setattr(CON, "owner_card", lambda ep, stage, failed, extra="", **k: (seen["card"].append((stage, extra, dict(k))), real_card(ep, stage, failed, extra, **k))[1])
    return seen

def test_a_script_the_viewers_seat_holds_is_written_once_more_before_any_card(monkeypatch, setting):
    seen = _seat_gate(monkeypatch, setting); ep = "EP209904010900"; r = _made(ep)
    assert r.get("ok") is False and r.get("skipped") == "rewrite" and r["problems"] == ["contract:viewer_promise"], r
    assert seen["rewrite"] == [["viewer_promise"]] and seen["card"] == [], seen
    assert _row(ep)["status"] == "DROPPED", _row(ep)

def test_a_script_that_is_not_written_again_gets_the_base_card_with_its_rewrite_answer(monkeypatch, setting):
    seen = _seat_gate(monkeypatch, setting, rewrite=False); ep = "EP209904020900"; r = _made(ep)
    assert r.get("held") is True and r["problems"] == ["contract:viewer_promise"], r
    assert seen["rewrite"] == [["viewer_promise"]] and seen["card"] == [("script", "No picture money was spent.", {"rewrite": True})], seen
    assert _row(ep)["status"] == "HOLD_QC", _row(ep)

def test_a_pair_video_keeps_the_salvos_own_card_and_is_never_dropped_for_a_rewrite(monkeypatch, setting):
    from whatifs.org import salvo as SAL
    seen = _seat_gate(monkeypatch, setting); ep = "EP209904030900"
    monkeypatch.setattr(SAL, "hold_card", lambda d: ("a pair's own card", "written again by itself", 24.0))
    r = _made(ep)
    assert r.get("held") is True and r["problems"] == ["contract:viewer_promise"], r
    assert seen["rewrite"] == [] and seen["card"] == [("script", "a pair's own card", {"default": "written again by itself", "expires_h": 24.0})], seen

# ------------------------------------------------------------------ T4 P5: the wrapped functions really run
def test_one_whole_production_really_calls_every_function_its_runs_wrap(monkeypatch, setting):
    _start(monkeypatch, setting); seen = []
    def spy(obj, name, label=None):
        real = getattr(obj, name)
        def w(*a, **k): seen.append(label or name); return real(*a, **k)
        monkeypatch.setattr(obj, name, w)
    spy(EP.ROOM, "run_room"); spy(EP, "narrate"); spy(EP.ROOM, "package"); spy(EP.ROOM, "plan_shots"); spy(EP, "_assets"); spy(EP.Job, "render_all"); spy(EP.PUB, "yt_upload")
    real_run = CON.run
    monkeypatch.setattr(CON, "run", lambda stage, *a, **k: (seen.append("gate:" + str(stage)), real_run(stage, *a, **k))[1])
    ep = "EP209904040900"; r = _made(ep)
    assert r.get("ok") and r.get("episode") == ep, r
    want = {"run_room", "narrate", "package", "plan_shots", "_assets", "render_all", "yt_upload", "gate:script", "gate:final"}
    assert want <= set(seen), sorted(want - set(seen))
