"""THE PIPELINE PAINTS THE WAY WE PAINT (28 Dec 2026): no catalogue poses, a camera in every field, our own style picture first among the references."""
import os

import pytest

from whatifs import paintbuy as PB, paintplan as PP

LOOK = "A lean young man of eighteen, black hair, green jacket"
DEEDS = [("hero_plants", "plants his feet wide before the danger, seen from low down"), ("hero_shields", "throws himself down on one knee, one arm flung back as a shield, from the side"),
         ("hero_points", "lunges straight at us, the pointing hand huge"), ("hero_shouts", "head thrown back, mouth torn open, seen from below")]


def _sheet(pairs, **k):
    return dict({"id": "fig_hero", "kind": "figure", "of": "hero", "look": LOOK, "layout": "row", "ground": "magenta", "fields": [{"name": n, "text": t} for n, t in pairs]}, **k)


def _said(pairs):
    return [w for w in PP.sheet_faults([_sheet(pairs)], {}) if "catalogue" in w or "camera" in w]


def test_deeds_pass_and_catalogue_poses_do_not(monkeypatch):
    monkeypatch.setattr(PP, "_deeds_on", lambda: True)
    assert _said(DEEDS) == []
    dull = [(n, t) for n, t in zip([d[0] for d in DEEDS], ["standing still", "standing upright, calm", "arm out, body motionless", "mouth open"])]
    said = _said(dull); assert any("catalogue" in w for w in said) and any("camera" in w for w in said)
    one = [DEEDS[0], DEEDS[1], DEEDS[2], ("hero_shouts", "standing still, seen from the front")]
    assert _said(one) == []
    monkeypatch.setattr(PP, "_deeds_on", lambda: False)
    assert _said(dull) == []


def test_the_order_asks_for_deeds_and_the_planner_is_told():
    text = PP.order(_sheet(DEEDS)); assert "No catalogue poses" in text and "exactly five fingers" in text and "front view" not in text
    asked = PP.sheets_system(); asked = asked if isinstance(asked, str) else str(asked)
    assert "NO CATALOGUE POSES" in asked and "AT ITS VERY PEAK" in asked and "three-quarter front view" not in asked


@pytest.mark.parametrize("kind,want", [("figure", "flow.jpg"), ("place", "flow.jpg")])
def test_our_style_picture_goes_first(monkeypatch, tmp_path, kind, want):
    style = tmp_path / "style"; style.mkdir()
    (style / "flow.jpg").write_bytes(b"x" * 10)
    monkeypatch.setattr(PB, "STYLE_DIR", str(style)); own = tmp_path / "own.png"; own.write_bytes(b"y" * 10); got = []

    def buy(k, text, ep, path, refs=()):
        got.append((text, [os.path.basename(str(r)) for r in refs])); open(path, "wb").write(b"z" * 10)

    on = {"PAINT_STYLE_PICTURE_ON": True}; real = PB.S
    monkeypatch.setattr(PB, "S", lambda k, *a, **kw: on.get(k) if k in on else real(k, *a, **kw))
    sheet = _sheet(DEEDS, id=f"s_{kind}", kind=kind, text="THE ORDER")
    assert PB.buy_sheet("SCSTYLE1", sheet, wd=str(tmp_path / "a"), buy=buy, skip_pays=True, refs=[str(own)])
    text, refs = got[-1]; assert refs == [want, "own.png"] and text.startswith(PB.STYLE_SENTENCE) and "SECOND attached picture" in text and "THE ORDER" in text
    on["PAINT_STYLE_PICTURE_ON"] = False
    assert PB.buy_sheet("SCSTYLE2", dict(sheet, id=f"t_{kind}"), wd=str(tmp_path / "b"), buy=buy, skip_pays=True, refs=[str(own)])
    text, refs = got[-1]; assert refs == ["own.png"] and PB.STYLE_SENTENCE not in text and "reference picture" in text


def test_a_flying_being_may_take_the_wide_fields(monkeypatch):
    monkeypatch.setattr(PP, "_deeds_on", lambda: True)
    said = PP.sheet_faults([_sheet(DEEDS, layout="grid")], {}); assert not [w for w in said if "layout" in w]
    assert "two above, two below" in PP.order(_sheet(DEEDS, layout="grid")) and "side by side" in PP.order(_sheet(DEEDS))
    assert isinstance(PP.CAMERAS, dict)      # the film's own camera words keep their name


def test_a_missing_pose_is_asked_once_more_and_then_only_noted(monkeypatch):
    monkeypatch.setattr(PP, "_deeds_on", lambda: True)
    dull = _sheet([(d[0], "standing still") for d in DEEDS]); read = PP._sheet_reader({})
    with pytest.raises(ValueError, match="catalogue"): read({"sheets": [dull]})
    assert read({"sheets": [dull]})[0]["id"] == "fig_hero"
    broken = dict(dull, fields=dull["fields"][:2]); read = PP._sheet_reader({})
    with pytest.raises(ValueError): read({"sheets": [broken]})
    assert len(read({"sheets": [broken]})[0]["fields"]) == 4      # M15: after the second try the film is never refused: plain fields fill the sheet


def _drawn(path, shapes, ground=(255, 0, 255)):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1600, 900), ground); d = ImageDraw.Draw(im)
    for x0, y0, x1, y1, c in shapes: d.ellipse((x0, y0, x1, y1), fill=c)
    im.save(path); return str(path)


def test_a_wide_deed_is_cut_round_its_own_body(tmp_path):
    from PIL import Image
    import numpy as np
    red, blue, sand, teal = (200, 30, 30), (30, 60, 200), (200, 170, 110), (20, 130, 130)
    shapes = [(40, 200, 430, 860, red), (445, 60, 790, 860, blue), (815, 60, 1190, 860, sand), (1215, 100, 1560, 860, teal), (60, 120, 90, 150, red)]
    pic = _drawn(tmp_path / "sheet.png", shapes); sheet = _sheet(DEEDS)
    got = PB.cut(pic, sheet, out_dir=str(tmp_path / "f"), fid="SCCUT1")
    assert not [f for f in got["faults"] if "crosses" in f], got["faults"]
    first = np.array(Image.open(got["fields"][0]["file"]).convert("RGBA")); shown = first[first[..., 3] > 200][:, :3].astype(int)
    assert len(shown) and (np.abs(shown - np.array(red)).sum(1) < 60).mean() > 0.97      # nothing of the blue neighbour hangs in it
    plain = _drawn(tmp_path / "plain.png", [(60 + 400 * i, 80, 340 + 400 * i, 860, c) for i, c in enumerate((red, blue, sand, teal))])
    assert PB._own_fields(Image.open(plain).convert("RGB"), [(400 * i, 0, 400 * i + 400, 900) for i in range(4)], "figure", "magenta") is None
    stuck = _drawn(tmp_path / "stuck.png", [(40, 200, 460, 860, red), (440, 60, 790, 860, red)] + [s for s in shapes[2:4]])
    assert PB._own_fields(Image.open(stuck).convert("RGB"), [(400 * i, 0, 400 * i + 400, 900) for i in range(4)], "figure", "magenta") is None


def test_a_cut_figure_is_shown_on_plain_grey(tmp_path):
    import base64, io
    import numpy as np
    from PIL import Image
    a = np.zeros((40, 40, 4), np.uint8); a[:, :, 0] = 200; a[10:30, 10:30] = (20, 120, 40, 255)      # dirt under the clear part
    p = tmp_path / "x.png"; Image.fromarray(a, "RGBA").save(p)
    mime, b = PB._images([str(p)])[0]; im = np.array(Image.open(io.BytesIO(base64.b64decode(b))).convert("RGB")).astype(int)
    assert mime == "image/jpeg" and abs(im[2, 2] - 226).max() < 8 and abs(im[20, 20] - np.array([20, 120, 40])).max() < 30
    q = tmp_path / "y.png"; Image.new("RGB", (10, 10), (1, 2, 3)).save(q); assert PB._shown(str(q)) == str(q)


def test_a_torn_end_fades_and_costs_no_figure_on_the_second_order(tmp_path):
    from PIL import Image
    import numpy as np
    red, blue, sand, teal = (200, 30, 30), (30, 60, 200), (200, 170, 110), (20, 130, 130)
    pic = _drawn(tmp_path / "torn.png", [(40, 100, 380, 860, red), (-200, 300, 200, 420, red), (440, 60, 780, 860, blue), (830, 60, 1180, 860, sand), (1220, 100, 1560, 860, teal)])
    first = PB.cut(pic, _sheet(DEEDS), out_dir=str(tmp_path / "a"), fid="SCT1")
    assert not first["ok"] and "border" in first["faults"][0]
    second = PB.cut(pic, _sheet(DEEDS), out_dir=str(tmp_path / "b"), fid="SCT1", last=True)
    assert second["ok"], second["faults"]
    a = np.array(Image.open(second["fields"][0]["file"]).convert("RGBA"))[..., 3].astype(int); h, w = a.shape; row = a[int(h * 0.4)]
    assert row[1] < 60 < 200 < row[int(w * 0.12)]                                                         # from nothing at the border to full
    assert a[int(h * 0.7), int(w * 0.5)] == 255                                                            # the body itself is untouched
    wide = _drawn(tmp_path / "wide.png", [(-300, 60, 380, 860, red), (440, 60, 780, 860, blue), (830, 60, 1180, 860, sand), (1220, 100, 1560, 860, teal)])
    assert not PB.cut(wide, _sheet(DEEDS), out_dir=str(tmp_path / "c"), fid="SCT1", last=True)["ok"]      # half a body is still no figure


def _busts(path):
    """Four close-ups two by two, each cut off by its field's lower edge."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1600, 900), (255, 0, 255)); d = ImageDraw.Draw(im)
    for x in (0, 800):
        for y in (0, 450): d.ellipse((x + 280, y + 40, x + 520, y + 330), fill=(210, 160, 120)); d.rectangle((x + 180, y + 300, x + 620, y + 449), fill=(40, 120, 50))
    im.save(path); return str(path)


def test_a_close_up_fills_its_field_and_never_floats(tmp_path, monkeypatch):
    monkeypatch.setattr(PB, "_faces_fill", lambda: True)
    faces = {"id": "faces_hero", "kind": "faces", "of": "hero", "layout": "grid", "ground": "magenta", "look": "a boy", "fields": [{"name": n, "text": n} for n in ("still", "talk", "fear", "joy")]}
    assert "runs out only at" in PP.order(faces) or "run out only at" in PP.order(faces)
    got = PB.cut(_busts(tmp_path / "b.png"), faces, out_dir=str(tmp_path / "f"), fid="SCF1"); assert got["ok"], got["faults"]
    pic = got["fields"][0]["file"]; low = PP._low_edge(pic); assert low and low > 0.9
    size, shift = PP._face_seat(pic, 0.7, [0, 0], True); assert size >= 1.06 and 0.5 + (low - 0.5) * size + shift[1] * 16 / 9 >= 1.02      # alone: the picture is full and its cut edge is below the frame
    size, shift = PP._face_seat(pic, 0.7, [-0.2, 0], False); assert size == 0.7 and shift[0] == -0.2 and 0.5 + (low - 0.5) * size + shift[1] * 16 / 9 >= 1.02
    monkeypatch.setattr(PB, "_faces_fill", lambda: False); assert PP._face_seat(pic, 0.7, [0, 0], True) == (0.7, [0, 0]); assert not PB.cut(_busts(tmp_path / "b2.png"), faces, out_dir=str(tmp_path / "g"), fid="SCF1")["ok"]
    place = {"id": "p", "kind": "place", "of": "bay", "layout": "grid", "ground": "none", "look": "a bay", "fields": [{"name": n, "text": n} for n in "abcd"]}
    assert "faces" not in PP.order(place) and "painted colour and light" in PP.order(place)      # 2 Jan 2027: the grown-up look's own words for the light


def test_a_thing_that_reaches_in_from_outside_is_taken_and_fades(tmp_path):
    from PIL import Image, ImageDraw
    import numpy as np
    im = Image.new("RGB", (1600, 900), (0, 255, 0)); d = ImageDraw.Draw(im)
    d.rectangle((0, 120, 500, 300), fill=(150, 80, 40))                                                   # a finger from the left
    for x, y in ((880, 60), (80, 520), (880, 520)): d.ellipse((x, y, x + 560, y + 320), fill=(60, 60, 160))
    p = tmp_path / "t.png"; im.save(p)
    things = {"id": "props", "kind": "things", "of": "props", "layout": "grid", "ground": "green", "fields": [{"name": n, "text": n} for n in "abcd"]}
    got = PB.cut(str(p), things, out_dir=str(tmp_path / "f"), fid="SCP1"); assert got["ok"], got["faults"]
    a = np.array(Image.open(got["fields"][0]["file"]).convert("RGBA"))[..., 3].astype(int); h, w = a.shape; assert a[int(h * 0.45), 2] < 70 and a[int(h * 0.45), int(w * 0.3)] == 255
    assert "without its water" in PP.order(things)
    d.rectangle((0, 451, 799, 899), fill=(20, 60, 90)); im.save(p)                                        # a whole field of sea is no thing: ordered once more
    assert not PB.cut(str(p), things, out_dir=str(tmp_path / "g"), fid="SCP1")["ok"]


def test_one_thing_that_cannot_be_cut_is_left_out_and_the_painting_stays(tmp_path):      # K83: three good ones of four buy no second sheet
    import shutil
    from PIL import Image, ImageDraw
    first = Image.new("RGB", (1600, 900), (0, 255, 0)); d = ImageDraw.Draw(first)
    for x, y in ((80, 60), (880, 60), (80, 520), (880, 520)): d.ellipse((x, y, x + 560, y + 320), fill=(60, 60, 160))
    d.rectangle((0, 700, 799, 899), fill=(20, 60, 90)); a, b = tmp_path / "a.png", tmp_path / "b.png"; first.save(a)      # one ship stands on a strip of sea that runs to three borders
    Image.new("RGB", (1600, 900), (90, 150, 80)).save(b)                                                                          # the second: a meadow, nothing can be cut from it
    bought = []
    def buy(kind, text, ep, dest, refs=()): shutil.copy([a, b][len(bought)], dest); bought.append(text)
    things = {"id": "props", "kind": "things", "of": "props", "layout": "grid", "ground": "green", "text": "THE ORDER", "fields": [{"name": n, "text": n} for n in "abcd"]}
    rec = PB.sheet_ready("SCP9", things, wd=str(tmp_path / "w"), buy=buy, pays=lambda n: True)
    assert rec["ready"], rec["fault"]
    assert len(bought) == 1


# ------------------------------------------------------------------ a thing really travels, and the question says what it wants
def test_a_thing_that_falls_really_falls():
    f = PP.flight({"thing": "moon", "path": "fall", "at": "centre", "size": "small"}, 3.0)
    assert f[0][2] < -.2 and abs(f[-1][2] - .5) < .01 and f[-1][0] == 3.0                                 # from above the picture to its place
    assert f[8][2] - f[7][2] > 5 * (f[1][2] - f[0][2])                                                   # faster and faster
    assert PP.flight({"thing": "moon", "path": "still"}, 3.0) is None
    a = PP.flight({"thing": "l", "path": "still", "from": [.5, .5], "to": [-.4, 1.0], "size": .6, "to_size": .9, "turn": -40, "t0": .5, "t1": 1.5}, 3.0)      # one half of a thing that breaks apart
    assert a[0][:4] == [.5, .5, .5, .6] and a[-1] == [1.5, -.4, 1.0, .9, -40.0]
    away, come = PP.flight({"thing": "x", "path": "away"}, 2), PP.flight({"thing": "x", "path": "come"}, 2)
    assert away[-1][3] < away[0][3] * .3 and come[-1][3] > come[0][3] * 2


def test_the_shot_question_names_every_field_the_reader_needs():
    q = PP._clock_system([{"id": "s", "kind": "things", "of": "x", "fields": [{"name": "moon"}]}])
    for w in ('"lines": [', '"t0" and "t1" in film seconds', "count from the start of its shot", '"from": [x, y]', "two halves that break apart", "every viewer knows from his own life", "SEES what it did to the world", "on that next shot"): assert w in q, w
    assert "travels on path" not in q


# ------------------------------------------------------------------ a good plan is never covered with safe shots
def test_only_what_no_kept_shot_covers_is_a_hole():
    two = [{"t0": 0.0, "t1": 1.8}, {"t0": 1.8, "t1": 3.8}]
    assert PP._hole(two, 0.0, 3.8) is None                                                              # one line told in two shots
    assert PP._hole(two, 0.0, 4.4) is None                                                              # a small rest: the neighbours close it
    assert PP._hole(two, 0.0, 6.0) == (3.8, 6.0) and PP._hole([], 1.0, 2.0) == (1.0, 2.0)


def test_taste_is_a_note_and_a_picture_that_does_not_exist_is_not():
    for f in ("shot 3: covers only part of line 3, which is not long: x", "shot 14: field 'sea' shows a third thing its lines do not say", "shot 5: its picture is held and then catches up: no cut", "shot 25: feel 'dread' contradicts a field that says 'calm'"): assert PP.taste(f), f
    for f in ("shot 1: field 'x' is not on any sheet", "shot 1: layers are empty", "shot 1: piece 'x' is not in the menu", "shot 1: place must stand behind every figure (or a piece covers the whole picture)", "shot 2: poses must be fields of ONE figure or move sheet"): assert not PP.taste(f), f


def test_small_slips_of_the_clock_are_put_right_without_asking():
    rows, times = [{"n": 1}, {"n": 2}, {"n": 3}], [(0.07, 3.0), (3.2, 4.0), (4.3, 6.0)]
    s = lambda n, a, b, ln, **k: {"n": n, "t0": a, "t1": b, "secs": b - a, "lines": ln, "layers": [{"poses": ["a", "b"], "when": [0, b - a - .1]}], "hits": [{"t": a - .02, "what": "thud"}], **k}
    got = PP.tidy_clock([s(7, 0.1, 1.5, [1]), s(9, 1.5, 3.0, [1]), s(8, 3.2, 4.4, [1]), s(4, 4.3, 5.9, [3])], rows, times, (0.0, 6.0), 1)
    assert [x["n"] for x in got] == [1, 2, 3, 4] and got[0]["t0"] == 0.0 and got[-1]["t1"] == 6.0
    assert all(abs(a["t1"] - b["t0"]) < .002 for a, b in zip(got, got[1:])) and all(abs(x["secs"] - (x["t1"] - x["t0"])) < .002 for x in got)
    assert got[2]["lines"] == [2] and all(x["t0"] <= x["hits"][0]["t"] <= x["t1"] for x in got)


def test_a_being_can_fly_through_the_picture():
    sheets = [{"id": "f", "kind": "figure", "of": "you", "layout": "row", "ground": "magenta", "fields": [{"name": "you fly"}]}, {"id": "p", "kind": "place", "of": "sky", "fields": [{"name": "sky"}]}]
    shot = {"n": 1, "secs": 2.0, "camera": "still", "hits": [], "layers": [{"place": "sky"}, {"alive": "you fly", "from": [-.2, .8], "to": [1.2, .2], "size": .3, "to_size": .8, "turn": 20}]}
    P = PP.plan(shot, {"you fly": {"pic": "y.png", "ground": "magenta"}, "sky": {"pic": "s.png"}}, sheets); P = P[0] if isinstance(P, list) else P
    L = P["layers"][1]; assert L["path"][0][1:4] == [-.2, .8, .3] and L["path"][-1][1:4] == [1.2, .2, .8] and L["magenta"] == 1
    assert PP._acts(shot) and not PP._flies({"alive": "x", "at": "left"})


# ------------------------------------------------------------------ the sound master's answer arrives
def test_a_sound_answer_in_film_seconds_is_used_in_every_shot(monkeypatch):
    from whatifs import masters as MA
    monkeypatch.setattr(MA, "_sound_names", lambda: ["thud", "gasp"]); seen = {}
    shots = [{"n": 1, "t0": 0.0, "secs": 2.0, "lines": [1], "layers": [{"alive": "you", "from": [0, .5], "to": [1, .5]}], "hits": []},
             {"n": 2, "t0": 2.0, "secs": 3.0, "lines": [2], "cuts": [{"secs": 1.0, "layers": [{"place": "sea"}]}, {"secs": 2.0, "layers": [{"poses": ["crouch", "leap"], "when": [0, .8]}]}], "layers": [{"place": "sea"}], "hits": []}]
    def ask(kind, craft, q, prompt, read, purse, a):
        seen.update(prompt, q=q); return read({"shots": [{"n": 1, "hits": [{"t": 1.0, "what": "gasp"}]}, {"n": 2, "hits": [{"t": 3.8, "what": "thud"}]}]})
    monkeypatch.setattr(MA, "_ask", ask)
    out = MA.sound(shots, None, None, {"shots": [{"say": "He falls."}, {"say": "You leap."}]})
    assert [h["t"] for s in out for h in s["hits"]] == [1.0, 3.8]
    two = seen["shots"][1]; assert (two["t0"], two["t1"], two["says"]) == (2.0, 5.0, "You leap.") and [v["at"] for v in two["views"]] == [2.0, 3.0] and "leap at 3.80" in two["views"][1]["moves"]
    assert "crosses the picture" in seen["shots"][0]["views"][0]["moves"] and "FILM seconds" in seen["q"]
    monkeypatch.setattr(MA, "_ask", lambda kind, craft, q, prompt, read, purse, a: read({"shots": [{"n": 1, "hits": []}, {"n": 2, "hits": [{"t": .4, "what": "thud"}]}]}))
    assert MA.sound(shots, None, None, None)[1]["hits"] == [{"t": 2.4, "what": "thud"}]                   # an answer in the shot's own seconds is understood too


def test_a_crowded_view_is_named_once_and_is_a_note():
    sheets = [{"id": "f", "kind": "figure", "of": "you", "fields": [{"name": n} for n in "abcd"]}, {"id": "p", "kind": "place", "of": "sky", "fields": [{"name": "sky"}]}]
    shot = {"n": 1, "secs": 2.0, "camera": "still", "hits": [], "layers": [{"place": "sky"}] + [{"alive": n, "from": [0, .5], "to": [1, .5]} for n in "abcd"]}
    F = [f for f in PP.shot_faults([shot], [{"n": 1, "say": "You fly."}], sheets) if "crowded" in f]; assert F and PP.taste(F[0])
    shot["layers"] = shot["layers"][:4]; assert not [f for f in PP.shot_faults([shot], [{"n": 1, "say": "You fly."}], sheets) if "crowded" in f]


# ------------------------------------------------------------------ no effect may cost a painted shot
def test_every_offered_piece_draws_when_the_planner_gives_only_its_name():
    import numpy as np
    from whatifs import paintlive as PL
    from whatifs.skyfx import PIECES
    menu = PP.menu(); names = [n for n in PIECES if f"piece: {n} " in menu]; assert {"bolts", "lines", "hit", "dust", "seam"} <= set(names)
    assert not {"wave", "sea", "city", "sky", "earth", "sun"} & set(names)                             # flat places are the painter's
    for l in ([{"alive": "a", "at": "centre"}], [{"thing": "b", "path": "fall"}], [{"place": "c"}]):
        shot = {"secs": 2.0, "t0": 10.0, "hits": [{"t": 10.8, "what": "thud"}], "layers": l}
        for n in names:
            q = {"piece": n, **PP.piece_full({"piece": n, "at": "left", "path": "across", "t1": "soon"}, shot)}
            for t in (0.0, .3, .81, 1.0, 1.95):
                im = np.full((180, 320, 3), 90, np.float32); out = np.asarray(PIECES[n](im, PL.valued(q, t), t)); assert out.shape == im.shape and np.isfinite(out).all(), (n, t)


def test_a_piece_that_fails_leaves_the_painted_shot_alone(monkeypatch):
    import numpy as np
    from whatifs import paintlive as PL, skyfx
    monkeypatch.setitem(skyfx.PIECES, "hit", lambda im, q, t: 1 / 0)
    im = np.full((90, 160, 3), 77, np.float32)
    assert np.array_equal(PL._paint_one(im, {"piece": "hit"}, 0, {"fps": 60}, .5, 160, 90, 1, [.5, .5], 0, 0), im)


def test_a_flat_place_is_left_out_and_nothing_stands_before_black():
    sheets = [{"id": "f", "kind": "figure", "of": "you", "layout": "row", "ground": "magenta", "fields": [{"name": "you fly"}]}]
    P = PP.plan({"n": 1, "secs": 2.0, "camera": "still", "hits": [], "layers": [{"piece": "wave", "cover": True}, {"alive": "you fly", "size": "whole", "at": "centre"}]}, {"you fly": {"pic": "y.png", "ground": "magenta"}}, sheets)
    P = P[0] if isinstance(P, list) else P
    assert [L.get("piece") for L in P["layers"]][0] == "sky" and not any(L.get("piece") == "wave" for L in P["layers"])


# ------------------------------------------------------------------ what the second drawing showed (29 Dec 2026)
def _cutout(path, box, size=(1360, 768)):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", size, (0, 0, 0, 0)); w, h = size
    ImageDraw.Draw(im).rectangle([box[0] * w, box[1] * h, box[2] * w, box[3] * h], fill=(200, 120, 90, 255)); path.parent.mkdir(parents=True, exist_ok=True); im.save(path)


def test_the_films_own_files_carry_where_the_being_lies_so_a_face_is_seated(tmp_path, setting):
    """The live road: a field's pic is a path INSIDE the film's folder. Read without the folder it is not found, and every face floated with its cut edge in view."""
    from whatifs import paintfilm as PF
    setting("PAINTED_ON", "TRUE"); setting("PAINT_FACES_FILL", "TRUE")
    _cutout(tmp_path / "fields" / "you_calm.png", [.2, .01, .8, .97]); fields = {"you calm": {"pic": "fields/you_calm.png", "points": {}}}
    sheets = [{"id": "f", "kind": "faces", "of": "you", "ground": "magenta", "fields": [{"name": "you calm"}]}]
    files = PF._files(fields, sheets, str(tmp_path)); assert abs(files["you calm"]["box"][3] - .97) < .01 and "box" not in PF._files(fields, sheets)["you calm"]
    P = PP.plan({"n": 1, "secs": 2.0, "camera": "still", "hits": [], "layers": [{"piece": "stars", "cover": True}, {"face": "you calm", "at": "centre"}]}, files, sheets)
    L = [x for x in P["layers"] if x.get("pic")][0]; low = .5 + (files["you calm"]["box"][3] - .5) * L["size"] + L["shift"][1] * 16 / 9
    assert L["size"] >= 1.06 and low >= 1.0


def test_every_live_call_gives_the_films_folder():
    import inspect
    from whatifs import paintfilm as PF
    src = inspect.getsource(PF); calls = [ln.strip() for ln in src.split("\n") if "= _files(" in ln]
    assert len(calls) == 3 and all(ln.endswith(", wd)") for ln in calls)


def test_a_giant_keeps_its_head_in_the_picture(tmp_path, setting):
    setting("PAINTED_ON", "TRUE")
    files = {"giant": {"pic": "g.png", "ground": "magenta", "box": (.2, .03, .8, .97)}, "sea": {"pic": "s.png", "ground": "none"}}
    P = PP.plan({"n": 1, "secs": 2.0, "camera": "still", "hits": [], "layers": [{"place": "sea"}, {"poses": ["giant", "giant"], "when": [0, 1], "at": [[.7, .3], [.7, .95]], "size": ["large", "small"]}]}, files, [])
    a, b = P["layers"][1]["poses"]; assert abs(a["to"][1] - (.97 - .03) * a["size"] - .04) < .01 and b["to"][1] == .95      # the far one came down, the one that fits stands where it stood


def test_follow_never_comes_closer_than_a_being_can_be_read():
    L = [{"thing": "ferry", "path": "across", "from": [.62, .46], "to": [-.1, 1.05]}]
    cam = PP._make_cam({"secs": 1.1, "layers": L}, "follow", 1.1, 0.0, []); assert max(k[3] for k in cam["keys"]) <= 1.61
    L = [{"poses": ["a", "b"], "when": [0, 2], "at": [[.1, .9], [.95, .3]]}]; cam = PP._make_cam({"secs": 3, "layers": L}, "follow", 3, 0.0, [])
    xs = [k[1] for k in cam["keys"]]; assert max(k[3] for k in cam["keys"]) <= 1.61 and xs[-1] - xs[0] > .3      # it still goes along


def test_what_crosses_the_picture_passes_behind_a_face(setting):
    setting("PAINTED_ON", "TRUE")
    files = {"you calm": {"pic": "y.png", "ground": "magenta"}, "moon": {"pic": "m.png", "ground": "magenta"}, "sea": {"pic": "s.png", "ground": "none"}}
    shot = {"n": 1, "secs": 2.0, "camera": "still", "hits": [], "layers": [{"place": "sea"}, {"face": "you calm"}, {"thing": "moon", "path": "across", "size": .5}]}
    assert [x["pic"] for x in PP.plan(shot, files, [])["layers"]] == ["s.png", "m.png", "y.png"]
    shot["layers"][2]["path"] = "come"; assert [x["pic"] for x in PP.plan(shot, files, [])["layers"]] == ["s.png", "y.png", "m.png"]


def test_dust_over_water_is_foam_and_never_hangs_in_the_air():
    land = PP.piece_full({"piece": "dust", "at": [.5, .3]}, {"secs": 2, "layers": [{"place": "town square"}]}); sea = PP.piece_full({"piece": "dust"}, {"secs": 2, "layers": [{"place": "open sea"}]})
    assert land["at"][1] >= .8 and sea["tones"] != land["tones"] and sum(sea["tones"][-1]) > sum(land["tones"][-1])


def test_a_star_sky_named_last_stands_behind_everything(setting):
    setting("PAINTED_ON", "TRUE")
    files = {"moon": {"pic": "m.png", "ground": "magenta"}, "orbit": {"pic": "o.png", "ground": "none"}}
    P = PP.plan({"n": 1, "secs": 2.0, "camera": "still", "hits": [], "layers": [{"place": "orbit"}, {"thing": "moon", "path": "across", "size": .5}, {"piece": "stars"}]}, files, [])
    assert [x.get("pic") or x.get("piece") for x in P["layers"]] == ["o.png", "m.png"]      # a painted place is the better sky
    P = PP.plan({"n": 1, "secs": 2.0, "camera": "still", "hits": [], "layers": [{"thing": "moon", "path": "across", "size": .5}, {"piece": "stars", "cover": True}]}, files, [])
    assert [x.get("pic") or x.get("piece") for x in P["layers"]] == ["stars", "m.png"]


def test_a_followed_being_at_the_edge_is_in_the_picture():
    L = [{"alive": "launch", "from": [.14, .8], "to": [.16, .34], "size": .24}]; cam = PP._make_cam({"secs": 3.4, "layers": L}, "follow", 3.4, 0.0, []); pts = PP._follow_path({"layers": L}, 3.4)
    for t in (.5, 1.5, 2.5, 3.3):
        cx, cy, z, _ = PL_cam(cam, t); x, y = PP._path_at(pts, t); assert .12 < .5 + (x - cx) * z < .88 and .1 < .5 + (y - cy) * z < .9


def PL_cam(cam, t):
    from whatifs import paintlive as PL
    return PL.cam_at(cam, t)


def test_a_being_that_stays_in_the_picture_keeps_its_head_and_one_that_leaves_may_go(setting):
    setting("PAINTED_ON", "TRUE")
    files = {"you point": {"pic": "y.png", "ground": "magenta", "box": (.1, .03, .9, .97)}, "sea": {"pic": "s.png", "ground": "none"}}
    path = lambda **k: PP.plan({"n": 1, "secs": 1.4, "camera": "still", "hits": [], "layers": [{"place": "sea"}, {"alive": "you point", **k}]}, files, [])["layers"][1]["path"]
    p = path(**{"from": [.24, .24], "to": [.26, .22], "size": .7}); assert all(q[2] - .47 * q[3] >= .02 for q in p)
    up = path(**{"from": [.5, .8], "to": [.5, -.4], "size": .5}); assert up[-1][2] == -.4


def test_the_camera_follows_the_small_one_not_the_giants_feet():
    v = {"secs": 3.4, "layers": [{"poses": ["a", "b"], "when": [0, .9], "at": [[.78, .56], [.55, .86]], "size": [.4, 1.45]}, {"alive": "launch", "from": [.14, .8], "to": [.16, .34], "size": .24}]}
    p = PP._follow_path(v, 3.4); assert abs(p[0][1] - .14) < .01 and abs(p[-1][2] - .34) < .01


def test_the_old_roar_becomes_light_at_its_source():
    P = PP.plan({"n": 1, "secs": 2.0, "camera": "still", "hits": [], "layers": [{"piece": "roar", "path": [[.4, .55, .2], [.6, .3, .03]]}]}, {}, [])
    L = [x for x in P["layers"] if x.get("piece") == "bolts"]; assert L and L[0]["at"] == [.4, .55] and "piece: roar" not in PP.menu()


def test_a_film_stages_its_beings_as_a_single_picture_does(tmp_path, monkeypatch):
    """A being in poses stands where the plan says, also under a near camera: the film's own segment uses the same stage as a still."""
    import cv2, json, numpy as np
    from whatifs import paintfilm as PF, paintlive as PL
    im = np.zeros((90, 60, 3), np.uint8); im[:] = (255, 0, 255); im[10:88, 20:40] = (30, 90, 40)
    cv2.imwrite(str(tmp_path / "b.png"), im); cv2.imwrite(str(tmp_path / "p.png"), np.full((180, 320, 3), 90, np.uint8))
    P = {"w": 320, "h": 180, "fps": 30, "secs": .2, "cam": {"word": "follow", "keys": [[0, .4, .6, 1.6, 0, "lin"], [.2, .6, .6, 1.6, 0, "lin"]]},
         "layers": [{"pic": "p.png", "near": 0, "size": 1.06, "fields": []}, {"near": .5, "poses": [{"pic": "b.png", "t": 0, "to": [.5, .8], "size": .4, "magenta": 1, "fields": []}, {"pic": "b.png", "t": .15, "to": [.6, .8], "size": .4, "magenta": 1, "fields": []}]}]}
    seen = []
    real = PL.draw
    monkeypatch.setattr(PL, "draw", lambda plan, layers, n, **k: seen.append(real(plan, layers, n)) or seen[-1])
    PF._draw_segment({"plan": P, "frames": 2, "from": 0, "shot_from": 0, "fps": 30}, tmp_path / "s.mp4", str(tmp_path))
    U = PF._unkey(json.loads(json.dumps(P))); want = real(U, PL.stage(U, str(tmp_path)), 0)
    assert np.abs(seen[0].astype(int) - want.astype(int)).max() <= 1
    from whatifs import cloud_paint as CP      # and the paid machine draws on the same stage
    import base64
    want = real(P, PL.stage(P, str(tmp_path)), 0); seen.clear(); monkeypatch.setattr(CP.CM, "watch", lambda *a, **k: None)
    pics = {n: base64.b64encode((tmp_path / n).read_bytes()).decode() for n in ("b.png", "p.png")}
    CP.paint_segment({"i": 0, "plan": P, "seg": {"from": 0, "shot_from": 0}, "frames": 2, "fps": 30, "code": PF_code(), "pics": pics})
    assert np.abs(seen[0].astype(int) - want.astype(int)).max() <= 1


def PF_code():
    from whatifs import comicstage as CG
    return CG.code_words(30)


def test_one_odd_value_never_stops_a_film():
    """What a plan may hold and must not fall over (a hunt of 28 Dec 2026): a change that is no table, a clock in words, a way without a point, a rim that cannot be measured."""
    from whatifs import paintcut as PC
    assert PP.piece_full({"piece": "bolts"}, {"secs": 2.0, "layers": [{"change": "day to night"}, {"piece": "bolts"}]})["at"]
    assert PP.piece_full({"piece": "bolts"}, {"secs": 2.0, "t0": "start", "hits": [{"t": 1.0, "what": "boom"}], "layers": []})["t0"] == pytest.approx(1.0, abs=.35)
    assert PC._flight_set({"path": []}, 1920) is None


def test_a_rim_that_cannot_be_measured_keeps_the_field(monkeypatch, tmp_path):
    from tests.test_paintbuy_27dec import _good, _sheet
    def boom(*a, **k): raise ValueError("no rim")
    monkeypatch.setattr(PB, "_straight_ends", boom)
    rec = PB.cut(_good(str(tmp_path / "s.png")), _sheet(sid="rim"), str(tmp_path / "w"), "SCRIM")
    assert rec["fields"] and not [f for f in rec["faults"] if "rim" in str(f)]
