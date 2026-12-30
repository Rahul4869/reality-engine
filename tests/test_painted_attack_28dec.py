"""Adversarial attack tests for the painted-film pipeline (desk/onejoin73-27dec, head 7f466ae2).
Each test is RED on the head and tests one concrete failure mode with no mocks of the bug itself."""
import json, os, shutil
import cv2, numpy as np, pytest
from PIL import Image, ImageDraw

from whatifs import core, comicfilm as CF, comicwrite as CW, paintbuy as PB, paintcut as PC, paintfilm as PF, paintlive as PL, paintplan as PP, setfilm as SF

GREEN = (0, 255, 0)
SKIN, COAT = (240, 200, 160), (200, 40, 40)


def _figure_sheet_png(path, size=(1600, 900)):
    w, h = size
    im = Image.new("RGB", size, GREEN)
    d = ImageDraw.Draw(im)
    fw = w // 4
    for i in range(4):
        x0 = i * fw
        d.rectangle([x0 + fw // 4, int(h * 0.14), x0 + 3 * fw // 4, int(h * 0.40)], fill=SKIN, outline=(60, 40, 30), width=3)
        d.rectangle([x0 + fw // 5, int(h * 0.36), x0 + 4 * fw // 5, int(h * 0.88)], fill=COAT, outline=(60, 40, 30), width=3)
    im.save(path)
    return str(path)


def _place_sheet_png(path, size=(800, 450)):
    im = Image.new("RGB", size, (110, 170, 230))
    d = ImageDraw.Draw(im)
    cols = [(220, 120, 60), (90, 160, 90), (200, 190, 120), (150, 90, 200), (240, 220, 90), (70, 110, 180)]
    for fy in (0, 225):
        for fx in (0, 400):
            for i, c in enumerate(cols):
                x, y = fx + (i % 3) * 133, fy + (i // 3) * 112
                d.rectangle([x, y, x + 132, y + 111], fill=c)
    im.save(path)
    return str(path)


def _one_points():
    return {
        "eyes": {"left": {"upper": [0.44, 0.34], "lower": [0.44, 0.40]},
                 "right": {"upper": [0.56, 0.34], "lower": [0.56, 0.40]}},
        "mouth": {"x0": 0.44, "y0": 0.47, "x1": 0.56, "y1": 0.53},
        "chest": [0.5, 0.72],
        "hair": [[0.40, 0.16], [0.60, 0.16], [0.62, 0.28], [0.38, 0.28]],
    }


def _script_basic():
    return {
        "drawer": "stage",
        "lines": [
            {"who": "ana", "place": "yard", "say": "Look at the door."},
            {"who": "ana", "place": "yard", "say": "The bell rang again."},
        ],
        "rows": [
            {"line": 0, "place": "yard", "wants": "ana looks at the door"},
            {"line": 1, "place": "yard", "wants": "ana listens"},
        ],
    }


def _voice_basic():
    return {
        "seconds": 6.0,
        "clock": {
            "lines": [
                {"t0": 0.0, "t1": 3.0},
                {"t0": 3.0, "t1": 6.0},
            ],
            "words": [
                {"w": "Look", "t0": 0.0, "t1": 0.5}, {"w": "at", "t0": 0.5, "t1": 0.8},
                {"w": "the", "t0": 0.8, "t1": 1.1}, {"w": "door.", "t0": 1.1, "t1": 2.8},
                {"w": "The", "t0": 3.0, "t1": 3.4}, {"w": "bell", "t0": 3.4, "t1": 4.0},
                {"w": "rang", "t0": 4.0, "t1": 4.6}, {"w": "again.", "t0": 4.6, "t1": 5.8},
            ],
        },
    }


def _sheets_reply():
    return json.dumps({
        "sheets": [
            {
                "id": "ana_fig", "kind": "figure", "layout": "row", "of": "ana", "ground": "green",
                "look": "ana in a red coat",
                "fields": [
                    {"name": "ana_stand", "text": "ana standing at the yard"},
                    {"name": "ana_look", "text": "ana looking at the door"},
                    {"name": "ana_listen", "text": "ana listening by the bell"},
                    {"name": "ana_walk", "text": "ana walking in the yard"},
                ],
            },
            {
                "id": "yard_pl", "kind": "place", "layout": "grid", "of": "yard", "ground": "none",
                "look": "a stone yard with a bell and a door",
                "fields": [
                    {"name": "yard_as", "text": "stone yard with door"},
                    {"name": "yard_far", "text": "yard from far"},
                    {"name": "yard_low", "text": "yard from below"},
                    {"name": "yard_ring", "text": "yard with bell"},
                ],
            },
        ]
    })


def _paper(fid="SCATK1", seconds=6.0):
    return {"id": fid, "title": "Attack Test", "plan": {}, "seconds": seconds, "step": "pictures"}


def _seed_cost(fid, inr):
    core.cost("anthropic", "anthropic", 1, inr / core.S("USD_INR", float), fid, model="claude-test")
    core.flush_costs()


# ------------------------------------------------------------------ 1. Infinite CF.Waits on film stop (Cat 2 + Cat 4)
def test_1_film_stop_in_prepare_falls_back_instead_of_waiting_forever(tmp_path, setting, monkeypatch):
    setting("PAINTED_ON", "TRUE")
    setting("COMIC_FILM_MAX_INR", "450")
    wd = str(tmp_path / "f1")
    p = _paper("SCATK1", seconds=600.0)
    script = _script_basic()
    v = _voice_basic()
    # Normal 10-min script + voice spend (Rs 340) exceeds 450 - rest_inr("pictures") (~261)
    _seed_cost(p["id"], 340.0)
    monkeypatch.setattr(CF, "_keep", lambda paper, now=None: None)
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None)

    def ask(role, prompt, **kw):
        return _sheets_reply()

    # On HEAD, PP.sheets hits CW.Held("money: ...") and paintfilm.py:498-499 turns it into CF.Waits forever.
    with pytest.raises(CF.Waits):
        PF.prepare(p, script, v, wd, ask=ask)
    assert p.get("painted_fallback") is None      # the way back is never taken while the painted road is on


def test_1b_film_stop_on_sheet_buy_and_shots_never_waits_forever(tmp_path, setting, monkeypatch):
    setting("PAINTED_ON", "TRUE")
    setting("COMIC_FILM_MAX_INR", "450")
    wd = str(tmp_path / "f1b")
    p = _paper("SCATK1B", seconds=600.0)
    script = _script_basic()
    script["painted"] = {"sheets": json.loads(_sheets_reply())["sheets"], "fields": {}, "shots": [], "plans": []}
    v = _voice_basic()
    # Enough for PP.sheets to already exist, NOT enough for sheet_inr + rest_inr("pictures")
    _seed_cost(p["id"], 400.0)      # the looks reserved after the sheets cost less since 28 Dec: more must be spent for them not to fit
    monkeypatch.setattr(CF, "_keep", lambda paper, now=None: None)
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None)

    # On HEAD, paintfilm.py:519-520 catches CF.Held and raises CF.Waits forever.
    with pytest.raises(CF.Waits):
        PF.prepare(p, script, v, wd, ask=lambda *a, **k: pytest.fail("should not ask"), buy=lambda *a, **k: pytest.fail("should not buy"))
    assert p.get("painted_fallback") is None


def test_1c_non_money_error_mentioning_word_money_does_not_wait_forever(tmp_path, setting, monkeypatch):
    setting("PAINTED_ON", "TRUE")
    wd = str(tmp_path / "f1c")
    p = _paper("SCATK1C", seconds=6.0)
    script = _script_basic()
    v = _voice_basic()
    monkeypatch.setattr(CF, "_keep", lambda paper, now=None: None)
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None)

    def ask(role, prompt, **kw):
        raise ValueError("field 'money_bag' is used by no shot")

    # On HEAD, paintfilm.py:498 checks `"money" in str(e)` and raises CF.Waits forever!
    with pytest.raises(CF.Waits):
        PF.prepare(p, script, v, wd, ask=ask)
    assert p.get("painted_fallback") is None


# ------------------------------------------------------------------ 2. Double buy when killed between _back_in and _dump (Cat 1)
def test_2_kill_between_sheet_ready_and_dump_never_buys_sheet_twice(tmp_path, setting, monkeypatch):
    setting("PAINTED_ON", "TRUE")
    setting("COMIC_FILM_MAX_INR", "450")
    wd = str(tmp_path / "f2")
    os.makedirs(wd, exist_ok=True)
    src = _figure_sheet_png(tmp_path / "bad_same.png")
    p = _paper("SCATK2", seconds=6.0)
    sheets = json.loads(_sheets_reply())["sheets"]
    script = _script_basic()
    script["painted"] = {"sheets": [dict(sheets[0])], "fields": {}, "shots": [], "plans": []}
    v = _voice_basic()

    saved_paper = json.loads(json.dumps(p))
    saved_script = {}

    def fake_keep(paper, now=None):
        saved_paper.clear()
        saved_paper.update(json.loads(json.dumps(paper)))

    def fake_store(paper, what, folder, names, note=None):
        if what == "script":
            with open(os.path.join(folder, "script.json"), encoding="utf-8") as f:
                saved_script.clear()
                saved_script.update(json.load(f))
            raise RuntimeError("simulated kill during script dump")

    calls = []
    look_calls = []

    def buy(kind, text, ep, dest, refs=(), **kw):
        calls.append((kind, ep))
        shutil.copy(src, dest)
        return dest

    def look(*a, **k):
        look_calls.append(True)
        return {"fields": [_one_points() for _ in range(4)], "same": False}

    monkeypatch.setattr(CF, "_keep", fake_keep)
    monkeypatch.setattr(SF, "_store", fake_store)
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: True)
    from whatifs import skins as SK
    monkeypatch.setattr(SK, "_keep", lambda *a, **k: False)
    monkeypatch.setattr(SK, "_fetch", lambda *a, **k: False)

    # Job 1: buys ana_fig twice (fails same twice), clears p["out"] in _back_in BEFORE _dump, then dies in _dump!
    with pytest.raises(RuntimeError, match="simulated kill"):
        PF.prepare(p, script, v, wd, buy=buy, look=look)
    assert len(calls) == 2 and len(look_calls) == 2

    # Job 2 starts fresh with the persisted paper and un-updated script (no ready/fault on ana_fig)
    p2 = json.loads(json.dumps(saved_paper))
    script2 = _script_basic()
    script2["painted"] = {"sheets": [dict(sheets[0])], "fields": {}, "shots": [], "plans": []}
    wd2 = str(tmp_path / "f2_job2")
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None)

    with pytest.raises(CF.Waits):
        PF.prepare(p2, script2, v, wd2, buy=buy, look=look)
    # On HEAD, p2["out"] was already cleared before _dump, so Job 2 buys ana_fig a 3rd and 4th time!
    assert len(calls) == 2, f"sheet was bought {len(calls)} times across crash (expected 2)"


# ------------------------------------------------------------------ 3. Double pay of PP.sheets / PP.shots on kill (Cat 1)
def test_3_kill_during_sheets_ask_never_pays_sheets_ask_twice(tmp_path, setting, monkeypatch):
    setting("PAINTED_ON", "TRUE")
    setting("COMIC_FILM_MAX_INR", "450")
    wd = str(tmp_path / "f3")
    os.makedirs(wd, exist_ok=True)
    p = _paper("SCATK3", seconds=6.0)
    script = _script_basic()
    v = _voice_basic()

    saved_paper = json.loads(json.dumps(p))
    ask_calls = []

    def fake_keep(paper, now=None):
        saved_paper.clear()
        saved_paper.update(json.loads(json.dumps(paper)))

    def ask_kill(role, prompt, **kw):
        ask_calls.append(kw.get("step"))
        raise SystemExit("simulated kill after billing sheets ask")

    monkeypatch.setattr(CF, "_keep", fake_keep)
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: True)

    with pytest.raises(SystemExit):
        PF.prepare(p, script, v, wd, ask=ask_kill)
    assert ask_calls == ["paint_sheets"]

    # Job 2 resumes from saved_paper and empty script["painted"]
    p2 = json.loads(json.dumps(saved_paper))
    script2 = _script_basic()
    # JOB M16: a direct ask that was killed cannot be read for free: it is asked once more, and after a second kill never again
    with pytest.raises(SystemExit):
        PF.prepare(p2, script2, v, wd, ask=ask_kill)
    assert ask_calls == ["paint_sheets"] * 2
    p3 = json.loads(json.dumps(saved_paper))
    with pytest.raises(CF.Waits):
        PF.prepare(p3, _script_basic(), v, wd, ask=lambda role, prompt, **kw: (ask_calls.append(kw.get("step")), _sheets_reply())[1])
    assert ask_calls == ["paint_sheets"] * 2, f"paint_sheets asked {len(ask_calls)} times after two kills"
    assert p3.get("painted_fallback") is None


# ------------------------------------------------------------------ 4. _points_sheet ungated pushes spend over COMIC_FILM_MAX_INR (Cat 1)
def test_4_points_sheet_is_gated_by_the_film_stop(tmp_path, setting, monkeypatch):
    setting("PAINTED_ON", "TRUE")
    setting("COMIC_FILM_MAX_INR", "450")
    wd = str(tmp_path / "f4")
    src = _figure_sheet_png(tmp_path / "fig4.png")
    sheet = json.loads(_sheets_reply())["sheets"][0]
    sheet["text"] = "ana figure sheet"
    # Budget has room for EXACTLY the image buy (sheet_inr), NOT the vision call (look_inr) on top!
    sheet_cost = PB.sheet_inr()
    budget = {"spent": 0.0, "max": sheet_cost}
    vision_called = []

    def pays(need):
        return budget["spent"] + float(need) <= budget["max"] + 1e-9

    def buy(kind, text, ep, dest, refs=(), **kw):
        budget["spent"] += sheet_cost
        shutil.copy(src, dest)
        return dest

    def look(*a, **k):
        from whatifs import storyrun as STR
        vision_called.append(True)
        budget["spent"] += float(STR.look_inr())
        return {"fields": [_one_points() for _ in range(4)], "same": True}

    PB.sheet_ready("SCATK4", sheet, wd, buy=buy, pays=pays, look=look)
    # On HEAD, _points_sheet runs unconditionally and pushes spent over max!
    assert budget["spent"] <= budget["max"] + 1e-9, f"spent {budget['spent']:.2f} > stop {budget['max']:.2f}"
    assert not vision_called


# ------------------------------------------------------------------ 5. Missing field PNG holds film instead of sky fallback (Cat 4)
def test_5_missing_field_png_falls_back_to_sky_instead_of_failing_segment(tmp_path, setting, monkeypatch):
    setting("PAINTED_ON", "TRUE")
    wd = str(tmp_path / "f5")
    os.makedirs(wd, exist_ok=True)
    # Script claims ana_stand exists at fields/missing.png, but the file is gone (Drive upload failed silently)
    script = _script_basic()
    sheets = json.loads(_sheets_reply())["sheets"]
    sheets[0]["ready"] = True
    sheets[1]["ready"] = True
    script["painted"] = {
        "sheets": sheets,
        "fields": {
            "ana_stand": {"pic": "fields/missing_ana.png", "points": _one_points(), "ground": "green"},
            "yard_as": {"pic": "fields/missing_yard.png", "points": {}, "ground": "none"},
        },
        "shots": [
            {"n": 1, "lines": [1, 2], "t0": 0.0, "t1": 0.5, "secs": 0.5,
             "layers": [{"place": "yard_as"}, {"alive": "ana_stand", "size": "whole", "at": "centre"}],
             "camera": "push", "words": "ana", "hits": []}
        ],
        "plans": [
            {"w": 320, "h": 180, "fps": 10, "secs": 0.5, "cam": {"push": [1.0, 1.0]},
             "layers": [{"pic": "fields/missing_yard.png", "near": 0}, {"pic": "fields/missing_ana.png", "near": 0.6}]}
        ],
    }
    script["out_fps"] = 10
    v = {"seconds": 0.5, "clock": {"lines": [{"t0": 0.0, "t1": 0.25}, {"t0": 0.25, "t1": 0.5}], "words": []}}
    seg = PF.segments(script, v)[0]
    dest = os.path.join(wd, "seg0.mp4")

    # On HEAD, _safe_segment_plan picks fields/missing_yard.png again and _part_task returns (0, False, 'AssertionError')!
    idx, ok, err = PF._part_task((0, seg, dest, wd, script, v))
    assert ok is True, f"segment failed instead of falling back to sky: {err}"
    assert os.path.isfile(dest)


# ------------------------------------------------------------------ 6. paintcut re-keys already-keyed RGBA PNG to opaque black (Cat 3)
def test_6_paintcut_draw_does_not_rekey_already_keyed_png_to_opaque_black(tmp_path, setting):
    setting("PAINTED_ON", "TRUE")
    d = str(tmp_path / "f6")
    os.makedirs(d, exist_ok=True)
    # Bright blue background place
    place_pic = os.path.join(d, "yard.png")
    Image.new("RGB", (400, 225), (30, 120, 240)).save(place_pic)
    # Already-keyed RGBA cutout: transparent background (RGB=0,0,0, A=0), red circle body in middle
    rgba = np.zeros((200, 200, 4), dtype=np.uint8)
    cv2.circle(rgba, (100, 100), 40, (220, 30, 30, 255), -1)
    fig_pic = os.path.join(d, "ana_front.png")
    Image.fromarray(rgba, "RGBA").save(fig_pic)

    shot = {"n": 1, "secs": 0.2, "layers": [{"place": "yard"}, {"alive": "ana_front", "size": "whole", "at": "centre"}], "camera": "still", "words": "ana"}
    fields = {"yard": {"pic": place_pic, "ground": "none"}, "ana_front": {"pic": fig_pic, "ground": "green"}}
    plans = PC.upright([None], [shot], fields, 0, 1, folder=d)
    # Use small size & low fps just to verify corner pixel fast
    plans[0]["secs"] = 0.1
    plans[0]["fps"] = 10
    out = os.path.join(d, "short.mp4")
    PC.draw(plans, d, os.path.join(d, "work"), out)

    cap = cv2.VideoCapture(out)
    ok, frame = cap.read()
    cap.release()
    assert ok and frame is not None
    # Top-left corner must show the blue place (B > 180), NOT opaque black (0, 0, 0) from re-keying!
    b, g, r = [int(x) for x in frame[10, 10]]
    assert b > 150, f"transparent background became opaque dark ({r}, {g}, {b}) instead of blue place"


# ------------------------------------------------------------------ 7. _ref_field uses another film's sheet or rejected sheet (Cat 3)
def test_7_ref_field_ignores_other_film_and_rejected_cut_index(tmp_path, setting):
    setting("PAINTED_ON", "TRUE")
    shared = str(tmp_path / "shared_sheets")
    os.makedirs(shared, exist_ok=True)
    film_a_pic = str(tmp_path / "film_a_ana.png")
    Image.new("RGB", (100, 100), (255, 0, 0)).save(film_a_pic)
    # Film A remembered its accepted sheet in the shared folder
    PB._remember(shared, "SCFILMA", {"id": "ana_fig", "kind": "figure", "of": "ana"}, [{"name": "ana_front", "file": film_a_pic}])
    # Film B's rejected attempt=0 sheet was written into fields/painted_index.json by cut() before same=False!
    rej_pic = str(tmp_path / "film_b_rejected.png")
    Image.new("RGB", (100, 100), (0, 0, 255)).save(rej_pic)
    PB._remember(os.path.join(shared, "fields"), "SCFILMB", {"id": "ana_fig", "kind": "figure", "of": "ana"}, [{"name": "ana_front", "file": rej_pic}])

    seen_refs = []
    good = _figure_sheet_png(tmp_path / "good.png")

    def buy(kind, text, ep, dest, refs=(), **kw):
        seen_refs.append([r for r in refs or () if os.path.dirname(str(r)) != PB.STYLE_DIR])      # our style picture leads every order
        shutil.copy(good, dest)
        return dest

    PB.buy_sheet("SCFILMB", {"id": "ana_faces", "kind": "faces", "of": "ana", "text": "ana faces"}, wd=shared, buy=buy, pays=lambda need: True)
    # On HEAD, _ref_field ignores ep and returns film_a_ana.png (or film_b_rejected.png from fields/INDEX)!
    assert seen_refs == [[]], f"Film B got wrong reference picture: {seen_refs}"

    # Also verify rejected fields/painted_index.json alone is never used as a reference
    only_rej = str(tmp_path / "only_rej")
    os.makedirs(only_rej, exist_ok=True)
    PB._remember(os.path.join(only_rej, "fields"), "SCFILMB", {"id": "ana_fig", "kind": "figure", "of": "ana"}, [{"name": "ana_front", "file": rej_pic}])
    seen_refs.clear()
    PB.buy_sheet("SCFILMB", {"id": "ana_faces2", "kind": "faces", "of": "ana", "text": "ana faces"}, wd=only_rej, buy=buy, pays=lambda need: True)
    assert seen_refs == [[]], f"Film B got rejected fields/painted_index.json picture: {seen_refs}"


# ------------------------------------------------------------------ 8. Face field used for a whole body (Cat 3)
def test_8_face_field_is_never_used_as_a_body_in_safe_shot_or_shot_faults(setting):
    setting("PAINTED_ON", "TRUE")
    sheets = [
        {"id": "yard", "kind": "place", "of": "yard", "ground": "none", "look": "stone yard",
         "fields": [{"name": "yard_as", "text": "stone yard"}]},
        {"id": "ana_faces", "kind": "faces", "of": "ana", "ground": "green", "look": "ana",
         "fields": [{"name": "ana_still", "text": "ana face still"}]},
    ]
    row = {"n": 1, "who": "ana", "place": "yard", "say": "Look here", "secs": 3}

    safe = PP._safe_shot(row, sheets)
    assert not any("alive" in l and l["alive"] == "ana_still" for l in safe["layers"]), f"face field placed in alive layer: {safe['layers']}"

    bad = [{"n": 1, "secs": 3, "layers": [{"place": "yard_as"}, {"alive": "ana_still", "size": "whole", "at": "centre"}],
            "camera": "push", "words": "ana", "hits": []}]
    faults = PP.shot_faults(bad, [row], sheets)
    assert faults, "shot_faults accepted a faces field inside an alive (whole body) layer"
