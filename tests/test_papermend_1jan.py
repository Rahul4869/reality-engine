"""THE MEND OF A WRITTEN PAPER (1 Jan 2027, whatifs/papermend.py): picture orders of the desk on tab Stories take the place of the written ones before a film's voices are ordered. Every word here is invented."""
import copy, json, os
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core, publish as PUB, setfilm as SF, setplan as SPL, storyshort as ST

NOW = core.parse_iso("2027-01-01T03:00:00Z")
FID = "SCMEND"
LINES = [{"say": "The baker opens his door.", "who": "", "place": "lane", "seen": "The Baker pushes his blue door open with one shoulder.", "felt": "calm"},
         {"say": "Hello?", "who": "hero", "place": "lane", "seen": "The Baker looks for the kitchen knife on his table.", "felt": "calm"},
         {"say": "A goose stands there.", "who": "", "place": "lane", "seen": "A goose stands there and looks up at him.", "felt": "surprised"}]
NEW = "The Goose marches past the Baker's boots into the warm shop, its white wings wide."


class Stop(Exception): pass


def script_of(lines=LINES): return {"drawer": "stage", "plan": {"title": "The Goose"}, "paper": {"people": []}, "rows": [{"line": i, "wants": l["seen"]} for i, l in enumerate(lines)], "lines": copy.deepcopy(lines)}


@pytest.fixture
def desk(tmp_path, setting, monkeypatch):
    """A paper that waits, its script kept in the (fake) Drive; every model, purse and voice is a trap."""
    setting("PAPERMEND_ON", "TRUE"); setting("COMIC_PAPERS_ON", "FALSE")
    def no(*a, **k): raise AssertionError("a model was asked or money was asked for")
    from whatifs import models as M, governor as G
    for n in ("ask", "ask_vision"): monkeypatch.setattr(M, n, no)
    monkeypatch.setattr(CW, "_door", no); monkeypatch.setattr(CF, "_pays", no); monkeypatch.setattr(G, "extras_allowed", no); monkeypatch.setattr(CF, "_relaw", no)
    class D: pass
    d = D(); d.wd = str(tmp_path / "wd"); os.makedirs(d.wd); d.dir = str(tmp_path)
    d.p = {"id": FID, "idea": "i", "title": "The Goose", "next": "", "step": "ready", "jobs": 0, "rounds": 0, "plan": {"title": "The Goose"}, "law": CW.law_marks()}
    CF._keep(d.p, NOW)
    with open(os.path.join(d.wd, "script.json"), "w", encoding="utf-8") as f: json.dump(script_of(), f)
    SF._store(d.p, "script", d.wd, ["script.json"])
    return d


def lay(lines, fid=FID, raw=None): core.store().append(ST.TAB, [{"ts": "2027-01-01T02:00:00Z", "kind": "papermend", "id": fid, "json": raw if raw is not None else json.dumps({"lines": lines})}])
def rows(fid=FID): return [r for r in ST.rows("papermend") if r["id"] == fid]
def kept(tmp):
    """The script as the Drive holds it."""
    wd = os.path.join(tmp, "read"); os.makedirs(wd, exist_ok=True); SF._back({"id": FID}, wd, "script")
    with open(os.path.join(wd, "script.json"), encoding="utf-8") as f: return json.load(f)


def film(d, monkeypatch, have=None):
    """The film's own job up to the moment its voices are ordered: the script it goes on with."""
    seen = []
    def look(p, script): seen.append(copy.deepcopy(script)); raise Stop
    monkeypatch.setattr(CF, "_whole_look", look)
    with pytest.raises(Stop): CF.make(dict(d.p, step="voice"), d.wd, NOW, have={"script": {}} if have is None else have)
    return seen[0]


def test_the_film_takes_the_desks_picture_order_before_its_voices(desk, monkeypatch):
    lay({"2": {"seen": NEW}}); got = film(desk, monkeypatch); want = script_of(); want["lines"][2]["seen"] = NEW
    assert got == want and kept(desk.dir) == want      # this one field, and nothing else
    r, = rows(); assert r["note"].startswith("done 2027-01-01: 1 picture order changed (line 2)") and "refused" not in r["note"]
    done = json.loads(r["json"])["done"]; assert done["day"] == "2027-01-01" and done["changed"]["2"]["was"] == LINES[2]["seen"] and not done["refused"]


def test_the_waiting_paper_gets_it_at_the_hourly_visit_and_only_once(desk, monkeypatch):
    lay({"0": {"seen": NEW}, "2": {"seen": NEW}}); assert CF.write_ahead(NOW)["written"] == 0
    assert [l["seen"] for l in kept(desk.dir)["lines"]] == [NEW, LINES[1]["seen"], NEW] and "2 picture orders changed (lines 0, 2)" in rows()[0]["note"]
    assert json.loads(next(r for r in ST.rows("comicfilm") if r["id"] == FID)["json"])["step"] == "ready"
    monkeypatch.setattr(PUB, "drive_upload", lambda *a, **k: pytest.fail("stored twice")); CF.write_ahead(NOW); note = rows()[0]["note"]
    with open(os.path.join(desk.wd, "script.json"), "w", encoding="utf-8") as f: json.dump(kept(desk.dir), f)
    assert [l["seen"] for l in film(desk, monkeypatch)["lines"]][0] == NEW and rows()[0]["note"] == note


@pytest.mark.parametrize("bad, why", [
    ({"say": "Another word."}, "only the picture order"), ({"seen": NEW, "say": "Another word."}, "only the picture order"), ({"seen": 7}, "no text"), ({"seen": ""}, "under 4 words"),
    ({"seen": "The Goose runs and runs " * 7}, "over 30"), ({"seen": "The enormous Goose " + "x" * 190 + " runs away"}, "over 200"),
    ({"seen": "The Goose lies in its blood before the Baker."}, "blood"), ({"seen": "The Goose reads the words on the wall beside the Baker."}, "writ"),
    ({"seen": "The Goose does not look at the Baker."}, "'not'"), ({"seen": "The lane is empty and nobody walks there."}, "'nobody'"), ({"seen": "The Baker is shown from behind as he runs."}, "from behind"),
    ({"seen": "The Baker points a pistol at the Goose."}, "adverts")])
def test_a_bad_order_is_refused_with_its_reason_and_the_film_goes_on(desk, monkeypatch, bad, why):
    lay({"0": {"seen": NEW}, "2": bad}); got = film(desk, monkeypatch)
    assert got["lines"][2] == LINES[2] and got["lines"][0]["seen"] == NEW and [l["say"] for l in got["lines"]] == [l["say"] for l in LINES]
    note = rows()[0]["note"]; assert note.startswith("done") and "line 2 refused, its old order stays" in note and why in note, note


def test_a_word_the_paper_uses_already_may_stand_and_a_wall_may_be_come_from_behind(desk, monkeypatch):
    lay({"0": {"seen": "The Goose steps from behind the oven with a knife in its beak."}}); assert "from behind the oven" in film(desk, monkeypatch)["lines"][0]["seen"]


def test_a_line_that_is_not_there_and_a_cell_that_cannot_be_read_stop_nothing(desk, monkeypatch):
    lay({"3": {"seen": NEW}, "-1": {"seen": NEW}, "one": {"seen": NEW}}); lay(None, raw="{lines"); lay(None, raw='{"lines": []}')
    monkeypatch.setattr(PUB, "drive_upload", lambda *a, **k: pytest.fail("nothing changed, nothing is stored"))
    assert film(desk, monkeypatch) == script_of(); a, b, c = [r["note"] for r in rows()]
    assert a.count("no such line") == 3 and "nothing was changed" in a and "cannot be read" in b and "refused" in c


def test_two_rows_are_laid_one_after_the_other(desk, monkeypatch):
    lay({"0": {"seen": NEW}}); lay({"0": {"seen": "The Goose sits down on the Baker's bread."}, "2": {"seen": NEW}})
    assert [l["seen"] for l in film(desk, monkeypatch)["lines"]] == ["The Goose sits down on the Baker's bread.", LINES[1]["seen"], NEW] and all(r["note"].startswith("done") for r in rows())


@pytest.mark.parametrize("have", [{"script": {}, "voice": {}}, {"script": {}, "voice1": {}}])
def test_a_row_that_comes_after_the_voices_says_so(desk, have):
    from whatifs import papermend as PMD
    lay({"0": {"seen": NEW}}); s = script_of(); assert PMD.at_film(desk.p, s, desk.wd, have, NOW) is s
    assert rows()[0]["note"].startswith("too late 2027-01-01") and kept(desk.dir) == script_of()


def test_the_visit_says_too_late_or_unknown_and_leaves_a_film_in_the_making_to_its_own_job(desk):
    lay({"0": {"seen": NEW}}, "SCNONE"); lay({"0": {"seen": NEW}}, "SCOLD"); SPL._row("comicfilm", "SCOLD", NOW, short_id="made: x", json='{"id": "SCOLD", "step": "done"}')
    SPL._row("comicfilm", "SCNOW", NOW, json='{"id": "SCNOW", "step": "script"}'); lay({"0": {"seen": NEW}}, "SCNOW"); CF.write_ahead(NOW)
    assert "no paper has this id" in rows("SCNONE")[0]["note"] and rows("SCOLD")[0]["note"].startswith("too late") and not rows("SCNOW")[0]["note"]


def test_a_drive_that_is_away_stops_no_film_and_the_row_waits(desk, monkeypatch):
    lay({"0": {"seen": NEW}}); up = PUB.drive_upload
    def away(*a, **k): raise OSError("the drive is away")
    monkeypatch.setattr(PUB, "drive_upload", away); assert film(desk, monkeypatch) == script_of() and not rows()[0]["note"] and kept(desk.dir) == script_of()
    with open(os.path.join(desk.wd, "script.json"), encoding="utf-8") as f: assert json.load(f) == script_of()
    CF.write_ahead(NOW); assert not rows()[0]["note"]
    monkeypatch.setattr(PUB, "drive_upload", up); CF.write_ahead(NOW); assert kept(desk.dir)["lines"][0]["seen"] == NEW and rows()[0]["note"].startswith("done")


def test_whatever_breaks_inside_the_film_goes_on(desk, monkeypatch):
    def broken(*a, **k): raise RuntimeError("broken")
    lay({"0": {"seen": NEW}}); from whatifs import papermend as PMD
    monkeypatch.setattr(PMD, "mended", broken); assert film(desk, monkeypatch) == script_of(); assert CF.write_ahead(NOW)["written"] == 0


def test_a_film_that_began_meanwhile_is_not_written_over(desk, monkeypatch):
    lay({"0": {"seen": NEW}}); back = SF._back
    def begun(p, wd, only=""): got = back(p, wd, only); SPL._row("comicfilm", FID, NOW, json=SPL._js(dict(desk.p, step="voice"))); return got
    monkeypatch.setattr(SF, "_back", begun); CF.write_ahead(NOW); monkeypatch.setattr(SF, "_back", back)
    assert kept(desk.dir) == script_of() and not rows()[0]["note"]


def test_a_paper_that_was_made_anew_from_its_old_words_gets_the_order_again(desk, monkeypatch):
    lay({"0": {"seen": NEW}, "2": {"seen": NEW}}); film(desk, monkeypatch); anew = script_of(); anew["lines"][2]["say"] = "A swan stands there."
    with open(os.path.join(desk.wd, "script.json"), "w", encoding="utf-8") as f: json.dump(anew, f)
    got = film(desk, monkeypatch); assert got["lines"][0]["seen"] == NEW and got["lines"][2]["seen"] == LINES[2]["seen"]      # another line now: its own order stays


def test_the_hourly_job_is_opened_for_an_order_and_not_for_ever(desk):
    assert not CF.ahead_due(NOW); lay({"0": {"seen": NEW}}); assert CF.ahead_due(NOW) and not CF.ahead_due(core.parse_iso("2027-01-04T03:00:00Z")); CF.write_ahead(NOW); assert not CF.ahead_due(NOW)


def test_switched_off_the_rows_wait_unread(desk, monkeypatch, setting):
    setting("PAPERMEND_ON", "FALSE"); lay({"0": {"seen": NEW}}); assert film(desk, monkeypatch) == script_of(); CF.write_ahead(NOW); assert not rows()[0]["note"]


def test_the_log_is_public_and_says_no_word_of_the_story(desk, monkeypatch, capsys):
    lay({"0": {"seen": NEW}, "2": {"seen": "The Goose does not look at the Baker."}}); film(desk, monkeypatch); out = capsys.readouterr().out
    assert "1 picture orders of its paper are mended" in out and "Goose" not in out and "Baker" not in out


def test_the_painter_reads_the_new_order(desk, monkeypatch):
    from whatifs import paintfilm as PF
    lay({"2": {"seen": NEW}}); got = film(desk, monkeypatch); shots = PF.paper_shots(dict(got, rows_by_code=True, rows=[{"line": i, "word": 0, "place": "lane", "who": [], "camera": {"size": "whole"}, "beats": [], "wants": l["seen"]} for i, l in enumerate(LINES)]))
    assert [s["seen"] for s in shots][2] == NEW
