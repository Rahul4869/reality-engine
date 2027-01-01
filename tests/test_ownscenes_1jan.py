"""1 Jan 2027: a Short shows a scene of its own film again only where everybody, the deed and its result stand whole in one upright window for the whole clip; everything else is made anew, and only that is paid. Offline, WI_FAKE=1."""
import copy, os
import cv2, numpy as np, pytest
from whatifs import core, flowplan as FP, onestart as ONE, ownview as OV, paintalive as PA, paintfilm as PF, paintshot as PS, scenecut as SC, setfilm as SF

W, H, PART = 960, 540, .3164


def clip(path, heads, n=36):
    """A clip of round heads with eyes; each is (x, y, half its height in parts of the picture's height) or what gives that at u = 0 to 1, None = gone."""
    wr = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 24, (W, H))
    for k in range(n):
        im = np.zeros((H, W, 3), np.uint8); im[:] = (90, 60, 20)
        for q in heads:
            q = q(k / (n - 1)) if callable(q) else q
            if q is None: continue
            x, y, r = q[0] * W, q[1] * H, q[2] * H; cv2.circle(im, (int(x), int(y)), int(r), (150, 200, 240), -1)
            for d in (-.35, .35): cv2.circle(im, (int(x + d * r), int(y)), max(2, int(r * .12)), (10, 10, 10), -1)
        wr.write(im)
    wr.release(); return path


def film(tmp_path, scenes):
    """A finished film: scenes = [(its people's heads, what the look placed, the director's middle)], each with its own clip."""
    src = str(tmp_path / "film"); os.makedirs(os.path.join(src, "fields"), exist_ok=True); shots, plans, fields, ones = [], [], {}, {}
    for k, (heads, seen, mid) in enumerate(scenes):
        name = f"s{k}"; clip(os.path.join(src, f"fields/{name}.mp4"), heads); cv2.imwrite(os.path.join(src, f"fields/{name}.png"), np.zeros((9, 16, 3), np.uint8))
        fields[name] = {"pic": f"{name}_p.png", "eyes": [list(q) for q in seen]}
        shots.append({"n": k + 1, "t0": 4.0 * k, "secs": 4.0, "lines": [k + 1], "layers": [{"place": name}], "hits": [], "flow": {"who": [{"name": f"P{j}"} for j in range(len(heads))], "goes": [], **({"upright": {"mid": mid} if not isinstance(mid, dict) else mid} if mid else {})}})
        plans.append({**PS.film([{**PS.place(f"{name}_p.png"), "flow": name}], secs=4.0, camera={"push": [1, 1]}), "at": k}); ones[PA.name_of(plans[-1])] = {"pic": f"fields/{name}.mp4", "still": f"fields/{name}.png", "secs": 1.5, "head": 0.0}
    return {"painted": {"flow": {"people": [], "scenes": []}, "shots": shots, "plans": plans, "fields": fields, "alive": {"views": ones, "pics": {}}}}, src


ONE_HEAD = ([(.5, .5, .12)], [(.5, .5, .12)], [.42, .58])


@pytest.fixture
def own(setting, monkeypatch):
    for k, v in {"OWN_SCENES_ON": "TRUE", "PAINT_FLOW_ON": "TRUE", "PAINT_ALIVE_ON": "TRUE"}.items(): setting(k, v)
    monkeypatch.setattr(PF, "paper_shots", lambda s: [{}] * 99); monkeypatch.setattr(SF, "_back", lambda *a, **k: pytest.fail("the clips lie here already"))
    def go(script, src, ks, p=None, used=()):
        monkeypatch.setattr(OV, "shown", lambda *a: [(k, 4.0) for k in ks]); p = {"ep": "SH1"} if p is None else p; OV.choose("F", script, {}, p, src, used); return p
    return go


# ------------------------------------------------------------------ whole in the window, or made anew
@pytest.mark.parametrize("what, heads, seen, mid, yes", [
    ("one person in the middle", *ONE_HEAD, True),
    ("two who stand close", [(.44, .5, .09), (.56, .5, .09)], [(.44, .5, .09), (.56, .5, .09)], [.45, .55], True),
    ("two who stand far apart", [(.25, .5, .09), (.75, .5, .09)], [(.25, .5, .09), (.75, .5, .09)], [.45, .55], False),
    ("the deed stands beside the window", [(.3, .5, .12)], [(.3, .5, .12)], [.6, .7], False),
    ("the crown is cut by the film's own edge", [(.5, .13, .12)], [(.5, .13, .12)], [.42, .58], False),
    ("a face nobody placed", [(.44, .5, .09), (.56, .5, .09)], [(.44, .5, .09)], [.45, .55], False),
    ("nobody said where the deed stands", [(.5, .5, .12)], [(.5, .5, .12)], None, False),
    ("greater wide", [(.5, .5, .12)], [(.5, .5, .12)], {"mid": [.42, .58], "wide": True}, False),
    ("the head leaves during the clip", [lambda u: (.5 + .6 * u, .5, .12)], [(.5, .5, .12)], [.42, .58], False),
    ("the head is lost from sight", [lambda u: (.5, .5, .12) if u < .6 else None], [(.5, .5, .12)], [.42, .58], False),
    ("a stranger's face would be cut by the edge", [(.5, .5, .12), (.348, .5, .065), (.62, .5, .065), (.71, .5, .065)], [(.5, .5, .12)], [.42, .58], False),
])
def test_a_scene_is_shown_again_only_where_all_of_it_stands_whole(tmp_path, own, what, heads, seen, mid, yes):
    script, src = film(tmp_path, [ONE_HEAD, (heads, seen, mid), ONE_HEAD]); flow = script["painted"]["shots"][1]["flow"]
    if what.startswith("a stranger"): flow["who"] = flow["who"][:1]
    p = own(script, src, [0, 1, 2]); assert (list(p["own"]) == ["1"]) is yes and p["new"] == ([0, 2] if yes else [0, 1, 2])
    if yes:
        a, b = p["own"]["1"]; assert a == b and all(a < q[0] - q[2] * H / W and q[0] + q[2] * H / W < a + PART for q in heads)


def test_the_window_goes_along_with_one_person_and_never_between_two(tmp_path, own):
    walk = lambda u: (.35 + .22 * u, .5, .12); script, src = film(tmp_path, [ONE_HEAD, ([walk], [(.35, .5, .12)], None), ONE_HEAD]); pics = OV.moments(os.path.join(src, "fields/s1.mp4"))
    (a, b), _why = OV.window(pics, [(.35, .5, .12)], 1, None); assert .05 < b - a <= OV.GLIDE_MOST
    both = lambda d: lambda u: (.35 + d + .22 * u, .5, .07); clip(os.path.join(src, "two.mp4"), [both(0), both(.1)]); pics = OV.moments(os.path.join(src, "two.mp4")); assert OV.window(pics, [(.35, .5, .07), (.45, .5, .07)], 2, None)[0] is None


def test_its_first_picture_and_its_greatest_deed_are_always_new_and_no_scene_is_shown_by_two_shorts(tmp_path, own):
    script, src = film(tmp_path, [ONE_HEAD] * 5); script["painted"]["shots"][2]["flow"]["power"] = "great"
    p = own(script, src, [0, 1, 2, 3, 4]); assert sorted(p["own"]) == ["1", "3", "4"] and p["new"] == [0, 2] and own(script, src, [0, 1, 2, 3, 4], used={1, 3})["new"] == [0, 1, 2, 3]


def test_a_view_that_stands_still_in_the_film_is_made_anew(tmp_path, own):
    script, src = film(tmp_path, [ONE_HEAD] * 3); script["painted"]["alive"]["views"].pop(PA.name_of(script["painted"]["plans"][1])); assert own(script, src, [0, 1, 2])["own"] == {}


def test_it_is_chosen_once_and_never_after_money_was_spent(tmp_path, own, setting):
    script, src = film(tmp_path, [ONE_HEAD] * 3); p = own(script, src, [0, 1, 2]); was = copy.deepcopy(p); script["painted"]["alive"] = {"views": {}, "pics": {}}; assert own(script, src, [0, 1, 2], p) == was      # a job that was killed after it
    for had in ({"alive_asked": True}, {"flow_up": {"fields": {}, "tried": {"up_01": 1}}}): assert "own" not in own(script, src, [0, 1, 2], {"ep": "S", **had})
    setting("OWN_SCENES_ON", "FALSE"); assert own(script, src, [0, 1, 2], {"ep": "S"}) == {"ep": "S"}


# ------------------------------------------------------------------ only what is new is asked for and paid
def test_only_what_is_new_is_painted_and_moved(tmp_path, own, monkeypatch):
    script, src = film(tmp_path, [ONE_HEAD] * 4); p = own(script, src, [0, 1, 2, 3]); assert p["new"] == [0, 3] and OV.price(p)["moves"] == 2 and OV.price(p)["usd"] < PA.SHORT_USD; asked = []
    def cut(source, at, dest, still): open(dest, "wb").write(b"x"); cv2.imwrite(still, np.zeros((1920, 1080, 3), np.uint8))
    monkeypatch.setattr(OV, "cut", cut); monkeypatch.setattr(FP, "scene_sheets", lambda scenes, *a, **k: asked.append([s["n"] for s in scenes]) or [])
    for s in script["painted"]["shots"]: s["flow"].update(place="yard", view="", first="They stand.", goes=[{"at": 0.0, "does": "They turn."}])
    ups = [{"w": 1080, "h": 1920, "fps": 30, "secs": 1.4, "at": k, "layers": [{"pic": "wide.png"}]} for k in range(4)]; got, lost = FP.short("F", script, p, ups, src, ["shot 2: P0 is outside", "shot 1: P0 is outside"], lambda: None, lambda inr: True)
    assert asked == [[1, 4]] and lost == ["shot 1: P0 is outside"] and [bool(x.get("own_view")) for x in got] == [False, True, True, False]
    want = {r[1] for r in PA.wanted_up(got)}; assert want and not want & {PA.name_of(x) for x in got if x.get("own_view")}
    film_s = OV.clips(got, script); assert len(film_s) == 2 and PA.lay(got, {"pics": {}, "views": film_s}, retime=False) == 2 and got[1]["layers"][0]["film"]["pic"].startswith("fields/own_")
    monkeypatch.setattr(OV, "cut", lambda *a: 1 / 0); q = copy.deepcopy(p); q["ep"] = "SH2"; ups = [{"w": 1080, "h": 1920, "fps": 30, "secs": 1.4, "at": k, "layers": [{"pic": "wide.png"}]} for k in range(4)]
    FP.short("F", script, q, ups, src, [], lambda: None, lambda inr: True); assert asked[-1] == [1, 2, 3, 4] and q["new"] == [0, 1, 2, 3] and q["own"] == {}      # what cannot be cut is made anew with the others


def test_a_short_whose_new_pictures_have_their_dollars_asks_for_them_alone(tmp_path, own, monkeypatch):
    script, src = film(tmp_path, [ONE_HEAD] * 4); p = own(script, src, [0, 1, 2, 3]); p["flow_up"] = {"fields": {}, "tried": {}}; seen = []
    ups = [PS.film([{**PS.place(f"n{k}.png"), "flow": str(k)}], secs=1.4, camera={"push": [1, 1]}, w=1080, h=1920) | {"at": k} for k in range(4)]
    for k in (1, 2): ups[k]["own_view"] = f"fields/own_SH1_{k}"; [open(os.path.join(src, f"fields/own_SH1_{k}{z}"), "wb").write(b"x") for z in (".mp4", ".png")]
    monkeypatch.setattr(PA, "order", lambda one, *a, **k: seen.append(1) or {"views": {}}); usd = OV.price(p)["usd"]
    for have, asks in ((usd - .01, 0), (usd + .01, 1)):
        seen.clear(); monkeypatch.setattr(PA, "short_usd", lambda shorts=1: have); q = copy.deepcopy(p); got = PA.phone(q, copy.deepcopy(ups), script, src, lambda: None, lambda inr: True, take=lambda *a, **k: {}, film="F"); assert len(seen) == asks and bool(q.get("alive_asked")) is bool(asks)


def test_two_shorts_of_one_film_never_stand_next_to_each_other_but_wait_no_longer_than_the_sixth_day(setting, monkeypatch):
    import datetime as dt
    from whatifs import publish as PUB, shown as SHOWN
    for k, v in {"OWN_SCENES_ON": "TRUE", "PAINT_FLOW_ON": "TRUE", "PAINT_ALIVE_ON": "TRUE"}.items(): setting(k, v)
    pub = dt.datetime(2027, 1, 4, 9, tzinfo=dt.timezone.utc); D = lambda n: pub + dt.timedelta(days=n); add = lambda y, t: core.store().append(PUB.LEDGER, [{"ts": core.iso(t), "yt_id": y, "public_at": core.iso(t)}])
    monkeypatch.setattr(PUB, "yt_status", lambda *_: "public"); monkeypatch.setattr(SHOWN, "public_hour", lambda *a, **k: pub)
    monkeypatch.setattr(SC, "scene_of", lambda r: "F" if str(r.get("id")).startswith("SH") else "")
    core.store().append("Specials", [{"ts": core.iso(pub), "id": "F", "kind": "setfilm", "yt_id": "vidfilm", "status": "POSTED"}, {"ts": core.iso(D(1)), "id": "SH1", "kind": "short", "yt_id": "vid1", "status": "POSTED"}, {"ts": core.iso(D(2)), "id": "SH2", "kind": "short", "status": "MADE"}])
    add("vidfilm", pub); add("vid1", D(1)); row = next(r for r in core.store().rows("Specials") if r["id"] == "SH2")
    assert "between" in SC.post_wait(row, D(4)) and SC.post_wait(row, D(6.01)) == ""; setting("OWN_SCENES_ON", "FALSE"); assert SC.post_wait(row, D(4)) == ""
    setting("OWN_SCENES_ON", "TRUE"); add("vidother", D(3)); assert SC.post_wait(row, D(4)) == ""


def test_a_short_that_goes_with_its_film_is_cut_from_the_films_little_stories(monkeypatch):
    one = ONE._One({"id": "F", "title": "t"}, {}, {}, "."); assert one._marks("F") == {}      # a tree that knows no little stories
    monkeypatch.setattr(SC, "pick_scenes", lambda *a, marks=None, **k: []); monkeypatch.setattr(SC, "marks_kept", lambda *a: [{"first": 1, "last": 4}], raising=False); assert one._marks("F") == {"marks": [{"first": 1, "last": 4}]}


def test_the_window_is_cut_out_of_the_clip_and_goes_through_the_sharpener(tmp_path, monkeypatch):
    src = str(clip(tmp_path / "a.mp4", [lambda u: (.35 + .22 * u, .5, .12)])); sizes = set(); monkeypatch.setattr(OV, "_net", lambda: None)
    monkeypatch.setattr(OV, "_sharper", lambda net: lambda im: sizes.add(im.shape) or cv2.resize(im, (1080, 1920)))
    dest, still = str(tmp_path / "b.mp4"), str(tmp_path / "b.png"); OV.cut(src, [.19, .41], dest, still); pics = OV.moments(dest); assert len(pics) == OV.MOMENTS and pics[0].shape == (1920, 1080, 3) and len(sizes) == 1
    from whatifs import facewhole as FW
    for im in (pics[0], pics[-1]): (x, y, r), = FW.rounds(im); assert abs(x - .5) < .06 and abs(y - .5) < .02      # the head stays in the middle: the window went along, the whole height is there
    assert abs(float(np.median(pics[0][50:200, 50:200, 0])) - 90) < 6 and cv2.imread(still).shape == (1920, 1080, 3)      # and the colours are the painted ones
    monkeypatch.setattr(OV, "_sharper", lambda net: lambda im: 1 / 0)
    with pytest.raises(ZeroDivisionError): OV.cut(src, [.2, .2], str(tmp_path / "c.mp4"), still)
