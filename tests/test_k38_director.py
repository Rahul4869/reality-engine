"""JOB K38 (2): the flowing film's scene director is the strongest writer, the second reader is its way back, and a film costs at most Rs 90 more. See docs/CURRENT/SYSTEM.md."""
import math
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core, flowplan as FP, governor as G, models as M, paintfilm as PF, paintplan as PP
from tests.test_flowplan_30dec import LINES, Purse, answer, clock_of, film, paper, times_of
from tests.test_k23_month_money import jan      # a fixture
from tests.test_k23_second_pass import doors      # a fixture

LONG = [f"{line[:-1]}, and then the night of day {k} comes." for k in range(5) for line in LINES]      # a film of about 520 seconds and 123 scenes


class Asked(list):
    """A faked director: which role was asked, how hard it might think, how long its answer may be and which scenes it got."""
    def __init__(self, no=(), how=None): super().__init__(); self.no, self.how = tuple(no), how
    def __call__(self, role, prompt, system="", max_tokens=0, step="", **k):
        self.append({"role": role, "effort": list(M.STEP_EFFORT), "think": CW.think(role), "room": max_tokens, "system": system, "prompt": prompt, "step": step,
                     "scenes": prompt[prompt.rindex("\nSCENES\n") + 8:].count("\n{") + 1 if "\nSCENES\n" in prompt else 0})
        if role in self.no:
            if self.how == "unreadable": return {"scenes": "none"}
            raise RuntimeError(f"no Opus today for {role}: its door is shut")
        return answer(prompt.split("\nAGAIN")[0])


def directed(ask, lines=LINES, purse=None):
    clock = clock_of(lines); return FP.direct(paper(lines), times_of(clock), clock, purse or Purse(), ask)


def test_the_cell_names_the_strongest_writer():
    assert core.S("SCENE_DIRECTOR_ROLE") == "story_writer"


def test_the_director_is_the_strongest_mind_at_high_effort_with_its_own_room():
    ask = Asked(); directed(ask); a = ask[0]
    assert [x["role"] for x in ask] == ["story_writer"] and a["effort"] == ["high", "story_writer"] and a["think"] == 24000 and M.STEP_EFFORT == ["", ""]
    assert a["room"] == CW.sized(PP.PAINT_ROLE, PP.SHOTS_INR, a["system"], a["prompt"])      # the answer has the room it had: the dearer mind writes as long a film


def test_the_cell_takes_it_back_to_the_second_reader(setting):
    setting("SCENE_DIRECTOR_ROLE", "story_reader"); ask = Asked(); directed(ask)
    assert [x["role"] for x in ask] == ["story_reader"] and ask[0]["effort"] == ["", ""]


@pytest.mark.parametrize("how", [None, "unreadable"])
def test_the_way_back_when_the_strong_model_does_not_carry_it(how):
    ask = Asked(no=("story_writer",), how=how); made = directed(ask, LONG); n = math.ceil(len(made["scenes"]) / FP.PART)
    roles = [x["role"] for x in ask]
    if how is None: assert roles == ["story_writer"] + ["story_reader"] * n      # it does not answer: it is not asked for the later parts
    else: assert roles == ["story_writer", "story_writer", "story_reader"] * 2 + ["story_reader"] * (n - 2)      # nothing readable twice: that part goes to the reader, the next strong part is still the writer's
    assert len(made["scenes"]) > 90 and len(made["people"]) == 2


def test_the_way_back_when_the_money_does_not_carry_it():
    class Tight(Purse): stop = 80.0      # carries the second reader's part (about Rs 40 at most), not the writer's (about Rs 90)
    ask = Asked(); made = directed(ask, purse=Tight())
    assert [x["role"] for x in ask] == ["story_reader"] and made["scenes"]


def test_without_claudes_money_the_strong_director_is_not_asked(monkeypatch):
    monkeypatch.setattr(G, "opus_allowed", lambda: False); ask = Asked(); directed(ask)
    assert [x["role"] for x in ask] == ["story_reader"]


def test_a_long_film_gives_its_first_half_to_the_strong_director_and_the_rest_to_the_other():
    ask = Asked(); made = directed(ask, LONG); n = len(made["scenes"])
    strong = [x for x in ask if x["role"] == "story_writer"]; rest = [x for x in ask if x["role"] == "story_reader"]
    assert ask[:len(strong)] == strong and strong and rest
    assert abs(sum(x["scenes"] for x in strong) - n / 2) <= 3 and sum(x["scenes"] for x in strong + rest) == n and len(ask) == math.ceil(n / FP.PART)      # no ask more than one director made


def test_the_mend_is_the_strong_directors_too(tmp_path, monkeypatch, setting):
    asked = []
    def ask(role, prompt, step="", **k):
        asked.append(role); d = answer(prompt.split("\nAGAIN")[0])
        if "A viewer has seen" in prompt:
            for s in d["scenes"]: s["goes"][0]["does"] = "The small boy lets go and the whole floor swings back under them."
        return d
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask); PF.prepare(p, script, v, wd); asked.clear()
    assert FP.again(p, script, [0], "nothing moves in it", v, wd) and asked == ["story_writer"]
    setting("SCENE_DIRECTOR_ROLE", "story_reader"); asked.clear(); script["painted"]["shots"][0]["flow"]["goes"] = []
    FP.again(p, script, [0], "nothing moves in it", v, wd); assert asked[0] == "story_reader"


def january(setting, flow=True):
    for k, v in (("PAINTED_ON", "TRUE"), ("PAINT_ALIVE_ON", "TRUE"), ("PAINT_FLOW_ON", "TRUE" if flow else "FALSE"), ("USD_INR", "118.9")): setting(k, v)


def cost_more(setting):
    """(usual, most) rupees a film's director asks cost above the second reader's."""
    setting("SCENE_DIRECTOR_ROLE", "story_reader"); was = (PF.paint_asks_inr(), PF.paint_asks_inr(most=True))
    setting("SCENE_DIRECTOR_ROLE", "story_writer"); return tuple(round(a - b, 2) for a, b in zip((PF.paint_asks_inr(), PF.paint_asks_inr(most=True)), was))


def test_the_estimates_and_the_films_stop_carry_it_and_it_stays_under_rs_90(setting):
    january(setting); usual, most = cost_more(setting)
    assert 30 < usual <= 90 and most > usual
    p = {"id": "X", "seconds": 525.0}; price = CF.price_inr(p); setting("SCENE_DIRECTOR_ROLE", "story_reader"); assert price - CF.price_inr(p) == pytest.approx(most, abs=0.02)
    january(setting, flow=False); assert cost_more(setting) == (0.0, 0.0)      # a film that does not flow has no scene director


def test_januarys_films_still_fit_their_month(doors, monkeypatch, tmp_path):
    """The K23 January through the real doors (stop Rs 1,500, a day at a time), each film dearer by the director's most (Rs 90) and its music at the cap (USD 0.40): still the nine films it makes."""
    from tests import test_k23_second_pass as K
    music = 0.40; inner = K.one_film      # the better painter's about Rs 34 a film is not in it: this count moves on that much on 51467f61 too
    def dearer(doors_, tmp, fid, had):
        K.book(90 + music * 117.9, fid, "the stronger director and the made music")
        p, s, moved = inner(doors_, tmp, fid, had)
        p.update(director_more=90.0, music={"usd": music}); CF._keep(p, doors_.now[0])      # both give way inside a film: the month's keep leaves them out
        return p, s, moved
    monkeypatch.setattr(K, "one_film", dearer)
    made, lost, shorts, wasted, left = K.month_of_films(doors, monkeypatch, tmp_path, 1, 31)
    print(f"January with the director and the music: films {made}, lost {lost}, Shorts {shorts}, left Rs {left}")
    assert made >= 9 and not lost and not wasted and left >= 0


# ------------------------------------------------------------------ K38b: round the newer code's kept answers, and what gives way first
def doubtful(prompt):
    d = answer(prompt.split("\nAGAIN")[0])
    for x in d["scenes"]: x["who"] = ["Nora", "Tim", "Otto"]      # readable, and one question open
    return d


def test_a_readable_answer_of_the_strong_director_stands_and_is_not_paid_again(tmp_path, monkeypatch, setting):
    roles = []
    def ask(role, prompt, step="", **k):
        roles.append(role)
        if len(roles) > 1: return {"scenes": "none"}
        return doubtful(prompt)
    setting("COMIC_FILM_MAX_INR", "1500")      # the live stop (tests/test_january_1jan.py): at January's prices the old default of Rs 450 no longer carries the strong director
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask); PF.prepare(p, script, v, wd)
    assert roles == ["story_writer"] and all("Otto" in x["also"] for x in FP.of(script)["scenes"])      # K83 (1 Jan 2027, his item 1931: no petty second tries): its open name is settled by code; neither it nor the second reader is asked again


def test_what_the_strong_director_was_paid_for_is_never_paid_twice(tmp_path, monkeypatch, setting):
    class Killed(BaseException): pass
    roles, dead = [], [True]
    def ask(role, prompt, step="", **k):
        roles.append(role)
        if role == "story_writer": return {"scenes": "none"}
        if dead[0]: dead[0] = False; raise Killed()      # the job dies while the second reader is asked
        return answer(prompt)
    setting("COMIC_FILM_MAX_INR", "1500")      # the live stop, as above
    p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, ask)
    with pytest.raises(Killed): PF.prepare(p, script, v, wd)
    PF.prepare(p, script, v, wd)
    assert roles == ["story_writer", "story_writer", "story_reader", "story_reader"] and FP.of(script)


def test_the_stronger_director_gives_way_before_any_wait_for_money(tmp_path, monkeypatch, setting):
    roles = []
    def ask(role, prompt, step="", **k): roles.append(role); return answer(prompt)
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, ask); monkeypatch.setattr(FP, "carries", lambda p_, n, asks: False)
    PF.prepare(p, script, v, wd)
    assert p["director_back"] and roles == ["story_reader"] and FP.of(script) and bought and "flow_no" not in script["painted"]


def test_the_made_music_gives_way_before_any_scene(monkeypatch, setting):
    from whatifs import musicmade as MM
    for k, v in (("PAINTED_ON", "TRUE"), ("PAINT_ALIVE_ON", "TRUE"), ("PAINT_FLOW_ON", "TRUE")): setting(k, v)
    monkeypatch.setenv("GEMINI_KEY", "k"); need = []
    monkeypatch.setattr(CF, "_fits", lambda p, inr, after: need.append((inr, CF.rest_inr(p, after))) or True)
    p = {"id": "Y", "seconds": 525.0, "flags": {}}
    def sums():
        del need[:]; FP.carries(p, 112, 90.0); FP.sheets_room(p, 20, 90.0); FP.long_most(p); return list(need)
    on = sums(); music = MM.left_inr(p); setting("FILM_MUSIC_MADE_ON", "FALSE"); off = sums()
    assert music > 0 and on[0][0] - off[0][0] == pytest.approx(music)      # the whole film is weighed with its music, so the director gives way for it
    assert on[1:] == off[1:]      # the paintings and the bought scenes are weighed without it
