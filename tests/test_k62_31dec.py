"""JOB K62 (31 Dec 2026): five mends of the K61 orders, each pinned on the input that broke it. No key, no network."""
import os
import numpy as np
from whatifs import comicfilm as CF, comiccheck as CC, eyemend as EYE, loudcover as LC, models as M, musicmade as MM, paintfilm as PF, scenecut as SC

LINES = [{"say": f"Line {i} is said before the crowd and the whole place goes quiet now.", "who": "", "place": "harbour", "seen": f"a door {i} opens"} for i in range(16)]


def _idea(line, **kw): return dict({"situation": f"s{line}", "hero": f"face of {line}", "others": "o", "place": "p", "said": "", "from_line": line}, **kw)


# ------------------------------------------------------------------ 1 the two bought first: the strongest and one of the first 30 seconds; the send-on moment third
def test_two_bought_thumbnails_keep_one_of_the_first_30_seconds(monkeypatch, tmp_path, setting):
    setting("CLICK_KEPT_ON", "TRUE")
    s = {"title": "T1", "paper": {"title": "T1", "people": [{"name": "P1"}]}, "lines": [dict(l) for l in LINES]}
    s["lines"][14]["send"] = True
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **kw: {"ideas": [_idea(12), _idea(14), _idea(1, first_seconds=True), _idea(2)]})
    got = LC.ideas({"id": "K62", "title": "T1"}, s, str(tmp_path))
    bought = got[:CF.LOUD_LEAST]      # make() buys ideas_list[:plan()], plan() is never under LOUD_LEAST = 2
    assert any(x["at_s"] <= 30.0 for x in bought), [(x["from_line"], x["at_s"]) for x in got]
    assert [x["from_line"] for x in got] == [12, 1, 14, 2] and got[2]["send"] and not any(x.get("send") for x in bought)


# ------------------------------------------------------------------ 2 the covers 1, 2, 3 on one sheet; the hero's portrait is never "the second picture"; a number left out is asked once more
def _sheet_film(tmp_path):
    from PIL import Image
    os.makedirs(tmp_path / "fields", exist_ok=True); Image.new("RGB", (64, 64), (1, 2, 3)).save(tmp_path / "fields" / "cast_1.png")
    people = [{"name": "P1", "called": "the tall one in the red coat", "look": "long black hair", "clothes": "a red coat"}]
    return {"title": "T1", "paper": {"title": "T1", "people": [{"name": "P1"}]}, "lines": [dict(l, who="P1") for l in LINES],
            "painted": {"flow": {"people": people, "scenes": []}, "sheets": [{"id": "cast1", "flow": "cast", "ready": True, "fields": [{"name": "cast_1", "of": "P1"}]}], "fields": {"cast_1": {"pic": "fields/cast_1.png"}}}}


def _covers(tmp_path, n=3):
    from PIL import Image
    out = []
    for k in range(1, n + 1):
        path = str(tmp_path / f"c{k}.png"); Image.new("RGB", (320, 180), (90, 60, 30)).save(path)
        out.append({"n": k, "path": path, "idea": {"moment": f"m{k}", "word": ""}, "faults": [], "facts": {}})
    return out


def _answer(n): return {"n": n, "hero": "yes", "fingers": "yes", "words": "", "only_words": "yes", "realistic": "no", "tells": "yes", "seen": "x", "click": "8", "calm": "yes", "reacts": "yes"}


def test_the_face_is_not_called_the_second_picture_while_a_cover_2_stands(monkeypatch, tmp_path):
    seen = {}
    monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, episode=None, **kw: seen.update(prompt=prompt, images=images) or {"covers": [_answer(k) for k in (1, 2, 3)]})
    LC._vision(_covers(tmp_path), str(tmp_path), {"id": "K62"}, "sheet.jpg", _sheet_film(tmp_path))
    assert len(seen["images"]) == 2 and "\n2: word:" in seen["prompt"]      # cover 2 is on the sheet, the face is a second image
    assert "second picture" not in seen["prompt"] and "The separate small portrait sent after the sheet is no cover" in seen["prompt"]


def test_a_number_left_out_is_asked_once_more_and_never_costs_a_paid_picture(monkeypatch, tmp_path):
    asked = []
    def ask(system, prompt, images, episode=None, **kw):
        asked.append(prompt); return {"covers": [_answer(1), _answer(3)]} if len(asked) == 1 else {"covers": []}
    monkeypatch.setattr(M, "ask_vision", ask)
    cands = _covers(tmp_path)
    assert LC._vision(cands, str(tmp_path), {"id": "K62"}, "sheet.jpg", _sheet_film(tmp_path)) is True
    assert len(asked) == 2 and "\n1: word: (none); moment: m2" in asked[1] and "\n2: word:" not in asked[1]      # only cover 2, as number 1 of its own sheet
    assert [[code for code, _ in c["faults"]] for c in cands] == [[], ["look"], []]      # asked twice and still unseen: nobody saw it, so it does not go up
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: None); cands = _covers(tmp_path)      # nobody answered at all: as before
    assert LC._vision(cands, str(tmp_path), {"id": "K62"}, "sheet.jpg", _sheet_film(tmp_path)) is False and all(c["faults"][0][0] == "look" for c in cands)


def _leaves_out_2(asked):
    def ask(system, prompt, images, episode=None, **kw):
        asked.append(prompt); return {"covers": [_answer(1), _answer(3)]} if len(asked) == 1 else {"covers": []}
    return ask


def test_a_cover_nobody_saw_never_goes_up(monkeypatch, tmp_path):
    monkeypatch.setattr(M, "ask_vision", _leaves_out_2([])); cands = _covers(tmp_path, 2)
    LC._vision(cands, str(tmp_path), {"id": "K62"}, "sheet.jpg", _sheet_film(tmp_path)); from whatifs import clickrules as CK
    out = LC.pick(cands, str(tmp_path), "K62"); assert len(out) == 1 and CK.row("K62")["loud_chosen"] == [1]


def test_the_second_look_asks_the_films_money_first_and_without_it_the_cover_stays_unseen(monkeypatch, tmp_path):
    asked = []; gate = []; monkeypatch.setattr(M, "ask_vision", _leaves_out_2(asked))
    monkeypatch.setattr(CF, "_optional", lambda p, name, need, after, reserve=0.0: gate.append((name, need, after)) or False)
    cands = _covers(tmp_path); assert LC._vision(cands, str(tmp_path), {"id": "K62"}, "sheet.jpg", _sheet_film(tmp_path)) is True
    assert len(asked) == 1 and [g[2] for g in gate] == ["check"] and gate[0][1] > 0 and [[code for code, _ in c["faults"]] for c in cands] == [[], ["look"], []]


# ------------------------------------------------------------------ 3 a great moment outside the piece is no moment for lay either
PAPER = {"theme": "", "instruments": ["piano"], "pace": "moving", "opening": "", "open": False,
         "stretches": [[float(a), float(a + 60), "tense", "full", "fast"] for a in range(0, 600, 60)]}


def test_a_moment_after_the_pieces_end_is_not_ordered_for_lay():
    clock = {"words": [{"t0": 0.0, "t1": 29.0}, {"t0": 30.0, "t1": 599.0}], "lines": [{"first": 0, "last": 0}, {"first": 1, "last": 1}]}
    paper = dict(PAPER, moments=[{"at": 20.0, "quiet": 2, "great": False, "keep": 0}, {"at": 560.0, "quiet": 2, "great": True, "keep": 1}])
    got = MM.orders({"paper": {}}, clock, 600.0, 2, paper)
    assert got[1]["at"] is None and got[1]["moments"] == [] and got[0]["at"] == 20.0, [(o["a"], o["secs"], o["at"]) for o in got]


def test_a_piece_without_a_great_moment_is_played_from_its_start(tmp_path):
    import soundfile as sf
    sr = 8000; t = np.arange(int(300 * sr)) / sr
    x = (np.sin(2 * np.pi * 220 * t) * np.where(t < 2.5, 0.002, 0.2)).astype(np.float32)      # 2.5 s quiet head, then music without a peak, as "no loud peaks" orders
    path = str(tmp_path / "late.wav"); sf.write(path, x, sr)
    words = MM._words(PAPER, "a drama", 1, 2, 200.0, 600.0, {"at": 560.0, "quiet": 2, "great": False}, 300.0)
    assert "no loud peaks" in words
    first = str(tmp_path / "first.wav"); sf.write(first, (np.sin(2 * np.pi * 330 * np.arange(int(200 * sr)) / sr) * 0.2).astype(np.float32), sr)
    for at in (560.0, None):      # a piece kept before this rule still carries its moment past the end
        bed = MM.lay([{"path": first, "a": 0.0, "b": 200.0, "at": 100.0}, {"path": path, "a": 200.0, "b": 600.0, "at": at}], 600.0, sr)
        loud = [float(np.sqrt(np.mean(np.square(bed[int(a * sr):int((a + 10) * sr)], dtype=np.float64)))) for a in range(205, 600, 10)]
        assert min(loud) > 0.05, (at, [round(v, 4) for v in loud])      # through the whole piece, no quiet second looped under the voice


# ------------------------------------------------------------------ 4 eyemend asks the film whether it is painted, not the setting
def test_a_stage_films_second_look_is_not_told_it_is_painted(monkeypatch, tmp_path, setting):
    setting("PAINTED_ON", "TRUE")
    film = str(tmp_path / "film.mp4"); open(film, "wb").write(b"x")
    monkeypatch.setattr(EYE, "_room", lambda *a, **k: True)
    for name in ("_sent", "_back_in", "_keep"): monkeypatch.setattr(CF, name, lambda *a, **k: None)
    monkeypatch.setattr(CC, "stranger", lambda *a, **k: {"moments": [{"wrong": sorted(CC.GRAVE_WRONG)[0], "second": 3}]})
    monkeypatch.setattr(EYE, "grave", lambda m: m); monkeypatch.setattr(EYE, "_faults", lambda *a: []); monkeypatch.setattr(EYE, "_done", lambda *a: None)
    for script, painted in (({"lines": [], "paper": {}}, False), ({"lines": [], "paper": {}, "painted": {"flow": {}, "shots": []}}, True)):
        told = []; monkeypatch.setattr(CC, "_second_look", lambda *a: told.append(a[-1]) or True)
        p = {"id": "SC62", "desk": True, "plan": {}, "eye": {"seen": {}}}      # a desk paper that says stage stays on the stage road (paintfilm._desk_stage)
        EYE._step(p, script, {"seconds": 60.0}, str(tmp_path))
        assert PF._desk_stage(p, script) and PF.is_painted(script) is painted and told and told[0] is painted, (painted, told)


# ------------------------------------------------------------------ 5 the hook writer is told the first deed after the Short begins
def test_the_hook_writer_is_told_the_deed_seen_at_the_shorts_start():
    s = {"title": "T1", "rows_by_code": True, "lines": [{"say": f"line {k}", "seen": ""} for k in range(6)],
         "rows": [{"line": k, "kind": "scene", "who": [{"person": "hero", "action": "idle"}], "things": []} for k in range(6)],
         "painted": {"shots": [{"n": 1, "lines": [1, 2, 3, 4], "t0": 0.0, "flow": {"goes": [{"at": 0.0, "does": "She opens the door"}, {"at": 9.0, "does": "The crowd runs into the sea"}]}}]}}
    seen, _p, _a = SC._seen_people(s, {}, {"i": 3, "j": 5, "w": 3, "t0": 9.0, "t1": 20.0})      # the Short begins at line 4 (index 3), nine seconds into that scene
    assert seen == "The crowd runs into the sea", seen
    assert SC._seen_people(s, {}, {"i": 0, "j": 5, "w": 0, "t0": 0.0, "t1": 20.0})[0] == "She opens the door"
