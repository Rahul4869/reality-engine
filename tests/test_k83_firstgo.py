"""K83: right at the first try, in every step (whatifs/firsttry.py). Fake mode, no keys, no network."""
import pytest

from whatifs import core, firsttry as FT, flowplan as FP, paintbuy as PB


@pytest.fixture(autouse=True)
def _on(setting):
    setting("FIRST_GO_ON", "TRUE"); core.set_setting("FIRST_GO_ON", "TRUE")


def _sheet():
    people = FP.people_of([{"name": "Mira", "called": "the tall woman in the blue coat", "look": "a woman of thirty", "clothes": "a blue coat, black trousers, brown boots"},
                           {"name": "Tom", "called": "the short man in the red jacket", "look": "a man of fifty", "clothes": "a red jacket, grey trousers, black shoes"}])
    scenes = [{"n": k, "place": "a wooden bridge at night", "view": "from the front", "first": "The tall woman in the blue coat pulls the short man in the red jacket up.", "who": ["Mira", "Tom"]} for k in range(1, 5)]
    return FP.scene_sheets(scenes, people)[0]


def test_the_flowing_sheet_order_carries_what_came_back_and_stays_the_same_order():
    before = FP.order(_sheet()); key = PB.order_key({"text": before})
    assert FT.SEE not in before
    for fid in ("F0", "F1"):      # a kind is told to the painter once it stands in more than one film
        for n in range(6): FT.sheet(fid, f"flow_{n:02d}", ["a dog comes from nowhere"], names=["Mira"])
        FT.record({"id": fid, "closed": "2026-12-29T10:00:00Z"}, ended=True)
    after = FP.order(_sheet())
    line = next(l for l in after.split("\n") if l.startswith(FT.SEE))
    assert next(s for k, _w, s in FT.KINDS if k in FT.active()) in line and "a dog" not in line      # the kind's own sentence, never the words of a refusal
    assert after.endswith(FP.NONE)
    assert PB.order_key({"text": after}) == key and PB.order_key({"text": after + PB.AGAIN_SAY + " x"}) == key      # a lesson never makes a sheet another order


def test_a_short_order_takes_one_sentence_and_a_long_one_three_at_most():
    for f in ("it does not begin 'What If'", "it does not speak to YOU", "it has 80 characters, not at most 60", "it says no twice: say it without a negative"): FT.learn("title", f)
    for f in ("a voice in it", "cut off: silent", "cut off: 20 s of 60 s"): FT.learn("music", f)
    FT.learn("music", "cut off: 30 s of 90 s")
    assert FT.taught("title").count("|") == 0 and FT.taught("music").count("|") == 2


def test_the_new_makers_keep_a_tested_sentence_and_none_of_the_faults_words():
    FT.learn("music", "a voice in it: the singer says Mira", "F1"); FT.learn("voice", "swallowed", "F1"); FT.learn("sound", "a hit named a sound that is not in the list", "F1")
    rows = {r["applies_to"]: r["lesson"] for r in core.store().rows("Lessons")}
    assert rows["maker:music"] == FT.SAY["music"][0][1] and "Mira" not in str(rows)
    assert FT.SAY["voice"][0][1] in FT.taught("telling") and FT.SAY["voice"][0][1] in FT.taught("paper")      # who writes the words hears of the voice
    assert FT.SAY["sound"][0][1] in FT.taught("sound")
    FT.learn("title", "it does not speak to YOU")
    assert "speaks to you" in FT.taught("idea") and "speaks to you" in FT.taught("title")


def test_the_sound_master_reads_the_plan_it_missed(monkeypatch):
    from whatifs import masters as MA
    FT.learn("sound", "a hit time lay outside its shot"); seen = []
    monkeypatch.setattr(MA, "_sound_names", lambda: ["thud"])
    monkeypatch.setattr(MA, "_ask", lambda step, name, q, data, read, purse, ask: seen.append(q))
    MA.sound([{"n": 1, "t0": 0.0, "secs": 2.0}], None)
    assert FT.SAY["sound"][1][1] in seen[0]


def test_a_bad_music_piece_teaches_the_next_order(monkeypatch, tmp_path, setting):
    from whatifs import comicfilm as CF, governor as G, musicmade as MM, sellers as SL
    setting("FILM_MUSIC_MAX_USD", "5"); core.set_setting("FILM_MUSIC_MAX_USD", "5")
    monkeypatch.setattr(CF, "_keep", lambda p: None); monkeypatch.setattr(CF, "_fits", lambda *a: True); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    said = []
    def buy(kind, words, fid, path, refs=(), model=None):
        said.append(words); open(path, "wb").write(b"x")
    monkeypatch.setattr(SL, "buy", buy)
    monkeypatch.setattr(MM, "mended", lambda *a: ("a voice in it", []))
    p = {"id": "F1", "music": {"n": 1, "asked": {}, "usd": 0.0, "faults": [], "pieces": []}}
    assert MM._buy(p, 0, {"secs": 30, "words": "ORDER", "a": 0, "b": 30, "at": 1}, str(tmp_path), None, None) == ""
    assert said[0] == "ORDER" and FT.SAY["music"][0][1] in said[1]
    said.clear(); MM._buy({"id": "F2", "music": {"n": 1, "asked": {}, "usd": 0.0, "faults": [], "pieces": []}}, 0, {"secs": 30, "words": "ORDER", "a": 0, "b": 30, "at": 1}, str(tmp_path), None, None)
    assert FT.SAY["music"][0][1] in said[0]      # the next film's first order


# ------------------------------------------------------------------ a petty cause buys nothing
def test_a_loud_piece_and_a_stop_at_full_level_are_mended_by_code(tmp_path):
    import numpy as np, soundfile as sf
    from whatifs import musicmade as MM
    t = np.arange(48000 * 10) / 48000.0; path = str(tmp_path / "m.mp3"); sf.write(str(tmp_path / "m.wav"), (0.9 * np.sin(2 * np.pi * 220 * t)).astype(np.float32), 48000)
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp_path / "m.wav"), "-b:a", "192k", path], check=True)
    assert MM.listen(path, 10) == "too loud"
    wrong, did = MM.mended(path, 10)
    assert wrong == "" and did == ["too loud", "cut off: it stops at full level"]


def test_a_dull_cover_is_mended_by_code_and_buys_no_second_picture(tmp_path):
    from PIL import Image
    from whatifs import loudcover as LC
    path = str(tmp_path / "c.jpg"); Image.new("RGB", (1200, 900), (40, 30, 30)).save(path)
    faults, _ = LC.measure(path)
    assert {"shape", "brightness", "colour"} <= {c for c, _ in faults}
    assert LC.mend_by_code(path, faults)
    assert not {"shape", "brightness", "colour"} & {c for c, _ in LC.measure(path)[0]}
    assert {"contrast", "corner", "calm", "reacts", "accent", "lit", "mark"} <= set(LC.PETTY)
    assert not {"childish", "words", "fingers", "hero", "child", "indecent"} & set(LC.PETTY)


# ------------------------------------------------------------------ clothes are settled before the first brush
def _made(*scenes):
    people = FP.people_of([{"name": "Mira", "called": "the tall woman in the blue coat", "look": "a woman of thirty", "clothes": "a blue coat, black trousers, brown boots"},
                           {"name": "Tom", "called": "the short man", "look": "a man of fifty, carries a lantern", "clothes": "a red jacket, grey trousers, black shoes"}])
    return {"people": people, "scenes": [{"n": k, "place": "a bridge", "view": "front", "who": ["Mira", "Tom"], "goes": [{"at": 0.0, "does": first}], "first": first, **({"wears": wears} if wears else {})} for k, (first, wears) in enumerate(scenes, 1)]}


def test_a_coat_given_away_is_not_painted_again():
    mira, tom = "the round-headed tall woman in the blue coat", "the round-headed short man"
    made, doubts = FP.clothed(_made((f"{mira} lays it round {tom}.", {"Mira": "a white shirt, black trousers, brown boots", "Tom": "a blue coat, a red jacket, grey trousers, black shoes"}),
                                    (f"{mira} waves at {tom}. Mira in her blue coat waves.", None), (f"{tom} walks.", {"Mira": "a blue coat, a white shirt, black trousers, brown boots"})))
    second = made["scenes"][1]
    assert "blue coat" not in second["first"] and "blue coat" not in second["goes"][0]["does"] and "in the white shirt" in second["first"]
    assert "blue coat" not in made["scenes"][2]["wears"]["Mira"] and "blue coat" not in made["scenes"][2]["worn"]["Mira"]
    assert made["scenes"][0]["wears"]["Tom"].startswith("a blue coat")


def test_the_cast_list_puts_a_wrong_garment_right_and_the_rest_goes_to_the_supervisor():
    made, doubts = FP.clothed(_made(("Mira's red coat flies up while Tom holds his lantern. Mira's green helmet shines.", None), ("Mira holds the lantern.", None)))
    assert "Mira's blue coat flies" in made["scenes"][0]["first"] and "holds his lantern" in made["scenes"][0]["first"]
    assert [n for n, _ in doubts] == [1, 2] and "helmet" in doubts[0][1] and "lantern" in doubts[1][1] and "Tom" in doubts[1][1]


def test_the_doubts_ride_in_the_supervisors_one_call(monkeypatch, setting):
    from whatifs import supervisor as SUP, paintfilm as PF
    asked = []
    monkeypatch.setattr(SUP, "on", lambda: True); monkeypatch.setattr(SUP, "prompt_of", lambda *a: "SCENES"); monkeypatch.setattr(SUP, "order", lambda: "ORDER"); monkeypatch.setattr(SUP, "answer_room", lambda *a: 2000)
    monkeypatch.setattr(SUP, "affords", lambda p, n: True); monkeypatch.setattr(PF, "_dump", lambda *a: None)
    monkeypatch.setattr(SUP, "read_all", lambda p, script, wd, made, rows, clock, ask, system, prompt, room, kept, turn, say: asked.append(prompt))
    made = _made(("Mira waves.", None)); SUP.supervise({"id": "F1"}, {"painted": {}}, ".", made, [], None, None, 0, [(1, "Mira is named with the lantern that Tom has")])
    assert len(asked) == 1 and "scene 1: Mira is named with the lantern that Tom has" in asked[0]


# ------------------------------------------------------------------ counted kinds for painted sheets
def _film(fid, faults, good=0):
    for n, why in enumerate(faults): FT.sheet(fid, f"flow_{n:02d}", [why], names=["Mira"])
    for n in range(good): FT.sheet(fid, f"good_{n:02d}", [])
    FT.record({"id": fid, "closed": "2026-12-29T10:00:00Z"}, ended=True)


def _missing(): return FT.KINDS[0][2]


def test_a_second_painting_for_a_missing_person_makes_the_next_films_first_order_carry_the_sentence(tmp_path, monkeypatch):
    assert _missing() not in FP.order(_sheet())
    from whatifs import storyrun as STR
    answers = []
    def buy(kind, text, ep, path, refs=(), model=None):
        open(path, "wb").write(b"x"); return path
    monkeypatch.setattr(PB, "cut", lambda path, sheet, out, **k: {"faults": [], "fields": [{"file": path, "ok": True, "name": f["name"]} for f in sheet["fields"]], "pic": path})
    monkeypatch.setattr(PB, "_check_moment", lambda files, sheet, look, ep: answers.pop(0))
    for n in ("_first", "_changed", "_remember"): monkeypatch.setattr(PB, n, lambda *a, **k: None)
    sh = dict(_sheet(), text="ORDER")
    answers[:] = [(False, "Mira is missing from the first field."), (True, "")]
    PB.sheet_ready("F1", sh, str(tmp_path / "a"), buy=buy, pays=lambda need: True)
    answers[:] = [(False, "the man is missing"), (True, "")]
    PB.sheet_ready("F1", dict(sh, id="flow_02"), str(tmp_path / "b"), buy=buy, pays=lambda need: True)
    FT.record({"id": "F1", "closed": "2026-12-29T10:00:00Z"}, ended=True)
    d = FT._json(next(r for r in core.store().rows("Stories") if r.get("kind") == "sheetkinds"))
    assert (d["painted"], d["good"], d["kinds"]) == (2, 0, {"somebody is missing": 2})
    order = FP.order(_sheet())
    assert _missing() in order and "Mira is missing" not in order


def test_one_in_a_short_history_is_not_enough_and_it_leaves_again_when_rare():
    _film("F0", ["Mira is missing"])
    assert FT.active() == []
    _film("F1", ["Mira is missing", "the man is missing"])
    assert FT.active() == ["somebody is missing"]
    _film("F2", [], good=60)      # 3 of 63 is under 5 of 100
    assert FT.active() == [] and _missing() not in FT.taught("sheets")


def test_with_a_long_history_15_of_100_puts_it_in_and_5_keeps_it():
    _film("F0", ["the man is missing"] * 14, good=86)
    assert FT.active() == []
    _film("F1", ["the man is missing"] * 15, good=0)
    assert FT.active() == ["somebody is missing"]
    _film("F2", ["the man is missing"] * 6, good=94)
    assert FT.active() == ["somebody is missing"]      # 6 of 100: stays
    _film("F3", ["the man is missing"] * 4, good=96)
    assert FT.active() == []


@pytest.mark.parametrize("why, kind", [
    ("the named beings (Mira) were missing, or a face or hand was broken.", "somebody is missing"), ("a viewer would take Mira for somebody else", "taken for somebody else"),
    ("a hand in the second field is melted", "face or hand plainly broken"), ("a face seems to have two mouths: each face has one single plain mouth", "face or hand plainly broken"),
    ("does not show its deed: the rope is not held", "the told deed is not seen"), ("it looks made for children: grown bodies", "looks made for children"),
    ("a dog comes from nowhere", "something came in that was not told"), ("her coat is a different colour", "the clothes are wrong"), ("the picture is nearly black", "")])
def test_code_sorts_each_refusal_into_one_kind(why, kind):
    assert FT.kind_of(why, ["Mira"]) == kind


def test_no_sentence_of_a_kind_names_what_went_wrong():
    import re
    for _k, _w, said in FT.KINDS: assert not re.search(r"\b(?:no|not|never|without|nobody|missing|wrong|broken|children)\b", said, re.I), said


def test_nothing_of_a_storys_own_words_enters_the_book():
    FT.sheet("F1", "flow_01", ["Mira is missing on the burning ferry of Saltmarsh", "does not show its deed: Mira never lifts the ferryman"], names=["Mira"])
    FT.sheet("F1", "flow_02", ["the viewer loves the ferryman of Saltmarsh"], kinded_only=True)
    FT.record({"id": "F1", "closed": "2026-12-29T10:00:00Z"}, ended=True)
    book = str([r for r in core.store().rows("Lessons")] + [r for r in core.store().rows("Stories") if str(r.get("kind")).startswith("sheet")])
    assert not any(w in book for w in ("Mira", "ferry", "Saltmarsh"))


# ------------------------------------------------------------------ our own movement
def test_a_recipe_its_look_called_still_goes_last_for_that_kind_of_scene():
    from whatifs import recipes as R
    scene = {"who": [{"name": "Mira"}], "hits": []}; kind = FT.scene_kind(scene)
    assert kind == "one, quiet" and R._choose_recipe({"recipe": "stare", "second": "grief"}, scene) == "stare"
    FT.moved("F1", "v1", "stare", kind, "it stands still"); FT.moved("F1", "v2", "grief", kind, "a face is bent out of shape")
    assert FT.dull(kind, "F2") == ["stare"] and FT.dull(kind, "F1") == [] and FT.dull("two, loud", "F2") == []
    assert R._choose_recipe({"recipe": "stare", "second": "grief"}, dict(scene, dull=FT.dull(kind, "F2"))) == "grief"
    assert R._choose_recipe({"recipe": "stare"}, dict(scene, dull=["stare"])) != "stare"
    assert "Mira" not in str([r for r in core.store().rows("Stories") if r.get("kind") == "dullmove"])


def test_the_next_films_plans_are_made_with_the_dull_recipes_named(monkeypatch, tmp_path):
    from PIL import Image
    from whatifs import ownmove as OM, recipes as R
    FT.moved("F1", "v1", "stare", "one, quiet", "it is black"); seen = []
    def plan(sc, answer, last=(), ways=()):
        seen.append(sc["dull"]); raise RuntimeError("enough")
    monkeypatch.setattr(R, "plan", plan)
    pic = str(tmp_path / "p.png"); Image.new("RGB", (64, 36)).save(pic)
    OM.planned([{"key": "v1", "first": pic, "secs": 3.0, "scene": {"who": [{"name": "x"}], "hits": []}}], str(tmp_path), "F2")
    assert seen[0] == ["stare"]


# ------------------------------------------------------------------ a petty cause buys nothing: a painted page
@pytest.mark.parametrize("answers, buys", [((True, "plain"), 1), ((False, "Mira is missing"), 2)])
def test_a_plain_face_buys_no_second_page_and_a_missing_person_buys_one(tmp_path, monkeypatch, answers, buys):
    bought = []
    def buy(kind, text, ep, path, refs=(), model=None):
        bought.append(text); open(path, "wb").write(b"x"); return path
    def look(files, sheet, look_, ep):
        if len(bought) > 1: return True, ""
        if answers[1] == "plain": sheet["_plain"] = True; return True, ""
        return answers[0], answers[1]
    monkeypatch.setattr(PB, "cut", lambda path, sheet, out, **k: {"faults": [], "fields": [{"file": path, "ok": True, "name": f["name"]} for f in sheet["fields"]], "pic": path})
    monkeypatch.setattr(PB, "_check_moment", look)
    for n in ("_first", "_changed", "_remember"): monkeypatch.setattr(PB, n, lambda *a, **k: None)
    PB.sheet_ready(f"PETTY{buys}", dict(_sheet(), text="ORDER"), str(tmp_path), buy=buy, pays=lambda need: True)      # a film of its own: a bought page is kept by film and order
    assert len(bought) == buys


def test_a_voice_that_only_stresses_wrongly_and_a_look_with_a_plain_sign_are_petty():
    from whatifs import storypics as PICS, voiceear as VE
    assert set(VE.PETTY) == {"flat", "stress"} and set(PICS.PETTY) == {"sign", "text", "still"} and not set(PICS.PETTY) & set(PICS.HARD)


def test_two_who_differ_by_their_coat_are_never_mixed_up():
    made = _made(("x", None))
    made["people"] = FP.people_of([{"name": "Ann", "called": "the tall woman in the blue coat", "look": "a woman", "clothes": "a blue coat"}, {"name": "Bea", "called": "the tall woman in the red coat", "look": "a woman", "clothes": "a red coat"}])
    said = "the round-headed tall woman in the red coat waves to the round-headed tall woman in the blue coat."
    made["scenes"][0].update(who=["Ann", "Bea"], first=said)
    got, doubts = FP.clothed(made)
    assert got["scenes"][0]["first"] == said and doubts == []


def test_a_telling_a_little_over_its_aim_is_not_told_again():
    from whatifs import telling as TL
    assert TL._bad("word " * TL.ceiling()) == "" and "too long" in TL._bad("word " * (TL.ceiling() + 1)) and TL.ceiling() > TL.too_long_words()


def test_a_sheet_refusal_of_no_kind_is_counted_and_its_words_are_kept_nowhere():
    FT.sheet("F1", "flow_03", ["the ferryman of Saltmarsh is nearly black"])
    book = str(list(core.store().rows("Lessons")) + [r for r in core.store().rows("Stories") if str(r.get("kind")).startswith("sheet")])
    assert FT.NO_KIND in book and "ferryman" not in book and "Saltmarsh" not in book
    assert FT.taught("sheets") == ""      # nothing of it goes into the next order


# ------------------------------------------------------------------ a no that names no mend: asked once where it is, then covered, never the whole film again
def _no_film(tmp_path, monkeypatch, seconds):
    from whatifs import comiccheck as CC, comicfilm as CF
    (tmp_path / "film.mp4").write_bytes(b"x"); asked = []
    monkeypatch.setattr(CC, "covered_look", lambda path, what, fid, secs, **k: asked.append(what) or seconds); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    monkeypatch.setattr(CF, "mend", lambda *a, **k: (_ for _ in ()).throw(AssertionError("the whole film was drawn again")))
    return CF, {"id": "F9", "title": "T"}, asked


def test_a_no_without_a_mend_is_asked_once_for_its_seconds_and_goes_to_the_cover(tmp_path, monkeypatch, setting):
    setting("COVER_OVER_ON", "TRUE"); CF, p, asked = _no_film(tmp_path, monkeypatch, [12.0, 12.0, 40.0]); ev = {"why": "the boat is hard to read", "faults": ["the boat is hard to read"]}
    assert CF._again(p, {"rows": []}, str(tmp_path), ev, {"seconds": 60.0}) is False
    assert ev["faults"] == ["at 12 s: the boat is hard to read", "at 40 s: the boat is hard to read"] and len(asked) == 1 and "anew" not in p
    assert CF._again(p, {"rows": []}, str(tmp_path), {"why": "pale"}, {"seconds": 60.0}) is False and len(asked) == 1      # once a film


def test_where_the_look_names_no_second_the_cover_rule_has_it_all_the_same(tmp_path, monkeypatch, setting):
    setting("COVER_OVER_ON", "TRUE"); CF, p, asked = _no_film(tmp_path, monkeypatch, []); ev = {"why": "it is a little dull"}
    assert CF._again(p, {"rows": []}, str(tmp_path), ev, {"seconds": 60.0}) is False and "faults" not in ev and CF._coverable(p, ev)
