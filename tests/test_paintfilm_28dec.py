"""Painted film (28 Dec): a finished script becomes paintings that live, through comicfilm.make's painted road. Offline: fake paint asks, a fake seller painting sheets with PIL, a voice of tones. No key, no net."""
import copy, datetime as dt, json, os, subprocess, sys, types
import numpy as np, pytest, soundfile as sf
from PIL import Image, ImageDraw
from whatifs import core

NOW = dt.datetime(2026, 12, 26, 9, 0, tzinfo=dt.timezone.utc)
RATE = 8000
LINE_S = 2.0
GREEN, MAGENTA = (0, 255, 0), (255, 0, 255)
SKIN = (240, 200, 160)
ANA_FIG = ["ana_stand", "ana_laugh", "ana_resist", "ana_down"]
BEN_FIG = ["ben_stand", "ben_rise", "ben_push", "ben_lean"]
ANA_FACE = ["ana_still", "ana_speaking", "ana_afraid", "ana_smug"]


class Killed(BaseException):
    pass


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
    return {"id": sid, "kind": kind, "of": of, "ground": "green", "look": look,
            "fields": [{"name": n, "text": f"{n} shown plainly, from the side"} for n in names]}


GOOD_SHEETS = {"sheets": [
    _sheet("fig_ana", "figure", "ana", "Ana, a tall woman in a red coat with dark hair", ANA_FIG),
    _sheet("fig_ben", "figure", "ben", "Ben, a short man in a blue coat with light hair", BEN_FIG),
    _sheet("faces_ana", "faces", "ana", "Ana, a tall woman in a red coat with dark hair", ANA_FACE),
    _sheet("place_yard", "place", "yard", "A yard with a gate and warm light", ["yard_as", "yard_changed", "yard_below", "yard_far"]),
]}


def _figure_row(d, x0, coat):
    d.rectangle([x0 + 60, 80, x0 + 140, 180], fill=SKIN, outline=(60, 40, 30), width=3)
    d.rectangle([x0 + 45, 170, x0 + 155, 320], fill=coat, outline=(60, 40, 30), width=3)
    d.rectangle([x0 + 70, 315, x0 + 130, 325], fill=(40, 60, 160))


def _clock_shots(rows, sheets, salt):
    """Clock shots for the prompt's lines: code's own grouping (two short lines a shot), poses rotating by the call's salt (a re-ask differs), a face where the group names Ana, the script's two blows as hits."""
    from whatifs import paintplan as PP
    times = [(float(r["t0"]), float(r["t1"])) for r in rows]
    groups = PP._clock_groups(rows, times)
    figs, faces = {}, {}
    for s in sheets or []:
        names = [f["name"] for f in s.get("fields") or []]
        if s.get("kind") == "figure":
            figs[str(s.get("of") or "").lower()] = names
        elif s.get("kind") == "faces":
            faces[str(s.get("of") or "").lower()] = names
    out = []
    for gi, g in enumerate(groups):
        grows = [rows[i] for i in g["lines"]]
        who = next((str(r.get("who") or "").strip().lower() for r in grows if str(r.get("who") or "").strip()), "ana")
        secs = round(float(g["t1"]) - float(g["t0"]), 3)
        layers = [{"place": "yard_as"}]
        if who in figs:
            fig = figs[who]; k = (gi + salt) % len(fig)
            layers.append({"poses": [fig[k], fig[(k + 1) % len(fig)]], "when": [0, round(secs / 2, 3)]})
        else:
            layers.append({"piece": "sky"})
        blob = " ".join(str(r.get("who") or "") + " " + str(r.get("say") or "") + " " + str(r.get("seen") or "") for r in grows).lower()
        if "ana" in faces and "ana" in blob:
            layers.append({"face": faces["ana"][1] if len(faces["ana"]) > 1 else faces["ana"][0], "speaks": grows[0].get("who") == "Ana"})
        hits = []
        for r in grows:
            if r.get("n") == 2:
                hits.append({"t": round(float(r["t0"]) + 0.3, 3), "what": "table_bang"})
            if r.get("n") == 5:
                hits.append({"t": round(float(r["t0"]) + 0.3, 3), "what": "thud"})
        out.append({"n": gi + 1, "lines": [int(rows[i].get("line") or i + 1) for i in g["lines"]], "t0": float(g["t0"]), "t1": float(g["t1"]),
                    "secs": secs, "layers": layers, "camera": ["push", "still", "slide", "pull"][gi % 4], "words": who, "hits": hits})
    return {"shots": out}


def _shot_for(row, occ, salt, figs=None, faces=None):
    who = str(row.get("who") or "").strip().lower()
    being = who if who in ("ana", "ben") else "ana"
    owner = being if (figs or {}).get(being) else "ana"      # a being whose figure sheet is gone is shown by the other's fields
    k = occ.get(owner, 0)
    occ[owner] = k + 1
    fig = (figs or {}).get(owner) or (ANA_FIG if owner == "ana" else BEN_FIG)
    f1, f2 = fig[(k + salt) % len(fig)], fig[(k + salt + 1) % len(fig)]
    secs = float(row.get("secs") or 2.0)
    secs = round(min(7.0, max(1.5, secs)), 3)
    if row.get("size") == "face" and being == "ana" and (faces is None or "ana_speaking" in faces.get("ana", [])):
        occ[owner + ":last"] = "ana_speaking"
        return {"n": row["n"], "secs": secs, "layers": [{"place": "yard_as"}, {"face": "ana_speaking", "speaks": True}], "camera": "still", "words": row.get("who") or ""}
    if k % 2 == 1:
        occ[owner + ":last"] = f2
        return {"n": row["n"], "secs": secs, "layers": [{"place": "yard_as"}, {"poses": [f1, f2], "when": [0, round(secs / 2, 3)]}], "camera": "pull", "words": row.get("who") or ""}
    if occ.get(owner + ":last") == f1:      # an alive field already showing does not react: take the next field of this being
        f1 = fig[(k + salt + 1) % len(fig)]
    occ[owner + ":last"] = f1
    return {"n": row["n"], "secs": secs, "layers": [{"place": "yard_as"}, {"alive": f1, "size": "whole", "at": "centre"}], "camera": "push", "words": row.get("who") or ""}


class FakePaintAsk:
    """paintplan's two asks, faked: sheets as written, shots built from the paper it is shown (a new salt each call, so a re-ask differs)."""
    def __init__(self):
        self.calls = []
        self.mends = []
        self.salt = 0

    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step=""):
        self.calls.append(step)
        if "\nMEND THESE SHOTS" in prompt:
            self.mends.append(prompt.split("\nMEND THESE SHOTS")[1].split("\n")[1:])      # the faults it was sent back for
        if step == "paint_sheets":
            return copy.deepcopy(GOOD_SHEETS)
        if step == "paint_shots":
            head = "THE SCRIPT LINES WITH THEIR TIMES (t0/t1 in film seconds)\n"
            if head in prompt:
                a = prompt.index(head) + len(head); b = prompt.index("\nTHE SHEETS\n", a)
                rows = json.JSONDecoder().raw_decode(prompt, a)[0]      # a later part carries the last two shots too
                sheets = json.loads(prompt[b + len("\nTHE SHEETS\n"):].split("\nYOUR SHOTS")[0].split("\nMEND")[0])
                salt = self.salt; self.salt += 1
                return _clock_shots(rows, sheets, salt)
            a = prompt.index("THE SCRIPT SHOTS\n") + len("THE SCRIPT SHOTS\n")
            b = prompt.index("\nTHE SHEETS\n", a)
            rows = json.loads(prompt[a:b])
            sheets = json.loads(prompt[b + len("\nTHE SHEETS\n"):].split("\nYOUR SHOTS")[0].split("\nMEND")[0]) if "\nTHE SHEETS\n" in prompt[b:] else []
            figs, faces = {}, {}
            for s in sheets or []:
                names = [f["name"] for f in s.get("fields") or []]
                if s.get("kind") == "figure":
                    figs[str(s.get("of") or "").lower()] = names
                elif s.get("kind") == "faces":
                    faces[str(s.get("of") or "").lower()] = names
            occ, salt = {}, self.salt
            self.salt += 1
            return {"shots": [_shot_for(r, occ, salt, figs, faces) for r in rows]}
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


def _place_field(d, x0, y0):
    cols = [(220, 120, 60), (90, 160, 90), (200, 190, 120), (150, 90, 200), (240, 220, 90), (70, 110, 180)]
    for i, c in enumerate(cols):
        d.rectangle([x0 + (i % 3) * 133, y0 + (i // 3) * 112, x0 + (i % 3) * 133 + 132, y0 + (i // 3) * 112 + 111], fill=c)


def paint_sheet(path, text, bad=()):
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
        for i in range(4):      # a figure sheet is one row of four tall fields (paintplan's layout row), not a 2x2 grid
            _figure_row(d, i * 200, coat)
        if ("figure of ana" in text and "ana" in bad) or ("figure of ben" in text and "ben" in bad):
            d.rectangle([330, 20, 470, 430], fill=(30, 30, 200))      # half a side across the seam: the field edge check fails, on the second order too (a torn end under a third of the side fades out there)
    im.save(path)
    return path


class FakeSeller:
    def __init__(self, bad=(), die_on=None):
        self.calls, self.bad, self.die_on, self.dead = [], set(bad), die_on, False

    def __call__(self, kind, text, ep, path, refs=(), **kw):
        self.calls.append(text)
        from whatifs import sellers as SL
        core.cost(SL.item(kind), "google", 1, 0.04, ep)
        if self.die_on is not None and len(self.calls) == self.die_on and not self.dead:
            self.dead = True
            raise Killed()
        paint_sheet(path, text, self.bad)
        return path

    def n(self, needle):
        return sum(1 for t in self.calls if needle in t)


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


def lines9():
    says = [
        ("Ana", "Ana sees the yard light glow", "whole"),
        ("Ben", "Ben laughs by the yard gate", "whole"),
        ("Ana", "Ana speaks softly to Ben", "face"),
        ("Ben", "Ben pushes the yard gate wide", "whole"),
        ("Ana", "Ana raises the bright lantern high", "whole"),
        ("Ben", "Ben steps back from the gate", "whole"),
        ("", "The yard rests under warm light", "whole"),
        ("Ana", "Ana smiles at the quiet yard", "whole"),
        ("Ben", "Ben waves toward the morning sky", "whole"),
    ]
    return [{"who": w, "say": s, "place": "yard", "seen": f"{s} in the yard", "size": z,
             **({"climax": True} if i == 4 else {})} for i, (w, s, z) in enumerate(says)]


def script_of(lines):
    rows = []
    for i, l in enumerate(lines):
        who = l["who"] or "Ana"
        rows.append({"line": i, "word": 0, "kind": "pair", "place": "yard", "set": "yard", "light": "day",
                     "who": [{"person": who, "pose": "stand", "face": "calm", "at": [0.4, 0.9], "scale": 1.0}],
                     "camera": {"size": l.get("size") or "whole", "on": "all", "move": "still"},
                     "sound": "slap" if i == 1 else ("thud" if i == 4 else ""), "words": "",
                     "beats": [{"at": 0.5, "who": 0, "action": "hit"}] if i in (1, 4) else [],
                     **({"climax": True} if l.get("climax") else {})})
    return {"drawer": "stage", "paper": {"people": [{"name": "Ana"}, {"name": "Ben"}]},
            "plan": {"title": "The Painted Yard", "wish": "a yard that glows", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return"},
            "lines": lines, "rows": rows, "chapters": [{"name": "part", "line": 0}]}


def fake_speak(st, ep, wd):
    beats = st["beats"]
    amps = [0.35, 0.08, 0.30, 0.35, 0.08, 0.30, 0.20, 0.35, 0.30]
    parts, units = [], []
    for k, b in enumerate(beats):
        say = b["lines"][0]["say"]
        n = int(LINE_S * RATE)
        t = np.arange(n) / RATE
        voice = np.zeros(n, np.float32)
        on = int(1.6 * RATE)
        voice[:on] = (amps[k % len(amps)] * np.sin(2 * np.pi * (260 + 30 * (k % 3)) * t[:on])).astype(np.float32)
        parts.append(voice)
        words = say.split()
        units.append({"text": say, "start": k * LINE_S, "end": k * LINE_S + 1.6,
                      "words": [{"w": w, "s": round(k * LINE_S + j * 0.4, 3), "e": round(k * LINE_S + j * 0.4 + 0.35, 3)} for j, w in enumerate(words)]})
    os.makedirs(wd, exist_ok=True)
    wav = os.path.join(wd, "voice.wav")
    sf.write(wav, np.concatenate(parts), RATE)
    core.cost("voice", "eleven", 1, 0.01, f"{ep}|short")
    return {"wav": wav, "seconds": len(beats) * LINE_S, "timeline": {"units": units}}


def seed(fid, wd, script):
    from whatifs import comicfilm as CF, comicwrite as CW
    os.makedirs(wd, exist_ok=True)
    with open(os.path.join(wd, "script.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(script, f)
    p = {"id": fid, "idea": "idea-paint", "title": "The Painted Yard", "next": "", "step": "voice", "jobs": 1, "rounds": 0,
         "plan": dict(script["plan"]), "law": CW.law_marks(), "own_mend": True}
    CF._keep(p, NOW)
    return p


@pytest.fixture
def road(monkeypatch, setting, tmp_path):
    from whatifs import builds as BLD, comicfilm as CF, comicwrite as CW, models as M, paintfilm as PF, sellers as SL, stagejob as SJ, storyvoice as SV
    setting("PAINTED_ON", "TRUE"); setting("STAGE_OUT_FPS", "30"); setting("STAGE_ROAD", "machines")
    setting("CLICK_RULES_ON", "FALSE"); setting("LOUD_COVER_ON", "FALSE"); setting("COVER_PAINTED_ON", "FALSE")
    setting("VIEWER_ON", "FALSE"); setting("OWN_SCENES_ON", "FALSE"); setting("COMIC_DRAWER", "stage")
    import importlib; importlib.import_module("whatifs.comiccheck")      # its LENGTH_S is read from SECONDS at import: it must be read before this fixture makes the film short (test_job89 saw 13 to 32 s)
    monkeypatch.setattr(CF, "SECONDS", (15.0, 30.0))
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "work"))
    ask, seller = FakePaintAsk(), FakeSeller()
    monkeypatch.setattr(CW, "_door", ask)
    monkeypatch.setattr(SL, "buy", seller)
    monkeypatch.setattr(M, "ask_vision", fake_vision)
    monkeypatch.setattr(SV, "speak", fake_speak)
    monkeypatch.setattr(CF, "music", lambda mood, n, name: np.zeros(n))
    dispatched = []

    def dispatch(workflow, inputs=None, **kw):
        dispatched.append((workflow, dict(inputs or {})))
        if workflow == "stage.yml":
            for k in range(4):
                SJ.part((inputs or {}).get("film"), k, now=NOW)
        return True

    monkeypatch.setattr(BLD, "dispatch", dispatch)
    cc = types.ModuleType("whatifs.comiccheck")
    import importlib
    real = importlib.import_module("whatifs.comiccheck"); cc.stills_inr, cc.watch_inr = real.stills_inr, real.watch_inr      # the real prices: the stand-in judges, it does not price
    cc.look_room, cc._watch_room_cost = real.look_room, real._watch_room_cost      # the real look-room rule: a look's room from what is left of the film
    cc.WHOLE_ROOM_TOK, cc.ROOM_MIN_TOK = real.WHOLE_ROOM_TOK, real.ROOM_MIN_TOK
    cc.verdict = lambda rec, path=None: ("pass", {"why": "", "faults": [], "mend": [], "not_checked": []})
    cc.alike = lambda row, last: []
    monkeypatch.setitem(sys.modules, "whatifs.comiccheck", cc)
    import whatifs
    monkeypatch.setattr(whatifs, "comiccheck", cc, raising=False)
    from whatifs import publicdoor as DOOR
    monkeypatch.setattr(DOOR, "verdict", lambda fid: ("pass", {}))
    return types.SimpleNamespace(ask=ask, seller=seller, dispatched=dispatched, wd=str(tmp_path / "film"))


def _probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                          "-show_entries", "stream=nb_read_frames,width,height,r_frame_rate:format=duration",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True)
    d = json.loads(out.stdout)
    return d["streams"][0], float(d["format"]["duration"])


# ------------------------------------------------------------------ the whole painted road
def test_painted_film_through_make(road):
    from whatifs import comicfilm as CF, paintfilm as PF
    p = seed("SCPFMAIN", road.wd, script_of(lines9()))
    with pytest.raises(CF.Waits):
        CF.make(p, road.wd, NOW, have={"script": {}})          # the machines are asked for the shots
    assert road.dispatched and road.dispatched[0][0] == "stage.yml"
    assert road.ask.n("paint_sheets") == 1 and road.ask.n("paint_shots") == 2      # the shots, and the one mend the cause law asks (29 Dec: asked once, then a note)
    assert len(road.ask.mends) == 1 and all("(cause)" in f for f in road.ask.mends[0] if f.startswith("shot "))
    assert [road.seller.n(x) for x in ("figure of ana", "figure of ben", "faces of ana", "place of yard")] == [1, 1, 1, 1]
    row = CF.make(p, road.wd, NOW)                            # the next job joins what the machines kept
    assert row and row["id"] == "SCPFMAIN"
    silent, film = os.path.join(road.wd, "silent.mp4"), os.path.join(road.wd, "film.mp4")
    assert os.path.isfile(silent) and os.path.isfile(film)
    st, dur = _probe(silent)
    assert int(st["width"]) == 1920 and int(st["height"]) == 1080
    corner = os.path.join(road.wd, "corner.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1.0", "-i", silent, "-frames:v", "1", corner], check=True)
    with Image.open(corner) as im:
        assert im.convert("RGB").getpixel((30, 30)) != (0, 0, 0)      # the place stands behind the figure (its ground is not opaque black)
    script = json.load(open(os.path.join(road.wd, "script.json")))
    painted = script["painted"]
    covered = [ln for s in painted["shots"] for ln in s["lines"]]
    assert set(painted) >= {"sheets", "fields", "shots", "plans"} and sorted(covered) == list(range(1, 10)) and len(painted["plans"]) == len(painted["shots"])
    assert all(f["pic"] and os.path.isfile(os.path.join(road.wd, f["pic"])) for f in painted["fields"].values())
    v = json.load(open(os.path.join(road.wd, "voice.json")))
    end_s = PF.shot_times(script, v)[-1][1]
    end_s = PF.whole(script, v)["seconds"] if PF.tail_to(script) else end_s      # 1 Jan 2027: a long film lives on six seconds after its last word
    assert int(st["nb_read_frames"]) == round(end_s * 30) and abs(dur - end_s) < 0.2
    segs = PF.segments(script, v)
    assert sorted({s["shot"] for s in segs}) == list(range(len(painted["shots"])))     # every shot has its segment(s)
    assert sum(s["frames"] for s in segs) == round(end_s * 30)                         # the cuts partition the film to the picture
    rec = json.load(open(os.path.join(road.wd, "comic.json")))
    assert rec.get("drawer") == "painted" and "lacks" not in rec and rec["painted"]["shots"] == len(painted["shots"])
    assert any(n == "table_bang" for _t, n in rec["sounds"]) and any(n == "thud" for _t, n in rec["sounds"])   # the shots' hits in the bed
    climax_shot = next(i for i, s in enumerate(painted["shots"]) if 5 in s["lines"])
    assert PF.strongest(script, v) == climax_shot                                      # the climax line's shot
    for k in (1, 2):
        cover = os.path.join(road.wd, f"cover{k}.jpg")
        assert os.path.isfile(cover)
        with Image.open(cover) as im:
            assert im.size == (1920, 1080)                                         # a still at full size, never a stage drawing
    names = PF.files(script, v)
    drawn_before = {n: os.path.getmtime(os.path.join(road.wd, "silent.mp4.scenes", n)) for n in names}
    again = PF.film(p, script, v, road.wd)
    assert again == silent and PF.LAST["drawn"] == []                              # a second run draws nothing anew
    assert all(os.path.getmtime(os.path.join(road.wd, "silent.mp4.scenes", f)) == m for f, m in drawn_before.items())
    # leave the film and eight stills for a human
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "out", "paintfilm")
    os.makedirs(out, exist_ok=True)
    subprocess.run(["cp", film, os.path.join(out, "film.mp4")], check=True)
    for i in range(8):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{1.0 + i * 2.1:.2f}", "-i", film,
                        "-frames:v", "1", os.path.join(out, f"still{i + 1}.png")], check=True)


# ------------------------------------------------------------------ a killed job pays nothing twice
def _unit_v(lines):
    from whatifs import comicfilm as CF
    clock = CF.plan_clock(lines)
    sec = clock["words"][-1]["t1"] if clock["words"] else 0.0
    return {"seconds": sec, "clock": clock, "units": []}


def test_killed_in_a_sheet_buy_is_not_bought_again(road, monkeypatch, tmp_path):
    from whatifs import comicfilm as CF, comicwrite as CW, models as M, paintfilm as PF, sellers as SL
    lines = lines9()
    script = script_of(lines)
    wd = str(tmp_path / "killed")
    p = seed("SCPFKILL", wd, script)
    ask = FakePaintAsk()
    seller = FakeSeller(die_on=2)                       # dies in the second sheet's buy, after booking it
    monkeypatch.setattr(CW, "_door", ask); monkeypatch.setattr(SL, "buy", seller); monkeypatch.setattr(M, "ask_vision", fake_vision)
    v = _unit_v(lines)
    with pytest.raises(Killed):
        PF.prepare(p, script, v, wd)
    assert seller.n("figure of ben") == 1 and ask.n("paint_sheets") == 1
    kept = json.load(open(os.path.join(wd, "script.json")))
    assert kept["painted"] and kept["painted"]["fields"]                     # the first sheet was kept at once
    seller.die_on = None
    got = PF.prepare(p, script, v, wd)                                       # the next job goes on from there
    assert got is script and script["painted"] and len(script["painted"]["plans"]) == len(script["painted"]["shots"])
    assert sorted(ln for s in script["painted"]["shots"] for ln in s["lines"]) == list(range(1, 10))
    assert seller.n("figure of ana") == 1 and seller.n("figure of ben") == 1  # neither sheet is paid twice
    assert ask.n("paint_sheets") == 1 and ask.n("paint_shots") == 2      # one ask and the one cause mend: the killed job bought no shots, the next job buys them once
    assert len(ask.mends) == 1 and all("(cause)" in f for f in ask.mends[0] if f.startswith("shot "))


# ------------------------------------------------------------------ the way back
@pytest.mark.parametrize("bad", [{"ana"}, {"ana", "ben"}])
def test_a_sheet_with_two_spoilt_pictures_carries_the_film_and_the_way_back_is_never_taken(road, monkeypatch, tmp_path, bad):
    from whatifs import comicfilm as CF, comicwrite as CW, models as M, paintfilm as PF, sellers as SL
    lines = lines9()
    script = script_of(lines)
    wd = str(tmp_path / ("back" + "".join(sorted(bad))))
    p = seed("SCPF" + "".join(sorted(bad)).upper(), wd, script)
    ask, seller = FakePaintAsk(), FakeSeller(bad=bad)
    monkeypatch.setattr(CW, "_door", ask); monkeypatch.setattr(SL, "buy", seller); monkeypatch.setattr(M, "ask_vision", fake_vision)
    PF.prepare(p, script, _unit_v(lines), wd)       # K83: pictures that cannot be cut are left out, the others of that sheet carry the film: it waits for nothing
    assert p.get("painted_fallback") is None        # the way back is never taken while the painted road is on
    assert isinstance(script.get("painted"), dict)   # the partial painted plan stays, never the stage way


# ------------------------------------------------------------------ FALSE changes nothing; TRUE counts the painted lines
def test_false_changes_no_byte_of_price_or_script(road, setting):
    from whatifs import comicfilm as CF, costguard as CG, paintfilm as PF
    setting("PAINTED_ON", "FALSE")
    p = {"id": "SCPF0", "flags": {}, "seconds": 600.0}
    before = (CF.price_inr(p), CF.plan_inr(), CF.rest_inr(p, ""), [(x["key"], x["inr"]) for x in CG.paid_steps("long")])
    script = script_of(lines9())
    was = copy.deepcopy(script)
    assert PF.is_painted(script) is False
    assert PF.prepare(p, script, _unit_v(lines9()), road.wd) is None
    assert script == was and road.ask.calls == [] and road.seller.calls == []
    after = (CF.price_inr(p), CF.plan_inr(), CF.rest_inr(p, ""), [(x["key"], x["inr"]) for x in CG.paid_steps("long")])
    assert after == before


def test_true_counts_paint_asks_and_sheets_not_stage_shots_moments_skins_pictures(road, setting):
    from whatifs import comicfilm as CF, comicwrite as CW, costguard as CG, paintfilm as PF
    setting("PAINTED_ON", "TRUE"); setting("OWN_SCENES_ON", "TRUE"); setting("PLACE_SKINS_ON", "TRUE")
    p = {"id": "SCPF0", "flags": {}, "seconds": 600.0}
    by = {x["key"]: x for x in CG.paid_steps("long", most=True, two_plots=False, seconds=600.0)}
    assert "painted_sheets" in by and "pictures" not in by and "skins" not in by
    total = sum(x["most_inr"] for x in by.values())
    shots = by["writing_shots"]["most_inr"]; moments = by.get("writing_moments", {}).get("most_inr", 0.0)
    asks = PF.paint_asks_inr(most=True)
    assert CF.price_inr(p) == pytest.approx(total - shots - moments + asks)
    writing_usual = sum(x["usual_inr"] for x in CG.paid_steps("long") if x["key"].startswith("writing_")
                        and x["key"] not in ("writing_plots", "writing_rooms", "writing_moments", "writing_shots"))
    assert CF.writing_inr() == pytest.approx(writing_usual + PF.paint_asks_inr())
    assert CF.plan_inr()["all"] == pytest.approx(CF.rest_inr({"id": "SCPF0", "flags": {}}, ""), abs=0.05)
    month = {x["key"]: x for x in CG.month_lines()}
    long_u = sum(x["usual_inr"] for x in CG.paid_steps("long")) - by_moments_usual(CG) - by_shots_usual(CG) + PF.paint_asks_inr()
    assert month["long_films"]["usual_inr"] == pytest.approx(20 * long_u, abs=0.05)


def by_moments_usual(CG):
    return next((x["usual_inr"] for x in CG.paid_steps("long") if x["key"] == "writing_moments"), 0.0)


def by_shots_usual(CG):
    return next((x["usual_inr"] for x in CG.paid_steps("long") if x["key"] == "writing_shots"), 0.0)


# ------------------------------------------------------------------ cuts, hits and the mouth, as pure measures
def test_segments_tolerate_cuts_and_hits_in_a_plan():
    from whatifs import paintfilm as PF
    script = {"out_fps": 30, "painted": {"shots": [{"n": 1, "hits": [{"at": 0.5, "sound": "slap"}]}, {"n": 2}],
                          "plans": [{"secs": 2.0, "layers": [], "cuts": [0.8]}, {"secs": 2.0, "layers": [], "hits": [1.2]}]}}
    v = {"seconds": 4.0, "clock": {"words": [{"w": "a", "t0": 0.0, "t1": 0.5}, {"w": "b", "t0": 2.0, "t1": 2.5}],
                                  "lines": [{"first": 0, "last": 0, "who": "Ana"}, {"first": 1, "last": 1, "who": "Ben"}]}}
    segs = PF.segments(script, v)
    assert [s["shot"] for s in segs] == [0, 0, 1] and [s["frames"] for s in segs] == [24, 36, 60]
    hits = PF.hits(script, v)
    assert hits[0] == pytest.approx((0.5, "slap")) or hits[0][1] == "slap"
    assert any(abs(t - 3.2) < 0.01 for t, _n in hits)


def test_mouth_factor_follows_the_voice_level():
    from whatifs import paintfilm as PF
    wave = np.concatenate([np.full(RATE, 0.4, np.float32), np.zeros(RATE, np.float32), np.full(RATE, 0.04, np.float32)])
    assert PF.mouth_factor(wave, RATE, 0.5) > PF.mouth_factor(wave, RATE, 2.5) > PF.mouth_factor(wave, RATE, 1.5)


def test_shares_partition_the_shots_over_machines():
    from whatifs import paintfilm as PF
    script = {"out_fps": 30, "painted": {"shots": [{"n": i + 1} for i in range(4)], "plans": [{"secs": 2.0, "layers": []}] * 4}}
    v = {"seconds": 8.0, "clock": {"words": [{"w": "a", "t0": 2.0 * i, "t1": 2.0 * i + 0.5} for i in range(4)],
                                  "lines": [{"first": i, "last": i, "who": "Ana"} for i in range(4)]}}
    parts = PF.shares(script, v, 3)
    assert set().union(*parts) == {0, 1, 2, 3} and sum(len(x) for x in parts) == 4


# ------------------------------------------------------------------ the viewer and the check on a painted film
def test_viewer_replans_the_lines_it_names(road, setting, monkeypatch, tmp_path):
    from whatifs import comicfilm as CF, paintfilm as PF
    setting("VIEWER_ON", "TRUE"); setting("VIEWER_MENDS_MOST", "1")
    lines = lines9()[:3]
    script = script_of(lines)
    wd = str(tmp_path / "viewer")
    os.makedirs(wd)
    p = {"id": "SCPFVIEW", "title": "The Painted Yard", "plan": dict(script["plan"]), "rounds": 0}
    CF._keep(p, NOW)
    # a made painted film of three lines: prepare it, then draw only its first silent film
    monkeypatch.setattr(CF, "SECONDS", (5.0, 10.0))
    ask = road.ask
    v = {"seconds": 6.0, "clock": CF.plan_clock(lines), "units": []}
    v["clock"] = CF.plan_clock(lines)
    v["seconds"] = v["clock"]["words"][-1]["t1"]
    PF.prepare(p, script, v, wd)
    sf.write(os.path.join(wd, "voice.wav"), np.zeros(int(v["seconds"] * RATE), np.float32), RATE)
    with open(os.path.join(wd, "voice.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(v, f)
    PF.film(p, script, v, wd)
    calls = []
    orig = PF._draw_segment

    def counting(*a, **kw):
        calls.append(a)
        return orig(*a, **kw)

    monkeypatch.setattr(PF, "_draw_segment", counting)

    def measure(path, script_, clock, ep, ask=None, **k):      # L357: only= and more= of a second round
        calls.append(("measure",))
        if sum(1 for c in calls if c == ("measure",)) == 1:
            return {"mend": [{"rows": [0], "why": "dark"}], "back": [{"row": 2, "saw": "stands"}], "lame": [], "strongest": None}
        return {"mend": [], "back": [], "lame": [], "strongest": 1}

    asks0 = ask.n("paint_shots")
    made = CF._viewer(p, script, v, wd, measure=measure)
    assert made is not None
    assert ask.n("paint_shots") == asks0 + 1                      # paintplan asked once more, with their words
    drawn_shots = sorted({c[0]["shot"] for c in calls if isinstance(c, tuple) and c and isinstance(c[0], dict) and "shot" in c[0]})
    want_shots = {i for i, s in enumerate(script["painted"]["shots"]) if {x - 1 for x in s["lines"]} & {0, 2}}
    assert drawn_shots and set(drawn_shots) <= want_shots         # only the named lines' shots drawn again


def test_check_looks_at_a_painted_film_as_at_any_film(tmp_path):
    from whatifs import comiccheck as CC
    film = str(tmp_path / "tiny.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=red:s=1920x1080:r=30",
                    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000", "-t", "2", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", film], check=True)
    rows = [{"line": 0, "kind": "pair", "place": "yard", "sound": "slap", "words": "HELLO"}]
    clock = {"words": [{"w": "hi", "t0": 0.0, "t1": 1.0}], "lines": [{"first": 0, "last": 0, "who": "Ana"}]}
    rec = {"rows": rows, "clock": clock, "seconds": 2.0, "drawer": "painted", "painted": {"shots": 1},
           "sounds": [], "missed": [], "lines": [{"say": "hi"}]}
    found, _m = CC.code_faults(film, rec)
    texts = " ".join(f for f, _mend in found)
    assert "the stage lacks" not in texts and "was not drawn" not in texts and "cannot be read by code" not in texts
    assert "never placed" not in texts


def test_stage_only_steps_do_not_run_on_a_painted_film(road, setting, monkeypatch):
    from whatifs import comicfilm as CF, moves as MV, paintfilm as PF
    setting("WHOLE_LOOK_ON", "TRUE"); setting("MOVE_LAW_ON", "TRUE")
    calls = []
    monkeypatch.setattr(MV, "measure", lambda *a, **k: calls.append(a) or (_ for _ in ()).throw(AssertionError("ran")))
    script = script_of(lines9())
    script["painted"] = {"sheets": [], "fields": {}, "shots": [], "plans": []}
    assert PF.is_painted(script) is True
    assert CF._move_mend({"id": "SCPF0"}, script, {"clock": {}}, road.wd) is None and calls == []
