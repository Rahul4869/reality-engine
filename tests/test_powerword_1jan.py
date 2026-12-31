"""1 Jan 2027: the shouted power word is the loudest thing on the picture: large, edged, readable on gold, never on a face, at most three times a film. Offline, made-up story."""
import copy
import numpy as np, pytest
from whatifs import core, eyelaws as EY, flowplan as FP, paintfilm as PF, paintlive as PL, paintmove as PM, paintplan as PP

GOLD = np.uint8([63, 210, 255])


def _lit(c):
    c = np.asarray(c, float)[::-1] / 255; c = np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4); return float(c @ [.2126, .7152, .0722])


def _contrast(a, b): a, b = sorted((_lit(a), _lit(b))); return (b + .05) / (a + .05)


def _word(colour="gold", say="SIT", faces=()):
    look = {"what": say.lower(), "colour": colour, "sheet": "places"}
    shot = {"n": 1, "secs": 3, "say": say, "power_look": look, "layers": [{"place": "shore"}, {"carries": "shore", "path": [[.5, .2, .5], [1.5, .7, .5]]}]}
    return PP._power_letters(shot, (), faces)[0]


def _drawn(ground, **k):
    img = np.empty((1080, 1920, 3), np.uint8); img[:] = ground; return img, PL.letters(img.copy(), [_word(**k)])


def test_the_word_on_a_golden_frame_is_large_edged_and_readable():
    img, got = _drawn(GOLD); d = np.abs(got.astype(int) - img).sum(2) > 60; ys, xs = np.where(d)
    fill = got.reshape(-1, 3)[(got.reshape(-1, 3).min(1) > 235)]; black = got.max(2) < 30
    assert len(fill) > 3000, "gold on gold is written white"
    white = np.where(got.min(2) > 235)[0]; cap = white.max() - white.min() + 1; assert cap >= .15 * 1080 and .3 * 1920 > np.ptp(xs) > .1 * 1920
    assert black.sum() > 3000 and _contrast(fill.mean(0), got[black].mean(0)) >= 4.5 and _contrast(got[black].mean(0), GOLD) >= 4.5
    edge = np.where(got.max(2) < 30)[0]; assert .08 * cap < white.min() - edge.min() < .16 * cap


@pytest.mark.parametrize("colour, ground", [("red", (30, 30, 30)), ("blue", (200, 220, 230)), ("dark black smoke", (90, 90, 90)), ("no known colour", (120, 80, 40)), ("gold", (30, 20, 20))])
def test_every_colour_of_a_power_reads_against_its_edge(colour, ground):
    img, got = _drawn(np.uint8(ground), colour=colour); q = _word(colour); at = np.float32(q["quad"]) * [1920, 1080]; box = got[int(at[0][1]):int(at[2][1]), int(at[0][0]):int(at[2][0])].reshape(-1, 3)
    pix, n = np.unique(box, axis=0, return_counts=True); fills = [p for p, k in zip(pix, n) if k > 3000 and (p != ground).any() and p.max() > 30]
    assert fills and max(_contrast(p, (0, 0, 0)) for p in fills) >= 4.5
    if colour == "no known colour": assert PP._power_ink(colour) == [63, 210, 255]


def test_the_word_goes_beside_a_face():
    assert _word()["quad"][0] == [.22, .07] and _word()["quad"][2] == [.78, .42]
    assert _word(faces=[[.35, .3]])["quad"][0][0] == .53 and _word(faces=[[.7, .3]])["quad"][1][0] == .47 and _word(faces=[[.5, .8]])["quad"][0][0] == .22


def test_writing_on_a_paper_stays_as_it_was():
    img = np.full((540, 960, 3), 220, np.uint8); w = {"text": "CLOSED", "quad": [[.3, .3], [.7, .3], [.7, .6], [.3, .6]], "ink": [28, 15, 23]}
    got = PM.letter(img.copy(), w, PM.any_font()); assert len(np.unique((np.abs(got.astype(int) - [28, 15, 23]).sum(2) < 8))) == 2 and "fill" not in w and _contrast(got.min((0, 1)), (0, 0, 0)) > 1.02      # no black edge


def test_it_stands_from_the_word_until_the_deed_has_landed_and_three_times_at_most():
    word = lambda: dict(_word(), t0=0, t1=3); plans = [{"secs": 3.0, "layers": [], "letters": [dict(word(), hit=2.0)]} for _ in range(5)]
    shots = [{"n": i + 1, "t0": 3.0 * i, "secs": 3.0, "layers": []} for i in range(5)]; rows = [{"line": i, **({"climax": True} if i == 3 else {})} for i in range(5)]
    words = [{"w": "Sit!", "t0": 3.0 * i + 1.0, "t1": 3.0 * i + 1.3} for i in range(5)]
    EY.film(plans, shots, rows, {}, [], times=[(3.0 * i, 3.0 * i + 3) for i in range(5)], words=words)
    kept = [i for i, p in enumerate(plans) if p["letters"]]; assert len(kept) == 3 and {0, 3} <= set(kept)
    q = plans[0]["letters"][0]; assert q["t0"] == pytest.approx(1.0) and q["t1"] == pytest.approx(2.8)


def _flow_film(orders=("Sit.", "Down.", "Sit.", "Stop.", "Leave this town at once."), power=True):
    lines, words, clines, t = [], [], [], 0.0
    for o in orders:
        for who, say in (("", "The giant bends over the town."), ("hero", o)):
            first = len(words)
            for w in say.split(): words.append({"w": w, "t0": round(t, 3), "t1": round(t + .3, 3)}); t += .35
            clines.append({"first": first, "last": len(words) - 1}); t += .6; lines.append({"say": say, "who": who, **({"works": True, "strike": True} if who else {})}); t += 6 * bool(who)
    look = {"what": "a golden wave that rolls out of his mouth", "colour": "gold"}; n = len(orders)
    at = [clines[2 * k]["first"] for k in range(n)]; T = [words[a]["t0"] for a in at] + [t]
    shots = [{"n": k + 1, "t0": T[k], "t1": T[k + 1], "secs": T[k + 1] - T[k], "lines": [2 * k + 1, 2 * k + 2], "layers": [{"place": "f%d" % k}], "flow": {"power": "great", "power_look": look, "who": []}} for k in range(n)]
    plans = [{"secs": s["secs"], "layers": [{"pic": "f%d.png" % k, "flow": "x"}]} for k, s in enumerate(shots)]
    s = {"lines": lines, "rows": [{"line": i} for i in range(2 * n)], "paper": {"power": power}, "painted": {"plans": plans, "shots": shots, "fields": {"f0": {"pic": "f0.png", "face": [.3, .3]}}}}
    return s, {"clock": {"words": words, "lines": clines}, "seconds": t}


def test_a_film_of_whole_scenes_letters_the_heros_one_word_orders_too(monkeypatch):
    from whatifs import stagesound as SO
    s, v = _flow_film(); orders = [{"line": i, "t": 0, "t0": v["clock"]["words"][c["first"]]["t0"], "t1": v["clock"]["words"][c["last"]]["t1"], "word": (0, 0)} for i, c in enumerate(v["clock"]["lines"]) if i % 2]
    monkeypatch.setattr(SO, "_power_orders", lambda script, clock: orders); before = copy.deepcopy(s); segs = PF.segments(s, v)
    said = [(g["shot"], q["text"], q) for g in segs for q in g["plan"].get("letters") or [] if q.get("by") == "code"]
    assert [x[1] for x in said].count("SIT") >= 1 and len({(a) for a, _t, _q in said}) == 3 and all(t in ("SIT", "DOWN", "STOP") for _a, t, _q in said)      # an order of five words is not lettered
    k, _t, q = said[0]; assert k == 0 and q["quad"][0][0] == .53 and q["t0"] == pytest.approx(orders[0]["t0"] - s["painted"]["shots"][0]["t0"], abs=.05) and .7 < q["t1"] - q["t0"] < 1.6 and q["ink"] == PP._power_ink("gold")
    assert s == before      # the film's own paper is not touched
    monkeypatch.setattr(SO, "_power_orders", lambda script, clock: 1 / 0); assert not any(g["plan"].get("letters") for g in PF.segments(s, v))      # a fault here never holds a film


def test_a_film_without_a_power_gets_no_word():
    s, v = _flow_film(power=False); assert not any(g["plan"].get("letters") for g in PF.segments(s, v))
