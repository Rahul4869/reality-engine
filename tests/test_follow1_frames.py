"""FOUR FRAMES, NO SOUND, NO TITLE (FOLLOW1 row 3, 23 Dec 2026): what is this film about? An answer that misses the title's topic is a note on the Short's row and holds nothing. Fake mode, no keys."""
import base64, inspect, json
import numpy as np
import pytest
from whatifs import core, costguard as CG, models as M, shorts2 as SH, storyrun as RUN, stranger as STRG

WORDS = ["grandmother", "lie"]      # the topic words of the story, as its writer hands them in

@pytest.fixture(autouse=True)
def _on(setting): setting("STORY_FRAMES_ON", "TRUE"); setting("REPEAT_JUDGES_ON", "TRUE")      # V1 (29 Dec 2026): the four stills are silent beside the one viewer; these tests are of the look itself

@pytest.fixture
def film(tmp_path):
    """Eight seconds; each second has a grey of its own."""
    import cv2
    p = str(tmp_path / "f.mp4"); w = cv2.VideoWriter(p, cv2.VideoWriter_fourcc(*"mp4v"), 10, (90, 160))
    for i in range(80): w.write(np.full((160, 90, 3), 20 + 25 * (i // 10), np.uint8))
    w.release(); return p

@pytest.fixture
def asked(monkeypatch):
    log = []; say = [{"about": "A grandmother who tastes her grandson's lies in her tea"}]
    def look(system, prompt, images, episode=None, roles=()):
        log.append((system + " " + prompt, images, roles))
        if isinstance(say[0], Exception): raise say[0]
        return say[0]
    monkeypatch.setattr(M, "ask_vision", look); return type("A", (), {"log": log, "say": say})

def test_four_evenly_spaced_stills_go_to_one_cheap_look_that_knows_no_title_and_no_sound(film, asked):
    import cv2
    got = json.loads(STRG.frames("", film, WORDS, "SH1")); (text, images, roles), = asked.log; assert len(images) == STRG.FRAMES == 4 and roles == ("gem_flash",)
    grey = [round((cv2.imdecode(np.frombuffer(base64.b64decode(b), np.uint8), 1).mean() - 20) / 25) for _m, b in images]; assert grey == [1, 3, 5, 7]
    assert "grandmother" not in text.lower() and "lie" not in text.lower().split() and "what is this film about" in text.lower() and got["frames"]["status"] == "pass" and got["frames"]["answer"]["about"].startswith("A grandmother")

def test_an_answer_that_misses_the_topic_is_a_note_beside_what_stands_there_and_never_raises(film, asked):
    asked.say[0] = {"about": "People drink something green in a kitchen"}; got = json.loads(STRG.frames('{"eye": {"status": "pass"}}', film, WORDS, "SH1")); assert got["eye"] == {"status": "pass"} and got["frames"]["status"] == "miss" and "title" in got["frames"]["why"]
    asked.say[0] = {"about": "She tastes each one of his lies"}; assert json.loads(STRG.frames("", film, ["lie"], "SH1"))["frames"]["status"] == "pass"      # a story brings its own topic words, in any everyday form
    for bad in (None, {}, RuntimeError("away")): asked.say[0] = bad; assert json.loads(STRG.frames("", film, WORDS, "SH1"))["frames"]["status"] == "unread"
    assert json.loads(STRG.frames("", film + ".gone", WORDS, "SH1"))["frames"]["status"] == "unread"

def test_off_costs_nothing_and_on_it_is_in_the_plan(film, asked, setting):
    line = lambda: next((x["inr"] for x in RUN.lines(CG.lines("short", fmt="D")) if x["key"] == "four_frames"), 0); assert 0 < line() <= 2.5
    setting("STORY_FRAMES_ON", "FALSE"); assert STRG.frames("x", film, WORDS, "SH1") == "x" and asked.log == [] and line() == 0

def test_the_story_road_asks_it_right_after_the_stranger_no_gate_reads_it_and_no_other_form_pays_it():
    src = inspect.getsource(RUN.judged); assert src.count("STRG.frames(") == 1 and src.index("STRG.frames(") > src.index("STRG.look(") and "sg" not in src[src.index("STRG.frames("):].split("\n")[0]
    assert '"frames"' not in inspect.getsource(__import__("whatifs.contract", fromlist=["x"])) and "frames(" not in inspect.getsource(SH.run) and "four_frames" not in {x["key"] for x in CG.lines("short", fmt="D")}
    assert core.DEFAULTS["STORY_FRAMES_ON"][0] == "TRUE"
