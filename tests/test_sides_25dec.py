"""25 Dec 2026, LEFT STAYS LEFT: in a leap a clip maker put the one orange sock on the other foot and the cup in the other hand; told what stays on its side, and what the figure goes on doing after the deed, it brought the leap whole. The order
says so, the look at a clip asks for it, and what was paid under the older words is not bought again. Stand-in makers and eyes only: no key, no network, no money."""
import copy
import pytest
from whatifs import samplekinds as SK, storypics as SP, storyshort as ST
from tests.test_checker_24dec import NO, YES, looks, shop      # noqa: F401 - fixtures
from tests.test_paid_24dec import _asked, eye, first, pics      # noqa: F401 - fixtures
from tests.test_shoes_24dec import as_shipped, tale      # noqa: F401 - fixture
from tests.test_story_pics import _pic, fine

HOP = 4      # the shoe story's hop past her desk
SEC = lambda st: [2.0] * len(ST.shots(st))
def shot(**k):
    """The young man of the shoe story in one shot that says what the test needs."""
    st = copy.deepcopy(tale("shoes")); x = ST.shots(st)[HOP - 1]; x.update({"figures": ["YOU"], "start": "The young man stands whole before us in his BROWN shoe and his ORANGE sock.", "act": "He jumps over a puddle.", "end": "He stands on the other side.", "camera": "from the front, still", **k}); return st


@pytest.fixture
def cheap(monkeypatch):
    """What the code lays together, moves or colours by itself is no part of this and takes minutes: an empty file stands for it."""
    from whatifs import storycut as CUT, storygrade as GRADE, storylayer as LAY, storytake as TK
    put = lambda out: open(out, "wb").write(b"code") and out
    monkeypatch.setattr(LAY, "film", lambda y, ground, secs, planned, out, *a, **k: put(out)); monkeypatch.setattr(TK, "taken", lambda x, src, pic, out, *a, **k: put(out)); monkeypatch.setattr(TK, "length", lambda p: 9.0)
    monkeypatch.setattr(GRADE, "film", lambda *a, **k: None); monkeypatch.setattr(CUT, "shown", lambda st, k, src, secs, planned, out, *a, **q: put(out)); monkeypatch.setattr(SP, "_dressed", lambda st, k, clip, *a: clip)


# ------------------------------------------------------------------ the order
def test_the_hop_says_what_stays_and_what_goes_on_inside_what_its_maker_takes():
    st = tale("shoes"); w, o = SP.clip_words(st, HOP), SP.clip_order(st, HOP); most = SK.text_most(SP.StandIn.CLIPS[0])
    assert "Nobody turns round; sock and shoe each stay on the same foot; each hand keeps what it holds. To the end everybody breathes, blinks, looks." in o and "same foot" not in w
    assert o.startswith(w.split(SP.BEGINS)[0]) and len(o) + len(" The whole action is done by second 4.5.") <= most and "two arms and two hands" in o      # what happens is not touched; what every clip hears is said shorter

def test_no_order_of_any_story_is_longer_than_its_maker_takes_and_none_loses_a_word_of_what_happens():
    for st in ST.first_list():
        for k in ST.filmed(st):
            w, o = SP.clip_words(st, k), SP.clip_order(st, k); assert o.isascii() and len(o) <= max(0 if SP.follow(st, k) else len(w), SK.text_most(SP.StandIn.CLIPS[0]) - SP.DONE_BY) and (SP.follow(st, k) or o.startswith(w.split(SP.BEGINS)[0]) and all(t in o for t in (SP.stays(st, k), SP.goes_on(st, k)))), (st["id"], k)      # a clip that others go on with: tests/test_cliporder_25dec.py

def test_only_what_is_in_the_picture_and_worn_on_one_side_is_named():
    assert "same foot" not in SP.stays(shot(start="His face fills the picture."), HOP) and SP._worn_on_one_side({"words": "black ankle boots, a watch on his left wrist. A handbag on one arm, buckled shoes"}) == ["watch"]
    st = shot(start="He stands whole before us."); next(f for f in st["figures"] if f["id"] == "YOU")["sign"] = "a red watch on his left wrist"; assert SP.stays(st, HOP) == "Nobody turns round; the watch stays on the same hand."
    assert SP._worn_on_one_side({"words": "On his right foot one BROWN leather shoe; on his left foot no shoe at all, only an ORANGE knitted sock."}) == ["shoe", "sock"]      # his own words, in every story that names no sign
    assert "foot" not in SP.stays(shot(wears="a pajama"), HOP) and SP.stays(shot(figures=[]), HOP) == SP.goes_on(shot(figures=[]), HOP) == ""

@pytest.mark.parametrize("x, gone", [({"act": "He turns round to the door."}, "turns round"), ({"act": "He spins once."}, "turns round"), ({"start": "He stands whole, a cup in his right hand.", "act": "He passes the cup to his left hand."}, "each hand"),
                                     ({"start": "He holds a cup, whole.", "end": "The cup stands on the table, he has set the cup down."}, "each hand"), ({"act": "He pulls the sock off."}, "same foot"), ({"start": "He stands whole; she holds the brown shoe behind her back."}, "same foot")])
def test_what_the_scene_wants_otherwise_is_not_forbidden(x, gone): assert gone not in SP.stays(shot(**x), HOP)

def test_a_held_thing_keeps_its_hand():
    for start in ("He stands there, a white cup in his right hand.", "He holds a white cup."): assert "each hand keeps what it holds" in SP.stays(shot(start=start), HOP)
    assert "each hand" not in SP.stays(shot(), HOP) and "each hand" in SP.stays(shot(start="A cup in his hand.", act="He takes one careful step; his face never changes."), HOP)

@pytest.mark.parametrize("x, on", [({}, True), ({"end": "He runs on and on."}, False), ({"end": "Paper flies through the air."}, False), ({"act": "He stands frozen."}, False), ({"act": "He hangs there and holds still."}, False), ({"end": "He lies there asleep."}, False), ({"part": "one foot"}, False)])
def test_the_end_goes_on_unless_it_moves_already_or_is_held_still_on_purpose(x, on): assert SP.goes_on(shot(**x), HOP) == ("To the end the young man breathes, blinks, looks." if on else "")


# ------------------------------------------------------------------ what is paid stays paid
def _kept(st, tmp_path, ep="SHST"): SP.save(st, ep, str(tmp_path / "wd")); d = tmp_path / "again"; d.mkdir(); SP.back(st, str(d)); return SP.paid(st, SEC(st), str(d)), str(d)

@pytest.mark.parametrize("older", [True, False])
def test_the_paid_pieces_of_the_shoes_still_fit_and_nothing_is_bought_again(pics, eye, cheap, tmp_path, older):
    """older: ordered with the words of 24 Dec (their very letters are frozen in tests/test_cut_24dec.py); else ordered with the new ones, and it is they that go out."""
    st = tale("shoes"); film = ST.filmed(st); m = pytest.MonkeyPatch()
    try:
        if older: m.setattr(SP, "clip_order", SP.clip_words)
        by, go = pics(st); go()
    finally: m.undo()
    out = {w[0]: w[1] for m in by for what, want in m.asked if what == "clips" for w in want}; assert out[HOP] == (SP.clip_words if older else SP.clip_order)(st, HOP) and SP.clip_order(st, HOP) != SP.clip_words(st, HOP)
    (had, clips), wd = _kept(st, tmp_path); assert set(had) == set(ST.pictures(st)) and set(film) <= set(clips)
    if older: by, _go = pics(st); SP.make(st, SEC(st), "SHS2", wd); assert not _asked(by, "pictures") and not set(_asked(by, "clips")) & set(film)


# ------------------------------------------------------------------ the look
def _look(st, k, path, looks, tmp_path): looks.st = st; return SP.look(path, st, k, _pic(tmp_path / "s.png", 5), "SHST")

def swapped(moment=9): return fine(faults=[{"kind": "swapped", "what": "the orange sock is on the other foot", "moment": moment}])

def test_a_clip_is_asked_for_it_and_a_picture_or_a_clip_of_nobody_is_not(shop, looks, tmp_path):
    st = tale("shoes"); none = shot(figures=[]); p = _pic(tmp_path / "a.png"); looks.pics = {HOP: [swapped()]}
    for s, path in ((st, "c.mp4"), (st, p), (none, "c.mp4")): _look(s, HOP, path, looks, tmp_path)
    a, b, c = (q for w, q, _s in looks.asked if w == "first"); assert "swapped, " in a and SP.SWAPPED in a and "openly from hand to hand" in a and "turned round" in a and "swapped" not in b + c
    looks.st = st; assert SP.look(p, st, HOP, None, "SHST")["faults"] == []      # what it was not asked is not counted

def test_it_is_no_hard_fault_and_counts_only_after_a_second_look_that_sees_the_first_moment_too(shop, looks, tmp_path):
    st = tale("shoes"); looks.first = {HOP: [swapped()]}; looks.second = YES; said = _look(st, HOP, "c.mp4", looks, tmp_path); assert said["faults"] == SP._early(said) == [("swapped", "the orange sock is on the other foot")] and SP.hard(said) == []
    (_a, _p, one), (_b, ask, two) = looks.asked; assert two == one and "in their order" in ask and SP.SWAPPED in ask and "Hold every moment against the first one." in ask      # every moment, never three alone: the change is seen only beside the first
    looks.second = NO; assert _look(st, HOP, "c.mp4", looks, tmp_path)["faults"] == []

def test_the_second_look_at_another_fault_is_as_it_was(shop, looks, tmp_path):
    st = tale("shoes"); looks.first = {HOP: [fine(faults=[{"kind": "leg", "what": "a third leg", "moment": 9}])]}; looks.second = YES; _look(st, HOP, "c.mp4", looks, tmp_path); _w, ask, size = looks.asked[1]; assert len(size) == 4 and "swapped" not in ask

def test_a_swapped_clip_is_made_again(shop, looks, cheap):
    st = first(); a = next(k for k in reversed(ST.filmed(st)) if ST.shots(st)[k - 1]["figures"]); looks.first = {a: [swapped(), fine()]}; looks.second = YES; r = shop(st); assert shop.clips.count(a) == 2 and a not in r["stood_in"]

@pytest.mark.parametrize("second, kept", [([("swapped", 9), ("still", 1)], 0), ([("still", 1)], 1)], ids=["the first try is better", "the second try is better"])
def test_no_film_is_held_for_a_sock_the_better_of_two_tries_is_kept_with_a_note(shop, looks, cheap, second, kept):
    """25 Dec 2026: still swapped after its second try, in the first shot and in every other one: a still figure costs more viewers than a sock."""
    st = first(); film = [k for k in ST.filmed(st) if ST.shots(st)[k - 1]["figures"]]; assert len(film) > SP.SPARED; two = fine(faults=[{"kind": a, "what": "it", "moment": m} for a, m in second])
    looks.first = {k: [swapped(), two] for k in film}; looks.second = YES; r = shop(st)
    twice = [k for k in film if shop.clips.count(k) == 2]; assert twice[0] == film[0] == 1 and len(twice) < len(film)      # as many as the film's money carries, the first shot before the others; what it does not carry keeps its first try
    assert r["stood_in"] == [] and {k: r["soft"][k] for k in film} == {k: ["still"] if kept and k in twice else ["swapped"] for k in film}
