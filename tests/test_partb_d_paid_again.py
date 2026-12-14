"""TOOLS JOIN PART B, LIST D (D3) - an outside review (job 8, B1): a long video whose run died AFTER its final gate was finished again on the
retry, and the retry paid again for what the first pass had already bought: the stranger's look (mended by 0054c39: kept by the master's SHA-256),
both premium thumbnails (the main and the runner-up) and the picture judge of the final QC. MENDED: the first pass keeps its two thumbnails in
Drive and its final QC (with the master's SHA-256) on the Episodes row; a retry of the same film reads them - nothing is paid again.
One whole offline long video, made twice (slow). No keys, no network."""
import datetime as dt
from whatifs import core


def test_d3_a_retry_after_the_final_gate_pays_nothing_again(monkeypatch, setting):
    from tests.paid_calls import watch, FROZEN
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    from whatifs import manage as MG, episode as EP, publish as PUB, stranger as STRG
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    setting("ATMOSPHERE_MAX_OVERHEAD_PCT", "1000000")      # THE ONE PR M2 (13 Dec): the atmosphere's wall-clock switch held off for BOTH passes - on GitHub's slow runner it
                                                            # dropped the particles in the first pass only, the two masters differed and the retry paid again; machine speed never changes the film here
    monkeypatch.setattr(EP, "now_utc", lambda: FROZEN)
    looks = []; real_look = STRG.look
    monkeypatch.setattr(STRG, "look", lambda *a, **k: (looks.append(a[3]), real_look(*a, **k))[1])
    died = {"n": 0}; real_sha = PUB.spoken_sha
    def sha(*a, **k):                                                          # the runner dies once, after the final gate, before the upload
        if died["n"] == 0: died["n"] += 1; raise RuntimeError("planted: the runner died after the final gate")
        return real_sha(*a, **k)
    monkeypatch.setattr(PUB, "spoken_sha", sha)
    c = watch(monkeypatch)
    slot = (FROZEN + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    try: EP.produce(slot)
    except RuntimeError as e: assert "planted" in str(e)
    first = dict(c)
    assert first.get("image_premium") == 2 and first.get("vision") == 1 and looks, first                      # the first pass bought them once
    r = EP.produce(slot)
    again = {k: v - first.get(k, 0) for k, v in dict(c).items() if v - first.get(k, 0)}
    assert r.get("ok"), r
    assert not again.get("image_premium") and not again.get("vision") and len(looks) == 1, (again, looks)      # FAILED before: image_premium 2, vision 1
