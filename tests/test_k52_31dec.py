"""K52 (31 Dec 2026): the script supervisor reads all scenes of a flowing film before any is painted, and mends what does not hold together. Offline, made-up stories only."""
import copy, datetime as dt, json, os, re
import numpy as np, pytest
from whatifs import comicfilm as CF, comicidea as CI, comicwrite as CW, core, decided as DEC, flowplan as FP, models as M, paintalive as PA, paintfilm as PF, paintplan as PP, publish as PUB, sellers as SL, supervisor as SUP
from tests.test_flowplan_30dec import clock_of

LINES = ["Mira trades her red kite for one warm loaf.", "A hard wind takes it; the apron strap snaps.",
         "He catches her hand and up they both go.", "Higher than the church bell they swing and hold.",
         "Her fingers begin to slip on the wet string.", "The clock tower passes right under their kicking feet.",
         "Then Oto swings his long ladder out to them.", "She climbs down and gives him back his loaf."]
PLACES = ["stall", "market", "roofs", "bell", "string", "tower", "window", "square"]
PEOPLE = [{"name": "Mira", "called": "the small girl in the yellow coat", "look": "nine years old, short black hair", "clothes": "a long closed yellow coat, blue trousers, brown boots", "child": True},
          {"name": "Bruno", "called": "the broad man in the white apron", "look": "about fifty, broad, bald, grey moustache", "clothes": "a white apron with two straps over a brown shirt, dark trousers"},
          {"name": "Oto", "called": "the thin old man in the blue cap", "look": "seventy, thin, white beard", "clothes": "a long blue coat and a blue cap"}]
MARKET = "the market square at noon, striped stalls near, the clock tower behind them, hills far away"
SNAPPED = "a white apron with one strap snapped and hanging over a brown shirt, dark trousers"


def _scene(n, who, first, does, place=MARKET, wears=None):
    return {"n": n, "place": place, "who": who, "wears": wears or {}, "view": "whole bodies, from the left side" if n % 2 else "from the knees up, from the front",
            "first": first, "goes": [{"on": "", "does": does}], "close": False, "hits": []}


# the director's answer, with the five faults planted
DIRECTED = [
    _scene(1, ["Mira", "Bruno"], "The small girl in the yellow coat holds the red kite out to the broad man in the white apron, who holds a loaf.", "The small girl pushes the red kite into the man's arms and takes the loaf."),
    _scene(2, ["Mira", "Bruno"], "The broad man holds the kite string while the wind bends the stalls, his apron strap pulled tight.", "The wind tears the kite upward and the apron strap snaps loose.", wears={"Bruno": SNAPPED}),
    _scene(3, ["Bruno"], "The broad man in the white apron hangs alone from the kite string above the stalls, legs drawn up.", "The broad man rises over the market, kicking, while the stalls shrink below him."),      # 1: the girl is missing
    _scene(4, ["Mira", "Bruno"], "The two swing beside the church bell, and below them a long ladder already leans out of the tower window.", "They swing higher past the bell, both hands tight on the string."),      # 3: the answer before its words
    _scene(5, ["Mira", "Bruno"], "The small girl hangs from the string beside the broad man, whose apron is neatly tied with both straps.", "Her fingers slide down the wet string and she gasps.", wears={"Bruno": PEOPLE[1]["clothes"]}),      # 2: whole again
    _scene(6, ["Mira", "Bruno"], "The two hang low, their boots drawn up, the string running up out of the picture.", "Their feet kick as the clock face slides under them.", place="a quiet harbour far from any town, fishing boats near, open sea far away"),      # 4: a jump
    _scene(7, ["Mira", "Bruno", "Oto"], "The thin old man in the blue cap leans from the tower window with a long ladder drawn back.", "The thin old man swings the long ladder out under their feet."),
    _scene(8, ["Mira", "Bruno"], "The small girl stands at the rail of a boat and lifts her hand to the crowd.", "The small girl waves goodbye to the crowd and turns away."),      # 5: another deed
]
# what a good supervisor answers
BOOK = {str(n): t for n, t in enumerate(["Mira holds the loaf; Bruno holds the kite; the stall stands", "the apron strap is snapped; the kite pulls Bruno; Mira beside him", "Mira hangs from Bruno's hand; Bruno hangs from the kite string",
    "Mira holds Bruno's wrist; no ladder yet; the roofs far below", "the strap is still snapped; Mira's fingers slip", "over the clock tower; both hang from the string", "Oto holds the ladder at the window; the two hang above it",
    "Mira stands in the square with the loaf; Bruno beside her; the strap is snapped"], 1)}
MENDS = [
    {"n": 3, "fault": "the girl is missing", "who": ["Bruno", "Mira"], "first": "The broad man in the white apron hangs from the kite string, the small girl in the yellow coat hangs from his hand above the stalls.",
     "goes": [{"on": "", "does": "The broad man and the small girl rise together over the market, her hand locked in his."}]},
    {"n": 4, "fault": "the answer is shown before its words", "first": "The broad man and the small girl swing beside the church bell, her two hands closed round his wrist, only roofs below them."},
    {"n": 5, "fault": "the strap is whole again", "wears": {}, "first": "The small girl hangs from the string beside the broad man, whose snapped apron strap flaps loose."},
    {"n": 6, "fault": "the place jumps", "place": "high over the market square at noon, the clock tower right below, roofs far away"},
    {"n": 8, "fault": "another deed than the words", "first": "The small girl stands on the lowest rung above the square and holds the loaf out to the broad man.",
     "goes": [{"on": "", "does": "The small girl steps down from the ladder onto the square."}, {"on": "gives", "does": "She holds up the loaf and the broad man takes it in both arms."}]},
]
ANSWER = {"book": BOOK, "mends": MENDS, "seen": [1, 8]}


def director(prompt):
    rows = [json.loads(x) for x in prompt[prompt.rindex("\nSCENES\n") + 8:].splitlines() if x.startswith("{")]
    return {"people": PEOPLE, "scenes": [copy.deepcopy(DIRECTED[r["n"] - 1]) for r in rows]}


class Desk:
    """A faked writer's door: the director answers his scenes, the supervisor answers what he is given."""
    def __init__(self, answer=ANSWER): self.answer, self.steps, self.asks, self.reads, self.read, self.keeps = answer, [], [], [], None, lambda text: True
    def __call__(self, role, prompt, system="", max_tokens=0, step="", **k):
        self.steps.append(step)
        if step == SUP.READ_STEP:      # mend 7: the reader of another maker sees old beside new; here he keeps the changed one wherever self.keeps says so
            self.reads.append({"role": role, "prompt": prompt, "room": max_tokens})
            if isinstance(self.read, BaseException): raise self.read
            if self.read is not None: return self.read
            old = json.dumps([[s["first"], s["place"], s["wears"], [g["does"] for g in s["goes"]]] for s in DIRECTED]); rows = []
            for x in (json.loads(l) for l in prompt.splitlines() if l.startswith("{")):
                new = "B" if all(json.dumps(x["A"][k])[1:-1] in old for k in ("first", "place") if k in x["A"]) and all(json.dumps(g) in old for g in x["A"].get("goes", [])) and ("wears" not in x["A"] or x["A"]["wears"]) else "A"
                rows.append({"n": x["n"], "better": new if self.keeps(json.dumps(x[new])) else "AB".replace(new, "")})
            return {"rows": rows}
        if step != SUP.STEP: return director(prompt)
        self.asks.append({"role": role, "prompt": prompt, "system": system, "room": max_tokens})
        if isinstance(self.answer, BaseException): raise self.answer
        return self.answer


def film(tmp_path, monkeypatch, setting, desk, on="TRUE"):
    """A whole painted film's prepare() with a faked director, supervisor, painter and eye."""
    from PIL import Image
    for n in os.listdir(PUB._fake_drive()):
        if n.startswith("paint"): os.remove(os.path.join(PUB._fake_drive(), n))
    for k, x in {"PAINTED_ON": "TRUE", "STAGE_OUT_FPS": "30", "PICTURE_HALF_PRICE_ON": "FALSE", "MASTERS_ON": "FALSE", "LOUD_COVER_ON": "FALSE", "PAINT_FLOW_ON": "TRUE", "PAINT_ALIVE_ON": "TRUE", "LEARNING_ON": "FALSE",
                 "SCRIPT_SUPERVISOR_ON": on}.items(): setting(k, x)
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "work")); monkeypatch.setattr(CF, "SECONDS", (10.0, 90.0)); clock = clock_of(LINES)
    said = [{"who": "nora", "say": t, "seen": t, "place": PLACES[i], "size": "whole"} for i, t in enumerate(LINES)]
    rows = [{"line": i, "word": 0, "kind": "pair", "place": "yard", "set": "yard", "light": "day", "who": [{"person": "nora", "pose": "stand", "face": "calm", "at": [.4, .9], "scale": 1.0}], "camera": {"size": "whole", "on": "all", "move": "still"}, "beats": []} for i in range(len(LINES))]
    script = {"drawer": "stage", "paper": {"people": [{"name": "Mira"}, {"name": "Bruno"}, {"name": "Oto"}]}, "plan": {"title": "The Kite", "wish": "a wind", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return"}, "lines": said, "rows": rows, "chapters": [{"name": "part", "line": 0}]}
    wd = str(tmp_path / "film"); os.makedirs(wd, exist_ok=True); json.dump(script, open(os.path.join(wd, "script.json"), "w"))
    v = {"seconds": clock["words"][-1]["t1"], "clock": clock, "units": []}; json.dump(v, open(os.path.join(wd, "voice.json"), "w"))
    p = {"id": "KITEFILM", "idea": "i", "title": "The Kite", "next": "", "step": "voice", "jobs": 1, "rounds": 0, "plan": dict(script["plan"]), "law": CW.law_marks(), "own_mend": True}; CF._keep(p, dt.datetime(2026, 12, 30, 9, tzinfo=dt.timezone.utc)); bought = []
    def buy(kind, text, ep, path, refs=(), **k):
        desk.steps.append("picture"); bought.append(text); a = np.random.default_rng(len(bought)).integers(40, 215, (27, 48, 3), np.uint8); Image.fromarray(a).resize((1376, 768), Image.BICUBIC).save(path); return path
    monkeypatch.setattr(CW, "_door", desk); monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(M, "ask_vision", lambda s, pr, images, **k: {"ok": True, "fault": "", "faces": [[[.5, .4]]] * 4, "wrong": [False] * 4})
    return p, script, v, wd, bought


def made(tmp_path, monkeypatch, setting, desk, on="TRUE"):
    p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, desk, on); got = PF.prepare(p, script, v, wd)
    return p, got, {s["n"]: s for s in got["painted"]["flow"]["scenes"]}, bought


# ------------------------------------------------------------------ the proof: five faults, mended before any sheet
def test_the_five_faults_are_mended_before_any_sheet_is_ordered(tmp_path, monkeypatch, setting, capsys):
    desk = Desk(); p, got, S_, bought = made(tmp_path, monkeypatch, setting, desk)
    assert desk.steps[:4] == ["paint_shots", SUP.STEP, SUP.READ_STEP, "picture"] and desk.steps.count(SUP.STEP) == 1 and len(S_) == 8
    assert "Mira" in S_[3]["who"] and "hangs from his hand" in S_[3]["first"] and "her hand locked in his" in S_[3]["goes"][0]["does"]
    assert "ladder" not in S_[4]["first"] and S_[4]["goes"][0]["does"] == DIRECTED[3]["goes"][0]["does"]      # only the field he changed
    assert S_[5]["worn"]["Bruno"] == SNAPPED and "wears" not in S_[5] and "snapped apron strap" in S_[5]["first"] and S_[8]["worn"]["Bruno"] == SNAPPED      # torn stays torn
    assert S_[6]["place"].startswith("high over the market square") and "harbour" not in S_[6]["place"] and S_[6]["first"] == DIRECTED[5]["first"]
    assert "holds the loaf out" in S_[8]["first"] and len(S_[8]["goes"]) == 2 and S_[8]["goes"][1]["at"] > 0 and "waves" not in json.dumps(S_[8]["goes"])
    for n in (1, 2, 7): assert S_[n]["first"] == DIRECTED[n - 1]["first"] and S_[n]["who"] == DIRECTED[n - 1]["who"] and S_[n]["place"] == DIRECTED[n - 1]["place"]
    assert [S_[n]["book"] for n in range(1, 9)] == [BOOK[str(n)] for n in range(1, 9)]
    words = "\n".join(bought)      # the painter's sheets carry the mended words
    for text in (MENDS[0]["first"], MENDS[1]["first"], MENDS[2]["first"], MENDS[3]["place"], MENDS[4]["first"]): assert text in words, text
    for gone in ("already leans", "neatly tied", "harbour", "waves her hand", "rail of a boat"): assert gone not in words, gone
    assert f"Bruno now wears {SNAPPED}" in words
    assert all(s["flow"]["book"] == BOOK[str(s["n"])] for s in got["painted"]["shots"])
    assert "5 mended" in capsys.readouterr().out
    assert [r["id"] for r in core.store().rows(DEC.TRACE_TAB) if r.get("film") == "KITEFILM" and r.get("id") == SUP.CELL] == [SUP.CELL]


def test_he_reads_number_words_place_who_wears_first_and_goes_in_order(tmp_path, monkeypatch, setting):
    desk = Desk(); made(tmp_path, monkeypatch, setting, desk); a = desk.asks[0]
    rows = [json.loads(x) for x in a["prompt"][a["prompt"].rindex("\nSCENES\n") + 8:].splitlines() if x.startswith("{")]
    assert [r["n"] for r in rows] == list(range(1, 9)) and list(rows[1]) == ["n", "words", "place", "who", "wears", "first", "goes"] and rows[0]["words"] == LINES[0]
    assert rows[1]["place"] == "as before" and rows[5]["place"].startswith("a quiet harbour") and rows[0]["goes"] == [DIRECTED[0]["goes"][0]["does"]]
    assert "Mira: the round-headed small girl in the yellow coat" in a["prompt"] and a["role"] == SUP.ROLE and a["system"] == SUP.ORDER and 0 < a["room"] <= 16000


def test_the_order_is_short_plain_and_names_the_five_faults():
    s = SUP.ORDER
    assert len(s) <= 1900 and s.isascii()
    for w in ("tired", "midnight", "rotten", "sleepy", "in bed", "bored stranger"): assert w not in s.lower(), w
    for w in ("keep the book", "holds whom", "torn, lost, hurt, lit or open", "how far gone", "missing", "two places", "whole again", "before its words", "jumps with no way there",
              "another deed than the words", "memory", '"who"', '"wears"', '"place"', '"first"', '"goes"', "add or drop no scene", "no word of the narrator"): assert w in s, w


# ------------------------------------------------------------------ the same reader and the same rules; a refused mend changes nothing
@pytest.mark.parametrize("bad", [{"who": ["Zed"]}, {"who": "Mira"}, {"first": "no"}, {"goes": []}, {"goes": [{"on": "", "does": "runs"}]}, {"place": ""}, {"wears": "torn"}, {"first": {"a": 1}}])
def test_a_refused_mend_leaves_that_scene_as_it_was(tmp_path, monkeypatch, setting, capsys, bad):
    desk = Desk({"book": BOOK, "mends": [dict({"n": 1, "fault": "x"}, **bad), MENDS[3], {"n": 99, "first": "a scene that is not there at all, and is never added"}], "seen": [1, 8]})
    p, got, S_, _ = made(tmp_path, monkeypatch, setting, desk)
    assert S_[1]["first"] == DIRECTED[0]["first"] and S_[1]["who"] == DIRECTED[0]["who"] and S_[1]["place"] == MARKET and len(S_[1]["goes"]) == 1 and len(S_) == 8
    assert S_[6]["place"].startswith("high over") and "1 refused" in capsys.readouterr().out      # the others still go in


def test_what_the_reader_does_not_take_is_never_taken(tmp_path, monkeypatch, setting):
    desk = Desk({"book": BOOK, "mends": [{"n": 1, "view": "from above", "hits": [], "words": "new words", "power": "great", "first": DIRECTED[0]["first"] + " The red kite is big."}], "seen": [1, 8]})
    p, got, S_, _ = made(tmp_path, monkeypatch, setting, desk)
    assert S_[1]["view"] == DIRECTED[0]["view"] and "power" not in S_[1] and S_[1]["first"].endswith("is big.") and got["lines"][0]["say"] == LINES[0]


# ------------------------------------------------------------------ never a film lost, never asked twice
@pytest.mark.parametrize("answer", [RuntimeError("Gemini 503: overloaded"), RuntimeError("monthly budget cap reached; no new paid model calls will be started"), "no json at all", {"scenes": []}, {"mends": "none"}])
def test_no_answer_no_money_or_an_unreadable_one_and_the_plan_stays(tmp_path, monkeypatch, setting, capsys, answer):
    desk = Desk(answer); p, got, S_, bought = made(tmp_path, monkeypatch, setting, desk)
    assert [S_[n]["first"] for n in range(1, 9)] == [x["first"] for x in DIRECTED] and bought and got["painted"]["sheets"] and not any("book" in s for s in S_.values())
    said = [l for l in capsys.readouterr().out.splitlines() if "script supervisor" in l]; assert len(said) == 1 and "WARN" in said[0], said
    assert desk.steps.count(SUP.STEP) == 1


def test_a_second_job_neither_asks_nor_pays_again(tmp_path, monkeypatch, setting):
    desk = Desk(); p, script, v, wd, _ = film(tmp_path, monkeypatch, setting, desk); was = FP.painted_ones
    monkeypatch.setattr(FP, "painted_ones", lambda *a: [])      # the first job stops after the supervisor answered: no room for the paintings
    with pytest.raises(CF.Waits): PF.prepare(p, script, v, wd)
    monkeypatch.setattr(FP, "painted_ones", was); got = PF.prepare(p, json.load(open(os.path.join(wd, "script.json"))), v, wd)
    assert desk.steps.count("paint_shots") == 1 and desk.steps.count(SUP.STEP) == 1 and "ladder" not in got["painted"]["flow"]["scenes"][3]["first"]


def test_a_job_killed_in_the_ask_does_not_ask_again(tmp_path, monkeypatch, setting):
    class Killed(BaseException): pass
    desk = Desk(Killed()); p, script, v, wd, _ = film(tmp_path, monkeypatch, setting, desk)
    with pytest.raises(Killed): PF.prepare(p, script, v, wd)
    kept = json.load(open(os.path.join(wd, "script.json")))
    assert kept["painted"]["supervisor"]["asked"]
    desk.answer = ANSWER; got = PF.prepare(p, kept, v, wd)
    assert desk.steps.count(SUP.STEP) == 1 and got["painted"]["sheets"] and got["painted"]["flow"]["scenes"][3]["first"] == DIRECTED[3]["first"]


def test_the_switch_off_and_the_director_is_painted_as_he_answered(tmp_path, monkeypatch, setting):
    desk = Desk(); p, got, S_, _ = made(tmp_path, monkeypatch, setting, desk, on="FALSE")
    assert SUP.STEP not in desk.steps and S_[4]["first"] == DIRECTED[3]["first"] and "supervisor" not in got["painted"] and not any("book" in s for s in S_.values())


def test_a_film_whose_stop_has_no_room_is_not_read(tmp_path, monkeypatch, setting, capsys):
    monkeypatch.setattr(SUP, "affords", lambda *a, **k: False)
    desk = Desk(); p, got, S_, bought = made(tmp_path, monkeypatch, setting, desk)
    assert SUP.STEP not in desk.steps and bought and "money" in capsys.readouterr().out


def test_he_costs_no_painting(monkeypatch, setting):
    monkeypatch.setattr(FP, "sheets_room", lambda p, want, first=0.0: want - (1 if first else 0)); assert not SUP.affords({"id": "A"}, 30)
    monkeypatch.setattr(FP, "sheets_room", lambda p, want, first=0.0: want); assert SUP.affords({"id": "A"}, 30)


# ------------------------------------------------------------------ the roads that change a scene later
def test_a_scene_told_again_hears_its_line_of_the_book(tmp_path, monkeypatch, setting):
    heard = []
    class Again(Desk):
        def __call__(self, role, prompt, system="", max_tokens=0, step="", **k):
            if "A viewer has seen" in prompt: heard.append(prompt); return {"scenes": [{"n": 5, "goes": [{"on": "", "does": "The small girl slides down the string and the man grabs her collar."}], "close": False, "hits": []}]}
            return super().__call__(role, prompt, system, max_tokens, step, **k)
    desk = Again(); p, got, S_, _ = made(tmp_path, monkeypatch, setting, desk)
    FP.again(p, got, [4], "nothing moves in it", json.load(open(os.path.join(str(tmp_path / "film"), "voice.json"))), str(tmp_path / "film"))
    row = next(json.loads(x) for x in heard[0].splitlines() if x.startswith('{"n": 5'))
    assert row["book"] == BOOK["5"] and "keeps it" in heard[0]


def test_a_refused_scene_asked_another_way_keeps_what_the_book_says_is_seen():
    who = [{"name": "Mira", "called": "the round-headed small girl in the yellow coat", "look": "small", "clothes": "a long closed yellow coat"}, {"name": "Bruno", "called": "the round-headed broad man in the white apron", "look": "broad, bald", "clothes": "a white apron"}]
    shot = {"secs": 5.0, "flow": {"who": who, "away": ["Oto"], "book": "Mira holds Bruno's wrist; no ladder yet; her kite is lost; Oto waits in the tower; the apron strap is torn", "goes": [{"at": 0.0, "does": "The round-headed broad man in the white apron swings his free arm and roars."}]}}
    does = FP.other_way(shot, "the coat vanishes")["flow"]["goes"][0]["does"]
    assert "the small girl in the yellow coat holds the broad man in the white apron's wrist" in does and "the apron strap is torn" in does
    assert "ladder" not in does and "kite" not in does and "Mira" not in does and "Bruno" not in does and "Oto" not in does and "tower" not in does
    plain = dict(shot, flow={k: x for k, x in shot["flow"].items() if k != "book"})
    assert does.startswith(FP.other_way(plain, "the coat vanishes")["flow"]["goes"][0]["does"])


# ------------------------------------------------------------------ the money: at most Rs 14, counted in the film's price
def test_at_most_rs_14_and_counted_like_the_directors_call(setting, monkeypatch):
    for k, x in (("PAINTED_ON", "TRUE"), ("PAINT_FLOW_ON", "TRUE"), ("PAINT_ALIVE_ON", "TRUE")): setting(k, x)
    setting("SCRIPT_SUPERVISOR_ON", "FALSE"); p = {"id": "X", "seconds": 525.0}; off = (CF.price_inr(p), PF.paint_asks_inr(), PF.paint_asks_inr(most=True), FP.usual_inr()); stop = core.S("COMIC_FILM_MAX_INR")
    setting("SCRIPT_SUPERVISOR_ON", "TRUE")
    assert CF.price_inr(p) - off[0] == pytest.approx(SUP.most_inr()) == 19 and PF.paint_asks_inr(most=True) - off[2] == pytest.approx(19)      # his reading 14, and 5 for the reader who sees his changes before they are painted (mend 7, 1 Jan 2027)
    usual = SUP.usual_inr(); assert 0 < usual <= 19 and PF.paint_asks_inr() - off[1] == pytest.approx(usual, abs=.02) and FP.usual_inr() - off[3] == pytest.approx(usual, abs=.02)
    assert core.S("COMIC_FILM_MAX_INR") == stop
    assert CI.BOUNDS[SUP.STEP] == {"most_inr": 14.0, "letters": 3}


@pytest.mark.parametrize("year", [2026, 2027])
def test_the_one_request_cannot_cost_more_than_rs_14_and_a_long_film_fits(monkeypatch, year):
    """The second year's price of this class of reader is double (the price table's _2027 cells): the longest film's scenes still fit."""
    monkeypatch.setattr(core, "now_utc", lambda: dt.datetime(year, 12 if year == 2026 else 1, 31 if year == 2026 else 2, 12, tzinfo=dt.timezone.utc))
    prompt = "x" * (112 * 1100); room = SUP.answer_room(SUP.ORDER, prompt, 112); total = M.room_within("g", "gem_flash", SUP.ORDER, prompt, SUP.MOST_INR, letters=3)
    assert 112 * 12 + 300 <= room < total and room <= 7000
    pin, pout, _ = M._gem_prices("gem_flash", M.model("gem_flash")); tokens = (len(SUP.ORDER) + len(prompt)) / 3 + M.FRAME_TOK
    assert (tokens * pin + total * pout) / 1e6 * core.S("USD_INR", float) <= SUP.MOST_INR + .01


def test_the_door_sends_one_bounded_request_and_books_it_as_its_own_step(monkeypatch):
    heard = []
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: heard.append((role, k, getattr(M.COST_AS, "name", ""))) or {"mends": []})
    CW._door(SUP.ROLE, "p", system="s", max_tokens=5000, episode="E", step=SUP.STEP)
    role, k, step = heard[0]
    assert role == SUP.ROLE and step == SUP.STEP and k["most_inr"] == 14.0 and k["letters"] == 3 and k["max_tokens"] == 5000
    for asked, got in ((11.0, 11.0), (99.0, 14.0)):      # a share of the sum (the first asking holds some back), and never more than the sum
        CW._door(SUP.ROLE, "p", system="s", max_tokens=5000, episode="E", step=SUP.STEP, most_inr=asked); assert heard[-1][1]["most_inr"] == got
    assert M.ROUTES[SUP.ROLE] == ("flash", "judge") and M.CHAINS["flash"][0] == ("g", "gem_flash")


def test_the_switch_stands_in_the_decided_list_and_ships_on():
    e = next(x for x in DEC.load() if x["id"] == SUP.CELL)
    assert e["cell"] == SUP.CELL == "SCRIPT_SUPERVISOR_ON" and e["trace"] == "supervised" and e["file"] == "whatifs/supervisor.py" and e["function"] == "supervise"


def test_a_kept_answer_mends_that_telling_and_no_other(tmp_path, monkeypatch, setting, capsys):
    desk = Desk(); p, got, S_, _ = made(tmp_path, monkeypatch, setting, desk)
    other = {"people": got["painted"]["flow"]["people"], "scenes": [dict(copy.deepcopy(s), first="A wholly other telling of this scene, with other words.") for s in S_.values()]}
    again = SUP.supervise(p, got, str(tmp_path / "film"), other, [], clock_of(LINES), desk)
    assert again is other and desk.steps.count(SUP.STEP) == 1 and "not asked again" in capsys.readouterr().out


def test_a_power_film_shows_him_the_power_and_which_scenes_it_works_in():
    scene = dict(_scene(1, ["Mira"], DIRECTED[0]["first"], "The small girl lifts both hands."), lines=[1], t0=0.0, t1=4.0, secs=4.0, goes=[{"at": 0.0, "does": "The small girl lifts both hands."}], power="great")
    text = SUP.prompt_of({"people": PEOPLE, "scenes": [scene], "power_look": {"what": "a ring of light from her palms", "colour": "bright violet"}}, [{"say": LINES[0]}], None)
    assert "a ring of light from her palms, bright violet" in text and '"power": "great"' in text and LINES[0] in text


def test_januarys_page_still_holds_with_him_in_the_price(setting, monkeypatch):
    from tools import gen_docs as GEN
    from tests.test_k38d_money import january_cells
    from whatifs import core
    monkeypatch.setitem(core.DEFAULTS, "MOVERS", ("own", core.DEFAULTS["MOVERS"][1]))      # the page as it ships: our own movement makes every film (the owner, 1 Jan 2027); conftest holds the older tests on the machine's road
    january_cells(setting); setting("SCRIPT_SUPERVISOR_ON", "TRUE")
    month = GEN.render_month_money().split("## A month: ")[1].split("## What gives way")[0]
    n = int(month.split(" long films")[0]); price = float(re.search(r"moving film costs \(Rs ([0-9,]+) each\)", month)[1].replace(",", ""))
    left = float(re.search(r"\| left under the top \| \| (-?[0-9,.]+) \|", month)[1].replace(",", ""))
    assert 700 <= price <= 1000 and left >= 0 and n >= 14 and "| 14,750 |" in month, month      # without a bought clip or a machine's dollar a film is Rs 975 and fourteen stand (2 Jan 2027: each look at a page is counted at the length Google bills) (they were eight at Rs 1,400)
    setting("COMIC_FILM_MAX_INR", "1500"); assert PA.film_stop() <= 1500
