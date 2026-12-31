"""25 Dec 2026, THE SECOND DEED: a shot that goes on with an earlier one's clip ("on") had its deed in no order: the maker was told the first shot alone, and FLOAT's son who rises to his father was never asked for. The order names every deed of the
clip, in its order, with the last one's end alone, inside what its maker takes; both looks at the clip know them, and a clip nobody goes on with is asked for and looked at letter for letter as before. No key, no network, no money."""
import copy
import re
import pytest
from whatifs import samplekinds as SK, storypics as SP, storyshort as ST
from tests.test_checker_24dec import YES, looks, shop      # noqa: F401 - fixtures
from tests.test_shoes_24dec import as_shipped, tale      # noqa: F401 - fixture
from tests.test_sides_25dec import HOP, shot
from tests.test_story_pics import _pic, fine

MOST = SK.text_most(SP.StandIn.CLIPS[0]) - SP.DONE_BY


def said(t):
    """A deed as an order says it."""
    t = SP._stop(t[:1].upper() + t[1:])
    for rx, say in SP.CLIP_SAYS: t = rx.sub(say, t)
    return t

def clips(st): return [(k, on) for k in ST.filmed(st) if (on := [j for j in range(k + 1, len(ST.shots(st)) + 1) if ST.shots(st)[j - 1].get("take") == "on" and ST.owner(st, j) == k])]

def two(*more, **first):
    """The shoe story, whose hop is followed by shots that go on with its clip."""
    st = shot(**first); b = next(b for b in st["beats"] if ST.shots(st)[HOP - 1] in b["shots"]); at = b["shots"].index(ST.shots(st)[HOP - 1])
    b["shots"][at + 1:at + 1] = [{**{k: v for k, v in copy.deepcopy(b["shots"][at]).items() if k not in ("hero", "take", "same")}, "hero": False, "same": HOP, "take": "on", "seconds": 1.0, **m} for m in more]; return st


# ------------------------------------------------------------------ the order
@pytest.mark.parametrize("name", ["float", "stop-time", "invisible", "every other story"])
def test_every_deed_of_a_clip_is_in_its_order_whole_and_only_the_last_end_is_the_end(name):
    named = ("float", "stop-time", "invisible"); seen = 0
    for st in ST.first_list():
        if not (st["id"] == name or name not in named and st["id"] not in named): continue
        for k, on in clips(st):
            seen += 1; o, ln = SP.clip_order(st, k), ST.shots(st); parts = o.split(" At the end: ")[0].split(" Then: ")
            here = {i for j in (k, *on) for i in ln[j - 1]["figures"]}; gone = [f["who"].split(",")[0] for f in st["figures"] if f["id"] not in here]      # whose voice is spoken of and who is not in the picture is not named: the deed beside it stays
            acts = [re.sub(rf"\b(?:{'|'.join(map(re.escape, gone))})'s (?=(?:\w+ )?voice\b)", "a ", ln[j - 1]["act"], flags=re.I) if gone else ln[j - 1]["act"] for j in (k, *on)]; all_ = [said(t) for t in acts]
            if parts != all_:      # too long with every word: the reasons alone are gone ("..., so "), and every part that is seen stands in its order
                assert len(o) + len(" Then: ".join(all_)) - len(" Then: ".join(parts)) > MOST and len(parts) == len(all_), (st["id"], k, o)
                for act, p in zip(acts, parts): assert all(said(t.split(", so ")[-1]).rstrip(".").lower() in p.lower() for t in re.split(r"[;.] (?:then )?", act) if t), (st["id"], k, p)
            assert " At the end: " in o and o.count("At the end:") == 1 and said(ln[on[-1] - 1]["end"]) in o.split("At the end: ")[1] and len(o) <= MOST and o.isascii(), (st["id"], k, len(o), o)
            assert said(ln[k - 1]["end"]) not in o and ("two arms and two hands" in o or "the animal keeps its four legs" in o) or not ln[k - 1]["figures"], (st["id"], k)
    assert seen >= 2

def test_a_reason_goes_first_where_what_stays_still_tells_who_moves():
    """"The boss's voice comes out of the young man, so his hand flies up" without its reason follows a sentence about the boss: the wrong man's hand would fly."""
    his, bus = "The boss's voice comes out of him, so his left hand flies up.", "The bus skids, so it runs into the rail."
    assert SP._less([his, bus]) == [his, "it runs into the rail."] and SP._less([his]) == ["his left hand flies up."]      # the last way out, before anything that is seen is lost
    st = next(s for s in ST.first_list() if s["id"] == "voices"); o = SP.clip_order(st, 1)
    assert "Then: The young man's left hand flies up and covers his mouth" in o and "the boss's glasses jump off his nose" in o and "The boss's arms pump up and down" in SP.clip_order(st, 3)

def test_what_a_later_deed_wants_is_not_forbidden_by_what_every_clip_hears():
    held = {"start": "The young man stands whole before us, a cup in his right hand.", "act": "He listens.", "end": "He still listens."}; o = SP.clip_order(two({"act": "He nods.", "end": "He looks at us."}, **held), HOP)
    assert "Nobody turns round" in o and "each hand keeps what it holds" in o and "nobody and nothing comes in from the edges" in o and o.index("Then: He nods.") < o.index("At the end: He looks at us.") < o.index("To the end the young man breathes")
    assert "Nobody turns round" not in (o := SP.clip_order(two({"act": "He turns to the door."}, **held), HOP)) and "each hand keeps" in o
    assert "each hand keeps" not in SP.clip_order(two({"act": "He drops the cup."}, **held), HOP) and "comes in from the edges" not in SP.clip_order(two({"act": "A bus slides into the rail."}, **held), HOP)

@pytest.mark.parametrize("end", ["One jerk has pulled him up out of the picture.", "The chair is empty."])
def test_nobody_is_told_to_breathe_to_the_end_who_is_gone_by_then(end): assert "To the end" not in SP.clip_order(two({"act": "One more jerk pulls him up.", "end": end}), HOP)

@pytest.mark.parametrize("tail, least", [("", 1), (", and then he looks round at all of them once more, waves with both hands above his head, bows as deep as he can, picks up his hat and puts it on again the wrong way round", 3)], ids=["the reasons go", "then the last parts go"])
def test_three_deeds_that_are_too_long_are_said_shorter_and_none_is_lost_or_cut_in_the_middle(tail, least):
    deed = lambda who: f"The reason for it is a long one that takes up more than half of the line by itself and says nothing one sees, so {who} jumps over the wide blue puddle, both arms stretched out far to the sides, the scarf flying behind, and lands on one foot, wobbling, with a wide grin{tail}."
    st = two({"act": deed("the dog"), "end": "The dog has landed."}, {"act": deed("the cat"), "end": "The cat has landed."}, act=deed("the hen"), end="The hen has landed."); o = SP.clip_order(st, HOP); parts = o.split(" At the end: ")[0].split(" Then: ")
    assert len(o) <= MOST and len(parts) == 3 and o.count("At the end:") == 1 and "The cat has landed." in o and "keep" in o and sum(p != deed(w) for w, p in zip(("the hen", "the dog", "the cat"), parts)) >= least
    for who, p in zip(("the hen", "the dog", "the cat"), parts): assert p[:1].isupper() and f"{who} jumps over the wide blue puddle" in p[:1].lower() + p[1:] and re.search(re.escape(p[1:-1]) + r"[,.;]", deed(who)), p      # a part of the sentence as it was written, up to a comma or its end

def test_a_clip_nobody_goes_on_with_is_ordered_letter_for_letter_as_before():
    def older(st, k):
        w = SP.clip_words(st, k); side, on = SP.stays(st, k), SP.goes_on(st, k)
        for more in dict.fromkeys((" ".join(t for t in (side, on) if t), side, on)):
            t = w.replace(SP.BEGINS, f"{more} {SP.BEGINS}", 1) if more else w
            for long, short in SP.SHORTER: t = t if len(t) <= MOST else t.replace(long, short)
            if more and len(t) <= MOST: return t
        return w
    n = 0
    for st in ST.first_list():
        carried = [k for k, _on in clips(st)]
        for k in ST.filmed(st):
            if k not in carried: n += 1; assert SP.clip_order(st, k) == older(st, k), (st["id"], k)
    assert n >= 20

def test_somebody_who_comes_in_with_a_later_deed_is_named(): st = two({"act": "The young woman takes his hand.", "figures": ["YOU", "MAYA"]}); assert any(f["id"] == "MAYA" and "young woman" in f["who"] for f in st["figures"]) and "Then: The young woman takes his hand." in SP.clip_order(st, HOP) and "young woman" not in SP.clip_words(st, HOP)


# ------------------------------------------------------------------ the looks
def _asks(st, path, looks, tmp_path):
    looks.st, looks.first, looks.second, looks.asked[:] = st, {HOP: [fine(faults=[{"kind": "missing_person", "what": "the young man is gone", "moment": 9}])]}, YES, []; SP.look(path, st, HOP, _pic(tmp_path / "s.png", 5), "SHST"); return [q for _w, q, _s in looks.asked]

def test_both_looks_at_a_clip_know_what_comes_after_its_first_scene(shop, looks, tmp_path):
    st = two({"act": "One more jerk pulls him up out of the picture.", "end": "He is out of the picture."}, {"act": "The \"cup\" falls.", "end": "The cup lies there."}); asks = _asks(st, "c.mp4", looks, tmp_path); assert len(asks) == 2
    for q in asks: assert "One more jerk pulls him up out of the picture. He is out of the picture. Then: The 'cup' falls. The cup lies there." in q and "rightly missing from then on" in q and f'"{ST.seen(ST.shots(st)[HOP - 1])}"' in q or "What the scene wants" in q and "rightly missing" in q

def test_a_clip_nobody_goes_on_with_and_every_picture_are_looked_at_letter_for_letter_as_before(shop, looks, tmp_path, monkeypatch):
    more = {"act": "One more jerk pulls him up out of the picture.", "end": "He is out of the picture."}; p = _pic(tmp_path / "a.png"); alone, with_ = _asks(shot(), "c.mp4", looks, tmp_path), _asks(two(more), "c.mp4", looks, tmp_path); line = SP._goes_with(two(more), HOP)
    assert len(alone) == 2 and line.endswith("\n") and [q.replace(line, "") for q in with_] == alone != with_ and SP._goes_with(shot(), HOP) == ""      # taken out again it is the old question, letter for letter
    looks.pics = {HOP: [fine()]}; assert line not in "".join(_asks(two(more), p, looks, tmp_path))
