"""K26 sellers: no paid order without its money gate, nothing bought twice, a refused painting said otherwise, a paid answer in a new format read."""
from whatifs import paintbuy as PB, sellers as SL


def _sheet(**more):
    return dict({"id": "s1", "kind": "back", "ground": "none", "layout": "grid", "text": "A man with a gun strikes the dead king; blood on the weapon. They kill time.",
                 "fields": [{"name": f"f{i}", "text": "a gun"} for i in range(4)]}, **more)


def _declines(bought):
    def buy(kind, text, ep, path, refs=()):
        bought.append((text, list(refs)))
        raise SL.Declined("declined")
    return buy


# 1 -------------------------------------------------------------- the second order has its gate
def test_the_reworded_second_order_asks_the_gate(tmp_path):
    bought, gates = [], []
    got = PB.sheet_ready("SCK1", _sheet(), str(tmp_path), buy=_declines(bought), pays=lambda n: gates.append(n) or True, skip_pays=True)
    assert got["ready"] is False and len(bought) == 2 and len(gates) == 1      # the first was asked by the caller, the second here


def test_a_shut_gate_stops_the_reworded_second_order(tmp_path):
    bought = []
    PB.sheet_ready("SCK1", _sheet(), str(tmp_path), buy=_declines(bought), pays=lambda n: False, skip_pays=True)
    assert len(bought) == 1


def test_the_reworded_second_order_is_deferred_where_the_caller_orders(tmp_path):
    bought, later = [], []
    got = PB.sheet_ready("SCK1", _sheet(), str(tmp_path), buy=_declines(bought), skip_pays=True, defer_retry=later)
    assert got is None and len(bought) == 1 and len(later) == 1 and later[0][2] == 1
    assert later[0][1]["text"] != _sheet()["text"] and later[0][0]["text"] == _sheet()["text"]


# 2 -------------------------------------------------------------- the half-price road says it otherwise too
from tests.test_picture_later_28dec import env, NOW, AHEAD_PAPER, _setup_paintfilm, _place_sheet, _good_place_sheet_png, _pic_rows      # noqa: E402,F401
import base64                                                                                                                             # noqa: E402
import pytest                                                                                                                             # noqa: E402
from whatifs import paintfilm as PF                                                                                                       # noqa: E402

REFUSAL = {"code": 3, "message": "The request was refused: SAFETY"}


def _words(env_, k):
    return env_.posts[k][1]["batch"]["input_config"]["requests"]["requests"][0]["request"]["contents"][0]["parts"][-1]["text"]


def _film(monkeypatch, setting, gates):
    return _setup_paintfilm(monkeypatch, setting, [dict(_place_sheet("p0"), text="a gun on the table")], pays_fn=lambda p_, label, inr, bucket: gates.append(inr))


def test_a_declined_batch_painting_is_ordered_once_in_other_words(env, tmp_path, setting, monkeypatch):
    gates = []
    p, script, v = _film(monkeypatch, setting, gates)
    with pytest.raises(SL.PictureLater): PF.prepare(p, script, v, str(tmp_path))
    env.item_error = REFUSAL; env.finish()
    with pytest.raises(SL.PictureLater): PF.prepare(p, script, v, str(tmp_path))
    assert env.direct == [] and len(env.posts) == 2 and len(gates) == 2
    assert "refused" not in _words(env, 0) and "refused" in _words(env, 1)
    env.item_error = None; env.finish(png=_good_place_sheet_png())
    PF.prepare(p, script, v, str(tmp_path))
    assert len(env.posts) == 2 and env.direct == [] and script["painted"]["sheets"][0]["ready"]


def test_a_twice_declined_painting_is_ordered_no_more(env, tmp_path, setting, monkeypatch):
    gates = []
    p, script, v = _film(monkeypatch, setting, gates)
    env.item_error = REFUSAL
    for _visit in range(5):
        env.finish()
        try: PF.prepare(p, script, v, str(tmp_path))
        except SL.PictureLater: continue
        except Exception: pass      # the film gives the painted way up
        break
    assert len(env.posts) == 2 and env.direct == []


def test_a_direct_refusal_on_the_half_price_road_is_ordered_in_other_words(env, tmp_path, setting, monkeypatch):
    gates, bought = [], []
    p, script, v = _film(monkeypatch, setting, gates)
    env.refuse_code = 400      # the batch order is refused, so the direct road is taken at once
    def direct(kind, text, ep, path, **kw):
        bought.append(text)
        if len(bought) == 1: raise SL.Declined("declined")
        open(path, "wb").write(_good_place_sheet_png())
        return path
    monkeypatch.setattr(SL, "buy", direct)
    PF.prepare(p, script, v, str(tmp_path))
    assert len(bought) == 2 and "refused" not in bought[0] and "refused" in bought[1] and len(gates) == 2


# 3 -------------------------------------------------------------- other words, and no picture that can be the reason
import re                                                                                                                                  # noqa: E402

CAST_LINE = "The first attached picture shows people of this film: top left Mia. Exactly this head.\n"


def test_the_second_order_has_gentle_words_and_no_pictures(tmp_path):
    pic = tmp_path / "who.png"; pic.write_bytes(_good_place_sheet_png())
    bought, sheet = [], _sheet(refs=[("", str(pic))])
    sheet["text"] = CAST_LINE + sheet["text"]
    before = dict(sheet, fields=[dict(f) for f in sheet["fields"]])
    PB.sheet_ready("SCK3", sheet, str(tmp_path), buy=_declines(bought), pays=lambda n: True)
    (first, refs0), (second, refs1) = bought
    assert refs0 and refs1 == []
    assert not re.search(r"\b(guns?|blood|weapons?|dead|kill\w*|strikes?)\b|attached picture|reference picture", second, re.I), second
    assert len(second) < len(first) and len(second) - len(PB.reworded(before)["text"]) < 80
    assert sheet == before


def test_a_field_left_out_of_the_second_painting_is_left_out_of_the_callers_sheet(monkeypatch, tmp_path):
    sheet, calls = _sheet(kind="place"), []
    def buy_sheet(fid, sh, folder, **k):
        calls.append(sh)
        if len(calls) == 1: PB.REFUSED.add(f"{fid}|{sh['id']}"); return None
        return str(tmp_path / "x.png")
    def cut(path, sh, out, **k):
        fields = [{"name": f"f{i}", "ok": i != 3, "file": str(tmp_path / f"f{i}.png")} for i in range(4)]
        return {"faults": ["f3 cannot be cut"], "fields": fields, "ground_line": None, "pic": path}
    monkeypatch.setattr(PB, "buy_sheet", buy_sheet); monkeypatch.setattr(PB, "cut", cut)
    got = PB.sheet_ready("SCK3", sheet, str(tmp_path), buy=lambda *a, **k: None)
    assert got["ready"] and [f["name"] for f in sheet["fields"]] == ["f0", "f1", "f2"]


# 4 -------------------------------------------------------------- a paid answer in a new format is read, not bought again
from whatifs import samplekinds as SK, comicwrite as CW, models as M                                                                       # noqa: E402

B64 = lambda b: base64.b64encode(b).decode("ascii")
MP4, WAV = b"\0\0\0\x18ftypisom" + b"0" * 32, b"RIFF\x24\0\0\0WAVEfmt " + b"0" * 32


class _R:
    def __init__(self, js=None, content=b""): self.status_code, self._js, self.content = 200, js, content
    def json(self): return self._js


class _Fal:
    def __init__(self, reply, files): self.reply, self.files, self.fetched = reply, files, []
    def post(self, url, **k): return _R({"status_url": SK.FAL + "q/status", "response_url": SK.FAL + "q"})
    def get(self, url, **k):
        if url == SK.FAL + "q/status": return _R({"status": "COMPLETED"})
        if url == SK.FAL + "q": return _R(self.reply)
        self.fetched.append(url); return _R(content=self.files.get(url, b""))


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setenv("FAL_KEY", "fake"); monkeypatch.setenv("GEMINI_KEY", "fake"); monkeypatch.setattr(SK, "_sleep", lambda s: None)


def test_a_fal_file_in_a_new_place_is_read(keys):
    png = _good_place_sheet_png()
    for reply in ({"output": {"pictures": ["https://files.example/a.png"]}}, {"images": {"url": "https://files.example/a.png"}}, {"image": {"data": B64(png)}}):
        got = SK.call("pic_plain", "a wall", http=_Fal(reply, {"https://files.example/a.png": png}))
        assert got["state"] == "paid" and got["data"] == png, (reply.keys(), got["why"])
    clip = SK.call("clip_h3turbo_768_3s", "it walks", start=(png, "image/png"), http=_Fal({"videos": [{"url": "https://files.example/a.mp4"}]}, {"https://files.example/a.mp4": MP4}))
    said = SK.call("voice_el_turbo", "a word", voice="Anna", http=_Fal({"result": {"audio_file": {"url": "https://files.example/a.wav"}}}, {"https://files.example/a.wav": WAV}))
    assert clip["data"] == MP4 and said["data"] == WAV


def test_an_empty_answer_stays_empty_and_no_address_is_trusted_blindly(keys):
    png = _good_place_sheet_png()
    web = _Fal({"seed": 1, "page": "https://files.example/error", "plain": "http://files.example/a.png", "input": {"image_url": "https://files.example/a.png"}},
               {"https://files.example/error": b"<html>no</html>", "https://files.example/a.png": png, "http://files.example/a.png": png})
    got = SK.call("pic_plain", "a wall", http=web)
    assert got["state"] == "unsettled" and "holds no file" in got["why"] and web.fetched == ["https://files.example/error"]


def test_a_google_picture_in_a_new_place_is_read_and_our_own_is_not_taken_for_it(keys):
    ours, theirs = _good_place_sheet_png(), _good_place_sheet_png((128, 128))
    class G:
        def __init__(self, reply): self.reply = reply
        def post(self, url, **k): return _R(self.reply)
    echo = {"steps": [{"type": "user_input", "content": [{"kind": "x", "data": B64(theirs)}]}], "echo": {"data": B64(ours)}}
    assert SK.call("pic_google_wide", "a wall", refs=[(ours, "image/png")], http=G(echo))["state"] == "unsettled"
    new = {"outputs": [{"inline_data": {"mime_type": "image/png", "data": B64(theirs)}}]}
    assert SK.call("pic_google_wide", "a wall", refs=[(ours, "image/png")], http=G(new))["data"] == theirs


def test_a_batch_picture_in_a_new_place_is_not_bought_again(env, tmp_path):
    dest, slot = str(tmp_path / "a.png"), f"{AHEAD_PAPER['id']}|skin|a|0"
    order = dict(name="a.png", slot=slot, pays=lambda _: True, p=AHEAD_PAPER, now=NOW)
    with pytest.raises(M.BatchLater): SL.picture_later("pic_google_wide", "a wall", AHEAD_PAPER["id"], dest, **order)
    env.finish()
    real = env.get
    def moved(url, **k):
        r = real(url, **k); j = r.json()
        j["response"] = {"results": [{"outputs": [{"data": j["response"]["inlinedResponses"]["inlinedResponses"][0]["response"]["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]}]}]}
        return r
    import requests
    requests.get = moved      # the env fixture's monkeypatch puts the real one back
    assert SL.picture_later("pic_google_wide", "a wall", AHEAD_PAPER["id"], dest, **order) == dest and env.direct == [] and len(env.posts) == 1


@pytest.mark.parametrize("reply", ['{"response": {"title": "a"}}', '[{"title": "a"}]', '{"data": [{"title": "a"}]}'])
def test_a_wrapped_text_answer_is_read_at_once(reply):
    asked = []
    class Purse:
        ep, film = "SCK4", None
        def call(self, fn, step, system, prompt, role): asked.append(1); return reply
    def read(d):
        if isinstance(d, list): d = d[0]
        return d["title"]
    assert CW.ask_read(Purse(), None, "weak", "s", "p", read) == "a" and len(asked) == 1
