"""THE LAUNCH SLATE REALLY RUNS (22 Dec 2026, after Job 57 and Duet Job 56): one title rule for the slate and for form D's own check, a refused row told
to him as an alarm, the five judged rows in their order with their facts and clothes, and no paid round for words the code puts back. Fake mode."""
import datetime as dt
import json
import os
import pytest
from whatifs import core, formats as FMT, fakes as FK, shorts2 as SH
from whatifs.org import shortseat as SEAT

SHIPPED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "launch_slate.json")
NOW = dt.datetime(2026, 12, 26, 6, 0, tzinfo=dt.timezone.utc)
ROW = {"id": "T1", "premise": "What if rain fell upward?", "title": "What If Rain Fell Up Over Your House?", "first_picture": "the man on his porch as raindrops rise from the grass",
       "first_sentence": "When rain falls up, your roof goes first.", "count_from": "", "count_to": ""}


@pytest.fixture
def slate(tmp_path, monkeypatch):
    p = tmp_path / "launch_slate.json"; monkeypatch.setattr(SH, "SLATE_PATH", str(p))
    def put(rows): p.write_text(rows if isinstance(rows, str) else json.dumps(rows), encoding="utf-8")
    put([ROW]); return put


def _script(**kw):
    s = json.loads(FK.fake_reply("short_script", "PREMISE: What if rain fell upward?\nSHORT FORMAT: D\n")); return dict(s, **kw)

def _alarms(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("slate|")]

def _short(sid, slate_id, made=True, status="POSTED", n=0, **kw):
    t = core.iso(NOW + dt.timedelta(minutes=n))
    core.store().append("Specials", [dict({"ts": t, "id": sid, "kind": "short", "title": "t", "format": "D", "status": status, "made": t if made else "", "premise": "p" + sid,
                                           "hook": "when", "script": "Line one here.\nLine two here.", "slate": slate_id}, **kw)])


# ------------------------------------------------------------------ 1. one title rule
GOOD = ("What If You Parachuted Into a Thundercloud?", "What if your elevator stopped between floors?")
BAD = {"a statement": "Rain Falls Up Over Your House", "another question": "Would Your Roof Survive Rain Falling Up?", "no viewer": "What If Rain Fell Up?",
       "two sentences": "What If Rain Fell Up? Your Roof Goes First?", "no question mark": "What If Rain Fell Up Over Your House", "too long": "What If Rain Fell Up Over Your House And Then Over The Whole Long Street?"}

def test_the_title_rule_is_one_function():
    for t in GOOD: assert FMT.d_title_issues(t) == [], t
    for name, t in BAD.items(): assert FMT.d_title_issues(t), name


def test_the_slate_and_form_ds_own_check_ask_the_same_rule(monkeypatch):
    assert SH.slate_issues(ROW) == []                                                      # a question is what form D asks for: it was refused before
    for name, t in BAD.items():
        said = FMT.d_title_issues(t)
        assert [p for p in SH.slate_issues(dict(ROW, title=t)) if p in said] == said, name
        assert any(said[0] in i for i in FMT.variety_issues(_script(title=t), "D", [])), name
    monkeypatch.setattr(FMT, "d_title_issues", lambda t: ["PLANTED RULE"])                   # both read the ONE function
    assert "PLANTED RULE" in SH.slate_issues(ROW) and any("PLANTED RULE" in i for i in FMT.variety_issues(_script(), "D", []))


def test_the_title_rule_is_advice_for_the_writer_never_a_hold():
    s = _script(title=BAD["a statement"])
    assert any("THE TITLE" in i for i in SEAT.script_issues(s, "D", [])) and not any("THE TITLE" in i for i in SEAT.script_issues(_script(), "D", []))
    assert not [p for p in FMT.short_kept_report(s, "D")["problems"] if "title" in p]
    assert not [i for i in FMT.variety_issues(dict(s, title="x"), "A", []) if "TITLE" in i]     # form D only


# ------------------------------------------------------------------ 5. a refused row is loud
def test_a_refused_row_is_an_alarm_that_names_the_row_and_the_reason(slate):
    core.set_setting("TWO_SCREENS_ON", "TRUE")                                                # the live default
    slate([dict(ROW, title="Rain Falls Up"), dict(ROW, id="T2")])
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "T2"                                  # the rows behind it are not blocked
    a = _alarms(); assert len(a) == 1 and a[0]["kind"] == "special_held" and a[0]["tier"] == "week"
    from whatifs import notify as NT      # 23 Dec 2026, seen in the 70-day practice life: as an alarm "Production stopped" it stood under "Needs you" until his Seen, and the next row had taken its place long since
    assert not NT.may_ask(a[0]) and not NT.stops(a[0]) and a[0]["expires_at"] and a[0]["id"] not in {r["id"] for r in NT.waiting()}
    assert "T1" in a[0]["text"] and "Rain Falls Up" in a[0]["text"] and FMT.d_title_issues("Rain Falls Up")[0] in a[0]["text"], a[0]["text"]
    SH.pick_topic(None, NOW, "D"); assert len(_alarms()) == 1                                # the same fault: one alarm
    core.store().update("Owner_Actions", "id", a[0]["id"], {"status": "ANSWERED", "answer": "SEEN"})
    SH.pick_topic(None, NOW, "D"); assert len(_alarms()) == 1                                # he has seen it: not again for the same words
    slate([dict(ROW, first_sentence="Hey guys, rain falls up.")]); SH.pick_topic(None, NOW, "D")
    assert len(_alarms()) == 2 and "greeting" in _alarms()[-1]["text"]                       # another reason: another alarm


def test_a_row_given_up_after_two_tries_and_an_unreadable_file_are_alarms_too(slate):
    core.set_setting("TWO_SCREENS_ON", "TRUE")                                                # the live default
    _short("SH1", "T1", made=False, status="HELD (short_open)"); SH.pick_topic(None, NOW, "D"); assert not _alarms()      # once: tried again, no word
    _short("SH2", "T1", made=False, status="HELD (short_shape)", n=1); SH.pick_topic(None, NOW, "D")      # a judge's second no (4b: a crash is no try; BY DESIGN)
    assert len(_alarms()) == 1 and "T1" in _alarms()[0]["text"] and "2 times" in _alarms()[0]["text"] and "HELD (short_open)" in _alarms()[0]["text"], _alarms()
    slate("[{"); SH.pick_topic(None, NOW, "D"); assert len(_alarms()) == 2 and "could not be read" in _alarms()[1]["text"]


def test_an_alarm_that_cannot_be_sent_never_stops_the_pick(slate, monkeypatch):
    from whatifs import notify as NT
    said = []; monkeypatch.setattr(SH, "log", lambda m, *a, **k: said.append(m))
    def down(*a, **k): raise TimeoutError("planted")
    monkeypatch.setattr(NT, "send", down); slate([dict(ROW, title="Rain Falls Up"), dict(ROW, id="T2")])
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "T2" and any("the word on launch slate row T1 was not sent" in m for m in said), said


def test_a_good_slate_raises_no_alarm(slate):
    assert SH.pick_topic(None, NOW, "D")["slate_id"] == "T1" and SH.pick_topic(None, NOW, "A") is None and not _alarms()
    slate([]); SH.pick_topic(None, NOW, "D"); assert not _alarms()


# ------------------------------------------------------------------ 2, 3. the five judged rows, their facts
def _shipped():
    with open(SHIPPED, encoding="utf-8") as f: rows = json.load(f)
    assert len(rows) == 5; return rows

def _topic(row):
    """The row as pick_topic hands it on (its own file's row, nothing typed twice)."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "s.json"); keep = SH.SLATE_PATH
        with open(p, "w", encoding="utf-8") as f: json.dump([dict(row, id="TOPIC-" + row["id"])], f)
        SH.SLATE_PATH = p
        try: return dict(SH._slate_topic("D"), slate_id=row["id"])
        finally: SH.SLATE_PATH = keep

def _live(setting, *keys):
    for k in keys: setting(k, core.DEFAULTS[k][0])

def _pinned(row, before=""):
    s = json.loads(FK.fake_reply("short_script", f"PREMISE: {row['premise']}\nSHORT FORMAT: D\n" + (f"EARLIER SHORTS (format: opener): {before}\n" if before else "")))
    SH._pin_slate(s, SH.slate_fixed(_topic(row)), "SHT", "x"); return s

# the order of LAUNCH_SLATE_22DEC.md as ruled: rows 1, 2, 4, 3, 5 - two openings on the body (space, ten times taller) never stand side by side
FIVE = (("What If You Parachuted Into a Thundercloud?", "If you jump into a thundercloud, you can fall up."),
        ("What If You Started to Drown in Space?", "In space, one leak in your suit can drown you."),
        ("What If Your Elevator Stopped Between Floors?", "If your elevator stops between floors, don't climb out."),
        ("What If You Were Ten Times Taller?", "If you were ten times taller, one step would break your leg."),
        ("What If You Sank Into a Corn Silo?", "Moving corn can bury you alive in twenty seconds."))

def test_the_five_judged_rows_ship_in_their_order_and_pass_every_check(setting):
    _live(setting, "SHORT_HOOK_WORDS_AIM", "SHORT_HOOK_WORDS_MAX", "SHORT_HOOK_BY_S")
    rows = _shipped(); assert [(r["title"], r["first_sentence"]) for r in rows] == list(FIVE)
    assert [SH.slate_issues(r) for r in rows] == [[]] * 5
    from whatifs import topicgate as TPG
    for r in rows: assert TPG.step0(r["title"], r["first_sentence"], r["premise"])[0] == "" and FMT.d_title_issues(r["title"]) == [], r["id"]
    assert rows[1]["first_picture"].startswith("The man (dark hair), waist up in a white space suit with ONE orange band on the sleeve, NOT his T-shirt and shorts")
    assert [r["id"] for r in rows] == ["1-thundercloud", "2-space-leak", "4-elevator", "3-ten-times-taller", "5-corn-silo"]
    assert rows[2]["first_picture"].startswith("Seen from inside a lift stuck too low, its doors open: the man braced in the doorway")      # the second pictures' words (his item 1044)
    assert [(r["count_from"], r["count_to"]) for r in rows[1:]] == [("0 minutes", "28 minutes"), ("0 hours", "41 hours"), ("1.8 metres", "18 metres"), ("0 seconds", "20 seconds")]


def test_five_picks_in_a_row_take_the_five_rows_in_order_each_once():
    ids = [r["id"] for r in _shipped()]; got = []
    for i in range(5):
        t = SH.pick_topic(None, NOW, "D"); got.append(t["slate_id"]); assert t["title"] == FIVE[i][0]
        if i in (0, 3):                                                                          # a failed try: the same row once more, never the next one
            _short(f"SHF{i}", t["slate_id"], made=False, status="FAILED (the voice broke)", n=2 * i); assert SH.pick_topic(None, NOW, "D")["slate_id"] == t["slate_id"]
        _short(f"SHM{i}", t["slate_id"], n=2 * i + 1)
        path = core._store.path; core._store = core.LocalStore(path); core._settings_cache = None      # a restart: only what is on the Sheet is left
    assert got == ids and len(set(ids)) == 5 and not _alarms()
    assert (SH.pick_topic(None, NOW, "D") or {}).get("origin") != "slate"                        # done: the bank as before


def test_each_row_brings_the_writer_its_facts_and_limits(monkeypatch):
    from whatifs import models as M
    asked = []; real = M.ask_many; monkeypatch.setattr(M, "ask_many", lambda jobs, **k: asked.extend(jobs) or real(jobs, **k))
    rows = _shipped(); t = SH.pick_topic(None, NOW, "D"); SH.write(t, "D", FMT.opening_of(t["first_sentence"]), "SHFACTS", [])
    assert asked and all(rows[0]["facts"] in j["system"] and "FACTS AND LIMITS" in j["system"] for j in asked)      # row 1's facts reach every script's writer
    has = {0: ("one pilot's own account", "only rises"), 1: ("28 minutes",), 2: ("do not climb out", "press the alarm"), 3: ("our own sum", "1928"), 4: ("moving corn", "never a still heap")}
    for i, words in has.items():
        assert all(w in rows[i]["facts"] for w in words), (rows[i]["id"], words)
        assert rows[i]["facts"] in FMT.short_brief("D", "when", fixed=SH.slate_fixed(_topic(rows[i])))
    assert "FACTS AND LIMITS" not in FMT.short_brief("D", "when", fixed=SH.slate_fixed(dict(ROW, origin="slate"))) and "FACTS AND LIMITS" not in FMT.short_brief("D", "when")
    assert SH.slate_issues(dict(ROW, facts=5)) and SH.slate_issues(dict(ROW, facts="caf\u00e9")) and SH.slate_issues(dict(ROW, facts="It lives.")) == []


# ------------------------------------------------------------------ the judged words are not held by an estimate, nor by a word search
def test_a_judged_first_sentence_is_measured_on_the_voice_not_refused_on_a_word_count(setting):
    from whatifs import shorthook as SHH
    _live(setting, "SHORT_HOOK_WORDS_AIM", "SHORT_HOOK_WORDS_MAX", "SHORT_HOOK_BY_S"); setting("PAUSED", "FALSE")
    for i, r in enumerate(_shipped()):
        s = _pinned(r); n = len(r["first_sentence"].split()); assert n > SEAT.hook_words(), r["id"]        # 9 to 12 words: over the guide's estimate
        assert [f for f, _w in SHH.free_text(s, "D", f"SHFREE{i}", [])] == [], (r["id"], SHH.free_text(s, "D", f"SHFREE{i}", []))
        units = [{"text": r["first_sentence"], "start": 0.35, "end": 6.0}]
        assert SEAT.open_report(s, units)["problems"], r["id"]                                              # the real voice still decides (short_open): never loosened
        s["beats"][0].pop("slate"); assert "short_open" in [f for f, _w in SHH.free_text(s, "D", f"SHFREE{i}", [])]      # any other Short: the estimate as before


def test_a_judged_first_picture_is_drawn_in_its_own_words():
    from whatifs import shortab as AB
    for r in _shipped():
        s = _pinned(r); b = s["beats"][0]; assert not AB._content(s["subject"]) & AB._content(b["picture"]), r["id"]      # the writer's subject is not in the judged words
        assert not [p for p in AB.story_report(s, "D")["problems"] if "do not show the subject" in p], r["id"]
        assert AB.scene_picture(s, b) == r["first_picture"]
        s["beats"][2]["picture"] = "an empty field"; assert any("scene(s) 3 do not show" in p for p in AB.story_report(s, "D")["problems"])      # every other scene: the rule as before


# ------------------------------------------------------------------ 4. no paid round for words the code puts back
def test_a_slate_short_after_two_of_the_same_kind_draws_no_same_opening_count_or_three():
    row = dict(ROW, first_sentence="If rain fell up, your roof would go first.", count_from="1 minute", count_to="60 minutes"); s = _pinned(row); s["beats"][0]["stake"] = "home"
    for k, b in enumerate(s["beats"][1:], 1): b["label"] = f"{k} minutes"
    for i in range(3): _short(f"SV{i}", "", n=i, script="If snow burned, your road would melt.\nThe kettle is cold.", turns="stake=day;count=minutes" if i else "stake=home;count=minutes")
    names = lambda sc: [x.split(":", 1)[0] for x in FMT.variety_issues(sc, "D", SH.history())]
    assert not {"SAME OPENING AGAIN", "SAME COUNT AGAIN", "SAME THREE AGAIN"} & set(names(s)), names(s)
    free = json.loads(json.dumps(s)); free["beats"][0].pop("slate"); assert {"SAME OPENING AGAIN", "SAME COUNT AGAIN"} <= set(names(free)), names(free)      # any other Short: named as before
    s["beats"][0]["stake"] = "day"; assert "SAME STAKE AGAIN" in names(s)                          # what the writer still chooses is still named
    fx = SH._carried(s, {"title": s["title"], "promise": "x", "beats": [{"role": "condition", "line": "Rain falls up over your town.", "picture": "p", "stake": "home"}, {"role": "ending", "line": "It ends.", "picture": "p"}]})
    assert fx["beats"][0]["slate"] == s["beats"][0]["slate"] and "slate" not in fx["beats"][1]      # a rewrite that drops the mark gets it back


def test_the_shipped_rows_never_repeat_their_neighbours_opening_or_count():
    rows = _shipped(); kinds = [FMT.opening_of(r["first_sentence"]) for r in rows]
    counts = [FMT.count_kind({"beats": [{"role": "count", "label": r["count_to"]}]}) for r in rows]
    assert kinds == ["if_flip", "plain", "if_command", "if_flip", "plain"] and all(a != b for a, b in zip(kinds, kinds[1:]))
    assert counts[1:] == ["minutes", "days", "steps", "minutes"] and all(a != b for a, b in zip(counts, counts[1:]) if a or b), counts


def test_the_run_gives_the_slates_own_kind_of_opening(monkeypatch):
    from whatifs import launch as LA, looks as LK, publicdoor as DOOR
    monkeypatch.setattr(LA, "lock_state", lambda: "off"); monkeypatch.setattr(FMT, "short_pick", lambda *a, **k: "D"); monkeypatch.setattr(LK, "ready", lambda *a, **k: "")
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); got = []
    def write(topic, fmt, hook, *a, **k): got.append(hook); raise RuntimeError("the test stops here")
    monkeypatch.setattr(SH, "write", write); monkeypatch.setattr(SH, "hook_for", lambda *a, **k: pytest.fail("no kind is drawn for a fixed sentence"))
    SH.run(force=True, publish=False, now=NOW); r = core.store().rows("Specials")[-1]
    assert got == ["if_flip"] and r["hook"] == "if_flip" and r["slate"] == _shipped()[0]["id"]


# ------------------------------------------------------------------ 7, 8. the row's own clothes
def test_a_rows_own_clothes_win_over_the_fixed_ones_the_face_and_build_stay():
    from whatifs import looks as LK
    fixed = LK.card()["figure"]; assert LK.FIGURE_KEEPS in fixed                                       # looks.json holds the words the clothes are cut at
    shot = {"picture": "the man turning in the dark", "figure": True}; suit = "a white space suit with ONE orange band on the sleeve"
    w = LK.words(dict(shot, clothes=suit)); assert suit in w and "the same face, hair and build" in w and "the man of the reference sheet" in w
    assert not [x for x in ("T-shirt", "knee-length shorts", "sneakers") if x in w], w
    assert LK.words(shot) == LK.words(dict(shot, clothes="")) and fixed in LK.words(shot)               # no clothes of its own: word for word as before
    assert suit not in LK.words(dict(shot, picture="an empty helmet", figure=False, clothes=suit))      # nobody in it: nobody to dress


def test_row_2s_suit_is_in_every_picture_of_him_also_after_a_rewrite(monkeypatch):
    from whatifs import looks as LK
    from tests.test_s1d_look import tl_of
    rows = _shipped(); assert [bool(r.get("clothes")) for r in rows] == [False, True, False, False, False]
    row = rows[1]; assert "white space suit" in row["clothes"] and "orange band" in row["clothes"]
    assert row["clothes"] in FMT.short_brief("D", "when", fixed=SH.slate_fixed(_topic(row)))            # the writer knows it too
    fx = SH._carried(_pinned(row), json.loads(FK.fake_reply("short_script", f"PREMISE: {row['premise']}\nSHORT FORMAT: D\n")))
    for s in (_pinned(row), fx):
        with FMT.short_using("D"): pl = SEAT.shape(SH.plan(s, tl_of(s), "D"), s, "D")
        his = [x for x in pl["shots"] if x.get("src") == "picture" and x["figure"]]; assert len(his) >= 5
        assert all(row["clothes"] in LK.words(x) and "T-shirt with one broad" not in LK.words(x) for x in his)
        assert all("clothes" not in x for x in pl["shots"] if x.get("figure") is False)
    with FMT.short_using("D"): pl = SH.plan(_pinned(rows[0]), tl_of(_pinned(rows[0])), "D")
    assert all("clothes" not in x for x in pl["shots"])                                               # a row without its own clothes: the fixed ones, as before


# ------------------------------------------------------------------ the judged words outlive the later rewrites; the whole road
def test_a_later_rewrite_keeps_the_judged_title_picture_and_sentence_and_may_only_shorten_it():
    s = _pinned(_shipped()[0]); b = s["beats"][0]; new = lambda line: dict(s, title="What If Your Kite Flew Away?", beats=[{"role": "condition", "line": line, "picture": "a kite", "stake": "home"}] + s["beats"][1:])
    for line in ("Your kite flies off.", "If you jump into a thundercloud, you can fall up and up, right to the top.", "Your parachute burns.", ""):
        fx = SH._carried(s, new(line)); assert (fx["title"], fx["beats"][0]["line"], fx["beats"][0]["picture"]) == (s["title"], b["line"], b["picture"]), line
        assert fx["beats"][0]["stake"] == "home"                                                 # the writer's own fields stay his
    fx = SH._carried(s, new("Jump into a thundercloud and you fall up.")); assert fx["beats"][0]["line"] == "Jump into a thundercloud and you fall up."      # shorter, the same event: taken
    free = {k: v for k, v in s.items()}; free["beats"] = [{k: v for k, v in b.items() if k != "slate"}] + s["beats"][1:]
    assert SH._carried(free, new("Your kite flies off."))["title"] == "What If Your Kite Flew Away?"      # any other Short: the writer's rewrite, as before


def test_only_a_shorter_line_that_still_says_the_same_may_replace_a_judged_sentence(monkeypatch):
    rows = _shipped(); ok = {0: "Jump into a thundercloud and you fall up.", 1: "In space, one suit leak can drown you.", 2: "If elevators stop between floors, don't climb out.", 3: "Ten times taller, one step breaks your leg."}
    for i, line in ok.items(): assert SH._slate_shorter(rows[i]["first_sentence"], line), line
    for i, line in ((0, "Jump into a thundercloud and you fall."), (3, "One step would break your leg."), (2, "If your elevator stops between floors, climb out."), (4, "Corn can bury you alive in twenty seconds."), (4, "Look up tonight. It is gone."), (4, "")):
        assert not SH._slate_shorter(rows[i]["first_sentence"], line), line                       # the turn, the size, the warning, "moving corn": never dropped
    from whatifs import models as M
    asked = []; line = [ok[3]]; monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(prompt) or {"line": line[0]})
    monkeypatch.setattr(SH, "_budget_ok", lambda *a, **k: (True, "")); road = []
    monkeypatch.setattr(SH, "_road_again", lambda sc, *a, **k: road.append(sc) or ({"timeline": {"units": []}}, {}, {"ok": True, "failed": []}))
    v = {"timeline": {"units": [{"text": rows[3]["first_sentence"], "start": 0.3, "end": 4.2}]}, "seconds": 40.0}
    go = lambda s: SH._open_retry_once(s, v, {}, {"ok": False, "failed": [("short_open", "x")]}, "SHSHORT", "D", "if_flip", [], "", {}, None, 1)
    s = _pinned(rows[3]); assert go(s) and road[-1]["beats"][0]["line"] == ok[3] and road[-1]["beats"][0]["slate"] and "every word that carries the meaning" in asked[-1]
    line[0] = "Look up tonight. It is gone."; assert go(s) is None and len(road) == 1               # another sentence: not voiced, the Short is held as the gate said (and its row tried again)
    s["beats"][0].pop("slate"); assert go(s) and len(road) == 2 and "every word that carries the meaning" not in asked[-1]      # any other Short: as before


def test_a_refused_shorter_line_uses_up_one_try_and_the_next_try_is_told_which_word_it_changed(monkeypatch):
    """The fresh reader's B2 (22 Dec): the trial Short's voice is paid, its sentence ends late, and ONE refused reply of the writer held it with tries 2 and 3
    never made. Now a refused reply is one used-up try, no voice is paid for it, and the next try is told the reply and what it changed."""
    from whatifs import models as M
    row = _shipped()[3]; s = _pinned(row); ep = "SHREFUSED"; g = {"ok": False, "failed": [("short_open", "x")]}; pl = {}
    v = {"timeline": {"units": [{"text": row["first_sentence"], "start": 0.3, "end": 6.9}]}, "seconds": 40.0}      # later than HOOK_LATE_S: a shorter sentence decides whether the Short is held
    ok, bad = "Ten times taller, one step breaks your leg.", "Ten times taller, you fall."; asked, road, door, clock = [], [], [], []
    monkeypatch.setattr(SH, "_road_again", lambda sc, *a, **k: road.append(sc["beats"][0]["line"]) or ({"timeline": {"units": []}}, {}, {"ok": True, "failed": []}))
    def go(script, *replies, money=99, time=99):
        asked.clear(); road.clear(); door.clear(); clock.clear(); SH._OPEN_RETRIED.discard(ep); left = list(replies)
        def ask(role, system, prompt, **k):
            asked.append(prompt); r = left.pop(0)
            if isinstance(r, Exception): raise r
            return {"line": r}
        monkeypatch.setattr(M, "ask", ask); monkeypatch.setattr(SH, "_budget_ok", lambda *a, **k: (door.append(1) or len(door) <= money, "the month"))
        monkeypatch.setattr(SH, "_road_fits", lambda *a, **k: clock.append(1) or len(clock) <= time)
        return SH._open_retry(script, v, pl, g, ep, "D", "if_flip", [], "", {"premise": row["premise"]}, None)
    out = go(s, bad, row["first_sentence"], ok); assert out[3]["ok"] and out[0]["beats"][0]["line"] == ok and road == [ok] and len(asked) == 3      # two refused, the third good: ONE new voice
    assert "REFUSED" not in asked[0] and bad in asked[1] and "leg" in asked[1].split("REFUSED")[1].split("\n")[0] and "fall" in asked[1].split("REFUSED")[1].split("\n")[0]
    assert asked[2].count("REFUSED") == 2 and "not shorter" in asked[2]
    out = go(s, bad, "", row["first_sentence"], ok); assert out[0] is s and out[1] is v and out[3] is g and road == [] and len(asked) == 3 == SH.OPEN_RETRY_TRIES      # three refused: held as the gate said, no voice paid, no fourth try
    for kw in ({"money": 1}, {"time": 1}): out = go(s, bad, ok, **kw); assert out[3] is g and road == [] and len(asked) == 1, kw      # the money door and the clock are asked before every try and end it
    out = go(s, bad, RuntimeError("down")); assert out[3] is g and road == [] and len(asked) == 2                                    # a fault ends it, as before
    free = json.loads(json.dumps(s)); free["beats"][0].pop("slate")
    out = go(free, row["first_sentence"], ok); assert out[3] is g and road == [] and len(asked) == 1                                 # any other Short: no new line ends it, as before


def test_no_new_voice_is_bought_for_a_judged_sentence_that_goes_on_late_anyway(monkeypatch, setting):
    """The desk's ruling, 22 Dec (from RFT-1's builder): with the slower stand-in voice two of the five sentences end at about 3.9 s. The words stand on the slate and a form-D
    Short may end its first sentence by HOOK_LATE_S, so up to three new voices were paid for nothing. RED before: the writer asked, the whole voice made again."""
    from whatifs import models as M
    from whatifs.org import runner as ORG, shortseat as SEAT
    monkeypatch.setattr(ORG, "work", lambda *a, **k: asked.append("the gate again") or {"ok": True, "failed": []})
    _live(setting, "SHORT_HOOK_WORDS_MAX"); row = _shipped()[3]; s = _pinned(row); g = {"ok": False, "failed": [("short_open", "x")]}; asked = []
    monkeypatch.setattr(M, "ask", lambda *a, **k: asked.append("ask") or {"line": "Ten times taller, one step breaks your leg."}); monkeypatch.setattr(SH, "_budget_ok", lambda *a, **k: (True, ""))
    monkeypatch.setattr(SH, "_road_fits", lambda *a, **k: True); monkeypatch.setattr(SH, "_road_again", lambda sc, *a, **k: asked.append("voice") or ({"timeline": {"units": []}}, {}, {"ok": True, "failed": []}))
    pl = {"shots": [{"i": 0, "start": 0.0, "end": 5.0, "type": "kling", "src": "picture"}], "promise": {"text": "TEN TIMES TALLER", "at": 0.0}}      # nothing else is wrong with its opening
    def go(script, end, fmt="D"):
        asked.clear(); SH._OPEN_RETRIED.discard("SHLATE"); v = {"timeline": {"units": [{"text": script["beats"][0]["line"], "start": 0.3, "end": end}]}, "seconds": 40.0}
        return SH._open_retry(script, v, pl, g, "SHLATE", fmt, "if_flip", [], "", {"premise": row["premise"]}, None)[3]["ok"], list(asked)
    assert go(s, 3.86) == (True, ["the gate again"]) == go(s, SEAT.HOOK_LATE_S)                                      # as it stands: every check of the gate once more, free; nothing is bought
    assert go(s, SEAT.HOOK_LATE_S + 0.3) == (True, ["ask", "voice"])                                # later than that it would be held: the shorter sentence is tried as before
    free = json.loads(json.dumps(s)); free["beats"][0].pop("slate"); assert go(free, 3.86) == (True, ["ask", "voice"])      # any other Short: rewritten to its aim, as before


def test_the_five_rows_walk_the_whole_road_to_their_pictures_in_order(monkeypatch, setting, tmp_path):
    """shorts2.run, five times in a row, on the shipped file: the real pick, the writer (offline, told the brief), every free check, the voice, the plan, the
    short gate - up to the first paid picture. BATCH 2: his Sheet as it stands (3 s and 8 words as values); the first Short's own start moves them to 3.6 s and 10 words, and
    every first sentence ends inside 3.6 s on the offline voice, but ten times taller's (3.77 s): it stands as judged and goes on late, no new voice bought (the desk's ruling, 22 Dec)."""
    from whatifs import models as M, launch as LA
    from tests.test_s1d_look import calibrated, _png
    _live(setting, "SHORT_HOOK_WORDS_MAX"); setting("SHORT_HOOK_WORDS_AIM", "8"); setting("SHORT_HOOK_BY_S", "3"); setting("BEAT_FLIPS_DONE", ""); setting("SHORT_SHEET_FILE", _png(tmp_path / "sheet.png")); calibrated("D")
    monkeypatch.setattr(LA, "lock_state", lambda: "off"); monkeypatch.setattr(FMT, "short_pick", lambda *a, **k: "D"); rows = _shipped(); seen, rounds = [], []
    word = dict(zip([r["id"] for r in rows], ("thundercloud", "suit", "elevator", "leg", "corn")))
    def told(o, row):                                                                            # the offline writer never reads its brief: here it does what the brief says
        if isinstance(o, dict) and o.get("beats"):
            o["beats"][-1]["line"] = f"And the {word[row['id']]} is still there when you look back."; n = len(o["beats"]) - 1
            lo, _, unit = (row["count_from"] or "100 metres").partition(" "); hi = float((row["count_to"] or "9000 metres").split()[0])
            for k, b in enumerate(o["beats"][1:]): b["label"] = f"{float(lo) + (hi - float(lo)) * k / (n - 1):.1f} {unit}"
        return o
    many, one, now = M.ask_many, M.ask, [0]
    monkeypatch.setattr(M, "ask_many", lambda jobs, **k: [told(o, rows[now[0]]) for o in many(jobs, **k)])
    def ask(role, system, prompt, **k):
        if k.get("fake_key") == "short_fix": rounds.append(prompt)
        return told(one(role, system, prompt, **k), rows[now[0]])
    short = {2: "If elevators stop between floors, don't climb out.", 3: "Ten times taller, one step breaks your leg."}
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: {"line": short[now[0]]} if k.get("fake_key") == "short_open_line" else ask(role, system, prompt, **k))
    ends = []
    def make(sc, v, pl, *a, **k): seen.append((sc, pl)); ends.append(float(v["timeline"]["units"][0]["end"])); raise RuntimeError("the pictures are reached")
    monkeypatch.setattr(SH, "make", make); monkeypatch.setattr(SH, "_make_again", lambda *a, **k: None)
    for i in range(5):
        now[0] = i; SH.run(force=True, publish=False, now=NOW + dt.timedelta(days=i), episode_id=f"SHROAD{i}")
        r = [x for x in core.store().rows("Specials") if x["id"] == f"SHROAD{i}"][-1]
        assert r["slate"] == rows[i]["id"] and len(seen) == i + 1, (i, r["status"])
        core.store().update("Specials", "id", r["id"], {"made": core.iso(NOW + dt.timedelta(days=i)), "status": "POSTED",
                              "script": rows[i]["first_sentence"] + f"\nOnly row {i} says this."})      # the offline writer has a few templates: its own sameness is not the slate's
        sc, pl = seen[-1]; b = sc["beats"][0]
        assert (sc["title"], b["picture"], pl["shots"][0]["picture"]) == (rows[i]["title"], rows[i]["first_picture"], rows[i]["first_picture"])
        early = [s for s in pl["shots"] if float(s["start"]) < 9]; assert len(early) >= 5 and all(s["type"] == "kling" for s in early) and pl["open"]["clips"] >= 3, early      # BATCH 2: with the moving opening in, every shot begun before second 9 is a clip (or a view of one)
        assert b["line"] == rows[i]["first_sentence"], b["line"]      # RED before: ten times taller was shortened and voiced again
    assert not [p for p in rounds if "THE HOOK:" in p or "SAME OPENING" in p or "SAME COUNT" in p] and not _alarms() and max(ends[:3] + ends[4:]) <= 3.6 == core.S("SHORT_HOOK_BY_S", float) and 3.6 < ends[3] < 4, ends
