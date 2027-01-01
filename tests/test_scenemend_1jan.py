"""A Short out of a long film (whatifs/scenemend.py): told back before it is chosen, its words say what a stranger misses, its last second names the film's open question, and a no of the film judge is mended once from the kept picture. Offline, WI_FAKE=1, a made-up film."""
import datetime as dt, json, os, subprocess

import numpy as np
import pytest
from whatifs import comicfilm as CF, core, filmjudge as FJ, models as M, paintalive as PA, paintcut as PC, publicdoor as DOOR, scenecut as SC, setfilm as SF, shorts2 as SH, storyrun as STR
from tests.test_k46_nothing_stands import known_for, view
from tests.test_scenecut_26dec import LID, NOW, _kept, _long, film, road      # noqa: F401 (road is a fixture)
from tests.test_sceneshort_27dec import _rich_film

NO = "the rows: {} is a no"


@pytest.fixture
def money(monkeypatch):
    monkeypatch.setattr(CF, "_had", lambda fid: 0.0); monkeypatch.setattr("whatifs.governor.extras_allowed", lambda *a, **k: (True, ""))


def _mend(): from whatifs import scenemend; return scenemend


def _clip(path, seconds, text="testsrc2=size=320x180:rate=10"):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", text, "-t", str(seconds), "-pix_fmt", "yuv420p", str(path)], check=True, timeout=120); return str(path)


# ------------------------------------------------------------------ 1 before it is chosen
def test_each_scene_is_read_whole_with_three_pictures_and_told_back(money, tmp_path):
    script, voice = _rich_film(); cands = SC.pick_scenes(script, voice, n=3, learned=[]); asked = []; assert len(cands) >= 2
    script["lines"][cands[0]["j"]]["say"] += " " + "and on it goes " * 20 + "to the very last word"
    def see(system, prompt, images, episode=None, **k):
        asked.append((prompt, images, episode)); return {"picks": [{"index": 0}], "scenes": [{"index": 0, "told": "Somebody runs.", "missing": "why the bricks fall when he speaks", "alone": False}, {"index": 1, "told": "A taxi nearly hits a man.", "missing": "none", "alone": True}]}
    got = SC.look_pick(script, voice, cands, LID, limit=2, film=_clip(tmp_path / "film.mp4", 130), see=see)
    (prompt, images, lid), = asked; assert len(images) == len(cands) and lid == LID and "to the very last word" in prompt and "missing" in prompt
    import base64, cv2
    board = cv2.imdecode(np.frombuffer(base64.b64decode(images[0][1]), np.uint8), 1); assert board.shape[1] == 3 * 512
    assert [c["i"] for c in got] == [cands[1]["i"], cands[0]["i"]], "the one that is whole by itself goes first"
    assert got[1]["missing"] == "why the bricks fall when he speaks" and got[0]["missing"] == "" and not got[0].get("unjudged")


def test_a_choice_nobody_made_says_so(money, monkeypatch):
    script, voice = _rich_film(); cands = SC.pick_scenes(script, voice, n=3, learned=[])
    monkeypatch.setattr(M, "ask", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("away")))
    assert all(c["unjudged"] for c in SC.look_pick(script, voice, cands, LID))


def test_no_answer_with_the_pictures_is_read_by_the_words_alone(money, tmp_path):
    script, voice = _rich_film(); cands = SC.pick_scenes(script, voice, n=3, learned=[])
    got = SC.look_pick(script, voice, cands, LID, limit=1, film=_clip(tmp_path / "film.mp4", 130), see=lambda *a, **k: None, ask=lambda *a, **k: {"picks": [{"index": 1}]})
    assert [c["i"] for c in got] == [cands[1]["i"]] and not got[0].get("unjudged")


# ------------------------------------------------------------------ 2 its words
def _words(monkeypatch, money, reply, **more):
    script, voice = _rich_film(); script["wish"] = "every lie you told drops a brick on your boss"; c = dict(SC.pick_scenes(script, voice, n=3, learned=[])[0], **more); asked = []
    def ask(role, prompt, **k): asked.append(prompt); return json.dumps(reply)
    return script, c, SC.hook_words(script, voice, c, LID, long_title="What if every lie turned into a brick?", ask=ask, recent=[]), asked


def test_the_words_on_the_picture_say_what_the_stranger_missed(monkeypatch, money):
    reply = {"hooks": ["YOUR LIE DROPS A REAL BRICK", "HIS CURSED COAT DROPS A BRICK"], "titles": ["Bricks fell on his shoes", "The coat that cannot lie"], "open": "Who carries the last brick?"}
    _s, _c, got, asked = _words(monkeypatch, money, reply, missing="the coat is cursed")
    assert "MISSED THIS FACT: the coat is cursed" in asked[0] and got["hook"] == "HIS CURSED COAT DROPS A BRICK" and got["open"] == "Who carries the last brick?"
    _s, _c, got, asked = _words(monkeypatch, money, reply); assert got["hook"] == "YOUR LIE DROPS A REAL BRICK" and "MISSED THIS FACT" not in asked[0]


@pytest.mark.parametrize("said", ["Who stole the silver spaceship?", "Who carries the last brick", "Subscribe for the last brick?", "Brick?", None, {"a": 1}, "Does he tell the whole ugly truth to his boss at the very end?"])
def test_a_question_that_is_not_the_films_is_not_shown(said):
    script, _v = _rich_film(); assert _mend().held_to_film(said, script) == ""


# ------------------------------------------------------------------ 3 the last second
def test_every_short_ends_on_the_films_open_question(monkeypatch, tmp_path):
    rows = []; monkeypatch.setattr(SH, "_rows", lambda: rows); script = {"paper": {"sub_ask": "Subscribe, or the kettle tells him"}}
    for i in range(6):
        (a, b, text, *_), = SC.small_writing(script, "SCnew", "", "", 30.0, "Who carries the very last brick?"); assert b == 30.0 and 1.0 <= 30.0 - a <= 2.0 and text.replace("\\N", " ").endswith("Who carries the very last brick?")
        rows.append({"id": f"SC{i}", "turns": f"story_scene_of=CF1;story_scene={i}", "status": "POSTED", "yt_id": f"y{i}"})
    ass = open(SC.captions([], str(tmp_path / "c.ass"), small=[(a, b, text, 540, 264, 8)]), encoding="utf-8").read(); assert "\\N" in ass and "last brick?" in ass


def test_without_a_question_of_its_own_the_films_title_asks():
    script, _v = _rich_film(); script["title"] = "What If Every Lie Turned Into A Brick"; assert _mend().last_words(script, {}, script["title"]) == "What If Every Lie Turned Into A Brick?"
    assert _mend().last_words(script, {"open": "Who carries the last brick?"}, "x") == "Who carries the last brick?" and _mend().last_words(script, {}, "The Brick Man") == ""


# ------------------------------------------------------------------ 4 after a no
def _row(ep): return next(r for r in core.store().rows("Specials") if r.get("id") == ep)


def _made(tmp_path, monkeypatch, plant=None):
    """One Short through the real road; plant = what is done to the chosen scene first."""
    monkeypatch.setattr(SH, "_STEPS_SEEN", {})      # another test's Short of the same number leaves its steps, and its mend, in this process
    script, voice = film(); _long(); _kept(tmp_path, script, voice); real = SC.choose
    monkeypatch.setattr(SC, "pick_scenes", lambda *a, **k: []); monkeypatch.setattr(SC, "choose", lambda *a, **k: (plant or (lambda c: c))(real(*a, **k)))
    got = SC.run(LID, NOW); assert got["ok"], got
    return got, script, voice


def _sound(path, a, b):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", path, "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, timeout=60).stdout
    x = np.frombuffer(raw, np.int16) / 32768; return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0


def test_an_end_cut_in_mid_word_comes_back_whole_and_passes(road, tmp_path, monkeypatch):      # noqa: F811
    cut = lambda c: dict(c, t1=round(c["t1"] - .35 - .3, 3))      # 0.3 s of its last word is gone
    got, _s, _v = _made(tmp_path, monkeypatch, cut); ep = got["id"]; was = dict(_row(ep)); assert _sound(got["path"], got["seconds"] - .12, got["seconds"] - .02) > .05, "the plant: it ends inside a word"
    looks = []
    def judge(fid, kind, path):
        looks.append(path); return ("fail", {"why": NO.format("ends_clean"), "digest": "a", "version": "v"}) if len(looks) == 1 else ("pass", {"why": "no fault found, not compared", "digest": "b", "version": "v"})
    monkeypatch.setattr(DOOR, "_judge", lambda: judge); monkeypatch.setattr(DOOR, "judge_ready", lambda *a: (True, "")); monkeypatch.setattr(DOOR, "waiting", lambda now: [(ep, "short", None)]); monkeypatch.setattr(DOOR, "_leave", lambda *a: None)
    DOOR.sweep(NOW + dt.timedelta(hours=1)); now = _row(ep)
    assert len(looks) == 2 and DOOR._rows(ep, DOOR.VERDICT)[-1]["status"] == "pass" and now["sha"] != was["sha"] and float(now["sec"]) > float(was["sec"])
    end = float(now["sec"]); assert _sound(looks[1], end - .9, end - .5) > .05 and _sound(looks[1], end - .12, end - .02) < 1.3 * 10 ** (SC.END_BED_DB / 20), "its last word is whole, and at the end nobody speaks: only the place goes on (scenecut.end_bed)"
    assert json.loads(now["steps"])["remake"].startswith("its end") and STR.again(ep, NO.format("ends_clean"), {}) == "", "once only"


def test_the_true_end_of_a_word_is_heard_not_reckoned(tmp_path):
    import soundfile as sf
    rate = 16000; x = np.zeros(rate * 6); x[rate:int(3.4 * rate)] = .2 * np.sin(np.arange(int(2.4 * rate)) / 9); sf.write(tmp_path / "v.wav", x, rate)
    assert _mend().true_end(str(tmp_path / "v.wav"), 3.0, 5.0) == pytest.approx(3.4, abs=.05) and _mend().true_end(str(tmp_path / "v.wav"), 3.0, 3.2) == 3.2


def test_captions_that_are_wrong_are_written_anew_from_the_script(road, tmp_path, monkeypatch):      # noqa: F811
    got, _s, _v = _made(tmp_path, monkeypatch); ep = got["id"]; seen = []; real = SC.captions; monkeypatch.setattr(SC, "captions", lambda said, *a, **k: seen.append(said) or real(said, *a, **k)); monkeypatch.setattr(_mend(), "where", lambda *a: [])
    units = SC.units; monkeypatch.setattr(SC, "units", lambda *a: [dict(u, words=[dict(w, w="TEH") for w in u["words"]]) for u in units(*a)])
    assert STR.again(ep, NO.format("captions_ok"), {}) and [w["w"] for w in seen[0][0]["words"]] == seen[0][0]["text"].split()


def test_another_no_stands(road, tmp_path, monkeypatch):      # noqa: F811
    got, _s, _v = _made(tmp_path, monkeypatch)
    for why in (NO.format("explaining"), "the rows: the figure changes between shots, look_ok is a no", "code gates: length"):
        assert STR.again(got["id"], why, {}) == "" and "remake" not in json.loads(_row(got["id"]).get("steps") or "{}"), why


def test_a_view_with_a_bad_hand_comes_back_as_another_view(tmp_path, monkeypatch):
    plans = [view(0), view(1), view(2)]; known = known_for(plans, (0, 1, 2)); drew = []; src = tmp_path / "film"; (src / "fields").mkdir(parents=True)
    for c in known["views"].values():
        for k in ("pic", "still"): c.setdefault("still", c["pic"] + ".png"); (src / c[k]).write_bytes(b"x")
    monkeypatch.setattr(SC, "_painted", lambda s: True); monkeypatch.setattr(SC, "_upright_views", lambda *a: (plans, [])); monkeypatch.setattr("whatifs.flowplan.short", lambda lid, s, p, ups, *a, **k: (ups, []))
    monkeypatch.setattr(SF, "_rows", lambda p: {"alive": {"json": json.dumps({"alive": known})}}); monkeypatch.setattr(SF, "_back", lambda *a, **k: {}); monkeypatch.setattr(PC, "draw", lambda ups, *a: drew.extend(ups)); monkeypatch.setattr(PA, "lent", lambda *a, **k: {})
    assert _mend().other_view(LID, {"painted": {}}, {}, {"ep": "SH1"}, str(src), str(tmp_path), [4.0], str(tmp_path / "s.mp4"))
    shown = [q["film"]["pic"] for x in drew for q in x["layers"] if q.get("film")]; assert known["views"][PA.name_of(view(1))]["pic"] not in shown and len(shown) == len(drew) and sum(x["secs"] for x in drew) == pytest.approx(9.0)
    lent = dict(known["views"][PA.name_of(view(0))], pic="fields/wide.mp4"); plans[:] = [view(0), view(1), view(2)]; drew.clear(); monkeypatch.setattr(PA, "lent", lambda *a, **k: {PA.name_of(view(1)): lent})
    assert _mend().other_view(LID, {"painted": {}}, {}, {"ep": "SH1"}, str(src), str(tmp_path), [4.0], str(tmp_path / "s.mp4")) and "fields/wide.mp4" in [q["film"]["pic"] for x in drew for q in x["layers"] if q.get("film")]


def test_where_the_picture_is_not_clean_is_asked_by_the_numbered_stills_and_else_read_from_the_judge(tmp_path, monkeypatch):
    from whatifs import comiccheck as CC
    f = _clip(tmp_path / "s.mp4", 24); monkeypatch.setattr(CC, "_see", lambda page, q, ep=None: {"broken": [{"still": 13, "what": "a hand"}]}); assert _mend().where(f, 24.0, "", "SH1", lambda inr: True) == [12.5]
    monkeypatch.setattr(CC, "_see", lambda *a: {"broken": []}); assert _mend().where(f, 24.0, "a melted hand at second 9", "SH1", lambda inr: True) == [9.0]
    monkeypatch.setattr(CC, "_see", lambda *a: pytest.fail("no money")); assert _mend().where(f, 24.0, "a hand", "SH1", lambda inr: False) == []


def test_a_weak_opening_begins_on_a_stronger_later_line():
    script, voice = _rich_film(); c = dict(SC.pick_scenes(script, voice, n=3, learned=[])[0], pre=False); c.update(i=2, j=12, t0=SC.times(voice)[2][0], t1=SC.times(voice)[12][1] + .3); got = _mend().later(script, voice, c)
    assert got["i"] > c["i"] and got["t0"] == SC.times(voice)[got["i"]][0] and _mend().secs(voice, got) >= 26.0 and got["t0"] - c["t0"] <= (c["t1"] - c["t0"]) / 3
    assert _mend().later(script, voice, dict(c, pre=True, w=0)) is None and _mend().later(script, voice, dict(c, j=8, t1=c["t0"] + 26.5)) is None


def test_what_the_judge_said_of_the_first_seconds_is_kept_and_refuses_nothing(monkeypatch, tmp_path):
    from tests import test_story_run as T
    (st, ev), _seen = T._judged(monkeypatch, tmp_path, answers=({**T.YES, "opening": 0.0},)); assert st == "pass" and ev["opening"] == [0.0] * FJ.LIVE_LOOKS


def test_the_picture_is_kept_until_the_judge_has_spoken(road, tmp_path, monkeypatch):      # noqa: F811
    got, _s, _v = _made(tmp_path, monkeypatch); ep = got["id"]; one = {"id": ep}; assert "silent" in SF._rows(one) and SC._state(LID)["made"][0]["kept"]["ep"] == ep
    gone = []; monkeypatch.setattr(SF, "clean", gone.append); assert _mend().tidy(NOW) == 0 and not gone
    DOOR.record(ep, "pass", {}, "d", "v"); assert _mend().tidy(NOW) == 1 and gone == [ep] and "kept" not in SC._state(LID)["made"][0] and _mend().tidy(NOW) == 0


def test_the_paid_proof_plants_what_it_says(tmp_path):
    from tools import told_proof as TP
    script, voice = _rich_film(); c = SC.pick_scenes(script, voice, n=1, learned=[])[0]; got = TP.planted(script, c); assert {l["say"] for l in got["lines"][c["i"]:c["j"] + 1]} <= set(TP.VAGUE) and got["lines"][0] == script["lines"][0] and script["lines"][c["i"]]["say"] not in TP.VAGUE
    import cv2; out = TP.smear(_clip(tmp_path / "a.mp4", 14, "color=c=blue:size=320x180:rate=10"), str(tmp_path / "b.mp4"), 10.0); v = cv2.VideoCapture(out); frames = []
    while (r := v.read())[0]: frames.append(r[1])
    assert float(frames[50].std(axis=(0, 1)).max()) < 5 < float(frames[110].std(axis=(0, 1)).max())


@pytest.mark.parametrize("way", ["phone_beside", "_free_up"])
def test_a_short_begins_while_the_machine_is_the_long_films_only_where_a_bought_maker_can_be_asked(road, tmp_path, monkeypatch, way):      # noqa: F811
    from whatifs import governor as G
    _long(); _kept(tmp_path, *film()); monkeypatch.setattr(PA, "by_machine", lambda: True); monkeypatch.setattr(G, "long_first", lambda: True); monkeypatch.setattr(PA, "spare_usd", lambda: 0.0); asked = []
    monkeypatch.setattr(PA if way == "phone_beside" else SC, way, lambda lid, *a: asked.append(lid) or False, raising=False); assert SC.run(LID, NOW)["skipped"] == "no room" and set(asked) == {LID} and not road
    monkeypatch.setattr(PA if way == "phone_beside" else SC, way, lambda lid, *a: True, raising=False); monkeypatch.setattr(SC, "_finish", lambda *a, **k: {"ok": True}); assert SC.run(LID, NOW)["ok"] and len(road) == 1


def test_a_scene_chosen_before_the_film_stands_is_read_with_the_boards_handed_in(money, tmp_path):
    script, voice = _rich_film(); cands = SC.pick_scenes(script, voice, n=3, learned=[]); seen = []; pages = []
    for n in range(len(cands)): (tmp_path / f"b{n}.jpg").write_bytes(b"picture"); pages.append(str(tmp_path / f"b{n}.jpg"))
    see = lambda role, prompt, pics, *a, **k: seen.append(len(pics)) or {"picks": [{"index": 0}]}
    assert cands and SC.look_pick(script, voice, cands, LID, limit=1, boards=pages, see=see)[0]["picked_by"] in ("look", "moment") and seen == [len(cands)]
    SC.look_pick(script, voice, cands, LID, limit=1, boards=pages + pages, see=see, ask=lambda *a, **k: {"picks": [{"index": 0}]}); assert seen == [len(cands)]      # a board too many: nobody knows whose it is


@pytest.mark.parametrize("answer, code, says", [
    ({"picks": [{"index": 1}], "scenes": [{"index": 0, "told": "Somebody gives something back.", "missing": "what it is", "alone": False}, {"index": 1, "told": "A man runs.", "missing": "none", "alone": True}]}, 0, "planted scene named: True; a good scene passes: True; the smear found: True (1 places named)"),
    (None, 2, "NO ANSWER")])
def test_the_paid_proof_is_booked_under_its_own_name_and_no_answer_is_no_miss(money, tmp_path, monkeypatch, capsys, answer, code, says):
    from tools import told_proof as TP
    from whatifs import comiccheck as CC, setfilm as SF
    script, voice = _rich_film(); names = []; read = []
    def back(p, wd, only=""):
        read.append(p["id"]); f = os.path.join(wd, only + (".mp4" if only == "film" else ".json"))
        if only == "film": _clip(f, 130)
        else: json.dump({"script": script, "voice": voice}[only], open(f, "w", encoding="utf-8"))
    monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(CF, "_had", lambda fid: names.append(fid) or 0.0); monkeypatch.setattr(M, "ask_vision", lambda s, p, pics, ep=None, **k: names.append(ep) or answer)
    monkeypatch.setattr(M, "ask", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("away"))); monkeypatch.setattr(CC, "_see", lambda page, q, ep=None: names.append(ep) or {"broken": [{"still": 3, "what": "a hand"}]})
    monkeypatch.setattr(TP, "smear", lambda path, out, at, secs=2.0: path); cands = SC.pick_scenes(script, voice, n=3, learned=[]); monkeypatch.setattr(CC, "still_s", lambda k, secs: 11.0)
    assert TP.main(LID, str(tmp_path / "wd")) == code; out = capsys.readouterr().out
    assert says in out and set(names) == {TP.BOOK} and set(read) == {LID} and not any(l["say"] in out for l in script["lines"] if len(l["say"]) > 12) and cands
