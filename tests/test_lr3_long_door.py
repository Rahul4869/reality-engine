"""A LONG VIDEO IS NEVER PUBLIC ON AN UNPROVEN JUDGE (the last rows, order 3, 23 Dec 2026). The film judge is proven on Shorts only: it gives a long film no pass (filmjudge.film_verdict), nothing
else in the code writes one, and every road to the public refuses a film without one (publicdoor.may_go_public). What opens a long film is his own Approve (desk/long-22dec: publicdoor.his_pass),
so a pass written by hand anywhere must say that it is his. Offline."""
import ast
import glob
import os

import pytest

from whatifs import contract as CON, core, filmjudge as FJ, publicdoor as DOOR, publish as PUB, release as REL
from tests.test_m_judge_ready import _ready

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROADS = ("R4", "R5", "R6", "R7", "R8")


@pytest.fixture
def film(tmp_path, monkeypatch):
    """A finished long video on YouTube, private, awaiting approval, with the Shorts' judge proven."""
    _ready(); p = tmp_path / "long.mp4"; p.write_bytes(b"a long film" * 99); sent = []
    core.store().append("Episodes", [{"episode_id": "EPL3", "yt_id": "vidL3", "title": "The Sun at Noon", "status": "AWAITING_APPROVAL", "slot_et": "2027-01-30T16:00:00Z"}]); DOOR.record_sent("EPL3", REL.sha(str(p)), "vidL3")
    monkeypatch.setattr(PUB, "yt_schedule", lambda *a, **k: sent.append(a)); return str(p), sent


def test_the_proven_shorts_judge_gives_a_long_film_no_pass_and_every_road_stays_shut(film):
    p, sent = film; assert DOOR.judge_ready()[0]; st, ev = FJ.film_verdict("EPL3", "long", p); assert st == "void" and "Shorts only" in ev["why"]
    DOOR.sweep(); assert DOOR.verdict("EPL3")[0] == "void" and [DOOR.may_go_public("EPL3", r, p, "long")[0] for r in ROADS] == [False] * 5
    assert CON.approve("EPL3").startswith("held:") and sent == []                    # and here even his Approve waits for the door that takes it as a pass


def test_a_judge_that_breaks_or_answers_nothing_passes_nothing(film, monkeypatch):
    p, _ = film
    for bad in (lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")), lambda *a, **k: ("", {}), lambda *a, **k: ("yes", {"digest": REL.sha(p)})):
        monkeypatch.setattr(FJ, "film_verdict", bad); DOOR.sweep(); assert not DOOR.may_go_public("EPL3", "R6", p, "long")[0]
    monkeypatch.setattr(FJ, "film_verdict", lambda *a, **k: ("pass", {"digest": REL.sha(p)})); DOOR.sweep(); assert DOOR.may_go_public("EPL3", "R6", p, "long")[0]      # guard: the test does reach the door - a real pass would open it


def test_no_line_of_the_code_writes_a_pass_that_is_not_his():
    """The one other writer is the judge's own answer, handed on by the sweep. A new line that records a pass by hand must carry {"by": "him"}."""
    bad = []
    for f in glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True):
        for n in ast.walk(ast.parse(open(f, encoding="utf-8").read())):
            if isinstance(n, ast.Call) and (getattr(n.func, "attr", "") or getattr(n.func, "id", "")) == "record" and len(n.args) >= 2 and isinstance(n.args[1], ast.Constant) and n.args[1].value == "pass" and "'him'" not in ast.unparse(n): bad.append((os.path.basename(f), n.lineno))
    assert bad == []
