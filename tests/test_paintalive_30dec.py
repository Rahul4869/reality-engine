"""RULES 81 (30 Dec 2026): a painted film's paintings really move, a clip is looked at before it is shown, and every no is a painting that stands still. No key, no network, no machine."""
import copy, json, os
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
    s = _film(tmp_path); P = s["painted"]["plans"]; v = P[3][0]; assert PA.stands(v) and not PA.stands(P[3][1]) and not PA.stands(P[1])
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
    s = _film(tmp_path); w = PA.wanted(s["painted"]); assert w[0][:2] == ("pic", "fields/deed.png") and [r[0] for r in w].count("view") == 1
    assert {r[1] for r in w if r[0] == "pic"} == {"fields/deed.png", "fields/quay.png", "fields/storm.png"}      # each painting once, whatever stands on it
    asked = []
    PA.order({"id": "F"}, s, str(tmp_path), take=lambda what, jobs, ep, film=None: asked.extend(jobs), ask=lambda *a: None, room=(CM.BOOT + CM.TAKES_LOAD_S + CM.FIRST_S + 2.2 * CM.GEN[(1280, 720)]) * CM.RATE * 1.16)
    assert len(asked) == 1 and asked[0]["first"].endswith("deed.png")      # room for one: the great deed
    assert PA.order({"id": "F"}, s, str(tmp_path), take=lambda *a, **k: 1 / 0, room=.1)["asked"] == 0      # no room, no machine
    assert "his bow" in PA.words(["The fiddler on the ship's deck lifts his bow from the strings."])      # a fiddler's bow stays one
    t = asked[0]["words"]; assert "prow" in t and "bow " not in t and "Camera from" not in t and t.isascii() and len(t) < 4000


def _took(tmp_path, how=lambda key: "move"):
    def take(what, jobs, ep, film=None):
        assert what == "clip" and film and all(j["looked"] and os.path.isfile(j["first"]) for j in jobs); take.jobs = jobs
        return {j["key"]: [_clip(tmp_path / f"home_{j['key']}.mp4", how=how(j["key"]))] for j in jobs}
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
    assert got["asked"] == 4 and len(got["pics"]) + len(got["views"]) == 3 and [c[0] for c in eye.calls] == [PA.DIRECT, PA.EYE]      # the second row was refused
    assert all("claws at the air" in j["words"] and j["words"].startswith(PA.HEAD) for j in take.jobs)      # what it does is said by who saw the picture
    assert kept[0][0] == "alive" and all(os.path.isfile(tmp_path / n) for n in kept[0][1])
    got = PA.order({"id": "F"}, s, str(tmp_path), take=_took(tmp_path), ask=lambda *a: None, room=1.85); assert not got["pics"] and not got["views"]      # nobody looked: nothing is shown
    got = PA.order({"id": "F"}, s, str(tmp_path), take=_took(tmp_path, lambda k: "cut"), ask=_eye(), room=1.85); assert not got["pics"] and not got["views"]


def test_a_picture_the_director_holds_still_gets_no_clip_and_never_the_great_deed(tmp_path, monkeypatch):
    from whatifs import setfilm as SF
    monkeypatch.setattr(SF, "_store", lambda *a, **k: None); s = _film(tmp_path); take, eye = _took(tmp_path), _eye(words="HELD.")
    got = PA.order({"id": "F"}, s, str(tmp_path), take=take, ask=eye, room=1.85)      # he wants all four still: one of them is, the least dear one
    assert got["asked"] == 3 and take.jobs[0]["first"].endswith("deed.png") and not any("HELD" in j["words"] for j in take.jobs)
    for q in ("who or what starts it", "which part moves first", "resists", "visibly changed", "HELD"): assert q in PA.MOVES


def test_a_film_asks_once_and_never_waits_for_it(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, paintfilm as PF, setfilm as SF
    dumped, out = [], []; monkeypatch.setattr(PF, "_dump", lambda p, s, wd: dumped.append(1)); monkeypatch.setattr(SF, "_rows", lambda p: {}); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(SF, "_clock", lambda m: None)
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_keep", lambda p, now=None: None); monkeypatch.setattr(FM, "credit_left", lambda: 20.0)
    s, p = _film(tmp_path), {"id": "F"}; plain = copy.deepcopy(s["painted"]["plans"])
    assert PA.step(p, s, {}, str(tmp_path)) is False and "alive" not in s["painted"]      # no key: as before, and the question stays open
    take = _took(tmp_path); assert PA.step(p, s, {}, str(tmp_path), take=take, ask=_eye()) is True and "film" in s["painted"]["plans"][0]["layers"][0] and dumped == [1] and "out" not in p
    assert PA.step(p, s, {}, str(tmp_path), take=lambda *a, **k: 1 / 0) is False and dumped == [1]      # the second visit asks nothing and changes nothing
    s["painted"]["plans"][1] = copy.deepcopy(plain[1]); assert PA.step(p, s, {}, str(tmp_path)) is True and "film" in s["painted"]["plans"][1]["layers"][0]      # a mended shot gets its clip again
    s, p = _film(tmp_path), {"id": "F", "alive_asked": True}; assert PA.step(p, s, {}, str(tmp_path), take=lambda *a, **k: 1 / 0) is True and s["painted"]["plans"] == plain and "killed" in s["painted"]["alive"]["why"]      # killed on the way: never paid twice, and no mark of it holds the film
    note = {"alive": {"pics": {"fields/quay.png": {"pic": "fields/a.mp4", "secs": 2.0, "head": .2}}, "views": {}, "asked": 3, "why": ""}}; monkeypatch.setattr(SF, "_rows", lambda p: {"alive": {"json": json.dumps(note)}})
    s = _film(tmp_path); PA.step({"id": "F", "alive_asked": True}, s, {}, str(tmp_path), take=lambda *a, **k: 1 / 0); assert "film" in s["painted"]["plans"][1]["layers"][0]; monkeypatch.setattr(SF, "_rows", lambda p: {})      # it had brought them home: they are shown
    s = _film(tmp_path); assert PA.step({"id": "F"}, s, {}, str(tmp_path), take=lambda *a, **k: 1 / 0, ask=_eye()) is True and s["painted"]["plans"] == plain      # a machine that breaks holds nothing
    monkeypatch.setattr(SF, "_rows", lambda p: {"pscene000": {}}); s = _film(tmp_path); PA.step({"id": "F"}, s, {}, str(tmp_path), take=lambda *a, **k: 1 / 0); assert s["painted"]["plans"] == plain      # half drawn already: it stays as it is


def test_a_painted_films_share_needs_no_other_switch_and_leaves_no_note(monkeypatch):
    for k in FM.KEYS: monkeypatch.setenv(k, "x")
    seen = {}; monkeypatch.setattr(FM, "_py", lambda: "python"); monkeypatch.setattr(FM, "on", lambda: False); monkeypatch.setattr(FM, "_rows", lambda: []); monkeypatch.setattr(FM, "_order", lambda *a, **k: ([{"i": 0, "tries": 1}], {}, ["a"]))
    monkeypatch.setattr(FM, "_takes_run", lambda what, send, files, keys, ep, run, room, limit: seen.update(room=room, limit=limit) or ({"a": ["f"]}, "", {"run": 1})); monkeypatch.setattr(FM, "_tell", lambda why: 1 / 0)
    assert FM.takes("clip", [{"key": "a"}], "F") == {} and FM.takes("clip", [{"key": "a"}], "F", film=1.85) == {"a": ["f"]} and seen["room"] == 1.85 and seen["limit"] == 1800


def test_the_free_gigabytes_are_not_counted_as_used_credit(monkeypatch):
    import types
    bill = types.SimpleNamespace(metered_cost=36.88, adjustments={"Plan Cost": 0.0, "Free Storage": -7.297, "Credits": -29.54, "Network Egress Allowance": -.044})
    monkeypatch.setattr(CM, "modal", types.SimpleNamespace(Workspace=types.SimpleNamespace(from_context=lambda: types.SimpleNamespace(billing=types.SimpleNamespace(summary=lambda: bill)))), raising=False)
    assert abs(CM.meter() - 29.54) < .01


def test_the_two_cells_ship_and_the_films_job_brings_the_client():
    assert core.DEFAULTS["PAINT_ALIVE_ON"][0] == "TRUE" and float(core.DEFAULTS["PAINT_ALIVE_USD"][0]) * 13 < float(core.DEFAULTS["FREE_MOTION_USD_MONTH"][0])      # thirteen films a month fit under the free month's stop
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
