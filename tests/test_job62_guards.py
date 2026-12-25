"""JOB 62 part 8, TWO GUARDS: no word of the old show's look and no danger word reaches the orders of a story film (what its pictures, sheets and clips are bought with). Each guard is
seen red once, on a planted word. The old look: the show's style words (anim.ART_STYLE_WORDS, anim.AVOID) and its cast and court; a danger word: what a story's picture may never carry
(storyshort.UNSAFE_PICTURE) and what pulls the advertisers' limits (packaging.AD_HARD). Fake mode, the real bought maker before an offline seller: no keys, no money."""
import re
import pytest
from whatifs import anim as AN, packaging as PK, storypics as SP, storyshort as ST
from tests.test_steady_24dec import shop      # noqa: F401 - fixture
from tests.test_story_pics import eye, first      # noqa: F401 - fixture

_STYLE = ("stop-motion", "puppet", "diorama", "toybox", "graphic-novel", "graphic novel", "ink lines", "aged brass", "painted wood", "felt, clay", "photographic realism", "glossy plastic", "realistic human skin")      # the phrases of anim.ART_STYLE_WORDS and anim.AVOID (their single words are everyday English: "she felt")
OLD_LOOK = re.compile(r"\b(?:" + "|".join(map(re.escape, _STYLE)) + r"|Vale|Grimm|Nana Rosa|Archivist|Reality\s+on\s+Trial|courtroom|jury)\b", re.I)

def test_the_old_looks_phrases_are_the_shows_own():
    assert all(any(p.lower() in v.lower() for v in list(AN.ART_STYLE_WORDS.values()) + [AN.AVOID]) for p in _STYLE if p not in ("toybox", "graphic novel"))

def old_look(text): return sorted({m.group(0).lower() for m in OLD_LOOK.finditer(text)})
def danger(text): return sorted({m.group(0).lower() for rx in (ST.UNSAFE_PICTURE, PK.AD_HARD) for m in rx.finditer(text)})

@pytest.fixture
def orders(shop, monkeypatch):
    said, real = [], SP.StandIn._buy
    monkeypatch.setattr(SP.StandIn, "_buy", lambda self, kind, key, words, ext, start=None, refs=(), p=None: (said.append(words), real(self, kind, key, words, ext, start, refs, p))[1])
    def go(st, day=1): said.clear(); shop(st, day); return list(said)
    return go

def test_no_old_look_word_and_no_danger_word_reaches_a_story_films_orders(orders):
    for i in range(5):
        said = orders(first(i), day=i + 1); assert said, i
        assert [(old_look(w), danger(w)) for w in said if old_look(w) or danger(w)] == [], (first(i)["title"], i)

def test_each_guard_is_seen_red_once_with_a_planted_word(orders, monkeypatch):
    monkeypatch.setattr(SP, "STYLE", SP.STYLE + " A stop-motion puppet diorama of felt and clay.")
    said = orders(first(0), day=7); assert any(old_look(w) for w in said)
    st = first(1); ST.shots(st)[0]["start"] += " A knife lies in the blood on the table."
    said = orders(st, day=8); assert any(danger(w) for w in said)
