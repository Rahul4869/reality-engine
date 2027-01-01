"""31 Dec 2026 (C1-4): the newest technique cards of others' hits reach the story's writer and the Short's hook as hints. Offline, made-up cards only."""
import json
from whatifs import comicidea as CI, comicwrite as CW, core, craft as CR, setplan as SPL


def card(i, hook=None, views=2_000_000, **more):
    if views: core.store().append("Demand_Signals", [{"ts": f"2026-12-{i:02d}T00:00:00Z", "video_id": f"v{i}", "title": "", "views": views}])      # job 91 (3): its film is a long one of a million views
    core.store().append("Technique_Library", [{"ts": f"2026-12-{i:02d}T00:00:00Z", "video_id": f"v{i}", "title": "Their Title", "channel": "Their Channel", "hook_device": hook or f"device number {i}",
                                               "first_3s_visual": f"picture {i}", "payoff_structure": f"payoff {i}", "sound_moment": "their song", "status": "library", **more}])


def film(i): SPL._row(CI.REC, f"F{i}", core.now_utc(), json=json.dumps({"id": f"F{i}"}))


def test_the_three_newest_cards_reach_the_writer_as_hints_and_then_rest(setting):
    for i in range(1, 8): card(i)
    first = CR.hints()
    assert len(first) == 3 and "device number 7" in first[0] and "device number 5" in first[2] and first == CR.hints()      # every step of one film reads the same
    text = CW.learned()
    assert "HINTS" in text and "never a rule" in text and "device number 7" in text and "Their Title" not in text and "their song" not in text and "Channel" not in text
    assert "device number 7" not in CW.learned(None, True)      # who writes titles reads none
    film(1); second = " ".join(CR.hints())
    assert "device number 4" in second and "device number 7" not in second
    for i in range(2, CR.CARDS_ONCE_IN + 1): film(i)
    assert "device number 7" in " ".join(CR.hints())


def test_nothing_quoted_unknown_parked_or_unsafe_is_handed_on(setting):
    card(1, "unknown"); card(2, status="parked"); card(3, 'a cold open on "their exact words here" then a fall'); card(4, "a naked man runs at the lens")
    got = " ".join(CR.hints())
    assert "their exact words" not in got and "naked" not in got and "device number 2" not in got and "a cold open on" in got
    setting("CARDS_TO_WRITER_ON", "FALSE")
    assert CR.hints() == [] and "HINTS" not in CW.learned()


def test_the_cards_are_filed_while_the_stories_run(setting):
    setting("STORY_ON", "TRUE"); setting("TECHNIQUE_RESEARCH_ON", "TRUE")
    assert CR.research_techniques() >= 1 and core.store().rows("Technique_Library")


def test_the_shorts_hook_hears_one_device(setting):
    card(1); from whatifs import scenecut as SC
    seen = []
    def ask(*a, **k): seen.append(" ".join(str(x) for x in a)); return {"hooks": [], "titles": []}
    SC.hook_words({"lines": [{"say": "What if the kettle could vote?"}]}, {}, {"i": 0, "j": 0, "w": 0}, "F1", ask=ask)
    assert seen and "device number 1" in seen[0] and "never their words" in seen[0]


def test_a_short_asking_first_takes_none_of_the_films_cards():
    for i in range(1, 6): card(i)
    assert len(CR.hints(1)) == 1 and len(CR.hints()) == 3


def test_hints_come_only_from_long_films_of_a_million_views(setting):
    """Job 91 (3): a card whose video is not on tab Demand_Signals (a Short, or nobody's demand) or has fewer than a million views is no hint; none left = none."""
    card(1, views=999_999); card(2, views=0); card(3, views=1_000_000)
    got = " ".join(CR.hints())
    assert "device number 3" in got and "device number 1" not in got and "device number 2" not in got
    core.store().d["Demand_Signals"] = [r for r in core.store().rows("Demand_Signals") if r["video_id"] != "v3"]
    film(9); film(10); film(11); film(12); film(13); film(14)
    assert CR.hints() == []
