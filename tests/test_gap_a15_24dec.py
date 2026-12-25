"""GAP A, row 15 (24 Dec 2026): a film has one length wherever the writer reads of it. First it was that of our own sixteen (45 to 48 s); since RULES_CHECK_FILMS, row 27: as long as the story needs; since the first directed films (35 and 37 s): as long as it holds, 32 to 46 s asked for, held under 26 and over 59.5.
Fake mode, no keys."""
import re
from whatifs import storyshort as ST
from whatifs.storyshort import first_list as SHIPPED
from tests.test_story_write import raw

LENGTH = re.compile(r"\b(\d\d(?:\.\d)?)(?: to (\d\d(?:\.\d)?))? seconds")

def test_the_book_and_the_form_name_one_length():
    lo, hi = ST.AIM_S; want = f"{lo:g} to {hi:g} seconds"; assert (lo, hi) == (32, 46) and ST.LEN_S == (28.0, 59.5) and ST.HOLD_S == (26.0, 66.0) and ST.WORDS_S == (65, 112)
    assert f'You write "What if" Shorts, as long as the story holds, {want}; what does not change anything is cut.' in ST.book() and "what does not change anything is cut" in ST.form() and f"{want} in all" in " ".join(ST.form().split())
    said = {(a, b) for a, b in LENGTH.findall(ST._file("STORY_BRAIN.md") + ST.form()) if float(b or a) >= 30}; assert said == {(f"{lo:g}", f"{hi:g}")}, said

def test_our_own_eighteen_lie_in_it():
    secs = [ST.seconds(st) for st in SHIPPED()]; assert len(secs) == 18 and all(ST.LEN_S[0] <= s <= ST.LEN_S[1] for s in secs)

def test_a_story_that_is_too_long_is_told_the_same_wall_and_a_short_one_is_a_note(monkeypatch):
    st = ST.read(raw()); monkeypatch.setattr(ST, "seconds", lambda st: 70.0); assert any("59.5 is the most" in say for say in ST.broken(ST.faults(st)))
    monkeypatch.setattr(ST, "seconds", lambda st: 27.0); f = ST.faults(st); assert "short" in [c for c, _s in f] and ST.broken(f) == []
    monkeypatch.setattr(ST, "seconds", lambda st: 25.9); assert any("28 is the least" in say for say in ST.broken(ST.faults(st)))
    monkeypatch.setattr(ST, "seconds", lambda st: 32.0); assert not {"short", "length", "long"} & {c for c, _s in ST.faults(st)}

def test_one_pace_is_asked_for_and_counted():
    f = " ".join(ST.form().split()); lo, hi = ST.PACE; assert f"{lo:g} to {hi:g} words a second while somebody speaks" in f and f"{lo:g} to {hi:g} words a second while somebody speaks" in ST.book() and "over the whole film" not in f and "spoken words" not in f and lo <= ST.WPS <= hi
