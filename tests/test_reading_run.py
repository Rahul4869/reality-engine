import json, os
import pytest
from tools import reading_run as R


@pytest.fixture
def road(tmp_path, monkeypatch):
    from whatifs import core, governor as G
    was = core.S; cell = {"FILM_VOICES_FOR": "one"}; monkeypatch.setattr(core, "S", lambda k, *a: cell[k] if k in cell else was(k, *a))
    old = lambda card, inr: {"role": f"sample:{card}:voices:x", "inr": inr, "episode_id": "SMP1"}; rows = [old("voice-film-one-c3", 64.6), old("voice-film-one-c13", 136.4), old("voice-act-film1-a", 11.2), old("voice-film-two", 99), {"role": "llm", "inr": 999}]
    class Store:
        def rows(self, tab): return list(rows)
    monkeypatch.setattr(core, "store", lambda: Store()); monkeypatch.setattr(core, "flush_costs", lambda *a, **k: None); monkeypatch.setattr(G, "fits", lambda x, *a, **k: True); monkeypatch.setenv("GITHUB_RUN_ID", "77"); monkeypatch.delenv("GITHUB_RUN_ATTEMPT", raising=False)
    monkeypatch.setattr(core, "cost", lambda item, provider, units, usd, episode="", role="", **k: rows.append({"item": item, "episode_id": episode, "role": role, "usd": usd, "inr": usd * 118, **k}))
    texts = ["a secret " + "x" * (n - 9) for n in (104, 68, 307, 246)]; (tmp_path / "requests.json").write_text(json.dumps({"requests": [{"name": f"new{k}", "text": t} for k, t in enumerate(texts, 1)]})); said, asks = [], []
    def call(kind, text, **k): asks.append((kind, text, k)); return {"state": "paid", "usd": len(text) * 0.08 / 1000, "data": b"wav", "extra": {"timestamps": [1]}, "model": "m", "why": ""}
    return rows, said, asks, texts, lambda mode, c=call: R.main(mode, lambda *a: said.append(" ".join(map(str, a))), c, str(tmp_path), str(tmp_path / "out")), tmp_path, cell


def test_four_orders_once_booked_as_the_films_voice(road):
    rows, said, asks, texts, go, tmp, _cell = road
    assert go("dry") == 0 and not asks and go("paid") == 0 and [a[1] for a in asks] == texts and all(a[2] == {"voice": R.VOICE, "seed": R.SEED, "stability": 0.4} for a in asks)
    assert [(r["episode_id"], r["role"]) for r in rows[-4:]] == [("SMP77", f"sample:voice-film-one-c14:voices:new{k}") for k in (1, 2, 3, 4)] and len(os.listdir(tmp / "out" / "reading")) == 8
    assert go("paid") == 4 and len(asks) == 4 and "secret" not in " ".join(said), "a second start asks nobody, and no word of the story is said"


def test_the_stops_hold(road):
    rows, said, asks, _t, go, tmp, _cell = road; rows[1]["inr"] = 152.0
    assert go("paid") == 5 and not asks      # past the film's own 218
    rows[1]["inr"] = 0.0; rows[0]["inr"] = 0.0
    assert go("paid") == 5 and not asks      # the earlier cards were not read
    (tmp / "requests.json").write_text(json.dumps({"requests": [{"name": f"n{k}", "text": "x" * 300} for k in range(4)]})); assert go("paid") == 3 and not asks


def test_an_order_without_an_end_stops_the_rest_at_its_most(road):
    rows, said, asks, _t, go, _tmp, _cell = road; many = []
    def lost(kind, text, **k): many.append(text); return {"state": "unsettled", "usd": 0.04, "data": None, "extra": None, "model": "m", "why": "a secret"}
    assert go("paid", lost) == 1 and len(many) == 1 and rows[-1]["basis"] == "bound" and "secret" not in " ".join(said)


@pytest.mark.parametrize("names", ["", "two", None])
def test_the_desks_lock_is_honoured(road, names):
    _rows, _said, asks, _t, go, _tmp, cell = road; cell["FILM_VOICES_FOR"] = names
    assert go("paid") == 6 and go("dry") == 6 and not asks
