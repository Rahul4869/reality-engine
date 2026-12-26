"""Job 67 part 4: THE BOOKS SAY MORE THAN WAS BILLED. A day of a story's buying, asked of the practice sellers (tools/livesim_world.py, the
stand-in of Google and of fal, whose price list was read on the sellers' own pages and is never read from the pipeline), and the day's
sum of Cost_Log held against the day's sum of the stand-in's bill, seller by seller, within one percent.
Found in the practice life (tools/livesim.py --life g --days 3, 26 Dec 2026): Google's pictures were booked at USD 0.05025 each and billed
USD 0.03945 (44 pictures, Rs 259 written, Rs 203 billed: the whole of Google's gap). samplekinds._usd priced every token of a picture's
answer at the picture rate; Google's page bills the 1,120 tokens of a 1K picture at it and the rest of the answer (its words, its
thinking) at the text rate. Never mended by booking less than the seller may bill: the test also holds a picture's book at or above its bill.
Offline: every request is answered by the stand-in at the wire, nothing calls out, no key."""
import io, json, types
import pytest
import requests
from PIL import Image
from whatifs import core, governor as G, samplekinds as SK, sellers as SL

T0 = 1798272000.0      # 27 Dec 2026, 08:00 UTC: a December day (Google's Flash and voice prices step on 1 January)


def _png(c=(200, 90, 20)):
    b = io.BytesIO(); Image.new("RGB", (72, 128), c).save(b, "PNG"); return b.getvalue()


class Answer:
    """The stand-in's answer as requests gives one."""
    def __init__(self, got):
        self.status_code, self.headers, self.content = got[0], dict(got[1] or {}), got[2]; self.text = self.content.decode("utf-8", "replace"); self.ok = self.status_code < 400
    def json(self): return json.loads(self.text)
    def iter_content(self, n=65536):
        for i in range(0, len(self.content), n): yield self.content[i:i + n]
    def raise_for_status(self):
        if self.status_code >= 400: raise requests.HTTPError(str(self.status_code))
    def close(self): pass
    def __enter__(self): return self
    def __exit__(self, *a): return False


@pytest.fixture
def world(tmp_path, monkeypatch):
    """The practice sellers, asked at the wire; the clock moves a minute a request so a seller's queue finishes."""
    from urllib.parse import urlencode
    from tools import livesim_world as W
    life = types.SimpleNamespace(dir=str(tmp_path), seed="1", special={"story": True}, total=lambda w, v, t: 15)
    w = W.World(life, W.Kit(str(tmp_path / "kit"))); clock = [T0]
    def call(m):
        def go(url, headers=None, params=None, json=None, data=None, timeout=0, **k):
            clock[0] += 60.0; body = __import__("json").dumps(json).encode() if json is not None else data or b""; q = urlencode(params or {})
            return Answer(w.handle(clock[0], "test", m, url + (("&" if "?" in url else "?") + q if q else ""), dict(headers or {}), body, {}))
        return go
    monkeypatch.setattr(requests, "post", call("POST")); monkeypatch.setattr(requests, "get", call("GET"))
    monkeypatch.setenv("FAL_KEY", "practice"); monkeypatch.setenv("GEMINI_KEY", "practice")
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SK, "_sleep", lambda s: None); monkeypatch.setattr(SL.time, "sleep", lambda s: None)
    monkeypatch.setattr(G, "fal_allowed", lambda *a, **k: True); monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False); monkeypatch.setattr(G, "makers_shut", lambda *a, **k: False)
    return w


def _books(ep):
    """The day's book of this film, seller by seller, in rupees (the pipeline's own seller names as the practice world reads them)."""
    from tools.livesim_world import BOOKED
    core.flush_costs(); k = {}
    for r in core.store().rows("Cost_Log"):
        if r.get("episode_id") == ep and r.get("basis") != "summary":
            who = BOOKED.get(r.get("provider"), r.get("provider")); k[who] = k.get(who, 0.0) + float(r.get("inr") or 0)
    return k


def _bill(w):
    """The day's bill of the stand-in, seller by seller, in rupees (the rupee his card pays, which the pipeline's USD_INR also holds)."""
    from tools.livesim_world import RUPEE
    return {who: usd * RUPEE for m in w.paid.values() for who, usd in m.items()}


def _story_day(tmp_path, ep, pictures=15, clips=4, voices=3):
    """What one story buys of the sellers it pays by the piece: its pictures (each with the figure's sheet), its clips, its voices."""
    sheet = tmp_path / "sheet.png"; sheet.write_bytes(_png((10, 20, 30)))
    for i in range(pictures): SL.buy("pic_google", f"shot {i}: a woman on a wet road at dusk, the lamps come on one by one", ep, str(tmp_path / f"p{i}.png"), refs=[str(sheet)], seed=f"{ep}|{i}")
    for i in range(clips): SL.buy("clip_heygen_768_5s", f"shot {i}: she turns", ep, str(tmp_path / f"c{i}.mp4"), start=str(tmp_path / f"p{i}.png"), seed=f"{ep}|c{i}")
    for i in range(voices): SL.buy("voice_el_v4", f"Line {i}. What if the lamps never came on again?", ep, str(tmp_path / f"v{i}.wav"), voice="Rachel", seed=i)


def test_a_story_day_books_what_each_seller_bills_within_one_percent(world, tmp_path):
    _story_day(tmp_path, "SHJ67P4A")
    bill, books = _bill(world), _books("SHJ67P4A")
    assert bill.get("google", 0) > 0 and bill.get("fal", 0) > 0, bill
    for who in sorted(set(bill) | set(books)):
        got, wrote = bill.get(who, 0.0), books.get(who, 0.0)
        assert wrote >= got * 0.99 - 0.05, f"{who}: billed Rs {got:.2f}, written Rs {wrote:.2f}: the bill is higher"      # never less than the seller bills (2-decimal rupees of a row aside)
        assert wrote <= got * 1.01 + 0.05, f"{who}: the books say more than was billed: Rs {got:.2f} billed, Rs {wrote:.2f} written"


def test_one_google_picture_is_booked_at_its_bill_never_below(world, tmp_path):
    """Line by line: the picture's own row against the picture's own bill line (USD 0.03945 on the stand-in's page for a 1K picture)."""
    _story_day(tmp_path, "SHJ67P4B", pictures=1, clips=0, voices=0)
    line = [b for b in world.bill if b["who"] == "google"]; core.flush_costs()
    row = [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == "SHJ67P4B" and r.get("item") == "image"]
    assert len(line) == 1 and len(row) == 1, (line, row)
    billed, wrote = line[0]["usd"] * core.S("USD_INR", float), float(row[0]["inr"]); assert wrote >= billed - 0.01, (wrote, billed)      # never booked below what it was billed (a row holds whole paise)
    assert wrote == pytest.approx(billed, rel=0.01), (wrote, billed)


def test_a_picture_whose_answer_holds_fewer_tokens_than_a_picture_is_booked_all_at_the_picture_rate():
    """An answer that says fewer output tokens than a 1K picture is counted whole at the dearer rate: an estimate only errs upward."""
    j = {"usage": {"total_input_tokens": 1000, "total_output_tokens": 900, "total_thought_tokens": 0}}
    assert SK._usd("pic_google", "x", j) == pytest.approx(900 * 30e-6 + 1000 * 1.5e-6)
    j = {"usage": {"total_input_tokens": 1500, "total_output_tokens": 1520, "total_thought_tokens": 80}}
    assert SK._usd("pic_google", "x", j) == pytest.approx(1120 * 30e-6 + 480 * 7.5e-6 + 1500 * 1.5e-6)
