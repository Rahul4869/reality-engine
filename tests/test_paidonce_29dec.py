"""Five painted-film money/waiting faults, walked on the fake store (29 Dec 2026)."""
import datetime as dt
from pathlib import Path

import pytest

from whatifs import comicfilm as CF, core, governor as G, outbook as OB, paintbuy as PB, paintfilm as PF, sellers as SL, skins as SK
from tests.test_picture_later_28dec import AHEAD_PAPER, FakeGemini, _place_sheet

import importlib, re
for _p in (Path(__file__).resolve().parents[1] / "whatifs").glob("*.py"):      # whoever takes FAKE with him at his import is loaded before a test turns it off, or he keeps "real" for every test after this file
    if re.search(r"^from (?:whatifs)?\.\w+ import .*\bFAKE\b", _p.read_text(encoding="utf-8"), re.M):
        importlib.import_module("whatifs." + _p.stem)

NOW = dt.datetime(2026, 12, 28, 10, 0, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def clean_holds():
    OB.forget()
    G._OUT["inr"] = 0.0
    yield
    OB.forget()
    G._OUT["inr"] = 0.0


def _wire(monkeypatch, setting, seller):
    setting("PICTURE_HALF_PRICE_ON", "TRUE")
    setting("USD_INR", "117")
    setting("PRICE_BATCH_DISCOUNT", "0.5")
    monkeypatch.setattr(SL, "FAKE", False)
    monkeypatch.setattr(core, "FAKE", False)
    monkeypatch.setattr(SL, "now_utc", lambda: NOW)
    monkeypatch.setattr(SL, "door", lambda kind: (True, ""))
    monkeypatch.setattr(SL, "_today", lambda kind: 1.0)
    monkeypatch.setenv("GEMINI_KEY", "fake-test-key")
    import requests
    monkeypatch.setattr(requests, "post", seller.post)
    monkeypatch.setattr(requests, "get", seller.get)
    return seller


class BilledRetryGemini(FakeGemini):
    """A direct picture answer that has to be tried again (billed); the money door then shuts before the retry."""

    def __init__(self):
        super().__init__()
        self.direct_n = 0

    def post(self, url, headers=None, json=None, timeout=None, **kw):
        direct = ":batchGenerateContent" not in url and not url.endswith(":cancel")
        r = super().post(url, headers=headers, json=json, timeout=timeout, **kw)
        if direct:
            self.direct_n += 1
            if self.direct_n == 1:
                r._js["status"] = "COMPLETED"
                r._js["error"] = "billed answer flagged"
        return r


def test_refused_full_price_after_dead_batch_is_not_bought_twice(setting, monkeypatch, tmp_path):
    seller = _wire(monkeypatch, setting, BilledRetryGemini())
    calls = []

    def door(kind):
        calls.append(kind)
        return (len(calls) != 3), ""

    monkeypatch.setattr(SL, "door", door)
    p = dict(AHEAD_PAPER)
    dest = tmp_path / "sheet.png"
    slot = f"{p['id']}|sheet|hero|0"

    with pytest.raises(SL.PictureLater):
        SL.picture_later("pic_google_wide2k", "a door", p["id"], dest, slot=slot, p=p, now=NOW)
    seller.finish("batches/pic_1", state="JOB_STATE_FAILED")
    with pytest.raises(Exception):
        SL.picture_later("pic_google_wide2k", "a door", p["id"], dest, slot=slot, p=p, now=NOW + dt.timedelta(hours=1))
    assert seller.direct_n == 1
    assert any(r.get("item") == "image" for r in core.store().rows("Cost_Log"))
    row = SL._pic_row(SL.PIC_LATER + slot)
    assert row["state"] != "dead"
    try:
        SL.picture_later("pic_google_wide2k", "a door", p["id"], dest, slot=slot, p=p, now=NOW + dt.timedelta(hours=2))
    except Exception:
        pass
    assert seller.direct_n == 1

def test_open_batch_picture_order_is_in_the_holds(setting, monkeypatch, tmp_path):
    seller = _wire(monkeypatch, setting, FakeGemini())
    p = dict(AHEAD_PAPER)
    dest = tmp_path / "sheet.png"
    slot = f"{p['id']}|sheet|hero|0"
    with pytest.raises(SL.PictureLater):
        SL.picture_later("pic_google_wide2k", "a door", p["id"], dest, slot=slot, p=p, now=NOW)
    core.flush_costs()
    OB.forget()
    want = round(float(SL._pic_row(SL.PIC_LATER + slot)["usd"]) * core.S("USD_INR", float), 2)

    assert OB.others_inr(again=True) == pytest.approx(want)
    by, live = OB.held()
    assert by.get(p["id"], 0.0) == pytest.approx(want) and p["id"] not in live
    assert OB.unbooked_inr({p["id"]}, set()) == pytest.approx(want)
    assert CF._out(p["id"]) == pytest.approx(want)
    assert [r for r in core.store().rows(OB.TAB) if r.get("state") in ("out", OB.HELD)] == []


def test_dead_first_sheet_does_not_block_later_sheet(setting, monkeypatch, tmp_path):
    setting("PAINTED_ON", "TRUE")
    setting("PICTURE_HALF_PRICE_ON", "FALSE")
    setting("MASTERS_ON", "FALSE")
    setting("LOUD_COVER_ON", "FALSE")
    setting("VIEWER_ON", "FALSE")
    p = {"id": "CFS1", "title": "S", "ahead": True, "slot_at": core.iso(NOW + dt.timedelta(days=3)),
         "seconds": 2.0, "step": "pictures"}
    sheets = [
        {"id": "ana", "kind": "figure", "of": "ana", "ground": "green", "layout": "row", "ready": False, "fault": "dead",
         "fields": [{"name": f"a{i}"} for i in range(4)]},
        {"id": "faces", "kind": "faces", "of": "ana", "ground": "green", "layout": "grid",
         "fields": [{"name": f"f{i}"} for i in range(4)]},
    ]
    script = {"drawer": "stage", "rows": [{"n": 1, "line": 0, "who": "", "place": "p1", "say": "hi"}],
              "lines": [{"who": "Ana", "say": "hi"}], "painted": {"sheets": sheets, "fields": {}}}
    v = {"clock": {"lines": [{"t0": 0.0, "t1": 2.0}]}, "seconds": 2.0}
    asked = []

    def buy(kind, text, ep, dest, refs=(), **kw):
        asked.append((Path(dest).name, list(refs)))
        Path(dest).write_bytes(b"not a png")
        return dest

    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None)
    monkeypatch.setattr(PF, "_dump", lambda *a, **k: None)      # the store of the finished paper is another test
    try:
        PF.prepare(p, script, v, str(tmp_path), buy=buy)
    except (CF.Waits, CF.Held):
        pass
    assert any("faces" in name for name, _refs in asked), asked


def test_paid_file_gone_is_a_fault_not_a_new_buy(setting, monkeypatch, tmp_path):
    seller = _wire(monkeypatch, setting, FakeGemini())
    seller.refuse_code = 400
    monkeypatch.setattr(SK, "_fetch", lambda name, dest: False)
    p = {"id": "CFSE5", "title": "T", "ahead": True, "slot_at": core.iso(NOW + dt.timedelta(days=3)),
         "seconds": 2.0, "step": "pictures"}
    sheet = _place_sheet("hero")
    dest = tmp_path / "sheet.png"
    slot = f"{p['id']}|sheet|hero|0"

    got = SL.picture_later("pic_google_wide2k", "four panels", p["id"], dest, name=PB.sheet_name(p["id"], sheet),
                           slot=slot, p=p, now=NOW)
    assert str(got) == str(dest) and dest.exists() and len(seller.direct) == 1
    dest.unlink()
    row = SL._pic_row(SL.PIC_LATER + slot)
    assert row["state"] == "fulled"
    assert not any(r.get("cid") == SL._pic_cid(row) for r in core.store().rows("Cost_Log"))

    with pytest.raises(SL.Unsettled) as e:
        PB.buy_sheet(p["id"], sheet, str(tmp_path), paper=p, pays=lambda _: True)
    assert "paid" in str(e.value) and "gone" in str(e.value)

    rec = PB.sheet_ready(p["id"], sheet, str(tmp_path), paper=p, pays=lambda _: True)
    assert rec["ready"] is False and "paid" in rec["fault"] and "gone" in rec["fault"]
    assert "not bought" not in rec["fault"]
    assert len(seller.direct) == 1


def _sheets(**first):
    f = lambda i, n: {"id": i, "kind": n, "of": "ana", "ground": "green", "layout": "row" if n == "figure" else "grid", "text": i, "fields": [{"name": f"{i}{k}"} for k in range(4)]}
    return [dict(f("ana", "figure"), **first), f("faces", "faces")]

def _walk(setting, monkeypatch, tmp_path, sheets, pays):
    from whatifs import paintplan as PP, setfilm as SF, skins as SK
    setting("PAINTED_ON", "TRUE"); setting("PICTURE_HALF_PRICE_ON", "FALSE"); setting("MASTERS_ON", "FALSE")
    monkeypatch.setattr(SK, "_fetch", lambda n, d: False); monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_pays", pays); monkeypatch.setattr(PF, "_dump", lambda *a, **k: None)
    monkeypatch.setattr(PP, "order", lambda sh: sh["text"])
    p = {"id": "CFS1", "title": "S", "ahead": True, "slot_at": core.iso(core.now_utc() + dt.timedelta(days=3)), "step": "pictures"}
    script = {"drawer": "stage", "rows": [{"n": 1, "line": 0, "who": "", "place": "p1", "say": "hi"}], "lines": [{"who": "Ana", "say": "hi"}], "painted": {"sheets": sheets, "fields": {}}}
    v = {"clock": {"lines": [{"t0": 0.0, "t1": 2.0}]}, "seconds": 2.0}
    return p, script, v

def test_money_held_sheets_wait_a_day(setting, monkeypatch, tmp_path):
    def pays(*a, **k): raise CF.Held("money: no room")
    p, script, v = _walk(setting, monkeypatch, tmp_path, _sheets(), pays)
    t = core.now_utc()
    try: PF.prepare(p, script, v, str(tmp_path), buy=lambda *a, **k: None)
    except CF.Waits as x: assert str(x).startswith("money"), str(x)
    assert p["after"] >= core.iso(t + dt.timedelta(hours=CF.REST_H - 1)), p.get("after")

def test_dead_first_the_next_leads_and_money_is_not_death(setting, monkeypatch, tmp_path):
    for fault, asked_want in (("the fields do not show the same being.", True), ("was not bought: the seller or the money stop said no.", False)):
        asked = []
        def buy(kind, text, ep, dest, refs=(), **kw):
            asked.append(Path(dest).name)
            if "faces" in Path(dest).name: Path(dest).write_bytes(b"x")
        p, script, v = _walk(setting, monkeypatch, tmp_path, _sheets(ready=False, fault=fault), lambda *a, **k: None)
        try: PF.prepare(p, script, v, str(tmp_path), buy=buy)
        except (CF.Waits, CF.Held): pass
        assert any("faces" in n for n in asked) is asked_want, (fault, asked)

def test_orphan_order_stops_holding_after_a_week(setting, monkeypatch, tmp_path):
    setting("USD_INR", "117")
    now = core.now_utc()
    core.store().append("Text_Batches", [{"ts": core.iso(now - dt.timedelta(days=2)), "key": "piclater|a", "batch_id": "b1", "episode_id": "F1", "state": "open", "usd": 0.1},
                                         {"ts": core.iso(now - dt.timedelta(days=40)), "key": "piclater|b", "batch_id": "b2", "episode_id": "F2", "state": "open", "usd": 0.1}])
    assert OB.others_inr(again=True) == 11.7, OB.others_inr(again=True)

def test_two_jobs_only_one_full_buy(setting, monkeypatch, tmp_path):
    row = {"ts": core.iso(core.now_utc()), "key": "piclater|x", "batch_id": "b", "episode_id": "F", "state": "open", "usd": 0.1}
    core.store().append("Text_Batches", [row])
    a, b = SL._pic_row("piclater|x"), SL._pic_row("piclater|x")
    assert SL._pic_mark(a, state="full") is True and SL._pic_mark(b, state="full") is False

def test_a_removed_first_painting_with_its_second_try_ordered_is_not_called_lost(setting, tmp_path):
    key = SL.PIC_LATER + "F1|skin|k.png|"
    core.store().append("Text_Batches", [{"ts": core.iso(core.now_utc()), "key": key + n, "batch_id": "b" + n, "episode_id": "F1", "state": s, "usd": 0.1} for n, s in (("0", "fulled"), ("1", "open"))])
    d = tmp_path / "k.png"
    assert str(SL.picture_later("pic_google_wide", "a wall", "F1", d, name="", slot="F1|skin|k.png|0", p=None)) == str(d)
