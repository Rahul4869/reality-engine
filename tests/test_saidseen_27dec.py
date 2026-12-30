"""27 Dec 2026: SAID IS SEEN - what the voice names as an event, the picture must show in that second. Made-up lines and rows only."""
import json, re
import pytest
from whatifs import comicwrite as CW, core, saidseen as SSD, stagerows as SR, stagewrite as ST


@pytest.fixture(autouse=True)
def _on(setting):
    setting("SAIDSEEN_ON", "TRUE"); setting("COMIC_DRAWER", "stage")


def L(say, who="", place="kitchen", seen="", **kw):
    d = {"say": say, "who": who, "place": place, "seen": seen}; d.update(kw); return d


def R(line=0, word=0, person="hero", action="talk", holds=None, things=(), place="kitchen", set_="kitchen", on=None,
      insert=None, kind="scene", crowd=None, animals=None, beats=()):
    r = {"line": line, "word": word, "kind": kind, "place": place, "set": set_, "light": "day",
         "camera": {"view": "front", "on": on or person, "size": "waist", "move": "still"},
         "who": [{"person": person, "spot": "left", "to_spot": None, "action": action, "target": None, "faces": "you", "face": "calm", "holds": holds}],
         "things": [{"what": t, "at": "counter", "state": "", "text": ""} if isinstance(t, str) else t for t in things],
         "insert": insert, "beats": list(beats), "wants": "wants to see what comes next", "sound": ""}
    if insert: r["who"] = []
    if crowd is not None: r["crowd"] = crowd
    if animals is not None: r["animals"] = animals
    return r


def has(faults, word):
    return any(word in f["mention"].lower() or word in f["canonical"].lower() for f in faults)


def clock50(n=30):
    return {"words": [{"w": f"w{i}", "t0": i * 0.5, "t1": i * 0.5 + 0.5} for i in range(n)],
            "lines": [{"first": 0, "last": n - 1, "who": ""}]}


# ------------------------------------------------------------------ the three lost jokes
def test_boat_and_star_over_a_man_at_a_table_are_not_seen():
    lines = [L("Then you buy a boat. Then a star.", joke=1, seen="a man at a table")]
    f = SSD.said_seen(lines, [R(things=["table"])])
    assert has(f, "boat") and has(f, "star"), f
    for x in f:
        assert x["line"] == 0 and x["said"] == lines[0]["say"] and "hero" in x["shown"] and x["owned"] is False


def test_the_boss_in_your_apron_without_an_apron():
    lines = [L("The boss in your apron is here.", who="Grubb")]
    f = SSD.said_seen(lines, [R(person="Grubb")])
    assert len(f) == 1 and f[0]["kind"] == "wear" and has(f, "apron") and f[0]["owned"] is False, f


def test_i_slipped_while_the_customer_sits_untouched():
    lines = [L("I slipped and the customer kept all his hair.", who="Grubb", place="shop")]
    f = SSD.said_seen(lines, [R(person="Grubb", set_="shop", place="shop")])
    assert has(f, "fall") or has(f, "slip"), f
    assert not has(f, "hair") and not has(f, "customer"), f


def test_slipped_is_seen_when_the_figure_falls():
    lines = [L("I slipped on the wet floor.", who="hero")]
    assert SSD.said_seen(lines, [R(action="fall")]) == []


# ------------------------------------------------------------------ what does not count
def test_a_thing_only_compared_with_like_is_no_fault():
    lines = [L("He ran like a boat at dawn.")]
    assert SSD.said_seen(lines, [R(action="run")]) == []


def test_a_denied_thing_is_no_fault():
    lines = [L("There is no queue this morning.", place="airport"), L("Not a boat, just the bus.", place="street")]
    rows = [R(place="airport", set_="airport", crowd=[]), R(line=1, place="street", set_="street", things=["bus"])]
    assert SSD.said_seen(lines, rows) == []


def test_he_is_called_biscuit_with_the_dog_in_the_picture_is_none():
    lines = [L("He is called Biscuit and he sat down.")]
    assert SSD.said_seen(lines, [R(action="idle", animals=[{"animal": "dog", "action": "sit"}])]) == []


def test_feelings_and_thoughts_are_no_mentions():
    lines = [L("He felt happy and thought about the rule.")]
    assert SSD.said_seen(lines, [R()]) == []


# ------------------------------------------------------------------ numbers, holds, words on a thing
def test_a_number_plate_counts_for_a_number():
    lines = [L("The code is 42 today.", place="office")]
    plate = R(kind="insert", place="office", set_="office", on="all", insert={"what": "number", "text": "42", "with": "plate"})
    assert SSD.said_seen(lines, [plate]) == []
    wrong = R(kind="insert", place="office", set_="office", on="all", insert={"what": "number", "text": "7", "with": "plate"})
    f = SSD.said_seen(lines, [wrong]); assert len(f) == 1 and f[0]["kind"] == "number" and "42" in f[0]["canonical"], f


def test_a_line_of_a_figure_that_names_what_it_holds():
    lines = [L("The hero holds the spoon.", who="hero")]
    assert SSD.said_seen(lines, [R(holds="spoon")]) == []
    f = SSD.said_seen(lines, [R(holds="cup")]); assert has(f, "spoon"), f


def test_words_on_a_thing_count():
    lines = [L("The spoon is named on the label.")]
    row = R(things=[{"what": "note", "at": "counter", "state": "", "text": "SPOON"}])
    assert SSD.said_seen(lines, [row]) == []


def test_the_next_row_half_a_second_after_the_word_is_in_time_and_one_and_a_half_is_not():
    say = " ".join(["x"] * 20 + ["spoon"] + ["y"] * 9)
    lines = [L(say)]
    assert SSD.said_seen(lines, [R(word=21, holds="spoon")], clock=clock50()) == []          # starts at 10.5 s, the word at 10.0 s
    f = SSD.said_seen(lines, [R(word=23, holds="spoon")], clock=clock50())                    # starts at 11.5 s
    assert has(f, "spoon"), f


# ------------------------------------------------------------------ places, sets, crowd, animals
def test_a_place_named_is_the_rows_place():
    lines = [L("We are in the kitchen now.")]
    assert SSD.said_seen(lines, [R()]) == []
    f = SSD.said_seen(lines, [R(place="office", set_="office")]); assert has(f, "kitchen") and f[0]["kind"] == "place", f


def test_a_set_thing_is_seen_without_a_row_thing():
    lines = [L("She opens the fridge.")]
    assert SSD.said_seen(lines, [R()]) == []


def test_a_crowd_deed_must_be_the_crowds_deed():
    lines = [L("The crowd queues at the desk.", place="airport")]
    assert SSD.said_seen(lines, [R(place="airport", set_="airport", crowd=[{"n": 3, "deed": "queue"}])]) == []
    f = SSD.said_seen(lines, [R(place="airport", set_="airport", crowd=[])]); assert has(f, "queue"), f


def test_an_animal_named_must_be_in_the_picture():
    lines = [L("The dog barks at the gate.", place="park")]
    assert SSD.said_seen(lines, [R(place="park", set_="park", animals=[{"animal": "dog", "action": "bark"}])]) == []
    f = SSD.said_seen(lines, [R(place="park", set_="park")]); assert has(f, "dog"), f


# ------------------------------------------------------------------ people: wears and lost
def test_what_a_person_wears_from_the_cast_is_seen():
    lines = [L("The hero in his glasses reads.")]
    assert SSD.said_seen(lines, [R()]) == []


def test_lost_but_held_is_a_fault_and_lost_is_not():
    lines = [L("Nina has lost her glasses.", who="Nina")]
    f = SSD.said_seen(lines, [R(person="Nina", holds="glasses")]); assert f and f[0]["kind"] == "lost", f
    assert SSD.said_seen(lines, [R(person="Nina")]) == []


# ------------------------------------------------------------------ seen field, report, makes
def test_what_the_seen_field_promises_is_checked():
    lines = [L("He waits.", seen="the spoon is on the table")]
    f = SSD.said_seen(lines, [R(things=["table"])])
    assert has(f, "spoon"), f


def test_the_report_names_how_many_named_things_were_seen():
    lines = [L("The hero holds the spoon by the fridge."), L("Then you buy a boat.", joke=1)]
    rows = [R(holds="spoon"), R(line=1)]
    seen, total = SSD.counts(lines, rows)
    assert (seen, total) == (3, 4), SSD.report_text(lines, rows)      # hold + spoon + fridge seen, boat not
    assert SSD.report_text(lines, rows) == "3 of 4 named things were seen"


def test_a_make_line_is_no_fault_and_is_collected():
    lines = [L("Then you buy a boat.", joke=1, make="a boat on the lake at dawn, the hero at the tiller")]
    assert SSD.said_seen(lines, [R()]) == []
    got = SSD.makes(lines)
    assert len(got) == 1 and got[0]["line"] == 0 and "boat" in got[0]["what"] and got[0]["place"] == "kitchen"
    assert got[0]["people"] == ["hero"] and got[0]["weight"] > 1


def test_makes_are_heaviest_first_and_at_most_five():
    lines = [L("A plain wish for a boat.", joke=0, make="a boat one"),
             L("A wish for a star.", make="a star two"),
             L("Buy a rocket.", joke=2, make="a rocket three"),
             L("The wish comes true.", make="a castle four"),
             L("A big wish.", moment={"word": "wish"}, make="a whale five"),
             L("What if a boat?", opening="impossible", make="a boat six")]
    lines[1].update(say="I wish for a star.")
    got = SSD.makes(lines)
    assert len(got) == 5 and got[0]["line"] == 5 and got[-1]["line"] not in (0,), got
    assert [g["weight"] for g in got] == sorted((g["weight"] for g in got), reverse=True)
    assert all(set(g) == {"line", "what", "place", "people", "weight"} for g in got)


# ------------------------------------------------------------------ the list of what we can show
def _human(n):
    n = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", n)
    return " ".join(re.sub(r"[-_]+", " ", n).lower().split())


def test_the_list_is_short_and_holds_everything_the_stage_has():
    text = SSD.showable_text()
    assert len(text) < 2700, len(text)      # 2600 until the mayor's room and film one added their things to the stage
    assert all(_human(n) in text for n in SR.STAGE_THINGS)
    assert all(n in text for n in SR.catalogue())
    assert all(n in text for n in SR.CAST_TEXT) and "boss" in text
    assert all(a in text for a in SR.ACTIONS[7:20])
    assert all(d in text for d in SR.CROWD_DEEDS)
    assert all(a in text for a in SR.ANIMAL_DEEDS)
    assert all(i in text for i in SR.WORDS["insert"]) and all(w in text for w in SR.WORDS["with"] if w)


def test_every_thing_of_things_js_is_in_the_list():
    js = open("whatifs/stage/things.js", encoding="utf-8").read()
    names = set(re.findall(r"^export function (\w+)", js, re.M)) - {"cakeOnPlate"}
    blocks = re.findall(r"export const ALL = \{([^}]*)\}", js) + re.findall(r"Object\.assign\(ALL, \{([^}]*)\}\)", js)
    for b in blocks:
        for part in b.split(","):
            k = part.split(":")[0].strip()
            if re.fullmatch(r"[A-Za-z_]\w*", k): names.add(k)
    assert names == set(SR.STAGE_THINGS), (sorted(names - set(SR.STAGE_THINGS)), sorted(set(SR.STAGE_THINGS) - names))
    assert all(_human(n) in SSD.showable_text() for n in names)


def test_a_new_thing_is_in_the_list_by_code(monkeypatch):
    monkeypatch.setattr(SR, "STAGE_THINGS", SR.STAGE_THINGS + ("moonrock",))
    assert "moonrock" in SSD.showable_text()


def test_the_words_step_gets_the_list_and_the_law_on_the_stage_only(setting):
    s = CW._system("STEP"); assert "WHAT WE CAN SHOW" in s and "spoon" in s and "SAID IS SEEN" in s
    setting("COMIC_DRAWER", "cutout")
    assert "WHAT WE CAN SHOW" not in CW._system("STEP")


def test_the_law_carries_said_is_seen_and_grows_by_no_more_than_the_list_and_300():
    law = CW.law()
    sentence = ("SAID IS SEEN: a thing or deed named as a wish, a gag, a proof or a loss is in that line's \"seen\", "
                "made of what we can show. At most five moments of a film may need something we do not own: "
                "such a line carries \"make\": \"one sentence: what one sees, in which place, who does what\".")
    assert sentence in law
    assert len(law) <= 11863, len(law)      # 11808 before 29 Dec 2026, when L15 was ordered its one exception (a line may say who the hero is before the first deed, +55 letters; L16 stands off here, CLICK_KEPT_ON FALSE); 10085 before this sentence (27 Dec 2026); since then the dare's L11 and L12 to L15 were ordered into the law (28 Dec): it grows by an order alone
    assert len([x for x in law.splitlines() if x.startswith("- ")]) == 7


def test_read_line_keeps_a_make_and_adds_none_where_there_is_none():
    line = CW.read_line({"say": "Then a boat.", "place": "kitchen", "make": "a boat at dawn, hero smiling"})
    assert line["make"] == "a boat at dawn, hero smiling"
    assert "make" not in CW.read_line({"say": "Then a spoon.", "place": "kitchen"})


# ------------------------------------------------------------------ the mend and going back once
def _valid_row(line=0):
    return {"line": line, "word": 0, "kind": "scene", "place": "kitchen",
            "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
            "who": [{"person": "hero", "spot": "left", "action": "talk", "faces": "you", "face": "calm"}],
            "beats": [{"at": 0.5, "who": 0, "face": "surprised"}], "wants": "he wants his spoon"}


class MendAsk:
    def __init__(self, fix=True):
        self.log, self.fix = [], fix

    def __call__(self, role, prompt, **kw):
        step = kw["step"]; self.log.append((step, prompt, kw.get("system", "")))
        if step == "shots":
            lines = json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\n")[0])
            return {"rows": [_valid_row(x["i"]) for x in lines]}
        if step == "reshoot":
            asked = json.loads(prompt.split("REFUSED ROWS\n", 1)[1].split("\n\n")[0]); out = []
            for x in asked:
                r = dict(x["row"]); r["i"] = x["i"]
                if self.fix and any("spoon" in t for t in x["faults"]): r["who"] = [dict(r["who"][0], action="hold", holds="spoon")]
                out.append(r)
            return {"rows": out}
        raise AssertionError(step)

    def steps(self): return [s for s, _p, _s in self.log]


def _mend_lines():
    return [L("The hero holds the spoon.", who="hero"), L("The hero holds the cup.", who="hero"), L("He waits by the fridge.", who="hero")]


def test_the_shots_mend_gets_the_fault_with_its_row_and_thing(tmp_path):
    ask = MendAsk(); purse = CW.Purse("SS1", spent=lambda ep: 0.0); book = CW.Book("SS1", str(tmp_path / "ss1"))
    notes = []
    rows = ST.shots_step(_mend_lines(), {"people": [{"name": "hero"}]},
                         [{"place": "kitchen", "set": "kitchen"}], purse, ask, book, notes)
    assert ask.steps() == ["shots", "shots", "shots", "reshoot"]
    prompt = [p for s, p, _sy in ask.log if s == "reshoot"][0]
    assert "row 0" in prompt and "spoon" in prompt and "put" in prompt
    assert any(p.get("holds") == "spoon" for r in rows for p in r["who"])
    assert notes and "named things were seen" in notes[-1]


def test_a_second_look_after_the_mend_counts_what_is_left(tmp_path):
    ask = MendAsk(fix=False); purse = CW.Purse("SS2", spent=lambda ep: 0.0); book = CW.Book("SS2", str(tmp_path / "ss2"))
    notes = []
    ST.shots_step(_mend_lines(), {"people": [{"name": "hero"}]},
                  [{"place": "kitchen", "set": "kitchen"}], purse, ask, book, notes)
    assert notes and "named things were seen" in notes[-1] and not notes[-1].startswith("3 of"), notes


class LawsAsk:
    def __init__(self, fail=False):
        self.log, self.fail = [], fail

    def __call__(self, role, prompt, **kw):
        self.log.append((kw["step"], prompt, kw.get("system", "")))
        if self.fail: raise RuntimeError("boom")
        return {"lines": [{"i": 0, "to": [{"say": "Then you buy a spoon. Then a cup.", "who": "", "place": "kitchen",
                                            "seen": "hero holds a spoon and a cup"}]}]}


def test_an_unowned_thing_without_a_make_goes_back_to_the_words_once(tmp_path):
    lines = [L("Then you buy a boat. Then a star.", joke=1, seen="a man at a table")]
    chapters = [{"name": "x", "line": 0}]
    ask = LawsAsk(); purse = CW.Purse("SS3", spent=lambda ep: 0.0); book = CW.Book("SS3", str(tmp_path / "ss3"))
    out, ch = ST.words_back(lines, chapters, purse, ask, book)
    assert [s for s, _p, _sy in ask.log] == ["laws"]
    assert "say it with something we can show, or drop it" in ask.log[0][1]
    assert "spoon" in out[0]["say"] and ch == [{"name": "x", "line": 0}]
    ask2 = LawsAsk(); out2, _ch = ST.words_back(out, ch, purse, ask2, book)
    assert ask2.log == [] and out2 == out


def test_the_words_back_never_stops_a_film(tmp_path):
    lines = [L("Then you buy a boat.", joke=1, seen="a man at a table")]
    ask = LawsAsk(fail=True); purse = CW.Purse("SS4", spent=lambda ep: 0.0); book = CW.Book("SS4", str(tmp_path / "ss4"))
    out, _ch = ST.words_back(lines, [{"name": "x", "line": 0}], purse, ask, book)
    assert out == lines


def test_the_switch_off_is_as_before():
    faults = SSD.said_seen([L("The hero holds the spoon.", who="hero")], [R()])
    assert faults  # the pure check itself counts even with the switch off; the mend/report ask on()
    from whatifs import core as C
    C.set_setting("SAIDSEEN_ON", "FALSE")
    assert SSD.on() is False


class OneForOne:
    def __init__(self, to): self.to = to

    def __call__(self, role, prompt, **kw): return {"lines": [{"i": 2, "to": [dict({"who": "", "place": "kitchen"}, **x) for x in self.to]}]}


@pytest.mark.parametrize("to", [[], [{"say": "Then a spoon.", "seen": "a spoon"}, {"say": "Then a cup.", "seen": "a cup"}], [{"say": "Then you buy a spoon.", "seen": "hero holds a spoon"}]],
                         ids=["dropped", "split", "moment word lost"])
def test_the_mend_gives_one_line_for_one_line_so_every_moment_stays_on_its_line(tmp_path, to):
    lines = [L(f"Line number {i}.") for i in range(8)]; lines[2] = L("Then you buy a boat.", joke=1, seen="a man at a table")
    moments = [{"line": 2, "word": "boat"}, {"line": 5, "word": "number"}]; chapters = [{"name": "x", "line": 5}]
    purse = CW.Purse("SS5", spent=lambda ep: 0.0); book = CW.Book("SS5", str(tmp_path / "ss5"))
    out, ch = CW.saidseen_step(lines, chapters, ["line 2: 'boat'"], purse, OneForOne(to), book, moments)
    assert out == lines and ch == chapters


def test_the_mend_takes_only_the_words_and_what_is_seen(tmp_path):
    lines = [L(f"Line number {i}.") for i in range(4)]; lines[2] = L("Then you buy a boat.", joke=1, seen="a man at a table", plant="boat")
    purse = CW.Purse("SS6", spent=lambda ep: 0.0); book = CW.Book("SS6", str(tmp_path / "ss6"))
    ask = OneForOne([{"say": "Then you buy a spoon.", "seen": "hero holds a spoon", "joke": 3}])
    out, _ch = CW.saidseen_step(lines, [], ["line 2: 'boat'"], purse, ask, book, [{"line": 2, "word": "buy"}])
    assert len(out) == 4 and out[2]["say"] == "Then you buy a spoon." and out[2]["seen"] == "hero holds a spoon" and out[2]["joke"] == 1 and out[2]["plant"] == "boat"


def test_in_a_danger_one_dry_line_of_somebody_else_may_be_a_joke():
    def D(who, joke=1, danger=True): return {"who": who, "joke": joke, "danger": danger}
    assert CW.danger_jokes([D("hero")]) == [0] and CW.danger_jokes([D("")]) == [0]
    assert CW.danger_jokes([D("boss")]) == []
    assert CW.danger_jokes([D("boss"), D("mother")]) == [1]
    assert CW.danger_jokes([D("boss"), D("", 0, False), D("mother")]) == []
