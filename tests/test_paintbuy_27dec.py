"""Painted sheets (27 Dec): one wide picture of four fields is bought once through the sellers door,
cut by halves, checked, keyed and measured; a bad sheet is ordered once more with its fault named,
then given up without ever stopping a film."""
import os, shutil
import pytest
from PIL import Image, ImageDraw
from whatifs import core, paintbuy as PB

GREEN, MAGENTA = (0, 255, 0), (255, 0, 255)
SKIN, COAT, PANTS = (240, 200, 160), (200, 40, 40), (40, 60, 160)


@pytest.fixture(autouse=True)
def clean_paint():
    from whatifs import publish as PUB
    d = PUB._fake_drive()
    for n in os.listdir(d):
        if n.startswith("paint"):
            os.remove(os.path.join(d, n))
    yield
    for n in os.listdir(d):
        if n.startswith("paint"):
            os.remove(os.path.join(d, n))


def _sheet(sid="hero", kind="figure", ground="green", text="One figure in four fields on a flat green ground, front three side back."):
    return {"id": sid, "kind": kind, "ground": ground,
            "fields": [{"name": n} for n in ("front", "three", "side", "back")], "text": text}


def _figure(d, x0, y0, coat=COAT, halo=None):
    """A square-headed figure wholly inside its 400x225 field (head over body, one piece)."""
    if halo:
        d.rectangle([x0 + 142, y0 + 22, x0 + 258, y0 + 138], fill=halo)
        d.rectangle([x0 + 122, y0 + 112, x0 + 278, y0 + 208], fill=halo)
    d.rectangle([x0 + 150, y0 + 30, x0 + 250, y0 + 130], fill=SKIN, outline=(60, 40, 30), width=3)
    d.rectangle([x0 + 130, y0 + 120, x0 + 270, y0 + 200], fill=coat, outline=(60, 40, 30), width=3)
    d.rectangle([x0 + 160, y0 + 195, x0 + 240, y0 + 205], fill=PANTS)


def _good(path, ground=GREEN, coat=COAT, halo=None):
    im = Image.new("RGB", (800, 450), ground); d = ImageDraw.Draw(im)
    for x0, y0 in ((0, 0), (400, 0), (0, 225), (400, 225)):
        _figure(d, x0, y0, coat, halo)
    im.save(path); return str(path)


def _crossing(path):
    _good(path)
    im = Image.open(path); d = ImageDraw.Draw(im)
    d.rectangle([330, 150, 470, 190], fill=(30, 30, 200))     # across the seam between the top fields
    im.save(path); return str(path)


def _broken(path):
    _good(path)
    im = Image.open(path); d = ImageDraw.Draw(im)
    d.rectangle([90, 240, 330, 440], fill=GREEN)              # erase the bottom-left figure...
    d.rectangle([110, 270, 190, 300], fill=COAT)              # ...and leave it in two far-apart pieces
    d.rectangle([230, 380, 310, 410], fill=COAT)
    im.save(path); return str(path)


def _place(path, black=False):
    im = Image.new("RGB", (800, 450), (10, 10, 10) if black else (120, 180, 255)); d = ImageDraw.Draw(im)
    cols = [(220, 120, 60), (90, 160, 90), (200, 190, 120), (150, 90, 200), (240, 220, 90), (70, 110, 180)]
    for fy in (0, 225):
        for fx in (0, 400):
            for i, c in enumerate(cols):
                x, y = fx + (i % 3) * 133, fy + (i // 3) * 112
                d.rectangle([x, y, x + 132, y + 111], fill=(5, 5, 5) if black else c)
    im.save(path); return str(path)


def _fake_buy(calls, srcs):
    def buy(kind, text, ep, path, refs=(), **kw):
        calls.append({"kind": kind, "text": text, "ep": ep, "path": path, "refs": list(refs or ())})
        shutil.copy(srcs[min(len(calls) - 1, len(srcs) - 1)], path)
        return path
    return buy


def _one_points():
    return {"eyes": {"left": {"upper": [0.44, 0.34], "lower": [0.44, 0.40]},
                     "right": {"upper": [0.56, 0.34], "lower": [0.56, 0.40]}},
            "mouth": {"x0": 0.44, "y0": 0.47, "x1": 0.56, "y1": 0.53},
            "chest": [0.5, 0.72],
            "hair": [[0.40, 0.16], [0.60, 0.16], [0.62, 0.28], [0.38, 0.28]]}


def _sheet_look(same=True, seen=None):
    def look(system, prompt, images, episode=None, **kw):
        if seen is not None: seen.append({"system": system, "prompt": prompt, "n": len(images), "episode": episode})
        if len(images) == 4:
            return {"fields": [_one_points() for _ in range(4)], "same": same}
        return _one_points()
    return look


# ------------------------------------------------------------------ the seller door
def test_the_wide_kind_is_the_films_own_and_its_price_is_the_pictures_price():
    from whatifs import comicfilm as CF, samplekinds as SK, sellers as SL
    assert PB.KIND == "pic_google_wide2k" and PB.FALLBACK_KIND == CF.SELLER == "pic_google_wide"   # 28 Dec: sheets buy the wide picture at 2K, the films' own wide kind at 1K is the way back
    assert SK.BODY[PB.KIND]("x", None, (), None, 1, CF.SELLER)["response_format"] == {"type": "image", "aspect_ratio": "16:9", "image_size": "2K"}
    assert PB.sheet_inr() == pytest.approx(SL.usd(PB.KIND) * core.S("USD_INR", float))
    assert PB.on() is False and core.DEFAULTS["PAINTED_ON"][0] == "TRUE"


def test_bought_once_by_film_and_sheet_and_kept_for_the_next_machine(tmp_path):
    calls = []; wd1, wd2 = str(tmp_path / "a"), str(tmp_path / "b")
    buy = _fake_buy(calls, [_good(str(tmp_path / "src.png"))])
    one = PB.buy_sheet("SCPB1", _sheet(), wd1, buy=buy, pays=lambda need: True)
    two = PB.buy_sheet("SCPB1", _sheet(), wd1, buy=buy, pays=lambda need: True)
    three = PB.buy_sheet("SCPB1", _sheet(), wd2, buy=buy, pays=lambda need: True)
    assert one == two and os.path.exists(one) and os.path.exists(three)
    assert len(calls) == 1 and calls[0]["kind"] == "pic_google_wide2k" and "refs" in calls[0]


def test_the_money_stop_is_asked_before_the_seller_and_a_no_buys_nothing(tmp_path, monkeypatch):
    from whatifs import sellers as SL
    calls = []
    monkeypatch.setattr(SL, "buy", lambda *a, **k: calls.append(a) or a[3])
    need = []
    got = PB.buy_sheet("SCPB2", _sheet(sid="stop"), str(tmp_path / "w"), pays=lambda n: need.append(n) or False)
    assert got is None and calls == [] and need == [pytest.approx(PB.sheet_inr())]


def test_the_default_road_is_sellers_buy_with_no_batch(tmp_path, monkeypatch):
    from whatifs import sellers as SL
    calls = []
    def buy(kind, text, ep, path, **kw):
        calls.append((kind, text, ep, path, kw)); shutil.copy(_good(str(tmp_path / "s.png")), path); return path
    monkeypatch.setattr(SL, "buy", buy)
    got = PB.buy_sheet("SCPB3", _sheet(sid="door"), str(tmp_path / "w"), pays=lambda need: True)
    assert got and calls[0][0] == "pic_google_wide2k" and not any("batch" in str(k) for k in calls[0][4])


# ------------------------------------------------------------------ cut and its checks
def _cut(tmp_path, src, sheet):
    return PB.cut(src, sheet, str(tmp_path / "out"), fid="SCPB9")


def test_four_good_fields_are_cut_keyed_and_the_ground_is_gone(tmp_path):
    rec = _cut(tmp_path, _good(str(tmp_path / "good.png")), _sheet())
    assert rec["ok"] and [f["name"] for f in rec["fields"]] == ["front", "three", "side", "back"]
    for f in rec["fields"]:
        assert f["ok"], f
        with Image.open(f["file"]) as im:
            assert im.mode == "RGBA" and im.size == (392, 217)      # RULES 8: cut 4 pixels inside its borders
            assert im.getpixel((2, 2))[3] == 0 and im.getpixel((200, 160))[3] == 255


def test_a_figure_crossing_its_field_fails_the_edge_check(tmp_path):
    rec = _cut(tmp_path, _crossing(str(tmp_path / "cross.png")), _sheet(sid="cross"))
    assert not rec["ok"] and any("cross" in x or "edge" in x or "pieces" in x for x in rec["faults"])      # 28 Dec: a loose bar over the seam goes to the nearer body and is no part of it


def test_a_green_coat_on_magenta_is_figure_not_ground(tmp_path):
    rec = _cut(tmp_path, _good(str(tmp_path / "coat.png"), ground=MAGENTA, coat=(0, 170, 0)), _sheet(sid="coat", ground="magenta"))
    assert rec["ok"], rec["faults"]
    with Image.open(rec["fields"][0]["file"]) as im:
        assert im.getpixel((2, 2))[3] == 0 and im.convert("RGBA").getpixel((200, 160))[3] == 255


def test_a_figure_broken_in_two_fails_the_one_body_check(tmp_path):
    rec = _cut(tmp_path, _broken(str(tmp_path / "broken.png")), _sheet(sid="broken"))
    assert not rec["ok"] and any("one body" in x or "pieces" in x for x in rec["faults"])


def test_a_place_needs_no_flat_ground_and_must_not_be_nearly_black(tmp_path):
    good = _cut(tmp_path, _place(str(tmp_path / "place.png")), _sheet(sid="yard", kind="place", ground="none"))
    assert good["ok"], good["faults"]
    black = _cut(tmp_path, _place(str(tmp_path / "black.png"), black=True), _sheet(sid="dark", kind="place", ground="none"))
    assert not black["ok"] and any("black" in x for x in black["faults"])
    flat = str(tmp_path / "flat.png"); Image.new("RGB", (800, 450), (120, 180, 255)).save(flat)
    rec = _cut(tmp_path, flat, _sheet(sid="flat", kind="place", ground="none"))
    assert not rec["ok"] and any("flat" in x for x in rec["faults"])


def test_the_ground_shine_is_taken_off_the_rim(tmp_path):
    rec = _cut(tmp_path, _good(str(tmp_path / "halo.png"), halo=(140, 255, 140)), _sheet(sid="halo"))
    assert rec["ok"], rec["faults"]
    with Image.open(rec["fields"][0]["file"]) as im:
        import numpy as np; px = [tuple(p) for p in np.array(im.convert("RGBA")).reshape(-1, 4) if p[3] > 128]
    green = [p for p in px if int(p[1]) > 150 and int(p[1]) > int(p[0]) + 80 and int(p[1]) > int(p[2]) + 80]
    assert len(px) and len(green) / len(px) < 0.02


def test_a_small_field_is_enlarged_to_film_width(tmp_path, monkeypatch):
    from whatifs import storylarge as LG
    done = []
    monkeypatch.setattr(LG, "on", lambda: True)
    def larger(pic, out):
        done.append(pic)
        with Image.open(pic) as im: im.resize((1920, 1920 * im.height // im.width)).save(out)
        return out
    monkeypatch.setattr(LG, "larger", larger)
    rec = _cut(tmp_path, _good(str(tmp_path / "small.png")), _sheet(sid="small"))
    assert rec["ok"] and len(done) == 4
    with Image.open(rec["fields"][0]["file"]) as im: assert im.width >= 1920


# ------------------------------------------------------------------ points
def test_points_outside_the_body_and_out_of_order_are_left_out(tmp_path):
    src = _good(str(tmp_path / "fig.png"))
    rec = _cut(tmp_path, src, _sheet(sid="pts"))
    field = rec["fields"][0]["file"]
    def look(system, prompt, images, episode=None, **kw):
        return {"eyes": {"left": {"upper": [0.05, 0.05], "lower": [0.05, 0.10]},
                         "right": {"upper": [0.56, 0.34], "lower": [0.56, 0.40]}},
                "mouth": {"x0": 0.44, "y0": 0.47, "x1": 0.56, "y1": 0.53},
                "chest": [0.5, 0.50],
                "hair": [[0.40, 0.85], [0.60, 0.85], [0.62, 0.92], [0.38, 0.92]]}
    got = PB.points(field, kind="figure", ground="green", look=look, episode="SCPB9")
    assert "left" not in got["eyes"] and got["eyes"]["right"]["upper"] == [0.56, 0.34]
    assert got["mouth"]["y0"] == 0.47 and "chest" not in got and "hair" not in got


def test_points_use_the_vision_door_the_looks_use(tmp_path, monkeypatch):
    from whatifs import models as M
    rec = _cut(tmp_path, _good(str(tmp_path / "fig.png")), _sheet(sid="door2"))
    seen = []
    def vision(system, prompt, images, episode=None, **kw):
        seen.append((system, prompt, images, episode)); return _one_points()
    monkeypatch.setattr(M, "ask_vision", vision)
    got = PB.points(rec["fields"][0]["file"], kind="figure", ground="green", episode="SCPB9")
    assert seen and seen[0][3] == "SCPB9" and got["chest"] == [0.5, 0.72] and got["hair"]


# ------------------------------------------------------------------ sheet_ready: retry once, then give up
def test_a_failed_sheet_is_ordered_once_more_with_the_fault_named(tmp_path):
    calls = []
    bad, good = _crossing(str(tmp_path / "bad.png")), _good(str(tmp_path / "good.png"))
    im = Image.open(bad); ImageDraw.Draw(im).rectangle([90, 240, 330, 440], fill=GREEN); im.save(bad)      # K96 2: one cut field alone is left out, not ordered again; here two are bad
    rec = PB.sheet_ready("SCPB4", _sheet(sid="retry"), str(tmp_path / "w"),
                         buy=_fake_buy(calls, [bad, good]), pays=lambda need: True, look=_sheet_look(True))
    assert rec["ready"], rec
    assert len(calls) == 2 and _sheet(sid="retry")["text"] in calls[1]["text"]
    assert any(w in calls[1]["text"] for w in ("edge", "cross", "pieces")) and calls[1]["text"] != calls[0]["text"]
    assert rec["same"] is True and rec["points"] and len(rec["used"]) == 4


def test_not_the_same_being_is_ordered_once_more_then_given_up(tmp_path):
    calls = []
    answers = iter([_sheet_look(False), _sheet_look(False)])
    rec = PB.sheet_ready("SCPB5", _sheet(sid="twins"), str(tmp_path / "w"),
                         buy=_fake_buy(calls, [_good(str(tmp_path / "g.png"))]), pays=lambda need: True,
                         look=lambda *a, **k: next(answers)(*a, **k))
    assert not rec["ready"] and rec["same"] is False and len(calls) == 2
    assert "same" in calls[1]["text"]


def test_a_seller_failure_gives_up_at_once_and_never_raises(tmp_path):
    calls = []
    def buy(*a, **k): calls.append(a); raise RuntimeError("the seller is away")
    rec = PB.sheet_ready("SCPB6", _sheet(sid="down"), str(tmp_path / "w"), buy=buy, pays=lambda need: True)
    assert not rec["ready"] and [c[0] for c in calls] == ["pic_google_wide2k", "pic_gpt_wide"] and "seller" in rec["fault"]   # K30 M1 (ruled): the other painter at 2K, never the 1K kind, then it gives up


def test_a_ready_sheets_files_travel_the_painted_road(tmp_path):
    from tools import art_in as AI
    from whatifs import skins as SK
    calls = []
    rec = PB.sheet_ready("SCPB7", _sheet(sid="road"), str(tmp_path / "w"),
                         buy=_fake_buy(calls, [_good(str(tmp_path / "g.png"))]), pays=lambda need: True, look=_sheet_look(True))
    assert rec["ready"], rec
    for name in rec["used"]:
        assert AI._why_name_size(name, 100) == ""
        with open(os.path.join(PUB_DIR(tmp_path), name), "rb") as f: assert AI._check(name, f.read()) == ""
    script = {"skins": {"used": list(rec["used"])}}
    missing = SK.lay(script, str(tmp_path / "stage"))
    assert missing == [] and all(os.path.exists(os.path.join(tmp_path, "stage", "painted", n)) for n in rec["used"])


def PUB_DIR(tmp_path):
    from whatifs import publish as PUB
    return PUB._fake_drive()


# ------------------------------------------------------------------ the price page
def test_painted_on_false_changes_no_price_page_and_true_replaces_pictures_and_skins(setting):
    from whatifs import costguard as CG
    from whatifs.core import S
    assert str(S("PAINTED_ON")) in ("FALSE", "false", "False")
    setting("PAINTED_ON", "FALSE")
    off = [(x["key"], x["n"], x["usual_inr"], x["most_inr"]) for x in CG.paid_steps("long")]
    off_month = [(x["key"], x["usual_inr"], x["most_inr"]) for x in CG.month_lines()]
    assert "pictures" in [k for k, *_ in off] and "skins" in [k for k, *_ in off]
    setting("PAINTED_ON", "TRUE")
    on = [(x["key"], x["n"], x["usual_inr"], x["most_inr"]) for x in CG.paid_steps("long")]
    keys = [k for k, *_ in on]
    assert "painted_sheets" in keys and "pictures" not in keys and "skins" not in keys
    sheets = next(x for x in on if x[0] == "painted_sheets")
    assert sheets[3] >= sheets[2] > 0
    assert [x for x in on if x[0] != "painted_sheets"] == [x for x in off if x[0] not in ("pictures", "skins")]
    setting("PAINTED_ON", "FALSE")
    assert [(x["key"], x["n"], x["usual_inr"], x["most_inr"]) for x in CG.paid_steps("long")] == off
    assert [(x["key"], x["usual_inr"], x["most_inr"]) for x in CG.month_lines()] == off_month
