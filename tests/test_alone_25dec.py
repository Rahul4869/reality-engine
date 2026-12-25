"""25 Dec 2026, FILMS OF LOOSE PIECES BY THE PIPELINE ALONE (his order: it makes the same level by itself, at the first try, with no waste): the director's field "stage" on its whole road: read, counted, paid once, kept, set, laid, heard, asked
about, mended by numbers, and every way it falls back to the old road. Stand-ins and an offline seller only: no key, no network, no money."""
import copy, json, os

import pytest

from whatifs import core, models as M, sellers as SL, shorts2 as SH, stagefilm as SF, storycam as CAM, storycut as CUT, storydirect as DIR, storypics as SP, storyrun as RUN, storyshort as ST, storytake as TK
from whatifs.storyshort import first_list as SHIPPED
from tests.stage_stand import A, B, Piece, Stage, staged
from tests.test_checker_24dec import looks, shop as shop_      # noqa: F401 - fixtures
from tests.test_director_24dec import asks, film, paper
from tests.test_story_write import asked      # noqa: F401 - a fixture

PLAIN = "deleted"
def plain(): return copy.deepcopy(next(x for x in SHIPPED() if x["id"] == PLAIN))

@pytest.fixture
def parts(monkeypatch, setting, tmp_path):
    """The switch on, and the two stand-ins: parts.P, parts.S."""
    setting("STORY_STAGE_ON", "TRUE"); p = type("Parts", (), {"P": Piece(), "S": Stage()})(); monkeypatch.setattr(SF, "_mods", lambda: (p.P, p.S)); monkeypatch.setattr(SF, "_CUT", {}); monkeypatch.setattr(SF, "_ORDERS", {}); monkeypatch.setattr(SH, "_STEPS_SEEN", {})
    def taken(x, src, pic, out, secs, **k):
        with open(out, "wb") as f: f.write(b"another cut of a clip")
        return out
    monkeypatch.setattr(TK, "taken", taken); monkeypatch.setattr(RUN, "rest", lambda ep, need, **k: (True, "")); return p

@pytest.fixture
def shop(shop_, tmp_path): shop_.wd = lambda day: str(tmp_path / f"d{day}"); return shop_

def two(st=None): return staged(st or plain(), {1: A, 3: B})
def row(ep="SHC1"): return SH._STEPS_SEEN[ep]["stage"]
def bought(shop): return [k for k in shop.pics if str(k).startswith("piece_")]


# ------------------------------------------------------------------ the paper
def test_a_stage_shot_buys_no_clip_and_an_unknown_word_is_dropped_never_held(parts):
    st = plain(); assert {1, 3} <= set(ST.filmed(st)); got = two(st)
    assert ST.filmed(got) == [k for k in ST.filmed(st) if k not in (1, 3)] and [d["do"] for d in ST.shots(got)[0]["stage"]["do"]] == ["drops", "becomes"] and any("somersaults" in n for n in got["stage_notes"]) and ST.pictures(got) == ST.pictures(st)

def test_with_the_switch_off_a_paper_with_stages_is_the_film_there_was(parts, setting, shop):
    setting("STORY_STAGE_ON", "FALSE"); st, got = plain(), two(); assert ST.filmed(got) == ST.filmed(st) and SF.n_pieces(got) == 0 and SP.rest_inr(got) == SP.rest_inr(st) and SF.live(got) == [] and SF.laid(got) == []
    r = shop(got); assert bought(shop) == [] and sorted(shop.clips) == ST.filmed(st) and parts.S.laid == [] and r["stood_in"] == [] and not any("unstaged" in x for x in ST.shots(got))      # it never tried

def test_a_stage_never_stands_in_a_picture_that_has_people_in_it(parts):
    st = staged(plain(), {4: A}); assert ST.shots(plain())[3]["same"] == 3 and not ST.shots(st)[3].get("same") and 4 in ST.pictures(st)

def test_a_broken_stage_module_costs_the_film_nothing(parts, monkeypatch, shop):
    monkeypatch.setattr(parts.S, "read", lambda *a: 1 / 0); st = two(); assert ST.filmed(st) == ST.filmed(plain()) and any("could not be read" in n for n in st["stage_notes"])


def test_a_story_is_priced_with_its_pieces_before_a_word_is_spoken(parts, monkeypatch):
    seen = []; monkeypatch.setattr(RUN, "dear", lambda p, c: seen.append((p, c)) or 0.0); st = two(); ST.faults(st); assert seen == [(len(ST.pictures(st)) + 4, len(ST.filmed(st)))]

def test_the_months_plan_counts_pieces_only_when_a_director_writes_them(parts, setting):
    """Both cells on: ten drawings, two clips, seven pictures. One of them off: the film there was, to the rupee."""
    n = lambda d, s: (setting("STORY_DIRECT_ON", d), setting("STORY_STAGE_ON", s), setting("FREE_MOTION_ON", "FALSE"), {x["key"]: x["n"] for x in RUN.lines([])})[-1]; old, film_ = n("FALSE", "FALSE"), n("TRUE", "TRUE"); one = n("FALSE", "TRUE")
    assert {k: v for k, v in one.items() if k != SF.LINE} == old and film_["pictures"] == round((7 + 2) * 1.3) + 13.0 and film_["hero_clips"] < old["hero_clips"] / 2 and SF.MEAN["pictures"] == 5 + SF.MEAN["clips"]


# ------------------------------------------------------------------ money, keeping, falling back
def test_every_stage_is_laid_and_the_films_row_says_so(parts, shop):
    """The test that is red when a film of pieces falls back in silence: all its stages are laid, none fell."""
    st = two(); r = shop(st); assert row() == {"laid": [1, 3]} and [s["pieces"][0]["id"] for s in parts.S.laid] == ["YOU", "YOU"] and bought(shop) == ["piece_YOU", "piece_COIN", "piece_BAG", "piece_YOU2"] or bought(shop) == ["piece_YOU", "piece_BAG", "piece_COIN", "piece_YOU2"]
    assert not {1, 3} & set(shop.clips) and len(r["clips"]) == len(ST.shots(st)) and all(os.path.exists(c) for c in r["clips"])

def test_a_piece_is_counted_before_it_is_paid_kept_and_never_bought_twice(parts, shop, monkeypatch):
    st = two(); need = SP.rest_inr(st); less = copy.deepcopy(st); [x.pop("stage", None) for x in ST.shots(less)]; unit = next(x["unit_inr"] for x in RUN.lines([], shots=[{"src": "picture", "type": "still", "free": False, "start": 0.0, "end": 2.0}]) if x["key"] == "pictures")
    assert SF.n_pieces(st) == 4 and need < SP.rest_inr(less) and 4 * unit - 0.01 <= need - SP.rest_inr(st, {"piece": {o["id"] for o in SF.needs(st)}}) <= 5.4 * unit      # with the share of second tries every picture is counted with
    with monkeypatch.context() as m:
        m.setattr(SP.StandIn, "clips", lambda self, want, pics: {})      # no clip comes: the film stops
        with pytest.raises(SP.Held): shop(st)
    assert len(bought(shop)) == 4; again = two(); r = shop(again, 2); assert bought(shop) == [] and row("SHC2") == {"laid": [1, 3]} and len(r["clips"]) == len(ST.shots(st))

def fault(): return {"count": "all whole", "faults": [{"kind": "leg", "what": "an extra leg", "moment": 9}], "appeal": 7, "draw": ""}

def test_when_every_piece_fails_it_is_a_film_all_the_same_and_its_row_says_why(parts, shop, caplog):
    parts.P.none = {"YOU", "COIN", "BAG"}; st = two(); r = shop(st); assert row()["laid"] == [] and set(row()["fell"]) == {"1", "3"} and "no whole drawing of" in row()["fell"]["1"]
    assert parts.S.laid == [] and ST.filmed(st) == ST.filmed(plain()) and sorted(shop.clips) == ST.filmed(plain()) and len(r["clips"]) == len(ST.shots(st))      # the old road, the whole of it: its people act in clips again

def test_one_shot_that_cannot_be_laid_falls_alone(parts, shop):
    parts.S.breaks = {"BAG"}; st = two(); shop(st); assert row()["laid"] == [1] and "it could not be laid" in row()["fell"]["3"] and 3 in shop.clips and 1 not in shop.clips

def test_a_faulty_drawing_is_ordered_once_more_with_its_fault_in_front_and_a_twin_that_fails_leaves_the_first(parts, shop):
    parts.P.bad = {"BAG": 1}; parts.P.none = {"YOU2"}; st = two(); shop(st); assert row() == {"laid": [1, 3]} and bought(shop).count("piece_BAG~2") == 1 and "piece_BAG~2" in bought(shop)
    assert [d["do"] for d in SF.of(st, 1)["do"]] == ["drops"] and SF.of(st, 1)["twins"] == []

NO = "pic_google: declined (400): interests of third-party content providers - nothing billed"
def refuses(monkeypatch, who, text=NO):
    """The maker does not want to draw these orders: nothing comes and nothing is billed."""
    class Unwilling(SP.StandIn):
        def _buy(self, kind, key, words, ext, start=None, refs=(), p=None):
            if key not in who or p is None: return super()._buy(kind, key, words, ext, start=start, refs=refs, p=p)
            c = SP._count(self.ep); c.setdefault("why", {})[ext, key] = text; c["spent"] -= p; c["tried"].discard(("picture", key)); return None
    monkeypatch.setattr(SP, "StandIn", Unwilling)

def test_a_figure_the_maker_will_not_draw_is_ordered_once_in_other_words(parts, shop, monkeypatch):
    refuses(monkeypatch, {"piece_YOU"}); shop(two()); assert row() == {"laid": [1, 3]} and "piece_YOU~2" in bought(shop) and "piece_YOU" not in bought(shop)

def test_the_road_never_asks_twice_by_itself_for_a_piece_that_was_declined(parts, shop, monkeypatch, tmp_path):
    """Every other declined picture is ordered once more by the maker's own hand (storypics.unlike); a piece's second order is storypiece's, which knows who must stay the same man: never both."""
    said = []; monkeypatch.setattr(SL, "booked_inr", lambda: None)
    def no(kind, words, *a, **k): said.append(words); raise SL.Declined(NO)
    monkeypatch.setattr(SL, "buy", no); m = SP.StandIn("SHD", str(tmp_path)); SP._count("SHD").update(st=two(), asked=True, most=999.0); m._buy("pic_google", "piece_YOU", "he stands", "png", p=5.0); assert len(said) == 1 and SP._count("SHD")["why"]["png", "piece_YOU"] == NO
    m._buy("pic_google", 1, "he stands", "png", p=5.0); assert len(said) == 3

def test_a_person_who_stands_and_whom_nobody_will_draw_is_cut_from_his_own_sheet(parts, shop, monkeypatch):
    refuses(monkeypatch, {"piece_YOU", "piece_YOU~2", "piece_YOU2"}); shop(two()); assert row() == {"laid": [1, 3]} and not [k for k in bought(shop) if "YOU" in k]

def test_a_thing_nobody_will_draw_drops_its_own_shot_and_the_next_try_does_not_ask_for_it_again(parts, shop, monkeypatch):
    who = {"piece_BAG", "piece_BAG~2"}; refuses(monkeypatch, who); shop(two()); assert row()["laid"] == [1] and "no whole drawing of BAG" in row()["fell"]["3"] and 3 in shop.clips
    who.clear(); wd = shop.wd(1); SP.save(two(), "SHC1", wd); shop(two(), 2); assert bought(shop) == [] and row("SHC2")["laid"] == [1] and 3 not in shop.clips      # it falls the same way, so its paid clip is found again

def test_a_maker_who_is_out_of_credit_is_no_refusal_and_is_asked_again_next_time(parts, shop, monkeypatch):
    from whatifs import drift as DR
    said = "Google image (503)"; assert DR.away(said); who = {"piece_BAG"}; refuses(monkeypatch, who, f"pic_google: {said} - nothing billed"); shop(two()); assert row()["laid"] == [1] and "piece_BAG~2" not in bought(shop) and "BAG" not in SF._list(shop.wd(1))["orders"]

def test_the_film_never_pays_more_than_its_ceiling_for_pieces(parts, shop, monkeypatch):
    """What fell back needs more than the plan held: the clip of shot 3 is bought only while the money says yes."""
    parts.S.breaks = {"BAG"}; monkeypatch.setattr(RUN, "rest", lambda ep, need, **k: (False, "the film has used its ceiling")); shop(two()); assert row()["laid"] == [1] and 3 not in shop.clips and SP._count("SHC1")["spent"] <= SP._count("SHC1")["most"] + 0.01


# ------------------------------------------------------------------ set, laid, heard
def test_all_that_numbers_can_mend_is_mended_in_one_pass_and_twice_at_most(parts, shop):
    f = lambda k, p, kind="floats": {"shot": k, "piece": p, "kind": kind, "second": 0.4, "say": "it stands on nothing"}
    parts.P.page = [[f(1, "YOU"), f(3, "BAG")], [f(1, "YOU")], [f(1, "YOU")]]; st = two(); n = len(bought(shop) if hasattr(shop, "pics") else []); shop(st)
    assert [p["y"] for k in (1, 3) for p in SF.of(st, k)["pieces"] if p["id"] in ("YOU", "BAG")][0] == 0.93 and len(parts.P.asked) == 2 and len(bought(shop)) == 4 and n == 0 and ST.shots(st)[0]["stage"]["pieces"][0]["y"] == 0.9      # the paper itself stays what the orders were paid for

def test_a_drop_without_a_hit_gets_its_thud_and_one_with_its_own_sound_is_not_doubled(parts):
    st = two(); st["beats"][0]["sound"]["hits"] = [{"what": "paper", "shot": 1, "at": 1.4}]; got = [(h["what"], h["at"]) for h in SF.heard(st)["beats"][0]["sound"]["hits"] if h["shot"] == 1]; assert got == [("paper", 1.4), ("thud", 0.5)]
    st["beats"][0]["sound"]["hits"] = [{"what": "coin_drop", "shot": 1, "at": 0.45}]; assert [h["what"] for h in SF.heard(st)["beats"][0]["sound"]["hits"] if h["shot"] == 1] == ["coin_drop"]
    assert st["beats"][0]["sound"]["hits"] == [{"what": "coin_drop", "shot": 1, "at": 0.45}]

def test_the_papers_own_thud_lands_on_the_deed_and_stands_in_the_plan_of_the_shots(parts):
    """The writer wrote it at 1.4, the coin lands at 0.5: nothing else in this picture can thud."""
    st = two(); st["beats"][0]["sound"]["hits"] = [{"what": "coin_drop", "shot": 1, "at": 1.4}]; got = [(h["what"], h["at"]) for h in SF.heard(st)["beats"][0]["sound"]["hits"] if h["shot"] == 1]; assert got == [("coin_drop", 0.5)]
    n = ST.shots(st)[0]["seconds"]; assert SF.deed(st, 1, 2 * n) == 1.0 and SF.deed(st, 2, n) is None      # in the film's own seconds; a clip's deed is heard by the look at it
    st["beats"][0]["sound"]["hits"] = [{"what": "gasp", "shot": 1, "at": 1.4}]; assert ("gasp", 1.4) in [(h["what"], h["at"]) for h in SF.heard(st)["beats"][0]["sound"]["hits"]]      # a person's own sound is not the thing's

def test_the_rest_after_a_deed_is_cut_where_the_pieces_do_it(parts, monkeypatch):
    st = two(); st["beats"][0]["sound"]["hits"] = [{"what": "coin_drop", "shot": 1, "at": 1.4}]; n = ST.shots(st)[0]["seconds"]; pl = {"shots": [{"start": 0.0, "end": n}, {"start": n, "end": n + 2}]}; monkeypatch.setattr(CUT, "tight", lambda *a: False)
    RUN._tight(st, {}, pl, {"heard": {2: 0.7}}, {}, "SHD", "wd"); assert [s.get("deed") for s in pl["shots"]] == [0.5, 0.7]

@pytest.mark.parametrize("how", ["laid", "fell", "broke", "off"])
def test_a_picture_never_has_two_cameras(parts, setting, how):
    """A shot laid from pieces gets its written camera from storycam; one that shows its own picture has that camera already."""
    st = two()
    if how == "fell": SF.drop(st, 1, "no whole drawing of COIN")
    if how == "broke": ST.shots(st)[0]["flat"] = "it broke when it was laid"
    if how == "off": setting("STORY_STAGE_ON", "FALSE")
    assert (1 in SF.laid(st)) is (how == "laid") and "SF.laid(st)" in __import__("inspect").getsource(CAM.over)


def test_the_camera_of_a_laid_shot_is_never_quite_still_unless_its_paper_holds_it(parts):
    st = two(); assert [SF.creep(st, k) for k in (1, 2, 3)] == ["a slow push in", "", "a slow pull back"]; assert "SF.creep(st, k)" in __import__("inspect").getsource(CAM.over)
    a, b = (TK.moves(SF.creep(st, k), {"at": [0.5, 0.5], "zoom": 1.0}, 3.0) for k in (1, 3)); assert a[0]["zoom"] == 1.0 < a[-1]["zoom"] and b[0]["zoom"] > b[-1]["zoom"] == 1.0

# ------------------------------------------------------------------ how many
def test_a_drawing_or_a_place_that_finds_no_room_is_known_before_the_first_is_ordered(parts, shop):
    """The list has room for two drawings: what finds none would be missed only when the others are paid."""
    st = two(); assert SF.crowded(st) == [] and SF.homeless(st) == {}; parts.P.MOST = 2; SF._ORDERS.clear(); assert SF.homeless(st) == {3: "the film has no room for the drawing of BAG"} and "2 drawings and 5 places are the most" in SF.crowded(st)[0]
    shop(st); assert row() == {"laid": [1], "fell": {"3": "the film has no room for the drawing of BAG"}} and sorted(bought(shop)) == ["piece_COIN", "piece_YOU"]

def test_a_stage_without_an_empty_place_of_its_own_is_never_laid_on_a_picture_with_people(parts): parts.P.PLACES = 0; st = two(); assert set(SF.homeless(st)) == {1, 3} and "empty place" in SF.homeless(st)[1]

def test_a_jokes_line_is_said_like_telling_a_friend_and_its_tag_leaves_the_words_timings_alone():
    from whatifs import eleven as EL, storyvoice as SV
    assert "friend" in ST.TONES and SV.MARKS["friend"] == "[incredulous, like telling a friend]"
    say = "[incredulous, like telling a friend] For free!"; ts = [{"characters": list(say), "character_start_times_seconds": [i / 10 for i in range(len(say))], "character_end_times_seconds": [(i + 1) / 10 for i in range(len(say))]}]
    words = EL.word_list(ts); assert [w for w, _a, _b in words] == ["For", "free!"]


# ------------------------------------------------------------------ the director writes the stages
@pytest.fixture
def director(asked, setting, parts):
    setting("STORY_DIRECT_ON", "TRUE"); return asked
def directed(stage=A, k=0, **more): x = film(); x["beats"][0]["shots"][k]["stage"] = copy.deepcopy(stage); x.update(more); return x

def test_the_directors_stage_reaches_the_film(director):
    director.say["story_director"] = [directed()]; st = paper(); got, notes = DIR.directed(st, "SH1"); assert got["direct"]["taken"] and SF.live(got) == [1] and 1 not in ST.filmed(got) and any("somersaults" in n for n in notes) and any("1 shots laid from 3 drawings" in n for n in notes) and "stage_notes" not in got
    said = asks(director)[0]; assert '"stage": comes' in "".join(map(str, said)) and "write that movement in plain words" not in "".join(map(str, said))

def test_with_the_switch_off_the_director_is_told_nothing_of_pieces(asked, setting):
    setting("STORY_DIRECT_ON", "TRUE"); asked.say["story_director"] = [film()]; DIR.directed(paper(), "SH1"); said = "".join(map(str, asks(asked)[0])); assert DIR.LAYERS in DIR.DIRECT and "write that movement in plain words" in said and "LOOSE PIECES" not in said and "never more of either" in said and DIR.est() == DIR.EST_INR

def test_a_bad_stage_falls_back_to_a_film_all_the_same(director):
    director.say["story_director"] = [directed({"pieces": [], "do": 7}), directed({"pieces": []})]; got, notes = DIR.directed(paper(), "SH1"); assert got["direct"]["taken"] and SF.live(got) == [] and ST.filmed(got)

def test_a_director_who_uses_no_pieces_and_buys_clips_is_asked_for_them_once(director):
    director.say["story_director"] = [film(), directed()]; got, _n = DIR.directed(paper(), "SH1"); assert len(asks(director)) == 2 and SF.live(got) == [1]
    director.log.clear(); director.say["story_director"] = [film(), {"nothing": 1}]; got, _n = DIR.directed(paper(), "SH2"); assert len(asks(director)) == 2 and got["direct"]["taken"] and SF.live(got) == []      # his first version was whole: a broken second one does not cost it

def test_too_many_drawings_are_said_to_him_once_then_that_stage_goes_and_the_number_stands_in_the_paper(director, parts):
    parts.P.MOST = 1; director.say["story_director"] = [directed(), directed()]; got, notes = DIR.directed(paper(), "SH1"); said = "".join(map(str, asks(director)[1])); assert len(asks(director)) == 2 and "no room for the drawing of COIN" in said and SF.live(got) == [] and got["direct"] == {"of": got["direct"]["of"], "taken": True} and any("has no stage" in n for n in notes)
    parts.P.MOST = 13; SF._ORDERS.clear(); director.log.clear(); director.say["story_director"] = [directed()]; got, _n = DIR.directed(paper(), "SH2"); assert (got["direct"]["orders"], got["direct"]["places"]) == (3, 1) and "13 the most of a film" in "".join(map(str, asks(director)[0]))

def test_his_pieces_may_cost_what_the_storys_clips_cost_and_not_more(director):
    many = copy.deepcopy(A); many["twins"] = [{"id": f"T{i}", "of": "YOU", "only": f"face {i}"} for i in range(30)]; director.say["story_director"] = [directed(many), directed(many)]; got, notes = DIR.directed(paper(), "SH1")
    assert not got["direct"]["taken"] and "cost Rs" in notes[-1] and "drawings of pieces" in notes[-1]


# ------------------------------------------------------------------ the blunt question: it holds nothing
@pytest.fixture
def seen(parts, monkeypatch):
    """A finished film with two laid shots: seen(answers of the blunt question, answers of whom it means) runs SF.watched; seen.laid = what was laid again."""
    st = two(); n = len(ST.shots(st)); pl = {"shots": [{"i": i, "start": 2.0 * i, "end": 2.0 * i + 2, **SF.planned(st, i + 1)} for i in range(n)]}; made = {"path": "film.mp4", "seconds": 2.0 * n}; ok = {"ok": True, "failed": [], "rows": []}; go_ = type("Seen", (), {"laid": [], "asked": 0})()
    def again(st_, new_, *a): go_.laid.append(sorted(new_)); [ST.shots(st_)[k - 1].update(set=s) for k, s in new_.items()]; return dict(made, path="film2.mp4"), lambda: None
    monkeypatch.setattr(SF, "laid_again", again); monkeypatch.setattr(RUN, "file_gate", lambda *a, **k: ok); monkeypatch.setattr(SH, "time_left_min", lambda: None); monkeypatch.setattr(core, "FAKE", True); monkeypatch.setattr(SF, "_keep", lambda *a: None)
    def run(blunt, points, ok=ok):
        def video(*a, **k): go_.asked += 1; x = blunt.pop(0) if blunt else {"broken": []}; return x() if callable(x) else x
        monkeypatch.setattr(M, "ask_video", video); monkeypatch.setattr(M, "ask", lambda *a, **k: points.pop(0) if points else {"faults": []}); return SF.watched(st, made, ok, {"secs": [2.0] * n}, pl, {}, {}, "SHB", "wd")
    go_.run = run; go_.st = st; return go_

def test_what_he_says_is_mended_by_numbers_and_asked_about_again(seen):
    made, gf, left = seen.run([{"broken": [{"second": 0.5, "say": "he hangs in the air"}]}], [{"faults": [{"n": 1, "piece": "YOU", "kind": "floats"}]}]); assert made["path"] == "film2.mp4" and gf["ok"] and left is None and seen.laid == [[1]] and seen.asked == 2 and SF.of(seen.st, 1)["pieces"][0]["y"] == 0.93

@pytest.mark.parametrize("answer", [{"broken": []}, {}, None, {"broken": [{"second": "soon", "say": "bad"}]}, lambda: 1 / 0], ids=["nothing", "empty", "silent", "no second", "broken"])
def test_nothing_named_or_no_answer_leaves_the_film_as_it_is(seen, answer):
    made, gf, left = seen.run([answer], []); assert made["path"] == "film.mp4" and gf["ok"] and left is None and seen.laid == []

def test_what_no_number_mends_is_the_one_paid_mend_and_never_a_hold(seen):
    made, gf, left = seen.run([{"broken": [{"second": 0.5, "say": "he has no foot"}]}], [{"faults": [{"n": 1, "piece": "YOU", "kind": "cut_off"}]}]); assert made["path"] == "film.mp4" and gf["ok"] and list(left["wrong"]) == [("piece", 1)]

def test_at_most_two_passes(seen):
    f = {"broken": [{"second": 0.5, "say": "he hangs"}]}; g = {"broken": [{"second": 4.5, "say": "it hangs"}]}; seen.run([f, g, f, g], [{"faults": [{"n": 1, "piece": "YOU", "kind": "floats"}]}, {"faults": [{"n": 1, "piece": "BAG", "kind": "floats"}]}]); assert seen.laid == [[1], [3]] and seen.asked == 2


def test_a_film_that_stands_still_is_mended_in_the_same_pass_and_refused_only_when_it_still_does(seen, monkeypatch):
    still = {"ok": False, "failed": [("story_film", "nothing moves in 31 per cent of it")], "rows": []}; monkeypatch.setattr(RUN, "judged", lambda *a: {"ok": True, "failed": [], "rows": []})
    from whatifs import filmjudge as FJ
    monkeypatch.setattr(CAM, "moves", lambda p: [(i / 12, 3.0, None) for i in range(1, 200)]); monkeypatch.setattr(FJ, "changes", lambda p: [0.4 if 0.2 < i / 10 < 1.6 else 3.0 for i in range(1, 160)])      # it breathes: by itself something moves, and all the same the picture stands still
    made, gf, _l = seen.run([{"broken": [{"second": 0.5, "say": "he hangs in the air"}]}], [{"faults": [{"n": 1, "piece": "YOU", "kind": "floats"}]}], still); s = SF.of(seen.st, 1)
    assert gf["ok"] and made["path"] == "film2.mp4" and seen.laid == [[1]] and s["pieces"][0]["y"] == 0.93 and [d["do"] for d in s["do"]].count("leans") == 2      # both in one pass
    monkeypatch.setattr(RUN, "judged", lambda *a: still); made, gf, _l = seen.run([], [], still); assert not gf["ok"]

def test_a_film_that_moves_is_given_nothing_more_to_do(seen, monkeypatch): monkeypatch.setattr(CAM, "moves", lambda p: 1 / 0); seen.run([], []); assert seen.laid == []


# ------------------------------------------------------------------ what a public film teaches the next one
def test_the_next_story_is_told_which_moves_stood_where_the_viewers_left(parts, monkeypatch):
    from whatifs.org import learning as LRN
    st = two(); shots = [{"i": 0, "start": 0.0, "end": 2.0, "type": "still", **SF.planned(st, 1)}, {"i": 1, "start": 2.0, "end": 4.0, "type": "kling"}]; units = [{"i": 0, "start": 0.2, "end": 1.8, "text": "You snore."}, {"i": 1, "start": 2.1, "end": 3.0, "text": "It stops."}]
    rec = {}; RUN._line_map(rec, units, {"shots": shots}, "SH1"); assert [r[3] for r in json.loads(rec["line_map"])] == ["2 loose pieces: drops, becomes", "kling"] and shots[0]["type"] == "still"
    core.store().append("Line_Marks", [{"yt_id": f"y{i}", "mark": m, "shot": "2 loose pieces: drops, becomes", "start": 1.0, "end": 2.0, "x": 3, "rate": 0.1, "text": "You snore."} for i, m in enumerate(("lost", "held", "held"))])
    assert "(2 loose pieces: drops, becomes)" in LRN.teach_lines("y0")[0] and "drops: stayed 2, left 1" in SF.told() and "2 loose pieces: stayed 2, left 1" in SF.told()


# ------------------------------------------------------------------ the proof: a story we filmed by hand, once, under its own figure
def test_a_named_proof_story_is_filmed_under_its_own_figure_and_stands_on_no_list(monkeypatch, setting):
    from whatifs import governor as G
    tale = {"title": "What If?"}; monkeypatch.setattr(ST, "proof", lambda t: dict(tale, id=t) if t == "snore" else None)
    assert G.trial_row({"slate": "story:snore"}, True, "snore") and not G.trial_row({"slate": "story:other"}, True, "snore") and not G.trial_row({"slate": "story:snore"}, True) and G.trial_row({"slate": "story:other"}, True) and "snore" not in [x["id"] for x in SHIPPED()]

@pytest.mark.parametrize("figure, goes, tale", [("400 snore", True, "snore"), ("400", True, ""), ("400 nobody", False, ""), ("900 snore", False, "")])
def test_the_command_takes_the_figure_and_the_story(monkeypatch, capsys, setting, figure, goes, tale):
    import sys
    from whatifs import cli
    ran = []; monkeypatch.setattr(ST, "proof", lambda t: {"id": t} if t == "snore" else None); monkeypatch.setattr(SH, "run", lambda **k: ran.append(k) or {"ok": True}); setting("PAUSED", "TRUE"); setting("STORY_ON", "TRUE")
    monkeypatch.setattr(sys, "argv", ["cli", "special", "--kind", "short", "--rehearse", "--own", figure]); cli.main(); assert bool(ran) is goes and (not goes or ran[0]["own"] == 400.0 and ran[0].get("tale", "") == tale)
