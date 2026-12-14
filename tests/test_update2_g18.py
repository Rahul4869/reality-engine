"""UPDATE2 G18: the survival what-ifs join the niche's search words the first builder made a cell of (UPDATE 1 U3, SCOUT_QUERIES): 'if you ever',
'what to do if', 'how to survive' - three more weekly searches (100 quota units each, under drift's quota guard). SCOUT_QUERIES is new in this pull
request, so setup writes its shipped value on his Sheet: no one-time move is needed. The single-query cells (TECHNIQUE_QUERY, OUTLIER_LAB_QUERY) stay."""
from whatifs import core


def test_the_survival_words_are_searched_by_the_weekly_scout():
    qs = [x.strip() for x in core.DEFAULTS["SCOUT_QUERIES"][0].split("|")]
    assert qs[:4] == ["what if you", "what if your", "what if earth", "what if the"]
    assert {"if you ever", "what to do if", "how to survive"} <= set(qs) and len(qs) == len(set(qs)) == 7
    assert core.DEFAULTS["TECHNIQUE_QUERY"][0] == "what if you" == core.DEFAULTS["OUTLIER_LAB_QUERY"][0]
