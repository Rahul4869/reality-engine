"""LONG L3 (COMPANY_AUDIT_L B3): the checkpoint is saved as each paid clip returns - a job cut after one clip resumes without buying that clip again.
Fake mode, no keys, no network."""
import datetime as dt, os, shutil, threading
from whatifs import core, checkpoint as CK, episode as EP, manage as MG, media as M


class Cut(BaseException):
    """The runner killing the job (not an error the code may catch)."""


def test_a_job_cut_after_one_clip_never_buys_that_clip_again(monkeypatch):
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    fz = dt.datetime(2026, 11, 4, 3, 15, 7, tzinfo=dt.timezone.utc); monkeypatch.setattr(EP, "now_utc", lambda: fz)
    slot = (fz + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    real_anim, real_save = M.animate, CK.save
    run = {"n": 1, "bought": {1: [], 2: []}, "first": None}; saved = threading.Event(); lock = threading.Lock()
    def save(out, ep, stage, state=None):
        r = real_save(out, ep, stage, state)
        if stage == "assets" and run["first"] and run["first"] in ((state or {}).get("assets.json") or {}).get("clips", {}).values(): saved.set()
        return r
    def animate(image_url, image_path, prompt, path, episode, **k):
        with lock:
            first = run["n"] == 1 and run["first"] is None
            if first: run["first"] = os.path.basename(path)
        if run["n"] == 1 and not first:
            saved.wait(20); raise Cut("the job was cut after its first clip")                         # the runner stops the job once one clip has come back
        run["bought"][run["n"]].append(os.path.basename(path)); return real_anim(image_url, image_path, prompt, path, episode, **k)
    monkeypatch.setattr(M, "animate", animate); monkeypatch.setattr(CK, "save", save)
    ep = "EP" + fz.strftime("%Y%m%d%H%M")
    try:
        try: EP.produce(slot); assert False, "the cut did not stop the job"
        except Cut: pass
        assert [e["episode_id"] for e in core.store().rows("Episodes")] == [ep] and run["bought"][1] == [run["first"]], run
        core.store().update("Episodes", "episode_id", ep, {"status": "FAILED", "notes": "timed out | attempts=1"})      # the tick's 6-hour rule after a cut job
        run["n"] = 2; r = EP.produce(slot)
    finally: shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)
    assert r["ok"] and run["bought"][2], (r, run)
    assert run["first"] not in run["bought"][2], f"the clip that came back before the cut was bought again: {run}"
