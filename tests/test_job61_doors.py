"""JOB 61, THE DOORS AND NO OLD SHOW (24 Dec 2026): how many long films a month (governor.max_long_videos), the judged kinds, the month's money for them, the dashboard's bar, the planner's thumbnail, the one mend of a refused
film, and no word of the old court show in anything a viewer reads of a long film (a planted word is caught). Offline only, nothing is paid (WI_FAKE=1)."""
import inspect, json, os
import pytest
from whatifs import core, dash as DASH, governor as G, publicdoor as DOOR, setfilm as SF, setplan as SPL, spinoff as SPO, storyshort as ST


@pytest.fixture
def p():
    with open(os.path.join(SPL.DOOR, "set-one.json"), encoding="utf-8") as f: return SPL.read(json.load(f))

def on(setting):
    for k, v in (("SET_ON", "TRUE"), ("STORY_ON", "TRUE"), ("PAUSED", "FALSE")): setting(k, v)


def test_the_month_carries_no_more_long_films_than_its_money_and_rules_say(setting, monkeypatch):
    on(setting); setting("SET_FILMS_MONTH", "2"); monkeypatch.setattr(G, "max_long_videos", lambda: 1); assert SPL.month_room() == 1
    monkeypatch.setattr(G, "max_long_videos", lambda: 0); assert SPL.month_room() == 0 and SPL.may_plan(core.now_utc()) is False      # asked before a set is planned...
    src = inspect.getsource(SF._due); assert "SPL.month_room(now) <= 0" in src and "SET_FILMS_MONTH" not in src + inspect.getsource(SF.due) and "_due(now) or" in inspect.getsource(SF.due)      # ... and before its film is made (the sets' questions are SF._due's since the scene Short joined SF.due)

def test_the_story_roads_long_films_are_judged_kinds_and_the_old_long_video_is_not():
    assert DOOR.JUDGED_KINDS == ("short", DOOR.SETFILM) and "long" not in DOOR.JUDGED_KINDS and DOOR.SETFILM == SF.KIND

def test_the_months_money_keeps_the_sets_long_films_while_the_stories_run(setting, monkeypatch):
    monkeypatch.setattr("whatifs.storyrun.LOOK_TOK", (6000, 300))      # a road that rests (SET_ON is FALSE): counted at the price of a look it lived with; since 1 Jan 2027 a look is counted as measured, three times that
    on(setting); monkeypatch.setattr(G, "max_long_videos", lambda: 1); day = core.parse_iso("2026-12-10T12:00:00Z"); assert G.long_kept(day, left=4) == 1      # a fixed day: in a month's last days nothing is kept
    setting("SET_ON", "FALSE"); assert G.long_kept(day, left=4) == 0

def test_the_planners_thumbnail_is_read_and_a_wrong_one_is_a_fault(p):
    assert p["film"]["thumb"] == {"shot": 1, "words": "DON'T BREATHE"} and SF.thumb(p) == (1, "DON'T BREATHE") and "thumb" not in {c for c, _s in SPL.faults(p)}
    bad = dict(p, film=dict(p["film"], thumb={"shot": 999, "words": "NO"})); assert "thumb" in {c for c, _s in SPL.faults(bad)}
    assert '"thumb": {"shot":' in SPL.SCRIPT

def test_the_dashboard_has_a_bar_for_the_long_film_in_the_making(p, setting):
    on(setting); SPL.keep(p); b = SF.bar()
    assert b["title"] == p["film"]["title"] and [x["name"] for x in b["steps"]][:3] == ["planned", "Shorts", "script"] and b["steps"][0]["state"] == "done" and any(x["state"] == "now" for x in b["steps"])
    nxt = DASH._videos()["next"]; assert nxt["kind"] == "long" and nxt["title"] == p["film"]["title"][:90] and nxt["steps"] == b["steps"]
    assert any(l.startswith(f"Long film '{p['film']['title']}': now at") for l in DASH._plain_plan())

def test_a_refused_long_film_is_mended_once_then_held_with_one_card(monkeypatch):
    real = SF.again; asked = []; monkeypatch.setattr(SF, "again", lambda sid, why: asked.append((sid, why)) or "")
    assert DOOR._mended("SF1", {"why": "2 of its lines are drowned"}, DOOR.SETFILM) == "" and asked == [("SF1", "2 of its lines are drowned")]      # the door asks the long film's own mend
    core.store().append("Specials", [{"id": "SF2", "kind": SF.KIND, "status": DOOR.NO_VERDICT, "checks": "x | mended: its sound mixed again, softer under the voices"}])
    assert real("SF2", "its lines are drowned") == "" and real("SF3", "a hand has six fingers") == ""      # mended once already; a no that a second mix cannot mend stands
    src = inspect.getsource(DOOR.sweep); assert 'kind in ("short", SETFILM) and (new := _mended(fid, ev, kind))' in src and "_set_failed(fid)" in src

def test_its_upload_answers_youtubes_question_by_the_one_rule_of_all_films():
    assert 'ai_label=REL.ai_answer({"kind": kind})' in inspect.getsource(SPO._publish_long) and "SPO._publish_long(" in inspect.getsource(SF.send)


# ------------------------------------------------------------------ NO OLD SHOW
@pytest.mark.parametrize("where", ["title", "part", "line", "thumb"])
def test_a_planted_word_of_the_old_show_holds_the_long_film(p, where):
    q = json.loads(json.dumps(p)); f = q["film"]
    if where == "title": q["title"] = "The Verdict Of One Sock"
    if where == "part": f["parts"][3]["name"] = "Wednesday: the courtroom"
    if where == "line": f["script"]["beats"][5]["lines"][0]["say"] += " Order in the courtroom."
    if where == "thumb": f["thumb"] = {"shot": 1, "words": "THE JURY"}
    assert "oldshow" not in {c for c, _s in SPL.faults(p)} and "oldshow" in {c for c, _s in SPL.faults(q)} and "oldshow" not in SPL.SOFT

def test_a_long_film_whose_texts_name_the_old_show_is_never_sent(monkeypatch):
    from whatifs import notify as NT, release as REL
    told = []; monkeypatch.setattr(NT, "send", lambda k, t, **kw: told.append(t)); monkeypatch.setattr(REL, "master", lambda row, path=None: ("x.mp4", "sha"))
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: pytest.fail("it was sent")); monkeypatch.setattr(SPL, "sets", lambda: [])
    core.store().append("Specials", [{"id": "SF9", "kind": SF.KIND, "title": "Reality " "on Trial: the sock", "premise": "Who took the sock?", "status": DOOR.NO_VERDICT}])
    assert SF.send({"id": "SF9", "title": "Reality " "on Trial: the sock", "premise": "Who took the sock?", "status": DOOR.NO_VERDICT}) == {"status": "FILE_HELD (old show)"}
    assert len(told) == 1 and not SPL.old_show(told[0]) and core.store().rows("Specials")[-1]["status"] == "FILE_HELD (old show)"

def test_no_card_or_text_of_a_long_film_names_the_old_show(p):
    """Every line of words in the long film's own code that a card or a description can carry (string pieces with a space), the cards of the door about it, and the film's own texts."""
    import ast, whatifs.setfilm as mod, whatifs.setjudge as jud, whatifs.joinfilm as joi
    said = [n.value for m in (mod, jud, joi) for n in ast.walk(ast.parse(inspect.getsource(m))) if isinstance(n, ast.Constant) and isinstance(n.value, str) and " " in n.value and not n.value.startswith(("\\b", "(?"))]
    said += [n.value for n in ast.walk(ast.parse(inspect.getsource(DOOR._set_failed))) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    cards = [t for t in said if not t.lstrip().startswith(('"""', "THE ", "(")) and "\n" not in t]
    assert SPL.old_show(*SPL.shown_texts(p)) == [] and SPL.old_show(SF.describe(p, SPL.record(p))) == [] and [t for t in cards if SPL.old_show(t) and "judge" not in t] == []
