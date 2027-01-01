"""K31: the flowing scenes never swap a person, are never paid twice, never fall back to the old look. Offline, WI_FAKE=1."""
import datetime as dt, hashlib, json, os

import numpy as np, pytest, time_machine
from PIL import Image
from whatifs import comicfilm as CF, comicwrite as CW, core, flowplan as FP, models as M, paintbuy as PB, paintfilm as PF, paintplan as PP, sellers as SL
from tests.test_flowplan_30dec import LINES, PEOPLE, answer, clock_of, film

NOW = dt.datetime(2026, 12, 30, 9, tzinfo=dt.timezone.utc)
FOUR = [{"name": n, "called": f"the {c} figure", "look": f"a {c} one", "clothes": f"a long closed {c} coat, grey trousers"} for n, c in (("Ada", "red"), ("Ben", "green"), ("Cleo", "blue"), ("Dan", "yellow"))]


def noise(path, black=()):
    """A painted sheet of four fields, two above two; the fields in black cannot be cut."""
    a = np.random.default_rng(7).integers(40, 215, (90, 160, 3), np.uint8); im = np.array(Image.fromarray(a).resize((1376, 768), Image.BICUBIC))
    for k in black: im[(k // 2) * 384:(k // 2) * 384 + 384, (k % 2) * 688:(k % 2) * 688 + 688] = 2
    Image.fromarray(im).save(path); return path


def fine(system, prompt, images, **k): return {"ok": True, "fault": "", "faces": [[[.5, .4]]] * len(images), "wrong": [False] * len(images)}


def told(prompt): return [json.loads(x) for x in prompt[prompt.rindex("\nSCENES\n") + 8:].splitlines() if x.startswith("{")]


def direction(prompt, people, who=None):
    return {"people": people, "scenes": [{"n": r["n"], "place": "the wheel room high over a windy valley", "who": who or [x["name"] for x in people], "view": "whole bodies, from the left side",
                                          "first": f"Everybody stands wide at the great wheel. Scene {r['n']}.", "goes": [{"on": "", "does": f"They all throw their whole weight against the wheel, scene {r['n']}."}], "hits": []} for r in told(prompt)]}


# ------------------------------------------------------------------ 1. the wrong person
def test_1_a_cast_field_that_cannot_be_cut_moves_nobody(tmp_path, monkeypatch, setting):
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: direction(prompt, FOUR)); inner = SL.buy
    def buy(kind, text, ep, path, refs=(), **k):
        inner(kind, text, ep, path, refs, **k)
        if "flow_cast" in os.path.basename(path): noise(path, black=(1,))      # Ben's corner: top right
        return path
    monkeypatch.setattr(SL, "buy", buy); PF.prepare(p, script, v, wd)
    scene = next(b["text"] for b in bought if "attached picture shows people" in b["text"]); line = scene[scene.index("attached picture shows people"):].split(". In every field")[0]      # K30 L4: our style picture is named first, "shows only how we draw"; the cast sentence is the one judged
    assert "top left Ada" in line and "bottom left Cleo" in line and "bottom right Dan" in line and "Ben" not in line and "top right" not in line, line


def test_1_the_callers_list_is_not_changed_behind_its_back(tmp_path):
    sheet = FP.cast_sheets(FP.people_of(FOUR))[0]; had = list(sheet["fields"]); trial = dict(sheet, text="x")
    rec = PB.sheet_ready("SC1", trial, str(tmp_path), buy=lambda kind, text, ep, path, refs=(), **k: noise(path, black=(1,)), pays=lambda need: True, look=fine)
    assert rec["ready"] and [f["name"] for f in rec["fields"]] == ["cast_1", "cast_3", "cast_4"] and sheet["fields"] == had and len(sheet["fields"]) == 4


# ------------------------------------------------------------------ 2. paid twice, then the old look
MANY = LINES * 4


def _long_film(tmp_path, monkeypatch, setting, ask):
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask, lines=MANY); setting("COMIC_FILM_MAX_INR", "1500"); return p, script, v, wd, bought


def test_2_the_number_of_long_scenes_is_asked_once_and_a_paid_part_is_never_asked_again(tmp_path, monkeypatch, setting):
    asked, away, most = [], [True], [3]
    def ask(role, prompt, step="", **k):
        n = told(prompt)[0]["n"]
        if n > 1 and away[0]: raise CW.Away("503 the writer is away")
        asked.append(n); return answer(prompt)
    p, script, v, wd, _b = _long_film(tmp_path, monkeypatch, setting, ask); monkeypatch.setattr(FP, "long_most", lambda p_: most[0])
    with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)
    first = list(asked); away[0] = False; most[0] = 2; PF.prepare(p, script, v, wd)
    assert first == [1] and asked.count(1) == 1 and len(asked) == 2 and FP.of(script) and "flow_no" not in script["painted"]


@pytest.mark.parametrize("why", ["unreadable", "away", "store", "money"])
def test_2_what_can_pass_waits_and_never_takes_the_old_road(tmp_path, monkeypatch, setting, why):
    steps = []
    def ask(role, prompt, step="", **k):
        steps.append(step)
        if why == "away": raise CW.Away("503 the writer is away")
        return {"scenes": "none"} if why == "unreadable" else answer(prompt)
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask)
    if why == "store": monkeypatch.setattr(FP, "direct", lambda *a, **k: (_ for _ in ()).throw(OSError("the Drive did not answer")))
    if why == "money": monkeypatch.setattr(CF, "_fits", lambda p_, need, after: False)
    with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)
    assert "paint_sheets" not in steps and "flow_no" not in script["painted"] and not bought and p["after"] > core.iso(core.now_utc())


def test_2_he_is_told_once_when_it_waits_longer_than_two_days(tmp_path, monkeypatch, setting):
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: {"scenes": "none"}); cards = lambda: [r for r in core.store().rows("Owner_Actions") if "flow" in str(r.get("dedupe_key"))]
    for hours, want in ((0, 0), (25, 0), (49, 1), (73, 1)):
        with time_machine.travel(NOW + dt.timedelta(hours=hours), tick=False):
            with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)
        assert len(cards()) == want, hours


def test_2_a_film_without_lines_or_times_can_never_flow(tmp_path, monkeypatch, setting):
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, lambda *a, **k: pytest.fail("nobody is asked")); script["painted"] = {"sheets": [], "fields": {}}
    assert FP.begin(p, dict(script, lines=[]), {"seconds": 0, "clock": {"words": [], "lines": []}}, wd, []) is False


def test_2_a_film_that_cannot_flow_stays_private(tmp_path, monkeypatch, setting):
    setting("PAINTED_ON", "TRUE"); sent = []
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, lambda *a, **k: pytest.fail("x"))
    script["painted"] = {"sheets": [], "fields": {}, "shots": [], "plans": []}
    CF._no_flow(p, script); assert p.get("no_flow") is True and CF.stays_private(p)
    flowing = dict(script, painted={"flow": {"scenes": []}}); q = dict(p); q.pop("no_flow"); CF._no_flow(q, flowing); assert not q.get("no_flow")
    stage = dict(script, painted=None); CF._no_flow(q, stage); assert not q.get("no_flow")


def test_2_two_killed_jobs_over_one_part_are_followed_by_one_more_ask_after_the_rest(tmp_path, monkeypatch, setting):
    class Killed(BaseException): pass
    asked, dead = [], [2]
    def ask(role, prompt, step="", **k):
        asked.append(step)
        if dead[0]: dead[0] -= 1; raise Killed()
        return answer(prompt)
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask)
    for _job in (1, 2):
        with pytest.raises(Killed): PF.prepare(p, script, v, wd)
    with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)      # not a third time at once: it rests
    assert len(asked) == 2
    PF.prepare(p, script, v, wd); assert len(asked) == 3 and FP.of(script)


def test_2_a_first_answer_with_an_open_name_stands_and_nobody_is_asked_again(tmp_path, monkeypatch, setting):
    asked = []
    def ask(role, prompt, step="", **k):
        asked.append(step)
        if len(asked) > 1: raise CW.Away("503 the writer is away")
        d = answer(prompt)
        for x in d["scenes"]: x["who"] = ["Nora", "Tim", "Otto"]
        return d
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask); PF.prepare(p, script, v, wd)
    assert len(asked) == 1 and FP.of(script) and all("Otto" in x["also"] for x in FP.of(script)["scenes"])


# ------------------------------------------------------------------ 3. the sheets that fall out
def _money_for(monkeypatch, sheets):
    """The film's purse carries the people's sheet and so many sheets of scenes, no more."""
    pays = CF._pays
    def booked(p, what, need, after):
        if what.endswith("painted sheets") and int(what.split()[0]) > sheets: raise CF.Held("money: no room")
        return pays(p, what, need, after)
    monkeypatch.setattr(CF, "_pays", booked)


@pytest.mark.parametrize("sheets,goes", [(3, True), (1, False)])
def test_3_scene_sheets_left_for_money_do_not_count_against_the_others(tmp_path, monkeypatch, setting, sheets, goes):
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt), lines=LINES * 2); setting("COMIC_FILM_MAX_INR", "1500"); setting("PICTURE_HALF_PRICE_ON", "TRUE")
    monkeypatch.setattr(SL, "picture_later_on", lambda *a, **k: True); monkeypatch.setattr(SL, "pic_known", lambda *a: False); _money_for(monkeypatch, sheets)
    if goes:
        PF.prepare(p, script, v, wd); painted = script["painted"]
        assert len(painted["shots"]) == len(painted["flow"]["scenes"]) and len([s for s in painted["sheets"] if s.get("ready")]) == 1 + sheets and len(painted["sheets"]) > 1 + sheets + 1
    else:
        with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)      # under two of five scenes with a painting of their own: it waits for money
        assert not script["painted"].get("shots")


def test_3_a_short_sheet_taken_with_a_field_gone_is_not_paid_again(tmp_path, monkeypatch, setting):
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt)); PF.prepare(p, script, v, wd); S_ = script["painted"]["shots"]; inner = SL.buy; looks = []
    def buy(kind, text, ep, path, refs=(), **k):
        inner(kind, text, ep, path, refs, **k); return noise(path, black=(0,))
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(M, "ask_vision", lambda *a, **k: (looks.append(1), fine(*a, **k))[1])
    mk = lambda at: {"w": 1080, "h": 1920, "fps": 30, "secs": S_[at]["secs"], "at": at, "layers": [{"pic": "wide.png"}]}
    sp = {"ep": "SHFLOW"}; n = len(bought)
    FP.short("FLOWFILM", script, sp, [mk(i) for i in range(len(S_))], wd, [], lambda: 0, lambda inr: True); first = (len(bought) - n, len(looks)); assert first[0] >= 1
    FP.short("FLOWFILM", script, sp, [mk(i) for i in range(len(S_))], wd, [], lambda: 0, lambda inr: True)
    assert (len(bought) - n, len(looks)) == first


# ------------------------------------------------------------------ 4. who is who
CLOCK = clock_of(); TIMES = None
SCENE = [{"n": 1, "lines": [1], "t0": 0.0, "t1": 4.0, "secs": 4.0}]
ROWS = [{"say": LINES[0]}]


def one(people, who, had=(), ask_again=False):
    d = {"people": people, "scenes": [{"n": 1, "place": "the long hill at dusk", "who": who, "view": "v", "first": "Everybody stands by the wheel.", "goes": [{"on": "", "does": "Somebody pulls the big lever down hard."}], "hits": []}]}
    return FP.read(d, SCENE, ROWS, CLOCK, had, ask_again)


def settled(people, who, had=()):
    """The answer as it is read at last: what is in doubt is asked once more, then settled without losing anybody."""
    try: return one(people, who, had, True)
    except ValueError: return one(people, who, had)


def P(name, called, look="a face of their own", clothes="a long closed coat"): return {"name": name, "called": called, "look": look, "clothes": clothes}


def test_4_two_people_with_one_name_are_two_people():
    people, (s,) = settled([P("Sam", "the tall baker"), P("Sam", "the short porter")], ["Sam"])
    assert len({x["name"] for x in people}) == 2 and sorted(s["who"]) == sorted(x["name"] for x in people)
    with pytest.raises(ValueError, match="Sam"): one([P("Sam", "the tall baker"), P("Sam", "the short porter")], ["Sam"], ask_again=True)      # first it is asked once more
    again = FP.people_of([P("Sam", "the tall baker in other words")], people); assert len(again) == 2      # a later part that names one who stands adds nobody


def test_4_long_names_alike_in_their_first_sixty_letters_are_two_people():
    a, b = ("the very old keeper of the lighthouse at the northern end of " + x for x in ("the pier", "the quay"))
    people, (s,) = settled([P(a, "the bent keeper"), P(b, "the young keeper")], [a, b])
    assert len(people) == 2 and len(set(s["who"])) == 2


def test_4_a_called_that_is_another_s_name_draws_nobody_else():
    people, (s,) = settled([P("Ann", "Bea"), P("Bea", "the woman in green")], ["Bea"])
    assert s["who"] == ["Bea"]
    shot = {"n": 1, "secs": 4.0, "flow": {"goes": [{"at": 0.0, "does": "The old man lifts the sack."}], "who": [dict(P("Ann", "the round-headed old man"), name="Ann"), dict(P("the old man", "the round-headed porter in blue"), name="the old man")]}}
    assert "porter in blue lifts" in FP.words(shot)


def test_4_somebody_else_under_a_name_that_stands_is_asked_about():
    had = FP.people_of([P("Sam", "the tall baker", "tall, floury", "a white apron over a grey shirt")])
    with pytest.raises(ValueError, match="Sam"): one([P("Sam", "the short porter", "short, bald", "a brown leather jacket, blue jeans")], ["Sam"], had, True)
    people, (s,) = one([P("Sam", "the tall baker", "tall, floury", "a white apron over a grey shirt")], ["Sam"], had, True); assert len(people) == 1 and s["who"] == ["Sam"]      # one who stands, said again: nothing to ask


def test_4_somebody_else_who_keeps_a_name_that_stands_is_still_drawn_as_himself():
    had = FP.people_of([P("Sam", "the tall baker", "tall, floury", "a white apron over a grey shirt")])
    people, (s,) = settled([P("Sam", "the short porter", "short, bald", "a brown leather jacket, blue jeans")], ["Sam"], had)
    assert [x["name"] for x in people] == ["Sam", "Sam 2"] and s["who"] == ["Sam 2"] and people[1]["called"].endswith("porter")
    for again in (P("Sam", "the tall floury baker", "a tall baker in flour", "a white apron over a grey shirt"), P("Sam", "the man with flour in his hair", "a big floury man", "a white apron over a grey shirt")):
        reworded, (t,) = settled([again], ["Sam"], had); assert len(reworded) == 1 and t["who"] == ["Sam"], again      # the same one said in other words, in the same clothes, is nobody new


def test_4_a_doubtful_first_answer_is_settled_by_code(tmp_path, monkeypatch, setting):
    asked = []
    def ask(role, prompt, step="", **k):
        asked.append(step); d = answer(prompt)
        for s in d["scenes"]: s["who"] = ["Nora", "Tim", "Otto"]      # nobody is called Otto in "people"
        return d
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask); PF.prepare(p, script, v, wd)
    assert asked == ["paint_shots"] and FP.of(script) and all("Otto" in x["also"] for x in FP.of(script)["scenes"])


def test_4_somebody_new_in_a_later_part_without_a_line_in_people_is_asked_for_and_never_cut_away():
    had = FP.people_of([P("Nora", "the tall woman")])
    with pytest.raises(ValueError, match="Otto"): one([], ["Nora", "Otto"], had, True)
    people, (s,) = settled([], ["Nora", "Otto"], had)
    assert s["who"] == ["Nora"] and "Otto" in FP.order(FP.scene_sheets([s], people)[0]).split("\nfield 1 (", 1)[1]


def test_4_a_fifth_person_is_told_in_the_words_of_the_scene():
    five = [P(n, f"the {n.lower()} one in {c}") for n, c in zip(("Ada", "Ben", "Cleo", "Dan", "Eve"), ("red", "green", "blue", "gold", "white"))]
    people, (s,) = settled(five, [x["name"] for x in five])
    assert len(s["who"]) == 4 and "in white" in FP.order(FP.scene_sheets([s], people)[0]).split("\nfield 1 (", 1)[1]


def test_4_more_than_eight_people_and_long_looks_lose_no_name_from_an_order():
    people = FP.people_of([P(f"Person{k}", f"the number {k} figure", "very tall and thin " * 16) for k in range(12)])
    assert len(people) == 12
    scenes = [{"n": n, "place": "a square " * 25, "view": "whole bodies", "who": [f"Person{4 * n - 4 + k}" for k in range(3 if n < 3 else 4)], "first": "They run across it. " * 40} for n in (1, 2, 3)]
    for sheet in FP.scene_sheets(scenes, people):
        text = FP.order(sheet)
        for s in scenes:
            for w in s["who"]: assert f"\n{w}: " in text and w in text.split("\nfield 1 (", 1)[1], w


# ------------------------------------------------------------------ 5. the words of a scene
def _clock(spans):
    words = [{"w": w, "t0": a, "t1": b} for w, a, b in spans]
    return {"words": words, "lines": [{"first": 0, "last": len(words) - 1, "who": ""}]}


def test_5_a_word_that_begins_just_before_a_cut_is_in_one_scene():
    clock = _clock([("one", 0.0, 1.0), ("two", 3.97, 4.2), ("three", 4.3, 5.0)]); scenes = [{"n": 1, "lines": [1], "t0": 0.0, "t1": 4.0, "secs": 4.0}, {"n": 2, "lines": [1], "t0": 4.0, "t1": 8.0, "secs": 4.0}]
    got = [w for s in scenes for w, _t in FP.said(s, [{"say": "one two three"}], clock)]
    assert got == ["one", "two", "three"]


def test_5_a_first_line_under_a_twentieth_of_a_second_is_not_lost():
    got = FP.cut([{"say": "a"}, {"say": "b"}], [(0.0, 0.03), (0.03, 4.0)])
    assert sorted(n for s in got for n in s["lines"]) == [1, 2] and got[0]["t0"] == 0.0
    mid = FP.cut([{"say": "a"}] * 3, [(0.0, 4.0), (4.0, 4.03), (4.03, 8.0)])
    assert sorted(n for s in mid for n in s["lines"]) == [1, 2, 3] and all(a["t1"] == b["t0"] for a, b in zip(mid, mid[1:]))


@pytest.mark.parametrize("spans", [[("slowly", 0.0, 5.6), ("afterwards", 5.6, 12.0)], [("a", 0.0, 0.4), ("loooong", 0.4, 11.0), ("z", 11.0, 12.0)], [("aaaah", 0.0, 12.0)]])
def test_5_no_cut_inside_a_word(spans):
    clock = _clock(spans); got = FP.cut([{"say": " ".join(w for w, _a, _b in spans)}], [(0.0, 12.0)], clock)
    for s in got[1:]: assert not any(a + 1e-6 < s["t0"] < b - 1e-6 for _w, a, b in spans), (s["t0"], spans)
    assert got[0]["t0"] == 0.0 and got[-1]["t1"] == 12.0


# ------------------------------------------------------------------ 6. by hand, and a channel that is not marked
def _passed(fid="SC1"):
    from whatifs import publicdoor as DOOR
    row = {"ts": core.iso(NOW), "id": fid, "kind": "setfilm", "format": "comic", "title": "Title One", "status": DOOR.NO_VERDICT, "yt_id": "", "sec": "500", "file": "drive:x"}
    core.store().append("Specials", [row]); return row


def test_6_a_film_begun_by_hand_stays_private_however_many_jobs_it_takes(setting, monkeypatch, tmp_path):
    from whatifs import governor as G, setplan as SPL
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "w")); monkeypatch.setattr(CF, "rest_inr", lambda *a: 0.0); monkeypatch.setattr(G, "film_holds", lambda *a: True); monkeypatch.setattr(G, "film_over", lambda: None)
    SPL._row(CF.PAPER, "SC1", NOW, json=json.dumps({"id": "SC1", "title": "Title One", "idea": "", "step": "voice", "jobs": 0, "begun": core.iso(NOW), "plan": {}}))
    def waits(p, wd, now): raise CF.Waits("its pictures are being drawn")
    setting("COMIC_ON", "FALSE"); monkeypatch.setattr(CF, "make", waits); CF._film(NOW, True)      # started by hand: its first job
    setting("COMIC_ON", "TRUE"); sent = []
    monkeypatch.setattr(CF, "make", lambda p, wd, now: {"id": "SC1", "sec": 500}); monkeypatch.setattr(CF, "send", lambda row, private, now=None: sent.append(private) or {"status": "x"})
    CF._film(NOW + dt.timedelta(hours=3), False)      # the clock ends it
    assert sent == [True]
    _passed(); monkeypatch.setattr(CF, "unsent", lambda *a, **k: {"id": "SC1"}); monkeypatch.setattr(CF, "due", lambda *a: "send"); CF.run(NOW + dt.timedelta(hours=6))
    assert sent == [True, True]


@pytest.mark.parametrize("new_key", [False, True])
def test_6_with_no_marked_channel_a_film_goes_nowhere_and_nobody_is_alarmed(setting, monkeypatch, tmp_path, new_key):
    from whatifs import publicdoor as DOOR, publish as PUB, release as REL, setfilm as SF
    setting("COMIC_ON", "TRUE"); setting("YT_CHANNEL_MARK", ""); went = []
    if new_key: monkeypatch.setenv("G_REFRESH_YT", "x")
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "w")); monkeypatch.setattr(REL, "master", lambda row: ("film.mp4", "sha")); monkeypatch.setattr(CF, "_words", lambda *a: ("words", ["tag"]))
    def back(p, wd, what):
        with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8") as f: json.dump({}, f)
        return {what: 1}
    monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: went.append(1) or "vid1"); monkeypatch.setattr(CF, "_went", lambda row, got, *a, **k: got)
    monkeypatch.setattr(CF, "_by_hand_road", lambda row, now: went.append("card"))
    row = _passed(); monkeypatch.setattr(CF, "unsent", lambda now=None: row)
    got = CF.send(row, False, NOW)
    assert not went and got["status"] == DOOR.NO_VERDICT and core.store().rows("Specials")[-1]["status"] == DOOR.NO_VERDICT and not core.store().rows("Owner_Actions")
    assert CF._due(NOW) == ""      # no job is started for it, and no other film beside it
    setting("YT_CHANNEL_MARK", hashlib.sha256(b"ours").hexdigest()[:16]); assert CF._due(NOW) == "send"
    monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"channel": "mute"}); CF.send(row, True, NOW); assert not went      # marked, but YouTube does not say which channel the key opens
    monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {}); CF.send(row, True, NOW); assert went == [1]


@pytest.mark.parametrize("why", ["no mark", "begun by hand", "the first painted film"])
def test_6_no_card_asks_him_to_publish_a_film_that_is_held_or_private(setting, monkeypatch, why):
    from whatifs import publicdoor as DOOR, publish as PUB, release as REL, setplan as SPL
    setting("POST_BY_HAND_ON", "TRUE"); setting("LONG_BY_HAND", ""); setting("PAINTED_ON", "TRUE")
    setting("YT_CHANNEL_MARK", "" if why == "no mark" else hashlib.sha256(b"ours").hexdigest()[:16])
    monkeypatch.setattr(PUB, "drive_rename", lambda *a: None)
    with time_machine.travel(NOW, tick=False):
        row = _passed(); DOOR.record("SC1", "pass", digest="x")
        SPL._row(CF.PAPER, "SC1", NOW, short_id="made: SC1", json=json.dumps({"id": "SC1", "title": "Title One", **({"hand": True} if why == "begun by hand" else {})}))
        if why == "the first painted film": SPL._row(CF.REC, "SC1", NOW, json=json.dumps({"drawer": "painted"}))
    REL.by_phone(NOW + dt.timedelta(hours=30))
    assert core.store().rows("Specials")[-1]["status"] == row["status"] and not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "post_film"]


def test_6_a_film_held_for_the_channel_mark_raises_no_silence_alarm(setting, monkeypatch):
    from whatifs import publicdoor as DOOR, silence as SIL
    setting("YT_CHANNEL_MARK", ""); monkeypatch.setattr(SIL, "open_slot", lambda now: True); _passed(); DOOR.record("SC1", "pass", digest="x")
    for days in (0, 30): SIL.tick(NOW + dt.timedelta(days=days))
    assert not [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == SIL.KEY]


# ------------------------------------------------------------------ the review's mends
import re
ASKS = re.compile(r"publish|visibility|put it up|put its file|open it|make it public|did not reach youtube|still private|not public", re.I)


def _ten_days(monkeypatch, fid="SC1"):
    """Every pass of the clock and the daily job for ten days, the film jobs they start included. Returns the cards and mails that speak of the long film."""
    from whatifs import builds as BLD, manage as MG, setfilm as SF
    disp = []; monkeypatch.setattr(BLD, "dispatch", lambda w, i=None, **k: disp.append((w, dict(i or {}))) or True)
    for h in range(3, 243, 6):
        with time_machine.travel(NOW + dt.timedelta(hours=h), tick=True):
            core._settings_cache = None; disp.clear(); MG.tick()
            if ("special.yml", {"kind": "set"}) in disp: SF.run()
            if h % 24 == 9: MG.learn()
    core.flush_log()
    cards = [f"{r.get('kind')}: {r.get('text')}" for r in core.store().rows("Owner_Actions")]
    mails = [str(r.get("message") or r.get("msg")) for r in core.store().rows("Run_Log") if "EMAIL" in str(r.get("message") or r.get("msg"))]
    return [x for x in cards + mails if x.startswith("post_film") or re.search("long film|Title One|the film", x, re.I) and ASKS.search(x)]


def _held(setting, monkeypatch, tmp_path, why):
    from whatifs import publicdoor as DOOR, publish as PUB, setplan as SPL
    for k, v in {"POST_BY_HAND_ON": "TRUE", "LONG_BY_HAND": "", "PAINTED_ON": "TRUE", "COMIC_ON": "TRUE", "STORY_ON": "TRUE", "PAUSED": "FALSE", "VOICE": "A"}.items(): setting(k, v)
    setting("YT_CHANNEL_MARK", "" if why == "no mark" else hashlib.sha256(b"ours").hexdigest()[:16])
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "w")); monkeypatch.setattr(PUB, "drive_rename", lambda *a: None)
    with time_machine.travel(NOW, tick=False):
        row = _passed(); DOOR.record("SC1", "pass", digest="x")
        SPL._row(CF.PAPER, "SC1", NOW, short_id="made: SC1", json=json.dumps({"id": "SC1", "title": "Title One", "step": "door", **({"hand": True} if why.startswith("by hand") else {})}))
        SPL._row(CF.REC, "SC1", NOW, json=json.dumps({"drawer": "painted" if why.startswith("first") else "stage"}))
        if why.endswith("uploaded"): core.store().update("Specials", "id", "SC1", {"status": "PRIVATE (the desk looks at it and opens it)", "yt_id": "vid1"})
        if why.endswith("broke"): core.store().update("Specials", "id", "SC1", {"status": "HELD (its upload broke 4 times)"}); CF._try("SC1", {"private": True, "first": core.iso(NOW)}, NOW)
    return core.store().rows("Specials")[-1]["status"]


@pytest.mark.parametrize("why", ["no mark", "by hand, uploaded", "by hand, its upload broke", "first painted, uploaded", "first painted, its upload broke"])
def test_6_for_ten_days_nothing_asks_him_to_publish_a_held_film(setting, monkeypatch, tmp_path, why):
    status = _held(setting, monkeypatch, tmp_path, why)
    said = _ten_days(monkeypatch)
    assert not said and core.store().rows("Specials")[0]["status"] == status, said[:3]


def test_6_once_a_home_is_marked_the_held_film_goes_its_normal_way_and_no_card_comes_first(setting, monkeypatch, tmp_path):
    from whatifs import publish as PUB, release as REL, setfilm as SF, spinoff as SPO
    status = _held(setting, monkeypatch, tmp_path, "no mark"); went = []
    for days in range(1, 11):
        with time_machine.travel(NOW + dt.timedelta(days=days), tick=False): REL.way_up_tell()
    setting("YT_CHANNEL_MARK", hashlib.sha256(b"ours").hexdigest()[:16]); later = NOW + dt.timedelta(days=10, hours=1)
    with time_machine.travel(later, tick=False): REL.way_up_tell()      # the clock passes before the film's job does
    assert core.store().rows("Specials")[-1]["status"] == status and not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "post_film"]
    monkeypatch.setattr(REL, "master", lambda row: ("film.mp4", "sha")); monkeypatch.setattr(CF, "_words", lambda *a: ("words", ["tag"])); monkeypatch.setattr(CF, "_went", lambda row, got, *a, **k: got)
    def back(p, wd, what):
        with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8") as f: json.dump({}, f)
        return {what: 1}
    monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: went.append(k.get("publish_at")) or {"status": "POSTED", "yt_id": "vid9"}); monkeypatch.setattr(PUB, "drive_download", lambda f, path: (Image.new("RGB", (8, 8)).save(path), path)[1])
    with time_machine.travel(later, tick=False):
        assert CF._due(later) == "send"; CF.send(CF.unsent(later), False, later)
    assert len(went) == 1 and went[0]


# ---- the voice is paid: never given up for waiting
def _begun(monkeypatch, setting, tmp_path, why):
    from whatifs import governor as G, setplan as SPL
    setting("PAINTED_ON", "TRUE"); setting("PAINT_FLOW_ON", "TRUE"); setting("PAINT_ALIVE_ON", "TRUE"); setting("COMIC_ON", "TRUE")
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "w")); monkeypatch.setattr(CF, "rest_inr", lambda *a: 0.0); monkeypatch.setattr(G, "film_holds", lambda *a: True); monkeypatch.setattr(G, "film_over", lambda: None)
    monkeypatch.setattr(CF.SF, "_rows", lambda p: {"script": {}, "voice0": {}, "voice": {}})
    SPL._row(CF.PAPER, "SC1", NOW, json=json.dumps({"id": "SC1", "title": "Title One", "idea": "idea1", "step": "pictures", "jobs": 1, "begun": core.iso(NOW), "plan": {}}))
    state = {"why": why}
    def make(p, wd, now):
        if state["why"]: raise CF.Waits(state["why"])
        return {"id": "SC1", "sec": 500}
    monkeypatch.setattr(CF, "make", make); return state


@pytest.mark.parametrize("why", ["money: paused: the month is at 92% of the cap (guard 90%)", "the writer is away"])
def test_5_a_flowing_film_whose_voice_is_paid_is_held_with_one_card_and_finished_first(setting, monkeypatch, tmp_path, why):
    state = _begun(monkeypatch, setting, tmp_path, why); sent = []
    for day in range(11 if why.startswith("money") else 6):
        CF._film(NOW + dt.timedelta(days=day), False)
        assert CF.current() and CF.current()["id"] == "SC1", day
    if not why.startswith("money"):      # K53: held WAIT_D days and not for the month's money: laid aside with what is paid, so that the next film begins
        CF._film(NOW + dt.timedelta(days=6), False)
        assert CF.current() is None and any(d.get("kept") == "SC1" for d in (CF._js(r) for r in CF.ST.rows(CF.IDEA)))
        assert sum(r.get("episode_id") == "SC1" and "set aside" in r["text"] for r in core.store().rows("Owner_Actions")) == 1
        return
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("episode_id") == "SC1"]
    assert len(cards) == 1 and "held" in cards[0]["text"] and "Title One" in cards[0]["text"], cards
    state["why"] = ""; monkeypatch.setattr(CF, "send", lambda row, private, now=None: sent.append(row["id"]) or {"status": "x"}); monkeypatch.setattr(CF, "begin", lambda now: pytest.fail("another film was begun first"))
    assert CF._film(NOW + dt.timedelta(days=12), False)["ok"] and sent == ["SC1"]


def test_5_partial_answers_are_something_new(setting, monkeypatch, tmp_path):
    monkeypatch.setattr(CF.SF, "_rows", lambda p: {"voice": {}}); monkeypatch.setattr(CF, "WORK", str(tmp_path)); p = {"id": "SC1", "step": "pictures", "flow_parts": 1}
    assert not CF._dry(p, NOW) and not CF._dry(dict(p), NOW)
    CF._dry(p, NOW); p["flow_parts"] = 2
    assert not CF._dry(p, NOW + dt.timedelta(days=4)) and CF._dry(p, NOW + dt.timedelta(days=8))


# ---- two days, also when the wait comes from the sheets
def test_2_he_is_told_after_two_days_when_the_sheets_are_what_wait(tmp_path, monkeypatch, setting):
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: answer(prompt)); monkeypatch.setattr(PB, "sheet_ready", lambda *a, **k: {"ready": False, "fault": "torn"})
    cards = lambda: [r for r in core.store().rows("Owner_Actions") if "flow" in str(r.get("dedupe_key"))]
    for hours, want in ((0, 0), (25, 0), (73, 1), (97, 1)):
        with time_machine.travel(NOW + dt.timedelta(hours=hours), tick=False):
            with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)
        assert len(cards()) == want, hours


# ---- K83 (1 Jan 2027, his item 1931: no petty second tries): an open name is settled by code; a paid first answer is never lost, and a re-telling pays no second ask for names
def test_2_a_job_killed_after_the_paid_answer_does_not_pay_it_again(tmp_path, monkeypatch, setting):
    class Killed(BaseException): pass
    asked = []
    def ask(role, prompt, step="", **k):
        asked.append(step); d = answer(prompt)
        for x in d["scenes"]: x["who"] = ["Nora", "Tim", "Otto"]
        return d
    def killed(*a, **k): raise Killed()
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask); real = FP.scene_sheets; monkeypatch.setattr(FP, "scene_sheets", killed)
    with pytest.raises(Killed): PF.prepare(p, script, v, wd)
    monkeypatch.setattr(FP, "scene_sheets", real); PF.prepare(p, script, v, wd); assert len(asked) == 1 and FP.of(script)


def test_2_a_scene_told_again_is_asked_once_whatever_it_calls_the_people(tmp_path, monkeypatch, setting):
    asked = []
    def ask(role, prompt, step="", **k):
        d = answer(prompt)
        if "A viewer has seen" in prompt:
            asked.append(step)
            for x in d["scenes"]: x["who"] = ["Otto"]; x["goes"][0]["does"] = "The tall woman leaps over the rail with a rope in her hand."
        return d
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask); PF.prepare(p, script, v, wd)
    assert PF.replan(p, script, [script["painted"]["shots"][1]["lines"][0] - 1], ["nobody does anything here"], v, wd, ask) and len(asked) == 1


# ---- a film half asked before its cut was kept
def test_2_answers_paid_under_the_older_keys_are_not_paid_again(tmp_path, monkeypatch, setting):
    asked = []
    def ask(role, prompt, step="", **k): asked.append(told(prompt)[0]["n"]); return answer(prompt)
    p, script, v, wd, _b = _long_film(tmp_path, monkeypatch, setting, ask); monkeypatch.setattr(FP, "long_most", lambda p_: 2)
    paper = PF.paper_shots(script, v); clock = PF._clock_of(v); cut3 = FP.cut(paper, PF.line_times(script, v), clock, 3); assert cut3 != FP.cut(paper, PF.line_times(script, v), clock, 2)
    part = cut3[:FP.PART]; rows = [{"n": s["n"], "secs": s["secs"], "words": " ".join(w for w, _a in FP.said(s, paper, clock)), **({"long": True} if s.get("long") else {}), **FP._facts(s, paper)} for s in part]
    people, got = FP.read(answer("x\nSCENES\n" + "\n".join(json.dumps(r) for r in rows)), part, paper, clock)
    script["painted"] = {"sheets": [], "fields": {}, "shots": [], "plans": [], "asked": {f"flow|flow{part[0]['n']}-{part[-1]['n']}|{hashlib.md5(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:10]}": {"shots": [people, got, None]}}}
    PF.prepare(p, script, v, wd)
    assert asked == [FP.PART + 1] and len(FP.of(script)["scenes"]) == len(cut3)
