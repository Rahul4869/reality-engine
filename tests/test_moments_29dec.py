"""Whole painted moments (pl148): a place sheet with moment true, beings painted inside the place, full style and being refs, shot rules and mends, stand-in exclusion, vision check, and a whole film through paintfilm.prepare."""
import copy, datetime as dt, importlib, json, os, shutil, sys, types
import numpy as np, pytest, soundfile as sf
from PIL import Image, ImageDraw
from whatifs import comicwrite as CW, core, paintbuy as PB, paintfilm as PF, paintplan as PP

NOW = dt.datetime(2026, 12, 29, 9, 0, tzinfo=dt.timezone.utc)
RATE, LINE_S = 8000, 2.0
GREEN, SKIN = (0, 255, 0), (240, 200, 160)
ANA_LOOK = "Ana, a tall woman in a red coat with dark hair"
BEN_LOOK = "Ben, a short man in a blue coat with light hair"
CARA_LOOK = "Cara, a quick girl in a yellow scarf"
ANA_FIG = ["ana_stand", "ana_laugh", "ana_resist", "ana_down"]
BEN_FIG = ["ben_stand", "ben_rise", "ben_push", "ben_lean"]
ANA_FACE = ["ana_still", "ana_speaking", "ana_afraid", "ana_smug"]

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


def _sheet(sid, kind, of, look, names, **extra):
    s = {"id": sid, "kind": kind, "of": of, "ground": "none" if kind == "place" else "green", "look": look,
         "fields": [{"name": n, "text": f"{n} shown at its peak, from the side"} for n in names]}
    s.update(extra)
    return s


def _moment(sid, of, beings, names):
    return _sheet(sid, "place", of, f"{of} in warm dusk light", names, layout="grid", moment=True, beings=list(beings))


def _grid_figure(path, coat=(200, 40, 40)):
    im = Image.new("RGB", (800, 450), GREEN)
    d = ImageDraw.Draw(im)
    for cx in (200, 600):
        for cy in (112, 337):
            d.rectangle([cx - 35, cy - 80, cx + 35, cy - 10], fill=SKIN, outline=(60, 40, 30), width=2)
            d.rectangle([cx - 50, cy - 15, cx + 50, cy + 75], fill=coat, outline=(60, 40, 30), width=2)
    im.save(path)
    return str(path)


def _place_grid(path):
    im = Image.new("RGB", (800, 450), (80, 100, 140))
    d = ImageDraw.Draw(im)
    cols = [(220, 120, 60), (90, 160, 90), (200, 190, 120), (150, 90, 200), (240, 220, 90), (70, 110, 180)]
    for x0, y0 in ((0, 0), (400, 0), (0, 225), (400, 225)):
        for i, c in enumerate(cols):
            d.rectangle([x0 + (i % 3) * 133, y0 + (i // 3) * 112, x0 + (i % 3) * 133 + 132, y0 + (i // 3) * 112 + 111], fill=c)
    im.save(path)
    return str(path)


def _figure_row(d, x0, coat):
    d.rectangle([x0 + 60, 80, x0 + 140, 180], fill=SKIN, outline=(60, 40, 30), width=3)
    d.rectangle([x0 + 45, 170, x0 + 155, 320], fill=coat, outline=(60, 40, 30), width=3)
    d.rectangle([x0 + 70, 315, x0 + 130, 325], fill=(40, 60, 160))


def _faces_grid(d, x0, y0):
    d.rectangle([x0 + 90, y0 + 15, x0 + 310, y0 + 210], fill=SKIN, outline=(60, 40, 30), width=3)
    d.rectangle([x0 + 60, y0 + 180, x0 + 340, y0 + 215], fill=(200, 40, 40))


def _one_points():
    return {"eyes": {"left": {"upper": [0.44, 0.34], "lower": [0.44, 0.40]},
                     "right": {"upper": [0.56, 0.34], "lower": [0.56, 0.40]}},
            "mouth": {"x0": 0.44, "y0": 0.47, "x1": 0.56, "y1": 0.53},
            "chest": [0.5, 0.72],
            "hair": [[0.40, 0.16], [0.60, 0.16], [0.62, 0.28], [0.38, 0.28]]}


def _look(same=True, moment_ok=True, moment_fault=""):
    calls = []
    def look(system, prompt, images, episode=None, **kw):
        calls.append({"prompt": prompt, "n": len(images)})
        if "MOMENT SHEET CHECK" in prompt:
            return {"ok": moment_ok, "fault": moment_fault}
        return {"fields": [_one_points() for _ in images], "same": same}
    look.calls = calls
    return look


def _purse():
    return CW.Purse("EP_MOM", spent=lambda ep: 0, keep=0, stop=10 ** 9)


# ------------------------------------------------------------------ Part 1: prompt at 0, cap, filtering
def test_prompt_byte_for_byte_at_zero_and_present_at_two(setting):
    assert core.DEFAULTS["PAINT_MOMENTS_MAX"][0] == "2"
    for power in (False, True):
        setting("PAINT_MOMENTS_MAX", "0")
        off = PP.sheets_system(power=power)
        setting("PAINT_MOMENTS_MAX", "2")
        got = PP.sheets_system(power=power)
        a = got.index("place with moment true = "); b = got.index("things = four single things", a)
        c = got.index('"moment": "true only'); d = got.index('"of": "the being or place name"', c)
        assert "At most 2 such sheets" in got[a:b] and '"beings":' in got[c:d]
        assert got[:a] + got[b:c] + got[d:] == off and "moment true" not in off      # at 0 byte for byte: only these two pieces come with the cell


def test_list_caps_at_two_and_filters_beings(setting):
    setting("PAINTED_ON", "TRUE")
    setting("PAINT_MOMENTS_MAX", "2")
    paper = [{"n": 1, "who": "ana", "place": "yard", "say": "Look at the yard.", "seen": "ana and ben in the yard"},
             {"n": 2, "who": "ben", "place": "yard", "say": "Run now.", "seen": "ben and cara in the yard"}]
    raw = {"sheets": [
        _sheet("fig_ana", "figure", "ana", ANA_LOOK, ANA_FIG, moment=True, beings=["ana"]),
        _sheet("fig_ben", "figure", "ben", BEN_LOOK, BEN_FIG),
        _sheet("faces_cara", "faces", "cara", CARA_LOOK, ["c1", "c2", "c3", "c4"]),
        _sheet("place_yard", "place", "yard", "A yard", ["yard_as", "yard_ch", "yard_lo", "yard_far"]),
        _moment("mom_none", "yard", ["ghost"], ["gn1", "gn2", "gn3", "gn4"]),
        _moment("mom_1", "yard", ["ana", "ghost", "ben", "cara"], ["m1a", "m1b", "m1c", "m1d"]),
        _moment("mom_2", "yard", ["ben"], ["m2a", "m2b", "m2c", "m2d"]),
        _moment("mom_3", "yard", ["ana", "ben"], ["m3a", "m3b", "m3c", "m3d"]),
    ]}
    out = PP._read_sheets(raw, paper)
    by = {s["id"]: s for s in out}
    assert "mom_3" not in by
    assert "moment" not in by["fig_ana"]
    assert "moment" not in by["mom_none"] and "beings" not in by["mom_none"]
    assert by["mom_1"]["moment"] is True and by["mom_1"]["beings"] == ["ana", "ben", "cara"]
    assert by["mom_1"]["looks"] == {"ana": ANA_LOOK, "ben": BEN_LOOK, "cara": CARA_LOOK}
    assert by["mom_1"]["ground"] == "none" and by["mom_1"]["layout"] == "grid"
    assert by["mom_2"]["moment"] is True and by["mom_2"]["beings"] == ["ben"]
    # three known beings kept, fourth dropped
    four = copy.deepcopy(raw)
    four["sheets"].append(_sheet("fig_dana", "figure", "dana", "Dana look", ["d1", "d2", "d3", "d4"]))
    four["sheets"][5]["beings"] = ["ana", "ben", "cara", "dana"]
    paper4 = paper + [{"n": 3, "who": "dana", "place": "yard", "say": "Wait.", "seen": "dana in the yard"}]
    out4 = PP._read_sheets(four, paper4)
    assert next(s for s in out4 if s["id"] == "mom_1")["beings"] == ["ana", "ben", "cara"]


# ------------------------------------------------------------------ Part 2: order()
def test_order_has_both_looks_full_style_and_no_two_states_line(setting):
    setting("PAINTED_ON", "TRUE")
    raw = [
        _sheet("fig_ana", "figure", "ana", ANA_LOOK, ANA_FIG),
        _sheet("fig_ben", "figure", "ben", BEN_LOOK, BEN_FIG),
        _moment("mom_1", "yard", ["ana", "ben"], ["m1a", "m1b", "m1c", "m1d"]),
    ]
    norm = PP._norm_sheets(raw)
    mom = next(s for s in norm if s["id"] == "mom_1")
    text = PP.order(mom)
    assert ANA_LOOK in text and BEN_LOOK in text
    assert "two states as neighbouring fields" not in text
    assert PP.PAINT_STYLE in text
    assert "nothing looks pasted on" in text and "border between two fields" in text
    plain = PP.order(_sheet("place_yard", "place", "yard", "A yard", ["y1", "y2", "y3", "y4"]))
    assert "two states as neighbouring fields" in plain and PP.PAINT_STYLE not in plain


# ------------------------------------------------------------------ Part 3: buy_sheet refs and people.jpg
def test_buy_sheet_moment_uses_people_style_and_available_being_refs(tmp_path):
    style_dir = tmp_path / "style"; style_dir.mkdir()
    (style_dir / "people.jpg").write_bytes(b"people")
    (style_dir / "place.jpg").write_bytes(b"place")
    old_dir = PB.STYLE_DIR
    PB.STYLE_DIR = str(style_dir)
    try:
        calls = []
        ana_src = _grid_figure(str(tmp_path / "ana.png"), (200, 40, 40))
        ben_src = _grid_figure(str(tmp_path / "ben.png"), (40, 60, 200))
        mom_src = _place_grid(str(tmp_path / "mom.png"))
        srcs = {"fig_ana": ana_src, "fig_ben": ben_src, "mom_1": mom_src, "mom_2": mom_src}

        def buy(kind, text, ep, path, refs=(), **kw):
            calls.append({"kind": kind, "text": text, "refs": list(refs or ())})
            src = next(v for k, v in srcs.items() if path.endswith(f"_{k}.png"))
            shutil.copy(src, path)
            return path

        wd = str(tmp_path / "w")
        ana = PB.sheet_ready("SCMOM1", _sheet("fig_ana", "figure", "ana", ANA_LOOK, ANA_FIG, layout="grid", text="ANA ORDER"), wd, buy=buy, pays=lambda n: True, look=_look(True))
        ben = PB.sheet_ready("SCMOM1", _sheet("fig_ben", "figure", "ben", BEN_LOOK, BEN_FIG, layout="grid", text="BEN ORDER"), wd, buy=buy, pays=lambda n: True, look=_look(True))
        assert ana["ready"] and ben["ready"]
        # moment sheet with Ana, Ben, and missing Cara
        mom_sheet = dict(_moment("mom_1", "yard", ["ana", "ben", "cara"], ["m1a", "m1b", "m1c", "m1d"]), text="THE MOMENT ORDER")
        got = PB.buy_sheet("SCMOM1", mom_sheet, wd, buy=buy, pays=lambda n: True)
        assert got
        c = calls[-1]
        assert os.path.basename(c["refs"][0]) == "people.jpg"
        assert c["refs"][1] == os.path.splitext(ana["fields"][0]["file"])[0] + ".shown.jpg"
        assert c["refs"][2] == os.path.splitext(ben["fields"][0]["file"])[0] + ".shown.jpg"
        assert len(c["refs"]) == 3
        assert "The second attached picture is ana: exactly this face, hair and clothes." in c["text"]
        assert "The third attached picture is ben: exactly this face, hair and clothes." in c["text"]
        assert "cara" not in c["text"]
        # moment sheet with only a missing being still proceeds with people.jpg alone
        mom2 = dict(_moment("mom_2", "yard", ["cara"], ["m2a", "m2b", "m2c", "m2d"]), text="THE MOMENT ORDER 2")
        assert PB.buy_sheet("SCMOM1", mom2, wd, buy=buy, pays=lambda n: True)
        assert [os.path.basename(r) for r in calls[-1]["refs"]] == ["people.jpg"]
    finally:
        PB.STYLE_DIR = old_dir


# ------------------------------------------------------------------ Part 4: shots prompt, check, mend, 1.8 s, stand-in
def test_shot_prompt_check_strip_cap_and_stand_in(setting):
    setting("PAINTED_ON", "TRUE")
    plain_place = _sheet("place_yard", "place", "yard", "A yard", ["yard_as", "yard_ch", "yard_lo", "yard_far"])
    fig_ana = _sheet("fig_ana", "figure", "ana", ANA_LOOK, ANA_FIG)
    mom = _moment("mom_1", "yard", ["ana"], ["m1a", "m1b", "m1c", "m1d"])
    sheets_no = [fig_ana, plain_place]
    sheets_yes = [fig_ana, plain_place, mom]
    assert "A moment field is a whole picture" not in PP.shots_system(sheets_no)
    assert "A moment field is a whole picture" in PP.shots_system(sheets_yes)

    # (b) a view whose place is a moment field acts
    paper = [{"n": 1, "who": "ana", "place": "yard", "say": "Ana watches.", "seen": "ana in yard"},
             {"n": 2, "who": "ana", "place": "yard", "say": "Ana strikes.", "seen": "ana strikes in yard"}]
    alone = [{"n": 1, "secs": 2.4, "layers": [{"place": "m1a"}], "camera": "push", "words": "ana", "hits": []}]
    assert not any("nothing acts or reacts" in f for f in PP.shot_faults(alone, paper[:1], sheets_yes))
    # (c) & (d) figure/face/thing stripped, 2.5 s cut trimmed to 1.8 s and excess given to neighbour, alone stays
    raw_shots = {"shots": [
        {"n": 1, "secs": 4.0, "cuts": [
            {"secs": 1.5, "size": "whole", "camera": "push", "layers": [{"place": "yard_as"}, {"alive": "ana_stand", "size": "whole", "at": "centre"}]},
            {"secs": 2.5, "size": "whole", "camera": "still", "layers": [{"place": "m1a"}, {"alive": "ana_stand", "size": "whole", "at": "centre"}, {"face": "ana_stand", "speaks": False}, {"piece": "bolts"}]},
        ], "layers": [{"place": "yard_as"}], "camera": "push", "words": "ana", "hits": []},
        {"n": 2, "secs": 2.6, "layers": [{"place": "m1b"}, {"alive": "ana_laugh", "size": "whole", "at": "centre"}], "camera": "pull", "words": "ana", "hits": []},
    ]}
    fake_ask = lambda role, prompt, system="", max_tokens=0, episode=None, step="": copy.deepcopy(raw_shots)
    got = PP.shots(paper, sheets_yes, _purse(), fake_ask)
    c0, c1 = got[0]["cuts"]
    assert c1["layers"] == [{"place": "m1a"}, {"piece": "bolts"}]
    assert c1["secs"] == pytest.approx(1.8) and c0["secs"] == pytest.approx(2.2)
    assert got[1]["layers"] == [{"place": "m1b"}] and got[1]["secs"] == pytest.approx(2.6)

    # (e) _safe_shot and paintfilm._stand_in never use a moment field as backdrop
    safe = PP._safe_shot(paper[0], [fig_ana, mom, plain_place])
    assert safe["layers"][0] == {"place": "yard_as"}
    safe_none = PP._safe_shot(paper[0], [fig_ana, mom])
    assert "place" not in safe_none["layers"][0]
    script = {"lines": [{"who": "ana", "place": "yard", "say": "a"}, {"who": "ana", "place": "yard", "say": "b"}],
              "rows": [{"line": 0, "place": "yard"}, {"line": 1, "place": "yard"}],
              "painted": {"sheets": sheets_yes, "safe": [1], "shots": [
                  {"n": 1, "secs": 1.8, "camera": "push", "layers": [{"place": "m1a"}, {"alive": "ana_stand", "size": "whole", "at": "centre"}]},
                  {"n": 2, "secs": 2.0, "camera": "push", "layers": [{"place": "yard_as"}]},
              ]}}
    assert PF._stand_in(script, paper, 1) is None      # the only neighbour is a moment: never its place left empty, never a cutout over it
    script["painted"]["shots"][0] = {"n": 1, "secs": 1.8, "camera": "push", "cuts": [
        {"secs": 1.0, "camera": "push", "layers": [{"place": "yard_lo"}, {"alive": "ana_stand", "size": "whole", "at": "centre"}]},
        {"secs": 0.8, "camera": "push", "layers": [{"place": "m1a"}]}]}
    stand = PF._stand_in(script, paper, 1)
    assert stand["layers"][0] == {"place": "yard_lo"} and any(k in stand["layers"][1] for k in ("alive", "poses"))


# ------------------------------------------------------------------ Part 5: moment vision check and failure costs only itself
def test_moment_vision_check_asks_for_beings_and_retries(tmp_path):
    mom_src = _place_grid(str(tmp_path / "mom.png"))
    calls = []
    def buy(kind, text, ep, path, refs=(), **kw):
        calls.append(text); shutil.copy(mom_src, path); return path
    look = _look(moment_ok=False, moment_fault="Ana is missing in field 2")
    mom = dict(_moment("mom_1", "yard", ["ana"], ["m1a", "m1b", "m1c", "m1d"]), text="THE MOMENT")
    rec = PB.sheet_ready("SCMOMV", mom, str(tmp_path / "w"), buy=buy, pays=lambda n: True, look=look)
    assert not rec["ready"] and "Ana is missing" in rec["fault"]
    assert len(calls) == 2 and "Ana is missing" in calls[1]
    assert len(look.calls) == 2
    assert "do not ask that nobody is in it" in look.calls[0]["prompt"]
    assert "ana" in look.calls[0]["prompt"] and "whole faces" in look.calls[0]["prompt"] and "five fingers" in look.calls[0]["prompt"]


# ------------------------------------------------------------------ Whole film through paintfilm.prepare
def _lines6():
    says = [
        ("Ana", "Ana sees the yard light glow", "whole"),
        ("Ben", "Ben pushes the yard gate wide", "whole"),
        ("Ana", "Ana strikes the bright lantern high", "whole"),
        ("Ben", "Ben steps back from the gate", "whole"),
        ("Ana", "Ana holds the calm yard gate", "whole"),
        ("Ben", "Ben waves toward the morning sky", "whole"),
    ]
    return [{"who": w, "say": s, "place": "yard", "seen": f"{s} in the yard", "size": z,
             **({"climax": True} if i == 2 else {})} for i, (w, s, z) in enumerate(says)]


def _script_of(lines):
    rows = [{"line": i, "word": 0, "kind": "pair", "place": "yard", "set": "yard", "light": "day",
             "who": [{"person": l["who"], "pose": "stand", "face": "calm", "at": [0.4, 0.9], "scale": 1.0}],
             "camera": {"size": l["size"], "on": "all", "move": "still"}, "sound": "", "words": "", "beats": [],
             **({"climax": True} if l.get("climax") else {})} for i, l in enumerate(lines)]
    return {"drawer": "stage", "paper": {"people": [{"name": "Ana"}, {"name": "Ben"}]},
            "plan": {"title": "Moment Film", "wish": "a yard", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return"},
            "lines": lines, "rows": rows, "chapters": [{"name": "part", "line": 0}]}


def _run_prepare(monkeypatch, setting, tmp_path, moment_ok=True):
    from whatifs import comicfilm as CF, comicwrite as CW, models as M, sellers as SL
    setting("PAINTED_ON", "TRUE"); setting("PAINT_MOMENTS_MAX", "2")
    setting("STAGE_OUT_FPS", "30"); setting("PICTURE_HALF_PRICE_ON", "FALSE")
    setting("MASTERS_ON", "FALSE"); setting("LOUD_COVER_ON", "FALSE")
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(CF, "SECONDS", (10.0, 30.0))

    lines = _lines6()
    script = _script_of(lines)
    wd = str(tmp_path / ("ok" if moment_ok else "fail"))
    os.makedirs(wd, exist_ok=True)
    with open(os.path.join(wd, "script.json"), "w", encoding="utf-8") as f:
        json.dump(script, f)
    p = {"id": "SCMFOK" if moment_ok else "SCMFFAIL", "idea": "i", "title": "Moment Film",
         "next": "", "step": "voice", "jobs": 1, "rounds": 0, "plan": dict(script["plan"]), "law": CW.law_marks(), "own_mend": True}
    CF._keep(p, NOW)
    clock = CF.plan_clock(lines)
    v = {"seconds": clock["words"][-1]["t1"], "clock": clock, "units": []}

    sheet_reply = {"sheets": [
        _sheet("fig_ana", "figure", "ana", ANA_LOOK, ANA_FIG, layout="row"),
        _sheet("fig_ben", "figure", "ben", BEN_LOOK, BEN_FIG, layout="row"),
        _sheet("faces_ana", "faces", "ana", ANA_LOOK, ANA_FACE, layout="grid"),
        _sheet("place_yard", "place", "yard", "A yard with a gate", ["yard_as", "yard_changed", "yard_below", "yard_far"], layout="grid"),
        _moment("mom_yard", "yard", ["ana", "ben"], ["mom_strike", "mom_gate", "mom_glow", "mom_end"]),
    ]}
    buy_order = []

    def ask(role, prompt, system="", max_tokens=0, episode=None, step=""):
        if step == "paint_sheets":
            return copy.deepcopy(sheet_reply)
        if step == "paint_shots":
            head = "THE SCRIPT LINES WITH THEIR TIMES (t0/t1 in film seconds)\n"
            a = prompt.index(head) + len(head); b = prompt.index("\nTHE SHEETS\n", a)
            rows = json.JSONDecoder().raw_decode(prompt, a)[0]
            sheets = json.JSONDecoder().raw_decode(prompt, b + len("\nTHE SHEETS\n"))[0]
            has_mom = any(s.get("id") == "mom_yard" for s in sheets)
            groups = PP._clock_groups(rows, [(float(r["t0"]), float(r["t1"])) for r in rows])
            out = []
            for gi, g in enumerate(groups):
                secs = round(float(g["t1"]) - float(g["t0"]), 3)
                if gi == 1 and has_mom:
                    layers = [{"place": "mom_strike"}, {"alive": "ana_stand", "size": "whole", "at": "centre"}]
                else:
                    layers = [{"place": "yard_as"}, {"poses": ["ana_stand", "ana_laugh"], "when": [0, round(secs / 2, 3)]},
                              {"face": "ana_speaking", "speaks": False}]
                out.append({"n": gi + 1, "lines": [int(rows[i].get("line") or i + 1) for i in g["lines"]],
                            "t0": float(g["t0"]), "t1": float(g["t1"]), "secs": secs,
                            "layers": layers, "camera": ["push", "still", "slide"][gi % 3], "words": "ana", "hits": []})
            return {"shots": out}
        raise AssertionError(step)

    def buy(kind, text, ep, path, refs=(), **kw):
        buy_order.append((os.path.basename(path), [os.path.basename(str(r)) for r in refs], text))
        im = Image.new("RGB", (800, 450), GREEN)
        d = ImageDraw.Draw(im)
        if "mom_yard" in path or "place_yard" in path:
            _place_grid(path)
            return path
        if "faces_ana" in path:
            for x0, y0 in ((0, 0), (400, 0), (0, 225), (400, 225)):
                _faces_grid(d, x0, y0)
            im.save(path)
            return path
        coat = (40, 60, 200) if "fig_ben" in path else (200, 40, 40)
        for i in range(4):
            _figure_row(d, i * 200, coat)
        im.save(path)
        return path

    vision = _look(same=True, moment_ok=moment_ok, moment_fault="bad hands")
    monkeypatch.setattr(CW, "_door", ask)
    monkeypatch.setattr(SL, "buy", buy)
    monkeypatch.setattr(M, "ask_vision", vision)
    got = PF.prepare(p, script, v, wd)
    return got, v, buy_order


def test_whole_film_with_moment_sheet_reaches_segment_plan(monkeypatch, setting, tmp_path):
    got, v, buy_order = _run_prepare(monkeypatch, setting, tmp_path, moment_ok=True)
    assert got is not None and got["painted"]
    names = [name for name, _refs, _txt in buy_order]
    mom_idx = next(i for i, n in enumerate(names) if "mom_yard" in n)
    assert mom_idx > next(i for i, n in enumerate(names) if "fig_ana" in n)
    assert mom_idx > next(i for i, n in enumerate(names) if "fig_ben" in n)
    segs = PF.segments(got, v)
    mom_pics = [pic for s in segs for pic in PF._pics_of(s["plan"]) if "mom_strike" in pic]
    assert mom_pics, "moment field did not reach any segment plan"
    # cutout over mom_strike was stripped
    mom_seg = next(s for s in segs if any("mom_strike" in pic for pic in PF._pics_of(s["plan"])))
    assert len(mom_seg["plan"]["layers"]) == 1


def test_failed_moment_sheet_costs_film_nothing_and_missing_field_uses_plain_place(monkeypatch, setting, tmp_path):
    got, v, _buy_order = _run_prepare(monkeypatch, setting, tmp_path, moment_ok=False)
    assert got is not None and got["painted"]
    by = {s["id"]: s for s in got["painted"]["sheets"]}
    assert by["mom_yard"]["ready"] is False and by["place_yard"]["ready"] is True
    assert "mom_strike" not in got["painted"]["fields"]
    segs = PF.segments(got, v)
    assert segs and all("mom_strike" not in pic for s in segs for pic in PF._pics_of(s["plan"]))
    # A shot directly referencing the missing moment field falls back to the plain place
    files = PF._files(got["painted"]["fields"], got["painted"]["sheets"], str(tmp_path / "fail"))
    ready = [s for s in got["painted"]["sheets"] if s.get("ready")]
    bad_shot = {"n": 1, "secs": 2.0, "camera": "push", "layers": [{"place": "mom_strike"}]}
    plan = PF._plan_for({"n": 1, "who": "ana", "place": "yard"}, bad_shot, files, ready, 2.0, 30)
    assert plan is not None and any("yard_as" in pic for pic in PF._pics_of(plan))


def test_a_moment_keeps_the_newer_laws_and_is_never_swapped_or_lent(setting, tmp_path):
    from whatifs import paintcut as PC
    setting("PAINTED_ON", "TRUE")
    plain = _sheet("place_yard", "place", "yard", "A yard", ["yard_as", "yard_ch", "yard_lo", "yard_far"])
    mom = _moment("mom_1", "yard", ["ana"], ["m1a", "m1b", "m1c", "m1d"])
    sheets = [_sheet("fig_ana", "figure", "ana", ANA_LOOK, ANA_FIG), plain, mom]
    paper = [{"n": 1, "who": "ana", "place": "yard", "say": "Ana strikes.", "seen": "ana strikes in yard", "climax": True}]
    shot = [{"n": 1, "secs": 1.8, "layers": [{"place": "m1a"}], "camera": "push", "words": "ana", "hits": [], "feel": "awe", "whose": "ana"}]
    F = PP.shot_faults(shot, paper, sheets)
    assert not any("cause" in f or "quiet view" in f or "whose" in f for f in F), F
    assert not any("face close enough" in f for f in PP.look_faults(shot, sheets))
    # a moment field is never the reference of a plain place sheet, never another field's stand-in in the upright cut
    pics = {n: _place_grid(str(tmp_path / f"{n}.png")) for n in ("m1a", "m1b")}
    PB._remember(str(tmp_path), "EPX", mom, [{"name": "m1a", "file": pics["m1a"]}])
    assert PB._ref_field(str(tmp_path), plain, ep="EPX") is None
    small = str(tmp_path / "s.png"); Image.new("RGB", (640, 360), (90, 90, 90)).save(small)
    big = str(tmp_path / "b.png"); Image.new("RGB", (640, 364), (90, 90, 90)).save(big)
    fields = {"m_a": {"pic": small, "moment": True}, "m_b": {"pic": big, "moment": True}}
    with Image.open(PC._choose_place(small, "m_a", fields, None)) as im:
        assert im.height < 600      # the moment's own picture, only enlarged


def test_a_look_that_cannot_say_keeps_the_bought_moment(tmp_path):
    mom_src = _place_grid(str(tmp_path / "mom.png"))
    calls = []
    def buy(kind, text, ep, path, refs=(), **kw):
        calls.append(text); shutil.copy(mom_src, path); return path
    mom = dict(_moment("mom_1", "yard", ["ana"], ["m1a", "m1b", "m1c", "m1d"]), text="THE MOMENT")
    rec = PB.sheet_ready("SCMOMN", mom, str(tmp_path / "w"), buy=buy, pays=lambda n: True, look=lambda *a, **k: None)
    assert rec["ready"] and len(calls) == 1
