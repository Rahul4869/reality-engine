"""RULES 81 (30 Dec 2026): a painted film's paintings really move, a clip is looked at before it is shown, and every no is a painting that stands still. No key, no network, no machine."""
import copy, json, os, sys
import cv2, numpy as np, pytest
from whatifs import cloud_motion as CM, core, freemotion as FM, paintalive as PA, paintcut as PC, paintlive as PL


def _clip(path, n=49, how="move", w=1280, h=720):
    v = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 24, (w, h))
    for k in range(n):
        im = np.full((h, w, 3), 40, np.uint8)
        if how == "move": cv2.rectangle(im, (40 + max(0, k - 6) * 20, 200), (340 + max(0, k - 6) * 20, 600), (40, 200, 250), -1)      # it takes a breath of six pictures first
        if how == "cut" and k > 20: im[:] = 230
        v.write(im)
    v.release(); return str(path)


def _still(path, w=1600, h=900, a=False):
    im = np.full((h, w, 4 if a else 3), 90, np.uint8)
    if a: im[:] = 0; cv2.circle(im, (w // 2, h // 2), h // 4, (60, 90, 220, 255), -1)
    cv2.imwrite(str(path), im); return str(path)


def _film(tmp_path):
    f = tmp_path / "fields"; f.mkdir(exist_ok=True)
    for n in ("quay", "storm", "deed"): _still(f / f"{n}.png")
    _still(f / "boy.png", 600, 900, True)
    g = lambda n: {"pic": f"fields/{n}.png", "near": 0, "fields": [], "size": 1.06}
    boy = {"pic": "fields/boy.png", "near": .6, "size": .5, "shift": [0, 0], "fields": [], "lids": [], "dots": [], "seat": "none"}
    P = lambda secs, *L: {"w": 1920, "h": 1080, "fps": 30, "secs": secs, "layers": list(L), "cam": {"push": [1, 1]}, "sweep": [], "sparks": [], "shut": [[0, 0]], "hits": []}
    plans = [P(1.4, g("deed"), {"piece": "drops"}), P(1.0, g("quay")), P(.9, g("quay")), [P(1.5, g("quay"), boy, {"piece": "dust", "at": [.5, .9]}), P(1.0, g("quay"), dict(boy, path=[[0, .2, .5, .5, 0], [1, .8, .5, .5, 0]]))],
             P(2.6, g("quay"), {"near": 0, "change": {"from": g("quay"), "to": g("storm"), "way": "burst", "at": 1.0, "secs": .4}})]
    said = {"deed": "Camera from below. The ship's bow rears over the boat; he falls.", "quay": "A crowd on the quay.", "storm": "Ropes fly.", "boy": "He hangs by one hand."}
    return {"lines": [{"say": f"line {k}"} for k in range(1, 6)], "painted": {"plans": plans, "shots": [{"lines": [k + 1]} for k in range(5)], "sheets": [{"id": "s", "fields": [{"name": n, "text": t} for n, t in said.items()]}],
            "fields": {n: {"pic": f"fields/{n}.png", "moment": n == "deed"} for n in said}}}


def test_a_clip_stands_wherever_its_painting_stands_and_goes_on_in_the_next_view(tmp_path):
    s = _film(tmp_path); P = s["painted"]["plans"]; was = copy.deepcopy(P)
    known = {"pics": {"fields/quay.png": {"pic": "fields/a.mp4", "secs": 2.04, "head": .25}, "fields/storm.png": {"pic": "fields/b.mp4", "secs": 2.04, "head": .3}}, "views": {}}
    assert PA.lay(P, known) == 5      # all but the deed: it has no clip
    assert "film" not in P[0]["layers"][0]
    a, b = P[1]["layers"][0]["film"], P[2]["layers"][0]["film"]
    assert a["skip"] == .25 and abs(b["skip"] - (.25 + 1.0)) < .01      # the same quay twice in a row: it goes on where it was
    c = P[4]["layers"][1]["change"]
    assert c["to"]["film"]["t0"] == 1.0 and c["to"]["film"]["pic"] == "fields/b.mp4" and c["from"]["film"] == P[4]["layers"][0]["film"]
    once = json.dumps(P, sort_keys=True); PA.lay(P, known); assert json.dumps(P, sort_keys=True) == once
    PA.lay(P, {}); assert P == was      # and nothing of it stays when the film has no clips


def test_a_view_with_somebody_standing_in_it_moves_whole_and_keeps_its_effects(tmp_path):
    s = _film(tmp_path); P = s["painted"]["plans"]; v = P[3][0]; assert PA.stands(v) and PA.stands(P[3][1]) and not PA.stands(P[1]) and not PA.stands(P[4])      # who travels goes on inside the clip; an empty place and a painting that becomes another have no being to act
    before = copy.deepcopy(v); name = PA.name_of(v); known = {"pics": {}, "views": {name: {"pic": "fields/v.mp4", "still": "fields/v.png", "secs": 2.0, "head": .2}}}
    assert PA.lay(P, known) == 1 and [("film" in x, x.get("piece")) for x in v["layers"]] == [(True, None), (False, "dust")]
    assert PA.name_of(v) == name and PA.bare(v) == before      # its name and its beings are not lost: the phone version is staged from them
    fields = s["painted"]["fields"]; up = PC.upright(P, [{"n": 4, "secs": 1.5, "layers": [{"place": "quay"}, {"alive": "boy", "size": "waist"}]}] * 5, fields, 3, 4, folder=str(tmp_path))
    assert any("boy.png" in json.dumps(q.get("layers")) for q in up) and "v.mp4" not in json.dumps(up)
    v["layers"] = [v["was"][0], dict(v["was"][1], size=.8)]; v.pop("was"); assert PA.lay(P, known) == 0      # a mended shot is another view: its old clip is not shown


def test_the_drawer_plays_the_clip_in_the_paintings_place(tmp_path):
    s = _film(tmp_path); P = copy.deepcopy(s["painted"]["plans"][1]); _clip(tmp_path / "fields" / "a.mp4"); P["layers"][0]["film"] = {"pic": "fields/a.mp4", "t0": 0, "skip": .25, "speed": 1.0}; P["cam"] = {}
    L = PL.stage(P, str(tmp_path)); one, two = PL.draw(P, L, 2).astype(int), PL.draw(P, L, 30).astype(int); assert np.abs(one - two).mean() > 8
    x = lambda im: np.where((im[:, :, 2] > 200).any(0))[0].mean(); assert x(two) > x(one) + 300      # what moves in the clip moves in the film, the way it went
    P["layers"][0]["film"]["pic"] = "fields/gone.mp4"; L = PL.stage(P, str(tmp_path)); assert np.abs(PL.draw(P, L, 2).astype(int) - PL.draw(P, L, 20).astype(int)).mean() < 1      # no clip: the painting, and no fault


def test_a_clip_that_cuts_stands_still_or_is_too_short_is_none(tmp_path):
    why, secs, head, pics = PA.read(_clip(tmp_path / "a.mp4")); assert why == "" and abs(secs - 49 / 24) < .01 and .15 < head <= .5 and len(pics) == PA.PICS      # it starts where its movement starts
    assert PA.read(_clip(tmp_path / "b.mp4", how="cut"))[0] == "cut" and PA.read(_clip(tmp_path / "c.mp4", how="none"))[0] == "still" and PA.read(_clip(tmp_path / "d.mp4", 20))[0] == "short"


def test_the_order_is_dearest_first_inside_the_films_share(tmp_path):
    s = _film(tmp_path); w = PA.wanted(s["painted"]); assert w[0][:2] == ("pic", "fields/deed.png") and [r[0] for r in w].count("view") == 2
    assert {r[1] for r in w if r[0] == "pic"} == {"fields/deed.png", "fields/quay.png", "fields/storm.png"}      # each painting once, whatever stands on it
    asked = []
    PA.order({"id": "F"}, s, str(tmp_path), take=lambda what, jobs, ep, film=None: asked.extend(jobs), ask=lambda *a: None, room=CM.takes_s([{"w": 832, "h": 480, "sharp": True, "n": CM.grid(w[0][2])}], False) * CM.RATE * 1.16)
    assert len(asked) == 1 and asked[0]["first"].endswith("deed.png")      # room for one: the great deed
    assert PA.order({"id": "F"}, s, str(tmp_path), take=lambda *a, **k: 1 / 0, room=.1)["asked"] == 0      # no room, no machine
    assert "his bow" in PA.words(["The fiddler on the ship's deck lifts his bow from the strings."])      # a fiddler's bow stays one
    t = asked[0]["words"]; assert "prow" in t and "bow " not in t and "Camera from" not in t and t.isascii() and len(t) < 4000


def _took(tmp_path, how=lambda key: "move"):
    def take(what, jobs, ep, film=None):
        assert what == "clip" and film and all(j["looked"] and os.path.isfile(j["first"]) for j in jobs); take.jobs = jobs
        return {j["key"]: [_clip(tmp_path / f"home_{j['key']}.mp4", how=how(j["key"]), w=640, h=360)] for j in jobs}
    return take


def _eye(no=(), words="The young man in the brown coat falls away backwards and claws at the air."):
    def ask(system, prompt, images, ep):
        ask.calls.append((system, len(images))); n = prompt.count("line ") if system == PA.DIRECT else 40
        if system == PA.DIRECT: return {"rows": [{"row": k + 1, "moves": words} for k in range(n)]}
        return {"rows": [{"row": k + 1, "ok": k + 1 not in no, "why": "a giant bow tie from nowhere"} for k in range(n)]}
    ask.calls = []; return ask


def test_what_comes_home_is_looked_at_and_only_the_good_is_shown(tmp_path, monkeypatch):
    from whatifs import setfilm as SF
    kept = []; monkeypatch.setattr(SF, "_store", lambda p, what, wd, names, note=None: kept.append((what, names)))
    s = _film(tmp_path); take, eye = _took(tmp_path), _eye(no=(2,)); got = PA.order({"id": "F"}, s, str(tmp_path), take=take, ask=eye, room=1.85)
    assert got["asked"] == 5 and len(got["pics"]) + len(got["views"]) == 4 and [c[0] for c in eye.calls] == [PA.DIRECT, PA.EYE]      # the second row was refused
    assert all("claws at the air" in j["words"] and j["words"].startswith(PA.HEAD) for j in take.jobs)      # what it does is said by who saw the picture
    assert kept[0][0] == "alive" and all(os.path.isfile(tmp_path / n) for n in kept[0][1])
    got = PA.order({"id": "F"}, s, str(tmp_path), take=_took(tmp_path), ask=lambda *a: None, room=1.85); assert not got["pics"] and not got["views"]      # nobody looked: nothing is shown
    got = PA.order({"id": "F"}, s, str(tmp_path), take=_took(tmp_path, lambda k: "cut"), ask=_eye(), room=1.85); assert not got["pics"] and not got["views"]


def test_no_picture_of_a_film_stands_still_when_nobody_says_how_it_moves(tmp_path, monkeypatch):
    from whatifs import setfilm as SF
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None); s = _film(tmp_path); take = _took(tmp_path)
    got = PA.order({"id": "F"}, s, str(tmp_path), take=take, ask=_eye(words="HELD."), room=1.85)
    assert got["asked"] == 5 == len(take.jobs) and not any("HELD" in j["words"] for j in take.jobs) and "HELD" not in PA.MOVES      # every shot moves (30 Dec 2026)
    for q in ("who or what starts it", "which part moves first", "resists", "visibly changed", "a stare breathes"): assert q in PA.MOVES


def test_the_clips_are_made_small_and_come_home_large(tmp_path):
    s = _film(tmp_path); take = _took(tmp_path); PA.order({"id": "F"}, s, str(tmp_path), take=take, ask=_eye(), room=1.85)
    assert all((j["w"], j["h"], j["sharp"]) == (832, 480, True) for j in take.jobs)
    send, files, keys = FM._order("clip", [dict(take.jobs[0])], "F"); assert send[0]["sharp"] is True and (send[0]["w"], send[0]["h"]) == (832, 480)
    from PIL import Image
    wide = Image.new("RGB", (1920, 1080), (40, 40, 40)); wide.paste((250, 0, 0), (0, 0, 24, 1080)); wide.save(tmp_path / "edge.png"); import base64, io
    send, files, keys = FM._order("clip", [dict(take.jobs[0], first=str(tmp_path / "edge.png"))], "F"); im = Image.open(io.BytesIO(base64.b64decode(files[send[0]["first"]])))
    assert im.size == (832, 480) and im.getpixel((2, 200))[0] > 200      # squeezed, not cut: what stands at the picture's edge is still there
    for wh, ok in (((1920, 1080), True), ((832, 480), True), ((1280, 720), False), ((1080, 1920), False)):
        d = tmp_path / f"d{wh[0]}"; d.mkdir(); _clip(d / "t0_0.mp4", w=wh[0], h=wh[1]); got, bad = FM._bring("clip", [dict(send[0], n=49)], ["k"], [{"i": 0, "take": 0, "fault": ""}], str(d), str(tmp_path), "x"); assert bool(got) is ok, (wh, bad)
    j = {"w": 832, "h": 480, "n": 49}; assert CM.take_s(dict(j, sharp=True)) > CM.take_s(j) and CM.take_s(dict(j, sharp=True)) < .6 * CM.take_s({"w": 1280, "h": 720, "n": 49})


def _small_torch(monkeypatch):
    """The few words of torch the sharpener uses, over numpy, each as torch defines it: the checks install no torch (heavy), and a test that skips proves nothing. The real one runs on the machine."""
    import contextlib, types
    class T:
        device, dtype = "cpu", np.float32
        def __init__(self, a): self.a = np.asarray(a)
        def to(self, x): return self if isinstance(x, str) else T(self.a.astype(x))
        def permute(self, *k): return T(self.a.transpose(k))
        def __truediv__(self, k): return T(self.a / np.float32(k))
        def __mul__(self, k): return T(self.a * np.float32(k))
        def __add__(self, o): assert self.a.shape == o.a.shape; return T(self.a + o.a)
        def float(self): return self
        def clamp(self, lo, hi): return T(self.a.clip(lo, hi))
        def round(self): return T(self.a.round())
        def byte(self): return T(self.a.astype(np.uint8))
        def cpu(self): return self
        def numpy(self): return self.a
    def shuffle(x, r):
        n, c, h, w = x.a.shape; return T(x.a.reshape(n, c // r // r, r, r, h, w).transpose(0, 1, 4, 2, 5, 3).reshape(n, c // r // r, h * r, w * r))
    def interpolate(x, scale_factor=None, size=None, mode=""):
        if mode == "nearest": return T(x.a.repeat(scale_factor, 2).repeat(scale_factor, 3))
        assert mode == "area"; out = x.a
        for ax, n in ((2, size[0]), (3, size[1])):
            m = out.shape[ax]; out = np.stack([out.take(range(i * m // n, -(-(i + 1) * m // n)), ax).mean(ax) for i in range(n)], ax)
        return T(out)
    F = types.ModuleType("torch.nn.functional"); F.pixel_shuffle, F.interpolate = shuffle, interpolate
    nn = types.ModuleType("torch.nn"); nn.functional = F; torch = types.ModuleType("torch"); torch.nn, torch.no_grad, torch.from_numpy = nn, contextlib.nullcontext, T
    for k, m in (("torch", torch), ("torch.nn", nn), ("torch.nn.functional", F)): monkeypatch.setitem(sys.modules, k, m)
    return T


def test_the_sharpener_keeps_the_picture_and_its_shape(monkeypatch):
    T = _small_torch(monkeypatch); lots = []
    class Net:
        def __init__(self, add): self.body = [lambda x: lots.append(x.a.shape) or T(np.full((x.a.shape[0], 48, *x.a.shape[2:]), add, np.float32))]
        def parameters(self): return iter([T(np.zeros(1, np.float32))])
    v = [np.full((48, 84, 3), (10 * k, 5 * k, 0), np.uint8) for k in range(1, 11)]; v[9][:, :42] = 200
    out = CM.sharpen(Net(0), v, w=192, h=108, lot=4)
    assert lots == [(4, 3, 48, 84), (4, 3, 48, 84), (2, 3, 48, 84)] and len(out) == 10 and all(o.shape == (108, 192, 3) and o.dtype == np.uint8 for o in out)
    assert all(np.abs(o.reshape(-1, 3).astype(int) - (10 * k, 5 * k, 0)).max() <= 1 for k, o in enumerate(out[:9], 1))      # every picture in its place, its colours as they were
    assert (out[9][:, :95] == 200).all() and np.abs(out[9][:, 97:].astype(int) - (100, 50, 0)).max() <= 1      # nothing is turned or mirrored
    assert np.abs(CM.sharpen(Net(.1), v[:1], w=192, h=108)[0].reshape(-1, 3).astype(int) - (36, 30, 26)).max() <= 1      # what the net draws is laid on the picture itself


def test_what_was_refused_is_made_once_more_from_other_chances(tmp_path, monkeypatch):
    from whatifs import setfilm as SF
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None); s = _film(tmp_path); starts = []
    def take(what, jobs, ep, film=None): starts.append(jobs); return _took(tmp_path)(what, jobs, ep, film=film)
    def eye(system, prompt, images, ep):
        if system == PA.DIRECT: return {"rows": []}
        return {"rows": [{"row": k + 1, "ok": len(starts) > 1 or k > 2, "why": "a second head"} for k in range(40)]}
    got = PA.order({"id": "F"}, s, str(tmp_path), take=take, ask=eye, room=1.85)
    assert [len(x) for x in starts] == [5, 3] and len(got["pics"]) + len(got["views"]) == 5 and all(j.get("seed") for j in starts[1]) and not any(j.get("seed") for j in starts[0])
    starts.clear(); PA.order({"id": "F"}, s, str(tmp_path), take=take, ask=lambda sy, p, i, e: {"rows": []} if sy == PA.DIRECT else {"rows": [{"row": k + 1, "ok": k != 1, "why": "x"} for k in range(40)]}, room=1.85); assert len(starts) == 1      # one lost clip is not worth a second start of the machine


def test_a_long_film_is_asked_about_in_lots_and_all_of_it_moves(tmp_path, monkeypatch):
    from whatifs import setfilm as SF
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(PA, "LOT", 2); s = _film(tmp_path); eye = _eye(); take = _took(tmp_path)
    got = PA.order({"id": "F"}, s, str(tmp_path), take=take, ask=eye, room=1.85); assert [c[0] for c in eye.calls] == [PA.DIRECT] * 3 + [PA.EYE] * 3 and len(got["pics"]) + len(got["views"]) == 5 and PA._lots(s["painted"]) == 3


def test_a_film_asks_once_and_never_waits_for_it(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, paintfilm as PF, setfilm as SF
    dumped, out = [], []; monkeypatch.setattr(PF, "_dump", lambda p, s, wd: dumped.append(1)); monkeypatch.setattr(SF, "_rows", lambda p: {}); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(SF, "_clock", lambda m: None)
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_keep", lambda p, now=None: None); monkeypatch.setattr(FM, "credit_left", lambda: 20.0)
    s, p = _film(tmp_path), {"id": "F"}; plain = copy.deepcopy(s["painted"]["plans"])
    assert PA.step(p, s, {}, str(tmp_path)) is False and "alive" not in s["painted"]      # no key: as before, and the question stays open
    take = _took(tmp_path); assert PA.step(p, s, {}, str(tmp_path), take=take, ask=_eye()) is True and "film" in s["painted"]["plans"][0]["layers"][0] and dumped == [1] and "out" not in p
    assert PA.step(p, s, {}, str(tmp_path), take=lambda *a, **k: 1 / 0) is False and dumped == [1]      # the second visit asks nothing and changes nothing
    s["painted"]["plans"][1] = copy.deepcopy(plain[1]); assert PA.step(p, s, {}, str(tmp_path)) is True and "film" in s["painted"]["plans"][1]["layers"][0]      # a mended shot gets its clip again
    s, p = _film(tmp_path), {"id": "F", "alive_asked": True, "still": True}; assert PA.step(p, s, {}, str(tmp_path), take=lambda *a, **k: 1 / 0) is True and s["painted"]["plans"] == plain and "killed" in s["painted"]["alive"]["why"]      # killed on the way: never paid twice, and no mark of it holds the film
    note = {"alive": {"pics": {"fields/quay.png": {"pic": "fields/a.mp4", "secs": 2.0, "head": .2}}, "views": {}, "asked": 3, "why": ""}}; monkeypatch.setattr(SF, "_rows", lambda p: {"alive": {"json": json.dumps(note)}})
    s = _film(tmp_path); PA.step({"id": "F", "alive_asked": True, "still": True}, s, {}, str(tmp_path), take=lambda *a, **k: 1 / 0); assert "film" in s["painted"]["plans"][1]["layers"][0]; monkeypatch.setattr(SF, "_rows", lambda p: {})      # it had brought them home: they are shown
    s = _film(tmp_path); assert PA.step({"id": "F", "still": True}, s, {}, str(tmp_path), take=lambda *a, **k: 1 / 0, ask=_eye()) is True and s["painted"]["plans"] == plain      # a machine that breaks holds nothing
    monkeypatch.setattr(SF, "_rows", lambda p: {"pscene000": {}}); s = _film(tmp_path); PA.step({"id": "F", "still": True}, s, {}, str(tmp_path), take=lambda *a, **k: 1 / 0); assert s["painted"]["plans"] == plain      # half drawn already: it stays as it is


def test_a_shot_drawn_anew_by_a_mend_gets_a_clip_of_its_own_once_a_film(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, paintfilm as PF, setfilm as SF
    monkeypatch.setattr(PF, "_dump", lambda p, s, wd: None); monkeypatch.setattr(PF, "fetch_fields", lambda s, wd, p=None: None); monkeypatch.setattr(SF, "_rows", lambda p: {}); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(SF, "_clock", lambda m: None)
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_keep", lambda p, now=None: None); monkeypatch.setattr(FM, "credit_left", lambda: 20.0)
    s, p = _film(tmp_path), {"id": "F"}; starts = []
    def take(what, jobs, ep, film=None): starts.append(jobs); return _took(tmp_path)(what, jobs, ep, film=film)
    assert PA.step(p, s, {}, str(tmp_path), take=take, ask=_eye()) is True and s["painted"]["alive"]["share"] == 1.0
    _still(tmp_path / "fields" / "street.png"); new = copy.deepcopy(s["painted"]["plans"][1]["layers"][0]); new.pop("film", None); new["pic"] = "fields/street.png"
    s["painted"]["plans"][1]["layers"] = [new]
    assert PA.step(p, s, {}, str(tmp_path), take=take, ask=_eye()) is True and len(starts) == 2 and len(starts[1]) == 1 and s["painted"]["plans"][1]["layers"][0]["film"]      # only the new picture is asked for
    s["painted"]["plans"][2]["layers"] = [dict(new, pic="fields/deed2.png")]; _still(tmp_path / "fields" / "deed2.png")
    PA.step(p, s, {}, str(tmp_path), take=take, ask=_eye()); assert len(starts) == 2      # once a film


def test_a_painted_films_share_needs_no_other_switch_and_leaves_no_note(monkeypatch):
    for k in FM.KEYS: monkeypatch.setenv(k, "x")
    seen = {}; monkeypatch.setattr(FM, "_py", lambda: "python"); monkeypatch.setattr(FM, "on", lambda: False); monkeypatch.setattr(FM, "_rows", lambda: []); monkeypatch.setattr(FM, "_order", lambda *a, **k: ([{"i": 0, "tries": 1}], {}, ["a"]))
    monkeypatch.setattr(FM, "_takes_run", lambda what, send, files, keys, ep, run, room, limit, top=None: seen.update(room=room, limit=limit, top=top) or ({"a": ["f"]}, "", {"run": 1})); monkeypatch.setattr(FM, "_tell", lambda why: 1 / 0)
    assert FM.takes("clip", [{"key": "a"}], "F") == {} and FM.takes("clip", [{"key": "a"}], "F", film=1.85) == {"a": ["f"]} and seen["room"] == 1.85 and seen["limit"] == FM.FILM_MIN * 60 and seen["top"] == CM.WHOLE_USD_MOST


@pytest.mark.parametrize("left,first", [(3.21, 2.92), (1.10, 1.10)])
def test_what_a_film_spent_yesterday_is_taken_off_once(tmp_path, monkeypatch, left, first):
    """31 Dec 2026: a film's second day was given what the month had left, less its own first day once more: nothing was left and no machine was asked."""
    from whatifs import comicfilm as CF, setfilm as SF
    rows = [{"run": "F clip 1", "month": "2026-12", "ep": "F", "usd": 2.49}, {"run": "F clip 2", "month": "2026-12", "ep": "F", "usd": 2.09}, {"run": "G clip 1", "month": "2026-12", "ep": "G", "usd": 1.0}]
    for k in FM.KEYS: monkeypatch.setenv(k, "x")
    monkeypatch.setattr(PA, "film_usd", lambda: 7.5); monkeypatch.setattr(PA, "_purse", lambda room, fits: room); monkeypatch.setattr(PA, "great_most", lambda: 0); monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(FM, "_rows", lambda: list(rows)); monkeypatch.setattr(FM, "month", lambda: "2026-12"); monkeypatch.setattr(FM, "stop_usd", lambda: 5.58 + left); monkeypatch.setattr(FM, "credit_left", lambda: left); monkeypatch.setattr(FM, "_py", lambda: "python"); monkeypatch.setattr(FM, "_money", lambda *a: None)
    seen = []; monkeypatch.setattr(FM, "_order", lambda what, jobs, ep: (jobs, {}, [j["key"] for j in jobs])); monkeypatch.setattr(FM, "_takes_run", lambda what, send, files, keys, ep, run, room, limit, top=None: seen.append((len(send), round(room, 2))) or ({}, "", {}))
    PA.order({"id": "F"}, _film(tmp_path), str(tmp_path), ask=lambda *a: {"rows": []}); assert seen[0] == (5, first)
    rows[1]["usd"] = 5.01; seen.clear(); PA.order({"id": "F"}, _film(tmp_path), str(tmp_path), ask=lambda *a: {"rows": []}); assert seen == []      # a film that has used its own share asks for nothing more


def test_the_free_gigabytes_are_not_counted_as_used_credit(monkeypatch):
    import types
    bill = types.SimpleNamespace(metered_cost=36.88, adjustments={"Plan Cost": 0.0, "Free Storage": -7.297, "Credits": -29.54, "Network Egress Allowance": -.044})
    monkeypatch.setattr(CM, "modal", types.SimpleNamespace(Workspace=types.SimpleNamespace(from_context=lambda: types.SimpleNamespace(billing=types.SimpleNamespace(summary=lambda: bill)))), raising=False)
    assert abs(CM.meter() - 29.54) < .01


def test_the_two_cells_ship_and_the_films_job_brings_the_client():
    assert core.DEFAULTS["PAINT_ALIVE_ON"][0] == "TRUE" and float(core.DEFAULTS["PAINT_ALIVE_USD"][0]) * 5 < float(core.DEFAULTS["FREE_MOTION_USD_MONTH"][0])      # five films in which every shot moves fit under the free month's stop
    import yaml
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows", "special.yml"), encoding="utf-8") as f: y = yaml.safe_load(f)
    st = [x for j in y["jobs"].values() for x in j.get("steps") or [] if "modal-client" in str(x.get("run")) and "venv" in str(x.get("run"))]
    assert st and all("'set'" in x["if"] and x.get("continue-on-error") for x in st)


def test_the_phone_version_moves_too_and_a_mended_shot_as_well(tmp_path):
    s = _film(tmp_path); _clip(tmp_path / "fields" / "a.mp4"); pt = s["painted"]; pt["alive"] = {"pics": {"fields/quay.png": {"pic": "fields/a.mp4", "secs": 2.04, "head": .25}}, "views": {}}
    shots = [{"n": 2, "secs": 1.0, "layers": [{"place": "quay"}]}]; up = PA.upright(PC.upright([pt["plans"][1]], shots, pt["fields"], 0, 1, folder=str(tmp_path)), s)
    assert up and up[0]["layers"][0]["film"]["pic"] == "fields/a.mp4" and (up[0]["w"], up[0]["h"]) == (1080, 1920)
    L = PL.stage(up[0], str(tmp_path)); assert np.abs(PL.draw(up[0], L, 2).astype(int) - PL.draw(up[0], L, 24).astype(int)).mean() > 4
    plain = copy.deepcopy(pt["plans"]); PA.again({"id": "F"}, s, str(tmp_path)); assert "film" in pt["plans"][1]["layers"][0]; pt["plans"][1] = copy.deepcopy(plain[1]); PA.again({"id": "F"}, s, str(tmp_path)); assert "film" in pt["plans"][1]["layers"][0]


def test_a_view_that_did_not_come_down_is_drawn_from_its_beings_under_the_same_name(tmp_path):
    from whatifs import paintfilm as PF
    s = _film(tmp_path); P = s["painted"]["plans"]; v = P[3][0]; PA.lay(P, {"pics": {}, "views": {PA.name_of(v): {"pic": "fields/v.mp4", "still": "fields/v.png", "secs": 2.0, "head": 0}}})
    got = PA.there(v, str(tmp_path)); assert [x.get("pic") for x in got["layers"]][:2] == ["fields/quay.png", "fields/boy.png"] and v["layers"][0]["pic"] == "fields/v.png"
    out = tmp_path / "s.mp4"; PF._draw_segment({"plan": dict(v, secs=.2), "from": 0, "shot_from": 0, "frames": 6, "fps": 30}, str(out), str(tmp_path)); assert out.stat().st_size > 1000


def test_a_figure_cut_out_of_its_ground_is_never_moved_alone(tmp_path):
    s = _film(tmp_path); f = tmp_path / "fields"; assert PA.painting(str(f / "quay.png")) and not PA.painting(str(f / "boy.png")) and not PA.painting(str(f / "none.png"))
    s["painted"]["plans"] = [{"w": 1920, "h": 1080, "fps": 30, "secs": 1.5, "layers": [{"pic": "fields/boy.png", "near": 0}]}]
    assert PA.order({"id": "F"}, s, str(tmp_path), take=lambda *a, **k: 1 / 0, room=1.85)["asked"] == 0


def _phone(s, tmp_path):
    pt = s["painted"]; boy = [{"place": "quay"}, {"alive": "boy", "size": "waist"}]; shots = [{"n": k, "secs": 1.0, "layers": [{"place": "quay"}]} for k in (1, 2, 3)] + [{"n": 4, "secs": 1.5, "layers": boy}, {"n": 5, "secs": 2.6, "layers": [{"place": "quay"}]}]
    ups = PC.upright(pt["plans"], shots, pt["fields"], 1, 4, folder=str(tmp_path)); ups[-1]["trim"] = {"skip": .4, "whole": float(ups[-1]["secs"])}; return ups


def test_the_phone_version_gets_clips_of_its_own_and_never_pays_twice(tmp_path, monkeypatch):
    from whatifs import setfilm as SF
    kept, marks = {}, []; monkeypatch.setattr(SF, "_store", lambda p, what, wd, names, note=None: kept.update({p["id"]: note})); monkeypatch.setattr(SF, "_rows", lambda p: {"alive": {"json": json.dumps(kept[p["id"]])}} if p["id"] in kept else {}); monkeypatch.setattr(SF, "_back", lambda *a: None)
    monkeypatch.setattr(FM, "credit_left", lambda: 20.0); s = _film(tmp_path); ups = _phone(s, tmp_path); plain = copy.deepcopy(ups); take = _took(tmp_path); p = {"ep": "SH1"}
    assert PA.phone(p, ups, s, str(tmp_path), lambda: marks.append(p.get("alive_asked")), lambda inr: True, take=take, ask=_eye()) == 1.0 and marks == [True]
    assert all((j["w"], j["h"], j["sharp"]) == (480, 832, True) for j in take.jobs) and all(cv2.imread(j["first"]).shape[:2] == (1920, 1080) for j in take.jobs)      # made from the view as it is staged for the phone
    assert all("film" in x["layers"][0] and x["layers"][0]["pic"].startswith("fields/alive_v") for x in ups) and ups[-1]["layers"][0]["film"]["t0"] == .4      # a view that begins in its middle begins its clip there
    again = copy.deepcopy(plain); assert PA.phone(p, again, s, str(tmp_path), lambda: 1 / 0, lambda inr: 1 / 0, take=lambda *a, **k: 1 / 0) == 1.0 and again == ups      # a second try of the job asks nobody and shows the same
    for q, fits in (({"ep": "SH2"}, lambda inr: False), ({"ep": "SH3", "alive_asked": True}, lambda inr: True)):
        x = copy.deepcopy(plain); assert PA.phone(q, x, s, str(tmp_path), lambda: None, fits, take=lambda *a, **k: 1 / 0, ask=_eye()) == 0 and x == plain      # no room, or lost on the way: as before
    x = copy.deepcopy(plain); assert PA.phone({"ep": "SH4"}, x, s, str(tmp_path), lambda: None, lambda inr: True, take=lambda *a, **k: 1 / 0, ask=_eye()) == 0 and x == plain
    im = np.zeros((1920, 1080, 3), np.uint8); f = PA._within(im, 256, 144); assert f.shape == (144, 256, 3) and f[70, 5].min() == 255 and f[70, 128].max() == 0      # whole and never squashed when it is looked at


def test_past_the_free_credit_the_machine_is_money_and_stays_under_the_films_stop(monkeypatch, setting):
    paid = []; monkeypatch.setattr(FM, "cost", lambda *a, **k: paid.append(a)); monkeypatch.setattr(FM, "used_usd", lambda rows=None: 27.0)
    setting("FREE_MOTION_PAID_ON", "FALSE"); assert FM._money(27.0, 4.0, "F") == 0 and not paid and PA._purse(4.0, lambda inr: False) == 4.0
    setting("FREE_MOTION_PAID_ON", "TRUE"); assert abs(FM._money(27.0, 4.0, "F") - 3.0) < 1e-9 and paid[0][:3] == ("rented_machine", "modal", 1) and abs(paid[0][3] - 3.0) < 1e-9 and FM._money(20.0, 4.0, "F") == 0
    rate = float(core.S("USD_INR", float)); assert abs(PA._purse(4.0, lambda inr: inr <= 1.5 * rate) - 2.5) < .11 and abs(PA._purse(4.0, lambda inr: False) - 1.0) < 1e-9 and PA._purse(4.0, lambda inr: True) == 4.0


def test_somebody_in_front_of_a_drawn_sky_moves_like_everybody_else(tmp_path):
    s = _film(tmp_path); boy = s["painted"]["plans"][3][0]["layers"][1]; v = dict(s["painted"]["plans"][1], layers=[{"piece": "stars"}, dict(boy, path=[[0, .5, .9, .5, 0], [1, .5, .5, .3, 0]]), {"piece": "drops"}]); s["painted"]["plans"][1] = v
    assert PA.stands(v) and [q["pic"] for q in PA.beings(v)] == ["fields/boy.png"] and sum(r[0] == "view" for r in PA.wanted(s["painted"])) == 3
    PA.picture(v, str(tmp_path), str(tmp_path / "x.png")); im = cv2.imread(str(tmp_path / "x.png")); assert im.shape[:2] == (1080, 1920) and (im[:, :300].std() > 2)      # the stars are in the picture
    name = PA.name_of(v); PA.lay(s["painted"]["plans"], {"pics": {}, "views": {name: {"pic": "fields/v.mp4", "still": "fields/v.png", "secs": 2.0, "head": 0}}}); assert [x.get("piece") or x["pic"] for x in v["layers"]] == ["fields/v.png", "drops"] and PA.name_of(v) == name


def test_a_film_that_would_stand_still_waits_for_its_clips_and_is_never_public_as_a_slideshow(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, notify as NT, paintfilm as PF, setfilm as SF
    kept, told = {}, []; monkeypatch.setattr(PF, "_dump", lambda p, s, wd: None); monkeypatch.setattr(SF, "_store", lambda p, what, wd, names, note=None: kept.update(json=json.dumps(note), names=names)); monkeypatch.setattr(SF, "_rows", lambda p: {"alive": kept} if kept else {}); monkeypatch.setattr(SF, "_back", lambda *a: None)
    monkeypatch.setattr(SF, "_clock", lambda m: None); monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_keep", lambda p, now=None: None); monkeypatch.setattr(FM, "credit_left", lambda: 20.0); monkeypatch.setattr(NT, "send", lambda kind, text, **k: told.append((kind, text)))
    s, p = _film(tmp_path), {"id": "F", "title": "The hook"}
    monkeypatch.setattr(PA, "_again_standing", lambda p, script, wd, take, ask, known: known)      # K46b join: without K37's second ask of the same day (test_k37_record), which would bring the rest here
    half = lambda what, jobs, ep, film=None: {k: v for k, v in _took(tmp_path)(what, jobs, ep, film=film).items() if k in [j["key"] for j in jobs[:2] if not j.get("seed")]}
    with pytest.raises(CF.Waits, match="ask 1 of 3"): PA.step(p, s, {}, str(tmp_path), take=half, ask=_eye())
    assert "alive" not in s["painted"] and p["after"] and "alive_asked" not in p and not told and len(kept["names"]) == 2
    take = _took(tmp_path); assert PA.step(p, s, {}, str(tmp_path), take=take, ask=_eye()) is True and len(take.jobs) == 3 and not p.get("still") and PA.share(s["painted"]["plans"], s["painted"]["alive"]) == 1.0      # the next day asks only for what is missing, and yesterday's clips are there
    kept.clear(); s, p = _film(tmp_path), {"id": "G", "title": "The hook"}
    for day in (1, 2, 3):
        with pytest.raises(CF.Waits, match=f"ask {day} of 3"): PA.step(p, s, {}, str(tmp_path), take=_took(tmp_path), ask=_eye(no=range(1, 41)))      # refused, not silent: only an ask that was judged counts (tests/test_alive_asks_1jan.py)
    assert PA.step(p, s, {}, str(tmp_path), take=_took(tmp_path), ask=_eye(no=range(1, 41))) is True and p["still"] is True and told[0][0] == "uploads_private" and "stays private" in told[0][1]
    src = open(CF.__file__, encoding="utf-8").read(); assert 'send(row, private or bool(p.get("still")), now)' in src and 'for k in ("private", "desk", "still")' in src and "_kept_private(fid, " in src      # K30 D: asked in send, for every job that sends


def test_no_painted_film_is_begun_that_the_month_could_not_make_move(monkeypatch, setting):
    setting("PAINT_ALIVE_ON", "TRUE"); monkeypatch.setattr(FM, "used_usd", lambda rows=None: 26.0); assert PA.affordable()      # a rehearsal has no machine
    monkeypatch.setattr(PA, "ready", lambda: True); setting("FREE_MOTION_PAID_ON", "FALSE"); assert not PA.affordable()
    monkeypatch.setattr(FM, "used_usd", lambda rows=None: 20.0); assert PA.affordable(); monkeypatch.setattr(FM, "used_usd", lambda rows=None: 1 / 0); assert not PA.affordable()
    setting("PAINT_ALIVE_ON", "FALSE"); assert PA.affordable()


def test_no_order_asks_for_water_or_smoke_where_none_is_painted():
    """30 Dec 2026, seen on the real machine: "water, smoke and light" stood in every order, and white puffs and splashes came up in a corridor."""
    from whatifs import paintalive as PA
    assert not PA.WET.search(PA.HEAD + PA.TAIL + PA.PLACE + PA.CLEAR)
    dry, wet = PA.words(["He snaps his arm down the corridor."]), PA.words(["He falls and a wave breaks over the rail."])
    assert PA.CLEAR in dry and PA.CLEAR not in wet and dry.endswith(PA.TAIL)
    empty = PA.words(["The rings on the harbour spread and strike the bare steps, the boats dip against their moorings."])
    assert empty.endswith(PA.PLACE) and not PA.BODY.search(PA.PLACE)      # bodies in the order brought people into an empty harbour
    assert PA.CLEAR.strip() not in PA.great_words("He snaps his arm down the corridor.")
    assert PA.CLEAR in PA.words(["She waves her hand and the spears rain down on the wall."]) and PA.CLEAR not in PA.words(["The waves rise and rain beats the deck."])
    assert "outside it" in PA.MOVES and "white puffs" in PA.ASK


def test_a_deed_in_poses_is_one_living_clip_and_nothing_scratches_a_living_picture(tmp_path):
    """30 Dec 2026, seen in a drawn opening: five shots with a figure in two poses kept standing cut-outs, and a drawn crack lay across a moving face."""
    from whatifs import paintalive as PA
    f = _film(tmp_path); P = f["painted"]["plans"]; quay = P[1]["layers"][0]; boy = {"pic": "fields/boy.png", "size": .5, "to": [.5, .8], "foot": [.5, .97], "fields": [], "lids": []}
    V = {**P[1], "secs": 2.0, "layers": [quay, {"near": .5, "seat": "none", "poses": [dict(boy, t=0.0), dict(boy, t=.7, size=.6)]}, {"piece": "jag", "at": [.5, .5]}, {"piece": "drops"}]}
    f["painted"]["plans"] = [V]
    assert PA.stands(V) and PA.faces(PA.beings(V)[0]) == ["fields/boy.png"] * 2 and [r[0] for r in PA.wanted(f["painted"])] == ["view"]
    assert PA.share([V], {"pics": {quay["pic"]: {"pic": "x.mp4", "secs": 3.0, "head": 0}}, "views": {}}) == 0      # its ground alone moving is a cut-out before a moving place
    known = {"pics": {}, "views": {PA.name_of(V): {"pic": "fields/a.mp4", "still": "fields/quay.png", "secs": 2.4, "head": .2}}}
    assert PA.share([V], known) == 1 and PA.lay([V], known) == 1
    assert [q.get("piece") for q in PA.there(V, str(tmp_path))["layers"]] == [None, "drops"]
    assert "jag" in [q.get("piece") for q in V["layers"]]      # the plan and its name stay as they were


def test_a_clip_that_undresses_somebody_is_refused_and_every_order_keeps_the_clothes_closed():      # 30 Dec 2026: the machine opened a child's sweater in a scene whose order did not name it
    assert "fewer clothes than in the painting" in PA.ASK and "a child above all" in PA.ASK
    assert "stays on and closed" in PA.words(["The girl jumps up with both fists in the air."])
