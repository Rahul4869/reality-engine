"""THE MEND OF A WRITTEN PAPER (1 Jan 2027, whatifs/papermend.py): picture orders of the desk on tab Stories take the place of the written ones before a film's voices are ordered. Every word here is invented."""
import copy, json, os
import pytest
from whatifs import papermend as PMD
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
    done = json.loads(r["json"])["done"]; assert done["day"] == "2027-01-01" and done["changed"]["2"]["was"] == {"seen": LINES[2]["seen"]} and not done["refused"]


def test_the_waiting_paper_gets_it_at_the_hourly_visit_and_only_once(desk, monkeypatch):
    lay({"0": {"seen": NEW}, "2": {"seen": NEW}}); assert CF.write_ahead(NOW)["written"] == 0
    assert [l["seen"] for l in kept(desk.dir)["lines"]] == [NEW, LINES[1]["seen"], NEW] and "2 picture orders changed (lines 0, 2)" in rows()[0]["note"]
    assert json.loads(next(r for r in ST.rows("comicfilm") if r["id"] == FID)["json"])["step"] == "ready"
    monkeypatch.setattr(PUB, "drive_upload", lambda *a, **k: pytest.fail("stored twice")); CF.write_ahead(NOW); note = rows()[0]["note"]
    with open(os.path.join(desk.wd, "script.json"), "w", encoding="utf-8") as f: json.dump(kept(desk.dir), f)
    assert [l["seen"] for l in film(desk, monkeypatch)["lines"]][0] == NEW and rows()[0]["note"] == note


@pytest.mark.parametrize("bad, why", [
    ({"face": "sad"}, "may change"), ({"seen": NEW, "hold": "2"}, "may change"), ({"seen": 7}, "no text"), ({"seen": ""}, "under 4 words"),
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


def held(d, monkeypatch, p=None):
    """The film's own job that stops before its voices: why it waits."""
    monkeypatch.setattr(CF, "_whole_look", lambda *a: pytest.fail("it went on to its voices"))
    with pytest.raises(CF.Waits) as x: CF.make(p if p is not None else dict(d.p, step="voice"), d.wd, NOW, have={"script": {}})
    return str(x.value)


def test_a_mend_that_could_not_be_laid_holds_its_film_before_the_voice_and_is_named_from_the_third_try(desk, monkeypatch):
    """2 Jan 2027: the film went on and its voice was paid on the old words."""
    said = []; monkeypatch.setattr(CF, "_away", lambda p, kind, line, now, at_once=False: said.append((kind, line))); lay({"0": {"seen": NEW}}); up = PUB.drive_upload; p = dict(desk.p, step="voice")
    def away(*a, **k): raise OSError("the drive is away")
    monkeypatch.setattr(PUB, "drive_upload", away)
    for n in (1, 2, 3): assert "its voices wait for it" in held(desk, monkeypatch, p) and p["mend_waits"] == n and core.parse_iso(p["after"]) > NOW and len(said) == (n == 3)      # its hour of rest lets the others go on
    assert said[0][0] == "mend" and "The Goose" in said[0][1]
    monkeypatch.setattr(PUB, "drive_upload", up); seen = []
    def look(q, script): seen.append(script); raise Stop
    monkeypatch.setattr(CF, "_whole_look", look)
    with pytest.raises(Stop): CF.make(p, desk.wd, NOW, have={"script": {}})
    assert seen[0]["lines"][0]["seen"] == NEW and "mend_waits" not in p and rows()[0]["note"].startswith("done")


def test_once_the_voices_are_ordered_a_mend_that_breaks_stops_nothing(desk, monkeypatch):
    lay({"0": {"seen": NEW}}); monkeypatch.setattr(PMD, "_late", lambda *a: (_ for _ in ()).throw(OSError("the sheet is away"))); s = script_of()
    assert PMD.at_film(desk.p, s, desk.wd, {"script": {}, "voice": {}}, NOW) is s


def test_a_drive_that_is_away_changes_nothing_and_the_row_waits(desk, monkeypatch):
    lay({"0": {"seen": NEW}}); up = PUB.drive_upload
    def away(*a, **k): raise OSError("the drive is away")
    monkeypatch.setattr(PUB, "drive_upload", away); held(desk, monkeypatch); assert not rows()[0]["note"] and kept(desk.dir) == script_of()
    with open(os.path.join(desk.wd, "script.json"), encoding="utf-8") as f: assert json.load(f) == script_of()
    CF.write_ahead(NOW); assert not rows()[0]["note"]
    monkeypatch.setattr(PUB, "drive_upload", up); film(desk, monkeypatch); assert kept(desk.dir)["lines"][0]["seen"] == NEW and rows()[0]["note"].startswith("done")      # its film has begun (its paper says "voice"): the film's own next job lays it, not the visit (papermend.visit)


def test_whatever_breaks_inside_the_film_waits_before_its_voices(desk, monkeypatch):      # desk 6, 2 Jan 2027: a mend that is ordered and not done holds that film; before, it went on
    def broken(*a, **k): raise RuntimeError("broken")
    lay({"0": {"seen": NEW}}); from whatifs import papermend as PMD
    monkeypatch.setattr(PMD, "mended", broken); assert "RuntimeError" in held(desk, monkeypatch); assert CF.write_ahead(NOW)["written"] == 0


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
    assert "1 lines of its paper are mended" in out and "Goose" not in out and "Baker" not in out


def test_the_painter_reads_the_new_order(desk, monkeypatch):
    from whatifs import paintfilm as PF
    lay({"2": {"seen": NEW}}); got = film(desk, monkeypatch); shots = PF.paper_shots(dict(got, rows_by_code=True, rows=[{"line": i, "word": 0, "place": "lane", "who": [], "camera": {"size": "whole"}, "beats": [], "wants": l["seen"]} for i, l in enumerate(LINES)]))
    assert [s["seen"] for s in shots][2] == NEW


# ------------------------------------------------------------------ words, their speaker and their place
SAID = [("The baker opens his door.", "", "lane"), ("Hello?", "hero", "lane"), ("A goose stands there and looks at him.", "", "lane"), ("Any bread left?", "Goose", "shop"), ("it says.", "", "shop"),
        ("He gives it the last loaf,", "", "shop"), ("and it bows.", "", "shop")]
TOLD = 'The baker opens his door.\n\n"Hello?" A goose stands there and looks at him. "Any bread left?" it says.\n\nHe gives it the last loaf, and it bows.'


def told_script():
    from whatifs import stagewrite as STW
    lines = [{"say": s, "who": w, "place": p, "seen": f"The Baker and the Goose stand in the {p}, number {i}.", "felt": "calm", "in_picture": ["Baker", "Goose"]} for i, (s, w, p) in enumerate(SAID)]
    lines[5].update(goes_on=True, plant="loaf", name=["loaf"]); lines[6]["pay"] = "loaf"; rooms = [{"place": p, "set": "square", "far": True} for p in ("lane", "shop")]; rows = [STW.stand_in(i, 0, lines, rooms) for i in range(len(lines))]
    for r, l in zip(rows, lines):
        r["wants"] = l["seen"]
        if l["who"]: r["camera"]["size"] = "face"
    return {"drawer": "stage", "rows_by_code": True, "rooms": rooms, "plan": {"title": "The Goose"}, "lines": lines, "rows": rows, "chapters": [{"name": "a", "line": 0}],
            "paper": {"telling": TOLD, "people": [{"name": "Baker"}, {"name": "Goose"}], "send_on": {"line": "and it bows.", "who": "x", "why": "y"}, "moments": [{"line": 2, "word": "goose"}]}}


@pytest.fixture
def told(desk, monkeypatch, setting):
    from whatifs import telling as TL
    setting("PAINTED_ON", "TRUE"); setting("TELLING_ON", "TRUE")
    monkeypatch.setattr(TL, "least_words", lambda: 5); monkeypatch.setattr(TL, "too_long_words", lambda: 32); monkeypatch.setattr(TL, "ceiling", lambda: 32); desk.lay = lambda: json.dump(told_script(), open(os.path.join(desk.wd, "script.json"), "w", encoding="utf-8"))
    desk.lay(); SF._store(desk.p, "script", desk.wd, ["script.json"]); return desk


def test_a_line_changes_its_words_speaker_and_place_and_all_that_hangs_on_them(told, monkeypatch):
    from whatifs import stagewrite as STW, telling as TL
    lay({"3": {"who": ""}, "1": {"say": "Who is there?"}, "5": {"say": "He gives it one big loaf and laughs.", "place": "the lane", "seen": "The Goose takes the loaf into its beak."}}); got = film(told, monkeypatch); L = got["lines"]; was = told_script()
    assert L[3]["who"] == "" and L[3]["say"] == SAID[3][0] and L[1]["say"] == "Who is there?" and L[5]["place"] == "lane" and "goes_on" not in L[5] and L[5]["in_picture"] == ["Goose"]
    assert got["paper"]["telling"] == TOLD.replace("Hello?", "Who is there?").replace("the last loaf,", "one big loaf and laughs.") and not TL.faults(got["paper"]["telling"], L)
    assert got["rows"][3]["camera"]["size"] == "waist" and got["rows"][5]["place"] == "lane" and got["rows"][5]["wants"] == L[5]["seen"] and [got["rows"][i] for i in (0, 2, 4, 6)] == [was["rows"][i] for i in (0, 2, 4, 6)]
    assert [L[i] for i in (0, 2, 4, 6)] == [was["lines"][i] for i in (0, 2, 4, 6)] and got["chapters"] == was["chapters"] and kept(told.dir) == got and CF.speakers(L) == ["hero"]
    r, = rows(); assert r["note"].startswith("done 2027-01-01: 3 lines changed (lines 1, 3, 5)") and json.loads(r["json"])["done"]["changed"]["3"]["was"] == {"who": "Goose"}
    back = {k: x["was"] for k, x in json.loads(r["json"])["done"]["changed"].items()}; lay(back); assert film(told, monkeypatch)["paper"] == dict(was["paper"])      # the old text is laid back from the row itself


@pytest.mark.parametrize("bad, why", [
    ({"3": {"who": "Swan"}}, "nobody of this film"), ({"3": {"place": "moon"}}, "no such place"), ({"2": {"say": ""}}, "no words"), ({"2": {"say": "A goose stands there " + "and looks " * 9}}, "over 20"),
    ({"0": {"say": "The old baker opens his door."}}, "first sentence"), ({"5": {"say": "He gives it the last bun,"}}, "is gone from it"), ({"6": {"say": "and it leaves."}}, "sent on for"), ({"2": {"say": "A swan stands there and looks at him."}}, "great moment"),
    ({"4": {"say": "it says, and then it says it all again to the whole wide shop."}}, "too long"), ({"4": {"say": 'it "says".'}}, "quotation"), ({"4": {"say": "it says, covered in gore."}}, "its words"), ({"3": {"who": "", "hold": "2"}}, "may change"), ({"3": {"tone": "purple"}}, "no such tone"), ({"3": {"felt": "sad"}}, "no such feeling"), ({"9": {"who": ""}}, "no such line")])
def test_a_bad_word_refuses_the_whole_row_and_changes_nothing(told, monkeypatch, bad, why):
    lay({"1": {"say": "Who is there?"}, **bad}); monkeypatch.setattr(PUB, "drive_upload", lambda *a, **k: pytest.fail("nothing is stored"))
    assert film(told, monkeypatch) == told_script(); note = rows()[0]["note"]; assert note.startswith("refused 2027-01-01, nothing was changed") and why in note, note


def test_a_film_whose_shots_were_written_by_hand_keeps_its_words(desk, monkeypatch):
    lay({"0": {"say": "The baker opens the door."}}); assert film(desk, monkeypatch) == script_of() and "made by code" in rows()[0]["note"]


def test_words_after_the_voices_are_too_late_and_a_new_making_gets_them_again_whole(told, monkeypatch):
    from whatifs import papermend as PMD
    lay({"3": {"who": ""}, "1": {"say": "Who is there?"}}); first = film(told, monkeypatch); told.lay(); assert film(told, monkeypatch) == first
    half = told_script(); half["lines"][3]["say"] = "Any cake left?"; half["paper"]["telling"] = TOLD.replace("bread", "cake"); json.dump(half, open(os.path.join(told.wd, "script.json"), "w", encoding="utf-8")); assert film(told, monkeypatch) == half
    lay({"4": {"say": "it asks."}}); PMD.at_film(told.p, half, told.wd, {"script": {}, "voice": {}}, NOW); assert rows()[1]["note"].startswith("too late")


def test_a_moment_told_elsewhere_takes_another_place_tone_and_feeling_and_names_who_it_names(told, monkeypatch):
    s = told_script(); s["paper"]["people"].append({"name": "Miller"}); s["lines"][4].update(name=["Miller"], tone="amused", say="Miller says.", felt="warm"); s["paper"]["telling"] = TOLD.replace("it says.", "Miller says."); s["rooms"][0]["also"] = ["gate"]
    json.dump(s, open(os.path.join(told.wd, "script.json"), "w", encoding="utf-8")); lay({"4": {"say": "it says.", "place": "gate", "tone": "troubled", "felt": "suspense"}, "2": {"say": "A goose stands there and looks at Miller."}})
    s["lines"][2]["name"] = []; json.dump(s, open(os.path.join(told.wd, "script.json"), "w", encoding="utf-8")); L = film(told, monkeypatch)["lines"]
    assert {k: L[4][k] for k in ("say", "place", "tone", "felt", "name")} == {"say": "it says.", "place": "gate", "tone": "troubled", "felt": "suspense", "name": []} and L[2]["name"] == ["Miller"]


def test_a_person_gets_another_voice_and_the_old_one_stays_on_the_row(told, monkeypatch):
    raw = json.dumps({"people": {"goose": {"voice": "man2"}}}); lay(None, raw=raw); got = film(told, monkeypatch); assert got["paper"]["people"][1] == {"name": "Goose", "voice": "MAN2"} and got["lines"] == told_script()["lines"] and kept(told.dir) == got
    assert CF._cast(got["lines"], got["paper"]["people"], got["paper"])["Goose"] == "MAN2"
    r, = rows(); assert r["note"].startswith("done") and json.loads(r["json"])["done"]["changed"]["voice of Goose"]["was"] == {"voice": ""}
    told.lay(); assert film(told, monkeypatch) == got      # a paper made anew gets it again


@pytest.mark.parametrize("people", [{"Swan": {"voice": "MAN2"}}, {"Goose": {"voice": "ROBOT"}}, {"Goose": {"name": "Duck"}}, ["Goose"]])
def test_a_voice_nobody_has_refuses_the_whole_row(told, monkeypatch, people):
    lay(None, raw=json.dumps({"lines": {"3": {"who": ""}}, "people": people})); assert film(told, monkeypatch) == told_script() and rows()[0]["note"].startswith("refused 2027-01-01, nothing was changed")


def test_a_person_gets_the_right_he_or_she_for_the_painter_and_for_the_voice(told, monkeypatch):
    """1 Jan 2027: a speaker the writer never listed got "he" from the voice that was free; the director is told that and draws a man."""
    s = told_script(); s["paper"]["people"][1].update(voice="MAN2", sex="he", child=False); json.dump(s, open(os.path.join(told.wd, "script.json"), "w", encoding="utf-8"))
    lay(None, raw=json.dumps({"people": {"goose": {"sex": "She", "voice": "woman3"}}})); got = film(told, monkeypatch); q = got["paper"]["people"][1]
    assert q == {"name": "Goose", "voice": "WOMAN3", "sex": "she", "child": False} and got["lines"] == s["lines"] and CF._cast(got["lines"], got["paper"]["people"], got["paper"])["Goose"] == "WOMAN3"
    from whatifs import flowplan as FP
    assert "- Goose: she" in FP.cast_head(CF.paper_people(got["paper"], got["lines"], "Darian"))
    done = json.loads(rows()[0]["json"])["done"]["changed"]; assert done["sex of Goose"]["was"] == {"sex": "he"} and done["voice of Goose"]["was"] == {"voice": "MAN2"}


def test_the_he_or_she_alone_takes_the_voice_along(told, monkeypatch):
    s = told_script(); s["paper"]["people"][1].update(voice="MAN2", sex="he", child=False); json.dump(s, open(os.path.join(told.wd, "script.json"), "w", encoding="utf-8"))
    lay(None, raw=json.dumps({"people": {"Goose": {"sex": "she"}}})); got = film(told, monkeypatch); assert CF.KINDS[CF._cast(got["lines"], got["paper"]["people"], got["paper"])["Goose"]] == "she"


@pytest.mark.parametrize("people", [{"Swan": {"sex": "she"}}, {"Goose": {"sex": "woman"}}, {"Goose": {"sex": ""}}, {"Goose": {}}, {"Goose": {"sex": "she", "voice": "MAN2"}}, {"Baker": {"sex": "she"}}])
def test_an_unknown_name_or_word_or_a_voice_that_does_not_fit_or_the_hero_refuses_the_row(told, monkeypatch, people):
    lay(None, raw=json.dumps({"people": people})); assert film(told, monkeypatch) == told_script() and rows()[0]["note"].startswith("refused 2027-01-01, nothing was changed")


def test_a_speaker_the_writer_never_listed_is_he_or_she_by_the_name_or_the_picture_of_the_own_line():
    lines = [{"who": "", "say": "A day.", "seen": "He waits."}, {"who": "piper", "say": "Out!", "seen": "Her words fly over the square."}, {"who": "old woman", "say": "Listen.", "seen": "The crowd turns."},
             {"who": "miller", "say": "No.", "seen": "He shakes his head."}, {"who": "piper", "say": "Please.", "seen": "She takes the Baker by the hand."}, {"who": "voice", "say": "So.", "seen": "He nods."}, {"who": "voice", "say": "Yes.", "seen": "She nods."}]
    paper = {"people": [{"name": "Baker", "sex": "he", "voice": "HE", "child": False}]}; CF.settle_people(paper, lines, "Darian"); by = {q["name"]: q for q in paper["people"]}
    assert {n: by[n]["sex"] for n in ("piper", "old woman", "miller")} == {"piper": "she", "old woman": "she", "miller": "he"} and by["voice"]["sex"] in ("he", "she")      # two answers are none: the free voice says it, as before
    assert all(CF.KINDS[q["voice"]] == q["sex"] for q in paper["people"]) and [q["name"] for q in paper["people"]][0] == "Baker" and by["piper"]["child"] is False
    was = json.dumps(paper); CF.settle_people(paper, lines, "Darian"); assert json.dumps(paper) == was


def named(): return dict(script_of(), chapters=[{"name": "Door Trouble", "line": 0}, {"name": "Beak First", "line": 2}], paper={"people": [], "moments": [
    {"line": 1, "hit_sound": "balloon_squeak", "build": []}, {"line": 2, "hit_sound": "snap", "build": [{"from": -1, "to": 0, "sound": "balloon_squeak"}, {"from": -1, "to": 0, "sound": "sigh"}]}]},
    rows=[dict(r, sound="balloon_squeak" if r["line"] == 2 else "") for r in script_of()["rows"]])


def put(d, row, script=None):
    with open(os.path.join(d.wd, "script.json"), "w", encoding="utf-8") as f: json.dump(script or named(), f)
    SF._store(d.p, "script", d.wd, ["script.json"]); lay(None, raw=json.dumps(row))


def test_a_chapter_gets_its_new_name_and_nothing_else_changes(desk):
    put(desk, {"chapters": {"2": "Goose Inside"}}); got = PMD.at_film(desk.p, named(), desk.wd, {"script": {}}, NOW); want = named(); want["chapters"][1]["name"] = "Goose Inside"
    assert json.dumps(got) == json.dumps(want) and kept(desk.dir) == want
    r, = rows(); assert r["note"].startswith("done 2027-01-01: chapter 2 changed") and json.loads(r["json"])["done"]["changed"]["chapter 2"] == {"was": {"name": "Beak First"}}


def test_a_line_where_no_chapter_begins_refuses_the_whole_row(desk):
    put(desk, {"chapters": {"0": "Goose Inside", "1": "No Such"}}); assert PMD.at_film(desk.p, named(), desk.wd, {"script": {}}, NOW) == named() and kept(desk.dir) == named()
    assert rows()[0]["note"].startswith("refused") and "no chapter begins at this line" in rows()[0]["note"]


def test_chapters_alone_are_taken_after_the_voices_but_not_with_lines_and_not_for_a_made_film(desk):
    put(desk, {"chapters": {"2": "Goose Inside"}}); lay(None, raw=json.dumps({"chapters": {"0": "Open Up"}, "lines": {"2": {"seen": NEW}}}))
    got = PMD.at_film(desk.p, named(), desk.wd, {"script": {}, "voice": {}}, NOW)
    assert [c["name"] for c in got["chapters"]] == ["Door Trouble", "Goose Inside"] and got["lines"] == named()["lines"] and rows()[1]["note"].startswith("too late")
    lay(None, "SCOLD", json.dumps({"chapters": {"0": "Open Up"}})); CF._keep(dict(desk.p, id="SCOLD"), NOW)
    core.store().update_where(ST.TAB, {"kind": CF.PAPER, "id": "SCOLD"}, {"short_id": "v1"}); PMD.visit(NOW)
    assert "made or closed" in rows("SCOLD")[0]["note"]


def test_a_sound_leaves_the_moments_their_build_and_their_hit(desk):
    put(desk, {"sounds_off": ["balloon_squeak"]}); got = PMD.at_film(desk.p, named(), desk.wd, {"script": {}}, NOW); m = got["paper"]["moments"]
    assert "balloon_squeak" not in json.dumps(got) and [x["sound"] for x in m[1]["build"]] == ["sigh"] and m[0]["hit_sound"] == "" and m[1]["hit_sound"] == "snap" and got["lines"] == named()["lines"]
    assert "sound balloon_squeak changed" in rows()[0]["note"] and PMD.again(named(), json.loads(rows()[0]["json"]))[0] == got


def test_a_sound_the_paper_does_not_hold_is_refused(desk):
    put(desk, {"sounds_off": ["toy_squeak"]}); assert PMD.at_film(desk.p, named(), desk.wd, {"script": {}}, NOW) == named()
    assert rows()[0]["note"].startswith("refused") and "does not hold this sound" in rows()[0]["note"]


# ------------------------------------------------------------------ 2 Jan 2027: a call in words, laid by the desk into a paper written before the field
CALL_ = {"who": "baker", "say": "come back here"}


def test_a_call_is_laid_on_a_line_of_the_narrator_and_taken_off_again(told, monkeypatch):
    from whatifs import calls as CALL
    lay({"2": {"call": CALL_}}); got = film(told, monkeypatch); was = told_script(); c = {"who": "baker", "say": "come back here!"}
    assert got["lines"][2] == dict(was["lines"][2], call=c) and got["rows"] == was["rows"] and got["paper"] == was["paper"] and [got["lines"][i] for i in (0, 1, 3, 4, 5, 6)] == [was["lines"][i] for i in (0, 1, 3, 4, 5, 6)]
    assert CALL.find(got["lines"], got["paper"]) == [{"line": 2, "who": "Baker", "say": "come back here!"}]
    r, = rows(); d = json.loads(r["json"]); assert r["note"].startswith("done 2027-01-01: 1 line changed (line 2)") and d["done"]["changed"]["2"]["was"] == {"call": ""}
    told.lay(); assert film(told, monkeypatch) == got      # a paper made anew from its older writing gets it again
    lay({"2": d["done"]["changed"]["2"]["was"]}); assert film(told, monkeypatch) == was


@pytest.mark.parametrize("bad, why", [
    ({"2": {"call": "come back"}}, "two to four words"), ({"2": {"call": {"who": "Baker"}}}, "two to four words"), ({"2": {"call": {"who": "Baker", "say": "come back here to me now"}}}, "two to four words"), ({"2": {"call": dict(CALL_, loud=1)}}, "two to four words"),
    ({"2": {"call": dict(CALL_, who="Swan")}}, "nobody of this film"), ({"2": {"call": dict(CALL_, who="Goose")}}, "a beast, a crowd"), ({"2": {"call": dict(CALL_, who="The Crowd")}}, "a beast, a crowd"), ({"3": {"call": CALL_}}, "not the narrator's"),
    ({"2": {"call": CALL_, "who": "Goose"}}, "not the narrator's"), ({"5": {"call": {"who": "Baker", "say": "the last loaf"}}}, "says the same words"), ({"4": {"call": {"who": "Baker", "say": "any bread left"}}}, "says the same words"),
    ({"2": {"call": CALL_}, "4": {"say": "it says, come back here."}, "3": {"call": ""}, "5": {"call": {"who": "Baker", "say": "come back here"}}}, "says the same words"),
    ({str(i): {"call": {"who": "Baker", "say": f"{w} now"}} for i, w in ((0, "wait"), (2, "stop"), (4, "run"), (6, "jump"))}, "three calls")])
def test_a_bad_call_refuses_the_row_with_its_reason(told, bad, why):
    s = told_script(); s["paper"]["people"].append({"name": "The Crowd"}); out, changed, no = PMD.mended(s, bad); assert out is s and not changed and any(why in x for x in no.values()), no


def test_a_call_after_the_voices_is_too_late(told):
    lay({"2": {"call": CALL_}}); s = told_script(); assert PMD.at_film(told.p, s, told.wd, {"script": {}, "voice": {}}, NOW) is s and rows()[0]["note"].startswith("too late")
