"""The bought stand-in names and seeds by the shot, never by whichever thread asks first; and a picture the camera moves takes the move its shot asks for, not a shake."""
import json, os
from whatifs import sellers as SL, storylayer as LAY, storypics as SP, storyshort as ST, storytake as TK


def test_a_standin_buy_is_named_and_seeded_by_its_own_key_not_the_order_of_others(tmp_path, monkeypatch):
    seen = {}
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, _half=False, model=None):
        seen[os.path.basename(path)] = seed
        with open(path, "wb") as f: f.write(b"x")
        return path
    monkeypatch.setattr(SL, "buy", buy)
    ep = "SHDET1"
    def run(order):
        seen.clear(); m = SP.StandIn(ep, str(tmp_path)); m.bought.clear()
        for k in order: m._buy("pic_google", k, "a picture", "png", p=1.0)
        return dict(seen)
    try:
        one = run((1, 2)); two = run((2, 1))
        assert one == two == {"bought_1_1.png": f"{ep}|1|1", "bought_2_1.png": f"{ep}|2|1"}
        again = run((1, 1))
        assert again == {"bought_1_1.png": f"{ep}|1|1", "bought_1_2.png": f"{ep}|1|2"}
    finally: SP._FILM.pop(ep, None)


def test_a_picture_takes_the_quick_push_its_shot_asks_for_not_a_jolt_shake(tmp_path, monkeypatch):
    with open(os.path.join(os.path.dirname(ST.__file__), "data", "story", "first", "invisible.json"), encoding="utf-8") as f: st = ST.read(json.load(f))
    x = ST.shots(st)[12]
    assert x["camera"] == "one jolt, quick push" and x["move"] == "quick push"
    got = {}
    def film(cfg, *a):
        got["view"] = cfg["view"]; return a[-1]
    monkeypatch.setattr(TK, "_run", lambda *a: None); monkeypatch.setattr(TK, "view", lambda *a, **k: {"at": [0.5, 0.5], "zoom": 1.2}); monkeypatch.setattr(LAY, "film", film)
    TK.taken(x, None, "picture.png", str(tmp_path / "shot.mp4"), x["seconds"])
    view = got["view"]
    assert len(view) == 2 and view[-1]["zoom"] > view[0]["zoom"] and view[-1]["at"] != view[0]["at"], view


def test_a_shot_that_asks_for_a_shake_keeps_its_shake():
    way = TK.moves("shake, one hard jolt", {"at": [0.5, 0.5], "zoom": 1.0}, 1.8)
    assert len(way) > 2 and way[-1]["zoom"] == way[0]["zoom"]
