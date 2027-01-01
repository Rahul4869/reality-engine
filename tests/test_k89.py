"""K89: a better painter is tried and taken by the pipeline itself (offline, fake seller, drawn pictures)."""
import datetime as dt
import json
import os

import numpy as np
import pytest
from PIL import Image

from whatifs import cellmoves as CM
from whatifs import core
from whatifs import newpainter as NP
from whatifs import owner_view as OV
from whatifs import samplekinds as SK


def _draw_pic(path, colour, marker=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    arr = np.full((64, 96, 3), colour, dtype=np.uint8)
    if marker == "circle":
        yy, xx = np.mgrid[0:64, 0:96]
        m = (xx - 48) ** 2 + (yy - 32) ** 2 <= 16 ** 2
        arr[m] = (240, 210, 120)
    Image.fromarray(arr, "RGB").save(path, "PNG")
    return path


def _orders(tmp_path):
    ref = _draw_pic(str(tmp_path / "ref.png"), (40, 60, 80), "circle")
    o1 = {"name": "crowd", "kind": "figure", "people": 4, "text": "four round-headed friends in the yard", "refs": [ref], "old_path": _draw_pic(str(tmp_path / "old1.png"), (90, 90, 120))}
    o2 = {"name": "climax", "kind": "place", "moment": True, "people": 2, "text": "great lightning storm over the bridge", "refs": [ref], "old_path": _draw_pic(str(tmp_path / "old2.png"), (70, 80, 110))}
    o3 = {"name": "sign", "kind": "things", "people": 0, "text": "hand holding a painted sign with letters OPEN", "refs": [ref], "old_path": _draw_pic(str(tmp_path / "old3.png"), (100, 95, 90))}
    return [o1, o2, o3]


def _seed_store(monkeypatch, settings=None, notes=None):
    vals = {
        "NEW_PAINTER_ON": "TRUE",
        "NEW_PAINTER_INR": "60",
        "NEW_PAINTER_STATE": "{}",
        "NEWEST_NOTES": json.dumps(notes or []),
        "USD_INR": "90",
        "PAINT_SHEET_KIND": "pic_google_wide2k",
    }
    if settings:
        vals.update(settings)
    monkeypatch.setattr(core, "S", lambda k, cast=str: (
        (vals.get(k, "FALSE").upper() == "TRUE") if cast is bool else
        float(vals.get(k, "0") or 0) if cast is float else
        int(float(vals.get(k, "0") or 0)) if cast is int else
        str(vals.get(k, ""))
    ))
    def _set(k, v):
        vals[k] = str(v)
    monkeypatch.setattr(core, "set_setting", _set)
    monkeypatch.setattr(NP, "S", core.S)
    monkeypatch.setattr(NP, "set_setting", _set)
    from whatifs import enddates as ED
    monkeypatch.setattr(ED, "S", core.S)
    monkeypatch.setattr(ED, "set_setting", _set)
    return vals


def _now(y=2027, m=2, d=10):
    return dt.datetime(y, m, d, 10, 0, tzinfo=dt.timezone.utc)


def _cand_entry(mid="gemini-nano-banana-4", usd=0.054, date="2027-02-05"):
    return {"mid": mid, "endpoint_id": mid, "provider": "google", "category": "image-to-image", "date": date, "unit_price": usd, "unit": "image"}


def _better_judge_reply(look_a_is_old):
    # New wins all 4 criteria in every look; sides swapped on pass 2.
    winner = "B" if look_a_is_old else "A"
    return {"people": winner, "deed": winner, "depth": winner, "hands_letters": winner}


def test_cells_and_registry_defaults():
    assert core.DEFAULTS["NEW_PAINTER_ON"][0] == "TRUE"
    assert core.DEFAULTS["NEW_PAINTER_INR"][0] == "60"
    with open(os.path.join(os.path.dirname(__file__), "data", "standards.json"), encoding="ascii") as f:
        book = json.load(f)["cells"]
    assert book["NEW_PAINTER_ON"][-1] == CM.sign("TRUE")
    assert book["NEW_PAINTER_INR"][-1] == CM.sign("60")
    assert book["NEW_PAINTER_STATE"][-1] == CM.sign("{}")
    with open(os.path.join(os.path.dirname(__file__), "..", "whatifs", "data", "decided_no_trace.json"), encoding="utf-8") as f:
        dnt = json.load(f)
    assert "NEW_PAINTER_ON" in dnt


def test_no_candidate(monkeypatch):
    _seed_store(monkeypatch)
    # Different family (fal/flux, openai, voice) and old id ignored -> None.
    items = [
        {"mid": "fal-ai/flux/pro", "provider": "fal", "category": "text-to-image", "date": "2027-02-01", "unit_price": 0.04, "unit": "image"},
        {"mid": "gemini-nano-banana-3", "provider": "google", "category": "image-to-image", "date": "2026-12-01", "unit_price": 0.05, "unit": "image"},
        {"mid": "gemini-tts-4", "provider": "google", "category": "text-to-speech", "date": "2027-02-01", "unit_price": 0.02, "unit": "second"},
    ]
    assert NP.candidate(list_fn=lambda: items, now=_now(), half_painted=False, room_inr=1000, film_inr=300) is None
    # Empty list -> None.
    assert NP.candidate(list_fn=lambda: [], now=_now(), half_painted=False, room_inr=1000, film_inr=300) is None


def test_too_dear_and_trial_cost_cap(monkeypatch, tmp_path):
    _seed_store(monkeypatch, {"USD_INR": "90"})
    # Today's sheet model price is $0.0504 (or $0.09 bound); >10% above base -> rejected as candidate.
    dear = [_cand_entry("gemini-nano-banana-4", usd=0.12)]
    assert NP.candidate(list_fn=lambda: dear, current_usd=0.09, now=_now(), half_painted=False, room_inr=2000, film_inr=300) is None
    # Unknown price -> rejected.
    unknown = [_cand_entry("gemini-nano-banana-4", usd="")]
    assert NP.candidate(list_fn=lambda: unknown, current_usd=0.09, now=_now(), half_painted=False, room_inr=2000, film_inr=300) is None
    # Trial cost cap: Rs 60 max; 3 orders at $0.25 * 90 = Rs 67.50 -> refused, send never called.
    sent = []
    res = NP.run_trial(
        _cand_entry("gemini-nano-banana-4", usd=0.25),
        orders=_orders(tmp_path),
        send=lambda mid, text, refs, out_path: sent.append(mid),
        now=_now(),
        room_inr=2000,
    )
    assert not res["ok"] and res["why"] == "over_cap"
    assert sent == []


def test_half_painted_film(monkeypatch):
    _seed_store(monkeypatch)
    items = [_cand_entry("gemini-nano-banana-4", usd=0.09)]
    assert NP.candidate(list_fn=lambda: items, current_usd=0.09, now=_now(), half_painted=True, room_inr=2000, film_inr=300) is None


def test_poor_month(monkeypatch):
    _seed_store(monkeypatch)
    items = [_cand_entry("gemini-nano-banana-4", usd=0.09)]
    # Room 500 < 2 * 300 = 600 -> never in a poor month.
    assert NP.candidate(list_fn=lambda: items, current_usd=0.09, now=_now(), half_painted=False, room_inr=500, film_inr=300) is None
    # Exactly 2 * 300 = 600 -> allowed.
    c = NP.candidate(list_fn=lambda: items, current_usd=0.09, now=_now(), half_painted=False, room_inr=600, film_inr=300)
    assert c is not None and c["mid"] == "gemini-nano-banana-4"


def test_better_and_taken(monkeypatch, tmp_path):
    vals = _seed_store(monkeypatch, {"USD_INR": "90"})
    orders = _orders(tmp_path)
    sent = []

    def fake_send(mid, text, refs, out_path):
        sent.append((mid, text, list(refs)))
        return _draw_pic(out_path, (130, 150, 190), "circle")

    seen_sides = []

    def fake_judge(pair_name, img_a, img_b):
        # Pass 1 has old_path on side A; pass 2 has new_path on side A.
        a_is_old = os.path.basename(img_a).startswith("old")
        seen_sides.append((pair_name, a_is_old))
        return _better_judge_reply(a_is_old)

    out = NP.maybe_run(
        list_fn=lambda: [_cand_entry("gemini-nano-banana-4", usd=0.095)],
        current_usd=0.09,
        orders=orders,
        send=fake_send,
        judge=fake_judge,
        now=_now(2027, 2, 10),
        half_painted=False,
        room_inr=2000,
        film_inr=300,
        work_dir=str(tmp_path / "trial"),
    )
    assert out["status"] == "taken"
    assert len(sent) == 3
    assert all(m == "gemini-nano-banana-4" for m, _, _ in sent)
    # Every order sent word for word with the same reference pictures.
    assert [t for _, t, _ in sent] == [o["text"] for o in orders]
    assert [r for _, _, r in sent] == [o["refs"] for o in orders]
    # Judge saw 3 pairs x 2 passes = 6 looks, sides flipped!
    assert len(seen_sides) == 6
    for nm in ("crowd", "climax", "sign"):
        sides = [a_old for n, a_old in seen_sides if n == nm]
        assert sides == [True, False]
    # State keeps old id named in the store, probation = 2 films, monthly note + dashboard line set.
    st = json.loads(vals["NEW_PAINTER_STATE"])
    assert st["active"] == "gemini-nano-banana-4"
    assert st["old"] == "gemini-nano-banana-3"
    assert st["probation_left"] == 2
    assert NP.active_model("gemini-nano-banana-3") == "gemini-nano-banana-4"
    assert NP.dashboard_line()
    notes = json.loads(vals["NEWEST_NOTES"])
    assert any("gemini-nano-banana-4" in n["text"] for n in notes)
    # At most one trial in a calendar month.
    assert NP.candidate(list_fn=lambda: [_cand_entry("gemini-nano-banana-5", usd=0.09)], current_usd=0.09, now=_now(2027, 2, 20), half_painted=False, room_inr=2000, film_inr=300) is None
    # Narrator's voice is never changed by this road.
    assert NP.active_model("gemini-2.5-pro-preview-tts", kind="voice_google") == "gemini-2.5-pro-preview-tts"


def test_worse_on_people_and_refused_for_180_days(monkeypatch, tmp_path):
    vals = _seed_store(monkeypatch, {"USD_INR": "90"})
    orders = _orders(tmp_path)

    def fake_send(mid, text, refs, out_path):
        return _draw_pic(out_path, (130, 150, 190), "circle")

    def bad_people_judge(pair_name, img_a, img_b):
        a_is_old = os.path.basename(img_a).startswith("old")
        old_side = "A" if a_is_old else "B"
        new_side = "B" if a_is_old else "A"
        # Better on depth, hands, deed - but WORSE on people in one look -> refused!
        if pair_name == "crowd" and a_is_old:
            return {"people": old_side, "deed": new_side, "depth": new_side, "hands_letters": new_side}
        return {"people": "tie", "deed": new_side, "depth": new_side, "hands_letters": new_side}

    out = NP.maybe_run(
        list_fn=lambda: [_cand_entry("gemini-nano-banana-4", usd=0.09)],
        current_usd=0.09,
        orders=orders,
        send=fake_send,
        judge=bad_people_judge,
        now=_now(2027, 2, 10),
        half_painted=False,
        room_inr=2000,
        film_inr=300,
        work_dir=str(tmp_path / "trial"),
    )
    assert out["status"] == "refused"
    st = json.loads(vals["NEW_PAINTER_STATE"])
    assert not st.get("active")
    assert "gemini-nano-banana-4" in st["rejected"]
    # Refused id is NOT tried again within 180 days (day 179 blocked, day 181 allowed).
    assert NP.candidate(list_fn=lambda: [_cand_entry("gemini-nano-banana-4", usd=0.09)], current_usd=0.09, now=_now(2027, 2, 10) + dt.timedelta(days=179), half_painted=False, room_inr=2000, film_inr=300) is None
    assert NP.candidate(list_fn=lambda: [_cand_entry("gemini-nano-banana-4", usd=0.09)], current_usd=0.09, now=_now(2027, 2, 10) + dt.timedelta(days=181), half_painted=False, room_inr=2000, film_inr=300) is not None


def test_unclear_judge_stays_out(monkeypatch, tmp_path):
    vals = _seed_store(monkeypatch, {"USD_INR": "90"})
    orders = _orders(tmp_path)

    def unclear_judge(pair_name, img_a, img_b):
        return {"people": "unclear", "deed": "B", "depth": "B", "hands_letters": "B"}

    out = NP.maybe_run(
        list_fn=lambda: [_cand_entry("gemini-nano-banana-4", usd=0.09)],
        current_usd=0.09,
        orders=orders,
        send=lambda mid, text, refs, out_path: _draw_pic(out_path, (120, 120, 120)),
        judge=unclear_judge,
        now=_now(2027, 2, 10),
        half_painted=False,
        room_inr=2000,
        film_inr=300,
        work_dir=str(tmp_path / "trial"),
    )
    assert out["status"] == "refused"
    st = json.loads(vals["NEW_PAINTER_STATE"])
    assert not st.get("active")
    assert "gemini-nano-banana-4" in st["rejected"]


def test_probation_fails_and_goes_back(monkeypatch):
    vals = _seed_store(monkeypatch)
    NP.take("gemini-nano-banana-4", "gemini-nano-banana-3", now=_now(2027, 2, 10), baseline_repaints=1)
    assert NP.active_model("gemini-nano-banana-3") == "gemini-nano-banana-4"
    # First film ok -> probation decrements 2 -> 1.
    r1 = NP.record_film(repaints=2, now=_now(2027, 2, 12))
    assert r1 == "probation"
    assert json.loads(vals["NEW_PAINTER_STATE"])["probation_left"] == 1
    assert NP.active_model("gemini-nano-banana-3") == "gemini-nano-banana-4"
    # Second film has 2 repaints more than usual (1 + 2 = 3) -> reverts automatically to old id!
    r2 = NP.record_film(repaints=3, now=_now(2027, 2, 15))
    assert r2 == "reverted"
    st = json.loads(vals["NEW_PAINTER_STATE"])
    assert st["active"] == ""
    assert st["old"] == "gemini-nano-banana-3"
    assert "gemini-nano-banana-4" in st["rejected"]
    assert NP.active_model("gemini-nano-banana-3") == "gemini-nano-banana-3"
    assert "gemini-nano-banana-3" in NP.dashboard_line()


# ------------------------------------------------------------------ K89B: real-road tests (each red on K89)
class _MemStore:
    def __init__(self, tables=None):
        self.tables = {k: [dict(r) for r in v] for k, v in (tables or {}).items()}
        self.appended = []

    def rows(self, tab):
        if tab not in self.tables:
            return []
        val = self.tables[tab]
        if isinstance(val, Exception):
            raise val
        return [dict(r) for r in val]

    def append(self, tab, rows):
        self.tables.setdefault(tab, []).extend(dict(r) for r in rows)
        self.appended.append((tab, list(rows)))

    def update(self, tab, key, val, patch):
        for r in self.tables.setdefault(tab, []):
            if str(r.get(key)) == str(val):
                r.update(patch)
                return


def _drive_store(monkeypatch):
    """In-memory stand-in for skins._keep / skins._fetch."""
    from whatifs import skins as SK
    files = {}

    def _keep(name, path):
        with open(path, "rb") as f:
            files[str(name)] = f.read()
        return True

    def _fetch(name, dest):
        data = files.get(str(name))
        if data is None:
            return False
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        with open(dest, "wb") as f:
            f.write(data)
        return True

    monkeypatch.setattr(SK, "_keep", _keep)
    monkeypatch.setattr(SK, "_fetch", _fetch)
    return files


def _patch_all_S(monkeypatch, vals):
    from whatifs import drift as DR, enddates as ED, scout as SC
    def _s(k, cast=str):
        v = vals.get(k, "")
        if cast is bool:
            return str(v).upper() == "TRUE"
        if cast is float:
            return float(v or 0)
        if cast is int:
            return int(float(v or 0))
        return str(v)

    def _set(k, v):
        vals[k] = str(v)

    for mod in (core, NP, ED, DR, SC):
        if hasattr(mod, "S"):
            monkeypatch.setattr(mod, "S", _s)
        if hasattr(mod, "set_setting"):
            monkeypatch.setattr(mod, "set_setting", _set)


def test_k89b_1_and_2_scout_offer_end_to_end_google(monkeypatch, tmp_path):
    """K89B (1)+(2): scout.offer() gathers 3 orders from the last finished painted film's Drive receipts, reads Google's list + MODEL_PRICES, runs blind judge, and takes the newer id."""
    from whatifs import drift as DR, governor as G, models as M, paintbuy as PB, scout as SC

    files = _drive_store(monkeypatch)
    # Seed 3 bought sheets of finished film F1 using paintbuy's real buy_sheet() road!
    ref = _draw_pic(str(tmp_path / "ref_char.png"), (50, 70, 90), "circle")
    wd = str(tmp_path / "f1_sheets")
    paper_f1 = {"id": "F1", "title": "Film One"}
    sheets = [
        {"id": "s1", "kind": "figure", "text": "four round-headed friends in the yard", "fields": [{"name": "a"}, {"name": "b"}, {"name": "c"}, {"name": "d"}]},
        {"id": "s2", "kind": "place", "moment": True, "text": "great lightning storm over the bridge", "fields": [{"name": "m1"}]},
        {"id": "s3", "kind": "things", "text": "hand holding a painted sign with letters OPEN", "fields": [{"name": "t1"}]},
    ]
    for idx, sh in enumerate(sheets):
        paper_f1["sheets_left"] = len(sheets) - 1 - idx      # as paintfilm writes it before each page: the receipts go to Drive at the film's last
        PB.buy_sheet(
            paper_f1, sh, wd=wd, paper=paper_f1, refs=[ref] if idx > 0 else (),
            skip_pays=True,
            buy=lambda k, words, ep, dest, refs=(): _draw_pic(dest, (90 + idx * 10, 90, 120), "circle"),
        )

    vals = {
        "NEW_PAINTER_ON": "TRUE",
        "NEW_PAINTER_INR": "60",
        "NEW_PAINTER_STATE": "{}",
        "NEWEST_NOTES": "[]",
        "USD_INR": "90",
        "PAINT_SHEET_KIND": "pic_google_wide2k",
        "MODEL_PRICES": json.dumps({"gemini-nano-banana-4": {"usd": 0.055}}),
    }
    _patch_all_S(monkeypatch, vals)
    paper_row = {"id": "F1", "kind": "comicfilm", "short_id": "made_yt1", "ts": "2027-01-20T00:00:00+00:00", "json": json.dumps({"id": "F1", "step": "done", "yt_id": "yt1", "closed": "2027-01-20T00:00:00+00:00"})}
    mem = _MemStore({
        "Stories": [paper_row],
        "Specials": [{"id": "F1", "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "yt1", "ts": "2027-01-20T00:00:00+00:00"}],
    })
    monkeypatch.setattr(core, "store", lambda: mem)
    monkeypatch.setattr(G, "production_room_inr", lambda: 2000.0)
    monkeypatch.setattr(G, "holding_usd", lambda *a, **k: __import__("contextlib").nullcontext())
    from whatifs import sellers as SL, outbook as OB
    monkeypatch.setattr(SL, "FAKE", False)
    monkeypatch.setattr(SL, "door", lambda kind: (True, ""))
    monkeypatch.setattr(SL, "cost", lambda *a, **k: 0.0)
    monkeypatch.setattr(OB, "landed", lambda *a, **k: None)
    monkeypatch.setattr(SC, "FAKE", False)
    monkeypatch.setattr(SC, "unknown", lambda fetch=None, now=None: [])
    # Google's own models list returns gemini-nano-banana-4.
    monkeypatch.setattr(DR, "list_gemini", lambda get=None: [{"name": "models/gemini-nano-banana-4", "displayName": "Nano Banana 4"}])
    monkeypatch.setattr(DR, "_get", lambda url: {"models": [{"name": "models/gemini-nano-banana-4"}]})

    # Fake samplekinds.call (Google seller) and models.ask_vision (blind judge).
    sent_models = []
    png_bytes = open(ref, "rb").read()
    monkeypatch.setattr(SK, "call", lambda kind, text, start=None, refs=(), voice=None, http=None, seed=None, stability=None, model=None: (
        sent_models.append((kind, model, text, len(refs))),
        {"state": "paid", "usd": 0.055, "data": png_bytes, "extra": None, "model": model or "gemini-nano-banana-3", "why": ""},
    )[1])

    calls = {"n": 0}
    def _vision(sys, pr, imgs, episode=None, **kw):
        calls["n"] += 1
        win = "B" if calls["n"] % 2 == 1 else "A"
        return {"people": "tie", "deed": "tie", "depth": win, "hands_letters": win}
    monkeypatch.setattr(M, "ask_vision", _vision)

    SC.offer(now=_now(2027, 2, 10))
    st = json.loads(vals["NEW_PAINTER_STATE"])
    assert len(sent_models) == 3, f"expected 3 trial sends via scout.offer(), got {len(sent_models)}"
    assert all(m == "gemini-nano-banana-4" for _, m, _, _ in sent_models)
    assert st.get("active") == "gemini-nano-banana-4", f"not taken via scout.offer(): {st}"
    assert st.get("old") == "gemini-nano-banana-3"
    assert calls["n"] == 6

    # Missing Drive pictures -> waits for next finished film and logs once!
    files.clear()
    vals["NEW_PAINTER_STATE"] = "{}"
    vals["MODEL_PRICES"] = json.dumps({"gemini-nano-banana-4": {"usd": 0.055}})
    logs = []
    monkeypatch.setattr(NP, "log", lambda msg, *a, **k: logs.append(str(msg)))
    assert NP.gather_orders(now=_now(2027, 2, 11), work_dir=str(tmp_path / "missing_drive")) == []
    assert NP.gather_orders(now=_now(2027, 2, 12), work_dir=str(tmp_path / "missing_drive")) == []
    assert sum("no longer there" in m for m in logs) == 1

    # Unknown price on Google's list -> no trial, one log line!
    vals["NEW_PAINTER_STATE"] = "{}"
    vals["MODEL_PRICES"] = "{}"
    logs.clear()
    assert NP.candidate(now=_now(2027, 2, 12), half_painted=False, room_inr=2000, film_inr=300) is None
    assert any("no known price" in m.lower() for m in logs)


def test_k89b_3_probation_counted_by_finished_film_with_mean_of_five(monkeypatch):
    """K89B (3): comicfilm._went calls record_film once per finished painted film using mean of last 5 films."""
    from whatifs import comicfilm as CF, publish as PUB, setfilm as SF
    vals = {
        "NEW_PAINTER_ON": "TRUE",
        "NEW_PAINTER_INR": "60",
        "NEW_PAINTER_STATE": json.dumps({"repaint_history": [1, 1, 2, 1, 0]}),  # mean = 1.0
        "NEWEST_NOTES": "[]",
    }
    _patch_all_S(monkeypatch, vals)
    NP.take("gemini-nano-banana-4", "gemini-nano-banana-3", now=_now(2027, 2, 10))
    st0 = json.loads(vals["NEW_PAINTER_STATE"])
    assert abs(st0["baseline_repaints"] - 1.0) < 1e-6

    mem = _MemStore({"Specials": [{"id": "F2", "title": "Film Two", "format": "comic"}]})
    monkeypatch.setattr(core, "store", lambda: mem)
    monkeypatch.setattr(CF, "store", lambda: mem)
    monkeypatch.setattr(CF, "_captions", lambda *a, **k: True)
    monkeypatch.setattr(CF, "_handfile", lambda *a, **k: False)
    monkeypatch.setattr(SF, "clean", lambda *a, **k: 0)
    monkeypatch.setattr(PUB, "by_person", lambda *a, **k: False)

    # Film F2 finishes with 1 repaint (at baseline) -> probation 2 -> 1; second call to _went does NOT double-count!
    paper_f2 = {"id": "F2", "painted_twice": {"s1|k1": "fault"}}
    monkeypatch.setattr(CF, "papers", lambda: [({}, paper_f2)])
    monkeypatch.setattr(CF, "_keep", lambda p, now=None: None)
    CF._went({"id": "F2"}, {"yt_id": "yt2", "status": "POSTED"}, "/tmp", True)
    CF._went({"id": "F2"}, {"yt_id": "yt2", "status": "POSTED"}, "/tmp", True)
    assert json.loads(vals["NEW_PAINTER_STATE"])["probation_left"] == 1

    # Film F3 finishes with 3 repaints (mean 1.0 + 2 = 3) -> reverts automatically!
    paper_f3 = {"id": "F3", "painted_twice": {"s1|k1": "fault", "s2|k2": "fault", "s3|k3": "fault"}}
    mem.tables["Specials"].append({"id": "F3", "title": "Film Three", "format": "comic"})
    monkeypatch.setattr(CF, "papers", lambda: [({}, paper_f3)])
    CF._went({"id": "F3"}, {"yt_id": "yt3", "status": "POSTED"}, "/tmp", True)
    st = json.loads(vals["NEW_PAINTER_STATE"])
    assert st["active"] == "" and st["old"] == "gemini-nano-banana-3"


def test_k89b_4_money_stamp_before_first_call_and_booked(monkeypatch, tmp_path):
    """K89B (4): tried_month stamped BEFORE the first paid call, and every paid trial picture is booked in Cost_Log."""
    vals = {"NEW_PAINTER_ON": "TRUE", "NEW_PAINTER_INR": "60", "NEW_PAINTER_STATE": "{}", "USD_INR": "90"}
    _patch_all_S(monkeypatch, vals)
    booked = []
    monkeypatch.setattr(NP, "cost", lambda *a, **k: booked.append((a, k)))
    seen_stamp_at_call1 = []

    def fail_on_second(mid, text, refs, out_path):
        seen_stamp_at_call1.append(json.loads(vals["NEW_PAINTER_STATE"]).get("tried_month"))
        if len(seen_stamp_at_call1) == 2:
            raise RuntimeError("boom on second")
        return _draw_pic(out_path, (100, 120, 140))

    res = NP.run_trial(
        _cand_entry("gemini-nano-banana-4", usd=0.055),
        orders=_orders(tmp_path),
        send=fail_on_second,
        now=_now(2027, 2, 10),
        room_inr=2000,
        work_dir=str(tmp_path / "t4"),
    )
    assert not res["ok"]
    assert seen_stamp_at_call1[0] == "2027-02", f"tried_month not stamped before call 1: {seen_stamp_at_call1}"
    assert json.loads(vals["NEW_PAINTER_STATE"])["tried_month"] == "2027-02"
    assert len(booked) == 1, f"first paid picture was not booked: {booked}"
    assert booked[0][0][0] == "newpainter_trial"
    assert booked[0][1].get("model") == "gemini-nano-banana-4"


def test_k89b_5_film_keeps_painter_it_began_with(monkeypatch, tmp_path):
    """K89B (5): film A keeps gemini-nano-banana-3 through its repaint even after take() switches active to gemini-nano-banana-4."""
    from whatifs import paintbuy as PB, sellers as SL
    _drive_store(monkeypatch)
    vals = {
        "NEW_PAINTER_ON": "TRUE",
        "NEW_PAINTER_INR": "60",
        "NEW_PAINTER_STATE": "{}",
        "NEWEST_NOTES": "[]",
        "PAINT_SHEET_KIND": "pic_google_wide2k",
    }
    _patch_all_S(monkeypatch, vals)
    monkeypatch.setattr(SL, "FAKE", False)
    seen = []
    monkeypatch.setattr(SL, "buy", lambda k, words, ep, dest, refs=(), model=None, **kw: (
        seen.append((ep, model)),
        _draw_pic(dest, (100, 100, 100)),
    )[1])

    paper_a = {"id": "FA"}
    sh1 = {"id": "s1", "kind": "place", "text": "a sunlit hill"}
    PB.buy_sheet(paper_a, sh1, wd=str(tmp_path / "fa"), paper=paper_a, skip_pays=True)
    assert paper_a.get("painter_models") == {"gemini-nano-banana-3": "gemini-nano-banana-3"}

    # Now switch active model to gemini-nano-banana-4 mid-film A!
    NP.take("gemini-nano-banana-4", "gemini-nano-banana-3", now=_now(2027, 2, 10))
    # Film A's repaint MUST still use gemini-nano-banana-3!
    PB.buy_sheet(paper_a, sh1, wd=str(tmp_path / "fa"), paper=paper_a, skip_pays=True, force=True)
    # Film B (new film) picks gemini-nano-banana-4!
    paper_b = {"id": "FB"}
    PB.buy_sheet(paper_b, sh1, wd=str(tmp_path / "fb"), paper=paper_b, skip_pays=True)
    assert seen == [("FA", "gemini-nano-banana-3"), ("FA", "gemini-nano-banana-3"), ("FB", "gemini-nano-banana-4")], seen


def test_k89b_6_samplekinds_returns_known_price_for_taken_model(monkeypatch):
    """K89B (6): samplekinds.call returns the taken model's known price, never None."""
    vals = {
        "NEW_PAINTER_ON": "TRUE",
        "NEW_PAINTER_STATE": json.dumps({"active": "gemini-nano-banana-4", "old": "gemini-nano-banana-3", "active_usd": 0.055}),
        "MODEL_PRICES": json.dumps({"gemini-nano-banana-4": {"usd": 0.055}}),
    }
    _patch_all_S(monkeypatch, vals)
    monkeypatch.setenv("GEMINI_KEY", "test-key")
    import base64, io
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), (100, 120, 140)).save(buf, "PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    monkeypatch.setattr(SK, "_gem", lambda body, http: ("paid", {"outputs": [{"type": "image", "mime_type": "image/png", "data": b64}]}, ""))
    res = SK.call("pic_google_wide2k", "a sunlit hill", model="gemini-nano-banana-4")
    assert res["state"] == "paid"
    assert abs(res["usd"] - 0.055) < 1e-6, f"expected known price 0.055, got {res['usd']}"


def test_k89b_7_unreadable_store_means_wait(monkeypatch):
    """K89B (7): _is_half_painted returns True (wait) when the store cannot be read."""
    vals = {"NEW_PAINTER_ON": "TRUE", "NEW_PAINTER_STATE": "{}"}
    _patch_all_S(monkeypatch, vals)

    class _BrokenStore:
        def rows(self, tab):
            raise RuntimeError("sheets down")

    monkeypatch.setattr(core, "store", lambda: _BrokenStore())
    assert NP._is_half_painted() is True
    assert NP.candidate(list_fn=lambda: [_cand_entry("gemini-nano-banana-4", usd=0.055)], current_usd=0.09, now=_now(), room_inr=2000, film_inr=300) is None


# ------------------------------------------------------------------ Joiner facts (a), (b), (c)
def _seed_fal_story(tmp_path, files):
    ref_path = _draw_pic(str(tmp_path / "fal_ref.png"), (60, 80, 100), "circle")
    ref_bytes = open(ref_path, "rb").read()
    files["ref_hero.png"] = ref_bytes
    for sid in ("s1", "s2", "s3"):
        p = _draw_pic(str(tmp_path / f"old_{sid}.png"), (95, 95, 115), "circle")
        files[f"paint_f9_{sid}.png"] = open(p, "rb").read()
    paper = {
        "id": "F9",
        "step": "done",
        "yt_id": "yt9",
        "closed": "2027-01-28T00:00:00+00:00",
        "painted": {
            "sheets": [
                {"id": "s1", "kind": "figure", "text": "four round-headed friends run across the yard", "fields": [{"name": "a"}, {"name": "b"}, {"name": "c"}, {"name": "d"}], "kept": "paint_f9_s1.png", "refs": ["ref_hero.png"]},
                {"id": "s2", "kind": "place", "moment": True, "text": "great lightning storm over the iron bridge", "fields": [{"name": "m1"}], "kept": "paint_f9_s2.png", "refs": ["ref_hero.png"]},
                {"id": "s3", "kind": "things", "text": "hand holding a painted sign with letters OPEN", "fields": [{"name": "t1"}], "kept": "paint_f9_s3.png", "refs": ["ref_hero.png"]},
            ]
        },
    }
    row = {"id": "F9", "kind": "comicfilm", "short_id": "made_yt9", "ts": "2027-01-28T00:00:00+00:00", "json": json.dumps(paper)}
    return row, paper, ref_bytes


def test_k89b_fact_a_fal_scout_offer_reaches_trial(monkeypatch, tmp_path):
    """Fact (a)+(b)+(c): PAINT_SHEET_KIND=pic_gpt_wide (fal), finished comicfilm in tab Stories with painted['sheets'], scout.offer() runs ordinary sellers.buy -> _fal(new_model) -> Cost_Log -> taken."""
    from whatifs import governor as G, models as M, outbook as OB, scout as SC, sellers as SL

    files = _drive_store(monkeypatch)
    story_row, _paper, png_bytes = _seed_fal_story(tmp_path, files)
    vals = {
        "NEW_PAINTER_ON": "TRUE",
        "NEW_PAINTER_INR": "60",
        "NEW_PAINTER_STATE": "{}",
        "NEWEST_NOTES": "[]",
        "USD_INR": "90",
        "PAINT_SHEET_KIND": "pic_gpt_wide",
        "MODEL_PRICES": "{}",
    }
    _patch_all_S(monkeypatch, vals)
    assert "pic_gpt_wide" in NP.painter_kinds()
    assert "voice_el_v4" not in NP.painter_kinds()

    mem = _MemStore({"Stories": [story_row], "Specials": [{"id": "F9", "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "yt9", "ts": "2027-01-28T00:00:00+00:00"}]})
    monkeypatch.setattr(core, "store", lambda: mem)
    monkeypatch.setattr(G, "production_room_inr", lambda: 2000.0)
    monkeypatch.setattr(G, "fal_allowed", lambda: True)
    monkeypatch.setattr(G, "holding_usd", lambda *a, **k: __import__("contextlib").nullcontext())
    monkeypatch.setattr(OB, "landed", lambda *a, **k: None)
    monkeypatch.setattr(SC, "FAKE", False)
    monkeypatch.setattr(SC, "unknown", lambda fetch=None, now=None: [
        {"mid": "openai/gpt-image-2.7/flare/edit", "name": "GPT Image 2.7", "category": "image-to-image", "seller": "fal", "date": "2027-02-01", "unit_price": 0.11, "unit": "image"},
    ])
    booked = []
    monkeypatch.setattr(SL, "FAKE", False)
    monkeypatch.setattr(SL, "cost", lambda *a, **k: (booked.append((a, k)), 9.9)[1])
    monkeypatch.setenv("FAL_KEY", "test-fal-key")

    fal_endpoints = []
    import base64
    data_uri = "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii")
    monkeypatch.setattr(SK, "_fal", lambda model_id, body, http, *a: (
        fal_endpoints.append((model_id, body.get("prompt", "")[:24], len(body.get("image_urls") or []))),
        ("paid", {"images": [{"url": data_uri}]}, ""),
    )[1])
    monkeypatch.setattr(SK, "_fetch", lambda url, http: png_bytes)

    calls = {"n": 0}
    monkeypatch.setattr(M, "ask_vision", lambda sys, pr, imgs, episode=None, **kw: (
        calls.update(n=calls["n"] + 1),
        {"people": "tie", "deed": "tie", "depth": "B" if calls["n"] % 2 == 1 else "A", "hands_letters": "B" if calls["n"] % 2 == 1 else "A"},
    )[1])

    SC.offer(now=_now(2027, 2, 10))
    assert len(fal_endpoints) == 3, f"expected 3 fal trial calls, got {fal_endpoints}"
    assert all(m == "openai/gpt-image-2.7/flare/edit" for m, _, _ in fal_endpoints)
    assert all(nrefs == 1 for _, _, nrefs in fal_endpoints)
    assert len(booked) == 3 and all(k.get("model") == "openai/gpt-image-2.7/flare/edit" for _, k in booked)
    st = json.loads(vals["NEW_PAINTER_STATE"])
    assert st["active"] == "openai/gpt-image-2.7/flare/edit"
    assert st["old"] == "openai/gpt-image-2.6/flare/edit"
    assert NP.active_model("openai/gpt-image-2.6/flare/edit", kind="pic_gpt_wide") == "openai/gpt-image-2.7/flare/edit"


def test_k89b_fact_c_month_stop_refuses_trial(monkeypatch, tmp_path):
    """Fact (c): when the month's stop refuses inside sellers.door(), scout.offer() never calls the seller and books nothing."""
    from whatifs import governor as G, scout as SC, sellers as SL

    files = _drive_store(monkeypatch)
    story_row, _paper, _png = _seed_fal_story(tmp_path, files)
    vals = {
        "NEW_PAINTER_ON": "TRUE",
        "NEW_PAINTER_INR": "60",
        "NEW_PAINTER_STATE": "{}",
        "NEWEST_NOTES": "[]",
        "USD_INR": "90",
        "PAINT_SHEET_KIND": "pic_gpt_wide",
    }
    _patch_all_S(monkeypatch, vals)
    mem = _MemStore({"Stories": [story_row], "Specials": [{"id": "F9", "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "yt9", "ts": "2027-01-28T00:00:00+00:00"}]})
    monkeypatch.setattr(core, "store", lambda: mem)
    monkeypatch.setattr(G, "production_room_inr", lambda: 2000.0)
    monkeypatch.setattr(G, "fal_allowed", lambda: False)  # month's stop refuses!
    monkeypatch.setattr(SC, "FAKE", False)
    monkeypatch.setattr(SC, "unknown", lambda fetch=None, now=None: [
        {"mid": "openai/gpt-image-2.7/flare/edit", "name": "GPT Image 2.7", "category": "image-to-image", "seller": "fal", "date": "2027-02-01", "unit_price": 0.11, "unit": "image"},
    ])
    called = []
    booked = []
    monkeypatch.setattr(SL, "FAKE", False)
    monkeypatch.setattr(SL, "cost", lambda *a, **k: booked.append((a, k)))
    monkeypatch.setattr(SK, "call", lambda *a, **k: called.append(a))

    SC.offer(now=_now(2027, 2, 10))
    assert called == [], f"month stop failed to block trial call: {called}"
    assert booked == [], f"month stop booked a cost: {booked}"
    assert not json.loads(vals["NEW_PAINTER_STATE"]).get("active")


def test_k89b_fact_b_stories_half_painted_and_bad_film_rollback(monkeypatch):
    """Fact (b): half-painted comicfilm in tab Stories blocks candidate(); bad finished film reverts pic_gpt_wide back to old id through comicfilm._went()."""
    from whatifs import comicfilm as CF, publish as PUB, setfilm as SF

    vals = {
        "NEW_PAINTER_ON": "TRUE",
        "NEW_PAINTER_INR": "60",
        "NEW_PAINTER_STATE": json.dumps({"repaint_history": [0, 1, 0, 1, 0]}),  # mean 0.4
        "NEWEST_NOTES": "[]",
        "PAINT_SHEET_KIND": "pic_gpt_wide",
    }
    _patch_all_S(monkeypatch, vals)
    in_flight = {"id": "F10", "kind": "comicfilm", "short_id": "", "ts": "2027-02-01T00:00:00+00:00", "json": json.dumps({"id": "F10", "step": "visuals"})}
    mem = _MemStore({"Stories": [in_flight], "Specials": [{"id": "F10", "title": "Film Ten", "format": "comic"}]})
    monkeypatch.setattr(core, "store", lambda: mem)
    monkeypatch.setattr(CF, "store", lambda: mem)
    assert NP._is_half_painted() is True
    assert NP.candidate(list_fn=lambda: [{"mid": "openai/gpt-image-2.7/flare/edit", "provider": "fal", "category": "image-to-image", "unit_price": 0.11}], now=_now(2027, 2, 10), room_inr=2000, film_inr=300) is None

    NP.take("openai/gpt-image-2.7/flare/edit", "openai/gpt-image-2.6/flare/edit", now=_now(2027, 2, 10))
    assert NP.active_model("openai/gpt-image-2.6/flare/edit", kind="pic_gpt_wide") == "openai/gpt-image-2.7/flare/edit"

    bad_paper = {"id": "F10", "paint_refusals": 1, "painted_twice": {"s1|k": "fault"}}
    monkeypatch.setattr(CF, "papers", lambda: [({}, bad_paper)])
    monkeypatch.setattr(CF, "_keep", lambda p, now=None: None)
    monkeypatch.setattr(CF, "_captions", lambda *a, **k: True)
    monkeypatch.setattr(CF, "_handfile", lambda *a, **k: False)
    monkeypatch.setattr(SF, "clean", lambda *a, **k: 0)
    monkeypatch.setattr(PUB, "by_person", lambda *a, **k: False)

    CF._went({"id": "F10"}, {"yt_id": "yt10", "status": "POSTED"}, "/tmp", True)
    st = json.loads(vals["NEW_PAINTER_STATE"])
    assert st["active"] == ""
    assert st["old"] == "openai/gpt-image-2.6/flare/edit"
    assert NP.active_model("openai/gpt-image-2.6/flare/edit", kind="pic_gpt_wide") == "openai/gpt-image-2.6/flare/edit"




# ------------------------------------------------------------------ K89C: the desk's four mends
def _k89c_film(monkeypatch, **more):
    _drive_store(monkeypatch)
    vals = {"NEW_PAINTER_ON": "TRUE", "NEW_PAINTER_INR": "60", "NEW_PAINTER_STATE": "{}", "NEWEST_NOTES": "[]", "PAINT_SHEET_KIND": "pic_google_wide2k", **more}
    _patch_all_S(monkeypatch, vals)
    return vals


def test_k89c_1_every_page_carries_its_own_sellers_model(monkeypatch, tmp_path):
    from whatifs import paintbuy as PB, sellers as SL
    vals = _k89c_film(monkeypatch)
    google, gpt = SK.KINDS["pic_google_wide2k"]["model"], SK.KINDS["pic_gpt_wide_4x"]["model"]
    monkeypatch.setattr(PB, "kind_of", lambda sheet: "pic_gpt_wide_4x" if str(sheet.get("id")) == "s2" else "pic_google_wide2k")
    seen = []
    monkeypatch.setattr(SL, "buy", lambda k, words, ep, dest, refs=(), model=None, **kw: (seen.append((ep, k, model)), _draw_pic(dest, (100, 100, 100)))[1])
    pages = [{"id": "s1", "kind": "place", "text": "a sunlit hill"}, {"id": "s2", "kind": "place", "text": "a dark cave"}]
    def paint(paper, force=False):
        for sh in pages: PB.buy_sheet(paper, sh, wd=str(tmp_path / paper["id"]), paper=paper, skip_pays=True, force=force)
    a = {"id": "FA"}
    paint(a)
    NP.take("gemini-nano-banana-4", google, now=_now(2027, 2, 10))
    paint(a, force=True)
    want = [("FA", "pic_google_wide2k", google), ("FA", "pic_gpt_wide_4x", gpt)]
    assert seen == want + want, seen
    del seen[:]
    paint({"id": "FB"})      # a new film: the new one for Google's pages, the other seller's own for its pages
    assert [m for _e, _k, m in seen] == ["gemini-nano-banana-4", gpt], seen
    vals["PAINT_SHEET_KIND"] = "pic_gpt_wide"      # taken for one seller, never ordered at the other, whatever the cell says later
    assert NP.active_model(gpt, kind="pic_gpt_wide_4x") == gpt


def test_k89c_1_the_half_price_order_carries_it_and_an_ended_painter_still_gives_way(monkeypatch, tmp_path):
    from whatifs import paintbuy as PB, sellers as SL
    _k89c_film(monkeypatch)
    kept = "gemini-nano-banana-4"
    sent = []
    monkeypatch.setattr(SL, "pic_later_active", lambda *a, **k: True)
    monkeypatch.setattr(PB, "S", lambda k, cast=str: True if k == "PICTURE_HALF_PRICE_ON" else core.S(k, cast))
    monkeypatch.setattr(SL, "picture_later", lambda k, words, ep, dest, model=None, **kw: (sent.append(model), _draw_pic(dest, (90, 90, 90))))
    paper = {"id": "FA", "painter_models": {SK.KINDS["pic_google_wide2k"]["model"]: kept}}
    PB.buy_sheet(paper, {"id": "s1", "kind": "place", "text": "a hill"}, wd=str(tmp_path / "w"), paper=paper, skip_pays=True)
    assert sent == [kept]
    asked = []
    monkeypatch.setattr(SK, "NEXT", {kept: "gemini-nano-banana-5"})      # what sellers._next_picture writes when `kept` is "not found"
    monkeypatch.setitem(SK.BODY, "pic_google_wide2k", lambda text, start, refs, voice, seed, mid: asked.append(mid) or {})
    monkeypatch.setattr(SK, "_refused", lambda *a: ""); monkeypatch.setattr(SK, "_gem", lambda body, http: ("failed", None, "not sent in a test"))
    SK.call("pic_google_wide2k", "a hill", model=kept)
    assert asked == ["gemini-nano-banana-5"]


@pytest.mark.parametrize("road", ["the sellers door", "a buying function given"])
def test_k89c_2_a_type_error_after_the_money_went_buys_nothing_again(monkeypatch, tmp_path, road):
    from whatifs import paintbuy as PB, sellers as SL
    _k89c_film(monkeypatch)
    paid = []
    def dear(kind, text, ep, path, refs=(), model=None, **kw):
        paid.append(kind); raise TypeError("float() argument must be a string or a real number, not 'NoneType'")
    monkeypatch.setattr(SL, "buy", dear)
    paper = {"id": "FA"}
    got = PB.buy_sheet(paper, {"id": "s1", "kind": "place", "text": "a hill"}, wd=str(tmp_path / "w"), paper=paper, skip_pays=True,
                       buy=None if road == "the sellers door" else dear)
    assert got is None and paid == ["pic_google_wide2k"], paid


def test_k89c_3_a_picture_goes_to_drive_once_a_film_and_the_receipts_every_fourth_page(monkeypatch, tmp_path):
    from whatifs import paintbuy as PB, sellers as SL, skins as SKN
    _k89c_film(monkeypatch)
    files = _drive_store(monkeypatch)
    keep, up = SKN._keep, []
    monkeypatch.setattr(SKN, "_keep", lambda name, path: (up.append(name), keep(name, path))[1])
    refs = [_draw_pic(str(tmp_path / "a.png"), (10, 20, 30), "circle"), _draw_pic(str(tmp_path / "b.png"), (200, 20, 30), "circle")]
    monkeypatch.setattr(PB, "_mended", lambda kind, sheet, text, r, folder: (text, [_draw_pic(os.path.join(folder, f"{sheet['id']}_cut{i}.png"), c, "circle") for i, c in enumerate(((10, 20, 30), (200, 20, 30)))]))      # every page: the same two pictures under its own names
    monkeypatch.setattr(PB, "_unfit", lambda *a: "")
    monkeypatch.setattr(SL, "buy", lambda k, words, ep, dest, refs=(), model=None, **kw: _draw_pic(dest, (90, 90, 90)))
    paper, rec, after = {"id": "FA"}, PB.receipts_name("FA"), []
    def paint(n, wd, **kw): return PB.buy_sheet(paper, {"id": f"s{n}", "kind": "place", "text": f"page {n}"}, wd=str(tmp_path / wd), paper=paper, skip_pays=True, **kw)
    for n in range(6):
        paper["sheets_left"] = 5 - n
        assert paint(n, "w")
        after.append(up.count(rec))
    pictures = [x for x in up if x.startswith("paintref_")]
    assert len(pictures) == 2 and len(set(pictures)) == 2, pictures
    assert after == [0, 0, 0, 1, 1, 2], after      # after the fourth page and at the film's last
    for n in range(4): assert paint(n, "w2", force=True)      # another job, another machine: it goes on with the film's receipts and sends no picture again
    got = json.loads(files[rec].decode("utf-8"))
    assert sorted(k for k, v in got.items() if isinstance(v, dict)) == [f"s{n}" for n in range(6)]
    assert up.count(rec) == 3 and len([x for x in up if x.startswith("paintref_")]) == 2


def test_k89c_4_no_trial_out_of_the_planned_films_money_and_the_looks_are_in_its_stop(monkeypatch, tmp_path):
    from whatifs import ownshort as OWN, storyrun as STR
    _seed_store(monkeypatch)
    looks, pictures = 6 * float(STR.look_inr()), 3 * 0.054 * 90
    assert looks > 0
    sent = []
    def send(mid, text, refs, out_path):
        sent.append(mid); return _draw_pic(out_path, (1, 2, 3))
    go = lambda **kw: NP.run_trial(_cand_entry(usd=0.054), orders=_orders(tmp_path), send=send, now=_now(), work_dir=str(tmp_path / "t"), **kw)
    monkeypatch.setattr(OWN, "_films_still_need", lambda now: (900.0, 0.0))
    got = go(room_inr=900 + pictures + looks - 1)
    assert not got["ok"] and got["why"] == "films_need_the_room" and not sent
    got = go(room_inr=5000, cap_inr=pictures + looks - 1)      # the pictures alone fit under it
    assert not got["ok"] and got["why"] == "over_cap" and not sent
    assert go(room_inr=900 + pictures + looks + 1)["ok"] and len(sent) == 3


# ------------------------------------------------------------------ K89D
def test_k89d_7_a_taken_painter_that_draws_is_not_told_as_the_old_one_ended(monkeypatch, tmp_path):
    from whatifs import governor as G, notify as NT, outbook as OB, sellers as SL
    old, new = SK.KINDS["pic_google_wide2k"]["model"], "gemini-nano-banana-4"
    monkeypatch.setattr(core, "store", lambda: _MemStore())
    monkeypatch.setattr(G, "holding_usd", lambda *a, **k: __import__("contextlib").nullcontext())
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SL, "door", lambda kind: (True, "")); monkeypatch.setattr(SL, "cost", lambda *a, **k: 0.0)
    monkeypatch.setattr(OB, "landed", lambda *a, **k: None)
    monkeypatch.setattr(SK, "call", lambda kind, text, model=None, **k: {"state": "paid", "usd": 0.05, "data": b"png", "extra": None, "model": model, "why": ""})
    told, said = [], []
    monkeypatch.setattr(NT, "send", lambda what, text, *a, **k: told.append(text))
    monkeypatch.setattr(SL, "log", lambda msg, *a, **k: said.append(str(msg)))
    monkeypatch.setattr(SK, "NEXT", {})
    SL.buy("pic_google_wide2k", "a hill", "FA", str(tmp_path / "a.png"), model=new)
    assert told == [] and any(new in m for m in said), (told, said)
    SK.NEXT.update({old: "gemini-nano-banana-5"})      # Google really ended one: he is still told, by its name
    SL.buy("pic_google_wide2k", "a hill", "FA", str(tmp_path / "b.png"), model="gemini-nano-banana-5")
    assert len(told) == 1 and f"Google ended {old}," in told[0]
    SK.NEXT.update({old: "gemini-nano-banana-6", new: "gemini-nano-banana-6"})      # it was the taken one that ended
    SL.buy("pic_google_wide2k", "a hill", "FA", str(tmp_path / "c.png"), model="gemini-nano-banana-6")
    assert len(told) == 2 and f"Google ended {new}," in told[1]


def test_k89d_8_the_shorts_upright_pages_use_the_painter_its_film_keeps(monkeypatch, tmp_path, setting):
    from tests.test_flowplan_30dec import answer, film
    from whatifs import comicfilm as CF, flowplan as FP, paintfilm as PF, sellers as SL
    p, script, v, wd, _bought = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt))
    PF.prepare(p, script, v, wd)
    base = SK.KINDS["pic_google_wide2k"]["model"]
    shots = script["painted"]["shots"]
    paint, models = SL.buy, []
    monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, refs=(), model=None, **k: (models.append(model), paint(kind, text, ep, path, refs=refs))[1])
    setting("NEW_PAINTER_STATE", json.dumps({"active": "gemini-nano-banana-9"}))      # taken since the film was painted
    def short(ep):
        del models[:]
        up = {"w": 1080, "h": 1920, "fps": 30, "secs": shots[2]["secs"], "at": 2, "trim": {"skip": 0.0, "whole": shots[2]["secs"]}, "layers": [{"pic": "wide.png"}]}
        FP.short(p["id"], script, {"ep": ep}, [up], wd, [], lambda: 0, lambda inr: True)
        return set(models)
    p["painter_models"] = {base: "gemini-nano-banana-4"}; CF._keep(p)
    assert short("SHONE") == {"gemini-nano-banana-4"}, models
    p.pop("painter_models"); CF._keep(p)      # a film painted before names were kept: by the seller's own, never the current one
    assert short("SHTWO") <= {base}, models


def test_k89d_9_a_taken_painter_the_seller_ended_is_not_ordered_again(monkeypatch):
    _seed_store(monkeypatch); monkeypatch.setattr(SK, "NEXT", {})
    NP.take("gemini-nano-banana-4", "gemini-nano-banana-3", now=_now(2027, 2, 10), baseline_repaints=1)
    assert NP.active_model("gemini-nano-banana-3") == "gemini-nano-banana-4"
    SK.NEXT["gemini-nano-banana-4"] = "gemini-nano-banana-5"      # ended: an order with no film's name (a cover) goes to what draws in its place
    assert NP.active_model("gemini-nano-banana-3") == "gemini-nano-banana-5"
