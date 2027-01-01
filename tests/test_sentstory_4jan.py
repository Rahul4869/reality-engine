"""JOB 94: the story made to be sent (whatifs/storyshort.py, comicwrite.py, community.py). Fake mode, no keys, invented stories and comments."""
import copy, datetime as dt, json, os

import pytest
from whatifs import community as COM, comicwrite as CW, core, lifetime as LIFE, models as M, scenecut as SC, storyshort as ST

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "story")
RAW = json.load(open(os.path.join(HERE, "fake.json"), encoding="ascii"))["story"]
NOW = dt.datetime(2027, 1, 20, 9, 0, tzinfo=dt.timezone.utc)


def turn_shot(raw):
    """The shot that stands at 75 to 85 of 100 of the fake story."""
    secs = [x["seconds"] for b in raw["beats"] for x in b["shots"]]; total = sum(secs); at = 0.0
    for k, s in enumerate(secs, 1):
        if at / total <= 0.80 <= (at + s) / total: return k
        at += s
    return None


def sent(**more):
    r = copy.deepcopy(RAW); k = turn_shot(r)
    r.update({"impossible": "her tea tells her who is coming", "want": "You want her to see you are fine", "false_belief": "she pours the second cup for you",
              "turn": k, "last_line": "How did you know I'd come?", "sent_to": "My grandmother, because she always knows.", "other_side": "She saw him on the stairs an hour ago. She had the cup ready."}, **more)
    return r


@pytest.fixture
def asked(monkeypatch):
    """Every model call: [(role, system, prompt)], answered from `say` (a list of answers per role; the last one stays)."""
    log, say = [], {"story_writer": [sent()], "jury": [{}], "story_retell": [{"texts": [{"clear": 8}, {"clear": 4}]}]}
    def ask(role, system, prompt, **k):
        log.append((role, system, prompt)); a = say[role]; x = a.pop(0) if len(a) > 1 else a[0]
        if isinstance(x, Exception): raise x
        return copy.deepcopy(x)
    monkeypatch.setattr(M, "ask", ask); L = type("L", (list,), {})(log); L.say = say; L.log = log
    return L


# ------------------------------------------------------------------ (a) the story made to be sent
def test_the_writer_is_asked_for_every_field_and_a_full_story_has_no_sent_fault():
    for k in (*ST.SENT_KEYS, "other_side"): assert f'"{k}"' in ST.FORM
    st = ST.read(sent()); assert set(st["sent"]) == set(ST.SENT_KEYS) and st["other_side"].startswith("She saw him")
    assert ST.sent_faults(st) == [] and not [c for c, _s in ST.faults(st) if c == "sent"]

def test_an_older_paper_without_the_fields_is_never_blamed():
    assert ST.sent_faults(ST.read(copy.deepcopy(RAW))) == []

@pytest.mark.parametrize("change, says", [
    ({"last_line": "How did you know that I would come here today?"}, "has 10 words"),
    ({"last_line": "She pours the second cup. For someone behind you."}, "the narrator says it"),
    ({"want": "a golden umbrella over the harbour"}, "first 8 seconds"),
    ({"turn": 1}, "not in 75 to 85"),
    ({"sent_to": "friends"}, "one person"),
    ({"false_belief": ""}, "false_belief: it is empty")])
def test_each_part_of_the_sent_story_is_checked(change, says):
    got = ST.sent_faults(ST.read(sent(**change))); assert any(says in w for _c, w in got), got

def test_a_last_line_of_ten_words_is_sent_back_once(asked):
    asked.say["story_writer"] = [sent(last_line="How did you know that I would come here today?"), sent()]
    st, notes = ST.write("S1")
    assert [r for r, _s, _p in asked.log if r == "story_writer"] == ["story_writer", "story_writer"] and "at most 9" in asked.log[2][2]
    assert ST.sent_faults(st) == []
    asked.log.clear(); asked.say["story_writer"] = [sent(last_line="How did you know that I would come here today?")]      # a rewrite that keeps it: never a third call, it is a note
    st, notes = ST.write("S2"); assert [r for r, _s, _p in asked.log].count("story_writer") == 2 and any("last_line" in n for n in notes)


# ------------------------------------------------------------------ (b) two texts for an own-story place
def test_two_texts_the_clearer_is_written_on_and_the_other_kept_as_an_idea(asked, monkeypatch):
    from tests.paid_calls import watch
    paid = watch(monkeypatch)
    one, two = sent(title="The second cup"), sent(title="The tea that knows")
    asked.say["story_writer"] = [one, two]; asked.say["story_retell"] = [{"texts": [{"clear": 4}, {"clear": 8}]}]
    st, _found = ST.two_texts("PROMPT", "S9", NOW)
    assert st["title"] == "The tea that knows" and [r for r, _s, _p in asked.log] == ["story_writer", "story_writer", "story_retell"]
    kept = ST.rows("idea_kept"); assert len(kept) == 1 and kept[0]["title"] == "The second cup"
    read = asked.log[2][2]; assert "[0]" in read and "[1]" in read and "The second cup" not in read      # the text alone: its words, not its title
    assert not {k for k in paid if not k.startswith(("text:", "video:", "watch:"))}      # no picture, clip or voice is asked before the choice

def test_both_unclear_one_rewrite_and_never_an_empty_place(asked):
    one, two, three = sent(title="First try"), sent(title="Second try"), sent(title="The rewrite")
    asked.say["story_writer"] = [one, two, three]; asked.say["story_retell"] = [{"texts": [{"clear": 3}, {"clear": 2}]}, {"texts": [{"clear": 7}]}]
    st, _f = ST.two_texts("PROMPT", "S9", NOW); assert st["title"] == "The rewrite" and [r for r, _s, _p in asked.log].count("story_writer") == 3
    assert "A READER COULD NOT SAY" in asked.log[3][2]
    asked.log.clear(); asked.say["story_writer"] = [sent(title="A"), sent(title="B"), sent(title="C")]; asked.say["story_retell"] = [{"texts": [{"clear": 3}, {"clear": 2}]}, {"texts": [{"clear": 1}]}]
    st, _f = ST.two_texts("PROMPT", "S10", NOW); assert st["title"] == "A"      # the rewrite is no clearer: the better first text goes; a place is never left empty
    asked.log.clear(); asked.say["story_retell"] = [RuntimeError("no answer")]; asked.say["story_writer"] = [sent(title="X"), sent(title="Y")]
    st, _f = ST.two_texts("PROMPT", "S11", NOW); assert st["title"] == "X"

def test_only_an_own_story_place_is_written_twice(asked):
    ST.write("S1"); assert [r for r, _s, _p in asked.log].count("story_writer") == 1
    asked.log.clear(); ST.write("S2", two=True); assert [r for r, _s, _p in asked.log].count("story_writer") == 2 and "story_retell" in [r for r, _s, _p in asked.log]


# ------------------------------------------------------------------ (c) the long film's three little stories, on its paper before its scenes are ordered
def _spine(n=12, pieces=None):
    return {"scenes": [{"what": f"scene {k}"} for k in range(1, n + 1)], "pieces": pieces if pieces is not None else [
        {"scenes": [2, 3], "who": "the baker", "can": "stop the rain", "deed": "he stops it over the bakery", "turn": "it rains inside", "ends": "he laughs", "end_kind": "laugh", "last_line": "At least the bread is wet."},
        {"scenes": [5, 6], "who": "his sister", "can": "nothing", "deed": "she opens an umbrella indoors", "turn": "it floats away", "ends": "she flies", "end_kind": "shock", "last_line": "Hold the door!"},
        {"scenes": [8, 9], "who": "the mayor", "can": "give orders", "deed": "he bans the rain", "turn": "it obeys him", "ends": "the town dries out", "end_kind": "reversal", "last_line": "Rain, come back."}],
        "hole": "He could simply stay under a roof all day."}

def test_the_three_little_stories_stand_on_the_paper_before_the_scenes_are_ordered_and_no_scene_is_added():
    lines = [CW.read_line({"say": f"Line {i}.", "place": "town", "seen": "a street", **({"piece": p} if (p := {3: 1, 7: 1, 10: 2, 14: 2, 20: 3, 24: 3}.get(i)) else {})}) for i in range(30)]
    sp = _spine(); paper = CW.on_paper(sp, lines)
    assert [(p["first"], p["last"]) for p in paper["pieces"]] == [(3, 7), (10, 14), (20, 24)] and all(p["turn"] and p["last_line"] for p in paper["pieces"])
    assert len(paper["scenes"]) == len(sp["scenes"]) == 12 and paper["hole"].startswith("He could") and len(paper["piece_plan"]) == 3
    assert SC._paper_marks({"paper": paper}) == paper["pieces"]      # the Short's cut reads them from the paper: no call marks them again
    no = CW.on_paper(_spine(), [CW.read_line({"say": "A.", "place": "x", "seen": "y"})]); assert "pieces" not in no      # unmarked lines: the film's own marks step marks them later, as before
    bad = CW.read_pieces(_spine(pieces=[{"scenes": [11, 14], "who": "x", "can": "x", "deed": "x", "turn": "x", "ends": "x", "end_kind": "laugh", "last_line": "x"}])); assert bad == []      # scene 14 of 12

def test_the_spine_is_asked_for_them_and_the_words_mark_their_lines(monkeypatch):
    assert '"pieces"' in CW.PIECES_ASK and '"hole"' in CW.PIECES_ASK and "no scene is added" in CW.PIECES_ASK
    got = []
    monkeypatch.setattr(CW, "write", lambda *a, **k: (CW.on_paper(_spine(), [CW.read_line({"say": "A.", "place": "x", "seen": "y", "piece": 1}), CW.read_line({"say": "B.", "place": "x", "seen": "y", "piece": 1})]), [], [], None, None))
    monkeypatch.setattr(CW, "shots_step", lambda lines, spine, *a, **k: (got.append(spine.get("pieces")), (_ for _ in ()).throw(RuntimeError("stop")))[1])
    from whatifs import stagewrite as SW
    monkeypatch.setattr(SW, "wanted", lambda book: False); monkeypatch.setattr(CW, "painted_told", lambda: False)
    with pytest.raises(RuntimeError, match="stop"): CW.run({"title": "t", "wish": "w"}, "EP1")
    assert got and got[0][0]["first"] == 0 and got[0][0]["last"] == 1      # the scene order is written with the little stories already on the paper


# ------------------------------------------------------------------ (d) the other side, for a hot reel's follow-up
def test_a_hot_reels_follow_up_carries_the_other_side():
    st = ST.read(sent()); core.store().append(ST.TAB, [{"ts": core.iso(NOW), "kind": "story", "id": "tea", "short_id": "SHHOT", "title": st["title"], "json": json.dumps(st)}])
    order = {"after": "SHHOT", "title": st["title"]}
    assert not ST._follow(order).startswith(ST.OTHER_SIDE)      # not hot yet: the hit's next film as before
    core.store().append(LIFE.TAB, [{"yt_id": "y1", "video_key": "SHHOT", "kind": "short", "published": core.iso(NOW - dt.timedelta(days=3)), "marks": json.dumps({"2": [2.0, 2400]}), "days": "[]", "covered": "3"}])
    said = ST._follow(order); assert said.startswith(ST.OTHER_SIDE) and "She saw him on the stairs" in said
    assert ST._follow({"say": "a set's place"}) == "a set's place"


# ------------------------------------------------------------------ (e) the hole
def _film(lid="CF1", days=6):
    from whatifs import comicfilm as CF, setplan as SPL
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=days)), "id": lid, "kind": "setfilm", "format": "comic", "title": "What if the rain obeyed you?", "yt_id": "vid" + lid, "status": "POSTED"}])
    SPL._row(CF.PAPER, lid, NOW, json=json.dumps({"id": lid, "paper": {"hole": "He could simply stay under a roof all day."}}))

def test_no_fitting_comment_is_what_if_never_you_said_and_no_viewer_is_named():
    _film(); got = COM.hole_order(NOW, fetch=lambda vid: [{"id": "c1", "author": "Rosa Vale", "text": "great colours in this one", "likes": 40}])
    assert got["from"] == "what_if" and "What if he had" in got["say"] and "You said" not in got["say"] and "Rosa" not in got["say"]

def test_a_liked_comment_that_fits_gives_you_said_in_the_films_own_words():
    _film(); words = "why not just stay under a roof all day lol"
    got = COM.hole_order(NOW, fetch=lambda vid: [{"id": "c1", "author": "Rosa Vale", "text": words, "likes": 12}])
    assert got["from"] == "comment" and "You said: he could simply stay under a roof all day" in got["say"] and "Rosa" not in got["say"] and "lol" not in got["say"] and words not in got["say"]

def test_it_waits_five_days_and_takes_one_place_a_month():
    _film(days=3); assert COM.hole_order(NOW, fetch=lambda vid: []) is None
    _film("CF2", days=6); got = COM.hole_order(NOW, fetch=lambda vid: []); assert got["hole_of"] == "CF2"
    COM.hole_taken(got, "SH1", NOW); assert COM.hole_order(NOW + dt.timedelta(days=3), fetch=lambda vid: []) is None
    assert COM.hole_order(NOW + dt.timedelta(days=15), fetch=lambda vid: [])["hole_of"] == "CF1"      # February: a new place, the newest film that is five days out

def test_the_hole_takes_a_planned_own_place_and_the_month_plans_the_same(asked, monkeypatch):
    from whatifs import governor as G
    before = G.split(); _film()
    monkeypatch.setattr(ST, "drawer", lambda now=None: None); monkeypatch.setattr(ST, "keep", lambda *a, **k: None)
    from whatifs import storydirect as SD
    monkeypatch.setattr(SD, "directed", lambda st, ep, notes, paper, now=None: (st, notes))
    try: ST.story("SH7", None, NOW, own=True)
    except Exception: pass
    prompts = [p for r, _s, p in asked.log if r == "story_writer"]
    assert prompts and "What if he had known it: he could simply stay under a roof all day?" in prompts[0]
    assert [r for r, _s, _p in asked.log].count("story_writer") == 1      # the hole's place is written once, not twice
    assert any(r.get("id") == NOW.strftime("%Y-%m") for r in ST.rows(COM.HOLE_KIND)) and G.split() == before      # one place of the month's plan, and the month's Shorts and money as they were


def test_the_little_stories_are_asked_beside_the_spine_and_its_fixed_order_stays(tmp_path, setting):
    """The spine's system text stays the one the power law pins (test_powerlaw_27dec); the ask for the three little stories and the hole goes with the words beside it, as DESC_ASK does."""
    from tests.test_powerlaw_27dec import PLAIN_IDEA, PowerWriter, run_with
    from whatifs import direction as DIR
    setting("COMIC_DRAWER", "cutout"); setting("POWER_LAW_ON", "TRUE"); setting("PROMISE_ON", "FALSE")      # as that file's own _drawer
    w = PowerWriter(); run_with(tmp_path, w, PLAIN_IDEA, ep="PW94"); spine = w.by_step("spine")[0]
    assert spine["system"] == DIR.head(CW._system(CW.SPINE)) and CW.PIECES_ASK.strip() in spine["prompt"]
