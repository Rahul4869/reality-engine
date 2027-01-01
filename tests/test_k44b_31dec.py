"""K44b: the open worry at each new part, a mend by an earlier event, one broken pattern, a refused clip asked another way, and who acts in a bought scene. See docs/CURRENT/SYSTEM.md."""
import copy, os, re
import cv2, numpy as np, pytest
from whatifs import comicwrite as CW, flowplan as FP, lookfirst as LF, paintalive as PA, paintfilm as PF, telling as TL
from tests.test_flowplan_30dec import answer, film
from tests.test_telling_29dec import Ask, IDEA, SPINE, purse

WHO = [{"name": "Bram", "called": "the round-headed broad man in the orange vest", "look": "about 30, short black beard", "clothes": "an orange vest, grey trousers"},
       {"name": "Warden", "called": "the round-headed tall man in the long green coat", "look": "about 50, grey moustache", "clothes": "a long green coat, a black hat"}]
DOES = "The round-headed broad man in the orange vest swings his arm at the hat and roars; the round-headed tall man in the long green coat ducks."


def shot(**more): return {"secs": 6.9, "flow": {"who": WHO, "goes": [{"at": 0.0, "does": DOES}, {"at": 3.0, "does": "The planks split and the tall man drops."}], **more}}


# ------------------------------------------------------------------ (a) and (c): the plot's writer and the teller
@pytest.mark.parametrize("own", [False, True])
def test_a_new_part_shows_the_open_worry_again(own, setting):
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE")
    said = [s for s in re.split(r"(?<=[.!?]) ", CW.plot_law(own)) if "new part" in s]
    assert len(said) == 1 and "worry" in said[0] and "again" in said[0]
    assert said[0].strip() in CW._plot_system(CW.SPINE, power=False)


def test_the_film_breaks_its_pattern_once_and_only_at_the_turn(setting):
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE")
    said = [s for s in re.split(r"(?<=[.!?]) ", CW.plot_law()) if "pattern" in s]
    assert len(said) == 1 and re.search(r"\bOnce\b", said[0]) and "turn" in said[0] and "nowhere else" in said[0]
    assert said[0].strip() in CW._plot_system(CW.SPINE, power=False)


# ------------------------------------------------------------------ (b): the told story's mend
@pytest.mark.parametrize("read", [{"stop": "The lord came at dawn.", "why": "nothing new", "know": "what next"},
                                  {"stop": "", "why": "", "know": "", "stretches": [{"n": 1, "got": "a river", "want": "nothing", "new": False}]}])
def test_the_mend_may_call_back_what_already_happened(read, tmp_path, setting):
    setting("TELLING_ON", "TRUE")
    long = " ".join(["The lord came at dawn."] + ["The boy told the river to stand, and it stood."] * 140)
    ask = Ask(telling={"telling": long}, telling_reader=[copy.deepcopy(read), {"stop": "", "why": "", "know": ""}])
    TL.tell(IDEA, SPINE, purse(), ask, CW.Book("K44B", str(tmp_path / "b")))
    system = next(c["system"] for c in ask.log if c["step"] == "telling_mend")
    assert re.search(r"earlier event.*than|earlier event called back may beat finer words", system)


# ------------------------------------------------------------------ the bought scene
def test_in_a_bought_scene_one_acts_and_the_others_answer():
    t = FP.words(shot(), 0.0, 6.9, 8.0)
    assert "everybody acts with the whole body the whole time" not in t
    lead = next(s for s in re.split(r"(?<=[.!?]) ", t) if "whole body" in s)
    assert lead.startswith("The broad man") and re.search(r"\bfast enough\b", lead)      # the one whose moment it is, by the deed
    assert re.search(r"others answer[^.]*bodies[^.]*smaller", lead) and re.search(r"everybody stays in motion", lead)      # nobody stands frozen
    assert re.search(r"[Oo]nly what is in the picture is ever seen", t) and "no text" in t      # said as what IS seen: the model paints what a "no" names


def test_a_quiet_kind_is_not_hurried_and_a_lone_figure_has_no_others():
    quiet = FP.words(shot(), 0.0, 6.9, 8.0, "LOVE"); assert "fast" not in quiet and "answer with their bodies" in quiet
    alone = FP.words({"secs": 5.0, "flow": {"who": WHO[:1], "goes": [{"at": 0.0, "does": "He jumps."}]}}, 0.0, 5.0, 5.0)
    assert "others" not in alone and "stays in motion" in alone and alone.count("The one whose moment it is acts with the whole body") == 1


@pytest.mark.parametrize("power,named", [("great", True), ("small", False), ("fails", False), (None, False)])
def test_a_bought_scene_hears_of_the_power_only_where_it_strikes(power, named):
    look = {"what": "a dark ring presses the named thing down", "colour": "violet"}
    t = FP.words(shot(power_look=look, **({"power": power} if power else {})), 0.0, 6.9, 8.0)
    assert ("violet" in t) is named and "dark ring" not in t and (PA.CLEAR in t) is not named


# ------------------------------------------------------------------ a refused clip is asked another way
@pytest.mark.parametrize("why,seen", [("a second head on the tall man", "one head"), ("the green coat vanishes", "coat stays on"),
                                      ("a glowing sign over his head that is not in the picture", "only what is painted"), ("a melted hand", "Each hand keeps the shape")])
def test_the_second_order_is_one_deed_of_one_person_and_names_no_failure(why, seen):
    look = {"what": "a dark ring presses the named thing down", "colour": "violet"}
    first = FP.words(shot(power_look=look, power="great"), 0.0, 6.9)
    second = FP.words(FP.other_way(shot(power_look=look, power="great"), why), 0.0, 6.9)
    deed = FP.other_way(shot(), why)["flow"]["goes"]
    assert len(deed) == 1 and deed[0]["does"].startswith("The round-headed broad man in the orange vest swings his arm at the hat and roars. The others answer smaller. ")
    assert seen in second and "ducks" not in second and "planks" not in second and len(second) <= len(first) * 1.12
    act = second.split("At once: ")[1].split("The camera is locked")[0]; assert not re.search(r"\bsecond\b|vanish|glow|\bsign\b|melt", act, re.I), act
    assert ("violet" in second) is ("sign" not in why)      # a thing that was not there: the power's light is left unsaid


def test_a_joint_deed_is_given_to_one_of_the_two():
    both = {"secs": 5.0, "flow": {"who": WHO, "goes": [{"at": 0.0, "does": "The broad man and the tall man both lean over the box and their hands cross."}]}}
    does = FP.other_way(both, "two bodies melt into one")["flow"]["goes"][0]["does"]
    assert does.startswith("The broad man, alone, moves to lean over the box.") and "their hands" not in does and "A clear space stays between them." in does


def test_a_picture_that_is_no_scene_is_asked_another_way_too():
    first = PA.words(["A man in a long coat runs along the quay and waves his hat. A woman turns on the steps and drops her basket."])
    second = PA.other_words(first, "his hat is gone")
    assert "waves his hat" in second and "drops her basket" not in second and "The hat stays on" in second and len(second) <= len(first) * 1.12 and second.startswith(PA.HEAD)


def test_the_look_says_why_and_the_order_takes_the_other_way(tmp_path, monkeypatch, setting):
    def ask(role, prompt, step="", **k): return answer(prompt)
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask); PF.prepare(p, script, v, wd); asks, looks = [], []
    def take(what, js, ep, film=None):
        asks.append(copy.deepcopy(js)); out = {}
        for j in js:
            path = os.path.join(wd, f"{j['key']}_{len(asks)}.mp4"); wr = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 24, (832, 480)); im = cv2.resize(cv2.imread(j["first"]), (832, 480))
            for k in range(int(j["secs"] * 24)): wr.write(np.roll(im, 3 * (k - 40), axis=1) if k > 40 else im)
            wr.release(); out[j["key"]] = [path]
        return out
    def look(system, prompt, images, ep):
        looks.append(1); no = {1: 1, 3: 0}.get(len(looks)) if bad else None      # the second scene at first, then its second try too (the look between is at the rest of the film: THE BRAKE, 1 January 2027, looks at the first twelve alone)
        return {"rows": [{"row": k + 1, "ok": k != no, "why": "the red coat vanishes" if k == no else "fine"} for k in range(60)]}
    asked_to_buy = []; monkeypatch.setattr(PA, "great", lambda p, jobs, wd, fits=None, kept=None, *a: asked_to_buy.append(copy.deepcopy(jobs)) or {})
    monkeypatch.setattr(PA, "_large", lambda path: True); monkeypatch.setattr(PA, "great_most", lambda: 4); monkeypatch.setattr(PA, "great_room", lambda *a, **k: False); bad = True
    known = PA.order(p, script, wd, take, look, room=9.0)
    first = [j for lot in asks[:-1] for j in lot]; assert len(asks[-1]) == 1 and len(first) == len({j["key"] for j in first}) == len(script["painted"]["shots"])      # the whole film in one start, and only the refused one again
    old, new = first[1], asks[-1][0]
    assert new["key"] == old["key"] and new["words"] != old["words"] and new["seed"] == 7001
    assert "The coat stays on, closed" in new["words"] and "vanish" not in new["words"] and "pulls the lever" not in new["words"] and "throws her whole weight" in new["words"]
    assert known["refused"] == {old["key"]: "the red coat vanishes"} and len(known["views"]) == len(first) - 1
    late = [j for lot in asked_to_buy for j in lot]; assert [j["key"] for j in late] == [old["key"]] and "The coat stays on, closed" in late[0]["buy"] and "everybody stays in motion" in late[0]["buy"]      # bought beside the machine: the other way too
    bad, n = False, len(asks); again = PA.order(p, script, wd, take, look, room=9.0, had=known)      # a later run: the third way from its first ask, for no way of telling a scene is used twice (paintalive.WAYS, 1 January 2027)
    third, = asks[-1]; assert len(asks) == n + 1 and third["key"] == old["key"] and LF.LEAST in third["words"] and "The coat stays on, closed" in third["words"] and third["words"] not in (old["words"], new["words"]) and "refused" not in again and len(again["views"]) == len(first)


def test_the_second_try_at_standing_pictures_keeps_why_one_was_refused(monkeypatch):
    from whatifs import comicfilm as CF, shorts2 as SH
    for mod, name, val in ((PA, "share", lambda *a: 0.0), (PA, "order", lambda *a, **k: {"views": {}, "refused": {"a": "a melted hand"}}), (CF, "_pays", lambda *a: None), (CF, "_keep", lambda p: None), (SH, "time_left_min", lambda: None)):
        monkeypatch.setattr(mod, name, val)
    got = PA._again_standing({"id": "X"}, {"painted": {"plans": []}}, "wd", object(), None, {"views": {"b": {}}})
    assert got["refused"] == {"a": "a melted hand"}


def test_one_deed_fills_the_whole_clip_in_one_direction():
    for why in ("a melted hand", "still"):
        does = FP.other_way(shot(), why)["flow"]["goes"][0]["does"]
        assert re.search(r"[Ee]very movement runs one way[^.]*last picture", does), does
        assert FP.words(FP.other_way(shot(), why), 0.0, 5.0).count("one way") == 1
