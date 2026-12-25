"""JOB 74: the comic film's own road (whatifs/comicfilm.py): an idea on tab Stories becomes a comic story film over several jobs, at most Rs 450 a film. Offline, WI_FAKE=1, every other job's part stood in."""
from whatifs import core


# ------------------------------------------------------------------ part 1: the cells
def test_the_four_cells_ship_off_and_no_money_cell_changes():
    D = core.DEFAULTS
    assert (D["COMIC_ON"][0], D["COMIC_FILM_MAX_INR"][0], D["COMIC_PICTURES_MOST"][0], D["COMIC_FILMS_MONTH"][0]) == ("FALSE", "450", "14", "12")
    assert core.S("COMIC_ON", bool) is False and core.S("COMIC_FILM_MAX_INR", float) == 450.0
    assert (D["SET_COST_MAX_INR"][0], D["SET_FILM_USD"][0], D["SET_FILMS_MONTH"][0], D["SET_ON"][0], D["LONG_ALONE"][0]) == ("976", "3.6", "2", "FALSE", "")
    keys = list(D); assert keys.index("COMIC_ON") == keys.index("SET_LAST_DISPATCH") + 1      # beside the sets' cells


# ------------------------------------------------------------------ the stand-ins of the other jobs' parts and of the paid makers
import datetime as dt, json, os, subprocess, sys, types
import numpy as np, pytest, soundfile as sf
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
    def write(idea, ep, ask=None, spent=None, keep=0, stop=0, work=None, next_title=""):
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
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None):
        R.bought.append(os.path.basename(path)); core.cost("picture", "google", 1, 0.05, ep)
        from PIL import Image
        Image.new("RGB", (64, 36), (90, 140, 200)).save(path); return path
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(CF, "music", lambda mood, n, name: np.zeros(n))
    cc = types.ModuleType("whatifs.comiccheck")
    def verdict(rec, path=None):
        R.calls.append(("check", rec["id"])); core.cost("look", "google", 1, 0.02, rec["id"])
        return R.verdicts.pop(0) if R.verdicts else ("pass", {"why": "", "faults": [], "mend": [], "not_checked": []})
    cc.verdict, cc.alike = verdict, (lambda row, last: []); monkeypatch.setitem(sys.modules, "whatifs.comiccheck", cc)
    monkeypatch.setattr(SPO, "_publish_long", lambda path, title, desc, ep, kind="", tags=(): R.up.append(("public", title, desc)) or {"yt_id": "vidPUB", "status": "PUBLIC"})
    monkeypatch.setattr(PUB, "yt_upload", lambda path, title, desc, tags, **k: R.up.append((k.get("privacy"), title, desc)) or "vidPRIV")
    monkeypatch.setattr(PUB, "yt_thumbnail", lambda *a, **k: None)
    return R

def made_steps(fid): return set(SF._rows({"id": fid}))
def row(fid): return next((r for r in core.store().rows("Specials") if r.get("id") == fid), None)
def paper(): from whatifs import storyshort as ST; return [(r, json.loads(r["json"])) for r in ST.rows("comicfilm")]


# ------------------------------------------------------------------ part 2: the order of one film
def test_the_oldest_idea_becomes_a_comic_film_step_by_step_and_goes_up(road):
    from whatifs import comicfilm as CF, publicdoor as DOOR, storyshort as ST
    assert CF.due(NOW) == "film"; r = CF.run(NOW); assert r["ok"], r; fid = r["id"]
    assert fid.startswith("SC") and [c[0] for c in road.calls] == ["script"] + ["voice"] * 4 + ["scenes", "check"] and sum(c[1] for c in road.calls if c[0] == "voice") == 10      # pieces of 10 s at most, joined
    assert road.calls[0][1:3] == ("The Kettle That Flew", "The Spoon")      # the next idea's title is the next film's name
    idea = {x["id"]: json.loads(x["json"]) for x in ST.rows("comicidea")}; assert idea["idea-kettle"]["state"] == "taken" and idea["idea-spoon"]["state"] == "waiting"
    assert road.bought == ["place_kitchen.png", "place_garden.png", "place_roof.png", "pic_3.png"]      # the most used first
    assert {"write", "script", "voice", "rec", "film", "pic-place_kitchen", "pic-pic_3", "scene000"} <= made_steps(fid)
    x = row(fid); assert (x["kind"], x["format"], x["title"]) == ("setfilm", "comic", "The Kettle That Flew") and DOOR.verdict(fid)[0] == "pass" and x["yt_id"] == "vidPUB"
    assert road.up[0][0] == "public" and road.up[0][2].startswith("0:00 part 0")
    (pr, pd), = paper(); assert pr["short_id"] == f"made: {fid}"
    short = next(json.loads(s["json"]) for s in ST.rows("comicrec") if s["id"] == fid); assert short == {"title": "The Kettle That Flew", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return"}
    wd = os.path.join(core.WORK, "back"); os.makedirs(wd, exist_ok=True); SF._back({"id": fid}, wd, "rec"); rec = json.load(open(os.path.join(wd, "comic.json")))
    assert set(rec) >= {"id", "seconds", "engine", "palette", "opening", "ending", "lines", "clock", "rows", "chapters", "sounds", "missed"} and rec["missed"] == [] and len(rec["chapters"]) == 8 and rec["seconds"] == 30.0
    assert len(rec["clock"]["lines"]) == 10 and rec["clock"]["words"][0] == {"w": "the", "t0": 0.0, "t1": 0.35} and rec["clock"]["lines"][4]["who"] == "TOM"
    assert CF.due(NOW) == "film" and CF.run(NOW)["id"] != fid      # the next idea, a film of its own

def test_a_voice_out_of_its_length_is_held_before_any_picture(road, monkeypatch):
    from whatifs import comicfilm as CF
    monkeypatch.setattr(CF, "SECONDS", (100.0, 200.0)); r = CF.run(NOW); assert not r["ok"] and "30 s long" in r["why"] and road.bought == []
    (pr, _), = paper(); assert pr["short_id"].startswith("none:") and CF.current() is None

def test_never_more_pictures_than_the_cell_and_the_most_used_ones(road, setting):
    from whatifs import comicfilm as CF
    setting("COMIC_PICTURES_MOST", "2"); assert CF.run(NOW)["ok"] and road.bought == ["place_kitchen.png", "place_garden.png"] and "roof" not in road.calls[-2][1]

def test_a_job_that_runs_out_of_time_is_gone_on_with_by_the_next(road, monkeypatch):
    from whatifs import comicfilm as CF
    left = iter([90, 90, 90, 5]); monkeypatch.setattr(SH, "time_left_min", lambda: next(left, 90)); a = CF.run(NOW); assert a["waits"].endswith("goes on from here") and CF.due(NOW) == "film"
    b = CF.run(NOW); assert b["ok"] and b["id"] == a["id"] and [c[0] for c in road.calls].count("script") == 1 and [c[0] for c in road.calls].count("voice") == 4 and len(road.bought) == len(set(road.bought)) == 4      # what is kept is not made again

def test_the_check_mends_what_it_names_alone_two_rounds_at_most(road):
    from whatifs import comicfilm as CF, publicdoor as DOOR
    road.verdicts += [("fail", {"why": "scene 1 is dull", "mend": [{"scene": 1}]}), ("fail", {"why": "the roof", "mend": [{"place": "roof"}]})]
    r = CF.run(NOW); assert r["ok"] and DOOR.verdict(r["id"])[0] == "pass" and road.drawn.count(1) == 2 and road.bought.count("place_roof.png") == 2 and road.drawn.count(0) == 1
    road.verdicts += [("fail", {"why": "x", "mend": [{"scene": 0}]})] * 3; r = CF.run(NOW); assert not r["ok"] and "said no" in r["why"] and [c[0] for c in road.calls].count("check") == 3 + 3
