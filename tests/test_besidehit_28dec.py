"""THE BESIDE HIT (28 Dec 2026, seen without names since 1 Jan 2027): our opening and our highest moment beside a real hit of the film's own kind, one look a film, its findings in the stranger's one mend round, a note and a lesson, never a hold."""
import time_machine
import copy, json, os
import pytest
from whatifs import core, models as M, comicfilm as CF, comicwrite as CW, paintfilm as PF, viewer as VW
from whatifs import besidehit as BH


def _rows_script(n=2, secs=4.0, light="night"):
    words, clock_lines, rows = [], [], []
    for i in range(n):
        first = len(words)
        for j in range(int(secs * 2)):
            words.append({"w": f"word{j}", "t0": i * secs + j * 0.5, "t1": i * secs + (j + 1) * 0.5})
        clock_lines.append({"first": first, "last": len(words) - 1, "who": "hero"})
        rows.append({"line": i, "word": 0, "kind": "scene", "place": "kitchen", "set": "kitchen", "light": light,
                     "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
                     "who": [{"person": "hero", "action": "talk", "face": "calm"}, {"person": "Nina", "action": "listen", "face": "calm"}],
                     "things": [{"what": "kettle"}], "insert": None, "beats": [], "wants": "he wants tea", "sound": ""})
    return ({"drawer": "stage", "rows": rows, "lines": [{"say": "one two three four", "who": "hero", "place": "kitchen"} for _ in rows],
             "paper": {}, "rooms": [{"place": "kitchen", "set": "kitchen"}]},
            {"seconds": n * secs, "clock": {"words": words, "lines": clock_lines}, "units": []})


def _watch(channel, vid, title, views, published, length_s=480):
    return {"ts": published, "ring": "small", "channel": f"@{channel}", "channel_id": "UC" + channel.ljust(22, "x"),
            "video_id": vid, "title": title, "length_s": length_s, "age_d": 1, "views": views, "published": published,
            "purged": "", "mark": ""}


EVE, NEW = "2026-12-31T08:00:00Z", "2027-01-01T08:00:00Z"      # Google's prices step on 1 January 2027 (googleprices.STEP): each test below proves both days


@pytest.mark.parametrize("day, most", [(EVE, 4.0), (NEW, 4.0)])      # never more than Rs 4 a film, also at the price of 1 January: only the seconds that are looked at are counted, no longer three times as many
def test_the_cell_ships_false_and_the_dearest_look_has_its_most_on_both_days(setting, day, most):
    with time_machine.travel(day, tick=True): _cell_and_price(setting, most)


def _cell_and_price(setting, most):
    assert core.DEFAULTS["BESIDE_HIT_ON"][0] == "FALSE"      # 2 Jan 2027: fewer paid looks at a finished film
    setting("BESIDE_HIT_ON", "FALSE"); assert not BH.on()
    setting("BESIDE_HIT_ON", "TRUE"); assert BH.on()
    i, o = M._flash_cells(); seen = 2 * BH.OPEN_S + BH.PEAK_S + BH.HIT_PEAK_S
    usd = (seen * core.S("STRANGER_VIDEO_TOK_S", float) * i + BH.MAX_TOKENS * o) / 1e6
    assert usd * core.S("USD_INR", float) < BH.inr() < most      # every second of both films, the whole answer and the words


def test_the_hit_is_the_freshest_long_hit_inside_its_own_channels_usual_not_raw_views(setting):
    core.store().append("Small_Watch", [_watch("alpha", f"a{k}", "A long film", 250_000 if k else 900_000, f"2026-12-{27 - k:02d}") for k in range(5)]
                        + [_watch("beta", f"b{k}", "Another long film", 80_000 if k else 400_000, f"2026-12-{18 - k:02d}") for k in range(5)])
    hit = BH.hit(now=core.parse_iso("2026-12-28T00:00:00Z"))
    assert hit and hit["video_id"] == "b0" and hit["link"] == "https://www.youtube.com/watch?v=b0", hit


HIT = {"video_id": "hit12345678", "title": "Maya's Moving Castle", "link": "https://www.youtube.com/watch?v=hit12345678", "length_s": 400, "same": "kind"}
EVEN = {"better": "even", "weak_from": None, "weak_to": None, "loses_in": "", "instead": ""}


def _ours(fid): return BH.places(fid), "B" if BH.places(fid) == "A" else "A"


def _answer(fid, start=None, highest=None, first=None):
    """An answer in which the hit is the better one wherever a dict is given."""
    mine, his = _ours(fid)
    return {"start": dict(EVEN, better=his, **start) if start else EVEN, "highest": dict(EVEN, better=his, **highest) if highest else EVEN,
            "first_frame": {mine: first or {"strange": True, "better_s": None}, his: {"strange": True, "better_s": None}}}


@pytest.fixture
def held(tmp_path, monkeypatch):
    """A finished film of 60 seconds, its highest moment at 50, beside one hit; the look is a stand-in."""
    script, v = _rows_script(15); script["viewer_strongest"] = [50.0]; (tmp_path / "film.mp4").write_bytes(b"0" * 32)
    monkeypatch.setattr(BH, "hit", lambda *a, **k: dict(HIT)); monkeypatch.setattr(BH, "_clip", lambda film_, parts, out: str(film_))
    class H:
        calls, paid, answer = [], [], None
        def go(self, fid, room=True, answer=None):
            self.p = {"id": fid, "title": "t", "plan": {}, "flags": {}, "eye": {"seen": {}}}; self.script = copy.deepcopy(script)
            def ask(system, prompt, parts, video, ep): self.calls.append((system, prompt, parts, video)); return answer
            return BH.look(self.p, self.script, v, str(tmp_path), room=lambda need, what: self.paid.append(need) or room, ask=ask)
    h = H(); h.calls, h.paid = [], []; return h


def test_the_switch_alone_lets_the_hit_be_seen_and_the_repeating_judges_do_not_silence_it(setting):
    setting("REPEAT_JUDGES_ON", "FALSE"); assert BH.on()      # until 1 Jan 2027 no film of ours was ever held beside a real hit


def test_two_films_without_names_go_out_and_ours_stands_in_either_place(held):
    for fid in ("BH1", "BH2", "BH3", "BH4", "BH5", "BH6"): held.go(fid, answer=_answer(fid))
    places = set()
    for (system, prompt, parts, video), fid in zip(held.calls, ("BH1", "BH2", "BH3", "BH4", "BH5", "BH6")):
        kinds = ["ours" if "inlineData" in x else "hit" if "fileData" in x else x["text"][:7] for x in parts]
        assert kinds in (["FILM A:", "ours", "FILM B:", "hit", "hit", "Of each"], ["FILM A:", "hit", "hit", "FILM B:", "ours", "Of each"]) and (kinds[1] == "ours") == (BH.places(fid) == "A")
        places.add(kinds[1]); assert "OUR" not in prompt and "Maya" not in json.dumps(prompt + system) and video[2] == "low"
    assert places == {"ours", "hit"} and all(0 < n <= 4.0 for n in held.paid)


def test_a_standing_picture_in_the_first_five_seconds_is_named_there_and_goes_into_the_one_mend_round(held):
    got = held.go("BH1", answer=_answer("BH1", {"weak_from": 0, "weak_to": 5, "loses_in": "speed of change", "instead": "he jumps from the roof"}))
    assert [(m["second"], m["kind"], m["instead"]) for m in got] == [(2.5, "picture", "he jumps from the roof")] and "speed of change" in got[0]["wrong"]
    rec = held.script["beside_hit"]; assert rec["start"] == "hit" and rec["highest"] == "even" and rec["link"] == HIT["link"] and not held.p.get("unjudged")
    assert any("BESIDE HIT" in str(r.get("lesson")) for r in core.store().rows("Lessons"))


def test_two_equal_films_give_no_fault(held):
    assert held.go("BH1", answer=_answer("BH1")) == [] and held.script["beside_hit"]["start"] == "even" and held.script["beside_hit"]["words"] == []


def test_where_ours_is_the_better_one_nothing_is_mended(held):
    mine, _ = _ours("BH1"); a = _answer("BH1"); a["start"] = {"better": mine, "weak_from": 3, "weak_to": 6, "loses_in": "face", "instead": "a face"}
    assert held.go("BH1", answer=a) == [] and held.script["beside_hit"]["start"] == "ours"      # those seconds are the hit's


def test_the_highest_moment_is_named_in_the_films_own_seconds(held):
    got = held.go("BH1", answer=_answer("BH1", highest={"weak_from": 42, "weak_to": 46, "loses_in": "size on screen", "instead": "his fist fills it"}))
    assert got[0]["second"] == 50.0      # the small piece is 40 seconds of opening and then second 46 to 54 of the film: its 42 to 46 are 48 to 52
    again = held.go("BH2", answer=_answer("BH2", highest={"weak_from": 2, "weak_to": 6, "loses_in": "size on screen", "instead": "his fist fills it"}))
    assert again[0]["second"] == 50.0      # counted from that piece's own beginning


def test_a_first_picture_that_asks_nothing_is_told_which_one_should_stand_there(held):
    got = held.go("BH1", answer=_answer("BH1", first={"strange": "false", "better_s": "7"}))
    assert got[0]["second"] == 0.0 and got[0]["wrong"] == BH.ASKS_NOTHING and "second 7" in got[0]["instead"]
    for k, first in enumerate(({"strange": True, "better_s": 7}, {"strange": False, "better_s": 30}, {"strange": False, "better_s": None}, "x")): assert held.go(f"BQ{k}", answer=_answer(f"BQ{k}", first=first)) == [], first


def test_nothing_of_the_hit_gets_into_our_film(held):
    got = held.go("BH1", answer=_answer("BH1", {"weak_from": 1, "weak_to": 4, "loses_in": "face", "instead": "Maya's face near the lens"}))
    assert len(got) == 1 and got[0]["instead"] == "" and "Maya" not in json.dumps(got) + json.dumps(held.script["beside_hit"])


def test_what_loses_in_sound_alone_is_written_down_and_no_picture_is_bought_for_it(held):
    assert held.go("BH1", answer=_answer("BH1", {"weak_from": 1, "weak_to": 4, "loses_in": "sound", "instead": "a blow"})) == [] and held.script["beside_hit"]["start"] == "hit" and held.script["beside_hit"]["words"]


@pytest.mark.parametrize("bad", [None, {}, {"start": {"better": "C"}, "highest": EVEN}, "no", {"start": EVEN}])
def test_no_answer_never_counts_as_good_and_never_holds(held, bad):
    assert held.go("BH1", answer=bad) == [] and "beside_hit" not in held.script and held.p["unjudged"]["beside a hit"]


def test_no_money_and_no_hit_are_written_on_the_film(held, monkeypatch):
    assert held.go("BH1", room=False) == [] and not held.calls and held.p["unjudged"] and held.p["left_out"] == ["beside-hit look"]
    monkeypatch.setattr(BH, "hit", lambda *a, **k: None); assert held.go("BH2") == [] and "no long hit" in held.p["unjudged"]["beside a hit"] and not held.calls


def test_it_is_asked_once_a_film_and_keeps_no_money_afterwards(held):
    held.go("BH1", answer=_answer("BH1")); assert BH.look(held.p, held.script, {}, ".") == [] and len(held.calls) == 1 and BH.still_inr(held.p) == 0 and BH.still_inr({"id": "x"}) == BH.inr()


def test_a_large_film_is_looked_at_by_its_small_copy_which_is_made_smaller_once(held, tmp_path, monkeypatch):
    def sized(n):
        with open(tmp_path / f"c{n}.mp4", "wb") as fh: fh.truncate(n * 1024 * 1024)
        return str(tmp_path / f"c{n}.mp4")
    again = []; monkeypatch.setattr(BH, "_clip", lambda film_, parts, out: sized(6)); held.go("BH1", answer=_answer("BH1")); assert len(held.calls) == 1
    monkeypatch.setattr(BH, "_clip", lambda film_, parts, out: sized(16)); monkeypatch.setattr(BH, "_smaller", lambda clip, out: again.append(clip) or clip)
    held.go("BH2"); assert len(again) == 1 and len(held.calls) == 1 and held.p["unjudged"]


def _long(vid, title, views=400_000, **k): return dict(_watch("c" + vid, vid, title, views, "2026-12-20"), usual=40_000, multiple=views / 40_000, **k)


def test_the_hit_is_the_idea_s_own_source_else_one_of_its_kind_else_the_best_and_never_ours():
    now = core.parse_iso("2026-12-28T00:00:00Z")
    core.store().append("Small_Watch", [_long("big1", "A very big film", 900_000), _long("lov1", "The girlfriend who never was"), _long("src1", "The long way home", 300_000)])
    assert BH.hit(now)["video_id"] == "big1" and BH.hit(now, "LOVE")["video_id"] == "lov1" and BH.hit(now, "LOVE")["same"] == "kind"
    assert BH.hit(now, "LOVE", "src1")["video_id"] == "src1" and BH.hit(now, "THRONE")["video_id"] == "big1" and BH.hit(now, "THRONE")["same"] == ""
    core.store().append("Specials", [{"id": "X", "yt_id": "big1"}]); assert BH.hit(now)["video_id"] != "big1"


def test_every_kind_of_ours_has_its_words():
    from whatifs import tellkind as TK
    assert set(BH.KIND_RX) == set(TK.blocks())


def test_what_is_grave_or_makes_him_leave_is_mended_first_then_what_the_hit_shows():
    from whatifs import eyemend as EYE
    grave = {"second": 30.0, "kind": "picture", "wrong": next(iter(__import__("whatifs.comiccheck", fromlist=["x"]).GRAVE_WRONG)), "instead": ""}; leaves = {"second": 9.0, "kind": "picture", "wrong": EYE.LEAVES, "instead": ""}
    small = {"second": 20.0, "kind": "picture", "wrong": "looks cheap", "instead": ""}; mine = [{"second": 2.5, "kind": "picture", "wrong": "w", "instead": ""}, {"second": 9.4, "kind": "picture", "wrong": "w", "instead": ""}]
    assert BH.with_others([grave, leaves, small], mine) == [grave, leaves, mine[0], small]      # the same second is mended once
