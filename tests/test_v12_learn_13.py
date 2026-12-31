"""v12 B8 step 13 - miss 311, the comment filter (LAUNCH_SPRINT section 5): nothing bogus, senseless or polluted enters learning. Code drops
(spam, links, short, generic, copies, a burst, off the subject), one author counts once, and a comment can only RAISE a question one of our
numbers answers. The row, its reply, the digest and the vote count stay HEAD's (R1 106). No clock, no randomness."""
import datetime as dt, inspect, json
import pytest
from whatifs import core, community as CM, insights as INS, viewers as VW
from whatifs.core import store, iso
from whatifs.org import learning as LRN, memos as MEM

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
SUBJ = CM.stems("What if the Moon fell into the Pacific ocean")
EP = {"episode_id": "E13", "yt_id": "V13", "title": "What if the Moon fell into the Pacific?", "premise": "the Moon falls into the ocean",
      "slot_et": iso(NOW - dt.timedelta(days=2))}
WEEK = NOW + dt.timedelta(days=7)


@pytest.fixture(autouse=True)
def filter_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE"); core.set_setting("COMMENT_FILTER_ON", "TRUE")


def C(i, author, text, likes=0, at=NOW):
    return {"id": f"c{i}", "author": author, "text": text, "published": iso(at), "likes": likes}


def _why(dropped): return {c["id"]: r for c, r in dropped}


def _points(): return [r for r in store().rows("Docket") if r["kind"] == "point"]


def _process(cs, monkeypatch, ep=EP):
    monkeypatch.setattr(CM, "fetch_comments", lambda vid, n=100: cs)
    monkeypatch.setattr(CM, "now_utc", lambda: NOW)
    return CM.process_comments(ep, {})


def test_a_comment_under_four_words_never_enters_learning():
    kept, dropped = CM.sift([C(1, "Ana", "moon ocean wow"), C(2, "Bo", "\U0001F642 \U0001F642 \U0001F642 \U0001F642 \U0001F642"),
                             C(3, "Cy", "the moon is falling")], SUBJ)
    assert _why(dropped) == {"c1": "too short", "c2": "too short"} and [c["id"] for c in kept] == ["c3"]


def test_the_same_text_under_two_authors_is_dropped():
    cs = [C(1, "Ana", "the moon would boil the ocean"), C(2, "Bo", "The moon would boil the ocean!"), C(3, "Cy", "the moon would freeze the ocean")]
    kept, dropped = CM.sift(cs, SUBJ)
    assert _why(dropped) == {"c1": "the same text under several authors", "c2": "the same text under several authors"}
    assert [c["id"] for c in kept] == ["c3"]


def test_a_comment_off_the_subject_is_dropped():
    kept, dropped = CM.sift([C(1, "Ana", "my cat likes tuna sandwiches a lot"), C(2, "Bo", "the moon would never fit there")], SUBJ)
    assert _why(dropped) == {"c1": "off the subject"} and [c["id"] for c in kept] == ["c2"]


def test_a_comment_about_the_craft_is_never_off_the_subject():
    kept, dropped = CM.sift([C(1, "Ana", "the intro is slow")], SUBJ)
    assert dropped == [] and [c["id"] for c in kept] == ["c1"]


def test_a_burst_of_near_copies_is_quarantined():
    tail = ["now", "honestly", "seriously", "literally", "surely", "truly"]
    cs = [C(i, f"A{i}", f"the moon crashes into the deep ocean tonight and boils {w}", at=NOW + dt.timedelta(minutes=i)) for i, w in enumerate(tail)]
    cs.append(C(9, "G", "the moon crashes into the deep ocean tonight and boils maybe", at=NOW + dt.timedelta(hours=5)))
    kept, dropped = CM.sift(cs, SUBJ)
    assert _why(dropped) == {f"c{i}": "a burst" for i in range(6)} and [c["id"] for c in kept] == ["c9"]


def test_one_author_counts_once():
    cs = [C(i, "Ana", f"the intro is slow {w}") for i, w in enumerate(["really", "truly", "honestly", "sadly", "again", "today"])]
    kept, dropped = CM.sift(cs, SUBJ)
    assert dropped == [] and [c["id"] for c in kept] == ["c0"]
    assert CM.points(cs, 6, "V13", WEEK, now=NOW) == [] and _points() == []


def test_a_point_needs_five_authors_or_many_likes():
    four = [C(i, f"A{i}", "the intro is slow") for i in range(4)]
    assert CM.points(four, 10, "V1", WEEK, now=NOW) == [] and _points() == []
    assert CM.points(four + [C(4, "A4", "slow start honestly")], 10, "V2", WEEK, now=NOW) == ["slow_start"]
    assert CM.points([C(5, "Bo", "the intro is too slow", likes=30)], 10, "V3", WEEK, now=NOW) == ["slow_start"]
    assert sorted(r["ref"] for r in _points()) == ["V2:slow_start", "V3:slow_start"]
    assert all(r["metric"] == "ret30" and r["direction"] == "down" and r["reading"] == "point" for r in _points())
    assert CM.points([C(i, f"A{i}", "the intro is slow") for i in range(5)], 400, "V4", WEEK, now=NOW) == []       # 2% of 400 commenters = 8


def _heard(me, others=(60,) * 5):
    store().append("Analytics", [{"yt_id": "V1", "ret30": me}] + [{"yt_id": f"O{i}", "ret30": v} for i, v in enumerate(others)])
    CM.points([C(i, f"A{i}", "the intro is slow") for i in range(5)], 10, "V1", WEEK, now=NOW)
    return LRN.hear(_points()[0], store(), NOW + dt.timedelta(days=8))


def test_a_point_the_curve_does_not_bear_out_tells_nobody(monkeypatch):
    told = []; monkeypatch.setattr(LRN, "tell", lambda *a, **k: told.append(a)); monkeypatch.setattr(MEM, "write", lambda *a, **k: told.append(a))
    row = _heard(70)
    assert row["verdict"] == "failed" and float(row["value"]) == 70 and float(row["base"]) == 60 and row["n"] == 5
    LRN.MOVERS["point"](row, store(), NOW + dt.timedelta(days=8))
    assert told == []


def test_a_held_point_reaches_the_writers_as_a_question(monkeypatch):
    told = []; monkeypatch.setattr(LRN, "tell", lambda case, to, st=None, now=None, word="": told.append((case["ref"], to)))
    row = _heard(50)
    assert row["verdict"] == "held"
    LRN.MOVERS["point"](row, store(), NOW + dt.timedelta(days=8))
    assert told == [("V1:slow_start", ["D4", "D1"])]
    store().append("Comment_Queue", [{"comment_id": "q1", "sift": ""}, {"comment_id": "q2", "sift": "too short"}])
    assert "comments kept 1, raised a point 1" in LRN.summary(store(), NOW)


def test_the_vote_count_is_unchanged(monkeypatch):
    cs = [C(1, "Ana", "GUILTY"), C(2, "Bo", "not guilty!!"), C(3, "Cy", "B"), C(4, "Dee", "guilty, the moon wins")]
    assert _process(cs, monkeypatch) == CM.tally(cs) == {"guilty": 2, "not_guilty": 1, "A": 0, "B": 1, "C": 0}
    assert {r["comment_id"]: r["sift"] for r in store().rows("Comment_Queue")}["c1"] == "too short"


def test_switched_off_comments_are_heads(monkeypatch):
    core.set_setting("COMMENT_FILTER_ON", "FALSE")
    _process([C(i, f"A{i}", "the intro is slow") for i in range(6)] + [C(9, "Bo", "lol")], monkeypatch)
    q = store().rows("Comment_Queue")
    assert len(q) == 7 and all(r.get("sift", "") == "" for r in q) and _points() == []


def test_a_dropped_comment_keeps_heads_reply_and_digest(monkeypatch):
    sent = []; monkeypatch.setattr(CM.NT, "mail", lambda *a, **k: sent.append(a))
    core.set_setting("COMMENT_DIGEST_WEEK", "")
    _process([C(1, "Ana", "GUILTY. pillows can't"), C(2, "Bo", "how high? why?")], monkeypatch)
    q = {r["comment_id"]: r for r in store().rows("Comment_Queue")}
    assert q["c1"]["kind"] == "prediction" and q["c1"]["text"] == "GUILTY. pillows can't" and q["c1"]["draft"] and q["c1"]["sift"] == "too short"
    assert q["c2"]["kind"] == "question" and q["c2"]["text"] == "how high? why?" and q["c2"]["sift"] == "too short"
    assert CM.weekly_digest() and "how high? why?" in sent[0][2]


def test_no_model_is_handed_a_dropped_comment(monkeypatch):
    store().append("Comment_Queue", [{"comment_id": "m1", "text": "what if the moon turned to jelly overnight?", "kind": "feedback", "sift": "a burst"},
                                     {"comment_id": "m2", "text": "what if the sea turned to jelly overnight?", "kind": "feedback", "sift": ""}])
    assert [c["comment_id"] for c in INS.mine_candidates(known=())] == ["m2"]
    core.set_setting("VIEWER_QUESTIONS_ON", "TRUE"); monkeypatch.setattr(VW, "now_utc", lambda: NOW)
    store().append("Episodes", [dict(EP)])
    monkeypatch.setattr(VW, "_comments", lambda vid: [C(1, "Ana", "what if the moon got rings, see coolsite.com/x"), C(2, "Bo", "What if the Moon had rings like Saturn?")])
    assert VW.collect() == 1 and [r["comment_id"] for r in store().rows("Viewer_Questions")] == ["c2"]
    assert "CM.sift(" in inspect.getsource(VW.collect) and 'r.get("sift")' in inspect.getsource(INS.mine_candidates)
    assert 'and not r.get("sift")' in inspect.getsource(INS)          # the AI reply drafts (COMMENT_AI_DRAFTS_ON) skip a dropped question too


def test_a_comment_with_a_link_is_dropped():
    kept, dropped = CM.sift([C(1, "Ana", "sub to my channel for more moon facts"), C(2, "Bo", "check out my moon video please")], SUBJ)
    assert _why(dropped) == {"c1": "a link or self-promotion", "c2": "a link or self-promotion"} and kept == []


def test_a_sentence_typed_without_a_space_is_not_a_link():
    for t in ("great video.in my view the hook is slow", "thanks.me too", "I would sub to you if the music were lower"):
        assert not CM.LINK.search(t), t
    for t in ("coolsite.com", "visit coolsite.in/abc", "www.x.in", "sub to my channel"):
        assert CM.LINK.search(t), t


def test_a_late_point_is_filed_with_a_day_ahead():
    five = [C(i, f"A{i}", "the intro is slow") for i in range(5)]
    assert CM.points(five, 10, "V1", NOW - dt.timedelta(days=13), now=NOW) == ["slow_start"]
    assert _points()[0]["due"] == iso(NOW + dt.timedelta(days=3))
    assert CM.points(five, 10, "V2", NOW + dt.timedelta(days=6), now=NOW) == ["slow_start"] and _points()[1]["due"] == iso(NOW + dt.timedelta(days=6))


def test_a_sound_point_reaches_d7_once_as_a_question():
    CM.points([C(i, f"A{i}", "the music is too loud") for i in range(5)], 10, "V1", WEEK, now=NOW)
    case = _points()[0]
    assert case["reading"] == "none"
    row = LRN.hear(LRN.hear(case, store(), NOW + dt.timedelta(days=8)), store(), NOW + dt.timedelta(days=30))
    assert row["verdict"] == "unanswered"
    for _ in range(2): LRN.MOVERS["point"](row, store(), NOW + dt.timedelta(days=30))
    ms = [m for m in MEM.rows(store()) if str(m.get("dedupe_key") or "").startswith("point|sound|")]
    to = ms[0]["to_depts"] if ms else None
    to = json.loads(to) if isinstance(to, str) and to.startswith("[") else (to if isinstance(to, list) else str(to).split(","))
    assert len(ms) == 1 and to == ["D1"] and str(ms[0]["subject"]).startswith("FOR D7 (voice and sound):")


def test_no_palace_item_is_born_from_a_comment():
    """B8 step 13 point 6, rule 7 (RULINGS_U3f 2): met by structure - no Palace, Librarian or learning code reads a comment; a comment's only door is POINTS,
    a case that our own number answers."""
    from whatifs.org import palace as PAL, librarian as LIB
    for mod in (PAL, LIB, LRN):
        src = inspect.getsource(mod)
        for word in ("Comment_Queue", "Viewer_Questions", "fetch_comments(", "mine_candidates("):
            assert word not in src, (mod.__name__, word)


def test_a_new_premise_off_the_subject_reaches_the_premise_doors(monkeypatch):
    """RULINGS_U3f 3: the premise doors take a comment whose ONLY fault is "off the subject"; every other drop holds, and a brigade stays a burst."""
    store().append("Comment_Queue", [{"comment_id": "p1", "text": "what if the sun went out for a whole week?", "kind": "feedback", "sift": "off the subject"},
                                     {"comment_id": "p2", "text": "what if the sun went dark for one whole month?", "kind": "feedback", "sift": "a burst"}])
    assert [c["comment_id"] for c in INS.mine_candidates(known=())] == ["p1"]                                        # leg 1
    core.set_setting("VIEWER_QUESTIONS_ON", "TRUE"); monkeypatch.setattr(VW, "now_utc", lambda: NOW)
    store().append("Episodes", [dict(EP)])
    monkeypatch.setattr(VW, "_comments", lambda vid: [C(1, "Ana", "What if the Sun went out for a week?"), C(2, "Bo", "what if the sun went out, see coolsite.com/x")])
    assert VW.collect() == 1 and [r["comment_id"] for r in store().rows("Viewer_Questions")] == ["c1"]               # leg 2
    cs = [C(i, f"A{i}", f"what if the sun went out for a whole week {w}", at=NOW + dt.timedelta(minutes=i))
          for i, w in enumerate(["now", "honestly", "seriously", "literally", "surely", "truly"])]
    kept, dropped = CM.sift(cs, SUBJ)
    assert kept == [] and set(_why(dropped).values()) == {"a burst"}                                                   # leg 3


def test_learning_reads_only_a_count_of_comments():
    """RULINGS_U3j 3 (rule 7): learning reaches the comments only through community.kept_count, and that returns a number - never a comment's text."""
    import inspect, re
    from whatifs.org import learning as LRN
    from whatifs import community as CM
    assert set(re.findall(r"\bCM\.(\w+)", inspect.getsource(LRN))) <= {"kept_count"}
    class _St:
        def rows(self, tab):
            return [{"comment_id": "c1", "text": "make it for kids"}, {"comment_id": "c2", "text": "spam", "sift": "spam"}, {"text": "no id"}] if tab == "Comment_Queue" else []
    n = CM.kept_count(_St())
    assert type(n) is int and n == 1, n
