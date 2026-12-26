"""ONE LONG FILM WALKED FROM ITS IDEA TO ITS PUBLIC HOUR (26 Dec 2026): the places where one file hands the film to the next. Offline, WI_FAKE=1."""
import copy, datetime as dt, json, os
import pytest
from whatifs import core, comiccheck as CC, comicfilm as CF, comicstage as CG, setfilm as SF, stagejob as SJ, stagewrite as SW
from tests.test_comicfilm import NOW, road, row, paper      # noqa: F401  (road is a fixture)
from tests.test_stagefilm import stage, stage_script      # noqa: F401  (stage is a fixture)

UTC = dt.timezone.utc


# ------------------------------------------------------------------ the public hour
def _public(setting, n, apart, most):
    """The public hours of n films finished `apart` days after each other, at `most` films a week; the Sheet's old cell says Saturday."""
    from whatifs import manage as MG
    setting("PUBLISH_DAYS", "Sat"); setting("COMIC_WEEK_FIRST", str(most)); setting("COMIC_WEEK_THEN", str(most)); out = []
    for k in range(n):
        now = dt.datetime(2027, 1, 4, 9, tzinfo=UTC) + dt.timedelta(days=apart * k); at = CF.publish_slot(now); out.append((now, core.parse_iso(at) if at else None)); fid = f"SCX{k}"
        core.store().append("Specials", [{"ts": core.iso(now), "id": fid, "kind": CF.KIND, "format": "comic", "title": f"t{k}", "status": "POSTED", "yt_id": f"v{k}"}]); CF._try(fid, {"n": 0, "at": at}, now)
    return [(a, b, b.astimezone(MG.ET).date() if b else None) for a, b in out]

@pytest.mark.parametrize("apart,most,wait", [(7 / 3, 3, 3), (7 / 5, 5, 3)])
def test_the_public_hour_keeps_pace_with_the_making(setting, apart, most, wait):
    got = _public(setting, 12, apart, most)
    assert all(b for _a, b, _d in got) and max((b - a).total_seconds() for a, b, _d in got) < wait * 86400 and len({d for _a, _b, d in got}) == 12

def test_films_finished_at_once_are_spread_over_the_week(setting):
    d = [x[2] for x in _public(setting, 3, 0, 3)]; assert [(b - a).days for a, b in zip(d, d[1:])] == [2, 2]

def test_the_old_roads_own_days_are_as_they_were(setting):
    from whatifs import manage as MG
    setting("PUBLISH_DAYS", "Sat"); assert {t.astimezone(MG.ET).weekday() for t in MG.next_slots(3, NOW)} == {5}


# ------------------------------------------------------------------ a fault of a shot: the same paper draws the same picture
SHOT = 9
def _mended(s, m, monkeypatch, wd):
    monkeypatch.setattr(SJ, "again", lambda p, k: None); monkeypatch.setattr(SF, "_store", lambda p, what, wd, names, note=None: kept.append(what)); kept = []; CF.mend({"id": "SC1"}, s, {"mend": [m]}, str(wd)); return kept

def test_a_shot_the_check_names_is_drawn_from_another_paper(monkeypatch, tmp_path):
    s = stage_script(); s["rows"][SHOT]["camera"]["view"] = "left"; was = copy.deepcopy(s["rows"]); m = CC._mend({"drawer": "stage"}, s["rows"], SHOT); assert m == {"scene": 8, "row": SHOT}
    assert "script" in _mended(s, m, monkeypatch, tmp_path); now = s["rows"]
    assert [i for i in range(len(was)) if was[i] != now[i]] == [SHOT] and now[SHOT]["camera"]["view"] == "front" and now[SHOT]["who"] == was[SHOT]["who"] and json.load(open(tmp_path / "script.json"))["rows"] == now
    _mended(s, m, monkeypatch, tmp_path); assert s["rows"][SHOT]["wants"] != was[SHOT]["wants"] and (s["rows"][SHOT]["line"], s["rows"][SHOT]["word"]) == (was[SHOT]["line"], was[SHOT]["word"])      # named once more: a plain shot by code

def test_a_card_that_cannot_be_read_gives_way_to_a_plain_shot():
    s = stage_script(); s["rows"][SHOT].update(kind="insert", who=[], insert={"what": "note", "text": "x", "with": ""}); s["rows"][SHOT]["camera"] = {"view": "front", "on": "note", "size": "thing", "move": "still"}
    assert SW.plainer(s["rows"], SHOT, s["lines"], s.get("paper"), s.get("rooms") or [])[SHOT]["kind"] == "scene"

def test_a_plainer_shot_that_would_bring_a_new_fault_is_not_taken(monkeypatch):
    s = stage_script(); s["rows"][SHOT]["camera"]["view"] = "left"; real = SW.hard_faults; n = []
    monkeypatch.setattr(SW, "hard_faults", lambda *a, **k: n.append(1) or real(*a, **k) + ([f"row 1: new {len(n)}"] if len(n) > 1 else [])); assert SW.plainer(s["rows"], SHOT, s["lines"], s.get("paper"), []) == s["rows"]

def test_a_film_of_the_old_drawer_names_its_scene_as_before():
    s = stage_script(); assert CC._mend({}, s["rows"], SHOT) == {"scene": 8}


# ------------------------------------------------------------------ the softer bed outlives the wait for the pictures
def test_a_line_mixed_softer_is_not_forgotten_while_the_pictures_are_drawn(stage, monkeypatch):
    from whatifs import stagewrite as W
    monkeypatch.setattr(W, "measure", lambda rows, *a: rows); monkeypatch.setattr(SJ, "again", lambda p, k: None); beds, real, n = [], CF.sound, []
    monkeypatch.setattr(CF, "sound", lambda p, sc, v, wd, under=0.0: beds.append(under) or real(p, sc, v, wd, under)); draws = SJ.scenes
    def scenes(*a, **k):
        n.append(1)
        if len(n) == 2: raise SF.Waits("its pictures are being drawn")
        return draws(*a, **k)
    monkeypatch.setattr(SJ, "scenes", scenes); stage.verdicts.append(("fail", {"why": "two", "mend": [{"line": 2}, {"scene": 8}]}))
    assert CF.run(NOW)["waits"]; r = CF.run(NOW + dt.timedelta(hours=1)); assert r["ok"], r
    assert beds == [0.0, 3.0]


# ------------------------------------------------------------------ the cover's clock
def test_the_cover_is_judged_from_the_public_hour_not_from_the_upload(road, monkeypatch):
    from whatifs import clickrules as CK
    monkeypatch.setattr(CK, "on", lambda: True); r = CF.run(NOW); assert r["ok"], r
    at = CF._tried(r["id"])["at"]; assert core.parse_iso(at) > NOW and CK.row(r["id"])["posted"] == at

def test_rows_of_two_kinds_under_one_films_id_never_overwrite_each_other():
    from whatifs import clickrules as CK, scenecut as SC, setplan as SPL, storyshort as ST
    kinds = [CF.PAPER, CF.REC, CK.ROW, SC.KIND]; get = lambda k: [json.loads(r["json"]) for r in ST.rows(k) if r["id"] == "SC7"]
    for n in (1, 2):
        for k in kinds: SPL._row(k, "SC7", NOW, json=json.dumps({"of": k, "n": n}))
    assert [get(k) for k in kinds] == [[{"of": k, "n": 2}] for k in kinds]

@pytest.fixture
def as_the_sheet(monkeypatch):
    """The practice store changes the first row of a key, the real Sheet every one (core.SheetStore.update): here it does as the Sheet does."""
    def update(self, tab, key_col, key, changes):
        hit = [r for r in self.d.get(tab, []) if str(r.get(key_col)) == str(key)]
        for r in hit: r.update({k: core._cell(v) for k, v in changes.items() if k in core.TABS[tab]})
        if hit: self.save()
        return bool(hit)
    monkeypatch.setattr(core.LocalStore, "update", update)

WRITERS = {"paper": lambda CK, SC: CF._keep({"id": "SC7", "title": "t", "n": 2}, NOW), "closed paper": lambda CK, SC: CF._close({"id": "SC7", "title": "t", "n": 2}, "made", NOW),
           "record": lambda CK, SC: CF.SPL._row(CF.REC, "SC7", NOW, json=json.dumps({"n": 2})), "cover note": lambda CK, SC: CK.note("SC7", NOW, n=2), "scene state": lambda CK, SC: SC._keep("SC7", {"n": 2}, NOW)}

@pytest.mark.parametrize("who", list(WRITERS))
def test_on_a_store_like_the_real_sheet_each_writer_changes_its_own_row_alone(as_the_sheet, who):
    from whatifs import clickrules as CK, scenecut as SC, storyshort as ST
    kinds = {"paper": CF.PAPER, "closed paper": CF.PAPER, "record": CF.REC, "cover note": CK.ROW, "scene state": SC.KIND}
    core.store().append(ST.TAB, [{"ts": core.iso(NOW), "id": "SC7", "kind": k, "short_id": "", "json": json.dumps({"of": k})} for k in dict.fromkeys(kinds.values())])
    WRITERS[who](CK, SC); rows = {r["kind"]: r for r in core.store().rows(ST.TAB) if r["id"] == "SC7"}; assert len(rows) == 4 and json.loads(rows.pop(kinds[who])["json"])["n"] == 2
    assert all(json.loads(r["json"]) == {"of": k} and not r["short_id"] for k, r in rows.items())

def test_a_public_films_paper_keeps_its_rounds_for_the_weeks_pace(road, monkeypatch):
    from whatifs import clickrules as CK
    monkeypatch.setattr(CK, "on", lambda: True); road.verdicts.append(("fail", {"why": "still", "mend": [{"scene": 8}]})); r = CF.run(NOW); assert r["ok"], r
    assert paper()[0][1].get("rounds") == 1 and paper()[0][1].get("plan")


# ------------------------------------------------------------------ a full month
def test_a_passed_film_waits_for_the_next_month_when_this_one_is_full(setting):
    from whatifs import publicdoor as DOOR
    setting("COMIC_ON", "TRUE"); setting("STORY_ON", "TRUE"); setting("COMIC_FILMS_MONTH", "1"); mk = lambda i, **k: dict({"ts": core.iso(NOW), "id": i, "kind": CF.KIND, "format": "comic", "title": i, "file": f"drive:{i}.mp4"}, **k)
    core.store().append("Specials", [mk("SC1", status="POSTED", yt_id="v1"), mk("SC2", status=DOOR.NO_VERDICT, yt_id="")]); DOOR.record("SC2", "pass", {"digest": "d"}, "d")
    assert DOOR.month_full(CF.KIND, "SC2", NOW) and CF.unsent(NOW) is None and CF.due(NOW) != "send"
    first = dt.datetime(2027, 1, 1, 0, 5, tzinfo=UTC); assert CF.unsent(first)["id"] == "SC2" and CF.due(first) == "send"      # by itself, in the first job of the new month
    assert first < core.parse_iso(CF.publish_slot(first)) < first + dt.timedelta(days=2)
