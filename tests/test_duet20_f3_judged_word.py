"""DUET 20 finding 3: his "Post it" overrules a JUDGEMENT only. A look check whose FAIL is not the judge's verdict - its probe crashed ("check crashed:
..."), the integrity fail (the stored verdict is not the code's verdict), no file reached the gate - is no judgement: the breaker does not offer
"Post it" for it, and the release rule on his word refuses it. A judged FAIL (the look bar's or the stranger's own verdict) is still released on his
word. The marker is positive: the first words only the judge's own verdict code writes (look.verdict, stranger.verdict). Fake mode."""
import inspect, json
import pytest
from whatifs import core, release as REL, shorts2 as SH

LOOK_FAIL = "below your look bar: 3 of 7 look points (70% needed) - weak on light, depth - after its free fix"
EYE_FAIL = 'A stranger who saw only the film: "a dam" - never understood, would watch again 3/10. It missed: it never understood the topic.'
NOT_JUDGED = ("check crashed: KeyError: 'row'", "the stored verdict is not the code's verdict on its own answers", "no finished Short reached the gate of its file")


def _short(sid, feature, evidence, status="FILE_HELD"):
    st = core.store()
    st.append("Specials", [{"ts": core.iso(), "id": sid, "kind": "short", "status": f"{status} ({feature})", "made": core.iso(), "file": f"drive:f{sid[-3:]}"}])
    st.append("Feature_Ledger", [{"ts": core.iso(), "episode_id": sid, "stage": "short_file", "feature": feature, "status": "FAIL", "evidence": evidence}])
    return next(r for r in st.rows("Specials") if r["id"] == sid)


@pytest.mark.parametrize("feature", ["short_look", "short_stranger"])
@pytest.mark.parametrize("why", NOT_JUDGED)
def test_a_fail_that_is_no_judgement_is_never_released_on_his_word(feature, why):
    sid = "SH209912130101"; row = _short(sid, feature, why)
    assert SH.judged_only(row) is False                                  # the breaker offers no "Post it"
    assert REL.looked_not(sid, word=True) == [feature]                   # his word does not make it a look that looked
    assert REL.rule(sid, word=True)                                      # the release rule refuses it at the moment of sending


@pytest.mark.parametrize("feature,why", [("short_look", LOOK_FAIL), ("short_stranger", EYE_FAIL)])
def test_a_judged_fail_is_still_released_on_his_word(feature, why):
    sid = "SH209912130201"; row = _short(sid, feature, why)
    assert SH.judged_only(row) is True and REL.looked_not(sid, word=True) == [] and REL.rule(sid, word=True) == ""
    assert REL.looked_not(sid) == [feature] and REL.rule(sid)              # without his word it never goes


def test_the_breaker_card_offers_post_it_only_for_the_judgement(monkeypatch, setting):
    from tests.test_mend_11dec import _kept_rows, _rp_on
    from whatifs import specials as SP
    _rp_on(setting); SP.register(); now = core.now_utc()
    for sid, why, post in (("SH209912130311", NOT_JUDGED[0], False), ("SH209912130321", LOOK_FAIL, True)):
        _kept_rows(now, (sid[:-1] + "0", 30, "HELD (short_stranger)"), (sid, 28, "FILE_HELD (short_look)"))
        core.store().append("Feature_Ledger", [{"ts": core.iso(), "episode_id": sid, "stage": "short_file", "feature": "short_look", "status": "FAIL", "evidence": why}])
        SH._breaker([r for r in SH._rows() if r["id"] in (sid[:-1] + "0", sid)])
        c = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "shorts_kept" and r.get("episode_id") == sid]
        assert len(c) == 1 and ([b[0] for b in json.loads(c[0]["buttons"])] == ["Post it", "Keep it"]) is post, (sid, c)


def test_the_marker_is_the_judges_own_words():
    """The words REL.JUDGED_SAYS reads are the ones the verdict code writes: a reworded verdict fails here, never silently (and never posts more)."""
    from whatifs import stranger as STRG
    from whatifs.org import look as LOOK
    says = dict(REL.JUDGED_SAYS)
    assert set(says) == set(SH.JUDGED) == set(REL.LOOKS)
    assert ('"status": "fail", "why": f"' + says["short_look"]) in inspect.getsource(LOOK.verdict)
    bad = {"about": "a cat", "understood_at_s": None, "watch": 2, "mismatch": [], "voice": {"clear": "no"}}
    st, _why, line = STRG.verdict(bad, "A dam breaks over the valley tonight", "The dam", "short")
    assert st == "fail" and line.startswith(says["short_stranger"]), line
    for w in NOT_JUDGED: assert not any(w.startswith(p) for p in says.values())
