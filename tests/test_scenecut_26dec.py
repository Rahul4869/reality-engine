"""The upright scene (whatifs/scenecut.py): one run of a public film drawn again by an upright camera as its Short. Offline, WI_FAKE=1, a made-up and trivial film."""
import datetime as dt, json, os, pathlib, subprocess

import pytest
from whatifs import core, publicdoor as DOOR, publish as PUB, release as REL, scenecut as SC, seo as SEO, setfilm as SF, shorts2 as SH, storyshort as ST

NOW = dt.datetime(2026, 12, 26, 9, 0, tzinfo=dt.timezone.utc)
LID = "SC20261225090000"
LINE_S, GAP = 3.6, 0.4


def film(n=24, ask=(14, 15), answer=22, moments=(), places=None):
    """n lines of 3.6 s: line 0 says the wish, ask[0] asks and ask[1] answers, `answer` is the title's own answer. Lines 0-7 kitchen, 8-19 garden, the rest roof."""
    place = places or (lambda i: "kitchen" if i < 8 else "garden" if i < 20 else "roof")
    say = [f"Then the kettle moves a little on the table {i}." for i in range(n)]
    say[0] = "What if your kettle could fly?"
    if ask: say[ask[0]], say[ask[1]] = "So who will pour the tea now?", "The cat will, and it does it well."
    lines = [{"say": s, "who": "", "place": place(i), "answer": i == answer} for i, s in enumerate(say)]
    words, ls, us = [], [], []
    for i, s in enumerate(say):
        a = i * (LINE_S + GAP); w = s.split(); d = LINE_S / len(w); first = len(words)
        got = [{"w": x, "s": round(a + k * d, 3), "e": round(a + (k + 1) * d, 3)} for k, x in enumerate(w)]
        words += [{"w": g["w"], "t0": g["s"], "t1": g["e"]} for g in got]; ls.append({"first": first, "last": len(words) - 1, "who": "NAR"}); us.append({"line": i, "who": "NAR", "start": got[0]["s"], "end": got[-1]["e"], "words": got})
    rows = [{"line": i, "word": 0, "kind": "scene", "place": place(i), "set": place(i), "camera": {"size": "waist", "on": "all", "move": "still"},
             "who": [{"person": "TOM", "action": "talk", "face": "calm", "at": "a"}, {"person": "ANN", "action": "listen", "face": "surprised" if i == 12 else "calm", "at": "b"}]} for i in range(n)]
    script = {"lines": lines, "rows": rows, "paper": {"moments": list(moments)}, "plan": {}, "drawer": "stage"}
    return script, {"seconds": words[-1]["t1"], "units": us, "clock": {"words": words, "lines": ls}}


# ------------------------------------------------------------------ the mark
def _cut(ep, lid=LID, n=2, **more):
    return dict({"ts": core.iso(NOW), "id": ep, "kind": "short", "format": "D", "slate": f"story:{lid}.{n}", "turns": f"story_scene_of={lid};story_scene={n}", "title": "So who will pour the tea now?", "script": f"What if {ep}?", "made": core.iso(NOW)}, **more)

def test_one_function_reads_the_mark_and_every_reader_of_a_story_knows_the_row(setting):
    row = _cut("SH1")
    assert SC.mark(row) == (LID, "2") and SC.scene_of(row) == LID and SC.mark({"turns": "stake=a;count=b"}) == ("", "") and SC.scene_of({}) == ""
    assert SEO.is_story(row) and ST.told(row) and REL.drawn(row) and REL.ai_answer(row) is False
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": LID, "kind": "setfilm", "format": "comic", "yt_id": "vidLONG1234", "status": "POSTED"}])
    assert SC.long_of(row) == "vidLONG1234" and SC.long_of({"slate": "story:kettle"}) == ""
    tx = REL.texts(dict(row, script="What if your kettle could fly?"))
    assert "youtu.be" not in tx["youtube"]["description"] and "https://youtu.be/vidLONG1234" in tx["facebook"]["description"] and "youtu.be" not in tx["instagram"]["caption"]
    assert tx["youtube"]["category"] == SEO.CATEGORY == "24" and "#science" not in tx["youtube"]["description"].lower()

def test_the_same_scene_is_refused_and_another_scene_of_the_film_goes_out_on_another_day(monkeypatch):
    core.store().append("Specials", [_cut("SHa", yt_id="vidshort111", status="POSTED")])
    core.store().append("Specials", [_cut("SHsame"), _cut("SHother", n=3), _cut("SHelse", lid="SC20261201000000")])
    row = lambda i: next(r for r in core.store().rows("Specials") if r.get("id") == i)
    assert REL._twin(row("SHsame")) == "SHa" and REL._twin(row("SHother")) == "" and REL._twin(row("SHelse")) == ""
    from whatifs.notify import IST
    at = dt.datetime(2026, 12, 26, 0, 30, tzinfo=IST)
    monkeypatch.setattr(REL, "outs", lambda *a, **k: [("SHa", at)]); monkeypatch.setattr(REL, "DAY_H", 1); monkeypatch.setattr(REL, "DAY_FILMS", 5)
    setting_free = at + dt.timedelta(hours=20)
    assert REL._same_day("SHother", setting_free) is True and REL._same_day("SHelse", setting_free) is False
    assert REL._same_day("SHother", at + dt.timedelta(hours=26)) is False


# ------------------------------------------------------------------ the choice
def test_the_scene_is_one_room_20_to_45_seconds_with_a_question_and_its_answer_and_never_the_end():
    script, voice = film()
    c = SC.choose(script, voice)
    assert c["scene"] == 2 and c["i"] <= 14 and c["j"] == 15 and script["lines"][c["i"]]["place"] == "garden" and c["i"] >= 8
    assert 20.0 <= c["t1"] - c["t0"] <= 45.0 and 26.5 <= c["seconds"] <= 59.0 and c["pre"] is True and c["w"] == 0
    at = SC.times(voice)
    assert c["t0"] == pytest.approx(at[c["i"]][0]) and at[15][1] <= c["t1"] <= at[15][1] + SC.TAIL_S

def test_the_film_s_own_answer_and_its_last_line_stay_for_the_long_film():
    script, voice = film(ask=(21, 22), answer=22, places=lambda i: "kitchen")
    assert SC.choose(script, voice) is None
    script, voice = film(ask=(22, 23), answer=None, places=lambda i: "kitchen")      # the question's answer is the film's very last line
    assert SC.choose(script, voice) is None

def test_no_question_and_answer_no_scene_and_a_planted_thing_counts():
    script, voice = film(ask=None)
    assert SC.choose(script, voice) is None
    script["lines"][10]["plant"] = "spoon"; script["lines"][16]["pay"] = "spoon"
    c = SC.choose(script, voice)
    assert c["i"] <= 10 and c["j"] == 16

def test_the_big_moment_goes_before_the_deeds_and_without_it_the_most_deeds_win():
    script, voice = film(ask=(5, 6))
    script["lines"][14]["say"], script["lines"][15]["say"] = "So who will pour the tea now?", "The cat will, and it does it well."
    for i in range(10, 18): script["rows"][i]["who"][0]["action"] = "jump"
    assert SC.choose(script, voice)["j"] == 15
    script["paper"]["moments"] = [{"line": 1}]
    c = SC.choose(script, voice)
    assert c["j"] == 6 and c["i"] <= 1 and c["pre"] is (c["i"] > 0)      # the run holds the film's "What if ..." itself

def test_two_are_in_the_picture_by_second_two():
    script, voice = film()
    for i, r in enumerate(script["rows"]): r["who"] = r["who"][:1]
    assert SC.choose(script, voice) is None

def test_a_second_short_of_a_film_is_of_another_of_its_scenes():
    script, voice = film()
    assert SC.places(script["lines"])[7:9] == [1, 2] and SC.choose(script, voice)["scene"] == 2
    assert SC.choose(script, voice, [2]) is None
    script["lines"][5]["say"], script["lines"][6]["say"] = "So where did the spoon go?", "Into the tea, of course."
    assert SC.choose(script, voice, [2])["scene"] == 1


# ------------------------------------------------------------------ the paper, the clock, the words
def test_the_paper_runs_without_a_gap_and_the_what_if_stands_before_it():
    script, voice = film(); c = SC.choose(script, voice); p = SC.paper(script, voice, c)
    assert p["fps"] == SC.FPS == 25 and p["shots"][0]["from"] == 0 and p["shots"][-1]["to"] == p["frames"] and p["frames"] == pytest.approx(c["seconds"] * SC.FPS, abs=2)
    assert all(a["to"] == b["from"] for a, b in zip(p["shots"], p["shots"][1:]))
    lead = p["shots"][0]
    assert lead["row"] == c["s"] and lead["camera"]["move"] == "still" and lead["camera"]["on"] == "all" and p["shots"][1]["row"] == c["i"]
    assert script["rows"][c["s"]]["camera"] == {"size": "waist", "on": "all", "move": "still"}      # the film's own rows are not written over
    assert p["said"][0]["w"] == "What" and p["said"][0]["t0"] < 0.1 and p["said"][-1]["t1"] <= p["frames"] / SC.FPS
    u = SC.units(script, voice, c); parts = SC.pieces(voice, c)
    assert [x["line"] for x in u] == [0] + list(range(c["i"], c["j"] + 1))
    assert u[1]["start"] == pytest.approx(parts[0][2], abs=0.001) and u[-1]["end"] <= sum(x[2] for x in parts) + 0.001
    assert u[0]["words"][0]["s"] == pytest.approx(0.0, abs=0.001)

def test_the_words_stand_inside_the_free_area(tmp_path):
    script, voice = film(); c = SC.choose(script, voice)
    text = open(SC.captions(SC.units(script, voice, c), str(tmp_path / "a.ass")), encoding="utf-8").read()
    style = next(x for x in text.splitlines() if x.startswith("Style: Cap")).split(",")
    align, left, right, foot = int(style[18]), int(style[19]), int(style[20]), int(style[21])
    assert "PlayResX: 1080" in text and "PlayResY: 1920" in text and align == 2
    assert left >= SC.RIGHT and right >= SC.RIGHT and foot >= SC.LOW and 1920 - foot - 2 * int(style[2]) >= SC.TOP
    assert text.count("Dialogue:") > 10

def test_the_cover_has_two_or_three_words_between_row_260_and_row_1660(tmp_path):
    from PIL import Image, ImageChops
    frame = str(tmp_path / "f.png"); Image.new("RGB", (1080, 1920), (40, 90, 60)).save(frame)
    assert SC.cover_words("What if your kettle could fly?") == "KETTLE COULD FLY"
    assert 2 <= len(SC.cover_words("What if you could freeze time?").split()) <= 3
    out = SC.cover(frame, "What if you were the last person awake in the whole town?", str(tmp_path / "c.png"))
    diff = ImageChops.difference(Image.open(out).convert("RGB"), Image.new("RGB", (1080, 1920), Image.open(out).convert("RGB").getpixel((5, 5)))).point(lambda v: 255 if v > 40 else 0).getbbox()
    assert diff and diff[1] >= 1000 and diff[3] <= 1660 and diff[0] >= SC.RIGHT - 20 and diff[2] <= 1080 - SC.RIGHT + 20

def test_the_title_is_never_the_long_film_s():
    assert SC.title_of("What if your kettle could fly?", {"question": "So who will pour the tea now?"}) == "So who will pour the tea now?"
    got = SC.title_of("What if your kettle could fly?", {"question": ""})
    assert got != "What if your kettle could fly?" and len(got) <= 60 and "(one moment)" not in got.lower()


# ------------------------------------------------------------------ the switch, which film, how many
def _long(lid=LID, ts=NOW - dt.timedelta(days=1)):
    core.store().append("Specials", [{"ts": core.iso(ts), "id": lid, "kind": "setfilm", "format": "comic", "title": "What if your kettle could fly?", "yt_id": "vid" + lid[-8:], "status": "POSTED"}])

def test_switch_off_is_nothing(monkeypatch):
    assert core.DEFAULTS["SCENE_ON"][0] == "FALSE" and SC.on() is False
    _long(); monkeypatch.setattr(PUB, "yt_status", lambda *_: pytest.fail("nothing is asked while it is off"))
    before = len(core.store().rows("Stories"))
    assert SC.due(NOW) == "" and SC.run(LID, NOW) == {"ok": False, "skipped": "off"} and len(core.store().rows("Stories")) == before

def test_one_scene_a_film_and_a_second_only_after_1500_views(setting):
    setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "2"); _long()      # the cell ships 3 since 2 Jan 2027; the rule of the 1500 views is asked here with two
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SC_private", "kind": "setfilm", "format": "comic", "yt_id": "", "status": "MADE"}])
    assert SC.due(NOW) == LID
    SC._keep(LID, {"made": [{"ep": "SHa", "scene": 2}], "now": None, "no": ""}, NOW)
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SHa", "kind": "short", "yt_id": "vidshort111", "views_7d": "900", "status": "POSTED"}])
    assert SC.due(NOW) == ""
    core.store().update("Specials", "id", "SHa", {"views_7d": "1500"})
    assert SC.due(NOW) == LID
    SC._keep(LID, {"made": [{"ep": "SHa", "scene": 2}, {"ep": "SHb", "scene": 1}], "now": None, "no": ""}, NOW)
    assert SC.due(NOW) == ""


# ------------------------------------------------------------------ the whole road, with the drawer stood in
def _kept(tmp_path, script, voice):
    """The long film's files as setfilm keeps them: script, voices, finished film."""
    import numpy as np, soundfile as sf
    wd = str(tmp_path / "long"); os.makedirs(wd); rate = 16000; n = int(voice["seconds"] * rate) + rate
    a = np.zeros(n)
    for u in voice["units"]:
        x, y = int(u["start"] * rate), int(u["end"] * rate); a[x:y] = 0.2 * np.sin(2 * np.pi * 220 * np.arange(y - x) / rate)
    sf.write(os.path.join(wd, "voice.wav"), a, rate)
    for name, val in (("script.json", script), ("voice.json", voice)):
        with open(os.path.join(wd, name), "w", encoding="utf-8") as f: json.dump(val, f)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=gray:s=64x36:r=5:d={n / rate:.2f}", "-i", os.path.join(wd, "voice.wav"), "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", os.path.join(wd, "film.mp4")], check=True, timeout=300)
    p = {"id": LID}; SF._store(p, "script", wd, ["script.json"]); SF._store(p, "voice", wd, ["voice.wav", "voice.json"]); SF._store(p, "film", wd, ["film.mp4"])

@pytest.fixture
def road(monkeypatch, setting, tmp_path):
    drawn = []; setting("SCENE_ON", "TRUE"); setting("POST_BY_HAND_ON", "TRUE"); monkeypatch.setattr(SC, "WORK", str(tmp_path / "work"))
    def draw(sheet, wd, out):
        drawn.append(sheet)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=size={SC.SIZE[0]}x{SC.SIZE[1]}:rate={SC.FPS}", "-frames:v", str(sheet["frames"]), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "35", out], check=True, timeout=300)
        return out
    monkeypatch.setattr(SC, "draw", draw); monkeypatch.setattr(PUB, "yt_status", lambda *_: "public")
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))
    return drawn

def test_a_scene_waits_for_no_person_once_the_program_uploads(road, tmp_path, monkeypatch):
    from whatifs import handback as HB
    _long(); _kept(tmp_path, *film()); HB._keep({"mode": "program", "program_from": core.iso(NOW - dt.timedelta(days=9))}); went = []
    monkeypatch.setattr(SH, "_hand_over", lambda rec, *a, **k: went.append(rec["id"]) or {"status": "UPLOAD_PENDING"})
    got = SC.run(LID, NOW); row = next(r for r in core.store().rows("Specials") if r.get("id") == got["id"]); assert went == [got["id"]] and row["status"] != SH.HAND_WAITS

def test_a_scene_a_person_put_up_is_taken_and_holds_no_other_back(road, tmp_path, monkeypatch):
    """The practice January: the scene had no step on the ladder, so its file, put up by a person, was passed over without a word; two such films held every other Short back for 25 days (3 Shorts out instead of 10)."""
    from whatifs import ladder as LAD, shown as SHOWN
    _long(); _kept(tmp_path, *film()); got = SC.run(LID, NOW); row = lambda: next(r for r in core.store().rows("Specials") if r.get("id") == got["id"]); assert row()["status"] == SH.HAND_WAITS and (LAD.row(got["id"]) or {}).get("state") == "MADE"
    monkeypatch.setattr(SH, "_look", lambda r, now, own="": ("vidHAND1234", "")); monkeypatch.setattr(SHOWN, "_ask", lambda ids: {i: {"status": {"privacyStatus": "private"}, "snippet": {}} for i in ids})
    monkeypatch.setattr(SH, "_fits", lambda r, vid: True); monkeypatch.setattr(DOOR, "verdict", lambda i: ("pass", {})); taken = []; monkeypatch.setattr(SH, "_hand_in", lambda r, vid, now: taken.append((r["id"], vid)))
    assert SH.posted_by_hand(NOW + dt.timedelta(hours=2)) == 1 and taken == [(got["id"], "vidHAND1234")]
    core.store().replace(LAD.TAB, []); taken.clear()      # its step could not be written: the film is taken all the same
    assert SH.posted_by_hand(NOW + dt.timedelta(hours=3)) == 1 and taken == [(got["id"], "vidHAND1234")]

def test_the_road_of_one_scene_to_its_row(road, tmp_path, monkeypatch):
    _long(); _kept(tmp_path, *film())
    got = SC.run(LID, NOW)
    assert got["ok"], got
    row = next(r for r in core.store().rows("Specials") if r.get("id") == got["id"])
    assert row["kind"] == "short" and SC.mark(row) == (LID, "2") and row["turns"] == f"story_scene_of={LID};story_scene=2" and row["status"] == SH.HAND_WAITS and row["checks"] == "pass" and row["made"] and row["file"] and row["cover"]
    assert row["title"] and len(row["title"]) <= 60 and row["title"] != "What if your kettle could fly?" and "(one moment)" not in row["title"].lower() and row["format"] == "D" and float(row["sec"]) == pytest.approx(got["seconds"])
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height:format=duration", "-of", "csv=p=0", got["path"]], capture_output=True, text=True).stdout.split()
    assert r[0] == "1080,1920" and float(r[-1]) == pytest.approx(got["seconds"], abs=0.15)
    said, why = DOOR.stills_answer(got["id"]); assert said == "void" and why["judge_looks"] is True and "NOT CHECKED" in why["why"]      # nobody looked at them: no pass is written
    assert SC._state(LID)["made"][0]["ep"] == got["id"] and SC._state(LID)["now"] is None
    assert SC.due(NOW) == "" and len(road) == 1
    again = SC.run(LID, NOW + dt.timedelta(hours=1))      # asked a second time: the same lines are never cut twice
    assert not again["ok"] and len(road) == 1

def test_no_room_in_the_month_nothing_is_drawn_and_the_job_is_taken_up_later(road, tmp_path, monkeypatch):
    from whatifs import governor as GOV      # 2 Jan 2027: a Short asks for its own words and its judge, no longer for Rs 0
    _long(); _kept(tmp_path, *film()); asked = []
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (False, "the month is spent"))[1])
    got = SC.run(LID, NOW)
    assert not got["ok"] and got["why"] == "the month is spent" and asked == [GOV.film_short_inr()] and road == [] and SC.due(NOW) == "" and SC.due(NOW + dt.timedelta(hours=SC.ROOM_REST_H, minutes=1)) == LID      # 1 Jan 2027: it steps back for six hours, so that the other films are asked, and is named again
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))
    got2 = SC.run(LID, NOW + dt.timedelta(hours=2))
    assert got2["ok"] and got2["id"] == got["id"] and len(road) == 1

def test_a_job_that_breaks_after_the_drawing_does_not_draw_again(road, tmp_path, monkeypatch):
    _long(); _kept(tmp_path, *film()); real = SC.join
    monkeypatch.setattr(SC, "join", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the machine stopped")))
    assert not SC.run(LID, NOW)["ok"] and len(road) == 1
    monkeypatch.setattr(SC, "join", real)
    assert SC.run(LID, NOW + dt.timedelta(hours=1))["ok"] and len(road) == 1


# ------------------------------------------------------------------ the upright camera (whatifs/stage/shot.js), sums only: node runs it
JS = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage" / "shot.js"
VIEWS = {"front": {"p": [0.2, 1.45, 5.6], "look": [0.2, 1.15, 0], "fov": 38}, "left": {"p": [-2.7, 1.6, 4.3], "look": [1.3, 1.05, 0.6], "fov": 42}, "right": {"p": [2.9, 1.6, 4.3], "look": [-1.2, 1.05, 0.6], "fov": 42}}
TOM, ANN = {"x": -0.9, "z": 1.0}, {"x": 1.6, "z": 1.4}


def upright(on, size, people, move="still", lead=None):
    """What picks() does for one upright shot: (the camera's words as they end, the box of each head, 0 to 1 from the left and from below)."""
    code = (f"import * as S from {json.dumps(JS.as_uri())}; const D = {json.dumps({'cam': {'view': 'front', 'on': on, 'size': size, 'move': move}, 'views': VIEWS, 'people': people, 'lead': lead})}; "
            "const s = { cam: D.cam, people: D.people, things: {}, say: [], lead: D.lead }, a = 9 / 16; const got = S.upright(s, D.views, a); const c = S.camera(s.cam, D.views, D.people, {}, a, 0, null, got.pick); "
            "console.log(JSON.stringify([s.cam, Object.fromEntries(Object.entries(D.people).map(([n, m]) => [n, S.headBox(c, m, a)]))]))")
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60); assert r.returncode == 0, r.stderr[-900:]
    return json.loads(r.stdout)

def _free(box): return box and box[0] >= 0.0 and box[1] <= 1 - SC.RIGHT / 1080 + 0.01 and box[2] >= SC.LOW / 1920 and box[3] <= 1 - SC.TOP / 1920

def test_an_upright_head_stands_in_the_free_rows_at_every_size():
    for size in ("eyes", "face", "waist", "whole"):
        cam, boxes = upright("tom", size, {"tom": TOM})
        assert _free(boxes["tom"]), (size, boxes)
        assert cam["size"] == ("face" if size == "eyes" else size)
    cam, boxes = upright("all", "waist", {"tom": TOM, "ann": {"x": 0.0, "z": 1.3}})
    assert _free(boxes["tom"]) and _free(boxes["ann"]), boxes

def test_two_who_stand_far_apart_stand_closer_and_who_sits_is_not_moved():
    far = {"tom": {"x": -2.3, "z": 2.4}, "ann": {"x": 2.4, "z": 2.5}}
    cam, boxes = upright("all", "waist", far)
    assert cam["on"] == "all" and _free(boxes["tom"]) and _free(boxes["ann"]), (cam, boxes)      # they stand closer: both stay in the picture
    cam, boxes = upright("all", "waist", {n: dict(m, fixed=1) for n, m in far.items()}, lead="ann")      # who sits is not moved
    assert cam["on"] == "ann" and cam["size"] in ("waist", "face") and _free(boxes["ann"]), (cam, boxes)

def test_an_upright_picture_never_opens_wider_than_the_room():
    """26 Dec 2026, seen in a drawn sample: two far apart, one of them walking, were both kept, and the picture was half black above and below the kitchen."""
    walk = {"tom": {"x": 0.2, "z": 1.0}, "ann": {"x": -2.3, "z": 2.4, "to": {"x": 0.2, "z": 2.9}}}      # the kitchen's own spots: back, left to front
    cam, boxes = upright("all", "whole", walk, lead="ann"); assert cam["on"] == "ann" and cam["move"] == "follow" and _free(boxes["ann"]), (cam, boxes)
    cam, boxes = upright("all", "waist", {"tom": {"x": -0.9, "z": 1.2}, "ann": {"x": 0.9, "z": 1.2}}); assert cam["on"] == "all" and all(_free(b) for b in boxes.values()), boxes      # two who only stand come closer

def test_who_walks_is_followed_upright():
    cam, _boxes = upright("tom", "waist", {"tom": dict(TOM, to={"x": 1.8, "z": 2.4})})
    assert cam["move"] == "follow"


def test_the_sets_job_makes_the_scene_when_nothing_else_is_due(setting, monkeypatch):
    from whatifs import setfilm as SF2
    ran = []; monkeypatch.setattr(SF2, "_due", lambda now=None: ""); monkeypatch.setattr(SC, "due", lambda now=None: LID); monkeypatch.setattr(SC, "run", lambda lid, now=None: ran.append(lid) or {"ok": True, "id": "SH1"})
    monkeypatch.setattr("whatifs.manage.paused", lambda: False); monkeypatch.setattr("whatifs.comicfilm.due", lambda now=None: False)
    assert SF2.due(NOW) == "scene" and SF2.run(NOW)["ok"] and ran == [LID]
    monkeypatch.setattr(SF2, "_due", lambda now=None: "write"); assert SF2.due(NOW) == "write"      # the sets' own work goes first


def test_the_drawing_has_its_machine_in_the_job_of_the_sets():
    with open(".github/workflows/special.yml", encoding="utf-8") as f: y = f.read()
    assert "mesa-vulkan-drivers" in y and "cd whatifs/stage && npm ci --ignore-scripts" in y


def test_a_film_that_waits_for_its_hour_does_not_keep_the_public_ones_from_their_short(setting):
    """Practice days of 27 Dec 2026: the newest film was up and private until its hour; four public ones stood ready for four days and no Short was cut."""
    setting("SCENE_ON", "TRUE"); _long("SC20261220000001", NOW - dt.timedelta(days=3)); _long("SC20261222000002", NOW - dt.timedelta(hours=5))
    core.store().append("Stories", [{"ts": core.iso(NOW), "kind": "comicsend", "id": "SC20261222000002|send", "json": json.dumps({"n": 0, "at": core.iso(NOW + dt.timedelta(days=2))})}])
    assert SC.due(NOW) == "SC20261220000001" and SC.due(NOW + dt.timedelta(days=2, minutes=1)) == "SC20261222000002"

def test_a_film_that_is_not_public_for_another_reason_is_passed_over_too(setting, monkeypatch):
    setting("SCENE_ON", "TRUE"); _long("SC20261220000001", NOW - dt.timedelta(days=3)); _long("SC20261222000002", NOW - dt.timedelta(hours=5)); asked = []
    monkeypatch.setattr(PUB, "yt_status", lambda v: asked.append(v) or ("private" if v == "vid22000002" else "public")); monkeypatch.setattr(SC.SF, "_back", lambda film, *a, **k: {})
    assert SC.run(SC.due(NOW), NOW)["id"] == "SC20261220000001" and asked == ["vid22000002", "vid20000001"]
    monkeypatch.setattr(PUB, "yt_status", lambda v: "private"); assert SC.run("SC20261222000002", NOW) == {"ok": False, "skipped": "its film is not public yet", "id": "SC20261222000002"}

def test_the_line_that_leads_to_the_long_film_is_no_fault_and_any_other_link_is():
    """Practice days of 27 Dec 2026: the sheet of every Short cut from a long film failed on our own line, and a memo was written each time."""
    from whatifs import release as REL
    ours = "He waits at the window.\nFull story: https://youtu.be/vidLONG1234\n\nOriginal story and characters.\n#whatif"
    assert REL.text_issues("youtube", ours) == [] and REL.text_issues("facebook", ours) == []
    assert "a link" in REL.text_issues("youtube", ours + "\nhttps://example.com") and "a link" in REL.text_issues("youtube", "Full story: https://example.com/x")
    assert REL.text_issues("youtube", "Watch the full story on my channel") and REL.text_issues("youtube", ours.replace("\n\n", "\nFull story: https://youtu.be/vidLONG9999\n"))

def test_the_log_says_why_no_short_is_started_and_when_a_film_can_give_none(road, tmp_path, monkeypatch, capsys):
    """27 Dec 2026: thirteen jobs of the practice days said "no room" and none said why; a film without a question and its answer in one room gave no Short, unseen."""
    _long(); _kept(tmp_path, *film())
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (False, "two finished films wait")); r = SC.run(LID, NOW); out = capsys.readouterr().out; assert r["skipped"] == "no room" and "two finished films wait" in out
    monkeypatch.setattr(SC, "choose", lambda *a, **k: None); core.store().update("Stories", "id", LID, {"kind": "gone"}); r = SC.run(LID, NOW); out = capsys.readouterr().out; assert not r["ok"] and "a question and its answer" in out and LID in out

def test_the_writer_is_told_that_one_room_holds_a_question_and_its_answer():
    from whatifs import comicwrite as CW, storyshort as SS
    l4 = next(l for l in SS._file("LONG_LAW.md").splitlines() if l.startswith("L4.")); assert "the next line answers" in l4 and f"{SC.RUN_S[0]:g} to 35 s into a place" in l4 and f"over {CW.PLACE_MOST_S:g} s" in l4 and "one of two people asks" in l4      # counted on 23 films, 27 Dec 2026: the place fault is 95 s (was inside RUN_S at 35 s)
