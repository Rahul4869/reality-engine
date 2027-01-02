"""ONE LONG FILM WITHOUT SHORTS (help desk 4, 25 Dec 2026): a paper file of the desk's, named once in the cell LONG_ALONE with the most rupees it may cost, made by the long film's own maker over as many jobs as it needs, put on YouTube PRIVATE; the sets stay off."""
import datetime as dt, json
import pytest
from whatifs import builds as BLD, core, governor as G, manage as MG, publicdoor as DOOR, publish as PUB, setfilm as SF, setplan as SPL, shorts2 as SH, storypics as PICS, storysound as SS
from tools.paper_rows import paper_rows
from tests.test_set_film import NOW, made, small      # noqa: F401 - fixture
from tests.test_story_run import road      # noqa: F401 - fixture

def paper():
    r = small(); r.update(id="the-photo", shorts=[], alone=True, question={"ask": "Where did the boy go?", "answer": "He is the lantern.", "words": ["lantern", "grandfather"]}); r["film"]["comment"] = "SIT or STAND?"
    for part in r["film"]["parts"]:
        for b in part["beats"]:
            for x in b["shots"]: x.pop("from", None); x.pop("beside", None)
    return r

@pytest.fixture
def leaf(road): return paper()      # written before `made` takes the first list away

@pytest.fixture
def one(leaf, made, monkeypatch, tmp_path, setting):
    """The set of the other tests is over, the sets are off; the paper lies in the folder of the long films that stand alone."""
    SPL.end(SPL.current(), "none: not this test", NOW); setting("SET_ON", "FALSE"); d = tmp_path / "alone"; d.mkdir(); (d / "the-photo.json").write_text(json.dumps(leaf), encoding="utf-8"); monkeypatch.setattr(SPL, "ALONE", str(d)); monkeypatch.setattr(SPL, "HERO", "MIRA")      # the hero of the tests' set
    monkeypatch.setattr("whatifs.contract._channel_lock", lambda: ""); setting("LONG_ALONE", "the-photo 3000"); return setting

def row(): return next((r for r in core.store().rows("Specials") if r.get("kind") == SF.KIND), None)

def test_nothing_happens_while_no_film_is_named_or_no_sum_stands_beside_it(one):
    for cell in ("", "the-photo", "3000", "another-film 900"): one("LONG_ALONE", cell); assert SF.due(NOW) == "", cell
    assert core.DEFAULTS["LONG_ALONE"][0] == "" and SPL.current() is None

def test_it_is_made_and_goes_up_private_and_never_a_second_time(one, monkeypatch, capsys):
    sent = []; up = PUB.yt_upload; monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: sent.append((a, k)) or up(*a, **k))
    assert SF.due(NOW) == "alone"; r = SF.run(NOW); assert r["ok"], r; assert row()["format"] == "alone" and SF.unsent() == [] and SF.due(NOW) == "up"      # the road that makes a film public never takes it
    assert SF.run(NOW)["ok"] and len(sent) == 1; a, k = sent[0]; assert k["privacy"] == "private" and k["category"] == "24" and k["ai_label"] is False and "0:00" in a[2] and "The Shorts about" not in a[2]
    assert row()["yt_id"] and row()["status"].startswith("PRIVATE") and SF.due(NOW) == "" and not SF.run(NOW)["ok"] and len(sent) == 1
    assert "SIT or STAND" not in capsys.readouterr().out      # the log is public, the film is not yet

def test_it_goes_on_in_the_next_job_and_buys_nothing_twice(one, monkeypatch):
    bought = []; buy = PICS.StandIn._buy; monkeypatch.setattr(PICS.StandIn, "_buy", lambda self, kind, key, *a, **k: bought.append((kind, key)) or buy(self, kind, key, *a, **k)); monkeypatch.setattr(SF, "_batch", lambda: 4)
    left = iter([80, 10]); monkeypatch.setattr(SH, "time_left_min", lambda: next(left, 10)); a = SF.run(NOW); assert a["waits"] and SF.due(NOW) == "alone"
    monkeypatch.setattr(SH, "time_left_min", lambda: None); b = SF.run(NOW); assert b["ok"] and b["id"] == a["id"] and len(bought) == len(set(bought))

def test_the_sum_beside_its_name_is_the_most_it_may_cost(one):
    one("LONG_ALONE", "the-photo 15"); r = SF.run(NOW); assert "Rs 15 is the most" in r["waits"] and not [x for x in core.store().rows("Cost_Log") if str(x.get("episode_id")) == r["id"]]
    assert SF.due(NOW) == "" and SF.due(NOW + dt.timedelta(days=3)) == "alone"

def test_the_ceiling_of_every_long_film_stands_above_that_sum(one): one("SET_COST_MAX_INR", "50"); assert SF.due(NOW) == "" and not SF.run(NOW)["ok"] and row() is None

def _lay(leaf, cut=None, change=None):
    """The paper as the desk lays it into tab Stories, in no order; cut = that row is missing, change = what a row says wrongly."""
    rows = paper_rows("alone", "the-photo", json.dumps(leaf), most=-(-len(json.dumps(leaf)) // 4)); assert len(rows) == 4
    if change: rows[1] = change(rows[1])
    core.store().append("Stories", [dict(r, ts=core.iso(NOW)) for i, r in enumerate(rows) if i != cut][::-1])

def test_its_script_lies_in_his_own_sheet_in_parts_and_its_words_stay_out_of_the_public_log(one, leaf, monkeypatch, tmp_path, capsys):
    """The repository is public, and the pipeline's Drive key opens only what it made itself (help desk 4, 25 Dec 2026): the script of a film that is not out lies in tab Stories, a cell holds 50,000 characters."""
    (tmp_path / "alone" / "the-photo.json").unlink(); assert SF.due(NOW) == ""; _lay(leaf); assert SF.due(NOW) == "alone" and SPL.alone()["film"]["title"] == leaf["film"]["title"]
    say = leaf["film"]["parts"][0]["beats"][0]["lines"][0]["say"]; core.log(say); assert say not in capsys.readouterr().out
    monkeypatch.setattr(SH, "time_left_min", lambda: 10); assert SF.run(NOW)["waits"]; core.store().update("Stories", "kind", "alone", {"json": "gone"}); assert SPL.alone()      # once it is begun its own row holds it
    assert say not in capsys.readouterr().out

@pytest.mark.parametrize("how, why", [({"cut": 2}, "part 3 of 4 is missing"), ({"change": lambda r: dict(r, json=r["json"][:-1])}, "characters"), ({"twice": True}, "stands there twice"),
                                      ({"change": lambda r: dict(r, json=r["json"].replace("e", "a", 1))}, "not letter for letter"), ({"change": lambda r: dict(r, note="")}, "does not say which part it is")])
def test_a_paper_that_is_not_whole_makes_nothing_and_says_why(one, leaf, tmp_path, capsys, how, why):
    (tmp_path / "alone" / "the-photo.json").unlink(); how = dict(how); two = how.pop("twice", False); _lay(leaf, **how)
    if two: _lay(leaf)
    assert SF.due(NOW) == ""; out = capsys.readouterr().out; assert why in out and leaf["film"]["parts"][0]["beats"][0]["lines"][0]["say"] not in out

def test_the_desks_rows_fit_a_cell_and_give_the_text_back(one):
    from whatifs import storyshort as ST
    text = json.dumps({"a": "word " * 32000}); rows = paper_rows("proof", "snore", text); assert len(rows) == 4 and all(len(r["json"]) <= 45000 for r in rows)
    core.store().append("Stories", rows); assert ST.paper_of("proof", "snore") == json.loads(text) and ST.paper_of("alone", "snore") is None and ST.paper_of("proof", "snor") is None

def test_a_laid_paper_is_no_story_of_the_shorts(one, leaf):
    """It is never picked, never counted as stock, never told as past."""
    from whatifs import storyshort as ST
    was = (len(ST.shelf()), ST.ready_n(NOW), len(ST.past(ahead=True))); _lay(leaf); assert (len(ST.shelf()), ST.ready_n(NOW), len(ST.past(ahead=True))) == was

def test_nothing_while_he_paused(one): one("PAUSED", "TRUE"); assert SF.run(NOW).get("skipped") and row() is None

def test_a_paper_with_a_fault_is_not_made(one, leaf, tmp_path):
    p = leaf; p["film"]["title"] = "What if [NAME]?"; (tmp_path / "alone" / "the-photo.json").write_text(json.dumps(p), encoding="utf-8"); assert SF.due(NOW) == ""

def test_a_sound_that_is_not_there_holds_the_film_before_anything_is_bought(one, leaf, tmp_path, capsys):
    """In a Short a sound without a recording is left out; this film's story hangs on its tune, so it waits."""
    leaf["film"]["parts"][0]["beats"][0].setdefault("sound", {}).setdefault("hits", []).append({"what": "tune_of_nobody", "shot": 1, "at": 0.2}); (tmp_path / "alone" / "the-photo.json").write_text(json.dumps(leaf), encoding="utf-8")
    assert SF.due(NOW) == "" and "tune_of_nobody" in capsys.readouterr().out and not core.store().rows("Cost_Log")

def test_the_photos_own_sounds_are_there_and_no_other_story_is_offered_them():
    own = {n for n, x in SS.library().items() if x.get("film") == "the-photo"}; assert own == {"tune_iron_five", "tune_iron_two", "tune_whistle_five", "tune_whistle_two", "triangle_two", "iron_breaks"}
    assert all(SS._rec(n) is not None for n in own) and not {n for n, x in SS.library().items() if x.get("film")} & set(SS.placed())

def test_the_sets_never_take_it_for_theirs(one, monkeypatch):
    monkeypatch.setattr(SH, "time_left_min", lambda: 10); assert SF.run(NOW)["waits"]; one("SET_ON", "TRUE"); assert SPL.current() is None and SF.due(NOW) == "alone"

def test_the_tick_starts_its_job_with_the_sets_off(one, monkeypatch):
    went = []; monkeypatch.setattr(BLD, "dispatch", lambda w, i: went.append((w, i)) or True); monkeypatch.setattr(MG, "_gh", lambda *a, **k: {"workflow_runs": []}); assert SF.start(NOW) and went == [("special.yml", {"kind": "set"})]
    one("LONG_ALONE", ""); assert not SF.start(NOW + dt.timedelta(days=1))

def test_a_long_film_of_a_set_is_filed_as_entertainment_too():
    import inspect; from whatifs import spinoff as SPO; assert 'category="24" if kind == "setfilm" else None' in inspect.getsource(SPO._publish_long)

# ------------------------------------------------------------------ in the pause (help desk 4, 25 Dec 2026): the desk starts this one film by hand, nothing else moves
def _cli(monkeypatch, capsys, *a):
    import sys
    from whatifs import cli
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", *a]); cli.main(); return capsys.readouterr().out.strip().splitlines()[-1]

def test_in_the_pause_a_start_by_hand_makes_the_named_film_and_puts_it_up_private(one, monkeypatch, capsys):
    sent = []; up = PUB.yt_upload; monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: sent.append(k) or up(*a, **k))
    monkeypatch.setattr("whatifs.contract._channel_lock", lambda: "the pipeline is paused"); monkeypatch.setattr("whatifs.launch.uploads_open", lambda: True); one("PAUSED", "TRUE")
    a = json.loads(_cli(monkeypatch, capsys, "special", "--kind", "set", "--rehearse")); assert a["ok"] and row()["format"] == "alone" and not sent
    b = json.loads(_cli(monkeypatch, capsys, "special", "--kind", "set", "--rehearse")); assert b["ok"] and b["did"] == "up" and [k["privacy"] for k in sent] == ["private"]
    assert core.S("PAUSED", bool) and not json.loads(_cli(monkeypatch, capsys, "special", "--kind", "set", "--rehearse"))["ok"] and len(sent) == 1

def test_in_the_pause_everything_else_stands_still(one, monkeypatch, capsys):
    """The sets are on and a set is due: neither the job by itself, nor the tick, nor a start by hand touches it; with no film named the start by hand makes nothing; when he is not paused it is refused."""
    monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: pytest.fail("a job was started")); one("PAUSED", "TRUE"); one("SET_ON", "TRUE"); assert not SF.start(NOW)
    assert _cli(monkeypatch, capsys, "special", "--kind", "set") == "paused - nothing to do" and SF.run(NOW).get("skipped") and row() is None
    one("LONG_ALONE", ""); monkeypatch.setattr(SPL, "may_plan", lambda *a, **k: True); monkeypatch.setattr(SPL, "plan", lambda *a, **k: pytest.fail("a set was planned")); assert SF.due(NOW) == "plan"
    assert not json.loads(_cli(monkeypatch, capsys, "special", "--kind", "set", "--rehearse"))["ok"] and row() is None
    one("LONG_ALONE", "the-photo 3000"); one("PAUSED", "FALSE"); assert _cli(monkeypatch, capsys, "special", "--kind", "set", "--rehearse").startswith("refused: ") and row() is None

def test_a_named_comic_film_is_started_by_hand_while_the_pipeline_runs_and_nothing_else_is(one, monkeypatch, capsys):
    """2 Jan 2027 (desk 6): two films had to be made by the machine alone without pausing everything else."""
    from whatifs import comicfilm as CF
    ran = []; monkeypatch.setattr(CF, "run", lambda now=None, hand=False: ran.append(hand) or {"ok": True, "did": "film"}); one("PAUSED", "FALSE"); go = lambda *a: _cli(monkeypatch, capsys, "special", "--kind", *a, "--rehearse")
    for cell in ("comic queen", "comic queen voices 90"): one("LONG_ALONE", cell); assert json.loads(go("set"))["ok"]
    assert ran == [True, True]      # by hand = private, no card
    for cell in ("", "comic", "comic queen file", "comic voices", "the-photo 3000"): one("LONG_ALONE", cell); assert go("set").startswith("refused: "), cell
    one("LONG_ALONE", "comic queen")
    for kind in ("short", "ownshort"): assert go(kind).startswith("refused: "), kind      # a trial Short and an own Short still need the pause
    assert len(ran) == 2
    import yaml; job = next(iter(yaml.safe_load(open(".github/workflows/special.yml", encoding="utf-8"))["jobs"].values())); assert "inputs.kind == 'set' && 'film'" in job["concurrency"]["group"]      # never beside the clock's own film job

def test_a_pause_still_stops_the_film_of_a_job_that_started_before_it(one, monkeypatch):
    real = SF._clock; monkeypatch.setattr(SF, "_clock", lambda need: one("PAUSED", "TRUE") or real(need)); r = SF.run(NOW); assert "paused" in r["waits"] and row() is None

def test_a_picture_that_is_like_an_earlier_one_is_drawn_from_it(leaf, one, tmp_path, monkeypatch):
    """25 Dec 2026: the words said "the second reference picture is an earlier picture", and none was sent: one photo with one thing changed in it would have been two photos."""
    from whatifs import storyshort as ST
    xs = [x for part in leaf["film"]["parts"] for b in part["beats"] for x in b["shots"]]; own = [n for n, x in enumerate(xs, 1) if not x.get("same") and not x.get("back")]; early, late = own[0], own[2]
    xs[late - 1]["like"] = early; (tmp_path / "alone" / "the-photo.json").write_text(json.dumps(leaf), encoding="utf-8"); sent = {}
    pics = PICS.StandIn.pictures; monkeypatch.setattr(PICS.StandIn, "pictures", lambda self, st, want, refs: sent.update({k: [str(r) for r in PICS._many(refs.get(k))] for k, _w, _n in want}) or pics(self, st, want, refs))
    r = SF.run(NOW); assert r["ok"], r; assert sent[late][-1].endswith(f"p{early:03d}.png") and not [k for k, v in sent.items() if k != late and v and v[-1].endswith(".png") and "p0" in v[-1]]

@pytest.fixture
def steps(one, monkeypatch):
    """What every start buys: [(kind, shot)], emptied by the test."""
    bought = []; buy = PICS.StandIn._buy; monkeypatch.setattr(PICS.StandIn, "_buy", lambda self, kind, key, *a, **k: bought.append((kind, key)) or buy(self, kind, key, *a, **k)); return bought

def job(**kw):
    """One start, as it is online: a new process, so the film's own count of what it bought begins anew."""
    PICS._FILM.clear(); return SF.run(NOW, **kw)

def test_it_stops_after_the_first_pictures_that_the_desk_named(one, steps):
    """The owner's yes of 25 Dec 2026 is Rs 976 in all: a few pictures first, the desk looks at them, then the rest, the clips last."""
    wide = lambda: sorted(k for kind, k in steps if kind == "pic_google_wide"); one("LONG_ALONE", "the-photo 3000 look 1,6"); a = job(by_hand=False); assert "the desk looks" in a["waits"] and wide() == [1, 6] and not [k for k, _ in steps if k.startswith("clip")]
    steps.clear(); b = job(); assert "the desk looks" in b["waits"] and steps == []      # started again with the same words it buys nothing
    one("LONG_ALONE", "the-photo 3000"); c = job(); assert c["ok"] and c["id"] == a["id"] and wide() and not {1, 6} & set(wide()) and "pic_google" not in [k for k, _ in steps]

def test_a_first_picture_is_drawn_again_once_by_its_new_words_and_the_others_stay(one, steps, leaf, tmp_path):
    from whatifs import storyshort as ST
    one("LONG_ALONE", "the-photo 3000 look 1,6"); job(); steps.clear(); x = [x for part in leaf["film"]["parts"] for b in part["beats"] for x in b["shots"]][5]; x["start"] = "Mira holds a green umbrella under the clock."; (tmp_path / "alone" / "the-photo.json").write_text(json.dumps(leaf), encoding="utf-8")
    one("LONG_ALONE", "the-photo 3000 look 1,6 anew 6"); job(); assert steps == [("pic_google_wide", 6)] and "umbrella" in ST.shots(SPL.alone()["film"]["script"])[5]["start"]
    job(); assert len(steps) == 1; one("LONG_ALONE", "the-photo 3000"); r = job(); assert r["ok"] and sorted(k for kind, k in steps if kind == "pic_google_wide").count(6) == 1

def test_a_first_picture_that_nobody_could_make_ends_nothing(one, steps, monkeypatch):
    """Later a lost first picture is the end of the film; while the desk looks, it is said and may be asked for again."""
    monkeypatch.setattr(PICS, "look", lambda f, fs, k, *a, **q: {"faults": [("arm", "a third arm")], "appeal": 2.0, "draw": "two arms"} if k == 1 else {"faults": [], "appeal": 7.0, "draw": ""}); one("LONG_ALONE", "the-photo 3000 look 1,6")
    r = job(); assert "shot 1" in r["waits"] and "shot 6" not in r["waits"] and SPL.alone(); monkeypatch.setattr(PICS, "look", lambda *a, **q: {"faults": [], "appeal": 7.0, "draw": ""}); steps.clear(); assert "the desk looks" in job()["waits"] and {k for _, k in steps} == {1}

def test_a_paper_whose_spoken_words_changed_after_its_voices_is_not_taken(one, steps, leaf, tmp_path):
    from whatifs import storyshort as ST
    one("LONG_ALONE", "the-photo 3000 look 1"); job(); leaf["film"]["parts"][0]["beats"][0]["lines"][0]["say"] = "Another line is said here."; (tmp_path / "alone" / "the-photo.json").write_text(json.dumps(leaf), encoding="utf-8")
    assert "Another line" not in json.dumps(ST.spoken(SPL.alone()["film"]["script"]))

def test_a_named_shot_without_a_picture_of_its_own_is_said_and_never_starts_the_rest(one, steps, capsys):
    one("LONG_ALONE", "the-photo 3000 look 1,3"); job(); assert "shot 3 has no picture of its own" in capsys.readouterr().out; steps.clear()
    one("LONG_ALONE", "the-photo 3000 look 3 anew 1"); r = job(); assert "the desk looks" in r["waits"] and steps == [("pic_google_wide", 1)]

# ------------------------------------------------------------------ the fault hunt of 25 Dec 2026: its money, its one upload, its row
def _whole(): return next(p for p in SPL.sets() if p.get("alone"))

def test_what_the_free_machine_does_not_bring_is_bought_only_inside_the_films_own_sum(monkeypatch):
    """The start counts a share of the pictures as free; when they are bought after all, the film's most still holds: less what is spent, less the looks and the judge that are to come."""
    import os
    with open(os.path.join(SPL.DOOR, "set-one.json"), encoding="utf-8") as f: p = SPL.read(json.load(f))
    ep = "SFCAP"; p["film"]["most"] = 100.0; fs = p["film"]["script"]; by = [SF.WideStandIn(ep, ".")]; monkeypatch.setattr(SF, "price", lambda *a, **k: {"inr": 40.0, "lines": {"pictures": 10.0, "clips": 0.0, "looks at them": 20.0, "judge": 10.0}})
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": ep, "item": "image", "inr": 50}]); PICS._count(ep)["spent"] = -9.0      # a sheet that nobody billed
    SF.counted(p, ep, by, SPL.drawn(fs), SPL.clips(fs), 500.0); c = PICS._count(ep); assert c["most"] == pytest.approx(20.0) and c["spent"] == 0.0

def test_a_film_whose_sum_ends_half_way_waits_for_money_and_is_not_given_up(one, made, steps, monkeypatch):
    real = SF.counted
    def tight(p, ep, by, *a): real(p, ep, by, *a); PICS._count(ep)["most"] = 2 * by[-1]._price(by[-1].PICTURE)
    monkeypatch.setattr(SF, "counted", tight); r = job(); assert r.get("waits", "").startswith("money"), r; assert SPL.alone() and any("waits for money" in x for x in made)
    n = len([1 for kind, _ in steps if kind == "pic_google_wide"]); had = {k for what in SF._rows(SPL.alone()) if what.startswith("pictures") for k in [what]}; assert n >= 2 and had
    monkeypatch.setattr(SF, "counted", real); PICS._FILM.clear(); r = SF.run(NOW + dt.timedelta(days=2)); assert r["ok"], r

def test_an_order_whose_job_died_counts_as_spent_on_its_film():
    o = lambda cid, ep, item, state, inr: {"cid": cid, "ts": core.iso(NOW), "episode_id": ep, "item": item, "provider": "x", "inr": inr, "number": "", "state": state, "job": "1"}
    core.store().append("Orders_Out", [o("a", "SF1", "clip", "out", 20.5), o("b", "SF1", "a film", "out", 900), o("c", "SF1", "image", "back", 5), o("d", "SF2", "image", "out", 7)]); core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "SF1", "item": "image", "inr": 4}])
    assert SF._spent("SF1") == pytest.approx(24.5)

def test_an_upload_whose_job_died_is_held_and_told_and_never_sent_again(one, made, monkeypatch):
    assert SF.run(NOW)["ok"]; seen = []; real = PUB.yt_upload
    def dies(*a, **k): seen.append(row()["status"]); raise KeyboardInterrupt
    monkeypatch.setattr(PUB, "yt_upload", dies)
    with pytest.raises(KeyboardInterrupt): SF.run(NOW)
    assert seen == ["SENDING"]; monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: seen.append("again") or real(*a, **k)); made.clear()
    assert SF.due(NOW) == "up" and not SF.run(NOW)["ok"] and seen == ["SENDING"] and row()["status"] == "HELD" and len(made) == 1 and "never be there twice" in made[0] and SF.due(NOW) == ""

def test_a_full_quota_leaves_it_to_the_next_start(one, monkeypatch):
    from whatifs import drift as DR
    was = SF.run(NOW)["status"]; real = PUB.yt_upload; monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: (_ for _ in ()).throw(DR.QuotaHeld("full"))); SF.run(NOW); assert row()["status"] == was and SF.due(NOW) == "up"
    monkeypatch.setattr(PUB, "yt_upload", real); assert SF.run(NOW)["ok"] and row()["yt_id"]

def test_words_that_could_not_be_kept_never_leave_the_film_without_its_paper(one, monkeypatch):
    real = SF._store; monkeypatch.setattr(SF, "_store", lambda p, what, *a, **k: (_ for _ in ()).throw(OSError("full")) if what == "words" else real(p, what, *a, **k))
    r = SF.run(NOW); assert r["ok"] and _whole()["over"] == r["id"]; assert SF.run(NOW)["ok"] and row()["yt_id"] and "on YouTube" in row()["checks"]

def test_a_film_whose_paper_was_not_closed_still_goes_up_once(one, monkeypatch):
    real = SPL.end; monkeypatch.setattr(SPL, "end", lambda *a, **k: (_ for _ in ()).throw(OSError("the Sheet is away"))); assert not SF.run(NOW)["ok"] and row() and not _whole()["over"]
    monkeypatch.setattr(SPL, "end", real); assert SF.run(NOW)["ok"] and row()["yt_id"] and _whole()["over"] == row()["id"] and SF.due(NOW) == ""

def test_the_films_row_names_what_fell_back(one, monkeypatch):
    """The desk looks at the film with this list in its hand."""
    from whatifs import art as ART, storylarge as LARGE, storyshort as ST
    xs = ST.shots(SPL.alone()["film"]["script"]); must = {1} | {i for i, x in enumerate(xs, 1) if x["hero"]} | {j for i, x in enumerate(xs, 1) if x["clip"] or x["back"] for j in (i, x.get("same"))}; k = next(k for k in SPL.drawn(SPL.alone()["film"]["script"]) if k not in must)
    monkeypatch.setattr(PICS, "look", lambda f, fs, n, *a, **q: {"faults": [("arm", "a third arm")] if n == k else [], "appeal": 5.0, "draw": ""}); monkeypatch.setattr(LARGE, "on", lambda: True); monkeypatch.setattr(LARGE, "larger", lambda *a: (_ for _ in ()).throw(RuntimeError("no room")))
    monkeypatch.setattr(ART, "compose_thumbnail", lambda *a, **q: (_ for _ in ()).throw(RuntimeError("no font"))); r = SF.run(NOW); assert r["ok"], r
    said = r["checks"].split(" | ")[1]; assert f"another shot's picture: {k}" in said and "not enlarged: 1" in said and "no thumbnail" in said and r["checks"].startswith("not proven")

# ------------------------------------------------------------------ its voices (help desk 4, 25 Dec 2026)
def test_its_voices_count_as_spent_on_the_film():
    """A voice is booked as "<film>|short" (storyvoice.speak): the film's stop never saw it."""
    core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": "SF1|short", "item": "voice", "inr": 100}, {"ts": core.iso(), "episode_id": "SF12", "item": "image", "inr": 9}])
    core.store().append("Orders_Out", [{"cid": "v", "ts": core.iso(NOW), "episode_id": "SF1|short", "item": "voice", "provider": "x", "inr": 7, "number": "", "state": "out", "job": "1"}]); assert SF._spent("SF1") == pytest.approx(107)

@pytest.fixture
def voices(one, monkeypatch):
    """Every piece that the voice is asked for; the second one fails once."""
    from whatifs import storyvoice as SV, voice as V
    asked = []; real = SV.speak; monkeypatch.setattr(SF, "VOICE_S", 5.0)
    def speak(st, ep, wd):
        asked.append([l["say"] for b in st["beats"] for l in b["lines"]])
        if len(asked) == 2: raise V.NewVoiceOnce("the Shorts' voice could not speak: the seller is away")
        return real(st, ep, wd)
    monkeypatch.setattr(SV, "speak", speak); return asked

def test_a_spoken_piece_is_never_bought_twice(one, voices):
    a = job(); assert not a["ok"] and len(voices) == 2; b = SF.run(NOW + dt.timedelta(days=2)); assert b["ok"], b
    from whatifs import storyshort as ST
    assert len(voices) >= 3 and voices.count(voices[0]) == 1 and voices.count(voices[1]) == 2; said = [l["say"] for l in ST.spoken(_whole()["film"]["script"])]; assert row()["script"].split("\n") == said and len(said) > 2

def test_a_piece_that_was_cut_otherwise_is_not_taken_for_this_one(one, voices, monkeypatch):
    from whatifs import storyshort as ST
    job(); monkeypatch.setattr(SF, "VOICE_S", 50.0); b = SF.run(NOW + dt.timedelta(days=2)); assert b["ok"], b; assert row()["script"].split("\n") == [l["say"] for l in ST.spoken(_whole()["film"]["script"])]

def test_a_voice_that_cannot_speak_costs_no_job_and_is_told(one, voices, made):
    made.clear(); a = job(); assert a.get("waits", "").startswith("voice") and int(SPL.alone()["film"]["jobs"]) == 0, a; assert len(made) == 1 and "waits for its voice" in made[0] and "the seller is away" in made[0] and "Shorts' voice" not in made[0]
    assert SF.due(NOW) == "" and SF.due(NOW + dt.timedelta(days=2)) == "alone" and SF._alone_due(NOW, paused=True) == "alone"      # the tick rests a day, a start by hand does not

def test_its_voices_are_priced_by_the_letters_that_are_spoken(monkeypatch):
    """25 Dec 2026: by the second the closed paper of 577 s was priced at Rs 162 for its voices; the seller is paid by the letter, and a story film is silent for long: the film would have waited for money for ever."""
    import os
    from whatifs import eleven as EL, storyrun as STR, storyvoice as SV
    monkeypatch.setenv("FAL_KEY", "made-up")
    with open(os.path.join(SPL.DOOR, "set-one.json"), encoding="utf-8") as f: p = SPL.read(json.load(f))
    fs = p["film"]["script"]; sec = SPL.planned(fs)[-1]["end"]; n = sum(len(EL.say(u)) + 1 for u, _s in SV._units(fs)); x = SF.extra(p); assert x["letters"] == n
    got = SF.price(10, 2, sec, 30, writing=False, **x)["lines"]["voices"]; assert got == pytest.approx(n / 1000 * core.S("PRICE_ELEVEN_V4_USD_1K", float) * core.S("USD_INR", float) * (1 + STR.AGAIN), abs=0.2) and got < SF.price(10, 2, sec, 30, writing=False)["lines"]["voices"]

def test_a_piece_that_is_kept_is_not_priced_again(one, voices):
    """It is counted as spent already: counted twice, a film near its stop whose voice broke once would wait for money for ever."""
    from whatifs import eleven as EL, storyvoice as SV
    job(); p = _whole(); have = {k: json.loads(r["json"]) for k, r in SF._rows(p).items()}; assert list(have) == ["voice0"]; n = 0; fs = p["film"]["script"]
    for b in fs["beats"]:
        if [l["say"] for l in b["lines"]] == voices[0]: n = sum(len(EL.say(u)) + 1 for u, _s in SV._units(dict(fs, beats=[b])))
    assert n and SF.extra(p)["letters"] - SF.extra(p, have)["letters"] == n

REAL_DOOR = G.extras_allowed      # `made` puts a door in its place that is always open
def _purse(inr): core.store().append("Cost_Log", [{"ts": core.iso(), "item": "gemini_pro", "provider": "google", "inr": inr, "role": "drift", "basis": "logged"}]); core._base["v"] = None

def test_the_purse_for_research_never_holds_a_film(one, setting, monkeypatch):
    """25 Dec 2026, December's own rows: research had used Rs 1082 of its Rs 1170, and a film of Rs 946 was refused in a month with Rs 12058 left. A film is no research; the guard and the Shorts' money still hold it."""
    monkeypatch.setattr(G, "extras_allowed", REAL_DOOR); setting("GROWTH_ALLOWANCE_INR", "1170"); setting("BUDGET_CEILING_INR", "15203"); setting("BUDGET_FLOOR_INR", "15203"); setting("SHORTS_GUARD_ON", "FALSE"); setting("LONG_ALONE", "the-photo 976"); _purse(1082)
    assert "growth allowance" in G.extras_allowed(945.6, kind="extra")[1] and G.extras_allowed(945.6, kind="film") == (True, "ok"); r = SF.run(NOW); assert r["ok"], r

def test_past_the_purse_a_film_still_leaves_the_shorts_their_money_and_stops_at_the_guard(setting):
    for k in ("SHORTS_GUARD_ON", "SHORTS_TRACK_ON", "SPLIT_ON"): setting(k, "TRUE")
    setting("SHORTS_PER_MONTH", "12"); setting("GROWTH_ALLOWANCE_INR", "1170"); setting("BUDGET_CEILING_INR", "15203"); setting("BUDGET_FLOOR_INR", "15203"); cap = G.cap_inr(); near = cap * core.S("BUDGET_GUARD_PCT", float) / 100.0
    ok, why = G.extras_allowed(near - 10, kind="film"); assert not ok and "protect production" in why      # the Shorts still to come keep theirs
    _purse(near); ok, why = G.extras_allowed(200, kind="film"); assert not ok and "guard" in why
