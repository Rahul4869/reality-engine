"""v12 B8 step 6 - the hypotheses of section 5 and D13's score: each seed row is filed once with its day at the loop's first pass; a split reads
one kind and its n is the smaller side; a hypothesis nothing measures ends unanswered and is said; D13's score is his agreement share; a failed
hypothesis reaches Strategy (D1). P30: a film of the drawn arm that showed no scene counts on neither side."""
import json, datetime as dt
import pytest
from whatifs import core, digests as DG
from whatifs.core import store, iso
from whatifs.org import learning as LRN, memos as MEM

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)


@pytest.fixture(autouse=True)
def loop_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE")


def _case(ref): return next(r for r in store().rows("Docket") if r["ref"] == ref)


def _film(i, value, kind="long", fmt="F1", arm=None, metric="avg_view_pct"):
    y = f"y{i}"
    store().append("Analytics", [{"episode_id": f"E{i}", "yt_id": y, metric: value}])
    store().append("Monitor48", [{"yt_id": y, "video_key": f"E{i}", "kind": kind, "published": iso(NOW - 20 * DAY)}])
    store().append("Video_Features", [{"yt_id": y, "video_key": f"E{i}", "format": fmt, "arm": json.dumps(arm or {})}])


def test_every_hypothesis_of_section_5_has_a_case_and_a_day():
    LRN.file_seed(now=NOW)
    for ref in ("H1", "H2", "H3", "H4", "H5", "H6"):
        c = _case(ref); assert c["kind"] == "hypothesis" and c["due"] == iso(NOW + 60 * DAY)


def test_a_seed_row_is_filed_once():
    assert LRN.file_seed(now=NOW) == len(LRN.seed())
    assert LRN.file_seed(now=NOW + DAY) == 0
    assert len(store().rows("Docket")) == len(LRN.seed()) and _case("H5")["due"] == iso(NOW + 60 * DAY)


def test_a_question_is_filed_as_a_question(monkeypatch):
    monkeypatch.setattr(LRN, "seed", lambda: [{"id": "Q-T", "claim": "a question", "metric": "avg_view_pct", "direction": "up", "reading": "none", "min_n": 6,
                                               "days": 60, "feature": "", "on": [], "tell": "D10", "kind": "short"}])
    LRN.file_seed(now=NOW); assert _case("Q-T")["kind"] == "question"


def test_the_smaller_side_is_the_n_of_a_split():
    for i in range(3): _film(i, 50 + i, fmt="F1")
    for i in range(3, 8): _film(i, 40, fmt="F2")
    LRN.file_seed(now=NOW); r = LRN.READINGS["split"](_case("H5"), store(), NOW)
    assert (r["n"], r["value"], r["base"]) == (3, 51.0, 40.0)


def test_a_split_never_sets_a_short_against_a_long_video():
    for i in range(3): _film(i, 50, fmt="F1")
    for i in range(3, 6): _film(i, 90, kind="short", fmt="F1")
    for i in range(6, 9): _film(i, 40, fmt="F2")
    LRN.file_seed(now=NOW); r = LRN.READINGS["split"](_case("H5"), store(), NOW)
    assert (r["n"], r["value"], r["base"]) == (3, 50.0, 40.0)


def test_a_drawn_film_that_showed_no_scene_counts_on_neither_side():
    for i in range(2): _film(i, 60, arm={"drawn": ["s1"]})
    for i in range(2, 5): _film(i, 99, arm={"drawn": []})
    for i in range(5, 7): _film(i, 40, arm={})
    LRN.file_seed(now=NOW); r = LRN.READINGS["split"](_case("H39"), store(), NOW)
    assert (r["n"], r["value"], r["base"]) == (2, 60.0, 40.0)


def test_a_failed_hypothesis_reaches_strategy(monkeypatch):
    monkeypatch.setattr(LRN, "seed", lambda: [{"id": "H5", "claim": "F1 holds more than F2", "metric": "avg_view_pct", "direction": "up", "reading": "split",
                                               "min_n": 6, "days": 60, "feature": "format", "on": ["F1", "F2"], "tell": "D10", "kind": "long"}])
    LRN.file_seed(now=NOW); c = dict(_case("H5"), verdict="failed", n=6, value=40.0, base=50.0, why="6 with against 6 without")
    LRN.MOVERS["hypothesis"](c, store(), NOW + 61 * DAY)
    m = [x for x in MEM.rows() if (x.get("links") or {}).get("key") == f"verdict|{c['id']}"]
    assert len(m) == 1 and "D1" in m[0]["to_depts"]
    store().update("Docket", "id", c["id"], {"verdict": "failed"})
    assert any(x.startswith("H5 FAILED: F1 holds more than F2") for x in LRN.summary())


def test_a_hypothesis_nothing_measures_ends_unanswered_and_is_said():
    LRN.file_seed(now=NOW); c = LRN.hear(_case("H3"), now=NOW + 60 * DAY)
    assert c["verdict"] == "" and c["extended"]
    c = LRN.hear(c, now=NOW + 200 * DAY); assert c["verdict"] == "unanswered"
    assert "H3 UNANSWERED: 0 of 6 - nothing stored measures this yet" in LRN.summary()


def test_d13s_score_is_his_agreement_share():
    store().append("Owner_Verdicts", [{"ref": f"v{i}", "agree": a} for i, a in enumerate(["TRUE"] * 4 + ["FALSE"] * 2 + [""])])
    LRN.file_seed(now=NOW); r = LRN.READINGS["agree"](_case("H6"), store(), NOW)
    assert (r["n"], r["value"], r["base"]) == (6, 4 / 6, 0.5)
    LRN.hear(_case("H6"), now=NOW + 60 * DAY)
    assert "D13's score: 4 of 6 with him" in LRN.summary() and "- D13's score: 4 of 6 with him" in DG.learned()


def test_the_seed_names_only_readings_of_the_table():
    rows = LRN.seed(); assert len({r["id"] for r in rows}) == len(rows)
    for r in rows:
        assert r["reading"] in LRN.READINGS and r["metric"] in LRN.METRICS and r["direction"] in ("up", "down") and r["kind"] in ("long", "short")



# ------------------------------------------------------------------ RULINGS_U2h 3 (T-B8-5): H8, H9, H31 carry the redesign's own words
H8 = "scripts inside the unfamiliar-word budget have a higher share viewed"
H9 = "trials born from Observatory patterns succeed more often than trials born from web research"
H31 = "of two thumbnails of the SAME opening scene, the wider or the closer look with its own words wins"


def test_h8_h9_h31_carry_the_redesigns_own_words():
    import os, re
    rows = {r["id"]: r for r in LRN.seed()}
    for hid, claim in (("H8", H8), ("H9", H9), ("H31", H31)):
        assert rows[hid]["claim"] == claim and rows[hid]["reading"] == "none", hid
    assert not any("named by another batch" in str(r.get("claim") or "") + str(r.get("feature") or "") for r in rows.values())
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for f, claims in (("BREAKOUT_REDESIGN.md", (H8, H9)), ("BUILD_STATE.md", (H31,))):
        p = os.path.join(root, "handoff_v12", f)
        if not os.path.exists(p): pytest.skip(f"handoff_v12/{f} is not shipped in this checkout")      # skipped, never passed
        text = re.sub(r"\s+", " ", open(p, encoding="utf-8").read())
        for claim in claims: assert claim in text, (f, claim)
