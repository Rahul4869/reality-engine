"""Batch 2 (22 Dec 2026): what only the join of the launch slate and the beat sheet can break, and the live cell of the first sentence's end moved where a Short starts."""
import datetime as dt
import json, os
import pytest
from whatifs import beat as BEAT, core, fakes as FK, formats as FMT, manage as MG, shorts2 as SH
from tests.test_first_pictures import approved, _made, _sha      # noqa: F401  (approved: a fixture)
from tests.test_beat_22dec import SC


# ------------------------------------------------------------------ the voice step: take() has two joins in it (beat's folder of the second take, desk 2's one-voice rule)
def test_one_shorts_voice_is_made_in_fake_mode_both_takes_of_it(tmp_path, monkeypatch, setting):
    """The real voice() with the real narrate(), nothing stood in: a name take() does not know any more fails HERE, before any Short's job. The second take is asked for as
    the beat sheet asks for it (a pace over its band), so both roads through take() run."""
    asked = []; real = BEAT.retake
    def retake(vo, again, band, ep): v2 = again(); asked.append((vo, v2)); return real(vo, lambda: v2, band, ep)
    monkeypatch.setattr(BEAT, "retake", retake); setting("SHORT_BEAT_ON", "TRUE"); setting("SHORT_GAP_MAX_S", core.DEFAULTS["SHORT_GAP_MAX_S"][0])
    with FMT.short_using("D"): v = SH.voice(json.loads(json.dumps(SC)), "SHJOINV", str(tmp_path))
    assert v["seconds"] > 0 and os.path.getsize(v["wav"]) > 1000 and v["timeline"]["units"][0]["text"], v
    (a, b), = asked; assert os.path.isfile(a.wav_path) and os.path.isfile(b.wav_path) and a.wav_path != b.wav_path      # the second take never writes over the first


# ------------------------------------------------------------------ the first picture: one he approved is never looked at as a stranger sees it, nor made again
def test_the_beat_sheet_never_touches_an_approved_first_picture(tmp_path, monkeypatch, setting, approved):
    pic, write = approved; setting("SHORT_PICTURE_MEND_ON", "TRUE"); setting("SHORT_BEAT_ON", "TRUE"); asked = []
    monkeypatch.setattr(BEAT, "look", lambda *a, **k: asked.append(a) or {"ok": False, "seen": "a street", "moment": "before", "size": "under a quarter"})
    eye = lambda system, prompt, images, episode=None: json.loads(FK.fake_reply("vision", prompt)) if len(images) > 1 else {"shows": True, "clean": True, "why": ""}      # MOVED BY MEND 2: the look over all the pictures gets its own answer; without one no clip is bought any more
    bought, _, _, err = _made(tmp_path, monkeypatch, setting, write(), "SHJOINP", first=SH.slate_picture("1-thundercloud"), eye=eye); assert err is None, err
    assert asked == [] and 0 not in [b["i"] for b in bought]
    from tests import test_s1d_look as LT
    assert _sha([c for c in LT.CLIPS if c["i"] == 0][0]["start"]) == _sha(pic)


# ------------------------------------------------------------------ the live cell: 3 stands on his Sheet as a value, so the new default does nothing by itself
def _start(monkeypatch):
    """One Short started as the first one after his Resume and the trial Short are (shorts2.run), up to its topic: what the cells say by then."""
    from whatifs import launch as LA, publicdoor as DOOR
    seen = []; monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(LA, "lock_state", lambda: "off")
    monkeypatch.setattr(SH, "pick_topic", lambda *a, **k: seen.append((core.S("SHORT_HOOK_BY_S"), core.S("SHORT_HOOK_WORDS_AIM"))))
    r = SH.run(force=True, publish=False); assert r.get("skipped") == "no topic", r
    return seen


@pytest.mark.parametrize("paused", ["TRUE", "FALSE"])
def test_a_short_that_starts_before_the_daily_pass_already_has_the_new_limit(monkeypatch, setting, paused):
    for k, v in (("SHORT_HOOK_BY_S", "3"), ("SHORT_HOOK_WORDS_AIM", "8"), ("BEAT_FLIPS_DONE", ""), ("PAUSED", paused)): setting(k, v)
    assert _start(monkeypatch) == [("3.6", "10")] and core.S("BEAT_FLIPS_DONE")
    setting("SHORT_HOOK_BY_S", "3"); assert _start(monkeypatch) == [("3", "10")]                    # once: a 3 typed after the move is his


def test_a_limit_he_typed_is_left_and_a_move_that_fails_never_stops_the_short(monkeypatch, setting):
    for k, v in (("SHORT_HOOK_BY_S", "4"), ("SHORT_HOOK_WORDS_AIM", "9"), ("BEAT_FLIPS_DONE", "")): setting(k, v)
    assert _start(monkeypatch) == [("4", "9")] and core.S("BEAT_FLIPS_DONE").endswith("none")
    setting("BEAT_FLIPS_DONE", ""); monkeypatch.setattr(MG, "beat_upgrade", lambda st: 1 / 0); assert _start(monkeypatch) == [("4", "9")]


# ------------------------------------------------------------------ the month's money: the moving opening's share reads batch 1's own list of the kinds a judge can pass
def test_the_months_money_is_kept_for_long_videos_only_while_one_can_start(monkeypatch):
    from whatifs import governor as G, publicdoor as DOOR
    monkeypatch.setattr(DOOR, "LEGACY", False); now = dt.datetime(2027, 1, 1, 12, 0, tzinfo=dt.timezone.utc)      # January 2027: five Saturdays, four long videos at most
    assert DOOR.JUDGED_KINDS == ("short",) and G.long_kept(now, 4) == 0                                # the list as batch 1 ships it, nothing put in its place
    monkeypatch.setattr(DOOR, "JUDGED_KINDS", ("short", "long")); monkeypatch.setattr(G, "production_room_inr", lambda: 13000.0); assert G.long_kept(now, 4) == 4      # 4: the month's long videos still to come, as each caller counts them (left out, the real day of the test would count them)


# ------------------------------------------------------------------ job 54's stand-in picture (a faulty picture shows its passed neighbour, seen closer) meets the opening's count
def _standin(tmp_path, monkeypatch, setting, ep, pick, **plan):
    """Job 54's own fake Short, made to its end with ONE picture faulty at every look: pick(the bought shots) = that shot; plan = fields its plan carries beside its own."""
    from tests import test_job54_short_mends as J54
    from whatifs import shorts2 as SH
    real = SH.plan; k = {}
    def planned(*a, **kw):
        pl = real(*a, **kw); made = [s for s in pl["shots"] if s.get("src") == "picture" and float(s["start"]) < core.S("SHORT_OPEN_S", float)]
        return dict(pl, **{n: (v(made) if callable(v) else v) for n, v in plan.items()})
    monkeypatch.setattr(SH, "plan", planned)
    def bad(i, n, made): k.setdefault("i", pick(made)["i"]); return i == k["i"]
    ev, made, pl, m = J54._make(tmp_path, monkeypatch, setting, ep, bad); return ev, made, pl, m, k["i"]


def test_a_neighbour_that_stands_in_the_opening_is_counted_as_one_picture(tmp_path, monkeypatch, setting):
    from tests import test_job54_short_mends as J54
    from whatifs import beat as BEAT, shorts2 as SH
    ep = "SHB2ONE"; was = {}
    def early(made): s = J54._later(made); assert float(s["start"]) < 9, s; return s
    def opening(made): was["n"] = len(made); return {"clips": len(made), "pictures": len(made), "target": 5, "all": len(made)}
    ev, made, pl, m, i = _standin(tmp_path, monkeypatch, setting, ep, early, open=opening)
    assert isinstance(m, dict), m                                                                    # made: its neighbour stands in
    assert pl["shots"][i]["stands"] == i - 1, pl["shots"][i]                                         # the shot says whose picture it shows
    plan = dict(pl, shots=[{k: v for k, v in s.items() if k != "stands"} for s in pl["shots"]])      # the plan as it was before its pictures were made
    a, b = BEAT.numbers(plan, "S1"), BEAT.numbers(pl, "S1")
    assert b["different"] == a["different"] - 1 and b["begun"] == a["begun"] and b["moving"] == a["moving"], (a, b)      # the beat sheet's row 4: one picture fewer, not one shot fewer
    assert pl["open"]["pictures"] == was["n"] - 1 == SH._STEPS_SEEN[ep]["open"]["pictures"] and pl["open"]["clips"] == was["n"], (was, pl["open"])      # ... and the opening on the Short's row


def test_a_new_picture_of_its_own_ends_the_stand_in(tmp_path, monkeypatch, setting):
    """The look over all pictures (or a file mend) draws the shot's own picture after all: it is a different picture again."""
    from whatifs import shorts2 as SH, media as MD
    shots = [{"i": 0, "src": "picture", "start": 0.0, "end": 2.0}, {"i": 1, "src": "picture", "start": 2.0, "end": 4.0, "stands": 0}]; wd = str(tmp_path); own = {}
    for i in (0, 1): p = os.path.join(wd, f"f{i}.png"); open(p, "wb").write(b"x"); own[i] = {"img": p, "words": "w", "still": lambda *a, **k: None, "seed": f"E|{i}"}
    say = [({"ok": False, "noes": ["style"], "named": [(1, "style", "")]}, ""), ({"ok": True, "noes": [], "named": []}, "")]
    monkeypatch.setattr(SH, "_stills_look", lambda *a, **k: say.pop(0)); monkeypatch.setattr(SH, "_picture_eye", lambda *a, **k: {"ok": True}); monkeypatch.setattr(SH, "stills_answer", lambda v, why="": {"answer": "pass", "noes": []})
    n, new = SH._stills_mend({"beats": []}, shots, own, wd, "SHB2NEW", 9, 16, {"open": True})
    assert (n, new) == (1, {1}) and "stands" not in shots[1], shots[1]


def test_his_approved_first_picture_never_stands_in_and_is_never_written_anew(tmp_path, monkeypatch, setting):
    import cv2
    from tests.test_stage1b import _striped
    from whatifs import shorts2 as SH
    sw, sh = SH._still_size(); his = str(tmp_path / "his.png"); cv2.imwrite(his, _striped(sh, sw, SH.first_floor({"luma_min": 70}) + 3)); before = open(his, "rb").read()
    ev, made, pl, m, i = _standin(tmp_path, monkeypatch, setting, "SHB2HIS", lambda made: next(s for s in made if s["i"]), first_picture=his)
    assert isinstance(m, SH.PictureHeld) and i > 0, m                                                # the only picture before it is his: none stands in, the Short is held before a clip
    assert not [e for e in ev if e[0] in ("still", "eye") and e[1] == 0] and not [e for e in ev if e[0] == "clip"], ev      # never bought, never looked at alone, never drawn again
    assert open(os.path.join(str(tmp_path / "w"), "f0.png"), "rb").read() == before == open(his, "rb").read()

def test_a_form_d_picture_written_anew_is_bought_with_its_new_words(tmp_path, monkeypatch, setting):
    """Job 54's road (a) beside the look's own buyer: the seller is sent the NEW words (never the faulty ones again), with the look, the man's sentence and his sheet
    where the new picture shows him."""
    from whatifs import looks as LK, sellers as SL, models as M
    sent = []; shot = {"i": 3, "picture": "a hand with nine fingers holding a glass", "figure": False}; img = str(tmp_path / "f3.png"); new = "the man standing beside a tall glass of water"
    monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, start=None, refs=(), voice=None, seed=None: sent.append((kind, text, list(refs))) or path)
    monkeypatch.setattr(M, "ask", lambda *a, **k: {"picture": new}); monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, "")); monkeypatch.setattr(SH, "_picture_eye", lambda *a, **k: {"ok": True})
    still = LK.buyer(shot, "sheet.png"); eye = {"open": True, "pic_inr": 5.0, "look_inr": 0.2}
    got = SH._picture_road({"beats": []}, shot, img, LK.words(shot), shot["picture"], "The glass sings.", "SHB2ANEW", 720, 1280, eye, still)
    assert got == {"ok": True, "bought": 1, "road": "anew"} and len(sent) == 1, (got, sent)
    kind, text, refs = sent[0]
    assert text.endswith(new) and "nine fingers" not in text and text == LK.words(dict(shot, picture=new)), text
    assert (kind, refs) == (LK.FIGURE_KIND, ["sheet.png"]), (kind, refs)                              # the new picture shows him: his sheet goes with it
    assert shot["picture"] == new, shot                                                               # the shot says what it shows from now on: its clip and a later look are asked with these words


def test_the_shots_words_end_before_the_light_words_begin(setting):
    """A full stop between what the shot shows and the words added behind it - never a second one, never past the sellers' limit, and none where nothing is added."""
    from whatifs import looks as LK, samplekinds as SK
    light = SH.FIRST_LIGHT.strip(); w = lambda p, tail="": LK.words({"picture": p, "figure": False}, tail)
    assert w("a glass on a table", light).endswith("a glass on a table. " + light)
    for p in ("a glass on a table.", "a glass on a table!", 'a door that says "open."'): assert w(p, light).endswith(p + " " + light), w(p, light)
    assert w("a glass on a table,", light).endswith("a glass on a table. " + light)
    assert w("a glass on a table").endswith(" a glass on a table") and w("", light).endswith("No people anywhere. " + light)
    long = w("a row of grey storm shelters and bent road signs " * 30, light); assert len(long) <= SK.TEXT_MOST and long.endswith(". " + light) and ".." not in long, long[-200:]


def _clip_words(tmp_path, monkeypatch, setting, ep, bad, **kw):
    """Job 54's fake Short made to its end; every clip's own words by shot number."""
    from tests import test_job54_short_mends as J54
    from whatifs import media as MD
    told = {}; real = MD.animate
    monkeypatch.setattr(MD, "animate", lambda *a, **k: told.update({int(os.path.basename(str(a[1]))[1:-4]): a[2]}) or real(*a, **k))
    ev, made, pl, m = J54._make(tmp_path, monkeypatch, setting, ep, bad, **kw); assert isinstance(m, dict), m
    return told, pl


def test_a_clip_moves_what_its_picture_shows_not_the_picture_that_failed(tmp_path, monkeypatch, setting):
    """A clip starts on the picture that passed: written anew = the new words; the neighbour seen closer = the neighbour's words. The faulty picture's words never reach it."""
    from tests import test_job54_short_mends as J54
    was = {}; real = SH.plan
    def planned(*a, **k): pl = real(*a, **k); was.update({s["i"]: s.get("picture") for s in pl["shots"]}); return pl
    monkeypatch.setattr(SH, "plan", planned); looks = 1 + SH.PICTURE_FIX_TRIES + SH.PICTURE_LAST_TRIES
    told, pl = _clip_words(tmp_path, monkeypatch, setting, "SHB2CLA", lambda i, n, made: i == 0 and n <= looks)
    assert J54.ANEW in told[0] and was[0] not in told[0] and pl["shots"][0]["picture"] == J54.ANEW, (told[0], was[0])


def test_a_neighbours_picture_moves_by_the_neighbours_words(tmp_path, monkeypatch, setting):
    from tests import test_job54_short_mends as J54
    told = {}; from whatifs import media as MD
    real = MD.animate; monkeypatch.setattr(MD, "animate", lambda *a, **k: told.update({int(os.path.basename(str(a[1]))[1:-4]): a[2]}) or real(*a, **k))
    ev, made, pl, m, i = _standin(tmp_path, monkeypatch, setting, "SHB2CLN", lambda made: J54._later(made)); assert isinstance(m, dict), m
    own, nb = pl["shots"][i]["picture"], pl["shots"][i - 1]["picture"]; assert pl["shots"][i]["stands"] == i - 1 and own != nb, (own, nb)
    if pl["shots"][i]["type"] == "kling": assert nb in told[i] and own not in told[i], told[i]
    else: assert i not in told                                                                        # moved by code: no clip, no words
    assert SH._clip_shot(pl["shots"], pl["shots"][i]) is pl["shots"][i - 1] and SH._clip_shot(pl["shots"], pl["shots"][i - 1]) is pl["shots"][i - 1]      # whose words a clip of this shot is asked with


def test_a_make_that_broke_and_buys_the_shots_own_picture_after_all_asks_its_clip_with_its_own_words(tmp_path, monkeypatch, setting):
    """The batch's reader, C4: the first make breaks after a neighbour's picture stood in for this shot; the second one (_make_again: redo={}) buys the
    shot its own picture, and its clip was ordered with the neighbour's words all the same."""
    from tests import test_job54_short_mends as J54
    from whatifs import media as MD, models as M
    ep = "SHB2AGN"; ev, made, pl, m, i = _standin(tmp_path, monkeypatch, setting, ep, lambda made: J54._later(made)); assert isinstance(m, dict), m
    s, nb = pl["shots"][i], pl["shots"][i - 1]["picture"]; wd = os.path.dirname(m["path"]); sc = J54.film(); assert s["stands"] == i - 1 and s["picture"] != nb
    told = {}; real, look = MD.animate, M.ask_vision
    monkeypatch.setattr(MD, "animate", lambda *a, **k: told.update({int(os.path.basename(str(a[1]))[1:-4]): a[2]}) or real(*a, **k))
    monkeypatch.setattr(M, "ask_vision", lambda system, prompt, *a, **k: look(system, prompt, *a, **k) if "pictures made for ONE short vertical video" in prompt else J54.FINE)
    again = lambda: SH.make(sc, SH.voice(sc, ep, wd), pl, ep, wd, redo={})
    assert again()["pictures"] == 0 and s["stands"] == i - 1 and not told                            # every clip kept: it still shows its neighbour's picture
    os.remove(os.path.join(wd, f"c{i}.mp4")); assert again()["pictures"] == 1
    assert "stands" not in s and s["picture"] in told[i] and nb not in told[i], told                 # a picture of its own: its own words, and one picture more


def test_a_scene_the_plan_does_not_hold_is_still_found_on_the_file(monkeypatch):
    """The check of the finished file (contract short_scenes) lets a scene's SECOND picture pass (P1) - and never a picture of a scene the plan does not hold: that is one scene too many."""
    from whatifs import shortab as AB
    shots = [{"i": 0, "beat": 0, "scene": 0, "src": "picture", "start": 0.0}, {"i": 1, "beat": 0, "scene": 0, "src": "picture", "start": 2.0}]      # scene 1 in two pictures, as the moving opening cuts it
    shots += [{"i": k + 1, "beat": k, "scene": k, "src": "picture", "start": 4.0 * k} for k in range(1, 8)]
    pl = {"shots": shots, "scenes": [{"start": 4.0 * k} for k in range(8)], "loop_at": 32.0, "seconds": 34.0}
    monkeypatch.setattr(AB, "cuts_of", lambda *a, **k: [(float(s["start"]), 40.0) for s in shots[1:]])
    r = AB.scenes_report("x.mp4", pl, "A"); assert r["problems"] == [] and r["found"] == r["planned"] == 8, r                                                # as planned: nothing to say
    r = AB.scenes_report("x.mp4", dict(pl, scenes=pl["scenes"][:-1]), "A"); assert any("8 scenes found on the file, the plan holds 7" in x for x in r["problems"]), r      # one scene too many
    r = AB.scenes_report("x.mp4", dict(pl, scenes=pl["scenes"][:3] + pl["scenes"][4:]), "A"); assert any("an unplanned jump at 12 s inside scene 3" in x for x in r["problems"]), r      # ... in the middle too
