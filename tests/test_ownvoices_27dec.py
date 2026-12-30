"""27 Dec 2026: each person of a film has a voice one knows with closed eyes: no voice speaks for two while one of its kind is free, and a crowd's line is spoken by several, laid over each other."""
import json
import numpy as np
import pytest
from whatifs import comicfilm as CF, eleven as EL, setfilm as SF, storysound as SS, storyvoice as SV
from tests.test_comicfilm import NOW, road, bought_drawings, script, row, made_steps  # noqa: F401
from tests.test_deskvoices_27dec import desk, lay, paper  # noqa: F401

name = lambda k: {**SS.CAST, **CF.CAST_MORE}[k]

def test_twelve_speakers_have_twelve_voices():
    who = ["hero", "nina", "grubb", "mayor", "waiter", "barber", "gymman", "oldman", "girl", "lady"]
    lines = [{"say": "one word", "who": w} for w in who] + [{"say": "Me first!", "who": "crowd", "voices": ["WOMAN", "MAN2", "MAN5"]}, {"say": "one word", "who": ""}]
    with CF._more_voices(): got = SV.voices(CF._story(lines, [{"name": "hero"}], CF._cast(lines, [{"name": "hero"}])))
    assert len({v for k, v in got.items() if k != "crowd"}) == 11, got
    assert (got["mayor"], got["barber"], got["gymman"], got["waiter"], got["oldman"], got["lady"], got["crowd"]) == ("Eddie", "Callum", "Baxter", "Caleb", "Wyatt", "Alicia", "Florence")

def test_who_never_speaks_takes_no_voice():
    people = [{"name": n, "voice": v} for n, v in (("hero", "HE"), ("driver", ""), ("father", ""), ("lady", "WOMAN"), ("oldman", "OLDMAN"))]
    assert CF.cast_voices(["hero", "lady", "oldman"], people) == {"hero": "HE", "lady": "OLDWOMAN", "oldman": "OLDMAN"}

def test_nine_men_share_no_voice_while_one_is_free():
    men = [f"man{i}" for i in range(1, 9)]; got = CF.cast_voices(["hero", *men], [{"name": "hero"}, *({"name": m, "voice": "MAN"} for m in men)])
    assert len(set(got.values())) == 9 and got["hero"] == "HE" and {CF.KINDS[v] for v in got.values()} == {"he"}
    assert {name(v) for v in CF.CAST_MORE} | {name(v) for v in got.values()} <= set(EL.LASTING)

def test_two_of_the_cast_with_one_voice_take_the_next_free_one_of_their_kind():
    got = CF.cast_voices(["firechief", "referee", "player", "player2", "teacher", "mum", "nurse"])
    assert len(set(got.values())) == 7 and got["firechief"] == "MAN" and all(CF.KINDS[got[w]] == k for w, k in (("referee", "he"), ("player2", "he"), ("mum", "she"), ("nurse", "she")))

@pytest.mark.parametrize("teller", ["Eddie", "Sawyer", "Finley"])
def test_the_narrators_and_the_heros_voice_are_never_given_away(monkeypatch, teller):
    monkeypatch.setattr(EL, "short_voice", lambda: teller); men = [f"man{i}" for i in range(1, 8)]
    got = CF.cast_voices(["hero", *men], [{"name": "hero"}, *({"name": m, "voice": "MAN"} for m in men)])
    assert teller not in {name(v) for v in got.values()} and [w for w, v in got.items() if v == "HE"] == ["hero"] and len(set(got.values())) == 8

def test_a_person_keeps_one_voice_in_every_piece(road, monkeypatch, tmp_path):
    """The film is spoken piece by piece: who shares a voice in the table was cast by each piece alone and would have changed his voice."""
    lines = [{"say": "one two three", "who": "firechief"}, {"say": "one two three", "who": "referee"}, {"say": "one two three", "who": "referee"}]; seen = []
    monkeypatch.setattr(CF, "pieces", lambda ls: [[0, 1], [2]]); real = SV.speak
    monkeypatch.setattr(SV, "speak", lambda st, *a, **k: (seen.append({f["id"]: f["voice"] for f in st["figures"]}), real(st, *a, **k))[1])
    for n in ("_sent", "_back_in", "_pays"): monkeypatch.setattr(CF, n, lambda *a, **k: None)
    monkeypatch.setattr(SF, "_clock", lambda *a, **k: None); monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    CF.speak({"id": "SCX", "title": "t"}, lines, str(tmp_path)); assert seen[0]["referee"] == seen[1]["referee"] != seen[0]["firechief"]

def test_a_crowds_line_is_bought_in_three_voices_and_counted(desk, setting, monkeypatch):
    raw = lay(); lines = [dict(l) for l in raw["lines"]]; lines[5].update(who="crowd", voices=["WOMAN", "MAN2", "MAN5"]); from whatifs import core
    core.store().update("Stories", "id", "kettle", {"kind": "gone"}); lay(lines=lines)
    assert [l["who"] for l in CF.chorus(lines)] == ["crowd 2", "crowd 3"] and CF.letters_inr(CF.chorus(lines)) > 0
    monkeypatch.setattr(CF, "letters_inr", lambda ls, people=(): 2.0 * len(ls))
    setting("LONG_ALONE", "comic kettle voices 27"); r = SF.run(NOW, by_hand=True); assert not r["ok"] and not desk.calls, "thirteen lines, not eleven, stand before the stop"
    setting("LONG_ALONE", "comic kettle voices 200"); r = SF.run(NOW, by_hand=True); assert r["ok"] and sum(c[1] for c in desk.calls) == 13 and "chorus" in made_steps(paper()["id"])

@pytest.mark.parametrize("bad", ["WOMAN", ["GANDALF"], [3]])
def test_a_crowds_voice_that_is_none_of_ours_is_refused(bad):
    with pytest.raises(ValueError, match="voices"): CF.own_paper({"lines": [{"say": "one word", "who": "crowd", "voices": bad}]})

def test_the_crowds_voices_lie_over_each_other_and_move_no_word():
    rate = 1000; x = np.zeros(3000, np.float32); x[1000:1500] = 0.2; tx = np.zeros(1200, np.float32); tx[100:600] = 0.4; tx[700:1200] = 0.1
    v = {"units": [{"line": 4, "start": 1.0, "end": 1.5, "words": [{"w": "Me!", "s": 1.0, "e": 1.5}]}]}; t = {"lines": [4, 4], "units": [{"start": 0.1, "end": 0.6}, {"start": 0.7, "end": 1.2}]}
    y = CF.lay_over(v, x, rate, t, tx, rate); assert len(y) == len(x) and not y[:1000].any() and y[1030] == pytest.approx(0.2) and y[1100] > 0.3 and y[1300] > y[1100] and y[1520] > 0 and not y[1700:].any()

# ------------------------------------------------------------------ the stopped world's key and its heart
def test_a_row_of_a_stopped_world_keeps_its_key_and_only_true_is_one():
    from whatifs import stagerows as SR
    row = lambda v: SR.clean({"line": 0, "kind": "scene", "place": "street", "set": "street", "who": [], "still_world": v})
    assert "still_world" in SR.OPTIONAL and row(True)["still_world"] is True and all("still_world" not in row(v) for v in (False, "yes", None, []))

def test_the_two_hearts_are_ours_and_their_files_are_the_listed_ones():
    import hashlib, os
    for n in ("heart_calm", "heart_race"):
        x = SS.library()[n]; f = os.path.join(SS.RECORDED, f"{n}.ogg"); assert hashlib.sha256(open(f, "rb").read()).hexdigest() == x["sha256"] and x["maker"] == "our own code" and SS._rec(n) is not None and x["film"] and n not in SS.placed(), "made for one film: no writer is offered it"
