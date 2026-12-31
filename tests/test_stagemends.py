"""JOB 88: eight mends a fresh reader proved in the shot writer. Made-up people and places only."""
import json, random
import pytest
from whatifs import comicwrite as CW, comicfilm as CF, stagerows as SR, stagewrite as ST
from tests import test_stagewrite as T


def spoil(f):
    def s(prompt):
        rows = T.Planted().shots(prompt)["rows"]; f(rows); return {"rows": rows}
    return s


# 1 money: a stage film keeps nothing for pictures
def test_m1_a_stage_film_keeps_no_money_for_pictures_so_its_reshoot_is_asked(tmp_path, monkeypatch):
    """New form (28 Dec): the writer's keep is the voices and both looks at their most, with no pictures, skins or loud covers in it; at Rs 90 already spent the rooms, shots and reshoot calls all fit under it (with pictures kept they would not)."""
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "work")); p = {"id": "S1", "flags": {}}
    T.cell(monkeypatch, "cutout", PAINTED_ON="FALSE"); assert CF.pictures_most(p) == 14
    T.cell(monkeypatch, "stage", PAINTED_ON="FALSE")
    assert CF.pictures_most(p) == 0
    keep, stop = CF.rest_inr(p, "script"), CF.stop(p); w = T.Planted(shots=[spoil(lambda r: r[3]["who"][0].update(action="moonwalk")), None, None])
    purse, book = CW.Purse("S1", spent=lambda ep: 90.0, keep=keep, stop=stop), CW.Book("S1", str(tmp_path / "work" / "S1" / "write"))
    ST.run(T.SPINE, T.paper(), [], book, purse, w)
    assert "reshoot" in w.steps()
    T.cell(monkeypatch, "cutout", PAINTED_ON="FALSE"); assert CF.pictures_most(p) == 0, "written for the stage (its rooms), it stays"
    assert CF.pictures_most({"id": "S2", "flags": {}}) == 14


# 2 a plain word where a thing or a beat belongs
@pytest.mark.parametrize("what", [{"beats": ["surprised"]}, {"things": ["note"]}, {"beats": [0.5]}])
def test_m2_a_plain_word_in_beats_or_things_is_a_fault_at_every_row_never_a_crash(tmp_path, what):
    lines = T.paper()
    for k in range(26):
        got = T.run(tmp_path, T.Planted(shots=[spoil(lambda r: r[min(k, len(r) - 1)].update(what)), None, None]), f"E{k}", lines); assert T.hard(got) == []
    r = ST.norm(T.a_row(0, things=["note"], who=[], camera={"size": "thing"}, beats=[]), lines, T.rooms(), {"hero"}); assert any("thing" in f for f in ST.row_faults(r, lines, {"hero"}, T.rooms()))


# 3 one repair try, then Held, one log line, nothing None kept
def boom(prompt): raise RuntimeError("all models failed: cut")


@pytest.mark.parametrize("step", ["rooms", "shots"])
@pytest.mark.parametrize("bad", [boom, lambda p: None])
def test_m3_an_ask_that_raises_or_gives_none_is_tried_once_more_then_held_and_logged(tmp_path, monkeypatch, step, bad):
    from whatifs import core
    said = []; monkeypatch.setattr(core, "log", lambda *a, **k: said.append(a))
    w = T.Planted(**{step: bad})
    with pytest.raises(CW.Held, match=step): T.run(tmp_path, w)
    assert w.steps().count(step) == 2 and len([a for a in said if step in str(a[0])]) == 1
    assert not (tmp_path / "S1" / ("rooms.json" if step == "rooms" else "stage1.json")).exists()


# 4 a thin answer
def only(n):
    return lambda prompt: {"rows": T.Planted().shots(prompt)["rows"][:n]}


def test_m4_a_part_without_a_row_for_a_spoken_line_is_asked_once_more(tmp_path):
    w = T.Planted(shots=[only(3), None, None, None]); got = T.run(tmp_path, w)
    assert w.steps() == ["rooms", "shots", "shots", "shots", "shots"] and T.hard(got) == [] and not any("stand-in" in n for n in got["soft"])


def test_m4_a_quarter_of_stand_ins_at_most_else_held_and_noted(tmp_path, monkeypatch):
    with pytest.raises(CW.Held, match="stand-in"): T.run(tmp_path, T.Planted(shots=only(3)))
    got = T.run(tmp_path, T.Planted(shots=[spoil(lambda r: r[3]["who"][0].update(action="moonwalk")), None, None]), "S2")
    assert any("shots are stand-ins" in n for n in got["soft"]) and ST.STANDINS_MOST == 0.25


def test_m4_line_and_word_written_as_text_are_read_as_numbers(tmp_path):
    got = T.run(tmp_path, T.Planted(shots=spoil(lambda r: [x.update(line=str(x["line"]), word=str(x["word"])) for x in r])))
    assert T.hard(got) == [] and not any("stand-in" in n for n in got["soft"])


# 5 the speaker is in the picture
def fuzz_lines(rnd, n=60):
    return [CW.read_line({"say": " ".join(rnd.choice("he she took note spoon ran door never again street window laughs".split()) for _ in range(rnd.choice([3, 5, 8, 11, 14]))), "who": rnd.choice(["", "", "hero", "Nina", "boss"]),
                          "place": T.PLACES[min(2, i * 3 // n)], "face": "calm"}) for i in range(n)]


def heard_unseen(rows, lines):
    clock = CW.estimate(lines); s = [CW._start(r, clock) for r in rows] + [clock["words"][-1]["t1"]]; out = []
    for k, r in enumerate(rows):
        names = [p["person"] for p in r["who"]]; c = r["camera"]
        if r["kind"] == "insert" or c["size"] == "thing" or (c["on"] not in names and c["on"] != "all") or (c["size"] in ("face", "waist") and c["on"] in names): continue
        for i, l in enumerate(clock["lines"]):
            w = clock["words"]; a, b = max(s[k], w[l["first"]]["t0"]), min(s[k + 1], w[l["last"]]["t1"])
            if b - a > 0.05 and lines[i]["who"] and lines[i]["who"] not in names and r["line"] != i: out.append((k, i))
    return out


def test_m5_no_shot_runs_on_into_a_speaker_who_is_not_in_it():
    seen = 0
    for seed in range(25):
        rnd = random.Random(seed); lines = fuzz_lines(rnd); R = [{"place": p, "set": p} for p in T.PLACES]; rows = []
        for i, l in enumerate(lines):
            if rnd.random() > .6: continue
            who = l["who"] or "hero"
            rows.append(ST.norm(T.a_row(i, 0, l, camera={"on": who, "size": rnd.choice(["whole", "room", "waist"]), "view": rnd.choice(SR.WORDS["view"])}), lines, R, CW.cast(lines)))
        got = ST.fill(rows or [ST.stand_in(0, 0, lines, R)], lines, R); assert heard_unseen(got, lines) == [], seed; seen += len(got)
    assert seen > 500


def test_m5_a_scene_shot_without_its_speaker_is_a_soft_fault_and_a_listener_is_free():
    lines = [CW.read_line({"say": "one two three four five six", "who": "Nina", "place": "kitchen"})]; R = [{"place": "kitchen", "set": "kitchen"}]
    shot = lambda size: ST.norm(T.a_row(0, camera={"on": "hero", "size": size}), lines, R, {"hero", "nina"})
    assert any("speaker is not in the picture" in f for f in ST.count_faults([shot("whole")], lines))
    assert not any("speaker" in f for f in ST.count_faults([shot("face")], lines))


# 6 no empty room
def test_m6_splitting_a_shot_of_a_thing_never_gives_an_empty_room():
    lines = [CW.read_line({"say": " ".join(["word"] * 30), "who": "", "place": "kitchen"})]; R = [{"place": "kitchen", "set": "kitchen"}]
    r = ST.norm({"line": 0, "word": 0, "things": [{"what": "spoon", "at": "left"}], "camera": {"on": "spoon", "size": "thing"}}, lines, R, {"hero"})
    got = ST.fill([r], lines, R); assert len(got) > 1 and all(x["who"] or x["camera"]["size"] != "room" for x in got), [x["camera"] for x in got]


# 7 a number's words (code makes no card of its own any more: a plate is the writer's, or an old insert row's)
@pytest.mark.parametrize("say, shown", [("in 1998 he left the shop", "1998"), ("he had 3 of them", "3"), ("it cost $5 and a shoe", "$5"), ("it cost $ 5 and", "$ 5"), ("5 minutes later", "5 minutes"),
                                        ("he lost 40 per cent of it", "40 per cent"), ("page 7.", "7"), ("at 7:30 she woke", "7:30"), ("he owes 300 spoons now", "300 spoons")])
def test_m7_a_number_card_keeps_its_sign_and_takes_only_a_unit_or_a_thing(say, shown):
    assert ST._show({"say": say}) == shown


def test_m7_code_makes_no_plate_for_a_number_in_the_words():
    lines = [CW.read_line({"say": "he said it again and again for a very long time today", "place": "kitchen"}) for _ in range(12)]
    lines[10] = CW.read_line({"say": "and then he thought of 1998 and said nothing more about it", "place": "kitchen"}); R = [{"place": "kitchen", "set": "kitchen"}]
    rows = lambda **kw: [ST.norm(T.a_row(i, 0, lines[i], **kw), lines, R, {"hero"}) for i in range(12)]
    assert ST.plates(rows(), lines) == rows()
    assert ST.plates(rows(things=[{"what": "spoon", "at": "front"}]), lines) == rows(things=[{"what": "spoon", "at": "front"}]), "a bare number with a thing before it still makes nothing: only a writer's plate shows it"
