"""THE FORM OF THE AGENT'S FILM (FILM_AGENT_BUILD orders 9, 10, 12 and 13, 23 Dec 2026): one journey in 6 to 16 pictures, each an act and its answer, the home view coming back with the sand higher on him, one small line of words at one height, the shake at the hit alone. The shot list is
judged by code before a machine is asked; the first ask of clips is one long move, looked at before the rest. All offline."""
import json, os, types
import cv2, numpy as np, pytest
from whatifs import cloud_pictures as CP, core, filmagent as FA, filmrun as FR, filmtools as T, freemotion as FM
from tests.test_filmagent_api import CUT, EYE_SAYS, Clock, Kit, NoWall, film as loop, priced      # noqa: F401 (fixtures)
from tests.test_filmagent_loop import DONE, SAVE, clean, names, talk, texts
from tests.test_filmtools import _clip, _frame, do, frames, job, looks, road      # noqa: F401 (fixtures)


def _row(n, view="whole body", deep="waist", **k): return dict({"shot": f"{n} | 2 s", "does": f"he pulls, try {n}", "answer": "the other leg goes deeper", "where": "in the hole, the red rock behind him", "faces": "to the sea, left", "deep": deep, "wet": "wet to the chest", "view": view}, **k)
LIST = [_row(1, "home", "shin"), _row(2, "act", "knee"), _row(3, "home"), _row(4, "act"), _row(5), _row(6, "face", "chest"), _row(7, "home", "chest"), _row(8, "act", "chest"), _row(9, "home", "free")]
def _but(i, **k): return [dict(r, **k) if n == i else r for n, r in enumerate(LIST)]
def _ledger(rows, lines=()): return {"use": [("ledger", {"table": rows, "lines": list(lines)})]}
MOVE = {"name": "fall", "first": "takes/a.mp4", "words": "He drops to the waist.", "frames": 97, "goes_on": ["He sinks on.", "It packs hard."]}
def _clips(*orders): return {"use": [("clips", {"orders": list(orders), "seeds": 2})]}
def _asked(k): return [a[0] for a in k.asked]


# ------------------------------------------------------------------ the shot list, before a machine is asked
@pytest.mark.parametrize("rows,why", [([], "shot list"), (LIST[:5], "6 to 16"), (LIST[:5] + [_row(i) for i in range(20, 32)], "6 to 16"), (_but(4, where=""), "where"), (_but(4, faces=" "), "faces"), (_but(4, deep="very"), "deep"), (_but(4, does=""), "does"), (_but(4, answer=""), "answer"),
    (_but(2, view="whole body"), "home view"), ([dict(r, deep="waist") for r in LIST], "home view"), (_but(4, view="act"), "at least half"), (_but(1, view="face")[:7] + [_row(8, "face", "chest"), _row(9), _row(10)], "face alone"), (_but(4, view="act", does=LIST[3]["does"]) + [_row(10), _row(11)], "same view")])
def test_no_machine_is_asked_on_a_shot_list_that_breaks_the_form(rows, why, tmp_path, monkeypatch):
    first = _ledger(rows) if rows else {"use": [("ledger", {})]}; r, c, k = loop(tmp_path, [first, {"use": [("pictures", {"orders": [{"words": "a man"}]})]}, SAVE, DONE], monkeypatch); clean(c)
    assert "pictures" not in _asked(k) and r["usd_machine"] == 0 and any(x["tool"] == "pictures" and x["code"] == "shot_list" for x in r["ledger"]) and why in json.dumps(c.bodies[3]["messages"][-1])


def test_a_whole_list_opens_the_machines_and_stands_on_every_page(tmp_path, monkeypatch):
    r, c, k = loop(tmp_path, [_ledger(LIST), {"use": [("pictures", {"orders": [{"words": "a man"}]})]}] + [{"use": [("ledger", {})]}] * 14 + [SAVE, DONE], monkeypatch); clean(c); assert "pictures" in _asked(k) and r["stop"] == "finished"
    pages = [texts(b) for b in talk(c)]; assert any("deep: waist" in p and "faces: to the sea, left" in p and "view: home" in p and "does: he pulls, try 5" in p and "answer: the other leg goes deeper" in p for p in pages[-3:])


# ------------------------------------------------------------------ the first clips are one long move, looked at before the rest
def test_the_first_ask_of_clips_is_one_long_move_and_the_rest_waits_for_the_look_at_it(tmp_path, monkeypatch):
    short = {k: v for k, v in MOVE.items() if k != "goes_on"}; r, c, k = loop(tmp_path, [_ledger(LIST), _clips(short), _clips(MOVE, dict(MOVE, name="two")), _clips(MOVE), _clips(short, dict(short, name="b")), SAVE, DONE], monkeypatch); clean(c)
    assert [x["code"] for x in r["ledger"] if x["tool"] == "clips"] == ["one_move_first", "one_move_first", "ok", "look_first"] and [len(a[1]["orders"]) for a in k.asked if a[0] == "clips"] == [1]


@pytest.mark.parametrize("orders", [["he drops"], "he drops", {"name": "a"}, None, [None]])
def test_an_ask_that_makes_no_sense_is_answered_and_ends_nothing(orders, tmp_path, monkeypatch):
    r, c, k = loop(tmp_path, [_ledger(LIST), {"use": [("clips", {"orders": orders, "seeds": 1})]}, SAVE, DONE], monkeypatch); clean(c); assert r["stop"] == "finished" and [x["code"] for x in r["ledger"] if x["tool"] == "clips"] == ["one_move_first"] and "clips" not in _asked(k)


def test_the_look_opens_the_rest(tmp_path, monkeypatch):
    r, c, k = loop(tmp_path, [_ledger(LIST), _clips(MOVE), _clips(MOVE, dict(MOVE, name="b")), _ledger(LIST, [{"take": "takes/clips1_0.mp4", "line": "the same man to its end"}]), _clips(MOVE, dict(MOVE, name="b")), SAVE, DONE], monkeypatch); clean(c); assert [x["code"] for x in r["ledger"] if x["tool"] == "clips"] == ["ok", "look_first", "ok"] and [len(a[1]["orders"]) for a in k.asked if a[0] == "clips"] == [1, 2]


def test_the_fresh_eye_is_asked_for_the_journey_and_knows_where_he_should_be(tmp_path, monkeypatch):
    r, c, k = loop(tmp_path, [_ledger(LIST), {"use": [("join", CUT)]}, SAVE, DONE], monkeypatch); clean(c); e = [b for b in c.bodies if not b.get("tools")]; assert len(e) == 1 and "JOURNEY" in e[0]["system"][0]["text"] and "to the sea, left" in texts(e[0]) and "| waist |" in texts(e[0]) and "he pulls, try 5 | the other leg goes deeper" in texts(e[0])


# ------------------------------------------------------------------ a long move out of the machine
class Chain:
    """The film's clip machine as part M made it: a follower's file begins on its parent's last five frames and its name says which take it goes on from."""
    def __init__(s, monkeypatch, fail=()): s.asked, s.fail = [], fail; monkeypatch.setattr(FM, "film", lambda job: types.SimpleNamespace(clips=lambda jobs: s.go(jobs, job))); monkeypatch.setattr(FM, "on", lambda: True)
    def go(s, jobs, job):
        s.asked.append(jobs); fs, n = [], {}; d = os.path.join(job.wd, "takes"); os.makedirs(d, exist_ok=True)
        for j in jobs:
            if j["key"] in s.fail or (j["after"] and j["after"] not in n): continue
            k = round(j["secs"] * 24); start = n[j["after"]] - 5 if j["after"] else 0; n[j["key"]] = start + k
            for t in range(1, j["tries"] + 1): p = os.path.join(d, f"clip1__{j['key']}_s{t}" + ("_from1" if j["after"] else "") + ".mp4"); T.write([_frame((start + i) * .2) for i in range(k)], 24, p); fs.append(p)
        return {"ok": bool(fs), "usd": 0.4, "files": fs, "note": f"{len(fs)} takes"}
LONG = {"name": "fall", "first": "p.png", "words": "He drops to the waist.", "frames": 97, "goes_on": ["He sinks on, his arms go up.", "The sand packs hard round him."]}
def _x(f): c = cv2.inRange(f, np.array([60, 20, 10]), np.array([115, 65, 50])); return float(np.nonzero(c.sum(0) > 255 * 40)[0].mean())

def test_a_long_move_comes_home_as_one_file_without_a_doubled_frame(job, looks, monkeypatch):
    m = Chain(monkeypatch); r = T.TOOLS["clips"]["fn"](job, orders=[LONG], seeds=2); assert r["ok"], r; j = m.asked[0]
    assert [(x["key"], x["after"], round(x["secs"] * 24), x["tries"]) for x in j] == [("fall", None, 97, 2), ("fall-2", "fall", 57, 2), ("fall-3", "fall-2", 57, 2)] and j[1]["first"] is None and len(looks.asked) == 1
    whole = [f for f in r["files"] if T.read(os.path.join(job.wd, f))[0].__len__() == 97 + 52 + 52]; assert len(whole) == 2 and r["files"][:2] == whole and len(r["files"]) <= 4 and set(r["parts"][whole[0]]) == {"takes/clip1__fall_s1.mp4", "takes/clip1__fall-2_s1_from1.mp4", "takes/clip1__fall-3_s1_from1.mp4"}
    x = [_x(f) for f in T.read(os.path.join(job.wd, whole[0]))[0][::4]]; assert max(b - a for a, b in zip(x, x[1:])) < 2.2 and min(b - a for a, b in zip(x, x[1:])) > -.6, x      # he goes on, no frame twice, no jump


def test_a_move_whose_end_did_not_come_home_is_as_long_as_what_did(job, looks, monkeypatch):
    Chain(monkeypatch, fail=("fall-3",)); r = T.TOOLS["clips"]["fn"](job, orders=[LONG], seeds=1); assert r["ok"] and len(T.read(os.path.join(job.wd, r["files"][0]))[0]) == 97 + 52


def test_a_piece_whose_beginning_is_lost_comes_home_alone_and_nothing_paid_is_lost(job, looks, monkeypatch):
    m = Chain(monkeypatch); real = m.go; m.go = lambda jobs, j: (lambda r: dict(r, files=[f for f in r["files"] if "__fall_s1" not in f]))(real(jobs, j)); r = T.TOOLS["clips"]["fn"](job, orders=[LONG], seeds=1)
    assert r["ok"] and len(r["files"]) == 1 and r["parts"][r["files"][0]] == ["takes/clip1__fall-2_s1_from1.mp4", "takes/clip1__fall-3_s1_from1.mp4"], r


def test_a_clip_of_one_piece_is_what_it_was(job, road, looks):
    r = do(job, "clips", orders=[{k: v for k, v in LONG.items() if k != "goes_on"}], seeds=1); assert r["files"] == ["takes/clips1__fall_s1.mp4"] and road.asked[0][1][0]["after"] is None


@pytest.mark.parametrize("words", ["He sinks. The camera shakes.", "He sinks, a shaky camera close to him.", "He sinks, handheld."])
def test_no_clip_shakes_by_itself(job, road, looks, words):
    r = do(job, "clips", orders=[dict({k: v for k, v in LONG.items() if k != "goes_on"}, words=words)], seeds=1); assert not r["ok"] and "shake" in r["note"] and road.asked == []
    r = do(job, "clips", orders=[dict(LONG, goes_on=[words, "He is held."])], seeds=1); assert not r["ok"] and road.asked == []
    r = do(job, "clips", orders=[dict({k: v for k, v in LONG.items() if k != "goes_on"}, words="He shakes with cold. The camera goes slowly round him.")], seeds=1); assert r["ok"]      # he may shake, the camera may not


def test_the_pieces_of_a_move_are_counted_as_asked_and_kept():
    t = FR._Trail("/x"); t.note("clips", {"orders": [LONG], "seeds": 2}, {"files": ["made/m1.mp4", "made/m2.mp4"], "usd": .4, "parts": {"made/m1.mp4": ["takes/a.mp4", "takes/b.mp4", "takes/c.mp4"], "made/m2.mp4": ["takes/a.mp4", "takes/b.mp4", "takes/c2.mp4"]}}); assert t.asked == 6 and t.kept([{"file": "made/m1.mp4"}]) == 3


# ------------------------------------------------------------------ an edit reads one picture, two only with a reason
def test_a_second_picture_of_an_edit_needs_its_reason_and_is_counted_at_its_real_seconds(job, road):
    r = do(job, "edit", file="p.png", second="p.png", words="The same man, in this place.", seeds=1); assert not r["ok"] and "68" in r["note"] and road.asked == []
    r = do(job, "edit", file="p.png", second="p.png", why="his face is lost in this picture", words="The same man, in this place.", seeds=1); j = road.asked[0][1][0]; assert r["ok"] and len(j["refs"]) == 2 and CP.take_s("edit", j) == pytest.approx(68.5) and CP.take_s("edit", dict(j, refs=j["refs"][:1])) == pytest.approx(44.0)


# ------------------------------------------------------------------ one small line of words, one height
def _face_at(monkeypatch, where):
    from whatifs import takepick as TP
    n = [0]
    def face(f): n[0] += 1; h, w = f.shape[:2]; y = where(n[0]); return None if y is None else ((.3 * w, (y - .07) * h, .4 * w, .14 * h), None)
    monkeypatch.setattr(TP, "_face", face); return n
def _rows(f): on = (f.min(2) > 235).sum(1) > 6; return np.nonzero(on)[0] / f.shape[0]
SAY = [{"text": "It holds you", "from": 0.0, "to": 0.9}, {"text": "It packs", "from": 1.0, "to": 1.9}]
def _film(job, **k): r = do(job, "join", **dict({"cuts": [{"file": "a.mp4"}], "captions": SAY}, **k)); assert r["ok"], r; return r, frames(job, r["files"][0])[0]

def test_the_words_keep_one_height_and_leave_the_face_free_in_every_shot(job, monkeypatch):
    _face_at(monkeypatch, lambda n: None); _r, v = _film(job); low = [_rows(v[i]) for i in (12, 45)]; assert all(.70 < y.min() < y.max() < .79 for y in low) and abs(low[0].mean() - low[1].mean()) < .01
    _face_at(monkeypatch, lambda n: .74 if n == 1 else .2); _r, v = _film(job); y = [_rows(v[i]) for i in (12, 45)]; assert all(z.max() < .66 for z in y) and abs(y[0].mean() - y[1].mean()) < .01      # in the way in one shot: another height for the whole film


def test_when_no_height_is_free_the_agent_is_told(job, monkeypatch):
    n = _face_at(monkeypatch, lambda n: None); from whatifs import takepick as TP; monkeypatch.setattr(TP, "_face", lambda f: ((0, 0, f.shape[1], f.shape[0]), None)); r, _v = _film(job); assert "face" in r["note"]


def test_a_long_line_breaks_where_a_mouth_would_pause():
    """'One step, and / the ground' is read twice; 'One step, / and the ground / turns to liquid.' once."""
    got = lambda t: [x["text"] for x in T._parts([{"text": t, "from": 0, "to": 4}], *T.FILM)]
    for t in ("One step, and the ground turns to liquid.", "You drop to the waist. Then it stops.", "Pull one leg out? That takes the force to lift a car.", "Wriggle one leg, slowly. Water runs in. The grip lets go."):
        p = got(t); assert " ".join(p) == t and all(len(x.split()) <= 5 for x in p) and not any(c in x[:-1] for x in p for c in ".?!"), p          # no sentence ends inside a line
        assert not any(x.split()[-1] in ("and", "the", "a", "to", "That", "The") for x in p), p


def test_one_line_at_a_time_and_never_a_block(job):
    a = do(job, "join", cuts=[{"file": "a.mp4"}], captions=[SAY[0], {"text": "Two at once", "from": 0.5, "to": 1.5}]); assert not a["ok"] and "at once" in a["note"]
    b = do(job, "join", cuts=[{"file": "a.mp4"}], captions=[{"text": "The sand you stirred settles down again and packs tight around them", "from": 0, "to": .8}]); assert not b["ok"] and "small line" in b["note"], b
    _r, v = _film(job, captions=[{"text": "The land that held the coast holds the leaf", "from": 0, "to": 1.9}]); y = [_rows(v[i]) for i in (6, 30, 52)]; assert all(.02 < z.max() - z.min() < .05 for z in y) and max(z.min() for z in y) - min(z.min() for z in y) < .006 and np.abs(v[6][1300:1500].astype(int) - v[52][1300:1500]).max() > 100      # a long line in parts, one after the other: one line, one size, one height


def test_no_clock_no_glow_and_no_second_way_to_write_is_on_the_list(): assert not {"black_clock", "layer", "caption"} & (set(T.TOOLS) | set(FA.SEAM)) and all("clock" not in t["say"].lower().replace("by the clock", "") for t in T.TOOLS.values())


# ------------------------------------------------------------------ the shake is the hit's alone
def test_the_picture_shakes_for_three_tenths_of_a_second_at_the_hit_and_nowhere_else(job):
    r = do(job, "shake", file="a.mp4", hit=0.5); v, fps = frames(job, r["files"][0]); a, _f = frames(job, "a.mp4"); d = [np.abs(v[i].astype(int) - a[i]).mean() for i in range(len(a))]; assert max(d[:int(.45 * fps)]) < 4 and max(d[int(.85 * fps):]) < 4 and max(d[int(.5 * fps):int(.6 * fps)]) > 8


def test_a_draft_of_many_or_very_short_pieces_is_told_the_form(job):
    r = do(job, "join", cuts=[{"file": "a.mp4", "to": .4}] * 17); assert r["ok"] and "17 pieces" in r["note"] and "6 to 16" in r["note"]
    r = do(job, "join", cuts=[{"file": "a.mp4", "to": 1.5}, {"file": "a.mp4", "to": .9}, {"file": "a.mp4", "to": 1.6}]); assert r["ok"] and "under 1.5 s: piece 2" in r["note"] and "6 to 16" not in r["note"], r["note"]
