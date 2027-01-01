"""Four rules on a painted long film (28 Dec 2026): a mend is not lost to a moved bound; a safe shot is not a finished film;
a paid picture never blocks for ever; a painted film's pictures are at half price whatever its slot, and no idea is burnt by
a price."""
import datetime as dt
from pathlib import Path
from types import SimpleNamespace

import pytest
import time_machine

from whatifs import comicfilm as CF, core, models as M, paintfilm as PF, paintplan as PP, sellers as SL
from tests.test_painted_audit_3 import NOW, painted      # noqa: F401 (fixture)


def _shot(n, a, b, camera, lines=None):
    return {"n": n, "lines": lines or [n], "t0": a, "t1": b, "secs": b - a, "camera": camera,
            "layers": [{"piece": "sky", "cover": True}], "hits": []}


def _film_of(shots, seconds):
    script = {"lines": [{"who": "Ana", "say": "The gate shakes."} for _ in range(len(shots))], "rows": [],
              "painted": {"shots": shots, "plans": [PP.plan(s, {}) for s in shots]}}
    clock = [(s["t0"], s["t1"]) for s in shots]
    return script, {"seconds": seconds, "clock": clock}


# ------------------------------------------------------------------ A
def test_a_mend_whose_bounds_moved_a_tenth_takes_the_old_times(painted, monkeypatch):
    script, v = _film_of([_shot(1, 0, 40, "still"), _shot(2, 40, 50, "still")], 50)
    monkeypatch.setattr(CF, "_pays", lambda *a: None)
    monkeypatch.setattr(PP, "shots", lambda *a, **k: [_shot(1, 0, 40.1, "push"), _shot(2, 40.1, 50, "pull")])
    assert PF.replan(painted, script, [1], v=v) == [1]
    got = script["painted"]["shots"][1]
    assert (got["camera"], got["t0"], got["t1"]) == ("pull", 40, 50)


def test_a_mend_that_matches_no_shot_is_written_on_the_films_record(painted, monkeypatch):
    script, v = _film_of([_shot(1, 0, 40, "still"), _shot(2, 40, 50, "still")], 50)
    monkeypatch.setattr(CF, "_pays", lambda *a: None)
    monkeypatch.setattr(PP, "shots", lambda *a, **k: [_shot(1, 0, 50, "pull", lines=[1, 2])])
    assert PF.replan(painted, script, [1], v=v) == []
    assert painted["mend_not_taken"] == [2]


# ------------------------------------------------------------------ B
def _prepared(p, tmp_path, monkeypatch, safe_lines, visits, n=14):
    """prepare() on a film of n lines of 6 s whose writer's answer is safe at safe_lines (1-based), `visits` times, each visit two days after the last
    (M15b: the missing shots are asked on the next working day, and here that ask brings nothing)."""
    names = ["ana_stand", "ana_kneel", "ana_lift", "ana_rest"]
    script = {"drawer": "stage", "rows": [], "lines": [{"who": "Ana", "place": "yard", "say": "I keep the gate open."} for _ in range(n)],
              "painted": {"sheets": [{"id": "ana", "kind": "figure", "of": "ana", "ready": True, "fields": [{"name": n} for n in names]}],
                          "fields": {n: {"pic": n + ".png"} for n in names}}}
    v = {"clock": [(i * 6.0, (i + 1) * 6.0) for i in range(n)], "seconds": n * 6.0}
    asked = []

    def shots(*a, **k):
        asked.append(1)
        return [dict(_shot(i + 1, i * 6.0, (i + 1) * 6.0, "pull"), safe=(i + 1) in safe_lines) for i in range(n)]
    monkeypatch.setattr(PP, "shots", shots)
    monkeypatch.setattr(PP, "shots_missing", lambda *a, **k: asked.append(1) or {})
    ends = []
    for visit in range(visits):
        with time_machine.travel(dt.datetime(2026, 12, 28, 9, tzinfo=dt.timezone.utc) + dt.timedelta(days=2 * visit), tick=False):
            try:
                PF.prepare(p, script, v, str(tmp_path))
                ends.append("ready")
            except CF.Waits:
                ends.append("waits")
            except CF.Held:
                ends.append("held")
    return ends, asked, script


def test_a_safe_shot_in_the_opening_is_made_again_and_then_holds_the_film(painted, tmp_path, monkeypatch):
    ends, asked, script = _prepared(painted, tmp_path, monkeypatch, {2}, 2)
    assert ends == ["waits", "held"] and len(asked) == 2 and not script["painted"]["plans"]


def test_one_safe_shot_after_half_a_minute_passes(painted, tmp_path, monkeypatch):
    ends, asked, _script = _prepared(painted, tmp_path, monkeypatch, {8}, 1)
    assert ends == ["ready"] and len(asked) == 2      # K37: the one stand-in shot is asked for once more before the film goes on


def test_two_stand_ins_side_by_side_are_not_a_finished_film(painted, tmp_path, monkeypatch):
    ends, _asked, _script = _prepared(painted, tmp_path, monkeypatch, {7, 8}, 1)
    assert ends == ["waits"]


def test_two_stand_ins_apart_pass_as_the_neighbours_painting_nearer(painted, tmp_path, monkeypatch):
    ends, _asked, script = _prepared(painted, tmp_path, monkeypatch, {7, 9}, 1, n=24)
    assert ends == ["ready"] and script["painted"]["safe"] == [6, 8]
    stand, before = script["painted"]["shots"][6], script["painted"]["shots"][5]
    assert (stand["t0"], stand["t1"], stand["camera"]) == (36.0, 42.0, before["camera"])


# ------------------------------------------------------------------ C
def _order(tmp_path, monkeypatch, p, hours, state="JOB_STATE_PENDING", paid=False, fits=True, cancel="JOB_STATE_CANCELLED"):
    import requests
    kind, slot = "pic_google_wide2k", f"{p['id']}|sheet|ana|0"
    store = core.store()
    store.append("Text_Batches", [{"ts": core.iso(NOW), "key": SL.PIC_LATER + slot, "batch_id": "batches/a", "state": "open", "usd": 0.09, "model": "test-image"}])
    if paid:
        row = SL._pic_row(SL.PIC_LATER + slot)
        store.append("Cost_Log", [{"cid": SL._pic_cid(row)}])
    monkeypatch.setattr(requests, "get", lambda *a, **k: SimpleNamespace(status_code=200, json=lambda: {"metadata": {"state": state}}))
    monkeypatch.setattr(SL, "_pic_cancel_and_reread", lambda *a: {"metadata": {"state": cancel}})
    bought = []
    monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, **k: bought.append(1) or Path(path).write_bytes(b"x"))
    for _ in range(2):
        try:
            SL.picture_later(kind, "Ana", p["id"], tmp_path / "ana.png", slot=slot, p=p, now=NOW + dt.timedelta(hours=hours), pays=lambda need: fits)
        except SL.PictureLater:
            pass
    return len(bought)


def test_a_paid_picture_unreadable_for_two_days_is_ordered_once_more(painted, tmp_path, monkeypatch):
    assert _order(tmp_path, monkeypatch, painted, 49, state="JOB_STATE_FAILED", paid=True) == 1


def test_a_paid_picture_unreadable_for_one_day_still_waits(painted, tmp_path, monkeypatch):
    assert _order(tmp_path, monkeypatch, painted, 30, state="JOB_STATE_FAILED", paid=True) == 0


# ------------------------------------------------------------------ D
def test_a_painted_films_pictures_are_at_half_price_whatever_its_slot_and_payer(painted):
    near = {"id": "SCNEW", "ahead": False, "step": "voice", "slot_at": core.iso(core.now_utc() + dt.timedelta(hours=10))}
    assert SL.picture_later_on(near) and SL.picture_later_on({"id": "SCNEW"})
    assert not SL.picture_later_on(dict(near, painted_fallback="x"))
    assert not CF._masters_wait(near)      # Claude's steps still follow the slot


def test_an_order_out_26_hours_is_bought_direct_once(painted, tmp_path, monkeypatch):
    assert _order(tmp_path, monkeypatch, painted, 27) == 1


def test_an_order_out_25_hours_waits(painted, tmp_path, monkeypatch):
    assert _order(tmp_path, monkeypatch, painted, 25) == 0


def test_a_direct_price_that_does_not_fit_leaves_the_order_waiting(painted, tmp_path, monkeypatch):
    assert _order(tmp_path, monkeypatch, painted, 40, fits=False) == 0


def _run(p, tmp_path, monkeypatch, fault):
    from whatifs import governor as G, notify as NT
    sent = []
    monkeypatch.setattr(CF, "current", lambda: p); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [p] if y])
    monkeypatch.setattr(CF, "WORK", str(tmp_path))
    monkeypatch.setattr(CF, "_keep", lambda q, now=None: None)
    monkeypatch.setattr(G, "film_holds", lambda *a: True)
    monkeypatch.setattr(G, "film_over", lambda: None)
    monkeypatch.setattr(NT, "send", lambda kind, words, **kw: sent.append(kind))

    def make(*a, **k):
        raise fault
    monkeypatch.setattr(CF, "make", make)
    return CF._film(NOW, False), sent


def test_while_a_films_order_is_out_the_machines_are_free(painted, tmp_path, monkeypatch, setting):
    setting("COMIC_ON", "TRUE")
    _run(painted, tmp_path, monkeypatch, SL.PictureLater("2 painted sheet orders out"))
    assert painted["after"] == core.iso(NOW + dt.timedelta(hours=CF.ORDER_REST_H))
    monkeypatch.setattr(CF, "unsent", lambda now: [])
    monkeypatch.setattr(CF, "_file_asked", lambda: False)
    assert CF.due(NOW) == ""
    assert CF.due(NOW + dt.timedelta(hours=CF.ORDER_REST_H, minutes=1)) == "film"


def test_a_price_refusal_before_anything_is_paid_burns_no_idea(painted, tmp_path, monkeypatch):
    painted.pop("seconds"); painted["step"] = "writing"
    monkeypatch.setattr(CF, "_had", lambda fid: 0.0)
    got, sent = _run(painted, tmp_path, monkeypatch, CF.Held("money: the film would pass Rs 450"))
    assert "money" in got["waits"] and not painted.get("closed") and painted["ahead"] and not sent


def test_a_film_whose_every_order_takes_its_longest_is_finished_in_two_days(painted, tmp_path, monkeypatch):
    import requests
    from whatifs import governor as G, notify as NT
    spent, orders = [200.0], []
    monkeypatch.setattr(CF, "_had", lambda fid: spent[0])
    monkeypatch.setattr(SL, "FAKE", False)
    monkeypatch.setattr(SL, "door", lambda kind: (True, ""))
    monkeypatch.setattr(SL.SK, "_refused", lambda *a: "")
    monkeypatch.setattr(SL.SK, "_key", lambda who: "k")
    monkeypatch.setattr(requests, "post", lambda *a, **k: SimpleNamespace(status_code=200, json=lambda: orders.append(1) or {"name": f"batches/{len(orders)}"}))
    monkeypatch.setattr(requests, "get", lambda *a, **k: SimpleNamespace(status_code=200, json=lambda: {"metadata": {"state": "JOB_STATE_PENDING"}}))
    monkeypatch.setattr(SL, "_pic_cancel_and_reread", lambda *a: {"metadata": {"state": "JOB_STATE_CANCELLED"}})
    direct = []
    monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, **k: direct.append(1) or spent.__setitem__(0, spent[0] + 8.0) or Path(path).write_bytes(b"x"))
    monkeypatch.setattr(CF, "current", lambda: painted); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [painted] if y])
    monkeypatch.setattr(CF, "WORK", str(tmp_path))
    monkeypatch.setattr(CF, "_keep", lambda q, now=None: None)
    monkeypatch.setattr(G, "film_holds", lambda *a: True)
    monkeypatch.setattr(G, "film_over", lambda: None)
    monkeypatch.setattr(NT, "send", lambda *a, **k: None)
    now, done = [NOW], []

    def make(p, *a, **k):
        for wave in range(5):
            path = tmp_path / f"w{wave}.png"
            if not path.exists():
                SL.picture_later("pic_google_wide2k", "Ana", p["id"], path, slot=f"{p['id']}|sheet|w{wave}|0", p=p, now=now[0])
        done.append(1)
        raise CF.Waits("done goes on from here")
    monkeypatch.setattr(CF, "make", make)
    for _ in range(40):
        CF._film(now[0], False)
        if done:
            break
        now[0] = now[0] + dt.timedelta(hours=CF.ORDER_REST_H)
    assert done and now[0] - NOW <= dt.timedelta(hours=48) and len(direct) == 5 and spent[0] <= 450
