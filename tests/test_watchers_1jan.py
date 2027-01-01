"""1 Jan 2027, mends 9 and 11: who watches the judges, and who watches the learning, once nobody looks any more. All offline: no model, no network."""
import datetime as dt, json, os
import pytest, yaml
from whatifs import badrule as BR, comicfilm as CF, comicidea as CI, comicwrite as CW, core, decided as DEC, digests as DG, direction as DIR, flowplan as FP, leavelook as LL, levelexam as LE, lessons as LS, lifetime as LIFE, manage as MG, models as M, worse as W
from whatifs.org import audit as AUD, learning as LRN, risk as RISK

NOW = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)
D = dt.timedelta(days=1)
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _idea(n, age, **more):
    core.store().append("Stories", [{"ts": core.iso(NOW - age * D), "kind": "comicidea", "id": n, "title": f"Title {n}", "json": json.dumps(dict({"title": f"Title {n}", "wish": "w", "state": "waiting"}, **more))}])

def _order(): return [r["id"] for r, _d in CF.ideas(NOW)]

def _paper(fid, **more):
    core.store().append("Stories", [{"ts": core.iso(NOW - 2 * D), "kind": CF.PAPER, "id": fid, "json": json.dumps(dict({"id": fid, "title": "A title", "begun": core.iso(NOW - 2 * D)}, **more))}])

def _book(): return json.loads(core.S("BAD_RULE_BOOK") or "{}")

def _film(fid, age, **kw):
    core.store().append("Specials", [dict({"ts": core.iso(NOW - age * D), "id": fid, "kind": "setfilm", "title": "What If " + fid, "format": "comic", "status": "POSTED", "yt_id": "yt_" + fid, "sec": 600}, **kw)])


# ------------------------------------------------------------------ the waiting ideas: by strength
def test_a_weak_old_idea_beside_a_strong_new_one_loses_and_age_decides_among_equals():
    _idea("weakold", 30, best=3); _idea("strongnew", 1, best=9); _idea("even2", 5, best=6); _idea("even1", 9, best=6)
    assert _order() == ["strongnew", "even1", "even2", "weakold"]

def test_a_weakness_he_named_costs_a_point_one_nobody_judged_is_never_good_and_an_older_row_stands_in_the_middle():
    _idea("mute", 40, unjudged=True); _idea("old", 35); _idea("eightwithtwo", 20, best=8, deepen=["a", "b"]); _idea("seven", 2, best=7); _idea("four", 3, best=4)
    assert _order() == ["seven", "old", "eightwithtwo", "four", "mute"]

def test_his_own_and_the_one_put_first_still_go_first_and_a_film_with_paid_things_stands_with_the_strongest():
    _idea("nine", 1, best=9); _idea("paid", 4, best=5, kept=["x"]); _idea("his", 2, source="owner"); _idea("first", 1, first=True, best=2)
    assert _order() == ["first", "his", "paid", "nine"]

def test_ideas_without_any_judges_word_keep_the_order_of_their_age():
    for n, a in (("c", 1), ("a", 9), ("b", 5)): _idea(n, a)
    assert _order() == ["a", "b", "c"]


# ------------------------------------------------------------------ the learning job's red end
def _learn(): return yaml.safe_load(open(os.path.join(HERE, ".github", "workflows", "learn.yml"), encoding="utf-8"))["jobs"]

def test_learn_yml_names_its_crash_file_ends_red_and_hands_it_over():
    job = next(iter(_learn().values())); steps = job["steps"]
    assert job["env"]["WI_CRASH_FILE"] == "last_error.txt"
    red = next(i for i, s in enumerate(steps) if s.get("if") == "hashFiles('last_error.txt') != ''"); up = next(i for i, s in enumerate(steps) if s.get("if") == "failure()" and "upload-artifact" in str(s.get("uses")))
    learn = next(i for i, s in enumerate(steps) if "cli learn" in str(s.get("run")))
    assert learn < red < up and "exit 1" in steps[red]["run"] and steps[up]["with"]["name"] == "error-${{ github.run_id }}" and steps[up]["with"]["path"] == "last_error.txt"

def _case_file(monkeypatch, tmp_path):
    f = tmp_path / "last_error.txt"; monkeypatch.setenv("WI_CRASH_FILE", str(f)); return f

def _named(text):
    """What the repair road reads out of a record (tools/repair.py): the last file of whatifs named in it."""
    import re
    got = re.findall(r'File "[^"]*[\\/](whatifs[\\/][\w\\/]+\.py)"', text); return got[-1].replace("\\", "/") if got else None

def test_a_decided_feature_missing_twice_leaves_a_case_that_names_a_file_the_repair_can_open(monkeypatch, tmp_path, setting):
    f = _case_file(monkeypatch, tmp_path); setting("PROMISE_ON", "TRUE"); mon = dt.datetime(2027, 1, 4, 9, 0, tzinfo=dt.timezone.utc)
    for n in ("SC0", "SC1"):
        _film(n, 1); core.store().append("Stories", [{"ts": core.iso(mon), "kind": "comicrec", "id": n, "json": "{}"}])
    DEC.weekly(mon); assert not f.exists()
    DEC.weekly(mon + 7 * D); assert (got := _named(f.read_text())) and os.path.isfile(os.path.join(HERE, got))

def test_a_decided_fault_found_where_nobody_hears_it_is_said_again_the_week_after(monkeypatch, tmp_path, setting):
    monkeypatch.delenv("WI_CRASH_FILE", raising=False); setting("PROMISE_ON", "TRUE"); mon = dt.datetime(2027, 1, 4, 9, 0, tzinfo=dt.timezone.utc)
    for n in ("SC0", "SC1"):
        _film(n, 1); core.store().append("Stories", [{"ts": core.iso(mon), "kind": "comicrec", "id": n, "json": "{}"}])
    DEC.weekly(mon); DEC.weekly(mon + 7 * D); f = _case_file(monkeypatch, tmp_path)
    DEC.weekly(mon + 14 * D); assert f.exists()

FAULT = ("long curves skipped: KeyError: 's'", 'Traceback (most recent call last):\n  File "/w/whatifs/org/learning.py", line 9, in long_curves\nKeyError: \'s\'')

def test_a_step_that_fails_three_days_in_a_row_leaves_one_case_and_not_again_until_it_ran_well(monkeypatch, tmp_path):
    f = _case_file(monkeypatch, tmp_path)
    for d in (0, 1): BR.steps_failed([FAULT], NOW + d * D); assert not f.exists()
    BR.steps_failed([FAULT], NOW + 1 * D); assert not f.exists()      # twice on one day is one day
    BR.steps_failed([FAULT], NOW + 2 * D); assert _named(f.read_text()) == "whatifs/org/learning.py"; f.unlink()
    BR.steps_failed([FAULT], NOW + 3 * D); assert not f.exists()
    BR.steps_failed([], NOW + 4 * D); assert "steps" not in _book()
    for d in (5, 6): BR.steps_failed([FAULT], NOW + d * D)
    assert not f.exists(); BR.steps_failed([FAULT], NOW + 7 * D); assert f.exists()

def test_a_day_between_starts_the_count_anew_and_a_case_that_stands_is_never_written_over(monkeypatch, tmp_path):
    f = _case_file(monkeypatch, tmp_path)
    for d in (0, 1, 3, 4): BR.steps_failed([FAULT], NOW + d * D)
    assert not f.exists(); f.write_text("another case"); BR.steps_failed([FAULT], NOW + 5 * D); assert f.read_text() == "another case"
    f.unlink(); BR.steps_failed([FAULT], NOW + 6 * D); assert f.exists()

def test_the_learning_job_keeps_its_own_code_faults_and_hands_them_to_that_count(monkeypatch):
    monkeypatch.setitem(core.JOB, "name", "learn"); core.FAULTS.clear()
    try: {}["s"]
    except KeyError as e: core.log(f"long curves skipped: {e}", "WARN")
    assert len(core.FAULTS) == 1 and core.FAULTS[0][0].startswith("long curves skipped"); core.FAULTS.clear()
    src = open(MG.__file__, encoding="utf-8").read(); body = src[src.index("\ndef learn("):]; assert body.index("steps_failed(FAULTS)") < body.index("\ndef ", 5)


def test_a_scene_only_chosen_with_its_film_is_no_proof_that_scenes_are_cut():
    row = lambda **j: {"rows": {"Stories": [{"kind": "scenecut", "id": "S1", "json": json.dumps(j)}]}}; seen = lambda **j: DEC._stories_match("scenecut", row(**j), "scene_cut")
    early = {"scene": 2, "early": {"at": 1}}; assert not seen(made=[], plan=[early])
    assert seen(made=[], plan=[early, {"scene": 3}]) and seen(made=[{"scene": 2}], plan=[early])


# ------------------------------------------------------------------ the decided switches that stand off
def test_once_a_month_the_decided_switches_that_stand_off_are_named(setting):
    setting("PROMISE_ON", "FALSE"); one, = DEC.off_line(dt.datetime(2027, 2, 1, 6, 0, tzinfo=dt.timezone.utc)); assert "PROMISE_ON" in one
    assert DEC.off_line(dt.datetime(2027, 2, 8, 6, 0, tzinfo=dt.timezone.utc)) == []
    setting("PROMISE_ON", "TRUE"); assert "PROMISE_ON" not in "".join(DEC.off_line(dt.datetime(2027, 2, 1, 6, 0, tzinfo=dt.timezone.utc)))
    assert any("switched off in the Settings" in x for x in DG.own_lines(dt.datetime(2027, 2, 1, 6, 0, tzinfo=dt.timezone.utc)))


# ------------------------------------------------------------------ the slow fall of the long films
def _lives(fid, age, watched, views=2000, kind="long"):
    core.store().append(LIFE.TAB, [{"yt_id": "yt_" + fid, "video_key": fid, "kind": kind, "published": core.iso(NOW - age * D), "marks": "{}", "covered": 7,
                                    "days": json.dumps([[1, views, 0, views * watched / 100.0]])}])

def _fall(shares, **kw):
    for i, s in enumerate(shares): _film(f"F{i}", 60 - 7 * i, **kw); _lives(f"F{i}", 60 - 7 * i, s)

def test_five_films_with_a_falling_watch_share_raise_the_drift(setting):
    setting("STRATEGY_ON", "TRUE"); setting("DRIFT_WATCH_ON", "TRUE"); _fall([44, 42, 40, 38, 36]); got = RISK.long_drift(NOW, core.store())
    assert [g["kind"] for g in got] == ["drift_long_watched"] and got[0]["numbers"]["value"] == 36 and [g["kind"] for g in RISK.drift(NOW, core.store())] == ["drift_long_watched"]

def test_films_that_hold_or_go_up_and_down_a_little_raise_nothing():
    _fall([40, 41, 39, 41, 40]); assert RISK.long_drift(NOW, core.store()) == []

def test_the_last_five_against_the_five_before_and_too_few_films_say_nothing():
    _fall([46, 45, 47, 46, 38, 37, 39, 38]); assert RISK.long_drift(NOW, core.store()) == []      # only three before them

def test_ten_films_of_which_the_last_five_are_worse():
    _fall([46, 45, 47, 46, 45, 38, 37, 39]); _film("N8", 9); _lives("N8", 9, 38); _film("N9", 8); _lives("N9", 8, 37)
    got = {g["kind"]: g for g in RISK.long_drift(NOW, core.store())}; assert "drift_long_watched" in got and got["drift_long_watched"]["numbers"]["baseline"] == 46


# ------------------------------------------------------------------ the one viewer beside the real ones
def _met(n, near, yes=None):
    for i in range(n): BR.viewer_met(f"V{i}", {"gone": 100 if near else 400, "viral": yes}, 105, 600, 1000)

def test_a_viewer_no_better_than_chance_after_six_films_only_advises_and_the_next_telling_gets_the_real_place(monkeypatch):
    said = []; monkeypatch.setattr(DIR, "store", core.store)
    _met(5, near=False); assert not BR.viewer_advises()
    _met(6, near=False); assert BR.viewer_advises() and "he only advises now" in BR.viewer_line() and BR.viewer_line() in BR.advice_line()
    before = len(core.store().rows("Lessons")); DIR.note_next("X1", "VIEWER: he found it slow"); assert len(core.store().rows("Lessons")) == before
    BR.viewer_met("V9", {"gone": 400}, 125, 600, 1000, line="the door will not open"); assert any("2:05" in str(r) and "the door will not open" in str(r) for r in core.store().rows("Lessons"))

def test_a_viewer_who_is_right_keeps_his_word():
    _met(8, near=True); assert not BR.viewer_advises() and "he keeps his word" in BR.viewer_line()
    DIR.note_next("X1", "he found it slow"); assert any("slow" in str(r) for r in core.store().rows("Lessons"))

def test_day_seven_lays_his_word_beside_the_real_curve(monkeypatch):
    curve = [(k / 100, 1.0 - 0.002 * k - (0.2 if k >= 41 else 0.0)) for k in range(1, 101)]
    monkeypatch.setattr(MG, "_analytics", lambda vid, t, dur=None, end=None: {"views": 2000, "curve": curve, "sources": {}})
    _film("SF1", 10.1, line_map=json.dumps({"shots": [], "chapters": []})); _paper("SF1", viewer_said={"said": {"viral": True, "gone": 238}}); LRN.long_curves(now=NOW)
    r, = _book()["viewer"]; assert r["film"] == "SF1" and r["gone"] == 238 and r["yes"] is True and abs(r["left"] - 240) < 8 and r["views"] == 2000


# ------------------------------------------------------------------ a judge that always says yes, and one that says nothing
def test_a_judge_that_found_nothing_twelve_times_is_named_and_one_find_is_enough_to_clear_it():
    for i in range(11): BR.film_judged(f"F{i}", {"film:early": (False, "0 found")})
    assert BR.blind() == []; BR.film_judged("F10", {"film:early": (False, "0 found")}); assert BR.blind() == []      # the same film twice is one answer
    BR.film_judged("F11", {"film:early": (False, "0 found")}); assert BR.blind() == [BR.ASKED_OF["film:early"]] and "gone blind" in BR.advice_line()
    BR.film_judged("F12", {"film:early": (True, "1 found")}); assert BR.blind() == [] and BR.advice_line() == ""

def test_a_judge_that_gives_no_answer_about_three_films_is_named_and_an_answer_clears_it():
    for i in range(3): BR.film_judged(f"F{i}", {"film:scenes": None})
    assert "no answer about the last 3 films" in BR.advice_line(); BR.film_judged("F3", {"film:scenes": (True, "1")}); assert "silent" not in _book()

def test_second_looks_that_deny_are_counted():
    for i in range(12): BR.second(i % 4 == 0)
    assert "9 were false alarms" in BR.advice_line(); BR.second(None); assert len(_book()["judges"]["second"]) == 12

def _flow(**more): return {"painted": dict({"flow": {"scenes": []}, "shots": []}, **more)}

def test_a_judge_that_answered_nothing_leaves_unjudged_on_the_film_and_the_weekly_card(setting, monkeypatch):
    from whatifs import earlylook as EL, supervisor as SV
    setting(SV.CELL, "TRUE"); monkeypatch.setattr(FP, "on", lambda: True); p = {"id": "S1", "title": "A title", "begun": core.iso(core.now_utc()), "early_done": True}; assert SV.on() and EL.on()
    got = W.lines(p, _flow(supervisor={"asked": 1}), []); line = next(x for x in got if x.startswith("nobody judged")); assert "scene plan" in line and "before they moved" in line
    _paper("S1", worse=got, closed=core.iso(core.now_utc())); assert any("nobody judged" in x for x in W.week_lines(core.now_utc()))

def test_a_judge_that_answered_leaves_no_such_line(setting, monkeypatch):
    setting("SCRIPT_SUPERVISOR_ON", "TRUE"); monkeypatch.setattr(FP, "on", lambda: True); p = {"id": "S2", "title": "A title", "early_done": True, "early": {"weak": []}}
    assert not [x for x in W.lines(p, _flow(supervisor={"answer": {"mends": []}}), []) if x.startswith("nobody judged")]

def test_the_idea_nobody_judged_says_so_on_its_film():
    _idea("I1", 3, unjudged=True); assert any("its idea" in x for x in W.lines({"id": "S3", "idea": "I1"}, _flow(), []))


# ------------------------------------------------------------------ a grave fault named by a look that has lost its force
def _lost(q="look:watch"):
    for i in range(12): BR.judged(q, True, f"F{i}: a shadow")
    assert BR.advice(q)

def test_a_grave_fault_of_a_look_without_force_is_still_looked_at_twice_and_a_small_one_only_advises():
    grave = lambda f: "third arm" in f[0]; fs = [("at 9 s: a third arm (a look)", None), ("at 20 s: a dull sky (a look)", None)]
    assert BR.force("look:watch", fs, grave) == (fs, []); _lost(); assert BR.force("look:watch", fs, grave) == (fs[:1], fs[1:]) and BR.force("look:watch", fs, grave, second=False) == ([], fs)


# ------------------------------------------------------------------ the exam of a new judge, on our own painting
OLD_J, NEW_J = ({"provider": "g", "slot": "gem_pro", "model": m, "effort": ""} for m in ("j-old", "j-new"))

def _judge(blind=(), calls_broken=(), calls=None):
    """Sees everything but the faults in blind[model]; calls_broken[model] = the pairs whose clean painting it calls broken."""
    def call(role, c, system, prompt, images=None):
        if calls is not None: calls.append((c["model"], prompt[:11]))
        if not prompt.startswith("OWN PAINTING"): return json.dumps({"better": next(p for p in LE.JUDGE_PAIRS if f"'{p['id']}'" in prompt)["good_slot"]}), 0.0001
        p = next(p for p in LE.OWN_PAIRS if LE.own_prompt(p)[1] == prompt); good = "B" if p["bad"] == "A" else "A"
        return json.dumps({p["bad"]: "fine" if p["id"] in dict(blind).get(c["model"], ()) else "broken", good: "broken" if p["id"] in dict(calls_broken).get(c["model"], ()) else "fine"}), 0.0001
    return call

def test_ten_pairs_each_a_clean_painting_of_ours_and_the_same_one_with_its_fault():
    from PIL import ImageChops
    assert len(LE.OWN_PAIRS) == 10 and {*LE.OWN_MUST} <= {p["id"] for p in LE.OWN_PAIRS} and sorted(p["bad"] for p in LE.OWN_PAIRS) == ["A"] * 5 + ["B"] * 5
    for p in LE.OWN_PAIRS:
        good, bad = LE.own_pictures(p); assert good.size == bad.size and ImageChops.difference(good, bad).getbbox(), p["id"]

@pytest.mark.parametrize("fault", LE.OWN_MUST)
def test_a_new_judge_that_misses_the_tiled_fist_the_wrong_person_or_the_six_fingers_stays_out(fault):
    other = "twin" if fault != "twin" else "no_face"      # the present one misses one too, another one: equal in number
    r = LE.examine("film_judge", OLD_J, NEW_J, caller=_judge({"j-new": [fault], "j-old": [other]})); own = json.loads(core.S("LEVEL_EXAM_STATE"))["own"]
    assert r["decision"] == "keep" and own[LE.cand_key("film_judge", NEW_J)]["missed"] == [fault] and own[LE.cand_key("film_judge", NEW_J)]["hits"] == 9

def test_false_alarms_count_against_it_and_an_equal_one_goes_in():
    assert LE.examine("film_judge", OLD_J, NEW_J, caller=_judge({}, {"j-new": ["twin", "unpainted"]}))["decision"] == "keep"
    fourth = dict(NEW_J, model="j-fourth"); assert LE.examine("film_judge", OLD_J, fourth, caller=_judge())["decision"] == "promote"

def test_a_judge_that_fails_the_drawn_pairs_is_asked_nothing_more_and_the_cap_ends_it_without_a_word(setting):
    calls = []; bad = lambda role, c, s, p, images=None: calls.append(p[:11]) or ('{"better": "A"}', 0.0001); ok = _judge()
    LE.examine("film_judge", OLD_J, NEW_J, caller=lambda role, c, s, p, images=None: bad(role, c, s, p) if c["model"] == "j-new" else ok(role, c, s, p)); assert not [x for x in calls if x.startswith("OWN")]
    setting("LEVEL_EXAM_INR", "40"); dear = _judge(); fifth = dict(NEW_J, model="j-fifth")
    r = LE.examine("film_judge", dict(OLD_J, model="j-o2"), fifth, caller=lambda role, c, s, p, images=None: (dear(role, c, s, p)[0], 0.3 if p.startswith("OWN") else 0.0001))
    assert r["decision"] == "promote" and LE.cand_key("film_judge", fifth) not in (json.loads(core.S("LEVEL_EXAM_STATE")).get("own") or {})


# ------------------------------------------------------------------ the same question once to the other maker
def _purse(): return CW.Purse("T77", spent=lambda ep: 0.0, keep=0.0, stop=9999.0)

def _read(d):
    if "ok" not in d: raise ValueError("no ok")
    return d["ok"]

def test_a_judge_without_a_readable_answer_is_asked_once_of_the_other_maker(monkeypatch):
    asked = []
    def ask(role, prompt, system="", max_tokens=0, episode=None, step="", **kw): asked.append(role); return '{"ok": 7}' if role == "gem_pro" else "nothing"
    assert CW.ask_read(_purse(), ask, "telling_reader", "S", "P", _read) == 7 and asked.count("gem_pro") == 1 and asked[-1] == "gem_pro"

def test_and_when_that_one_says_nothing_either_it_is_held_as_before_and_noted(monkeypatch):
    noted = []; monkeypatch.setattr(M, "_stood", lambda ep, kind, step: noted.append((ep, kind, step)))
    with pytest.raises(CW.Held): CW.ask_read(_purse(), lambda role, prompt, **kw: "nothing", "telling_reader", "S", "P", _read)
    assert ("T77", "unjudged", "telling_reader") in noted

def test_a_step_that_is_no_judge_goes_to_nobody_else():
    asked = []
    with pytest.raises(CW.Held): CW.ask_read(_purse(), lambda role, prompt, **kw: asked.append(role) or "nothing", "spine", "S", "P", _read)
    assert "gem_pro" not in asked


# ------------------------------------------------------------------ four lessons of picture and sound
def _painted(still=(1,)):
    shots = [{"id": f"s{i}", "flow": {"n": i}} for i in (1, 2, 3)]; sizes = [FP.SIZES[0], FP.SIZES[1], FP.SIZES[2]]
    scenes = [{"n": i, "t0": (i - 1) * 20.0, "t1": i * 20.0, "view": f"{sizes[i - 1]} of the street"} for i in (1, 2, 3)]
    return {"flow": {"scenes": scenes}, "shots": shots}

def _seen_paper(**more): return dict({"lines": [{"say": "one two"}] * 3, "clock": {"lines": [{"first": 2 * i, "t0": 20.0 * i, "t1": 20.0 * (i + 1)} for i in range(3)], "words": [{"w": "x", "t0": 10.0 * i, "t1": 10.0 * i + 1} for i in range(6)]}, "seconds": 60.0, "painted": _painted(), "sounds": [[5.0, "door"], [50.0, "rain"]]}, **more)

def test_the_four_are_read_from_the_record_at_a_second_and_over_the_film():
    at = LS.features_at(_seen_paper(), 35.0); assert at["picture_gap_s"] == 15.0 and at["figure_size"] == 1.0 and at["sound_gap_s"] == 30.0 and at["still_scene"] == LS.NOT_KNOWN
    all_ = LS.paper_features(_seen_paper()); assert all_["picture_gap_s"] == 20.0 and all_["figure_size"] == 1.0 and all_["sound_gap_s"] == 45.0

def test_a_film_without_scenes_or_sounds_on_record_says_not_known_never_nought():
    at = LS.features_at(_seen_paper(painted=None, sounds=None), 35.0); assert {at[k] for k in ("picture_gap_s", "figure_size", "sound_gap_s", "still_scene")} == {LS.NOT_KNOWN}

def test_a_still_scene_is_known_from_the_films_own_clips(monkeypatch):
    monkeypatch.setattr(W, "_views", lambda painted: ([2], [], [], [])); pt = dict(_painted(), plans=[{}], alive={"pics": {}})
    assert LS.features_at(_seen_paper(painted=pt), 25.0)["still_scene"] == 1.0 and LS.features_at(_seen_paper(painted=pt), 45.0)["still_scene"] == 0.0

def test_a_picture_lesson_goes_to_the_director_and_never_to_the_writer(setting):
    LS.save_lesson("L1", {"sign": "picture_gap_s:low", "from": "ours", "for": ["a"] * 1, "against": [], "state": "holds"}); LS.save_lesson("L2", {"sign": "worry_gap_s:low", "from": "ours", "for": ["a"], "against": [], "state": "holds"})
    say = LS._say_for("picture_gap_s", "low"); w, d = " ".join(LS.writer_lines()), " ".join(LS.writer_lines(picture=True))
    assert say not in w and say in d and LS._say_for("worry_gap_s", "low") in w and LS._say_for("worry_gap_s", "low") not in d and say[:60] in FP.told({"paper": {}})


# ------------------------------------------------------------------ what the auditor and the Shorts' writer may see
def test_the_auditor_gets_the_long_films_and_the_judges_as_numbers():
    _fall([44, 42]); _paper("F1", viewer_said={"said": {"viral": False, "gone": 100}}); BR.film_judged("F1", {"film:early": (True, "1 found")})
    got = AUD._story_films(NOW, core.store()); assert [x["long_watched"] for x in got["Long_films"]] == ["44.0", "42.0"] and got["Judges"][0] == {"judge": "film:early", "answers": 1, "found_something": 1, "films_without_answer": 0}
    assert "What If F1" not in json.dumps(got)

def test_the_real_figures_of_our_shorts_stand_without_the_guess(setting, monkeypatch):
    setting("REPEAT_JUDGES_ON", "FALSE"); assert not LL.on() and LL.writer_line() == ""
    core.store().append("Specials", [{"ts": core.iso(NOW - 9 * D), "id": "SH1", "kind": "short", "title": "A short", "status": "POSTED", "yt_id": "yt_SH1"}])
    monkeypatch.setattr(LL, "real", lambda row, lives: "61 of 100 stayed at second 3"); assert "61 of 100" in LL.writer_line() and "guess" not in LL.writer_line()
