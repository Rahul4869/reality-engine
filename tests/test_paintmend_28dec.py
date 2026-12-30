"""MEND THE PAINTED LONG FILM (28 Dec): one clock, clock shots, cut views, clock hits, trimmed places, bought covers, a killed job kept. Offline fakes only."""
import copy, datetime as dt, json, os, subprocess
import numpy as np, pytest
from PIL import Image, ImageDraw
from whatifs import core

NOW = dt.datetime(2026, 12, 27, 9, 0, tzinfo=dt.timezone.utc)
GREEN, SKIN = (0, 255, 0), (240, 200, 160)
ANA_FIG = ["ana_stand", "ana_laugh", "ana_resist", "ana_down"]
BEN_FIG = ["ben_stand", "ben_rise", "ben_push", "ben_lean"]
ANA_FACE = ["ana_still", "ana_speaking", "ana_afraid", "ana_smug"]
DURS = [1.2, 1.2, 8.4, 1.2]          # two short lines, one line over 8 s, one short line: 12 s in all
FPS = 25


class Killed(BaseException):
    pass


@pytest.fixture(autouse=True)
def short_fixture_films(monkeypatch):
    """These films are 27 s long, all of it "the opening": one stand-in there holding a film is tested in test_painted_add_28dec, not here."""
    from whatifs import paintfilm as PF
    monkeypatch.setattr(PF, "SAFE_OPEN_S", 0.0)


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


def _sheet(sid, kind, of, look, names):
    return {"id": sid, "kind": kind, "of": of, "ground": "green" if kind != "place" else "none", "look": look,
            "fields": [{"name": n, "text": f"{n} shown plainly, from the side"} for n in names]}


GOOD_SHEETS = {"sheets": [
    _sheet("fig_ana", "figure", "ana", "Ana, a tall woman in a red coat with dark hair", ANA_FIG),
    _sheet("fig_ben", "figure", "ben", "Ben, a short man in a blue coat with light hair", BEN_FIG),
    _sheet("faces_ana", "faces", "ana", "Ana, a tall woman in a red coat with dark hair", ANA_FACE),
    _sheet("place_yard", "place", "yard", "A yard with a gate and warm light", ["yard_as", "yard_changed", "yard_below", "yard_far"]),
]}


def proof_lines():
    says = [
        ("Ana", "Ana sees the yard light glow", ""),
        ("Ben", "Ben laughs by the yard gate", ""),
        ("Ana", "Ana raises the bright lantern high over the yard", "slap"),
        ("Ben", "Ben waves toward the morning sky", ""),
    ]
    return [{"who": w, "say": s, "place": "yard", "seen": f"{s} in the yard", "size": "whole",
             **({"climax": True} if i == 2 else {})} for i, (w, s, _snd) in enumerate(says)]


def proof_clock(lines, durs=DURS):
    words, clock_lines, at = [], [], 0.0
    for l, dur in zip(lines, durs):
        ws = l["say"].split(); first = len(words)
        for j, w in enumerate(ws):
            words.append({"w": w, "t0": round(at + dur * j / len(ws), 3), "t1": round(at + dur * (j + 1) / len(ws), 3)})
        clock_lines.append({"first": first, "last": len(words) - 1, "who": l["who"]})
        at = round(at + dur, 3)
    return {"words": words, "lines": clock_lines}


def proof_v(lines):
    clock = proof_clock(lines)
    return {"seconds": round(sum(DURS), 3), "clock": clock, "units": []}


def script_of(lines):
    rows = []
    for i, l in enumerate(lines):
        who = l["who"] or "Ana"
        rows.append({"line": i, "word": 0, "kind": "pair", "place": "yard", "set": "yard", "light": "day",
                     "who": [{"person": who, "pose": "stand", "face": "calm", "at": [0.4, 0.9], "scale": 1.0}],
                     "camera": {"size": "whole", "on": "all", "move": "still"},
                     "sound": "slap" if i == 2 else "", "words": "",
                     "beats": [{"at": 0.5, "who": 0, "action": "hit"}] if i == 2 else [],
                     **({"climax": True} if l.get("climax") else {})})
    return {"drawer": "stage", "out_fps": FPS, "paper": {"people": [{"name": "Ana"}, {"name": "Ben"}]},
            "plan": {"title": "The Painted Yard", "wish": "a yard that glows", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return"},
            "lines": lines, "rows": rows, "chapters": [{"name": "part", "line": 0}]}


def _clock_reply(rows, sheets):
    """A good fake model's clock shots for one part: groups by code's own grouping, poses mostly, one cut shot, one clock hit."""
    from whatifs import paintplan as PP
    times = [(float(r["t0"]), float(r["t1"])) for r in rows]
    groups = PP._clock_groups(rows, times)
    fig, face = {"ana": ANA_FIG, "ben": BEN_FIG}, {"ana": ANA_FACE}
    out = []
    for gi, g in enumerate(groups):
        grows = [rows[i] for i in g["lines"]]
        who = next((str(r.get("who") or "").strip().lower() for r in grows if str(r.get("who") or "").strip()), "ana")
        if who not in fig:
            who = "ana"
        secs = round(float(g["t1"]) - float(g["t0"]), 3)
        layers = [{"place": "yard_as"}, {"poses": fig[who][:2], "when": [0, round(secs / 2, 3)]}]
        if who == "ana" and gi % 2 == 0:
            layers.append({"face": "ana_speaking", "speaks": True})
        hits = []
        if gi == 1:
            hits = [{"t": round(float(g["t0"]) + 0.5, 3), "what": "door_slam"}]
        shot = {"n": gi + 1, "lines": [int(rows[i]["line"]) if isinstance(rows[i].get("line"), int) and int(rows[i]["line"]) >= 1 else i + 1 for i in g["lines"]], "t0": float(g["t0"]), "t1": float(g["t1"]),
                "secs": secs, "layers": layers, "camera": ["push", "still", "slide", "pull"][gi % 4], "words": who, "hits": hits}
        if gi == 1 and secs >= 3.0:
            half = round(secs / 2, 3)
            shot["cuts"] = [
                {"secs": half, "layers": [{"place": "yard_as"}, {"poses": [fig[who][1], fig[who][2]], "when": [0, round(half / 2, 3)]}], "camera": "push", "size": "whole"},
                {"secs": round(secs - half, 3), "layers": [{"place": "yard_as"}, {"face": "ana_speaking", "speaks": False}], "camera": "still", "size": "face"}]
            shot["layers"] = shot["cuts"][0]["layers"]; shot["camera"] = "push"
        out.append(shot)
    return {"shots": out}


class FakePaintAsk:
    def __init__(self):
        self.calls, self.prompts, self.salt = [], [], 0

    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step=""):
        self.calls.append(step); self.prompts.append(prompt)
        if step == "paint_sheets":
            return copy.deepcopy(GOOD_SHEETS)
        if step == "paint_shots":
            self.salt += 1
            head = "THE SCRIPT LINES WITH THEIR TIMES (t0/t1 in film seconds)\n"
            if head in prompt:
                a = prompt.index(head) + len(head); b = prompt.index("\nTHE SHEETS\n", a)
                return _clock_reply(json.loads(prompt[a:b]), [])
            a = prompt.index("THE SCRIPT SHOTS\n") + len("THE SCRIPT SHOTS\n"); b = prompt.index("\nTHE SHEETS\n", a)
            rows = json.loads(prompt[a:b])
            return {"shots": [{"n": r["n"], "secs": float(r.get("secs") or 2.0),
                                "layers": [{"place": "yard_as"}, {"alive": "ana_stand", "size": "whole", "at": "centre"}],
                                "camera": "push", "words": r.get("who") or "", "hits": []} for r in rows]}
        raise AssertionError(f"unexpected paint ask {step}")

    def n(self, step):
        return self.calls.count(step)


def _figure(d, x0, y0, coat):
    d.rectangle([x0 + 150, y0 + 30, x0 + 250, y0 + 130], fill=SKIN, outline=(60, 40, 30), width=3)
    d.rectangle([x0 + 130, y0 + 120, x0 + 270, y0 + 200], fill=coat, outline=(60, 40, 30), width=3)
    d.rectangle([x0 + 160, y0 + 195, x0 + 240, y0 + 205], fill=(40, 60, 160))


def _faces(d, x0, y0):
    d.rectangle([x0 + 90, y0 + 15, x0 + 310, y0 + 210], fill=SKIN, outline=(60, 40, 30), width=3)
    d.rectangle([x0 + 60, y0 + 180, x0 + 340, y0 + 215], fill=(200, 40, 40))


def _place_field(d, x0, y0, w=400, h=225, rim=True):
    cols = [(220, 120, 60), (90, 160, 90), (200, 190, 120), (150, 90, 200), (240, 220, 90), (70, 110, 180)]
    for i, c in enumerate(cols):
        d.rectangle([x0 + (i % 3) * w // 3, y0 + (i // 3) * h // 2, x0 + (i % 3) * w // 3 + w // 3 - 1, y0 + (i // 3) * h // 2 + h // 2 - 1], fill=c)
    if rim:      # the seller's green ground and a black separator left at the field's rim
        d.rectangle([x0 + w - 4, y0, x0 + w - 1, y0 + h - 1], fill=GREEN)
        d.rectangle([x0, y0 + h - 3, x0 + w - 1, y0 + h - 1], fill=GREEN)
        d.rectangle([x0, y0, x0, y0 + h - 1], fill=(0, 0, 0))


def _figure_row(d, x0, coat):
    d.rectangle([x0 + 60, 80, x0 + 140, 180], fill=SKIN, outline=(60, 40, 30), width=3)
    d.rectangle([x0 + 45, 170, x0 + 155, 320], fill=coat, outline=(60, 40, 30), width=3)
    d.rectangle([x0 + 70, 315, x0 + 130, 325], fill=(40, 60, 160))


def paint_sheet(path, text):
    im = Image.new("RGB", (800, 450), GREEN)
    d = ImageDraw.Draw(im)
    boxes = [(0, 0), (400, 0), (0, 225), (400, 225)]
    if "place of yard" in text:
        for x0, y0 in boxes:
            _place_field(d, x0, y0)
    elif "faces of ana" in text:
        for x0, y0 in boxes:
            _faces(d, x0, y0)
    else:
        coat = (40, 60, 200) if "figure of ben" in text else (200, 40, 40)
        for i in range(4):
            _figure_row(d, i * 200, coat)
    im.save(path)
    return path


class FakeSeller:
    def __init__(self):
        self.calls = []

    def __call__(self, kind, text, ep, path, refs=(), **kw):
        self.calls.append({"kind": kind, "text": text, "refs": list(refs or ())})
        from whatifs import sellers as SL
        core.cost(SL.item(kind), "google", 1, 0.04, ep)
        paint_sheet(path, text)
        return path

    def n(self, needle):
        return sum(1 for c in self.calls if needle in c["text"])


def _points():
    return {"eyes": {"left": {"upper": [0.44, 0.34], "lower": [0.44, 0.40]},
                     "right": {"upper": [0.56, 0.34], "lower": [0.56, 0.40]}},
            "mouth": {"x0": 0.44, "y0": 0.47, "x1": 0.56, "y1": 0.53},
            "chest": [0.5, 0.72],
            "hair": [[0.40, 0.16], [0.60, 0.16], [0.62, 0.28], [0.38, 0.28]]}


def fake_vision(system, prompt, images, episode=None, **kw):
    if len(images) == 4:
        return {"fields": [_points() for _ in range(4)], "same": True}
    return _points()


def seed(fid, wd, script):
    from whatifs import comicfilm as CF, comicwrite as CW
    os.makedirs(wd, exist_ok=True)
    with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(script, f)
    p = {"id": fid, "idea": "idea-mend", "title": "The Painted Yard", "next": "", "step": "voice", "jobs": 1, "rounds": 0,
         "plan": dict(script["plan"]), "law": CW.law_marks(), "own_mend": True}
    CF._keep(p, NOW)
    return p


@pytest.fixture
def road(monkeypatch, setting, tmp_path):
    from whatifs import comicwrite as CW, models as M, sellers as SL
    setting("PAINTED_ON", "TRUE"); setting("LOUD_COVER_ON", "FALSE"); setting("COVER_PAINTED_ON", "FALSE")
    setting("CLICK_RULES_ON", "FALSE"); setting("VIEWER_ON", "FALSE"); setting("OWN_SCENES_ON", "FALSE")
    ask, seller = FakePaintAsk(), FakeSeller()
    monkeypatch.setattr(CW, "_door", ask); monkeypatch.setattr(SL, "buy", seller); monkeypatch.setattr(M, "ask_vision", fake_vision)
    return type("R", (), {"ask": ask, "seller": seller, "wd": str(tmp_path / "film"), "tmp": str(tmp_path)})()


def _prepared(road, fid="SCPMEND1"):
    from whatifs import paintfilm as PF
    lines = proof_lines(); script = script_of(lines); wd = road.wd
    p = seed(fid, wd, script)
    got = PF.prepare(p, script, proof_v(lines), wd)
    assert got is script and PF.is_painted(script)
    return p, script, wd


def _probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                          "-show_entries", "stream=nb_read_frames,width,height:format=duration",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True)
    d = json.loads(out.stdout)
    return d["streams"][0], float(d["format"]["duration"])


# ------------------------------------------------------------------ 1. two clocks
def test_files_equal_from_makers_v_and_machine_clock():
    from whatifs import paintfilm as PF
    lines = proof_lines(); clock = proof_clock(lines)
    shots = [{"n": 1, "lines": [1, 2], "t0": 0.0, "t1": 2.4}, {"n": 2, "lines": [3], "t0": 2.4, "t1": 6.6},
             {"n": 3, "lines": [3], "t0": 6.6, "t1": 10.8}, {"n": 4, "lines": [4], "t0": 10.8, "t1": 12.0}]
    script = {"out_fps": FPS, "lines": lines, "rows": script_of(lines)["rows"],
              "painted": {"shots": shots, "plans": [{"secs": 9.0, "layers": []}] * 4}}
    units = [{"line": i, "start": round(a + 0.3, 3), "end": round(b + 0.3, 3),
              "words": [{"w": "x", "s": round(a + 0.3, 3), "e": round(b + 0.3, 3)}]}
             for i, (a, b) in enumerate([(0, 1.2), (1.2, 2.4), (2.4, 10.8), (10.8, 12.0)])]
    makers = {"seconds": 12.3, "clock": clock, "units": units}
    machine = {"clock": clock, "seconds": 12.0}
    assert PF.shot_times(script, makers) == PF.shot_times(script, machine) == [(0.0, 2.4), (2.4, 6.6), (6.6, 10.8), (10.8, 12.0)]
    assert PF.files(script, makers) == PF.files(script, machine)
    assert [(s["from"], s["to"]) for s in PF.segments(script, makers)] == [(s["from"], s["to"]) for s in PF.segments(script, machine)]


# ------------------------------------------------------------------ 2. shots with the clock
def test_prepare_asks_shots_with_clock_and_groups_the_lines(road):
    from whatifs import paintfilm as PF
    p, script, wd = _prepared(road)
    assert any("THE SCRIPT LINES WITH THEIR TIMES" in pr for pr in road.ask.prompts)
    shots = script["painted"]["shots"]
    assert [s["lines"] for s in shots] == [[1, 2], [3], [3], [4]]
    assert [(s["t0"], s["t1"]) for s in shots] == [(0.0, 2.4), (2.4, 6.6), (6.6, 10.8), (10.8, 12.0)]
    assert len(script["painted"]["plans"]) == len(shots) == 4
    segs = PF.segments(script, proof_v(proof_lines()))
    assert sum(s["frames"] for s in segs) == round(12.0 * FPS)
    assert segs[0]["from"] == 0 and segs[-1]["to"] == round(12.0 * FPS)
    assert all(segs[i]["to"] == segs[i + 1]["from"] for i in range(len(segs) - 1))


# ------------------------------------------------------------------ 3. cuts are views
def test_where_the_pictures_move_the_views_of_one_place_are_one_act(road):
    from whatifs import paintfilm as PF
    p, script, wd = _prepared(road)
    plans = script["painted"]["plans"]; segs = [s for s in PF.segments(script, proof_v(proof_lines())) if s["shot"] == 1]
    assert isinstance(plans[1], dict) and plans[1]["secs"] == 4.2 and [s["frames"] for s in segs] == [105]


def test_a_cut_shot_is_a_list_of_view_plans_one_segment_a_view(road, setting):
    from whatifs import paintfilm as PF
    setting("PAINT_ALIVE_ON", "FALSE")      # 30 Dec 2026: cuts inside one place are the law of pictures that stand still
    p, script, wd = _prepared(road)
    plans = script["painted"]["plans"]
    assert isinstance(plans[1], list) and len(plans[1]) == 2
    assert [pl["secs"] for pl in plans[1]] == [2.1, 2.1]
    segs = [s for s in PF.segments(script, proof_v(proof_lines())) if s["shot"] == 1]
    assert len(segs) == 2 and [s["frames"] for s in segs] == [52, 53]      # the shot's 105 pictures split at its middle view-second
    assert [s["plan"]["secs"] for s in segs] == [2.1, 2.1]
    assert segs[0]["from"] - segs[0]["shot_from"] == 0 and segs[1]["from"] - segs[1]["shot_from"] == 0
    assert segs[0]["to"] == segs[1]["from"]


# ------------------------------------------------------------------ 4. hits in film seconds under "what"
def test_hits_read_what_in_film_seconds_and_drop_outside_with_a_log(monkeypatch):
    from whatifs import paintfilm as PF
    said = []
    monkeypatch.setattr(PF, "log", lambda *a, **kw: said.append(a[0] if a else ""))
    lines = proof_lines(); clock = proof_clock(lines)
    shots = [{"n": 1, "lines": [1, 2], "t0": 0.0, "t1": 2.4},
             {"n": 2, "lines": [3], "t0": 2.4, "t1": 6.6, "hits": [{"t": 2.9, "what": "slap"}, {"t": 1.0, "what": "thud"}]}]
    script = {"out_fps": FPS, "lines": lines, "rows": script_of(lines)["rows"],
              "painted": {"shots": shots, "plans": [{"secs": 2.4, "layers": []},
                                                      [{"secs": 2.1, "layers": [], "hits": [{"t": 2.9, "what": "slap"}]},
                                                       {"secs": 2.1, "layers": []}]]}}
    got = PF.hits(script, {"clock": clock, "seconds": 6.6})
    assert got.count((2.9, "slap")) == 1          # film seconds under "what", never added twice, never twice from two views
    assert all(name != "thud" for _t, name in got)
    assert any("outside" in line for line in said)


# ------------------------------------------------------------------ 5. the thin green line
def _place_sheet(path, rim_cols=3, rim_rows=2):
    im = Image.new("RGB", (400, 400), GREEN)
    d = ImageDraw.Draw(im)
    for x0, y0 in ((0, 0), (200, 0), (0, 200), (200, 200)):
        _place_field(d, x0, y0, w=200, h=200, rim=False)
        d.rectangle([x0 + 200 - rim_cols, y0, x0 + 199, y0 + 199], fill=GREEN)
        d.rectangle([x0, y0 + 200 - rim_rows, x0 + 199, y0 + 199], fill=GREEN)
        d.rectangle([x0, y0, x0, y0 + 199], fill=(0, 0, 0))
    im.save(path)
    return path


def _green_share(px):
    a = np.asarray(px, dtype=int)
    return float(((a[:, :, 1] - np.maximum(a[:, :, 0], a[:, :, 2]) > 70) & (a[:, :, 1] > 45)).mean())


def test_place_fields_are_trimmed_of_green_and_separator_rims(tmp_path, setting):
    from whatifs import paintbuy as PB
    _sheet = {"id": "place_yard", "kind": "place", "ground": "none", "layout": "grid",
              "fields": [{"name": n, "text": n} for n in ("yard_as", "yard_changed", "yard_below", "yard_far")]}
    _off = PB.cut(_place_sheet(str(tmp_path / "place_off.png"), rim_cols=8), _sheet, str(tmp_path / "off"), "SCPMEND")
    with Image.open(_off["fields"][0]["file"]) as im:
        assert _green_share(np.asarray(im.convert("RGB"))[:, -1:]) > 0.5      # PAINTED_ON FALSE: nothing is trimmed; a rim wider than the 4 pixels every field is cut inside (RULES 8) stays
    setting("PAINTED_ON", "TRUE")
    pic = _place_sheet(str(tmp_path / "place.png"))
    sheet = {"id": "place_yard", "kind": "place", "ground": "none", "layout": "grid",
             "fields": [{"name": n, "text": n} for n in ("yard_as", "yard_changed", "yard_below", "yard_far")]}
    out = PB.cut(pic, sheet, str(tmp_path / "fields"), "SCPMEND")
    assert out["ok"], out["faults"]
    for f in out["fields"]:
        with Image.open(f["file"]) as im:
            a = np.asarray(im.convert("RGB"))
        assert _green_share(a[:, -1:]) < 0.05 and _green_share(a[-1:, :]) < 0.05      # no green line at the rim (a line would be all of it)
        assert not np.all(a[:, 0] == 0) and not np.all(a[0, :] == GREEN)


def test_a_place_rim_over_two_percent_is_not_usable(tmp_path, setting):
    from whatifs import paintbuy as PB
    setting("PAINTED_ON", "TRUE")
    pic = _place_sheet(str(tmp_path / "place.png"), rim_cols=12)      # 12 of 200_> 2 percent a side
    sheet = {"id": "place_yard", "kind": "place", "ground": "none", "layout": "grid",
             "fields": [{"name": n, "text": n} for n in ("yard_as", "yard_changed", "yard_below", "yard_far")]}
    out = PB.cut(pic, sheet, str(tmp_path / "fields"), "SCPMEND")
    assert not out["ok"] and any("usable" in f for f in out["faults"] + [x for f in out["fields"] for x in f["faults"]])


def test_a_place_is_drawn_a_little_larger_than_the_frame(setting):
    from whatifs import paintplan as PP
    files = {"yard_as": {"pic": "yard_as.png", "ground": "none"}, "ana_stand": {"pic": "ana.png", "ground": "green", "eyes": []}}
    shot = {"n": 1, "secs": 2.0, "layers": [{"place": "yard_as"}, {"alive": "ana_stand", "size": "whole", "at": "centre"}], "camera": "still", "words": "Ana"}
    setting("PAINTED_ON", "TRUE")
    plan = PP.plan(shot, files)
    place = next(l for l in plan["layers"] if l.get("pic") == "yard_as.png")
    assert float(place.get("size") or 1) > 1.0
    setting("PAINTED_ON", "FALSE")      # with the cell off the plan is exactly as before
    assert next(l for l in PP.plan(shot, files)["layers"] if l.get("pic") == "yard_as.png") == {"pic": "yard_as.png", "near": 0, "fields": []}


# ------------------------------------------------------------------ 6. covers bought loud
def _loud_image(path):
    im = Image.new("RGB", (1280, 720), (200, 40, 200))
    d = ImageDraw.Draw(im)
    d.ellipse((440, 250, 700, 470), fill=(234, 150, 91)); d.ellipse((700, 280, 840, 450), fill=(255, 210, 63))
    im.save(path)
    return path


def _cover_script(wd):
    lines = proof_lines()
    face = os.path.join(wd, "ana_still.png")
    Image.new("RGB", (400, 225), SKIN).save(face)
    script = script_of(lines)
    script["painted"] = {"sheets": [{"id": "faces_ana", "kind": "faces", "of": "ana", "ready": True,
                                     "fields": [{"name": n, "text": n} for n in ANA_FACE]}],
                         "fields": {"ana_still": {"pic": "ana_still.png", "ground": "green"}},
                         "shots": [{"n": i + 1, "lines": [i + 1], "t0": float(sum(DURS[:i])), "t1": float(sum(DURS[:i + 1]))} for i in range(4)],
                         "plans": [{"secs": DURS[i], "layers": []} for i in range(4)]}
    return script, face


def _loud_rig(monkeypatch, tmp_path, mode="good"):
    from whatifs import comicfilm as CF, models as M, sellers as SL, setfilm as SF
    events, rows = [], {}
    monkeypatch.setattr(CF, "_pays", lambda p, what, need, after: events.append(("pays", what)))
    monkeypatch.setattr(CF, "_sent", lambda p, what: events.append(("sent", what)))
    monkeypatch.setattr(CF, "_back_in", lambda p: None)
    monkeypatch.setattr(CF, "_keep", lambda p, now=None: None)
    monkeypatch.setattr(SF, "_store", lambda p, what, wd, names, note=None: rows.update({what: {}}))
    monkeypatch.setattr(SF, "_rows", lambda p: dict(rows))

    def buy(kind, text, ep, path, refs=(), **kw):
        events.append(("buy", kind, text, list(refs or ())))
        if mode == "seller":
            raise RuntimeError("the seller is away (503)")
        _loud_image(path)
        return path

    def idea(moment, word, line):
        return {"moment": moment, "hero_does": "slamming the lantern down", "hero_face": "eyes wide, huge grin",
                "thing_giant": "the giant lantern", "other": "", "sky_and_colours": "electric blue sky",
                "word": word, "in_the_air": ["a flying spoon", "a spinning clock", "a bouncing teacup", "a frozen sausage"], "from_line": line}

    monkeypatch.setattr(SL, "buy", buy)
    monkeypatch.setattr(M, "ask", lambda *a, **kw: {"ideas": [idea("the lantern frozen over the yard", "FREEZE", 0),
                                                              idea("the gate bursting open", "", 1),
                                                              idea("the lantern crashing down", "CRASH", 2)]})

    def vision(system, prompt, images, episode=None, **kw):
        covers = []
        for m in __import__("re").finditer(r"^(\d+): word: (.*?); moment: (.*)$", prompt, __import__("re").M):
            word = m.group(2)
            covers.append({"n": int(m.group(1)), "hero": "yes", "fingers": "yes", "words": "" if word == "(none)" else word,
                           "only_words": "yes", "mark": "no", "realistic": "no", "seen": m.group(3), "tells": "yes", "scary": "no", "ugly": "no"})
        return {"covers": covers}

    monkeypatch.setattr(M, "ask_vision", vision)
    return events


def test_painted_covers_buy_loud_with_the_main_beings_face_sheet_as_reference(monkeypatch, setting, tmp_path):
    from whatifs import paintfilm as PF
    setting("PAINTED_ON", "TRUE"); setting("LOUD_COVER_ON", "TRUE")
    wd = str(tmp_path / "covers"); os.makedirs(wd)
    script, face = _cover_script(wd)
    events = _loud_rig(monkeypatch, tmp_path)
    p = {"id": "SCPMCOV1", "title": "The Painted Yard", "plan": dict(script["plan"]), "flags": {}}
    out = PF.covers(p, script, wd)
    buys = [e for e in events if e[0] == "buy"]
    assert buys and all(e[3] == [face] for e in buys) and all(os.path.isfile(e[3][0]) for e in buys)
    assert all("OUR CARTOON PEOPLE" in e[2] for e in buys)
    assert [e[0] for e in events].index("pays") < [e[0] for e in events].index("buy")     # inside the purse, asked first
    assert len(out) == 2 and all(os.path.isfile(c) for c in out)
    for c in out:
        with Image.open(c) as im:
            assert im.size == (1280, 720)


def test_painted_covers_fall_back_to_stills_and_say_so_when_the_seller_or_purse_refuses(monkeypatch, setting, tmp_path):
    from whatifs import comicfilm as CF, paintfilm as PF
    setting("PAINTED_ON", "TRUE"); setting("LOUD_COVER_ON", "TRUE")
    for mode in ("seller", "purse"):
        wd = str(tmp_path / mode); os.makedirs(wd)
        script, _face = _cover_script(wd)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=orange:s=1920x1080:r=25",
                        "-t", "13", "-c:v", "libx264", "-pix_fmt", "yuv420p", os.path.join(wd, "film.mp4")], check=True)
        with open(os.path.join(wd, "voice.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(proof_v(proof_lines()), f)
        events = _loud_rig(monkeypatch, tmp_path, mode="seller" if mode == "seller" else "good")
        if mode == "purse":
            monkeypatch.setattr(CF, "_pays", lambda p, what, need, after: (_ for _ in ()).throw(RuntimeError("money: the stop has no room")))
        said = []
        monkeypatch.setattr(PF, "log", lambda *a, **kw: said.append(a[0] if a else ""))
        p = {"id": "SCPMCOV" + mode.upper(), "title": "The Painted Yard", "plan": dict(script["plan"]), "flags": {}}
        out = PF.covers(p, script, wd)
        assert len(out) == 2 and all(os.path.isfile(c) for c in out)
        assert any("stills" in line and ("way back" in line or "fall" in line.lower()) for line in said), said


# ------------------------------------------------------------------ 7. killed in the middle
def test_killed_prepare_keeps_shots_and_plans_and_the_second_start_pays_nothing_twice(road, monkeypatch):
    from whatifs import paintfilm as PF
    lines = proof_lines(); script = script_of(lines); wd = road.wd
    p = seed("SCPMKILL", wd, script)
    orig_plan_for = PF._plan_for
    calls = {"n": 0}

    def dying(*a, **kw):
        calls["n"] += 1
        if calls["n"] == 3:
            raise Killed()
        return orig_plan_for(*a, **kw)

    monkeypatch.setattr(PF, "_plan_for", dying)
    with pytest.raises(Killed):
        PF.prepare(p, script, proof_v(lines), wd)
    kept = json.load(open(os.path.join(wd, "script.json")))["painted"]
    assert len(kept["shots"]) == 4 and len(kept["plans"]) == 2 and kept["fields"]
    paid = (road.ask.n("paint_sheets"), road.ask.n("paint_shots"),
            [road.seller.n(x) for x in ("figure of ana", "figure of ben", "faces of ana", "place of yard")])
    assert paid[0] == 1 and paid[2] == [1, 1, 1, 1]
    monkeypatch.setattr(PF, "_plan_for", orig_plan_for)
    got = PF.prepare(p, script, proof_v(lines), wd)
    assert got is script and len(script["painted"]["plans"]) == 4
    assert (road.ask.n("paint_sheets"), road.ask.n("paint_shots"),
            [road.seller.n(x) for x in ("figure of ana", "figure of ben", "faces of ana", "place of yard")]) == paid      # the second start pays nothing twice
    # killed drawing: the second film draws only what is missing
    orig_draw = PF._draw_segment
    drawn = []

    def dying_draw(seg, dest, wd_, voice=None):
        if drawn:
            raise Killed()
        drawn.append(seg["shot"])
        return orig_draw(seg, dest, wd_, voice)

    monkeypatch.setattr(PF, "_draw_segment", dying_draw)
    with pytest.raises(Killed):
        PF.film(p, script, proof_v(lines), wd)
    monkeypatch.setattr(PF, "_draw_segment", orig_draw)
    PF.film(p, script, proof_v(lines), wd)
    assert PF.LAST["kept"] == [0] and PF.LAST["drawn"] == list(range(1, len(PF.files(script, proof_v(lines)))))


# ------------------------------------------------------------------ proof
def test_proof_film_exact_length_no_green_rim_and_a_second_run_draws_nothing(road):
    from whatifs import paintfilm as PF
    from whatifs import comicshots as CS
    p, script, wd = _prepared(road, "SCPMPROOF")
    v = proof_v(proof_lines())
    silent = PF.film(p, script, v, wd)
    st, dur = _probe(silent)
    assert int(st["nb_read_frames"]) == round(12.0 * FPS) and abs(dur - 12.0) < 0.2
    machine = {"clock": v["clock"], "seconds": CS.end(v["clock"])}
    assert PF.files(script, v) == PF.files(script, machine)
    hits = PF.hits(script, v)
    assert (2.9, "door_slam") in hits
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "paintmend")
    os.makedirs(out, exist_ok=True)
    subprocess.run(["cp", silent, os.path.join(out, "film.mp4")], check=True)
    for i in range(12):
        at = 0.5 + i * (11.0 / 11)
        still = os.path.join(out, f"still{i + 1:02d}.png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at:.2f}", "-i", silent,
                        "-frames:v", "1", still], check=True)
        with Image.open(still) as im:
            a = np.asarray(im.convert("RGB"))
        assert _green_share(a[:, -2:]) < 0.5 and _green_share(a[-2:, :]) < 0.5, f"green rim on still {i + 1}"
    before = {n: os.path.getmtime(os.path.join(wd, "silent.mp4.scenes", n)) for n in PF.files(script, v)}
    PF.film(p, script, v, wd)
    assert PF.LAST["drawn"] == []
    assert all(os.path.getmtime(os.path.join(wd, "silent.mp4.scenes", n)) == m for n, m in before.items())
