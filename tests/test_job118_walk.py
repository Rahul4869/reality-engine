"""JOB 118 point 6: the walk. January 2027 from the 2nd and February, hour by hour, with stand-in films and Shorts through the real functions of start (setfilm.start, setfilm.run, comicfilm.begin), rest (comicfilm._film),
calendar (comicfilm.send, publish_slot) and release (release._near, _same_day, scenecut.due, post_wait). Making and uploading are stood in; the money is set far above the month (its rules have their own tests).
Each case prints its row of the table (pytest -s). A job is one of setfilm.start's, GAP_H apart, and does 2 hours of work; a film's one outside wait stands in the middle of its making. Fake mode."""
import collections, datetime as dt, json, os

import pytest
import time_machine

from whatifs import builds as BLD, comicfilm as CF, core, governor as G, ladder as LAD, machine_time as MT, models as M, publicdoor as DOOR, publish as PUB, release as REL, scenecut as SC, setfilm as SF, shorts2 as SH, spinoff as SPO, storyrun as STR, storyshort as ST
from whatifs.manage import ET

UTC = dt.timezone.utc
START, FEB, END = dt.datetime(2027, 1, 2, tzinfo=UTC), dt.datetime(2027, 2, 1, tzinfo=UTC), dt.datetime(2027, 3, 1, tzinfo=UTC)
H = dt.timedelta(hours=1)
# the cells the month of 25 long films needs (the ones the owner would set in the Sheet)
CELLS = {"COMIC_ON": "TRUE", "STORY_ON": "TRUE", "SCENE_ON": "TRUE", "COMIC_FILMS_MONTH": "25", "COMIC_WEEK_FIRST": "7", "COMIC_WEEK_THEN": "7", "SCENE_SHORTS_MONTH": "75", "SHORTS_BESIDE_LONG": "75",
         "BUDGET_CEILING_INR": "500000", "COMIC_OPEN_MOST": "3", "COMIC_LINE": "0",
         "SCENE_SHORTS": "3", "SCENE_AFTER_D": "1,2,4", "PUBLIC_GAP_H": "5", "LONG_SHORT_GAP_H": "3", "SHORT_DAY_H": "5", "SHORTS_DAY_MOST": "3"}


def stand_ins(monkeypatch, tmp_path, work, wait, seen):
    def make(p, wd, now, have=None):
        asked = core.parse_iso(p.get("asked"))
        if asked and now < asked + wait * H: raise M.BatchLater("its order is out")
        done = p["worked"] = p.get("worked", 0) + 2; p["flow_parts"] = done      # "flow_parts": something new, as comicfilm._dry reads it
        if wait and not asked and done >= work / 2:
            p["asked"] = core.iso(now); raise M.BatchLater("its order is out")
        if done < work: raise CF.Waits("the next job goes on with it")
        os.makedirs(wd, exist_ok=True)
        with open(os.path.join(wd, "comic.json"), "w") as f: json.dump({}, f)
        row = {"id": p["id"], "ts": core.iso(now), "kind": CF.KIND, "format": CF.FORMAT, "title": p["title"], "status": DOOR.NO_VERDICT, "yt_id": "", "file": f"drive:{p['id']}", "sec": 500}
        core.store().append("Specials", [row]); seen["finished"].append(now); return row

    def scene(lid, now):
        st = SC._state(lid); n = len(st["made"]) + 1; ep = f"SH{lid}x{n}"
        core.store().append("Specials", [{"id": ep, "ts": core.iso(now), "made": core.iso(now), "kind": "short", "format": STR.FORM, "title": ep, "status": "MADE", "yt_id": "", "slate": f"{ST.MARK}{lid}.{n}", "turns": f"story_scene_of={lid};story_scene={n}"}])
        st["made"].append({"ep": ep, "scene": n, "at": core.iso(now), "lid": lid}); SC._keep(lid, st, now); return {"ok": True}

    monkeypatch.setattr(CF, "WORK", str(tmp_path / "work")); monkeypatch.setattr(CF, "make", make); monkeypatch.setattr(SC, "_run", scene)
    monkeypatch.setattr(CF, "_home", lambda: True); monkeypatch.setattr(CF, "_captions", lambda *a: True); monkeypatch.setattr(CF, "_words", lambda row, rec: ("words", []))
    monkeypatch.setattr(PUB, "channel_print", lambda *a, **k: "ours"); monkeypatch.setattr(PUB, "yt_status", lambda vid: "public"); monkeypatch.setattr(PUB, "yt_thumbnail", lambda *a, **k: True)
    monkeypatch.setattr(REL, "master", lambda row, path=None: ("film.mp4", "sha")); monkeypatch.setattr(SF, "_back", lambda *a, **k: {}); monkeypatch.setattr(SF, "clean", lambda *a: None)
    monkeypatch.setattr(SPO, "_publish_long", lambda path, title, desc, fid, **k: {"yt_id": f"y{fid}", "status": "POSTED"})
    monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: True); monkeypatch.setattr(BLD, "his_key_expired", lambda: False); monkeypatch.setattr(MT, "_private", lambda: False)


def why_no_film(now):
    """The rule that gives a job no film to carry, or ""."""
    if CF.runnable(now): return ""
    if not CF.may_begin(now): return "three open, all wait" if len(CF.open_films()) >= CF.open_most() else "an elder film's wait is short, or it holds"
    if CF.room(now): return ""
    if CF.begun(now) >= G.comic_month(): return "month's count (COMIC_FILMS_MONTH)"
    if G.films_now(now) <= len(CF.open_films()): return "governor.long_kept (days left, week's pace, money)"
    return "week's pace (COMIC_WEEK_*)"


def release(now, waiting, posted, held):
    """The real rules of release._release, in its order, for every Short that waits (settle asks at every tick)."""
    for row in list(waiting):
        sid = row["id"]
        why = "PUBLIC_GAP_H / LONG_SHORT_GAP_H" if REL._near(sid, now) else "day rules of _same_day" if REL._same_day(sid, now) else "days after its film (post_wait)" if SC.post_wait(row, now) else ""
        if why: held[why].add(sid); continue
        core.store().append(LAD.TAB, [{"id": sid, "yt_id": f"y{sid}", "state": "POSTED", "posted": core.iso(now)}]); core.store().update("Specials", "id", sid, {"yt_id": f"y{sid}", "status": "POSTED"})
        posted.append((now, row)); waiting.remove(row)


def walk(monkeypatch, setting, tmp_path, work, wait):
    seen = {"finished": []}; stand_ins(monkeypatch, tmp_path, work, wait, seen)
    for k, v in CELLS.items(): setting(k, v)
    core.store().append("Stories", [{"ts": core.iso(START - (99 - k) * H), "kind": "comicidea", "id": f"idea-{k:02d}", "json": json.dumps({"title": f"Film {k}", "wish": "a kettle that flies", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return", "state": "waiting"})} for k in range(80)])
    posted, held, stopped = [], collections.defaultdict(set), collections.Counter()
    with time_machine.travel(START, tick=False) as clock:
        now = START
        while now < END:
            clock.move_to(now)
            if SF.start(now):
                why = why_no_film(now)
                if why: stopped[(now.month, why)] += 1
                SF.run(now)
            done = {r["id"] for _t, r in posted}
            release(now, [r for r in core.store().rows("Specials") if r.get("kind") == "short" and r["id"] not in done], posted, held)
            now += H
    longs = sorted(t for t in (core.parse_iso(x) for x in CF.hours().values()) if t)
    begun = [core.parse_iso(d.get("begun") or r.get("ts")) for r, d in CF.papers()]
    shorts = [t for t, _r in posted]; posts = sorted(longs + shorts)
    out = {}
    for m in (1, 2):
        inm = lambda ts: sum(1 for t in ts if t.month == m and t.year == 2027)
        mine = [t for t in posts if t.month == m and t.year == 2027]
        out[m] = {"begun": inm(begun), "finished": inm(seen["finished"]), "public": inm(longs), "shorts": inm(shorts), "gap_h": max((b - a).total_seconds() / 3600 for a, b in zip(mine, mine[1:])) if len(mine) > 1 else None,
                  "stopped": ", ".join(f"{w}: {n} jobs" for (mm, w), n in stopped.most_common() if mm == m) or "-"}
    out["short_held"] = {k: len(v) for k, v in held.items()}
    return out, longs, posted


@pytest.mark.parametrize("work", [12, 20, 30])
@pytest.mark.parametrize("wait", [0, 6, 24])
def test_the_walk_of_january_and_february(monkeypatch, setting, tmp_path, work, wait):
    out, longs, posted = walk(monkeypatch, setting, tmp_path, work, wait)
    for m, name in ((1, "Jan"), (2, "Feb")):
        x = out[m]; print(f"\nWALK|{work}|{wait}|{name}|{x['begun']}|{x['finished']}|{x['public']}|{x['shorts']}|{x['gap_h']:.0f}|{x['stopped']}")
    print(f"WALK-SHORTS-HELD|{work}|{wait}|{out['short_held']}")
    assert len({t.astimezone(ET).date() for t in longs}) == len(longs)      # never two long films on one day
    if (work, wait) == (20, 6): assert out[1]["public"] >= 25 and out[2]["public"] >= 25, out


