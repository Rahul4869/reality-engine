"""AF-L5 (RULING_AUDIT part 1 d): a changed platform page classed A (a setting our code can set) or C (a format we could make) no longer ends as a word in
tab Features - rnd.gaps makes it an open Research_Agenda question whose ref is the Features row id, so the organisation's own chain (research -> Board ->
Council -> ticket) is its next reader. Never a card to him; class D, a refused change and an unconfirmed claim open nothing. Fixture style of
test_v12_v4c_16: NOW is a fixed past Tuesday and the model's answer for the role `features` is planted (fake mode, no network, no clock)."""
import datetime as dt
import pytest
from whatifs import core, facts_watch as FW, models as M
from whatifs.org import rnd as RND

NOW = dt.datetime(2026, 11, 3, 12, 0, tzinfo=dt.timezone.utc)      # a fixed past Tuesday
U1 = "https://support.google.com/youtube/answer/1"                 # a policy page (support.google.com)
U2 = "https://news.example/blog"                                    # any other page
U3 = "https://about.instagram.com/blog"
OLD = "Alpha one is the first sentence here. Beta two is the second sentence here. Gamma three is the third sentence here."
LONG = " ".join(["A format we could make."] * 6)                    # 143 characters: a change described at ordinary length

@pytest.fixture(autouse=True)
def _on(monkeypatch):
    for k, v in (("FEATURE_WATCH_ON", "TRUE"), ("FACTS_WATCH_ON", "TRUE"), ("FEATURES_WEEK", ""), ("ORG_CAPS_INR", "{}")): core.set_setting(k, v)
    monkeypatch.setattr(FW, "now_utc", lambda: NOW)

def item(i, cls, what, **kw): return {"i": i, "class": cls, "what": what, "source_date": "", "claim": "", "lever": "", **kw}

def classed(monkeypatch, urls, answer):
    """A first read of each page (no call), then one new sentence on each page: the week's one call classes them with the planted answer."""
    calls = []
    monkeypatch.setattr(M, "ask", lambda key, system, prompt, **kw: calls.append(key) or {"changes": answer})
    core.set_setting("FACTS_WATCH_URLS", ",".join(urls)); pages = {u: OLD for u in urls}
    assert FW.run(fetch=lambda u: pages[u]) == [] and calls == []
    for k, u in enumerate(urls): pages[u] = OLD + f" Delta {k} is a brand new sentence on page {k}."
    assert FW.run(fetch=lambda u: pages[u]) == list(urls) and calls == ["features"]
    return {r["url"]: r for r in core.store().rows("Features") if r["url"]}

def questions(): return [r for r in core.store().rows(RND.TAB) if r["source"] == "feature"]

def test_a_classed_page_change_becomes_an_open_research_question(monkeypatch):
    ft = classed(monkeypatch, [U1, U2, U3], [item(0, "A", "A setting our code can set", lever="RESEARCH_PER_WEEK"),
                                             item(1, "C", LONG), item(2, "D", "A wording change")])
    assert {u: ft[u]["class"] for u in ft} == {U1: "A", U2: "C", U3: "D"}
    RND.refresh(now=NOW)
    qs = {r["ref"]: r for r in questions()}
    assert set(qs) == {ft[U1]["id"], ft[U2]["id"]}                                  # one row a classed A/C change; the class D row adds none
    assert all(r["status"] == "open" for r in qs.values())
    assert qs[ft[U1]["id"]]["kind"] == "policy" and qs[ft[U2]["id"]]["kind"] == "tool"          # a support.google.com page is a policy question
    assert "A setting our code can set" in qs[ft[U1]["id"]]["question"] and "A format we could make" in qs[ft[U2]["id"]]["question"]
    assert all("should we adopt it as an experiment with a holdout?" in r["question"] for r in qs.values())      # the 300-character cut never takes the ask
    assert not any(r["ref"].startswith("FT-seed") for r in questions())            # the seeded first queue (no page) is not a page change
    RND.refresh(now=NOW); assert len(questions()) == 2                             # deduped: the same change is one question
    assert [r for r in core.store().rows("Owner_Actions") if r["kind"] in ("platform_change", "feature_b")] == []      # no card to him

def test_an_unconfirmed_claim_and_an_answered_change_open_nothing(monkeypatch):
    ft = classed(monkeypatch, [U2, U3], [item(0, "C", "A format we could make", claim="reach 20% more"), item(1, "C", "A green-screen look from our own footage")])
    assert ft[U2]["class"] == "C" and ft[U2]["claim"] == "unconfirmed"              # not an official host, no dated source: the claim opens nothing
    refs = lambda: {g["ref"] for g in RND.gaps(now=NOW) if g["source"] == "feature"}
    assert refs() == {ft[U3]["id"]}
    RND.refresh(now=NOW); row = questions()[0]
    core.store().update(RND.TAB, "id", row["id"], {"status": "answered"})
    assert refs() == set()                                                           # answered: the same change is never a gap again
    RND.refresh(now=NOW); assert [r["status"] for r in questions()] == ["answered"]
