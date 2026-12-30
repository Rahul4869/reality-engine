"""25 Dec 2026, FILMS OF LOOSE PIECES: the free run. The real command from a story to a finished film with the REAL storystage and storypiece: drawings on their flat ground by a stand-in, cut, set, laid, heard, looked at, judged. No key, no network, no
money. It is red when all its stages fall back in silence."""
import json, os, sys

import pytest

pytest.importorskip("whatifs.storystage"); pytest.importorskip("whatifs.storypiece")
from whatifs import cli, core, shorts2 as SH, stagefilm as SF, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_s1d_joins import YES, _looks
from tools.paper_rows import paper_rows
from tests.test_story_run import _ledger, _shorts, first, road      # noqa: F401 - a fixture

def test_the_free_run_gives_a_whole_film_of_loose_pieces(road, monkeypatch, capsys, setting):
    _looks(monkeypatch, [YES]); [setting(k, v) for k, v in {"PAUSED": "TRUE", "SHORTS_TRACK_ON": "FALSE", "STORY_STAGE_ON": "TRUE", "STORY_DIRECT_ON": "TRUE"}.items()]; laid = []; lay = SF._mods()[1].lay
    monkeypatch.setattr(SP, "free", lambda ep, wd: True); monkeypatch.setattr(ST, "PICKED", [""]); core.store().append(ST.TAB, paper_rows("proof", "tale", json.dumps(first()))); monkeypatch.setattr(STR, "rest", lambda ep, need: (True, "")); monkeypatch.setattr(SF._mods()[1], "lay", lambda *a, **k: laid.append(a[-1]) or lay(*a, **k))
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "special", "--kind", "short", "--rehearse", "--own", "400 tale"]); cli.main(); said = capsys.readouterr().out
    r = _shorts()[0]; L = _ledger(r["id"]); steps = json.loads(r["steps"]); print(said[-6000:])
    assert steps["stage"]["laid"] and "fell" not in steps["stage"] and len(laid) >= len(steps["stage"]["laid"]) and L["short_file", "story_film"]["status"] == "PASS" and L["short_file", "story_sound"]["status"] == "PASS" and r["checks"] == "pass" and r["file"]
    assert any("loose pieces: drops, becomes" in x[3] for x in json.loads(r["line_map"]))      # what it was made of is there for the days it is public: the next story is told where its viewers left
    assert json.loads(next(x for x in core.store().rows("Stories") if x.get("short_id") == r["id"])["json"])["direct"]["orders"] >= 3
