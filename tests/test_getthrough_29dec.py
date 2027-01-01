"""M15: the planner always gets through. A fault in the form of an answer is put right by code; a fault on one sheet or
shot costs that one alone; every law the code checks stands in its question. Offline: fake asks, fake seller. No key, no net."""
import ast, copy, datetime as dt, json, os, re
import pytest, time_machine
from whatifs import comicwrite as CW, models as M, paintplan as PP
from tests.test_paintfilm_28dec import (ANA_FACE, ANA_FIG, BEN_FIG, GOOD_SHEETS, NOW, FakePaintAsk, _figure_row, _sheet,
                                        clean_paint, fake_vision, lines9, paint_sheet, road, script_of, seed)  # noqa: F401
from tests.test_force_29dec import _paper

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORCE_NAMES = ["front", "body", "close", "word"]


def _rows():
    return [{"n": 1, "who": "ana", "place": "yard", "say": "I keep the gate.", "seen": "ana at the gate in the yard"},
            {"n": 2, "who": "ben", "place": "yard", "say": "Look at me.", "seen": "ben in the yard", "climax": True},
            {"n": 3, "who": "ana", "place": "yard", "say": "Stay there.", "seen": "ana and ben in the yard"}]


def _good():
    return {"sheets": [
        _sheet("fig_ana", "figure", "ana", "Ana, a tall woman in a red coat", ANA_FIG),
        _sheet("fig_ben", "figure", "ben", "Ben, a short man in a blue coat", BEN_FIG),
        _sheet("place_yard", "place", "yard", "A yard with a gate", ["yard_as", "yard_changed", "yard_below", "yard_far"])]}


def _asks(monkeypatch, setting, answers):
    """paintplan's asks answered from a list; an entry that is an exception is raised. Returns the prompts heard."""
    setting("PAINTED_ON", "TRUE")
    heard, left = [], list(answers)

    def ask(role, prompt, system="", max_tokens=0, episode=None, step=""):
        heard.append(prompt)
        a = left.pop(0) if len(left) > 1 else left[0]
        if isinstance(a, BaseException):
            raise a
        return copy.deepcopy(a)
    return ask, heard


# ------------------------------------------------------------------ the six known faults
def test_the_force_sheets_own_fixed_words_are_not_judged():
    sheet = {"id": "force", "kind": "force", "of": "ben", "look": "gold light", "layout": "grid",
             "fields": [{"name": n, "text": PP._force_sentence(n, "GO")} for n in FORCE_NAMES]}
    assert PP.sheet_faults([sheet], _paper("He shouts: GO!")) == []


def test_a_back_sheets_cue_may_stand_in_the_field_name():
    back = {"id": "back_ana", "kind": "figure", "of": "ana", "look": "a red coat", "fields": [
        {"name": n, "text": "seen from behind"} for n in ("standing", "arm_raised", "walking away", "on one knee")]}
    assert not [f for f in PP.sheet_faults([back], []) if "is missing" in f]
    assert "name or text" in PP.sheets_system()


@pytest.mark.parametrize("text", ["a man speaking his first word", "his first words on the hill", "she says no",
                                  "speaking one word", "he shouts at the sea", "he gives a sign with his hand", "a marionette on strings"])
def test_speaking_is_not_writing(text):
    assert PP._forbidden(text) == []


@pytest.mark.parametrize("text", ["a sign saying STOP", "a road sign by the gate", "letters on the wall", "a caption under him",
                                  "a title over the sky", "words painted on a banner", "a signboard"])
def test_real_writing_still_trips(text):
    assert PP._forbidden(text) == ["writing in the picture is not asked"]


def test_a_name_used_twice_is_made_unique_and_its_references_follow(monkeypatch, setting):
    d = _good()
    d["sheets"][0]["fields"][1]["name"] = d["sheets"][1]["fields"][1]["name"] = "shout"
    d["sheets"][2]["fields"][0]["name"] = "shout"
    d["power_look"] = {"what": "the glow", "colour": "gold", "sheet": "shout"}
    ask, heard = _asks(monkeypatch, setting, [d])
    got = PP.sheets(_rows(), ask=ask)
    names = [f["name"] for s in got for f in s["fields"]]
    assert len(heard) == 1 and len(set(names)) == len(names)
    assert got[0]["fields"][1]["name"] == "shout" and got[1]["fields"][1]["name"] == "fig_ben shout" and got[2]["fields"][0]["name"] == "place_yard shout"
    assert "unique over ALL sheets" in PP.sheets_system()


def test_true_and_false_written_as_strings_count_everywhere(monkeypatch, setting):
    d = _good()
    d["sheets"].append(dict(_sheet("str_ana", "move", "ana", "Ana, a tall woman in a red coat", ["ana_s1", "ana_s2", "ana_s3", "ana_s4"]),
                            stride="true", layout="grid", facing="Right", pace="run"))
    ask, heard = _asks(monkeypatch, setting, [d])
    got = PP.sheets(_rows(), ask=ask)
    assert len(heard) == 1 and got[-1]["stride"] is True and got[-1]["layout"] == "grid" and got[-1]["facing"] == "right"
    shot = {"n": 1, "secs": "3", "camera": "Push", "hits": [], "layers": [{"place": "yard_as"}, {"face": "ana_stand", "speaks": "false"}]}
    out = PP._read_shots({"shots": [shot, dict(shot, n=2), dict(shot, n=3)]}, _rows(), got)
    assert out[0]["layers"][1]["speaks"] is False and out[0]["secs"] == 3.0 and out[0]["camera"] == "push"
    from whatifs import besidehit as BH, paintbuy as PB
    assert PB._parsed('```json\n{"same": "true"}\n```') == {"same": True}
    even = {"better": "even"}; assert BH.read({"start": even, "highest": even, "first_frame": {"A": {"strange": "false", "better_s": "3"}}}, "A", [("f", 0.0, 40.0)], {})["first"] == 3.0


def test_the_question_lists_the_lines_a_move_sheet_may_have(monkeypatch, setting):
    d = _good()
    d["sheets"].append(dict(_sheet("mv_ana", "move", "ana", "Ana, a tall woman in a red coat", [f"ana_m{i}" for i in range(6)]), layout="grid"))
    d["sheets"].append(dict(_sheet("mv_ben", "move", "ben", "Ben, a short man in a blue coat", [f"ben_m{i}" for i in range(6)]), layout="grid"))
    ask, heard = _asks(monkeypatch, setting, [d])
    seen = []
    got = PP.sheets(_rows(), ask=lambda role, prompt, **k: (seen.append(k["system"]), ask(role, prompt, **k))[1])
    assert "MOVE SHEETS ONLY FOR: line 2 (ben)" in seen[0]
    assert len(heard) == 1 and [s["id"] for s in got] == ["fig_ana", "fig_ben", "place_yard", "mv_ben"] and got[-1]["layout"] == "six"


# ------------------------------------------------------------------ one sheet, one shot: it costs that one alone
def test_one_wrong_sheet_is_asked_for_alone_and_then_made_plain(monkeypatch, setting):
    bad = _good()
    bad["sheets"][1]["fields"][2]["text"] = "blood on his hand, from the side"
    ask, heard = _asks(monkeypatch, setting, [bad])
    got = PP.sheets(_rows(), ask=ask)
    assert len(heard) == 2 and "give back ONLY" in heard[1] and "fig_ana" not in heard[1].split("YOUR LAST REPLY")[1]
    assert [s["id"] for s in got] == ["fig_ana", "fig_ben", "place_yard"]
    assert "blood" not in json.dumps(got) and got[0]["fields"][0]["text"] == "ana_stand shown plainly, from the side"


def test_the_second_answer_may_hold_the_wrong_sheet_alone(monkeypatch, setting):
    bad = _good()
    bad["sheets"][1]["look"] = ""
    ask, _heard = _asks(monkeypatch, setting, [bad, {"sheets": [_sheet("fig_ben", "figure", "ben", "Ben, now described", BEN_FIG)]}])
    got = PP.sheets(_rows(), ask=ask)
    assert [s["id"] for s in got] == ["fig_ana", "fig_ben", "place_yard"] and got[1]["look"] == "Ben, now described"


@pytest.mark.parametrize("answers", [["no json here"], [{"sheets": []}], [{"oops": 1}], [M.Truncated("too long")]])
def test_no_form_of_answer_leaves_the_film_without_a_list(monkeypatch, setting, answers):
    ask, heard = _asks(monkeypatch, setting, answers)
    got = PP.sheets(_rows(), ask=ask)
    assert len(heard) == 2 and {(s["kind"], s["of"]) for s in got} == {("figure", "ana"), ("figure", "ben"), ("place", "yard")}
    assert PP.sheet_faults(got, _rows()) == []


def test_a_cut_answer_is_asked_once_more_shorter(monkeypatch, setting):
    ask, heard = _asks(monkeypatch, setting, [M.Truncated("too long"), _good()])
    assert [s["id"] for s in PP.sheets(_rows(), ask=ask)] == ["fig_ana", "fig_ben", "place_yard"] and "shorter" in heard[1]


def test_a_film_still_waits_for_money_and_for_a_silent_service(monkeypatch, setting):
    ask, _ = _asks(monkeypatch, setting, [CW.Held("money: no room")])
    with pytest.raises(CW.Held, match="money"):
        PP.sheets(_rows(), ask=ask)
    ask, _ = _asks(monkeypatch, setting, [CW.Away("503")])
    with pytest.raises(CW.Away):
        PP.sheets(_rows(), ask=ask)
    ask, _ = _asks(monkeypatch, setting, [RuntimeError("the model declined")])
    with pytest.raises(CW.Held):
        PP.sheets(_rows(), ask=ask)


def test_money_for_the_second_try_alone_keeps_the_paid_list(monkeypatch, setting):
    bad = _good()
    bad["sheets"][1]["look"] = ""
    ask, _ = _asks(monkeypatch, setting, [bad, CW.Held("money: no room for the second ask")])
    got = PP.sheets(_rows(), ask=ask)
    assert [s["id"] for s in got] == ["fig_ana", "fig_ben", "place_yard"] and got[1]["look"]


def test_one_unreadable_shot_costs_one_shot_and_is_asked_alone(monkeypatch, setting):
    sheets = PP._norm_sheets(_good()["sheets"], _rows())

    def shot(n, **k):
        f = "ben" if n == 2 else "ana"
        return dict({"n": n, "secs": 3, "camera": ["push", "still", "pull"][n - 1], "hits": [], "feel": "awe", "whose": f,
                     "layers": [{"place": "yard_as"}, {"poses": [f + "_stand", f + ("_rise" if n == 2 else "_laugh")], "when": [0, 1.5]}]}, **k)
    answers = [{"shots": [shot(1), shot(2, layers="none"), shot(3)]}]
    ask, heard = _asks(monkeypatch, setting, answers)
    setting("CAUSE_SEEN_ON", "FALSE")
    got = PP.shots(_rows(), sheets, ask=ask)
    assert len(heard) == 2 and "shot 2:" in heard[1] and "shot 1:" not in heard[1].split("MEND THESE SHOTS")[1]
    assert [bool(s.get("safe")) for s in got] == [False, True, False]


# ------------------------------------------------------------------ every law stands in its question
# (part of the refusal sentence, words of the question that tell it). Q is "sheets", "shots", a master, "order" (the picture order), or None.
LAWS = [
    ("a crowd is painted WHOLE", "shots", "one field at most three times a view"),      # M2's two laws, joined after M15 was cut
    ("with nothing seen to hold it (pose)", "shots", "with nothing seen to hold it, take a field that flies or leaps"),      # D1's law, joined after M15 was cut
    ("twice: show it from the front", "shots", "never shown twice with the same field, view and act"),
    ("must be a table with what, colour and sheet", "sheets", "power_look is a table with what, colour and sheet"),
    ("changes between uses; it is one look", "sheets", "one look for the film"),
    ("the foe's colour must contrast", "sheets", "the foe's colour contrasts"),
    ("the film has ONE power_look", "sheets", "ONE power_look"),
    ("power colours do not contrast", "sheets", "two beings' power colours contrast"),
    ("the sheets are no list", "sheets", 'Give {"sheets": [a list of sheets]}'),
    ("sheets, at most {} sheets", "sheets", "At most 14 sheets"),
    ("move sheets, at most {} move sheets", "sheets", "move sheets in all (PAINT_MOVES_MAX)"),
    ("at most 3 stride sheets", "sheets", "At most 3 stride sheets"),
    ("force sheets, at most {} force sheet in a film", "sheets", "force sheet in a film (PAINT_FORCE_MAX)"),
    ("a shouted order needs a force sheet", "sheets", "A shouted order in the script needs a force sheet"),
    ("a sheet is no table", "sheets", "each sheet is a table with id, kind, of, look and fields"),
    ("a sheet has no id", "sheets", "each sheet is a table with id"),
    ("is there twice", "sheets", "unique over ALL sheets"),
    ("is not figure, faces, place, things, move or force", "sheets", "kind is figure, faces, place, things, move or force"),
    ("is not left or right", "sheets", "facing is left or right"),
    ("is not run or walk", "sheets", "pace is run or walk"),
    ("layout '{}' is not", "sheets", "layout follows the kind"),
    ("of is empty", "sheets", "of and look are never empty"),
    ("look is empty", "sheets", "of and look are never empty"),
    ("fields are not {}", "sheets", "four fields; a move sheet six"),
    ("force fields are not", "sheets", "front, body, close, word (or pieces) in that order"),
    ("a figure sheet is not seen from behind", "sheets", "is never seen from behind"),
    ("is seen from behind in {} shots and has no back", "sheets", "seen from behind in two lines or more has a back figure sheet"),
    ("is in more than two shots and has no figure sheet", "sheets", "in more than two lines has a figure sheet"),
    ("speaks in close view and has no faces sheet", "sheets", "speaks in a line of size face or close has a faces sheet"),
    ("a field is no table", "sheets", "each field a table with name and text"),
    ("a field has no name", "sheets", "each field a table with name and text"),
    ("text is empty", "sheets", "each field a table with name and text"),
    ("field '{}': {}", "sheets", "No field text holds blood or wounds, writing in the picture (signs, letters, captions, a title)"),
    ("is used by no shot of the script", "sheets", "Every field is used by a line of the script"),
    ("no catalogue poses", "sheets", "one field at most rests"),
    ("says where the camera stands", "sheets", "at least three fields of a figure sheet say where the camera stands"),
    ("a move sheet is only for a strike", "sheets", "MOVE SHEETS ONLY FOR:"),
    ("is not an ordinary being and needs expects", "sheets", "carries expects: 4 to 6 features"),
    ("expects must be 4 to 6 features", "sheets", "expects: 4 to 6 features"),
    ("expects has the same feature twice", "sheets", "no feature twice"),
    ("expects asks for writing", "sheets", "no feature asks for writing"),
    ("a back figure sheet shows standing", "sheets", "standing, arm raised, walking away and on one knee each stand in a field's name or text"),

    ("poses must be fields of one figure or move sheet", "shots", "poses are fields of ONE figure sheet"),
    ("at most eight pictures", "shots", "at most eight pictures"),
    ("poses must be fields of ONE figure or move sheet", "shots", "poses are fields of ONE figure sheet"),
    ("poses from a move sheet must be 4 to 6", "shots", "4 to 6 neighbouring fields of ONE move sheet"),
    ("must be neighbouring fields in order", "shots", "4 to 6 neighbouring fields of ONE move sheet, in order"),
    ("each need their own time in when", "shots", "each with its own time in when"),
    ("a travelling move is", "shots", "a travelling move lasts 2 to 4 s"),
    ("after the view ends", "shots", "no pose lands after the view ends"),
    ("poses must be 2 to 4 fields of one figure sheet", "shots", "poses are fields of ONE figure sheet, 2 to 4"),
    ("layers are empty", "shots", "layers, a list that is never empty"),
    ("size '{}' is not in the menu", "shots", "size is whole, waist, face, small, large"),
    ("camera '{}' is not in the menu", "shots", "camera is one word of the menu"),
    ("is not [x, y] in picture shares", "shots", "look_at is [x, y], each 0 to 1"),
    ("a crowded picture", "shots", "at most three beings or things and at most two pieces"),
    ("nothing acts or reacts", "shots", "Every shot acts"),
    ("over 4 s with no second pose", "shots", "No shot over 4 s without a second pose"),
    ("a layer is no table", "shots", "each layer is a table"),
    ("is a faces field and cannot be used for an alive body", "shots", "a faces field only as face"),
    ("cannot be used for an alive body", "shots", "alive takes a figure or move field"),
    ("cannot be used as a place", "shots", "a place field only as place or change"),
    ("cannot be used as a thing", "shots", "a things field as thing"),
    ("piece '{}' is not in the menu", "shots", "piece is a name of the menu"),
    ("over half a second must be a force layer", "shots", "never piece roar, lines or ripple"),
    ("thing path '{}' is not in the menu", "shots", "a thing's path is still, fall, rise, across, away, come"),
    ("a thing's from and to are screen places", "shots", "a thing's from and to are [x, y], each -1 to 2"),
    ("punch needs a hit", "shots", "punch needs a hit"),
    ("speaking more than three words", "shots", "a speaking face of more than three words uses only still, push or lean"),
    ("runs with frozen legs", "shots", "Who runs or walks across a view for more than half a second gets a stride"),
    ("place must stand behind every figure", "shots", "A place stands behind every figure"),
    ("is not on any sheet", "shots", "field names exactly as THE SHEETS list them"),
    ("a change layer is no table", "shots", '"change": {"from"'),
    ("stride sheet id '{}' is no sheet id", "shots", "stride names a stride sheet by its id"),
    ("stride pace '{}' is not run or walk", "shots", "pace is run or walk"),
    ("a stride layer's from and to", "shots", "a stride's from and to are [x, y] places of the feet"),
    ("follow needs something travelling", "shots", "follow needs something travelling"),
    ("needs look_at [x, y]", "shots", "reveal and dive need look_at"),
    ("shot {}: {}{}", "shots", "no layer that shows a being shakes"),
    ("two quiet views in a row", "shots", "never two quiet views in a row"),
    ("change needs both from and to", "shots", "two fields of ONE place sheet"),
    ("change way '{}' is not", "shots", '"way": left|right|up|burst'),
    ("change secs is not 0.2 to 1.5", "shots", '"secs": 0.2 to 1.5'),
    ("change at is not a second in the shot", "shots", "at is a second inside the shot"),
    ("a held breath of {} s is over 2.5 s", "shots", "may last 2.5 s"),
    ("has no deed of its own", "shots", "A view over 1.8 s needs a deed of its own"),
    ("belong to different places", "shots", "two fields of ONE place sheet"),
    ("stride sheet '{}' is not on any sheet", "shots", "stride names a stride sheet by its id"),
    ("is not a stride sheet", "shots", "stride names a stride sheet by its id"),
    ("comes within 60 s of another held breath", "shots", "once in 60 s"),
    ("has not four fields", "shots", "stride names a stride sheet by its id"),
    ("hits are no list", "shots", "hits, a list"),
    ("a hit is no table", "shots", "each hit is a table with t"),
    ("a hit has no second", "shots", "each hit is a table with t"),
    ("is not one of our sound names", "shots", "what, one of the sound names"),
    ("is outside the shot", "shots", "inside its own shot"),
    ("cuts must be two or three views", "shots", "two or three views of one moment"),
    ("its cuts share", "shots", "the cuts' secs add up to the shot's secs"),
    ("cut {} is no table", "shots", "two or three views of one moment"),
    ("is no view length", "shots", "each cut has secs above 0"),
    ("has no size of its own", "shots", "layers, camera and size of its own"),
    ("no single view over", "shots", "no single view over 3.5 s in the first minute, 5 s after"),
    ("is held and then catches up", "shots", "no cut, pose change or hit in its first two held breaths"),
    ("may be alone only when the flying thing enters", "shots", "A later target may be alone only when"),
    ("a carries layer needs a path", "shots", "path starts at the doer and ends at the target"),
    ("needs a target that changes", "shots", "a target layer that changes after it"),
    ("the carries path must end at the target", "shots", "ends at the target"),
    ("needs a hits at the target at the end of its path", "shots", "a hits at the target at the end of that path"),
    ("the target must change", "shots", "a target layer that changes after it"),
    ("the first deed must show its cause", "shots", "The first deed of the film always shows all of it"),
    ("the first deed needs a layer of the doer", "shots", "has a layer of the doer"),
    ("the first deed needs the doer", "shots", "A later target may be alone only when"),
    ("the carries path must start at the doer", "shots", "starts at the doer"),
    ("a deed needs a view", "shots", "A cause in one shot"),
    ("is not one of the closed feelings", "shots", "Every shot carries feel, one of:"),
    ("whose is missing", "shots", "whose, the person whose face or body shows the feeling"),
    ("three dangerous shots in a row", "shots", "never three dangerous shots in a row under a sunny"),
    ("contradicts a field that says", "shots", "no field whose text says calm, smiling"),
    ("is not with a '", "shots", "playful or tender takes no crash, roar or explosion"),
    ("is not in the shot", "shots", "whose is someone the shot shows"),
    ("the shots are no list", "shots", '{"shots": ['),
    ("outside 1.5 to 7", "shots", "secs 1.5 to 7"),
    ("nothing but a held breath for half a second", "shots", "the next shot holds its breath for half a second"),
    ("a view is no table", "shots", "two or three views of one moment"),
    ("same main field and size", "shots", "with the same first being or thing in the same size"),
    ("a shouted order gets a force layer", "shots", "gets a force layer"),
    ("a cut is no table", "shots", "two or three views of one moment"),
    ("a cut has no secs", "shots", "each cut has secs above 0"),
    ("a cut has no layers", "shots", "layers, camera and size of its own"),
    ("a layer is none of place, alive", "shots", "a layer is one of place, alive, poses, face, thing, piece, stride, change, carries, force"),
    ("the shots are not one a script shot", "shots", "one shot for each shot of the script"),
    ("a shot is no table", "shots", "each shot is a table"),
    ("a shot has no number", "shots", "a whole number n"),
    ("secs is no number", "shots", "secs, a number"),
    ("shots acting, under", "shots", "at least 60 of 100 shots act"),
    ("with a face close enough to read", "shots", "at least 25 of 100 show a face close enough to read"),
    ("it was not answered", "shots", "one shot for each shot of the script"),
    ("the clock shots are no list", "clock", '{"shots": ['),
    ("a clock shot is no table", "clock", "each shot is a table"),
    ("a clock shot has no number", "clock", "a whole number n"),
    ("lines are no list of line numbers", "clock", "\"lines\": [their numbers]"),
    ("t0 and t1 are no seconds", "clock", "\"t0\" and \"t1\" in film seconds"),
    ("there are no shots", "clock", "Shots cover the film's time"),
    ("out of order or misnumbered", "clock", "numbered in order"),
    ("a gap or overlap", "clock", "without a gap"),
    ("is not {} s from its t0 to t1", "clock", "secs is t1 less t0"),
    ("split a long line into parts", "clock", "a line over 7 s is always split"),
    ("are not lines of this part", "clock", "only the lines given here"),
    ("lines, at most {} lines a shot", "clock", "or two neighbouring lines"),
    ("is covered by no shot", "clock", "every line is covered"),
    ("is covered twice", "clock", "every line is covered"),
    ("its two lines are not neighbours", "clock", "two neighbouring lines"),
    ("is long ({} s): split it", "clock", "a line over 7 s is always split"),
    ("covers only part of line", "clock", "a part of a line of 2.4 s or more"),
    ("does not cover line", "clock", "A shot covers one line"),
    ("an order spoken aloud ends on a held breath", "clock", "The shot after an order spoken aloud begins with a short held breath"),
    ("gets a move sheet or poses", "clock", "A strike, climax or moment line gets poses"),
    ("covers two lines but line", "clock", "each under 3.5 s"),
    ("shows a third thing", "clock", "never a third thing"),
    ("a force layer has no force sheet id", "shots", '"force": a force sheet id'),
    ("path is not two to five places", "shots", "2 to 5 points"),
    ("go is not [start second, hit second]", "shots", "hit after start"),
    ("end is not hit, stay or at us", "shots", '"end": hit|stay|at us'),
    ("say is not true or false", "shots", '"say": true or false'),
    ("force sheet '{}' is not on any sheet", "shots", "a force sheet id"),
    ("hit is after the shot ends", "shots", "the hit inside the shot"),
    ("cannot be used as a force", "shots", "a force sheet id"),
    ("path point is not [x, y, size]", "shots", "[[x, y, size] 2 to 5 points in picture shares]"),
    ("is not a timed camera", "shots", "camera is one word of the menu"),
    ("no new camera word for 40 s", "shots", "every 40 s of film"),
    ("three camera words in a row", "shots", "never the same camera word in three shots in a row"),
    ("punch inside 6 s", "shots", "punch at most once in any 6 s"),
    ("no picture for field", "shots", "field names exactly as THE SHEETS list them"),
    ("has no pic", "shots", "field names exactly as THE SHEETS list them"),
    ("has no four fields", "shots", "stride names a stride sheet by its id"),
    ("a being shakes on screen", "shots", "no layer that shows a being shakes"),
    ("repeats faster than once a second", "shots", "repeats faster than once a second"),

    ("the answer was empty", "acting", "Answer ONLY with this JSON"),
    ("the acting answer is no list of lines", "acting", '{"lines": ['),
    ("the acting answer answers", "acting", "answer for each of those lines"),
    ("the light answer is no list of scenes", "light", '{"scenes": ['),
    ("the light answer answers", "light", "answer for each scene"),
    ("the sound answer is no list of shots", "sound", '{"shots": ['),
    ("a sound answer is no table", "sound", '{"n": 1, "hits"'),
    ("n is no number", "sound", '{"n": 1'),

    # the painter's own picture: what a bought sheet is refused for is told in its picture order
    ("the place field is not usable", "order", "every field is a full picture"),
    ("covers the wrong share of the field", "order", "nine tenths"),
    ("there is no figure in field", "order", "whole body"),
    ("is one flat colour with no painted ground", "order", "never one flat colour"),
    ("is nearly black", "order", "never nearly black"),
    ("is only ground", "order", "the front of the force"),
    ("crosses its field edge", "order", "nothing touches a border"),
    ("is broken into pieces and is not one body", "order", "one body in one piece"),
    ("close force field does not fill", "order", "fills the whole field to every border"),
    ("front of the force does not touch the left border", "order", "open to the left border"),
    ("body of the force does not touch both", "order", "from the left border to the right border"),

    ("blood or wounds are not drawn", "sheets", "No field text holds blood or wounds"),
    ("writing in the picture is not asked", "sheets", "writing in the picture (signs, letters, captions, a title)"),
    ("a known film, comic, game or person is named", "sheets", "the name of a known film, comic, game or person"),

    # the request for the second try itself, not a law
    ("give back ONLY the sheets named here", None, ""),
    # not an answer's fault: the script's rows and the voice clock are code's own
    ("row intervals do not match the rows", None, ""),
]


def _sentences():
    """Every refusal sentence of the painted road's files, a {} where code fills in."""
    files = {"paintplan": None, "masters": None, "viewer": None, "besidehit": None, "paintbuy": None, "paintshot": {"_motion_faults"}}

    def text(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, str): return n.value
        if isinstance(n, ast.JoinedStr): return "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in n.values)
        return text(n.left) if isinstance(n, ast.BinOp) else None
    out = set()
    for name, only in files.items():
        tree = ast.parse(open(os.path.join(ROOT, "whatifs", name + ".py"), encoding="utf-8").read())
        for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and (not only or n.name in only)]:
            for n in ast.walk(fn):
                vals = []
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "append" and (
                        getattr(n.func.value, "id", "") in ("F", "faults", "bad") or (fn.name == "_forbidden" and getattr(n.func.value, "id", "") == "out")):
                    vals = n.args
                elif isinstance(n, ast.Call) and getattr(n.func, "id", "") == "ValueError": vals = n.args
                elif isinstance(n, ast.AugAssign) and getattr(n.target, "id", "") == "F" and isinstance(n.value, (ast.List, ast.ListComp)):
                    vals = n.value.elts if isinstance(n.value, ast.List) else [n.value.elt]
                elif isinstance(n, ast.Return) and isinstance(n.value, ast.List): vals = n.value.elts
                elif isinstance(n, ast.Return) and isinstance(n.value, ast.Tuple) and n.value.elts and isinstance(n.value.elts[0], ast.List): vals = n.value.elts[0].elts
                elif isinstance(n, ast.Return) and fn.name == "_expects_fault" and n.value is not None: vals = [n.value]
                for v in [x for v in vals for x in ([v.body, v.orelse] if isinstance(v, ast.IfExp) else [v])]:
                    t = text(v)
                    if t and len(t) > 9 and " " in t: out.add(t)
    return out


def _questions(setting):
    from whatifs import masters as MA
    rows = _paper("He shouts: GO!")
    rows[0].update(strike=True, seen="ana strikes the yard", place="yard")
    sheets = PP._norm_sheets(_good()["sheets"], rows)
    q = {"sheets": PP.sheets_system(power=True, rows=rows), "shots": PP.shots_system(sheets), "clock": PP._clock_system(sheets)}

    class Purse:
        def __init__(self, k): self.k = k
        def call(self, ask, step, system, body): q[self.k] = system; return None
    MA.acting(rows, Purse("acting")); MA.light({"scenes": [{"place": "yard"}]}, rows, Purse("light"))
    MA.sound([{"n": 1, "t0": 0, "secs": 3, "layers": []}], Purse("sound"))
    fig = dict(_good()["sheets"][0], layout="row", ground="green")
    place = dict(_good()["sheets"][2], layout="grid", ground="none")
    move = dict(_sheet("m", "move", "ana", "red", [f"m{i}" for i in range(6)]), layout="six", ground="green")
    force = PP._norm_sheets([{"id": "f", "kind": "force", "of": "ben", "look": "gold", "fields": []}], rows)[0]
    q["order"] = "\n".join(PP.order(s) for s in (fig, place, move, force))
    return q


ACT_WORDS = {      # 30 Dec 2026: where the pictures really move the question of the clock says these laws in the words of an act
    "lines, at most {} lines a shot": "two to four neighbouring lines", "its two lines are not neighbours": "two to four neighbouring lines",
    "does not cover line": "A shot covers the two to four neighbouring lines that tell its act, one line", "covers two lines but line": "up to 5 s in all"}


@pytest.mark.parametrize("moves", ["FALSE", "TRUE"])
def test_every_refusal_stands_in_its_question(setting, moves):
    setting("PAINT_ALIVE_ON", moves); q = _questions(setting)
    found = _sentences()
    assert len(found) > 150
    untold = sorted(s for s in found if not any(part in s for part, _q, _w in LAWS))
    assert not untold, untold
    for part, which, words in LAWS:
        assert any(part in s for s in found) or part in ("it was not answered",), f"no refusal says {part!r}"
        if moves == "TRUE" and which == "clock": words = ACT_WORDS.get(part, words)
        if which:
            assert words in q[which], (part, which, words)
    assert ("second pose, a piece" in q["clock"]) == (moves == "FALSE") and ("no single view over 5 s." in q["clock"]) == (moves == "TRUE")


# ------------------------------------------------------------------ three answers a normal model would give, on the whole road
def _lines():
    lines = lines9()
    lines[5] = dict(lines[5], who="Ben", say="Ben shouts: GO!", seen="Ben shouts at the gate in the yard")
    return lines


def _force_sheet():
    return {"id": "force", "kind": "force", "of": "ben", "layout": "grid", "look": "a force of warm gold light",
            "fields": [{"name": n, "text": PP._force_sentence(n, "GO")} for n in FORCE_NAMES]}


def _sheets_careless():
    d = copy.deepcopy(GOOD_SHEETS["sheets"]) + [_force_sheet()]
    d[0].update(kind="Figure", layout="six")
    d[0]["fields"][1]["name"] = d[1]["fields"][1]["name"] = "shout"
    d[1]["fields"][0]["text"] = "a man speaking his first word, from the side"
    d[2].update(kind="face", moment="false")
    d.append(dict(_sheet("mv_ben", "move", "ben", "Ben, a short man in a blue coat", [f"ben_m{i}" for i in range(6)]), layout="grid"))
    return {"sheets": d}


def _sheets_long():
    d = copy.deepcopy(GOOD_SHEETS["sheets"]) + [_force_sheet()]
    for s in d:
        s["fields"].append({"name": s["id"] + " spare", "text": "one more than asked, " * 40})
        s["notes"] = "a long reason why this sheet is here. " * 30
    d += [_sheet(f"things{i}", "things", "yard", "Things of the yard", [f"gate{i}", f"lamp{i}", f"rope{i}", f"stone{i}"]) for i in range(16)]
    return "Here is the painter's list you asked for:\n```json\n" + json.dumps({"sheets": d}) + "\n```"


def _sheets_slips():
    d = copy.deepcopy(GOOD_SHEETS["sheets"]) + [_force_sheet()]
    d[0].update(layout="six", expects="red coat, dark hair")
    d[0]["fields"][2] = "ana holds the gate, from above"
    d[1].update(kind="figures", facing="Right")
    d[1]["fields"][3]["text"] = "blood on his hand, from the side"
    d[2].update(id="fig_ana", ordinary="true")
    d[3].update(look="")
    d[3]["fields"][0].pop("text")
    d[4]["fields"] = [{"name": n} for n in FORCE_NAMES]
    return {"sheets": d}


def _careless(shots):
    for s in shots:
        s.update(n=str(s["n"]), camera=s["camera"].title(), t0=str(s["t0"]))
        for l in s["layers"]:
            if "poses" in l: l["poses"] = [p.replace("_", " ").title() for p in l["poses"]]
        for h in s["hits"]:
            h["what"] = h["what"].replace("_", " ").title()
    shots[1]["layers"].append({"thing": "a field nobody painted", "path": "still"})
    return {"shots": shots}


def _long(shots):
    for s in shots:
        s["why"] = "a long reason for this shot. " * 40
        s["layers"] += [{"piece": "rain_of_gold"}, {"background": "extra"}]
    extra = [dict(shots[-1], n=100 + i, lines=[200 + i], t0=900 + i, t1=901 + i) for i in range(20)]
    return "```json\n" + json.dumps({"shots": shots + extra}) + "\n```"


def _slips(shots):
    for i, s in enumerate(shots):
        place, rest = s["layers"][0], s["layers"][1:]
        s["layers"] = rest + [place]                      # the place written after its figures
        s.update(secs=str(s["secs"]), size="Medium")
        for l in rest:
            if "face" in l: l["speaks"] = "false"
    shots[2]["layers"] = "as before"                     # one shot is not readable at all
    return {"shots": shots}


class Normal(FakePaintAsk):
    def __init__(self, sheets, shots):
        super().__init__()
        self.sheets, self.spoil, self.named = sheets, shots, []

    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step=""):
        if step == "paint_sheets":
            self.calls.append(step)
            return self.sheets()
        if step.startswith("master_"):
            self.calls.append(step)
            return {"lines": [{"line": str(i), "feel": "Awe", "whose": "ana"} for i in range(1, 10)],
                    "scenes": [{"scene": "1", "main": "left, gold", "against": "blue", "sky": "clears", "changes_at_line": "5", "changes_to": "dawn"}],
                    "shots": [{"n": "1", "hits": []}, "a stray word"]}
        if "THE MISSING SHOTS" in prompt:      # M15b: the one later ask, for the safe shots alone
            self.calls.append("missing")
            return {"shots": [{"n": int(n), "lines": [int(x) for x in lines.split(",")], "t0": float(a), "t1": float(b), "camera": "lean", "hits": [], "feel": "awe", "whose": "ana",
                               "layers": [{"place": "yard_as"}, {"poses": ANA_FIG[1:3], "when": [0, 1]}]}
                              for n, lines, a, b in re.findall(r"shot (\d+): line ([\d, ]+), t0 ([\d.]+) to t1 ([\d.]+)", prompt)]}
        return self.spoil(super().__call__(role, prompt, system, max_tokens, episode, step)["shots"])


class Painter:
    def __init__(self):
        self.calls = []

    def __call__(self, kind, text, ep, path, refs=(), **kw):
        from PIL import Image, ImageDraw
        from whatifs import core, sellers as SL
        self.calls.append(text)
        core.cost(SL.item(kind), "google", 1, 0.04, ep)
        if "force of" in text:
            im = Image.new("RGB", (800, 450), (0, 255, 0)); d = ImageDraw.Draw(im)
            for box in ((0, 60, 330, 160), (400, 60, 799, 160), (0, 225, 399, 449), (460, 290, 720, 390)):
                d.rectangle(list(box), fill=(230, 180, 40), outline=(90, 60, 20), width=3)
            im.save(path)
        elif "things of" in text:
            im = Image.new("RGB", (800, 450), (0, 255, 0)); d = ImageDraw.Draw(im)
            for x, y in ((0, 0), (400, 0), (0, 225), (400, 225)):
                d.rectangle([x + 120, y + 50, x + 280, y + 180], fill=(150, 90, 60), outline=(60, 40, 30), width=3)
            im.save(path)
        elif "move of" in text:
            im = Image.new("RGB", (800, 450), (0, 255, 0)); d = ImageDraw.Draw(im)
            for x in (0, 266, 533):
                for y in (0, 225):
                    d.rectangle([x + 70, y + 30, x + 190, y + 200], fill=(40, 60, 200), outline=(60, 40, 30), width=3)
            im.save(path)
        elif "figure of" in text:
            im = Image.new("RGB", (800, 450), (0, 255, 0)); d = ImageDraw.Draw(im)
            for i in range(4):
                _figure_row(d, i * 200, (40, 60, 200) if "figure of ben" in text else (200, 40, 40))
            im.save(path)
        else:
            paint_sheet(path, text)
        return path


@pytest.mark.parametrize("name, sheets, shots", [("careless", _sheets_careless, _careless), ("too_long", _sheets_long, _long), ("slips", _sheets_slips, _slips)])
def test_the_whole_painted_road_is_ready_on(road, monkeypatch, setting, name, sheets, shots):
    from whatifs import comicfilm as CF, core, sellers as SL
    setting("MASTERS_ON", "TRUE"); setting("CAUSE_SEEN_ON", "TRUE")
    ask = Normal(sheets, shots)
    monkeypatch.setattr(CW, "_door", ask)
    monkeypatch.setattr(SL, "buy", Painter())
    monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, episode=None, **kw: dict(fake_vision(system, prompt, images), same="true", ok="true"))
    p = seed("SCPF15" + name[:3].upper(), road.wd, script_of(_lines()))
    with pytest.raises(CF.Waits):
        CF.make(p, road.wd, NOW, have={"script": {}})          # only the machines are waited for, or the next working day
    if name == "slips":      # one safe shot in the first 30 s: not a film yet; the missing shot alone is asked on the next working day (M15b)
        assert not road.dispatched and p["safe_wait"]["next"] == p["after"]
        with time_machine.travel(core.parse_iso(p["after"]) + dt.timedelta(hours=1), tick=False):
            with pytest.raises(CF.Waits):
                CF.make(p, road.wd, NOW, have={"script": {}})
        assert ask.n("missing") == 1
    assert road.dispatched and road.dispatched[0][0] == "stage.yml", "the road stopped before the machines"
    row = CF.make(p, road.wd, NOW)
    painted = json.load(open(os.path.join(road.wd, "script.json")))["painted"]
    assert row and row["id"] == p["id"] and os.path.isfile(os.path.join(road.wd, "film.mp4"))
    assert ask.n("paint_sheets") <= 2 and ask.n("paint_shots") <= 2
    plain = [s["id"] for s in painted["sheets"] if s["id"].startswith("plain ")]
    lost = [s["id"] for s in painted["sheets"] if not s.get("ready")]
    print(f"M15 {name}: sheets {len(painted['sheets'])}, plain {len(plain)}, not ready {len(lost)}; shots {len(painted['shots'])}, safe {len(painted.get('safe') or [])}; "
          f"asks sheets {ask.n('paint_sheets')} shots {ask.n('paint_shots')}")
    assert not lost and painted["safe"] == []
