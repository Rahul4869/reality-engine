"""JOB K23, second pass: the month's money through the real doors - the real clip order, the film's real stop, the real book; only the sellers, the machine and the eye are fakes."""
import datetime as dt, shutil
import cv2, numpy as np
import pytest
from whatifs import cloud_motion as CM, comicfilm as CF, core, facts as FCT, flowplan as FP, freemotion as FM, governor as G, outbook as OB, paintalive as PA, samplekinds as SK, scenecut as SC, sellers as SL, setfilm as SF, shorts2 as SH
from tests.test_longmoney_26dec import T
from tests.test_k23_month_money import jan, january_cells      # jan is a fixture

SCENES = 127      # a film of about USD 4.3 of machine, its start counted
BOOT_USD = (CM.BOOT + CM.TAKES_LOAD_S + CM.FIRST_S) * CM.RATE


def flowing(tmp, n=SCENES, secs=4.4):
    (tmp / "fields").mkdir(parents=True, exist_ok=True); cv2.imwrite(str(tmp / "fields" / "a.png"), np.full((90, 160, 3), 90, np.uint8))
    plan = lambda k: {"w": 1920, "h": 1080, "fps": 30, "secs": secs, "layers": [{"pic": "fields/a.png", "flow": f"s{k}", "fields": []}], "cam": {"push": [1, 1]}}
    shot = lambda k: {"n": k + 1, "lines": [k + 1], "t0": k * secs, "t1": (k + 1) * secs, "secs": secs, "flow": {"goes": [{"at": 0, "does": "The man runs."}], "who": []}, "hits": []}
    return {"lines": [{"say": "x"} for _ in range(n)], "painted": {"plans": [plan(k) for k in range(n)], "shots": [shot(k) for k in range(n)], "fields": {}, "sheets": []}}


def book(inr, ep, item):
    core.store().append("Cost_Log", [{"ts": core.iso(G.now_utc()), "episode_id": ep, "item": item, "provider": "google", "inr": inr, "basis": "logged"}]); core._base["v"] = None


@pytest.fixture
def doors(jan, setting, monkeypatch):
    """January with paid machine use on; the sellers and the machine are fakes that book what the real ones book."""
    january_cells(setting); setting("COMIC_KEEP_INR", ""); setting("COMIC_FILM_MAX_INR", "1500"); monkeypatch.setattr(PA, "ready", lambda: True)
    w = type("W", (), {"bought": [], "now": jan})()
    monkeypatch.setattr(SK, "_key", lambda pr: "k"); monkeypatch.setattr(SL, "door", lambda k: (True, "")); monkeypatch.setattr(SL, "booked_inr", lambda: None)
    def buy(kind, text, ep, path, start=None, **k):
        w.bought.append(ep); book(PA.great_inr(kind), ep, kind); open(path, "wb").write(b"x"); return path
    def take(what, jobs, ep, film=None):
        most = min(film, FM.stop_usd() - FM.used_usd()); usd, out = min(BOOT_USD, max(0.0, most)), {}
        for j in jobs:
            one = CM.take_s({**j, "n": CM.grid(j["secs"])}) * CM.RATE
            if usd + one <= most + 1e-9: usd += one; out[j["key"]] = [j["first"]]
        machine(usd, ep); return out
    w.take = take
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(PA, "picture", lambda x, folder, to: shutil.copyfile(folder + "/fields/a.png", to))
    monkeypatch.setattr(PA, "read", lambda path, pics=8: ("", 6.0, 0.0, [None])); monkeypatch.setattr(PA, "look", lambda rows, ep, ask=None, good=None: {r[0]: True for r in rows}); monkeypatch.setattr(PA, "_large", lambda p: True)
    return w


def machine(usd, ep="OLD"): FM.book(ep, usd); core.refresh_spend()      # a job writes its costs at its end: unwritten and read again as well they counted twice here (1 Jan 2027)


def one_film(doors, tmp, fid, had):
    """A film whose writing, voices and paintings are paid (`had` rupees) comes to life. -> (its paper, its script, the share of it that moves)."""
    book(had, fid, "writing, voices, paintings")
    p = {"id": fid, "seconds": 510.0, "flags": {}, "step": "pictures", "ahead": True, "begun": core.iso(doors.now[0])}; CF._keep(p, doors.now[0])
    s = flowing(tmp); known = PA.order(p, s, str(tmp), take=doors.take, ask=lambda *a, **k: {}); s["painted"]["alive"] = known      # as paintalive.step keeps it: its Short borrows these scenes
    return p, s, PA.share(s["painted"]["plans"], known)


def last_looks(p): return CF._fits(p, CF.look_inr(510, own=True), "check") and CF._fits(p, CF.door_inr(510, own=True), "door")


def its_short(doors, tmp, p, s):
    """The film's Short through paintalive.phone and the film's own stop, as scenecut asks it. -> the share of it that moves."""
    fid = p["id"]; fits = lambda inr: CF._had(fid) + inr <= CF.stop(p) + 1e-9
    ups = [dict(s["painted"]["plans"][k], w=1080, h=1920, secs=5.0, layers=[{"pic": "fields/a.png", "flow": f"u{k}", "fields": []}], at=k) for k in range(8)]
    shutil.copytree(tmp / "fields", tmp / "up" / "fields", dirs_exist_ok=True)      # the Short's folder holds its film's pictures and clips
    return PA.phone({"ep": "s" + fid}, ups, s, str(tmp / "up"), lambda: None, fits, take=doors.take, ask=lambda *a, **k: {}, film=fid)


# ------------------------------------------------------------------ 1. no finished film is lost at its last two looks
def test_a_film_made_on_paid_machine_dollars_still_passes_its_check_and_its_door(doors, tmp_path):
    """First pass: bought clips and the paid machine each fitted the film's stop alone and passed it together - Rs 1513 of 1500, the finished film died at its check."""
    machine(28.0); p, _s, moved = one_film(doors, tmp_path, "SC1", 560.0)
    assert moved == 1.0 and last_looks(p) and CF._had("SC1") <= CF.stop(p)


# ------------------------------------------------------------------ 2. the count of films
def test_the_next_film_is_begun_while_free_dollars_remain_though_a_later_one_could_not_be(doors, setting):
    """First pass: every film was charged the whole paid machine, so with USD 2 free and 14.5 paid none was begun at all. K38d: each film is weighed with its even share, so they leave one at a time."""
    machine(26.0); setting("COMIC_KEEP_INR", "984")
    assert G.long_kept(doors.now[0]) >= 1 and CF.room(doors.now[0])


def month_of_films(doors, monkeypatch, tmp_path, mon, days):
    """A day at a time, three films a week at most: comicfilm.room, the real clip order, the real gates at the check and the door, then the film's Short.
    -> (films public, lost at their last looks or too still, Shorts made, clips bought for a Short never made, rupees left)."""
    monkeypatch.setattr(CF, "week_most", lambda now: 3); made = lost = shorts = wasted = 0
    for d in range(1, days + 1):
        now = doors.now[0] = T(f"2027-{mon:02d}-{d:02d} 06:00"); OB.forget(); G.keeps_write(); FCT._money(now)
        if not CF.room(now): continue
        fid = f"SC{mon:02d}{d:02d}"; tmp = tmp_path / fid; p, s, moved = one_film(doors, tmp, fid, 500.0)      # about Rs 760 a film with its looks and great clips, the machine apart
        ok = last_looks(p) and moved >= PA.MOVING_LEAST
        book(80.0, fid, "check, door, covers"); CF._keep(dict(p, step="done"), now); core.store().update(CF.ST.TAB, "id", fid, {"short_id": "made" if ok else "none: lost"})
        core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": "comic", "ts": core.iso(now), "status": "POSTED" if ok else "HELD"}]); made += ok; lost += not ok
        if SH._budget_ok(60.0, now)[0] and CF._had(fid) + FP.short_inr() <= CF.stop(p):
            book(60.0, fid, "upright paintings"); n = len(doors.bought)
            if its_short(doors, tmp, p, s) >= PA.MOVING_LEAST: shorts += 1
            else: wasted += len(doors.bought) - n
    return made, lost, shorts, wasted, round(G.cap_inr() - G.own_spend_inr(doors.now[0]))


@pytest.mark.parametrize("mon, days, films", [(1, 31, 9), (2, 28, 9)])
def test_a_month_through_the_real_doors(doors, monkeypatch, tmp_path, mon, days, films):
    """First pass, January: 7 films and Rs 6,000 left (or fewer films, each 12% short of the next)."""
    made, lost, shorts, wasted, left = month_of_films(doors, monkeypatch, tmp_path, mon, days)
    print(f"MONTH {mon}: films {made}, lost {lost}, Shorts {shorts}, clips wasted on Shorts {wasted}, left Rs {left}, machine USD {FM.used_usd():.1f}")
    assert made >= films and not lost and not wasted and left >= 0 and FM.used_usd() <= 42.5      # a Short never costs a film: the films are nine, and the Shorts come from what is left


# ------------------------------------------------------------------ 3. the film's Short
@pytest.mark.parametrize("left_inr, made, lent", [(130.0, True, True), (92.0, False, False)])
def test_no_clip_is_bought_for_a_short_that_cannot_go_out(doors, tmp_path, left_inr, made, lent):
    """First pass: the Short's clip was bought first, the machine then found no room, and the Short was never made. K38e: a Short's machine is the month plan's line; with none left nothing is ordered."""
    machine(28.0 if made else 42.2); p = {"id": "SC1", "seconds": 510.0, "flags": {}, "step": "done", "ahead": True, "begun": core.iso(doors.now[0])}; CF._keep(p, doors.now[0])
    book(CF.stop(p) - left_inr, "SC1", "the film"); s = flowing(tmp_path, 8)
    if lent:      # K38d: the free dollars are the long films'; the Short moves by the scenes its film already moves
        (tmp_path / "fields" / "c.mp4").write_bytes(b"x")
        s["painted"]["alive"] = {"views": {PA.name_of(x): {"pic": "fields/c.mp4", "still": "fields/a.png", "secs": 4.4, "head": 0.0} for x in s["painted"]["plans"]}}
    assert (its_short(doors, tmp_path, p, s) >= PA.MOVING_LEAST) is made and not doors.bought and CF._had("SC1") <= CF.stop(p)


# ------------------------------------------------------------------ 4. when the machine's room ends, the ending still moves
def test_the_last_minute_is_ordered_before_the_middle(tmp_path):
    """First pass (and before): the back of the film was asked last, so a short room left the ending a row of still pictures."""
    s = flowing(tmp_path); names = [PA.name_of(x) for _i, _j, x in PA.views(s["painted"]["plans"])]
    got = [names.index(r[1]) for r in PA.wanted(s["painted"])]      # 4.4 s a scene: 14 begin in the first minute, 14 end in the last
    assert got[:14] == list(range(14)) and got[14:28] == list(range(SCENES - 14, SCENES)) and got[28:] == list(range(14, SCENES - 14))[::2] + list(range(14, SCENES - 14))[1::2]      # the middle: every second one first


# ------------------------------------------------------------------ 5. a second Short on its day (Job 88, 31 Dec 2026: no longer only of a film strangers watch)
def test_a_second_short_comes_on_its_day_without_waiting_for_views_while_the_next_film_is_paid(jan, setting):      # K38e: only where machine is left once every film to come has its first Short (room)
    january_cells(setting); setting("FREE_MOTION_LIMIT_USD", "200"); setting("SCENE_ON", "TRUE"); now = jan[0] = T("2027-01-09 06:00"); lid = "SC20270102000001"
    core.store().append("Specials", [{"ts": core.iso(now - dt.timedelta(days=5)), "id": lid, "kind": "setfilm", "format": "comic", "title": "What if", "yt_id": "vidfilm0001", "status": "POSTED", "views_7d": "40"},
                                     {"ts": core.iso(now), "id": "SHa", "kind": "short", "yt_id": "vidshort111", "views_7d": "30", "status": "POSTED"}])
    SC._keep(lid, {"made": [{"ep": "SHa", "scene": 2}], "now": None, "no": ""}, now)
    for k, v in (("MOVERS", "own"), ("OWN_MOVE_ON", "TRUE"), ("SCENE_SHORTS", "3")): setting(k, v)      # 1 Jan 2027, the owner (1913): no film and no Short asks a rented machine any more, so its dollars decide nothing here
    used = FM.used_usd(); assert PA.own_only() and SC.room(now) == 3 and SC.carried(lid, now) and SC.due(now) == lid and used == FM.used_usd()      # four days public and nobody watches: its second Short comes all the same
    core.store().update("Specials", "id", lid, {"ts": core.iso(now - dt.timedelta(days=1))}); assert SC.due(now) == ""      # not before its third day
    core.store().update("Specials", "id", lid, {"views_7d": "1600"}); core.store().update("Specials", "id", "SHa", {"views_7d": "99999"}); assert SC.due(now) == lid      # or the first one is watched
    with pytest.MonkeyPatch.context() as m: m.setattr(SC, "carried", lambda *a: False); assert SC.room(now) == 3 and SC.due(now) == ""      # every further Short goes by this one door, however many watch
    book(G.film_room_inr(now=now) - 100.0, "SCJAN", "the month but for its reserve"); assert not SC.carried(lid, now) and SC.due(now) == ""      # and it is shut once the month's rupees are used
