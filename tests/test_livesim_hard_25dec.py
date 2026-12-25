"""25 Dec 2026: a job that is lost in the middle loses nothing that was paid - lived on the simulated world (tools/livesim.py --life m): a job killed at the voice, the pictures, the clips and the cut, a full disk, a late channel list, two taps."""
import pytest
from tests.test_livesim import _lived, _rows, kinds


@pytest.fixture(scope="module")
def hard(): return _lived("m", "--days", "11", "--seed", "2")


def test_what_a_lost_job_had_at_home_is_not_bought_again():
    from tools import livesim_checks as C
    ask = lambda job, q, home, role="clip": {"job": job, "q": q, "home": home, "role": role}
    asks = [ask(1, "a", 100), ask(1, "b", 990), ask(1, "c", None), ask(2, "a", 2000), ask(2, "b", 2000), ask(2, "c", 2000)]
    assert C.twice(asks, [(1000, 1, "clip", "kill")]) == [("clip", 1, 2)] and not C.twice(asks[:1] + asks[4:], [(1000, 1, "clip", "kill")])


def test_the_hard_life_buys_nothing_twice_and_its_films_come_out(hard):
    from tools import livesim_checks as C
    struck = hard["seen"]["struck"]; again = C.twice(hard["asks"], struck); S = {r["id"]: r for r in _rows(hard, "Specials") if r["kind"] == "short"}; told = [(r["short_id"], r["id"]) for r in _rows(hard, "Stories") if r["kind"] == "story"]
    of = {a["job"]: a["ep"] for a in hard["asks"] if a["ep"] and a["role"] in ("voice", "picture", "clip")}
    for t, job, at, how in struck:
        p = lambda jobs: round(117 * sum(b["usd"] for b in hard["bill"] if b["job"] in jobs)); story = dict(told).get(of.get(job)); all_ = [i for i, s in told if s == story]
        print("STRUCK", at, how, of.get(job), "story", story, "films", [(i, S.get(i, {}).get("status"), S.get(i, {}).get("made")) for i in all_], "billed in the lost job Rs", p({job}), "in the later ones Rs", p({j for j, e in of.items() if e in all_ and j > job}))
    print("BILLED AND WRITTEN", {m: {k: x.get(k) for k in ("billed", "spent", "made", "public", "failed")} for m, x in hard["seen"]["months"].items()}, "TWICE", again)
    for b in hard["breaks"].values(): print("BREAK", b["day"], b["kind"], b["what"], "|", b["why"], "| own" if b["own"] else "")
    assert [(a, h) for _t, _j, a, h in struck] == [("voice", "kill"), ("picture", "kill"), ("clip", "kill"), ("cut", "kill"), ("picture", "full")]
    assert not again, again
    for _t, job, at, how in struck:
        story = dict(told)[of[job]]; assert how == "full" or any(S[i].get("made") for i, s in told if s == story), (at, story)
    for kind in ("double", "judge", "story", "observer", "money"): assert not kinds(hard, kind), kinds(hard, kind)


def test_a_full_disk_ends_red_and_is_named(hard):
    b = [b for b in kinds(hard, "job")]; assert len(b) == 1 and "disk is full" in b[0]["why"], b
