"""v12 V5 step 7: a pattern is arithmetic - ten differing pairs from six channels and a chance of luck that, times every trait of the sheet, is
at or under the margin; a near-pattern is refused in words; a pattern goes to the Review Board as a research memo whose numbers recount."""
import datetime as dt, json
import pytest
from whatifs import core, observatory as OBS, aspects as ASP
from whatifs.org import rnd as RND, board as BRD, schemas as SC, memos as MEM, palace as PAL

NOW = dt.datetime(2026, 11, 27, 12, 0, tzinfo=dt.timezone.utc)
D = dt.timedelta(days=1)
TR = {t["id"]: t for t in ASP.TRAITS}

def ans(tid, has):
    """The cleaned answer that makes trait `tid` hold (True), fail (False) or be unclear (None)."""
    t = TR[tid]; q = ASP.QUESTIONS[t["q"]]
    if has is None: return {}
    if t["test"][0] == "yes": return {t["q"]: bool(has)}
    vals = t["test"][1]; return {t["q"]: vals[0] if has else next(v for v in q["values"] if v not in vals)}

def pair(i, chan, hit, sib, tid="t29", ring="lane", kind="long"):
    return {"id": f"OBP-{tid}-{i:03d}", "week": "2026-W48", "ring": ring, "chan": "", "chan_h": f"ch{chan:02d}", "small": "", "kind": kind,
            "hit_id": f"h{tid}{i:03d}", "sib_id": f"s{tid}{i:03d}", "hit_date": core.iso(NOW - (60 - i) * D), "sib_date": core.iso(NOW - (61 - i) * D),
            "collected": core.iso(NOW - dt.timedelta(minutes=500 - i)), "sheet_hit": json.dumps(ans(tid, hit), sort_keys=True),
            "sheet_sib": json.dumps(ans(tid, sib), sort_keys=True), "state": "watched", "inr": "0.00", "purged": ""}

def plant(chans, a, b=0, tid="t29", start=0, **kw):
    """`a` pairs for (the hit has it, the sibling not) and `b` against, over the channel numbers `chans` in turn."""
    rs = [pair(i, chans[i % len(chans)], i - start < a, i - start >= a, tid, **kw) for i in range(start, start + a + b)]
    core.store().append(OBS.TAB, rs); return rs

def c(tid="t29"): return OBS.count(core.store(), NOW)[tid]
def org_on(since=NOW - 10 * D):
    for k, v in (("ORG_ON", "TRUE"), ("PALACE_ON", "TRUE"), ("RESEARCH_ON", "TRUE"), ("ORG_SINCE", core.iso(since))): core.set_setting(k, v)
class Brief:
    memos = []
    def take(self): return {}

@pytest.fixture
def run_env(monkeypatch):
    monkeypatch.setattr(OBS, "now_utc", lambda: NOW); monkeypatch.setattr(OBS, "collect", lambda st=None, now=None, **k: ([], []))

def test_ten_of_ten_differing_pairs_from_six_channels_are_a_pattern():
    plant(list(range(6)), 10); x = c()
    assert (x["a"], x["b"], x["n"], x["channels"], x["rings"], x["shorts"], x["T"]) == (10, 0, 10, 6, 1, 0, 42) and x["p"] == 1 / 1024
    assert OBS.is_pattern(x) and not OBS.near(x)

def test_nine_of_ten_are_not():
    plant(list(range(6)), 9, 1); x = c()
    assert (x["a"], x["b"], x["n"], x["channels"]) == (9, 1, 10, 6) and not OBS.is_pattern(x) and OBS.near(x)
    assert OBS.refusal(x) == "the chance of a fluke times 42 traits is 0.45: 0.05 is the bar"

def test_ten_pairs_from_five_channels_are_not():
    plant(list(range(5)), 10); x = c()
    assert (x["a"], x["n"], x["channels"]) == (10, 10, 5) and not OBS.is_pattern(x) and OBS.refusal(x) == "5 channel(s): 6 are needed"

def test_three_pairs_are_refused_in_words():
    plant(list(range(3)), 3); x = c()
    assert OBS.near(x) and OBS.refusal(x) == "3 differing pair(s): 10 are needed"

def test_nine_pairs_are_never_a_pattern_whatever_the_margin():
    core.set_setting("OBS_ALPHA", "1"); assert core.S("OBS_ALPHA", float) == 1.0
    plant(list(range(6)), 9); x = c()
    assert (x["a"], x["n"], x["channels"]) == (9, 9, 6) and x["p"] * 42 <= 1 and not OBS.is_pattern(x)

def test_a_trait_every_sibling_has_too_never_counts():
    core.store().append(OBS.TAB, [pair(i, i % 6, True, True) for i in range(12)]); x = c()
    assert (x["a"], x["b"], x["n"]) == (0, 0, 0) and not OBS.near(x) and not OBS.is_pattern(x)

def test_an_unclear_answer_on_either_side_is_no_pair():
    core.store().append(OBS.TAB, [pair(i, i % 6, True, None) for i in range(6)] + [pair(i, i % 6, None, False) for i in range(6, 12)])
    assert c()["n"] == 0 and c("t30")["n"] == 0

def test_one_channel_gives_at_most_three_pairs():
    plant([0], 5); x = c()
    assert (x["a"], x["n"], x["channels"]) == (3, 3, 1)

def test_the_chance_is_multiplied_by_all_42_traits_whatever_number_has_pairs():
    plant(list(range(6)), 10); cs = OBS.count(core.store(), NOW)
    assert sorted(t for t, v in cs.items() if v["n"]) == ["t29", "t30"] and all(v["T"] == len(ASP.TRAITS) == OBS.T_FLOOR == 42 for v in cs.values())
    core.set_setting("OBS_ALPHA", "0.04"); assert not OBS.is_pattern(cs["t29"])            # 42 / 1024 = 0.041; with the 2 traits that have pairs it were 0.002
    core.set_setting("OBS_ALPHA", "0.05"); assert OBS.is_pattern(cs["t29"])

def test_ten_of_eleven_are_not_and_thirteen_of_fourteen_are():
    assert OBS.p_one_sided(10, 11) == 12 / 2048 and OBS.p_one_sided(13, 14) == 15 / 16384 and OBS.p_one_sided(10, 10) == 1 / 1024
    plant(list(range(6)), 10, 1); plant(list(range(7)), 13, 1, tid="t07")
    assert (c()["a"], c()["n"]) == (10, 11) and not OBS.is_pattern(c())
    assert (c("t07")["a"], c("t07")["n"], c("t07")["channels"]) == (13, 14, 7) and OBS.is_pattern(c("t07"))
    assert OBS.is_pattern({"n": 11, "channels": 6, "p": OBS.p_one_sided(11, 11)}) and not OBS.is_pattern({"n": 14, "channels": 6, "p": OBS.p_one_sided(12, 14)})

def test_the_memo_passes_the_write_gate_and_every_word_is_ours():
    plant(list(range(6)), 10); st = core.store(); m = OBS.memo_for("t29", c(), st, NOW)
    clean, probs = SC.check_memo(m, NOW); assert probs == []
    owner = next(a["owner"] for a in ASP.ASPECTS if a["id"] == TR["t29"]["aspect"])
    b = m["body"]; assert b["target_depts"] == [owner] and b["kind"] == "technique" and b["gap"] == {"source": "pattern", "ref": "t29"} and b["evidence_ceiling"] == 6
    assert b["proposed_actions"] == [TR["t29"]["rule"]] and b["how"]["target"] == "playbook:director" and b["how"]["value"]["rule"] == TR["t29"]["rule"]
    assert b["how"]["value"]["source_url"] == "https://www.youtube.com/watch?v=ht29009" and b["predictions"][0]["metric"] in RND.metrics()
    assert [e.get("url") for e in m["evidence"][1:]] == [f"https://www.youtube.com/watch?v=ht29{i:03d}" for i in (9, 8, 7, 6, 5, 4)]
    text = json.dumps(m); assert not PAL.INJECT.search(text) and "title" not in text and "views" not in b["question"]
    assert m["links"]["verified"] == "observatory.count" and m["dedupe_key"] == "obs|t29|c6" and OBS.recount_ok(m)
    assert MEM.write(m, st, NOW)["result"] == "added"

def test_the_memos_sentence_states_the_shorts_count():
    plant(list(range(6)), 6); plant(list(range(6)), 4, start=6, kind="short"); x = c()
    assert (x["n"], x["channels"], x["shorts"]) == (10, 6, 4)
    q = OBS.memo_for("t29", x, core.store(), NOW)["body"]["question"]
    assert "from 6 channels in 1 ring(s); 4 of them are Shorts." in q and q.startswith("In 10 of 10 pairs")

def test_the_ceiling_is_6_at_the_bar_and_7_only_when_wide():
    assert OBS.count_ceiling({"n": 10, "channels": 6, "rings": 1}) == 6 and OBS.count_ceiling({"n": 20, "channels": 10, "rings": 2}) == 7
    assert OBS.count_ceiling({"n": 20, "channels": 10, "rings": 1}) == 6 and OBS.count_ceiling({"n": 19, "channels": 10, "rings": 3}) == 6
    assert OBS.count_ceiling({"n": 40, "channels": 9, "rings": 3}) == 6 and OBS.count_ceiling({}) == 6

def test_a_pattern_can_be_tested_never_accepted():
    plant(list(range(6)), 10); m = OBS.memo_for("t29", c(), core.store(), NOW)
    top = {"evidence": 10, "risk": 0, "impact": 10, "feasibility": 10, "novelty": 10}
    assert m["body"]["kind"] not in RND.FACT_KINDS and BRD.bar(top, m["body"]["kind"], len(m["body"]["predictions"]), 6) == "test"
    assert RND.ceiling_of(m, NOW) == 6

def test_the_cadence_check_recounts_a_pattern_memo_and_fails_a_typed_one():
    org_on(); plant(list(range(6)), 10); st = core.store(); m = OBS.memo_for("t29", c(), st, NOW)
    real = MEM.write(m, st, NOW)["id"]
    typed = dict(m, dedupe_key="obs|t29|c9", body=dict(m["body"], count=dict(m["body"]["count"], a=6, p=OBS.p_one_sided(6, 10))))
    fake = MEM.write(typed, st, NOW)["id"]
    p, _s, na = RND.cadence_issues(st, NOW); assert not na
    assert not [x for x in p if real in x] and [x for x in p if x == f"pattern memo {fake} does not recount: its numbers are not the code's own count"]

def test_a_typed_count_with_a_margin_of_its_own_does_not_recount():
    plant(list(range(6)), 10); m = OBS.memo_for("t29", c(), core.store(), NOW); assert OBS.recount_ok(m)
    cnt = {"a": 6, "n": 10, "channels": 6, "T": 42, "alpha": 100, "p": OBS.p_one_sided(6, 10)}
    assert cnt["p"] * 42 <= 100 and not OBS.recount_ok({"body": {"count": cnt}})
    assert not OBS.recount_ok({"body": {"count": dict(m["body"]["count"], T=1)}}) and not OBS.recount_ok({"body": {"count": dict(m["body"]["count"], p=0.0)}})

def test_the_same_pattern_is_sent_once_and_at_most_two_a_run(run_env):
    plant(list(range(6)), 10); plant(list(range(6)), 11, tid="t07"); plant(list(range(6)), 12, tid="t08"); st = core.store()
    out = OBS.run(Brief()); assert out.output["patterns"] == ["t08", "t07"] and len(out.memos) == 2 and out.measures["obs_patterns"] == 2
    for m in out.memos: MEM.write(m, st, NOW)
    out = OBS.run(Brief()); assert out.output["patterns"] == ["t29"]
    for m in out.memos: MEM.write(m, st, NOW)
    out = OBS.run(Brief()); assert out.output["patterns"] == [] and out.memos == [] and out.measures["obs_patterns"] == 0

def test_three_dropped_trials_and_none_kept_mark_the_next_pattern_down_by_one():
    plant(list(range(6)), 10); st = core.store()
    def cand(k, state, by="observatory"): st.append("Candidates", [{"id": f"CAN-t{k}", "kind": "machine", "title": f"t{k}", "filed_by": by, "state": state}])
    for k in range(3): cand(k, "dropped: rolled back", "stand-in")
    cand(3, "dropped: the trial failed"); cand(4, "dropped: rolled back"); assert not OBS.weak(st)
    cand(5, "dropped: refused"); assert OBS.weak(st)
    m = OBS.memo_for("t29", c(), st, NOW)
    assert m["body"]["evidence_ceiling"] == 5 and m["dedupe_key"] == "obs|t29|c5" and m["body"]["findings"][-1].startswith("The Observatory's earlier patterns were dropped")
    cand(6, "running since 2026-11-01"); assert OBS.weak(st)                 # 1 kept of 4: still fewer than one in three
    cand(7, "running since 2026-11-08"); assert not OBS.weak(st)
    m = OBS.memo_for("t29", c(), st, NOW); assert m["body"]["evidence_ceiling"] == 6 and len(m["body"]["findings"]) == 2

def test_the_run_names_what_it_refused_and_why(run_env):
    plant(list(range(3)), 3)
    out = OBS.run(Brief())
    assert out.output["refused"] == [{"trait": "t29", "why": "3 differing pair(s): 10 are needed"}] and out.measures["obs_refused"] == 1
    assert out.output["patterns"] == [] and out.memos == []
