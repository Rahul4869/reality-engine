"""Typed YouTube search terms (tab Search_Terms) folded into a story Short's tags and last description line (whatifs/seo.py). Offline, fake mode."""
import json
import pytest
from whatifs import core, publicdoor as DOOR, release as REL, seo as SEO
STOP = {"id": "SHSTOP", "kind": "short", "slate": "story:time", "title": "What If You Could Stop Time For A Day?", "script": "You can stop time. Your tea hangs in the air."}
GF = {"id": "SHGF", "kind": "short", "slate": "story:gf", "title": "What If Your Girlfriend Could Feel Everything You Feel?", "script": "Your girlfriend can feel everything you feel. You smile and her cheeks go warm."}
SCIENCE = {"id": "SHSCI", "kind": "short", "title": "The Day the Moon Left", "format": "S1", "script": "The Moon just left. You felt it in your knees."}
@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.setattr(DOOR, "LEGACY", True)
def _put(rows):
    core.store().replace("Search_Terms", [{"ts": "2026-12-24T00:00:00Z", "since": "2026-11-26", "term": t, "views": v, "engaged": 0} for t, v in rows])
def _tag_cost(tags):
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(0, len(tags) - 1)
def test_empty_missing_and_broken_search_terms_give_empty_list_never_error(monkeypatch):
    assert SEO.terms_for(STOP) == []
    core.store().d.pop("Search_Terms", None)
    assert SEO.terms_for(STOP) == []
    core.store().d["Search_Terms"] = ["not-a-dict", None, {"term": "how to stop time", "views": "bad"}]
    assert SEO.terms_for(STOP) == []
    monkeypatch.setattr(core.store(), "rows", lambda tab: ["not-a-dict", None, {"term": "how to stop time", "views": "bad"}])
    assert SEO.terms_for(STOP) == ["how to stop time"]
    def boom(*a, **k): raise RuntimeError("sheet down")
    monkeypatch.setattr(core.store(), "rows", boom)
    assert SEO.terms_for(STOP) == []
    monkeypatch.setattr(SEO, "store", lambda: 1 / 0)
    assert SEO.terms_for(STOP) == []
def test_terms_are_sorted_by_views_capped_at_five_and_deduplicated():
    _put([
        ("stop time story", 10),
        ("Stop Time Story", 90),
        ("stop time", "70"),
        ("how to stop time", 80),
        ("stop time animation", 60),
        ("stop time short", 50),
        ("stop time superpowers", 40),
        ("stop time stories", 30),
    ])
    got = SEO.terms_for(STOP)
    assert got == [
        "stop time story",
        "how to stop time",
        "stop time",
        "stop time animation",
        "stop time short",
    ]
def test_only_terms_sharing_a_real_word_and_no_foreign_names_or_brands_count():
    core.store().append("Stories", [{"kind": "story", "id": "s1", "short_id": "SHINV", "title": "What If You Woke Up Invisible?", "json": json.dumps({"topic_words": ["invisible", "nobody"]})}])
    inv = {"id": "SHINV", "kind": "short", "slate": "story:inv", "title": "What If You Woke Up Invisible?", "script": "You disappear at breakfast."}
    _put([
        ("invisible story", 100),             # shares 'invisible', 'story' in CHANNEL_KEYWORDS
        ("breakfast invisible", 90),          # shares 'breakfast' from hook and 'invisible'
        ("invisible mrbeast", 80),            # foreign name/brand
        ("invisible disney animation", 70),   # foreign brand even with 'animation'
        ("invisible girlfriend", 60),         # word from another film, not this one or CHANNEL_KEYWORDS
        ("what if you woke up", 50),          # only stop/NO_TOPIC words
        ("time animation", 40),               # 'time' is stop word, 'animation' not in film
        ("animated stories", 30),             # channel words only, no film real word
        ("invisible", 20),                    # clean single-word match
    ])
    assert SEO.terms_for(inv) == ["invisible story", "breakfast invisible", "invisible"]
def test_one_term_goes_into_tags_only_and_leaves_description_and_title_alone():
    base = REL.texts(STOP)
    _put([("stop time story", 50)])
    tx = REL.texts(STOP)
    assert tx["youtube"]["title"] == base["youtube"]["title"]
    assert tx["youtube"]["description"] == base["youtube"]["description"]
    assert "People also search:" not in tx["youtube"]["description"]
    assert "stop time story" in tx["youtube"]["tags"]
    assert tx["youtube"]["tags"][:len(base["youtube"]["tags"])] == base["youtube"]["tags"]
    assert tx["instagram"] == base["instagram"] and tx["facebook"] == base["facebook"]
def test_two_or_more_terms_add_tags_and_one_last_description_line_without_changing_other_texts():
    base = REL.texts(STOP)
    _put([
        ("how to stop time", 90),
        ("stop time story", 70),
        ("stop time animation", 50),
    ])
    tx = REL.texts(STOP)
    assert tx["youtube"]["title"] == base["youtube"]["title"]
    assert tx["youtube"]["description"] == base["youtube"]["description"] + "\nPeople also search: how to stop time, stop time story, stop time animation"
    assert tx["youtube"]["description"].count("People also search:") == 1
    assert REL.text_issues("youtube", tx["youtube"]["description"]) == []
    assert tx["youtube"]["tags"].count("how to stop time") == 1     # already added by twin: never twice
    assert "stop time story" in tx["youtube"]["tags"] and "stop time animation" in tx["youtube"]["tags"]
    assert tx["instagram"] == base["instagram"] and tx["facebook"] == base["facebook"]
def test_no_matching_terms_keeps_story_texts_identical_and_science_short_ignores_tab():
    base_story = REL.texts(GF)
    base_sci = REL.texts(SCIENCE)
    _put([("stop time story", 100), ("moon left story", 90)])
    assert REL.texts(GF) == base_story
    assert REL.texts(SCIENCE) == base_sci
def test_youtube_description_and_tag_limits_hold(setting):
    # Description trimming: 3 terms exceed 5000 chars, 2 terms fit.
    hook = "You can stop time."
    base = REL.texts(dict(STOP, script=hook))["youtube"]["description"]
    line2 = "\nPeople also search: stop time story, stop time short"
    second = "You feel " + "a" * (5000 - len(base) - len(line2) - len("\nYou feel .")) + "."
    row = dict(STOP, script=hook + "\n" + second)
    assert len(REL.texts(row)["youtube"]["description"]) == 5000 - len(line2)
    _put([("stop time story", 90), ("stop time short", 80), ("stop time animated", 70)])
    tx = REL.texts(row)
    assert len(tx["youtube"]["description"]) == 5000
    assert len(tx["youtube"]["description"].encode("utf-8")) <= 5000
    assert tx["youtube"]["description"].endswith(line2)
    # Even 2 terms exceed 5000 chars: no line added.
    row_tight = dict(STOP, script=hook + "\n" + second[:-1] + "b.")
    tx_tight = REL.texts(row_tight)
    assert "People also search:" not in tx_tight["youtube"]["description"]
    assert len(tx_tight["youtube"]["description"]) <= 5000
    # A term over REL.TAG_MAX (30) is left out of tags (never cut) while kept in the description.
    _put([("stop time story", 90), ("what if you could stop time forever", 80)])
    tx_long_tag = REL.texts(dict(STOP, title="What If You Could Stop Time Forever?", script="You can stop time."))
    assert all(len(t) <= REL.TAG_MAX for t in tx_long_tag["youtube"]["tags"])
    assert "what if you could stop time forever" not in tx_long_tag["youtube"]["tags"]
    assert "People also search: stop time story, what if you could stop time forever" in tx_long_tag["youtube"]["description"]
    # Push base tags to ~354 and add 5 fitting terms (~165): total exceeds 500 so the 5th is dropped from tags.
    setting("SHORT_HASHTAGS", " ".join(f"#{'t' * 27}{i:02d}" for i in range(8)))
    long_title = "What If You Could Stop Time Forevermore Today?"
    long_topic = ["stop time forevermore today", "stop time forevermore now", "stop time forevermore yes"]
    core.store().append("Stories", [{"kind": "story", "id": "s2", "short_id": "SHLIM", "title": long_title, "json": json.dumps({"topic_words": long_topic})}])
    row2 = {"id": "SHLIM", "kind": "short", "slate": "story:lim", "title": long_title, "script": "You can stop time."}
    five = [
        ("stop time forevermore animated", 100),
        ("stop time forevermore stories", 90),
        ("stop time animated superpowers", 80),
        ("stop time superpowers animated", 70),
        ("stop time stories superpowers", 60),
    ]
    _put(five)
    tx2 = REL.texts(row2)
    assert _tag_cost(tx2["youtube"]["tags"]) <= 500
    assert all(len(t) <= REL.TAG_MAX for t in tx2["youtube"]["tags"])
    assert "stop time forevermore animated" in tx2["youtube"]["tags"]
    assert "stop time stories superpowers" not in tx2["youtube"]["tags"]
    assert "stop time stories superpowers" in tx2["youtube"]["description"]
