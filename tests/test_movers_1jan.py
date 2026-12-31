"""WHEN THE FILM MACHINE REFUSES, IS EMPTY OR IS SHUT, the next maker in the cell MOVERS takes the scene in the same visit, inside the film's own money (whatifs/movers.py, paintalive.order).
No key, no network, no paid call: the machine, the second maker and the judge are fakes; everybody here is invented."""
import hashlib, json, os, re, sys, types

import pytest

from tests.test_alive_asks_1jan import Moved, moving, visits      # noqa: F401 - moving is a fixture
from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing, shot      # noqa: F401 - flowing is a fixture
from whatifs import comicfilm as CF, freemotion as FM, governor as G, lookfirst as LF, paintalive as PA, samplekinds as SK, sellers as SL

NEXT, THIRD = "clip_longcat_wide_5s", "clip_mischief1_wide_5s"      # five seconds for 0.05 dollar each
BY = lambda known: sorted(c.get("by", "modal") for c in known["views"].values())


class Two(Moved):
    """The machine (no, brings: as in Moved) and a second maker beside it. left = the rupees still free under the film's stop; bad = does the second maker's clip of this scene fail the look; fail = what its seller answers."""
    def __init__(self, wd, painted, no=lambda n, go: False, brings=lambda n, go: True, left=1e6, bad=lambda n, kind: False, fail=None):
        super().__init__(wd, painted, no, brings); self.left, self.bad, self.fail, self.sold, self.makes, self.booked, self.lowest = left, bad, fail, [], {}, None, left
    def fits(self, p, need, after): return need <= self.left + 1e-9
    def buy(self, kind, text, ep, path, start=None, **k):
        n = self.of["v" + os.path.basename(start)[len("alive_v"):-len(".png")]]; self.sold.append((n, kind, text)); self.booked = None
        if self.fail: self.booked = PA.great_inr(kind) if self.fail == "lost" else None; raise RuntimeError(self.fail)
        self.left -= PA.great_inr(kind); self.lowest = min(self.lowest, self.left); self.makes[os.path.basename(path)] = (n, kind)
        with open(path, "wb") as f: f.write(b"clip")
    def ask(self, system, prompt, images, ep):
        part = self.now[:PA.LOT]
        if part and all(isinstance(x, tuple) for x in part): self.now = self.now[PA.LOT:]; self.judged += 1; return {"rows": [{"row": k + 1, "ok": not self.bad(n, kind), "good": 1, "why": "somebody vanishes"} for k, (n, kind) in enumerate(part)]}
        return super().ask(system, prompt, images, ep)


@pytest.fixture
def film(moving, monkeypatch, setting):      # noqa: F811
    """make(scenes, MOVERS, ...) -> (paper, script, folder, desk)."""
    setting("USD_INR", "117"); monkeypatch.setattr(PA, "GREAT_ATONCE", 3); monkeypatch.setattr(SK, "_key", lambda pr: "k"); monkeypatch.setattr(SL, "door", lambda k: (True, "")); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    def make(n=20, movers=f"modal,{NEXT}", **k):
        setting("MOVERS", movers); p, s, wd = moving([shot(i) for i in range(1, n + 1)]); desk = Two(wd, s["painted"], **k)
        monkeypatch.setattr(CF, "_fits", desk.fits); monkeypatch.setattr(SL, "buy", desk.buy); monkeypatch.setattr(SL, "booked_inr", lambda: desk.booked)
        real = PA.look
        def look(rows, ep, ask=None, right=None):      # the judge is told whose clips lie before it
            if rows and all((p_ := os.path.join(wd, "fields")) and any(m.startswith(f"moved_") and f"_{key}_" in m for m in desk.makes) and key not in desk.now for (key, _n), _pics in rows): desk.now = [next(v for m, v in reversed(list(desk.makes.items())) if f"_{key}_" in m) for (key, _n), _pics in rows]
            return real(rows, ep, ask, right)
        monkeypatch.setattr(PA, "look", look); return p, s, wd, desk
    return make


def go(p, s, wd, desk, room=9.0, had=None): return PA.order(p, s, wd, desk.take, desk.ask, room=room, had=had)


# ------------------------------------------------------------------ (6) named alone, the machine is asked as ever
def machine_alone(film, monkeypatch, setting, tmp_path):
    """Everything the film machine and the seller are handed, and what stands on the film's papers after it, in four films: a good one, one that brings little, one the brake stops, one the month's room is too small for, with bought openings."""
    said = []
    for k, (room, great, no, brings) in enumerate(((9.0, "0", lambda n, go: go == 1 and n in (2, 5, 20), lambda n, go: True), (9.0, "0", lambda n, go: False, lambda n, go: n < 4), (9.0, "4", lambda n, go: n < 9, lambda n, go: True), (.6, "4", lambda n, go: n == 7, lambda n, go: True))):
        setting("PAINT_GREAT_CLIPS", great); p, s, wd, desk = film(22, "modal", no=no, brings=brings); known = go(p, s, wd, desk, room)
        said.append(json.dumps([[{**j, "first": os.path.basename(j["first"])} for j in lot] for lot in desk.lots] + [desk.sold, known, p], sort_keys=True).replace(json.dumps(wd)[1:-1], "")); desk.now = []
        for f in os.listdir(os.path.join(wd, "fields")): os.remove(os.path.join(wd, "fields", f))
    if os.environ.get("GOLD_OUT"): open(os.environ["GOLD_OUT"], "w", newline="\n").write("\n".join(said))      # every letter of it, for a look beside another version of the code
    said = [x.replace(LF.sign(), "SIGN") for x in said]; words = {}
    for k, x in enumerate(said): said[k] = re.sub(r'("words": |v[0-9a-f]{10}: )"((?:[^"\\\\]|\\\\.)*)"', lambda m: m[1] + str(words.setdefault(m[2], len(words))), x)      # which scene got the same words as before and which got others; how they are worded is other tests' matter
    return [hashlib.sha256(x.encode()).hexdigest()[:16] for x in said]


BEFORE = None      # the same four films on the code before MOVERS (commit cb7ac8ed), 1 Jan 2027


def test_named_alone_the_machine_is_sent_the_same_orders_and_the_same_is_bought(film, monkeypatch, setting, tmp_path):
    assert machine_alone(film, monkeypatch, setting, tmp_path) == BEFORE
