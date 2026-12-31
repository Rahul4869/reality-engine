"""JOB K21, second pass: proven lessons keep their places, a silent judge costs no thumbnail, grown-ups' thumbnails, words that may be lettered, one change at a time. Offline, WI_FAKE=1."""
import datetime as dt, json
import pytest
from PIL import Image
from whatifs import core, comicwrite as CW, daytwo as DT, firsttry as FT, lessons as LS, longcold as LC, longlearn as LL, loudcover as LO, marketeye as ME, models as M, notify as NT, setplan as SPL, turns as TURN
from tests.test_loudcover_27dec import buys, paper, rig, rig_models, script, vision_stub      # noqa: F401 (rig: a fixture)


# 1 ------------------------------------------------------------- proven lessons keep their places beside our figures; a title test speaks in words
def test_a_full_book_keeps_its_proven_lessons_and_each_maker_reads_what_it_can_mend(monkeypatch):
    held = [f"LESSON (holds, in 5 of 5 of our films): held rule {k}" for k in range(8)]
    trial = [f"LESSON (trying, in 4 of 5 of our films): on trial {k}" for k in range(2)]
    ours = [f"OUR LONG FILM {k}: most viewers left at 0:31" for k in range(3)]
    change = {"old_title": "What If You Froze Time", "new_title": "What If You Could Stop Anyone", "old_cover": "cover1.jpg", "new_cover": "cover2.jpg", "title_source": "writer"}
    test = DT._lesson_line("b", change, "better", "ctr", 0.012, 0.03)
    assert ".jpg" not in test and "door" not in test and "ctr" not in test and "'What If You Could Stop Anyone'" in test and "1.2%" in test and "3.0%" in test and "better" in test, test
    monkeypatch.setattr(LS, "writer_lines", lambda **k: held + trial)
    monkeypatch.setattr(ME, "writer_lines", lambda ids=None: [f"MARKET LOOK (holds): market {k}" for k in range(3)])
    monkeypatch.setattr(LC, "writer_lines", lambda: []); monkeypatch.setattr(DT, "writer_lines", lambda limit=3: [test.replace("Anyone", f"Anyone {k}") for k in range(3)])
    monkeypatch.setattr(LL, "_ours", lambda now: ours); monkeypatch.setattr(LL, "_turn", lambda now: ["THE TURN: open another way"])
    monkeypatch.setattr(LL, "_asked", lambda now: []); monkeypatch.setattr(LL, "_outside", lambda now: [])
    story, titles = CW.learned(["L1"]), CW.learned(None, True)
    assert all(x in story for x in ours + trial + ["THE TURN"]) and story.count("(holds") >= 4 and len(story.splitlines()) <= 13, story
    assert titles.count("DAY-TWO") == 3 and titles.count("(holds") >= 3 and len(titles.splitlines()) <= 13, titles
    core.store().append("Lessons", [{"lesson": "RETELL: the rule was not understood", "evidence": "retell:x"}])      # every place above the figures taken
    monkeypatch.setattr(FT, "lessons", lambda *a: "FIRST TRY: what earlier films made again"); monkeypatch.setattr(LS, "writer_lines", lambda **k: held + trial + ["LESSON (trying, on this film): third"])
    full = CW.learned(["L1"])
    assert "THE TURN" in full and "OUR LONG FILM 0" in full and full.count("(holds") >= 4, full


# 2 ------------------------------------------------------------- a judge that does not answer costs no purchase and no thumbnail
def test_a_silent_judge_buys_nothing_more_and_the_bought_thumbnails_wait_for_their_look(rig, monkeypatch):
    rig_models(monkeypatch, rig); monkeypatch.setattr(M, "ask_vision", lambda *a, **k: None)
    p = paper()
    with pytest.raises(M.BatchLater): LO.pick(LO.make(p, script(), rig["dir"], rig["ref"]), rig["dir"], p["id"])
    assert len(buys(rig["events"])) == 3 and p["loud_look_waited"]
    monkeypatch.setattr(M, "ask_vision", vision_stub(rig["looked"]))      # the next job: the judge is back
    assert len(LO.pick(LO.make(p, script(), rig["dir"], rig["ref"]), rig["dir"], p["id"])) == 2 and len(buys(rig["events"])) == 3
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: None)      # still silent after its one wait: it goes on, and nothing is bought for that
    LO.pick(LO.make(p, script(), rig["dir"], rig["ref"]), rig["dir"], p["id"])
    assert len(buys(rig["events"])) == 3 and not any("nobody looked" in e["text"] for e in buys(rig["events"]))


# 3 ------------------------------------------------------------- a thumbnail for grown-ups may frighten
def test_the_judge_refuses_gore_and_not_what_would_frighten_a_child(tmp_path, monkeypatch):
    f = str(tmp_path / "c.png"); Image.new("RGB", (1280, 720), (240, 160, 40)).save(f)
    row = {"n": 1, "hero": "yes", "fingers": "yes", "words": "", "only_words": "yes", "mark": "no", "seen": "x", "tells": "yes", "gore": "no", "ugly": "no", "realistic": "no", "childish": "no", "calm": "yes", "reacts": "yes", "click": "yes"}; asked = []      # childish, calm, reacts, click, realistic: the branch judge's own questions
    monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, **k: asked.append(prompt) or {"covers": [row]})
    def look():
        c = {"idea": {"moment": "x", "word": ""}, "path": f, "faults": []}; LO._vision([c], str(tmp_path), {"id": "X"}, "sheet.jpg"); return c["faults"]
    assert look() == [] and "frightening for a child" not in asked[0] and "gore (yes or no" in asked[0], asked[0]      # the branch's judge asks "childish" on purpose
    row["gore"] = "yes"
    assert [why for _code, why in look()] == ["no gore, and not ugly"]


# 4 ------------------------------------------------------------- the thumbnail writer is shown the words it may letter
def test_the_thumbnail_writer_is_shown_which_words_it_may_letter(tmp_path, monkeypatch, setting):
    setting("CLICK_KEPT_ON", "TRUE")
    lines = [{"say": "Run before the kettle bursts", "who": "hero", "seen": "a boy at a stove", "click": True}, {"say": "Later whisper", "who": "hero", "seen": "a late scene"}]
    words = [("Run", 1.0), ("before", 1.4), ("the", 1.8), ("kettle", 2.0), ("bursts", 2.5), ("Later", 200.0), ("whisper", 201.0)]
    (tmp_path / "voice.json").write_text(json.dumps({"clock": {"words": [{"w": w, "t0": t, "t1": t + 0.3} for w, t in words], "lines": [{"first": 0, "last": 4}, {"first": 5, "last": 6}]}}))
    asked = []
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(prompt) or {"ideas": []})
    LO.ideas({"id": "CK2", "title": "What If You Stopped The Kettle"}, {"lines": lines, "paper": {"people": [{"name": "hero"}]}}, str(tmp_path))
    said = next((l for l in asked[0].splitlines() if "said by second 30" in l), "")
    assert "RUN" in said and "BURSTS" in said and "WHISPER" not in said and "KETTLE" not in said, asked[0]      # never a word of the title


# 5 ------------------------------------------------------------- one change at a time: the channel does not turn while the cold start tries one
def test_no_second_change_while_the_cold_start_tries_one(setting, monkeypatch):
    setting("LONG_COLD_ON", "TRUE"); now = core.now_utc(); monkeypatch.setattr(NT, "send", lambda *a, **k: "")
    for k in range(5):
        pub = core.iso(now - dt.timedelta(days=30 - k))
        core.store().append("Specials", [{"ts": pub, "id": f"SF{k}", "kind": "setfilm", "format": "comic", "title": f"Film {k}", "status": "POSTED", "yt_id": f"yt{k}", "premise": "to be noticed"}])
        core.store().append("Lifetime", [{"yt_id": f"yt{k}", "video_key": f"SF{k}", "kind": "long", "published": pub, "marks": json.dumps({"3": [3.0, 300]}), "days": "[]", "covered": 3}])
    def cold(**k): SPL._row("longcold", "longcold", now, json=json.dumps(dict({"door": 1, "change": "other_cover", "tried": []}, **k)))
    cold()
    assert TURN._kind(now) == "" and not TURN._said().get("long_line")
    cold(tried=[{"change": "other_cover", "result": "kept"}])      # kept: it stands, and blocks nothing
    assert TURN._kind(now) == "kind" and TURN._said()["long_line"].startswith("THE TURN")
