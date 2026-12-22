"""DUET 20 findings 15, 16, 17: pins that went loose, put back in a file of their own (the old tests are not edited).
(15) the month's split: the "fewer Shorts" branch is pinned with its number, beside the bridge that keeps all of them;
(16) a held build keeps its ONE Merge card, open again with the reason - its buttons, its default and no second card;
(17) the owner's cut of a card is never empty and ends where a sentence ends. Fake mode."""
import datetime as dt, json
import pytest
from whatifs import core, governor as G, shorts2 as SH, builds as BD, notify as NT, dash as DS, publicdoor as DOOR

DEC = dt.datetime(2026, 12, 1, 6, 0, tzinfo=dt.timezone.utc)      # 31 days, the 1st: the whole reserve belongs to the days left


# ------------------------------------------------------------------ (15) the month's split, both branches, by their numbers
@pytest.fixture
def month(setting, monkeypatch):
    setting("SHORTS_PER_MONTH", "12"); setting("MONTH_RESERVE_INR", "310"); setting("BUDGET_SAFETY_MARGIN", "1.1"); setting("CREDIT_AHEAD_ON", "FALSE")
    for name, v in (("episodes_left_this_month", 2), ("max_long_videos", 4), ("long_videos_this_month", 2), ("full_episode_inr", 1000.0), ("short_inr", 100.0)):
        monkeypatch.setattr(G, name, lambda *a, _v=v, **k: _v)
    monkeypatch.setattr(SH, "made_this_month", lambda now=None: 3)
    from whatifs import publicdoor as PD
    monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long"), raising=False)      # P1 (governor.long_kept): a month in which long videos may start
    return monkeypatch


def test_15_money_really_spent_makes_fewer_shorts_by_its_number(month):
    month.setattr(G, "production_room_inr", lambda: 2910.0)                  # need 2 x 1000 x 1.1 = 2200 for the long videos, the reserve 310
    month.setattr(G, "yields", lambda now=None: {"off": set(), "bridge": None})
    sp = G.split(DEC)
    assert (sp["plan"], sp["made"], sp["more"], sp["short_by_inr"], sp["fit"], sp["fits"]) == (12, 3, 4, 500, 7, False), sp      # 3 made + the 4 the money pays
    month.setattr(DOOR, "JUDGED_KINDS", ("short",)); month.setattr(DOOR, "LEGACY", False); sp = G.split(DEC)      # BATCH 2 (P1), TROUBLES 9 (the desk's brief of 22 Dec): no long video may start - nothing is kept for one: 2200 less, 22 Shorts more
    assert (sp["long_left"], sp["need_long_inr"], sp["more"], sp["short_by_inr"], sp["fit"], sp["fits"]) == (0, 0, 26, 0, 12, True), sp


def test_15_the_bridge_keeps_all_twelve_while_it_covers_the_gap(month):
    month.setattr(G, "production_room_inr", lambda: 2910.0)
    month.setattr(G, "yields", lambda now=None: {"off": set(), "bridge": {"short_inr": 190.0, "reserve_inr": 310.0}})      # 500 short = 310 reserve + 190 shorter clips
    assert (G.split(DEC)["fit"], G.split(DEC)["fits"]) == (12, True)
    month.setattr(G, "yields", lambda now=None: {"off": set(), "bridge": {"short_inr": 189.0, "reserve_inr": 310.0}})      # one rupee less than the gap
    assert (G.split(DEC)["fit"], G.split(DEC)["fits"]) == (7, False)


# ------------------------------------------------------------------ (16) the held build's Merge card
def test_16_a_held_build_keeps_its_one_merge_card(setting, monkeypatch):
    setting("AUTO_MERGE_TWEAKS_ON", "TRUE"); merged = []
    aid = BD.build_ready("71", "tweak")
    monkeypatch.setattr(BD, "pr_files", lambda n: [{"filename": "whatifs/dash.py"}, {"filename": "whatifs/builds.py"}])
    monkeypatch.setattr(BD, "merge_pr", lambda n, why="": merged.append(n) or (True, f"merged #{n}"))
    st = core.store(); row = next(r for r in st.rows("Owner_Actions") if r["id"] == aid)
    assert row["default_action"] == "auto-merge after 24 h green"
    st.update("Owner_Actions", "id", aid, {"status": "DEFAULTED", "answered_at": core.iso(), "answer": row["default_action"]})      # its 24 h ran out: the default runs
    BD._on_default(next(r for r in st.rows("Owner_Actions") if r["id"] == aid))
    cards = [r for r in st.rows("Owner_Actions") if r.get("kind") == "build_ready"]; c = cards[0]
    assert merged == [] and len(cards) == 1 and c["id"] == aid and c["status"] == "OPEN" and c["answer"] == "", cards
    assert json.loads(c["buttons"]) == [["Merge", "MERGE #71"], ["Reject", "REJECT #71"]], c["buttons"]
    assert c["default_action"].startswith("waits") and "Not merged yet: it changes whatifs/builds.py" in c["text"] and c["expires_at"], c


# ------------------------------------------------------------------ (17) the owner's cut: never empty, a sentence's end
SAY = "Make the first second of every Short louder and show the clock in the corner."


def test_17_the_dashboards_cut_is_whole_sentences_and_never_empty():
    words = ((SAY + " ") * 20)[:1200]
    short = DS._text({"kind": "idea", "text": words}, 90)
    assert short == SAY, short                                                            # one whole sentence: not empty, not a half
    long_ = DS._text({"kind": "idea", "text": words + " " + "z" * 399})
    assert long_ == " ".join([SAY] * 15), (len(long_), long_[-60:])                       # all the whole sentences that fit 1,500; the broken tail left out
    one = DS._text({"kind": "bakeoff", "text": "y" * 1200})
    assert one.endswith(" ...") and len(one) > len(" ...") and one.startswith("y" * 390)   # a first sentence alone longer: its words and " ..."


def test_17_fit_never_returns_less_than_a_sentence_that_fits():
    t = "One. Two words. " + "X" * 600                                                  # a sentence starts with a capital (notify.sentences)
    assert NT.fit(t, 20, ()) == "One. Two words."
