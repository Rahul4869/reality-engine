"""A look into the play of the dead week; asserts nothing, never merged."""
import json, pytest
from tests.test_ahead_60days_1jan import *      # noqa: F401,F403
from tests import test_ahead_60days_1jan as T60
from whatifs import comicfilm as CF, core, storyshort as ST

@pytest.mark.parametrize("poses", ["8", "0"])
def test_dead(monkeypatch, setting, poses):
    setting("SECOND_POSES_FILM", poses); seen = []
    old = CF._next_of
    def spy(P):
        got = old(P)
        if P: seen.append((f"{CF.now_utc():%d %H}", [(d["id"], CF._world(d)) for d in P], (got or {}).get("id"), CF._worlds_before()[1][:3]))
        return got
    monkeypatch.setattr(CF, "_next_of", spy)
    p = T60.Play(monkeypatch, setting, lost=("P06",), dead=(T("2027-01-13 00:00"), T("2027-01-20 00:00")), february=515.0).run()
    w = {r["id"]: (CF._world(json.loads(r["json"])), json.loads(r["json"]).get("begun"), json.loads(r["json"]).get("lined"), r["short_id"]) for r in ST.rows(CF.PAPER)}
    print("TOLD", poses, json.dumps(p.told(), default=str))
    for t, f in sorted(p.slots)[:16]: print("SLOT", poses, f"{t:%d %b %H}", f, w.get(f))
    last = None
    for s in seen:
        if s[1:] != last: print("NEXT", poses, *s)
        last = s[1:]
    print("LOST", poses, w.get("P06"))
