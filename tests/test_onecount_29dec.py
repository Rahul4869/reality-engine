"""THE ONE COUNT: the open points of the rules by which the patches were joined. Offline; every name and picture here is made up."""
import datetime as dt
import glob
import shutil
import json
import os
import re
import subprocess

import cv2
import numpy as np
import pytest
import time_machine

from whatifs import comicfilm as CF, core, paintbuy as PB, paintplan as PP, shortab as AB, shorts2 as SH, specials as SP
from tests.test_paintfilm_28dec import road      # noqa
from tests.test_realwalk_28dec import _film_walk

# ------------------------------------------------------------------ point 2: the first deed is judged once per FILM


def _ball(a, b, t): return {"carries": "ball", "path": [[0, a, 0.5], [2, b, 0.5]], "hits": [{"t": t, "at": [b, 0.5]}]}


FIRST = {"n": 1, "secs": 3.0, "layers": [{"alive": "hero_a", "at": "left"}, _ball(0.25, 0.75, 2), {"poses": ["cart_go", "cart_stop"], "at": "right", "when": [0, 2.4]}]}
LATER = {"n": 2, "secs": 3.0, "layers": [_ball(0.9, 0.5, 2), {"poses": ["wall_up", "wall_down"], "at": "centre", "when": [0, 2.4]}]}      # the ball comes in from the side it left: lawful for a later deed only
STRIKE = lambda n: {"n": n, "say": "STOP", "strike": True, "secs": 3.0}


def _asks(monkeypatch, setting, **kw):
    """The no-clock road, as a mend of a later line asks it: how often is the writer asked about the cause of that line's shot?"""
    setting("CAUSE_SEEN_ON", "TRUE")
    monkeypatch.setattr(PP, "on", lambda: True)
    monkeypatch.setattr(PP, "_paper_shots", lambda paper: list(paper))
    seen = []

    def ask_read(purse, ask, step, system, prompt, read, role=None):
        seen.append(prompt)
        return [dict(LATER)]
    monkeypatch.setattr(PP.CW, "ask_read", ask_read)
    PP.shots([STRIKE(2)], [], purse=None, ask=lambda *a, **k: {}, **kw)
    return sum(PP.CAUSE_NOTE in p for p in seen)


def test_a_mend_of_a_later_line_is_not_judged_as_the_films_first_deed(monkeypatch, setting):
    assert _asks(monkeypatch, setting, told=[(STRIKE(1), dict(FIRST))]) == 0


def test_the_films_own_first_deed_is_still_judged(monkeypatch, setting):
    assert _asks(monkeypatch, setting) == 1
    assert _asks(monkeypatch, setting, told=[({"n": 1, "say": "a quiet line"}, {"n": 1, "secs": 3.0, "layers": []})]) == 1


# ------------------------------------------------------------------ point 3: the monthly look itself is protected, and a fault from outside buys nothing

from whatifs import enddates as ED


def test_the_monthly_look_stands_on_the_protected_list():
    from tools import repair as R
    assert "whatifs/enddates.py" in R.PROTECTED


OUTSIDE = ["pre-flight failed: the fal balance is too low to start", "episode failed: RuntimeError: Claude answered 429: rate limit", "special crashed: GoogleSignInDead: invalid_grant",
           "release of S1 refused: Meta answered 503", "episode failed: RuntimeError: fal refused the job 403: exhausted balance", "learn crashed: RuntimeError: insufficient credit on the account",
           "episode failed: TimeoutError: read timed out"]


@pytest.mark.parametrize("line", OUTSIDE)
def test_a_fault_from_outside_never_buys_a_repair_build(setting, line):
    setting("END_DATES", "[]"); now = dt.datetime(2027, 3, 10, tzinfo=dt.timezone.utc)
    core.store().append("Run_Log", [{"ts": core.iso(now - dt.timedelta(days=d)), "level": "ERROR", "message": line} for d in range(1, 6)])
    asked = []
    assert ED.start_monthly(now=now, request=lambda spec, kind: asked.append(spec) or True) == "" and asked == [], asked


def test_a_fault_of_our_own_code_still_buys_one(setting):
    setting("END_DATES", "[]"); now = dt.datetime(2027, 3, 10, tzinfo=dt.timezone.utc)
    core.store().append("Run_Log", [{"ts": core.iso(now - dt.timedelta(days=d)), "level": "ERROR", "message": "special crashed: KeyError: 'shots'"} for d in range(1, 6)])
    assert ED.start_monthly(now=now, request=lambda spec, kind: True)["ok"]


# ------------------------------------------------------------------ point 7: a finished film leaves at -14 LUFS plus or minus 1, measured on the file

R = 48000


def _peaky(path, secs=4.0, soft=0.02):
    """A soft tone with sharp clicks: one gain alone stops at the clicks' peak and leaves the whole far too quiet."""
    import numpy as np, soundfile as sf
    t = np.arange(int(secs * R)) / R; x = soft * np.sin(2 * np.pi * 330 * t); x[R // 4::R // 2] = 0.85
    sf.write(path, np.stack([x, x], 1).astype(np.float32), R); return path


def _picture(path, secs=4.0, size="108x192"):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=gray:s={size}:r=30:d={secs}", "-pix_fmt", "yuv420p", path], check=True); return path


def _levels(setting):
    for k, v in (("SHORT_LUFS", "-14"), ("SHORT_TRUE_PEAK_DB", "-1"), ("SHORT_END_WITHIN_DB", "13")): setting(k, v)


def _right(path):
    lu, pk = AB.loudness(path)
    assert -15.0 <= lu <= -13.0 and pk <= -0.95, (lu, pk)


def test_a_short_leaves_at_its_loudness_whatever_its_mix_was(tmp_path, setting, monkeypatch):
    _levels(setting); monkeypatch.setattr(SP, "_vsize", lambda *a: (108, 192)); monkeypatch.chdir(tmp_path)
    clip, snd, out = _picture(str(tmp_path / "c.mp4")), _peaky(str(tmp_path / "s.wav")), str(tmp_path / "o.mp4")
    (tmp_path / "a.ass").write_text("[Script Info]\nScriptType: v4.00+\nPlayResX: 108\nPlayResY: 192\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize\nStyle: Default,Arial,12\n\n[Events]\nFormat: Layer, Start, End, Style, Text\n", encoding="utf-8")
    SH._assemble([{"start": 0.0, "end": 4.0}], [clip], snd, "a.ass", ".", out, 4.0)
    _right(out); assert not [f for f in os.listdir(tmp_path) if "_level" in f or "_peak" in f]


def test_the_long_comic_film_is_measured_on_its_own_file(tmp_path, setting, monkeypatch):
    """The mix before the encoder is left as it comes here: only a measure on the finished file can set it right."""
    _levels(setting)
    from whatifs import storysound as SS
    monkeypatch.setattr(SS, "loud", lambda *a, **k: None); monkeypatch.setattr(AB, "master", lambda *a, **k: {})
    monkeypatch.setattr(CF, "bed", lambda script, clock, total, fid, path, rate: (_peaky(path), [])[1])
    import numpy as np, soundfile as sf
    t = np.arange(4 * R) / R; sf.write(tmp_path / "voice.wav", (0.02 * np.sin(2 * np.pi * 220 * t) * (t < 3.0)).astype(np.float32), R)
    _picture(str(tmp_path / "silent.mp4"))
    made = CF.sound({"id": "C1"}, {"rows": []}, {"clock": {}, "seconds": 4.0, "units": [{"line": 0, "start": 0.1, "end": 3.0, "text": "a", "words": [{"w": "a", "t0": 0.1, "t1": 3.0}]}]}, str(tmp_path))
    _right(made["path"])


def test_the_hour_and_an_episode_are_measured_on_the_joined_file(tmp_path, setting):
    _levels(setting)
    from whatifs import hourfilm as HF, render as RN
    wav = _peaky(str(tmp_path / "p.wav")); clip = _picture(str(tmp_path / "c.mp4"))
    out = str(tmp_path / "hour.mp4"); HF.join([{"video": clip, "sound": wav}, {"video": clip, "sound": wav}], out); _right(out)
    out = str(tmp_path / "master.mp4"); RN.mux(clip, wav, out); _right(out)


def test_every_other_maker_of_a_finished_film_measures_its_file():
    from whatifs import joinfilm as JF, scenecut as SC, setfilm as SF, spinoff as SPO
    import inspect
    for fn in (JF.loud, SF.film, SP._assemble, SPO.run, SPO.compile_month, SC.join):
        assert "AB.level(" in inspect.getsource(fn), fn.__name__


def test_a_film_that_is_loud_enough_already_is_left_byte_for_byte(tmp_path, setting):
    _levels(setting)
    import numpy as np, soundfile as sf
    w, out = str(tmp_path / "q.wav"), str(tmp_path / "q.m4a")
    sf.write(w, (0.28 * np.sin(2 * np.pi * 330 * np.arange(4 * R) / R)).astype(np.float32), R)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", w, "-c:a", "aac", out], check=True)
    lu = AB.loudness(out)[0]; assert -15.0 <= lu <= -13.0, lu
    was = open(out, "rb").read(); assert AB.level(out) == lu and open(out, "rb").read() == was


# ------------------------------------------------------------------ point 8: a sheet's fields are cut inside their borders

FORCE = {"id": "fx", "kind": "force", "layout": "grid", "ground": "green", "fields": [{"name": n, "text": "x"} for n in ("front", "body", "close", "word")]}


def _force_sheet(tmp_path, green_columns=(), margin=0):
    """Four fields of 200 x 150; the close one (lower left) fills its field, but for `green_columns` counted from its left border, or a margin all round."""
    im = np.zeros((300, 400, 3), np.uint8); im[:] = (0, 255, 0)
    im[20:130, 0:90] = (200, 40, 30); im[20:130, 200:400] = (20, 60, 220); im[190:260, 240:360] = (255, 255, 255)
    im[150 + margin:300 - margin, margin:200 - margin] = (220, 20, 200)
    for x in green_columns: im[150:300, x] = (0, 255, 0)
    pic = str(tmp_path / "sheet.png"); cv2.imwrite(pic, im); return pic


@pytest.mark.parametrize("soft", [(0,), (0, 4)])      # one soft pixel column at the border, and one on the first line of what is kept
def test_one_soft_column_does_not_refuse_a_good_force_sheet(tmp_path, soft):
    res = PB.cut(_force_sheet(tmp_path, soft), FORCE, str(tmp_path / "f"), "ep")
    assert res["ok"], res["faults"]


def test_every_field_of_a_sheet_is_cut_four_pixels_inside_its_borders(tmp_path):
    res = PB.cut(_force_sheet(tmp_path), FORCE, str(tmp_path / "f"), "ep")
    assert [cv2.imread(f["file"], cv2.IMREAD_UNCHANGED).shape[:2] for f in res["fields"]] == [(142, 192)] * 4


def test_a_close_field_that_does_not_fill_is_still_refused(tmp_path):
    res = PB.cut(_force_sheet(tmp_path, margin=20), FORCE, str(tmp_path / "f"), "ep")
    assert not res["ok"] and any("close force field" in f for f in res["faults"])


# ------------------------------------------------------------------ point 9: what lies under his feet decides the seat of a figure

def _slab(tmp_path, name, x0, x1, y0=140):
    im = np.zeros((180, 320, 3), np.uint8); im[:] = (0, 255, 0); im[y0:180, x0:x1] = (60, 90, 140)
    cv2.imwrite(str(tmp_path / name), im); return {"pic": str(tmp_path / name), "green": 1, "near": 0.5, "size": 1.0}


def _seated(tmp_path, setting, seat, slab=None, place="sea_shore.png"):
    from tests.test_paintseat_29dec import _figure, _place, _simple_plan
    from whatifs import paintlive as PL
    setting("PAINT_CONTACT_ON", "TRUE")
    P = _simple_plan(_place(tmp_path, place, (150, 130, 160)), _figure(tmp_path, "hero.png", (170, 160, 150)), seat=seat)
    if slab: P["layers"].insert(1, slab)
    L = PL.stage(P, str(tmp_path)); got = getattr(L[-1], "_seat", None)
    return got and got["kind"]


def test_a_wide_thing_under_his_feet_is_ground_whatever_the_place_is_called(tmp_path, setting):
    assert _seated(tmp_path, setting, "water") == "water"
    assert _seated(tmp_path, setting, "water", _slab(tmp_path, "deck.png", 20, 300)) == "ground"      # a deck wider than half the picture
    assert _seated(tmp_path, setting, None, _slab(tmp_path, "deck2.png", 20, 300)) == "ground"      # the same where only the place's name is read
    assert _seated(tmp_path, setting, "water", _slab(tmp_path, "raft.png", 125, 195)) == "water"      # narrower than half: the water decides
    assert _seated(tmp_path, setting, "water", _slab(tmp_path, "far.png", 20, 300, y0=176)) == "water"      # wide, but it does not hold the feet point


def test_a_figure_held_by_a_hand_in_the_sky_stands_on_ground(tmp_path, setting):
    assert _seated(tmp_path, setting, "sky", place="bright_sky.png") is None
    assert _seated(tmp_path, setting, "sky", _slab(tmp_path, "hand.png", 40, 280), place="bright_sky.png") == "ground"


def test_a_figure_in_the_air_gets_no_ring_and_no_line(tmp_path, setting):
    from tests.test_paintseat_29dec import _figure, _place
    from whatifs import paintlive as PL, paintseat as SEAT
    setting("PAINTED_ON", "TRUE"); setting("PAINT_CONTACT_ON", "TRUE")
    sea, fig = _place(tmp_path, "sea_shore.png", (150, 130, 160), w=640, h=360), _figure(tmp_path, "hero.png", (170, 160, 150), w=160, h=280)
    files = {"sea_shore": {"pic": sea, "kind": "place"}, **{n: {"pic": fig, "kind": "figure", "ground": "green", "box": [0.2, 0.1, 0.8, 0.92]} for n in ("hero_stand", "hero_leap")}}
    P = PP.plan({"secs": 2.0, "camera": "still", "layers": [{"place": "sea_shore"}, {"alive": "hero_leap", "size": "whole", "at": "centre"}]}, files)
    assert getattr(PL.stage(P, str(tmp_path))[1], "_seat", None) is None
    P = PP.plan({"secs": 2.0, "camera": "still", "layers": [{"place": "sea_shore"}, {"poses": ["hero_stand", "hero_leap"], "when": [0.0, 1.0], "size": "whole", "at": "centre"}]}, files)
    L = PL.stage(P, str(tmp_path))[1]
    assert SEAT._footing(L, P, 0.5, P["w"], P["h"], "water") == 1.0 and SEAT._footing(L, P, 1.5, P["w"], P["h"], "water") == 0.0


# ------------------------------------------------------------------ point 10: five laws for the writer's and the shot planner's guide

FIVE = ("never repeats the question of the title", "In a freeze one thing or being goes on moving", "hits alone, 0.5 to 0.8 s, before the next word",
        "Nobody stands suddenly in a new place", "A zoom into a thing is no deed")


def test_the_writer_and_every_shot_planner_are_told_the_five_laws(setting):
    from whatifs import comicwrite as CW, stagewrite as SW
    guides = {"words": CW._system(CW.WORDS_ASK), "painted shots": PP.shots_system([]), "stage shots": SW.shots_system({"man"}), "cut-out shots": CW._shots_system({"man"})}
    for who, text in guides.items():
        assert not [law for law in FIVE if law not in text], who


def test_a_title_question_said_again_is_a_fault_of_the_soft_kind(setting):
    from whatifs import filmlaws as FL
    say = lambda s, who="": {"say": s, "who": who}
    lines = [say("What if your kettle sang when you lied"), say("The man wants a quiet cup of tea"), say("So what if your kettle sang when you lied?"), say("what if your kettle sang when you lied", "sister")]
    paper = dict(FL.named(lines), title="What if your kettle sang when you lied?")
    got = FL.title_again(paper)
    assert len(got) == 1 and got[0].startswith("line 2 ") and not [x for x in FL.faults(paper, "long") if x in got]      # never among the laws that hold a film
    assert FL.title_again(dict(FL.named(lines[:2]), title=paper["title"])) == []


def test_a_repeated_title_question_is_asked_once_then_a_note_and_holds_nothing(tmp_path, setting):
    from whatifs import comicwrite as CW
    from tests.test_comicwrite import IDEA, Writer
    setting("COMIC_DRAWER", "cutout")
    asked = []
    w = Writer(laws=lambda p: asked.append(p) or {"lines": []})
    for i in (3, 40): w.lines[i] = dict(w.lines[i], say=IDEA["title"], who="")
    core._logbuf.clear()
    got = CW.run(IDEA, "T10", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert got and len(asked) == 1 and "the question of the title again" in asked[0]
    assert any("the question of the title again" in str(x.get("message")) for x in core._logbuf)


# ------------------------------------------------------------------ point 11: a count that is seen (a leave, never a check)

def test_the_writer_is_told_a_film_may_have_one_count_that_is_seen():
    from whatifs import comicwrite as CW, filmlaws as FL
    line = "A film MAY have one count that is SEEN running to its end, standing in the world, falling back at least once."
    assert CW._system(CW.WORDS_ASK).count(line) == 1
    assert not [x for x in FL.faults(FL.named([{"say": "a man wants a quiet cup of tea"}]), "long") if "falls back" in x or "running to its end" in x]      # no check, no refusal


# ------------------------------------------------------------------ joined: D2's eye law on a sheet, inside M15's second try

def test_an_eye_colour_left_after_the_second_try_is_put_right_and_the_field_keeps_its_deed():
    rows = [{"n": 1, "who": "ana", "say": "So it goes.", "seen": "ana at the yard gate"}]
    deed = "ana hauls the gate shut with both arms, brown eyes wide"
    sheet = {"id": "s", "kind": "figure", "of": "ana", "look": "a tall woman with green eyes and a red coat",
             "fields": [{"name": "ana_haul", "text": deed}, {"name": "ana_stand", "text": "ana stands, seen from low down"}, {"name": "ana_run", "text": "ana runs, seen from the side"}, {"name": "ana_fall", "text": "ana falls, seen from above"}]}
    got = PP._read_sheets({"sheets": [sheet]}, rows, last=True)
    text = next(f["text"] for s in got for f in s["fields"] if f["name"] == "ana_haul")
    assert "hauls the gate shut" in text and "green eyes" in text, text


# ------------------------------------------------------------------ RULES 28: the reader who should know nothing is not given the direction

def test_the_telling_reader_is_not_given_the_direction():
    from whatifs import direction as DIR
    assert "telling_reader" in DIR.BLIND


# ------------------------------------------------------------------ RULES 25: the code's own safe shot is never a bare camera move

def _sheet(kind, of, *names):
    return {"id": f"{kind}_{of}", "kind": kind, "of": of, "fields": [{"name": n, "text": n} for n in names]}


def test_the_codes_safe_shot_changes_inside_and_stands_at_most_1_8_seconds(setting):
    setting("PAINTED_ON", "TRUE")
    rows = [{"n": 1, "who": "ana", "say": "So it goes.", "place": "yard", "seen": "ana at the gate"}]
    yard = _sheet("place", "yard", "yard_as")
    def safe(sheets, t1):
        shot = PP._safe_clock_shot({"lines": [0], "t0": 10.0, "t1": t1}, rows, [[10.0, t1]], sheets)
        views = shot.get("cuts") or [shot]
        assert shot["t1"] - shot["t0"] == pytest.approx(t1 - 10.0) and shot["lines"] == [1]      # the hole it fills and its line stay: nothing missing is hidden from the count
        assert all((v.get("secs") or shot["secs"]) <= 1.8 + 1e-6 for v in views), views
        shown = [tuple(str(l.get("poses") or l.get("alive") or l.get("face") or l.get("stride")) for l in v["layers"] if set(l) & {"poses", "alive", "face", "stride"}) for v in views]
        return shot, views, shown
    for t1 in (11.6, 16.0):
        for sheets in ([yard, _sheet("figure", "ana", "ana_stand", "ana_run")], [yard, _sheet("figure", "ana", "ana_stand"), _sheet("faces", "ana", "ana_face")]):
            shot, views, shown = safe(sheets, t1)
            assert all(shown) and (all("[" in x[0] for x in shown) or len(set(shown)) > 1), (t1, shown)      # the figure changes pose or face inside the shot
        shot, views, shown = safe([yard], t1)
        assert all(any("piece" in l for l in v["layers"]) for v in views) and not any(shown), views      # nobody there: still no bare camera move
        shot, views, shown = safe([yard, _sheet("figure", "ana", "ana_stand")], t1)
        assert not any(shown) and all(any("piece" in l for l in v["layers"]) for v in views), views      # a figure that cannot change does not stand frozen under a moving camera


# ------------------------------------------------------------------ RULES 26: the stake is somebody we would miss

def test_the_idea_law_and_the_stakes_question_say_who_is_at_stake(setting):
    from whatifs import comicidea as CI
    line = "What is at stake is somebody we can see and would miss, not a contract or a number, and only the hero can save them"
    for worlds in ("TRUE", "FALSE"):
        setting("WORLDS_ON", worlds)
        assert CI._idea_system().count(line.replace("the hero", 'the hero (if "power": true, only THIS power)') + ".") == 1 and CI._judge_system().count(line + ".") == 1, worlds
        assert "THIS power" not in CI._judge_system() and CI._judge_system(True).count(line + " (of an idea marked [power], only THIS power can).") == 1, worlds


# ------------------------------------------------------------------ RULES 28: the swagger only where a field says yes

def test_a_short_that_only_names_its_impossible_thing_speaks_with_the_lively_base_mark():
    from whatifs import breath as BR
    assert BR.mark([], "a kettle that sings when somebody lies") == f"[{BR.MARK}]"      # words about the story's thing say nothing about who has it
    assert BR.mark([], True) == f"[{BR.SWAGGER}]" and BR.mark([], "true") == f"[{BR.SWAGGER}]" and BR.mark([], None) == f"[{BR.MARK}]"


# ------------------------------------------------------------------ RULES 30: killed while writing, refused for money on its return: the idea goes back

def test_a_film_killed_while_writing_and_then_refused_for_money_gives_its_idea_back(setting, monkeypatch):
    import datetime as dt
    from whatifs import comicidea as CI, governor as G, setplan as SPL, storyshort as ST
    now = dt.datetime(2026, 12, 29, 9, tzinfo=dt.timezone.utc); setting("COMIC_ON", "TRUE")
    monkeypatch.setattr(G, "film_holds", lambda *a, **k: True); monkeypatch.setattr(G, "film_over", lambda: None)
    def refused(p, what, need, after): raise CF.Held("money: Rs 400 are spent, Rs 450 is the most")
    monkeypatch.setattr(CF, "_pays", refused)
    for out, back in (("write:0", "waiting"), (None, "taken")):
        idea = f"CI30{back}"; SPL._row(CI.IDEA, idea, now, json=SPL._js({"title": "What If The Kettle Sang", "wish": "a quiet cup", "state": "taken"}))
        p = {"id": f"SC30{back}", "title": "t", "plan": {}, "step": "writing", "idea": idea, **({"out": out} if out else {})}
        monkeypatch.setattr(CF, "current", lambda: p); monkeypatch.setattr(CF, "open_films", lambda: [p])      # K79: a job asks the open films
        got = CF._film(now, True)
        row = next(r for r in ST.rows(CI.IDEA) if r.get("id") == idea)
        assert json.loads(row["json"])["state"] == back, (out, got, row["json"])


# ------------------------------------------------------------------ RULES 34: one visit waits for YouTube's processing under 180 s, all its uploads together

def test_all_waiting_for_processing_in_one_visit_stays_inside_the_budget(setting, monkeypatch):
    from whatifs import publish as PUB, release as REL
    setting("SHORT_THUMB_ON", "TRUE"); setting("SHORT_THUMB_WAIT_S", "180"); setting("SHORT_LOCALIZE_ON", "FALSE")
    slept = []
    monkeypatch.setattr(REL, "FAKE", False); monkeypatch.setattr(REL.time, "sleep", slept.append); monkeypatch.setattr(REL, "_VISIT_WAITED", [0.0])
    monkeypatch.setattr(PUB, "yt_read", lambda vid: {"processed": False}); monkeypatch.setattr(PUB, "yt_playlist", lambda *a: True)
    monkeypatch.setattr(REL, "_size_receipt", lambda *a: [REL.SKIPPED, "x"]); monkeypatch.setattr(REL, "_paid_receipt", lambda vid, rc, was: rc)
    out = []
    for vid in ("V1", "V2", "V3"):
        rc = {"translations": [REL.OFF, "x"], "captions": [REL.OFF, "x"]}
        REL._extras_youtube(vid, rc, {"id": vid, "script": "", "made": "", "format": ""}, "cover.jpg", {}, True, dt.datetime(2027, 1, 2, tzinfo=dt.timezone.utc)); out.append(rc["thumbnail"][0])
    assert sum(slept) <= 180 and out == [REL.WAITING] * 3, (sum(slept), out)


# ------------------------------------------------------------------ RULES 36: a story is never held for a number

def test_a_use_count_that_is_off_is_a_note_and_the_story_goes_on(tmp_path, setting):
    from whatifs import comicwrite as CW
    from tests.test_comicwrite import IDEA, Writer, spine
    setting("COMIC_DRAWER", "cutout")
    d = spine(); d["uses"][1]["wish"] = d["uses"][0]["wish"]      # two wishes alike, on both answers
    w = Writer(spine=lambda p: json.loads(json.dumps(d)), mend=lambda p: json.loads(json.dumps(d)))
    core._logbuf.clear()
    got = CW.run(IDEA, "R36", ask=w, spent=lambda ep: 0.0, work=str(tmp_path))
    assert got and [s for _r, s in w.log].count("spine") == 1      # RULES 41: a count on a story buys no second plot: a note at once
    assert any("alike" in str(x.get("message")) for x in core._logbuf)


# ------------------------------------------------------------------ RULES 37: what a platform would refuse for its length is cut by code first

def test_a_playlists_name_and_words_are_cut_to_what_youtube_takes(monkeypatch):
    from whatifs import publish as PUB
    seen = []
    monkeypatch.setattr(PUB, "FAKE", True); monkeypatch.setattr(PUB, "_fake_put", lambda *a, **k: seen.append(k))
    assert PUB.yt_playlist("v1", "N" * 400, "d" * 9000)
    assert len(seen[-1]["playlist"]) == 150 and len(seen[-1]["playlist_about"].encode()) <= 4900
    assert len(PUB.ig_reel_params("x" * 9000)["caption"]) <= 2200 and len(PUB.yt_body("T" * 300, "d" * 9000, [])["snippet"]["title"]) <= 100


# ------------------------------------------------------------------ RULES 24: what V1 frees is free: no sum holds the price of a look nobody asks

def test_no_money_is_held_for_the_looks_v1_silenced(setting):
    from whatifs import comicfilm as CF, viewer as VW
    setting("VIEWER_ON", "TRUE"); setting("REPEAT_JUDGES_ON", "TRUE"); asked, held = CF.viewer_usual(), VW.inr(500.0, 200)
    setting("REPEAT_JUDGES_ON", "FALSE")
    assert asked == CF.VIEWER_USUAL_INR and CF.viewer_usual() == pytest.approx(CF.VIEWER_USUAL_INR / 3)      # one look at the strips, not three
    assert 0 < VW.inr(500.0, 200) < held / 2 and VW.inr(500.0, 0) == 0.0 and VW.inr(500.0, only_s=60.0) == 0.0


# RULES 24: the money of a usual painted film at January's prices goes to both craft masters first, then the picture mend,
# then the third thumbnail. The mend does not fit (about Rs 77), so the third must stand: the stranger's look is the door's
# look asked early, and the third thumbnail's gate held that look a second time (Rs 16 no one would ever pay).
@pytest.fixture
def january():
    def clean():      # two walks of one length share a film id: neither is a resume of the other (as in test_m14_stranger_mends)
        for old in glob.glob(os.path.join(core.WORK, "**", "*SCREAL500*"), recursive=True): shutil.rmtree(old, ignore_errors=True)
    clean()
    with time_machine.travel(dt.datetime(2027, 1, 4, 6, 0, tzinfo=dt.timezone.utc), tick=True): yield
    clean()


def test_r24_a_usual_film_of_2027_keeps_both_masters_and_the_third_thumbnail(january, road, setting, monkeypatch):
    seen = {}
    made = CF.make
    def make(p, *a, **k):
        try: return made(p, *a, **k)
        finally: seen.update(p)
    monkeypatch.setattr(CF, "make", make)
    # 1 Jan 2027: under the live stop of a film, Rs 1,500 (tests/test_january_1jan.py); since the told road and the teller's readers the old default of Rs 450 no longer holds such a film at January's prices
    shipped = lambda k, v: setting(k, {"REPEAT_JUDGES_ON": "FALSE", "COMIC_FILM_MAX_INR": "1500"}.get(k, v))      # as the cells stand
    assert _film_walk(road, shipped, monkeypatch, 500.0, paid=[]) == "film done"
    assert not {"acting master", "light master"} & set(seen.get("left_out") or [])
    assert "third loud cover" not in (seen.get("left_out") or [])


def test_r21_every_checkout_of_the_whole_history_leaves_the_old_files_on_the_server():
    """RULES 21: the history is over 30 GiB."""
    import yaml
    seen = 0
    for path in glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows", "*.yml")):
        with open(path, encoding="utf-8") as f: flow = yaml.safe_load(f)
        for job in (flow.get("jobs") or {}).values():
            for step in job.get("steps") or []:
                if not str(step.get("uses") or "").startswith("actions/checkout"): continue
                got = step.get("with") or {}
                if got.get("fetch-depth") == 0: seen += 1; assert got.get("filter") == "blob:none", path
    assert seen >= 1


def test_r19_a_standard_frame_is_the_same_instant_whatever_the_frame_rate_cell_says(monkeypatch, setting):
    """RULES 19: the kept family_day differed by 6 of 255 because the tool drew at 60 a second what the tests had drawn at 25."""
    import importlib.util, json
    from PIL import Image
    from whatifs import comicstage as CG
    spec = importlib.util.spec_from_file_location("stage_frames", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "stage_frames.py"))
    SFr = importlib.util.module_from_spec(spec); spec.loader.exec_module(SFr)
    got = []

    def run_draw(sheet, out, a, b, **k):
        with open(sheet, encoding="utf-8") as f: p = json.load(f)
        got.append((p["out_fps"], p["fps"], p["out_frames"], p["frames"], a))
        os.makedirs(out); Image.new("RGB", SFr.SIZE).save(os.path.join(out, f"f{a:05d}.jpg"))
    monkeypatch.setattr(CG, "run_draw", run_draw)
    for fps in ("25", "60"):
        setting("STAGE_OUT_FPS", fps); SFr.draw("family_day")
    assert got[0] == got[1] and got[0][0] == got[0][1] and got[0][2] == got[0][3], got
