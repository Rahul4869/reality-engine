"""24 Dec 2026: the story judge asked one side at a time (off: a blind trial found no more faults that way), no AI chooses between stories, two questions before a new story is paid, and a first picture that says nothing is drawn anew.
Fake mode, no keys, no money."""
import pytest
from whatifs import core, costguard as CG, governor as G, storypics as SP, storyrun as RUN, storyshort as ST, stranger as STRG
from whatifs import direction as DIR      # V1 (29 Dec 2026): the direction stands at the head of every judging question
from whatifs.org import finance as FIN
from whatifs.storyshort import first_list as SHIPPED
from tests.test_stage1_frame0 import pics, story, stranger      # noqa: F401 - fixtures
from tests.test_story_pics import _pic, eye      # noqa: F401 - fixture
from tests.test_story_write import asked, raw      # noqa: F401 - fixture
from tests.test_row30_24dec import NOW, other, road, title      # noqa: F401 - fixture

def roles(a): return [x[0] for x in a.log]


# ------------------------------------------------------------------ A: one side at a time
def test_every_question_of_the_judge_stands_in_one_side_and_in_its_own_words():
    keys = [k for _what, ks in ST.SIDES.values() for k in ks]; assert len(keys) == len(set(keys)) == 40 and len(ST.SIDES) == 5
    for side, (_what, ks) in ST.SIDES.items():
        text = ST.side(side); assert len(text) < len(ST.JUDGE) / 2, side
        for k in keys: assert (f'"{k}": ' in text) is (k in ks), (side, k)
        assert all(part.strip().rstrip(",") in ST.JUDGE for part in text.split("JSON: {")[1].split("}\nAt most")[0].split("\n"))

PLANTED = {"idea": ({"so_what": "phones sort photos already"}, "so_what"), "logic": ({"nowhere": [{"beat": 6, "what": "an uncle with a helicopter"}]}, "nowhere"), "pace": ({"leave": [{"beat": 2, "why": "fifty words in three seconds"}]}, "thumb"),
           "pictures": ({"one_sense": [{"beat": 4, "what": "a letter one would have to read"}]}, "one_sense"), "ending": ({"guessed": "the narrator tells the end in beat 1"}, "guessed")}

@pytest.mark.parametrize("name", list(PLANTED))
def test_a_fault_planted_in_one_side_is_asked_there_and_comes_back_as_a_note(asked, setting, name):
    setting("STORY_JUDGE_SPLIT_ON", "TRUE"); said, code = PLANTED[name]; asked.say["jury"] = [said if s == name else {} for s in ST.SIDES]
    notes, _k, _why = ST.judge(ST.read(raw()), "S1"); assert [c for c, _s in notes] == [code] and roles(asked) == ["jury"] * 5 and [x[1] for x in asked.log] == [DIR.head(ST.side(s)) for s in ST.SIDES]
    assert ["EARLIER STORIES" in x[2] for x in asked.log] == [True] + [False] * 4

def test_a_side_that_does_not_answer_is_no_judgment(asked, setting):
    setting("STORY_JUDGE_SPLIT_ON", "TRUE"); asked.say["jury"] = [{}, RuntimeError("down"), {}]; assert ST.judge(ST.read(raw()), "S1") is None

def test_the_one_prompt_is_what_is_asked_and_the_five_calls_would_be_priced(asked, setting):
    assert core.DEFAULTS["STORY_JUDGE_SPLIT_ON"][0] == "FALSE"; ST.judge(ST.read(raw()), "S1"); assert roles(asked) == ["jury"] and asked.log[0][1].startswith(DIR.head(ST.JUDGE))
    cost = lambda: next(x["inr"] for x in RUN.lines([]) if x["key"] == "story_judge"); one = cost(); setting("STORY_JUDGE_SPLIT_ON", "TRUE"); assert cost() > one


# ------------------------------------------------------------------ B: nobody chooses between stories: one order is one story
def test_one_order_is_written_once_and_kept(road, setting, monkeypatch):
    setting("STORY_AHEAD_N", "2"); left = [1, 2, 3]; monkeypatch.setattr(ST, "write", lambda ep, order, now, **k: (ST.read(other(left.pop(0))), ["a note"])); got = ST.write_ahead(NOW)
    assert got["written"] == 2 and left == [3] and [r["title"] for r in ST.rows("ahead")] == [title(1), title(2)] and road.log == [] and not hasattr(ST, "_best") and "three times" not in core.DEFAULTS["STORY_AHEAD_EST_INR"][1]


# ------------------------------------------------------------------ C: two questions before a story is paid
YES, DULL = {"known": "yes", "wait": "yes", "why": ""}, {"known": "yes", "wait": "no", "why": "a phone sorts photos anyway"}

@pytest.fixture
def two(asked, setting): setting("STORY_IDEA_ON", "TRUE"); asked.say["story_reader"] = [YES]; return asked

def test_a_good_story_passes_and_is_asked_about_its_bare_idea_alone(two):
    st, notes = ST.write("S1"); assert roles(two) == ["story_writer", "story_reader", "jury"] and notes == [] and st["title"] in two.log[1][2] and ST.spoken(st)[0]["say"] not in two.log[1][2]

def test_a_dull_story_goes_back_with_its_reason_and_the_next_idea_is_judged(two):
    two.say.update(story_writer=[other(1), other(2)], story_reader=[DULL, YES]); st, _n = ST.write("S1"); assert st["title"] == title(2) and roles(two)[:5] == ["story_writer", "story_reader", "story_writer", "story_reader", "jury"]
    assert "a phone sorts photos anyway" in two.log[2][2] and title(1) in two.log[2][2] and [r["title"] for r in ST.rows("refused")] == [title(1)]

def test_dull_three_times_the_next_story_that_lies_ready_is_filmed(two, monkeypatch):
    ready = dict(ST.read(raw()), id="ready"); monkeypatch.setattr(ST, "ideas", lambda: []); monkeypatch.setattr(ST, "first_list", lambda: [ready]); two.say.update(story_writer=[other(1), other(2), other(3)], story_reader=[DULL])
    with pytest.raises(ST.Unforgiven, match="phone sorts"): ST.write("S0")
    assert roles(two) == ["story_writer", "story_reader"] * 3; two.say.update(story_writer=[other(4), other(5), other(6)])
    from whatifs import storycold as COLD; monkeypatch.setattr(COLD, "plan", lambda order=None: {"left": True, "well": "", "say": "", "but": ()}); monkeypatch.setattr(COLD, "missed", lambda st, cold: []); monkeypatch.setattr(COLD, "mark", lambda st, cold: st)
    assert ST.story("S1")["story"]["title"] == ready["title"] and "jury" not in roles(two)

def test_his_own_idea_is_never_thrown_away_and_a_hit_s_next_film_is_not_asked(two):
    two.say["story_reader"] = [DULL]; st, notes = ST.write("S1", {"id": "sun", "wish": "one percent of the sun"}); assert st["title"] and any(n.startswith("idea: ") for n in notes) and roles(two).count("story_reader") == 3 and ST.rows("refused") == [] and "one percent of the sun" in two.log[2][2]
    two.log.clear(); ST.write("S2", {"after": "SH1", "title": "What If You Never Slept?"}); assert "story_reader" not in roles(two)

@pytest.mark.parametrize("no", [RuntimeError("down"), {}, "yes", {"known": "perhaps", "wait": "yes"}])
def test_no_answer_holds_nothing_and_the_row_says_that_nobody_asked(two, no):
    two.say["story_reader"] = [no]; _st, notes = ST.write("S1"); assert notes == ["idea: nobody asked whether it is dull"] and roles(two) == ["story_writer", "story_reader", "jury"]

def test_no_second_idea_is_ordered_past_the_film_s_ceiling_or_the_credit_s_day(two, monkeypatch):
    two.say.update(story_writer=[other(1)], story_reader=[DULL]); monkeypatch.setattr(G, "trial_left_inr", lambda making=False: 100.0)
    with pytest.raises(ST.Unforgiven): ST.write("S1")
    assert roles(two) == ["story_writer", "story_reader"]; two.log.clear(); monkeypatch.setattr(FIN, "wide_run", lambda *a: ("no room", "0"))
    with pytest.raises(ST.Unforgiven): ST.write(FIN.WIDE_PREFIX + "-story-20261211-1")
    assert roles(two) == ["story_writer", "story_reader"]; two.log.clear(); two.say["story_reader"] = [DULL, YES]; monkeypatch.setattr(G, "trial_left_inr", lambda making=False: 1000.0); ST.write("S2"); assert roles(two)[:4] == ["story_writer", "story_reader"] * 2

def test_the_two_questions_are_on_and_priced_before_the_pictures(setting):
    assert core.DEFAULTS["STORY_IDEA_ON"][0] == "TRUE"; setting("STORY_IDEA_ON", "TRUE"); L = {x["key"]: x for x in RUN.lines([])}; assert 0 < L["story_idea"]["inr"] <= 1 and "story_idea" in RUN.BEFORE and "story_reader" in CG.PRODUCTION
    setting("STORY_IDEA_ON", "FALSE"); assert "story_idea" not in {x["key"] for x in RUN.lines([])}


# ------------------------------------------------------------------ C: the first picture alone
@pytest.fixture
def plain(asked): asked.say["story_view"] = [{"same": "no"}]; return asked      # he names ordinary things only

@pytest.mark.parametrize("answer, status", [({"on": "a man sits at a table with a cup", "can": "", "odd": ""}, "missed"), ({"on": "", "can": "she can feel it", "odd": ""}, "missed"), ({"on": "two people, one is hit and the other cries", "can": "she can feel it", "odd": ""}, "named")])
def test_a_stranger_says_what_goes_on_and_what_is_strange_or_it_is_missed(plain, stranger, tmp_path, answer, status):
    stranger.say = [answer]; r = STRG.first(_pic(tmp_path / "a.png"), story(), "SHF"); assert r["status"] == status and r["answer"] == answer and '"on"' in stranger.asked[0][0]

def test_what_goes_on_alone_names_no_topic(plain, stranger, tmp_path):
    st = dict(story(), topic_words=["shoes"]); stranger.say = [{"on": "a man looks at his shoes", "can": "", "odd": ""}]; assert STRG.first(_pic(tmp_path / "a.png"), st, "SHF")["status"] == "missed"

def test_a_dull_first_picture_is_drawn_once_more_also_without_another_opening_and_a_good_one_is_not(plain, pics, stranger, tmp_path):
    drawn = lambda by: [w for m in by for what, v in m.asked if what == "pictures" for w in v]
    bare = dict(story(), openings=[]); stranger.say = [{"on": "a man sits at a table", "can": "", "odd": ""}, {"on": "two people", "can": "she can feel it", "odd": ""}]
    by, _make = pics(bare); got, said = SP.frame_zero(bare, "SHST", str(tmp_path / "a")); assert said["status"] == "named" and got is bare and len(drawn(by)) == 2 and "Seen at the first look" in drawn(by)[1][1]
    stranger.asked.clear(); by, _make = pics(bare); _got, said = SP.frame_zero(bare, "SHSU", str(tmp_path / "b")); assert said["status"] == "named" and len(drawn(by)) == 1 == len(stranger.asked)

def test_the_second_drawing_is_bought_inside_the_film_s_own_money_and_never_past_it(plain, eye, stranger, setting, monkeypatch, tmp_path):
    setting("STORY_ON", "TRUE"); setting("FREE_MOTION_ON", "FALSE")
    film = next(st for st in SHIPPED() if st["id"] == "take-back"); asked = []; real = SP.StandIn._may; monkeypatch.setattr(SP.StandIn, "_may", lambda self, kind, key: asked.append(real(self, kind, key)) or asked[-1])
    monkeypatch.setattr(SP, "makers", lambda ep, wd: [SP.StandIn(ep, wd)]); stranger.say = [{"on": "a man sits at a table", "can": "", "odd": ""}]
    _got, said = SP.frame_zero(film, "SHM1", str(tmp_path / "a")); assert said["status"] == "missed" and len(stranger.asked) == 2 and len([p for p in asked if p]) >= 2 and "both drawings" in said["why"]
    asked.clear(); stranger.asked.clear(); monkeypatch.setattr(SP, "rest_inr", lambda st, home=None, whole=False: 1.0 * sum(SP.StandIn("SHM2", "")._price(k) * n for k, n in (("pic_google", len(ST.pictures(st))), (SP.StandIn.CLIPS[0], len(ST.filmed(st))))))
    _got, said = SP.frame_zero(film, "SHM2", str(tmp_path / "b")); assert said["status"] == "missed" and len(stranger.asked) == 1 and asked[-1] is None      # the first try of every shot is kept free: no second one of this

def test_a_sent_back_answer_that_cannot_be_read_gives_way_to_the_next_story_and_his_own_idea_stays(two):
    two.say.update(story_writer=[other(1), "no story"], story_reader=[DULL])
    with pytest.raises(ST.Unforgiven): ST.write("S1")
    two.say.update(story_writer=[other(2), "no story", "no story", "no story", other(2)]); st, notes = ST.write("S2", {"id": "sun", "wish": "one percent of the sun"}); assert st["title"] == title(2) and any(n.startswith("idea: ") for n in notes)

AGAIN = "this is the story of 'X' once more"
def test_a_dull_idea_between_two_told_ones_does_not_hide_that_the_writer_is_stuck(asked):
    st = ST.read(other(1)); [ST._refused(st, f"R{i}", why) for i, why in enumerate((AGAIN, "its idea is dull: a phone sorts photos anyway", AGAIN))]; assert [r["short_id"] for r in ST.stuck()] == ["R2", "R0"]

def test_a_stuck_writer_s_told_story_is_thrown_away_before_the_two_questions_and_so_is_the_one_after_a_dull_one(two, monkeypatch):
    real = ST.faults; monkeypatch.setattr(ST, "faults", lambda st, told=(): real(st, told) + ([("again", AGAIN)] if st["title"] == title(2) else [])); [ST._refused(ST.read(other(5)), f"R{i}", AGAIN) for i in (0, 1)]
    two.say.update(story_writer=[other(2)], story_reader=[DULL])
    with pytest.raises(ST.Held, match="once more"): ST.write("S1")
    assert roles(two) == ["story_writer"]; two.log.clear(); two.say.update(story_writer=[other(1), other(2)])
    with pytest.raises(ST.Held, match="once more"): ST.write("S2")
    assert roles(two) == ["story_writer", "story_reader", "story_writer"]      # the told one is not even asked about


# ------------------------------------------------------------------ the first picture: sense, not shared words (25 Dec 2026)
FLOATS = {"on": "a man floats over his bed, everything else lies still", "can": "", "odd": ""}
def _flies(): st = dict(story(), power="he flies", rule="only in his sleep", topic_words=["fly"]); ST.shots(st)[0]["start"] = "He hovers an arm above the mattress."; return st

@pytest.mark.parametrize("said, status", [({"same": "yes"}, "named"), ({"same": "no"}, "missed"), (RuntimeError("away"), "unread"), ({}, "unread"), ({"same": "perhaps"}, "unread")])
def test_what_code_does_not_find_is_asked_once_in_words(asked, stranger, tmp_path, said, status):
    stranger.say = [FLOATS]; asked.say["story_view"] = [said]; r = STRG.first(_pic(tmp_path / "a.png"), _flies(), "SHF"); assert r["status"] == status and (r["why"] == "") is (status == "named") and roles(asked) == ["story_view"]
    assert all(t in asked.log[0][2] for t in ("he flies", "only in his sleep", "hovers an arm above", FLOATS["on"]))

@pytest.mark.parametrize("answer, status", [({"on": "he is in the air", "can": "he can fly", "odd": ""}, "named"), ({"on": "", "can": "he glides", "odd": ""}, "missed"), ({"can": "", "odd": ""}, "missed")])
def test_a_match_of_code_and_an_empty_answer_ask_nobody(asked, stranger, tmp_path, answer, status):
    stranger.say = [answer]; assert STRG.first(_pic(tmp_path / "a.png"), _flies(), "SHF")["status"] == status and asked.log == []

def test_nobody_could_say_and_nothing_is_drawn_again(asked, pics, stranger, tmp_path):
    st = _flies(); stranger.say = [FLOATS]; asked.say["story_view"] = [RuntimeError("away")]; by, _make = pics(st); got, said = SP.frame_zero(st, "SHST", str(tmp_path / "a"))
    assert said["status"] == "unread" and got is st and len([1 for m in by for what, _v in m.asked if what == "pictures"]) == 1

def test_the_question_beside_the_first_picture_is_priced_before_the_film(): L = {x["key"]: x for x in RUN.lines([])}; assert 0 < L["first_same"]["inr"] <= 1 and "first_same" in RUN.BEFORE
