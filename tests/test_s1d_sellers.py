"""STAGE 1 D4 - THE SELLERS' DOOR (whatifs/sellers.py): ONE buy of a sample-maker kind for a form-D Short - the money door first, then the one
call (samplekinds.call), then the Cost_Log row by its state (paid = what it cost, unsettled = the kind's bound, failed = nothing) under the items
costguard.reconcile reads; failed and unsettled raise. Offline: a stand-in, no call, no rupee. Fake mode, no keys, no network."""
import io, os, re, pytest
from PIL import Image
from whatifs import core, costguard as CG, governor as G, release as REL, samplekinds as SK, sellers as SL


def _png(w=72, h=128, c=(200, 90, 20)):
    b = io.BytesIO(); Image.new("RGB", (w, h), c).save(b, "PNG"); return b.getvalue()

def _rows(ep):
    core.flush_costs()
    return [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == ep]

def _inr(usd): return round(usd * core.S("USD_INR", float), 2)

def _paid_road(monkeypatch, reply, order=None):
    """The paid road: sellers out of fake mode, both doors open, samplekinds.call planted - it records what it was sent and answers `reply(kind)`."""
    sent = []
    monkeypatch.setattr(SL, "FAKE", False)
    def allowed(): (order if order is not None else []).append("door"); return True
    monkeypatch.setattr(G, "fal_allowed", allowed); monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: (order if order is not None else []).append("door") or False)
    def call(kind, text, start=None, refs=(), voice=None, http=None, seed=None):
        (order if order is not None else []).append("seller"); sent.append({"kind": kind, "text": text, "start": start, "refs": tuple(refs), "voice": voice, "seed": seed})
        return reply(kind)
    monkeypatch.setattr(SK, "call", call)
    return sent

def _answer(state, usd=None, data=None, why=""):
    return lambda kind: {"state": state, "usd": SK.KINDS[kind]["bound"] if usd is None else usd, "data": data, "extra": None, "model": SK.KINDS[kind]["model"], "why": why}


# ------------------------------------------------------------------ the door first, then the seller, then the row
def test_buy_asks_the_door_before_the_seller(monkeypatch, tmp_path):
    order = []; sent = _paid_road(monkeypatch, _answer("paid", usd=0.0412, data=_png()), order)
    sheet = str(tmp_path / "sheet.png"); open(sheet, "wb").write(_png(c=(10, 20, 30))); out = str(tmp_path / "f0.png")
    assert SL.buy("pic_google", "a man on a road", "SHD4A", out, refs=[sheet], seed="SHD4A|0") == out
    assert order == ["door", "seller"], order                                        # the door is asked BEFORE the seller
    assert open(out, "rb").read() == _png() and sent[0]["kind"] == "pic_google" and sent[0]["text"] == "a man on a road"
    assert sent[0]["refs"] == ((_png(c=(10, 20, 30)), "image/png"),) and isinstance(sent[0]["seed"], int) and 0 <= sent[0]["seed"] <= 4294967295      # the sheet as the seller takes it; a seed it takes
    rows = _rows("SHD4A")
    assert len(rows) == 1 and rows[0]["item"] == "image" and rows[0]["provider"] == "google" and float(rows[0]["units"]) == 1 and float(rows[0]["inr"]) == pytest.approx(_inr(0.0412)), rows      # paid = what it cost
    assert str(rows[0].get("basis") or "") != "unsettled" and rows[0].get("model") == SK.KINDS["pic_google"]["model"]
    # a shut door: nothing is sent, nothing is booked, it raises (fal's own door for a fal kind; the month's cap for a Google kind)
    for kind, shut in (("pic_plain", lambda: monkeypatch.setattr(G, "fal_allowed", lambda: False)), ("pic_google", lambda: monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: True))):
        del sent[:]; shut()
        with pytest.raises(RuntimeError, match="credit exhausted|cap reached"): SL.buy(kind, "a road", "SHD4B", str(tmp_path / "n.png"))
        assert sent == [] and _rows("SHD4B") == [] and not os.path.exists(str(tmp_path / "n.png")), kind
    with pytest.raises(ValueError, match="not a kind"): SL.buy("pic_other", "a road", "SHD4B", str(tmp_path / "n.png"))      # a kind outside the table is never asked of any door


def test_unsettled_books_the_bound(monkeypatch, tmp_path):
    sent = _paid_road(monkeypatch, _answer("unsettled", why="fal: no finished result in 900 s"))
    start = str(tmp_path / "f0.png"); open(start, "wb").write(_png())
    with pytest.raises(SL.Unsettled, match="no finished result"): SL.buy("clip_h3max_768_3s", "the wind turns", "SHD4C", str(tmp_path / "c0.mp4"), start=start, refs=[start])
    rows = _rows("SHD4C"); k = SK.KINDS["clip_h3max_768_3s"]
    assert len(rows) == 1 and rows[0]["item"] == "hero_clip" and rows[0]["provider"] == "fal" and rows[0]["basis"] == "unsettled", rows
    assert float(rows[0]["inr"]) == pytest.approx(_inr(k["bound"])) and float(rows[0]["units"]) == SL.SECONDS["clip_h3max_768_3s"] == 3, rows      # the bound, in the seconds asked for
    assert sent[0]["start"] == (_png(), "image/png") and sent[0]["refs"] == ((_png(), "image/png"),) and not os.path.exists(str(tmp_path / "c0.mp4"))
    with pytest.raises(SL.Unsettled): SL.buy("pic_plain", "a road", "SHD4D", str(tmp_path / "p.png"))
    rows = _rows("SHD4D"); assert len(rows) == 1 and rows[0]["item"] == "image" and float(rows[0]["inr"]) == pytest.approx(_inr(SK.KINDS["pic_plain"]["bound"])) and rows[0]["basis"] == "unsettled", rows
    assert issubclass(SL.Unsettled, RuntimeError)
    # every picture and clip kind is booked under an item costguard.reconcile reads as a picture or a clip, whoever sells it
    for kind, k in SK.KINDS.items():
        if k["ext"] in ("png", "mp4"): assert CG.stage_of(SL.item(kind), k["provider"]) == "visuals", kind


def test_failed_books_nothing_and_raises(monkeypatch, tmp_path):
    sent = _paid_road(monkeypatch, _answer("failed", usd=0.0, why="Google refused the request (400)"))
    with pytest.raises(RuntimeError, match=r"Google refused the request \(400\)") as e: SL.buy("pic_google", "a road", "SHD4E", str(tmp_path / "f1.png"))
    assert not isinstance(e.value, SL.Unsettled) and len(sent) == 1 and _rows("SHD4E") == [] and not os.path.exists(str(tmp_path / "f1.png"))      # nothing billed: no row, no file
    monkeypatch.setattr(SK, "call", lambda *a, **k: {"state": "paid", "usd": 0.01, "data": None, "extra": None, "model": "m", "why": ""})      # an answer that says paid and holds no file is no picture
    with pytest.raises(SL.Unsettled): SL.buy("pic_google", "a road", "SHD4F", str(tmp_path / "f2.png"))
    rows = _rows("SHD4F"); assert len(rows) == 1 and rows[0]["basis"] == "unsettled" and float(rows[0]["inr"]) == pytest.approx(_inr(SK.KINDS["pic_google"]["bound"])), rows


def test_fake_mode_never_calls_out(monkeypatch, tmp_path):
    assert SL.FAKE is True                                                           # the tests' own mode (WI_FAKE=1)
    monkeypatch.setattr(SK, "call", lambda *a, **k: pytest.fail("offline nothing is asked of a seller"))
    monkeypatch.setattr(G, "fal_allowed", lambda: pytest.fail("offline no door is asked"))
    pic = SL.buy("pic_google", "a man on a road", "SHD4G", str(tmp_path / "f0.png"), seed="SHD4G|0")
    with Image.open(pic) as im: assert im.height > im.width and im.size == SL.FAKE_SIZE      # an upright stand-in
    clip = SL.buy("clip_h3turbo_768_3s", "the wind turns", "SHD4G", str(tmp_path / "c0.mp4"), start=pic)
    assert abs(REL.probe(clip)["sec"] - 3) < 0.2, REL.probe(clip)
    rows = _rows("SHD4G")
    assert [(r["item"], float(r["units"]), float(r["inr"])) for r in rows] == [("image", 1.0, 0.0), ("hero_clip", 3.0, 0.0)], rows      # what WOULD be paid is on record without a rupee
    with pytest.raises(ValueError, match="not a kind"): SL.buy("clip_other", "x", "SHD4G", str(tmp_path / "x.mp4"), start=pic)


def test_seconds_match_the_request_bodies():
    """The seconds a clip is booked with are the seconds its request body asks the seller for (samplekinds.BODY), kind for kind."""
    clips = sorted(k for k, v in SK.KINDS.items() if v["ext"] == "mp4")
    assert sorted(SL.SECONDS) == clips and len(clips) == 17, (sorted(SL.SECONDS), clips)
    pair = (_png(), "image/png")
    for kind in clips:
        body = SK.BODY[kind]("the wind turns", pair, (), None, 1, SK.KINDS[kind]["model"])
        asked = body["duration"] if "duration" in body else str(body["num_frames"] / body["fps"]) if "num_frames" in body else body["response_format"]["duration"]
        assert float(re.fullmatch(r"(\d+(?:\.\d+)?)s?", str(asked)).group(1)) == float(SL.SECONDS[kind]), (kind, asked, SL.SECONDS[kind])
        assert SL.item(kind) == "hero_clip" and SL.units(kind) == SL.SECONDS[kind]
    assert SL.item("pic_google") == SL.item("pic_plain") == "image" and SL.units("pic_plain") == 1

# ------------------------------------------------------------------ 24 Dec: what is paid and cannot be written to the disk was called "nothing billed" and bought again
@pytest.mark.parametrize("times", [1, 9], ids=["once", "always"])
def test_a_paid_file_that_cannot_be_written_is_never_bought_again(monkeypatch, tmp_path, times):
    import builtins
    sent = _paid_road(monkeypatch, _answer("paid", usd=0.0412, data=_png())); out = str(tmp_path / "f0.png"); left = [times]
    def op(path, *a, **k):
        if str(path) == out and left[0]: left[0] -= 1; raise OSError("no space left")
        return builtins.open(path, *a, **k)
    monkeypatch.setattr(SL, "open", op, raising=False)
    if times == 1: assert SL.buy("pic_google", "a road", "SHW", out) == out and builtins.open(out, "rb").read() == _png()
    else:
        with pytest.raises(SL.Unsettled, match="paid"): SL.buy("pic_google", "a road", "SHW", out)      # storypics takes Unsettled as "never ask this one again"
    assert len(sent) == 1 and len(_rows("SHW")) == 1
