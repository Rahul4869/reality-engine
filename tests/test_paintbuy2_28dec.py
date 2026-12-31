"""Painted sheets, second step (28 Dec): the wide picture at 2K with the 1K kind as the way back,
three layouts cut from sheets painted by PIL, the same being kept on every later sheet by one cut
field of the first as its reference picture, each figure's box and stand recorded with one ground
line for a move sheet, and the painted_sheets price line counted from PAINT_SHEETS_MAX."""
import os, shutil
import pytest
from PIL import Image, ImageDraw
from whatifs import core, paintbuy as PB


def _beings(call):
    """The being's own pictures of an order; our style picture leads every order (29 Dec 2026)."""
    refs = [str(r) for r in call["refs"] or []]
    style = [r for r in refs if os.path.dirname(r) == PB.STYLE_DIR]
    assert not style or refs[0] == style[0] and len(style) == 1
    return [r for r in refs if r not in style]

GREEN = (0, 255, 0)
SKIN, COAT = (240, 200, 160), (200, 40, 40)
SENTENCE = "exactly this character, same face, armour or clothes, colours and proportions"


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


def _sheet(sid="hero", kind="figure", layout="grid", names=("front", "three", "side", "back"),
           of=None, text="One figure in equal fields on a flat green ground."):
    s = {"id": sid, "kind": kind, "ground": "green", "layout": layout,
         "fields": [{"name": n} for n in names], "text": text}
    if of is not None:
        s["of"] = of
    return s


def _block(d, x0, y0, w, h, top=0.18, bot=0.86, wf=0.30, head=True, colour=COAT):
    """One upright block figure wholly inside its field: a head over a body, one piece."""
    cx, bw = x0 + w / 2, w * wf
    if head:
        d.rectangle([cx - bw * 0.35, y0 + h * (top - 0.06), cx + bw * 0.35, y0 + h * (top + 0.18)], fill=SKIN, outline=(60, 40, 30), width=3)
    d.rectangle([cx - bw / 2, y0 + h * top, cx + bw / 2, y0 + h * bot], fill=colour, outline=(60, 40, 30), width=3)


def _painted(path, cols, rows, size, params=None, cross=None):
    """A sheet picture (PIL): one block figure centred in every field of the layout."""
    w, h = size
    im = Image.new("RGB", size, GREEN)
    d = ImageDraw.Draw(im)
    fw, fh = w // cols, h // rows
    for i in range(cols * rows):
        p = (params[i] if params and i < len(params) else {}) or {}
        _block(d, (i % cols) * fw, (i // cols) * fh, fw, fh, head=p.get("head", True),
               top=p.get("top", 0.18), bot=p.get("bot", 0.86), wf=p.get("wf", 0.30))
    if cross == "row":
        d.rectangle([fw - 20, 100, fw + 20, 140], fill=(30, 30, 200))
    im.save(path)
    return str(path)


def _grid(path):
    return _painted(path, 2, 2, (800, 450))


def _row(path, size=(1600, 900), params=None, cross=None):
    return _painted(path, 4, 1, size, params=params, cross=cross)


def _six(path, size=(1200, 800), params=None):
    return _painted(path, 3, 2, size, params=params)


def _fake_buy(calls, sources):
    """sources: {sheet id: picture file} or one picture file for every sheet."""
    def buy(kind, text, ep, path, refs=(), **kw):
        calls.append({"kind": kind, "text": text, "ep": ep, "path": path, "refs": list(refs or ())})
        src = sources
        if isinstance(sources, dict):
            src = next(v for k, v in sources.items() if f"_{k}." in path or path.endswith(f"_{k}.png"))
        shutil.copy(src, path)
        return path
    return buy


def _one_points():
    return {"eyes": {"left": {"upper": [0.44, 0.34], "lower": [0.44, 0.40]},
                     "right": {"upper": [0.56, 0.34], "lower": [0.56, 0.40]}},
            "mouth": {"x0": 0.44, "y0": 0.47, "x1": 0.56, "y1": 0.53},
            "chest": [0.5, 0.72],
            "hair": [[0.40, 0.16], [0.60, 0.16], [0.62, 0.28], [0.38, 0.28]]}


def _look(same=True):
    def look(system, prompt, images, episode=None, **kw):
        return {"fields": [_one_points() for _ in images], "same": same}
    return look


def _cut(tmp_path, src, sheet):
    return PB.cut(src, sheet, str(tmp_path / "out"), fid="SC2X")


# ------------------------------------------------------------------ the bigger picture
def test_the_wide2k_kind_is_the_wide_kind_at_2k_with_its_own_bound():
    from whatifs import samplekinds as SK
    wide, big = SK.KINDS["pic_google_wide"], SK.KINDS["pic_google_wide2k"]
    assert {k: big[k] for k in ("provider", "model", "max_refs", "start", "voice", "ext")} == \
           {k: wide[k] for k in ("provider", "model", "max_refs", "start", "voice", "ext")}
    assert big["bound"] == pytest.approx(0.09) and big["bound"] > 0.0504 > wide["bound"] - 0.02
    m = wide["model"]
    fmt = lambda k: SK.BODY[k]("x", None, (), None, 1, m)["response_format"]
    assert fmt("pic_google_wide") == {"type": "image", "aspect_ratio": "16:9", "image_size": "1K"}
    assert fmt("pic_google_wide2k") == {"type": "image", "aspect_ratio": "16:9", "image_size": "2K"}
    # the settle rule: a 2K picture is 1,680 output tokens at the image rate (the 1K kind's 1,120)
    ans = {"usage": {"total_output_tokens": 2000, "total_input_tokens": 1000}}
    assert SK._usd("pic_google_wide2k", "x", ans) == pytest.approx(1680 * 30e-6 + 320 * 7.5e-6 + 1000 * 1.5e-6)
    assert core.DEFAULTS["PAINT_SHEET_KIND"][0] == "pic_google_wide2k"


def test_paintbuy_buys_the_2k_kind_at_its_price_and_sellers_draw_it_wide_offline(tmp_path):
    from whatifs import sellers as SL
    calls = []
    got = PB.buy_sheet("SC2A", _sheet(sid="big"), str(tmp_path / "w"),
                       buy=_fake_buy(calls, _grid(str(tmp_path / "g.png"))), pays=lambda need: True)
    assert got and calls[0]["kind"] == "pic_google_wide2k" and PB.KIND == "pic_google_wide2k"
    assert PB.sheet_inr() == pytest.approx(SL.usd("pic_google_wide2k") * core.S("USD_INR", float))
    away = str(tmp_path / "fake.png")
    assert SL.buy("pic_google_wide2k", "words", "SC2A", away) == away
    with Image.open(away) as im:
        assert im.size == (1280, 720)


def test_the_way_back_to_1k_when_the_seller_refuses_the_size(tmp_path, setting):
    """K30 M1 changed the way back: a seller that cannot gives way to the other painter at 2K, never to 1K. The 1K kind is bought only where the cell names it (below, unchanged)."""
    calls = []

    def refusing(kind, text, ep, path, refs=(), **kw):
        calls.append({"kind": kind, "text": text, "refs": list(refs or ())})
        if kind == "pic_google_wide2k":
            raise RuntimeError("the seller refused the request: the 2K size is refused - nothing billed")
        shutil.copy(_grid(str(tmp_path / "g.png")), path)
        return path

    got = PB.buy_sheet("SC2B", _sheet(sid="back"), str(tmp_path / "w"), buy=refusing, pays=lambda need: True)
    assert got and [c["kind"] for c in calls] == ["pic_google_wide2k", PB.FINE_KIND]      # K30 M1: the other painter at 2K, never 1K as a way back
    setting("PAINT_SHEET_KIND", "pic_google_wide")   # and the cell itself is the way back, taken directly
    calls.clear()
    got = PB.buy_sheet("SC2B", _sheet(sid="back1k"), str(tmp_path / "w"), buy=refusing, pays=lambda need: True)
    assert got and [c["kind"] for c in calls] == ["pic_google_wide"]


# ------------------------------------------------------------------ the three layouts
def test_row_layout_four_tall_fields_side_by_side(tmp_path):
    names = ("front", "three", "side", "back")
    rec = _cut(tmp_path, _row(str(tmp_path / "row.png")), _sheet(sid="row", layout="row", names=names))
    assert rec["ok"] and rec["layout"] == "row" and [f["name"] for f in rec["fields"]] == list(names)
    for f in rec["fields"]:
        assert f["ok"], f
        with Image.open(f["file"]) as im:
            assert im.size == (392, 892)                                  # RULES 8 (29 Dec): every field is cut 4 pixels inside its borders
        assert f["body"] and f["stand"] == pytest.approx(f["body"][3], abs=0.01)


def test_six_layout_three_by_two(tmp_path):
    names = ("stand", "walk1", "walk2", "walk3", "run1", "run2")
    rec = _cut(tmp_path, _six(str(tmp_path / "six.png")), _sheet(sid="six", layout="six", names=names))
    assert rec["ok"] and rec["layout"] == "six" and [f["name"] for f in rec["fields"]] == list(names)
    for f in rec["fields"]:
        assert f["ok"], f
        with Image.open(f["file"]) as im:
            assert im.size == (392, 392)                                  # RULES 8


def test_grid_layout_stays_two_by_two_and_a_wide_figure_in_a_row_is_cut_round_its_own_body(tmp_path):
    rec = _cut(tmp_path, _grid(str(tmp_path / "grid.png")), _sheet(sid="grid", layout="grid"))
    assert rec["ok"] and [f["name"] for f in rec["fields"]] == ["front", "three", "side", "back"]
    crossed = _cut(tmp_path, _row(str(tmp_path / "cross.png"), cross="row"),
                   _sheet(sid="cross", layout="row"))
    assert crossed["ok"], crossed["faults"]      # 28 Dec: a wide deed over its field's line is whole and its neighbour is not in it (test_paintdeeds_28dec); one that touches the picture's border still fails


def _fake_larger(calls):
    def larger(pic, out):
        calls.append(pic)
        with Image.open(pic) as im:
            im.resize((im.width * 4, im.height * 4)).save(out)
        return out
    return larger


def test_a_figure_field_is_enlarged_until_its_figure_is_1300_high_and_never_stretched(tmp_path, monkeypatch):
    from whatifs import storylarge as LG
    calls = []
    monkeypatch.setattr(LG, "on", lambda: True)
    monkeypatch.setattr(LG, "larger", _fake_larger(calls))
    src = _row(str(tmp_path / "small.png"), size=(1600, 1000),
               params=[{"top": 0.20, "bot": 0.80}] * 4)
    rec = _cut(tmp_path, src, _sheet(sid="small", layout="row"))
    assert rec["ok"] and len(calls) == 4
    for f in rec["fields"]:
        with Image.open(f["file"]) as im:
            assert im.size == (1568, 3968)                       # its own tall shape, four times as fine (RULES 8: of the field less 4 pixels a side)
            assert (f["body"][3] - f["body"][1]) * im.height >= 1300


def test_the_sheet_scale_comes_from_the_sheet_never_from_a_kneeling_box(tmp_path, monkeypatch):
    from whatifs import storylarge as LG
    calls = []
    monkeypatch.setattr(LG, "on", lambda: True)
    monkeypatch.setattr(LG, "larger", _fake_larger(calls))
    params = [{"top": 0.18, "bot": 0.82}] * 3 + [{"top": 0.50, "bot": 0.82, "wf": 0.55}]   # three standing, one kneeling (wider, as a kneeling figure is)
    src = _row(str(tmp_path / "tall.png"), size=(1600, 2200), params=params)
    rec = _cut(tmp_path, src, _sheet(sid="tall", layout="row"))
    assert rec["ok"] and calls == []                              # the standing figures are already fine
    heights = [(f["body"][3] - f["body"][1]) for f in rec["fields"]]
    assert max(heights) * 2200 >= 1300 > min(heights) * 2200      # the kneeling one stays smaller, on purpose
    with Image.open(rec["fields"][3]["file"]) as im:
        assert im.size == (392, 2192)                                     # RULES 8


# ------------------------------------------------------------------ the same being on every sheet
def test_every_later_sheet_of_a_being_is_ordered_with_one_field_of_the_first(tmp_path):
    ep, calls = "SC2C", []
    srcs = {"hero_fig": _grid(str(tmp_path / "fig.png")),
            "hero_faces": _grid(str(tmp_path / "faces.png")),
            "hero_move": _six(str(tmp_path / "move.png")),
            "other_fig": _grid(str(tmp_path / "other.png"))}
    buy = _fake_buy(calls, srcs)
    wd = str(tmp_path / "w")
    first = PB.sheet_ready(ep, _sheet(sid="hero_fig", of="Hero"), wd, buy=buy, pays=lambda need: True, look=_look(True))
    assert first["ready"], first
    assert not _beings(calls[0]) and SENTENCE not in calls[0]["text"]
    faces = PB.sheet_ready(ep, _sheet(sid="hero_faces", kind="faces", of="Hero"), wd,
                           buy=buy, pays=lambda need: True, look=_look(True))
    assert faces["ready"], faces
    assert _beings(calls[1]) == [os.path.splitext(first["fields"][0]["file"])[0] + ".shown.jpg"]
    assert SENTENCE in calls[1]["text"]
    move_names = ("stand", "walk1", "walk2", "jump", "kneel", "run")
    move = PB.sheet_ready(ep, _sheet(sid="hero_move", kind="move", layout="six", names=move_names, of="Hero"), wd,
                          buy=buy, pays=lambda need: True, look=_look(True))
    assert move["ready"] and len(move["used"]) == 6, move
    assert _beings(calls[2]) == [os.path.splitext(first["fields"][0]["file"])[0] + ".shown.jpg"]     # still the FIRST sheet's field
    assert SENTENCE in calls[2]["text"] and move["ground_line"] == pytest.approx(0.86, abs=0.02)
    other = PB.sheet_ready(ep, _sheet(sid="other_fig", of="Other"), wd, buy=buy, pays=lambda need: True, look=_look(True))
    assert other["ready"] and not _beings(calls[3]) and SENTENCE not in calls[3]["text"]


def test_a_reference_handed_to_buy_sheet_goes_to_the_seller_with_the_sentence(tmp_path):
    calls = []
    ref = _grid(str(tmp_path / "ref.png"))
    PB.buy_sheet("SC2D", _sheet(sid="direct"), str(tmp_path / "w"),
                 buy=_fake_buy(calls, _grid(str(tmp_path / "g.png"))), pays=lambda need: True, refs=[ref])
    assert _beings(calls[0]) == [ref] and SENTENCE in calls[0]["text"]


# ------------------------------------------------------------------ body, stand and the ground line
def test_a_move_sheet_records_each_body_and_stand_and_one_ground_line(tmp_path):
    names = ("stand", "walk1", "walk2", "jump", "kneel", "run")
    params = [{"head": False, "top": 0.10, "bot": 0.86}, {"head": False, "top": 0.10, "bot": 0.88},
              {"head": False, "top": 0.08, "bot": 0.90}, {"head": False, "top": 0.16, "bot": 0.62},
              {"head": False, "top": 0.45, "bot": 0.80, "wf": 0.34}, {"head": False, "top": 0.10, "bot": 0.88}]
    src = _six(str(tmp_path / "move.png"), params=params)
    rec = _cut(tmp_path, src, _sheet(sid="move", kind="move", layout="six", names=names))
    assert rec["ok"], rec["faults"]
    cut = lambda v: (v * 400 - 4) / 392      # RULES 8: the field kept is 4 pixels inside the painted one, and every share is of what is kept
    stand = rec["fields"][0]
    assert stand["body"] == pytest.approx([cut(0.35), cut(0.10), cut(0.65), cut(0.86)], abs=0.01)
    assert stand["stand"] == pytest.approx(cut(0.86), abs=0.01)
    kneel = rec["fields"][4]
    assert (kneel["body"][3] - kneel["body"][1]) < 0.5 * (stand["body"][3] - stand["body"][1])
    # the standing ones (stand, walk1, walk2, run) stand at .86 .88 .90 .88: the line is their median,
    # and the kneeling and jumping figures do not move it
    assert rec["ground_line"] == pytest.approx(cut(0.88), abs=0.01)
    assert all(f["ground_line"] == pytest.approx(cut(0.88), abs=0.01) for f in rec["fields"])
    assert kneel["stand"] == pytest.approx(cut(0.80), abs=0.01) and kneel["stand"] != pytest.approx(cut(0.88), abs=0.01)


# ------------------------------------------------------------------ the price line
def test_the_painted_sheets_line_counts_paint_sheets_max_a_fifth_more_usually_twice_at_most(setting, monkeypatch):
    from whatifs import costguard as CG, storyrun as STR
    setting("PAINTED_ON", "FALSE")
    assert "painted_sheets" not in [x["key"] for x in CG.paid_steps("long")]
    setting("PAINTED_ON", "TRUE")
    setting("PAINT_SHEETS_MAX", "10")
    line = next(x for x in CG.paid_steps("long") if x["key"] == "painted_sheets")
    assert line["unit_inr"] == pytest.approx(PB.sheet_inr() + STR.look_inr())
    assert line["n"] == pytest.approx(12)                          # ten sheets, and one in five again
    assert line["usual_inr"] == pytest.approx(12 * line["unit_inr"])
    assert line["most_inr"] == pytest.approx(20 * line["unit_inr"])     # all twice, at most
    monkeypatch.delitem(core.DEFAULTS, "PAINT_SHEETS_MAX")          # no such cell: the count as it was
    before = line["n"]
    line = next(x for x in CG.paid_steps("long") if x["key"] == "painted_sheets")
    assert line["n"] != before and line["n"] > 0
    assert line["most_inr"] == pytest.approx(line["usual_inr"] * 2 / 1.2, abs=0.05)
    setting("PAINTED_ON", "FALSE")
