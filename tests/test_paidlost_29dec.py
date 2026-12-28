"""The five money and waiting faults of the painted films (29 Dec 2026): a walk of the real functions over the fake store. Fake seller only: no network, no key."""
import base64, datetime as dt, io, json, os
from pathlib import Path
import pytest
from PIL import Image
from whatifs import core, models as M, sellers as SL, skins, loudcover as LC, paintbuy as PB, paintfilm as PF

import importlib, re
for _p in (Path(__file__).resolve().parents[1] / "whatifs").glob("*.py"):      # whoever takes FAKE with him at his import is loaded before a test turns it off, or he keeps "real" for every test after this file
    if re.search(r"^from (?:whatifs)?\.\w+ import .*\bFAKE\b", _p.read_text(encoding="utf-8"), re.M):
        importlib.import_module("whatifs." + _p.stem)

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



@pytest.fixture
def painted(setting):
    for key, value in {
        "PAINTED_ON": "TRUE", "PICTURE_HALF_PRICE_ON": "TRUE",
        "LOUD_COVER_ON": "TRUE", "COMIC_DRAWER": "stage",
        "VIEWER_ON": "TRUE", "MASTERS_ON": "FALSE",
    }.items():
        setting(key, value)
    return {"id": "SCAUDIT", "title": "The Gate", "ahead": True,
            "slot_at": core.iso(core.now_utc() + dt.timedelta(days=3)),
            "seconds": 525.0, "step": "pictures"}


# ------------------------------------------------------------------ fault 1+5: a paid picture whose file is lost
def test_paid_picture_file_lost_never_buys_a_full_price_twice(env, tmp_path):
    dest = str(tmp_path / "skin.png")
    slot = f"{AHEAD_PAPER['id']}|skin|k.png|0"
    key = SL.PIC_LATER + slot
    call = lambda now: SL.picture_later("pic_google_wide", "a wall", AHEAD_PAPER["id"], dest,
                                         name="k.png", slot=slot, pays=lambda _: True, p=AHEAD_PAPER, now=now)
    with pytest.raises(M.BatchLater):
        call(NOW)
    assert len(env.posts) == 1
    bid = _pic_rows()[-1]["batch_id"]
    env.finish(bid)
    got = call(NOW + dt.timedelta(hours=1))
    assert got == dest and os.path.isfile(dest)
    cl = core.store().rows("Cost_Log")
    assert len(cl) == 1 and cl[0]["basis"] == "measured_batch"
    # the file cannot be kept: gone from the runner and never kept in the Drive folder
    os.remove(dest)
    env.finish(bid, state="JOB_STATE_FAILED")
    core.store().update("Text_Batches", "key", key, {"ts": core.iso(NOW - dt.timedelta(hours=50))})
    # the next visit may buy it once at full price
    call(NOW + dt.timedelta(hours=2))
    assert len(env.direct) == 1
    assert os.path.isfile(dest)
    # the file is lost again: no third buy, ever; the picture is failed with its reason
    os.remove(dest)
    for i in range(3):
        with pytest.raises((SL.Unsettled, SL.PictureLater)):
            call(NOW + dt.timedelta(hours=3 + i))
    assert len([u for u,_b in env.direct if "generativelanguage" in u]) == 1, [u[:70] for u,_b in env.direct]
    rows = _pic_rows()
    assert rows[-1]["state"] == "fulled", [(r["state"], r["batch_id"]) for r in rows]


# ------------------------------------------------------------------ fault 3: a wait that is not a money wait or an order still gets its hour
