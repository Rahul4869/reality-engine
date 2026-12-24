from tests.test_livesim import life, story_life      # noqa: F401
def _say(l): return "\n".join(f"WHY {b['at']} {b['what']} own={b['own']} n={b['n']} :: {b['why'][:300]}" for b in l["breaks"].values() if b["kind"] == "job") + "\n" + "\n".join(f"RUN {r['wf']} {r['inputs']} {r['concl']}" for r in l["runs"] if r["concl"] == "failure")
def test_a(life): raise AssertionError(_say(life))
def test_b(story_life): raise AssertionError(_say(story_life))
