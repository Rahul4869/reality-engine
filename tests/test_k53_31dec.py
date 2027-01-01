"""JOB K53, the pipeline alone for a month: one film stops no other, a passed film stays on its road, nothing kept is drawn or bought again, no two jobs write one paper. No key, no network."""
import datetime as dt, json, os, sys
from collections import Counter
import pytest
from whatifs import comicfilm as CF, core, publicdoor as DOOR, publish as PUB, release as REL, setfilm as SF, setplan as SPL, shorts2 as SH, storyshort as ST
from tests.test_comicfilm import NOW, bought_drawings, paper, road, row, script      # road, bought_drawings: fixtures
from tests.test_great_30dec import purse                                             # a fixture
from tests.test_paintalive_30dec import _eye, _film, _took

H = lambda n: dt.timedelta(hours=n)
D = dt.timedelta(days=1)
VOID = ("void", {"why": "the looks could not be made: TimeoutError", "faults": [], "mend": []})


def measured(monkeypatch, found=(), fails=0):
    """Code's own measures of the stand-in check: `found` faults; the first `fails` readings cannot measure the file."""
    cc = sys.modules["whatifs.comiccheck"]; left = [fails]; core.set_setting("COMIC_OPEN_MOST", "1")      # one film alone in the making: a second one beside it has its own tests
    def code_faults(path, rec):
        assert os.path.isfile(path)
        if left[0]: left[0] -= 1; raise RuntimeError("the film has no length")
        return list(found), {}
    monkeypatch.setattr(cc, "code_faults", code_faults, raising=False); monkeypatch.setattr(cc, "_mends", lambda f: [m for _f, m in f if m is not None], raising=False)


def checks(road): return sum(1 for c in road.calls if c[0] == "check")
def the_paper(fid): return next(d for r, d in paper() if r["id"] == fid)
def idea(iid): return next(json.loads(r["json"]) for r in ST.rows(CF.IDEA) if r["id"] == iid)
def told(): return [str(r.get("text") or "") for r in core.store().rows("Owner_Actions")]


# ------------------------------------------------------------------ 1. one film stops no other
CARD = "Nobody could watch the film 'The Kettle That Flew' yet, so it is not put up. It is asked again by itself."


def _nobody_watched(road, monkeypatch, where):
    """Three voids in a row at `where` ("check" or "door") and code's measures find nothing: -> (the film's id, which maker each of the three was asked of)."""
    measured(monkeypatch); cc = sys.modules["whatifs.comiccheck"]; asked = []
    if where == "check":
        usual = cc.verdict
        monkeypatch.setattr(cc, "verdict", lambda rec, path=None: asked.append(bool(getattr(cc, "OTHER", False))) or usual(rec, path)); road.verdicts += [VOID] * 3
    else:
        usual = DOOR._judge()
        monkeypatch.setattr(DOOR, "_judge", lambda: lambda *a: asked.append(bool(getattr(cc, "OTHER", False))) or usual(*a)); road.door += [("void", {"why": "x"})] * 3
    a = CF.run(NOW); assert a.get("waits") and CF.due(NOW + H(1)) == "", a      # a paid look is not asked every hour (VOID_RESTS)
    CF.run(NOW + H(25)); c = CF.run(NOW + H(50))
    assert not c["ok"] and c["id"] == a["id"] and not road.up, c      # not public
    assert DOOR.verdict(c["id"])[0] == "void" and CF.current() is None and idea("idea-kettle")["kept"] == c["id"] and told().count(CARD) == 1
    return c["id"], asked[:3]


@pytest.mark.parametrize("where", ["check", "door"])
def test_three_voids_and_clean_measures_no_film_goes_public_that_nobody_watched(road, monkeypatch, where):
    fid, asked = _nobody_watched(road, monkeypatch, where)
    assert asked == [False, False, True], asked      # one of the three, the last, is asked of another maker's model
    n = CF.run(NOW + H(75)); assert n["ok"] and n["id"] != fid and len(road.up) == 1, n      # the next film begins
    if where == "check": road.verdicts += [VOID]
    else: road.door += [("void", {"why": "x"})]
    r = CF.run(NOW + H(100)); assert r["id"] == fid and r.get("waits"), r      # its turn again: asked anew, its voids count from 0: one void only waits
    assert CF.current()["id"] == fid and the_paper(fid)["void_looks" if where == "check" else "void_doors"] == 1
    r = CF.run(NOW + H(125)); assert r["ok"] and r["id"] == fid and len(road.up) == 2 and DOOR.verdict(fid)[0] == "pass", r      # a pass then goes public
    assert told().count(CARD) == 1


@pytest.mark.parametrize("where", ["check", "door"])
def test_three_voids_and_a_grave_fault_are_mended_as_before(road, monkeypatch, where):
    measured(monkeypatch, found=[("at 3 s: black: the picture is black", {"scene": 0})])
    (road.verdicts if where == "check" else road.door).extend([VOID if where == "check" else ("void", {"why": "x"})] * 3)
    CF.run(NOW); CF.run(NOW + H(25)); c = CF.run(NOW + H(50))
    assert c["ok"] and road.drawn.count(0) == 2 and road.up and told().count(CARD) == 0, c      # the named scene drawn again, then judged and passed


def test_codes_own_measures_may_say_no_and_never_yes(road, monkeypatch, tmp_path):
    (tmp_path / "f.mp4").write_bytes(b"x"); said = lambda: CF._no_judge({"id": "SC1"}, {}, str(tmp_path / "f.mp4"), {})[0]
    measured(monkeypatch, found=[("at 3 s: black: the picture is black", None)]); assert said() == "fail"
    measured(monkeypatch, found=[("at 3 s: still: 40 s stand still", None)]); assert said() == "unseen"
    measured(monkeypatch); assert said() == "unseen"
    measured(monkeypatch, fails=1); assert said() == "void"


def test_the_page_is_asked_of_another_makers_model_in_place_of_the_usual_road(monkeypatch):
    from whatifs import comiccheck as CC, models as M
    asked, usual = [], []; monkeypatch.setattr(CC, "_see", lambda *a: usual.append(1) or {"broken": []})
    monkeypatch.setattr(M, "ask_watch", lambda role, system, prompt, views, **k: asked.append(role) or {"broken": []})
    assert M.chain_for(CC.OTHER_ROLE)[0][0] != "g" and CC._see_other("page.jpg", "p", "SC1") and asked == ["look_claude"] and not usual
    monkeypatch.setattr(CC, "SURE_ROOM", lambda inr: False); assert CC._see_other("page.jpg", "p", "SC1") and len(asked) == 1 and usual == [1]      # no room in the film's money
    monkeypatch.setattr(CC, "SURE_ROOM", None); monkeypatch.setattr(M, "ask_watch", lambda *a, **k: 1 / 0); assert CC._see_other("page.jpg", "p", "SC1") and usual == [1, 1]      # nothing booked
    spent = iter([0.0, 6.0]); monkeypatch.setattr(core, "month_spend", lambda provider=None: next(spent))
    assert CC._see_other("page.jpg", "p", "SC1") is None and usual == [1, 1]      # paid and useless: not bought twice


def test_a_file_that_cannot_be_measured_is_joined_once_from_its_kept_parts(road, monkeypatch):
    measured(monkeypatch, fails=1); road.verdicts += [VOID] * 3
    CF.run(NOW); CF.run(NOW + H(25)); drawn = list(road.drawn); c = CF.run(NOW + H(50))
    assert c["ok"] and checks(road) == 4 and road.drawn == drawn, c      # joined again and judged again; nothing is drawn twice
    assert sum(1 for x in road.calls if x[0] == "scenes") >= 2 and the_paper(c["id"])["rejoined"]


def test_a_held_film_is_laid_aside_kept_and_comes_back_after_the_next_one(road):
    p = {"id": "SC1", "idea": "idea-kettle", "title": "The Kettle That Flew", "step": "check", "jobs": 1, "rounds": 0, "flowing": True}
    SPL._row(CF.IDEA, "idea-kettle", NOW, json=SPL._js(dict(idea("idea-kettle"), state="taken"))); CF._keep(p, NOW)
    SPL._row(SF.MADE, "SC1|voice", NOW, short_id="drive:v", json="{}")      # its voice is paid
    why = "its check gave no verdict"
    assert all(CF._waited_out(p, why, NOW + n * D) is None for n in (0, 3, 5)) and CF.current()["id"] == "SC1" or CF._waited_out(p, why, NOW)
    assert CF._waited_out(p, "money: no room", NOW + 7 * D) is None      # the month's money never lays it aside
    assert CF._waited_out(p, why, NOW + 8 * D) is None and CF._waited_out(p, why, NOW + 11 * D)["id"] == "SC1"
    assert CF.current() is None and idea("idea-kettle")["kept"] == "SC1" and sum("is set aside for now" in t for t in told()) == 1
    q = CF.begin(NOW + 11 * D); assert q["idea"] == "idea-spoon" and q["id"] != "SC1"      # the next film begins
    assert CF._again_due(NOW + 11 * D) is None and CF._again_due(NOW + 40 * D)[1]["kept"] == "SC1"      # not before the next film is made, or a new month
    CF._close(q, f"made: {q['id']}", NOW + 12 * D)
    back = CF.begin(NOW + 13 * D)
    assert back["id"] == "SC1" and back["step"] == "check" and "voice" in SF._rows(back) and "laid" not in idea("idea-kettle")


# ------------------------------------------------------------------ 2. a passed film stays on its road
def _passed_and_never_asked(road, monkeypatch, setting):
    """A film made and passed whose upload was only late: YouTube was never asked."""
    for k, v in (("POST_BY_HAND_ON", "TRUE"), ("YT_CHANNEL_MARK", "x" * 16), ("PAUSED", "FALSE")): setting(k, v)
    seen = []; monkeypatch.setattr(PUB, "on_channel", lambda title, since=None: seen.append(title) or road.on_channel)
    road.on_channel = ""; real = CF.send
    monkeypatch.setattr(CF, "send", lambda r, private, now=None: {"status": r["status"]})      # another film first, a refused start of the job, ...
    fid = CF.run(NOW)["id"]; monkeypatch.setattr(CF, "send", real)
    assert row(fid)["status"] == DOOR.NO_VERDICT and not road.up
    return fid, seen


def test_a_late_film_keeps_its_road_and_the_card_goes_out_beside_it(road, monkeypatch, setting):
    fid, seen = _passed_and_never_asked(road, monkeypatch, setting); late = core.now_utc()
    assert REL.by_phone(late + H(25)) == 0 and row(fid)["status"] == DOOR.NO_VERDICT and CF.unsent(late)["id"] == fid
    assert REL.by_phone(late + H(73)) == 1 and REL.by_phone(late + H(80)) == 0      # one card
    assert row(fid)["status"] == DOOR.NO_VERDICT and CF.unsent(late)["id"] == fid and CF.phone_card(fid)
    seen.clear(); assert CF.run(NOW + H(4))["ok"] and len(road.up) == 1 and seen      # the channel is asked first, then it goes up
    assert CF.phone_card(fid)["status"] == "ANSWERED"


def test_what_he_put_up_or_says_he_did_is_never_sent_again(road, monkeypatch, setting):
    from whatifs import notify as NT
    fid, _seen = _passed_and_never_asked(road, monkeypatch, setting); REL.by_phone(core.now_utc() + H(73))
    road.on_channel = "vidHIM"; monkeypatch.setattr(PUB, "yt_status", lambda v: "private")
    CF.run(NOW + H(4)); assert not road.up and row(fid)["status"] == SH.HAND_WAITS      # up, not yet public
    assert CF.come_back(NOW + H(30)) == 0 and row(fid)["status"] == SH.HAND_WAITS
    core.store().update("Specials", "id", fid, {"status": DOOR.NO_VERDICT}); road.on_channel = ""
    core.store().update("Owner_Actions", "id", CF.phone_card(fid)["id"], {"status": "ANSWERED", "answer": "OK"})
    assert CF.unsent(NOW + H(40)) is None and not road.up


def test_a_late_film_holds_no_other_film_up(road, monkeypatch, setting):
    fid, _seen = _passed_and_never_asked(road, monkeypatch, setting); monkeypatch.setattr(PUB, "channel_print", lambda: None)      # still not sent
    r = CF.run(core.now_utc() + H(25))
    assert r.get("id") != fid and r.get("ok") is True and row(fid)["status"] == DOOR.NO_VERDICT, r      # tried first, then the next film is made


def test_a_refused_film_comes_back_at_a_later_visit_once_a_day_and_never_in_a_strike(road, monkeypatch, setting):
    from whatifs import lastday as LD
    fid, _seen = _passed_and_never_asked(road, monkeypatch, setting)
    held = lambda: core.store().update("Specials", "id", fid, {"status": "HELD (its upload broke 4 times)"})
    held(); CF._try(fid, {"yt_no": True, "again": True, "first": core.iso(NOW)}, NOW)
    monkeypatch.setattr(LD, "strike_until", lambda now=None: NOW + 9 * D); assert CF.come_back(NOW + D) == 0
    monkeypatch.setattr(LD, "strike_until", lambda now=None: None)
    CF.by_hand_tick(NOW + D); assert row(fid)["status"] == CF.SENDING and CF.unsent(NOW + D)["id"] == fid
    held(); assert CF.come_back(NOW + D + H(1)) == 0 and CF.come_back(NOW + D + H(25)) == 1
    # one a card took although YouTube was never asked waits for its job again
    core.store().update("Specials", "id", fid, {"status": SH.HAND_WAITS}); CF._try(fid, {}, NOW)
    core.store().append("Owner_Actions", [{"id": "c1", "kind": "post_film", "dedupe_key": f"special|{fid}", "status": "OPEN", "buttons": '[["Done","OK"]]'}])
    assert CF.come_back(NOW + 3 * D) == 1 and row(fid)["status"] == DOOR.NO_VERDICT


# ------------------------------------------------------------------ 3. only what is missing is drawn
def test_a_machine_draws_only_the_segments_that_are_not_kept(monkeypatch):
    from whatifs import comicshots as CS, paintfilm as PF, stagejob as SJ
    segs = [{"frames": 30, "shot": k} for k in range(8)]; names = [f"pscene{k:03d}_x.mp4" for k in range(8)]
    for n, f in (("is_painted", lambda s: True), ("segments", lambda s, v=None: segs), ("files", lambda s, v=None: names), ("shares", lambda s, v, n: [set(range(8))]), ("machines", lambda s, v=None: 1),
                 ("fetch_fields", lambda *a: None), ("_voice_data", lambda *a: {})): monkeypatch.setattr(PF, n, f)
    monkeypatch.setattr(SF, "_rows", lambda p: {f"pscene{k:03d}": {"json": json.dumps({"file": names[k]})} for k in range(7)})      # kept: all but the last
    stored, drawn = [], []; monkeypatch.setattr(SF, "_store", lambda p, what, *a, **k: stored.append(what)); monkeypatch.setattr(PF, "_part_task", lambda t: drawn.append(t[0]) or (t[0], True, ""))
    monkeypatch.setattr(SJ, "_film", lambda f, now: ({"id": "SC1"}, "")); monkeypatch.setattr(SJ, "_load", lambda p, wd: ([], {}, {})); monkeypatch.setattr(CS, "end", lambda clock: 8.0)
    assert SJ.part("SC1", 0) == {"ok": True, "made": 1, "failed": []} and drawn == [7] and stored == ["pscene007"]


# ------------------------------------------------------------------ 4. a bought clip the look refused
def test_a_refused_bought_scene_is_bought_at_most_once_more_and_in_other_words(purse, tmp_path):
    purse.setting("PAINT_GREAT_CLIPS", "12"); s, p, had = _film(tmp_path), {"id": "F"}, None
    for _run in range(4):      # every look says no; `had` is lost the second time, as after a killed job
        had = PA_order(p, s, tmp_path, had if _run != 1 else None)
    per_scene = Counter(start for _k, _t, start in purse.bought); texts = [(t, start) for _k, t, start in purse.bought]
    assert len(per_scene) == 5 and set(per_scene.values()) == {2} and len(set(texts)) == len(texts), per_scene
    assert sorted(map(len, p["great_sold"].values())) == [2] * 5


def test_the_second_purchase_stays_inside_the_films_number(purse, tmp_path):
    purse.setting("PAINT_GREAT_CLIPS", "7"); s, p, had = _film(tmp_path), {"id": "F"}, None
    for _run in range(3): had = PA_order(p, s, tmp_path, had if _run != 1 else None)
    assert len(purse.bought) == 7, len(purse.bought)


def PA_order(p, s, tmp_path, had):
    from whatifs import paintalive as PA
    return PA.order(p, s, str(tmp_path), take=_took(tmp_path), ask=_eye(no=(1, 2, 3, 4, 5)), room=1.85, had=had)


# ------------------------------------------------------------------ 5. two jobs, one paper
def test_a_paper_a_film_began_meanwhile_is_not_written_over(road, monkeypatch, tmp_path):
    from whatifs import comicwrite as CW
    p = {"id": "SC9", "idea": "idea-kettle", "title": "T", "step": "ready", "jobs": 0, "rounds": 0, "plan": {"title": "T", "wish": "w"}, "law": []}
    CF._keep(p, NOW); monkeypatch.setattr(CW, "new_points", lambda law=None: ["a new point"])
    def write(*a, **k):
        SPL._row(CF.PAPER, "SC9", NOW, json=SPL._js(dict(p, step="voice", begun="now")))      # special.yml begins it in the same minute
        return script()
    monkeypatch.setattr(CW, "run", write); stored = []; monkeypatch.setattr(SF, "_store", lambda p, what, *a, **k: stored.append(what))
    CF._relaw(dict(p), str(tmp_path), {}, NOW)
    assert "script" not in stored and not (tmp_path / "script.json").exists()
    assert the_paper("SC9")["step"] == "voice" and the_paper("SC9")["begun"] == "now"


def test_write_ahead_never_mends_the_paper_whose_film_is_due(road, monkeypatch, setting):
    from whatifs import comicwrite as CW
    from whatifs.org import finance as FIN
    setting("COMIC_PAPERS_ON", "TRUE")
    for k in (1, 2): CF._keep({"id": f"SC{k}", "idea": "", "title": "T", "step": "ready"}, NOW + dt.timedelta(seconds=k))
    for n, f in (("_due_soon", lambda now: True), ("_no_paper", lambda now: "the stock is full"), ("old_paper", lambda p: ""), ("method_off", lambda: "")): monkeypatch.setattr(CF, n, f)
    monkeypatch.setattr(CW, "new_points", lambda law=None: ["x"]); monkeypatch.setattr(FIN, "wide_run", lambda lane, est, fn, now=None: ("ran", fn()))
    seen = []; monkeypatch.setattr(CF, "_relaw", lambda p, *a, **k: seen.append(p["id"])); monkeypatch.setattr(SF, "_back", lambda *a, **k: {})
    CF.write_ahead(NOW)
    assert seen == ["SC2"], seen
