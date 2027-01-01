"""K46 (1): nothing in a finished painted film stands still: asked again, asked once more as a simpler view, then told by the moving view beside it; too few good clips keep the film private. See docs/CURRENT/SYSTEM.md."""
import copy, json
import datetime as dt

import cv2, numpy as np, pytest

from whatifs import comicfilm as CF, core, notify as NT, paintalive as PA

CLIP = 5.0


def view(k, secs=3.0, ground=None, beings=1):
    return {"secs": secs, "w": 1920, "h": 1080, "fps": 30, "layers": [{"pic": ground or f"g{k}.png"}] + [{"pic": f"b{k}_{n}.png", "at": [0.3 + 0.3 * n, 0.6], "size": 0.3 - 0.1 * n} for n in range(beings)]}


def clip(k, secs=CLIP, head=0.0): return {"pic": f"fields/alive_v{k}.mp4", "still": f"fields/alive_v{k}.png", "secs": secs, "head": head}


def known_for(plans, good, **more):
    return dict({"pics": {}, "views": {PA.name_of(plans[k]): clip(k, **more) for k in good}, "cut": True}, asked=len(plans))


def drawn(plans, secs=None):
    """[(seconds, its clip, the clip second it starts at, the clip second it ends at)] of the film as its segments are cut."""
    out = []
    for plan in plans:
        got = PA.covered(plan)
        for x in got if isinstance(got, list) else [got]:
            films = [q["film"] for q in x.get("layers") or [] if isinstance(q, dict) and q.get("film")]
            if not films: out.append((float(x["secs"]), "", 0.0, 0.0)); continue
            f = films[0]; begin = float((x.get("trim") or {}).get("skip") or 0); lead = max(0.0, begin - f["t0"])
            out.append((float(x["secs"]), f["pic"], f["speed"] * (f["skip"] + lead), f["speed"] * (f["skip"] + lead + float(x["secs"]))))
    return out


def nothing_stands(plans, total):
    got = drawn(plans)
    assert all(pic for _s, pic, _a, _b in got), got
    assert all(b <= CLIP + 1e-6 for _s, _p, _a, b in got), got      # never past a clip's end: a held last picture stands
    assert sum(s for s, *_ in got) == pytest.approx(total), got
    for x in [z for p in plans for z in (lambda g: g if isinstance(g, list) else [g])(PA.covered(p))]:
        push = (x.get("cam") or {}).get("push")
        assert not push or x.get("was") is not None or push[0] == push[1] or PA.moving(x), x.get("cam")
    return got


def test_a_view_without_a_clip_is_told_by_the_clip_before_running_on():
    plans = [view(0), view(1), view(2)]; k = known_for(plans, (0, 2))
    assert PA.lay(plans, k) == 2 and PA.cover(plans, k) == 0
    got = nothing_stands(plans, 9.0)
    assert [p for _s, p, _a, _b in got] == ["fields/alive_v0.mp4", "fields/alive_v0.mp4", "fields/alive_v2.mp4", "fields/alive_v2.mp4"]      # 2 s unused on each side, 3 needed: both, at their own speed
    assert got[1][2] == pytest.approx(got[0][3]) and got[3][2] == pytest.approx(got[2][3])      # each from the very second it had reached


def test_with_seconds_to_spare_it_runs_on_at_its_own_speed():
    plans = [view(0, 2.0), view(1, 2.0), view(2, 2.0)]; k = known_for(plans, (0, 2))
    PA.lay(plans, k); assert PA.cover(plans, k) == 0
    got = nothing_stands(plans, 6.0)
    assert got[0][1] == got[1][1] == "fields/alive_v0.mp4" and got[1][3] == pytest.approx(4.0) and got[0][3] - got[0][2] == pytest.approx(2.0)


def test_the_first_view_is_told_by_the_one_after_it_cut_from_its_unused_seconds():
    plans = [view(0, 1.5), view(1, 2.0)]; k = known_for(plans, (1,))
    PA.lay(plans, k); assert PA.cover(plans, k) == 0
    got = nothing_stands(plans, 3.5)
    assert got[0][1] == got[1][1] == "fields/alive_v1.mp4" and got[0][2] == pytest.approx(0.0) and got[1][2] == pytest.approx(got[0][3])


def test_a_view_longer_than_its_clip_carries_does_not_end_on_a_held_picture():
    plans = [view(0, 10.0), view(1, 2.0)]; k = known_for(plans, (0, 1))
    PA.lay(plans, k); assert PA.cover(plans, k) == 0
    nothing_stands(plans, 12.0)


def test_when_no_neighbour_can_carry_it_the_view_is_counted_and_left():
    plans = [view(0, 4.0), view(1, 9.0), view(2, 4.0)]; k = known_for(plans, (0, 2))
    PA.lay(plans, k); assert PA.cover(plans, k) == 1


def test_laid_again_it_says_the_same():
    plans = [view(0), view(1), view(2)]; k = known_for(plans, (0, 2))
    PA._place(plans, k); one = copy.deepcopy(plans); PA._place(plans, k)
    assert plans == one


def test_the_simpler_view_has_the_doer_alone():
    x = view(0, beings=3)
    s = PA.simpler(x)
    assert [q["pic"] for q in s["layers"]] == ["g0.png", "b0_0.png"] and PA.name_of(x) != PA.name_of(s)


def test_a_clip_of_the_simpler_view_is_played_for_the_view_it_stands_for():
    plans = [view(0)]; plans[0]["layers"][1]["change"] = {"at": 1}      # a view that is not one picture: only a clip made instead of it may take its place
    k = {"pics": {}, "views": {PA.name_of(plans[0]): dict(clip(0), instead=True)}}
    assert PA.lay(plans, k) == 1 and PA.moving(plans[0])


# ------------------------------------------------------------------ the days, the one more ask, private
@pytest.fixture
def days(monkeypatch, setting):
    sent, kept = [], []
    monkeypatch.setattr(CF, "_keep", lambda p: kept.append(1)); monkeypatch.setattr(NT, "send", lambda kind, text, **k: sent.append(text))
    monkeypatch.setattr(PA, "_shut", lambda *a: "")
    return sent


def film(n, missing):
    plans = [view(k, 2.0) for k in range(n)]
    return {"plans": plans, "shots": [{} for _ in plans], "fields": {}}, known_for(plans, [k for k in range(n) if k not in missing])


def test_one_standing_view_is_asked_for_again_on_three_days_then_once_more(days):
    painted, known = film(20, {7}); known.pop("cut"); p = {"id": "SCK46"}; more = []
    for _day in range(3):
        known["judged"] = 1      # an ask that was judged: since 1 January 2027 only these count
        with pytest.raises(CF.Waits): PA._enough(p, painted, known, more=lambda k: more.append(1) or {})
    known["judged"] = 1; PA._enough(p, painted, known, more=lambda k: more.append(1) or {})
    assert more == [1] and known["cut"] and not p.get("still") and not days


def test_110_views_with_20_without_a_clip_stay_private(days):
    painted, known = film(110, set(range(0, 100, 5))); known.pop("cut"); p = {"id": "SCK46", "alive_days": 3, "alive_asks": 4}
    PA._enough(p, painted, known, more=lambda k: {})
    assert p["still"] and len(days) == 1 and "private" in days[0] and "82%" in days[0]


def test_110_views_of_which_the_simpler_asks_bring_enough_home_go_out(days):
    missing = set(range(0, 100, 5)); painted, known = film(110, missing); known.pop("cut"); p = {"id": "SCK46", "alive_days": 3, "alive_asks": 4}
    home = {PA.name_of(painted["plans"][k]): dict(clip(k), instead=True) for k in sorted(missing)[:4]}
    PA._enough(p, painted, known, more=lambda k: {"views": {**k["views"], **home}})
    assert not p.get("still") and not days and PA.share(painted["plans"], known) == pytest.approx(94 / 110)
    PA._place(painted["plans"], known); nothing_stands(painted["plans"], 220.0)


def test_the_end_of_a_too_long_view_may_be_led_into_by_the_view_before():
    plans = [view(0, 2.0), view(1, 10.0), view(2, 8.0)]; k = known_for(plans, (0, 1, 2))
    PA.lay(plans, k); assert PA.cover(plans, k) == 0
    got = nothing_stands(plans, 20.0)
    assert got[1][1] == "fields/alive_v0.mp4" and got[2][1] == "fields/alive_v1.mp4"      # the view before runs on into the long one, whose own clip then plays to its end


def test_the_one_more_ask_is_made_of_the_simpler_picture_and_buys_nothing(tmp_path, monkeypatch):
    from whatifs import freemotion as FM, paintfilm as PF, sellers as SL, setfilm as SF
    from tests.test_k30_still import _ten, _without
    from tests.test_paintalive_30dec import _eye
    monkeypatch.setattr(PF, "_dump", lambda *a: None); monkeypatch.setattr(SF, "_rows", lambda p: {}); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(SF, "_clock", lambda m: None)
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(CF, "_keep", lambda p, now=None: None); monkeypatch.setattr(FM, "credit_left", lambda: 20.0)
    monkeypatch.setattr(SL, "buy", lambda *a, **k: pytest.fail("bought")); monkeypatch.setattr(PA, "great_most", lambda: 2); monkeypatch.setattr(PA, "great_room", lambda *a, **k: True)
    s = _ten(tmp_path); known = {"pics": {f"fields/q{k}.png": {"pic": f"fields/c{k}.mp4", "secs": 2.0, "head": 0.2} for k in range(10) if k != 4}, "views": {}}
    take = _without(tmp_path); got = PA._other_view({"id": "F"}, s, str(tmp_path), take, _eye(), known)
    assert len(take.jobs) == 1 and take.jobs[0]["key"].startswith("o") and len(got["views"]) == 1 and next(iter(got["views"].values()))["instead"] and len(got["pics"]) == 9
    assert PA.share(s["painted"]["plans"], dict(known, **got)) == 1.0


def test_a_day_of_asking_again_counts_as_something_new_so_the_film_is_not_given_up(monkeypatch):
    monkeypatch.setattr(CF.SF, "_rows", lambda p: {"alive": {}}); t = core.now_utc(); p = {"id": "F46", "step": "pictures"}
    for day, hours in ((1, 0), (2, 36), (3, 80)):      # the runs came late: 80 hours for three days of asking
        p["alive_asks"] = day; assert not CF._dry(p, t + dt.timedelta(hours=hours)), day
    assert CF._dry(p, t + dt.timedelta(hours=80 + 24 * core.WAIT_D))      # and the wait still ends


def _bars(path, w=360, h=640, n=49):
    v = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 24, (w, h))
    for k in range(n):
        im = np.full((h, w, 3), 40, np.uint8); im[(k * 11) % (h - 80):(k * 11) % (h - 80) + 80] = (40, 200, 250); v.write(im)
    v.release()


def test_the_short_is_drawn_with_its_missing_view_told_by_the_one_beside_it(tmp_path, monkeypatch):
    from whatifs import paintcut as PC, setfilm as SF
    (tmp_path / "fields").mkdir(); ups = []
    for k in range(8):
        cv2.imwrite(str(tmp_path / "fields" / f"u{k}.png"), np.full((1920, 1080, 3), 60 + 10 * k, np.uint8)); _bars(tmp_path / "fields" / f"c{k}.mp4")
        ups.append({"w": 1080, "h": 1920, "fps": 30, "secs": .5, "layers": [{"pic": f"fields/u{k}.png", "near": 0, "fields": [], "size": 1.06}], "cam": {"push": [1, 1]}, "sweep": [], "sparks": [], "shut": [[0, 0]], "hits": []})
    known = {"pics": {}, "views": {PA.name_of(x): {"pic": f"fields/c{k}.mp4", "still": f"fields/u{k}.png", "secs": 2.04, "head": .2} for k, x in enumerate(ups) if k != 3}}
    monkeypatch.setattr(SF, "_rows", lambda p: {"alive": {"json": json.dumps({"alive": known})}}); monkeypatch.setattr(SF, "_back", lambda *a: None)
    assert PA.phone({"ep": "S46", "alive_asked": True}, ups, {"painted": {}}, str(tmp_path), lambda: None, lambda inr: True) == pytest.approx(7 / 8)
    assert all("film" in x["layers"][0] for x in ups) and sum(x["secs"] for x in ups) == pytest.approx(4.0, abs=.01)
    out = tmp_path / "s.mp4"; PC.draw(ups, str(tmp_path), str(tmp_path / "wd"), str(out)); v = cv2.VideoCapture(str(out)); F = []
    while (got := v.read())[0]: F.append(got[1].astype(int))
    assert abs(len(F) - 120) <= 2 and all(np.abs(F[k] - F[k + 4]).mean() > .5 for k in range(len(F) - 4))      # no stretch of it stands
