"""JOB 84 (26 Dec 2026): the writer's rooms and shot rows for a film of our own stage. Made-up people and places only (a kitchen, a street, an office; hero, nina, boss)."""
import copy, hashlib, json
import pytest
from whatifs import comicwrite as CW
from whatifs import core
from tests import test_comicwrite as T

QUIET = dict(spent=lambda ep: 0.0)
h = lambda v: hashlib.md5(json.dumps(v, sort_keys=True).encode()).hexdigest()


def _keep_calls(base, calls):
    class K(base):
        def __call__(self, role, prompt, **kw):
            if kw["step"] in ("shots", "reshoot"): calls.append([role, kw["step"], prompt, kw["system"]])
            return super().__call__(role, prompt, **kw)
    return K()


# ------------------------------------------------------------------ A: the cell; with "cutout" nothing changes
def test_a_the_cell_is_cutout_as_shipped_and_stands_last():
    assert core.DEFAULTS["COMIC_DRAWER"][0] == "cutout" and '"stage"' in core.DEFAULTS["COMIC_DRAWER"][1] and list(core.DEFAULTS)[-1] == "COMIC_DRAWER"


@pytest.mark.parametrize("base, calls_were, rows_were, keys", [(T.Writer, "99d56d136fdac4f1a11716bcc3a9ff91", "b187c327cf775a6fda97c26b83152191", 3), (T.Shooter, "e08a47756078db9830befd404f8bc93d", "97aecfb4caeb9da5a21472d781252435", 4)])
def test_a_with_cutout_the_orders_and_the_rows_are_byte_for_byte_as_before(tmp_path, base, calls_were, rows_were, keys):
    calls = []; got = CW.run(T.IDEA, "G1", ask=_keep_calls(base, calls), work=str(tmp_path), **QUIET)
    assert len(calls) == keys and h(calls) == calls_were and h(got["rows"]) == rows_were and sorted(got) == ["chapters", "left", "lines", "paper", "rows", "rupees", "soft"]


# ------------------------------------------------------------------ the made-up paper: 40 lines in 3 places
from whatifs import stagerows as SR
from whatifs import stagewrite as ST

PLACES = ("kitchen", "street", "office")


def paper(n=40):
    """Made-up lines: a third of them in each of three places; the fridge, the window and the desk are named; one line shows a number; one strikes."""
    lines = []
    for i in range(n):
        lines.append(CW.read_line({"say": f"the hero counts his spoons again and line {('one two three four five six seven eight nine ten').split()[i % 10]} goes by", "who": {1: "hero", 3: "Nina", 6: "boss"}.get(i % 8, ""),
                                   "place": PLACES[min(2, i * 3 // n)], "face": "calm", "strike": i % 17 == 5,
                                   "seen": {2: "he stands by the fridge", 16: "she waits at the window", 30: "the boss sits behind a desk"}.get(i, ""), "shown": "ONE RULE" if i % 9 == 4 else ""}))
    return lines


SPINE = {"people": [{"name": "hero"}, {"name": "Nina"}, {"name": "boss"}], "carrier": "note"}


def rooms_answer(*_):
    return {"rooms": [{"place": "kitchen", "kind": "room", "wall": "#d9cdb8", "spots": {"back": "window", "back_right": "fridge", "left": "table"}},
                      {"place": "street", "kind": "street", "wall": "#b8c4cc", "spots": {"back_left": "tree"}},
                      {"place": "office", "kind": "room", "wall": "#c9d2c0", "spots": {"back": "desk", "right": "chair"}}]}


class Planted:
    """The writer's faked answers for the stage: rooms, rows, the refused rows again. `say` overrides a step (a callable of the prompt, or a list used in turn)."""
    def __init__(self, **say): self.log, self.say = [], say
    def __call__(self, role, prompt, **kw):
        step = kw["step"]; self.log.append((role, step, prompt, kw["system"], kw["max_tokens"]))
        if step in self.say:
            v = self.say[step]; v = v.pop(0) if isinstance(v, list) else v
            if v is not None: return v(prompt) if callable(v) else v
        return getattr(self, step)(prompt)
    rooms = staticmethod(rooms_answer)
    def shots(self, prompt):
        lines = json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\n")[0])
        return {"rows": [a_row(l["i"], w, l) for l in lines for w in (0, 7)]}
    def reshoot(self, prompt):
        asked = json.loads(prompt.split("REFUSED ROWS\n", 1)[1].split("\n\n")[0])
        return {"rows": [dict(x["row"], i=x["i"]) for x in asked]}
    def steps(self): return [s for _r, s, *_ in self.log]


def a_row(line, word=0, l=None, **kw):
    """A good row: the speaker (else the hero) talks at the left spot, seen near."""
    who = (l or {}).get("who") or "hero"; spot = {"hero": "left", "Nina": "right", "boss": "front"}.get(who, "left")
    r = {"line": line, "word": word, "kind": "scene", "place": (l or {}).get("place") or "kitchen", "camera": {"view": "front" if word else "left", "on": who, "size": "waist" if word else "face"},
         "who": [{"person": who, "spot": spot, "action": "talk", "faces": "you", "face": "calm"}], "beats": [{"at": 0.5, "who": 0, "face": "surprised"}], "wants": "he wants to keep his spoons"}
    r.update(kw); return r


def box(tmp_path, ep="S1", spent=lambda ep: 0.0):
    return CW.Purse(ep, spent=spent), CW.Book(ep, str(tmp_path / ep))


# ------------------------------------------------------------------ B: the rooms
def test_b_the_rooms_are_asked_once_for_the_places_of_the_words_and_read(tmp_path):
    w = Planted(); purse, book = box(tmp_path); got = ST.rooms_step(paper(), purse, w, book)
    assert w.steps() == ["rooms"] and [r["place"] for r in got] == list(PLACES) and all(tuple(r["spots"]) == SR.SPOTS for r in got)
    assert got[0]["spots"]["back_right"] == "fridge" and got[0]["spots"]["front"] == "" and got[0]["kind"] == "room" and got[0]["wall"] == "#d9cdb8"
    prompt = w.log[0][2]; assert all(p in prompt for p in PLACES) and "by the fridge" in prompt and 0 < purse.usual < 6 and ST.rooms_step(paper(), purse, w, book) == got and len(w.log) == 1


@pytest.mark.parametrize("spoil, why", [(lambda d: d["rooms"].pop(), "office"), (lambda d: d["rooms"].append(dict(d["rooms"][0])), "twice"), (lambda d: d["rooms"][0]["spots"].update(roof="bird"), "roof"),
                                        (lambda d: d["rooms"][0]["spots"].update(back=["window", "sink"]), "one thing"), (lambda d: d["rooms"][0]["spots"].update(back="window and sink"), "one thing"),
                                        (lambda d: d["rooms"][0].update(kind="cave"), "cave"), (lambda d: d["rooms"][1].update(same_as="moon"), "moon")])
def test_b_a_wrong_room_is_refused_with_its_reason_and_asked_once_more(tmp_path, spoil, why):
    bad = rooms_answer(); spoil(bad)
    with pytest.raises(ValueError, match=why): ST.read_rooms(bad, list(PLACES))
    w = Planted(rooms=[bad, None]); purse, book = box(tmp_path); assert [r["place"] for r in ST.rooms_step(paper(), purse, w, book)] == list(PLACES) and w.steps() == ["rooms", "rooms"]


def test_b_two_ends_of_one_room_are_one_room_a_loud_wall_is_quietened_and_a_thing_the_lines_name_gets_a_spot(tmp_path):
    d = rooms_answer(); d["rooms"][1] = {"place": "street", "same_as": "kitchen"}; d["rooms"][0].update(wall="#ff0000", spots={"back": "window"})
    w = Planted(rooms=d); purse, book = box(tmp_path); got = ST.rooms_step(paper(), purse, w, book)
    assert [r["place"] for r in got] == ["kitchen", "office"] and got[0]["also"] == ["street"] and ST.room_of(got, "street") == "kitchen" and ST.room_of(got, "office") == "office"
    assert got[0]["wall"] != "#ff0000" and ST.quiet(got[0]["wall"]) and ST.quiet("a nice blue") == ""
    assert "fridge" in got[0]["spots"].values() and got[0]["spots"]["back"] == "window" and sorted(v for v in got[0]["spots"].values() if v) == ["fridge", "window"]


def test_b_the_rooms_keep_the_money_stop(tmp_path):
    w = Planted(); purse, book = box(tmp_path, spent=lambda ep: CW.STOP_INR - CW.KEEP_INR)
    with pytest.raises(CW.Held, match="money"): ST.rooms_step(paper(), purse, w, book)
    assert w.log == []
