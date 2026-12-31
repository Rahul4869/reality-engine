"""THE TRUE HOUR (whatifs/hourfilm.py): our own long films joined into one film of about an hour. Offline, WI_FAKE=1, made-up films of a few seconds; the paid makers and the drawer stood in."""
import datetime as dt, json, os, shutil, subprocess

import numpy as np, pytest, soundfile as sf

from whatifs import core

NOW = dt.datetime(2026, 12, 26, 9, 0, tzinfo=dt.timezone.utc)
FILM_S = 4.0      # a made-up film: its story to 2.0 s, its answer to 3.0 s, its request to the viewer from 3.2 s
CUT_S = 3.2
PALETTES = ("warm", "cool", "candy", "autumn", "night", "sea", "dawn", "slate", "mint", "rose")


class Road:
    def __init__(self): self.writes, self.voices, self.drawn, self.up, self.answers = [], [], [], [], []


def ffmpeg(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True, timeout=600)
def secs(path): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip())
def rows(tab): return core.store().rows(tab)
def special(fid): return next((r for r in rows("Specials") if r.get("id") == fid), None)
def hour_rows(): return [r for r in rows("Specials") if r.get("format") == "hour"]
def told(): return [r for r in rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(("hour_none|", "setfilm|"))]


def words_of(n):
    """What an obedient writer hands in for n films."""
    return {"bridges": [["He keeps that one thought and takes it along to bed.", "Then a new thing waits for him."] for _ in range(n - 1)],
            "end": ["Now you saw the kettle keep its promise to the man.", "Which would you keep, the kettle or the spoon?"], "choice": [1, 2], "names": ["The Kettle", "The Spoon"]}


def make_film(tmp, k, *, minutes=1.0, days=10, engine=None, palette=None):
    """One finished long film of our stage, public and on record as comicfilm leaves it."""
    from whatifs import comicfilm as CF, publish as PUB, release as REL, setfilm as SF, setplan as SPL
    fid = f"SCfilm{k:02d}"; wd = os.path.join(str(tmp), "made", fid); os.makedirs(wd, exist_ok=True); f = os.path.join(wd, f"{fid}.mp4")
    ffmpeg("-f", "lavfi", "-i", f"color=c=0x{(k * 37 % 200) + 30:02x}5060:s=64x36:r=25", "-f", "lavfi", "-i", f"sine=frequency={200 + 20 * k}:sample_rate=48000", "-t", f"{FILM_S}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", f)
    lines = [{"say": f"the man lifts kettle {k}", "ask": True, "place": "kitchen"}, {"say": "it was the kettle", "answer": True, "story_end": True, "place": "kitchen"}, {"say": "subscribe for more", "place": "kitchen"}]
    spans = [(0.0, 1.0), (2.0, 3.0), (CUT_S, 3.9)]; words, marks = [], []
    for l, (a, b) in zip(lines, spans):
        w = l["say"].split(); first = len(words); step = (b - a) / len(w)
        words += [{"w": x, "t0": round(a + i * step, 3), "t1": round(a + (i + 1) * step, 3)} for i, x in enumerate(w)]; marks.append({"first": first, "last": len(words) - 1, "who": ""})
    clock = {"words": words, "lines": marks}; engine = engine or f"engine{k}"; palette = palette or PALETTES[k % len(PALETTES)]
    script = {"drawer": "stage", "lines": lines, "rows": [{"things": [{"what": "door"}, {"what": f"thing{k}"}]}], "paper": {"carrier": "note"}, "chapters": [], "plan": {"title": f"Film {k}"}}
    for n, v in (("script.json", script), ("comic.json", {"seconds": FILM_S, "clock": clock, "engine": engine, "palette": palette, "lines": lines})):
        with open(os.path.join(wd, n), "w", encoding="utf-8") as h: json.dump(v, h)
    SF._store({"id": fid}, "rec", wd, ["script.json", "comic.json"])
    at = NOW - dt.timedelta(days=days); kept = "drive:" + str(PUB.drive_upload(f, f"{fid}.mp4")[0])
    core.store().append("Specials", [{"ts": core.iso(at), "id": fid, "kind": "setfilm", "format": "comic", "title": f"What If Film Number {k}", "status": "POSTED", "yt_id": f"yt{k:02d}", "sec": FILM_S, "file": kept, "sha": REL.sha(f)}])
    SPL._row(CF.PAPER, fid, at, short_id=f"made: {fid}", json=json.dumps({"id": fid, "pictures_all": 0, "closed": core.iso(at)}))
    SPL._row(CF.REC, fid, at, json=json.dumps({"title": f"What If Film Number {k}", "engine": engine, "palette": palette}))
    core.store().append("Lifetime", [{"yt_id": f"yt{k:02d}", "video_key": fid, "kind": "long", "days": json.dumps([[0, 100, 90, 100 * minutes / 10, 0, 0]])}])      # the more `minutes`, the more watched
    return fid


def made(tmp, n, **kw): return [make_film(tmp, k, minutes=1.0 + (n - k) * 0.1, **kw) for k in range(n)]      # film 0 the most watched


@pytest.fixture
def road(monkeypatch, setting, tmp_path):
    from whatifs import comicfilm as CF, comicstage as CG, comicwrite as CW, hourfilm as HF, publicdoor as DOOR, release as REL, setjudge as SJ, shorts2 as SH, spinoff as SPO, storyvoice as SV, clickrules as CK
    R = Road(); setting("COMIC_ON", "TRUE")
    for k, v in (("HOUR_NIGHT_ON", "FALSE"), ("HOUR_NOT_BEFORE", ""), ("HOUR_FILMS", "7")): setting(k, v)      # the hour of before, as these tests know it; the night film: test_nightfilm_1jan.py
    for m in (HF, CF): monkeypatch.setattr(m, "WORK", str(tmp_path / "work"))
    monkeypatch.setattr(REL, "WORK", str(tmp_path / "work")); monkeypatch.setattr(HF, "SIZE", (320, 180)); monkeypatch.setattr(SJ, "CHAPTER_S", 1.0); monkeypatch.setattr(SH, "time_left_min", lambda: None)
    def door(role, prompt, system="", max_tokens=6000, episode=None, step=""):
        R.writes.append((role, step, episode, prompt)); core.cost("comic writing", "anthropic", 1, 0.02, episode)
        return R.answers.pop(0) if R.answers else words_of(prompt.count("\nSTORY "))
    monkeypatch.setattr(CW, "_door", door)
    def speak(st, ep, wd):
        os.makedirs(wd, exist_ok=True); lines = [b["lines"][0] for b in st["beats"]]; R.voices.append([l["say"] for l in lines]); core.cost("voice", "eleven", 1, 0.01, f"{ep}|short")
        assert {l["who"] for l in lines} == {"NARRATOR"}; n = len(lines); t = np.arange(int(n * 1.5 * 8000)) / 8000
        sf.write(os.path.join(wd, "voice.wav"), (0.3 * np.sin(2 * np.pi * 300 * t)).astype(np.float32), 8000)
        units = [{"start": k * 1.5, "end": k * 1.5 + 1.2, "words": [{"w": w, "s": k * 1.5 + j * 0.1, "e": k * 1.5 + j * 0.1 + 0.09} for j, w in enumerate(l["say"].split())]} for k, l in enumerate(lines)]
        return {"wav": os.path.join(wd, "voice.wav"), "seconds": n * 1.5, "timeline": {"units": units}, "clock": [], "left_out": []}
    monkeypatch.setattr(SV, "speak", speak)
    def film(rows_, places, clock, out, lib=None, fps=25, procs=None, notes=None, share=None):
        from whatifs import comicshots as CS
        R.drawn.append(rows_); n = round(CS.end(clock) * fps); ffmpeg("-f", "lavfi", "-i", f"color=c=navy:s=64x36:r={fps}", "-frames:v", str(n), "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", out); return out
    monkeypatch.setattr(CG, "film", film)
    def pen(o, wall, d, run=None):
        from PIL import Image
        os.makedirs(d, exist_ok=True); f = os.path.join(d, "cover.png"); Image.new("RGB", (1280, 720), wall).save(f); R.pen = getattr(R, "pen", []) + [o["words"]]; return f, {}, []
    monkeypatch.setattr(CK, "draw_cover", pen)
    real = SPO._publish_long
    def publish(path, title, desc, ep, **kw):
        got = real(path, title, desc, ep, **kw); R.up.append((ep, title, desc, secs(path), got)); return got
    monkeypatch.setattr(SPO, "_publish_long", publish)
    monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, ""))
    return R


# ------------------------------------------------------------------ 1. when
def test_the_cells():
    D = core.DEFAULTS
    assert (D["HOUR_ON"][0], D["HOUR_FILMS"][0], D["HOUR_MAX_INR"][0]) == ("TRUE", "5", "90") and all(len(D[k][1]) > 20 for k in ("HOUR_ON", "HOUR_FILMS", "HOUR_MAX_INR"))


def test_six_films_start_nothing_and_the_seventh_starts_it(road, tmp_path, setting):
    from whatifs import hourfilm as HF, setfilm as SF
    made(tmp_path, 6)
    assert HF.due(NOW) == "" and not HF.run(NOW)["ok"] and road.writes == [] and hour_rows() == []
    make_film(tmp_path, 6, days=2)
    assert HF.due(NOW) == "", "the seventh is not three days old yet"
    assert HF.due(NOW + dt.timedelta(days=2)) == "film" and SF.due(NOW + dt.timedelta(days=2)) == "hour"      # where the tick starts long films
    setting("HOUR_ON", "FALSE"); assert HF.due(NOW + dt.timedelta(days=2)) == ""
    setting("HOUR_ON", "TRUE"); setting("COMIC_ON", "FALSE"); assert HF.due(NOW + dt.timedelta(days=2)) == ""


def test_youtube_s_own_record_and_the_drawer_count(road, tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, hourfilm as HF, setplan as SPL, fakes as FK
    ids = made(tmp_path, 7); assert HF.due(NOW) == "film"
    seen = FK.video_states
    monkeypatch.setattr(FK, "video_states", lambda v: {**seen(v), "yt03": {"upload": "processed", "privacy": "private", "blocked": [], "rating": ""}})
    assert HF.due(NOW) == "", "one is private on YouTube"
    monkeypatch.setattr(FK, "video_states", seen)
    SPL._row(CF.PAPER, ids[3], NOW, json=json.dumps({"id": ids[3], "pictures_all": 12}))
    assert HF.due(NOW) == "", "one was drawn from bought pictures, not on our stage"


def test_not_while_a_long_film_is_in_the_making_or_waits_for_its_hour(road, tmp_path):
    from whatifs import comicfilm as CF, hourfilm as HF, setplan as SPL
    ids = made(tmp_path, 7)
    SPL._row(CF.PAPER, "SCnew", NOW, json=json.dumps({"id": "SCnew", "step": "voice"}))
    assert HF.due(NOW) == ""
    CF._close({"id": "SCnew"}, "none: given up", NOW); assert HF.due(NOW) == "film"
    CF._try(ids[0], {"at": core.iso(NOW + dt.timedelta(hours=5))}, NOW)
    assert HF.due(NOW) == "", "a long film waits for its hour"


# ------------------------------------------------------------------ 2. which and in what order
def test_the_order_best_first_second_the_weakest_in_the_middle_a_strong_one_last():
    from whatifs import hourfilm as HF
    assert HF.arrange(list(range(7))) == [0, 1, 4, 6, 5, 3, 2]
    nine = HF.arrange(list(range(9))); assert (nine[0], nine[1], nine[4], nine[-1]) == (0, 1, 8, 2) and sorted(nine) == list(range(9))


def test_two_films_of_the_same_words_are_not_neighbours_when_another_order_avoids_it():
    from whatifs import hourfilm as HF
    w = {i: {"engine": f"e{i}", "palette": f"p{i}"} for i in range(7)}
    assert HF.apart([0, 1, 4, 6, 5, 3, 2], w) == [0, 1, 4, 6, 5, 3, 2]
    w[6] = dict(w[4])      # two neighbours of the plain order are twins
    got = HF.apart([0, 1, 4, 6, 5, 3, 2], w)
    assert abs(got.index(4) - got.index(6)) > 1 and (got[0], got[1], got[3], got[-1]) == (0, 1, 6, 2) and sorted(got) == list(range(7))
    alike = {i: {"engine": "e", "palette": "p"} for i in range(7)}
    assert HF.apart([0, 1, 4, 6, 5, 3, 2], alike) == [0, 1, 4, 6, 5, 3, 2], "no order avoids it: the plain one stands"


def test_the_most_minutes_watched_for_a_view_and_views_where_none_is_kept(road, tmp_path, setting):
    from whatifs import hourfilm as HF
    made(tmp_path, 10)
    best = [r["id"] for r in HF.ready(NOW)]
    assert len(best) == 9 and best[0] == "SCfilm00" and best[-1] == "SCfilm08"
    assert HF.figures({"id": "none", "yt_id": "x", "views_7d": 500}, []) == (0, 0.0, 500.0)


# ------------------------------------------------------------------ 3. the cut
def test_the_cut_takes_the_question_away():
    from whatifs import hourfilm as HF
    clock = {"words": [{"w": "a", "t0": 0.0, "t1": 1.0}, {"w": "b", "t0": 2.0, "t1": 3.0}, {"w": "c", "t0": 3.2, "t1": 3.9}], "lines": [{"first": i, "last": i} for i in range(3)]}
    joke = {"say": "who ate it", "ask": True}; answer = {"say": "the man did", "answer": True}
    assert HF.cut_at([joke, answer, {"say": "Subscribe for more."}], clock) == 3.2      # the request to the viewer: cut where it starts
    assert HF.cut_at([joke, answer, {"say": "what would you do", "ask": True}], clock) == 3.2      # a line after the answer that carries "ask"
    assert HF.cut_at([joke, answer, {"say": "the kettle sleeps"}], clock) == 3.0      # none: the end of the line that answers
    assert HF.cut_at([joke, {"say": "no mark"}, {"say": "none here"}], clock) == 3.9, "the joke question inside the story never cuts"
    five = {"words": [{"w": "a", "t0": float(i), "t1": i + 0.61} for i in range(5)], "lines": [{"first": i, "last": i} for i in range(5)]}; plain = {"say": "the man waits"}
    assert HF.cut_at([{"say": "Subscribe for more."}, plain, plain, plain, plain], five) == 4.61, "with no answer marked, a request far before the end never cuts the story"
    odd = {"words": [{"w": "a", "t0": 0.0, "t1": 1.01}, {"w": "b", "t0": 2.03, "t1": 3.0}], "lines": [{"first": 0, "last": 0}, {"first": 1, "last": 1}]}
    assert HF.cut_at([answer, {"say": "Subscribe for more."}], odd) == 2.0 and HF.cut_at([answer, plain], odd) == 1.04      # whole pictures: before the word that is cut off, after the last one heard


# ------------------------------------------------------------------ the whole film
def test_the_hour_film_is_as_long_as_its_parts_and_its_title_tells_the_truth(road, tmp_path):
    from whatifs import comicfilm as CF, hourfilm as HF, publicdoor as DOOR, setfilm as SF, storyshort as ST
    ids = made(tmp_path, 7); r = HF.run(NOW); assert r["ok"], (r, told())
    x, = hour_rows(); fid = x["id"]; assert (x["kind"], x["format"]) == ("setfilm", "hour") and x["yt_id"] == "fake" + fid and DOOR.verdict(fid)[0] == "pass"
    assert [w[:3] for w in road.writes] == [("story_writer", "hour", fid)] and len(road.voices) == 7 and len(road.drawn) == 7      # one writing call; six bridges, end
    (ep, title, desc, sec, _got), = road.up
    rec = json.loads(x["line_map"]); assert rec["films"] == [ids[i] for i in (0, 1, 4, 6, 5, 3, 2)]
    parts = rec["parts"]; assert [p[0] for p in parts] == ["film"] + ["black", "bridge", "black", "film"] * 6 + ["end"], "the best film starts it: nothing stands before it"
    assert all(n == 10 for kind, n in parts if kind == "black") and all(n == round(CUT_S * 25) for kind, n in parts if kind == "film")      # 0.4 s of black; each film cut before its request
    assert all(125 <= n <= 225 for kind, n in parts if kind == "bridge") and parts[-1][1] <= 375
    want = sum(n for _k, n in parts) / 25; assert abs(sec - want) < 0.2 and abs(float(x["sec"]) - want) < 0.2
    assert 60 <= want < 120 and len(title) <= 90 and title == "1 Minute of What If Stories (The Kettle, The Spoon and More)"      # the file is just over a minute
    for i, k in enumerate(rec["films"]):
        f = special(k); assert f["title"] in desc and f"https://www.youtube.com/watch?v={f['yt_id']}" in desc
    assert "\n0:00 What If Film Number 0\n" in desc and len(rec["chapters"]) == 7
    at_ = [sum(n for _k, n in parts[:i]) / 25 for i, (k, _n) in enumerate(parts) if k == "film"]; assert [c[0] for c in rec["chapters"]] == [round(x, 2) for x in at_], "each chapter starts where its film starts"
    hero = [s["who"][0]["person"] for s, in road.drawn]; assert hero == ["hero"] * 7 and {s["light"] for s, in road.drawn} == {"night"} and len({s["place"] for s, in road.drawn}) == 1
    assert [t["what"] for s, in road.drawn[:-1] for t in s["things"]] == [f"thing{int(k[-2:])}" for k in rec["films"][1:]]      # at each bridge one thing of the next film, never a fixture of a room
    assert rows("Cost_Log") and all(str(c["episode_id"]).split("|")[0] == fid for c in rows("Cost_Log"))
    assert road.pen == ["1 MINUTE"] * 2      # a file under an hour never says "1 HOUR"
    (p,) = [json.loads(q["json"]) for q in ST.rows("hourfilm")]; assert [q["short_id"] for q in ST.rows("hourfilm")] == [f"made: {fid}"] and p["id"] == fid
    assert SF.unsent() == [], "the sets' own send never takes it"
    at = core.parse_iso(CF._tried(fid)["at"]); assert core.parse_iso(CF.publish_slot(NOW)).date() != at.date(), "one long film a day: the next one takes another day"
    size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", os.path.join(HF.WORK, fid, f"{fid}.mp4")], capture_output=True, text=True).stdout.strip()
    assert size == "320x180"
    wd = str(tmp_path / "back"); os.makedirs(wd); SF._back({"id": fid}, wd, "rec"); d = json.load(open(os.path.join(wd, "comic.json"))); said = [u["text"] for u in CF.line_units(d["lines"], d["clock"])]
    assert "it was the kettle" in said and "subscribe for more" not in said      # its captions: every line that is heard, no other


def test_the_title_never_names_a_longer_time_than_the_file_has():
    from whatifs import hourfilm as HF
    assert HF.title(3600, "Name One", "Name Two") == "1 Hour of What If Stories (Name One, Name Two and More)"
    assert HF.title(3599, "A", "B").startswith("59 Minutes of") and HF.title(5399, "A", "B").startswith("1 Hour 25 Minutes of")
    assert len(HF.title(5999, "x" * HF.NAME_MOST, "y" * HF.NAME_MOST)) <= 90 and "y" * HF.NAME_MOST in HF.title(5999, "x" * HF.NAME_MOST, "y" * HF.NAME_MOST)


def test_its_shots_are_shots_the_stage_can_draw():
    from whatifs import hourfilm as HF, stagewrite as SW
    r = HF.shot("note"); assert SW.row_faults(r, [{"say": "a quiet line", "place": HF.PLACE}], {"hero"}, []) == []
    assert r["camera"]["move"] == "push_in" and r["light"] == "night"


def test_words_that_break_the_film_s_word_checks_are_written_again_and_after_three_tries_given_up_and_told_once(road, tmp_path):
    from whatifs import hourfilm as HF, storyshort as ST
    made(tmp_path, 7); long_ = words_of(7); long_["bridges"][0] = ["one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty twentyone"]
    ask = words_of(7); ask["end"] = ["Now you saw the kettle keep its promise to the man.", "Subscribe, or would you keep the spoon or not?"]
    road.answers[:] = [long_, ask, "not json at all"]
    r = HF.run(NOW); assert not r["ok"] and len(road.writes) == 3 and road.voices == [] and road.drawn == [] and len(told()) == 1
    assert "not 12 to 20" in road.writes[1][3], "the writer is told what was wrong"      # 29 Dec 2026: a bridge is a whole sentence now, 12 to 20 words
    assert HF.due(NOW) == "" and not HF.run(NOW)["ok"] and len(road.writes) == 3 and len(told()) == 1
    assert [q["short_id"].startswith("none:") for q in ST.rows("hourfilm")] == [True]


def test_a_film_that_fails_its_check_is_kept_and_told_once(road, tmp_path, monkeypatch):
    from whatifs import hourfilm as HF
    made(tmp_path, 7)
    monkeypatch.setattr(HF, "measured", lambda path, rec, title: ["it is too quiet"])
    r = HF.run(NOW); x, = hour_rows(); assert not r["ok"] and x["status"].startswith("FILE_HELD") and x["file"].startswith("drive:") and not x.get("yt_id") and road.up == []
    assert len(told()) == 1 and HF.due(NOW) == ""


def test_without_its_own_drawing_the_best_film_s_cover_carries_the_words(road, tmp_path, monkeypatch):
    from whatifs import clickrules as CK, hourfilm as HF, setfilm as SF
    made(tmp_path, 7)
    def broken(*a, **k): raise RuntimeError("no drawer here")
    monkeypatch.setattr(CK, "draw_cover", broken)
    assert HF.run(NOW)["ok"]; x, = hour_rows(); assert x["cover"].startswith("drive:")
    wd = str(tmp_path / "back"); os.makedirs(wd); SF._back({"id": x["id"]}, wd, "covers"); assert sorted(n for n in os.listdir(wd) if n.startswith("cover")) == ["cover1.jpg", "cover2.jpg"]


# ------------------------------------------------------------------ killed after every step
class Dead(BaseException): pass


def test_killed_after_every_step_it_goes_on_and_pays_nothing_twice(road, tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, hourfilm as HF, publicdoor as DOOR, setfilm as SF
    made(tmp_path, 7); armed = [True]; died = []
    def dies_after(mod, name, label):
        real = getattr(mod, name)
        def f(*a, **k):
            got = real(*a, **k)
            what = label(*a)
            if what and armed[0] and what not in died: armed[0] = False; died.append(what); raise Dead(what)
            return got
        monkeypatch.setattr(mod, name, f)
    dies_after(SF, "_store", lambda p, what, *a: what if p["id"].startswith("HR") else "")
    dies_after(CF, "send", lambda *a: "send")
    dies_after(DOOR, "sweep", lambda *a: "judged")
    dies_after(HF, "_row", lambda *a: "row")
    dies_after(HF, "_close", lambda *a: "closed")
    for _n in range(60):
        armed[0] = True
        try:
            r = HF.run(NOW)
            if not r["ok"]: break
        except Dead: pass
        shutil.rmtree(HF.WORK, ignore_errors=True)      # the next job starts on an empty disk
    assert died[:2] == ["words", "voice0"] and {f"voice{k}" for k in range(7)} | {f"pic{k}" for k in range(7)} | {"covers", "rec", "row", "judged", "closed", "send"} <= set(died), died
    assert len(road.writes) == 1 and len(road.voices) == 7 and len(road.drawn) == 7 and len(road.up) == 1 and len(hour_rows()) == 1 and hour_rows()[0]["yt_id"]
    assert HF.due(NOW) == "" and told() == []


def test_a_job_killed_inside_a_paid_call_never_pays_it_again(road, tmp_path, monkeypatch):
    from whatifs import hourfilm as HF, storyvoice as SV
    made(tmp_path, 7); real = SV.speak; n = []
    def speak(*a):
        n.append(1); real(*a); raise Dead("in the call")
    monkeypatch.setattr(SV, "speak", speak)
    with pytest.raises(Dead): HF.run(NOW)
    monkeypatch.setattr(SV, "speak", real); r = HF.run(NOW)
    assert not r["ok"] and len(road.voices) == 1 and len(told()) == 1


# ------------------------------------------------------------------ not twice, the money, the pause
def test_not_twice_in_28_days_and_no_film_twice(road, tmp_path):
    from whatifs import hourfilm as HF
    made(tmp_path, 14); assert HF.run(NOW)["ok"]
    first = json.loads(hour_rows()[0]["line_map"])["films"]; assert len(first) == 9
    for days in (1, 27): assert HF.due(NOW + dt.timedelta(days=days)) == ""
    later = NOW + dt.timedelta(days=60)
    assert HF.due(later) == "", "only five stand in no joined film"
    for k in (14, 15): make_film(tmp_path, k)
    assert HF.due(later) == "film" and HF.run(later)["ok"]
    second = json.loads(hour_rows()[1]["line_map"])["films"]; assert len(second) == 7 and not set(first) & set(second)


def test_the_money_door_closed_buys_nothing(road, tmp_path, monkeypatch, setting):
    from whatifs import governor as G, hourfilm as HF
    made(tmp_path, 7); real = G.extras_allowed
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (False, "closed"))
    r = HF.run(NOW); assert not r["ok"] and "money" in r["waits"] and road.writes == [] and road.voices == [] and road.drawn == [] and rows("Cost_Log") == []
    monkeypatch.setattr(G, "extras_allowed", real); setting("HOUR_MAX_INR", "10")
    r = HF.run(NOW + dt.timedelta(days=2)); assert not r["ok"] and "10" in r["why"] and road.writes == [] and road.voices == [] and len(told()) == 1


def test_in_the_owner_s_pause_nothing(road, tmp_path, setting):
    from whatifs import hourfilm as HF, setfilm as SF, storyshort as ST
    made(tmp_path, 7); setting("PAUSED", "TRUE")
    from whatifs import manage as MG
    assert MG.paused() and HF.due(NOW) == "" and not HF.run(NOW)["ok"] and SF.due(NOW) != "hour"
    SF.run(NOW); assert road.writes == [] and road.voices == [] and ST.rows("hourfilm") == []


def test_a_record_of_youtube_that_cannot_be_read_holds_nothing_for_good(road, tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, hourfilm as HF, fakes as FK
    made(tmp_path, 7); seen = FK.video_states; send = CF.send
    monkeypatch.setattr(CF, "send", lambda row, private, now=None: {"status": "waits"}); assert HF.run(NOW)["ok"]      # made and passed, not yet sent
    monkeypatch.setattr(CF, "send", send); monkeypatch.setattr(FK, "video_states", lambda v: None)
    assert not HF.run(NOW)["ok"] and hour_rows()[0]["status"] == "HELD (no film verdict)" and told() == []      # its status stays as the door left it
    monkeypatch.setattr(FK, "video_states", seen); assert HF.run(NOW)["ok"] and hour_rows()[0]["yt_id"]


# ------------------------------------------------------------------ 8. the old road
def test_the_retired_compilation_cannot_start_while_stories_are_on(setting):
    from whatifs import publicdoor as DOOR
    setting("STORY_ON", "TRUE")
    assert core.S("COMPILATION_ON", bool) and DOOR.may_start("compilation") == (False, DOOR.OLD_LONGS_REST)


def test_a_step_that_never_comes_is_told_rests_and_is_given_up(road, tmp_path, monkeypatch):
    from whatifs import comicstage as CG, hourfilm as HF, storyshort as ST
    made(tmp_path, 7)
    def none(*a, **k): raise CG.NotDrawn("no browser")
    monkeypatch.setattr(CG, "film", none); at = NOW; tries = 0; free = 0
    for _h in range(24 * 40):
        if HF.due(at) == "film":
            r = HF.run(at); tries += 1
            if "why" in r: break
        else: free += 1
        at += dt.timedelta(hours=1)
    assert tries == HF.WAITS_MOST and free > 24 * 10, "from the twelfth on one try a day: the other films' steps get the hours between"
    keys = [str(x.get("dedupe_key")) for x in rows("Owner_Actions")]; assert sum(k.startswith("hour_waits|") for k in keys) == 1 and sum(k.startswith("hour_none|") for k in keys) == 1
    assert len(road.voices) == 7 and [q["short_id"].startswith("none:") for q in ST.rows("hourfilm")] == [True]


def test_it_leaves_the_long_films_still_owed_their_money(road, tmp_path, monkeypatch):
    from whatifs import governor as G, hourfilm as HF
    made(tmp_path, 7); monkeypatch.setattr(G, "long_first", lambda *a: True); monkeypatch.setattr(G, "long_price", lambda *a: 100.0); monkeypatch.setattr(G, "film_room_inr", lambda *a, **k: 310.0)
    monkeypatch.setattr(G, "long_kept", lambda *a: 3); r = HF.run(NOW)
    assert not r["ok"] and r["waits"].startswith("money") and "3 film(s) still owed" in r["waits"] and road.writes == []
    monkeypatch.setattr(G, "long_kept", lambda *a: 0); assert HF.run(NOW + dt.timedelta(days=2))["ok"]


def test_a_film_that_left_the_list_holds_the_joined_one_and_is_told(road, tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, hourfilm as HF
    ids = made(tmp_path, 7); real = CF.send; monkeypatch.setattr(CF, "send", lambda *a: {"status": "waits"}); HF.run(NOW); monkeypatch.setattr(CF, "send", real)
    special_ = HF._special; monkeypatch.setattr(HF, "_special", lambda f: None if f == ids[3] else special_(f))
    assert HF.due(NOW) == "send"; r = HF.run(NOW); assert not r["ok"] and road.up == [] and hour_rows()[0]["status"].startswith("HELD") and len(told()) == 1
