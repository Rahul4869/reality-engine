"""The walk of the first film (31 Dec 2026): the end moves, a later day pays only for what is missing, the music leaves the check its room."""
from whatifs import flowplan as FP, paintalive as PA


def _film(monkeypatch, n=119):
    monkeypatch.setattr(FP, "flows", lambda x: True); monkeypatch.setattr(PA, "name_of", lambda x: x["n"]); monkeypatch.setattr(PA, "stands", lambda x: False)
    monkeypatch.setattr(PA, "span", lambda x, s: s); monkeypatch.setattr(PA, "grounds", lambda x: [({"pic": x["n"]}, 0.0)]); monkeypatch.setattr(PA, "beings", lambda x: []); monkeypatch.setattr(PA, "faces", lambda q: [q["pic"]])
    return {"plans": [{"n": f"v{k}", "secs": 4.3} for k in range(n)], "fields": {f"f{k}": {"pic": f"v{k}", "moment": True} for k in range(n)}}


def test_the_end_moves_and_what_is_left_out_stands_alone(monkeypatch):
    order = [int(r[1][1:]) for r in PA.wanted(_film(monkeypatch))]; assert sorted(order) == list(range(119))
    left = sorted(order[-19:]); assert max(left) < 104 and min(left) > 13      # neither the first minute nor the last
    assert all(b - a > 1 for a, b in zip(left, left[1:])), left


def test_only_what_is_missing_is_looked_at_and_paid(monkeypatch):
    f = _film(monkeypatch); had = {"views": {f"v{k}": {} for k in range(100)}}
    assert PA._lots(f) == 3 and PA._lots(f, had) == 1


def test_the_music_leaves_the_check_its_room(monkeypatch):
    from whatifs import comicfilm as CF, musicmade as MM
    asked = []; monkeypatch.setattr(CF, "_fits", lambda p, need, after: asked.append(need) or False); monkeypatch.setattr(PA, "_last_looks_inr", lambda sec=None: 40.0)
    p = {"id": "X", "seconds": 512.0, "music": {"n": 3, "pieces": [], "asked": {}, "usd": 0.0, "faults": []}}
    assert MM._buy(p, 0, {"secs": 171.0, "words": "w"}, ".", None, None) == "" and asked[0] >= 40.0


def test_a_film_whose_clips_were_asked_on_an_earlier_day_is_not_painted_again(monkeypatch):
    from whatifs import earlylook as EL
    monkeypatch.setattr(EL, "on", lambda: True); called = []
    monkeypatch.setattr(EL, "_look", lambda *a, **k: called.append(1), raising=False); monkeypatch.setattr(EL, "_step", lambda *a, **k: called.append(1), raising=False)
    p = {"id": "X", "alive_days": 1}; EL.step(p, {"painted": {"flow": {"scenes": []}, "shots": [1], "plans": [1]}}, {}, ".")
    assert not called and not p.get("early_done") and not p.get("early")
