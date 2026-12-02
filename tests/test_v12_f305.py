"""v12 F305 - miss 305: the turned look. A free-written drawn scene that B8's blind judge picked is shown to the same judge a SECOND time, in a slot it
did not have, beside a planted picture of another sentence (a gold scene of the kit that shares no word and no number with the lines heard); it is used
only when the judge picks it again. A pick of the planted picture, of the other scene or of none loses it: the template or code scene stands, else the
still. No clock, no unseeded randomness."""
import copy, json, os
import numpy as np
import cv2
import pytest
from whatifs import core, drawn as DRAWN, scenes as SCN, media as MD, models as MDL, costguard as CG, governor as G, clips as CL
from tests import conftest as CF, paid_calls as PC

G_COUNT = {"kind": "counter", "label": "Pillows airborne", "from": 0, "to": 8000000000, "unit": ""}
LINES = ["You wake up and the pillows are gone.", "Eight billion pillows rise over every city tonight.", "You watch them go.", "Then the sky fills up.",
         "Eight billion pillows rise again over the sea.", "You hold on.", "Eight billion pillows rise one last time.", "The end."]
EP = "EP203112050001"
HITS = {"compare": "moon", "count": "float", "flow": "cup", "ladder": "planes", "part": "oxygen"}      # one word of each gold scene that no other gold has
MAKERS = ("writer", "code", "free", "canary", "planted")


def _units(lines=LINES): return [{"i": k, "text": t, "start": k * 4.0, "end": k * 4.0 + 3.7, "words": [], "speaker": "GUIDE"} for k, t in enumerate(lines)]


def _film(graphic_at=(1,), lines=LINES):
    units = _units(lines); shots = [{"type": "graphic", "graphic": dict(G_COUNT), "prompt": "p"} if k in graphic_at else {"type": "still", "prompt": "p"} for k in range(len(units))]
    return shots, units, units[-1]["end"] + 0.3


def _scene(variant=0): return dict(DRAWN.from_graphic(MD.clean_graphic(G_COUNT))[0], variant=variant)


def _free():
    """The scene's own free form with its bar moved - a real rearrangement the kit lays out (its last picture differs from the template's)."""
    f = copy.deepcopy(DRAWN.expand(_scene())); bar = next(it for it in f["items"] if it["id"] == "bar"); bar["at"] = [1, 4.5]; bar["span"] = [10, 0.3]
    return f


def _reply(free=True):
    r = {"template": "count", "slots": _scene()["slots"], "cues": []}
    if free: r["free"] = _free()
    return r


def _on(setting, turn="TRUE"):
    setting("DRAWN_FREE_ON", "TRUE"); setting("DRAWN_FREE_SHARE_PCT", "100"); setting("DRAWN_JUDGE_ON", "TRUE"); setting("DRAWN_SCRIPT_CHECK_ON", "FALSE")
    setting("DRAWN_TURN_ON", turn)


def _pic_of(L):
    """A candidate's last frame, 640 px wide - the picture the judge hands over for it."""
    fr = DRAWN.frame(L, float(L["dur"]))
    return cv2.resize(fr, (640, max(1, int(round(fr.shape[0] * 640 / fr.shape[1])))), interpolation=cv2.INTER_AREA)


def _looks(monkeypatch, answer=lambda role, names: "A"):
    """Plants the judge's doorway (models.ask_watch) for both looks. Every call is recorded: its role, its user text, the file names handed over, and
    which candidate each letter shows - found by the PICTURE itself (each candidate of the `laid` the judge was handed, laid out as the judge lays it),
    never by the order the code means to use. `answer(role, names)` -> a letter, "NONE", or an exception to raise."""
    seen, known = [], []
    real = SCN.judge
    def wrap(ep, i, texts, laid, **kw):
        known[:] = [(c[1], _pic_of(c[2])) for c in laid]
        return real(ep, i, texts, laid, **kw)
    monkeypatch.setattr(SCN, "judge", wrap)
    def look(role, system, prompt, views, **kw):
        names = {}
        for v in views:
            p = cv2.imdecode(np.frombuffer(open(v["frames"][0], "rb").read(), np.uint8), cv2.IMREAD_COLOR)
            names[v["label"]] = next((by for by, a in known if a.shape == p.shape and np.array_equal(a, p)), "?")
        seen.append({"role": role, "prompt": prompt, "names": names, "files": [os.path.basename(f) for v in views for f in v["frames"]], "kw": kw})
        a = answer(role, names)
        if isinstance(a, BaseException): raise a
        return {"pick": a, "why": f"{role}: planted"}
    monkeypatch.setattr(MDL, "ask_watch", look)
    return seen


def _letter(names, by): return next(k for k, v in names.items() if v == by)


def _picks(first="free", second="free"):
    """An answer that picks a candidate by what it shows: `first` in the first look, `second` in the turned look ("NONE" = none)."""
    def answer(role, names):
        want = second if role == "scene_turn" else first
        return want if want == "NONE" or isinstance(want, BaseException) else _letter(names, want)
    return answer


def _laid3():
    """Three candidates of one moment that lay out to three different pictures: the free form, the template scene, its other composition."""
    shots, units, total = _film(); sc0, sc1 = _scene(0), _scene(1)
    fsc, why = DRAWN.clean(dict(sc0, free=_free())); assert not why, why
    laid = [(fsc, "free", SCN._lays(fsc, units, 1, total)), (sc0, "writer", SCN._lays(sc0, units, 1, total)), (sc1, "code", SCN._lays(sc1, units, 1, total))]
    pics = [_pic_of(c[2]) for c in laid]
    assert not any(np.array_equal(pics[a], pics[b]) for a, b in ((0, 1), (0, 2), (1, 2)))      # three pictures a judge can tell apart
    return laid, units, total


def _eps(n): return [f"EP2031120500{k:02d}" for k in range(n)]


# ---------------------------------------------------------------- SECTION 1: steps 1-5

def test_the_turned_look_is_of_the_judges_own_chain(setting):
    assert MDL.ROUTES["scene_turn"] == MDL.ROUTES["scene_judge"] == ("board_g", "judge") and "scene_turn" in CG.PRODUCTION
    judge, writer = MDL.CHAINS[MDL.ROUTES["scene_turn"][0]], MDL.CHAINS[MDL.ROUTES["scene"][0]]
    fam = {p for p, _ in judge}
    assert len(fam) == 1 and fam.isdisjoint({writer[0][0]})                   # one family, never the family the writer's scenes are written by
    k = max(i for i, (p, _) in enumerate(writer) if p == writer[0][0])         # B8's assertion as TYPED_GJ_J4 typed it (its NEEDS RULING 1, not re-decided here)
    assert all(p != writer[0][0] for p, _ in writer[k + 1:]) and all(p == writer[0][0] for p, _ in writer[:k + 1])
    assert MDL.ask_watch("scene_turn", "s", "HEARD: []", [])["pick"] == "B" and MDL.ask_watch("scene_judge", "s", "HEARD: []", [])["pick"] == "A"      # offline: the turned look answers the second picture


def test_the_turned_look_reads_the_first_looks_order(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); seen = _looks(monkeypatch)
    for ep in _eps(10):
        SCN.judge(ep, 1, SCN._three(units, 1), laid)
        sh = SCN._shown(ep, 1, 3)
        assert seen[-1]["names"]["A"] == laid[sh[0]][1] and [seen[-1]["names"][x] for x in "ABC"] == [laid[j][1] for j in sh], (ep, seen[-1]["names"], sh)


def test_the_planted_picture_shares_nothing_with_the_lines_heard(setting):
    _on(setting); shots, units, total = _film()
    can = SCN.canary(("Pillows fill the room.", "About 21 of them fall.", "Then it rains."), [], units, 1, total)
    assert can is not None and can[1] == "canary" and can[0]["template"] not in ("count", "part", "ladder") and isinstance(can[2], dict)
    flow_only = ("Pillows fill the moon.", "About 21 of them fall.", "Then it rains.")      # it shares a word or a number with every gold but the flow
    assert SCN.canary(flow_only, [], units, 1, total)[0]["template"] == "flow"
    assert SCN.canary(flow_only, [DRAWN.TEMPLATES["flow"]["gold"]], units, 1, total) is None      # with a flow among the pictures shown: never the flow
    for t in sorted(DRAWN.TEMPLATES):                                          # every gold: lines that share nothing with it alone -> it comes back and lays out
        texts = ("We saw " + " and ".join(HITS[o] for o in sorted(HITS) if o != t) + ".", "It was quiet.", "Then nothing.")
        can = SCN.canary(texts, [], units, 1, total)
        assert can is not None and can[0] == DRAWN.TEMPLATES[t]["gold"] and can[1] == "canary" and can[2] == SCN._lays(can[0], units, 1, total), (t, can and can[0]["template"])


def test_no_planted_picture_means_no_free_scene(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); seen = _looks(monkeypatch)
    every = ("The moon and the pillows float.", "A cup of oxygen.", "Then planes.")      # a word of all five golds
    assert SCN.canary(every, [c[0] for c in laid], units, 1, total) is None
    assert SCN.turned(EP, 1, every, laid, 0, units, total) == (False, "no planted picture fits this line", {"asked": False, "canary": False})
    assert seen == []                                                          # no model call


def test_the_free_picture_never_keeps_its_slot(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); seen = _looks(monkeypatch, _picks()); texts = SCN._three(units, 1); had_all = set()
    for ep in _eps(40):
        SCN.judge(ep, 1, texts, laid); had = _letter(seen[-1]["names"], "free")
        n = len(seen); SCN.turned(ep, 1, texts, laid, 0, units, total); assert len(seen) == n + 1 and seen[-1]["role"] == "scene_turn"
        now = seen[-1]["names"]
        assert _letter(now, "free") != had, (ep, had, now)
        assert now == ({"A": "canary", "B": "free", "C": "writer"} if had == "A" else {"A": "free", "B": "canary", "C": "writer"}), (ep, had, now)      # the scene that stands if the free one falls stands last
        had_all.add(had)
    assert had_all == {"A", "B", "C"}                                          # the free pick stood first, second and third in the first look


def test_picked_again_the_free_scene_stays(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); seen = _looks(monkeypatch, _picks(second="free"))
    assert SCN.turned(EP, 1, SCN._three(units, 1), laid, 0, units, total) == (True, "scene_turn: planted", {"asked": True, "canary": False})
    assert [s["role"] for s in seen] == ["scene_turn"]


def test_a_pick_of_the_planted_picture_loses_the_free_scene(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); _looks(monkeypatch, _picks(second="canary"))
    assert SCN.turned(EP, 1, SCN._three(units, 1), laid, 0, units, total) == (False, "the judge picked a picture of another sentence", {"asked": True, "canary": True})


def test_a_pick_of_the_other_scene_loses_the_free_scene(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); _looks(monkeypatch, _picks(second="writer"))
    assert SCN.turned(EP, 1, SCN._three(units, 1), laid, 0, units, total) == (False, "the free scene was not picked again from another slot", {"asked": True, "canary": False})


def test_the_turned_look_names_no_maker(setting, monkeypatch):
    _on(setting); laid, units, total = _laid3(); seen = _looks(monkeypatch, _picks()); texts = SCN._three(units, 1)
    SCN.turned(EP, 1, texts, laid, 0, units, total)
    t = seen[-1]; assert t["role"] == "scene_turn" and sorted(t["names"]) == ["A", "B", "C"] and sorted(t["names"].values()) == ["canary", "free", "writer"]
    assert not [w for w in MAKERS if w in t["prompt"].lower()] and t["prompt"] == "HEARD: " + json.dumps(list(texts))
    assert sorted(t["files"]) == ["a.png", "b.png", "c.png"]
