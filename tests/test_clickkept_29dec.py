"""THE CLICK IS KEPT, THEN MORE (29 Dec 2026): law 16, timed loud-cover ideas and picks, click_s on the film's record."""
import json, os
import pytest
from whatifs import core


def setting(k, v): core.set_setting(k, v)


def _paper(starts, marks, say=None):
    say = say or [f"line {i}" for i in range(len(starts))]
    words = [{"w": w, "t0": float(t), "t1": float(t) + 0.5} for w, t in zip(say, starts)]
    clock = {"words": words, "lines": [{"first": i, "last": i} for i in range(len(starts))]}
    lines = [{"say": s, **marks.get(i, {})} for i, s in enumerate(say)]
    return {"clock": clock, "lines": lines}


def test_l16_faults_click_and_more():
    from whatifs import filmlaws as FL
    setting("CLICK_KEPT_ON", "TRUE")
    no = FL.faults(_paper([0, 4], {}), "long")
    assert any('no line "click"' in s for s in no) and any('no line "more"' in s for s in no)
    late = FL.faults(_paper([0, 14], {1: {"click": True}, 0: {"more": True}}), "long")
    assert any('ends after 10 s' in s and "14.5 s" in s for s in late)
    good = FL.faults(_paper([0, 8], {0: {"click": True}, 1: {"more": True}}), "long")
    assert not [s for s in good if '"click"' in s or '"more"' in s or "the click" in s or "the more" in s]
    more60 = FL.faults(_paper([0, 8, 60], {0: {"click": True}, 2: {"more": True}}), "long")
    assert any('starts after 50 s' in s and "60.0 s" in s for s in more60)
    before = FL.faults(_paper([0, 8], {0: {"more": True}, 1: {"click": True}}), "long")
    assert any('the "more" stands before the "click"' in s for s in before)


def test_switch_off_leaves_faults_and_writer_prompts_as_before():
    from whatifs import comicwrite as CW, filmlaws as FL, storyshort as SS
    setting("CLICK_KEPT_ON", "FALSE")
    p = _paper([0, 8], {})
    assert not [s for s in FL.faults(p, "long") if '"click"' in s or '"more"' in s or "the click" in s]
    raw = SS._file("LONG_LAW.md")
    assert "L16." not in CW.law() and CW.law() == raw.split("L16.", 1)[0]
    for step in (CW.SPINE, CW.MEND, CW.WORDS_ASK, CW.WEAK_ASK, CW.BORED, CW.LAWS_ASK):
        s = CW._system(step)
        assert "THE CLICK IS KEPT" not in s and ', "click", "more"' not in s
    off = CW._system(CW.WORDS_ASK)
    setting("CLICK_KEPT_ON", "TRUE")
    assert "THE CLICK IS KEPT" in CW._system(CW.WORDS_ASK)
    setting("CLICK_KEPT_ON", "FALSE")
    assert CW._system(CW.WORDS_ASK) == off


def test_ideas_carry_seconds_and_prefer_the_opening(tmp_path, monkeypatch):
    from whatifs import loudcover as LC, models as M
    setting("CLICK_KEPT_ON", "TRUE")
    lines = [{"say": "boom goes the kettle", "who": "hero", "seen": "the kettle bursts", "shown": "", "click": True},
             {"say": "late word comes", "who": "hero", "seen": "a late scene", "shown": ""},
             {"say": "more is coming", "who": "hero", "seen": "the greater thing", "shown": ""},
             {"say": "the end", "who": "hero", "seen": "the finish", "shown": ""}]
    script = {"title": "What If You Held The Kettle Still", "lines": lines, "paper": {"people": [{"name": "hero", "looks": "green cardigan"}], "rule": "hold", "bill": "time"}}
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f:
        json.dump({"clock": {"words": [{"w": "boom", "t0": 6.0, "t1": 6.5}, {"w": "late", "t0": 200.0, "t1": 200.5},
                                      {"w": "more", "t0": 20.0, "t1": 20.5}, {"w": "the", "t0": 45.0, "t1": 45.5}],
                             "lines": [{"first": 0, "last": 0}, {"first": 1, "last": 1}, {"first": 2, "last": 2}, {"first": 3, "last": 3}]}}, f)
    def idea(line, word): return {"moment": "a burst", "hero_does": "holds it", "hero_face": "grin", "thing_giant": "kettle",
                                  "other": "", "sky_and_colours": "hot sky", "word": word,
                                  "in_the_air": ["spoon", "clock", "cup", "cat"], "from_line": line}
    seen = []
    def ask(role, system, prompt, **kw):
        seen.append(prompt); return {"ideas": [idea(1, "LATE"), idea(0, "BOOM")]}
    monkeypatch.setattr(M, "ask", ask)
    got = LC.ideas({"id": "CK1", "title": script["title"]}, script, str(tmp_path))
    assert seen and "at 6.0 s" in seen[0] and "at 200.0 s" in seen[0] and "by second 10" in seen[0] and "by second 30" in seen[0]
    assert [x["from_line"] for x in got] == [1, 0] and got[0]["at_s"] == 200.0 and got[1]["at_s"] == 6.0      # K61: the writer's strongest stays first, the one for the first seconds beside it
    assert got[0]["word"] == "" and got[1]["word"] == "BOOM"


def _image(path, color):
    from PIL import Image
    Image.new("RGB", (320, 180), color).save(path)
    return str(path)


def _cand(n, path, line, at, bright, sat):
    return {"n": n, "path": path, "faults": [], "facts": {"brightness": bright, "saturation": sat},
            "idea": {"from_line": line, "at_s": at, "moment": f"moment {line}", "thing_giant": f"thing {line}", "word": ""}}


def test_pick_prefers_early_and_warns_when_only_late(tmp_path):
    from whatifs import clickrules as CK, loudcover as LC
    setting("CLICK_KEPT_ON", "TRUE")
    a = _image(tmp_path / "a.jpg", (100, 100, 100)); b = _image(tmp_path / "b.jpg", (250, 100, 100))
    early = _cand(1, a, 0, 6.0, 100, 0.1); late = _cand(2, b, 1, 45.0, 250, 0.8)
    LC.pick([late, early], str(tmp_path), "PICK1")
    assert CK.row("PICK1")["loud_chosen"] == [1, 2]
    core._logbuf.clear()
    LC.pick([_cand(3, a, 2, 45.0, 100, 0.1), _cand(4, b, 3, 60.0, 250, 0.8)], str(tmp_path), "PICK2")
    assert any("WARN" in str(x.get("level")) and "30" in str(x.get("message")) and "60.0 s" in str(x.get("message")) for x in core._logbuf)


def test_decided_reads_click_s_like_kept_by_10s():
    from whatifs import decided as D
    e = {"id": "FILM_CLICK_KEPT_10S", "limit": 10}
    f = lambda v: {"_has_record": True, "click_s": v}
    assert D._answer_film(e, f(0.0)) == D.THERE
    assert D._answer_film(e, f(10.0)) == D.THERE
    assert D._answer_film(e, f(10.1)) == D.NOT_THERE
    assert D._answer_film(e, f(None)) == D.NOT_THERE


def test_covers_walks_the_fakes_and_the_record_holds_click_s(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, comicwrite as CW, models as M, sellers as SL, setfilm as SF
    from tests.test_loudcover_27dec import buy_stub, loud_image, paper, script, valid_ideas, vision_stub, writer_stub
    setting("CLICK_KEPT_ON", "TRUE"); setting("LOUD_COVER_ON", "TRUE")
    events, rows = [], {}
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None)
    monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    monkeypatch.setattr(SF, "_store", lambda p, what, wd, names, note=None: (events.append(what), rows.update({what: {}})))
    monkeypatch.setattr(SF, "_rows", lambda p: dict(rows))
    monkeypatch.setattr(M, "ask", writer_stub([], {"ideas": valid_ideas()}))
    monkeypatch.setattr(SL, "buy", buy_stub(events))
    monkeypatch.setattr(M, "ask_vision", vision_stub([]))
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f: json.dump({"clock": CW.estimate(script()["lines"])}, f)
    with open(tmp_path / "comic.json", "w", encoding="utf-8") as f: json.dump({}, f)
    p = paper(); loud_image(str(tmp_path / "hero_head.jpg"))
    out = CF.covers(p, script(), str(tmp_path))
    assert len(out) == 2 and p.get("click_s") is not None
    with open(tmp_path / "comic.json", encoding="utf-8") as f: rec = json.load(f)
    assert rec["click_s"] == p["click_s"]


# --- the mends of the reader (oc/read4.md part A): each is proved red without its code


def test_click_faults_returns_only_the_law16_sentences():
    from whatifs import filmlaws as FL
    setting("CLICK_KEPT_ON", "TRUE")
    p = _paper([0, 8], {})
    fs = FL.click_faults(p)
    assert any('no line "click"' in s for s in fs) and any('no line "more"' in s for s in fs)
    good = FL.click_faults(_paper([0, 8], {0: {"click": True}, 1: {"more": True}}))
    assert good == []


def test_ideas_order_keeps_second30_before_later(tmp_path, monkeypatch):
    from whatifs import loudcover as LC, models as M
    setting("CLICK_KEPT_ON", "TRUE")
    lines = [{"say": "late one", "who": "hero", "seen": "a", "shown": ""},
             {"say": "early two", "who": "hero", "seen": "b", "shown": ""}]
    script = {"title": "What If You Hold The Kettle Still", "lines": lines, "paper": {"people": [{"name": "hero", "looks": "green cardigan"}], "rule": "hold", "bill": "time"}}
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f:
        json.dump({"clock": {"words": [{"w": "late", "t0": 40.0, "t1": 40.5}, {"w": "early", "t0": 25.0, "t1": 25.5}],
                             "lines": [{"first": 0, "last": 0}, {"first": 1, "last": 1}]}}, f)
    def idea(line, word): return {"moment": "a moment", "hero_does": "hero does it", "hero_face": "grin", "thing_giant": "the thing",
                                  "other": "", "sky_and_colours": "hot sky", "word": word,
                                  "in_the_air": ["spoon", "clock", "cup", "cat"], "from_line": line}
    def ask(role, system, prompt, **kw):
        return {"ideas": [idea(0, ""), idea(1, "")]}
    monkeypatch.setattr(M, "ask", ask)
    got = LC.ideas({"id": "CK2", "title": script["title"]}, script, str(tmp_path))
    assert [x["from_line"] for x in got] == [0, 1]      # K61: the writer's strongest may be of any line and stays first


def test_paper_of_hands_click_s(monkeypatch, tmp_path):
    from whatifs import comicfilm as CF, setfilm as SF
    fid = "FILM_CLICK_POF"
    monkeypatch.setattr(SF, "_rows", lambda p: {"rec": {}})
    def fake_back(p, wd, only=""):
        for n, v in (("script.json", {"lines": []}), ("comic.json", {"click_s": 6.0})):
            with open(os.path.join(wd, n), "w", encoding="utf-8") as f: json.dump(v, f)
        return {}
    monkeypatch.setattr(SF, "_back", fake_back)
    p = CF.paper_of(fid)
    assert p is not None and p["click_s"] == 6.0


def test_paper_features_reads_click_s():
    from whatifs import lessons as LS
    paper = {"click_s": 6.0,
             "lines": [{"say": "Just some plain words with no marks at all."}, {"say": "Another plain line here."}],
             "clock": {"lines": [{"first": 0, "t0": 0.0, "t1": 5.0}, {"first": 9, "t0": 5.0, "t1": 10.0}],
                       "words": [{"w": "x", "t0": float(i) * 0.5, "t1": float(i) * 0.5 + 0.4} for i in range(13)]}}
    pf = LS.paper_features(paper)
    assert pf["click_kept_by_10"] == "yes"
    paper["click_s"] = 20.0
    assert LS.paper_features(paper)["click_kept_by_10"] == "no"
    del paper["click_s"]
    assert "click_kept_by_10" not in LS.paper_features(paper)


def test_a_left_click_fault_is_a_note_never_a_stop(tmp_path):
    from whatifs import comicwrite as CW
    from tests.test_comicwrite import IDEA, Writer
    setting("CLICK_KEPT_ON", "TRUE")
    setting("COMIC_DRAWER", "cutout")
    w = Writer()
    got = CW.run(IDEA, "CK2", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert got
    assert any("the click is not kept" in str(x.get("message")) for x in core._logbuf)
