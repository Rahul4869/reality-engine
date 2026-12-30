"""Half-price pictures via Gemini Batch API when nobody waits (28 Dec 2026). Fake seller only: no network, no key."""
import base64, datetime as dt, io, json, os
import pytest
from PIL import Image
from whatifs import core, models as M, sellers as SL, skins, loudcover as LC, paintbuy as PB, paintfilm as PF

NOW = dt.datetime(2026, 12, 28, 10, 0, tzinfo=dt.timezone.utc)
SLOT_FAR = NOW + dt.timedelta(hours=40)
SLOT_NEAR = NOW + dt.timedelta(hours=29)
AHEAD_PAPER = {"id": "CF202612281000009", "ahead": True, "step": "voice", "title": "Test Film", "slot_at": core.iso(SLOT_FAR)}
NEAR_PAPER = {"id": "CF202612281000019", "ahead": True, "step": "voice", "title": "Near Film", "slot_at": core.iso(SLOT_NEAR)}
DUE_PAPER = {"id": "CF20261228100002", "step": "voice", "title": "Due Film", "slot_at": core.iso(SLOT_FAR)}
USAGE = {"promptTokenCount": 500, "candidatesTokenCount": 1120, "thoughtsTokenCount": 200}
USAGE_2K = {"promptTokenCount": 500, "candidatesTokenCount": 1680, "thoughtsTokenCount": 200}


def _png_bytes(color=(30, 120, 200), size=(64, 36)):
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "PNG")
    return buf.getvalue()


def _good_place_sheet_png(size=(256, 256)):
    import numpy as np
    w, h = size
    y, x = np.mgrid[0:h, 0:w]
    r = ((x * 3 + y * 5) % 200 + 30).astype(np.uint8)
    g = ((x * 7 + y * 2) % 180 + 40).astype(np.uint8)
    b = ((x * 5 + y * 9) % 190 + 35).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(np.dstack([r, g, b]), "RGB").save(buf, "PNG")
    return buf.getvalue()


class _Rsp:
    def __init__(self, js=None, code=200, text=""):
        self.status_code, self._js = code, js
        self.text = text or json.dumps(js if js is not None else {})

    def json(self):
        return self._js


class FakeGemini:
    """Fake Gemini REST seller supporting :batchGenerateContent, GET batch, GET batches list, :cancel, and direct interactions."""

    def __init__(self):
        self.batches = {}       # bid -> {state, display_name, key, request, created, png, usage}
        self.posts = []         # list of (url, body, rows_at_post)
        self.gets = []          # list of url
        self.cancels = []       # list of bid
        self.direct = []        # list of (url, body)
        self.refuse_code = 0    # if set, batch POST returns this HTTP error code
        self.list_ok = True
        self.cancel_succeeds = False
        self.lose_post_reply = False
        self.png = _png_bytes()
        self.usage = dict(USAGE)
        self.direct_png = _png_bytes((200, 50, 50))
        self.item_error = None
        self.no_image = False

    def post(self, url, headers=None, json=None, timeout=None, **kw):
        if url.endswith(":cancel"):
            bid = url.split("/v1beta/", 1)[1].split(":cancel", 1)[0]
            self.cancels.append(bid)
            b = self.batches.get(bid)
            if b and b["state"] in ("JOB_STATE_PENDING", "JOB_STATE_RUNNING"):
                b["state"] = "JOB_STATE_SUCCEEDED" if self.cancel_succeeds else "JOB_STATE_CANCELLED"
            return _Rsp({"name": bid})
        if ":batchGenerateContent" in url:
            snap = [dict(r) for r in core.store().rows("Text_Batches")]
            self.posts.append((url, json, snap))
            if self.refuse_code:
                return _Rsp({"error": {"code": self.refuse_code, "message": "bad batch"}}, code=self.refuse_code)
            bid = f"batches/pic_{len(self.batches) + 1}"
            batch = (json or {}).get("batch") or {}
            req0 = (((batch.get("input_config") or {}).get("requests") or {}).get("requests") or [{}])[0]
            custom = (req0.get("metadata") or {}).get("key") or batch.get("display_name") or ""
            self.batches[bid] = {
                "name": bid,
                "display_name": batch.get("display_name") or custom,
                "key": custom,
                "state": "JOB_STATE_PENDING",
                "request": req0.get("request") or {},
                "created": core.iso(NOW),
                "png": None,
                "usage": None,
            }
            if self.lose_post_reply:
                import requests
                raise requests.exceptions.ReadTimeout("lost after send")
            return _Rsp({"name": bid, "metadata": {"state": "JOB_STATE_PENDING", "displayName": batch.get("display_name") or custom}})
        # direct interactions call (full price)
        self.direct.append((url, json))
        b64 = base64.b64encode(self.direct_png).decode("ascii")
        return _Rsp({
            "steps": [{"content": [{"type": "image", "data": b64}]}],
            "usage": {"total_input_tokens": 500, "total_output_tokens": 1120, "total_thought_tokens": 200},
        })

    def get(self, url, headers=None, params=None, timeout=None, **kw):
        self.gets.append(url)
        if "/v1beta/batches?" in url or url.endswith("/v1beta/batches"):
            if not self.list_ok:
                raise ConnectionError("cannot list batches")
            return _Rsp({
                "batches": [
                    {
                        "name": bid,
                        "displayName": b["display_name"],
                        "metadata": {"state": b["state"], "displayName": b["display_name"], "createTime": b["created"]},
                    }
                    for bid, b in self.batches.items()
                ]
            })
        if "/v1beta/batches/" in url:
            bid = "batches/" + url.split("/v1beta/batches/", 1)[1].split("?", 1)[0]
            b = self.batches.get(bid)
            if not b:
                return _Rsp({"error": {"code": 404, "message": "not found"}}, code=404)
            out = {"name": bid, "metadata": {"state": b["state"], "displayName": b["display_name"]}}
            if b["state"] == "JOB_STATE_SUCCEEDED":
                if self.item_error:
                    item = {"error": self.item_error, "metadata": {"key": b["key"]}}
                elif self.no_image:
                    item = {"response": {"candidates": [{"content": {"parts": [{"text": "sorry"}]}}]}, "metadata": {"key": b["key"]}}
                else:
                    raw = b["png"] if b["png"] is not None else self.png
                    b64 = base64.b64encode(raw).decode("ascii")
                    item = {
                        "metadata": {"key": b["key"]},
                        "response": {
                            "candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "image/png", "data": b64}}]}}],
                            "usageMetadata": dict(b["usage"] if b["usage"] is not None else self.usage),
                        },
                    }
                out["response"] = {"inlinedResponses": {"inlinedResponses": [item]}}
            return _Rsp(out)
        raise AssertionError(f"unexpected GET {url}")

    def finish(self, bid=None, state="JOB_STATE_SUCCEEDED", png=None, usage=None):
        for k, b in self.batches.items():
            if bid is None or k == bid:
                b["state"] = state
                if png is not None:
                    b["png"] = png
                if usage is not None:
                    b["usage"] = dict(usage)


@pytest.fixture
def env(monkeypatch, setting):
    seller = FakeGemini()
    monkeypatch.setattr(SL, "FAKE", False)
    monkeypatch.setattr(core, "FAKE", False)
    monkeypatch.setattr(SL, "now_utc", lambda: NOW)
    monkeypatch.setenv("GEMINI_KEY", "fake-test-key")
    monkeypatch.setattr(SL, "door", lambda kind: (True, ""))
    monkeypatch.setattr(SL, "_today", lambda kind: 1.0)
    import requests
    monkeypatch.setattr(requests, "post", seller.post)
    monkeypatch.setattr(requests, "get", seller.get)
    # Also wire outbook.Numbered to use fake seller so full-price SL.buy uses no network
    from whatifs import outbook as OB
    monkeypatch.setattr(OB, "Numbered", lambda: seller)
    setting("PICTURE_HALF_PRICE_ON", "TRUE")
    setting("USD_INR", "117")
    setting("PRICE_BATCH_DISCOUNT", "0.5")
    return seller


def _pic_rows():
    return [r for r in core.store().rows("Text_Batches") if str(r.get("key") or "").startswith("piclater|")]


def _expected_full_usd(out_tokens=1120):
    return out_tokens * 30e-6 + 200 * 7.5e-6 + 500 * 1.5e-6


def _place_sheet(sid):
    return {
        "id": sid,
        "kind": "place",
        "ground": "none",
        "text": f"four painted panels of {sid}",
        "fields": [{"name": f"{sid}_a"}, {"name": f"{sid}_b"}, {"name": f"{sid}_c"}, {"name": f"{sid}_d"}],
    }


def _setup_paintfilm(monkeypatch, setting, sheets, pays_fn=None):
    from whatifs import comicfilm as CF, paintplan as PP, setfilm as SF, skins as SK
    setting("PAINTED_ON", "TRUE")
    monkeypatch.setattr(SK, "_fetch", lambda name, dest: False)
    monkeypatch.setattr(SK, "_keep", lambda name, src: None)
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_pays", pays_fn or (lambda *a, **k: None))
    monkeypatch.setattr(CF, "_sent", lambda p_, part: p_.__setitem__("out", part))
    monkeypatch.setattr(CF, "_back_in", lambda p_: p_.pop("out", None))
    monkeypatch.setattr(PF, "_dump", lambda *a, **k: None)
    monkeypatch.setattr(PF, "_plan_for", lambda *a, **k: {"ok": True})
    monkeypatch.setattr(PP, "sheets", lambda *a, **k: [dict(s) for s in sheets])
    monkeypatch.setattr(PP, "order", lambda sh: str(sh.get("text") or "four panels"))
    monkeypatch.setattr(PP, "shots", lambda *a, **k: [{"n": 1, "secs": 2.0}])
    p = dict(AHEAD_PAPER)
    script = {"drawer": "stage", "rows": [{"n": 1, "line": 0, "who": "", "place": "p1", "say": "hi"}]}
    v = {"clock": {"lines": [{"t0": 0.0, "t1": 2.0}]}, "seconds": 2.0}
    return p, script, v


def test_cell_ships_true_since_30_dec_with_help_text():
    assert "PICTURE_HALF_PRICE_ON" in core.DEFAULTS
    val, desc = core.DEFAULTS["PICTURE_HALF_PRICE_ON"]
    assert val == "TRUE"
    assert desc.strip() and desc.isascii()


def test_ordered_writes_row_before_post_and_asks_full_price(env, tmp_path):
    dest = str(tmp_path / "skin.png")
    ref = _png_bytes((10, 20, 30), (16, 16))
    asked = []
    full_inr = SL.usd("pic_google_wide") * 117.0

    def pays(inr):
        asked.append(inr)
        return True

    with pytest.raises(M.BatchLater):
        SL.picture_later(
            "pic_google_wide", "a bright kitchen wall", AHEAD_PAPER["id"], dest,
            name="painted_kitchen_day_front.png", refs=[(ref, "image/png")],
            slot=f"{AHEAD_PAPER['id']}|skin|painted_kitchen_day_front.png|0",
            pays=pays, p=AHEAD_PAPER, now=NOW,
        )

    assert len(env.posts) == 1
    url, body, snap = env.posts[0]
    assert ":batchGenerateContent" in url
    assert "gemini-nano-banana-3" in url
    # Reference image bytes travelled in the batch request
    parts = body["batch"]["input_config"]["requests"]["requests"][0]["request"]["contents"][0]["parts"]
    assert any("inlineData" in pt and pt["inlineData"]["data"] == base64.b64encode(ref).decode("ascii") for pt in parts)
    # Row was written BEFORE POST left, with key, film, name, full price
    pic_snap = [r for r in snap if str(r.get("key") or "").startswith("piclater|")]
    assert len(pic_snap) == 1
    assert pic_snap[0]["state"] == "sending"
    assert pic_snap[0]["episode_id"] == AHEAD_PAPER["id"]
    assert pic_snap[0]["role"] == "painted_kitchen_day_front.png"
    assert abs(float(pic_snap[0]["usd"]) - SL.usd("pic_google_wide")) < 1e-6
    # After POST, row is open with real batch id
    rows = _pic_rows()
    assert len(rows) == 1 and rows[0]["state"] == "open" and rows[0]["batch_id"] == "batches/pic_1"
    # Money stop asked FULL price; nothing booked on Cost_Log yet
    assert asked == [pytest.approx(full_inr)]
    core.flush_costs()
    assert core.store().rows("Cost_Log") == []
    assert not os.path.exists(dest)


def test_pic_google_wide2k_uses_2k_size_and_cost(env, tmp_path):
    dest = str(tmp_path / "sheet2k.png")
    slot = f"{AHEAD_PAPER['id']}|sheet|s2k|0"
    asked = []
    pays = lambda inr: (asked.append(inr), True)[1]

    with pytest.raises(M.BatchLater):
        SL.picture_later("pic_google_wide2k", "four painted panels", AHEAD_PAPER["id"], dest,
                         name="sheet2k.png", slot=slot, pays=pays, p=AHEAD_PAPER, now=NOW)
    assert len(env.posts) == 1
    _url, body, _snap = env.posts[0]
    img_cfg = body["batch"]["input_config"]["requests"]["requests"][0]["request"]["generationConfig"]["imageConfig"]
    assert img_cfg["imageSize"] == "2K"
    assert img_cfg["aspectRatio"] == "16:9"
    assert asked == [pytest.approx(SL.usd("pic_google_wide2k") * 117.0)]

    env.finish("batches/pic_1", usage=USAGE_2K)
    got = SL.picture_later("pic_google_wide2k", "four painted panels", AHEAD_PAPER["id"], dest,
                           name="sheet2k.png", slot=slot, pays=pays, p=AHEAD_PAPER, now=NOW + dt.timedelta(hours=1))
    assert got == dest and os.path.isfile(dest)
    core.flush_costs()
    cl = core.store().rows("Cost_Log")
    assert len(cl) == 1
    half_usd = round(_expected_full_usd(out_tokens=1680) * 0.5, 6)
    assert float(cl[0]["usd"]) == pytest.approx(half_usd, abs=1e-6)
    assert cl[0]["basis"] == "measured_batch"


def test_read_later_books_half_price_and_never_pays_twice(env, tmp_path):
    dest = str(tmp_path / "skin.png")
    slot = f"{AHEAD_PAPER['id']}|skin|painted_kitchen_day_front.png|0"
    asked = []
    pays = lambda inr: (asked.append(inr), True)[1]

    # Visit 1: order
    with pytest.raises(M.BatchLater):
        SL.picture_later("pic_google_wide", "a bright kitchen wall", AHEAD_PAPER["id"], dest,
                         name="painted_kitchen_day_front.png", slot=slot, pays=pays, p=AHEAD_PAPER, now=NOW)
    assert len(env.posts) == 1 and len(asked) == 1

    # Visit 2: still pending -> waits, no new POST, no new pays call
    with pytest.raises(M.BatchLater):
        SL.picture_later("pic_google_wide", "a bright kitchen wall", AHEAD_PAPER["id"], dest,
                         name="painted_kitchen_day_front.png", slot=slot, pays=pays, p=AHEAD_PAPER, now=NOW + dt.timedelta(hours=1))
    assert len(env.posts) == 1 and len(asked) == 1

    # Visit 3: finished -> reads answer, writes PNG, books half price
    env.finish("batches/pic_1")
    got = SL.picture_later("pic_google_wide", "a bright kitchen wall", AHEAD_PAPER["id"], dest,
                           name="painted_kitchen_day_front.png", slot=slot, pays=pays, p=AHEAD_PAPER, now=NOW + dt.timedelta(hours=2))
    assert got == dest and os.path.isfile(dest)
    assert open(dest, "rb").read() == env.png
    assert len(env.posts) == 1 and env.direct == [] and len(asked) == 1
    assert _pic_rows()[0]["state"] == "done"

    core.flush_costs()
    cl = core.store().rows("Cost_Log")
    assert len(cl) == 1
    half_usd = round(_expected_full_usd() * 0.5, 6)
    assert float(cl[0]["usd"]) == pytest.approx(half_usd, abs=1e-6)
    assert float(cl[0]["inr"]) == pytest.approx(round(half_usd * 117.0, 2), abs=0.02)
    assert cl[0]["basis"] == "measured_batch"

    # Visit 4: already done -> no POST, no second Cost_Log row
    got2 = SL.picture_later("pic_google_wide", "a bright kitchen wall", AHEAD_PAPER["id"], dest,
                            name="painted_kitchen_day_front.png", slot=slot, pays=pays, p=AHEAD_PAPER, now=NOW + dt.timedelta(hours=3))
    assert got2 == dest and len(env.posts) == 1 and len(core.store().rows("Cost_Log")) == 1


def test_killed_between_order_and_note_recovers_without_paying_twice(env, tmp_path):
    dest = str(tmp_path / "skin.png")
    slot = f"{AHEAD_PAPER['id']}|skin|k.png|0"
    env.lose_post_reply = True

    with pytest.raises(M.BatchLater):
        SL.picture_later("pic_google_wide", "a hall wall", AHEAD_PAPER["id"], dest,
                         name="k.png", slot=slot, pays=lambda _: True, p=AHEAD_PAPER, now=NOW)
    assert len(env.posts) == 1
    assert _pic_rows()[0]["state"] == "sending"

    # Seller list unreachable -> never orders again
    env.lose_post_reply = False
    env.list_ok = False
    with pytest.raises(M.BatchLater):
        SL.picture_later("pic_google_wide", "a hall wall", AHEAD_PAPER["id"], dest,
                         name="k.png", slot=slot, pays=lambda _: True, p=AHEAD_PAPER, now=NOW + dt.timedelta(hours=1))
    assert len(env.posts) == 1

    # Seller list readable + finished -> recovers existing batch_id and reads it
    env.list_ok = True
    env.finish("batches/pic_1")
    got = SL.picture_later("pic_google_wide", "a hall wall", AHEAD_PAPER["id"], dest,
                           name="k.png", slot=slot, pays=lambda _: True, p=AHEAD_PAPER, now=NOW + dt.timedelta(hours=2))
    assert got == dest and os.path.isfile(dest)
    assert len(env.posts) == 1 and env.direct == []
    assert _pic_rows()[0]["batch_id"] == "batches/pic_1" and _pic_rows()[0]["state"] == "done"


def test_refused_and_failed_are_cancelled_reread_and_bought_full_price(env, tmp_path):
    # Case A: POST refused (400) -> bought once at full price
    dest_a = str(tmp_path / "a.png")
    env.refuse_code = 400
    got_a = SL.picture_later("pic_google_wide", "a park wall", AHEAD_PAPER["id"], dest_a,
                             name="a.png", slot=f"{AHEAD_PAPER['id']}|skin|a.png|0",
                             pays=lambda _: True, p=AHEAD_PAPER, now=NOW)
    assert got_a == dest_a and os.path.isfile(dest_a)
    assert len(env.posts) == 1 and len(env.direct) == 1
    assert open(dest_a, "rb").read() == env.direct_png

    # Case B: order accepted, then JOB_STATE_FAILED -> cancelled, read once more, bought once at full price
    env.refuse_code = 0
    dest_b = str(tmp_path / "b.png")
    slot_b = f"{AHEAD_PAPER['id']}|skin|b.png|0"
    with pytest.raises(M.BatchLater):
        SL.picture_later("pic_google_wide", "a street wall", AHEAD_PAPER["id"], dest_b,
                         name="b.png", slot=slot_b, pays=lambda _: True, p=AHEAD_PAPER, now=NOW)
    bid_b = _pic_rows()[-1]["batch_id"]
    env.finish(bid_b, state="JOB_STATE_FAILED")
    gets_before = len(env.gets)
    got_b = SL.picture_later("pic_google_wide", "a street wall", AHEAD_PAPER["id"], dest_b,
                             name="b.png", slot=slot_b, pays=lambda _: True, p=AHEAD_PAPER, now=NOW + dt.timedelta(hours=1))
    assert got_b == dest_b and os.path.isfile(dest_b)
    assert bid_b in env.cancels
    assert len(env.gets) >= gets_before + 2   # initial read + re-read after cancel
    assert len(env.direct) == 2

    # Case C: succeeded item has error -> bought once at full price
    dest_c = str(tmp_path / "c.png")
    slot_c = f"{AHEAD_PAPER['id']}|skin|c.png|0"
    with pytest.raises(M.BatchLater):
        SL.picture_later("pic_google_wide", "a room wall", AHEAD_PAPER["id"], dest_c,
                         name="c.png", slot=slot_c, pays=lambda _: True, p=AHEAD_PAPER, now=NOW)
    bid_c = _pic_rows()[-1]["batch_id"]
    env.item_error = {"code": 3, "message": "blocked"}
    env.finish(bid_c, state="JOB_STATE_SUCCEEDED")
    got_c = SL.picture_later("pic_google_wide", "a room wall", AHEAD_PAPER["id"], dest_c,
                             name="c.png", slot=slot_c, pays=lambda _: True, p=AHEAD_PAPER, now=NOW + dt.timedelta(hours=1))
    assert got_c == dest_c and len(env.direct) == 3


def test_too_old_order_is_cancelled_reread_then_bought_full_price(env, tmp_path):
    # Subcase 1: stays cancelled after cancel -> full price once
    dest = str(tmp_path / "old1.png")
    slot = f"{AHEAD_PAPER['id']}|skin|old1.png|0"
    with pytest.raises(M.BatchLater):
        SL.picture_later("pic_google_wide", "a roof wall", AHEAD_PAPER["id"], dest,
                         name="old1.png", slot=slot, pays=lambda _: True, p=AHEAD_PAPER, now=NOW)
    bid = _pic_rows()[-1]["batch_id"]
    core.store().update("Text_Batches", "batch_id", bid, {"ts": core.iso(NOW - dt.timedelta(hours=25))})
    gets_before = len(env.gets)
    got = SL.picture_later("pic_google_wide", "a roof wall", AHEAD_PAPER["id"], dest,
                           name="old1.png", slot=slot, pays=lambda _: True, p=AHEAD_PAPER, now=NOW)
    assert got == dest and bid in env.cancels and len(env.gets) >= gets_before + 2 and len(env.direct) == 1

    # Subcase 2: re-read after cancel finds it actually succeeded -> uses half-price answer, NEVER buys full price
    dest2 = str(tmp_path / "old2.png")
    slot2 = f"{AHEAD_PAPER['id']}|skin|old2.png|0"
    with pytest.raises(M.BatchLater):
        SL.picture_later("pic_google_wide", "a shop wall", AHEAD_PAPER["id"], dest2,
                         name="old2.png", slot=slot2, pays=lambda _: True, p=AHEAD_PAPER, now=NOW)
    bid2 = _pic_rows()[-1]["batch_id"]
    core.store().update("Text_Batches", "batch_id", bid2, {"ts": core.iso(NOW - dt.timedelta(hours=25))})
    env.cancel_succeeds = True
    got2 = SL.picture_later("pic_google_wide", "a shop wall", AHEAD_PAPER["id"], dest2,
                            name="old2.png", slot=slot2, pays=lambda _: True, p=AHEAD_PAPER, now=NOW)
    assert got2 == dest2 and bid2 in env.cancels and len(env.direct) == 1
    assert open(dest2, "rb").read() == env.png


def test_slot_too_near_or_not_ahead_buys_full_price(env, tmp_path):
    dest1 = str(tmp_path / "near.png")
    assert not SL.picture_later_on(NEAR_PAPER, now=NOW)
    got1 = SL.picture_later("pic_google_wide", "a yard wall", NEAR_PAPER["id"], dest1,
                            name="near.png", pays=lambda _: True, p=NEAR_PAPER, now=NOW)
    assert got1 == dest1 and env.posts == [] and len(env.direct) == 1 and _pic_rows() == []

    dest2 = str(tmp_path / "due.png")
    assert not SL.picture_later_on(DUE_PAPER, now=NOW)
    got2 = SL.picture_later("pic_google_wide", "a cave wall", DUE_PAPER["id"], dest2,
                            name="due.png", pays=lambda _: True, p=DUE_PAPER, now=NOW)
    assert got2 == dest2 and env.posts == [] and len(env.direct) == 2 and _pic_rows() == []


def test_cell_false_is_same_as_today(env, tmp_path, setting):
    setting("PICTURE_HALF_PRICE_ON", "FALSE")
    assert not SL.picture_later_on(AHEAD_PAPER, now=NOW)
    dest = str(tmp_path / "today.png")
    got = SL.picture_later("pic_google_wide", "a plain wall", AHEAD_PAPER["id"], dest,
                           name="today.png", pays=lambda _: True, p=AHEAD_PAPER, now=NOW)
    assert got == dest and env.posts == [] and len(env.direct) == 1 and _pic_rows() == []


def test_skins_checks_and_retries_batch_picture(env, tmp_path, setting, monkeypatch):
    setting("PLACE_SKINS_ON", "TRUE")
    monkeypatch.setattr(skins, "_fetch", lambda name, dest: False)
    kept = {}
    monkeypatch.setattr(skins, "_keep", lambda name, src: kept.__setitem__(name, open(src, "rb").read()))
    monkeypatch.setattr(skins, "_heads_for", lambda rows: [])
    script = {"rows": [{"place": "kitchen", "light": "day"}]}
    looks = []

    def fake_look(path, **kw):
        looks.append(path)
        return "text on wall" if len(looks) == 1 else ""

    monkeypatch.setattr(skins, "wanted", lambda rows, lines=None: [{"place": "kitchen", "light": "day", "kind": "front", "file": "painted_kitchen_day_front.png"}])

    # Visit 1: orders attempt 0
    with pytest.raises(M.BatchLater):
        skins.ensure(AHEAD_PAPER, script, str(tmp_path), look=fake_look, ask=lambda *a, **k: "a wall", pays=lambda _: True)
    assert len(env.posts) == 1

    # Visit 2: reads attempt 0 -> fails check -> orders attempt 1
    env.finish("batches/pic_1")
    with pytest.raises(M.BatchLater):
        skins.ensure(AHEAD_PAPER, script, str(tmp_path), look=fake_look, ask=lambda *a, **k: "a wall", pays=lambda _: True)
    assert len(looks) == 1 and len(env.posts) == 2

    # Visit 3: reads attempt 1 -> passes check -> kept
    env.finish("batches/pic_2")
    rec = skins.ensure(AHEAD_PAPER, script, str(tmp_path), look=fake_look, ask=lambda *a, **k: "a wall", pays=lambda _: True)
    assert len(looks) == 2
    assert "painted_kitchen_day_front.png" in rec["bought"]
    assert "painted_kitchen_day_front.png" in kept


def test_skins_14_one_visit_orders_all(env, tmp_path, setting, monkeypatch):
    setting("PLACE_SKINS_ON", "TRUE")
    monkeypatch.setattr(skins, "_fetch", lambda name, dest: False)
    kept = {}
    monkeypatch.setattr(skins, "_keep", lambda name, src: kept.__setitem__(name, open(src, "rb").read()))
    monkeypatch.setattr(skins, "_heads_for", lambda rows: [])
    wanted = [{"place": f"p{i}", "light": "day", "kind": "front", "file": f"painted_p{i}_day_front.png"} for i in range(14)]
    monkeypatch.setattr(skins, "wanted", lambda rows, lines=None: wanted)
    setting("SKINS_FILM_MAX", "20")
    script = {"rows": [{"place": f"p{i}", "light": "day"} for i in range(14)]}
    asked = []
    pays = lambda inr: (asked.append(inr), True)[1]

    # Visit 1: one pays ask for all 14, all 14 ordered, PictureLater raised once
    with pytest.raises(SL.PictureLater) as exc:
        skins.ensure(AHEAD_PAPER, script, str(tmp_path), look=lambda *a, **k: "", ask=lambda *a, **k: "a wall", pays=pays)
    assert "14" in str(exc.value)
    assert len(env.posts) == 14
    assert len(asked) == 1 and asked[0] == pytest.approx(14 * skins._price_inr())

    # Visit 2: all 14 read and kept
    env.finish()
    rec = skins.ensure(AHEAD_PAPER, script, str(tmp_path), look=lambda *a, **k: "", ask=lambda *a, **k: "a wall", pays=pays)
    assert len(env.posts) == 14 and len(rec["bought"]) == 14 and len(kept) == 14


def test_loudcover_does_not_mark_lost_on_picture_later(env, tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, setfilm as SF
    p = dict(AHEAD_PAPER)
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_sent", lambda p_, part: p_.setdefault("out", part))
    monkeypatch.setattr(CF, "_back_in", lambda p_: p_.pop("out", None))
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    idea = {"from_line": 1, "moment": "big soup", "thing_giant": "soup bowl", "word": "SOUP"}
    script = {"rows": [], "title": "Soup"}

    # Visit 1: orders batch; must NOT set p["out"]
    with pytest.raises(M.BatchLater):
        LC._buy_one(p, script, str(tmp_path), None, 1, idea, "loudcover1", "loud1.jpg")
    assert not p.get("out") and len(env.posts) == 1

    # Visit 2: reads batch and runs measure()
    env.finish("batches/pic_1")
    cand, stop = LC._buy_one(p, script, str(tmp_path), None, 1, idea, "loudcover1", "loud1.jpg")
    assert not stop and cand is not None and os.path.isfile(cand["path"])


def test_loudcover_one_visit_orders_all(env, tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, setfilm as SF
    p = dict(AHEAD_PAPER)
    p["loud_ideas"] = [
        {"from_line": 1, "moment": f"m{i}", "thing_giant": f"t{i}", "word": f"W{i}"}
        for i in range(3)
    ]
    asked = []
    monkeypatch.setattr(CF, "_pays", lambda p_, label, inr, bucket: asked.append((label, inr)))
    monkeypatch.setattr(CF, "_sent", lambda p_, part: p_.__setitem__("out", part))
    monkeypatch.setattr(CF, "_back_in", lambda p_: p_.pop("out", None))
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(LC, "_vision", lambda *a, **k: None)
    monkeypatch.setattr(LC, "_ref", lambda *a, **k: None)
    monkeypatch.setattr(LC, "_kept_rows", lambda *a, **k: set())
    monkeypatch.setattr(LC, "measure", lambda path, **k: ([], {}))      # flat stand-in pictures: their colour check has its own test (test_lures2_29dec)
    script = {"rows": [], "title": "Soup"}

    # Visit 1: orders all 3 first covers in one visit with one sum pays ask
    with pytest.raises(SL.PictureLater) as exc:
        LC.make(p, script, str(tmp_path), None)
    assert "3" in str(exc.value)
    assert len(env.posts) == 3
    assert len(asked) == 1 and asked[0][1] == pytest.approx(3 * CF.picture_inr() * 0.5)      # the gate asks the half price the order is billed (PICTURE_HALF_PRICE_ON)
    assert not p.get("out")

    # Visit 2: reads all 3 and returns candidates (no new POSTs for first 3)
    env.finish()
    cands = LC.make(p, script, str(tmp_path), None)
    assert len(env.posts) == 3
    assert len(cands) == 3 and all(os.path.isfile(c["path"]) for c in cands)


def test_paintbuy_orders_and_checks_sheet(env, tmp_path, monkeypatch):
    from whatifs import skins as SK
    monkeypatch.setattr(SK, "_fetch", lambda name, dest: False)
    monkeypatch.setattr(SK, "_keep", lambda name, src: None)
    sheet = _place_sheet("hero")
    with pytest.raises(M.BatchLater):
        PB.sheet_ready(AHEAD_PAPER, sheet, wd=str(tmp_path), pays=lambda _: True)
    assert len(env.posts) == 1

    # Visit 2: reads attempt 0 (flat solid blue) -> fails cut check -> orders attempt 1
    env.finish("batches/pic_1")
    with pytest.raises(M.BatchLater):
        PB.sheet_ready(AHEAD_PAPER, sheet, wd=str(tmp_path), pays=lambda _: True)
    assert len(env.posts) == 2

    # Visit 3: reads attempt 1 and finishes cut check without ordering again
    env.finish("batches/pic_2")
    res = PB.sheet_ready(AHEAD_PAPER, sheet, wd=str(tmp_path), pays=lambda _: True)
    assert res["ready"] is False and "flat" in res["fault"] and res["inr"] > 0 and len(env.posts) == 2


def test_14_sheets_two_visits(env, tmp_path, setting, monkeypatch):
    env.png = _good_place_sheet_png()
    sheets = [_place_sheet(f"p{i:02d}") for i in range(14)]
    asked = []
    p, script, v = _setup_paintfilm(monkeypatch, setting, sheets, pays_fn=lambda p_, label, inr, bucket: asked.append((label, inr)))
    visits = 0

    # Visit 1: orders all 14 with one sum money ask
    visits += 1
    with pytest.raises(SL.PictureLater) as exc:
        PF.prepare(p, script, v, str(tmp_path))
    assert "14" in str(exc.value)
    assert len(env.posts) == 14
    assert len(asked) == 1 and asked[0][1] == pytest.approx(14 * PB.sheet_inr() * 0.5)      # the gate asks the half price the order is billed (PICTURE_HALF_PRICE_ON)
    assert not p.get("out")

    # Visit 2: all 14 answers in -> reads, checks, stores, finishes
    env.finish()
    visits += 1
    res = PF.prepare(p, script, v, str(tmp_path))
    assert visits == 2
    assert res is script
    assert len(env.posts) == 14 and env.direct == []
    assert sum(1 for s in script["painted"]["sheets"] if s.get("ready")) == 14
    core.flush_costs()
    cl = core.store().rows("Cost_Log")
    assert len(cl) == 14
    assert all(r["basis"] == "measured_batch" for r in cl)
    assert len({r["cid"] for r in cl}) == 14


def test_14_sheets_two_bad_three_visits(env, tmp_path, setting, monkeypatch):
    good = _good_place_sheet_png()
    bad = _png_bytes((30, 120, 200), (256, 256))
    env.png = good
    sheets = [_place_sheet(f"p{i:02d}") for i in range(14)]
    asked = []
    p, script, v = _setup_paintfilm(monkeypatch, setting, sheets, pays_fn=lambda p_, label, inr, bucket: asked.append((label, inr)))
    visits = 0

    # Visit 1: orders all 14
    visits += 1
    with pytest.raises(SL.PictureLater) as exc1:
        PF.prepare(p, script, v, str(tmp_path))
    assert "14" in str(exc1.value) and len(env.posts) == 14 and len(asked) == 1

    # Visit 2: 12 good, 2 bad (flat) -> 12 ready, 2 retried together in visit 2 with 1 sum ask
    env.finish(png=good)
    env.batches["batches/pic_3"]["png"] = bad
    env.batches["batches/pic_11"]["png"] = bad
    visits += 1
    with pytest.raises(SL.PictureLater) as exc2:
        PF.prepare(p, script, v, str(tmp_path))
    assert "2" in str(exc2.value)
    assert len(env.posts) == 16
    assert len(asked) == 2 and asked[1][1] == pytest.approx(2 * PB.sheet_inr() * 0.5)      # the gate asks the half price the order is billed (PICTURE_HALF_PRICE_ON)
    assert sum(1 for s in script["painted"]["sheets"] if s.get("ready")) == 12

    # Visit 3: 2 retries good -> all 14 ready
    env.finish(png=good)
    visits += 1
    res = PF.prepare(p, script, v, str(tmp_path))
    assert visits == 3
    assert res is script
    assert len(env.posts) == 16 and env.direct == []
    assert sum(1 for s in script["painted"]["sheets"] if s.get("ready")) == 14
    core.flush_costs()
    cl = core.store().rows("Cost_Log")
    assert len(cl) == 16
    assert all(r["basis"] == "measured_batch" for r in cl)
    assert len({r["cid"] for r in cl}) == 16


def test_money_stop_blocks_all_before_any_order_leaves(env, tmp_path, setting, monkeypatch):
    from whatifs import comicfilm as CF
    sheets = [_place_sheet(f"p{i:02d}") for i in range(14)]
    asked = []

    def refuse(p_, label, inr, bucket):
        asked.append((label, inr))
        raise CF.Held("purse full")

    p, script, v = _setup_paintfilm(monkeypatch, setting, sheets, pays_fn=refuse)
    # a money stop never leaves the film waiting for ever, but it also never goes back to the stage: the film waits
    with pytest.raises(CF.Waits):
        PF.prepare(p, script, v, str(tmp_path))
    assert len(asked) == 1 and asked[0][1] == pytest.approx(14 * PB.sheet_inr() * 0.5)      # the gate asks the half price the order is billed (PICTURE_HALF_PRICE_ON)
    assert env.posts == []
    assert _pic_rows() == []


def test_slot_comes_nearer_than_30h_cancels_rereads_and_buys_full_in_one_visit(env, tmp_path, setting, monkeypatch):
    good = _good_place_sheet_png()
    env.png = good
    env.direct_png = good
    sheets = [_place_sheet(f"p{i:02d}") for i in range(14)]
    p, script, v = _setup_paintfilm(monkeypatch, setting, sheets)

    # Visit 1: slot is 40h away -> orders all 14
    with pytest.raises(SL.PictureLater):
        PF.prepare(p, script, v, str(tmp_path))
    assert len(env.posts) == 14

    # 4 succeeded, 10 still pending; the film has now waited 40 h for pictures (the desk, 28 Dec: a slot makes no painted picture dearer)
    for i in range(1, 5):
        env.batches[f"batches/pic_{i}"]["state"] = "JOB_STATE_SUCCEEDED"
    p["pic_waited_h"] = SL.PIC_WAIT_MOST_H

    # Visit 2: settles 4 half-price + cancels/re-reads/buys 10 full-price in ONE visit
    res = PF.prepare(p, script, v, str(tmp_path))
    assert res is script
    assert len(env.posts) == 14
    assert len(env.cancels) == 10
    assert len(env.direct) == 10
    assert sum(1 for s in script["painted"]["sheets"] if s.get("ready")) == 14
    assert not p.get("out")
    core.flush_costs()
    cl = core.store().rows("Cost_Log")
    assert sum(1 for r in cl if r["basis"] == "measured_batch") == 4


def test_paintfilm_covers_propagates_batch_later(monkeypatch, tmp_path):
    monkeypatch.setattr(PF, "on", lambda: True)
    monkeypatch.setattr(LC, "on", lambda: True)
    monkeypatch.setattr(PF, "_main_face_ref", lambda *a, **k: None)

    def raise_later(*a, **k):
        raise SL.PictureLater("3 loud cover orders out")

    monkeypatch.setattr(LC, "make", raise_later)
    with pytest.raises(M.BatchLater):
        PF.covers(dict(AHEAD_PAPER), {"painted": {"sheets": [], "fields": {}}}, str(tmp_path))


def test_models_batches_old_skips_piclater_rows(monkeypatch):
    old_ts = core.iso(core.now_utc() - dt.timedelta(hours=30))
    core.store().append("Text_Batches", [{
        "ts": old_ts, "key": "piclater|CF1|skin|a.png|0", "batch_id": "batches/pic_old",
        "episode_id": "CF1", "role": "a.png", "family": "google", "model": "gemini-nano-banana-3",
        "state": "open", "usd": "0.06",
    }])
    called = []
    import requests
    monkeypatch.setattr(requests, "get", lambda url, **kw: called.append(url))
    M._batches_old({})
    assert called == []
