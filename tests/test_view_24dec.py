"""24 Dec 2026, from the outside readers' attack on the plan: the editor's reading and the story's own four lines before a rupee is paid; a viewer who saw only the finished film; its weak pictures once more. Fake mode, no keys, no money."""
import copy, json, os
import pytest
from whatifs import contract as CON, core, costguard as CG, models as M, storycold as COLD, storypics as SP, storyrun as RUN, storyshort as ST, storyview as VIEW, stranger as STRG
from whatifs.storyshort import first_list as shipped
from tests.test_story_pics import bad, eye, first, scene      # noqa: F401 - fixture
from tests.test_steady_24dec import shop      # noqa: F401 - fixture
from tests.test_story_write import asked, codes, raw      # noqa: F401 - fixture

def roles(a): return [x[0] for x in a.log]
CORE = ("want", "choice", "cost", "ending")

# ------------------------------------------------------------------ what the writer hands in, and what no story of the last eight had
def test_the_writer_hands_in_want_choice_cost_and_ending_and_a_story_without_them_is_mended():
    assert '"core"' in ST.FORM and all(f'"{k}"' in ST.FORM for k in CORE); assert set(ST.read(raw())["core"]) == set(CORE) and "core" not in codes(ST.read(raw()))
    r = raw(); r["core"].pop("cost"); assert "core" in codes(ST.read(r)); r.pop("core"); st = ST.read(r); assert st["core"] == {} and "core" in codes(st) and not ST.broken([x for x in ST.faults(st) if x[0] == "core"])
    assert "core" not in codes(dict(st, id="an-older-story"))                                       # a story that lay ready before this day is not sent back for it

@pytest.mark.parametrize("same, again", [(("want", "choice", "ending"), True), (("want", "ending"), False), (("choice", "ending", "cost"), False)])
def test_no_new_story_shares_want_choice_and_ending_with_one_of_the_last_eight(same, again):
    """A hit's next film too (kin): its title and power may stay, its want, choice and ending together may not (25 Dec 2026)."""
    st = ST.read(raw()); q = {"title": "What If Your Dog Could Drive?", "well": "FUN", "power": "a dog drives", "text": "", "core": {k: st["core"][k] if k in same else "something else entirely happens here" for k in CORE}}
    assert ("again" in codes(st, [q])) is again and ("again" in codes(st, [dict(q, kin=True)])) is again and "again" not in codes(st, [q] + [{"title": f"Other {i}", "well": "X", "power": f"power {i}", "text": ""} for i in range(8)])

def test_the_writer_reads_what_the_told_stories_wanted_and_how_they_ended(asked):
    ST.keep(ST.read(raw()), "SH1"); p = ST.ask_words(); c = ST.read(raw())["core"]; assert c["want"] in p and c["ending"] in p

# ------------------------------------------------------------------ the editor's reading, and the book's four sentences
@pytest.mark.parametrize("answer, heard", [({"guessed": "the second cup gives it away"}, "the second cup gives it away"), ({"after_peak": "his face, four seconds long"}, "his face, four seconds long"),
    ({"nothing_changes": [{"beat": 3, "what": "the kitchen twice"}]}, "the kitchen twice"), ({"late_care": "that she raised him"}, "that she raised him"), ({"twice": [{"beat": 4, "line": "Her spoon melts."}]}, "Her spoon melts.")])
def test_what_an_editor_would_strike_sends_the_story_back_once(asked, answer, heard):
    asked.say["jury"] = [answer]; ST.write("S1"); assert roles(asked).count("story_writer") == 2 and heard in asked.log[2][2] and all(f'"{k}"' in asked.log[1][1] for k in answer)

def test_an_editor_who_finds_nothing_costs_nothing(asked):
    asked.say["jury"] = [{"guessed": "", "after_peak": "none", "nothing_changes": [], "late_care": "empty"}]; _st, notes = ST.write("S1"); assert roles(asked) == ["story_writer", "jury"] and notes == []

def test_the_book_says_who_he_is_and_whose_choice_the_turn_is():
    b = ST.book().lower(); assert "he is kind and tries to look cooler than he is" in b and "his own choice" in b and "who chooses something at the end?" in b and "the narrator adds what the picture cannot say" in b

# ------------------------------------------------------------------ the viewer who saw nothing but the film
SHOES = lambda: next(copy.deepcopy(x) for x in shipped() if x["id"] == "shoes")
SAW = {"status": "pass", "why": "", "line": "A stranger who saw only the film: \"feet\" - understood at 2 s.", "answer": {"about": "shoes that point", "happens": ["he hides his foot"], "wanted": "to look cool", "changed": "nothing", "cost": "nothing"}}
def say(*no): return {p: "no" if p in no else "yes" for p in VIEW.POINTS}

@pytest.fixture
def viewer(monkeypatch, setting):
    """One viewer a look; what the reader who sets his answer beside the story says, look by look."""
    setting("STORY_VIEW_ON", "TRUE"); monkeypatch.setattr(COLD, "films", lambda: [("passed", "SH0", 1600)]); v = type("V", (), {"says": [say()], "looks": 0, "asked": []})()
    def ask(role, system, prompt, **k): v.asked.append((role, prompt)); x = v.says.pop(0) if len(v.says) > 1 else v.says[0]; return x if not isinstance(x, Exception) else (_ for _ in ()).throw(x)
    monkeypatch.setattr(M, "ask", ask); monkeypatch.setattr(STRG, "look", lambda *a, **k: setattr(v, "looks", v.looks + 1) or copy.deepcopy(SAW)); return v

def test_the_stranger_of_a_story_is_asked_three_things_more_in_the_same_call_and_no_other_short_is():
    s = STRG.system(story=True); assert all(f'"{k}"' in s for k in ("wanted", "changed", "cost")) and not any(f'"{k}"' in STRG.system() for k in ("wanted", "changed", "cost"))

def test_who_understood_the_film_costs_one_short_question(viewer):
    out = VIEW.seen(SHOES(), "f.mp4", copy.deepcopy(SAW), "SH1", "."); assert out["status"] == "pass" and not out.get("lost") and viewer.looks == 0 and len(viewer.asked) == 1
    p = viewer.asked[0][1]; c = SHOES()["core"]; assert c["want"] in p and c["cost"] in p and c["ending"] in p and "to look cool" in p

@pytest.mark.parametrize("one, two, held", [(say("cost"), say(), False), (say("cost", "wanted", "changed"), say("cost", "wanted", "changed"), False), (say("happened"), say(), False), (say("happened", "wanted"), say("wanted", "cost"), False), (say("happened", "wanted"), say("happened", "wanted"), True), (say("happened"), say("happened"), True), (say("happened"), RuntimeError("down"), False), (RuntimeError("down"), say(), False), ({"wanted": "maybe"}, say(), False)])
def test_it_is_held_only_when_two_viewers_do_not_know_what_happened(viewer, one, two, held):
    viewer.says = [one, two]; out = VIEW.seen(SHOES(), "f.mp4", copy.deepcopy(SAW), "SH1", "."); assert (out["status"] == "fail") is held and bool(out.get("lost")) is held
    if held: assert "what happened" in out["line"] and viewer.looks == 1
    if not isinstance(one, Exception) and one.get("happened") == "yes": assert viewer.looks == 0      # no second look is paid for what holds nothing

@pytest.mark.parametrize("known, held", [([], False), ([("", "SH0", 700)], False), ([("", "SH0", 700), ("left", "SH00", 900)], True)])
def test_until_the_feed_has_answered_the_first_story_he_only_reports(viewer, monkeypatch, known, held):
    """Nobody has proven him against views yet: he may hold a film only when the feed has said something of one story of ours (help desk 4, 24 Dec 2026)."""
    monkeypatch.setattr(COLD, "films", lambda: known); viewer.says = [say("happened", "wanted")]; out = VIEW.seen(SHOES(), "f.mp4", copy.deepcopy(SAW), "SH1", ".")
    assert (out["status"] == "fail") is held and bool(out.get("lost")) is held and "what happened" in out["line"] and "what he wanted" in out["line"]      # said either way
    if not held: assert "only noted" in out["line"]

def test_a_film_that_is_broken_already_an_older_story_and_the_switch_off_ask_nobody(viewer, setting):
    st = SHOES(); assert VIEW.seen(st, "f", dict(SAW, status="fail"), "S", ".")["status"] == "fail"; st.pop("core"); VIEW.seen(st, "f", dict(SAW), "S", "."); setting("STORY_VIEW_ON", "FALSE"); VIEW.seen(SHOES(), "f", dict(SAW), "S", "."); assert viewer.asked == []

# ------------------------------------------------------------------ its weak pictures once more
def lost(): return dict(SAW, status="fail", lost=["wanted", "cost"])
def shot(k, start): return {"shot": k, "start": start, "end": "It has changed."}

def test_at_most_two_pictures_are_told_anew_never_the_first_and_only_where_the_story_stays_whole(viewer):
    st = SHOES(); own = [k for k in ST.pictures(st) if not ST.laid(st, k)]; k = own[-1]; was = ST.shots(st)[k - 1]["start"]; new = was.replace(" pale ", " warm ", 1); viewer.says = [{"shots": [shot(own[0] if own[0] > 1 else 1, "A dog."), shot(k, new)]}]
    two = VIEW.anew(st, lost(), "SH1"); assert two and [i for i, (a, b) in enumerate(zip(ST.shots(st), ST.shots(two)), 1) if a["start"] != b["start"]] == [k] and ST.shots(st)[k - 1]["start"] == was and ST.shots(two)[k - 1]["start"] == new
    p = viewer.asked[0][1]; assert "WHAT HE WANTED" in p and "to look cool" in p and was in p; viewer.says = [{"shots": []}]; assert VIEW.anew(st, lost(), "SH1") is None; viewer.says = [RuntimeError("down")]; assert VIEW.anew(st, lost(), "SH1") is None

def test_only_the_changed_shots_are_bought_again_and_the_month_is_asked_for_them_first(shop, tmp_path):
    st = first(); secs = [2.0] * len(ST.shots(st)); wd = str(tmp_path / "d1"); shop(st); assert len(shop.clips) == len(ST.filmed(st))
    k = [x for x in ST.filmed(st) if x in ST.pictures(st) and x > 1][-1]; two = copy.deepcopy(st); ST.shots(two)[k - 1]["start"] += " The light is warmer."
    shop.pics.clear(); shop.clips.clear(); shop.asked.clear(); assert SP.once_more(two, secs, "SHD1", wd) is True and len(shop.asked) == 1 and 0 < shop.asked[0] < 0.4 * SP.rest_inr(st)
    r = SP.make(two, secs, "SHD1", wd); own = lambda s: ST.owner(two, s) if ST.shots(two)[s - 1].get("same") else s
    assert str(k) in shop.pics and k in [s for _m, s in shop.clips] and {s for _m, s in shop.clips} <= {s for s in ST.filmed(two) if ST.base(two, s) == k or two["beats"] and ST.like(two, ST.base(two, s)) == k} and r["stood_in"] == [], (shop.pics, shop.clips)
    assert {m for m, _s in shop.clips} == {SP.StandIn.CLIPS[0]}                                       # by the maker of all the others

def test_where_the_month_or_the_drive_says_no_nothing_is_bought_again(shop, tmp_path, monkeypatch):
    st = first(); shop(st, may=False); two = copy.deepcopy(st); ST.shots(two)[ST.pictures(st)[-1] - 1]["start"] += " The light is warmer."; n = len(shop.pics) + len(shop.clips)
    assert SP.once_more(two, [2.0] * len(ST.shots(st)), "SHD1", str(tmp_path / "d1")) is False and len(shop.pics) + len(shop.clips) == n
    monkeypatch.setattr(SP, "back", lambda *a: None); monkeypatch.setattr(RUN, "_pays", lambda *a: (True, "")); assert SP.once_more(two, [2.0] * len(ST.shots(st)), "SHD1", str(tmp_path / "none")) is False      # what was paid did not come back: the whole film is not paid twice

# ------------------------------------------------------------------ the road: held, mended once, seen again
from tests import test_story_run as TR      # noqa: E402
from tests.test_story_run import quick, road      # noqa: E402,F401 - fixture

@pytest.fixture
def twice(quick, monkeypatch, setting):
    """The road with a viewer who misses two points at the first film; go(second) = what he says of the second one."""
    setting("STORY_VIEW_ON", "TRUE"); miss = {"ok": False, "failed": [("short_stranger", "he missed what he wanted")], "rows": [{"feature": "short_stranger", "status": CON.FAIL, "evidence": "A stranger who saw only the film: he missed what he wanted."}], "lost": lost()}
    fine = {"ok": True, "failed": [], "rows": [{"feature": "short_stranger", "status": CON.PASS}]}
    def go(second=None, two=True, money=True, left=None):
        saw = [miss, second or fine]; monkeypatch.setattr(RUN, "judged", lambda *a: (quick.append(("judged", "")), saw.pop(0))[1]); monkeypatch.setattr(SP, "once_more", lambda *a: (quick.append(("asked", "")), money)[1])
        def anew(st, sg, ep): quick.append(("anew", sg["lost"])); st2 = copy.deepcopy(st); ST.shots(st2)[-1]["start"] += " Seen anew."; return st2 if two else None
        monkeypatch.setattr(VIEW, "anew", anew)
        if left is not None: monkeypatch.setattr(TR.SH, "time_left_min", lambda *a: 60.0 if "film" not in [d[0] for d in quick] else left)
        r = TR.go(); return r, [d[0] for d in quick]
    return go

def test_a_film_nobody_understood_gets_its_weak_pictures_once_more_and_goes_on_when_it_is_understood(twice):
    r, did = twice(); assert r["ok"] and did == ["story", "voice", "pictures", "film", "judged", "anew", "asked", "pictures", "film", "judged"], did
    row = next(x for x in core.store().rows("Specials") if x["id"] == r["id"]); assert str(row["status"]).startswith("AWAITING"); assert "Seen anew." in next(x["json"] for x in ST.rows() if x["short_id"] == r["id"])      # its row tells the film that is there

def test_missed_again_it_is_held_and_not_made_a_third_time(twice):
    miss = {"ok": False, "failed": [("short_stranger", "he missed what he wanted")], "rows": [{"feature": "short_stranger", "status": CON.FAIL, "evidence": "A stranger who saw only the film: x"}], "lost": lost()}
    r, did = twice(second=miss); row = [x for x in core.store().rows("Specials") if x.get("kind") == "short"][-1]; assert did.count("film") == 2 and did.count("anew") == 1 and TR.SH._kept(row) and not str(row["status"]).startswith("AWAITING"), row["status"]

@pytest.mark.parametrize("k", [{"two": False}, {"money": False}, {"left": 9.0}])
def test_with_no_better_picture_no_money_or_no_time_the_film_is_held_as_it_is(twice, k):
    _r, did = twice(**k); row = [x for x in core.store().rows("Specials") if x.get("kind") == "short"][-1]; assert did.count("film") == 1 and TR.SH._kept(row), row["status"]

def test_its_money_is_in_the_plan(setting):
    setting("STORY_VIEW_ON", "TRUE"); L = {x["key"]: x for x in RUN.lines([])}; assert 0 < L["story_view"]["inr"] <= 1.5 and core.DEFAULTS["STORY_VIEW_ON"][0] == "TRUE"; setting("STORY_VIEW_ON", "FALSE"); assert "story_view" not in {x["key"] for x in RUN.lines([])}
