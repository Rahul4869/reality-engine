"""The upright scene (whatifs/scenecut.py): one run of a public film drawn again by an upright camera as its Short. Offline, WI_FAKE=1, a made-up and trivial film."""
import datetime as dt, json, os, shutil, subprocess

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
def test_one_function_reads_the_mark_and_every_reader_of_a_story_knows_the_row(setting):
    row = {"id": "SH1", "kind": "short", "slate": SC.MARK + LID + "#SH1", "title": "So who will pour the tea now?"}
    assert SC.scene_of(row) == LID and SC.scene_of({"slate": "story:kettle"}) == "" and SC.scene_of({"slate": ""}) == "" and SC.scene_of({}) == ""
    assert SEO.is_story(row) and ST.told(row) and REL.drawn(row) and REL.ai_answer(row) is False
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": LID, "kind": "setfilm", "format": "comic", "yt_id": "vidLONG1234", "status": "POSTED"}])
    assert SC.long_of(row) == "vidLONG1234" and SC.long_of({"slate": "story:kettle"}) == ""


# ------------------------------------------------------------------ the choice
def test_the_scene_is_one_room_20_to_45_seconds_with_a_question_and_its_answer_and_never_the_end():
    script, voice = film()
    c = SC.choose(script, voice)
    assert c["i"] <= 14 and c["j"] == 15 and script["lines"][c["i"]]["place"] == "garden" and c["i"] >= 8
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

def test_a_second_scene_of_a_film_never_takes_the_same_lines():
    script, voice = film()
    c = SC.choose(script, voice)
    assert SC.choose(script, voice, [(c["i"], c["j"])]) is None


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
    assert diff and diff[1] >= 260 and diff[3] <= 1660 and diff[0] >= SC.RIGHT - 20 and diff[2] <= 1080 - SC.RIGHT + 20

def test_the_title_is_never_the_long_film_s():
    assert SC.title_of("What if your kettle could fly?", {"question": "So who will pour the tea now?"}) == "So who will pour the tea now?"
    assert SC.title_of("What if your kettle could fly?", {"question": ""}) == "What if your kettle could fly? (one moment)"


# ------------------------------------------------------------------ the switch, which film, how many
def _long(lid=LID, ts=NOW - dt.timedelta(days=1)):
    core.store().append("Specials", [{"ts": core.iso(ts), "id": lid, "kind": "setfilm", "format": "comic", "title": "What if your kettle could fly?", "yt_id": "vid" + lid[-8:], "status": "POSTED"}])

def test_switch_off_is_nothing(monkeypatch):
    assert core.DEFAULTS["SCENE_ON"][0] == "FALSE" and SC.on() is False
    _long(); monkeypatch.setattr(PUB, "yt_status", lambda *_: pytest.fail("nothing is asked while it is off"))
    before = len(core.store().rows("Stories"))
    assert SC.due(NOW) == "" and SC.run(LID, NOW) == {"ok": False, "skipped": "off"} and len(core.store().rows("Stories")) == before

def test_one_scene_a_film_and_a_second_only_after_1500_views(setting):
    setting("SCENE_ON", "TRUE"); _long()
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SC_private", "kind": "setfilm", "format": "comic", "yt_id": "", "status": "MADE"}])
    assert SC.due(NOW) == LID
    SC._keep(LID, {"made": [{"ep": "SHa", "i": 9, "j": 15}], "now": None, "no": ""}, NOW)
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SHa", "kind": "short", "yt_id": "vidshort111", "views_7d": "900", "status": "POSTED"}])
    assert SC.due(NOW) == ""
    core.store().update("Specials", "id", "SHa", {"views_7d": "1500"})
    assert SC.due(NOW) == LID
    SC._keep(LID, {"made": [{"ep": "SHa", "i": 9, "j": 15}, {"ep": "SHb", "i": 1, "j": 7}], "now": None, "no": ""}, NOW)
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
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=size={SC.SIZE[0]}x{SC.SIZE[1]}:rate=30", "-frames:v", str(sheet["frames"]), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "35", out], check=True, timeout=300)
        return out
    monkeypatch.setattr(SC, "draw", draw); monkeypatch.setattr(PUB, "yt_status", lambda *_: "public")
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))
    return drawn

def test_the_road_of_one_scene_to_its_row(road, tmp_path, monkeypatch):
    _long(); _kept(tmp_path, *film())
    got = SC.run(LID, NOW)
    assert got["ok"], got
    row = next(r for r in core.store().rows("Specials") if r.get("id") == got["id"])
    assert row["kind"] == "short" and SC.scene_of(row) == LID and row["status"] == SH.HAND_WAITS and row["checks"] == "pass" and row["made"] and row["file"] and row["cover"]
    assert row["title"] == "So who will pour the tea now?" and row["format"] == "D" and float(row["sec"]) == pytest.approx(got["seconds"])
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height:format=duration", "-of", "csv=p=0", got["path"]], capture_output=True, text=True).stdout.split()
    assert r[0] == "1080,1920" and float(r[-1]) == pytest.approx(got["seconds"], abs=0.15)
    assert DOOR.stills_answer(got["id"]) == "pass"
    assert SC._state(LID)["made"][0]["ep"] == got["id"] and SC._state(LID)["now"] is None
    assert SC.due(NOW) == "" and len(road) == 1
    again = SC.run(LID, NOW + dt.timedelta(hours=1))      # asked a second time: the same lines are never cut twice
    assert not again["ok"] and len(road) == 1

def test_no_room_in_the_month_nothing_is_drawn_and_the_job_is_taken_up_later(road, tmp_path, monkeypatch):
    _long(); _kept(tmp_path, *film()); asked = []
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (False, "the month is spent"))[1])
    got = SC.run(LID, NOW)
    assert not got["ok"] and got["why"] == "the month is spent" and asked == [0.0] and road == [] and SC.due(NOW) == LID
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))
    got2 = SC.run(LID, NOW + dt.timedelta(hours=2))
    assert got2["ok"] and got2["id"] == got["id"] and len(road) == 1

def test_a_job_that_breaks_after_the_drawing_does_not_draw_again(road, tmp_path, monkeypatch):
    _long(); _kept(tmp_path, *film()); real = SC.join
    monkeypatch.setattr(SC, "join", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the machine stopped")))
    assert not SC.run(LID, NOW)["ok"] and len(road) == 1
    monkeypatch.setattr(SC, "join", real)
    assert SC.run(LID, NOW + dt.timedelta(hours=1))["ok"] and len(road) == 1
