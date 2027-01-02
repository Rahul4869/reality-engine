"""THE LOUD COVER (27 Dec 2026): five loud ideas from the story writer, each bought once through the wide seller
inside the film's purse and kept at once, measured by code, looked at once together on a contact sheet, at most
two second tries in all; the two that pass and differ most go as cover1/cover2, else the painted cover fills the
place and with none of them the painted road goes whole. Offline: fake writer, fake seller, fake vision."""
import base64, io, json, os, re
import pytest
from whatifs import core

TITLE = "What If You Held The Kettle Still"
LOUD_BG = (200, 40, 200)


class Killed(BaseException):
    pass


def lines(n=12):
    seen = [
        "the kettle stops in mid-air over the stove, its steam frozen above it",
        "the hero holds the kettle still while the clock hands stop behind him",
        "the kettle lid hangs open, frozen, above the stove",
        "the clock hands freeze over the kitchen clock",
        "steam hangs frozen in a white spiral over the stove",
        "the hero's hand grips the kettle handle, everything around it still",
        "a car outside freezes mid-bounce over the pothole",
        "the kettle whistle dies, frozen open, above the stove",
        "the hero grins, holding the kettle, while the room stands still",
        "the frozen kettle casts a long shadow over the stove",
        "the clock, the kettle and the steam all hang frozen together",
        "the hero lets go and the kettle crashes, steam bursting out",
    ]
    return [{"say": f"you hold it still, number {i}", "who": "hero" if i % 2 else "grubb", "place": "kitchen",
             "seen": seen[i % len(seen)], "shown": ""} for i in range(n)]


def script():
    return {"title": TITLE, "drawer": "stage", "lines": lines(),
            "paper": {"people": [{"name": "hero", "looks": "green cardigan, round glasses, dark curls", "voice": "HE"},
                                 {"name": "grubb", "looks": "bald, red tie, mustard waistcoat", "voice": "MAN"}],
                      "carrier": "kettle",
                      "rule": "whatever you hold still stops: kettle, clock, steam, car",
                      "bill": "the held thing stops and everything round it stops with it",
                      "gives_up": {"kind": "time", "what": "every held second costs him a minute of his own life"}}}


def paper():
    return {"id": "SCLOUD1", "title": TITLE, "plan": {"wish": "to stop one bad second", "engine": "hold"}, "flags": {}}


def valid_ideas():
    def idea(moment, does, face, thing, other, colours, word, air, line):
        return {"moment": moment, "hero_does": does, "hero_face": face, "thing_giant": thing, "other": other,
                "sky_and_colours": colours, "word": word, "in_the_air": air, "from_line": line}
    return [
        idea("the kettle frozen in mid-air over the stove, steam bursting",
             "slamming the kettle down as the steam bursts out", "eyes wide, huge grin",
             "the frozen kettle", "a bald boss in a red tie recoiling", "electric blue sky, hot orange burst",
             "FREEZE", ["a flying spoon", "a spinning clock", "a bouncing teacup", "a frozen sausage", "a startled cat"], 0),
        idea("the clock hands frozen over the kitchen clock",
             "pointing at the frozen clock hands", "sly wide grin",
             "the giant clock", "", "violet sky, gold clock glow",
             "", ["a flying alarm bell", "a spinning teapot", "a falling spoon", "a jumping cat"], 3),
        idea("the car frozen mid-bounce over the pothole",
             "holding the frozen car up with one hand", "eyes bulging, mouth open",
             "the frozen car", "a driver hanging out of the window", "hot pink sky, orange street glow",
             "TOO LATE", ["a flying hubcap", "a spinning steering wheel", "a jumping traffic cone", "a frozen pigeon"], 6),
        idea("the steam frozen in a white spiral over the stove",
             "blowing the frozen steam spiral apart", "cheeks puffed, eyes crossed",
             "the giant steam spiral", "", "turquoise sky, white steam glow",
             "BOOM", ["a flying teacup", "a spinning lid", "a bouncing egg", "a startled spoon"], 4),
        idea("the kettle crashing down, steam bursting everywhere",
             "letting the kettle crash onto the stove", "wild grin, eyes on us",
             "the bursting kettle", "a bald boss in a red tie slipping", "hot orange sky, yellow burst",
             "CRASH", ["a flying lid", "a spinning stove knob", "a jumping pan", "a frozen splash"], 11),
    ]


def loud_image(path, mode="good"):
    from PIL import Image, ImageDraw
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if mode == "dark":
        Image.new("RGB", (1280, 720), (25, 25, 25)).save(path); return path
    if mode == "grey":
        Image.new("RGB", (1280, 720), (140, 140, 140)).save(path); return path
    if mode == "upright":
        Image.new("RGB", (720, 1280), LOUD_BG).save(path); return path
    im = Image.new("RGB", (1280, 720), LOUD_BG)
    dr = ImageDraw.Draw(im)
    dr.ellipse((440, 250, 700, 470), fill=(234, 150, 91))
    dr.ellipse((700, 280, 840, 450), fill=(255, 210, 63))
    if mode == "busy":
        for x in range(960, 1280, 8):
            for y in range(540, 720, 8):
                dr.rectangle((x, y, x + 4, y + 4), fill=(0, 0, 0) if (x + y) % 16 else (255, 255, 255))
    im.save(path)
    return path


def buy_stub(events, plan=()):
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None):
        refs = list(refs or ())
        events.append({"kind": kind, "text": text, "ep": ep, "path": path, "refs": refs,
                       "ref_exists": [os.path.isfile(r) if isinstance(r, str) else False for r in refs], "event": "buy"})
        if "animated cover from the attached drawing" in text:      # the painted road's buy, through the same door
            from tests.test_paintedcover_27dec import painted_image
            painted_image(path)
            return path
        idx = len([e for e in events if e.get("event") == "buy" and "OUR DRAWN PEOPLE" in e["text"]]) - 1
        mode = plan[idx] if idx < len(plan) else "good"
        if mode == "away":
            raise RuntimeError("the seller is away (503)")
        if mode == "kill":
            raise Killed()
        loud_image(path, mode)
        return path
    return buy


def writer_stub(seen, answer=None):
    def ask(role, system, prompt, want_json=True, max_tokens=0, temperature=0, episode=None, fake_key=None, **kw):
        seen.append({"role": role, "system": system, "prompt": prompt, "episode": episode, "fake_key": fake_key, "want_json": want_json})
        return answer if answer is not None else {"ideas": valid_ideas()}
    return ask


def vision_stub(seen, fail_moments=(), fail_first_at=None):
    def ask(system, prompt, images, episode=None, **kw):
        call = len(seen) + 1
        sheet = None
        if images:
            raw = base64.b64decode(images[0][1]); sheet = io.BytesIO(raw)
            from PIL import Image
            sheet = Image.open(sheet).size
        seen.append({"system": system, "prompt": prompt, "n": len(images or ()), "episode": episode, "sheet": sheet})
        if "PAINTED COVER LOOK" in prompt:
            m = re.search(r"note's words are: ([A-Z0-9 ]+)\.", prompt)
            return {"people": "yes", "clothes": "yes", "sides": "yes", "words": m.group(1).strip() if m else "", "only_words": "yes", "hands": "yes", "feelings": "yes", "mark": "no"}
        covers = []
        for m in re.finditer(r"^(\d+): word: (.*?); moment: (.*)$", prompt, re.M):
            n, word, moment = int(m.group(1)), m.group(2).strip(), m.group(3).strip()
            bad = moment in fail_moments or (fail_first_at == n and call == 1)
            covers.append({"n": n, "hero": "no" if bad else "yes", "fingers": "yes",
                           "words": "" if word == "(none)" else word, "only_words": "yes", "mark": "no",
                           "realistic": "no", "seen": moment, "tells": "yes", "scary": "no", "ugly": "no"})
        return {"covers": covers}
    return ask


@pytest.fixture
def rig(tmp_path, monkeypatch, setting):
    from whatifs import comicfilm as CF, models as M, sellers as SL, setfilm as SF
    setting("LOUD_COVER_ON", "TRUE")
    events, asked, looked, kept = [], [], [], {}
    rows = {}

    def pays(p, what, need, after):
        events.append({"event": "pays", "what": what, "need": need, "after": after})
    monkeypatch.setattr(CF, "_pays", pays)
    monkeypatch.setattr(CF, "_keep", lambda p, now=None: kept.update(json.loads(json.dumps(p))))
    monkeypatch.setattr(SF, "_store", lambda p, what, wd, names, note=None: (events.append({"event": "store", "what": what, "names": list(names)}), rows.update({what: {}})))
    monkeypatch.setattr(SF, "_rows", lambda p: dict(rows))
    ref = str(tmp_path / "ref.jpg"); loud_image(ref)
    return {"events": events, "asked": asked, "looked": looked, "kept": kept, "rows": rows, "ref": ref, "dir": str(tmp_path)}


def _near(path, rgb, at=(1000, 100)):
    from PIL import Image
    px = Image.open(path).convert("RGB").getpixel(at)
    return all(abs(a - b) <= 6 for a, b in zip(px, rgb))


def buys(events):
    return [e for e in events if e.get("event") == "buy"]


def rig_models(monkeypatch, rig, answer=None, plan=(), fail_moments=(), fail_first_at=None):
    from whatifs import models as M, sellers as SL
    monkeypatch.setattr(M, "ask", writer_stub(rig["asked"], answer))
    monkeypatch.setattr(SL, "buy", buy_stub(rig["events"], plan))
    monkeypatch.setattr(M, "ask_vision", vision_stub(rig["looked"], fail_moments, fail_first_at))


# ------------------------------------------------------------------ the cells
def test_the_cells_ship_true_and_five_and_read_in_code(setting):
    from whatifs import core as C, loudcover as LC
    assert C.DEFAULTS["LOUD_COVER_ON"][0] == "TRUE"
    assert C.DEFAULTS["COVER_IDEAS"][0] == "5"
    setting("LOUD_COVER_ON", "TRUE"); assert LC.on() is True
    setting("LOUD_COVER_ON", "FALSE"); assert LC.on() is False


# ------------------------------------------------------------------ ideas
def test_ideas_one_story_writer_call_with_the_film_and_the_rules_in_order(rig, monkeypatch):
    from whatifs import loudcover as LC
    rig_models(monkeypatch, rig)
    got = LC.ideas(paper(), script())
    assert len(rig["asked"]) == 1
    a = rig["asked"][0]
    assert a["role"] == "story_writer" and a["episode"] == "SCLOUD1" and a["want_json"] is True
    for must in (TITLE, "whatever you hold still stops", "every held second costs him a minute",
                 "0: the kettle stops in mid-air", "green cardigan", "bald, red tie"):
        assert must in a["prompt"], must
    rules = ["what the power DID is seen before any word is read",
             "at least three ideas show different moments",
             "the hero is CALM, almost bored, while something enormous happens",
             "never what the film does not show",
             "breathtaking or funny, never childish, never ugly, no wide-open grin, no blood, nobody ill",
             "at least one idea without any word"]
    idx = [a["prompt"].index(r) for r in rules]
    assert idx == sorted(idx), idx
    assert [x["word"] for x in got] == ["FREEZE", "", "TOO LATE", "BOOM", "CRASH"]
    assert all(set(x) == {"situation", "hero", "others", "place", "moment", "thing_giant", "word", "from_line"} for x in got)
    from whatifs import clickrules as CK
    assert CK.title_faults(TITLE, "FREEZE") == []


def test_ideas_code_drops_a_line_that_is_not_in_the_film_and_clears_a_bad_word(rig, monkeypatch):
    from whatifs import loudcover as LC
    bad = valid_ideas()
    bad[0] = dict(bad[0], from_line=999)
    bad[1] = dict(bad[1], word="KETTLE", other="", thing_giant="")
    bad[2] = dict(bad[2], word="STILLTOOMANYLETTERS")
    bad[3] = dict(bad[3], word="ONE TWO THREE FOUR")
    bad[4] = dict(bad[4], word="HELD")      # a title word ("Held"): cleared, the idea stays
    rig_models(monkeypatch, rig, answer={"ideas": bad})
    got = LC.ideas(paper(), script())
    assert [x["from_line"] for x in got] == [6, 4, 11]
    assert [x["word"] for x in got] == ["", "", ""]
    rig_models(monkeypatch, rig, answer={"ideas": valid_ideas()})
    all_worded = [dict(x, word=x["word"] or "ZOOM") for x in valid_ideas()]
    rig_models(monkeypatch, rig, answer={"ideas": all_worded})
    got2 = LC.ideas(paper(), script())
    assert got2[-1]["word"] == "" and got2[0]["word"] and sum(1 for x in got2 if not x["word"]) >= 1


# ------------------------------------------------------------------ the order
def test_the_order_is_the_one_template_filled_from_the_idea(rig):
    from whatifs import loudcover as LC
    text = LC.order(valid_ideas()[0], script())
    slots = ["The attached picture shows how OUR DRAWN PEOPLE look", "NOBODY realistic", "green cardigan", "Create one new image, 16:9 landscape: the thumbnail of our own animated film " + TITLE + ", which every grown-up of 18 to 34 has to click.",
             "THE SITUATION:", "LEFT, big, from the waist up, cut by the edge:", "slamming the kettle down as the steam bursts out", "RIGHT, enormous", "a bald boss in a red tie recoiling", "Opposite feelings",
             "PLACE: electric blue sky, hot orange burst, small and out of focus.", "key visual of an expensive animated film for grown-ups", "five fingers on every hand", "strong painted light, molten gold from one side", LC.KINDS["WISH"], "a muted background with one warm accent, never black", "NOT childish, not ugly, no wide-open grin",
             'TEXT: only this, across the top, huge, thick black outline, in quotation marks: "FREEZE", all of it in ', "No other text, no logo, no border.", "Nothing important in the lower right corner."]
    idx = [text.index(s) for s in slots]
    assert idx == sorted(idx), list(zip(slots, idx))
    plain = LC.order(valid_ideas()[1], script())
    assert "TEXT: none, no letters anywhere" in plain and "only this" not in plain
    assert "{TITLE}" in LC.TEMPLATE and "{" not in text and "EXPLODES" not in text and "cinematic" not in text and text.isascii() and len(text) <= 3400


# ------------------------------------------------------------------ measured by code
def test_measure_names_dark_grey_busy_and_wrong_shape(tmp_path):
    from whatifs import loudcover as LC
    assert (LC.REF_BRIGHTNESS_MIN, LC.REF_BRIGHTNESS_MAX, LC.REF_MEAN_SATURATION) == (55, 190, 0.35)
    good = loud_image(str(tmp_path / "good.jpg"))
    faults, facts = LC.measure(good)
    assert faults == [] and 55 <= facts["brightness"] <= 190 and facts["saturation"] >= 0.35
    assert any(c == "brightness" for c, _ in LC.measure(loud_image(str(tmp_path / "d.jpg"), "dark"))[0])
    assert any(c == "colour" for c, _ in LC.measure(loud_image(str(tmp_path / "g.jpg"), "grey"))[0])
    assert any(c == "corner" for c, _ in LC.measure(loud_image(str(tmp_path / "b.jpg"), "busy"))[0])
    assert any(c == "shape" for c, _ in LC.measure(loud_image(str(tmp_path / "u.jpg"), "upright"))[0])


# ------------------------------------------------------------------ making
def test_make_buys_each_idea_once_inside_the_purse_keeps_it_and_looks_once_together(rig, monkeypatch):
    from whatifs import comicfilm as CF, loudcover as LC
    rig_models(monkeypatch, rig)
    cands = LC.make(paper(), script(), rig["dir"], rig["ref"])
    assert len(cands) == 3 and all(not c["faults"] for c in cands)
    got = buys(rig["events"])
    assert [b["kind"] for b in got] == ["pic_google_wide"] * 3
    assert all(b["ep"] == "SCLOUD1" and b["refs"] == [rig["ref"]] and b["ref_exists"] == [True] for b in got)
    assert all("OUR DRAWN PEOPLE" in b["text"] for b in got)
    seq = [(e["event"], e.get("what") or e.get("what") or os.path.basename(e.get("path", ""))) for e in rig["events"]]
    for i in range(3):
        pays_at = [k for k, e in enumerate(rig["events"]) if e["event"] == "pays" and e["what"] == f"the loud cover {i + 1}"]
        buy_at = [k for k, e in enumerate(rig["events"]) if e["event"] == "buy" and os.path.basename(e["path"]) == f"loud{i + 1}.jpg"]
        store_at = [k for k, e in enumerate(rig["events"]) if e["event"] == "store" and e["what"] == f"loudcover{i + 1}"]
        assert pays_at and buy_at and store_at and pays_at[0] < buy_at[0] < store_at[0], (i, seq)
        assert rig["events"][pays_at[0]]["need"] == CF.picture_inr() and rig["events"][pays_at[0]]["after"] == "check"
    assert [e["what"] for e in rig["events"] if e["event"] == "store" and e["what"].startswith("loudcover")] == [f"loudcover{i}" for i in range(1, 4)]
    assert len(rig["looked"]) == 1 and rig["looked"][0]["n"] == 1 and rig["looked"][0]["episode"] == "SCLOUD1"
    assert rig["looked"][0]["sheet"] == (960, 180)      # one sheet, 320 pixels wide each
    assert "which would you click" not in rig["looked"][0]["prompt"].lower()
    assert "FREEZE" in rig["looked"][0]["prompt"] and "in half a second" in rig["looked"][0]["prompt"]


def test_a_failed_picture_gets_one_second_try_with_its_fault_named(rig, monkeypatch):
    from whatifs import loudcover as LC
    ideas = valid_ideas()      # only one of the five passes at first: two differing ones are wanted before nothing more is bought
    rig_models(monkeypatch, rig, fail_first_at=2, fail_moments={ideas[i]["moment"] for i in (2, 3, 4)})
    cands = LC.make(paper(), script(), rig["dir"], rig["ref"])
    got = buys(rig["events"])
    assert len(got) == 7 and not cands[0]["faults"] and not cands[1]["faults"]
    assert [os.path.basename(g["path"]) for g in got[-2:]] == ["loud2b.jpg", "loud3b.jpg"]      # three differing ones are wanted: the shared two second tries
    assert "Fix this fault" in got[-2]["text"] and "hero" in got[-2]["text"]
    assert len(rig["looked"]) == 5      # the three, the fourth, the fifth, the two second tries


def test_at_most_two_second_tries_in_all_for_a_film(rig, monkeypatch):
    from whatifs import loudcover as LC
    ideas = valid_ideas()
    rig_models(monkeypatch, rig, fail_moments={ideas[1]["moment"], ideas[2]["moment"], ideas[3]["moment"], ideas[4]["moment"]})
    cands = LC.make(paper(), script(), rig["dir"], rig["ref"])
    got = buys(rig["events"])
    assert len(got) == 7 and sum(1 for b in got if b["path"].endswith("b.jpg")) == 2
    assert [not c["faults"] for c in cands] == [True, False, False, False, False]


def test_a_dark_grey_picture_is_lifted_by_code_and_retried_for_the_colour_code_cannot_give(rig, monkeypatch):
    from whatifs import loudcover as LC
    ideas = valid_ideas()
    rig_models(monkeypatch, rig, plan=("dark",), fail_moments={ideas[i]["moment"] for i in (1, 2, 3, 4)})
    cands = LC.make(paper(), script(), rig["dir"], rig["ref"])
    got = buys(rig["events"])
    assert len(got) == 7 and not cands[0]["faults"]
    assert "mean saturation" in got[5]["text"] and "brightness" not in got[5]["text"] and got[5]["path"].endswith("loud1b.jpg")      # K83: the light is mended by code; a picture without any colour still gets its one second painting


def test_no_look_answer_means_no_picture_passes(rig, monkeypatch):
    from whatifs import loudcover as LC, models as M
    rig_models(monkeypatch, rig)
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: None)
    cands = LC.make(paper(), script(), rig["dir"], rig["ref"])
    assert cands and all(c["faults"] for c in cands)


def test_the_reference_is_a_kept_painted_picture_when_one_lies_there(rig, monkeypatch):
    from whatifs import loudcover as LC
    painted = os.path.join(rig["dir"], "painted_a.jpg"); loud_image(painted)
    rig_models(monkeypatch, rig)
    LC.make(paper(), script(), rig["dir"], None)
    assert buys(rig["events"])[0]["refs"] == [painted]


# ------------------------------------------------------------------ pick
def _cand(n, idea, path, brightness, saturation, faults=()):
    return {"n": n, "idea": idea, "path": path, "faults": list(faults), "facts": {"brightness": brightness, "saturation": saturation}}


def test_pick_takes_the_two_that_differ_most_brighter_first_and_notes_the_row(tmp_path):
    from PIL import Image
    from whatifs import clickrules as CK, loudcover as LC
    ideas = valid_ideas()
    same = dict(ideas[0])
    paths = {}
    for k, colour in enumerate(((200, 40, 200), (240, 120, 10), (20, 200, 60))):
        p = str(tmp_path / f"c{k}.jpg"); Image.new("RGB", (1280, 720), colour).save(p); paths[k] = p
    cands = [_cand(1, ideas[0], paths[0], 150, 0.6),
             _cand(2, same, paths[1], 185, 0.9),     # brighter, but the same moment and thing as 1
             _cand(3, ideas[2], paths[2], 160, 0.7)]
    out = LC.pick(cands, str(tmp_path), "SCLOUD9")
    assert [os.path.basename(x) for x in out] == ["cover1.jpg", "cover2.jpg"]
    assert [Image.open(x).size for x in out] == [(1280, 720)] * 2
    assert all(os.path.getsize(x) < 2 * 1024 * 1024 for x in out)
    assert _near(out[0], (240, 120, 10), at=(8, 8))
    assert _near(out[1], (20, 200, 60), at=(8, 8))
    row = CK.row("SCLOUD9")
    assert row["loud_chosen"] and {x["word"] for x in row["loud_covers"]} == {"FREEZE", "TOO LATE"}
    assert len(row["loud_ideas"]) == 3
    one = LC.pick([_cand(1, ideas[0], paths[0], 150, 0.6)], str(tmp_path), "SCLOUD9")
    assert [os.path.basename(x) for x in one] == ["cover1.jpg"]
    assert LC.pick([_cand(1, ideas[0], paths[0], 150, 0.6, faults=[("hero", "no")])], str(tmp_path), "SCLOUD9") == []


# ------------------------------------------------------------------ the seams: a killed job never pays twice
def test_a_job_killed_in_a_loud_picture_does_not_buy_it_or_the_ideas_again(rig, monkeypatch):
    from whatifs import loudcover as LC
    rig_models(monkeypatch, rig, plan=("good", "kill"))
    p = paper()
    with pytest.raises(Killed):
        LC.make(p, script(), rig["dir"], rig["ref"])
    assert p.get("out") == "loudcover2" and "loudcover1" in rig["rows"] and "loudcover2" not in rig["rows"]
    assert len(rig["asked"]) == 1
    rig_models(monkeypatch, rig)
    cands = LC.make(p, script(), rig["dir"], rig["ref"])
    assert len(rig["asked"]) == 1      # the ideas are kept on the paper: not asked again
    bought = [os.path.basename(b["path"]) for b in buys(rig["events"])]
    assert bought == ["loud1.jpg", "loud2.jpg", "loud3.jpg", "loud4.jpg"]      # 2 Jan 2027: a third differing one is wanted
    assert "loudcover2" in p["loud_lost"]
    assert [not c["faults"] for c in cands] == [True, False, True, True]


def test_a_job_that_died_in_a_loud_picture_does_not_hold_the_film_at_its_restart(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF
    p = {"id": "SCLOUD8", "title": TITLE, "plan": {}, "flags": {}, "out": "loudcover2"}
    monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    def waits(*a, **k):
        raise CF.Waits("the next job goes on")
    monkeypatch.setattr(CF, "_pays", waits)
    with pytest.raises(CF.Waits):
        CF.make(p, str(tmp_path), None, have={})
    assert p.get("loud_lost") == ["loudcover2"] and not p.get("out")


# ------------------------------------------------------------------ comicfilm.covers
def _cover_rig(tmp_path, monkeypatch, rig):
    from whatifs import comicwrite as CW
    from tests.test_paintedcover_27dec import fake_stage
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f:
        json.dump({"clock": CW.estimate(lines())}, f)
    fake_stage(monkeypatch)
    loud_image(str(tmp_path / "hero_head.jpg"))      # our own people are always attached


def test_comicfilm_covers_goes_loud_first_when_the_cell_stands(tmp_path, monkeypatch, rig, setting):
    from whatifs import comicfilm as CF
    _cover_rig(tmp_path, monkeypatch, rig)
    rig_models(monkeypatch, rig)
    out = CF.covers(paper(), script(), str(tmp_path))
    assert [os.path.basename(x) for x in out] == ["cover1.jpg", "cover2.jpg"]
    got = buys(rig["events"])
    assert len(got) == 3 and all("OUR DRAWN PEOPLE" in b["text"] for b in got)
    assert all("animated cover from the attached drawing" not in b["text"] for b in got)
    assert _near(out[0], LOUD_BG)


def test_with_the_cell_off_nothing_loud_is_bought_and_the_painted_road_goes(tmp_path, monkeypatch, rig, setting):
    from whatifs import comicfilm as CF
    setting("LOUD_COVER_ON", "FALSE")
    _cover_rig(tmp_path, monkeypatch, rig)
    rig_models(monkeypatch, rig)
    CF.covers(paper(), script(), str(tmp_path))
    assert rig["asked"] == []
    got = buys(rig["events"])
    assert len(got) == 2 and all("animated cover from the attached drawing" in b["text"] for b in got)


def test_one_loud_passing_is_filled_by_the_painted_cover(tmp_path, monkeypatch, rig):
    from whatifs import comicfilm as CF
    from PIL import Image
    _cover_rig(tmp_path, monkeypatch, rig)
    ideas = valid_ideas()
    rig_models(monkeypatch, rig, fail_moments={ideas[k]["moment"] for k in (1, 2, 3, 4)})
    out = CF.covers(paper(), script(), str(tmp_path))
    assert _near(out[0], LOUD_BG)
    from tests.test_paintedcover_27dec import DRAWN_BG
    got = buys(rig["events"])
    assert sum(1 for b in got if "OUR DRAWN PEOPLE" in b["text"]) == 7 and sum(1 for b in got if "animated cover from the attached drawing" in b["text"]) == 2


def test_no_loud_idea_at_all_means_the_painted_road_whole(tmp_path, monkeypatch, rig):
    from whatifs import comicfilm as CF
    from PIL import Image
    _cover_rig(tmp_path, monkeypatch, rig)
    rig_models(monkeypatch, rig, answer={"ok": True})
    out = CF.covers(paper(), script(), str(tmp_path))
    got = buys(rig["events"])
    assert len(got) == 2 and all(b["text"].startswith("Make one 16:9 animated cover") for b in got)
    assert _near(out[0], (222, 96, 36), at=(8, 8))


def test_three_are_bought_when_two_of_three_pass(rig, monkeypatch):
    from whatifs import loudcover as LC
    ideas = valid_ideas()
    rig_models(monkeypatch, rig, fail_moments={ideas[2]["moment"]})
    cands = LC.make(paper(), script(), rig["dir"], rig["ref"])
    assert len(buys(rig["events"])) == 4 and len(rig["looked"]) == 2 and len(cands) == 4      # 2 Jan 2027: three differing pictures are wanted


def test_the_fourth_is_bought_when_only_one_of_three_passes(rig, monkeypatch):
    from whatifs import loudcover as LC
    ideas = valid_ideas()
    rig_models(monkeypatch, rig, fail_moments={ideas[1]["moment"], ideas[2]["moment"]})
    LC.make(paper(), script(), rig["dir"], rig["ref"])
    assert [os.path.basename(b["path"]) for b in buys(rig["events"])] == [f"loud{i}.jpg" for i in (1, 2, 3, 4, 5)]


def test_a_moment_told_in_other_words_passes_when_the_look_says_it_tells(rig, monkeypatch):
    from whatifs import loudcover as LC, models as M
    rig_models(monkeypatch, rig)
    def look(system, prompt, images, **k):
        n = [int(m) for m in re.findall(r"^(\d+): word:", prompt, re.M)]
        words = dict((int(a), b.strip()) for a, b in re.findall(r"^(\d+): word: (.*?); moment:", prompt, re.M))
        return {"covers": [{"n": i, "hero": "yes", "fingers": "yes", "words": "" if words[i] == "(none)" else words[i], "only_words": "yes", "mark": "no",
                            "realistic": "no", "seen": "a flying bus", "tells": "yes", "scary": "no", "ugly": "no"} for i in n]}
    monkeypatch.setattr(M, "ask_vision", look)
    cands = LC.make(paper(), script(), rig["dir"], rig["ref"])
    assert cands and all(not c["faults"] for c in cands) and cands[0]["facts"]["seen"] == "a flying bus"


# ------------------------------------------------------------------ what a stranger feels (30 Dec)
def test_the_maker_asks_what_a_stranger_feels_and_the_painter_is_told(rig, monkeypatch):
    from whatifs import loudcover as LC
    a = valid_ideas(); a[0] = dict(a[0], feeling="I want to be the one they all stare at.")
    rig_models(monkeypatch, rig, answer={"ideas": a})
    got = LC.ideas(paper(), script()); said = rig["asked"][0]["prompt"]
    assert said.index(LC.FEELING) < said.index("THE RULES, IN THIS ORDER")
    assert got[0]["feeling"].startswith("I want to be") and all("feeling" not in x for x in got[1:])
    assert "WHOEVER SEES IT FEELS AT ONCE: I want to be the one they all stare at." in LC.order(got[0], script())
    assert "WHOEVER SEES IT" not in LC.order(got[1], script())


@pytest.mark.parametrize("answer,stands", [("yes", False), ("no", True), (None, True)])
def test_a_body_on_show_never_goes_out(answer, stands, tmp_path, monkeypatch):
    from PIL import Image
    from whatifs import loudcover as LC, models as M
    f = str(tmp_path / "c1.png"); Image.new("RGB", (1280, 720), (240, 160, 40)).save(f)
    row = {"n": 1, "hero": "yes", "fingers": "yes", "words": "", "only_words": "yes", "mark": "no", "realistic": "no", "seen": "x", "tells": "yes", "scary": "no", "ugly": "no"}
    if answer: row["indecent"] = answer
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: {"covers": [row]})
    c = {"idea": {"moment": "x", "word": ""}, "path": f, "faults": []}
    LC._vision([c], str(tmp_path), {"id": "X"}, "sheet.jpg")
    assert (not any(code == "indecent" for code, _ in c["faults"])) is stands
    assert LC._colour_only(c) is False or stands        # never let through as a mere note
