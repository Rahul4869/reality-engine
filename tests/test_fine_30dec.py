"""30 Dec 2026: the same orders painted by both painters lay side by side; the finer painter's figures had more force, colour and face. It paints the thumbnails and the beings out of what a film's own
stop has left over; everything else, every refusal and every empty balance stays Google's road. The whole walk under the stop: tests/test_realwalk_28dec.py."""
import os
import pytest
from PIL import Image
from whatifs import comicfilm as CF, core, governor as G, loudcover as LC, paintbuy as PB, samplekinds as SK, sellers as SL


@pytest.fixture
def film(monkeypatch, tmp_path, setting):
    ref = str(tmp_path / "ref.png"); Image.new("RGB", (3000, 1500), (200, 60, 40)).save(ref)
    p = {"id": "SCFINE", "seconds": 500.0, "sheets_left": 13}; asked = []
    setting("PAINT_FINE_ON", "TRUE"); monkeypatch.setenv("FAL_KEY", "k")
    monkeypatch.setattr(G, "_balance", lambda pr: 20.0); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(SL, "door", lambda k: (True, ""))
    monkeypatch.setattr(CF, "_keep", lambda *a, **k: None); monkeypatch.setattr(PB, "_fine_fits", lambda *a: True)

    def buy(kind, text, ep, path, refs=(), **k):
        asked.append((kind, [Image.open(r).size for r in refs])); Image.new("RGB", (1920, 1072)).save(path); return path
    monkeypatch.setattr(SL, "buy", buy)
    return type("F", (), dict(p=p, ref=ref, asked=asked, path=str(tmp_path / "got.png"), wd=str(tmp_path), mp=monkeypatch, setting=staticmethod(setting)))


def ask(f, slot="SCFINE|loud|loudcover1", **k): return PB.fine(f.p, slot, "loudcover1", "a boy lifts a ship", f.path, [f.ref], **k)


def test_the_small_reference_lies_in_the_films_folder_never_beside_our_own_pictures(film, tmp_path):
    away = tmp_path / "ours"; away.mkdir(); own = str(away / "people.jpg"); Image.new("RGB", (3000, 1500)).save(own); film.ref = own
    assert ask(film) == film.path and os.listdir(away) == ["people.jpg"] and "people.small.jpg" in os.listdir(tmp_path)


def test_it_paints_once_a_slot_with_small_references(film):
    assert ask(film) == film.path and film.asked == [(PB.FINE_KIND, [(1024, 512)])] and film.p["fine_bought"] == film.p["fine_asked"] == ["SCFINE|loud|loudcover1"]
    assert ask(film) is None and len(film.asked) == 1      # a job killed in the buy, or a second visit: never asked twice


@pytest.mark.parametrize("what", ["off", "no key", "balance low", "balance untold", "door shut", "month shut", "no room", "no picture to start from"])
def test_every_no_is_googles_road_and_costs_nothing(film, what):
    m = film.mp
    if what == "off": film.setting("PAINT_FINE_ON", "FALSE")
    if what == "no key": m.delenv("FAL_KEY")
    if what == "balance low": m.setattr(G, "_balance", lambda pr: PB.FINE_LEAVES_USD)      # what is left belongs to the voices
    if what == "balance untold": m.setattr(G, "_balance", lambda pr: None)
    if what == "door shut": m.setattr(SL, "door", lambda k: (False, "no"))
    if what == "month shut": m.setattr(G, "extras_allowed", lambda *a, **k: (False, "no"))
    if what == "no room": m.setattr(PB, "_fine_fits", lambda *a: False)
    if what == "no picture to start from": film.ref = ""
    assert ask(film) is None and film.asked == [] and not film.p.get("fine_asked")


def test_a_refusal_goes_to_google_and_a_lost_paid_answer_ends_it_for_this_film(film):
    def no(*a, **k): raise RuntimeError("refused")
    film.mp.setattr(SL, "buy", no); film.mp.setattr(SL, "booked_inr", lambda: None)
    assert ask(film) is None and not film.p.get("fine_off")
    film.mp.setattr(SL, "booked_inr", lambda: 7.0)
    assert ask(film, "SCFINE|loud|loudcover2") is None and film.p["fine_off"] is True
    assert not PB.fine_room(film.p, "SCFINE|loud|loudcover3", True)


def test_a_sheet_needs_to_know_what_is_still_to_buy(film, monkeypatch):
    monkeypatch.undo(); film.p.pop("sheets_left")
    assert PB._fine_fits(film.p, 7.0, False) is False


def test_only_beings_go_to_the_finer_painter_and_an_order_already_out_stays_out(film, monkeypatch):
    got = []; monkeypatch.setattr(PB, "fine", lambda p, slot, part, text, path, refs=(), cover=False: got.append((part, cover)) or Image.new("RGB", (8, 8)).save(path) or path)
    monkeypatch.setattr(PB, "_paper", lambda fid: film.p); film.setting("PICTURE_HALF_PRICE_ON", "TRUE")
    from whatifs import skins as SKN
    monkeypatch.setattr(SKN, "_fetch", lambda *a: False); monkeypatch.setattr(SKN, "_keep", lambda *a: None)
    monkeypatch.setattr(SL, "picture_later", lambda *a, **k: (_ for _ in ()).throw(SL.PictureLater("out"))); monkeypatch.setattr(SL, "pic_later_active", lambda *a, **k: True)
    known = []; monkeypatch.setattr(SL, "pic_known", lambda slot: slot in known)
    sheet = lambda i, kind, **k: dict({"id": i, "kind": kind, "of": i, "text": "an order"}, **k)
    for s in (sheet("ned", "figure"), sheet("nedf", "faces"), sheet("big", "place", moment=True)): assert PB.buy_sheet(film.p, s, wd=film.wd, skip_pays=True, paper=film.p)
    assert [g[0] for g in got] == ["paint-ned", "paint-nedf", "paint-big"]
    for s in (sheet("sea", "place"), sheet("hook", "things")):
        with pytest.raises(SL.PictureLater): PB.buy_sheet(film.p, s, wd=film.wd, skip_pays=True, paper=film.p)
    known.append("SCFINE|sheet|hal|0")
    with pytest.raises(SL.PictureLater): PB.buy_sheet(film.p, sheet("hal", "figure"), wd=film.wd, skip_pays=True, paper=film.p)
    assert len(got) == 3


def test_the_loud_cover_is_kept_and_measured_like_any_other(film, monkeypatch):
    from whatifs import setfilm as SF
    kept = []; monkeypatch.setattr(SF, "_store", lambda p, part, wd, names, note: kept.append(part)); monkeypatch.setattr(CF, "_back_in", lambda p: None)
    monkeypatch.setattr(SL, "pic_later_active", lambda *a, **k: True); monkeypatch.setattr(SL, "pic_known", lambda slot: False)
    c, stop = LC._buy_one(film.p, {"title": "T"}, film.wd, film.ref, 1, {"moment": "m"}, "loudcover1", "loud1.jpg", skip_pays=True)
    assert not stop and c["path"].endswith("loud1.jpg") and set(kept) == {"loudcover1"} and film.p["loud_paid"] == ["loudcover1"] and film.asked[0][0] == PB.FINE_KIND and "loud_buying" not in film.p


def test_a_price_and_a_switch():
    assert core.DEFAULTS["PAINT_FINE_ON"][0] == "TRUE" and SK.KINDS[PB.FINE_KIND]["bound"] >= 0.0314 + 5000 / 4 * 5e-6 + 3 * 576 * 8e-6 + 400 * 1e-5
    assert "none was handed" in SK._refused(PB.FINE_KIND, "words", None, (), None)
