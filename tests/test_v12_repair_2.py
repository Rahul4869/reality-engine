"""v12 B7 step 2 - the archive is fetched once more; one story says why; the card offers what helps (DESIGN_B7 step 2 with its REVIEW CHANGE 4):
an archive that could not be read is downloaded once more (free, ONE try an episode, a D6 `repair` run with its repair memo to QA); `one_story`
names the fetch as its reason and never passes a film whose footage is not laid; the hold's card leaves out the Rewrite that would meet the same archive."""
import json, os
import pytest
from whatifs import core, opening as OPEN, publish as PUB, story as STORY, contract as CON, notify as NT
from whatifs.org import memos as MEM, repairs as RP, runner as RUN
from tests import test_v12_opening as T

EP = "EPB7S2"
FID = "opening_footage"

@pytest.fixture(autouse=True)
def loop(setting):
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE"); setting("LADDER_ON", "TRUE")
    return setting

def _runs(ep=EP): return [r for r in core.store().rows(RUN.STAB) if (r.get("dept"), r.get("trigger"), r.get("episode_id")) == ("D6", "repair", ep)]

def _memos(ep=EP): return MEM.find(None, live=False, type="repair_memo", episode_id=ep)

def _out(tmp_path, name="ep"):
    o = os.path.join(str(tmp_path), name); os.makedirs(o, exist_ok=True); return o

def _drive(monkeypatch, fail_first):
    """The offline Drive, counted; `fail_first` downloads fail before it serves the archive."""
    calls = []; real = PUB.drive_download
    def dl(*a, **k):
        calls.append(1)
        if len(calls) <= fail_first: raise OSError("the download stopped half way")
        return real(*a, **k)
    monkeypatch.setattr(PUB, "drive_download", dl); return calls

def _cards(ep=EP): return [r for r in NT.needs() if r["kind"] == "contract_hold" and r["episode_id"] == ep]

# ------------------------------------------------------------------ 1. the archive's one repair, where it is fetched
def test_a_broken_archive_is_fetched_once_more_and_the_film_opens_on_it(tmp_path, monkeypatch):
    d = T._ladder(); T._archive(tmp_path); out = _out(tmp_path); calls = _drive(monkeypatch, 1)
    first = OPEN.fetch(d, out); assert first["none"] == "broken" and "could not be read" in first["why"] and calls == [1]
    man = RP.refetch(EP, d, out, first)
    assert not man.get("none") and sorted(man["clips"]) == ["c0.mp4", "c1.mp4", "c2.mp4"] and man["short"] == T.SID and len(calls) == 2
    u = T._units(); assert OPEN.plan_report(d, OPEN.mark(T._shots(), u, man), u, man)[0] is True                  # the film opens on the fetched footage: check opening_footage passes, no hold
    assert len(_runs()) == 1 and len(_memos()) == 1 and RP.tried(EP, FID) == 1 and not _cards()
    rm = _memos()[0]; assert rm["links"]["act"] == "refetch" and rm["links"]["check"] == FID and rm["to_depts"] == ["D8"] and rm["session_id"] == _runs()[0]["id"]
    assert "could not be read" in rm["evidence"][0]["finding"]

def test_a_second_broken_fetch_is_not_tried_again(tmp_path, monkeypatch):
    d = T._ladder("SH209912040900", footage="nowhere.zip"); out = _out(tmp_path); calls = _drive(monkeypatch, 0)
    asked = []; real = RUN.work; monkeypatch.setattr(RUN, "work", lambda *a, **k: (asked.append(a[:2]), real(*a, **k))[1])
    first = OPEN.fetch(d, out); assert first["none"] == "broken"
    again = RP.refetch(EP, d, out, first); assert again["none"] == "broken" and len(calls) == 2 and len(_runs()) == 1 and RP.tried(EP, FID) == 1
    third = OPEN.fetch(d, out); assert RP.refetch(EP, d, out, third) is third                                     # ONE try an episode: produce does not repair a fetch the plan stage repaired in vain
    assert asked == [("D6", "repair")] and len(calls) == 3 and len(_runs()) == 1 and len(_memos()) == 1

def test_a_missing_archive_gets_no_fetch(tmp_path, monkeypatch):
    d = T._ladder("SH209912030900", footage=""); out = _out(tmp_path); calls = _drive(monkeypatch, 0)
    man = OPEN.fetch(d, out); assert man["none"] == "missing"
    assert RP.refetch(EP, d, out, man) is man and not calls and not _runs() and not _memos() and RP.tried(EP, FID) == 0
    for other in (None, "not a manifest", {"none": "override", "why": "w"}, {"none": "off", "why": "w"}): assert RP.refetch(EP, d, out, other) is other
    assert not _runs()

def test_a_half_unpacked_archive_is_thrown_away_first(tmp_path, monkeypatch):
    d = T._ladder(); T._archive(tmp_path); out = _out(tmp_path); wd = os.path.join(out, OPEN.DIR); os.makedirs(wd)
    import zipfile
    with zipfile.ZipFile(os.path.join(PUB._fake_drive(), T.SID + "_footage.zip")) as z: meta = z.read("short.json")
    with open(os.path.join(wd, "short.json"), "wb") as f: f.write(meta)                                          # the right Short's short.json ...
    with open(os.path.join(wd, "c0.mp4"), "wb") as f: f.write(b"not a clip")                                      # ... and a clip that cannot be read
    calls = _drive(monkeypatch, 0)
    first = OPEN.fetch(d, out); assert first["none"] == "broken" and not calls                                    # the folder looks here: the first fetch does not download
    man = RP.refetch(EP, d, out, first)
    assert not man.get("none") and sorted(man["clips"]) == ["c0.mp4", "c1.mp4", "c2.mp4"] and len(calls) == 1 and len(_runs()) == 1

def test_a_repair_run_that_stops_leaves_the_first_fetch_and_no_crash(tmp_path, monkeypatch):
    """REVIEW CHANGE 4: a repair run that raises (no servable knowledge, its emit, its lesson) leaves the first fetch - never a crashed episode."""
    d = T._ladder(); T._archive(tmp_path); out = _out(tmp_path); _drive(monkeypatch, 1)
    first = OPEN.fetch(d, out); assert first["none"] == "broken"
    def stops(*a, **k): raise RuntimeError("no servable knowledge for D6 'repair'")
    monkeypatch.setattr(RUN, "work", stops)
    assert RP.refetch(EP, d, out, first) is first

def test_a_two_try_class_gets_its_second_run_under_its_own_key(tmp_path, monkeypatch):
    """RULINGS_U1g 5: a try is its own step - the second try of a 2-try class runs under "opening_footage|2", never eaten by the runner's duplicate."""
    monkeypatch.setitem(RP.BOOK, FID, dict(RP.BOOK[FID], tries=2))
    d = T._ladder("SH209912050900", footage="nowhere.zip"); out = _out(tmp_path); calls = _drive(monkeypatch, 0)
    first = OPEN.fetch(d, out); assert first["none"] == "broken"
    second = RP.refetch(EP, d, out, first); assert second["none"] == "broken"
    third = RP.refetch(EP, d, out, second); assert third["none"] == "broken" and len(calls) == 3
    assert [(r.get("key"), r.get("status")) for r in _runs()] == [(f"{FID}|1", "ok"), (f"{FID}|2", "ok")] and RP.tried(EP, FID) == 2
    assert sorted(m["links"]["try"] for m in _memos()) == [1, 2]
    assert RP.refetch(EP, d, out, third) is third and len(_runs()) == 2 and len(calls) == 3                    # out of tries: no run, no download
    assert RP.issues(EP) == []

def test_a_try_already_on_record_as_done_is_not_run_again_and_says_so(tmp_path, monkeypatch, capsys):
    """RULINGS_U1g 5 (v): an "ok" run of this try that left no memo - the runner answers "duplicate"; the first fetch stands, said plainly, no TypeError."""
    RUN.work("D6", "repair", EP, lambda b: {"fixed": False}, measure=RP.m_repair, key=RP.run_key(EP, FID))      # as test_v12_repair_3's test_a_repair_run_without_its_memo_fails makes one
    assert [(r.get("key"), r.get("status")) for r in _runs()] == [(f"{FID}|1", "ok")]
    d = T._ladder("SH209912060900", footage="nowhere.zip"); out = _out(tmp_path); calls = _drive(monkeypatch, 0)
    first = OPEN.fetch(d, out); assert first["none"] == "broken" and len(calls) == 1; capsys.readouterr()
    assert RP.refetch(EP, d, out, first) is first and len(calls) == 1 and len(_runs()) == 1
    lines = capsys.readouterr().out.splitlines()                                                                # core.log prints each line: "[WARN] <job> <episode>: <words>"
    assert [l for l in lines if l.startswith("[WARN]") and "this try of the re-fetch is already on record as done - the first fetch stands" in l]
    assert not [l for l in lines if "TypeError" in l]

# ------------------------------------------------------------------ 2. one story says why, and never passes a film without its footage
def test_one_story_names_the_fetch_as_the_reason(setting):
    setting("ONE_STORY_ON", "TRUE"); d = T._ladder()
    why = f"the footage of Short {T.SID} could not be read (the download stopped half way)"
    assert STORY.report(d, {}, {"none": "broken", "short": T.SID, "why": why}) == (None, why)
    assert STORY.report(d, {}, {"none": "missing", "short": T.SID}) == (None, "the Short's footage is not here")
    r = CON.p_one_story({"d": d, "pkg": {}, "opening": {"none": "broken", "why": why}, "shots": []}); assert r[0] == CON.NA and r[1] == why

def test_one_story_does_not_pass_a_film_whose_footage_is_not_laid(setting):
    setting("ONE_STORY_ON", "TRUE"); d = T._ladder(); man = dict(T._man(), picture="a shadow peels off a brick wall at dusk")
    pkg = STORY.align({"thumb_prompt": "something else", "thumb_text": "GONE"}, d, man); u = T._units()
    assert STORY.report(d, pkg, man)[0] is True and STORY.report(d, pkg, man, OPEN.mark(T._shots(), u, man))[0] is True      # laid (or not asked): as before
    ok, why = STORY.report(d, pkg, man, T._shots())
    assert ok is None and why == "the Short's footage is not laid on the opening: check opening_footage judges that"
    assert CON.p_one_story({"d": d, "pkg": pkg, "opening": man, "shots": T._shots()})[0] == CON.NA
    assert CON.p_one_story({"d": d, "pkg": pkg, "opening": man, "shots": OPEN.mark(T._shots(), u, man)})[0] == CON.PASS

# ------------------------------------------------------------------ 3. the card offers what helps
def test_the_card_leaves_out_the_rewrite_that_cannot_help():
    failed = [(FID, "the footage of Short X could not be read")]
    extra, rw = RP.card(EP, failed, {"none": "broken", "why": "w"})
    assert rw is False and extra == "No picture money was spent. Its Short's footage could not be fetched. Approve anyway = it opens on its own pictures."
    assert RP.card(EP, failed, {"none": "missing", "why": "w"})[1] is False
    CON.owner_card(EP, "script", failed, extra, rewrite=rw); c = _cards()
    assert len(c) == 1 and extra in c[0]["text"] and [v for _l, v in json.loads(c[0]["buttons"])] == [f"CONTRACT WAIVE {EP} {FID}", f"DISCUSS contract {EP}"]
    RUN.work("D6", "repair", "EPB7S2B", lambda b: RP._out(b, "EPB7S2B", "script", [(FID, "w")], {"fixed": False}), measure=RP.m_repair, key=FID)
    assert RP.card("EPB7S2B", failed, {"none": "broken"})[0] == ("No picture money was spent. Its Short's footage could not be fetched (fetched once more automatically)."
                                                                  " Approve anyway = it opens on its own pictures.")

def test_the_card_is_as_before_for_any_other_hold(setting):
    plain = ("No picture money was spent.", True)
    assert RP.card(EP, [("joke_density", "a gap")], {"none": "broken"}) == plain and RP.card(EP, [(FID, "not laid")], T._man()) == plain
    assert RP.card(EP, [(FID, "x")], None) == plain
    setting("REPAIR_LOOP_ON", "FALSE"); assert RP.card(EP, [(FID, "x")], {"none": "broken"}) == plain; setting("REPAIR_LOOP_ON", "TRUE")
    CON.owner_card(EP, "script", [("joke_density", "a gap")], *plain); c = _cards()
    assert len(c) == 1 and [v for _l, v in json.loads(c[0]["buttons"])] == [f"CONTRACT FIX {EP} script", f"CONTRACT WAIVE {EP} joke_density", f"DISCUSS contract {EP}"]
    CON.owner_card("EPB7S2C", "script", [("joke_density", "a gap")], "No picture money was spent.")
    assert [l for l, _v in json.loads(_cards("EPB7S2C")[0]["buttons"])][0] == "Rewrite"
