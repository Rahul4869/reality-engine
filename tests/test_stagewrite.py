"""JOB 84 (26 Dec 2026): the writer's rooms and shot rows for a film of our own stage. Made-up people and places only (a kitchen, a street, an office; hero, nina, boss)."""
import copy, hashlib, json
import pytest
from whatifs import direction as DIR
from whatifs import comicwrite as CW
from whatifs import core
from tests import test_comicwrite as T

QUIET = dict(spent=lambda ep: 0.0)
h = lambda v: hashlib.md5(json.dumps(v, sort_keys=True).encode()).hexdigest()


def _keep_calls(base, calls):
    class K(base):
        def __call__(self, role, prompt, **kw):
            if kw["step"] in ("shots", "reshoot"): assert kw["system"].startswith(DIR.text() + "\n\n"); calls.append([role, kw["step"], prompt, kw["system"].removeprefix(DIR.text() + "\n\n")])      # V1 (29 Dec 2026): the direction stands at the head; all after it is as it was
            return super().__call__(role, prompt, **kw)
    return K()


# ------------------------------------------------------------------ A: the cell; with "cutout" nothing changes
def test_a_the_cell_is_stage_as_shipped():
    assert core.DEFAULTS["COMIC_DRAWER"][0] == "stage" and '"stage"' in core.DEFAULTS["COMIC_DRAWER"][1]


@pytest.mark.parametrize("base, calls_were, rows_were, keys", [(T.Writer, "2e934fa3471d1972038f1670c4d76435", "b187c327cf775a6fda97c26b83152191", 3), (T.Shooter, "328f606461627b1693dbb5eea1838f21", "97aecfb4caeb9da5a21472d781252435", 4)])
def test_a_with_cutout_the_orders_and_the_rows_are_byte_for_byte_as_before(tmp_path, base, calls_were, rows_were, keys, setting):
    setting("COMIC_DRAWER", "cutout")
    # RULES 10 and 11 (29 Dec 2026): the two order values are anew for the five laws and the count line alone (with those lines taken out the old d05fe224.. and 9520e447.. come out; the rows did not move)
    # 26 Dec 2026: taken anew when the made-up lines got the marks of the film laws; with the old lines and no law the four old values still came out byte for byte (27 Dec: anew for the new last line of the made-up film; the code before it gives the same four values for that line)
    calls = []; got = CW.run(T.IDEA, "G1", ask=_keep_calls(base, calls), work=str(tmp_path), **QUIET)
    assert h(calls) + " " + h(got["rows"]) == calls_were + " " + rows_were
    assert len(calls) == keys and sorted(got) == ["chapters", "guessed", "left", "lines", "paper", "rows", "rupees", "soft"]


# ------------------------------------------------------------------ the made-up paper: 40 lines in 3 places
from whatifs import stagerows as SR
from whatifs import stagewrite as ST

PLACES = ("kitchen", "street", "office")


def paper(n=40):
    """Made-up lines: a third of them in each of three places; the fridge, the window and the desk are named; one line shows a number; one strikes."""
    lines = []
    for i in range(n):
        lines.append(CW.read_line({"say": f"the hero counts his spoons again and line {('one two three four five six seven eight nine ten').split()[i % 10]} goes by", "who": {1: "hero", 3: "Nina", 6: "boss"}.get(i % 8, ""),
                                   "place": PLACES[min(2, i * 3 // n)], "face": "calm", "strike": i % 17 == 5,
                                   "seen": {2: "he stands by the fridge", 16: "she waits at the window", 30: "the boss sits behind a desk"}.get(i, ""), "shown": "ONE RULE" if i % 9 == 4 else ""}))
    return lines


SPINE = {"people": [{"name": "hero"}, {"name": "Nina"}, {"name": "boss"}], "carrier": "note"}


def rooms_answer(*_):
    return {"rooms": [{"place": p, "set": p} for p in ("kitchen", "street", "office")]}


class Planted:
    """The writer's faked answers for the stage: rooms, rows, the refused rows again. `say` overrides a step (a callable of the prompt, or a list used in turn)."""
    def __init__(self, **say): self.log, self.say = [], say
    def __call__(self, role, prompt, **kw):
        step = kw["step"]; self.log.append((role, step, prompt, kw["system"], kw["max_tokens"]))
        if step in self.say:
            v = self.say[step]; v = v.pop(0) if isinstance(v, list) else v
            if v is not None: return v(prompt) if callable(v) else v
        return getattr(self, step)(prompt)
    rooms = staticmethod(rooms_answer)
    def shots(self, prompt):
        lines = json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\n")[0])
        return {"rows": [a_row(l["i"], w, l) for l in lines for w in (0, min(7, l.get("words", 8) - 1))]}
    def reshoot(self, prompt):
        asked = json.loads(prompt.split("REFUSED ROWS\n", 1)[1].split("\n\n")[0])
        return {"rows": [dict(x["row"], i=x["i"]) for x in asked if isinstance(x["row"], dict)]}
    def steps(self): return [s for _r, s, *_ in self.log]


def a_row(line, word=0, l=None, **kw):
    """A good row: the speaker (else the hero) talks at the left spot, seen near."""
    who = (l or {}).get("who") or "hero"; spot = {"hero": "left", "Nina": "right", "boss": "front"}.get(who, "left")
    place = (l or {}).get("place") or "kitchen"
    if place != "kitchen" and SR.spots_of(place): spot = SR.spots_of(place)[{"hero": 0, "Nina": 1, "boss": 2}.get(who, 0)]
    r = {"line": line, "word": word, "kind": "scene", "place": place, "camera": {"view": "front" if word else "left", "on": who, "size": "waist" if word else "face"},
         "who": [{"person": who, "spot": spot, "action": "talk", "faces": "you", "face": "calm"}], "beats": [{"at": 0.5, "who": 0, "face": "surprised"}], "wants": "he wants to keep his spoons"}
    r.update(kw); return r


def box(tmp_path, ep="S1", spent=lambda ep: 0.0):
    return CW.Purse(ep, spent=spent), CW.Book(ep, str(tmp_path / ep))


# ------------------------------------------------------------------ B: the rooms
def test_b_the_rooms_are_asked_once_and_each_place_picks_a_set_of_the_stage(tmp_path):
    w = Planted(); purse, book = box(tmp_path); got = ST.rooms_step(paper(), purse, w, book)
    assert w.steps() == ["rooms"] and got == [{"place": p, "set": p} for p in PLACES]
    system, prompt = w.log[0][3], w.log[0][2]
    for n, e in SR.catalogue().items():
        one = [x for x in system.splitlines() if x.startswith(f"{n} (")]; assert len(one) == 1 and all(s in one[0] for s in e["spots"]) and all(t in one[0] for t in e["things"] + e["put"] + e["walls"]), n
    assert '"wall"' not in system and '"spots"' not in system and "why" not in system and all(p in prompt for p in PLACES) and "by the fridge" in prompt
    assert 0 < purse.usual < 6 and ST.rooms_step(paper(), purse, w, book) == got and len(w.log) == 1


@pytest.mark.parametrize("spoil, why", [(lambda d: d["rooms"].pop(), "office"), (lambda d: d["rooms"].append(dict(d["rooms"][0])), "twice"), (lambda d: d["rooms"][0].update(set="moon"), "moon"),
                                        (lambda d: d["rooms"][0].pop("set"), "set"), (lambda d: d["rooms"][0].update(place="cave"), "cave"), (lambda d: d["rooms"][1].update(same_as="moon"), "moon")])
def test_b_a_slip_in_the_rooms_is_mended_by_code_and_never_asked_again(tmp_path, spoil, why):      # K83
    bad = rooms_answer(); spoil(bad)
    got = ST.read_rooms(bad, list(PLACES)); assert [r["place"] for r in got] == list(PLACES) and all(r["set"] in SR.catalogue() for r in got), why
    w = Planted(rooms=[bad, None]); purse, book = box(tmp_path); assert [r["place"] for r in ST.rooms_step(paper(), purse, w, book)] == list(PLACES) and w.steps() == ["rooms"]


def test_b_one_place_twice_named_is_one_room_and_a_set_used_again_or_far_off_is_noted_never_stopped():
    d = rooms_answer(); d["rooms"][1] = {"place": "street", "same_as": "kitchen"}; got = ST.read_rooms(d, list(PLACES))
    assert [r["place"] for r in got] == ["kitchen", "office"] and got[0]["also"] == ["street"] and ST.set_of(got, "street") == "kitchen" and ST.room_notes(got) == []
    d = rooms_answer(); d["rooms"][1].update(set="kitchen", wall="#ff0000", spots={"back": "a dragon"}); d["rooms"][2].update(set="hall", far=True); got = ST.read_rooms(d, list(PLACES))
    assert got[1] == {"place": "street", "set": "kitchen", "again": True} and got[2] == {"place": "office", "set": "hall", "far": True}
    notes = ST.room_notes(got); assert any("'street'" in n and "'kitchen'" in n for n in notes) and "the words want 'office', the stage has 'hall'" in notes


def test_b_the_rooms_keep_the_money_stop(tmp_path):
    w = Planted(); purse, book = box(tmp_path, spent=lambda ep: CW.STOP_INR - CW.KEEP_INR)
    with pytest.raises(CW.Held, match="money"): ST.rooms_step(paper(), purse, w, book)
    assert w.log == []


# ------------------------------------------------------------------ C: the shots
def run(tmp_path, w, ep="S1", lines=None):
    purse, book = box(tmp_path, ep)
    return ST.run(SPINE, lines or paper(), [{"name": "spoons", "line": 0}], book, purse, w)


def hard(got):
    return ST.hard_faults(got["rows"], got["lines"], CW.cast(got["lines"], got["paper"]), got["rooms"])


def test_c_the_order_says_the_nine_points_and_the_picture_rules_and_the_stages_words():
    s = ST.shots_system(CW.cast(paper(), SPINE))
    for w in ("3 to 4.5 seconds", "2.9", "starts on a word of a line", '"all"', "one shot in four", "half of the shots are near", "same view and size", "once in two minutes", "No full cards", '"plate": {"what": "number|clock|dial", "text":',
              "first two seconds", "No silent walk", "One clear deed", "understood something", "under 1.5 seconds", '"seen"', '"shown"', "to_spot", "held or laid down",
              "stand together and look at each other", "hold both", "at least a third", "chin and hair"):
        assert w in s, w
    for words in SR.WORDS.values(): assert "|".join(words) in s or all(w in s for w in words)
    assert "|".join(SR.SPOTS) not in s and "a spot of the line's room" in s and "|".join(SR.ACTIONS) in s and "|".join(SR.FACES) in s and all(k in s for k in SR.KEYS)


def test_c_the_rows_are_written_in_three_parts_with_the_rooms_and_come_out_in_the_stages_form(tmp_path):
    w = Planted(); got = run(tmp_path, w)
    assert w.steps() == ["rooms", "shots", "shots", "shots"] and "THE ROOMS" in w.log[1][2] and "fridge" in w.log[1][2] and "printer" in w.log[3][2] and "printer" not in w.log[1][2] and {x[0] for x in w.log} == {"story_reader"}
    assert got["drawer"] == "stage" and [r["place"] for r in got["rooms"]] == list(PLACES) and all(tuple(r)[:len(SR.KEYS)] == SR.KEYS and set(tuple(r)[len(SR.KEYS):]) <= set(SR.OPTIONAL) for r in got["rows"]) and all(tuple(p) == SR.PERSON for r in got["rows"] for p in r["who"])
    assert (got["rows"][0]["line"], got["rows"][0]["word"]) == (0, 0) and hard(got) == [] and got["rupees"]["usual"] > 0
    assert {p["person"] for r in got["rows"] for p in r["who"]} == {"hero", "Nina", "boss"}, "the names are spelt as the lines spell them: the drawer matches them"


def test_c_a_refused_row_is_asked_once_more_and_then_stood_in_for_by_code(tmp_path):
    def spoil(prompt):
        rows = Planted().shots(prompt)["rows"]
        for r in rows[2::9]: r["who"][0]["action"] = "moonwalk"
        for r in rows[5::11]: r["camera"]["size"] = "huge"
        return {"rows": rows}
    def mend(prompt):
        asked = json.loads(prompt.split("REFUSED ROWS\n", 1)[1].split("\n\n")[0]); assert all(x["faults"] for x in asked) and any("moonwalk" in f for x in asked for f in x["faults"])
        return {"rows": [dict(x["row"], i=x["i"], camera=dict(x["row"]["camera"], size="waist")) for x in asked]}      # the sizes are mended, the deeds are not
    w = Planted(shots=spoil, reshoot=mend); got = run(tmp_path, w)
    assert w.steps() == ["rooms", "shots", "shots", "shots", "reshoot"] and hard(got) == [] and "moonwalk" not in json.dumps(got["rows"]) and "huge" not in json.dumps(got["rows"])


def test_c_an_answer_cut_in_the_middle_is_asked_again_and_comes_out_without_a_hard_fault(tmp_path):
    cut = json.dumps(rooms_answer())[:60]; rows = json.dumps(Planted().shots("THE LINES\n" + json.dumps([{"i": 0, "place": "kitchen"}])))[:90]
    w = Planted(rooms=[cut, None], shots=[rows, None, None, None]); got = run(tmp_path, w)
    assert w.steps() == ["rooms", "rooms", "shots", "shots", "shots", "shots"] and "COULD NOT BE USED" in w.log[3][2] and hard(got) == []


def cell(monkeypatch, value, **more):
    had = {k: v[0] for k, v in core.DEFAULTS.items()}
    monkeypatch.setattr(core, "settings", lambda refresh=False: dict(had, COMIC_DRAWER=value, **more))


def test_c_comicwrite_calls_the_stage_when_the_cell_says_so_and_a_film_keeps_its_drawer(tmp_path, monkeypatch):
    for k in ("MOVE_LAW_ON", "PROMISE_ON"): monkeypatch.setitem(core.DEFAULTS, k, ("FALSE", ""))      # steps of 27 Dec 2026 with tests of their own: this writer can neither move nor promise
    cell(monkeypatch, "stage", PAINTED_ON="FALSE")      # the old stage road
    class Both(T.Writer):
        def __init__(self):
            super().__init__()
            for l in self.lines: l.update(json.loads(json.dumps(l).replace('"Tom"', '"Nina"')))
        def __call__(self, role, prompt, **kw):
            if kw["step"] in ("spine", "mend"):
                d = T.spine(); [p.update(name=n) for p, n in zip(d["people"], ("hero", "Nina", "grubb"))]; self.log.append((role, kw["step"])); return d
            if kw["step"] == "rooms": self.log.append((role, "rooms")); return {"rooms": [{"place": f"place{i}", "set": "kitchen"} for i in range(11)]}
            if kw["step"] == "shots": self.log.append((role, "shots")); return Planted().shots(prompt)
            if kw["step"] == "reshoot": self.log.append((role, "reshoot")); return Planted().reshoot(prompt)      # 27 Dec 2026: said is seen (on here by the cell's defaults) joins the first mend
            return super().__call__(role, prompt, **kw)
    w = Both(); got = CW.run(T.IDEA, "K1", ask=w, work=str(tmp_path), **QUIET)
    assert T.steps(w)[-5:] == ["rooms", "shots", "shots", "shots", "reshoot"] and got["drawer"] == "stage" and got["rooms"] and sorted(got) == ["chapters", "drawer", "guessed", "left", "lines", "paper", "rooms", "rows", "rupees", "soft"]      # "guessed": the ending guesses, empty with the cell off
    cell(monkeypatch, "cutout", PAINTED_ON="FALSE")
    w2 = Both(); again = CW.run(T.IDEA, "K1", ask=w2, work=str(tmp_path), **QUIET); assert w2.log == [] and again["drawer"] == "stage" and again["rows"] == got["rows"], "written for the stage, it stays"
    old = CW.run(T.IDEA, "K2", ask=T.Writer(), work=str(tmp_path / "old"), **QUIET); cell(monkeypatch, "stage", PAINTED_ON="FALSE")
    w3 = Both(); kept = CW.run(T.IDEA, "K2", ask=w3, work=str(tmp_path / "old"), **QUIET); assert w3.log == [] and "drawer" not in kept and kept["rows"] == old["rows"], "written for drawings, it stays"


# ------------------------------------------------------------------ D: what code does after the writer
def flat(rows, lines): return CW.lengths(rows, lines)


def plain(line, word=0, lines=None, **kw):
    lines = lines or paper(); return ST.norm(a_row(line, word, lines[line], **kw), lines, rooms(), CW.cast(lines, SPINE))


def rooms(): return ST.read_rooms(rooms_answer(), list(PLACES))


def quietly(n=40):
    """The paper with no line that strikes and no line that shows words or a number."""
    return [dict(l, strike=False, shown="") for l in paper(n)]


def test_d_a_long_shot_is_split_by_the_next_size_nearer_and_another_view_never_by_a_jump_of_place():
    lines = quietly(); rows = [plain(0, lines=lines, camera={"view": "front", "on": "all", "size": "room"}), plain(14, lines=lines), plain(27, lines=lines)]
    got = ST.fill(rows, lines, rooms())
    assert max(flat(got, lines)) <= CW.LONGEST_S and sum(flat(got, lines)) / len(got) <= SR.MEAN_MOST
    a, b = got[0], got[1]
    assert (a["camera"]["size"], b["camera"]["size"]) == ("room", "whole") and a["camera"]["view"] != b["camera"]["view"] and b["place"] == a["place"] == "kitchen"
    assert all(r["place"] == lines[r["line"]]["place"] for r in got) and ST.hard_faults(got, lines, CW.cast(lines, SPINE), rooms()) == []
    two = ST.fill([plain(0, lines=lines, who=[dict(a_row(0)["who"][0], action="walk", to_spot="right")], beats=[{"at": 0.9, "who": 0, "face": "sly"}])], lines, rooms())[:2]
    assert two[1]["who"][0]["spot"] == "right" and two[1]["who"][0]["action"] == "idle" and two[0]["beats"] == [], "the walk is over in the second part; a late beat goes with it"


def test_d_code_makes_no_card_of_its_own_and_a_writers_insert_becomes_a_plate():
    lines = quietly(); lines[9]["shown"] = "ONE RULE"; lines[20]["say"] = "he owes 300 spoons to the whole street by friday night now"; rows = ST.fill([plain(i, lines=lines) for i in range(40)], lines, rooms())
    assert ST.plates(rows, lines) == rows and not [r for r in rows if r["kind"] == "insert"], "seconds passing, words to show: code makes nothing up"
    ins = ST.norm({"line": 9, "word": 0, "kind": "insert", "place": lines[9]["place"], "camera": {"on": "all", "size": "thing"}, "who": [], "things": [], "insert": {"what": "note", "text": "ONE RULE", "with": ""}, "beats": []}, lines, rooms(), CW.cast(lines, SPINE))
    num = ST.norm({"line": 20, "word": 0, "kind": "insert", "place": lines[20]["place"], "camera": {"on": "all", "size": "thing"}, "who": [], "things": [], "insert": {"what": "number", "text": "300 spoons", "with": ""}, "beats": []}, lines, rooms(), CW.cast(lines, SPINE))
    got = ST.plates(rows[:10] + [ins] + rows[10:25] + [num] + rows[25:], lines)
    pls = [r["plate"] for r in got if r.get("plate")]
    assert [(p["what"], p["text"]) for p in pls] == [("note", "ONE RULE"), ("number", "300 spoons")] and got[0]["kind"] == "scene" and ST.hard_faults(got, lines, CW.cast(lines, SPINE), rooms()) == []
    assert ST.plates([plain(i, lines=quietly()) for i in range(40)], quietly()) == [plain(i, lines=quietly()) for i in range(40)], "no words to show: nothing is made up"


def test_d_the_carrier_is_held_or_stands_in_every_shot_where_the_idea_strikes():
    lines = paper(); struck = [i for i, l in enumerate(lines) if l["strike"]]
    rows = [plain(i) for i in range(40)]; rows[struck[1]] = plain(struck[1], who=[], things=[{"what": "spoon", "at": "a"}], camera={"on": "spoon", "size": "thing"}, beats=[])
    got = ST.carry(rows, lines, SPINE, rooms())
    assert struck == [5, 22, 39] and got[5]["who"][0]["holds"] == "note" and got[39]["who"][0]["holds"] == "note"
    assert [t["what"] for t in got[22]["things"]] == ["spoon", "note"] and got[22]["things"][1]["at"] in SR.spots_of("street") and got[4] == rows[4]
    assert ST.hard_faults(got, lines, CW.cast(lines, SPINE), rooms()) == [] and ST.carry(rows, lines, {}, rooms()) == rows


def test_d_too_many_camera_moves_the_least_needed_stand_still():
    lines = quietly()
    rows = [plain(i, lines=lines, camera={"size": "waist", "move": "push_in"}) for i in range(8)]
    rows[5] = plain(5, lines=lines, who=[dict(a_row(5)["who"][0], action="walk", to_spot="right")], camera={"size": "whole", "move": "follow"})
    got = ST.stills(rows, lines); moved = [i for i, r in enumerate(got) if r["camera"]["move"] != "still"]
    assert len(moved) == 2 and 5 in moved and rows[0]["camera"]["move"] == "push_in", "the walk that is followed keeps its move"


def test_d_the_soft_counts_are_mended_near_sizes_neighbours_eyes_and_a_face_at_the_end():
    lines = quietly(); rows = [plain(i, lines=lines, camera={"view": "front", "size": "whole"}, beats=[]) for i in range(40)]; rows[3]["camera"]["size"] = rows[9]["camera"]["size"] = "eyes"
    got = ST.close(rows, lines); c = [r["camera"] for r in got]
    assert sum(x["size"] in ("eyes", "face", "waist", "thing") for x in c) >= len(c) / 2 and sum(x["size"] == "eyes" for x in c) == 1
    assert all((a["view"], a["size"]) != (b["view"], b["size"]) for a, b in zip(c, c[1:]))
    d = flat(got, lines); assert all(r["beats"] and r["beats"][-1]["face"] != r["who"][0]["face"] for r, s in zip(got, d) if s >= 1.5)


def test_d_a_part_that_brings_only_some_of_its_lines_is_filled_by_code_room_by_room(tmp_path, monkeypatch):
    monkeypatch.setattr(ST, "STANDINS_MOST", 1.0)      # job 88: so thin an answer is held in a real run (test_stagemends m4); here: what code would fill
    w = Planted(shots=lambda p: {"rows": Planted().shots(p)["rows"][:3]}); got = run(tmp_path, w)
    assert hard(got) == [] and all(r["place"] == got["lines"][r["line"]]["place"] for r in got["rows"]) and max(CW.lengths(got["rows"], got["lines"])) <= CW.LONGEST_S
    for k in (14, 27): assert any((r["line"], r["word"]) == (k, 0) for r in got["rows"]), "a new room starts its own shot"




# ------------------------------------------------------------------ E: the faults
def good_rows(lines):
    return ST.settle(ST.close([plain(i, lines=lines) for i in range(len(lines))], lines))


@pytest.mark.parametrize("spoil, why", [
    (lambda r: r.update(light="noon"), "light 'noon'"), (lambda r: r["camera"].update(view="top"), "view 'top'"), (lambda r: r["camera"].update(move="spin"), "move 'spin'"),
    (lambda r: r["who"][0].update(spot="roof"), "spot 'roof'"), (lambda r: r["who"][0].update(action="run", to_spot=None), "run without a to_spot"), (lambda r: r["who"][0].update(target="cloud"), "target 'cloud'"),
    (lambda r: r["camera"].update(on="boss"), "camera on 'boss'"), (lambda r: r["who"].append(dict(r["who"][0], person="Nina")), "two people on one spot"),
    (lambda r: r.update(who=[dict(r["who"][0], spot=s) for s in SR.SPOTS[:4]]), "4 people"), (lambda r: r.update(things=[{"what": "sign", "at": "front", "state": "", "text": "a gun"}]), "unsafe")])
def test_e_every_wrong_word_spot_target_and_crowd_is_named_by_its_row(spoil, why):
    lines = quietly(); rows = [plain(i, lines=lines) for i in range(3)]; people = CW.cast(lines, SPINE); assert ST.hard_faults(rows, lines, people, rooms()) == []
    spoil(rows[1]); got = ST.faults(rows, lines, people, rooms()); assert any(f.startswith("row 1: ") and why in f for f in got), got


def test_e_a_person_who_jumps_without_having_gone_there_is_a_hard_fault():
    lines = quietly(); people = CW.cast(lines, SPINE); rows = [plain(0, lines=lines), plain(2, lines=lines)]
    rows[1]["who"][0].update(person="hero", spot="right"); rows[1]["camera"]["on"] = "hero"
    assert "row 1: hero jumps from left to right without having gone there" in ST.hard_faults(rows, lines, people, rooms())
    rows[0]["who"][0].update(action="walk", to_spot="right"); assert ST.hard_faults(rows, lines, people, rooms()) == []
    assert ST.settle([rows[0], dict(rows[1], who=[dict(rows[1]["who"][0], spot="back")])])[1]["who"][0]["spot"] == "right", "code puts him back where he was"


def test_e_the_points_2_3_and_7_are_counted_over_the_film():
    lines = quietly(); rows = [plain(i, lines=lines, camera={"view": "front", "size": "whole", "move": "push_in"}, beats=[]) for i in range(10)]; rows[2]["camera"]["size"] = rows[7]["camera"]["size"] = "eyes"
    got = ST.count_faults(rows, lines)
    for why in ("row 0: 10 of 10 shots have a camera move of the writer's", "row 0: 2 of 10 shots are near", "row 1: the same view and size as the shot before", "row 0: no face changes at its end", "row 7: the eyes again"):
        assert any(why in f for f in got), (why, got)
    assert all(f.startswith("row ") and ": " in f for f in got) and ST.faults(rows, lines, CW.cast(lines, SPINE), rooms())[-len(got):] == got
    assert ST.count_faults(good_rows(paper(4)), paper(4)) == []


def test_e_the_whole_paper_goes_through_rooms_shots_refused_rows_stand_ins_and_code_without_a_hard_fault(tmp_path):
    def rough(prompt):
        rows = Planted().shots(prompt)["rows"]
        for k, r in enumerate(rows):
            if k % 3 == 0: r["camera"] = {"view": "front", "size": "room", "move": "push_in"}
            if k % 5 == 0: r["who"][0]["spot"] = ("back", "front", "right")[k % 3]
            if k % 7 == 0: r["who"][0]["face"] = "smug"
            r.pop("beats")
        return {"rows": rows + ["no row", {"line": 999}]}
    cut = json.dumps(rooms_answer())[:60]
    w = Planted(rooms=[cut, None], shots=[rough, json.dumps({"rows": []})[:8], rough, rough]); got = run(tmp_path, w)
    assert w.steps() == ["rooms", "rooms", "shots", "shots", "shots", "shots", "reshoot"] and hard(got) == []
    d = CW.lengths(got["rows"], got["lines"]); assert max(d) <= CW.LONGEST_S and sum(d) / len(d) <= SR.MEAN_MOST and not [r for r in got["rows"] if r["kind"] == "insert"]
    soft = ST.count_faults(got["rows"], got["lines"]); assert all("the same view and size as the shot before" in f for f in soft), soft      # 27 Dec 2026: the talk law holds one view through a talk; the same speaker's next row is the same over-shoulder picture
    assert [f for f in got["soft"] if f.startswith("row ")] == soft


# ------------------------------------------------------------------ F: the price of a film of 600 s and 200 lines
WORDS200 = "hero counts his spoons again and then he stops".split()


def film200():
    """200 lines of 8 and 9 words, 600 s of voice, 12 places, every line with what is seen."""
    return [CW.read_line({"say": " ".join(WORDS200[:9 if i % 5 < 2 else 8]), "who": {1: "hero", 3: "Nina"}.get(i % 8, ""), "place": f"place{i * 12 // 200}", "seen": "he stands by the table and counts the spoons once more", "face": "calm"}) for i in range(200)]


def price_table(tmp_path, staged):
    """[(step, usual Rs, most Rs, answer tokens)] of the calls of the rooms and shot steps of one film, faked."""
    lines = film200(); seen = []
    def note(step, role, prompt, kw): seen.append((step, CW.price(role, (CW._in(kw["system"], prompt), kw["max_tokens"])), CW.most(role, kw["system"], prompt, kw["max_tokens"]), kw["max_tokens"]))
    def ask(role, prompt, **kw):
        step = kw["step"]; note(step, role, prompt, kw)
        if step == "rooms": return {"rooms": [{"place": f"place{i}", "set": "kitchen"} for i in range(12)]}
        got = json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\n")[0])
        if staged: return {"rows": [a_row(l["i"], 0, l) for l in got]}
        return {"rows": [T.a_row(l["i"], 0, place=l["place"]) for l in got]}
    purse, book = box(tmp_path, f"P{int(staged)}", spent=lambda ep: sum(x[1] for x in seen))
    if staged: ST.run(SPINE, lines, [], book, purse, ask)
    else: CW.shots_step(lines, {}, purse, ask, book)
    return seen


def test_f_a_film_of_600_s_stays_under_the_stop_and_its_shots_cost_at_most_15_per_cent_more(tmp_path):
    lines = film200(); assert len(lines) == 200 and CW.estimate(lines)["words"][-1]["t1"] == pytest.approx(600, abs=10)
    old, new = price_table(tmp_path, False), price_table(tmp_path, True)
    shots = lambda t: sum(u for s, u, *_ in t if s == "shots")
    assert [s for s, *_ in new] == ["rooms", "shots", "shots", "shots"] and shots(new) <= 1.15 * shots(old)
    before = [(s, CW.STEP_INR[s]) for s in ("spine", "strangers", "mend", "words", "weak", "readers", "bored")]
    table = before + [(s, u) for s, u, *_ in new] + [("reshoot", CW.STEP_INR["reshoot"])]
    for s, u in table: print(f"{s:10s} Rs {u:6.1f}")
    for s, u, m, mt in new: print(f"{s:10s} usual Rs {u:5.1f} most Rs {m:5.1f} answer tokens {mt}")
    for s, u, m, mt in old: print(f"today {s:4s} usual Rs {u:5.1f} most Rs {m:5.1f} answer tokens {mt}")
    print(f"total usual Rs {sum(u for _s, u in table):.1f}, kept Rs {CW.KEEP_INR:.0f}, stop Rs {CW.STOP_INR:.0f}")
    assert sum(u for _s, u in table) + CW.KEEP_INR <= CW.STOP_INR
    row = len(json.dumps(dict(a_row(120, 3), place="place11", light="day", things=[{"what": "spoon", "at": "front"}]))) / 3.5      # a full row, tokens of JSON counted high
    assert min(mt for s, _u, _m, mt in new if s == "shots") >= row * 600 / CW.MEAN_S / CW.PARTS, "a part's rows fit its answer"


def test_e_a_list_or_a_table_where_a_word_belongs_is_refused_not_a_crash(tmp_path):
    def odd(prompt):
        rows = Planted().shots(prompt)["rows"]
        rows[0]["who"][0].update(person=["hero", "Nina"]); rows[1]["who"][0].update(spot=["left"]); rows[2]["who"][0].update(target={"a": 1}); rows[3]["camera"].update(on=["hero"])
        rows[4].update(things=[{"what": ["spoon"], "at": {"x": 1}}]); rows[5]["beats"] = [{"at": "soon", "who": "one", "faces": ["x"]}]; rows[6]["who"][0].update(holds=["note"]); rows[7].update(place=["moon"], line="7")
        return {"rows": rows}
    got = run(tmp_path, Planted(shots=[odd, None, None]))
    assert hard(got) == []


# ------------------------------------------------------------------ JOB 87 B: each set has its own spots
def office_row(**kw):
    r = dict(a_row(0), place="office", light="day", word=0, things=[], insert=None, beats=[], sound="", camera={"view": "front", "on": "hero", "size": "waist", "move": "still"},
             who=[{"person": "hero", "spot": "lift", "to_spot": None, "action": "talk", "target": None, "faces": "you", "face": "calm", "holds": None}]); r.update(kw); return r


def test_b87_the_spots_of_a_set_come_from_the_catalogue():
    assert SR.spots_of("kitchen") == SR.SPOTS and SR.spots_of("office") == ("lift", "clock", "window", "desks", "aisle", "front") and SR.spots_of("moon") == ()


def test_b87_a_row_is_checked_by_the_spots_of_its_own_place_and_an_unknown_place_is_named():
    lines = [CW.read_line({"say": "the hero waits by the lift", "who": "hero", "place": "office"})]; people = {"hero"}; R = [{"place": "office", "set": "office"}]
    assert ST.row_faults(office_row(), lines, people, R) == []
    got = ST.row_faults(office_row(who=[dict(office_row()["who"][0], spot="back_left")]), lines, people, R); assert any("spot 'back_left'" in f for f in got), got
    lines = [CW.read_line({"say": "the hero waits", "who": "hero", "place": "moon"})]
    got = ST.row_faults(office_row(place="moon"), lines, people, [{"place": "moon"}]); assert any("'moon'" in f and "no set" in f for f in got), got


# ------------------------------------------------------------------ JOB 87 D: the shots are written for the set, the row keeps the story's place
def rows87(place, set_, **line):
    lines = [CW.read_line(dict({"say": "the hero waits here for a while and then goes", "who": "hero", "place": place}, **line))]; return lines, [{"place": place, "set": set_}]


def test_d87_the_row_keeps_the_storys_place_and_code_writes_the_set():
    lines, R = rows87("the night shift", "office")
    r = ST.norm(a_row(0, who=[dict(a_row(0)["who"][0], spot="lift")], place="anything", set="moon"), lines, R, {"hero"})
    assert r["place"] == "the night shift" and r["set"] == "office" and "set" in SR.KEYS and ST.row_faults(r, lines, {"hero"}, R) == []
    s = ST.stand_in(0, 0, lines, R); assert (s["set"], s["who"][0]["spot"]) == ("office", "lift") and ST.row_faults(s, lines, {"hero"}, R) == []


def test_d87_a_free_spot_is_the_first_of_the_sets_own_with_front_last():
    assert ST._free("office", ()) == "lift" and ST._free("office", {"lift", "clock", "window", "desks"}) == "aisle" and ST._free("bus", ()) == "aisle1" and ST._free("square", {"front_left", "front_right", "back_left", "back_right", "lamp"}) == "front"


def test_d87_a_thing_may_lie_on_a_put_or_a_wall_and_a_standing_thing_the_set_has_not_is_put_there():
    lines, R = rows87("the office", "office", seen="he sits on a sofa by the window")
    r = ST.norm(a_row(0, who=[dict(a_row(0)["who"][0], spot="lift")], things=[{"what": "note", "at": "printer"}, {"what": "cup", "at": "wall"}]), lines, R, {"hero"})
    at = {t["what"]: t["at"] for t in r["things"]}; assert at["note"] == "printer" and at["sofa"] in ("desk", "printer", "lift", "wall") and "window" not in at and ST.row_faults(r, lines, {"hero"}, R) == []


# ------------------------------------------------------------------ JOB 87 F: a film of three places of the words goes through the fake writer and every row fits its set
def test_f87_a_film_of_office_bus_and_park_has_only_spots_puts_and_walls_of_each_set(tmp_path):
    where = ("office", "bus", "park"); lines = [dict(l, place=where[min(2, i * 3 // 40)]) for i, l in enumerate(paper())]
    def shots(prompt):
        rows = []
        for l in json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\n")[0]):
            spot = SR.spots_of(l["place"])[{"hero": 0, "Nina": 1, "boss": 2}.get(l["who"] or "hero", 0)]
            rows += [a_row(l["i"], w, l, who=[{"person": l["who"] or "hero", "spot": "front_left" if l["i"] % 5 == 0 else spot, "action": "talk", "faces": "you", "face": "calm"}]) for w in (0, 7)]
        return {"rows": rows}
    w = Planted(rooms={"rooms": [{"place": p, "set": p} for p in where]}, shots=[shots, shots, shots]); got = run(tmp_path, w, lines=lines)
    assert hard(got) == [] and [r["set"] for r in got["rooms"]] == list(where) and {r["set"] for r in got["rows"]} == set(where)
    for r in got["rows"]:
        e = SR.catalogue()[r["set"]]; assert r["place"] == got["lines"][r["line"]]["place"] == r["set"]
        assert all(p["spot"] in e["spots"] and (p["to_spot"] is None or p["to_spot"] in e["spots"]) for p in r["who"]), r
        assert all(t["at"] in set(e["spots"]) | set(e["put"]) | set(e["walls"]) for t in r["things"]), r


def test_d87_rain_on_a_set_that_does_none_is_drawn_by_day_and_noted(tmp_path):
    """The street, the square, the kitchen and the coffee shop can be built wet; anywhere else a "rain" row is drawn by day."""
    def wet(prompt):
        return {"rows": [dict(r, light="rain") for r in Planted().shots(prompt)["rows"]]}
    got = run(tmp_path, Planted(shots=[wet, wet, wet]))
    assert all(r["light"] == ("rain" if "rain" in SR.catalogue()[r["set"]]["lights"] else "day") for r in got["rows"]) and "day" in {r["light"] for r in got["rows"]} and any("no rain" in n for n in got["soft"])
