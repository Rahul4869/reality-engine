"""JOB 74: the comic film's own road (whatifs/comicfilm.py): an idea on tab Stories becomes a comic story film over several jobs, at most Rs 450 a film. Offline, WI_FAKE=1, every other job's part stood in."""
from whatifs import core


# ------------------------------------------------------------------ part 1: the cells
def test_the_four_cells_ship_off_and_no_money_cell_changes():
    D = core.DEFAULTS
    assert (D["COMIC_ON"][0], D["COMIC_FILM_MAX_INR"][0], D["COMIC_PICTURES_MOST"][0], D["COMIC_FILMS_MONTH"][0]) == ("FALSE", "450", "14", "25")      # 1 Jan 2027, the owner's word: 20 to 25 long films a month; the money bounds the count below it
    assert core.S("COMIC_ON", bool) is False and core.S("COMIC_FILM_MAX_INR", float) == 450.0
    assert (D["SET_COST_MAX_INR"][0], D["SET_FILM_USD"][0], D["SET_FILMS_MONTH"][0], D["SET_ON"][0], D["LONG_ALONE"][0]) == ("976", "3.6", "2", "FALSE", "")
    keys = list(D); assert "COMIC_ON" in keys


# ------------------------------------------------------------------ the stand-ins of the other jobs' parts and of the paid makers
import datetime as dt, json, os, subprocess, sys, types
import numpy as np, pytest, soundfile as sf
import time_machine
from whatifs import comicwrite as CW, comicshots as CS, publish as PUB, sellers as SL, setfilm as SF, shorts2 as SH, spinoff as SPO, storyvoice as SV

NOW = dt.datetime(2026, 12, 26, 9, 0, tzinfo=dt.timezone.utc)
PLACES = ["kitchen"] * 5 + ["garden"] * 3 + ["roof"] * 2      # made-up and trivial: a man, a kettle, a garden
LINE_S, RATE = 3.0, 8000


def script():
    lines = [{"say": f"the man puts the kettle down number {i}", "who": "" if i % 2 else "TOM", "place": PLACES[i]} for i in range(10)]
    rows = [{"line": i, "word": 0, "kind": "picture" if i == 3 else "pair", "place": PLACES[i], "crop": "whole", "light": "day", "who": [{"person": "TOM", "pose": "stand", "face": "calm", "at": [0.4, 0.9], "scale": 1.0}],
             "move": "none", "camera": "still", "thing": None, "words": "", "sound": "", "wants": "the man wants his tea now", "draw": "a kettle that floats over the garden" if i == 3 else ""} for i in range(10)]
    return {"paper": {"want": "tea"}, "lines": lines, "chapters": [{"name": f"part {k}", "line": k} for k in range(8)], "rows": rows, "rupees": {"usual": 1.0, "most": 2.0}, "left": []}


class Road:
    def __init__(self): self.calls, self.bought, self.drawn, self.verdicts, self.up = [], [], [], [], []

@pytest.fixture
def road(monkeypatch, setting, tmp_path):
    from whatifs import comicfilm as CF
    R = Road(); monkeypatch.setattr(CF, "WORK", str(tmp_path / "work")); setting("COMIC_ON", "TRUE"); monkeypatch.setattr(CF, "SECONDS", (20.0, 60.0)); monkeypatch.setattr(CF, "VOICE_S", 10.0); monkeypatch.setattr(SH, "time_left_min", lambda: None)
    core.store().append("Stories", [{"ts": core.iso(NOW - dt.timedelta(days=2)), "kind": "comicidea", "id": "idea-kettle", "json": json.dumps({"title": "The Kettle That Flew", "wish": "a kettle that flies", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return", "state": "waiting"})},
                                    {"ts": core.iso(NOW - dt.timedelta(days=1)), "kind": "comicidea", "id": "idea-spoon", "json": json.dumps({"title": "The Spoon", "wish": "a spoon that sings", "engine": "rule", "palette": "sea", "opening": "sound", "ending": "gift", "state": "waiting"})}])
    def write(idea, ep, ask=None, spent=None, keep=0, stop=0, work=None, next_title="", tries=(1, 1), points=()):
        R.calls.append(("script", idea["title"], idea.get("next"), keep, stop))
        p = os.path.join(work, "spine.json")
        if not os.path.exists(p):
            core.cost("comic writing", "anthropic", 1, 0.2, ep)
            with open(p, "w") as f: json.dump({"result": 1, "usual": 1, "most": 1}, f)
        return script()
    monkeypatch.setattr(CW, "run", write)
    def speak(st, ep, wd):
        R.calls.append(("voice", len(st["beats"]))); os.makedirs(wd, exist_ok=True); n = len(st["beats"]); t = np.arange(int(n * LINE_S * RATE)) / RATE; core.cost("voice", "eleven", 1, 0.1, f"{ep}|short")
        sf.write(os.path.join(wd, "voice.wav"), (0.3 * np.sin(2 * np.pi * 300 * t)).astype(np.float32), RATE)
        units = [{"text": b["lines"][0]["say"], "start": k * LINE_S, "end": k * LINE_S + 2.5, "words": [{"w": w, "s": k * LINE_S + j * 0.4, "e": k * LINE_S + j * 0.4 + 0.35} for j, w in enumerate(b["lines"][0]["say"].split())]} for k, b in enumerate(st["beats"])]
        return {"wav": os.path.join(wd, "voice.wav"), "seconds": n * LINE_S, "timeline": {"units": units}, "clock": []}
    monkeypatch.setattr(SV, "speak", speak)
    def film(rows, places, clock, out, lib, fps=30, procs=None, notes=None):
        d = out + ".scenes"; os.makedirs(d, exist_ok=True); R.calls.append(("scenes", sorted(places)))
        for k, g in enumerate(CS.scenes(rows)):
            f = os.path.join(d, f"scene{k:03d}_{len(places)}.mp4")
            if not os.path.exists(f): open(f, "wb").write(b"scene"); R.drawn.append(k)
        end = CS.end(clock); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=64x36:r=30", "-t", f"{end:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", out], check=True); return out
    monkeypatch.setattr(CS, "film", film)
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None):
        R.bought.append(os.path.basename(path)); core.cost("picture", "google", 1, 0.05, ep)
        from PIL import Image
        Image.new("RGB", (64, 36), (90, 140, 200)).save(path); return path
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(CF, "music", lambda mood, n, name: np.zeros(n))
    cc = types.ModuleType("whatifs.comiccheck")
    import importlib
    real = importlib.import_module("whatifs.comiccheck"); cc.stills_inr, cc.watch_inr = real.stills_inr, real.watch_inr      # the real prices: the stand-in judges, it does not price
    cc.look_room, cc._watch_room_cost = real.look_room, real._watch_room_cost      # the real look-room rule: a look's room from what is left of the film
    cc.WHOLE_ROOM_TOK, cc.ROOM_MIN_TOK = real.WHOLE_ROOM_TOK, real.ROOM_MIN_TOK
    def verdict(rec, path=None):
        R.calls.append(("check", rec["id"])); core.cost("look", "google", 1, 0.02, rec["id"])
        return R.verdicts.pop(0) if R.verdicts else ("pass", {"why": "", "faults": [], "mend": [], "not_checked": []})
    cc.verdict, cc.alike = verdict, (lambda row, last: []); monkeypatch.setitem(sys.modules, "whatifs.comiccheck", cc)
    import whatifs; monkeypatch.setattr(whatifs, "comiccheck", cc, raising=False)      # also where another test file has imported the real one already
    monkeypatch.setattr(SPO, "_publish_long", lambda path, title, desc, ep, kind="", tags=(), publish_at=None: R.up.append(("public", title, desc)) or {"yt_id": "vidPUB", "status": "PUBLIC"})
    monkeypatch.setattr(PUB, "yt_upload", lambda path, title, desc, tags, **k: R.up.append((k.get("privacy"), title, desc)) or "vidPRIV")
    monkeypatch.setattr(PUB, "yt_thumbnail", lambda *a, **k: True)      # taken, as YouTube says it: a refused one is told to him since 29 Dec 2026
    from whatifs import publicdoor as DOOR, release as REL
    def door(fid, kind, path):      # the door's judge (for format comic, Job 73's branch of setjudge.verdict): it alone writes a pass
        R.calls.append(("door", fid)); core.cost("look", "google", 1, 0.02, fid); st, ev = R.door.pop(0) if R.door else ("pass", {})
        return st, dict(ev, digest=REL.sha(os.path.join(CF.WORK, fid, "film.mp4")))
    R.door = []; monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, "")); monkeypatch.setattr(DOOR, "_judge", lambda: door)
    return R

def made_steps(fid): return set(SF._rows({"id": fid}))
def row(fid): return next((r for r in core.store().rows("Specials") if r.get("id") == fid), None)
def paper(): from whatifs import storyshort as ST; return [(r, json.loads(r["json"])) for r in ST.rows("comicfilm")]


@pytest.fixture(autouse=True)
def bought_drawings(setting): setting("COMIC_DRAWER", "cutout")      # this file tests the road that buys drawings; the stage buys none (tests/test_job89.py)


# ------------------------------------------------------------------ part 2: the order of one film
def test_the_oldest_idea_becomes_a_comic_film_step_by_step_and_goes_up(road):
    from whatifs import comicfilm as CF, publicdoor as DOOR, storyshort as ST
    assert CF.due(NOW) == "film"; r = CF.run(NOW); assert r["ok"], r; fid = r["id"]
    assert fid.startswith("SC") and [c[0] for c in road.calls] == ["script"] + ["voice"] * 4 + ["scenes", "check", "door"] and sum(c[1] for c in road.calls if c[0] == "voice") == 10      # pieces of 10 s at most, joined
    assert road.calls[0][1:3] == ("The Kettle That Flew", "The Spoon")      # the next idea's title is the next film's name
    idea = {x["id"]: json.loads(x["json"]) for x in ST.rows("comicidea")}; assert idea["idea-kettle"]["state"] == "taken" and idea["idea-spoon"]["state"] == "waiting"
    assert road.bought == ["place_kitchen.png", "place_garden.png", "place_roof.png", "pic_3.png"]      # the most used first
    assert {"write", "script", "voice", "rec", "film", "pic-place_kitchen", "pic-pic_3", "scene000"} <= made_steps(fid)
    x = row(fid); assert (x["kind"], x["format"], x["title"]) == ("setfilm", "comic", "The Kettle That Flew") and DOOR.verdict(fid)[0] == "pass" and x["yt_id"] == "vidPUB"
    assert road.up[0][0] == "public" and "\n0:00 part 0" in road.up[0][2]
    (pr, pd), = paper(); assert pr["short_id"] == f"made: {fid}"
    short = next(json.loads(s["json"]) for s in ST.rows("comicrec") if s["id"] == fid); assert short == {"title": "The Kettle That Flew", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return", "thumbnails": ["cover1.jpg", "cover2.jpg"], "desc_chapters": True}      # the row also keeps the marks the decision check reads (28 Dec 2026)
    wd = os.path.join(core.WORK, "back"); os.makedirs(wd, exist_ok=True); SF._back({"id": fid}, wd, "rec"); rec = json.load(open(os.path.join(wd, "comic.json")))
    # RULES.md, first14 F9: a chapter under 10 s after the one before it is dropped, down to three (YouTube takes none shorter)
    assert set(rec) >= {"id", "seconds", "engine", "palette", "opening", "ending", "lines", "clock", "rows", "chapters", "sounds", "missed"} and rec["missed"] == [] and [c[0] for c in rec["chapters"]] == [0.0, 12.0, 21.0] and rec["seconds"] == 30.0     # (26 Dec) the first chapter lasts 10 s, YouTube's rule: this 30 s film's short ones are one
    assert len(rec["clock"]["lines"]) == 10 and rec["clock"]["words"][0] == {"w": "the", "t0": 0.0, "t1": 0.35} and rec["clock"]["lines"][4]["who"] == "TOM"
    assert CF.due(NOW) == "film" and CF.run(NOW)["id"] != fid      # the next idea, a film of its own

def test_a_voice_out_of_its_length_is_held_before_any_picture(road, monkeypatch):
    """K30 G5: a paid voice far off the length has its telling mended once and the film stays open; still far off, it gives way. No picture is bought either way."""
    from whatifs import comicfilm as CF
    monkeypatch.setattr(CF, "SECONDS", (100.0, 200.0)); r = CF.run(NOW); assert not r["ok"] and r["waits"].endswith("the telling is mended") and road.bought == []
    r = CF.run(NOW + dt.timedelta(hours=1)); assert not r["ok"] and r["gave_way"] and "30 s long" in r["why"] and road.bought == []
    assert next(x for x, d in paper() if d["id"] == r["id"])["short_id"].startswith("gaveway:")

def test_never_more_pictures_than_the_cell_and_the_most_used_ones(road, setting):
    from whatifs import comicfilm as CF
    setting("COMIC_PICTURES_MOST", "2"); assert CF.run(NOW)["ok"] and road.bought == ["place_kitchen.png", "place_garden.png"] and "roof" not in road.calls[-2][1]

def test_a_job_that_runs_out_of_time_is_gone_on_with_by_the_next(road, monkeypatch):
    from whatifs import comicfilm as CF
    left = iter([90, 90, 90, 5]); monkeypatch.setattr(SH, "time_left_min", lambda: next(left, 90)); a = CF.run(NOW); assert a["waits"].endswith("goes on from here") and CF.due(NOW) == "film"
    b = CF.run(NOW); assert b["ok"] and b["id"] == a["id"] and [c[0] for c in road.calls].count("script") == 1 and [c[0] for c in road.calls].count("voice") == 4 and len(road.bought) == len(set(road.bought)) == 4      # what is kept is not made again

def test_the_check_mends_what_it_names_alone_two_rounds_at_most(road):
    from whatifs import comicfilm as CF, publicdoor as DOOR
    road.verdicts += [("fail", {"why": "scene 1 is dull", "mend": [{"scene": 5}]}), ("fail", {"why": "the roof", "mend": [{"place": "roof"}]})]
    r = CF.run(NOW); assert r["ok"] and DOOR.verdict(r["id"])[0] == "pass" and road.drawn.count(1) == 2 and road.bought.count("place_roof.png") == 2 and road.drawn.count(0) == 1
    road.verdicts += [("fail", {"why": "x", "mend": [{"scene": 0}]})] * 5; r = CF.run(NOW); assert not r["ok"] and "said no" in r["why"] and [c[0] for c in road.calls].count("check") == 3 + 5      # two mend rounds, then twice drawn again


# ------------------------------------------------------------------ part 3: the money
def spent(fid): return sum(float(r.get("inr") or 0) for r in core.store().rows("Cost_Log") if str(r.get("episode_id") or "").split("|")[0] == fid)

def test_the_open_orders_of_the_film_count_before_every_paid_call(road, monkeypatch):
    from whatifs import comicfilm as CF, outbook as OB
    left = iter([90, 90, 5]); monkeypatch.setattr(SH, "time_left_min", lambda: next(left, 90)); fid = CF.run(NOW)["id"]      # its script and its voices, then the job ends
    core.store().append("Orders_Out", [{"cid": "deadjob1", "ts": core.iso(NOW), "episode_id": f"{fid}|place_kitchen", "item": "picture", "provider": "google", "inr": 400.0, "number": "", "state": "out", "job": "x"}])
    r = CF.run(NOW); assert not r["ok"] and "out" in r["why"] and road.bought == []

def test_the_looks_still_to_come_are_counted_at_their_usual_price(road, monkeypatch):
    """Job 80: the plan reckons the steps to come at their usual prices, two looks included (a look's own call is still asked at its most when it comes)."""
    from whatifs import comicfilm as CF, filmjudge as FJ
    monkeypatch.setattr(CF, "look_inr", lambda sec, most=False: 500.0); r = CF.run(NOW); assert not r["ok"] and r["why"].startswith("money") and road.calls == [] and spent(r["id"]) == 0

# Job 80 part 8: the money order. The old order (the cheaper voice, no step 8, no second look) is gone: the second look and the voice are never cut.
def _plan(monkeypatch, k=1.0, spent=0.0):
    """The money of a fresh film at k times today's usual prices (writing, voices, pictures, looks): the paper before its script."""
    from whatifs import comicfilm as CF
    for name in ("writing_inr", "voice_inr", "picture_inr", "look_inr"):
        f = getattr(CF, name); monkeypatch.setattr(CF, name, (lambda f: lambda *a, **kw: k * f(*a, **kw))(f))
    monkeypatch.setattr(CF, "_had", lambda fid: spent); monkeypatch.setattr(CF, "_keep", lambda p, now=None: None)
    return CF, {"id": "SC0", "plan": {}, "flags": {}}

def test_at_todays_prices_a_film_of_600_seconds_starts_with_no_cut(monkeypatch):
    CF, p = _plan(monkeypatch); CF._pays(p, "the script", 0.0, "")
    assert p["flags"] == {} and CF.ORDER_S == (500.0, 525.0) and CW.order_s() == (500, 525) and CF.SECONDS == (480.0, 660.0)
    pl = CF.plan_inr(); assert pl["all"] <= 450 and set(pl) == {"writing", "voices", "pictures", "second look", "door's look", "all"} and pl["voices"] == pytest.approx(CF.voice_inr(525.0), abs=0.01)
    assert CF.rest_inr(p, "") == pytest.approx(pl["all"], abs=0.01) and CF.plan_inr(500.0)["all"] < pl["all"]

# 26 Dec 2026: one mend of the paper by the film's laws is in the usual price now (Rs 18), so the cuts come a little earlier. A film of our own stage buys no picture: test below
# NO DEAD SECOND (27 Dec 2026): the same three price factors under both states of the cell. Off = the order of cuts as it was first proved. On (as shipped) = the bored mend is
# kept and priced, so at the same factor the cuts go further, and at the highest the ladder ends and the film is held. (28 Dec: looks ahead take the usual answer, so the same cuts start at higher factors.)
@pytest.mark.parametrize("k, flags", [(1.09, {"no8": True}), (1.105, {"no8": True}), (1.165, {"no8": True, "pictures": 11})])
@time_machine.travel(dt.datetime(2026, 12, 31, 12, tzinfo=dt.timezone.utc), tick=True)      # the factors stand on December's prices under Rs 450: at Google's doubled ones of January 2027 one picture more falls
def test_the_cuts_come_one_at_a_time_in_their_order(monkeypatch, setting, k, flags):
    setting("NO_DEAD_SECOND_ON", "FALSE")
    CF, p = _plan(monkeypatch, k); CF._pays(p, "the script", 0.0, ""); assert p["flags"] == flags, (k, p["flags"], CF.plan_inr())

@pytest.mark.parametrize("k, flags", [(1.085, {"no8": True, "pictures": 13}), (1.105, {"no8": True, "pictures": 12}), (1.175, None)])
@time_machine.travel(dt.datetime(2026, 12, 31, 12, tzinfo=dt.timezone.utc), tick=True)      # the factors stand on December's prices under Rs 450: at Google's doubled ones of January 2027 one picture more falls
def test_with_the_mend_kept_the_cuts_at_the_same_factors_go_further(monkeypatch, k, flags):
    CF, p = _plan(monkeypatch, k)
    if flags is None:
        with pytest.raises(CF.Held, match="10 pictures"): CF._pays(p, "the script", 0.0, "")
    else:
        CF._pays(p, "the script", 0.0, ""); assert p["flags"] == flags, (k, p["flags"], CF.plan_inr())

def test_a_film_of_our_own_stage_buys_no_picture_and_its_places_fall_at_dearer_prices(monkeypatch, setting):
    """New form (28 Dec): a stage film buys no picture, and its painted places now stand in the plan where pictures stood (the plan itself is unchanged and still under the stop at 1.25x). At 1.25x the places seen least fall one at a time down to seven, and the film is then held - never the voice, never the second look."""
    setting("COMIC_DRAWER", "stage"); CF, p = _plan(monkeypatch, 1.25); pl = CF.plan_inr(); assert pl["pictures"] == 0 and pl["all"] < 450
    with pytest.raises(CF.Held, match=r"7 skins"): CF._pays(p, "the script", 0.0, "")
    assert p["flags"] == {}

def test_at_1_3_times_the_cuts_come_in_their_order_and_then_it_is_held_and_never_the_voice_or_the_second_look(monkeypatch):
    CF, p = _plan(monkeypatch, 1.3)
    with pytest.raises(CF.Held, match=r"money: .*\(tried: step 8 left out, 13 pictures, 12 pictures, 11 pictures, 10 pictures\)"): CF._pays(p, "the script", 0.0, "")
    assert p["flags"] == {} and "cheap" not in CF._pays.__doc__.split("never")[0] and CF._cuts({"flags": {}}, "")[0] == ("no8", True)
    assert [c for c, _v in CF._cuts({"flags": {}}, "voice")] == ["pictures"] * 4 and CF._cuts({"flags": {}, "pictures_left": 9}, "check") == []      # no step 8 after the script; no pictures once chosen

def test_one_mend_round_instead_of_two_is_the_last_cut(monkeypatch):
    CF, p = _plan(monkeypatch, 1.0, spent=430.0); p.update(rounds=1, seconds=600.0, pictures_left=0)
    assert CF.mend_rounds(dict(p, rounds=0), 600.0) == CF.ROUNDS == 2                 # the first mend round is asked at its look's own stop
    assert CF.mend_rounds(p, 600.0) == 1 and p["flags"] == {"onemend": True}           # no room for a second round's look: the first round's verdict stands
    CF, q = _plan(monkeypatch, 1.0, spent=200.0); q.update(rounds=1, seconds=600.0, pictures_left=0); assert CF.mend_rounds(q, 600.0) == 2 and q["flags"] == {}

def test_at_2_times_the_prices_it_is_held_before_the_voices(monkeypatch):
    CF, p = _plan(monkeypatch, 2.0)
    with pytest.raises(CF.Held, match="money"): CF._pays(p, "the script", 0.0, "")

@pytest.mark.parametrize("k", [0.5, 0.8, 1.0, 1.06, 1.1, 1.13, 1.2, 1.3, 1.6, 2.0, 2.5])
def test_no_road_ends_over_450(monkeypatch, k):
    """Each paid step at its most is asked first and then paid at its most (the worst case): what the road spent never passes the stop."""
    from whatifs import comicfilm as CF, comicwrite as CW
    spent = [0.0]; CF2, p = _plan(monkeypatch, k); monkeypatch.setattr(CF, "_had", lambda fid: spent[0])
    road = [("the script", lambda q: CF.writing_inr((q.get("flags") or {}).get("no8")), "")]
    road += [("the voices", lambda q: CF.voice_inr(600.0, most=True), "voice")]
    try:
        CF._pays(p, "the script", 0.0, ""); spent[0] += CF.writing_inr(p["flags"].get("no8"))           # the writer's own stop holds its calls (comicwrite.Purse)
        CF._pays(p, "the voices", CF.voice_inr(600.0), "voice"); spent[0] += CF.voice_inr(600.0); p["seconds"] = 600.0
        p["pictures_left"] = CF.pictures_most(p)
        while p["pictures_left"]: p["pictures_left"] -= 1; CF._pays(p, "a picture", CF.picture_inr(), "pictures"); spent[0] += CF.picture_inr()
        p["pictures_left"] = 0; CF._pays(p, "a look", CF.look_inr(600.0), "check"); spent[0] += CF.look_inr(600.0); p["verdict"] = ["pass", {}]
        CF._pays(p, "the door's look", CF.look_inr(600.0), "door"); spent[0] += CF.look_inr(600.0)
    except CF.Held: pass
    assert spent[0] <= 450.0 + 1e-6, (k, spent[0])

def test_the_film_never_costs_more_than_its_own_price_of_today(road, monkeypatch, setting):
    from whatifs import comicfilm as CF
    setting("COMIC_FILM_MAX_INR", "100000"); monkeypatch.setattr(CW, "run", lambda idea, ep, **k: (core.cost("comic writing", "anthropic", 1, 50.0, ep), script())[1])      # Rs 5,850: far over what it should cost
    r = CF.run(NOW); assert not r["ok"] and r["why"].startswith("money") and "voices" in r["why"] and road.bought == [] and [c for c in road.calls if c[0] == "voice"] == []

def test_the_month_begins_so_many_films_and_asks_the_governors_doors(road, monkeypatch, setting):
    from whatifs import comicfilm as CF, governor as G
    setting("COMIC_FILMS_MONTH", "1"); assert CF.run(NOW)["ok"] and CF.due(NOW) == "" and CF.run(NOW).get("skipped") and CF.due(NOW + dt.timedelta(days=10)) == "film"      # January is another month
    setting("COMIC_FILMS_MONTH", "12"); monkeypatch.setattr(G, "extras_allowed", lambda inr, kind="extra", ref=None: (False, "this month's money is spoken for"))
    r = CF.run(NOW); assert r["waits"].startswith("money") and CF.due(NOW) == "" and CF.due(NOW + dt.timedelta(hours=25)) == "film" and spent(r["id"]) == 0
    monkeypatch.setattr(G, "extras_allowed", lambda inr, kind="extra", ref=None: (True, "")); monkeypatch.setattr(G, "film_holds", lambda ep, inr: False)
    r = CF.run(NOW + dt.timedelta(hours=25)); assert r["waits"].startswith("money") and spent(r["id"]) == 0

class Killed(BaseException): pass

def test_a_job_killed_in_a_paid_call_never_pays_it_twice(road, monkeypatch):
    """A picture whose order went out with the killed job is left out (its place is drawn flat); a voice or a look that went out is asked once more (JOB M16), and a second kill there gives the film up."""
    from whatifs import comicfilm as CF
    buy = SL.buy; n = {"k": 0}
    def dies(kind, text, ep, path, **k):
        n["k"] += 1
        if n["k"] == 2: core.cost("picture", "google", 1, 0.05, ep); raise Killed()      # paid, and the job dies before the file is kept
        return buy(kind, text, ep, path, **k)
    monkeypatch.setattr(SL, "buy", dies)
    with pytest.raises(Killed): CF.run(NOW)
    monkeypatch.setattr(SL, "buy", buy); r = CF.run(NOW); assert r["ok"] and road.bought == ["place_kitchen.png", "place_roof.png", "pic_3.png"] and "place_garden.png" not in road.calls[-2][1]
    sp = SV.speak; m = {"k": 0}
    def dies_v(st, ep, wd):
        m["k"] += 1
        if m["k"] == 2: raise Killed()
        return sp(st, ep, wd)
    monkeypatch.setattr(SV, "speak", dies_v)
    with pytest.raises(Killed): CF.run(NOW)
    m["k"] = 1
    with pytest.raises(Killed): CF.run(NOW)      # asked once more, and that job dies in the same piece
    v = len([c for c in road.calls if c[0] == "voice"]); r = CF.run(NOW); assert not r["ok"] and "paid" in r["why"] and len([c for c in road.calls if c[0] == "voice"]) == v

def test_the_row_says_sending_before_an_upload_and_a_start_that_finds_it_asks_our_list_first(road, monkeypatch):
    from whatifs import comicfilm as CF, drift as DR, notify as NT
    cards = []; monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: cards.append(text)); seen = []
    def quota(path, title, desc, ep, **k): seen.append(row(ep)["status"]); raise DR.QuotaHeld("no request was sent")
    monkeypatch.setattr(SPO, "_publish_long", quota); fid = CF.run(NOW)["id"]; assert seen == ["SENDING"] and row(fid)["status"] == "HELD (no film verdict)" and CF.due(NOW) == "send"      # no request at all: set back
    def dies(path, title, desc, ep, **k): seen.append(row(ep)["status"]); raise Killed()
    monkeypatch.setattr(SPO, "_publish_long", dies)
    with pytest.raises(Killed): CF.run(NOW)
    assert row(fid)["status"] == "SENDING" and CF.due(NOW) != "send" and len(seen) == 2 and cards == []      # its upload waits its day (tests/test_job89.py, D)
    ups = []; monkeypatch.setattr(SPO, "_publish_long", lambda path, title, desc, ep, **k: ups.append(ep) or {"yt_id": "v2", "status": "PUBLIC"})
    assert CF.run(NOW)["ok"] and fid not in ups and len(ups) == 1 and row(fid)["status"] == "SENDING"

def test_the_paper_is_closed_before_anything_after_it_can_fail(road, monkeypatch):
    from whatifs import comicfilm as CF, notify as NT, storyshort as ST
    app = core.store().append; k = {"n": 0}
    def once(tab, rows):
        if tab == "Specials" and not k["n"]: k["n"] = 1; raise RuntimeError("the Sheet was away")
        return app(tab, rows)
    monkeypatch.setattr(core.store(), "append", once); assert not CF.run(NOW)["ok"]; assert CF.run(NOW)["ok"] and [c[0] for c in road.calls].count("check") == 1      # a judged film is not judged again
    monkeypatch.setattr(NT, "send", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no line"))); monkeypatch.setattr(CF, "SECONDS", (100.0, 200.0)); assert not CF.run(NOW + dt.timedelta(hours=1))["ok"]
    r = CF.run(NOW + dt.timedelta(hours=2)); assert not r["ok"] and r["gave_way"]      # K30 G5: the first far-off voice mends the telling, the second closes the paper
    assert next(x for x, d in paper() if d["id"] == r["id"])["short_id"].startswith("gaveway:")


# ------------------------------------------------------------------ part 4: who starts it (setfilm's one branch and two lines)
def test_with_comic_on_false_and_set_on_false_every_old_path_is_as_it_was(road, monkeypatch, setting):
    from whatifs import builds as BLD, manage as MG, storyshort as ST
    setting("COMIC_ON", "FALSE"); setting("SET_ON", "FALSE"); started = []; monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: started.append(a) or True); monkeypatch.setattr(MG, "_gh", lambda *a, **k: {"workflow_runs": []})
    assert SF.due(NOW) == "" and SF.run(NOW).get("skipped") and SF.start(NOW) is False and started == [] and ST.rows("comicfilm") == [] and road.calls == []

def test_comic_on_starts_its_job_through_the_sets_door_before_the_sets_are_asked(road, monkeypatch, setting):
    from whatifs import builds as BLD, manage as MG
    setting("SET_ON", "FALSE"); started = []; monkeypatch.setattr(BLD, "dispatch", lambda *a, **k: started.append(a) or True); monkeypatch.setattr(MG, "_gh", lambda *a, **k: {"workflow_runs": []})
    assert SF.due(NOW) == "comic" and SF.start(NOW) is True and started == [("special.yml", {"kind": "set"})]
    r = SF.run(NOW); assert r["ok"] and r["id"].startswith("SC") and road.up[0][0] == "public"

def test_the_sets_own_send_never_takes_a_comic_row(road, monkeypatch):
    from whatifs import comicfilm as CF, drift as DR
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: (_ for _ in ()).throw(DR.QuotaHeld("no request was sent"))); fid = CF.run(NOW)["id"]
    assert CF.unsent()["id"] == fid and SF.unsent() == []

def test_by_hand_in_his_pause_one_comic_film_is_made_and_goes_up_private(road, setting):
    from whatifs import setplan as SPL
    setting("COMIC_ON", "FALSE"); setting("PAUSED", "TRUE")
    for cell in ("comic", "comic 450", "comic-kettle 300"): setting("LONG_ALONE", cell); assert SPL.alone() is None, cell      # the sets' own film without Shorts never reads such a value
    assert SF.run(NOW).get("skipped") and road.calls == []      # paused: nothing by itself
    r = SF.run(NOW, by_hand=True); assert r["ok"] and [u[0] for u in road.up] == ["private"] and row(r["id"])["yt_id"] == "vidPRIV"


# ------------------------------------------------------------------ part 5: the whole road
REAL_FILM = CS.film

def test_the_whole_road_draws_a_real_film_whose_verdict_is_pass(road, monkeypatch):
    """The real drawing (comicshots.film, the figures stood in by comicfig where the library has none) and the real mix: an idea becomes a film with picture and sound."""
    from whatifs import comicfilm as CF, publicdoor as DOOR
    monkeypatch.setattr(CS, "film", REAL_FILM); s = script()
    for r in s["rows"]: r.update(kind="pair", draw="")      # the "picture" rows are Job 72's
    monkeypatch.setattr(CW, "run", lambda idea, ep, **k: s); r = CF.run(NOW); assert r["ok"] and DOOR.verdict(r["id"])[0] == "pass"
    f = os.path.join(CF.WORK, r["id"], "film.mp4"); probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type:format=duration", "-of", "json", f], capture_output=True, text=True, check=True)
    d = json.loads(probe.stdout); assert {x["codec_type"] for x in d["streams"]} == {"video", "audio"} and abs(float(d["format"]["duration"]) - 30.0) < 0.2
    assert sorted(os.listdir(os.path.join(CF.WORK, r["id"]))) and os.path.exists(os.path.join(CF.WORK, r["id"], "cover1.jpg")) and os.path.exists(os.path.join(CF.WORK, r["id"], "cover2.jpg"))

def _writer(calls):
    def write(idea, ep, ask=None, spent=None, keep=0, stop=0, work=None, next_title="", tries=(1, 1), points=()):
        for k in ("spine", "strangers", "words"):      # each step asks the money stop before its call, as comicwrite.Purse does
            spent(ep); p = os.path.join(work, f"{k}.json")
            if not os.path.exists(p):
                calls.append(k); core.cost("comic writing", "anthropic", 1, 0.1, ep)
                with open(p, "w") as f: json.dump({"result": k, "usual": 1, "most": 1}, f)
        return script()
    return write

def test_killed_after_every_step_in_turn_it_goes_on_and_pays_nothing_twice(road, monkeypatch, setting):
    setting("NO_DEAD_SECOND_ON", "FALSE")      # about resuming, not money: on the drawn road these stand-in prices leave no room for the new reading's kept mend
    setting("COMIC_FILM_MAX_INR", "500")      # new form (28 Dec): with both plots asked (their minimums fit), the plan with plots plus the first step already paid passes the stop on every resume; the stop still bounds what is spent below
    from whatifs import comicfilm as CF
    wrote = []; monkeypatch.setattr(CW, "run", _writer(wrote)); store = SF._store; kept = []
    def dies(p, what, wd, names, note=None): store(p, what, wd, names, note); kept.append(what); raise Killed()
    monkeypatch.setattr(SF, "_store", dies); monkeypatch.setattr(CF, "JOBS_MOST", 100); n = 0      # each kill is a job
    while True:
        n += 1; assert n < 80, kept[-12:]
        try: r = CF.run(NOW)
        except Killed: continue
        if r.get("ok"): break
        assert "waits" in r, r
    fid = r["id"]; calls = [c[0] for c in road.calls]
    assert wrote == ["spine", "strangers", "words"] and calls.count("voice") == 4 and road.bought == ["place_kitchen.png", "place_garden.png", "place_roof.png", "pic_3.png"] and calls.count("check") == 1
    assert round(spent(fid), 2) == round(3 * 11.7 + 4 * 11.7 + 4 * 5.85 + 2 * 2.34, 2) and len(kept) >= 15 and row(fid)["yt_id"] == "vidPUB"      # every paid thing once

@pytest.mark.parametrize("dear", [1.0, 2.0, 4.0, 8.0])
def test_with_every_price_at_its_highest_the_stop_holds_at_rs_450(road, monkeypatch, dear):
    """Every maker books what its call can cost at the most, at prices made `dear` times dearer: a film is finished or held, and never more than Rs 450 is spent on it."""
    from whatifs import comicfilm as CF
    pic, voice, look = CF.picture_inr, CF.voice_inr, CF.look_inr; u = core.S("USD_INR", float)
    monkeypatch.setattr(CF, "picture_inr", lambda: dear * pic()); monkeypatch.setattr(CF, "voice_inr", lambda sec, cheap=False, most=False: dear * voice(sec, cheap, most)); monkeypatch.setattr(CF, "look_inr", lambda sec, most=False: dear * look(sec, most))
    def write(idea, ep, ask=None, spent=None, keep=0, stop=0, work=None, next_title="", tries=(1, 1), points=()):
        cw = CW.Purse(ep, spent=spent, keep=keep, stop=stop)
        for k in CW.STEP_INR:
            if cw.call(lambda *a, **kw: core.cost("comic writing", "anthropic", 1, dear * CW.STEP_INR[k] * 1.6 / u, ep) or "{}", k, "", "") is None: continue
        return script()
    monkeypatch.setattr(CW, "run", write); buy = SL.buy; sp = SV.speak; cc = sys.modules["whatifs.comiccheck"].verdict
    monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, **k: (core.cost("picture", "google", 1, CF.picture_inr() / u, ep), buy(kind, text, ep, path, **k))[1])
    monkeypatch.setattr(SV, "speak", lambda st, ep, wd: (core.cost("voice", "eleven", 1, CF.voice_inr(len(st["beats"]) * LINE_S, most=True) / u, ep), sp(st, ep, wd))[1])
    monkeypatch.setattr(sys.modules["whatifs.comiccheck"], "verdict", lambda rec, path=None: (core.cost("look", "google", 1, CF.look_inr(rec["seconds"], most=True) / u, rec["id"]), cc(rec, path))[1])
    monkeypatch.setattr(CF, "SECONDS", (20.0, 840.0)); r = CF.run(NOW); fid = r["id"]
    assert spent(fid) <= 450.0 and (r.get("ok") or r["why"].startswith("money") or "its script" in r["why"]), (r, spent(fid))
    if dear >= 8.0: assert not r.get("ok")

def test_only_the_doors_judge_writes_a_pass_and_its_no_is_told_once(road, monkeypatch):
    from whatifs import comicfilm as CF, notify as NT, publicdoor as DOOR
    cards = []; monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: cards.append(text)); road.door += [("fail", {"why": "too dark", "mend": [{"scene": 0}]})] * 3
    r = CF.run(NOW); assert not r["ok"] and DOOR.verdict(r["id"])[0] == "fail" and CF.current() is None and road.up == []
    assert len(cards) == 1 and "could not be mended" in cards[0] and road.door == []      # told once, after the last try, with the film's own name


# ------------------------------------------------------------------ Job 80 part 5: a shot with a hit lays its sound on the frame the hit lands
def test_the_bed_lays_a_hits_sound_on_the_frame_of_the_hit(tmp_path):
    from whatifs import comicfilm as CF
    clock = {"words": [{"w": f"w{k}", "t0": round(0.5 * k, 3), "t1": round(0.5 * k + 0.4, 3)} for k in range(12)], "lines": [{"first": 0, "last": 5, "who": ""}, {"first": 6, "last": 11, "who": ""}]}
    who = [{"person": "hero", "pose": "stand", "face": "calm", "at": [0.4, 0.9], "scale": 1.0}]
    rows = [{"line": 0, "word": 0, "kind": "pair", "who": who, "move": "throw", "sound": "ball_bounce"}, {"line": 1, "word": 0, "kind": "pair", "who": who, "move": "", "sound": "ball_bounce", "beats": [{"at": 0.5, "who": 0, "pose": "hit"}]},]
    laid = CF.bed({"rows": rows, "plan": {}}, clock, 6.0, "SC1", str(tmp_path / "bed.wav"), 8000)
    sp = CS.spans(rows, clock, CF.FPS); want = [round(round((a / CF.FPS + CS.hit_at(r, (b - a) / CF.FPS)) * CF.FPS) / CF.FPS, 2) for r, (a, b) in zip(rows, sp)]
    assert [t for t, _n in laid] == want and want[0] == pytest.approx(0.4 + 0.23, abs=0.02) and want[1] == pytest.approx(3.0 + 0.5 * 2.9 + 0.23, abs=0.02)      # not on the shot's first frame


# ------------------------------------------------------------------ Job 82 A: the silence after a line, the hero's own voice, "seen" handed over
def test_job82_a2_the_hold_is_put_into_the_voice_and_the_clock_and_nothing_more_is_bought(road, monkeypatch):
    from whatifs import comicfilm as CF
    def write(idea, ep, ask=None, spent=None, keep=0, stop=0, work=None, next_title="", tries=(1, 1), points=()):
        s = script(); s["lines"][0]["hold"] = 1.0; s["lines"][0]["seen"] = "the kettle floats"; s["lines"][0]["shown"] = "TEA"; return s
    monkeypatch.setattr(CW, "run", write); r = CF.run(NOW); assert r["ok"], r; fid = r["id"]
    with open(os.path.join(CF.WORK, fid, "voice.json")) as f: v = json.load(f)
    W, L = v["clock"]["words"], v["clock"]["lines"]
    assert W[L[1]["first"]]["t0"] == pytest.approx(1 * LINE_S + 1.0, abs=0.03) and W[L[0]["first"]]["t0"] == pytest.approx(0.0, abs=0.03)      # the next line starts later by the hold
    assert v["seconds"] == pytest.approx(10 * LINE_S + 1.0, abs=0.03) and sf.info(os.path.join(CF.WORK, fid, "voice.wav")).duration == pytest.approx(v["seconds"], abs=0.03)
    assert sum(c[1] for c in road.calls if c[0] == "voice") == 10, "every line is bought once, the silence is not"
    rec = CF.record({"id": fid, "plan": {}, "title": "t"}, write(None, None), v, {"sounds": [], "missed": []}); assert rec["lines"][0]["seen"] == "the kettle floats" and rec["lines"][0]["shown"] == "TEA"


def test_job82_a3_the_hero_speaks_with_the_voice_of_his_kind_never_the_narrators():
    from whatifs import comicfilm as CF
    lines = [{"say": "I can fly", "who": "hero"}, {"say": "he flies", "who": ""}, {"say": "no you cannot", "who": "Mina"}]
    st = CF._story(lines, [{"name": "Tom", "voice": "HE"}, {"name": "Mina", "voice": "SHE"}])
    assert {f["id"]: f["voice"] for f in st["figures"]} == {"hero": "HE", "Mina": "SHE"} and st["beats"][1]["lines"][0]["who"] == "NARRATOR"
    st = CF._story(lines); assert st["figures"][0]["id"] == "hero" and st["figures"][0]["voice"] in CF.VOICES
    import numpy as np
    x = np.ones(100, np.float32); y, moved, put = CF.hold_in(x, 10, [{"end": 2.0}, {"end": 6.0}], [1.0, 0.5])
    assert len(y) == 115 and moved == [0.0, 1.0] and put == pytest.approx(1.5) and y[20:30].sum() == 0 and y[70:75].sum() == 0


def test_job82_b9_each_person_speaks_with_the_papers_voice_and_two_share_one_only_when_no_other_of_the_kind_is_free():
    from whatifs import comicfilm as CF
    people = [{"name": "Tom", "voice": "MAN"}, {"name": "Bob", "voice": "MAN"}, {"name": "Ann", "voice": "SHE"}, {"name": "Eve", "voice": "SHE"}]
    got = CF.cast_voices(["Eve", "Bob", "hero", "Ann", "Zed"], people)
    assert got == {"hero": "MAN", "Bob": "HE", "Ann": "SHE", "Eve": "WOMAN", "Zed": got["Zed"]} and got["Zed"] in CF.KINDS and list(got.values()).count(got["Zed"]) == 1, "the paper's order, not the order they speak"
    assert CF.cast_voices(["Tom", "Al"], [{"name": "Tom", "voice": "HE"}, {"name": "Cy", "voice": "MAN"}, {"name": "Al", "voice": "HE"}]) == {"Tom": "HE", "Al": "MAN"}, "a voice is given twice only when no other of its kind is left, and Cy, who never speaks, takes none"
    assert CF.cast_voices(["a", "b", "c"]) == {"a": "MAN", "b": "WOMAN", "c": "HE"} and CF.VOICES == ("MAN", "WOMAN", "HE", "SHE"), "without a paper: as before, in the order they speak"
