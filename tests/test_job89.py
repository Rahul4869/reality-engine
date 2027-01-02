"""JOB 89: the long film's maker held against today's plan. Offline, WI_FAKE=1."""
import datetime as dt, json, os
import pytest
from whatifs import core, comicfilm as CF, comicwrite as CW
from tests.test_comicfilm import NOW, road, script, row, paper      # noqa: F401  (road is a fixture)


# ------------------------------------------------------------------ A: the stage buys no picture
def test_a_film_of_the_stage_reckons_and_buys_no_picture():
    assert core.DEFAULTS["COMIC_DRAWER"][0] == "stage"
    p = {"id": "SC-A", "flags": {}}
    assert CF.pictures_most(p) == 0 and CF._left(p, "")[2] == 0 and CF.plan_inr()["pictures"] == 0 and CF.price_inr(p) == CF.price_inr(dict(p, pictures_all=0))


# ------------------------------------------------------------------ B: one length
def test_b_a_long_film_runs_eight_to_eleven_minutes():
    assert CF.SECONDS == (480.0, 660.0) and "8 to 11 minutes" in CF.__doc__ and "8 to 11 minutes" in core.DEFAULTS["COMIC_ON"][1] and "9 to 14" not in CF.__doc__


# ------------------------------------------------------------------ C: nothing while YouTube refuses the channel
def test_c_nothing_is_begun_gone_on_with_or_sent_while_youtube_refuses(road, monkeypatch):
    from whatifs import publicdoor as DOOR
    monkeypatch.setattr(DOOR, "youtube_refuses", lambda: "sign-in refused")
    assert CF.due(NOW) == "" and CF.run(NOW)["skipped"] == "nothing is due" and road.calls == [] and paper() == []
    monkeypatch.setattr(CF, "current", lambda: {"id": "SC1"}); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [{"id": "SC1"}] if y]); assert CF.due(NOW) == ""
    monkeypatch.setattr(CF, "unsent", lambda *a: {"id": "SC1"}); assert CF.due(NOW) == ""
    monkeypatch.setattr(DOOR, "youtube_refuses", lambda: ""); assert CF.due(NOW) == "send"


# ------------------------------------------------------------------ D: a broken upload is no end, and a film is never there twice
def _up(monkeypatch, road, lands):
    """An upload whose answer is always lost; lands = the video is on YouTube nevertheless. Returns (uploads asked, the cards)."""
    from whatifs import spinoff as SPO, publish as PUB, notify as NT
    asked, there, cards = [], [], []
    def publish(path, title, desc, ep, **k):
        asked.append(ep)
        if lands: there.append(("vidLOST", title, core.iso(NOW)))
        raise ConnectionError("the answer was lost")
    monkeypatch.setattr(SPO, "_publish_long", publish); monkeypatch.setattr(PUB, "uploads", lambda: list(there)); monkeypatch.setattr(PUB, "yt_duration_s", lambda vid: 31.0)
    monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: cards.append(text))
    return asked, cards

def test_d_an_upload_that_succeeded_with_its_answer_lost_is_taken_over_and_not_sent_again(road, monkeypatch):
    asked, cards = _up(monkeypatch, road, True); fid = CF.run(NOW)["id"]
    assert row(fid)["yt_id"] == "vidLOST" and len(asked) == 1 and cards == [] and CF.unsent(NOW + dt.timedelta(days=9)) is None

def test_d_one_that_is_not_there_is_sent_three_times_more_a_day_apart_then_held_with_one_card(road, monkeypatch):
    asked, cards = _up(monkeypatch, road, False); fid = CF.run(NOW)["id"]; day = lambda n: NOW + dt.timedelta(days=n, minutes=n)
    assert row(fid)["status"] == "SENDING" and CF.unsent(NOW + dt.timedelta(hours=23)) is None
    for n in (1, 2, 3): assert CF.run(day(n))["did"] == "send" and len(asked) == n + 1 and row(fid)["status"] == "SENDING"
    CF.run(day(4)); assert row(fid)["status"].startswith("HELD") and len(asked) == 4 and len(cards) == 1 and CF.unsent(day(9)) is None

def test_d_while_the_list_cannot_be_read_nothing_is_sent(road, monkeypatch):
    from whatifs import publish as PUB
    asked, cards = _up(monkeypatch, road, False); fid = CF.run(NOW)["id"]
    def down(): raise RuntimeError("YouTube 500")
    monkeypatch.setattr(PUB, "uploads", down)
    CF.run(NOW + dt.timedelta(days=2)); assert len(asked) == 1 and row(fid)["status"] == "SENDING" and cards == []
    for n in (3, 4, 5, 6): CF.run(NOW + dt.timedelta(days=n))
    assert asked.count(fid) == 1 and row(fid)["status"].startswith("HELD (")      # JOB M16: after 3 days it is held with one line, still never sent; the next film is free to start


# ------------------------------------------------------------------ E: a no is mended, not the end
NO = ("fail", {"why": "scene 1 is dull", "mend": [{"scene": 5}]})
def looks(road, what): return sum(c[0] == what for c in road.calls)

def test_e_a_no_after_the_checks_rounds_draws_the_named_shots_again_and_keeps_paper_and_voices(road):
    road.verdicts += [NO] * 3; r = CF.run(NOW)
    assert r["ok"], r
    assert looks(road, "check") == 4 and looks(road, "door") == 1 and looks(road, "script") == 1 and looks(road, "voice") == 4 and road.drawn.count(1) == 4 and road.drawn.count(0) == 1
    assert paper()[0][1]["again"] == 1

def test_e_the_doors_no_is_mended_too_and_both_looks_are_asked_again(road):
    road.door += [("fail", {"why": "scene 1", "mend": [{"scene": 5}]})]; r = CF.run(NOW)
    assert r["ok"], r
    assert looks(road, "check") == 2 and looks(road, "door") == 2 and row(r["id"])["yt_id"] == "vidPUB" and road.drawn.count(1) == 2 and len(road.up) == 1

def test_e_twice_at_most_then_there_is_no_film(road):
    road.verdicts += [NO] * 9; r = CF.run(NOW)
    assert not r["ok"] and "said no" in r["why"] and looks(road, "check") == 5 and paper()[0][1]["again"] == 2 and paper()[0][0]["short_id"].startswith("none")

def test_e_a_no_that_names_no_shot_draws_the_whole_film_anew_once(road):
    road.verdicts += [("fail", {"why": "flat", "mend": []})] * 9; r = CF.run(NOW)
    assert not r["ok"] and looks(road, "check") == 2 and looks(road, "script") == 1 and road.drawn.count(0) == 2 and road.drawn.count(1) == 2


# ------------------------------------------------------------------ N: a silent line is bought from nobody
def test_n_a_silent_line_buys_no_voice_and_moves_the_lines_after_it(road, monkeypatch, tmp_path):
    import soundfile as sf
    from whatifs import setfilm as SF
    for m, n in ((CF, "_pays"), (CF, "_keep"), (SF, "_store"), (SF, "_clock")): monkeypatch.setattr(m, n, lambda *a, **k: None)
    lines = [{"say": "SILENCE [rain on a roof, 1.5]"}, {"say": "the man waits"}, {"say": "SILENCE [a cup, 9]"}, {"say": "then he drinks"}]
    wd = str(tmp_path); got = CF.speak({"id": "SC-N", "flags": {}}, lines, wd); words, ls = got["clock"]["words"], got["clock"]["lines"]
    assert road.calls == [("voice", 2)] and got["seconds"] == 11.5 and abs(sf.info(os.path.join(wd, "voice.wav")).duration - 11.5) < 0.01
    assert len(ls) == 4 and all(ls[i]["first"] == ls[i]["last"] for i in (0, 2)) and words[ls[0]["first"]] == {"w": "", "t0": 0.0, "t1": 1.5} and words[ls[2]["first"]] == {"w": "", "t0": 4.0, "t1": 8.0}
    assert words[ls[1]["first"]]["t0"] == 1.5 and words[ls[3]["first"]]["t0"] == 8.5 and CF.pieces(lines) == [[1, 3]]


# ------------------------------------------------------------------ F: the month's door, one count, the pace of a week
def _done(n, days=1, state="made", rounds=0, again=0):
    """A closed paper of a film begun and closed `days` ago."""
    from whatifs import setplan as SPL
    at = NOW - dt.timedelta(days=days); fid = f"SC-{state}-{n}-{days}"
    SPL._row(CF.PAPER, fid, at, short_id=f"{state}: x", json=SPL._js({"id": fid, "rounds": rounds, "again": again, "closed": core.iso(at)}))

def test_f_the_film_asks_the_months_door_as_a_film_with_its_id(road, monkeypatch):
    from whatifs import governor as G
    asked = []; monkeypatch.setattr(G, "extras_allowed", lambda inr, kind="extra", ref=None: asked.append((kind, ref)) or (True, ""))
    r = CF.run(NOW); assert r["ok"] and asked and set(asked) == {("film", r["id"])}

def test_f_a_film_given_up_does_not_count_as_begun():
    _done(1); _done(2, state="none")
    assert CF.begun(NOW) == 1

def _three_five(setting): setting("COMIC_WEEK_FIRST", "3"); setting("COMIC_WEEK_THEN", "5")      # the pace these were written for; 6 and 7 ship since (20 to 25 long films a month)

def test_f_three_a_week_and_five_only_after_three_films_that_passed_every_look(road, setting):
    assert core.DEFAULTS["COMIC_WEEK_FIRST"][0] == "6" and core.DEFAULTS["COMIC_WEEK_THEN"][0] == "7"; _three_five(setting)
    for n in range(3): _done(n, days=2)
    assert CF.week_most(NOW) == 5 and CF.due(NOW) == "film"
    _done(7, days=3, rounds=1); assert CF.week_most(NOW) == 3 and CF.due(NOW) == ""

def test_f_a_film_that_did_not_pass_clean_holds_the_first_pace_for_a_week(setting):
    _three_five(setting)
    _done(9, days=6, again=1)
    for n in range(3): _done(n, days=1)
    assert CF.week_most(NOW) == 3 and CF.week_most(NOW + dt.timedelta(days=2)) == 5


# ------------------------------------------------------------------ G: at the hour of the plan, one long film a day
def test_g_a_public_film_is_scheduled_at_the_plans_hour_on_a_day_of_its_own(road, monkeypatch, setting):
    _three_five(setting)
    from whatifs import spinoff as SPO, manage as MG
    at = []; monkeypatch.setattr(SPO, "_publish_long", lambda path, title, desc, ep, publish_at=None, **k: at.append(publish_at) or {"yt_id": f"vid{len(at)}", "status": "POSTED"})
    assert CF.run(NOW)["ok"] and CF.run(NOW)["ok"]
    a, b = (core.parse_iso(x) for x in at); plan = MG.next_slots(5, after=NOW, days=range(7))      # any day, two days apart at three a week (26 Dec 2026)
    assert a == plan[0] and b == plan[2] and a.astimezone(MG.ET).date() != b.astimezone(MG.ET).date()

def test_g_the_schedule_is_youtubes_own(monkeypatch):
    from whatifs import spinoff as SPO, publish as PUB, publicdoor as DOOR, release as REL
    got = {}; monkeypatch.setattr(SPO, "FAKE", False); monkeypatch.setattr(DOOR, "may_go_public", lambda *a: (True, "")); monkeypatch.setattr(DOOR, "record_sent", lambda *a: None)
    monkeypatch.setattr(REL, "sha", lambda p: "x"); monkeypatch.setattr(SPO, "channel_name", lambda: "c"); monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: got.update(k) or "v")
    SPO._publish_long("f.mp4", "t", "d", "E1", kind="setfilm", publish_at="2026-12-28T15:00:00Z")
    assert got["publish_at"] == "2026-12-28T15:00:00Z"


# ------------------------------------------------------------------ H: papers ahead
def _lane(monkeypatch, status="ran"):
    from whatifs.org import finance as FIN
    seen = []
    def wide(lane, est, fn, now=None):
        seen.append((lane, est)); return (status, fn()) if status == "ran" else (status, "no room")
    monkeypatch.setattr(FIN, "wide_run", wide); return seen

def test_h_one_paper_is_written_ahead_on_the_credit_while_the_road_is_off_and_is_begun_later(road, setting, monkeypatch):
    setting("COMIC_ON", "FALSE"); seen = _lane(monkeypatch); assert core.DEFAULTS["COMIC_PAPERS_ON"][0] == "TRUE" and core.DEFAULTS["COMIC_STOCK"][0] == "6"
    assert CF.write_ahead(NOW)["written"] == 1 and seen[0][0] == "story" and looks(road, "script") == 1 and looks(road, "voice") == 0
    (pr, pd), = paper(); assert pd["step"] == "ready" and CF.current() is None and CF.begun(NOW) == 0 and len(CF.ideas()) == 1
    setting("COMIC_ON", "TRUE"); r = CF.run(NOW + dt.timedelta(days=1))
    assert r["ok"], r
    assert r["id"] == pd["id"] and looks(road, "script") == 1 and CF.begun(NOW + dt.timedelta(days=1)) == 1 and len(CF.ideas()) == 1

def test_h_no_paper_without_the_credit_while_the_road_is_off_or_past_the_stock(road, setting, monkeypatch):
    setting("COMIC_ON", "FALSE"); _lane(monkeypatch, "no room"); assert CF.write_ahead(NOW)["written"] == 0 and paper() == [] and road.calls == []
    _lane(monkeypatch); setting("COMIC_STOCK", "1"); assert CF.write_ahead(NOW)["written"] == 1 and CF.write_ahead(NOW)["written"] == 0 and len(paper()) == 1

def test_h_a_paper_refused_by_its_own_faults_is_closed_with_its_reason(road, monkeypatch, setting):      # STOPS 2 Jan row 16: its reason stays, the idea waits once more
    _three_five(setting)
    from whatifs import comicwrite as CW
    _lane(monkeypatch)
    def no(*a, **k): raise CW.Held("the strangers do not agree")
    monkeypatch.setattr(CW, "run", no); assert CF.write_ahead(NOW)["written"] == 0
    (pr, pd), = paper(); assert pr["short_id"].startswith("broken: ") and "strangers" in pr["short_id"] and CF.week_most(NOW) == 3 and CF.current() is None

def test_h_the_hourly_job_of_the_papers_asks_for_one(monkeypatch):
    from whatifs import preprod as PP, manage as MG
    asked = []; monkeypatch.setattr(CF, "write_ahead", lambda now=None: asked.append(1) or {"written": 0}); monkeypatch.setattr(MG, "paused", lambda: True)
    PP.run(); assert asked == [1]
    PP.run(check_only=True); assert asked == [1]

def test_h_the_hourly_jobs_question_says_yes_for_a_paper_in_a_pause_too(road, setting, monkeypatch):
    """26 Dec 2026: only "yes" starts the job that writes; the question asked for Shorts alone, so with an empty Shorts shelf no paper was ever written."""
    from whatifs import preprod as PP, manage as MG, storyshort as ST
    from whatifs.org import finance as FIN
    monkeypatch.setattr(ST, "ahead_due", lambda *a: False); monkeypatch.setattr(FIN, "ahead_in_pause", lambda *a: False); monkeypatch.setattr(MG, "paused", lambda *a: True)
    setting("COMIC_ON", "FALSE"); _lane(monkeypatch); assert CF.ahead_due(NOW) is True and PP.run(check_only=True) == "yes" and road.calls == [] and paper() == []
    setting("CHANNEL_SHUT_AT", "2026-12-20"); assert not CF.ahead_due(NOW) and CF.write_ahead(NOW)["written"] == 0 and PP.run(check_only=True) == "no"
    setting("CHANNEL_SHUT_AT", ""); setting("COMIC_PAPERS_ON", "FALSE"); assert not CF.ahead_due(NOW)
    setting("COMIC_PAPERS_ON", "TRUE"); _lane(monkeypatch, "no room"); assert not CF.ahead_due(NOW)      # paused: never from the month's money
    setting("COMIC_STOCK", "0"); _lane(monkeypatch); assert not CF.ahead_due(NOW)

def test_h_while_the_credit_that_ends_is_open_many_papers_wait_then_six(setting, monkeypatch):
    from whatifs.org import finance as FIN
    monkeypatch.setattr(FIN, "wide_open", lambda now=None, lane="": lane == "story"); assert CF.stock_most(NOW) == 45      # 24 until 1 Jan 2027: COMIC_STOCK_CREDIT ships 45
    monkeypatch.setattr(FIN, "wide_open", lambda now=None, lane="": False); assert CF.stock_most(NOW) == 6

def test_h_an_idea_whose_paper_broke_twice_is_not_tried_a_third_time(road, setting, monkeypatch):
    from whatifs import comicwrite as CW
    from whatifs.org import finance as FIN
    def wide(lane, est, fn, now=None):
        try: return "ran", fn()
        except Exception as e: return "failed", str(e)
    monkeypatch.setattr(FIN, "wide_run", wide); setting("COMIC_ON", "FALSE"); n = len(CF.ideas())
    def broke(*a, **k): raise RuntimeError("the writer answered nothing")
    monkeypatch.setattr(CW, "run", broke)
    CF.write_ahead(NOW); assert len(CF.ideas()) == n
    CF.write_ahead(NOW + dt.timedelta(days=1)); assert len(CF.ideas()) == n - 1 and [r["short_id"][:6] for r, _d in paper()] == ["broken"] * 2


# ------------------------------------------------------------------ I: captions, the words under it, its tags
def test_i_the_captions_go_up_after_the_film_from_its_clock(road, monkeypatch):
    from whatifs import publish as PUB
    got = []; monkeypatch.setattr(PUB, "yt_captions", lambda vid, path: got.append((vid, open(path).read())) or True)
    assert CF.run(NOW)["ok"] and got[0][0] == "vidPUB" and "00:00:00,000 --> " in got[0][1] and "the man puts the kettle down number" in got[0][1]

def test_i_under_it_two_sentences_of_the_story_then_chapters_then_the_search_words_and_tags_of_its_own(road, monkeypatch):
    from whatifs import spinoff as SPO
    tags = []; monkeypatch.setattr(SPO, "_publish_long", lambda path, title, desc, ep, **k: tags.append((desc, list(k["tags"]))) or {"yt_id": "v", "status": "POSTED"})
    assert CF.run(NOW)["ok"]; desc, t = tags[0]; ls = desc.split("\n")
    assert ls[0] == "The Kettle That Flew?" and ls[1] == 'The wish behind it: "a kettle that flies".' and ls[3] == "0:00 part 0" and "#" in desc.split("part 7")[1]
    assert "comic" not in t and "story" not in t and "kettle" in " ".join(t).lower()

# ------------------------------------------------------------------ J: its row has what a Short's row has
def test_j_the_films_row_has_its_line_map_hook_and_slate(road):
    r = CF.run(NOW); x = row(r["id"]); m = json.loads(x["line_map"])
    assert len(m) == 10 and m[0][:3] == [0.0, 3.15, 0] and m[0][5] == "the man puts the kettle down number 0" and x["hook"] == "the man puts the kettle down number 0" and x["slate"] == "comic:idea-kettle"


# ------------------------------------------------------------------ K: one person, one voice, in every film
def test_k_the_cast_keeps_its_voices_and_no_two_share_one():
    from whatifs import storysound as SS, eleven as EL, comicwrite as CW
    people = [{"name": "lady", "voice": "MAN"}, {"name": "driver", "voice": "HE"}, {"name": "grubb", "voice": "HE"}, {"name": "you", "voice": "SHE"}]
    got = CF.cast_voices(["grubb", "you", "lady", "driver"], people)
    assert got == {"grubb": "MAN", "you": "HE", "lady": "MAN2", "driver": "OLDWOMAN"}      # 29 Dec 2026: "lady" is first of the people, so the hero; the hero speaks with the voice the paper gives them (MAN; grubb holds it, so the next man)
    assert CF.cast_voices(["grubb", "you", "lady", "driver"], [dict(people[0], voice="")] + people[1:])["lady"] == "WOMAN"      # no voice in the paper: the lasting cast keeps its kind
    assert CF.cast_voices(["nina", "grubb"]) == {"nina": "SHE", "grubb": "MAN"} and CF.cast_voices(["driver"]) == {"driver": "OLDWOMAN"}
    names = {CF.CAST_MORE.get(k) or SS.CAST[k] for k in set(CF.CAST_VOICE.values())}
    assert len(names) == len(set(CF.CAST_VOICE.values())) and "Darian" not in names and names <= set(EL.LASTING)

def test_k_the_voice_of_a_cast_member_is_really_asked_for(road, monkeypatch, tmp_path):
    from whatifs import storyvoice as SV, storysound as SS, setfilm as SF
    had = dict(SS.CAST); asked = []; was = SV.speak
    monkeypatch.setattr(SV, "speak", lambda st, ep, wd: asked.append(SV.voices(st)) or was(st, ep, wd))
    for m, n in ((CF, "_pays"), (CF, "_keep"), (SF, "_store"), (SF, "_clock")): monkeypatch.setattr(m, n, lambda *a, **k: None)
    paced = []; monkeypatch.setattr(CF, "tell_pace", lambda p, ls, ck: paced.append((p["id"], len(ls), len(ck["words"]))))
    CF.speak({"id": "SC-K", "flags": {}}, [{"say": "where to", "who": "driver"}], str(tmp_path), [{"name": "driver"}]); assert paced == [("SC-K", 1, 2)]
    assert asked[0]["driver"] == "Alicia" and SS.CAST == had


# ------------------------------------------------------------------ L: no cell name stands twice
def test_l_no_cell_stands_twice_in_the_shipped_settings():
    import ast, collections
    tree = ast.parse(open(core.__file__, encoding="utf-8").read())
    d = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "DEFAULTS")
    assert [k for k, n in collections.Counter(k.value for k in d.keys if isinstance(k, ast.Constant)).items() if n > 1] == []


def test_d_nine_days_of_an_unreadable_list_still_find_the_film_and_one_upload_stays_one(road, monkeypatch):
    from whatifs import publish as PUB
    asked, cards = _up(monkeypatch, road, True); seen = PUB.uploads
    def down():      # readable until the upload was asked: since 2 Jan 2027 a list that cannot be read before the first upload sends nothing (comicfilm._there_already)
        if asked: raise RuntimeError("YouTube 500")
        return seen()
    monkeypatch.setattr(PUB, "uploads", down); fid = CF.run(NOW)["id"]; assert row(fid)["status"] == "SENDING"
    monkeypatch.setattr(PUB, "uploads", seen); CF.run(NOW + dt.timedelta(days=9))
    assert row(fid)["yt_id"] == "vidLOST" and len(asked) == 1 and cards == []

# ------------------------------------------------------------------ the maker's own look is on the film's record
def test_the_record_says_which_cut_the_makers_own_check_passed(road, monkeypatch):
    import sys
    from whatifs import release as REL, spinoff as SPO, setfilm as SF
    sent = []; monkeypatch.setattr(sys.modules["whatifs.comiccheck"], "verdict", lambda rec, path=None: ("pass", {"digest": REL.sha(path)}))
    monkeypatch.setattr(SPO, "_publish_long", lambda path, title, desc, ep, **k: sent.append(REL.sha(path)) or {"yt_id": "v", "status": "POSTED"})
    fid = CF.run(NOW)["id"]; wd = os.path.join(core.WORK, "looked"); os.makedirs(wd, exist_ok=True); SF._back({"id": fid}, wd, "rec")
    with open(os.path.join(wd, "comic.json")) as f: assert json.load(f)["looked"] == sent[0]


# ------------------------------------------------------------------ the writer of job 90 on this road
def test_the_estimate_holds_the_mends_of_a_paper_and_a_moments_line_holds_longer(setting):
    setting("ENDING_GUESS_ON", "TRUE"); setting("PROMISE_ON", "TRUE")      # the guessing and promise steps are in the sum while their cells stand
    assert CF.writing_inr() == pytest.approx(sum(v for k, v in CW.STEP_INR.items() if k != "moments" and k not in CW.MASTER_STEPS and not k.startswith("retell_")) + CW.repair_inr()) and CF.writing_inr(most=True) > CF.writing_inr() + CW.repair_inr()      # the moments step (27 Dec 2026) comes after the voices, not in the writing estimate
    assert (CF._hold({"hold": 2.6}), CF._hold({"hold": 2.6, "big": True}), CF._hold({"hold": 9, "moment": {"at": 0}}), CF._hold({"hold": "x"})) == (1.5, 2.6, 3.0, 0.0)


def test_a_paper_that_is_not_ready_goes_back_with_its_faults_and_nobody_is_told(monkeypatch, tmp_path):
    from whatifs import notify as NT, storyshort as ST
    told = []; monkeypatch.setattr(NT, "send", lambda *a, **k: told.append(a)); CF.SPL._row(CF.IDEA, "CIx", core.now_utc(), title="A Made-Up One", json='{"title": "A Made-Up One", "state": "waiting"}')
    monkeypatch.setattr(CW, "run", lambda *a, **k: (_ for _ in ()).throw(CW.NotReady(["law 3 is broken"], {}, [])))
    with pytest.raises(CF.NotReady): CF._write({"id": "SCx", "idea": "CIx", "title": "A Made-Up One", "plan": {}}, str(tmp_path), {})
    d = CF._js(next(r for r in ST.rows(CF.IDEA) if r["id"] == "CIx")); assert d["state"] == "not ready" and d["faults"] == ["law 3 is broken"] and CF.ideas() == [] and told == [] and issubclass(CF.NotReady, CF.DoorNo)


def test_a_part_two_whose_film_has_no_paper_still_gets_a_whole_plan():
    from whatifs import comicidea as CI
    CF.SPL._row(CF.REC, "SCold", core.now_utc(), json='{"title": "Old", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return"}')
    plan = CF._paper([({"id": "CIH1"}, {"title": "What If You Waved, Part Two", "wish": "to be noticed", "state": "waiting", "palette": "sea"})], core.now_utc())["plan"]
    assert plan["palette"] == "sea" and plan["engine"] in CI.ENGINES and plan["opening"] in CI.OPENINGS and plan["ending"] in CI.ENDINGS and (plan["engine"], plan["opening"], plan["ending"]) != ("grows", "thing", "return")


def test_the_check_asks_the_length_the_maker_makes():
    from whatifs import comiccheck as CC
    assert CC.LENGTH_S[0] <= CF.SECONDS[0] and CF.SECONDS[1] <= CC.LENGTH_S[1] and CC.LENGTH_S[1] - CF.SECONDS[1] <= 2
