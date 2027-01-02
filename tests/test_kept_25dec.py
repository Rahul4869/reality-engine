"""25 Dec 2026, an outside helper's two hard weeks in the simulated world: a job that is killed in the middle loses nothing that is paid, and nothing that was never sent is booked. No key, no network, no money."""
import datetime as dt, errno, json, os, shutil
import pytest
from whatifs import core, governor as G, notify as NT, outbook as OB, release as REL, sellers as SL, shorts2 as SH, silence as SIL, storypics as SP, storyrun as STR, storyshort as ST, storyvoice as SV
from tests import test_orders_out_24dec as TO, test_story_run as TR
from tests.test_orders_out_24dec import fresh, shop      # noqa: F401 - fixture
from tests.test_story_pics import _pic, bad, eye, first, road as pics, scene      # noqa: F401 - fixture
from tests.test_story_run import quick, road      # noqa: F401 - fixture
from tests.test_story_voice import seller      # noqa: F401 - fixture

NOW = dt.datetime(2026, 12, 29, 12, 0, tzinfo=dt.timezone.utc); H = lambda n: dt.timedelta(hours=n)
class Killed(BaseException): """GitHub's machine is gone: no line of ours runs after it."""

# ------------------------------------------------------------------ 1. each clip and picture is kept the moment it is home
@pytest.fixture
def market(pics, monkeypatch):
    """The bought makers alone, one order after the other; `die` = the machine is gone at so many orders of that kind."""
    class M: got, die = [], {}
    m = M(); m.got, m.die = [], {}
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None):
        what = "clip" if kind.startswith("clip") else "picture"; key = seed.split("|")[1]
        if key.isdigit() and sum(w == what and k.isdigit() for w, k in m.got) + 1 == m.die.get(what): raise Killed()
        SL._BOOKED.inr = SL.usd(kind) * core.S("USD_INR", float) / 2
        m.got.append((what, key)); _pic(path, len(m.got)) if what == "picture" else open(path, "wb").write(b"clip %d" % len(m.got)); return path
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(SP, "_all", lambda fn, items: [fn(x) for x in items]); monkeypatch.setattr(SP, "makers", lambda ep, wd: [SP.StandIn(ep, wd)]); monkeypatch.setattr(STR, "rest", lambda *a: (True, "")); return m
def _try(st, ep, wd):
    wd.mkdir(); SP._FILM.clear(); SP.back(st, str(wd)); return SP.make(st, [2.0] * len(ST.shots(st)), ep, str(wd))

def test_a_first_shot_that_was_drawn_again_is_in_the_archive_before_a_clip_is_ordered(market, eye, tmp_path, monkeypatch):
    """The archive was saved from the list written before the second drawing: a job killed at its clips paid that picture twice (a hunt of 25 Dec 2026)."""
    st = first(); real, n = SP._drawn, []; monkeypatch.setattr(SP, "_the_same", lambda *a: True); monkeypatch.setattr(SP, "_other_opening", lambda *a: ""); monkeypatch.setattr(SP, "_keeper", lambda *a: None)
    def drawn(st_, ks, ep, by, refs, tally, gone, had=None):
        out = real(st_, ks, ep, by, refs, tally, gone, had); n.append(ks)
        if len(n) == 1: out.pop(1); gone[1] = "a third arm"
        return out
    monkeypatch.setattr(SP, "_drawn", drawn); market.die = {"clip": 1}
    with pytest.raises(Killed): _try(st, "SHK1", tmp_path / "a")
    assert n[1] == [1]; (tmp_path / "b").mkdir(); SP.back(st, str(tmp_path / "b")); assert 1 in SP.paid(st, [2.0] * len(ST.shots(st)), str(tmp_path / "b"))[0]

@pytest.mark.parametrize("what, n", [("clip", 3), ("picture", 4)])
def test_a_job_killed_in_the_middle_of_its_orders_has_lost_none_that_came(market, eye, tmp_path, what, n):
    st = first(); market.die = {what: n}
    with pytest.raises(Killed): _try(st, "SHK1", tmp_path / "a")
    had = [x for x in market.got if x[1].isdigit()]; assert sum(w == what for w, _k in had) == n - 1; market.die = {}; r = _try(st, "SHK2", tmp_path / "b")
    now = [x for x in market.got if x[1].isdigit()]; assert len(set(now)) == len(now), f"bought twice: {sorted(x for x in set(now) if now.count(x) > 1)}"
    assert all(os.path.isfile(p) for p in r["clips"] + r["pictures"])

@pytest.mark.parametrize("state", ["out", "back"], ids=["not answered yet", "charged, and not in Drive yet"])
def test_a_clip_that_was_on_its_way_when_the_job_died_is_fetched_from_its_seller_and_not_bought_again(market, eye, tmp_path, monkeypatch, state):
    """The life of 25 Dec 2026: two clips of Rs 20 each were paid and on their way; fal keeps them under the order's number."""
    st = first(); ST.keep(st, "SHK1"); buy = SL.buy; market.die = {"clip": 3}; lost = []
    def dying(kind, text, ep, path, **k):
        try: return buy(kind, text, ep, path, **k)
        except Killed: lost.append(k["seed"].split("|")[1]); OB.now_is(OB.write(20.0, "hero_clip", "fal", ep)); OB.number("https://queue.fal.run/x/requests/r1/status"); raise
    monkeypatch.setattr(SL, "buy", dying); asked = []; monkeypatch.setattr(OB, "brought", lambda url: asked.append(url) or b"the clip of the dead job", raising=False)
    with pytest.raises(Killed): _try(st, "SHK1", tmp_path / "a")
    core.store().update_where(OB.TAB, {"episode_id": "SHK1"}, {"state": state}); market.die = {}; r = _try(st, "SHK2", tmp_path / "b"); assert ("clip", lost[0]) not in market.got and len(asked) == 1 and all(os.path.isfile(p) for p in r["clips"])

def test_the_seller_is_asked_for_the_file_by_the_orders_number(shop):
    assert OB.brought(TO.QUEUE["status_url"] + "#clip|3") == b"film" and shop["net"].calls; shop["status"] = "IN_PROGRESS"; assert OB.brought(TO.QUEUE["status_url"]) == b""

def test_what_was_bought_goes_to_drive_before_the_books_are_written(shop, tmp_path):
    """The life of 25 Dec 2026: seven pictures were home for 20 seconds, but the Sheet takes 50 writes a minute and Drive came after it: all seven were bought again."""
    seen = []; OB.about(None, lambda data: seen.append((data, len(TO.K.cost_rows("fal")), TO.out()[0]["state"])))
    try: TO.clip(tmp_path)
    finally: OB.about()
    assert seen == [(b"film", 0, "out")] and len(TO.K.cost_rows("fal")) == 1      # killed right here it is booked: its order is out
    OB.about(None, lambda data: 1 / 0); TO.clip(tmp_path); OB.about(); assert len(TO.K.cost_rows("fal")) == 2      # what cannot be kept is bought and booked all the same

def test_a_picture_whose_job_died_while_its_books_were_written_is_not_bought_again(market, eye, tmp_path, monkeypatch):
    st = first(); ST.keep(st, "SHK1"); buy = SL.buy; lost = []
    def dying(kind, text, ep, path, **k):
        out = buy(kind, text, ep, path, **k)
        if not lost and k["seed"].split("|")[1] == "5":
            lost.append("5")
            with open(path, "rb") as f: OB.landed(f.read())
            raise Killed()
        return out
    monkeypatch.setattr(SL, "buy", dying)
    with pytest.raises(Killed): _try(st, "SHK1", tmp_path / "a")
    n = len(market.got); r = _try(st, "SHK2", tmp_path / "b"); assert lost and ("picture", "5") not in market.got[n:] and all(os.path.isfile(p) for p in r["clips"])

def test_a_clip_nobody_had_looked_at_is_looked_at_before_it_is_used_and_a_faulty_one_is_made_again(market, eye, tmp_path):
    st = first(); market.die = {"clip": 3}
    with pytest.raises(Killed): _try(st, "SHK1", tmp_path / "a")
    a, b = [int(k) for w, k in market.got if w == "clip"]; market.die, market.got = {}, []; eye.asked.clear(); eye.says(ST.seen(ST.shots(st)[a - 1]).replace('"', "'"), bad("arm", "a third arm"), {"faults": [], "appeal": 8, "draw": ""})
    _try(st, "SHK2", tmp_path / "b"); clips = [k for w, k in market.got if w == "clip"]; assert clips.count(str(a)) == 1 and str(b) not in clips

def test_a_drive_that_takes_nothing_is_asked_once_and_stops_no_clip(market, eye, tmp_path, monkeypatch):
    from whatifs import publish as PUB
    st = first(); real, n = PUB.drive_upload, []
    def up(p, name, **k):
        if any(w == "clip" for w, _k in market.got): n.append(1); raise RuntimeError("503")
        return real(p, name, **k)
    monkeypatch.setattr(PUB, "drive_upload", up); r = _try(st, "SHK1", tmp_path / "a"); assert len(r["clips"]) == len(ST.shots(st)) and len(n) == 2      # at the first clip, and once more when all are there

# ------------------------------------------------------------------ 2. the voice
def test_the_voice_is_kept_with_the_pieces_and_never_paid_twice_for_the_same_words(seller, tmp_path):
    st = first(1); a, b, c = (tmp_path / x for x in "abc"); v = SV.speak(st, "SHV1", str(a)); assert SV.keep(v, str(a)) is True; SP.save(st, "SHV1", str(a), shelf=False); n = len(seller); assert n
    b.mkdir(); SP.back(st, str(b)); w = SV.speak(st, "SHV2", str(b)); assert len(seller) == n and w["wav"] == str(b / "voice.wav") and open(w["wav"], "rb").read() == open(v["wav"], "rb").read() and {k: x for k, x in w.items() if k != "wav"} == dict(json.loads(json.dumps({k: x for k, x in v.items() if k != "wav"})), kept=True)
    assert SV.keep(w, str(b)) is False      # it lies in Drive already: nothing is sent again
    c.mkdir(); SP.back(st, str(c)); other = first(1); other["beats"][0]["lines"][0]["say"] += " Now."; SV.speak(other, "SHV3", str(c)); assert len(seller) > n

def test_a_job_killed_after_its_voice_pays_neither_it_nor_the_first_picture_again(road, seller, tmp_path, monkeypatch):
    monkeypatch.setattr(STR, "WORK", str(tmp_path))      # another test of this hour left its first picture in the common folder
    from whatifs import stranger as STRG
    monkeypatch.setattr(STRG, "first", lambda path, st, ep: {"status": "pass", "why": ""}); drawn = []
    def zero(st, ep, wd):
        if SP._waits(st, wd) is None: drawn.append(ep); _pic(os.path.join(wd, "first.png")); json.dump({"start": ST.shots(st)[0]["start"], "said": {"faults": [], "appeal": 8, "draw": ""}, "tally": {"looked": 1, "again": 0}}, open(os.path.join(wd, "first.json"), "w"))
        return st, {"status": "pass", "why": ""}
    monkeypatch.setattr(SP, "frame_zero", zero); monkeypatch.setattr(SP, "make", lambda *a: (_ for _ in ()).throw(Killed()))
    for i in range(2):
        with pytest.raises(Killed): TR.go(now=TR.NOW + H(3 * i))
        if not i: n = len(seller); assert n and len(drawn) == 1
    assert len(seller) == n and len(drawn) == 1 and len({r["slate"] for r in TR._shorts()}) == 1

# ------------------------------------------------------------------ 3. a film whose job was cut off goes on
def _own(title="What If The Rain Knew Your Name?", ep="SHCUT", t=TR.NOW, status=SH.MAKING, **row):
    st = dict(first(4), title=title); st.pop("id", None); ST.keep(st, ep, now=t); name = ST._name(st, ep)
    core.store().append("Specials", [dict({"ts": core.iso(t), "id": ep, "kind": "short", "title": title, "format": "D", "slate": ST.MARK + name, "status": status, "made": ""}, **row)]); return name
def _status(ep): return next(r["status"] for r in TR._shorts() if r["id"] == ep)

def test_a_new_story_whose_job_was_cut_off_goes_on_before_any_other(quick):
    name = _own(); r = TR.go(now=TR.NOW + H(2)); assert r["ok"] and r["slate"] == ST.MARK + name and _status("SHCUT").startswith("FAILED (its job was cut off") and r["id"] in _status("SHCUT")
    assert TR.go(now=TR.NOW + H(26))["slate"] == ST.MARK + first()["id"]      # it is made: the first list goes on

def test_a_job_that_still_runs_is_left_alone(quick):
    _own(); assert TR.go(now=TR.NOW + H(1))["slate"] == ST.MARK + first()["id"] and _status("SHCUT") == SH.MAKING

def test_cut_off_a_second_time_it_is_set_aside_with_its_reason_and_the_others_go_first(quick, monkeypatch):
    name = _own(); make = SP.make; monkeypatch.setattr(SP, "make", lambda *a: (_ for _ in ()).throw(Killed()))
    with pytest.raises(Killed): TR.go(now=TR.NOW + H(2))
    monkeypatch.setattr(SP, "make", make); two = TR._shorts()[-1]["id"]; r = TR.go(now=TR.NOW + H(4)); assert r["ok"] and r["slate"] == ST.MARK + first()["id"]
    assert "second time" in _status(two) and "set aside" in _status(two) and name in [x["id"] for x in ST.shelf()]      # its pieces are not lost: it lies ready behind the others
    monkeypatch.setattr(ST, "first_list", lambda: []); assert ST.first(TR.NOW + H(30))["id"] == name

def test_a_follow_up_whose_job_was_cut_off_goes_on_for_its_winner_alone(quick, monkeypatch):
    name = _own(follow_of="vidW"); assert ST.cut_off("SHN", None, TR.NOW + H(2)) is None and _status("SHCUT") == SH.MAKING; assert ST.cut_off("SHN", {"after": "vidX"}, TR.NOW + H(2)) is None
    assert ST.cut_off("SHN", {"after": "vidW"}, TR.NOW + H(2))["id"] == name; assert ST.cut_off("SHN2", {"after": "vidW"}, TR.NOW + H(2)) is None

def test_a_job_cut_off_before_it_had_a_story_says_so_and_stops_nothing(quick):
    core.store().append("Specials", [{"ts": core.iso(TR.NOW), "id": "SHBARE", "kind": "short", "slate": ST.MARK + "new", "status": SH.MAKING, "made": ""}]); r = TR.go(now=TR.NOW + H(2)); assert r["ok"] and _status("SHBARE").startswith("FAILED (its job was cut off")

def test_what_nobody_has_looked_at_yet_is_not_counted_as_bought_again(market, eye, tmp_path):
    st = first(); market.die = {"clip": 3}
    with pytest.raises(Killed): _try(st, "SHK1", tmp_path / "a")
    (tmp_path / "b").mkdir(); SP._FILM.clear(); SP.back(st, str(tmp_path / "b")); p, c = SP.at_home(st, [2.0] * len(ST.shots(st)), str(tmp_path / "b"))
    assert sorted(p) == sorted(ST.pictures(st)) and len(c) == 2

def test_a_film_whose_first_try_was_lost_goes_on_when_what_is_missing_fits_once(quick, setting):
    """A life of 25 Dec 2026: killed among its clips, the film was taken up again and not begun, since the second tries of all its pieces no longer fitted under its ceiling: Rs 211 of paid pieces lay there for ever."""
    import re; setting("STORY_FILM_MAX_INR", "450")
    def told(past, i):
        for tab in ("Specials", ST.TAB): core.store().replace(tab, [])
        _own(ep="SHOLD", t=TR.NOW + H(3 * i - 12))
        core.store().replace("Cost_Log", [{"ts": core.iso(TR.NOW), "episode_id": "SHOLD", "inr": past, "item": "hero_clip", "provider": "fal", "basis": "x"}]); n = len(quick); r = TR.go(now=TR.NOW + H(3 * i)); return r, "pictures" in [d[0] for d in quick[n:]]
    r, begun = told(430, 1); need, have = (int(x) for x in re.search(r"about Rs (\d+) .* leaves Rs (-?\d+)", str(r)).groups()) if "leaves" in str(r) else pytest.fail(str(r)); assert not begun
    setting("STORY_FILM_MAX_INR", str(450 + need - have + 8)); r, begun = told(430, 2); assert begun, r      # what the first try lost counts in the month alone (Job 67 part 3)

def test_what_a_dead_try_still_has_out_counts_into_the_ceiling_of_its_film(shop, setting):
    """Its film is taken up again 90 minutes later; the tick that books its orders may come after that."""
    setting("STORY_FILM_MAX_INR", "450"); TO.elsewhere(20.0, "SHOLD", hours=2); TO.elsewhere(20.0, "SHOLD", hours=2, number="https://x/1"); TO.elsewhere(20.0, "SHELSE", hours=2); OB.write(20.0, OB.FILM, "", "SHOLD"); OB.write(20.0, "hero_clip", "fal", "SHOLD")
    core.store().append(OB.TAB, [{"cid": "h1", "ts": core.iso(), "episode_id": "SHOLD", "item": "hero_clip", "provider": "fal", "inr": 20.0, "number": "", "state": "held"}, {"cid": "p1", "ts": core.iso(), "episode_id": "SHOLD", "item": "hero_clip", "provider": "fal", "inr": 20.0, "number": "", "state": "out"}])
    core.store().append("Cost_Log", [{"cid": "p1", "ts": core.iso(), "episode_id": "SHOLD", "item": "hero_clip", "provider": "fal", "inr": 18.0}]); G.film_starts({"SHNEW"}); G.film_starts({"SHOLD"})
    try: assert G.film_past() == pytest.approx(20 + 20 + 18)      # not the film's own hold, not this job's order, not one that never left, and the charged one once
    finally: G.film_over()

def test_a_film_that_is_mended_after_the_judge_counts_the_tries_before_it(quick, setting, monkeypatch):
    from whatifs import ladder as LAD, remake as RMK
    setting("STORY_FILM_MAX_INR", "450"); name = _own(ep="SHOLD", status="FAILED (x)"); assert _own(ep="SHDONE", status="AWAITING_APPROVAL", made=core.iso(TR.NOW)) == name; past = []
    core.store().append("Cost_Log", [{"ts": core.iso(TR.NOW), "episode_id": e, "inr": n, "item": "hero_clip", "provider": "fal", "basis": "x"} for e, n in (("SHOLD", 200), ("SHDONE", 150), ("SHELSE", 90))])
    monkeypatch.setattr(RMK, "on", lambda: True); monkeypatch.setattr(LAD, "row", lambda ep: {"footage": "drive:x"}); monkeypatch.setattr(SH, "on_youtube", lambda r: False); monkeypatch.setattr(STR, "_archived", lambda *a: (past.append(G.film_past()), (_ for _ in ()).throw(ValueError("enough")))[1])
    with pytest.raises(ValueError): STR.again("SHDONE", "look_ok is a no")
    assert past == [350]

# ------------------------------------------------------------------ 4. an order that never left takes no money from the month
def _old(): [core.store().update(OB.TAB, "cid", r["cid"], {"ts": core.iso(core.now_utc() - H(2))}) for r in core.store().rows(OB.TAB)]

def test_an_order_that_never_left_its_dead_job_is_closed_without_money(shop, monkeypatch, tmp_path):
    TO.cap(monkeypatch, 9000); from whatifs import samplekinds as SK
    monkeypatch.setattr(SK, "call", lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt()))      # the machine is gone between our row and the order
    with pytest.raises(KeyboardInterrupt): TO.clip(tmp_path)
    row, = core.store().rows(OB.TAB); assert row["state"] == "held"; OB.forget(); G._OUT["inr"] = 0.0; assert OB.others_inr() == TO.DEAR()      # while its job may live it holds its money
    _old(); assert OB.settle() == 1 and OB.settle() == 0; assert TO.K.cost_rows("fal") == [] and core.store().rows(OB.TAB)[0]["state"] == "never sent"

@pytest.mark.parametrize("mark", [True, False], ids=["marked", "the mark was not written, the number was"])
def test_an_order_that_may_have_left_is_booked(shop, monkeypatch, tmp_path, mark):
    TO.cap(monkeypatch, 9000); real = shop["net"].answer
    if not mark: monkeypatch.setattr(OB, "sent", lambda: None)
    def dies(m, u, kw):
        if m == "GET" or mark: raise KeyboardInterrupt()
        return real(m, u, kw)
    shop["net"].answer = dies
    with pytest.raises(KeyboardInterrupt): TO.clip(tmp_path)
    shop["net"].answer = real; OB.forget(); _old(); assert OB.settle() == 1 and [float(r["inr"]) for r in TO.K.cost_rows("fal")] == [TO.DEAR()]

@pytest.mark.parametrize("fails, says", [(0, "out"), (1, "out"), (2, "held")], ids=["written at once", "a blip", "the Sheet is away"])
def test_an_order_whose_leaving_could_not_be_written_is_not_called_never_sent(shop, monkeypatch, tmp_path, fails, says):
    """One picture of Google has no number: a blip of the Sheet at the moment it left, a job killed while it was drawn, and settle took money that was spent for money that was not."""
    TO.cap(monkeypatch, 9000); real, left, waits = core.store().update_many, [fails], []; monkeypatch.setattr(OB.time, "sleep", waits.append)
    def blip(*a):
        if left[0]: left[0] -= 1; raise ConnectionError("the Sheet hung up")
        return real(*a)
    monkeypatch.setattr(core.store(), "update_many", blip); cid = OB.write(20.0, "hero_picture", "google", "SHOO1", OB.HELD); OB.now_is(cid, True); OB.sent(); state = lambda c: next(r["state"] for r in core.store().rows(OB.TAB) if r["cid"] == c)
    assert state(cid) == says and len(waits) == min(fails, 1)
    if says == "held": other = OB.write(20.0, "hero_picture", "google", "SHOO1", OB.HELD); OB.now_is(other, True); OB.sent(); assert state(cid) == state(other) == "out"      # the next writing of the book takes it along
    OB.now_is(""); OB.forget(); _old(); assert OB.settle() >= 1 and state(cid) == "booked"

def test_a_late_mark_never_opens_an_order_that_was_answered(shop, monkeypatch):
    real = core.store().update_many; monkeypatch.setattr(OB.time, "sleep", lambda s: None); monkeypatch.setattr(core.store(), "update_many", lambda *a: (_ for _ in ()).throw(ConnectionError("away")))
    cid = OB.write(20.0, "hero_picture", "google", "SHOO1", OB.HELD); OB.now_is(cid, True); OB.sent(); OB.now_is(""); OB.back(cid); monkeypatch.setattr(core.store(), "update_many", real); OB.close()
    other = OB.write(20.0, "hero_picture", "google", "SHOO1", OB.HELD); OB.now_is(other, True); OB.sent(); OB.now_is(""); assert [r["state"] for r in core.store().rows(OB.TAB)] == ["back", "out"]

def test_an_order_whose_charge_is_on_the_books_is_not_booked_again_when_its_job_dies(shop, monkeypatch, tmp_path):
    """A life of 25 Dec 2026: Rs 127 billed, Rs 167 written - the last answered orders stood open until the next charge was written."""
    TO.cap(monkeypatch, 9000); TO.clip(tmp_path); TO.elsewhere(TO.DEAR(), "SHOO1", hours=2); OB.forget(); _old(); assert OB.settle() == 2
    assert [r["basis"] for r in TO.K.cost_rows("fal")].count("unsettled") == 1 == len(TO.K.cost_rows("fal")) - 1      # its own order is known by its number; another one of the same film that is still out is booked
    assert [r["state"] for r in core.store().rows(OB.TAB)] == ["back", "booked"]

def test_every_road_to_a_seller_says_that_its_order_leaves(shop, monkeypatch):
    """fal's own road (voices, sounds) as well; a buyer that does not say it stands as an order that is out."""
    from whatifs import media as MD
    TO.cap(monkeypatch, 9000); seen = []; monkeypatch.setattr(MD.requests, "post", lambda *a, **k: (seen.append(core.store().rows(OB.TAB)[0]["state"]), (_ for _ in ()).throw(KeyboardInterrupt())))
    with pytest.raises(KeyboardInterrupt): MD.fal_buy(0.175, "x/tts", {})
    assert seen == ["out"]; OB.forget(); core.store().replace(OB.TAB, [])
    with G.holding(20.0, item="picture", provider="google"): assert core.store().rows(OB.TAB)[0]["state"] == "out"

# ------------------------------------------------------------------ 5. a month's limit that cannot be read is no limit of Rs 9
@pytest.mark.parametrize("said, jan, feb", [("2027-01=9,26", None, None), ("2027-01=9,26,2027-02=8000", None, 8000), ("2027-02=8000,2027-01=9,26", None, 8000), ("2027-01=9260,", 9260, None), ("2027-01=9,260, 2027-02=8,000", 9260, 8000), ("2027-01=Rs 9260", 9260, None), ("2027-01=", None, None)])
def test_a_month_s_limit_is_read_whole_or_not_at_all_as_its_card_says(setting, said, jan, feb):
    setting("MONTH_CAP_OVERRIDES", said); assert (G.month_override_inr("2027-01"), G.month_override_inr("2027-02")) == (jan, feb)

def test_no_writer_of_the_cell_makes_a_limit_of_a_piece_of_a_sum(setting):
    from whatifs import allin as ALL, push as PU
    setting("MONTH_CAP_OVERRIDES", "2027-01=9,26,2027-02=8000")
    for m in (ALL, PU): d = m._parse(core.S("MONTH_CAP_OVERRIDES")); assert d == {"2027-01": "9,26", "2027-02": "8000"} and m._join(d) == "2027-01=9,26,2027-02=8000"

# ------------------------------------------------------------------ 6. one film that waits for YouTube
def _waits(sid, h): core.store().append("Specials", [{"id": sid, "kind": "short", "ts": core.iso(NOW - H(h)), "made": core.iso(NOW - H(h)), "status": "UPLOAD_WAITING"}]); REL._save(sid, "youtube", NOW - H(h), state=REL.RETRY, note="waiting: YouTube takes no more uploads from this channel for now")
def _cards(key): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key")).startswith(key)]

def test_one_film_that_waits_for_more_than_a_day_is_told_once_and_shuts_nothing(setting, monkeypatch):
    from whatifs import launch as LA, publish as PUB
    setting("YT_CHANNEL_OURS", "ours"); setting("YT_CHANNEL_MARK", PUB.channel_print())      # films wait for YouTube only on a marked channel: with none the wait is meant and gets no card (publish.meant_wait)
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True); _waits("SHW1", 23); REL.way_up_tell(NOW); assert _cards(REL.ONE_KEY) == []
    for h in (2, 3, 30): REL.way_up_tell(NOW + H(h))
    c, = _cards(REL.ONE_KEY); assert "new Shorts are still made" in c["text"] and REL.no_way_up(NOW + H(3)) == "" and _cards(REL.WAIT_KEY) == []
    _waits("SHW2", 1); REL.way_up_tell(NOW + H(30)); assert len(_cards(REL.WAIT_KEY)) == 1 and len(_cards(REL.ONE_KEY)) == 1      # a second one: production stands still, and that is said as before
    for s in ("SHW1", "SHW2"): REL._save(s, "youtube", NOW, state=REL.DONE, native_id="v" + s)
    REL.way_up_tell(NOW + H(31)); assert not [r for r in NT.open_rows() if str(r.get("dedupe_key")).startswith((REL.ONE_KEY, REL.WAIT_KEY))]

def test_a_film_whose_wait_has_a_card_of_its_own_gets_no_second_one(setting, monkeypatch):
    from whatifs import launch as LA
    monkeypatch.setattr(LA, "uploads_open", lambda *a, **k: True); NT.send("pipeline_stop", "The sign-in has ended.", default="x", dedupe_key=REL.WHY_CARDS[0]); _waits("SHW1", 30); REL.way_up_tell(NOW); assert _cards(REL.ONE_KEY) == []

# ------------------------------------------------------------------ 7. a full disk
def _full(monkeypatch, tail):
    import builtins
    real = builtins.open
    def open_(f, mode="r", *a, **k):
        if "w" in str(mode) and str(f).endswith(tail): raise OSError(errno.ENOSPC, "No space left on device", str(f))
        return real(f, mode, *a, **k)
    monkeypatch.setattr(builtins, "open", open_)

def test_a_job_on_a_full_disk_ends_red_and_says_so(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("WI_CRASH_FILE", str(tmp_path / "last_error.txt")); _full(monkeypatch, "last_error.txt")
    with pytest.raises(SystemExit) as e: SIL.leave("its pictures could not be had")
    assert e.value.code == 1 and "::error" in (out := capsys.readouterr().out) and "the machine's disk is full" in out

def test_a_full_disk_is_not_called_drive(quick, monkeypatch, tmp_path):
    _full(monkeypatch, "keeps.txt"); r = TR.go(); assert r["skipped"] == "unkept" and "the machine's disk is full" in r["why"] and "Drive" not in r["why"] and "Drive" not in _status(r["id"]) and not [k for k, _x in quick if k == "pictures"]

def test_a_film_that_meets_a_full_disk_says_so_in_its_row(quick, monkeypatch):
    monkeypatch.setattr(SP, "make", lambda *a: (_ for _ in ()).throw(OSError(errno.ENOSPC, "No space left on device", "paid.json"))); r = TR.go(now=TR.NOW + H(1))
    assert not r["ok"] and core.DISK_FULL in r["why"] and core.DISK_FULL in TR._shorts()[-1]["status"], r
