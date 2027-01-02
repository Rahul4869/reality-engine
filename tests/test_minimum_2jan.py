"""THE MINIMUM (2 January 2027): nothing goes on YouTube by program, nothing is drawn over the paintings, one grown-up look everywhere. What SHIPS is tested here: the older tests keep the three cells on (tests/conftest.py). Offline."""
import datetime as dt, json, os, re, subprocess
import cv2, numpy as np
import pytest
from whatifs import core, handback as HB, publish as PUB, shorts2 as SH
from tests.test_comicfilm import NOW, bought_drawings, road      # noqa: F401 - fixtures
from tests.test_longbyhand import before_the_law, channel, waiting, hand, row, cards      # noqa: F401 - fixtures

CELLS = ("PROGRAM_UPLOADS_ON", "EFFECTS_ON", "SHORT_EXTRAS_ON")
H = lambda h: dt.timedelta(hours=h)


@pytest.fixture(autouse=True)
def as_it_ships(setting):
    for k in CELLS: setting(k, "FALSE")


def test_the_three_cells_ship_off(): assert [core.DEFAULTS[k][0] for k in CELLS] == ["EARNED", "FALSE", "FALSE"]


# ------------------------------------------------------------------ A. nothing goes on YouTube by program
def test_every_short_and_every_long_film_is_a_persons(setting):
    setting("POST_BY_HAND_ON", "FALSE"); setting("POST_BY_HAND_H", "24"); setting("LONG_BY_HAND", "")
    setting("POST_BY_HAND_STATE", json.dumps({"mode": "program", "program_from": "2026-01-01T00:00:00+00:00", "trials": ["S1"]})); setting("LONG_BY_HAND_STATE", json.dumps({"mode": "trial", "film": "", "trials": ["L1"]}))
    assert HB.by_hand() and HB.by_hand({"id": "S1", "made": "2027-01-02T00:00:00+00:00"}, take=True) and HB.asked() and HB.hours() == 0
    assert HB.long_word() == "public" and not HB.long_trial("L1") and not HB.long_trial("L2") and HB.daily(NOW) == "" and HB.long_daily(NOW) == ""
    setting("LONG_BY_HAND", "private"); assert HB.long_word() == "private"      # his other word stays his
    assert "pipeline" not in SH.hand_words() and SH._too_late({"S1"}, NOW) is None


def test_the_lowest_door_sends_nothing(tmp_path, setting):
    f = tmp_path / "f.mp4"; f.write_bytes(b"x")
    for short in (True, False):
        with pytest.raises(PUB.ByHand): PUB.yt_upload(str(f), "A film", "words", [], short=short, privacy="private")
    setting("PROGRAM_UPLOADS_ON", "TRUE")
    try: PUB.yt_upload(str(f), "A film", "words", [], short=True)
    except PUB.ByHand: pytest.fail("the cell opens the door again")
    except Exception: pass


def test_the_upload_check_by_hand_tries_the_switch_both_ways(setting, monkeypatch):
    from whatifs import launch as LA
    monkeypatch.setattr(LA, "_ours", lambda P: False); monkeypatch.setattr(LA, "_test_clip", lambda td: "clip.mp4"); sent = []; monkeypatch.setattr(PUB, "yt_read", lambda v: {"privacy": "private", "ai": True, "hd": True})
    real = PUB.yt_upload; assert LA.upload_check(force=True).startswith("not sent: PROGRAM_UPLOADS_ON is FALSE")
    def up(*a, **k):
        if not HB.program(): return real(*a, **k)
        sent.append(k["privacy"]); return "vid"
    monkeypatch.setattr(PUB, "yt_upload", up); LA.upload_check(force=True); assert sent == []
    setting("PROGRAM_UPLOADS_ON", "TRUE"); LA.upload_check(force=True); assert sent == ["private"]


def test_a_long_film_waits_for_ever(road, waiting, channel):
    fid = waiting(); was = row(fid)["status"]; assert was == SH.HAND_WAITS and hand(fid)["state"] == "wait"
    from whatifs import comicfilm as CF
    for h in (97, 400, 2000): CF.by_hand_tick(NOW + H(h))
    assert hand(fid)["state"] == "wait" and row(fid)["status"] == was and not [r for r in core.store().rows("Owner_Actions") if "uploads it itself" in str(r.get("text")) + str(r.get("default"))]


# ------------------------------------------------------------------ B. nothing is drawn over the painting
HEADS = [{"who": "Ann", "at": [.35, .4], "r": .08, "mouth": None}, {"who": "Bo", "at": [.7, .42], "r": .07, "mouth": None}]
OVER = {"ring", "burst", "lines", "bolt", "glow", "flash", "gloss", "fall", "run"}


def _plans(**scene):
    from whatifs import recipes as R
    for name in R.RECIPES:
        for air in ("dust", "rain", "snow", "sparks"):
            for tall in (False, True):
                yield name, air, R.plan({"scene": "s001", "pic": "a.jpg", "secs": 5.0, "tall": tall, "pic2": "b.jpg", **scene}, {"id": "s001", "ok": True, "heads": HEADS, "hands": [[.5, .6]], "lights": [[.8, .2, .05]], "water": [], "hangs": [], "recipe": name, "second": "quiet_talk", "air": air, "land": ""})


def _fx(p): return {f["k"] for s in p["shots"] for f in s["fx"]}


def test_no_recipe_draws_over_the_painting():
    seen = 0
    for name, air, p in _plans(): seen += 1; assert not _fx(p) & (OVER | {"rain"}), (name, air, _fx(p)); assert all((s.get("to") or {}).get("how", "now") == "now" for s in p["shots"]), name
    assert seen > 40


def test_rain_falls_only_outside_and_nothing_else_does():
    for name, air, p in _plans(outside=True): assert ("rain" in _fx(p)) <= (air == "rain") and not _fx(p) & OVER, (name, air)
    assert any("rain" in _fx(p) for _n, _a, p in _plans(outside=True))


def test_a_great_moment_of_power_keeps_its_light_and_three_a_film_do():
    from whatifs import ownfilm as OF
    assert any(_fx(p) & {"ring", "burst", "bolt", "glow"} for _n, _a, p in _plans(power="great")) and not any("fall" in _fx(p) for _n, _a, p in _plans(power="great"))
    shots = [{"secs": s, "flow": {"power": "great" if k % 2 else "small"}} for k, s in enumerate((3, 4, 3, 9, 3, 5, 3, 4))]; assert OF.powers(shots) == {1, 3, 7} and OF.powers(shots[:4]) == {1, 3} and OF.powers([{}]) == set()


def test_the_scene_says_whether_it_stands_outside():
    from whatifs import ownfilm as OF
    def scene(place, power=""): return OF.scene_of({"lines": [], "painted": {"shots": [{"t0": 0, "secs": 4, "flow": {"place": place, "power": power}}]}}, {"clock": []}, 0, {"secs": 4.0})
    assert scene("a harbour at night, rain").get("outside") and "outside" not in scene("a small room, rain behind the window") and "outside" not in scene("") and "power" not in scene("a quay", "small") and scene("a quay", "great")["power"] == "great"


def test_no_body_breathes_by_a_warp_and_a_picture_may_stand_three_seconds():
    from whatifs import ownmove as OM
    assert OM.STAND_MOST_S == 3.0 and not hasattr(OM, "stirs") and not hasattr(OM, "livelier")
    p = {"scene": "a", "secs": 3.0, "tall": False, "heads": [{"who": "Ann", "at": [.5, .4], "r": .06}], "shots": [{"at": 0.0, "cam": [[0, .5, .5, 1.0, 0, "io"], [1, .5, .5, 1.1, 0, "io"]], "acts": [], "fx": []}]}
    assert OM.mended(p, 1672)["shots"][0]["acts"] == []


def test_people_may_stand_wait_and_look():
    from whatifs import flowplan as FP
    for kind in ("POWER", "LOVE", "DANGER", "UNCANNY", "WISH"): assert "Nobody only stands" not in FP.of_order(FP.ORDER, f"THIS FILM'S KIND: {kind}")


def test_a_short_carries_its_hook_and_its_captions_only(monkeypatch, setting, tmp_path):
    from whatifs import scenecut as SC
    for k in ("SMALL_WRITING_ON", "SCENE_QUESTION_ON"): setting(k, "TRUE")
    setting("SHORT_LOOP_S", "1.5"); assert SC.small_writing({}, "S1", "The Long Film", "", 30.0, "What now?") == [] and not SC.extras_on()
    seen = []; real = subprocess.run
    def run(cmd, *a, **k):
        if cmd[0] == "ffprobe": return subprocess.CompletedProcess(cmd, 0, stdout="24/1\n", stderr="")
        seen.append(" ".join(map(str, cmd))); return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
    monkeypatch.setattr(SC.subprocess, "run", run)
    from whatifs import shortread as RD
    monkeypatch.setattr(RD, "first_push", lambda *a: "")
    SC.join("a.mp4", "a.wav", None, str(tmp_path / "o.mp4"), 20.0, back=True); assert seen and not any("[first]" in c for c in seen)


# ------------------------------------------------------------------ C. one grown-up look everywhere
OLD_LOOK = ("solid black", "without nose", "without a nose", "no noses", "rim light", "saturated", "half-closed lids", "round bald", "glossy highlights", "colours at full strength", "big open faces", "comic painting", "anime film", "simple round-headed", "the round-headed", "smooth round head")


def _said():
    from whatifs import flowplan as FP, lookfirst as LF, loudcover as LC, newpainter as NP, paintalive as PA, paintbuy as PB, paintplan as PP, tellkind as TK
    return {"look": FP.LOOK, "love": FP.LOOK_LOVE, "order": FP.ORDER, "fixed": FP.FIXED, "cover": LC.OURS, "cover love": LC.OURS_LOVE, "template": LC.TEMPLATE, "style": PB.STYLE_SENTENCE, "ask": PB.PEOPLE_ASK, "fault": PB.FACE_FAULT, "paint": PP.PAINT_STYLE, "light": PP.DEFAULT_LIGHT,
            "eyes": LF.EYES, "judge": NP._JUDGE_PROMPT, "people": TK.PEOPLE, "move": PA.HEAD}


def test_nobody_orders_or_asks_for_the_old_look():
    for name, text in _said().items(): assert not [w for w in OLD_LOOK if w in text.casefold()], (name, [w for w in OLD_LOOK if w in text.casefold()])
    import inspect
    from whatifs import flowplan as FP, lookfirst as LF, paintbuy as PB
    for f in (PB._check_moment, FP.kept, FP.words, LF.sentences if hasattr(LF, "sentences") else LF.sign): assert not [w for w in OLD_LOOK[:4] + OLD_LOOK[11:13] if w in inspect.getsource(f).casefold()], f.__name__


def test_the_look_is_said_once_and_read_everywhere():
    from whatifs import flowplan as FP, loudcover as LC, tellkind as TK
    assert FP.LOOK is TK.LOOK and FP.LOOK_LOVE is TK.LOOK_LOVE and TK.EYES[1:] in FP.LOOK and TK.PERSON in FP.LOOK and TK.EYES in LC.OURS and all(x in FP.LOOK.casefold() for x in TK.DRAWN.split(", ")) and TK.DRAWN in LC.OURS and TK.LOOK_LOVE != TK.LOOK
    for w in ("seven heads tall", "jaw", "shoulders", "visible whites", "no skin texture", "muted", "one warm accent light"): assert w in TK.LOOK
    assert TK.LOOK.isascii() and len(TK.LOOK) < 1000


def test_nobody_is_called_round_headed():
    from whatifs import flowplan as FP
    got = FP.people_of([{"name": "Ada", "called": "the round-headed old woman in the grey shawl", "look": "white hair", "clothes": "a grey shawl"}, {"name": "Bo", "called": "a tall man in the red coat", "look": "thirty", "clothes": "a red coat"}])
    assert [x["called"] for x in got] == ["the old woman in the grey shawl", "the tall man in the red coat"]


def test_our_finders_see_the_grown_up_faces_of_the_style_picture():
    from whatifs import facewhole as FW, headseen as HS, paintbuy as PB
    im = cv2.imread(os.path.join(PB.STYLE_DIR, "flow.jpg")); got = HS.heads(im)
    assert len(got) >= 3 and all(f and r < .2 for _x, _y, r, f in got) and len(FW.grown(im)) >= 3 and len(FW.rounds(im)) >= 3
    assert FW.grown(np.full((360, 640, 3), 120, np.uint8)) == []


def test_a_small_natural_eye_is_never_filled_by_the_drawn_blink():
    from whatifs import wholedraw as WD
    def face(natural):
        im = np.full((400, 400, 3), (150, 185, 230), np.uint8)
        for x in (160, 240):
            if natural: cv2.ellipse(im, (x, 200), (24, 15), 0, 0, 360, (245, 245, 245), -1)
            cv2.ellipse(im, (x, 200), (8, 12), 0, 0, 360, (10, 10, 10), -1)
        return im
    assert len(WD.eyes(face(False), [(.5, .5, .3)])) == 2 and WD.eyes(face(True), [(.5, .5, .3)]) == []


# ------------------------------------------------------------------ the first page is looked at before the film is painted; its own Rs 60
def test_a_film_stops_after_its_first_page_until_it_was_looked_at(tmp_path, monkeypatch, setting):
    from whatifs import comicfilm as CF, paintfilm as PF
    from tests.test_flowplan_30dec import LINES, answer, film
    def ask(role, prompt, step="", **k): return answer(prompt)
    assert core.DEFAULTS["PAINT_HOLD_FIRST"][0] == "FALSE"
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask, lines=LINES * 3)
    setting("PAINT_HOLD_FIRST", p["id"])
    with pytest.raises(CF.Waits, match="first painted page waits"): PF.prepare(p, script, v, wd)
    wide = [s for s in script["painted"]["sheets"] if s["flow"] == "wide"]; n = len(bought); assert len(wide) > 2 and [bool(s.get("ready")) for s in wide] == [True] + [False] * (len(wide) - 1)
    with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)
    assert len(bought) == n      # asked again it buys nothing
    setting("PAINT_HOLD_FIRST", "ANOTHER"); PF.prepare(p, script, v, wd); assert all(s.get("ready") for s in script["painted"]["sheets"]) and len(bought) > n


def test_page_one_has_its_own_60_and_no_other_card_gets_any_of_it():
    from whatifs import samples as SMP
    from tests.test_motion_purse_1jan import FULL, RATE, ran
    left = lambda step, cid, *more: SMP.ceiling(step, ran(*FULL, *more), 1e6, RATE, cid)
    assert SMP.PAGE_ONE_MOST_INR == 60.0 == left("stills", "page-one-film-one") and left("stills", "page-one-b", ("page-one-film-one", "stills", 41.0)) == 19.0 and left("stills", "page-one-c", ("page-one-b", "stills", 60.0)) == 0.0
    assert SMP.ceiling("stills", ran(*FULL), 12.0, RATE, "page-one-x") == 12.0 and (SMP.STILLS_MOST_INR, SMP.BOTH_MOST_INR) == (70.0, 500.0)
    for cid in ("two-painters-2jan", "first-page-one-1", "page-two-1"): assert left("stills", cid) == 0.0, cid
    for step in ("r1s1", "r1s2", "r2", "voices"): assert left(step, "page-one-x") == 0.0, step
    card = lambda kind: {"card_id": "page-one-x", "step": "stills", "prev_runs": [], "items": [{"key": "a", "kind": kind, "text": "TEST WORDS"}]}
    assert not any("two painters" in x for k in SMP.PAGE_ONE_BUYS for x in SMP.check_card(card(k), {})) and any("two painters" in x for x in SMP.check_card(card("pic_google"), {}))


def test_the_looks_own_words_make_no_child_of_anybody(setting):
    """A sheet carries the look's words: with "child" in them every page counted as one with a child, and no page of any film ordered attractive grown-ups."""
    from whatifs import flowplan as FP, tellkind as TK
    from tests.test_k30_faces import orders_of
    for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON", "FIRST_GO_ON"): setting(k, "TRUE")
    assert not FP.CHILD.search(TK.LOOK) and not FP.CHILD.search(TK.LOOK_LOVE)
    for kind in ("POWER", "DANGER", "LOVE"): assert all(TK.PEOPLE in text for text in orders_of(kind)), kind
