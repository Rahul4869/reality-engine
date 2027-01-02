"""V1 (29 Dec 2026): one direction at the head of every question that invents, chooses or judges; one send-on moment; one viewer of the finished film;
judges that repeat another are silent. Offline: fake asks and made-up stories only."""
import copy, json, os
import pytest
from whatifs import comiccheck as REAL_CC, comicwrite as CW, core
from tests.test_comicfilm import NOW, road                                              # noqa: F401  (fixture)
from tests.test_comicwrite import IDEA, Writer, good, spine, steps
from tests.test_loudcover_27dec import paper as cover_paper, rig, script as cover_script, vision_stub, writer_stub      # noqa: F401  (fixture)
from tests.test_sceneshort_27dec import _rich_film

MOMENT = {"line": "is it the kettle or the window", "who": "the man holds the singing kettle up to the storm", "why": "nobody expects a kettle to win"}


@pytest.fixture(autouse=True)
def _the_old_drawer(setting): setting("COMIC_DRAWER", "cutout")      # the writer's made-up paper (test_comicwrite) is the flat drawings' one


def D():
    from whatifs import direction as DIR
    return DIR.text()


def once(s):
    assert D() and str(s).count(D()) == 1 and str(s).startswith(D()), str(s)[:200]


def plain():
    d = spine(); d.pop("send_on", None); return d


def with_moment():
    return dict(spine(), send_on=dict(MOMENT))


class Seen:
    """An ask of any shape: keeps what it was given, answers nothing useful."""
    def __init__(self, answer=None): self.systems, self.prompts, self.answer = [], [], {} if answer is None else answer
    def __call__(self, *a, **k):
        self.systems.append(k.get("system", a[1] if len(a) > 1 else "")); self.prompts.append(k.get("prompt", a[2] if len(a) > 2 else "")); return self.answer


@pytest.fixture
def asked(monkeypatch):
    """models.ask, ask_vision and ask_video, all kept: (system, prompt)."""
    from whatifs import models as M
    got = []
    def ask(role, system, prompt, *a, **k): got.append((str(system), str(prompt))); return {}
    def vision(system, prompt, *a, **k): got.append((str(system), str(prompt))); return None
    def video(system, prompt, *a, **k): got.append((str(system), str(prompt))); return {}
    monkeypatch.setattr(M, "ask", ask); monkeypatch.setattr(M, "ask_vision", vision); monkeypatch.setattr(M, "ask_video", video)
    return got


# ------------------------------------------------------------------ 2 one direction
def test_the_direction_file_is_short_plain_and_says_what_was_ordered():
    from whatifs import direction as DIR
    raw = open(DIR.PATH, encoding="utf-8").read()
    assert len(raw) <= 1200 and raw.isascii() and "\r" not in raw
    low = " ".join(raw.lower().split())
    for part in ("impossible", "tonight", "you love", "nobody guessed", "second 5", "first frame", "bigger than the last", "somebody acts in every shot", "one send-on moment", "friend",
                 "first minute", "one last new thing", "two words"):
        assert part in low, part


@pytest.mark.parametrize("step", ["promise", "promise_pick", "spine", "choose", "mend", "words", "weak", "readers", "bored", "thumb_check", "laws", "retell_mend", "retell_mend2",
                                  "shots", "reshoot", "moments", "master_acting", "master_light", "master_sound"])
def test_every_writing_question_begins_with_the_direction_once(step):
    for system in ("SYS", None):
        ask = Seen(); purse = CW.Purse("E1", spent=lambda ep: 0.0, keep=0, stop=1e9)
        purse.call(ask_role(ask), step, "SYS" if system else D() + "\n\nSYS", "PROMPT", role="story_reader")
        once(ask.systems[0])
        assert ask.systems[0].endswith("SYS")


@pytest.mark.parametrize("step", ["paint_sheets", "paint_shots", "hook_words", "rooms"])
def test_the_painter_and_stage_purses_get_it_once_too(step):
    from whatifs import paintplan as PP
    ask = Seen({"ok": 1}); purse = CW.Purse("E1", spent=lambda ep: 0.0, keep=0, stop=1e9)
    CW.ask_read(PP._PaintPurse(purse), ask_role(ask), step, "SYS", "PROMPT", lambda d: d, role="story_reader")
    once(ask.systems[0])


def ask_role(seen):
    return lambda role, prompt, **kw: seen(role, kw.get("system"), prompt)


@pytest.mark.parametrize("step", ["strangers", "guess", "retell_a", "retell_b", "retell_c", "retell_judge", "retell_judge2"])
def test_a_blind_reader_and_a_truth_check_are_not_told_what_the_film_is_meant_to_be(step):
    ask = Seen(); CW.Purse("E1", spent=lambda ep: 0.0, keep=0, stop=1e9).call(ask_role(ask), step, "SYS", "PROMPT", role="story_reader")
    assert ask.systems == ["SYS"]


def test_the_direction_is_counted_in_the_price(monkeypatch):
    from whatifs import besidehit as BH, direction as DIR, stranger as STRG
    def prices():
        room = []      # a writing step is sized to its rupees: the direction's input leaves that much less room for the answer
        CW.Purse("E1", spent=lambda ep: 0.0, keep=0, stop=1e9).call(lambda role, prompt, **kw: room.append(kw["max_tokens"]) or {}, "spine", "SYS", "PROMPT")
        return -room[0], BH.inr(), STRG.inr(30), REAL_CC.viewer_inr(300)
    with_ = prices()
    monkeypatch.setattr(DIR, "text", lambda: "")
    without = prices()
    assert all(a > b for a, b in zip(with_, without)), (with_, without)
    from whatifs import storyrun as SR
    assert SR.WRITE_TOK[0] > 22000 and SR.JUDGE_TOK[0] > 16500 and SR.IDEA_TOK[0] > 500


def test_the_idea_thumbnail_and_viewer_questions_begin_with_the_direction_once(asked, rig, monkeypatch, tmp_path):
    from whatifs import besidehit as BH, comicidea as CI, loudcover as LC, models as M, viewer as VW
    seen = Seen()
    CI.Purse(ask_role(seen), "E1", spent=lambda ep: 0.0)("story_writer", "PROMPT", system="SYS", max_tokens=100, step="ideas")
    once(seen.systems[0])
    w = []; monkeypatch.setattr(M, "ask", writer_stub(w)); LC.ideas(cover_paper(), cover_script(), rig["dir"]); once(w[0]["system"])
    v = []; monkeypatch.setattr(M, "ask_vision", vision_stub(v))
    from PIL import Image
    path = str(tmp_path / "c.jpg"); Image.new("RGB", (64, 36), (9, 9, 9)).save(path)
    LC._vision([{"path": path, "idea": {}, "faults": [], "facts": {}}], rig["dir"], cover_paper(), "look.jpg"); once(v[0]["system"])
    import numpy as np
    s = []; VW.ask_sheets([np.zeros((36, 64), np.uint8)], [0.0], [""], "E1", ask=lambda system, prompt, images, ep: s.append(system) or {}); once(s[0])
    b = []; BH.compare(path, {"link": "https://x/v"}, ask=lambda system, prompt, parts, video, ep: b.append(system) or {}); once(b[0])


def test_the_viewer_of_the_finished_film_and_short_begins_with_the_direction_once(asked, monkeypatch, tmp_path):
    from whatifs import setjudge as SJ, stranger as STRG
    got = []
    monkeypatch.setattr(SJ, "copy_of", lambda parts, out: "small.mp4")
    REAL_CC.stranger("film.mp4", "E1", 60, watch=lambda small, prompt, seconds, fid: got.append(prompt) or {}, hit="The Hit")
    once(got[0])
    for kind in ("short", "story"):
        STRG._ask(kind, "f.mp4", "p", "t", "E1"); once(asked[-1][0])
    STRG._ask("ear", "f.wav", "p", "t", "E1")
    assert D() not in asked[-1][0], "the voice alone, before any picture, is a check"


def test_the_story_short_questions_begin_with_the_direction_once(asked, setting):
    from whatifs import storydraw as DRAW, storyshort as ST, storyview as VIEW, storywords as WORDS
    st = copy.deepcopy(ST.first_list()[0]); st.setdefault("openings", []); st["core"] = {k: "a made-up line" for k in ST.CORE}
    setting("STORY_DRAW_ON", "TRUE"); setting("STORY_SECOND_WORDS_ON", "TRUE")
    runs = [lambda: ST._draft("WRITE IT", "E1"), lambda: ST.dull(st, "E1"), lambda: ST.judge(st, "E1"), lambda: ST.judge(st, "E1", role="story_reader"),
            lambda: WORDS.better(st, "E1"), lambda: DRAW.simpler(st, "E1"), lambda: VIEW.anew(st, {"answer": {"about": "x", "happens": ["y"], "wanted": "", "changed": "", "cost": ""}, "lost": ["wanted"]}, "E1")]
    for run in runs:
        n = len(asked); run(); assert len(asked) == n + 1, run
        once(asked[-1][0])


def test_the_scene_short_and_the_moment_questions_begin_with_the_direction_once(asked, monkeypatch):
    from whatifs import comicfilm as CF, scenecut as SC
    script, voice = _rich_film(); cands = SC.pick_scenes(script, voice, n=3)
    got = Seen(); SC.look_pick(script, voice, cands, "SC1", ask=lambda role, system, prompt, **k: got(role, system, prompt)); once(got.systems[0])
    got = Seen(); SC.hook_words(script, voice, cands[0], "SC1", ask=ask_role(got), recent=[]); once(got.systems[0])
    monkeypatch.setattr(CF, "_fits", lambda p, need, after: True)
    CF._own_ask({"id": "SC1"}, [])("SYSTEM", "USER"); once(asked[-1][0])


# ------------------------------------------------------------------ 3 the send-on moment
def run(tmp_path, ep, w, **kw):
    return CW.run(IDEA, ep, ask=w, spent=lambda e: 0.0, work=str(tmp_path / ep), **kw)


def test_a_plot_without_a_moment_is_asked_once_more(tmp_path):
    w = Writer(spine=[plain(), with_moment()]); got = run(tmp_path, "V1", w)
    assert steps(w)[:3] == ["spine", "spine", "strangers"] and got["paper"]["send_on"] == MOMENT
    assert [l["say"] for l in got["lines"] if l.get("send")] == [MOMENT["line"]]


def test_a_plot_that_still_lacks_it_gives_way_to_the_next_plot(tmp_path):
    w = Writer(spine=[plain(), plain(), with_moment()]); got = run(tmp_path, "V2", w, tries=(2, 1))
    assert steps(w)[:3] == ["spine", "spine", "spine"] and got["paper"]["send_on"] == MOMENT
    w = Writer(spine=lambda p: plain())
    with pytest.raises(CW.Held, match="send-on moment"): run(tmp_path, "V3", w)
    assert steps(w) == ["spine", "spine"]


def test_a_mend_that_forgets_the_moment_does_not_lose_it(tmp_path):
    ok = {"retell": "a man and a kettle", "rule": spine()["rule"], "loss": spine()["bill"], "leave": 0, "next": ""}
    w = Writer(spine=lambda p: with_moment(), mend=lambda p: plain(), strangers=[dict(ok, leave=4, next="why"), ok, ok, ok])
    assert run(tmp_path, "V4", w)["paper"]["send_on"] == MOMENT


def test_a_paper_begun_before_the_moment_was_asked_for_goes_on(tmp_path):
    work = str(tmp_path / "old"); CW.Book("V5", work).get("spine", CW.Purse("V5", spent=lambda e: 0.0, keep=0, stop=1e9), plain)
    w = Writer(); CW.run(IDEA, "V5", ask=w, spent=lambda e: 0.0, work=work)
    assert "spine" not in steps(w)


def test_the_shot_planners_are_told_to_give_it_the_biggest_picture(setting):
    from whatifs import paintfilm as PF, paintplan as PP
    setting("PAINTED_ON", "TRUE")
    lines = [{"say": "the kettle sings", "who": "man", "place": "kitchen"}, {"say": MOMENT["line"], "who": "man", "place": "kitchen", "send": True}]
    rows = PF.paper_shots({"lines": lines, "rows": []})
    assert rows[1]["send"] and rows[1]["big"] and "send" not in rows[0]
    got = Seen()
    for call in (lambda: PP.sheets({"shots": rows}, ask=ask_role(got)), lambda: PP.shots(rows, [], ask=ask_role(got))):
        n = len(got.systems)
        try: call()
        except Exception: pass
        assert len(got.systems) > n and "SEND-ON MOMENT" in got.systems[n] and "biggest picture" in got.systems[n]


def test_the_short_of_that_film_is_built_on_it():
    from whatifs import scenecut as SC
    script, voice = _rich_film()
    first = SC.pick_scenes(script, voice, n=3)
    other = first[1]
    script["lines"][other["i"] + 1]["send"] = True
    picks = SC.pick_scenes(script, voice, n=3)
    assert picks[0]["send"] and picks[0]["i"] <= other["i"] + 1 <= picks[0]["j"]
    got = SC.look_pick(script, voice, picks, "SC1", limit=1, ask=lambda *a, **k: {"picks": [{"index": 1}]})
    assert [c["i"] for c in got] == [picks[0]["i"]]


def test_one_of_the_two_thumbnails_is_built_on_it(asked, rig, monkeypatch, tmp_path):
    from whatifs import clickrules as CK, loudcover as LC, models as M
    noted = {}
    monkeypatch.setattr(CK, "note", lambda fid, **kw: noted.update(kw))
    s = cover_script(); s["lines"][6]["send"] = True
    w = []; monkeypatch.setattr(M, "ask", writer_stub(w)); ideas = LC.ideas(cover_paper(), s, rig["dir"])
    assert "THE SEND-ON MOMENT is line 6" in w[0]["prompt"] and [x["from_line"] for x in ideas if x.get("send")] == [6] and ideas[2]["from_line"] == 6      # K62: the send-on moment comes third
    cands = []
    for n, idea in enumerate(ideas, 1):
        path = str(tmp_path / f"c{n}.jpg")
        from PIL import Image
        Image.new("RGB", (1280, 720), (200, 120 - 20 * n, 20 * n)).save(path)
        cands.append({"n": n, "idea": dict(idea, at_s=40.0 if idea.get("send") else 2.0), "path": path, "faults": [], "facts": {"brightness": 0.2 if idea.get("send") else 0.9, "saturation": 0.5}})
    assert len(LC.pick(cands, str(tmp_path / "out"), "SC1")) == 2
    assert 6 in [c["from_line"] for c in noted["loud_covers"]]


# ------------------------------------------------------------------ 4 one viewer
NO = {"about": "a man and a kettle", "leave": [], "lost": [], "viral": False, "thing": "he only watches the storm", "thing_at": 3, "send": 5}


def test_the_viewer_is_asked_two_lines_more():
    q = REAL_CC.viewer_question("The Named Hit")
    assert "viral-worthy" in q and "The Named Hit" not in q and "send to a friend" in q and '"viral"' in q and '"thing"' in q and '"send"' in q
    a = REAL_CC.read_viewer({"about": "x", "leave": [], "lost": [], "viral": "no", "thing": "t", "thing_at": 3, "send": "5"}, 30)
    assert a["viral"] is False and a["thing"] == "t" and a["thing_at"] == 3 and a["send"] == 5
    assert REAL_CC.read_viewer({"about": "x"}, 30)["viral"] is None


def viewer_road(road, monkeypatch, setting, answers):
    import sys
    from whatifs import comicfilm as CF
    cc = sys.modules["whatifs.comiccheck"]
    def stranger(path, fid, seconds, watch=None, hit="", **_k):
        road.calls.append(("viewer", fid)); return dict(answers.pop(0)) if answers else None
    cc.stranger, cc.viewer_inr, cc.viewer_mend = stranger, REAL_CC.viewer_inr, REAL_CC.viewer_mend
    mended = []
    monkeypatch.setattr(CF, "mend", lambda p, script, ev, wd: mended.append(copy.deepcopy(ev["mend"])) or 0.0)
    from whatifs import release as REL
    real = REL.sha
    monkeypatch.setattr(REL, "sha", lambda path: f"{len(mended)}-{real(path)}")      # the stand-in mend changes no byte: a mended film is another cut all the same
    return mended


def viewer_lessons():
    return [r for r in core.store().rows("Lessons") if "VIEWER" in str(r.get("lesson"))]


def test_the_viewers_no_goes_first_into_the_mend_and_a_second_no_holds_nothing(road, monkeypatch, setting):
    from whatifs import comicfilm as CF
    mended = viewer_road(road, monkeypatch, setting, [NO, NO, NO])
    road.verdicts += [("pass", {"why": "", "faults": [], "mend": [], "not_checked": [], "misfits": [{"scene": 2, "why": "a face"}]})]
    r = CF.run(NOW)
    assert r["ok"], r
    assert len(mended) >= 1 and mended[0][0]["why"].startswith("the viewer: " + NO["thing"]) and mended[0][1]["why"] == "a face"
    assert [c[0] for c in road.calls].count("viewer") == 2 and sum(m[0]["why"].startswith("the viewer") for m in mended) == 1
    assert len(viewer_lessons()) == 1 and NO["thing"] in viewer_lessons()[0]["lesson"]


def test_a_viewers_yes_changes_nothing(road, monkeypatch, setting):
    from whatifs import comicfilm as CF
    mended = viewer_road(road, monkeypatch, setting, [dict(NO, viral=True)])
    assert CF.run(NOW)["ok"] and mended == [] and [c[0] for c in road.calls].count("viewer") == 1 and viewer_lessons() == []


def test_the_shorts_viewer_no_goes_first_and_holds_nothing(monkeypatch):
    from whatifs import storyrun as SR, storyview as VIEW, stranger as STRG
    ans = {"about": "a video about the kettle", "understood_at_s": 1, "watch": 8, "mismatch": [], "defects": [], "voice": {"clear": "yes"}, "viral": "no", "thing": "nobody does anything"}
    assert STRG.verdict(ans, "the kettle", "The Kettle")[0] == "pass"
    monkeypatch.setattr(VIEW, "where", lambda st, pl, path, said, ep, wd: {("picture", 2): {"draw": "he acts", "faults": []}} if "nobody" in said else {})
    gf = {"ok": True, "failed": [], "viewer": ans}
    m = SR._viewer_first(gf, None, {}, {}, {"path": "f"}, "E1", "w")
    assert list(m["wrong"]) == [("picture", 2)] and m["said"].startswith("the viewer: nobody does anything")
    other = {"wrong": {("clip", 4): {"draw": "x", "faults": []}}, "said": "a face"}
    m = SR._viewer_first(dict(gf, ok=False), other, {}, {}, {"path": "f"}, "E1", "w")
    assert list(m["wrong"]) == [("picture", 2), ("clip", 4)]
    assert SR._viewer_first(dict(gf, viewer={"viral": "yes"}), None, {}, {}, {"path": "f"}, "E1", "w") is None


# ------------------------------------------------------------------ 5 judges that repeat each other are silent
def test_a_silent_judge_is_not_asked(asked, setting, tmp_path):
    import numpy as np
    from whatifs import besidehit as BH, leavelook as LL, storymarks as MK, stranger as STRG, viewer as VW
    setting("STORY_MARKS_ON", "TRUE"); setting("STORY_FRAMES_ON", "TRUE")
    assert not LL.on() and not MK.on() and BH.on()      # 1 Jan 2027: the beside judge speaks again - he sees the hit, the one viewer knows only ours, so neither repeats the other (besidehit.on)
    assert STRG.frames("", str(tmp_path / "no.mp4"), [], "E1") == "" and asked == []
    assert not VW.sheets_on()
    setting("REPEAT_JUDGES_ON", "TRUE"); setting("STORY_MARKS_ON", "TRUE")
    assert BH.on() and LL.on() and MK.on() and VW.sheets_on()


def test_the_tired_viewers_sheets_are_not_asked_while_silent(monkeypatch, setting):
    import numpy as np
    from whatifs import viewer as VW
    monkeypatch.setattr(VW, "frames_of", lambda path: [np.zeros((36, 64), np.uint8)] * 8)
    asked_ = []
    def ask(system, prompt, images, ep): asked_.append(system); return {}
    rows = [{"line": 0, "word": 0, "kind": "scene", "place": "a", "who": []}]
    clock = {"words": [{"w": "a", "t0": 0.0, "t1": 4.0}], "lines": [{"first": 0, "last": 0}]}
    VW.measure("f.mp4", {"rows": rows}, clock, "E1", ask=ask, only=[0])
    assert asked_ == []
    setting("REPEAT_JUDGES_ON", "TRUE")
    VW.measure("f.mp4", {"rows": rows}, clock, "E1", ask=ask, only=[0])
    assert len(asked_) >= 1


def test_without_room_for_the_mend_his_no_is_a_note_and_the_film_goes_on(road, monkeypatch, setting):
    from whatifs import comicfilm as CF
    mended = viewer_road(road, monkeypatch, setting, [NO])
    real = CF._optional
    monkeypatch.setattr(CF, "_optional", lambda p, name, need, after, reserve=0.0: False if name == "viewer's mend" else real(p, name, need, after, reserve))
    assert CF.run(NOW)["ok"] and mended == [] and len(viewer_lessons()) == 1


def test_the_door_is_not_charged_for_the_look_its_maker_has_made(road, monkeypatch, setting):
    from whatifs import comicfilm as CF
    viewer_road(road, monkeypatch, setting, [dict(NO, viral=True)])
    import sys; cc = sys.modules["whatifs.comiccheck"]
    cc.verdict = lambda rec, path=None: ("pass", {"why": "", "faults": [], "mend": [], "not_checked": [], "digest": __import__("whatifs.release", fromlist=["sha"]).sha(path)})
    paid = []; real = CF._pays
    monkeypatch.setattr(CF, "_pays", lambda p, what, need, after: paid.append((what, need(p) if callable(need) else need)) or real(p, what, need, after))
    assert CF.run(NOW)["ok"]
    assert [round(n, 2) for w, n in paid if w == "the door's look" and round(n, 2)] == [] and [w for w, _n in paid].count("the viewer") <= 1, paid      # RULES 15 (joined with M14): one viewer; where his eye asked first, neither is booked again
