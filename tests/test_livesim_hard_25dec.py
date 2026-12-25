"""25 Dec 2026: a job that is lost in the middle loses nothing that was paid - lived on the simulated world. The ordinary checks live the job killed among its clips; LIVESIM_HARD=1 lives every trouble of livesim.HARD, four days each."""
import os

import pytest
from tests.test_livesim import _lived, _rows, kinds


KILLS = {"its voice has just come": "voice", "in the middle of its clips": "clip", "in the middle of its pictures": "picture", "while its film": "cut", "the disk of a job": "picture", "six hours late": "", "answered twice": ""}


def test_what_a_lost_job_had_at_home_is_not_bought_again():
    from tools import livesim_checks as C
    ask = lambda job, q, home, role="clip": {"job": job, "q": q, "home": home, "role": role}
    asks = [ask(1, "a", 100), ask(1, "b", 990), ask(1, "c", None), ask(2, "a", 2000), ask(2, "b", 2000), ask(2, "c", 2000)]
    assert C.twice(asks, [(1000, 1, "clip", "kill")]) == [("clip", 1, 2)] and not C.twice(asks[:1] + asks[4:], [(1000, 1, "clip", "kill")])


@pytest.mark.parametrize("trouble", KILLS if os.environ.get("LIVESIM_HARD") == "1" else ["in the middle of its clips"])
def test_a_life_with_one_hard_trouble_buys_nothing_twice_and_its_film_comes_out(trouble):
    from tools import livesim_checks as C
    hard = _lived("g", "--days", "4", "--seed", "2", "--day", "0", "--trouble", trouble); struck = hard["seen"].get("struck", []); again = C.twice(hard["asks"], struck); bought = ("voice", "picture", "clip")
    S = {r["id"]: r for r in _rows(hard, "Specials") if r["kind"] == "short"}; told = [(r["short_id"], r["id"]) for r in _rows(hard, "Stories") if r["kind"] == "story"]; of = {a["job"]: a["ep"] for a in hard["asks"] if a["ep"] and a["role"] in bought}
    for t, job, at, how in struck:
        story = dict(told).get(of.get(job)); films = [i for i, s in told if s == story]; rs = lambda js: round(117 * sum(b["usd"] for b in hard["bill"] if b["job"] in js)); later = {j for j, e in of.items() if e in films and j > job}; n = lambda js, home: {k: len([1 for a in hard["asks"] if a["job"] in js and a["role"] == k and (a["home"] is not None and a["home"] <= t or not home)]) for k in bought}
        print("STRUCK", at, how, of.get(job), story, [(i, S.get(i, {}).get("status"), S.get(i, {}).get("made")) for i in films], "| ordered", n({job}, 0), "home", n({job}, 1), "Rs", rs({job}), "| later ordered", n(later, 0), "Rs", rs(later), {r: round(117 * sum(b["usd"] for b in hard["bill"] if b["job"] in later and b["role"] == r), 1) for r in sorted({b["role"] for b in hard["bill"] if b["job"] in later})})
        anew = {(a["role"], a["q"]) for a in hard["asks"] if a["job"] in later}; print("PIECES (kind, seconds at home before the machine was lost, ordered again)", [(a["role"], None if a["home"] is None else round(t - a["home"]), (a["role"], a["q"]) in anew) for a in hard["asks"] if a["job"] == job and a["role"] in bought])
    print("MONTHS", trouble, {m: {k: x.get(k) for k in ("billed", "spent", "made", "public", "failed")} for m, x in hard["seen"]["months"].items()}, "| twice", again, "| book", [(r["item"], r["inr"], r["state"]) for r in _rows(hard, "Orders_Out") if r["state"] not in ("done", "over")])
    for b in hard["breaks"].values(): print("BREAK", trouble, b["day"], b["kind"], b["what"], "|", b["why"], "| own" if b["own"] else "")
    assert [a for _t, _j, a, _h in struck] == [KILLS[trouble]] * bool(KILLS[trouble]) and not again, (struck, again)
    red = kinds(hard, "job"); full = "disk" in trouble; assert len(red) == full and (not full or "disk is full" in S[of[struck[0][1]]]["status"]), red
    for _t, job, _at, _h in struck: assert any(S[i].get("made") for i, s in told if s == dict(told)[of[job]]), told
    for kind in ("double", "judge", "story", "observer", "money"): assert not kinds(hard, kind), kinds(hard, kind)
