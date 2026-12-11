"""DUET job 8 review, finding B1: does a retry of a long video that died AFTER the final gate pay the stranger's look again?"""
import datetime as dt
from whatifs import core

def test_a_retry_after_the_final_gate_pays_the_stranger_again(monkeypatch, setting):
    from tests.paid_calls import watch, FROZEN
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    from whatifs import manage as MG, episode as EP, publish as PUB, stranger as STRG
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    monkeypatch.setattr(EP, "now_utc", lambda: FROZEN)
    looks = []; real_look = STRG.look
    monkeypatch.setattr(STRG, "look", lambda *a, **k: (looks.append(a[3]), real_look(*a, **k))[1])
    died = {"n": 0}; real_sha = PUB.spoken_sha
    def sha(*a, **k):
        if died["n"] == 0: died["n"] += 1; raise RuntimeError("planted: the runner died after the final gate")
        return real_sha(*a, **k)
    monkeypatch.setattr(PUB, "spoken_sha", sha)
    c = watch(monkeypatch)
    slot = (FROZEN + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    try: EP.produce(slot)
    except RuntimeError as e: assert "planted" in str(e)
    first = dict(c); n1 = len(looks)
    r = EP.produce(slot)
    second = {k: v - first.get(k, 0) for k, v in dict(c).items() if v - first.get(k, 0)}
    print("LOOKS", looks, "FIRST", first, "RETRY PAID", second, "R", {k: r.get(k) for k in ("ok", "held", "skipped")})
    assert n1 == 1, looks
    assert len(looks) == 1, f"the stranger's look was paid {len(looks)} times for one film: {looks}; retry paid {second}"
