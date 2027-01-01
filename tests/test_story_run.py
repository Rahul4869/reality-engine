"""THE STORY ROAD, piece 5 (23 Dec 2026): one story from the question what is due to his card, and every older check that would have stopped it. Offline stand-ins only: no key, no network, no money."""
import copy, datetime as dt, json, sys
import pytest
import time_machine
from whatifs import cli, core, contract as CON, costguard as CG, filmjudge as FJ, freemotion as FM, governor as G, ladder as LAD, launch as LA, publicdoor as PD, shortab as AB, shorts2 as SH, storypics as SP, storyrun as STR, storyshort as ST, stranger as STRG
from tests.test_s1d_clips import _d_run
from tests.test_s1d_joins import YES, _looks

H = lambda n: dt.timedelta(hours=n)
W_, H_ = 1080, 1920
def _shorts(): return [r for r in core.store().rows("Specials") if r.get("kind") == "short"]
def _ledger(sid): return {(r["stage"], r["feature"]): r for r in core.store().rows("Feature_Ledger") if r.get("episode_id") == sid}
def first(i=0): return copy.deepcopy(ST.first_list()[i])
def spoken(st):
    """A stand-in for the voices: a clock of the story's own beats, two words of captions."""
    clock, t = [], 0.0
    for k in [k for k, b in enumerate(st["beats"], 1) for _x in b["shots"]]: clock.append({"beat": k, "start": round(t, 3), "end": round(t + 2.5, 3)}); t += 2.5      # as storyvoice gives it: the beat of each shot
    words = [{"w": "What", "s": 0.0, "e": 0.4}, {"w": "if", "s": 0.4, "e": 0.8}]
    return {"seconds": round(t, 2), "clock": clock, "timeline": {"units": [{"text": "What if", "start": 0.0, "end": 0.8, "words": words}], "total": t}}

@pytest.fixture
def road(monkeypatch, tmp_path, setting):
    """The story road is on, the voices' seller is its own offline stand-in, the film judge is proven for form D, uploads are open, his own cell SCENE_FELT_OK is FALSE as it stands."""
    monkeypatch.setenv("FAL_KEY", "made-up"); _d_run(monkeypatch, tmp_path, setting); setting("STORY_ON", "TRUE"); setting("UPLOAD_LOCK", "off"); setting("SCENE_FELT_OK", "FALSE")
    for k in ("TWO_SCREENS_ON", "SHORT_EYE_ON"): setting(k, "TRUE")
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True); setting("FREE_MOTION_PROOF", "23 Dec 2026 pass (made up)")      # the free machine has proven itself: it carries the money of the film; its keys are not here, so the offline stand-ins make it


# ------------------------------------------------------------------ the small line of the film's own topic words (ruling 13)
def _topic_lines(path): return [l for l in open(path, encoding="utf-8").read().splitlines() if l.startswith("Dialogue") and ",Topic," in l]

def test_the_small_line_is_the_films_own_question_in_four_to_eight_words():
    for i in range(5):
        st = first(i); s = STR.topic_line(st); title = st["title"].lower().split()
        assert 4 <= len(s.split()) <= 8 and all(ST.says([w], s) for w in st["topic_words"]), s
        assert " ".join(s.lower().split()) in " ".join(title), s                                             # words of its own title in their own order, nothing added
    assert STR.topic_line(dict(first(), title="What If You Could Hear Every Thing Your Mother Thinks?", topic_words=["hear", "thinks"])) == "You Could Hear Every Thing Your Mother Thinks?"
    assert STR.topic_line(dict(first(), title="What If Cats Ruled The World And Every Single Dog Had To Pay Them Rent?", topic_words=["cats", "rent"])) == ""      # eight words cannot hold it: no line, never a list
    assert STR.topic_line(dict(first(), title="What If Old Cats Ruled The World And Dogs Paid Rent?", topic_words=["cats", "rent"])) == ""      # "Ruled the world and dogs paid rent" fits and has lost the cats

def test_it_has_no_seconds_of_its_own_before_the_clips_are_there_and_then_stands_where_it_was_laid(tmp_path, setting):
    st = first(); v = spoken(st); pl = STR.plan(st, v); assert pl["topic"] == {"text": STR.topic_line(st), "at": []} and _topic_lines(AB.ass(v["timeline"], str(tmp_path / "a.ass"), pl, W_, H_)) == []      # 25 Dec 2026: never over the first picture, never over the last (storyplace.place)
    pl["topic"].update(at=[[10.0, 12.5]], x=65 / 1080, y=0.3); path = AB.ass(v["timeline"], str(tmp_path / "b.ass"), pl, W_, H_); lines = _topic_lines(path); assert [l.split(",")[1:3] for l in lines] == [[AB._ts(10), AB._ts(12.5)]] and STR.topic_line(st) in lines[0] and "\\an7\\pos(65," in lines[0]
    band = pl["type"]["topic_band"]; assert abs(band[0] - 0.3) < 0.001 and band[1] - band[0] < 0.03
    style = next(l for l in open(path, encoding="utf-8").read().splitlines() if l.startswith("Style: Topic,")); assert ",&H00FFFFFF," in style and pl["type"]["topic_s"] >= 40            # full white, and to be read

def test_no_other_short_carries_the_line_and_its_words_file_is_as_before(tmp_path):
    st = first(); v = spoken(st); pl = STR.plan(st, v); a = open(AB.ass(v["timeline"], str(tmp_path / "a.ass"), pl, W_, H_), encoding="utf-8").read()
    bare = {k: x for k, x in pl.items() if k not in ("topic", "type")}; b = open(AB.ass(v["timeline"], str(tmp_path / "b.ass"), bare, W_, H_), encoding="utf-8").read()
    assert "Topic" in a and "Topic" not in b and "\n".join(l for l in a.splitlines() if "Topic," not in l) == "\n".join(b.splitlines())


# ------------------------------------------------------------------ the whole road
def test_the_whole_road_offline_from_nothing_to_his_card(road, monkeypatch, capsys, setting):
    """The real command, the real making, checks, hand-over and door, every maker its own offline stand-in; only the film judge's looks are stood in. Paused: made, judged, on his card, nothing goes out."""
    looks = _looks(monkeypatch, [YES]); setting("PAUSED", "TRUE"); setting("SHORTS_TRACK_ON", "FALSE"); monkeypatch.setattr(SP, "free", lambda ep, wd: True); covers, draw, mk, made = [], SH.cover, SP.make, []; monkeypatch.setattr(SP, "make", lambda *a: made.append(mk(*a)) or made[-1]); monkeypatch.setattr(SH, "cover", lambda frame, text, path: covers.append((frame, text)) or draw(frame, text, path))
    monkeypatch.setattr(sys, "argv", ["whatifs.cli", "special", "--kind", "short", "--rehearse"]); cli.main(); said = capsys.readouterr().out; json.loads(said.strip().splitlines()[-1])
    assert " - the Short is kept" not in said and "skipped for" not in said and "Goku" not in said                    # no bookkeeping step failed
    rows = _shorts(); assert len(rows) == 1; r = rows[0]; L = _ledger(r["id"]); steps = json.loads(r["steps"])
    assert r["title"] == first()["title"] and r["slate"] == "story:whole-day" and r["format"] == "D" and r["checks"] == "pass" and r["voice"] == "eleven" and r["file"].startswith("drive:") and r["sha"], r
    assert {k: L[k]["status"] for k in (("short", "story_script"), ("short_file", "story_film"), ("short_file", "story_sound"), ("short_file", "short_stranger"))} == dict.fromkeys((("short", "story_script"), ("short_file", "story_film"), ("short_file", "story_sound"), ("short_file", "short_stranger")), "PASS"), L
    assert PD.verdict(r["id"])[0] == "pass" and PD._ev(PD._rows(r["id"], PD.VERDICT)[-1])["why"] == "no fault found, not compared" and len(looks) == FJ.LIVE_LOOKS and looks.pairs == []
    assert r["status"] == SH.TRIAL_KEPT and not r["yt_id"] and json.loads(r["line_map"]) and steps["file"] == "1" and not SH._not_checked(({"rows": [L[("short", "story_script")]]}, {"rows": [L[("short_file", "story_film")]]}))
    told = [x for x in core.store().rows("Stories") if x.get("short_id") == r["id"]]; assert len(told) == 1 and {"topic_words", "send_to", "title"} <= set(json.loads(told[0]["json"]))      # what the words under the film are built from
    assert SH.voice_waiting(core.now_utc()) is None
    assert len(covers) == 1 and covers[0][1] == "" and covers[0][0] == made[0]["pictures"][10]      # the picture of shot 11, no words


def test_a_cover_is_one_moment_with_one_near_face_and_no_words():
    want = {"whole-day": 11, "deleted-messages": 7, "every-rule": 1, "tomorrows-photos": 1, "woke-up-with-powers": 8}
    for st in ST.first_list():
        k, words = STR.cover_of(st); assert (k, words) == (want[st["id"]], ""), st["id"]
        assert k in ST.pictures(st) and (len(ST.shots(st)[k - 1]["figures"]) == 1 or st["id"] == "every-rule")
    st = first(); st["screen"] = "SHE FELT IT"; assert STR.cover_of(st)[1] == ""      # no word is printed on it by code (24 Dec 2026)

# ------------------------------------------------------------------ the money, both ways (ruling 17)
def _by(shots=None, seconds=None): return {x["key"]: x for x in CG.lines("short", fmt="D", shots=shots, seconds=seconds)}

@time_machine.travel(dt.datetime(2026, 12, 31, 12, tzinfo=dt.timezone.utc), tick=True)      # its rupees are December's: from 1 January 2027 the code counts Google's doubled prices, Rs 185 for this Short; its stop is far above
def test_a_film_the_free_machine_carries_costs_no_picture_and_no_clip(setting, monkeypatch):
    monkeypatch.setattr("whatifs.storyrun.LOOK_TOK", (6000, 300))      # a road that rests (STORY_3D_ON is FALSE): counted at the price of a look it lived with; since 1 Jan 2027 a look is counted as measured, three times that
    setting("STORY_ON", "TRUE"); setting("FREE_MOTION_PROOF", "x pass y"); v = spoken(first()); pl = STR.plan(first(), v); L = _by(pl["shots"], v["seconds"])
    assert L["hero_clips"]["n"] == 0 == L["pictures"]["n"] and L["hero_clips"]["most"] > 0 and "rented_machine" not in L
    assert {"writing", "story_judge", "voice", "story_looks", "stranger", "short_localize", "film_judge"} <= set(L) and 90 <= sum(x["inr"] for x in L.values()) <= 162

@pytest.mark.parametrize("n", [0, 1])
def test_a_film_the_stand_ins_make_costs_every_picture_and_every_clip(setting, monkeypatch, n):
    monkeypatch.setattr("whatifs.storyrun.LOOK_TOK", (6000, 300))      # a road that rests (STORY_3D_ON is FALSE): counted at the price of a look it lived with; since 1 Jan 2027 a look is counted as measured, three times that
    setting("STORY_ON", "TRUE"); st = first(n); assert n == 0 or len(ST.pictures(st)) < len(ST.shots(st)); v = spoken(st); pl = STR.plan(st, v); L = _by(pl["shots"], v["seconds"])
    clips, pics = sum(1 for s in pl["shots"] if s["type"] != "still"), sum(1 for s in pl["shots"] if s["src"] == "picture"); assert clips == len(ST.filmed(st)) and pics == len(ST.pictures(st))
    assert L["hero_clips"]["n"] == L["hero_clips"]["most"] == round(clips * 1.3) * 5 and L["pictures"]["n"] == round((pics + 2) * 1.3) and 600 <= sum(x["inr"] for x in L.values()) <= 1100

def test_past_the_free_months_dollars_the_rest_is_counted_as_bought(setting, monkeypatch):
    setting("STORY_ON", "TRUE"); setting("FREE_MOTION_PROOF", "x pass y"); setting("SHORTS_PER_MONTH", "20"); full = _by()
    assert 0 < full["hero_clips"]["n"] < full["hero_clips"]["most"]                                          # twenty films do not fit into the free dollars: the plan of the month says so
    monkeypatch.setattr(FM, "used_usd", lambda *a: FM.stop_usd()); gone = _by(); assert gone["hero_clips"]["n"] == gone["hero_clips"]["most"] and "rented_machine" not in gone
    monkeypatch.setattr(FM, "used_usd", lambda *a: 1 / 0); assert _by()["hero_clips"]["n"] == full["hero_clips"]["most"]      # a count that cannot be read is never free

def test_the_paid_machine_is_counted_in_rupees_only_where_its_cell_is_on(setting, monkeypatch):
    setting("STORY_ON", "TRUE"); setting("FREE_MOTION_PROOF", "x pass y"); monkeypatch.setattr(FM, "used_usd", lambda *a: 28.0); st = first(); v = spoken(st); pl = STR.plan(st, v)
    assert "rented_machine" not in _by(pl["shots"], v["seconds"]); setting("FREE_MOTION_PAID_ON", "TRUE"); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 5000.0)
    L = _by(pl["shots"], v["seconds"]); assert L["rented_machine"]["inr"] == pytest.approx(FM._film_usd() * core.S("USD_INR", float), rel=0.02) and L["hero_clips"]["n"] == 0

def test_with_the_road_off_no_line_of_a_short_moves(setting, monkeypatch):
    monkeypatch.setattr(STR, "lines", lambda *a, **k: pytest.fail("the story road is off")); L = _by(); assert "story_looks" not in L and "writing" in L
    from whatifs.org import finance as FIN
    setting("STORY_ON", "TRUE"); monkeypatch.undo(); assert {"story_judge", "story_looks"} <= set(FIN.GOOGLE_ALSO)      # and Google's own monthly line knows whose they are


# ------------------------------------------------------------------ the doors before a story
def test_his_cell_about_the_scene_is_not_asked_of_a_story_and_is_still_asked_of_every_other_short(setting):
    setting("SCENE_FELT_OK", "FALSE"); assert "scene" in PD.felt_lock().lower(); setting("STORY_ON", "TRUE"); assert PD.felt_lock() == ""
    setting("STORY_ON", "FALSE"); setting("SCENE_FELT_OK", "TRUE"); assert PD.felt_lock() == ""

def test_a_short_that_waits_for_its_voice_waits_for_its_own_road(setting):
    now = core.now_utc(); old = {"id": "SHOLD", "kind": "short", "format": "D", "status": SH.VOICE_WAITING + " (x)", "ts": core.iso(now - H(9)), "slate": "s1", "draft": "{}", "voice_tries": "1"}
    core.store().append("Specials", [old, dict(old, id="SHNEW", slate=ST.MARK + "whole-day")])
    assert SH.voice_waiting(now)["id"] == "SHOLD"; setting("STORY_ON", "TRUE"); assert SH.voice_waiting(now)["id"] == "SHNEW"

@pytest.fixture
def quick(road, monkeypatch, tmp_path):
    """The road with its making stood in: what was started, in order. The story, its money, its doors and its record are the real ones."""
    did = []; clip = tmp_path / "f.mp4"; clip.write_bytes(b"film")
    from whatifs import storyvoice as SV
    real = ST.story
    monkeypatch.setattr(ST, "story", lambda ep, order=None, now=None: (did.append(("story", order)), real(ep, order, now))[1]); monkeypatch.setattr(SV, "speak", lambda st, ep, wd: (did.append(("voice", st["title"])), dict(spoken(st), secs=[2.5] * len(ST.shots(st))))[1])
    monkeypatch.setattr(SP, "make", lambda st, secs, ep, wd: (did.append(("pictures", ep)), {"clips": ["c"] * len(secs), "pictures": ["p"], "by_code": [], "looked": 9, "again": 0, "soft": {}, "bought": 0, "machine_usd": 0})[1])
    monkeypatch.setattr(STR, "film", lambda st, v, pl, got, ep, wd: (did.append(("film", ep)), {"path": str(clip), "seconds": v["seconds"], "clips": 3, "cover": "", "loop_diff": 1})[1])
    monkeypatch.setattr(STR, "judged", lambda *a: (did.append(("judged", "")), {"ok": True, "failed": [], "rows": [{"feature": "story_film", "status": CON.PASS}]})[1])
    monkeypatch.setattr(LAD, "keep", lambda *a, **k: ""); return did

NOW = dt.datetime(2026, 12, 23, 13, 30, tzinfo=dt.timezone.utc)
def go(**k): return SH.run(**dict({"force": True, "now": NOW}, **k))

def test_the_first_stories_are_made_in_their_order_and_each_once(quick):
    for i in range(3): r = go(now=NOW + H(24 * i)); assert r["ok"] and r["title"] == first(i)["title"] and r["slate"] == ST.MARK + first(i)["id"], r
    assert [d[0] for d in quick[:5]] == ["story", "voice", "pictures", "film", "judged"] and all(r["format"] == "D" and r["status"].startswith("AWAITING") for r in _shorts()), [r["status"] for r in _shorts()]

def test_with_the_road_off_nothing_of_it_is_asked(quick, setting, monkeypatch):
    monkeypatch.setattr(SH, "write", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the older road"))); setting("STORY_ON", "FALSE"); setting("SCENE_FELT_OK", "TRUE")
    r = go(); assert not r.get("ok") and quick == [] and not [x for x in _shorts() if ST.told(x)] and "older road" in str(r.get("why") or _shorts()[-1]["status"])

@pytest.mark.parametrize("door, made", [("drive", []), ("judge", []), ("judge_form", []), ("money", []), ("voice_cell", []), ("record", []), ("story", ["story"]), ("money2", ["story", "voice"]), ("time", ["story"]), ("paused", ["story"]), ("pictures", ["story", "voice"])])
def test_each_door_stops_it_there_and_nothing_after_it_is_paid(quick, monkeypatch, setting, door, made):
    from whatifs import preflight as PF, manage as MG, notify as NT
    sent = []; monkeypatch.setattr(NT, "send", lambda k, *a, **kw: sent.append(k)); real = SH.est_inr
    def held(*a, **k): raise SP.Held("shot 3: one arm too many, twice")
    {"drive": lambda: monkeypatch.setattr(PF, "drive_room", lambda *a, **k: False), "judge": lambda: monkeypatch.setattr(PD, "may_start", lambda *a, **k: (False, "the film judge is not calibrated for form D yet")),
     "judge_form": lambda: monkeypatch.setattr(PD, "may_start", lambda kind, now=None, form=None, follow=False: (form != "D", "the film judge is not calibrated for form D yet")),      # asked once more for a story's own form
     "money": lambda: monkeypatch.setattr(SH, "_budget_ok", lambda *a: (False, "the month is full")), "voice_cell": lambda: setting("SHORT_VOICE_D", "nobody"),
     "record": lambda: monkeypatch.setattr(core.store(), "append", lambda *a, **k: (_ for _ in ()).throw(OSError("full"))), "story": lambda: monkeypatch.setattr(ST, "first", lambda *a, **k: None) or monkeypatch.setattr(ST, "write", lambda *a, **k: (_ for _ in ()).throw(ST.Held("unsafe: a gun"))),
     "money2": lambda: (monkeypatch.setattr(SH, "est_inr", lambda f, pl=None: 100.0 if pl is None else 900.0), monkeypatch.setattr(SH, "_budget_ok", lambda e, now=None: (e < 500, "the month is full"))),
     "time": lambda: monkeypatch.setattr(SH, "time_left_min", lambda *a: 40.0), "paused": lambda: monkeypatch.setattr(MG, "paused", lambda *a: True), "pictures": lambda: monkeypatch.setattr(SP, "make", held)}[door]()
    r = go(); assert r["ok"] is False and [d[0] for d in quick] == made, (r, quick)
    rows = _shorts(); assert (rows == []) == (made == []) and all(not SH._made(x) for x in rows), rows
    if door == "pictures": assert rows[0]["status"].startswith("FAILED (held: shot 3") and sent == ["slot_skipped"]      # a fault that stays: never posted, and he is told
    if door == "story": assert rows[0]["status"].startswith("HELD (") and r["held"]

def test_a_hits_follow_up_is_a_new_story_and_its_order_is_closed(quick, monkeypatch):
    key = "SHHIT1"; core.store().append("Specials", [{"id": key, "kind": "short", "format": "D", "title": "What If Rain Fell Upwards?", "ts": core.iso(NOW - H(90)), "status": "posted", "file": "drive:x", "made": core.iso(NOW - H(90)), "sha": "x"}])
    tried, done = [], []; monkeypatch.setattr(SH, "extra_due", lambda now=None: {"video_key": key}); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.setattr(LAD, "order_tried", lambda k, why, now=None: tried.append(k)); monkeypatch.setattr(LAD, "order_done", lambda k, ep, now=None, kept="": done.append((k, ep)))
    monkeypatch.setattr(ST, "write", lambda ep, order=None, now=None, *a, **k: (dict(first(1), title="What If The Rain Knew Your Name?"), [])); r = go()
    assert quick[0] == ("story", {"after": key, "title": "What If Rain Fell Upwards?"}) and r["ok"] and r["follow_of"] == key and r["id"].startswith("BRK") and tried == [key] and done == [(key, r["id"])]
    assert ST._follow({"after": key, "title": "What If Rain Fell Upwards?"}).count("What If Rain Fell Upwards?") == 1 and "NEW story" in ST._follow({"after": key, "title": "What If Rain Fell Upwards?"})

def test_the_trial_stops_before_the_first_picture_when_the_pictures_do_not_fit(quick, setting):
    setting("PAUSED", "TRUE"); setting("FREE_MOTION_PROOF", ""); r = go(rehearse=True)      # no proven free machine: everything is bought, and that is more than the one trial may cost
    assert r["skipped"] == "trial_money" and "none is paid" in r["why"] and [d[0] for d in quick] == ["story", "voice"]

def test_a_story_whose_voices_cannot_be_had_is_kept_and_spoken_later_and_never_written_twice(quick, monkeypatch):
    from whatifs import storyvoice as SV, voice as VO, eleven as EL
    speak, no = SV.speak, lambda *a: (_ for _ in ()).throw(VO.NewVoiceOnce("ElevenLabs is away")); unheard = []; monkeypatch.setattr(EL, "short_unheard", lambda *a: unheard.append(a)); monkeypatch.setattr(SV, "speak", no)
    r = go(); assert r["skipped"] == "voice" and _shorts()[0]["status"].startswith(SH.VOICE_WAITING) and [d[0] for d in quick] == ["story"]
    monkeypatch.setattr(SV, "speak", speak); s = go(now=NOW + H(30)); assert s["ok"], s
    assert s["id"] == r["id"] and s["title"] == first()["title"] and s["slate"] == "story:whole-day" and [d[0] for d in quick].count("story") == 1 and len(_shorts()) == 1
    monkeypatch.setattr(SV, "speak", no); t = go(now=NOW + H(60)); n = 0
    while t.get("skipped") == "voice" and _shorts()[-1]["status"].startswith(SH.VOICE_WAITING) and n < 9: n += 1; t = go(now=NOW + H(60 + 30 * n))
    assert _shorts()[-1]["status"].startswith("FAILED (its voices could not be had") and unheard and n == len(SH.VOICE_WAIT_H)      # its last try: set aside, no other voice speaks it


# ------------------------------------------------------------------ its slot
@pytest.mark.parametrize("at, to", [((12, 23, 13, 30), (12, 23, 18)), ((12, 23, 13, 0), (12, 23, 14)), ((12, 24, 3, 0), (12, 24, 14)), ((7, 1, 12, 30), (7, 1, 17))])      # the last: summer time in New York
def test_the_next_slot_is_an_hour_of_new_york_at_least_an_hour_away(at, to):
    t = STR.slot(dt.datetime(2026, *at, tzinfo=dt.timezone.utc)); assert t == dt.datetime(2026, *to, 0, tzinfo=dt.timezone.utc)

def test_without_readable_hours_a_story_waits_as_long_as_any_short(setting):
    for v in ("", "nine", " , "): setting("STORY_SLOTS_ET", v); assert STR.slot_h(NOW) is None, v

@pytest.mark.parametrize("told", [True, False])
def test_a_passed_story_goes_out_at_its_next_slot_and_every_other_short_waits_its_day(road, setting, monkeypatch, tmp_path, told):
    from whatifs import specials as SPE
    got = {}; monkeypatch.setattr(SPE, "_await_review", lambda *a, **k: got.update(k) or {"status": "AWAITING_REVIEW"}); row = {"id": "SHW1", "kind": "short", "format": "D", "slate": ST.MARK + "whole-day" if told else "s1", "status": "MADE"}
    core.store().append("Specials", [row]); f = tmp_path / "x.mp4"; f.write_bytes(b"x"); SH._route(row, "t", ["a"], str(f), "", 99, NOW)
    if told: assert 4.5 + 2 / 60 - 0.01 <= got["wait_h"] <= 4.5 + 16 / 60 + 0.01, got["wait_h"]      # its slot, which the program chose, moved some minutes off the quarter mark (reachhelps.planned)
    else: assert got["wait_h"] == core.S("SHORT_EYE_WAIT_H", float)


# ------------------------------------------------------------------ the stranger and the film judge
ANS = {"about": "a man whose girlfriend can feel everything he feels", "understood_at_s": 2.0, "watch": 8, "voice": {"clear": "yes", "fits": "yes", "why": ""}, "mismatch": [], "defects": []}
P = "What If Your Girlfriend Could Feel Everything You Feel?"

@pytest.mark.parametrize("change, story, other", [({}, "pass", "pass"), ({"understood_at_s": 30}, "pass", "fail"), ({"mismatch": [1, 2, 3, 4, 5, 6]}, "pass", "fail"), ({"about": "two people and a coffee"}, "pass", "fail"),
    ({"about": "two people and a coffee", "understood_at_s": None}, "fail", "fail"), ({"defects": [1]}, "fail", "fail"), ({"defects": [3, 7]}, "fail", "fail"), ({"voice": {"clear": "no", "fits": "yes", "why": ""}}, "fail", "fail")])
def test_the_stranger_holds_a_story_only_when_it_is_broken_for_him(change, story, other):
    a = dict(ANS, **change); assert STRG._story(a, P, P)[0] == story and STRG.verdict(a, P, P)[0] == other
    if story == "pass" and other == "fail": assert "It missed" in STRG._story(a, P, P)[2]                      # held or not, it is said on its line

def test_the_stranger_knows_a_story_by_its_row(monkeypatch):
    kinds = []; monkeypatch.setattr(STRG, "_judge", lambda kind, *a, **k: kinds.append(kind) or {"status": "pass", "why": "", "line": "", "answer": {}})
    core.store().append("Specials", [{"id": "SHS1", "kind": "short", "slate": ST.MARK + "x"}, {"id": "SHS2", "kind": "short", "slate": "s1"}])
    for i in ("SHS1", "SHS2", "SHS3"): STRG.look("f.mp4", P, P, i, ".")
    assert kinds == ["story", "short", "short"]

GOODM = {"length_s": 60.0, "median_shot_s": 1.6, "longest_shot_s": 4.0, "third_rate_per_10s": [6.0, 6.2, 6.1], "first_change_s": 1.5, "last_shot_s": 2.0, "frame0_light": 120.0, "fade": False, "words_per_s": 2.9, "cuts": 36}
def _judged(monkeypatch, tmp_path, m=None, answers=(YES,), slate=ST.MARK + "x", stills="pass", tops=True):
    from tests.test_s1d_joins import _made
    from tests import test_s1d_look as LT
    LT.calibrated("D"); f = tmp_path / "j.mp4"; f.write_bytes(b"film"); monkeypatch.setattr(FJ, "measures", lambda p, script="": dict(GOODM, **(m or {}))); monkeypatch.setattr(FJ, "still_time", lambda p: 10.0); monkeypatch.setattr(STRG, "small_copy", lambda p, out, seconds=None: open(out, "wb").write(b"s"))
    if not tops: monkeypatch.setattr(FJ, "load_set", lambda: {"tops": []})
    seen = _looks(monkeypatch, list(answers)); _made("SHJD", f); core.store().update("Specials", "id", "SHJD", {"slate": slate}); PD.record_stills("SHJD", stills, {"noes": ["figure"]} if stills == "fail" else {}); return FJ.film_verdict("SHJD", "short", str(f)), seen

def test_a_story_passes_without_a_look_beside_the_tops_and_the_row_says_so(monkeypatch, tmp_path):
    (st, ev), seen = _judged(monkeypatch, tmp_path, tops=False); assert st == "pass" and ev["why"] == "no fault found, not compared" and len(seen) == FJ.LIVE_LOOKS and seen.pairs == [] and "chosen" not in ev and ev["rows"] == "pass"

def test_any_other_short_is_still_set_beside_the_tops(monkeypatch, tmp_path):
    (st, ev), seen = _judged(monkeypatch, tmp_path, slate="s1"); assert st == "pass" and len(seen.pairs) == 2 and ev["chosen"] == "1/5"
    (st, ev), seen = _judged(monkeypatch, tmp_path, slate="s1", tops=False); assert st == "void"

@pytest.mark.parametrize("m, answers, stills, want", [({"words_per_s": 2.1, "frame0_light": 60.0, "first_change_s": 3.4}, (YES,), "pass", "pass"), ({"length_s": 80.0}, (YES,), "pass", "fail"), ({"fade": True}, (YES,), "pass", "fail"),
    (None, (dict(YES, same_figure=False),), "pass", "pass"), (None, (dict(YES, captions_ok=False),), "pass", "fail"), (None, (YES,), "fail", "fail"), (None, (None,), "pass", "void")])
def test_a_story_is_failed_only_for_what_is_broken(monkeypatch, tmp_path, m, answers, stills, want): assert _judged(monkeypatch, tmp_path, m, answers, stills=stills)[0][0] == want

def test_a_story_has_no_one_figure_and_two_looks_that_differ_on_it_buy_no_third(monkeypatch, tmp_path):
    """A story has several people, or a hero nobody can see: "is ONE main figure the same in every shot" is no question for it. Its people are held against their own sheets, picture by picture (storypics.look). Every other Short of form D is asked it as before."""
    one = [YES, dict(YES, same_figure=False)]
    (st, ev), seen = _judged(monkeypatch, tmp_path, answers=one); assert st == "pass" and len(seen) == FJ.LIVE_LOOKS
    (st, ev), seen = _judged(monkeypatch, tmp_path, answers=(dict(YES, same_figure=False),), slate="s1"); assert st == "fail" and "figure" in ev["why"]


# ------------------------------------------------------------------ its own two checks of the finished file
def test_the_picture_track_is_held_for_its_length_its_end_and_a_still_film(monkeypatch):
    say = lambda still=20.0, **m: (monkeypatch.setattr(FJ, "measures", lambda p, script="": dict(GOODM, **m)), monkeypatch.setattr(FJ, "still_time", lambda p: still), STR.seen({"path": "x"}, "a b", "SHM1")[0])[2]
    assert say(length_s=59.5) == "" and "59.5 s is the most" in say(length_s=60.0) and say(length_s=58.0, words_per_s=1.8, median_shot_s=2.6, frame0_light=40.0) == "" and "80 s long" in say(length_s=80.0) and "fade" in say(fade=True) and "nothing moves in 71" in say(71.0) and "not be measured" in (monkeypatch.setattr(FJ, "measures", lambda *a: 1 / 0), STR.seen({"path": "x"}, "", "SHM1")[0])[1]

def _sound(tmp_path, voice=0.2, bed=0.02, silent=0.0, line=(1.0, 3.0), level=1.0):
    import numpy as np, soundfile as sf
    r = 8000; n = r * 8; t = np.arange(n) / r; tone = np.sin(2 * np.pi * 440 * t); on = (t >= line[0]) & (t < line[1]) | (t >= 6)
    v = tone * voice * on; b = np.sin(2 * np.pi * 700 * t) * np.where((t > 4) & (t < 5), silent, bed); p = lambda k: str(tmp_path / k)
    for k, x in (("v.wav", v), ("b.wav", b), ("m.wav", (v + b) * level)): sf.write(p(k), np.stack([x, x], 1), r)
    return STR.heard({"path": p("m.wav"), "stems": {"voice": p("v.wav"), "bed": p("b.wav")}, "score": {"silences": [(4.0, 5.0)]}}, [{"text": "one line", "start": line[0], "end": line[1]}, {"text": "two", "start": 6.0, "end": 7.9}])

def test_the_sound_is_held_for_a_drowned_line_a_silence_that_is_none_and_a_film_nobody_hears(tmp_path):
    ok, said = _sound(tmp_path); assert ok == "" and "1 silences" in said and "LUFS" in said
    assert "drowned: 'one line'" in _sound(tmp_path, bed=0.4)[0] and "not silent" in _sound(tmp_path, silent=0.15)[0] and "hardly to be heard" in _sound(tmp_path, level=0.03)[0]
    assert "could not be measured" in STR.heard({"path": str(tmp_path / "none.mp4")}, [])[0]

def test_its_answer_stands_in_the_ledger_where_every_shorts_does_and_has_plain_words(monkeypatch):
    from whatifs import specials as SPE
    g = STR.gate("SHL1", "short_file", [("story_film", "", "60 s", "whole"), ("story_sound", "a silence is not silent", "", "heard")]); assert not g["ok"] and g["failed"] == [("story_sound", "a silence is not silent")]
    r = _ledger("SHL1"); assert r[("short_file", "story_film")]["status"] == CON.PASS and r[("short_file", "story_sound")]["status"] == CON.FAIL and all(k in SPE.SHORT_CHECK_WORDS for k in ("story_script", "story_film", "story_sound"))


# ------------------------------------------------------------------ the plan and the picture that swells
def test_the_plan_is_one_the_older_readers_know(tmp_path):
    from whatifs.org import learning as LRN
    st = first(); v = spoken(st); pl = STR.plan(st, v); n = len(ST.shots(st)); assert len(pl["shots"]) == n and pl["seconds"] == v["seconds"] and pl["story"] is True
    assert {i + 1 for i, s in enumerate(pl["shots"]) if s["type"] == "kling"} == set(ST.filmed(st)) and {i + 1 for i, s in enumerate(pl["shots"]) if s["src"] == "picture"} == set(ST.pictures(st)) and LRN.line_map(v["timeline"]["units"], pl["shots"])

def test_the_picture_swells_only_where_a_heart_is_heard_and_never_twice_in_one_beat():
    assert STR.swell([], 1080, 1920) == "" and STR.swell([1.0, 1.1, 1.2, 2.0], 1080, 1920).count("t-") == 2 * 2 and "crop=1080:1920" in STR.swell([1.0], 1080, 1920)

def test_the_film_is_put_together_with_the_same_order_as_before_when_nothing_swells(monkeypatch, tmp_path):
    got = []; import subprocess as sp
    monkeypatch.setattr(sp, "run", lambda cmd, *a, **k: got.append([str(x) for x in cmd]) or type("R", (), {"returncode": 0, "stdout": "", "stderr": ""})()); shots = [{"start": 0.0, "end": 2.0, "slow": 1.0}]
    for k in ({}, {"swell": ""}, {"swell": STR.swell([1.0], 1080, 1920)}):
        try: SH._assemble(shots, ["c.mp4"], "s.wav", "a.ass", "f", str(tmp_path / "o.mp4"), 2.0, **k)
        except Exception: pass
    a, b, c = (next(x for x in g if "ass=a.ass" in x) for g in got if any("ass=a.ass" in x for x in g)); assert a == b and c != b and "eval=frame" in c and c.index("eval=frame") < c.index("ass=a.ass")      # the words over it never swell


# ------------------------------------------------------------------ piece 6: what a story does not need rests
def test_the_extra_topic_search_for_shorts_rests_while_every_short_is_a_story(setting, monkeypatch):
    from whatifs import premise as PRM
    asked = []; monkeypatch.setattr(PRM, "_bench_make", lambda want, ep=None, *a, **k: asked.append(want) or ([], [])); monkeypatch.setattr(PRM, "_cold_owed", lambda have: True); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 9000.0)
    ready = [{"premise": f"What if {i}?"} for i in range(core.S("PREMISE_BENCH_MIN", int))]; monkeypatch.setattr(PRM, "bench_rows", lambda *a, **k: list(ready)); monkeypatch.setattr(PRM, "own_rows", lambda r: r); setting("TOPIC_ROAD_ON", "FALSE")
    PRM.refill_bench(); assert len(asked) == 1                                         # a full list, a cold channel: asked for the Shorts, as before
    setting("COLD_REFILL_AT", ""); setting("STORY_ON", "TRUE"); PRM.refill_bench(); assert len(asked) == 1      # nobody would use it
    ready[:] = ready[:2]; PRM.refill_bench(); assert len(asked) == 1                    # and the old long videos rest as well (row 13): a low list waits
    setting("COLD_REFILL_AT", ""); setting("STORY_ON", "FALSE"); PRM.refill_bench(); assert len(asked) == 2      # the old road again: filled as ever
