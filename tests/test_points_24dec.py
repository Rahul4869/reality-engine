"""WHERE THE VIEWERS OF A STORY ARE (24 Dec 2026; help desk 4: held at seconds 1, 3 and 5, at the turn and at the end, and shares per 1,000 views). One request a day a film, the one that was made before. Fake mode, no keys."""
import datetime as dt, json
import pytest
from whatifs import core, lifetime as LIFE, storyshort as ST
from whatifs.storyshort import cast, first_list
from tests.test_lessons_24dec import pub, _on      # noqa: F401 - fixture

T = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)
CURVE = [[i / 100, round(1.2 - i * 0.008, 3)] for i in range(1, 101)]      # 1.192 at the first point, 0.4 at the last

class Ans:
    def __init__(s, rows): s.rows = rows
    def json(s): return {"rows": s.rows}

def test_five_points_come_out_of_the_one_request(monkeypatch):
    import requests
    from whatifs import publish as PB
    sent = []; monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(PB, "gheaders", lambda: {}); monkeypatch.setattr(requests, "get", lambda u, **k: sent.append(k["params"]) or Ans(CURVE))
    got = LIFE._points("v", T, 50.0, 30.0, T + dt.timedelta(days=5)); assert len(sent) == 1 and got == {"1": 99.3, "3": 96.6, "5": 94.0, "turn": [30, 60.4], "end": 33.6}, got
    assert "turn" not in LIFE._points("v", T, 50.0, 0, T) and set(LIFE._points("v", T, 4.0, 0, T)) == {"1", "3", "end"}      # no turn known, or a film shorter than the point: that point is not made up

@pytest.mark.parametrize("rows", [[], [[0.01, 0.0]]])
def test_no_curve_is_no_number(monkeypatch, rows):
    import requests
    from whatifs import publish as PB
    monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(PB, "gheaders", lambda: {}); monkeypatch.setattr(requests, "get", lambda u, **k: Ans(rows)); assert LIFE._points("v", T, 50.0, 30.0, T) == {}

def test_the_turn_is_the_beat_the_story_names(monkeypatch):
    monkeypatch.setattr(ST, "first_list", first_list); monkeypatch.setattr(ST, "cast", cast); assert len(ST.first_list()) == 16
    for st in ST.first_list(): k = st["mood"]["turn_beat"] or st["plant"]["pays"]; assert ST.turn_at(st) == round(sum(x["seconds"] for b in st["beats"][:k - 1] for x in b["shots"]) / ST.seconds(st), 4) and 0.4 < ST.turn_at(st) < 1, st["id"]

def test_the_row_keeps_them_and_the_writer_reads_them(monkeypatch):
    from whatifs import community as COM
    monkeypatch.setattr(COM, "fetch_comments", lambda *a, **k: []); pub("SH1", 2000, i=1); y = ST.views()["SH1"][0]
    r = next((x for x in core.store().rows("Lifetime") if x["yt_id"] == y), None); assert r is not None
    core.store().update("Lifetime", "yt_id", y, {"at3": "58", "held": json.dumps({"1": 88.2, "3": 58.0, "5": 50.4, "turn": [31, 41.0], "end": 33.3}), "days": json.dumps([[0, 1500, 1200, 900, 6, 2], [1, 500, 300, 200, 2, 0]])})
    w = ST.came_back(); assert "of 100 who began it 88 were there at second 1, 58 at second 3, 50 at second 5, 41 at the turn (about second 31), 33 at the end" in w and "4.0 shares per 1,000 views" in w, w

def test_a_film_whose_points_were_never_read_says_nothing_of_them(monkeypatch):
    from whatifs import community as COM
    monkeypatch.setattr(COM, "fetch_comments", lambda *a, **k: []); pub("SH1", 2000, i=1); assert "at the turn" not in ST.came_back()
