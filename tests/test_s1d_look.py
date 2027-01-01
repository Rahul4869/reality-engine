"""STAGE 1 D5 - THE LOOK AND THE FIGURE of a form-D Short (whatifs/looks.py, looks.json; the desk's change of 18 Dec, 07:24 UTC): every picture
is bought through the sellers' door in the look the cell SHORT_LOOK names; ANY shot that shows the figure is bought from the maker that takes the
figure's sheet, with the sheet - never from the plain maker; a shot WITHOUT the figure is bought from the maker the cell SHORT_PLAIN_KIND names;
no sheet, no paid picture; an unknown cell value fails the Short before any paid call; the estimate prices the pictures by their kinds.
Fake mode, no keys, no network."""
import json, os, pytest
from PIL import Image
from tests.test_format_c import tl_of
from whatifs import core, costguard as CG, formats as FMT, governor as G, looks as LK, media as MD, models as M, samplekinds as SK, sellers as SL, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT

FREE = (1, 3, 6, 10)             # the beats the writer marked "figure": false whose picture names no person
NAMED = 8                        # marked "figure": false, but its picture names the man: a figure shot all the same
SC = {"title": "You Have Sixty Seconds Before the Tornado", "subject": "a tornado", "promise": "Sixty seconds before a tornado",
      "beats": [dict({"role": r, "line": l, "picture": p, "label": lb}, **({"figure": False} if i in FREE + (NAMED,) else {}), **({"surprise": {4: 1, 8: 2}[i]} if i in (4, 8) else {})) for i, (r, l, p, lb) in enumerate([
          ("condition", "You have sixty seconds before the tornado reaches you, and yes, you can live.", "the man standing on an empty road, a tornado far behind him across the fields", "60"),
          ("count", "At fifty seconds the wind is already faster than a car on the highway.", "a tornado crossing dry fields under grey-green storm clouds, dust rolling over an empty road", "50"),
          ("count", "At forty you want to run for the car, and that is the first mistake.", "the man running along the road shoulder away from a silver car with its door open", "40"),
          ("count", "A car is only a box that the wind can lift and throw.", "a silver car standing on the shoulder of a highway with its door open, hazard lights on", "40"),
          ("count", "At thirty the bridge ahead looks safe, and it is the worst place of all.", "the man standing at the mouth of the gap under a concrete highway overpass", "30"),
          ("count", "Under it the wind squeezes through and runs even faster.", "the man holding on to a concrete wall, his shirt pulled sideways by the wind", "30"),
          ("count", "Leaves, grit and metal fly through that gap like thrown knives.", "a bent sheet of corrugated metal and roof tiles tumbling through the air, dust behind them", "20"),
          ("count", "At twenty seconds you leave the road and look for the lowest ground.", "the man running down a grass bank beside the road", "20"),
          ("count", "A ditch beside the road is better than any bridge.", "the man lying flat in a shallow ditch at the edge of an asphalt road", "10"),
          ("count", "At ten you lie flat, face down, with your hands over your head.", "the man lying face down in the ditch, hands over his head, grass pressed flat by wind", "10"),
          ("count", "The roar passes over you like a train that never ends.", "a shallow ditch at the edge of a road, dry leaves and small twigs streaming over it", "5"),
          ("ending", "At zero the tornado is gone, and you are the one who stayed low.", "the man sitting up in the ditch, the storm moving away behind him, low gold light", "0")])]}


def _png(path, c=(230, 120, 30)):
    Image.new("RGB", (96, 128), c).save(path, "PNG"); return str(path)

def _rows(ep):
    core.flush_costs()
    return [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == ep]

def calibrated(form="D", status="pass", version=None):
    """STAGE 1 D12: THE ROW the film judge's check writes for one form (DUET/STAGE1/PLAN.md), at the judge's current version unless one is given."""
    from whatifs import publicdoor as PD
    PD._put("JUDGE-" + form, PD.CALIBRATED, status, {"form": form, "version": PD._judge_version() if version is None else version, "mark": 6.5,
                                                    "marks": {"M5": "7/8 (8 readable)"}, "rupees": 0, "run": "test"})
    design_proven(form, version)

def design_proven(form="D", version=None):
    """JOB 39 (the M4 caller patch): THE DESIGN ROW the design-only run writes for one form - a pass, beside the door version given (the judge's current one
    unless one is given) and the design look's current version. publicdoor.judge_ready reads the door row AND this row (filmjudge.design_ready)."""
    from whatifs import publicdoor as PD, filmjudge as FJ
    PD._put(f"JUDGE-{form}-design", FJ.DESIGN_FEATURE, "pass", {"form": form, "door_version": PD._judge_version() if version is None else version,
                                                              "design_version": FJ.design_version(), "marks": "test", "rupees": 0, "run": "test"})
    from whatifs import stillsproof as SPF          # MOVED BY JOB 45 (M4 moved to the stills): the door is the door row and a passing STILLS PROOF row - the design row above is no longer read
    PD._put(PD.STILLS_EP, PD.STILLS_PROOF, "pass", {"version": SPF.version(), "marks": "test", "rupees": 0, "run": "test"})

def _ascii_one_line(t): return t.isascii() and "\n" not in t and len(t) <= SK.TEXT_MOST

CLIPS = []                       # D7: the clips the last _make bought through the sellers' door (tests/test_s1d_clips.py reads them)

class Stop(Exception):
    """Raised where make() draws its captions: every picture and clip is made by then."""


def _opening_more(made):
    """The pictures of a scene that already has one: exactly the two the moving opening adds to this Short, both begun before SHORT_OPEN_S; no later scene gets a second."""
    seen, more = set(), []
    for s in made:
        if s["beat"] in seen: more.append(s)
        seen.add(s["beat"])
    assert seen == set(range(len(SC["beats"]))) and len(more) == 2 and all(float(s["start"]) < core.S("SHORT_OPEN_S", float) and s["type"] == "kling" for s in more), more
    return more

def _make(tmp_path, monkeypatch, setting, ep, sheet="made", eye=None):
    """The hand-written form-D Short as run() hands it to make() - its voice and its plan made offline - made to the end of its pictures and clips.
    Returns (bought, shots, the sheet in the Short's folder, error): bought = every PICTURE bought through sellers.buy in order, as {kind, text, refs,
    seed, start, i (the shot's index)}; the clips bought the same way are in CLIPS."""
    setting("SHORT_SIGHTS_ON", "TRUE")
    wd = str(tmp_path / ep); os.makedirs(wd)
    if sheet == "made": sheet = _png(tmp_path / "sheet.png"); setting("SHORT_SHEET_FILE", sheet)
    with FMT.short_using("D"):
        v = SH.voice(SC, ep, wd); pl = SEAT.shape(SH.plan(SC, v["timeline"], "D"), SC, "D")
    bought = []; real = getattr(SL.buy, "door", SL.buy); del CLIPS[:]      # the door itself, also when an earlier _make of the same test wrapped it
    def buy(kind, text, ep_, path, start=None, refs=(), voice=None, seed=None, model=None):
        (CLIPS if kind.startswith("clip_") else bought).append({"kind": kind, "text": text, "refs": list(refs), "seed": seed, "start": start, "i": int(os.path.basename(str(path))[1:-4])})
        return real(kind, text, ep_, path, start=start, refs=refs, voice=voice, seed=seed)
    buy.door = real; monkeypatch.setattr(SL, "buy", buy)
    monkeypatch.setattr(MD, "still", lambda *a, **k: pytest.fail("a form-D picture is never bought past the sellers' door"))
    monkeypatch.setattr(MD, "animate", lambda *a, **k: pytest.fail("a form-D clip is never bought past the sellers' door"))      # D7
    if eye is not None: monkeypatch.setattr(M, "ask_vision", eye)
    stop = lambda *a, **k: (_ for _ in ()).throw(Stop())
    monkeypatch.setattr(AB, "ass", stop)
    err = None
    try:
        with FMT.short_using("D"): SH.make(SC, v, pl, ep, wd)
    except Stop: pass
    except Exception as e: err = e
    return bought, pl["shots"], os.path.join(wd, "sheet.png"), err


# ------------------------------------------------------------------ D5: the figure's sheet, the look's own words
def test_every_figure_shot_carries_the_sheet(monkeypatch, tmp_path, setting):
    setting("SHORT_PICTURE_MEND_ON", "FALSE")
    bought, shots, sheet, err = _make(tmp_path, monkeypatch, setting, "SHD5A"); assert err is None, err
    made = [s for s in shots if s.get("src") == "picture"]; c = LK.card()
    with Image.open(sheet) as a, Image.open(core.S("SHORT_SHEET_FILE")) as b: assert a.format == "PNG" and list(a.convert("RGB").getdata()) == list(b.convert("RGB").getdata())      # the filed sheet, as a PNG in the Short's folder
    more = _opening_more(made)      # BATCH 2: the moving opening (P1) shows a long scene that starts before second 9 as two pictures
    assert len(made) == len(SC["beats"]) + len(more) and {b["i"] for b in bought} == {s["i"] for s in made}, ([b["i"] for b in bought], [s["i"] for s in made])      # one picture a scene and the opening's second ones, each through the door
    fig = [s for s in made if s["figure"]]; assert len(fig) == len(SC["beats"]) - len(FREE) + sum(1 for s in more if s["figure"]) and shots[0]["figure"]
    for b in bought:
        s = shots[b["i"]]; assert _ascii_one_line(b["text"]), b
        if s["figure"]:
            assert b["kind"] == "pic_google" and b["refs"] == [sheet], b                                # the maker that takes the sheet, WITH the sheet
            assert b["text"].startswith(c["looks"]["B"] + " " + c["figure"] + " ") and s["picture"][:60] in b["text"], b      # the shipped look, the figure's own sentence, then the shot
        else:
            assert b["refs"] == [] and c["figure"] not in b["text"] and b["text"].startswith(c["looks"]["B"] + " " + c["nobody"] + " "), b
    rows = [r for r in _rows("SHD5A") if r["item"] == "image"]
    assert len(rows) == len(bought) and all(float(r["units"]) == 1 for r in rows), (len(rows), len(bought))      # each on record, as costguard.reconcile reads it


def test_the_look_cell_picks_the_style_text(setting):
    c = LK.card(); assert set(c["looks"]) == {"A", "B"} == set(LK.LOOKS) and set(c["sheet"]) == {"A", "B"}
    assert "game-engine" in c["looks"]["B"] and "low-poly" in c["looks"]["A"] and "no lettering" in c["looks"]["B"] and "unmarked" in c["looks"]["A"]
    assert "reference sheet" in c["figure"] and "only person" in c["figure"] and c["nobody"] == "No people anywhere."
    for txt in list(c["looks"].values()) + list(c["sheet"].values()) + [c["figure"], c["nobody"]]: assert _ascii_one_line(txt), txt      # every text is one the sellers take
    assert core.DEFAULTS["SHORT_LOOK"][0] == "B" and LK.look() == "B"                              # the plan's placeholder until his eye has picked (D10)
    shot = {"picture": "the man standing on an empty road", "figure": True}
    assert LK.words(shot).startswith(c["looks"]["B"] + " " + c["figure"] + " the man standing on an empty road")
    setting("SHORT_LOOK", "A"); assert LK.look() == "A" and LK.words(shot).startswith(c["looks"]["A"] + " " + c["figure"] + " ") and c["looks"]["B"] not in LK.words(shot)
    setting("SHORT_SHEET_FILE", "sheet.png"); assert LK.ready() == ""
    for bad in ("C", "", "b2"):
        setting("SHORT_LOOK", bad); assert "SHORT_LOOK" in LK.ready(), (bad, LK.ready())            # no other look: the Short is not started
    setting("SHORT_LOOK", "B")
    # a long shot, a first picture's light words and a mend's words: what the seller is sent stays inside its limit and keeps the look, the figure and the last words
    long_shot = {"picture": "the man " + "walking past a long row of grey storm shelters and bent road signs " * 12, "figure": True}
    sent = []; real = SL.buy
    try:
        SL.buy = lambda kind, text, ep, path, start=None, refs=(), voice=None, seed=None: sent.append(text) or path
        LK.buyer(long_shot, "sheet.png")(LK.words(long_shot) + SH.FIRST_LIGHT + SH.PICTURE_NOT_CLEAN, "f0.png", "SHD5L", seed="SHD5L|0|eye1", w=720, h=1280, tail="clear bright light on the subject")
    finally: SL.buy = real
    assert _ascii_one_line(sent[0]) and len(LK.words(long_shot)) <= SK.TEXT_MOST, len(sent[0])
    look = c["looks"]["B"]
    for g in LK.LOOK_GIVES: look = look.replace(g, "")      # CUTS (22 Dec 2026): a picture made AGAIN with no room left - these four words of the look give way, nothing else of it
    assert sent[0].startswith(look + " " + c["figure"] + " the man walking") and sent[0].endswith("clear bright light on the subject") and SH.PICTURE_NOT_CLEAN.strip() in sent[0], sent[0]
    assert LK.words({"picture": "a caf\u00e9 \u2014 its door \u201copen\u201d", "figure": False}).endswith("a cafe - its door \"open\"")      # the sellers take plain letters only


def test_no_sheet_no_paid_picture(monkeypatch, tmp_path, setting):
    assert core.DEFAULTS["SHORT_SHEET_FILE"][0] == "" and "SHORT_SHEET_FILE" in LK.ready()          # ships empty: a form-D Short is not started without the sheet
    for n, cell in enumerate(("", str(tmp_path / "gone.png"), "drive:no-such-file")):
        setting("SHORT_SHEET_FILE", cell)
        bought, shots, _, err = _make(tmp_path, monkeypatch, setting, f"SHD5B{n}", sheet=cell)
        assert isinstance(err, RuntimeError) and "sheet" in str(err) and bought == [], (cell, err, bought)      # held before ANY picture is bought
        assert _rows(f"SHD5B{n}") == [] or all(r["item"] not in ("image", "hero_clip") for r in _rows(f"SHD5B{n}"))
    bad = tmp_path / "words.png"; bad.write_text("not a picture", encoding="utf-8"); setting("SHORT_SHEET_FILE", str(bad))
    bought, _, _, err = _make(tmp_path, monkeypatch, setting, "SHD5B9", sheet=str(bad))
    assert isinstance(err, RuntimeError) and "sheet" in str(err) and bought == [], (err, bought)    # a file that is no picture is no sheet


# ------------------------------------------------------------------ the desk's change of 18 Dec (07:24 UTC): who makes a shot without the figure
def test_a_shot_showing_the_figure_is_never_bought_plain(monkeypatch, tmp_path, setting):
    assert LK.shows_figure({"picture": "an empty road"}) and LK.shows_figure({"picture": "an empty road", "figure": True}) and LK.shows_figure({})      # unmarked = a figure shot
    assert not LK.shows_figure({"picture": "an empty road, its driver's door open", "figure": False})
    for words in ("the man on the road", "a road and his shadow", "you at the kerb", "two people far away", "a small figure on the hill", "A WOMAN at a window"):
        assert LK.shows_figure({"picture": words, "figure": False}), words                          # marked figure-free, but its words name a person: a figure shot
    setting("SHORT_PLAIN_KIND", "pic_plain"); setting("SHORT_PICTURE_MEND_ON", "TRUE")
    looked = {}; from whatifs.fakes import fake_reply
    def eye(system, prompt, images, episode=None):                                                  # the picture check refuses the second scene's and the fifth scene's first picture
        if "pictures made for ONE short vertical video" in prompt: return json.loads(fake_reply("vision", prompt))      # MOVED BY MEND 2: this stand-in raised on the look over all of them; without its answer no clip is bought any more
        k = next(i for i, b in enumerate(SC["beats"]) if " ".join(b["picture"].split()) in prompt); looked[k] = looked.get(k, 0) + 1
        return {"shows": True, "clean": not (k in (1, 4) and looked[k] == 1), "why": "misspelt lettering on a sign"}
    bought, shots, sheet, err = _make(tmp_path, monkeypatch, setting, "SHD5C", eye=eye); assert err is None, err
    c = LK.card(); again = [b for b in bought if str(b["seed"]).endswith("|eye1")]
    assert sorted(shots[b["i"]]["beat"] for b in again) == [1, 4], again                             # both made again, each through the same door
    for b in bought:
        s = shots[b["i"]]; shows = s["beat"] not in FREE
        assert s["figure"] is shows and (b["kind"] == "pic_google") is shows and (b["refs"] == [sheet]) is shows and (c["figure"] in b["text"]) is shows, b      # the re-made figure picture too: the sheet, never plain
        if b["kind"] == "pic_plain": assert not LK.PERSON.search(s["picture"]) and c["nobody"] in b["text"] and b["refs"] == [], b      # the plain maker never draws a person
    assert shots[next(s["i"] for s in shots if s["beat"] == NAMED and s.get("src") == "picture")]["figure"] is True
    assert all(SH.PICTURE_NOT_CLEAN.strip() in b["text"] for b in again) and {b["kind"] for b in again} == {"pic_plain", "pic_google"}, again


def test_the_plain_kind_cell_picks_the_maker_of_figure_free_shots(monkeypatch, setting):
    assert core.DEFAULTS["SHORT_PLAIN_KIND"][0] == "pic_google" and LK.PLAIN_KINDS == ("pic_google", "pic_plain") and LK.FIGURE_KIND == "pic_google"
    c = LK.card(); sent = []; setting("SHORT_PLAIN_BY_MONTH", "{}")      # the cell alone: in a month with its own entry (January 2027) the shipped value gives way to it (looks.plain_kind)
    monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None: sent.append((kind, text, list(refs))) or path)
    free = {"picture": "a silver car on the shoulder of a highway, its driver's door open", "figure": False}; shown = {"picture": "the man beside a silver car"}
    for cell in ("pic_google", "pic_plain"):
        setting("SHORT_PLAIN_KIND", cell); del sent[:]; assert LK.plain_kind() == cell
        for shot in (free, shown): assert LK.buyer(shot, "sheet.png")(LK.words(shot), "f1.png", "SHD5P", seed="SHD5P|1", w=720, h=1280) == ("f1.png", None)
        assert sent[0][0] == cell and sent[0][2] == [] and sent[0][1] == c["looks"]["B"] + " " + c["nobody"] + " " + free["picture"], sent[0]      # the cell's maker, no sheet, nobody in it
        assert sent[1][0] == "pic_google" and sent[1][2] == ["sheet.png"] and c["figure"] in sent[1][1], sent[1]                                  # the figure shot: as ever


def test_an_unknown_plain_kind_fails_before_any_paid_call(monkeypatch, tmp_path, setting):
    setting("SHORT_SHEET_FILE", _png(tmp_path / "sheet.png")); assert LK.ready() == ""; calibrated("D")      # D12: the film judge of form D is ready - the cell alone stops the Short
    monkeypatch.setattr(FMT, "short_pick", lambda ep, hist=(), premise=None: "D")
    monkeypatch.setattr(SH, "pick_topic", lambda order=None, now=None, fmt=None: {"premise": "What if a tornado crossed your road?", "follow_of": "", "family": "F01"})
    for fn in ("write", "voice", "make"): monkeypatch.setattr(SH, fn, lambda *a, **k: pytest.fail("nothing of the Short may be started"))
    monkeypatch.setattr(M, "ask", lambda *a, **k: pytest.fail("no paid call"))
    for n, bad in enumerate(("pic_flux", "", "PIC_PLAIN ", "clip_h3max_768_3s")):
        setting("SHORT_PLAIN_KIND", bad)
        assert "SHORT_PLAIN_KIND" in LK.ready() and repr(bad.strip()) in LK.ready(), (bad, LK.ready())
        r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id=f"SHD5X{n}")
        assert r["ok"] is False and r["skipped"] == "form_d" and "SHORT_PLAIN_KIND" in r["why"], r
        assert _rows(f"SHD5X{n}") == [] and not [x for x in core.store().rows("Specials") if x.get("id") == f"SHD5X{n}"], bad      # nothing paid, nothing on record as made
    with pytest.raises(ValueError, match="SHORT_PLAIN_KIND"): LK.buyer({"picture": "an empty road", "figure": False}, "sheet.png")("x", "f1.png", "SHD5X", seed="s")      # never bought on a guess


def test_est_inr_of_d_counts_the_plain_kind_cell(setting):
    setting("SHORT_PLAIN_BY_MONTH", "{}")      # the cell alone, as above: January 2027 has its own entry
    u = core.S("USD_INR", float); g, p = LK.MEASURED_USD["pic_google"], SK.KINDS["pic_plain"]["bound"]      # MOVED BY F5: the plan counts the Google maker at its measured mean (looks.plan_usd); the money doors keep the bound
    with FMT.short_using("D"): pl = SH.plan(SC, tl_of(SC), "D")
    made = [s for s in pl["shots"] if s.get("src") == "picture"]; free = [s for s in made if s["figure"] is False]
    more = _opening_more(made)      # BATCH 2: + the opening's second pictures (P1), counted in the plan's own price and in the estimate made before it
    assert len(made) == len(SC["beats"]) + len(more) and len(free) == len(FREE) + sum(1 for s in more if s["figure"] is False)
    def lines(pl_=None): return {l["key"]: l for l in CG.lines("short", fmt="D", shots=(pl_ or {}).get("shots"), seconds=(pl_ or {}).get("seconds"))}
    L = lines(pl)                                                                                   # the shipped cell: every picture from the Google maker, at its bound
    assert L["pictures"]["n"] == len(made) - len(free) + 1 and L["pictures"]["unit_inr"] == pytest.approx(g * u) and L["pictures"]["item"] == "image"      # + frame 1's one remake
    assert L["pictures_plain"]["n"] == len(free) and L["pictures_plain"]["unit_inr"] == pytest.approx(g * u) and L["pictures_plain"]["item"] == "image"
    e_google = SH.est_inr("D", pl)
    setting("SHORT_PLAIN_KIND", "pic_plain"); L = lines(pl); e_plain = SH.est_inr("D", pl)
    assert L["pictures_plain"]["n"] == len(free) and L["pictures_plain"]["unit_inr"] == pytest.approx(p * u, abs=1e-4) and L["pictures"]["unit_inr"] == pytest.approx(g * u)
    assert e_google - e_plain == pytest.approx(len(free) * (g - p) * u, abs=0.11), (e_google, e_plain)      # the cell is in the estimate, rupee for rupee
    # before the Short is written nobody knows which shots are without the figure: every picture is counted at the dearer maker (an estimate may only err upward)
    n = FMT.SHORTS["D"]["scenes"][1] + 1 + G.open_splits(LK.clip_count()); assert len(more) <= G.open_splits(LK.clip_count())      # P1: the opening's cuts are in it, never fewer than a plan makes
    for cell in ("pic_plain", "pic_google"):
        setting("SHORT_PLAIN_KIND", cell); L0 = lines()
        assert "pictures_plain" not in L0 and L0["pictures"]["n"] == n and L0["pictures"]["unit_inr"] == pytest.approx(max(g, LK.MEASURED_USD.get(cell, SK.KINDS[cell]["bound"])) * u), (cell, L0["pictures"])
    assert {l["key"] for l in CG.lines("short", fmt="A")} >= {"pictures"} and "pictures_plain" not in {l["key"] for l in CG.lines("short", fmt="A")}      # no other form's lines change
    assert lines()["pictures"]["inr"] == pytest.approx(n * g * u, abs=0.01)
