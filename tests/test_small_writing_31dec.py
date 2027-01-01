"""31 Dec 2026 (C1-1, C1-2, C1-5): one small drawn ask at the end, two or three small search words on a Short, and a Short whose end hands over to its start. Offline, made-up stories only."""
import json, re, subprocess
import numpy as np
import pytest
from PIL import Image
from whatifs import comicwrite as CW, core, paintfilm as PF, scenecut as SC, shorts2 as SH

ASK = "Subscribe, or the kettle tells him"


@pytest.mark.parametrize("said", ["Please subscribe to the kettle", "Like and subscribe for the kettle", "Subscribe", "Subscribe and share the kettle", "the kettle sings again",
                                  "Subscribe before the old kettle tells every one of them", "", None, {"a": 1}])
def test_a_stock_or_empty_plea_is_never_drawn(said):
    assert CW.sub_ask_of(said) == ""


def test_an_ask_tied_to_the_story_stands_and_the_writer_is_asked_for_it():
    assert CW.sub_ask_of(f"  {ASK} ") == ASK and "sub_ask" in CW.SUB_ASK and "Subscribe" in CW.SUB_ASK
    import inspect; assert "SUB_ASK" in inspect.getsource(CW.spine_step)      # beside the spine, in the order the writer reads


def film(sub_ask=ASK):
    plan = lambda: {"layers": [], "secs": 5}
    return {"paper": {"sub_ask": sub_ask}, "painted": {"plans": [plan(), plan(), plan()], "shots": [{"t0": 0, "t1": 5}, {"t0": 5, "t1": 10}, {"t0": 10, "t1": 12}]}}


def test_the_ask_is_drawn_over_the_last_seconds_of_the_long_film_alone(setting):      # a film begun before the tail of 1 Jan 2027; with it: test_ending_1jan
    s = film(); got = PF.segments(s); fps = got[0]["fps"]; texts = [[q["text"] for q in g["plan"].get("letters") or []] for g in got]
    assert texts[0] == [] and ASK in texts[1] and ASK in texts[-1] and "letters" not in s["painted"]["plans"][2], texts
    for g, t in zip(got[1:], texts[1:]):
        q = g["plan"]["letters"][-1]; assert (g["shot_from"] / fps) + q["t0"] >= 12 - PF.SUB_OLD[0] - 0.05 and all(0.2 < x < 0.8 and 0.75 < y < 0.9 for x, y in q["quad"])
    assert PF.segment_name(got[-1], 2) != PF.segment_name(PF.segments(film(""))[-1], 2)
    setting("SMALL_WRITING_ON", "FALSE"); assert not any(g["plan"].get("letters") for g in PF.segments(film()))
    assert not any(g["plan"].get("letters") for g in PF.segments(film("Please like and subscribe")))


def test_the_end_screen_card_names_the_subscribe_button():
    import inspect
    from whatifs import hdgate as HD
    src = inspect.getsource(HD.film_cards); said = next(l for l in src.splitlines() if "END_THREE =" in l)      # since 1 Jan 2027 the card names the three choices of the end screen in one place
    assert "and Subscribe" in said and src.count("END_THREE") >= 2 and "Subscribe button" in inspect.getsource(HD.window)


def test_a_short_never_asks_to_subscribe_and_its_last_two_seconds_lead_to_the_film(setting, monkeypatch):
    rows = []; monkeypatch.setattr(SH, "_rows", lambda: rows)
    row = lambda i: {"id": f"SC{i}", "turns": f"story_scene_of=CF1;story_scene={i}", "status": "POSTED", "yt_id": f"y{i}"}
    asked = []
    for i in range(9):
        asked.append(any("ubscribe" in t[2] or ASK in t[2] for t in SC.small_writing(film(), "SCnew", "What If You Could Freeze Time", "", 30.0)))
        rows.append(row(i))
    assert not any(asked) and SC.small_writing(film(), "SCnew", "", "", 30.0) == []
    (a, b, text, *_), = SC.small_writing(film(), "SCnew", "What If You Could Freeze Time", "", 30.0, "Who winds the last clock?"); assert b == 30.0 and 30.0 - a == pytest.approx(2.0)
    plain = re.sub(r"\{[^}]*\}", "", text).replace("\\N", " "); assert plain == "Who winds the last clock? Full film on YouTube: What If You Could Freeze Time"
    (_a, _b, text, *_), = SC.small_writing(film(), "SCnew", "What If You Could Freeze Time", "", 30.0, "What If You Could Freeze Time?"); assert text.count("Freeze") == 1 and "Full film on YouTube:" in text      # the title is its own question: said once
    (_a, _b, text, *_), = SC.small_writing(film(), "SCnew", "What If The Smallest Clock In The Whole Wide Town Began To Count", "", 30.0)
    title = [x for x in re.sub(r"\{[^}]*\}", "", text.split("YouTube:")[1]).split("\\N") if x]; assert len(title) == 2 and int(re.findall(r"\\fs(\d+)", text)[-1]) * max(map(len, title)) * .5 <= SC.SIZE[0] - 2 * SC.EDGE
    setting("SMALL_WRITING_ON", "FALSE"); assert SC.small_writing(film(), "SCnew", "What If You Could Freeze Time", "", 30.0, "Who winds the last clock?") == []


def test_a_scene_from_the_first_minute_is_a_short_only_where_there_is_no_other():
    early, late = {"t0": 12.0}, {"t0": 61.0}; assert SC._later([early, late]) == [late] and SC._later([early, late], 2) == [early, late] and SC._later([early]) == [early] and SC._later([]) == []


def clip(path, kind, seconds=8):
    src = f"color=c=0x4060a0:s=270x480:r=10:d={seconds}" if kind == "flat" else f"nullsrc=s=270x480:r=10:d={seconds},geq=random(1)*255:128:128"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", src, "-pix_fmt", "yuv420p", str(path)], check=True, timeout=120)
    return str(path)


def test_no_search_words_stand_on_the_picture_any_more(tmp_path, monkeypatch):
    """1 Jan 2027 (package 2 a): until then two or three words of the film's title stood at an upper corner; beside the hook and the captions they were a third thing to read."""
    monkeypatch.setattr(SH, "_rows", lambda: [])
    (_a, _b, end, *_), = SC.small_writing({}, "SC1", "What If You Could Freeze Time", "", 30.0); assert end.replace("\\N", " ").endswith("What If You Could Freeze Time") and not hasattr(SC, "search_words")      # what stands at the end is the film's name alone


def test_the_small_writing_stands_in_the_shorts_caption_file(tmp_path):
    p = SC.captions([], str(tmp_path / "c.ass"), small=[(3.0, 7.0, "follow for more", 164, 280, 7)]); text = open(p, encoding="utf-8").read()
    assert "follow for more" in text and "Style: Small," in text and "\\an7\\pos(164,280)" in text


def last_and_first(path, tmp_path):
    out = []
    for name, args in (("a.png", ["-i", path]), ("z.png", ["-sseof", "-0.5", "-i", path])):
        p = str(tmp_path / name); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args, "-update", "1", *(["-frames:v", "1"] if name == "a.png" else []), p], check=True, timeout=120); out.append(np.array(Image.open(p).convert("RGB"), float))
    return np.abs(out[0] - out[1]).mean()


def test_the_end_of_a_short_returns_to_its_first_picture_and_nothing_runs_backwards(tmp_path, monkeypatch, setting):
    from whatifs import shortab as AB
    monkeypatch.setattr(AB, "level", lambda *a, **k: None)
    ass = SC.captions([], str(tmp_path / "c.ass"))
    v, a = str(tmp_path / "v.mp4"), str(tmp_path / "a.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=red:s=270x480:r=10:d=3", "-f", "lavfi", "-i", "color=c=blue:s=270x480:r=10:d=3", "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0", "-pix_fmt", "yuv420p", v], check=True, timeout=120)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=300:d=6", a], check=True, timeout=120)
    assert last_and_first(SC.join(v, a, ass, str(tmp_path / "plain.mp4"), 6.0), tmp_path) > 60
    assert last_and_first(SC.join(v, a, ass, str(tmp_path / "back.mp4"), 6.0, back=True), tmp_path) < 6
    setting("SHORT_LOOP_S", "0"); assert last_and_first(SC.join(v, a, ass, str(tmp_path / "off.mp4"), 6.0, back=True), tmp_path) > 60


def test_words_that_lead_back_into_the_start_are_counted():
    L = [{"say": "the kettle sits on the stove"}, {"say": "he lifts it"}, {"say": "and now the kettle is on the roof"}, {"say": "they all clap."}]
    assert SC.loops_into(L, 0, 2) >= 1 and SC.loops_into(L, 0, 3) == 0 and SC.loops_into([{"say": "he runs"}, {"say": "but then..."}], 0, 1) >= 1


def test_the_cards_song_has_the_scenes_own_mood_and_the_short_needs_none():
    fight = [{"face": "angry"}, {"face": "angry"}, {"face": "happy"}, {}]
    assert SC.song_words(fight, 0, 3) == "intense action drums" and SC.song_words([{"face": "sad"}, {"face": "happy"}], 0, 1) == "sad piano" and SC.song_words([{}], 0, 0) == "cinematic tension"
    card = SH.hand_taps({"id": "SC1", "sec": 30, "steps": json.dumps({"song": "intense action drums"})}, "Put it up.")
    assert "search for intense action drums," in card and "complete without one" in card and "very low" in card and "calm, warm" not in card
    assert "search for cinematic tension," in SH.hand_taps({"id": "SC2", "sec": 30}, "Put it up.")
    assert all(2 <= len(w.split()) <= 3 and "," not in w for w in [*SH._MOOD_WORDS.values(), *SC.SONG_BY_FACE.values()])


def test_the_hook_and_the_return_stand_in_one_file(tmp_path, monkeypatch):
    from whatifs import shortab as AB
    monkeypatch.setattr(AB, "level", lambda *a, **k: None)
    v = clip(tmp_path / "v.mp4", "flat", 5); a = str(tmp_path / "a.wav"); png = str(tmp_path / "hook.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=300:d=5", a], check=True, timeout=120); Image.new("RGBA", (270, 480), (0, 0, 0, 0)).save(png)
    out = SC.join(v, a, SC.captions([], str(tmp_path / "c.ass")), str(tmp_path / "o.mp4"), 5.0, hook_png=png, back=True)
    assert last_and_first(out, tmp_path) < 6


def test_in_a_view_that_cuts_the_ask_is_written_once_and_in_its_time(monkeypatch):
    from whatifs import paintlive as PL
    got = []; monkeypatch.setattr(PL, "letters", lambda img, words: got.extend(q["text"] for q in words or []) or img)
    mark = {"text": ASK, "quad": [[.3, .8], [.7, .8], [.7, .87], [.3, .87]], "ink": [244, 244, 244], "t0": 0.5, "t1": 1e9, "ask": 1}
    P = {"w": 320, "h": 180, "fps": 10, "secs": 2, "layers": [], "cuts": [{"t0": 0, "layers": []}], "letters": [mark]}
    PL.draw(P, [[]], 0); assert got == []
    PL.draw(P, [[]], 10); assert got == [ASK]
    s = {"paper": {"sub_ask": ASK}, "painted": {"plans": [{"layers": [], "secs": 6, "span": [2, 8]}], "shots": [{"t0": 0, "t1": 6}]}}
    q = PF.segments(s)[0]["plan"]["letters"][-1]; assert q["t0"] == pytest.approx(6 - PF.SUB_OLD[0] - 2, abs=0.05) and q["ask"]
