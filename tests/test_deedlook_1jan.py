"""The clip judge knows the deed and sees the painting (whatifs/paintalive.py): what he is shown and told, what comes of his word, where the blow's sound goes, which neighbour goes on. No key, no network; everybody here is invented."""
import base64, copy, os

import cv2, numpy as np, pytest

from whatifs import paintalive as PA, paintfilm as PF, takepick as TP
from tests.test_lookfirst_31dec import DEED, Desk, flowing, shot  # noqa: F401
from tests.test_k46_nothing_stands import clip, drawn, known_for, view


class Judge(Desk):
    """The desk of test_lookfirst with a judge whose rows are given: say(question's number, row) -> the row's answer."""
    def __init__(self, wd, say): super().__init__(wd); self.say, self.questions, self.sheets = say, [], []
    def ask(self, system, prompt, images, ep):
        if "\nSCENES\n" in prompt: return super().ask(system, prompt, images, ep)
        self.questions.append(prompt); self.sheets.append([cv2.imdecode(np.frombuffer(base64.b64decode(b), np.uint8), 1) for _m, b in images]); n = prompt.count("| words ") and len(prompt.split("THE DEEDS\n")[1].splitlines())
        return {"rows": [dict({"row": k + 1, "ok": True, "good": 8, "deed": "full", "hit": 5, "goes_on": "both"}, **(self.say(len(self.questions), k + 1) or {})) for k in range(n)]}


SHIPPED, HUNG = PA.DEED_BELIEVED, PA.hung_on


@pytest.fixture(autouse=True)
def believed(monkeypatch): monkeypatch.setattr(PA, "hung_on", lambda painted, lines, want, up=False: [r[1] for r in want]); monkeypatch.setattr(PA, "DEED_BELIEVED", True)      # how it works once a proof says so; as it ships: the next test


def test_as_it_ships_only_his_word_on_the_picture_counts(flowing, monkeypatch):
    monkeypatch.setattr(PA, "DEED_BELIEVED", SHIPPED); assert SHIPPED is False      # a test that says True here needs a proof that says it first
    p, script, wd = flowing(); d = Judge(wd, lambda q, r: {"ok": False, "good": 1, "why": "the lamp is gone"} if (q, r) == (1, 1) else {"deed": "no", "hit": 3, "goes_on": "none"}); known = PA.order(p, script, wd, d.take, d.ask, room=9.0)
    assert "THE DEEDS" in d.questions[0] and len(d.lots) == 2 and [j["key"] for j in d.lots[1]] == [d.lots[0][0]["key"]]      # the question is the proven one; what vanished is made again, a deed he calls undone is not
    assert len(known["views"]) == 8 and all(c["deed"] == "unjudged" and "hit" not in c and "goes_on" not in c for c in known["views"].values())


# ------------------------------------------------------------------ large only where the film hangs on it (1 January 2027: large everywhere cost about Rs 27 more a film)
class Eye(Judge):
    """A judge who answers for every number on his sheets, large or small."""
    def ask(self, system, prompt, images, ep):
        if "\nSCENES\n" in prompt: return super().ask(system, prompt, images, ep)
        self.questions.append(prompt); self.sheets.append([cv2.imdecode(np.frombuffer(base64.b64decode(b), np.uint8), 1) for _m, b in images]); return {"rows": [{"row": k + 1, "ok": k != 2 or len(self.questions) > 1, "good": 8, "why": "the lamp is gone"} for k in range(60)]}


def seen(flowing, monkeypatch, n=8, up=False, strong=6, eye=(), **more):
    from whatifs import takepick as TP
    desk = []; scene = lambda path: next(k + 1 for k, j in enumerate(desk[0].lots[0]) if os.path.basename(path).startswith(j["key"]))      # a clip's file is named by a number made from its scene's name, not by its place in the film
    monkeypatch.setattr(TP, "code", lambda path, kind=None: {"ok": True, "why": ["something painted is gone"] if scene(path) in eye else [], "good_s": 9.0})
    monkeypatch.setattr(PA, "hung_on", HUNG); p, script, wd = flowing([shot(k) for k in range(1, n + 1)]); script["painted"]["early"] = {"strongest": strong}; d = Eye(wd, None); desk.append(d); known = PA.order(p, script, wd, d.take, d.ask, room=9.0, up=up, **more); return d, known


def test_a_film_shows_its_first_and_its_one_great_scene_in_large_and_all_others_small(flowing, monkeypatch):
    d, known = seen(flowing, monkeypatch); q = d.questions[0]; lines = q.split("THE DEEDS\n")[1].splitlines(); high = PA.BIG[1] + 2 * PA.THUMB[1]
    assert q.startswith(PA.ASK_BOTH) and [l.split(":")[0] for l in lines] == ["1", "6"] and [s.shape[0] for s in d.sheets[0]] == [2 * high, 8 * PA.THUMB[1], 4 * PA.THUMB[1]]      # two large on the first sheet, four and two small
    assert len(d.lots) == 2 and [j["key"] for j in d.lots[1]] == [d.lots[0][2]["key"]] and len(known["views"]) == 8      # the third is a small one: his no counts there as before, and only it is made again
    assert "THE DEEDS" not in d.questions[1] and d.questions[1] == PA.ASK_SMALL and len(d.sheets[1]) == 1


def test_the_small_question_is_the_old_one_word_for_word():
    import hashlib
    assert hashlib.sha256(PA.ASK_SMALL.encode()).hexdigest()[:16] == "0c179092bdab1a27" and "On top, large" not in PA.ASK_SMALL      # as it was asked until 1 January 2027
    both = PA.ASK_BOTH; assert "the first is the painting" in both and "Some blocks are larger: on top, large, stand the painting it was made from" in both and both.split(" For each number say")[1] == PA.ASK_FLOW.split(" For each number say")[1]


def test_without_an_early_look_the_great_one_is_the_strongest_hit_after_the_opening():
    shots = [shot(k) for k in range(1, 9)]; shots[6]["hits"] = [{"at": 1}] * 4; want = [("view", f"v{k}", 4.5, (k, 0, {})) for k in range(8)]; assert HUNG({"shots": shots}, [], want) == ["v0", "v6"]
    assert HUNG({"shots": shots, "early": {"strongest": 4}}, [], want) == ["v0", "v3"] and HUNG({"shots": shots}, [], want, True) == [f"v{k}" for k in range(8)] and HUNG({"shots": shots}, [], []) == []


def test_a_clip_the_free_check_wonders_at_takes_one_of_the_free_large_places(flowing, monkeypatch, setting):
    large = lambda d: [l.split(":")[0] for l in d.questions[0].split("THE DEEDS\n")[1].splitlines()]
    d, _k = seen(flowing, monkeypatch, eye=(3, 7)); said = d.questions[0].split("THE DEEDS\n")[1].splitlines(); assert len(said) == 4 and sum("look at this: something painted is gone" in l for l in said) == 2
    setting("PAINT_LARGE_LOOKS", "3"); d, _k = seen(flowing, monkeypatch, eye=(1, 2, 3, 4)); got = large(d); assert len(got) == 3 and {"1", "6"} <= set(got)      # the two the film hangs on keep their places, whoever comes first
    setting("PAINT_LARGE_LOOKS", "0"); d, _k = seen(flowing, monkeypatch, eye=(3,)); assert d.questions[0] == PA.ASK_SMALL


def test_every_scene_of_a_short_is_seen_in_large_up_to_the_cell(flowing, monkeypatch, setting):
    setting("PAINT_LARGE_LOOKS", "5"); d, _k = seen(flowing, monkeypatch, up=True, film=("LONGT", 0, lambda inr: True)); assert [l.split(":")[0] for l in d.questions[0].split("THE DEEDS\n")[1].splitlines()] == ["1", "2", "3", "4", "5"]


def test_the_cell_at_0_is_the_way_it_was(flowing, monkeypatch, setting):
    setting("PAINT_LARGE_LOOKS", "0"); d, _k = seen(flowing, monkeypatch); assert d.questions[0] == PA.ASK_SMALL and [s.shape[0] for s in d.sheets[0]] == [8 * PA.THUMB[1]] * 2


def test_the_large_pictures_cost_a_film_with_its_short_less_than_eight_rupees(setting):
    from whatifs import flowplan as FP
    setting("PAINTED_ON", "TRUE"); setting("PAINT_FLOW_ON", "TRUE"); setting("PAINT_ALIVE_ON", "TRUE"); setting("PAINT_LARGE_LOOKS", "0"); small, one = FP.usual_inr(), PA.looks_inr(1, True); setting("PAINT_LARGE_LOOKS", "12")
    assert 0 < FP.usual_inr() - small < 8 and abs(PA.looks_inr(4, True) - PA.looks_inr(1, True) - 3 * one) < .01      # large ones are paid once a film, not once a question


@pytest.fixture(autouse=True)
def moves(monkeypatch, request):
    """The stand-in of read() says how much moves from picture to picture, as the real one does."""
    if "flowing" not in request.fixturenames: return
    request.getfixturevalue("flowing"); real = PA.read
    def read(path, pics=PA.PICS): PA.LAST.clear(); PA.LAST[path] = (np.full((PA.BIG[1], PA.BIG[0], 3), 200, np.uint8), [1.0] * 108, 24.0); return real(path, pics)
    monkeypatch.setattr(PA, "read", read)


def test_he_is_told_each_deed_and_sees_the_painting_and_the_end_in_double_size(flowing):
    p, script, wd = flowing(); d = Judge(wd, lambda q, r: None); known = PA.order(p, script, wd, d.take, d.ask, room=9.0); q = d.questions[0]; lines = q.split("THE DEEDS\n")[1].splitlines()
    assert q.startswith(PA.ASK_FLOW) and len(lines) == 8 and lines[1] == f"2: the tall woman {DEED} | words before: line 1 | words after: line 3"
    assert "Nora" not in q and "words before" not in lines[0] and "words after" not in lines[7]
    sheet = d.sheets[0][0]; high = PA.BIG[1] + 2 * PA.THUMB[1]; assert len(d.sheets[0]) == 4 and sheet.shape[0] == 2 * high and high == 2 * PA.BIG[1]
    a = sheet[20:PA.BIG[1] - 20, 80:60 + PA.BIG[0] - 20].mean(); b = sheet[high + 20:high + PA.BIG[1] - 20, 80:60 + PA.BIG[0] - 20].mean(); assert abs(a - 20) < 3 and abs(b - 40) < 3 and sheet[20:PA.BIG[1] - 20, 80 + PA.BIG[0]:-20].mean() > 195      # the real paintings of scenes 1 and 2; the clip itself is black here
    c = next(iter(known["views"].values())); assert c["deed"] == "full" and c["goes_on"] == "both" and 0 < c["hit"] < 4.5


def test_a_deed_nobody_answered_for_is_written_down_as_unjudged(flowing):
    p, script, wd = flowing(); d = Judge(wd, lambda q, r: {"deed": None, "hit": None, "goes_on": None}); known = PA.order(p, script, wd, d.take, d.ask, room=9.0)
    assert len(known["views"]) == 8 and {c["deed"] for c in known["views"].values()} == {"unjudged"} and not any("hit" in c or "goes_on" in c for c in known["views"].values()) and len(d.lots) == 1


def test_a_hardly_seen_deed_alone_opens_no_second_start_and_its_clip_stays(flowing):
    p, script, wd = flowing(); d = Judge(wd, lambda q, r: {"deed": "no"} if r in (2, 3) else None); known = PA.order(p, script, wd, d.take, d.ask, room=9.0)
    assert len(d.lots) == 1 and len(known["views"]) == 8 and sorted(c["deed"] for c in known["views"].values()) == ["full"] * 6 + ["no"] * 2


@pytest.mark.parametrize("second,stays", [({"deed": "full"}, "full"), ({"deed": "weak"}, "weak"), ({"ok": False, "why": "it melts"}, "weak")])
def test_it_goes_along_once_when_a_broken_one_is_made_again_and_the_better_stays(flowing, second, stays):
    p, script, wd = flowing(); weak = (2, 3, 4)
    def say(q, r): return ({"ok": False, "good": 1, "why": "a face melts"} if r == 1 else {"deed": "weak"} if r in weak else None) if q == 1 else (None if r == 1 else second)
    d = Judge(wd, say); known = PA.order(p, script, wd, d.take, d.ask, room=9.0)
    assert len(d.lots) == 2 and len(d.lots[1]) == 1 + PA.WEAK_MOST and len(known["views"]) == 8      # the broken one first, two of the three weak ones with it, once
    assert d.lots[1][0]["key"] == d.lots[0][0]["key"] and all(j["words"] != next(o["words"] for o in d.lots[0] if o["key"] == j["key"]) for j in d.lots[1])      # told another way
    assert sorted(c["deed"] for c in known["views"].values()).count(stays) >= PA.WEAK_MOST and "refused" not in known


def test_where_the_money_does_not_carry_both_only_the_broken_one_is_made_again(flowing, monkeypatch):
    p, script, wd = flowing(); real = PA._room; monkeypatch.setattr(PA, "_room", lambda jobs, room: len(jobs) not in (2, 3) and real(jobs, room))
    d = Judge(wd, lambda q, r: ({"ok": False, "good": 1, "why": "a face melts"} if r == 1 else {"deed": "weak"} if r in (2, 3) else None) if q == 1 else None); PA.order(p, script, wd, d.take, d.ask, room=9.0)
    assert len(d.lots) == 2 and len(d.lots[1]) == 1


def test_what_code_is_sure_of_never_reaches_him_and_what_it_doubts_is_pointed_out(flowing, monkeypatch):
    p, script, wd = flowing(); seen = []
    def code(path, kind): seen.append(kind["words"]); return {"ok": len(seen) != 1, "why": ["letters"] if len(seen) == 1 else ["something painted seems gone from 0.8 s (left)"] if len(seen) == 2 else [], "good_s": 1.0}
    monkeypatch.setattr(TP, "code", code); d = Judge(wd, lambda q, r: None); known = PA.order(p, script, wd, d.take, d.ask, room=9.0); lines = d.questions[0].split("THE DEEDS\n")[1].splitlines()
    assert len(lines) == 7 and lines[0].endswith("| look at this: something painted seems gone from 0.8 s (left)") and "look at this" not in lines[1] and DEED in seen[0]
    assert len(d.lots) == 2 and [j["key"] for j in d.lots[1]] == [d.lots[0][0]["key"]] and len(known["views"]) == 8      # the first one was made again


def test_who_stood_up_unordered_is_told_to_stay_seated():
    assert PA.seen_of("somebody stands up", 2) == ["Whoever sits stays seated to the last picture."] and "painting it was made from" in PA.ASK_FLOW and "the first is the painting" not in PA.ASK_FLOW


# ------------------------------------------------------------------ the blow
def test_the_strike_is_found_between_the_pictures_he_names():
    step = [1.0] * 120; step[52:55] = [9.0] * 3
    assert PA.strike(4, 8, step, 24) == pytest.approx(54 / 24, abs=.05) and abs(PA.strike(8, 8, step, 24) - 5.0) < .4 and PA.strike(1, 8, step, 24) < .4


def _film(hit=2.0, at=1.4, **line):
    plans = [view(0, 4.0), view(1, 4.0)]; known = known_for(plans, (0, 1)); c = list(known["views"].values()); c[1]["hit"] = hit; PA.lay(plans, known)
    return {"lines": [{"say": "a"}, {"say": "b", **line}], "painted": {"plans": plans, "shots": [{"lines": [1], "t0": 0.0, "t1": 4.0, "hits": []}, {"lines": [2], "t0": 4.0, "t1": 8.0, "hits": [{"t": 4.0 + at, "what": "door_slam"}, {"t": 7.5, "what": "glass"}]}]}}


def test_the_blow_sounds_when_it_strikes_in_the_picture():
    assert PF.hits(_film()) == [(6.0, "door_slam"), (7.5, "glass")]
    assert PF.hits(_film(hit=1.43)) == [(5.4, "door_slam"), (7.5, "glass")] and PF.hits(_film(hit=3.9)) == [(5.4, "door_slam"), (7.5, "glass")]      # near enough; too far to be the same deed
    assert PF.hits(_film(climax=1))[0] == (5.4, "door_slam") == PF.hits(_film(moment=1))[0]      # the silence before the great blow is measured from its word
    s = _film(); s["painted"]["plans"][1]["layers"][0]["film"].update(skip=0.5, speed=0.8); assert PF.hits(s)[0] == (6.0, "door_slam")      # 2.0 / 0.8 - 0.5: as the clip is played


# ------------------------------------------------------------------ the neighbour
def _three(before, after):
    plans = [view(0, 2.0), view(1, 2.0), view(2, 2.0)]; known = known_for(plans, (0, 2)); a, c = known["views"].values()
    if before: a["goes_on"] = before
    if after: c["goes_on"] = after
    PA.lay(plans, known); assert PA.cover(plans, known) == 0; return [p for _s, p, _a, _b in drawn(plans)]


def test_the_neighbour_that_fits_the_words_goes_on():
    one, two = "fields/alive_v0.mp4", "fields/alive_v2.mp4"
    assert _three("", "") == [one, one, two] == _three("after", "none") == _three("both", "both")
    assert _three("none", "before") == [one, two, two] == _three("before", "both")
    assert set(_three("none", "none")) == {one, two}      # no one fits: nothing stands all the same
