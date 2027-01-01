"""The script supervisor's short answer (1 Jan 2027): only scenes with a finding are written down, how far he looked is said, and an answer that is cut off is never lost whole. Offline, made-up stories only."""
import json, types
import pytest
from whatifs import comicwrite as CW, flowplan as FP, models as M, scenerules as SR, supervisor as SUP
from tests import test_k52_31dec as TK
from tests.test_k52_31dec import BOOK, DIRECTED, MENDS

SHORT = {"deeds": list(range(1, 9)), "greatest": [4, 7, 8], "mends": [dict(m, book=BOOK[str(m["n"])]) for m in MENDS], "seen": [1, 8]}
TEXT = json.dumps(SHORT)
CUT = TEXT[:TEXT.index('"fault": "the place jumps"') + 30]      # scenes 3, 4 and 5 came whole, the entry of scene 6 is cut


class Seller(TK.Desk):
    """What the supervisor is asked, one answer after the other; a text is one the seller cut at its token limit, and each asking has its price."""
    def __init__(self, *answers, inr=4.0): super().__init__(); self.answers, self.inr, self.most = list(answers), inr, []
    def __call__(self, role, prompt, system="", max_tokens=0, step="", most_inr=None, **k):
        if step != SUP.STEP: return super().__call__(role, prompt, system, max_tokens, step, **k)
        self.most.append(most_inr); self.answer = self.answers.pop(0) if self.answers else pytest.fail("asked once too often")
        if isinstance(self.answer, str): e = RuntimeError("all models failed"); e.text = self.answer; self.answer = e
        M._note_call("gemini", "gem_flash", "m", self.inr / SUP.S("USD_INR", float))
        return super().__call__(role, prompt, system, max_tokens, step, **k)


def scenes_of(prompt): return [json.loads(x)["n"] for x in prompt[prompt.rindex("\nSCENES\n"):].splitlines() if x.startswith("{")]


# ------------------------------------------------------------------ 1. short
def test_the_order_asks_for_findings_only_and_for_how_far_he_looked(setting):
    setting("SCENE_RULES_ON", "TRUE"); text = SUP.order()
    assert "no word for a scene that holds" in SUP.ORDER and '"seen"' in SUP.ORDER and '"book": {"1"' not in text and '"facts"' not in text and "one entry for each scene" not in text and text.isascii()


def test_a_film_of_a_hundred_and_twelve_scenes_answers_in_under_seven_thousand_tokens(setting):
    setting("SCENE_RULES_ON", "TRUE"); long = max(SHORT["mends"], key=lambda m: len(json.dumps(m)))
    fact = {"n": 100, "deed": "tears the last page out of it", "thing": "the black book", "hour": "night", "danger": 2}
    answer = {"greatest": [30, 80, 110], "turns": [{"n": 80, "on": "suddenly", "hides": "the second door behind the shelf"}] * 3, "deeds": list(range(1, 113)), "mends": [dict(long, n=100 + k) if k % 3 == 0 else fact for k in range(112) if k % 3 != 2], "seen": [1, 112]}
    tokens = len(json.dumps(answer)) / 3.5      # every third scene mended whole, every third with facts: more than a weak film needs
    room = SUP.answer_room(SUP.order(), "x" * 112 * 600, 112); assert room <= 7000, room
    assert tokens < 7000 and len(json.dumps({**answer, "mends": [m for m in answer["mends"] if "first" in m][:25] + [fact] * 25})) / 3.5 < room, (tokens, room)


def test_the_short_answer_mends_as_the_long_one_did(tmp_path, monkeypatch, setting, capsys):
    desk = Seller(SHORT); _p, got, S_, _b = TK.made(tmp_path, monkeypatch, setting, desk); kept = got["painted"]["supervisor"]
    assert "hangs from his hand" in S_[3]["first"] and "5 mended" in capsys.readouterr().out and desk.most == [SUP.MOST_INR - SUP.LATER_INR]
    assert {n for n in S_ if "book" in S_[n]} == {3, 4, 5, 6, 8} and S_[3]["book"] == BOOK["3"] and kept["seen"] == 8 and kept["unread"] == []


def test_facts_stand_in_the_entries_and_a_deed_that_is_shown_keeps_its_painting():
    got = SR.read({"deeds": [1, 3, "x"], "mends": [{"n": 2, "deed": "cuts the rope", "thing": "the rope"}, {"n": 4, "first": "..."}], "greatest": [3]})
    assert got["facts"] == {"2": {"deed": "cuts the rope", "thing": "the rope"}} and got["told"] == [1, 3] and got["greatest"] == [3]
    from tests.test_scenerules_1jan import story
    made, rows, clock = story(); out, notes = SR.settle(made, got, rows, clock); assert out["scenes"][0]["own"] is True and "own" not in made["scenes"][0]


# ------------------------------------------------------------------ 2. never a whole answer lost
def test_a_cut_answer_counts_and_the_scenes_after_its_last_one_are_asked_again(tmp_path, monkeypatch, setting, capsys):
    rest = {"deeds": [7], "mends": [dict(m, book=BOOK[str(m["n"])]) for m in MENDS if m["n"] > 5] + [{"n": 3, "first": "An old scene told again, which nobody asked for."}], "seen": [6, 8]}
    desk = Seller(CUT, rest); _p, got, S_, _b = TK.made(tmp_path, monkeypatch, setting, desk); kept = got["painted"]["supervisor"]
    assert "hangs from his hand" in S_[3]["first"] and S_[5]["worn"]["Bruno"] == TK.SNAPPED and S_[6]["place"].startswith("high over") and "holds the loaf out" in S_[8]["first"] and "5 mended" in capsys.readouterr().out
    assert desk.most == [pytest.approx(11.0), pytest.approx(10.0)] and kept["seen"] == 8 and kept["unread"] == []      # 14 less the 4 that were paid
    q = desk.asks[1]["prompt"]; assert scenes_of(q) == [4, 5, 6, 7, 8] and "Look only at scenes 6 to 8" in q and f"Bruno: the round-headed broad man in the white apron. Wears at first: {TK.SNAPPED}." in q      # his mend of scene 5 stands in it


def test_silence_is_no_pass_the_scenes_he_did_not_look_at_are_asked(tmp_path, monkeypatch, setting):
    desk = Seller({**SHORT, "mends": SHORT["mends"][:2], "seen": [1, 4]}, {"mends": [], "seen": [5, 8]}); _p, got, _S, _b = TK.made(tmp_path, monkeypatch, setting, desk)
    assert scenes_of(desk.asks[1]["prompt"]) == [3, 4, 5, 6, 7, 8] and got["painted"]["supervisor"]["unread"] == []


@pytest.mark.parametrize("second", [None, "", {"mends": [], "seen": [6, 7]}])
def test_what_nobody_looked_at_is_named_on_the_film_and_it_goes_on(tmp_path, monkeypatch, setting, capsys, second):
    desk = Seller(CUT, *([] if second is None else [second]), inr=13.0 if second is None else 4.0)      # None: the first asking left no money for another
    _p, got, S_, bought = TK.made(tmp_path, monkeypatch, setting, desk, ) if second is not None else _poor(tmp_path, monkeypatch, setting, desk); kept = got["painted"]["supervisor"]
    assert len(desk.most) == (1 if second is None else 2) and kept["unread"] == ([8] if isinstance(second, dict) else [6, 7, 8]) and "hangs from his hand" in S_[3]["first"] and S_[8]["first"] == DIRECTED[7]["first"] and bought and got["painted"]["sheets"]
    out = capsys.readouterr().out; assert f"not at scenes {kept['unread'][0]} to 8: these stand unjudged" in out


def _poor(tmp_path, monkeypatch, setting, desk):
    was = SUP.answer_room; monkeypatch.setattr(SUP, "answer_room", lambda system, prompt, scenes, most=None: 0 if most is not None and most < 4 else was(system, prompt, scenes, most))
    return TK.made(tmp_path, monkeypatch, setting, desk)


def test_both_askings_together_stay_inside_the_one_sum(setting):
    """112 long scenes at the prices of January 2027: the first asking and the one after it, each at its very highest price."""
    prompt = "x" * 112 * 600; pin, pout, _ = M._gem_prices("gem_flash", M.model("gem_flash")); dollar = SUP.S("USD_INR", float)
    def dear(text, most): return ((len(SUP.order()) + len(text)) / SUP.LETTERS + M.FRAME_TOK) * pin / 1e6 * dollar + M.room_within("g", "gem_flash", SUP.order(), text, most, letters=SUP.LETTERS) * pout / 1e6 * dollar
    first = dear(prompt, SUP.MOST_INR - SUP.LATER_INR); rest = "x" * 30 * 600; assert SUP.answer_room(SUP.order(), rest, 30, SUP.MOST_INR - first) > 0 and first + dear(rest, SUP.MOST_INR - first) <= SUP.MOST_INR + .01


def test_a_thought_that_took_all_the_room_leaves_the_nearest_half_to_be_asked(tmp_path, monkeypatch, setting):
    class Thought(Seller):
        def __call__(self, role, prompt, system="", max_tokens=0, step="", most_inr=None, **k):
            try: return super().__call__(role, prompt, system, max_tokens, step, most_inr=most_inr, **k)
            except RuntimeError as e: e.cut = True; raise
    was = SUP.answer_room; monkeypatch.setattr(SUP, "answer_room", lambda system, prompt, scenes, most=None: 0 if most is not None and scenes > 4 else was(system, prompt, scenes, most))
    desk = Thought("", {"mends": [dict(MENDS[0], book=BOOK["3"])], "seen": [1, 4]}); _p, got, S_, _b = TK.made(tmp_path, monkeypatch, setting, desk)
    assert scenes_of(desk.asks[1]["prompt"]) == [1, 2, 3, 4] and "hangs from his hand" in S_[3]["first"] and got["painted"]["supervisor"]["unread"] == [5, 6, 7, 8]


def test_a_second_job_asks_nobody_again(tmp_path, monkeypatch, setting):
    desk = Seller(CUT, ""); p, script, v, wd, _b = TK.film(tmp_path, monkeypatch, setting, desk); got = TK.PF.prepare(p, script, v, wd); assert len(desk.most) == 2
    kept = json.load(open(f"{wd}/script.json")); made = {"people": TK.PEOPLE, "scenes": []}; monkeypatch.setattr(SUP, "_sign", lambda m: kept["painted"]["supervisor"]["told"]); monkeypatch.setattr(SUP, "apply", lambda m, *a: (m, [], []))
    assert SUP.supervise(p, kept, wd, made, [], None, desk) is made and len(desk.most) == 2


# ------------------------------------------------------------------ the seller's cut reaches him
def test_a_cut_keeps_its_text_and_no_word_of_it_is_in_the_message(monkeypatch):
    monkeypatch.setattr(M, "FAKE", False)
    for boom in (M.Truncated("cut at 900 tokens", CUT), None):
        def gemini(*a, **k):
            if boom: raise boom
            return "{not clean " + CUT
        monkeypatch.setattr(M, "_gemini", gemini); monkeypatch.setattr(M, "haiku_repair", lambda *a, **k: pytest.fail("never repaired for more money"))
        from whatifs import governor as G
        monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False)
        with pytest.raises(RuntimeError) as e: M.ask(SUP.ROLE, "s", "p", max_tokens=500, most_inr=11.0, letters=3, episode="E1")
        assert CUT in e.value.text and "kite" not in str(e.value) and "kite" not in repr(e.value)


def test_what_can_be_read_of_a_cut_answer():
    got = SUP.part_of(CUT); assert [m["n"] for m in got["mends"]] == [3, 4, 5] and got["greatest"] == [4, 7, 8] and "seen" not in got and SUP.looked(got, 8) == 5
    assert SUP.part_of("") is None and SUP.part_of("no json") is None and SUP.part_of('{"deeds": [1, 2') is None and SUP.part_of('```json\n{"mends": [{"n": 1, "fi')["mends"] == [] and SUP.looked({"mends": []}, 8) == 0 and SUP.looked({"mends": [], "seen": [1, 99]}, 8) == 8
