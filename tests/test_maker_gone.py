"""JOB 77 part 4 (board row C10, the free half): a maker that is gone. Tests only, no code is changed: a fault found is named with its file:line in a test that passes while it stands. The sellers are stand-ins
behind the real door of sellers.buy (samplekinds.call answers as a seller would); no key, no network, no money."""
import contextlib, copy, io, json, os, threading
import pytest
from PIL import Image
from whatifs import core, drift as DR, governor as G, outbook as OB, samplekinds as SK, sellers as SL, storypics as SP, storyshort as ST
from whatifs.storyshort import cast, first_list      # as they ship: tests/conftest.py gives the older tests older stories, too long for one bought film's own stop
from tests.test_story_pics import eye      # noqa: F401 - fixture



@pytest.fixture
def pics(monkeypatch):
    """No test sees what another one's film of the same name had bought; frames and code moves are real (the clips are real small files)."""
    monkeypatch.setattr(SP, "_FILM", {}); return None
NEW = "picture-maker-next"          # the model Google's list names beside the one that is gone (a stand-in name)
FIRST, SECOND = SP.StandIn.CLIPS


@pytest.fixture(autouse=True)
def as_shipped(monkeypatch): monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list)


def first(i=0): return copy.deepcopy(ST.first_list()[i])
_CLIP = {}
def _mp4():
    """One small real clip (ffmpeg's own test colour, 2 s, upright): a film that reads its frames reads them from it."""
    if "b" not in _CLIP:
        import subprocess, tempfile
        p = os.path.join(tempfile.mkdtemp(), "c.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=72x128:rate=24:duration=2", "-pix_fmt", "yuv420p", p], check=True, timeout=60)
        _CLIP["b"] = open(p, "rb").read()
    return _CLIP["b"]

def _png(n=0):
    b = io.BytesIO(); Image.new("RGB", (48, 85), (40 + n % 200, 90, 160)).save(b, "PNG"); return b.getvalue()


class Seller:
    """samplekinds.call as the sellers answer it. gone: the kinds whose model answers 404 (nothing billed); `after`: a kind that answers so many times, then is gone."""
    def __init__(self, gone=(), after=None):
        self.gone, self.after, self.calls, self.lock = set(gone), dict(after or {}), [], threading.Lock()
    def __call__(self, kind, text, start=None, refs=(), voice=None, http=None, seed=None, stability=None):
        k = SK.KINDS[kind]; mid = SK.NEXT.get(k["model"], k["model"])
        with self.lock:
            self.calls.append((kind, mid)); n = sum(1 for c in self.calls if c[0] == kind)
            dead = (kind in self.gone and mid == k["model"]) or (kind in self.after and n > self.after[kind])
        if dead: return SK._out(kind, "failed", "the seller answered (404)", model=mid)
        return SK._out(kind, "paid", "", None if mid in SK.NEXT.values() else k["bound"], _png(n) if k["ext"] == "png" else _mp4(), model=mid)
    def paid(self, ext): return [c for c in self.calls if SK.KINDS[c[0]]["ext"] == ext]


@pytest.fixture
def sellers(monkeypatch):
    """sellers.buy as it runs for real (FAKE off inside it), its door open, its money held by a stand-in, Google's list of picture models a stand-in."""
    def make(**k):
        s = Seller(**k)
        monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SL, "door", lambda kind: (True, "")); monkeypatch.setattr(SK, "call", s)
        monkeypatch.setattr(G, "holding_usd", lambda *a, **kw: contextlib.nullcontext()); monkeypatch.setattr(OB, "Numbered", lambda: None)
        monkeypatch.setattr(OB, "landed", lambda data: None); monkeypatch.setattr(OB, "mine", lambda: None)
        monkeypatch.setattr(SK, "_google_list", lambda http: [{"name": "x"}]); monkeypatch.setattr(DR, "gemini_roles", lambda lst: {"ranked": {"gem_image": [SK.KINDS["pic_google"]["model"], NEW]}})
        monkeypatch.setattr(SK, "NEXT", {}); return s
    return make


def _cards(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]
def _rows(item, model=None, ep=None):
    core.flush_costs(); return [r for r in core.store().rows("Cost_Log") if r.get("item") == item and (model is None or r.get("model") == model) and (ep is None or r.get("episode_id") == ep)]
def _model(kind): return SK.KINDS[kind]["model"]


# ------------------------------------------------------------------ the picture maker
def test_a_picture_maker_that_is_gone_is_followed_by_the_newest_on_googles_list_and_he_is_told_once(sellers, tmp_path):
    s = sellers(gone={"pic_google"}); old = SK.KINDS["pic_google"]["model"]
    p = SL.buy("pic_google", "a cat on a roof", "SHGONE1", str(tmp_path / "a.png")); assert os.path.getsize(p) > 0
    assert s.calls == [("pic_google", old), ("pic_google", NEW)] and SK.NEXT == {old: NEW}                 # asked once more, of the maker that is there (sellers.buy :78, _next_picture :113)
    card, = _cards("model_switch"); assert old in card["text"] and NEW in card["text"]                  # _new_maker :122
    SL.buy("pic_google", "a dog", "SHGONE1", str(tmp_path / "b.png")); assert s.calls[-1] == ("pic_google", NEW) and len(_cards("model_switch")) == 1      # straight to the new one, told once
    usd = [float(r["inr"]) / core.S("USD_INR", float) for r in _rows(SL.item("pic_google"))]
    assert len(usd) == 2 and all(abs(u - SL.usd("pic_google")) < 0.01 for u in usd)                      # its price is not known: booked at the kind's bound, what the film's stop counts (sellers.usd :33)


def test_no_picture_maker_on_the_list_is_nothing_billed_and_no_card(sellers, tmp_path, monkeypatch):
    s = sellers(gone={"pic_google"}); monkeypatch.setattr(DR, "gemini_roles", lambda lst: {"ranked": {"gem_image": [SK.KINDS["pic_google"]["model"]]}})
    with pytest.raises(RuntimeError, match="nothing billed"): SL.buy("pic_google", "a cat", "SHGONE2", str(tmp_path / "a.png"))
    assert len(s.calls) == 1 and _cards("model_switch") == [] and _rows(SL.item("pic_google")) == []


def _bought_film(pics, monkeypatch, st, wd, ep):
    """make() with the bought makers alone (storypics.StandIn): no free machine, so its plan counts every picture and clip as bought (storyrun.lines)."""
    from whatifs import freemotion as FM
    monkeypatch.setattr(SP, "makers", lambda e, w: [SP.StandIn(e, w)]); monkeypatch.setattr(FM, "on", lambda: False); os.makedirs(wd, exist_ok=True)
    return SP.make(st, [2.0] * len(ST.shots(st)), ep, wd)


def test_the_whole_film_is_drawn_by_the_spare_picture_maker_inside_its_own_stop(pics, eye, sellers, tmp_path, monkeypatch):
    s = sellers(gone={"pic_google"}); st = first(); r = _bought_film(pics, monkeypatch, st, str(tmp_path / "wd"), "SHGONE3")
    assert len(r["pictures"]) == len(ST.shots(st)) and all(os.path.isfile(p) for p in r["pictures"] + r["clips"])
    assert {m for k, m in s.paid("png") if k == "pic_google"} == {SK.KINDS["pic_google"]["model"], NEW} and len(_cards("model_switch")) == 1
    c = SP._count("SHGONE3"); assert c["spent"] <= c["most"] + 0.01                                       # the film's own stop held


# ------------------------------------------------------------------ the clip makers
def test_the_first_clip_maker_gone_the_second_brings_every_clip_and_the_film_is_made(pics, eye, sellers, tmp_path, monkeypatch):
    s = sellers(gone={FIRST}); st = first(); r = _bought_film(pics, monkeypatch, st, str(tmp_path / "wd"), "SHGONE4")
    assert len(r["clips"]) == len(ST.shots(st)) and all(os.path.isfile(p) for p in r["clips"])
    made = [k for k, _m in s.calls if k in SP.StandIn.CLIPS]; paid = [k for k in made if k == SECOND]
    assert paid and SP._count("SHGONE4")["by"] == SECOND                                                   # one clip maker a film: the second
    assert _rows(SL.item(FIRST), _model(FIRST)) == [] and len(_rows(SL.item(SECOND), _model(SECOND))) == len(paid)      # the gone one billed nothing
    c = SP._count("SHGONE4"); assert c["spent"] <= c["most"] + 0.01


def test_a_first_clip_maker_that_dies_in_the_middle_never_leaves_two_makers_in_one_film(pics, eye, sellers, tmp_path, monkeypatch):
    s = sellers(after={FIRST: 2}); st = first(); wd = str(tmp_path / "wd")
    try: _bought_film(pics, monkeypatch, st, wd, "SHGONE5")
    except SP.Held: pass
    assert _rows(SL.item(SECOND), _model(SECOND)) == [] and _rows(SL.item(FIRST), _model(FIRST))      # the second never filled in beside the first
    with open(os.path.join(wd, SP.PAID + ".json")) as f: assert {SP._count("SHGONE5")["by"] or FIRST} == {json.load(f)["by"] or FIRST}


def test_a_first_clip_maker_that_dies_in_the_middle_holds_its_fresh_film(pics, eye, sellers, tmp_path, monkeypatch):
    """A FAULT FOUND, NOT MENDED, written as a strict xfail is (the proof's serial runner takes no xfail mark: tests/test_v12_floor.py): it passes while the fault stands and turns red the day it
    is mended. whatifs/storypics.py:1221 runs over() (every clip anew by the second maker) only when the clips came from an EARLIER try (`shot` and `whose`): a first clip maker that dies in the
    middle of a fresh film leaves it Held at whatifs/storypics.py:1224 ("its clips did not all come"), so the film is not made in that run, and the clips the first maker brought are paid for nothing."""
    s = sellers(after={FIRST: 2}); st = first()
    with pytest.raises(SP.Held, match="its clips did not all come"): _bought_film(pics, monkeypatch, st, str(tmp_path / "wd"), "SHGONE6")
    assert SP._count("SHGONE6")["by"] == FIRST and not SP._count("SHGONE6")["anew"] and _rows(SL.item(FIRST), _model(FIRST), "SHGONE6")      # mended = the second makes them all at once


def test_the_next_try_after_a_maker_died_in_the_middle_is_made_whole_by_the_second_alone(pics, eye, sellers, tmp_path, monkeypatch):
    s = sellers(after={FIRST: 2}); st = first(); wd = str(tmp_path / "wd")
    with pytest.raises(SP.Held): _bought_film(pics, monkeypatch, st, wd, "SHGONE7")
    SP.save(st, "SHGONE7", wd); new = tmp_path / "wd2"; new.mkdir(); SP.back(st, str(new)); was = len(s.calls)
    r = _bought_film(pics, monkeypatch, st, str(new), "SHGONE8")
    assert len(r["clips"]) == len(ST.shots(st)) and was < len(s.calls)
    assert SP._count("SHGONE8")["by"] == SECOND and SP._count("SHGONE8")["anew"] and _rows(SL.item(FIRST), _model(FIRST), "SHGONE8") == []      # every clip once more by the second: never two makers in the film
    assert len(_rows(SL.item(SECOND), _model(SECOND), "SHGONE8")) >= len(ST.filmed(st))
    c = SP._count("SHGONE8"); assert c["spent"] <= c["most"] + 0.01
