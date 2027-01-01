"""The whole walk of 30 Dec 2026: gaps between the departments, each with the case that showed it. Offline, WI_FAKE=1, no words of any film."""
import datetime as dt, json, os

import pytest
from PIL import Image
from whatifs import builds as BLD, clickrules as CK, comiccheck as CC, comicfilm as CF, comicidea as CI, comicwrite as CW, core, hourfilm as HF, hours as HR, loudcover as LC, manage as MG, publish as PUB
from whatifs import scenecut as SC, seo as SEO, setfilm as SF, setplan as SPL, shown as SHOWN, silence as SIL, telling as TL, tellkind as TK, turns as TURN

NOW = core.now_utc().replace(microsecond=0)      # the film's own rest is measured by the real clock (comicfilm.current)
D, H = dt.timedelta(days=1), dt.timedelta(hours=1)
FID = "SC20260101090000"


def _rows(tab, **kw): return [r for r in core.store().rows(tab) if all(r.get(k) == v for k, v in kw.items())]
def _long(fid=FID, age=5 * D, **kw):
    core.store().append("Specials", [dict({"ts": core.iso(NOW - age), "id": fid, "kind": "setfilm", "format": "comic", "title": "Title One", "status": "POSTED", "yt_id": "vid" + fid}, **kw)])
def _short(sid, age, **kw):
    core.store().append("Specials", [dict({"ts": core.iso(NOW - age), "id": sid, "kind": "short", "format": "D", "title": "Title Two", "status": "POSTED", "yt_id": "vid" + sid}, **kw)])


@pytest.fixture
def crash(monkeypatch, tmp_path):
    p = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(p)); return p


# ------------------------------------------------------------------ gap 1: a fault of ours turns the job red the same visit, and is no try of the film
def _paper(**kw): SPL._row(CF.PAPER, FID, NOW, json=SPL._js(dict({"id": FID, "title": "Title One", "idea": "", "step": "pictures", "jobs": 4, "begun": core.iso(NOW), "plan": {}}, **kw)))
def _kept(): return CF._js(next(r for r in CF.ST.rows(CF.PAPER) if r["id"] == FID))

def _broken(*_a, **_k): return {}["gone"]

@pytest.fixture
def film(monkeypatch, setting, tmp_path):
    from whatifs import governor as G
    setting("COMIC_ON", "TRUE"); _paper(); monkeypatch.setattr(CF, "WORK", str(tmp_path)); monkeypatch.setattr(CF, "due", lambda *a: "film")
    monkeypatch.setattr(CF, "rest_inr", lambda *a: 0.0); monkeypatch.setattr(G, "film_holds", lambda *a: True); monkeypatch.setattr(G, "film_over", lambda: None)

def test_1_a_fault_of_our_code_leaves_the_record_at_once_and_costs_the_film_nothing(film, monkeypatch, crash):
    """K30 G7: one film at a time also while ours rests (no second film beside it), and the rest mark is "after" ("aside" is the money eyemend lays aside)."""
    monkeypatch.setattr(CF, "make", _broken)
    for k in range(3): assert not CF.run(NOW)["ok"]
    assert "KeyError" in crash.read_text(encoding="utf-8") and "test_walk" in crash.read_text(encoding="utf-8")
    p = _kept(); assert p["jobs"] == 4 and p["ours"] == 3 and core.parse_iso(p["after"]) == NOW + D
    assert CF.current()["id"] == FID, "it rests a day, and no second film is begun beside it"
    assert len(_rows("Owner_Actions", episode_id=FID)) == 1
    _paper(**dict(p, after=core.iso(NOW - H))); assert CF.current()["id"] == FID, "it is taken up again"

@pytest.mark.parametrize("x", [CF.Waits("the job's time is used: goes on from here"), ConnectionError("reset"), TimeoutError("slow"), OSError(28, "No space left on device")])
def test_1_a_wait_or_the_weather_is_no_fault(film, monkeypatch, crash, x):
    def make(*_a, **_k): raise x
    monkeypatch.setattr(CF, "make", make); CF.run(NOW); assert not crash.exists() and "ours" not in _kept()

def test_1_a_paid_call_our_code_broke_waits_for_other_code_and_is_never_paid_three_times_by_the_same(film, monkeypatch):
    p = {"id": FID, "title": "Title One", "asked_again": [f"check@{CF._of({'id': FID})}"], "out": "check", "broke": ["check", "aaa"]}; monkeypatch.setattr(CF, "_keep", lambda *a: None)
    monkeypatch.setenv("GITHUB_SHA", "aaa")
    with pytest.raises(CF.Waits): CF._once_more(p, "check")
    assert p["after"]; monkeypatch.setenv("GITHUB_SHA", "bbb"); assert CF._once_more(p, "check") is True and CF._once_more(p, "check") is False
    assert CF._once_more({"id": FID, "asked_again": [f"check@{CF._of({'id': FID})}"]}, "check") is False, "two killed jobs: as before"

def test_1_the_sets_the_joined_film_and_the_covers_say_it_too(monkeypatch, crash, setting):
    monkeypatch.setattr(HF, "due", _broken); HF.run(NOW); assert "KeyError" in crash.read_text(encoding="utf-8"); crash.unlink()
    monkeypatch.setattr(SF, "due", lambda *a: "send"); monkeypatch.setattr(SF, "unsent", _broken); monkeypatch.setattr(MG, "paused", lambda: False); monkeypatch.setattr(CF, "due", lambda *a: ""); SF.run(NOW)
    assert "KeyError" in crash.read_text(encoding="utf-8"); crash.unlink(); monkeypatch.setattr(CF, "_keep", lambda *a: None)
    try: _broken()
    except KeyError as x:
        with pytest.raises(CF.Waits): CF._covers_failed({"id": FID}, x)
    assert "KeyError" in crash.read_text(encoding="utf-8")


# ------------------------------------------------------------------ gap 2: the scene Shorts are switched on by the first public film of the painted look
def test_2_the_first_public_painted_film_switches_the_scenes_on_once(setting):
    setting("PAINTED_ON", "TRUE"); setting("SCENE_ON", "FALSE"); _long()
    SPL._row(CF.REC, FID, NOW, json='{"drawer":"stage"}'); assert TURN._scene(NOW) == "" and not core.S("SCENE_ON", bool), "a film of an older look switches nothing on"
    SPL._row(CF.REC, FID, NOW, json='{"drawer":"painted"}'); assert TURN._scene(NOW) == "scene" and core.S("SCENE_ON", bool)
    setting("SCENE_ON", "FALSE"); assert TURN._scene(NOW) == "" and not core.S("SCENE_ON", bool), "switched off by hand it stays off"

@pytest.fixture
def scene(monkeypatch, setting, tmp_path):
    setting("SCENE_ON", "TRUE"); _long(); monkeypatch.setattr(SC, "WORK", str(tmp_path)); monkeypatch.setattr(PUB, "yt_status", lambda *_: "public")
    script = {"lines": [], "rows": [], "drawer": "stage"}
    monkeypatch.setattr(SF, "_back", lambda *a: {"script": 1, "voice": 1}); monkeypatch.setattr(SC, "_load", lambda p: dict(script)); monkeypatch.setattr(SC, "films", lambda now=None: _rows("Specials", kind="setfilm")); return script

def test_2_a_film_of_an_older_look_is_never_cut_while_we_paint(scene, setting, monkeypatch):
    setting("PAINTED_ON", "TRUE"); monkeypatch.setattr(SC, "pick_scenes", lambda *a, **k: pytest.fail("it was cut")); SC.run(FID, NOW)
    assert "older look" in SC._state(FID)["no"] and SC.due(NOW) == ""


# ------------------------------------------------------------------ gap 3: a try is counted before the scene is chosen, and the Shorts have a clock of their own
def test_3_a_choice_that_breaks_holds_no_other_films_short_up(scene, monkeypatch):
    def breaks(*_a, **_k): raise ValueError("a check of ours says no")
    monkeypatch.setattr(core, "_code_fault", lambda e=None: ""); monkeypatch.setattr(SC, "pick_scenes", breaks)
    for k in range(SC.TRIES): assert SC.due(NOW) == FID and not SC.run(FID, NOW)["ok"]
    SC.run(FID, NOW); assert "broke while its scene was chosen" in SC._state(FID)["no"] and SC.due(NOW) == ""

def test_3_a_fault_of_ours_is_no_try_and_the_film_rests_a_day(scene, monkeypatch, crash):
    monkeypatch.setattr(SC, "pick_scenes", _broken); SC.run(FID, NOW); st = SC._state(FID)
    assert crash.exists() and not st.get("picks") and st["no"] == "" and SC.due(NOW + H) == "" and SC.due(NOW + D + H) == FID

def test_3_four_days_of_long_films_without_a_short_are_one_line(setting, monkeypatch):
    setting("SCENE_ON", "TRUE"); setting("SHORTS_TRACK_ON", "TRUE"); at = {"long": NOW, "short": NOW - D}
    monkeypatch.setattr(SIL, "last_public", lambda now=None, long=False, short=False: at["short"] if short else at["long"]); cards = lambda: _rows("Owner_Actions", dedupe_key=SIL.SHORT_KEY)
    assert [SIL.short_tick(NOW + k * D) for k in (0, 4)] == ["in time", "in time"] and SIL.short_tick(NOW + 4 * D + H) == "sent" and SIL.short_tick(NOW + 5 * D) == "told" and len(cards()) == 1
    at["short"] = NOW + 5 * D; assert SIL.short_tick(NOW + 5 * D + H) == "quiet" and [r for r in cards() if r["status"] == "OPEN"] == []

def test_3_the_newest_short_is_no_long_film():
    _long(age=2 * D); _short("SH1", 3 * D); assert SIL.last_public(NOW, short=True) == NOW - 3 * D and SIL.last_public(NOW, long=True) == NOW - 2 * D


# ------------------------------------------------------------------ gap 4: what YouTube refused of a film that is up is owed
def _refused(monkeypatch, tmp_path):
    said = {"thumb": None, "cap": False}; rec = json.dumps({"lines": [{"say": "one two", "who": ""}], "clock": {"words": [{"w": "one", "t0": 0.0, "t1": 0.4}, {"w": "two", "t0": 0.5, "t1": 0.9}], "lines": [{"first": 0, "last": 1, "who": ""}]}})
    monkeypatch.setattr(PUB, "yt_thumbnail", lambda *a: said["thumb"]); monkeypatch.setattr(PUB, "yt_captions", lambda *a: said["cap"]); monkeypatch.setattr(PUB, "drive_download", lambda f, p: p); monkeypatch.setattr(PUB, "by_person", lambda v: False)
    def back(p, wd, what):
        with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8") as f: f.write(rec)
        return {what: 1}
    monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(SF, "clean", lambda *a: 0); monkeypatch.setattr(CK, "on", lambda: False); monkeypatch.setattr(CF, "WORK", str(tmp_path / "w"))
    _long(cover="drive:c1", yt_id=""); CF._went(_rows("Specials", id=FID)[0], {"yt_id": "vid1", "status": "POSTED"}, str(tmp_path), True); return said

def test_4_thumbnail_and_captions_are_asked_again_until_youtube_takes_them(monkeypatch, tmp_path):
    said = _refused(monkeypatch, tmp_path); cards = lambda: _rows("Owner_Actions", dedupe_key=f"comic_meta|{FID}"); now = core.now_utc()
    assert not cards() and CF.owed_tick(now) == [] and "did not upload" in _rows("Specials", id=FID)[0]["checks"]
    said["cap"] = True; assert CF.owed_tick(now + 3 * H) == [(FID, "captions")]; said["thumb"] = True
    assert CF.owed_tick(now + 4 * H) == [] and CF.owed_tick(now + 10 * H) == [(FID, "thumbnail")] and CF.owed_tick(now + 9 * D) == [] and not cards() and "did not upload" not in _rows("Specials", id=FID)[0]["checks"]

def test_4_it_stops_and_only_then_one_card_comes(monkeypatch, tmp_path):
    _refused(monkeypatch, tmp_path); asked = []; monkeypatch.setattr(PUB, "yt_captions", lambda *a: asked.append(1) and False); now = core.now_utc()
    for h in range(0, 24 * 20, 6): CF.owed_tick(now + h * H)
    assert len(asked) == len(CF.OWED_AFTER_H) and len(_rows("Owner_Actions", dedupe_key=f"comic_meta|{FID}")) == 1

def test_4_a_list_that_refuses_a_film_to_the_last_try_is_told_once(monkeypatch):
    _long(); monkeypatch.setattr(PUB, "yt_playlist", lambda *a: False); monkeypatch.setattr(MG, "paused", lambda: False); monkeypatch.setattr(SHOWN, "long_films", lambda now=None: [(r, NOW) for r in _rows("Specials", id=FID)])
    for k in range(5): SEO.long_list(NOW + k * 2 * D)
    assert len(_rows("Owner_Actions", dedupe_key=f"long_list|{FID}")) == 1 and len(_rows("Feature_Ledger", stage=SEO.LONG_STAGE)) == SEO.LONG_TRIES


# ------------------------------------------------------------------ gap 5: a dead merge key stops nothing the job's own token may do
class _R:
    def __init__(self, code): self.status_code, self.text = code, ""
    def json(self): return {"state": "open", "head": {}}

@pytest.mark.parametrize("code, starts", [(401, True), (403, True), (404, False)])
def test_5_a_refused_merge_key_is_followed_by_the_jobs_own_token(monkeypatch, code, starts):
    import requests
    monkeypatch.setattr(BLD, "FAKE", False); monkeypatch.setenv("GH_MERGE_TOKEN", "one"); monkeypatch.setenv("GH_ACTIONS_TOKEN", "two"); monkeypatch.setenv("GH_REPO", "a/b"); used = []; stops = []
    def post(url, headers=None, **kw): used.append(headers["Authorization"].split()[1]); return _R(code if used[-1] == "one" else 204)
    monkeypatch.setattr(BLD, "_EXPIRED", [False]); monkeypatch.setattr(requests, "get", lambda *a, **k: _R(200))      # the key itself is still a key: only the start is refused (a neighbour's answer once said it had run out)
    monkeypatch.setattr(requests, "post", post); monkeypatch.setattr(BLD, "_refused", lambda *a: stops.append(a)); assert BLD.dispatch("special.yml", {"kind": "set"}) is starts
    assert used == (["one", "two"] if starts else ["one"]) and bool(stops) is not starts
    monkeypatch.setenv("GH_ACTIONS_TOKEN", "one"); used.clear(); assert not BLD.dispatch("special.yml", {"kind": "set"}) and used == ["one"], "no second token: asked once"


# ------------------------------------------------------------------ gap 8: length is settled before a voice is paid
def _tell(tmp_path, first, second):
    log = []
    def ask(role, prompt, system="", step="", **kw):
        log.append(step); return {"telling": " ".join(["He goes on."] * ((first if log.count("telling") == 1 else second) // 3))} if step == "telling" else {"stop": "", "why": "", "know": "", "clear": True, "stay": True}
    book = CW.Book("W8", str(tmp_path / "w8")); purse = CW.Purse("W8", spent=lambda ep: 0.0, keep=0, stop=1e9); return log, lambda: TL.tell({"title": "Title One", "wish": "one", "rule": "one"}, {}, purse, ask, book)

def test_8_a_telling_that_stays_too_short_is_held_before_any_voice(tmp_path, setting):
    setting("TELLING_ON", "TRUE"); log, tell = _tell(tmp_path, 900, 1000)
    with pytest.raises(CW.Held, match="before any voice"): tell()
    assert log == ["telling", "telling"], "told once more, longer, and held before its listener and its voice"

def test_8_a_telling_made_longer_goes_on(tmp_path, setting):
    setting("TELLING_ON", "TRUE"); log, tell = _tell(tmp_path, 900, TL.least_words() + 30); assert tell() and TL.least_words() < TL.shortest_words()

def test_8_a_voice_that_is_there_is_not_thrown_away_for_some_seconds():
    assert CF.length_of({})[0] == 440.0 and CC.length_of({})[0] == 438.0 and CF.length_of({"desk": "x"})[0] == CF.OWN_LEAST_S and CW.seconds()[0] == 480.0, "what is told is still ordered for 480"


# ------------------------------------------------------------------ gap 9: no film goes public before YouTube has its sharp version
def test_9_the_hour_is_at_least_three_hours_after_the_upload(monkeypatch):
    slots = [NOW + 0.25 * H, NOW + 2.9 * H, NOW + 3 * H, NOW + 24 * H]; monkeypatch.setattr(MG, "next_slots", lambda n=3, after=None, days=None: [t for t in slots if t > after])
    assert core.parse_iso(CF.publish_slot(NOW)) == NOW + 3 * H


# ------------------------------------------------------------------ gap 10: one viewer, in one sentence
@pytest.fixture
def painted(setting): [setting(k, "TRUE") for k in ("PAINTED_ON", "TELLING_ON", "TELL_KINDS_ON", "FIRST_GO_ON", "WORLDS_ON", "POWER_LAW_ON")]

def test_10_every_order_and_every_look_begins_with_the_one_viewer(painted, tmp_path, monkeypatch):
    kind = {"tell_kind": "LOVE"}; his = TK.one(kind).removeprefix("THE ONE VIEWER. "); assert "LEAVES" in his and TK.ANY in TK.one() and his in TK.note(kind)
    assert TK.ANY in CI._idea_system().split("\n")[0] and TK.ANY in CI._judge_system().split("\n")[0] and "for everyone" not in CI._idea_system()
    said = []; CI.retitle([({"title": "What If You One", "wish": "w"}, ["one"])], lambda role, prompt, system="", **k: said.append(system) or {"titles": []}); assert TK.ANY in said[0].split("\n")[0]
    for spine in ({}, {"power": True}, kind): assert TL._brief({"title": "T", "wish": "w"}, spine).count("LEAVES") == 1 and not any(x in TL._brief({"title": "T", "wish": "w"}, spine) for x in (CW.TEST_VIEWER, CW.PICK_VIEWER))
    q = CC.viewer_question("x", **TK.asker(kind)); assert his in q and "You are a stranger" not in q and TK.ANY in CC.viewer_question("x")
    from whatifs import models as M
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: said.append(prompt) or {"ideas": []}); LC.ideas({"id": "x"}, {"title": "T", "lines": [{"say": "a b", "seen": "c"}], "paper": kind}); assert said[-1].startswith(TK.one(kind)) and "a stranger flicks" not in said[-1]
    assert his in TK.at_head(SC.LOOK_SYS, kind, be=True) and CW.TEST_VIEWER not in TK.at_head(CW.STRANGER_POWER, None, True, True, CW.TEST_VIEWER)

def test_10_no_order_grows_by_more_than_an_eighth_and_the_other_roads_stay_as_they_were(painted, setting):
    from whatifs import direction as DIR
    assert len(DIR.head(CI._idea_system())) - len(TK.hook()) - len(TK.OWN_ASK) <= 1.18 * len(DIR.head(CI._IDEA_SYSTEM_NEW))      # a short order grows by the viewer's one sentence and its craft's one line, and by nothing else; 1 Jan 2027: 184 letters more, the study of our viewer (who he is when he scrolls, and that a brother or a father he can lose is his own wish)
    for s in (CI._JUDGE_SYSTEM_NEW, CK.TITLE_ASK, SC.HOOKWORDS_SYS): assert len(TK.at_head(s, be=s is CI._JUDGE_SYSTEM_NEW, craft="title")) - len(s) <= 440, s[:40]
    from whatifs import viewer as VW
    was = " as a viewer would who has seen the biggest hits of this kind"; new = TK.at_head(VW.SYSTEM, be=True, was=was); assert was in VW.SYSTEM and was not in new
    setting("PAINTED_ON", "FALSE"); assert TK.one() == "" and CI._judge_system() == CI._JUDGE_SYSTEM_NEW and CI._idea_system() == CI._IDEA_SYSTEM_NEW and CC.viewer_question("x").count("You are a stranger") == 1


# ------------------------------------------------------------------ each kind of story: its thumbnail, its light, its craft
IDEA = {"situation": "a moment", "hero": "calm, holding on", "others": "a crowd in awe", "place": "a harbour", "word": "", "from_line": 0}
def _film(kind): return {"title": "Title One", "lines": [{"say": "a b", "seen": "c"}], "paper": {"tell_kind": kind, "people": [{"name": "Ann", "looks": "a green coat"}]}}

def test_k_each_kind_orders_its_own_light_and_no_kind_is_the_wish(painted):
    """K30 4c: only the power film (and one without a kind) is built the power film's way; DANGER and WISH have their own layout now."""
    from whatifs import samplekinds as SK
    said = {k: LC.order(IDEA, _film(k)) for k in LC.KINDS}; assert set(LC.KINDS) | {"POWER"} == set(TK.blocks())
    for k, t in said.items(): assert "strong painted light" in t and "along every edge" in t and [x for x in LC.KINDS if LC.KINDS[x] + "," in t] == [k] and "{" not in t and len(t) <= SK.text_most(LC.WIDE_KIND) and t.isascii() and "no logo, no border" in t and t.startswith("The attached picture shows how OUR DRAWN PEOPLE look") and "NOBODY realistic" in t and "cinematic" not in t
    love = said["LOVE"]; assert "explod" not in love.lower() and TK.GROWN in love and "of the same size" in love and LC.TWO in love and all(LC.TWO in t for t in said.values()) and "never blushing" not in love and "A secret between two grown-ups" in love and "one impossible, intimate thing" in love and not any(x in love for x in ("butterflies", "every hand above")) and "RIGHT, enormous" not in love and "nobody dying" in love and "RIGHT, enormous" not in said["DANGER"] and "RIGHT, enormous" in LC.order(IDEA, _film("POWER"))
    assert LC.order(IDEA, _film("")) == LC.order(IDEA, _film("POWER")) and "never in bare skin" in LC.FEELING.lower() and "grown-ups only" in LC.FEELING
    two = _film("WISH"); two["paper"]["people"].append({"name": "Bo", "looks": "a red hat"}); assert "a red hat" not in LC.order(IDEA, two) and "Bo: a red hat" in LC.order(dict(IDEA, others="Bo, in awe"), two)

def test_k_the_ideas_are_asked_for_the_situation_and_kept_ones_of_before_still_paint(painted, monkeypatch):
    """K30 4c: the calm-hero rule c is the power film's alone, so the ideas are asked for a power film."""
    from whatifs import models as M
    asked = []; new = {"feeling": "f", "situation": "s one", "hero": "h", "others": "o", "place": "p", "said": "oh, fine.", "from_line": 0}; monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(prompt) or {"ideas": [new, dict(new, said=""), dict(new, hero="")]}); got = LC.ideas({"id": "x"}, _film("POWER"))
    assert len(got) == 2 and got[0]["word"] == "oh, fine." and got[0]["moment"] == "s one" and '"oh, fine."' in LC.order(got[0], _film("WISH")) and all(f'"{k}"' in asked[0] for k in ("situation", "hero", "others", "place", "said", "feeling", "from_line")) and "CALM" in asked[0] and "thing_giant" not in asked[0]
    old = {"moment": "m", "hero_does": "does", "hero_face": "calm", "thing_giant": "a ring", "other": "", "sky_and_colours": "a street", "word": "3,000", "from_line": 0}; t = LC.order(old, _film("WISH")); assert "THE SITUATION: m." in t and "does, calm" in t and "a ring" in t and "outline: 3,000, all of it in white-hot into blood red" in t

def test_k_a_mouth_may_say_three_words_of_twelve_letters(painted, monkeypatch):
    from whatifs import models as M
    for word, stands in (("who are you?", "who are you?"), ("one two six ten", ""), ("thirteenletters", "")):
        monkeypatch.setattr(M, "ask", lambda *a, **k: {"ideas": [dict(IDEA, word=word), dict(IDEA, word="")]}); assert LC.ideas({"id": "x"}, _film("LOVE"))[0]["word"] == stands

def test_k_the_dark_rich_picture_passes_every_measure():
    for f in ({"brightness": 99.0, "corner": 27.14, "contrast": 20.0, "saturation": 0.522}, {"brightness": 70.1, "corner": 7.22, "contrast": 17.9, "saturation": 0.594}, {"brightness": 58.7, "corner": 6.01, "contrast": 9.9, "saturation": 0.582}, {"brightness": 102.0, "corner": 28.17, "contrast": 19.5, "saturation": 0.495}):      # the painted ones that stood beside the strongest hits
        assert LC.REF_BRIGHTNESS_MIN <= f["brightness"] <= LC.REF_BRIGHTNESS_MAX and f["corner"] <= LC.CALM_GRADIENT_MAX and f["contrast"] >= LC.CONTRAST_LEAST and f["saturation"] >= LC.REF_MEAN_SATURATION
    assert LC._vivid({"facts": {"brightness": 90, "saturation": .6}}) > LC._vivid({"facts": {"brightness": 180, "saturation": .5}})

def _looked(monkeypatch, tmp_path, child, lovers=True, word="", bubble="", kind="", **more):
    from PIL import Image
    from whatifs import models as M
    f = str(tmp_path / "a.jpg"); Image.new("RGB", (320, 180)).save(f); seen = []; said = {"n": 1, "hero": "yes", "fingers": "yes", "words": "", "only_words": "yes", "mark": "no", "tells": "yes", "seen": "x", "scary": "no", "ugly": "no", "indecent": "no", "realistic": "no", **({"child": child} if child else {}), **more}
    monkeypatch.setattr(M, "ask_vision", lambda s, p, i, **k: seen.append(p) or {"covers": [said]}); c = {"n": 1, "path": f, "faults": [], "facts": {}, "idea": dict(IDEA, lovers=lovers, word=word, bubble=bubble)}; LC._vision([c], str(tmp_path), {"id": "x", **({"tell_kind": kind} if kind else {})}, "s.jpg"); return c, seen[0]

@pytest.mark.parametrize("child, stands", [("no", True), ("yes", False), ("", False)])
def test_k_a_lover_who_could_be_a_child_is_never_a_cover(painted, monkeypatch, tmp_path, child, stands):
    c, asked = _looked(monkeypatch, tmp_path, child); assert bool(not c["faults"]) is stands and bool(LC.pick([c], str(tmp_path), "x")) is stands and LC.CHILD_ASK in asked and "on the body of the other below the shoulder line" in asked and "under age" in asked
    c, asked = _looked(monkeypatch, tmp_path, "", lovers=False); assert not c["faults"] and LC.CHILD_ASK not in asked

def test_k_nobody_realistic_goes_out_and_a_childish_one_gets_one_new_try(painted, monkeypatch, tmp_path):
    for more, code, out in (({"realistic": "yes"}, "realistic", False), ({"realistic": None}, "realistic", False), ({"childish": "yes"}, "childish", True), ({"calm": "no"}, "calm", True), ({"reacts": "no"}, "reacts", True), ({"click": "no"}, "click", True)):
        c, asked = _looked(monkeypatch, tmp_path, "", lovers=False, **more); assert [x for x, _ in c["faults"]] == [code] and bool(LC.pick([c], str(tmp_path), "x")) is out and "would somebody of 25 think this is made for children" in asked and "drawn like a real human being" in asked
    monkeypatch.setattr(LC, "ideas", lambda *a: [dict(IDEA, from_line=0)]); monkeypatch.setattr(LC, "_ref", lambda *a: None); monkeypatch.setattr(LC, "_kept_rows", lambda p: {}); monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(LC, "_buy_one", lambda *a, **k: pytest.fail("bought without our own people beside it")); assert LC.make({"id": "x"}, _film("WISH"), str(tmp_path)) == []

def test_k_the_second_try_of_such_a_cover_shows_one_of_the_two_alone(painted, monkeypatch, tmp_path):
    orders = []; monkeypatch.setattr(LC, "ideas", lambda *a: [dict(IDEA, from_line=k, moment=f"m{k}") for k in range(3)]); monkeypatch.setattr(LC, "_ref", lambda *a: "own.jpg"); monkeypatch.setattr(LC, "_kept_rows", lambda p: {}); monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    def buy(p, script, wd, ref, n, idea, part, fname, fault="", skip_pays=False):
        orders.append(LC.order(idea, script, fault)); open(os.path.join(wd, fname), "wb").close(); return {"n": n, "idea": idea, "path": os.path.join(wd, fname), "part": part, "faults": [], "facts": {}}, False
    def eye(some, *_a):
        for c in some: c["idea"].get("alone") or c["faults"].append(("child", TK.CHILD_FAULT))
    monkeypatch.setattr(LC, "_buy_one", buy); monkeypatch.setattr(LC, "_vision", eye); got = LC.make({"id": "x"}, _film("LOVE"), str(tmp_path))
    assert ["ONE of the two, nobody else" in t for t in orders] == [False] * 3 + [True] * LC.RETRY_MOST and all("a crowd in awe" not in t for t in orders[3:]) and len([c for c in got if not c["faults"]]) == LC.RETRY_MOST

def _sheet(**kw): return {"id": "s1", "kind": "place", "moment": True, "flow": "wide", "of": "a room", "layout": "grid", "ground": "none", "beings": ["Ann", "Tim"], "people": [{"name": "Ann", "called": "the woman", "look": "a face", "clothes": "a coat"}, {"name": "Tim", "called": "the boy", "look": "small", "clothes": "a coat", "child": True}], "fields": [{"name": f"f{k}", "text": "t"} for k in range(4)], **kw}

def test_k_the_painter_and_his_eye_know_that_lovers_are_grown_ups(painted, monkeypatch, tmp_path):
    """K30 L: one look for all kinds but the two who love, who keep their lids (K35: a love sheet asks for their eyes alone); their words come from tellkind alone."""
    from whatifs import flowplan as FP, paintbuy as PB
    s = TK.on_sheets([_sheet()], {"tell_kind": "LOVE"})[0]; assert s["grown"] == ["Ann"] and TK.GROWN in FP.order(s) and FP.LOOK_LOVE in FP.order(s) and FP.LOOK not in FP.order(s) and "half-closed" not in FP.LOOK and "evening gold" in FP.order(s) and TK.GROWN in FP.order(dict(s, flow="cast"))
    plain = _sheet(); assert TK.on_sheets([plain], {}) == [_sheet()] and FP.LOOK in FP.order(plain); assert "grown" not in TK.on_sheets([_sheet()], {"tell_kind": "WISH"})[0]
    pics = [str(tmp_path / f"{k}.png") for k in range(4)]; monkeypatch.setattr(PB, "_images", lambda f: []); asked = []; ok = {"ok": True, "fault": "", "faces": [], "wrong": [False] * 4}
    def eye(**kw): monkeypatch.setattr(PB, "_ask", lambda look, system, prompt, images, ep: asked.append(prompt) or json.dumps({**ok, **kw})); t = dict(s, fields=[dict(f) for f in s["fields"]]); return PB._check_moment(pics, t, None, "x"), t.get("_wrong")
    assert eye(child=[False] * 4) == ((True, ""), None) and "grown-ups" in asked[0] and "Ann" in asked[0]
    assert eye(child=[False, True, False, False]) == ((True, TK.CHILD_FAULT), [1]) and eye(child=[True, True, True, False])[0] == (False, TK.CHILD_FAULT) and eye()[0] == (None, TK.NOT_LOOKED)
    s["flow"] = "cast"; assert eye(child=[False, True, False, False])[0] == (False, TK.CHILD_FAULT)

@pytest.mark.parametrize("young, bought", [(True, 2), (None, 1), (False, 1)])
def test_k_no_second_try_and_no_money_stop_lets_a_child_through(painted, monkeypatch, tmp_path, young, bought):
    from whatifs import paintbuy as PB, storyrun as STR
    s = _sheet(flow="cast", grown=["Ann"], text="t"); n = []; pic = tmp_path / "p.png"; pic.write_bytes(b"x")
    monkeypatch.setattr(PB, "buy_sheet", lambda *a, **k: n.append(1) or str(pic)); monkeypatch.setattr(PB, "cut", lambda *a, **k: {"faults": [], "fields": [{"name": f"f{k}", "file": str(pic), "ok": True} for k in range(4)]}); monkeypatch.setattr(PB, "_first", lambda *a: None); monkeypatch.setattr(PB, "_remember", lambda *a: None)
    monkeypatch.setattr(PB, "_check_moment", lambda *a: {True: (False, TK.CHILD_FAULT), None: (None, "no answer"), False: (True, "")}[young]); got = PB.sheet_ready("x", s, str(tmp_path), buy=lambda *a, **k: None)
    assert got["ready"] is (young is False) and len(n) == bought and (young is not None or "money stop" in got["fault"])

def test_k_the_figures_of_a_love_story_are_asked_too(painted, monkeypatch, tmp_path):
    from whatifs import paintbuy as PB, paintplan as PP
    s = TK.on_sheets([{"id": "a", "kind": "figure", "of": "Ann", "look": "a coat", "layout": "row", "ground": "green", "text": "t", "fields": [{"name": f"f{k}", "text": "t"} for k in range(4)]}], {"tell_kind": "LOVE"})[0]; assert TK.GROWN in PP.order(s); pic = tmp_path / "p.png"; pic.write_bytes(b"x")
    monkeypatch.setattr(PB, "buy_sheet", lambda *a, **k: str(pic)); monkeypatch.setattr(PB, "cut", lambda *a, **k: {"faults": [], "fields": [{"name": f"f{k}", "file": str(pic), "ok": True} for k in range(4)]}); monkeypatch.setattr(PB, "_first", lambda *a: str(pic)); monkeypatch.setattr(PB, "_remember", lambda *a: None); monkeypatch.setattr(PB, "_images", lambda f: []); monkeypatch.setattr(PB, "_clean", lambda *a: {})
    for young, stands in ((True, False), (None, False), (False, True)):
        monkeypatch.setattr(PB, "_ask", lambda *a: json.dumps({"fields": [{}] * 4, "same": True, "child": young})); assert PB.sheet_ready("x", dict(s), str(tmp_path), buy=lambda *a, **k: None)["ready"] is stands

def test_k_light_sound_acting_music_and_title_hear_the_kind(painted, monkeypatch):
    from whatifs import masters as MA, score as SCO
    asked = []; monkeypatch.setattr(MA, "_ask", lambda name, guide, q, *a: asked.append(q)); monkeypatch.setattr(MA, "_scenes_of", lambda *a: [{"scene": 1}]); monkeypatch.setattr(MA, "_sound_names", lambda: ["hit"]); love = {"tell_kind": "LOVE"}
    MA.light({}, [], None, None, **TK.craft(love, "LIGHT")); MA.sound([{"n": 1}], None, None, [], **TK.craft(love, "SOUND")); MA.light({}, []); assert "evening gold" in asked[0] and "a clock that stops" in asked[1] and "kind" not in asked[2]
    plan = lambda paper: {m for _a, _b, m, _l in SCO.plan({"lines": [{"say": "a", "tone": ""}], "rows": [], "paper": paper}, {"lines": [], "words": []}, 100.0)["parts"]}; assert "TENDER" in plan(love) and "MYSTERY" in plan({"tell_kind": "ESCAPE"})
    said = []; CI.retitle([({"title": "What If You One", "wish": "w", "tell_kind": "LOVE"}, ["one"])], lambda role, prompt, system="", **k: said.append(prompt) or {"titles": []}); assert TK.one(love) in said[0] and "ESCAPE" in CI._idea_system() and '"tell_kind"' in CI._idea_system()
    assert "TRUE TO THE REAL THING" in TK.note({"tell_kind": "DANGER"}) and TK.mark("ESCAPE").endswith("conspiratorial") and TK.mark("DETECTIVE").endswith("knowing")


# ------------------------------------------------------------------ the viewer has an age, and every order of the painted road works for him
AGE = "18 to 34"

def test_v_every_step_that_asks_by_a_name_has_its_viewer_and_its_craft(painted):
    import glob, re
    from whatifs import direction as DIR, paintplan as PP, scenecut
    here = os.path.dirname(os.path.dirname(os.path.abspath(CW.__file__))); src = {os.path.basename(f): open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(here, "whatifs", "*.py"))}
    said = set(CW.ROLE) | set(CW.STEP_INR) | set(CW.MORE_INR) | {PP.SHEETS_STEP, PP.SHOTS_STEP, scenecut.HOOK_STEP}
    for f, t in src.items():
        if f in ("comicfilm.py", "setfilm.py"): t = t.replace('_step(', "")
        said |= set(re.findall(r'ask_read\([^,\n]*, [^,\n]*, "([a-z_0-9]+)"', t)) | (set(re.findall(r'step="([a-z_0-9]+)"', t)) if f in ("comicidea.py", "hourfilm.py", "topickinds.py", "stagewrite.py") else set())
    assert said <= set(TK.STEPS), sorted(said - set(TK.STEPS)) and "a new step without its viewer: give it a line in tellkind.STEPS"
    assert all(c in TK.LINES for v in TK.STEPS.values() for c in v)
    got = {}
    def ask(role, prompt, system="", step="", **k): got[step] = system; return {}
    for step in TK.STEPS:
        for film in (None, {"tell_kind": "LOVE"}):
            for P in (lambda x: x, PP._PaintPurse) if step.startswith("paint_") else (lambda x: x,):
                p = CW.Purse("E", spent=lambda e: 0, keep=0, stop=1e9); p.film = film
                if step not in {**CW.STEP_INR, **CW.MORE_INR, "laws": 1} and P is not PP._PaintPurse and not step.startswith("paint_"): got[step] = TK.for_step("SYS", step, film)
                elif step.startswith("paint_") and P is not PP._PaintPurse: continue
                else: P(p).call(ask, step, "SYS", "PROMPT", role="story_reader")
                s = got[step]; assert AGE in s and s.count("LEAVES") == 1 and s.rstrip().endswith("SYS") and all(TK.LINES[c] in s for c in TK.STEPS[step]) and (film is None or "a breath away from her" in s), (step, s[:300])
                assert TK.for_step(s, step, film) == s      # said once, however many doors it goes through
    assert AGE in TK.for_step(DIR.head("SYS"), "words") and TK.for_step(DIR.head("SYS"), "words").startswith(DIR.text())

def test_v_every_other_order_and_every_eye_has_him_too(painted, monkeypatch, tmp_path):
    from whatifs import besidehit as BH, flowplan as FP, models as M, paintalive as PA, paintplan as PP, viewer as VW
    seen = []; monkeypatch.setattr(M, "ask_vision", lambda s, p, *a, **k: seen.append(f"{s} {p}") or {}); monkeypatch.setattr(M, "ask_video", lambda s, p, *a, **k: seen.append(f"{s} {p}") or {})
    pic = tmp_path / "a.jpg"; Image.new("RGB", (32, 18)).save(pic)
    figure = {"id": "a", "kind": "figure", "of": "Ann", "look": "a coat", "layout": "row", "ground": "green", "fields": [{"name": f"f{k}", "text": "t"} for k in range(4)]}
    orders = {"the thumbnail": LC.order(IDEA, _film("WISH")), "the painter's scenes": FP.order(_sheet()), "the people": FP.order(_sheet(flow="cast")), "the upright Short": FP.order(_sheet(flow="tall")), "a figure": PP.order(figure), "a clip": PA.words(["He turns."]), "a great clip": PA.great_words("He turns.")}
    CC._see(str(pic), "Q"); CC._watch(str(pic), "Q", 5); CC._watch(str(pic), CC.viewer_question(), 5); PA.look([("k", [Image and __import__("numpy").zeros((9, 16, 3), "uint8")] * PA.PICS)], "x"); PA.moves([("k", str(pic), "a b")], "x")
    VW.ask_sheets([__import__("numpy").zeros((9, 16, 3), "uint8")], [0], ["a"], "x", ask=lambda s, p, *a: seen.append(f"{s} {p}") or {}); assert len(seen) == 6
    for who, text in {**orders, **{f"eye {k}": x for k, x in enumerate(seen)}}.items(): assert AGE in text, (who, text[:200])
    for k in (0, 1, 2, 3, 5): assert "made for children" in seen[k].lower(), seen[k][:300]
    assert "TK.eyes(SYSTEM" in open(BH.__file__, encoding="utf-8").read()

def test_v_no_call_to_a_model_stands_on_the_painted_road_unread():
    """The doors of the painted road, counted: a new one turns this red until it has its viewer (tellkind) and its number here. paintplan 1 = the order at half price (_order): its words went through TK.for_step in _call, as the direct ask's. hourfilm 1 = the joins of a joined film heard once (1 Jan 2027, JOIN_ASK): a cut, a jump in loudness, a lost place; nothing in it is a matter of taste."""
    import re
    root = os.path.dirname(os.path.abspath(CW.__file__)); known = {"comicidea": 0, "telling": 0, "comicwrite": 3, "flowplan": 1, "paintplan": 1, "paintfilm": 0, "paintbuy": 4, "paintalive": 2, "masters": 0, "scenecut": 2, "loudcover": 4, "viewer": 2, "comiccheck": 2, "eyemend": 0, "besidehit": 1, "comicfilm": 3, "hourfilm": 1, "names": 1, "seo": 0, "breath": 0, "score": 0, "earlylook": 2}
    for f, n in known.items(): assert len(re.findall(r"\bM\.(?:ask|ask_batch|ask_vision|ask_video|_gemini)\(|\bSL\.(?:buy|picture_later)\(", open(os.path.join(root, f + ".py"), encoding="utf-8").read())) == n, f

def test_v_what_looks_or_sounds_made_for_children_is_made_again(painted, monkeypatch, tmp_path):
    from whatifs import eyemend as EM, paintbuy as PB, viewer as VW
    assert [m["kind"] for m in CC.read_moments([{"second": 3, "wrong": "looks made for children"}, {"second": 5, "wrong": "sounds made for children"}], 60)] == ["picture", "sound"] and "made for children" in VW.MEND_WHYS and "made for children" in VW.INS and "made for children" in VW.QUESTION
    assert "Every such place is one of these moments" in CC.viewer_question() and EM._mends({"eye_sound": [{"wrong": "sounds made for children"}]}, "sounds made for children")
    pics = [str(tmp_path / f"{k}.png") for k in range(4)]; monkeypatch.setattr(PB, "_images", lambda f: [])
    def eye(kids, **s): monkeypatch.setattr(PB, "_ask", lambda *a: json.dumps({"ok": True, "fault": "", "faces": [], "wrong": [False] * 4, "kids": kids})); t = _sheet(**s); return PB._check_moment(pics, t, None, "x"), t.get("_wrong")
    assert eye([False] * 4) == ((True, ""), None) and eye([False, True, False, False]) == ((True, TK.KIDS_FAULT), [1]) and eye([True] * 4)[0] == (False, TK.KIDS_FAULT) and eye([True, False, False, False], flow="cast")[0][0] is False
    n = []; pic = tmp_path / "p.png"; pic.write_bytes(b"x"); fig = {"id": "a", "kind": "figure", "of": "Ann", "look": "a coat", "layout": "row", "ground": "green", "text": "t", "fields": [{"name": f"f{k}", "text": "t"} for k in range(4)]}
    monkeypatch.setattr(PB, "buy_sheet", lambda *a, **k: n.append(a) or str(pic)); monkeypatch.setattr(PB, "cut", lambda *a, **k: {"faults": [], "fields": [{"name": f"f{k}", "file": str(pic), "ok": True} for k in range(4)]}); monkeypatch.setattr(PB, "_first", lambda *a: None); monkeypatch.setattr(PB, "_remember", lambda *a: None); monkeypatch.setattr(PB, "_clean", lambda *a: {})
    monkeypatch.setattr(PB, "_ask", lambda *a: json.dumps({"fields": [{}] * 4, "same": True, "kids": len(n) == 1})); assert PB.sheet_ready("x", fig, str(tmp_path), buy=lambda *a, **k: None)["ready"] and len(n) == 2

def test_v_a_place_told_for_children_is_told_anew_and_no_toy_is_heard(painted):
    from whatifs import paintplan as PP
    assert TL._read_reader({"stop": "", "why": "", "know": "", "clear": True, "stay": True, "kids": " a b "})["kids"] == "a b" and "kids" not in TL._read_reader({"stop": "", "why": "", "know": ""})
    assert not set(TK.TOYS) & set(PP.hit_names()) and "thud" in PP.hit_names() and "candy" not in TK._text() and "a child understands" not in TK._text()
    for k in TK.blocks(): assert AGE in TK.one({"tell_kind": k}), k

def test_v_he_is_in_it_at_all_four_places(painted, monkeypatch, setting):
    from whatifs import direction as DIR, flowplan as FP, models as M
    he = TK.HE_IS_IN_IT; assert he["he_idea"] in CI._idea_system() and he["he_judge"] in CI._judge_system() and "he_story" in TK.STEPS["telling"] and "he_story" in TK.STEPS["spine"] and "he_picture" in TK.STEPS["paint_shots"] and he["he_viewer"] in CC.viewer_question("x") and '"others_from"' in CC.viewer_question("x")
    asked = []; monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(prompt) or {"ideas": []}); LC.ideas({"id": "x"}, _film("LOVE")); assert "HE is IN the picture, calm, wanted or hunted" in asked[0]
    ideas = [{"title": f"What If You {k}", "wish": "w"} for k in range(3)]; yes = {q: "yes" for q in CI._ASKED_NEW}; setting("WORLDS_ON", "TRUE")
    def judge(*own): return [i["title"][-1] for i in CI.judge([dict(i) for i in ideas], lambda *a, **k: json.dumps({"ideas": [dict(yes, n=n, best=5, **({} if o is None else {"own": o})) for n, o in enumerate(own, 1)]}))]
    assert judge("no: a family matter", "I want her to stay", "") == ["1", "2", "0"] and judge("I want her to stay", "no: a copy of a film that exists") == ["0", "2"] and judge("no", "No one will ever laugh at me") == ["1", "0", "2"] and judge(None, None, None) == ["0", "1", "2"]      # advice; only another's film falls
    assert "I want her to stay" in TL._brief({"title": "T", "wish": "w", "own": "I want her to stay"}, {})
    said = CC.read_viewer({"viral": "yes", "me": "yes", "me_from": 3, "others_from": 40}, 60); assert __import__('whatifs.direction', fromlist=['x']).not_his(said) == "from second 40 it was somebody else's story" and __import__('whatifs.direction', fromlist=['x']).not_his(CC.read_viewer({"me": "no"}, 60)).startswith("he never") and __import__('whatifs.direction', fromlist=['x']).not_his(CC.read_viewer({"viral": "yes"}, 60)) == "" and __import__('whatifs.direction', fromlist=['x']).not_his(CC.read_viewer({"me": "yes", "others_from": None}, 60)) == ""
    setting("PAINTED_ON", "FALSE"); assert '"own"' not in CI._judge_system() and "HIMSELF" not in CI._idea_system() and '"me"' not in CC.viewer_question("x") and judge("no", "no", "no") == ["0", "1", "2"]

def test_v_the_wish_in_his_own_words_and_the_kind_go_with_the_idea_to_its_writer(painted):
    CI.file_ideas([{"title": "What If You One", "wish": "w", "engine": "e", "own": "I want this myself", "tell_kind": "LOVE"}], NOW); plan = CF._paper(CI.newest(CI.IDEA), NOW)["plan"]
    assert plan["own"] == "I want this myself" and TK.of(plan) == "LOVE"

def test_h_what_holds_him_goes_kind_by_kind_to_the_five_who_need_it(painted, monkeypatch, tmp_path, setting):
    import re
    from whatifs import models as M
    blocks = re.split(r"^## +([A-Z]+)\s*$", open(TK.HOOKS, encoding="utf-8").read(), flags=re.M); have = dict(zip(blocks[1::2], blocks[2::2])); assert set(TK.blocks()) | {"OTHER"} == set(have) and "".join(blocks).isascii() and set(LC.KINDS) | {"POWER"} == set(TK.blocks()) == set(TK.MOOD) == set(TK.MARKS) | {"POWER"} and set(LC.COLOUR_OF) == set(LC.KINDS)
    for k, t in have.items(): assert k == "OTHER" or all(f"{w}:" in t for w in ("SECRET", "TWO FEELINGS", "CONTRAST", "ONE PICTURE", "PEAK", "THE TURN", "HOLD")), k
    secret = {k: t.strip()[:60] for k, t in have.items()}; only = lambda text, *ks: [k for k in have if secret[k] in text] == list(ks)
    assert only(TK.hook({"tell_kind": "TIME"}), "TIME") and "HOLD:" in TK.hook({"tell_kind": "TIME"}) and only(TK.hook({"tell_kind": "MIND"}), "MIND") and only(TK.hook({"tell_kind": "banana"}), "OTHER") and only(TK.hook(), "OTHER") and only(CI._idea_system(), "OTHER")
    asked = []; CI.judge([{"title": "What If You A", "wish": "w", "tell_kind": "RISE"}, {"title": "What If You B", "wish": "w", "tell_kind": "LOVE"}], lambda role, prompt, **k: asked.append(prompt) or "{}"); assert only(asked[0], "LOVE", "RISE")
    monkeypatch.setattr(TL, "_ask", lambda purse, ask, step, system, *a: asked.append(system) or ""); TL.tell({"title": "T", "wish": "w", "tell_kind": "LOVE"}, {}, CW.Purse("E", spent=lambda e: 0, keep=0, stop=1e9), None, CW.Book("H1", str(tmp_path / "h1"))); assert only(asked[-1], "LOVE")
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(prompt) or {"ideas": []}); LC.ideas({"id": "x"}, _film("UNCANNY")); assert only(asked[-1], "UNCANNY") and "WE see what is there" in asked[-1]
    assert only(CC.viewer_question("x", **TK.asker({"tell_kind": "THRONE"})), "THRONE") and only(CC.viewer_question("x"), "OTHER") and CC.viewer_question("x").count("THE VIEWER YOU ARE") == 1
    setting("PAINTED_ON", "FALSE"); assert TK.hook() == "" and "WHAT HOLDS HIM" not in CC.viewer_question("x") + CI._idea_system()

def test_h_one_weak_answer_throws_no_idea_away_and_reaches_the_storyteller(painted, setting):
    setting("WORLDS_ON", "TRUE"); yes = {q: "yes" for q in CI._ASKED_NEW}; five = {q: "yes: strong" for q in TK.HOLDS}
    def judge(*holds, **more): return CI.judge([{"title": f"What If You {k}", "wish": "w"} for k in range(len(holds))], lambda *a, **k: json.dumps({"ideas": [dict(yes, n=n, best=9 - n, own="I want this myself", **more, **({} if h is None else {"holds": h})) for n, h in enumerate(holds, 1)]}))
    names = lambda got: [i["title"][-1] for i in got]; got = judge(dict(five, contrast="no: seen before", peak="No, too early"), five, dict(five, secret="no")); assert '"holds"' in CI._judge_system()
    assert names(got) == ["1", "2", "0"] and "deepen" not in got[0] and got[2]["deepen"] == [["contrast", "seen before"], ["peak", "too early"]]      # fewest weak ones first, before the judge's own best
    said = "STILL WEAK IN THIS IDEA, MAKE IT STRONG FIRST: contrast (seen before); peak (too early)."; assert said in TL._brief(got[2], {}) and "STILL WEAK" not in TL._brief(got[0], {})
    CI.file_ideas([dict(got[2], engine="e")], NOW); plan = CF._paper(CI.newest(CI.IDEA), NOW)["plan"]; assert said in TL._brief(plan, {})      # through the row and the paper, word for word
    assert names(judge(*[{q: f"no: weak {q}" for q in TK.HOLDS}] * 2)) == ["0", "1"] and len(judge({q: "no" for q in TK.HOLDS})[0]["deepen"]) == 3      # all weak: the best still goes
    assert names(judge(None, {"secret": "yes"}, "x")) == ["0", "1", "2"]      # a field left out is no weakness
    setting("PAINTED_ON", "FALSE"); assert '"holds"' not in CI._judge_system() and names(judge(dict(five, peak="no"), five)) == ["0", "1"] and TK.deepen({"deepen": [["peak", "x"]]}) == ""

def test_h_no_reply_of_the_ideas_judge_throws_an_idea_away_by_its_form(painted, setting):
    from whatifs import models as M
    setting("WORLDS_ON", "TRUE"); yes = {q: "yes" for q in CI._ASKED_NEW}; ideas = lambda: [{"title": f"What If You {k}", "wish": "w"} for k in range(3)]; asked = []
    def judge(*replies):
        asked.clear(); left = list(replies)
        def ask(*a, **k):
            asked.append(1); x = left.pop(0)
            if isinstance(x, Exception): raise x
            return x if isinstance(x, str) else json.dumps(x)
        return [i["title"][-1] for i in CI.judge(ideas(), ask)]
    row = lambda n, **k: dict(yes, n=n, best=5, **k)
    lost = {k: v for k, v in row(1).items() if k != "stakes"}; assert judge({"ideas": [lost, row(2, sense="Yes, it does"), row(3, wants="no")]}) == ["0", "1", "2"] and len(asked) == 1      # a field left out, a longer word; K46b: one plain no puts it behind
    assert judge({"ideas": [row(1), row(2), row(3, wants="no", sense="no")]}) == ["0", "1"]      # two and it is not filed
    assert judge({"ideas": [row(2)]}) == ["1", "0", "2"] and judge([row(1), row(2), row(3)]) == ["0", "1", "2"]      # ideas he left out stand behind; a bare list is read
    assert judge("no json", {"ideas": [row(3), row(1), row(2)]}) == ["0", "1", "2"] and len(asked) == 2
    for x in ("no json", M.Truncated("cut"), CI.Held("no room")): assert judge("no json", x) == ["0", "1", "2"] and len(asked) == 2      # asked once more, then the maker's word
    with pytest.raises(CI.Held): judge(CI.Held("no room"))      # money stops as before
    setting("PAINTED_ON", "FALSE"); assert judge("no json") == [] and len(asked) == 1

def _told(tmp_path, name, *reads, new="He runs and she laughs at him now."):
    n = TL.shortest_words() + 20; story = " ".join(f"He walks on and she sees him at {k}." for k in range(n // 9 + 1)); reads, log = list(reads), []
    def ask(role, prompt, system="", max_tokens=0, episode=None, step="", **k):
        log.append((step, system, prompt)); parts = TL._stretches(story)
        if step == "telling": return json.dumps({"telling": story, "kind": "WISH"})
        if step == "telling_reader": empty = reads.pop(0); return json.dumps({"stop": "", "why": "", "know": "", "clear": True, "stay": True, "stretches": [{"n": k, "got": "a deed", "want": "more", "new": k not in empty} for k in range(1, len(parts) + 1)]})
        return json.dumps({"old": "", "new": "", "stretches": [{"n": k, "new": " ".join([new] * 12)} for k in (2, 5)]})
    return (lambda: TL.tell({"title": "T", "wish": "w"}, {}, CW.Purse(name, spent=lambda e: 0, keep=0, stop=1e9), ask, CW.Book(name, str(tmp_path / name)))), log, story

def test_h_a_stretch_with_nothing_new_is_told_anew_and_the_better_telling_is_kept(painted, tmp_path, monkeypatch):
    go, log, story = _told(tmp_path, "S1", (2,), ()); got = go(); parts = TL._stretches(story); assert " ".join(parts) == story and len(parts) >= 12 and [s for s, *_ in log] == ["telling", "telling_reader", "telling_mend", "telling_reader"]      # no step more than there was
    assert "[2] " + parts[1] in log[1][2] and "half a minute" in log[1][1] and f"STRETCH 2 gave the listener nothing new (he got: a deed): {parts[1]}" in log[2][2] and '"stretches"' in log[2][1]
    assert parts[1] not in got and "He runs and she laughs" in got and parts[4] in got and got.startswith(parts[0]) and got.endswith(parts[-1]) and "[" not in got      # only the stretch that was empty
    go, log, _ = _told(tmp_path, "S2", ()); go(); assert [s for s, *_ in log] == ["telling", "telling_reader"]
    for name, second, new, n in (("S3", (2, 5), True, 6), ("S4", (9,), True, 5), ("S6", (2, 5, 9), False, 4)):      # the better of the two tellings is kept, the new one when they are as good; no story is laid aside for it; what the second listener names in the one that is kept is mended once more, and a mend that changed a word is heard once more (telling_read3, 1 Jan 2027)
        go, log, story = _told(tmp_path, name, (2, 5), second, ()); got = go(); assert len(log) == n and ("He runs and she laughs" in got) == new and (got == story) != new, name
    go, log, story = _told(tmp_path, "S5", (2,), (), new="No."); monkeypatch.setattr(TL, "least_words", lambda: len(story.split()) - 9); assert go() == story      # a mend that makes the story too short for a film changes nothing

def test_h_the_finished_films_viewer_names_its_empty_stretches(painted):
    from whatifs import direction as DIR
    said = CC.read_viewer({"me": "yes", "empty": [{"second": 90, "why": "same as before"}, {"second": 999}, "x"]}, 120); assert said["empty"] == [{"second": 90, "why": "same as before"}] and DIR.not_his(said) == "nothing new at second 90: same as before" and "every stretch of half a minute" in CC.viewer_question("x") and '"empty"' in CC.viewer_question("x")

def test_h_no_living_politician_and_no_blood_in_their_kinds(painted, monkeypatch, tmp_path):
    for k, said in TK.HARD.items(): assert said in LC.order(IDEA, _film(k)) and said in TK.on_sheets([_sheet()], {"tell_kind": k})[0]["film_light"]
    for says, out in (({"politics": "no"}, True), ({"politics": "yes"}, False), ({}, False)):
        c, asked = _looked(monkeypatch, tmp_path, "", lovers=False, kind="THRONE", **says); assert LC.POLITICS_ASK in asked and bool(LC.pick([c], str(tmp_path), "x")) is out

def test_v_where_the_viewer_was_no_longer_in_it_is_told_to_the_next_writer(painted, monkeypatch, tmp_path):
    from whatifs import direction as DIR
    f = tmp_path / "a.mp4"; f.write_bytes(b"x"); notes = []; monkeypatch.setattr(DIR, "note_next", lambda fid, t: notes.append(t)); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None); monkeypatch.setattr(CF, "_fits", lambda *a: True); monkeypatch.setattr(CF, "_pays", lambda *a: None)
    monkeypatch.setattr(CC, "stranger", lambda *a, **k: {"about": "a", "leave": [], "lost": [], "viral": True, "thing": "", "me": True, "me_from": 0, "others_from": 9}); p = {"id": "x"}
    for _ in range(2): assert CF._one_viewer(p, {}, {"path": str(f)}, {"seconds": 60}) == []
    assert notes == ["from second 9 it was somebody else's story"]

def test_v_our_people_are_attractive_grown_ups_and_a_child_is_never_ordered_or_asked_so(painted, monkeypatch, tmp_path):
    from whatifs import flowplan as FP, paintbuy as PB, paintplan as PP
    fig = lambda **k: dict({"id": "a", "kind": "figure", "of": "Ann", "look": "a coat", "layout": "row", "ground": "green", "text": "t", "fields": [{"name": f"f{k}", "text": "t"} for k in range(4)]}, **k)
    two = lambda **k: _sheet(**dict({"beings": ["Ann"], "people": _sheet()["people"][:1]}, **k))
    for t in (FP.order(two()), FP.order(two(flow="cast")), PP.order(fig()), LC.order(IDEA, _film("WISH")), LC.order(IDEA, _film("LOVE"))): assert t.count(TK.PEOPLE) == 1 and "no cleavage, never a sexual pose" in t
    small = [{"name": "Tim", "called": "the small one", "look": "small", "clothes": "a coat", "child": True}]
    for t in (FP.order(_sheet(people=small)), FP.order(_sheet(flow="cast", people=small)), PP.order(fig(look="a boy of nine")), PP.order(fig(of="the little girl")), LC.order(dict(IDEA, others="a child"), _film("WISH"))): assert "ATTRACTIVE" not in t and "{" not in t
    assert TK.wanted(two()) and TK.wanted(_sheet(people=small)) == "" and TK.wanted(fig(look="a girl")) == ""
    asked = []; monkeypatch.setattr(PB, "_images", lambda f: []); n = []; pic = tmp_path / "p.png"; pic.write_bytes(b"x")
    monkeypatch.setattr(PB, "buy_sheet", lambda *a, **k: n.append(1) or str(pic)); monkeypatch.setattr(PB, "cut", lambda *a, **k: {"faults": [], "fields": [{"name": f"f{k}", "file": str(pic), "ok": True} for k in range(4)]}); monkeypatch.setattr(PB, "_first", lambda *a: None); monkeypatch.setattr(PB, "_remember", lambda *a: None); monkeypatch.setattr(PB, "_clean", lambda *a: {})
    monkeypatch.setattr(PB, "_ask", lambda look, system, prompt, *a: asked.append(prompt) or json.dumps({"fields": [{}] * 4, "same": True, "wanted": False, "ok": True, "fault": "", "faces": [], "wrong": [False] * 4} | ({"wanted": [True, False, True, True]} if "MOMENT" in prompt else {})))
    for s in (fig(), two(flow="cast", text="t")):
        n.clear(); assert PB.sheet_ready("x", s, str(tmp_path), buy=lambda *a, **k: None)["ready"] and len(n) == 1      # K83 (his item 1931): a plain face is a note, no second painting: a face stops no film
    n.clear(); asked.clear(); assert PB.sheet_ready("x", fig(look="a boy of nine"), str(tmp_path), buy=lambda *a, **k: None)["ready"] and len(n) == 1 and "wanted" not in asked[0]

def test_v_off_the_painted_road_nothing_is_added(setting):
    from whatifs import paintplan as PP
    setting("PAINTED_ON", "FALSE"); assert TK.for_step("SYS", "words") == "SYS" and TK.eyes("SYS") == "SYS" and TK.grown("pictures") == "" and "toy_squeak" in PP.hit_names()

def test_k_an_arrow_and_a_bubble_are_the_most_that_is_written(painted, monkeypatch, tmp_path):
    from whatifs import models as M
    asked = []; new = {"situation": "s", "hero": "h", "others": "o", "place": "p", "said": "is that a CAT?!", "arrow": "the tower", "bubble": "oh, fine.", "from_line": 0}
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(prompt) or {"ideas": [new, dict(new, arrow=""), dict(new, said="", arrow="", bubble="")]}); a, b, c = LC.ideas({"id": "x"}, _film("WISH"))
    t = LC.order(a, _film("WISH")); assert t.count("only this") == 1 and '"is that a CAT?!"; the small words white, the word "CAT?!" bigger' in t and "one thick arrow in the same colour with a white edge from it straight to the tower" in t and 'speech bubble at the mouth of the one who says it: "oh, fine."' in t and "none is forced" in asked[0] and "a finger on the lips" in asked[0]
    assert b["word"] == "" and "arrow" not in b and b["bubble"] == "oh, fine." and "TEXT: none" in LC.order(c, _film("WISH"))      # four words only with their arrow
    ok, _ = _looked(monkeypatch, tmp_path, "", lovers=False, words="oh, fine. is that a CAT?!", word="is that a CAT?!", bubble="oh, fine."); assert not ok["faults"]


def test_k_the_word_that_carries_the_feeling_has_a_colour_of_its_own(painted, monkeypatch, tmp_path):
    from whatifs import models as M
    asked = []; new = {"situation": "s", "hero": "h", "others": "o", "place": "p", "said": "he hums.", "word": "hums", "colour": "hot magenta", "why": "w", "sign": "GONE", "sign_on": "the screen", "from_line": 0}
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(prompt) or {"ideas": [new, dict(new, colour="", word="", sign="", bubble="yes."), dict(new, said="", word="hums", sign="", bubble="")]}); a, b, c = LC.ideas({"id": "x"}, _film("LOVE")); f = _film("LOVE")
    t = LC.order(a, f); assert '"he hums."; the small words white, the word "hums." bigger and in hot magenta: this colour stands nowhere else' in t and "violet" not in t.split("strong painted light")[1].split("along every edge")[0] and "ice blue" in t and 'on the screen, in plain cold letters: "GONE"' in t and "white and yellow" not in t
    assert "molten gold with a gold glow: this colour" in LC.order(b, f) and '"yes."' in LC.order(b, f) and "TEXT: none" in LC.order(c, f) and c["word"] == "" and "key" not in c and all(LC.COLOURS[LC.COLOUR_OF[k]] for k in LC.KINDS)
    assert "THE TWO FEELINGS stand in ONE person" in asked[0] and "BY FEELING" in asked[0] and "NOWHERE ELSE" in asked[0] and asked[0].count("NOT A MOULD") == 1 and "MOULD" not in t and all(x in asked[0] for _f, x in LC.COLOURS)      # the worked example teaches the thinking and never reaches the painter
    assert LC.order(LC._new(dict(a)), f) == t      # a kept idea reads the same
    for more, code in (({"elsewhere": "yes"}, None), ({"first": "he"}, "accent"), ({"first": "hums", "elsewhere": "no", "feel": "wonder"}, None)):
        c, q = _looked(monkeypatch, tmp_path, "", lovers=False, word="he hums.", words="he hums.", **more); assert [x for x, _ in c["faults"]] == ([code] if code else []) and "which word do you see first" in q and bool(LC.pick([c], str(tmp_path), "x"))
    from whatifs import flowplan as FP
    assert "One accent colour a field" in FP.order(_sheet()) and "One accent colour a field" not in FP.order(_sheet(flow="cast"))


# ------------------------------------------------------------------ the long films' languages
def test_a_public_long_film_gets_its_languages(setting, monkeypatch):
    setting("LOCALIZATIONS_ON", "TRUE"); setting("LOCALIZE_LANGS", "es"); monkeypatch.setattr(HR, "waits", lambda: False); monkeypatch.setattr(PUB, "by_person", lambda v: v.endswith("9")); _long(); _long("SC9"); done = []
    monkeypatch.setattr(HR, "translate", lambda t, d, langs=None: {"es": {"title": t, "description": d}}); monkeypatch.setattr(HR, "apply", lambda vid, loc: done.append(vid) or True)
    HR.tick(); HR.tick(); assert done == ["vid" + FID] and _rows("Localizations", yt_id="vid" + FID)[0]["ok"] == "TRUE", "each once, never one a person posted"
