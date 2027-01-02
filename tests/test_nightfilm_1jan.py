"""THE NIGHT FILM AND THE FULL STORY (whatifs/hourfilm.py, 1 Jan 2027): our painted long films joined into one, with nothing bought. Offline, WI_FAKE=1, made-up films of a few seconds."""
import datetime as dt, json, os, subprocess

import numpy as np, pytest, soundfile as sf

from whatifs import core
from tests.test_hourfilm import NOW, ffmpeg, hour_rows, road, rows, secs, special, told      # noqa: F401 - road is a fixture

FILM_S, ASK_S = 12.0, 10.4      # a made-up film: its answer ends at 9.0 s, its request to the viewer begins at 10.4 s
D = dt.timedelta(days=1)


def painted_film(tmp, k, *, days=10, watched=5.0, gain=0.2, hit=False, goes_on="", store_pic=True, cover=False):
    """One finished painted long film, public and on record as comicfilm leaves it: 60 pictures a second, a voice of `gain`, a painting seen from very far kept in the store under its own name."""
    from PIL import Image
    from whatifs import comicfilm as CF, publish as PUB, release as REL, setfilm as SF, setplan as SPL
    fid = f"SCpaint{k:02d}"; wd = os.path.join(str(tmp), "made", fid); os.makedirs(wd, exist_ok=True); f, w = os.path.join(wd, f"{fid}.mp4"), os.path.join(wd, "s.wav")
    t = np.arange(int(FILM_S * 48000)) / 48000; y = gain * np.sin(2 * np.pi * (220 + 20 * k) * t) * (0.55 + 0.45 * np.sin(2 * np.pi * 1.5 * t))
    if hit: y[4 * 48000:int(4.5 * 48000)] = 0.98 * np.sin(2 * np.pi * 90 * t[:24000])      # a blow, far over the voice
    sf.write(w, y.astype(np.float32), 48000)
    ffmpeg("-f", "lavfi", "-i", f"color=c=0x{(k * 37 % 200) + 30:02x}5060:s=64x36:r=60", "-i", w, "-t", f"{FILM_S}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", f)
    lines = [{"say": f"What if river {k} stood still"}, {"say": "the bridge held", "answer": True}, {"say": "subscribe for more"}]; words, marks = [], []
    for l, (a, b) in zip(lines, ((0.2, 2.0), (7.0, 9.0), (ASK_S, 11.6))):
        ws = l["say"].split(); first = len(words); step = (b - a) / len(ws)
        words += [{"w": x, "t0": round(a + i * step, 3), "t1": round(a + (i + 1) * step, 3)} for i, x in enumerate(ws)]; marks.append({"first": first, "last": len(words) - 1, "who": ""})
    clock = {"words": words, "lines": marks}; name = f"near{k}", f"far{k}", f"tall{k}"
    painted = {"flow": {}, "fields": {n: {"pic": f"paint/{fid}_{n}.png"} for n in name}, "plans": [{}] * 3,
               "sheets": [{"id": "flow_01", "kind": "place", "flow": "wide", "ready": True, "fields": [{"name": name[0]}, {"name": name[1]}]}, {"id": "up_01", "kind": "place", "flow": "tall", "ready": True, "fields": [{"name": name[2]}]}],
               "shots": [{"layers": [{"place": n}], "flow": {"view": v}, "t0": a, "t1": b} for n, v, a, b in ((name[0], "from the knees up, close", 0, 4), (name[1], "from very far, the whole place over them", 4, 8), (name[2], "from very far", 8, 12))]}
    script = {"drawer": "stage", "lines": lines, "rows": [], "paper": {}, "painted": painted, "chapters": [{"line": 0, "name": f"River {k}"}, {"line": 1, "name": f"Bridge {k}"}]}
    for n, v in (("script.json", script), ("comic.json", {"seconds": FILM_S, "clock": clock, "lines": lines})):
        with open(os.path.join(wd, n), "w", encoding="utf-8") as h: json.dump(v, h)
    SF._store({"id": fid}, "rec", wd, ["script.json", "comic.json"])
    if store_pic:
        pic = os.path.join(wd, f"{fid}_far{k}.png"); Image.new("RGB", (688, 384), (40, 60, 200)).save(pic); PUB.drive_upload(pic, os.path.basename(pic))
    at = NOW - days * D; row = {"ts": core.iso(at), "id": fid, "kind": "setfilm", "format": "comic", "title": f"What If River {k} Stood Still", "status": "POSTED", "yt_id": f"ytp{k:02d}", "sec": FILM_S,
                                "file": "drive:" + str(PUB.drive_upload(f, f"{fid}.mp4")[0]), "sha": REL.sha(f)}
    if cover: c = os.path.join(wd, "c.jpg"); Image.new("RGB", (1280, 720), (200, 30, 30)).save(c); row["cover"] = "drive:" + str(PUB.drive_upload(c, f"{fid}_cover.jpg")[0])
    core.store().append("Specials", [row]); SPL._row(CF.IDEA, f"CI{k}", at, json=json.dumps({"title": row["title"], **({"goes_on": goes_on} if goes_on else {})}))
    SPL._row(CF.PAPER, fid, at, short_id=f"made: {fid}", json=json.dumps({"id": fid, "idea": f"CI{k}", "pictures_all": 12, "painted_fields": 12, "closed": core.iso(at)}))
    SPL._row(CF.REC, fid, at, json=json.dumps({"title": row["title"], "drawer": "painted", "painted": {"fields": 12}}))
    if watched: core.store().append("Lifetime", [{"yt_id": row["yt_id"], "video_key": fid, "kind": "long", "published": core.iso(at), "days": json.dumps([[0, 5000, 4500, 5000 * watched / 12, 0, 0]])}])
    return fid


@pytest.fixture
def night(road, setting):
    """Today's cells, and a day after the one before which no joined film goes out."""
    for k in ("HOUR_NIGHT_ON", "HOUR_FILMS", "FULL_STORY_ON", "SHORT_LUFS"): setting(k, core.DEFAULTS[k][0])
    return road


def rec_of(row): return json.loads(row["line_map"])
def file_of(row): from whatifs import hourfilm as HF; return os.path.join(HF.WORK, row["id"], f"{row['id']}.mp4")
def bought(r): return r.writes or r.voices or r.drawn or rows("Cost_Log")


# ------------------------------------------------------------------ the month of five painted films
def test_five_painted_films_end_in_one_night_film(night, tmp_path):
    from whatifs import comicfilm as CF, hourfilm as HF, publicdoor as DOOR, setfilm as SF, storyshort as ST
    loud = (0.05, 0.5, 0.12, 0.3, 0.08); watch = (3.0, 6.0, 4.0, 5.0, 2.0)
    ids = [painted_film(tmp_path, k, gain=loud[k], watched=watch[k], hit=k == 0) for k in range(4)]
    assert HF.due(NOW) == "", "four are too few"
    ids.append(painted_film(tmp_path, 4, gain=loud[4], watched=watch[4])); assert HF.due(NOW) == "film" and SF.due(NOW) == "hour"
    r = HF.run(NOW); assert r["ok"], (r, told())
    x, = hour_rows(); rec = rec_of(x); assert not bought(night), "nothing is written, spoken, painted or paid"
    assert rec["kind"] == "night" and rec["films"] == [ids[k] for k in (1, 3, 2, 0, 4)], "the best watched first"
    parts = rec["parts"]; assert [p[0] for p in parts] == ["film"] + ["bridge", "film"] * 4 + ["end"] and rec["fps"] == 30
    assert all(n == round(4.0 * 30) for k, n in parts if k == "bridge") and all(n == round(ASK_S * 30) for k, n in parts if k == "film")      # its last word ends at 9.0 s; it is gone where the request to the viewer would begin
    want = sum(n for _k, n in parts) / 30; (ep, title, desc, sec, _g), = night.up; assert abs(sec - want) < 0.2 and abs(float(x["sec"]) - want) < 0.2
    assert title == "1 Minute of What If Stories to Fall Asleep To" and 60 <= sec < 120
    starts = [round(sum(n for _k, n in parts[:i]) / 30, 2) for i, (k, _n) in enumerate(parts) if k == "film"]; assert rec["chapters"] == [[s, special(f)["title"]] for s, f in zip(starts, rec["films"])]
    first = desc.splitlines()[0]; assert "joined" in first and "5 films of this channel" in first and "softer sound" in first
    assert "\n0:00 What If River 1 Stood Still\n" in desc and all(f"watch?v={special(f)['yt_id']}" in desc for f in ids)
    assert x["yt_id"] == "fake" + x["id"] and DOOR.verdict(x["id"])[0] == "pass" and [q["short_id"] for q in ST.rows("hourfilm")] == [f"made: {x['id']}"]
    # its loudness: soft as a whole, one level from film to film, the blow of film 0 held down
    from whatifs import shortab as AB
    f = file_of(x); lu = AB.loudness(f)[0]; assert HF.NIGHT_BAND[0] <= lu <= HF.NIGHT_BAND[1], lu
    walk = HF.loud_walk(f); assert HF.uneven(walk, rec, lu) == [] and len(walk) > sec * 9
    wd = str(tmp_path / "back"); os.makedirs(wd); SF._back({"id": x["id"]}, wd, "rec"); d = json.load(open(os.path.join(wd, "comic.json"))); said = [u["text"] for u in CF.line_units(d["lines"], d["clock"])]
    assert said.count("the bridge held") == 5 and "subscribe for more" not in said and 0 < len(d["tags"]) <= 8 and "stories to fall asleep to" not in d["tags"]
    assert HF.due(NOW + D) == "" and special(ids[0])["yt_id"] == "ytp00"


def test_the_card_is_the_next_film_s_own_widest_painting_in_motion_with_its_question(night, tmp_path):
    from whatifs import hourfilm as HF
    for k in range(5): painted_film(tmp_path, k)
    assert HF.run(NOW)["ok"]; x, = hour_rows(); rec = rec_of(x); f = file_of(x); at = rec["parts"][0][1] / rec["fps"]
    def still(t):
        o = str(tmp_path / f"s{t:.2f}.png"); ffmpeg("-ss", f"{t:.3f}", "-i", f, "-frames:v", "1", o)
        from PIL import Image
        return np.asarray(Image.open(o).convert("RGB"), np.int16)
    mid = still(at + 2.0); r, g, b = np.median(mid.reshape(-1, 3), 0); assert b > 90 and b > 2 * r, (r, g, b)      # the blue painting of the store, not the film's own grey
    assert (mid.min(2) > 180).mean() > 0.01, "its words stand on it"
    assert still(at + 0.02).mean() < 25 and still(at + 3.95).mean() < 25, "out of the dark, into the dark"
    end = still(float(x["sec"]) - 0.1); assert end.mean() < 12


def test_a_card_moves(tmp_path, monkeypatch):
    from PIL import Image
    from whatifs import hourfilm as HF
    monkeypatch.setattr(HF, "SIZE", (320, 180)); a = np.zeros((384, 688, 3), np.uint8); a[:, ::40] = 255; pic = str(tmp_path / "p.png"); Image.fromarray(a).save(pic); out = str(tmp_path / "c.mp4")
    HF._card(pic, "What If It Moved?", out, 120, 30); assert abs(secs(out) - 4.0) < 0.05
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", out, "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout; fr = np.frombuffer(raw, np.uint8).reshape(-1, 180, 320).astype(np.int16)
    assert len(fr) == 120 and np.abs(fr[40, :20] - fr[80, :20]).mean() > 3


def test_the_widest_painting_is_seen_from_far_never_an_upright_one_and_a_lost_one_is_a_frame_of_the_film(night, tmp_path):
    from whatifs import comicfilm as CF, hourfilm as HF, release as REL
    fid = painted_film(tmp_path, 7, store_pic=False); rec = CF.paper_of(fid); assert HF.wide_fields(rec) == ["far7", "near7"]
    row = special(fid); path = REL.master(row)[0]; wd = str(tmp_path / "w"); os.makedirs(wd)
    got = HF.painting({"rec": rec, "row": row, "path": path, "cut": 9.0}, wd, 0)
    from PIL import Image
    assert Image.open(got).size == (64, 36) and HF.wide_fields({"lines": []}) == []


def test_a_sheet_not_yet_swept_gives_the_painting_too(night, tmp_path):
    from PIL import Image
    from whatifs import comicfilm as CF, hourfilm as HF, setfilm as SF
    fid = painted_film(tmp_path, 8, store_pic=False); wd = str(tmp_path / "sheet"); os.makedirs(os.path.join(wd, "paint")); Image.new("RGB", (688, 384), (9, 9, 9)).save(os.path.join(wd, "paint", f"{fid}_far8.png"))
    SF._store({"id": fid}, "paint-flow_01", wd, [f"paint/{fid}_far8.png"]); out = str(tmp_path / "w"); os.makedirs(out)
    assert Image.open(HF.painting({"rec": CF.paper_of(fid), "row": special(fid), "path": "none", "cut": 9.0}, out, 0)).size == (688, 384)


# ------------------------------------------------------------------ the sound
def test_the_night_sound_holds_a_blow_down_and_brings_loud_and_quiet_films_to_one_level(tmp_path):
    from whatifs import hourfilm as HF, shortab as AB
    t = np.arange(8 * HF.RATE) / HF.RATE; got = []
    for k, g in enumerate((0.03, 0.6)):
        y = g * np.sin(2 * np.pi * 300 * t); y[3 * HF.RATE:int(3.4 * HF.RATE)] = 0.98 * np.sin(2 * np.pi * 90 * t[:int(0.4 * HF.RATE)]); f = str(tmp_path / f"{k}.wav"); sf.write(f, np.repeat(y[:, None], 2, 1).astype(np.float32), HF.RATE)
        over = lambda: max(w := [m for _s, m in HF.loud_walk(f)]) - float(np.median(w)); top = over(); HF._soft(f); lu = AB.loudness(f)[0]; assert abs(lu - HF.NIGHT_LUFS) < 0.6, lu
        assert sf.info(f).frames == len(t); got.append((top, over()))
    assert got[0][0] > 20 and all(b < 9 for _a, b in got), got      # how far the blow stands over the talking


def test_the_check_refuses_a_film_that_is_louder_than_the_others_and_a_blow():
    from whatifs import hourfilm as HF
    rec = {"kind": "night", "fps": 30, "parts": [["film", 300], ["bridge", 120], ["film", 300]]}; walk = [(k / 10, -18.0) for k in range(1, 241)]
    assert HF.uneven(walk, rec, -18.0) == []
    assert any("film 2" in x for x in HF.uneven([(s, -14.0 if s > 14 else m) for s, m in walk], rec, -16.0))
    assert any("over the whole" in x for x in HF.uneven([(s, -5.0 if s == 5.0 else m) for s, m in walk], rec, -18.0)) and HF.uneven([], rec, -18.0)


# ------------------------------------------------------------------ the words
def test_the_titles_tell_the_truth():
    from whatifs import hourfilm as HF
    assert HF.night_title(2712) == "45 Minutes of What If Stories to Fall Asleep To" and HF.night_title(3599).startswith("59 Minutes") and HF.night_title(4000).startswith("1 Hour of") and HF.night_title(4300).startswith("1 Hour 10 Minutes of")
    assert HF.night_title(2712, ["45 Minutes of What If Stories to Fall Asleep To", "x"]).endswith("Asleep To (Night 2)")      # never two films of one name: a lost upload is looked for by its name
    assert HF.story_title("What If A River Stood Still?") == "What If A River Stood Still? FULL STORY" and HF.story_title("A", 3) == "A FULL STORY (3 Parts)"
    long_ = HF.story_title("What If " + "Rivers " * 20); assert len(long_) <= 100 and long_.endswith("Rivers FULL STORY")
    assert HF.question("What If It Rained Up (Part 2)") == "What If It Rained Up?" and HF.question("What If It Rained Up?") == "What If It Rained Up?" and HF.question("The Last Door") == "The Last Door"


def test_the_covers_are_dark_and_carry_the_true_length(night, tmp_path, monkeypatch):
    from PIL import Image
    from whatifs import hourfilm as HF
    for k in range(5): painted_film(tmp_path, k)
    said = []; real = HF.lettered; monkeypatch.setattr(HF, "lettered", lambda size, words, **k: said.append(words) or real(size, words, **k))
    assert HF.run(NOW)["ok"]; x, = hour_rows(); wd = os.path.join(HF.WORK, x["id"]); assert said.count("1 MINUTE") == 2 and said.count("TO FALL ASLEEP") == 2 and "What If River 1 Stood Still?" in said
    for c in ("cover1.jpg", "cover2.jpg"):
        im = np.asarray(Image.open(os.path.join(wd, c)).convert("RGB"), np.float32); assert im.shape == (720, 1280, 3) and np.median(im) < 60 and im.max() > 200


# ------------------------------------------------------------------ when
def test_before_the_day_in_the_cell_neither_kind_is_made_or_sent(night, tmp_path, setting, monkeypatch):
    from whatifs import comicfilm as CF, hourfilm as HF
    assert core.DEFAULTS["HOUR_NOT_BEFORE"][0] == "2027-02-01"
    for k in range(5): painted_film(tmp_path, k, days=10 - k, goes_on="SCpaint00" if k == 1 else "")
    setting("HOUR_NOT_BEFORE", "2026-12-28"); assert HF.whole_story(NOW) and HF.due(NOW) == "" and not HF.run(NOW)["ok"] and hour_rows() == []
    setting("HOUR_NOT_BEFORE", "soon"); assert HF.due(NOW) == "", "a cell that holds no date shuts"
    setting("HOUR_NOT_BEFORE", "2026-12-26"); assert HF.due(NOW) == "film"
    send = CF.send; monkeypatch.setattr(CF, "send", lambda *a: {"status": "waits"}); assert HF.run(NOW)["ok"]; monkeypatch.setattr(CF, "send", send)
    assert HF.due(NOW) == "send"; setting("HOUR_NOT_BEFORE", "2027-02-01"); assert HF.due(NOW) == "" and not night.up, "a film that is made waits too"
    assert HF.due(dt.datetime(2027, 2, 1, 1, 0, tzinfo=dt.timezone.utc)) == "send"


def test_while_youtube_may_be_reading_the_channel_no_joined_film_is_made_or_sent(night, tmp_path, setting, monkeypatch):
    from whatifs import comicfilm as CF, hourfilm as HF, ypp as YPP
    monkeypatch.setattr(YPP, "in_review", lambda now=None: False)
    for k in range(5): painted_film(tmp_path, k, days=10 - k, goes_on="SCpaint00" if k == 1 else "")
    setting("HOUR_NOT_BEFORE", ""); assert HF.whole_story(NOW) and HF.due(NOW) == "film"
    monkeypatch.setattr(YPP, "in_review", lambda now=None: True); assert HF.due(NOW) == "" and not HF.run(NOW)["ok"] and hour_rows() == []
    monkeypatch.setattr(YPP, "in_review", lambda now=None: False); send = CF.send; monkeypatch.setattr(CF, "send", lambda *a: {"status": "waits"}); assert HF.run(NOW)["ok"]; monkeypatch.setattr(CF, "send", send)
    assert HF.due(NOW) == "send"; monkeypatch.setattr(YPP, "in_review", lambda now=None: True); assert HF.due(NOW) == "" and not night.up, "a film that is made waits too"


def test_the_cells():
    C = core.DEFAULTS; assert (C["HOUR_FILMS"][0], C["HOUR_NIGHT_ON"][0], C["FULL_STORY_ON"][0], C["HOUR_MAX_INR"][0]) == ("5", "TRUE", "TRUE", "90") and all(len(C[k][1]) > 40 for k in ("HOUR_NIGHT_ON", "FULL_STORY_ON", "HOUR_NOT_BEFORE"))


def test_views_decide_where_nobody_s_minutes_are_kept(night, tmp_path):
    from whatifs import hourfilm as HF
    for k in range(5): fid = painted_film(tmp_path, k, watched=0); core.store().update("Specials", "id", fid, {"views_7d": 100 * k})
    assert [r["id"][-1] for r in HF.ready(NOW)] == list("43210")


# ------------------------------------------------------------------ the full story
def test_a_film_that_goes_on_is_joined_with_its_first_part_once(night, tmp_path):
    from whatifs import hourfilm as HF, publicdoor as DOOR
    a = painted_film(tmp_path, 0, days=20, cover=True, gain=0.1); painted_film(tmp_path, 2, days=12); b = painted_film(tmp_path, 1, days=2, goes_on=a, cover=True, gain=0.4)
    assert HF.due(NOW) == "", "the second part is two days old"
    later = NOW + D; assert HF.due(later) == "film"; r = HF.run(later); assert r["ok"], (r, told())
    x, = hour_rows(); rec = rec_of(x); assert rec["kind"] == "story" and rec["films"] == [a, b] and [k for k, _n in rec["parts"]] == ["film", "black", "film"] and rec["fps"] == 60 and not bought(night)
    assert rec["parts"][0][1] == round(ASK_S * 60) and abs(rec["parts"][2][1] - FILM_S * 60) <= 3, "the last part runs to its own end"
    (_ep, title, desc, _sec, _g), = night.up; assert title == "What If River 0 Stood Still FULL STORY" and "joined" in desc.splitlines()[0] and "2 parts" in desc.splitlines()[0]
    assert [c[1] for c in rec["chapters"]] == ["Part 1: River 0", "Bridge 0", "Part 2: River 1", "Bridge 1"] and rec["chapters"][2][0] == round(ASK_S + 0.4, 2)
    from whatifs import joinfilm as JF, shortab as AB
    assert JF.LUFS[0] <= AB.loudness(file_of(x))[0] <= JF.LUFS[1] and DOOR.verdict(x["id"])[0] == "pass", "the sound of a day film"
    from PIL import Image
    im = Image.open(os.path.join(HF.WORK, x["id"], "cover1.jpg")).convert("RGB"); assert im.getpixel((640, 100))[0] > 150 and max(im.getpixel((1200, 700))) < 60
    assert HF.due(later + 5 * D) == "" and HF.whole_story(later + 40 * D) == [], "once a pair"


def test_a_full_story_does_not_count_against_the_night_film(night, tmp_path):
    from whatifs import hourfilm as HF
    a = painted_film(tmp_path, 0, days=20); painted_film(tmp_path, 1, days=6, goes_on=a)
    for k in (2, 3, 4): painted_film(tmp_path, k)
    assert HF.run(NOW)["ok"] and rec_of(hour_rows()[0])["kind"] == "story"
    then = NOW + 4 * D; assert HF.due(then) == "", "a second part is no story of its own: four stand"
    painted_film(tmp_path, 5); assert HF.due(then) == "", "the first part stands on the channel twice already: it is not shown a third time"
    painted_film(tmp_path, 6); assert HF.due(then) == "film" and sorted(r["id"] for r in HF.ready(then)) == [f"SCpaint{k:02d}" for k in (2, 3, 4, 5, 6)]


def test_three_parts_make_one_film_and_a_part_that_is_gone_makes_none(night, tmp_path, monkeypatch, setting):
    from whatifs import fakes as FK, hourfilm as HF
    a = painted_film(tmp_path, 0, days=20); b = painted_film(tmp_path, 1, days=12, goes_on=a); painted_film(tmp_path, 2, days=4, goes_on=b)
    assert [r["id"][-1] for r in HF.whole_story(NOW)] == list("012")
    setting("FULL_STORY_ON", "FALSE"); assert HF.whole_story(NOW) == [] and HF.due(NOW) == ""
    setting("FULL_STORY_ON", "TRUE"); setting("HOUR_ON", "FALSE"); assert HF.due(NOW) == "film", "each kind has its own switch"
    seen = FK.video_states; monkeypatch.setattr(FK, "video_states", lambda v: {**seen(v), "ytp00": {"upload": "processed", "privacy": "private", "blocked": [], "rating": ""}}); assert HF.whole_story(NOW) == []


# ------------------------------------------------------------------ killed, and the money
def test_a_killed_job_begins_again_and_there_is_one_film(night, tmp_path, monkeypatch):
    import shutil
    from whatifs import hourfilm as HF
    for k in range(5): painted_film(tmp_path, k)
    class Dead(BaseException): pass
    real = HF.join
    def dies(*a, **k): raise Dead()
    monkeypatch.setattr(HF, "join", dies)
    with pytest.raises(Dead): HF.run(NOW)
    monkeypatch.setattr(HF, "join", real); shutil.rmtree(HF.WORK, ignore_errors=True)
    assert HF.run(NOW)["ok"] and len(hour_rows()) == 1 and len(night.up) == 1 and told() == []


def test_on_a_private_repository_its_machine_minutes_stand_before_the_money_stop(night, tmp_path, setting):
    from whatifs import hourfilm as HF
    for k in range(5): painted_film(tmp_path, k)
    setting("REPO_VISIBILITY", "private"); setting("HOUR_MAX_INR", "5"); assert HF.draw_inr() > 5
    r = HF.run(NOW); assert not r["ok"] and "money" in r["why"] and hour_rows() == []


# ------------------------------------------------------------------ what learns from long films does not hear of it
def test_no_reader_of_our_long_films_learns_from_a_joined_one(night, tmp_path, monkeypatch):
    from whatifs import lifetime as LIFE, longcold as LC, longlearn as LL, marketeye as ME, yardstick as Y
    from whatifs.org import learning as LRN
    one = painted_film(tmp_path, 0, days=9); core.store().append("Specials", [{"ts": core.iso(NOW - 8 * D), "id": "HRx", "kind": "setfilm", "format": "hour", "title": "45 Minutes of What If Stories to Fall Asleep To", "status": "POSTED", "yt_id": "ythr", "sec": 2700.0, "line_map": "{}"}])
    core.store().append("Lifetime", [{"yt_id": "ythr", "video_key": "HRx", "kind": "long", "published": core.iso(NOW - 8 * D), "marks": json.dumps({"7": [1, 90000]}), "days": "[[0, 90000, 90000, 9000, 0, 0]]", "covered": 8}])
    core.store().append("Analytics", [{"episode_id": f, "yt_id": y, "avg_view_pct": v, "views": 900} for f, y, v in ((one, "ytp00", 0.4), ("HRx", "ythr", 0.9))])
    assert [r["id"] for r, _t in LC._films(NOW)] == [one]
    assert Y._staying(core.store(), "none", NOW) == [one]
    assert ME.own_film()["video_id"] == "ytp00"
    assert LL.hit("HRx", "ythr", 90000, NOW) is None and "HRx" not in [x["id"] for side in LL.ends(NOW)[:2] for x in side]
    asked = []; from whatifs import manage as MG
    monkeypatch.setattr(MG, "_analytics", lambda y, *a, **k: asked.append(y) or None)
    LRN.long_curves(core.store(), NOW); assert "ythr" not in asked
