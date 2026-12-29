"""THE LONG FILM OF A SET (23 Dec 2026): made whole by the story road's own parts and offline stand-ins, over several jobs on empty disks; its money stop, what holds it, and every other long road shut as before. Nothing is paid."""
import copy, datetime as dt, json, os, shutil, subprocess, sys, zipfile
import pytest
from PIL import Image
from whatifs import builds as BLD, cli, core, filmjudge as FJ, freemotion as FM, governor as G, manage as MG, notify as NT, publicdoor as DOOR, publish as PUB, setfilm as SF, setjudge as SJ, setplan as SPL, shorts2 as SH, spinoff as SPO, storypics as PICS, storyrun as STR, storyshort as ST
from tests.test_set_plan import ROOMS, WHO, raw_set
from tests.test_story_run import road

NOW = dt.datetime(2026, 12, 28, 12, tzinfo=dt.timezone.utc)
CLEAN = {"faults": [], "appeal": 7.0, "draw": ""}

def small():
    """The set with a long film of five parts and 54 s: 15 shots, five of them filmed, one played backwards."""
    r = raw_set(parts=5, beats=1); r["film"]["parts"][-1]["beats"][-1]["lines"] = [{"who": "NARRATOR", "tone": "warm", "say": "The lantern was your grandfather."}]; b = [x["beats"][0]["shots"] for x in r["film"]["parts"]]
    for i, shots in enumerate(b):
        for x in shots: x["seconds"] = 3.6
        shots[1].pop("clip", None); shots[0]["clip"] = True
    b[2][1].update(back=True, same=7); b[1][2] = dict(b[1][0], clip=False, start="Mira stares up at a huge station clock", **{"from": "1.2"}); return r

@pytest.fixture
def made(road, monkeypatch, tmp_path, setting):
    """The set is planned, its six Shorts are made and passed, it was let go on, its judge is proven; the voices, the pictures and the clips are the offline stand-ins, and every look finds nothing."""
    for k, v in (("SET_ON", "TRUE"), ("SET_FILM_MIN_S", "20"), ("SET_FILM_MAX_S", "80"), ("PAUSED", "FALSE"), ("SET_GO", "set-lantern"), ("SET_COST_MAX_INR", "3000")): setting(k, v)
    p = SPL.read(small()); p["film"].update(tries=0); SPL.keep(p); monkeypatch.setattr(SPL, "TRY_FILMS", 0); monkeypatch.setattr(ST, "first_list", list)      # past the four tries, and no story of ours waits any more
    monkeypatch.setattr(SF, "WORK", str(tmp_path / "job1")); monkeypatch.setattr(PICS, "look", lambda *a, **k: copy.deepcopy(CLEAN)); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(SJ, "may_start", lambda now=None: (True, "")); told = []; monkeypatch.setattr(NT, "send", lambda k, t, **kw: told.append(t))
    for i, s in enumerate(p["shorts"]):
        sid = f"SH{i}"; ST.keep(dict(s["story"], id=f"x{i}", set=p["id"], set_n=s["n"]), sid); core.store().append("Specials", [{"id": sid, "kind": "short", "status": "POSTED", "made": core.iso(), "sha": "x", "file": f"drive:{sid}.mp4", "yt_id": f"yt{i}"}]); DOOR.record(sid, "pass", {}, "x", "j")
    return told

def _size(path): r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=width,height,nb_read_packets", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(","); return [int(x) for x in r[:3]]


# ------------------------------------------------------------------ made
def test_the_whole_film_offline_from_its_plan_to_its_row(made):
    """The real maker with stand-ins: 1920 x 1080, every shot on its frame, its voice, its shot list for the judge, its words, its thumbnail; no upright picture and no bar in it."""
    assert SF.due(NOW) == "film"; r = SF.run(NOW); assert r["ok"], r; w, h, n = _size(r["path"]); rec = json.loads(r["line_map"]); assert (w, h) == (1920, 1080) and n == round(r["sec"] * 30) and rec["shots"][-1][1] == pytest.approx(r["sec"], abs=0.06)
    assert r["kind"] == "setfilm" and r["status"] == DOOR.NO_VERDICT and r["file"].startswith("drive:") and r["cover"].startswith("drive:") and [c[1] for c in rec["chapters"]] == [f"The {x} listens" for x in ROOMS[:5]] and rec["chapters"][0][0] == 0 and rec["shots"][5][2] == "1.2"
    bad, m = SJ.code_half(r["path"], rec); assert m["bars_s"] == 0 and m["size"] == "1920x1080" and not [b for b in bad if b.startswith(("bars", "size", "shot list", "silent", "chapters", "new:", "length"))], bad
    assert SPL.current() is None and SPL.sets()[0]["over"] == r["id"] and not ST.set_waits("SH0") and DOOR.waiting() == [(r["id"], "setfilm", None)] and "grandfather" in r["script"] and SF.due(NOW) == "plan"
    row = next(x for x in core.store().rows("Specials") if x["id"] == r["id"]); assert row["premise"] == "Who lights the lantern?" and row["checks"] == SJ.not_proven() and "same_people" in row["checks"]      # the question its looks are asked about; what no proof covers stands on the film's own row

def test_it_goes_on_in_the_next_job_on_an_empty_disk_and_pays_nothing_twice(made, monkeypatch, tmp_path):
    """Job 1 has time for its voices and its people alone, job 2 for some pictures, job 3 for the rest: what was made comes back out of his Drive."""
    bought = []; buy = PICS.StandIn._buy; monkeypatch.setattr(PICS.StandIn, "_buy", lambda self, kind, key, *a, **k: bought.append((kind, key)) or buy(self, kind, key, *a, **k)); monkeypatch.setattr(SF, "_batch", lambda: 4); said = []; from whatifs import storyvoice as SV; sp = SV.speak; monkeypatch.setattr(SV, "speak", lambda *a: said.append(1) or sp(*a))
    left = iter([80, 10]); monkeypatch.setattr(SH, "time_left_min", lambda: next(left, 10)); a = SF.run(NOW); assert "the next job goes on" in a["waits"] and {k for k, _ in bought} <= {"pic_google"}; n = len(said); one = list(bought)
    shutil.rmtree(tmp_path / "job1"); left = iter([80, 10]); monkeypatch.setattr(SH, "time_left_min", lambda: next(left, 10)); b = SF.run(NOW); assert b["waits"] and b["id"] == a["id"] and len(said) == n; two = bought[len(one):]; assert len([1 for k, _ in two if k == "pic_google_wide"]) == 4 and not [1 for k, _ in two if k == "pic_google"]
    shutil.rmtree(tmp_path / "job1"); monkeypatch.setattr(SH, "time_left_min", lambda: None); c = SF.run(NOW); assert c["ok"] and c["id"] == a["id"] and len(said) == n; wide = [k for kind, k in bought if kind == "pic_google_wide"]; assert len(wide) == len(set(wide)) == 9 and len([1 for k, _ in bought if k.startswith("clip")]) == 5

def test_the_people_are_those_of_its_shorts(made, monkeypatch, tmp_path):
    """The sheets out of a Short's private archive are used when that Short described them in the same words; nobody is drawn a second time."""
    sheet = tmp_path / "sheet_MIRA.png"; Image.new("RGB", (64, 96), (250, 220, 0)).save(sheet); asked = []; core.store().append("Ladder", [{"id": f"SH{i}", "footage": f"foot{i}"} for i in range(6)])
    monkeypatch.setattr(PICS, "kept", lambda foot, wd: asked.append(foot) or ({"MIRA": str(sheet)}, {"figures": [dict(WHO) if foot == "foot1" else dict(WHO, words="somebody else")]})); p = SPL.current()
    class No(PICS.StandIn):
        def sheets(self, figs): raise AssertionError("drawn again")
    assert SF.people(p, "SF1", str(tmp_path), [No("SF1", str(tmp_path))])["MIRA"] == str(sheet) and asked == ["foot0", "foot1"]


def test_nobody_is_drawn_when_the_month_was_filled_between_two_jobs(made, monkeypatch):
    monkeypatch.setattr(SH, "time_left_min", lambda: 10); assert "the next job goes on" in SF.run(NOW)["waits"]; monkeypatch.setattr(SH, "time_left_min", lambda: None); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (False, "the month is full")); bought = []
    buy = PICS.StandIn._buy; monkeypatch.setattr(PICS.StandIn, "_buy", lambda self, kind, key, *a, **k: bought.append(kind) or buy(self, kind, key, *a, **k)); assert SF.run(NOW + dt.timedelta(hours=3))["waits"] == "money: the month is full" and bought == []

def test_two_moments_out_of_the_shorts_archives_stand_side_by_side(made, monkeypatch, tmp_path):
    """Their upright clips fill the wide frame, half each, no bar at its sides; a moment that cannot be had is drawn wide instead."""
    p = SPL.current(); xs = ST.shots(p["film"]["script"]); own = {"same": 0, "back": False, "clip": False}; xs[7].update(own, **{"from": "1.3", "beside": "2.4"}); xs[10].update(own, **{"from": "1.3", "beside": "3.2"}); SPL.keep({k: v for k, v in p.items() if k != "over"}); lad = []
    for i, hue in ((0, "red"), (1, "lime")):
        st = p["shorts"][i]["story"]; n = sum(len(b["shots"]) for b in st["beats"][:2 if i == 0 else 3]); z = os.path.join(PUB._fake_drive(), f"foot{i}.zip"); clip = tmp_path / f"c{n}.mp4"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={hue}:size=720x1280:rate=24:duration=3", str(clip)], check=True)
        with zipfile.ZipFile(z, "w") as f: f.write(clip, f"c{n}.mp4"); f.writestr("short.json", json.dumps({"script": {"story": st}}))
        lad.append({"id": f"SH{i}", "footage": f"foot{i}.zip"})
    core.store().append("Ladder", lad); bought = []; buy = PICS.StandIn._buy; monkeypatch.setattr(PICS.StandIn, "_buy", lambda self, kind, key, *a, **k: bought.append((kind, key)) or buy(self, kind, key, *a, **k)); r = SF.run(NOW); assert r["ok"], r
    t = json.loads(r["line_map"])["shots"][7]; mid = (t[0] + t[1]) / 2; px = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{mid:.2f}", "-i", r["path"], "-frames:v", "1", "-vf", "scale=16:9", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout; at = lambda x, y: tuple(px[3 * (16 * y + x):3 * (16 * y + x) + 3])
    assert all(at(x, y)[0] > 150 > at(x, y)[1] for x in (0, 5) for y in (0, 8)) and all(at(x, y)[1] > 150 > at(x, y)[0] for x in (10, 15) for y in (0, 8)); drew = {k for kind, k in bought if kind == "pic_google_wide"}; assert len(drew) == 10      # nine of before and shot 11, whose second moment no archive holds
    assert SPL.sets()[0]["over"] == r["id"]


# ------------------------------------------------------------------ the makers are asked for wide pictures, the Shorts' never
def test_a_wide_order_is_wide_and_a_shorts_order_is_what_it_was(monkeypatch, tmp_path):
    st = SPL.read(small())["film"]["script"]; asked = []
    for cls in (SF.Wide, PICS.Machine):
        m = object.__new__(cls); m.FM, m.ep = FM, "E"; m._ask = lambda what, jobs: asked.append((what, sorted({(j["w"], j["h"]) for j in jobs}))) or {}; png = tmp_path / "p.png"; Image.new("RGB", (8, 8)).save(png); m.pictures(st, [(1, "w", 1), (2, "w", 1)], {1: "x"}); m.clips([(1, "w", 3.0)], {1: str(png)})
    assert asked == [("scene", [(2048, 1152)]), ("edit", [(1360, 768)]), ("clip", [(1280, 720)]), ("scene", [(1152, 2048)]), ("edit", [(768, 1360)]), ("clip", [(720, 1280)])]
    assert "wide 16:9" in SF.words(st, 1) and "9:16" not in SF.words(st, 1) and "9:16" not in SF.words(st, 1, True) and "vertical 9:16" in PICS.picture_words(st, 1) and SF.WideStandIn.PICTURE == "pic_google_wide" and PICS.StandIn.PICTURE == "pic_google"

def test_a_bought_wide_order_keeps_its_whole_look():
    """25 Dec 2026: a wide order was cut at 900 letters where a Short's may have 2,400: all 80 orders of the second set lost their last sentences, the look and the light, and each picture would have come in a style of its own."""
    from whatifs import looks as LK, samplekinds as SK
    p = SPL.read(json.load(open(os.path.join(SPL.DOOR, "set-two.json"), encoding="utf-8"))); fs = p["film"]["script"]; kind = SF.WideStandIn.PICTURE
    for k in SPL.drawn(fs): w = LK.plain(SF.words(fs, k, short=True)); assert "wide 16:9" in w and LK._cut(w, SK.text_most(kind)) == w, k
    assert SK.text_most(kind) == SK.text_most("pic_google")

def test_a_wide_picture_too_is_asked_of_the_next_maker_when_its_own_is_gone(monkeypatch, tmp_path):
    from whatifs import sellers as SL, samplekinds as SK
    said = iter([{"state": "failed", "why": "gone (404)", "model": "old"}, {"state": "paid", "data": b"x", "usd": 0.05, "model": SK.KINDS["pic_google_wide"]["model"]}]); monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(SL, "door", lambda k: (True, "")); monkeypatch.setattr(SK, "call", lambda *a, **k: next(said)); monkeypatch.setattr(SL, "_next_picture", lambda gone: "new")
    assert SL.buy("pic_google_wide", "a dog", "E", str(tmp_path / "a.png")) and (tmp_path / "a.png").read_bytes() == b"x"

def test_a_moving_camera_goes_to_its_part_of_the_picture(tmp_path):
    im = Image.new("RGB", (1360, 768), (20, 20, 20)); im.paste((240, 240, 240), (0, 0, 300, 768)); im.save(tmp_path / "a.png"); out = SF.moved(str(tmp_path / "a.png"), str(tmp_path / "a.mp4"), 2.0, ["left", "right"], 1)
    def light(t): return sum(subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", out, "-frames:v", "1", "-vf", "scale=32:18,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout)
    assert _size(out)[:2] == [1920, 1080] and light(0) > 1.5 * light(1.9)


# ------------------------------------------------------------------ the money
def test_the_price_counts_every_picture_and_stops_the_film(made, monkeypatch, setting):
    for k in ("FREE_MOTION_ON", "FREE_MOTION_PROOF"): setting(k, "FALSE")
    a, b = SF.price(60, 22, 510, 180), SF.price(100, 22, 510, 180); assert b["inr"] > a["inr"] + 40 * 1.3 * 5 and a["machine_usd"] == 0 and abs(sum(a["lines"].values()) - a["inr"]) < 1
    setting("FREE_MOTION_ON", "TRUE"); setting("FREE_MOTION_PROOF", "x pass y"); c = SF.price(100, 22, 510, 180); assert c["machine_usd"] == pytest.approx(3.6, abs=0.01) and c["inr"] < b["inr"]; setting("SET_FILM_USD", "9"); assert SF.price(100, 22, 510, 180)["inr"] < c["inr"]
    monkeypatch.setattr(PICS.StandIn, "_buy", lambda *a, **k: pytest.fail("something was bought")); setting("SET_COST_MAX_INR", "50"); r = SF.run(NOW); assert r["waits"].startswith("money: ") and "Rs 50 is the most" in r["waits"] and len(made) == 1 and "waits for money" in made[0] and SPL.current()      # it waits, it is not lost
    setting("SET_COST_MAX_INR", "3000"); core.store().append("Cost_Log", [{"ts": core.iso(), "episode_id": r["id"], "item": "image", "inr": 2990}]); assert SF.due(NOW) == "" and SPL.current()["film"]["jobs"] == 0      # it rests a day, and no job of it is lost
    b = SF.run(NOW + dt.timedelta(hours=25)); assert "Rs 2990 are spent" in b["waits"] and b["id"] == r["id"]      # what was spent on it counts

def test_the_months_own_door_can_say_no(made, monkeypatch):
    asked = []; monkeypatch.setattr(G, "extras_allowed", lambda inr, kind="", **k: asked.append((inr, kind)) or (False, "the month is full")); r = SF.run(NOW); assert r["waits"] == "money: the month is full" and asked[0][1] == "film" and asked[0][0] > 50


# ------------------------------------------------------------------ what holds it
def test_a_picture_that_stays_faulty_is_left_out_but_never_the_first_or_a_filmed_one(made, monkeypatch):
    monkeypatch.setattr(PICS, "look", lambda path, st, k, *a, **kw: dict(CLEAN, faults=[("hand", "three")]) if k == 6 else copy.deepcopy(CLEAN)); r = SF.run(NOW); assert r["ok"] and json.loads(r["line_map"])["shots"][5][3] == json.loads(r["line_map"])["shots"][4][3]

def test_a_fault_in_the_first_picture_ends_the_film_before_the_clips(made, monkeypatch):
    bought = []; buy = PICS.StandIn._buy; monkeypatch.setattr(PICS.StandIn, "_buy", lambda self, kind, *a, **k: bought.append(kind) or buy(self, kind, *a, **k)); monkeypatch.setattr(PICS, "look", lambda path, st, k, *a, **kw: dict(CLEAN, faults=[("hand", "three")]) if k == 1 else copy.deepcopy(CLEAN)); r = SF.run(NOW)
    assert not r["ok"] and "no faultless picture was made for shot 1" in r["why"] and not [k for k in bought if k.startswith("clip")] and SPL.current() is None and SPL.sets()[0]["over"].startswith("none: ") and "gets no long film" in made[0] and not ST.set_waits("SH0")

def test_a_length_its_voices_do_not_keep_is_held_before_any_picture(made, monkeypatch, setting):
    setting("SET_FILM_MIN_S", "70"); monkeypatch.setattr(PICS.StandIn, "_buy", lambda *a, **k: pytest.fail("a picture was bought")); r = SF.run(NOW); assert "it must run 70 to 80: held before any picture" in r["why"]


# ------------------------------------------------------------------ what is due, and the tick
def test_what_a_job_would_do(made, monkeypatch, setting):
    setting("PAUSED", "TRUE"); assert SF.run(NOW)["skipped"] == "nothing is due"; setting("PAUSED", "FALSE")      # a job that was started before he paused does nothing
    assert SF.due(NOW) == "film"; setting("SET_GO", ""); assert SF.due(NOW) == ""; setting("SET_GO", "set-lantern"); monkeypatch.setattr(SJ, "may_start", lambda now=None: (False, "not proven")); assert SF.due(NOW) == ""      # no looks that are proven: no film is started
    core.store().update("Specials", "id", "SH0", {"made": "", "status": "FAILED (x)"}); assert SF.due(NOW) == ""; p = SPL.current(); p["shorts"][0]["tries"] = 4; SPL.keep(p); monkeypatch.setattr(SJ, "may_start", lambda now=None: (True, "")); assert SF.due(NOW) == "film"      # five of six are enough
    core.store().update("Specials", "id", "SH1", {"made": "", "status": "FAILED (x)"}); p["shorts"][1]["tries"] = 4; SPL.keep(p); assert SF.due(NOW) == "end"; r = SF.run(NOW); assert "fewer than 5" in r["why"] and SPL.current() is None and SF.due(NOW) == "plan"
    setting("SET_ON", "FALSE"); assert SF.due(NOW) == "" and SF.run(NOW)["skipped"] == "nothing is due"

def test_the_proof_of_the_looks_runs_before_anything_of_the_film_is_paid(made, monkeypatch, setting):
    """The desk, 23 Dec: nobody has to type the proof. It comes before the script and before the film, also while the second Shorts wait."""
    ran = []; monkeypatch.setattr(SJ, "proof_due", lambda set_id, now=None: not ran); monkeypatch.setattr(SJ, "prove", lambda set_id: ran.append(set_id) or {"status": "void"}); monkeypatch.setattr(SJ, "may_start", lambda now=None: (False, "not proven")); setting("SET_GO", "")
    assert SF.due(NOW) == "prove" and SF.run(NOW) == {"ok": False, "did": "prove", "proof": "void"} and ran == ["set-lantern"]; setting("SET_GO", "set-lantern"); assert SF.due(NOW) == ""
    core.store().d["Stories"] = [r for r in core.store().d["Stories"] if r["kind"] != "setpart"]; assert SPL.current()["film"]["script"] is None and SF.due(NOW) == ""; monkeypatch.setattr(SJ, "may_start", lambda now=None: (True, "")); assert SF.due(NOW) == "write"      # not proven: its script is not bought either

def test_the_tick_starts_one_job_in_its_own_queue(made, monkeypatch, setting):
    """25 Dec 2026: another run of special.yml no longer holds a long film back - the workflow queues these jobs apart."""
    sent, runs = [], []; monkeypatch.setattr(BLD, "dispatch", lambda w, i=None: sent.append((w, i)) or True); monkeypatch.setattr(MG, "_gh", lambda *a, **k: {"workflow_runs": runs})
    setting("PAUSED", "TRUE"); assert SF.start(NOW) is False; setting("PAUSED", "FALSE"); runs.append({"status": "in_progress"}); assert SF.start(NOW) and sent == [("special.yml", {"kind": "set"})] and SF.start(NOW + dt.timedelta(hours=1)) is False and SF.start(NOW + dt.timedelta(hours=3))
    setting("SET_ON", "FALSE"); setting("SET_LAST_DISPATCH", ""); assert SF.start(NOW) is False and len(sent) == 2

def test_the_command_runs_one_job(made, monkeypatch, capsys):
    monkeypatch.setattr(SF, "run", lambda: {"ok": True, "did": "plan", "path": "secret"}); monkeypatch.setattr(sys, "argv", ["whatifs.cli", "special", "--kind", "set"]); cli.main(); assert json.loads(capsys.readouterr().out.strip().splitlines()[-1]) == {"ok": True, "did": "plan"}


# ------------------------------------------------------------------ to the public, by the door
def test_a_passed_film_goes_up_with_its_chapters_and_a_failed_one_stays(made, monkeypatch):
    r = SF.run(NOW); up = []; monkeypatch.setattr(PUB, "yt_captions", lambda v, p: up.append((v, os.path.basename(p)))); monkeypatch.setattr(PUB, "yt_thumbnail", lambda v, p: up.append((v, os.path.basename(p)))); assert SF.unsent() == [] and SF.send(dict(r))["status"] == DOOR.NO_VERDICT      # no verdict, no upload
    DOOR.record(r["id"], "pass", {}, r["sha"], "j"); assert SF.due(NOW) == "send"; got = SF.run(NOW); assert got["sent"] == ["POSTED"] and SF.unsent() == [] and up == [("fake" + r["id"], "thumb_up.jpg"), ("fake" + r["id"], "words.srt")]
    said = SF.describe(SPL.sets()[0], json.loads(r["line_map"])); assert "0:00 The kitchen listens" in said and "https://www.youtube.com/shorts/yt0" in said and said.startswith("Who lights the lantern?")

def _broke(made, monkeypatch):
    from whatifs import drift as DR
    day = NOW + dt.timedelta(days=1)      # an id of its own: release.master keeps the file it fetched
    r = SF.run(day); DOOR.record(r["id"], "pass", {}, r["sha"], "j"); made.clear(); monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: (_ for _ in ()).throw(DR.QuotaHeld("full"))); assert SF.run(day)["sent"] == [DOOR.NO_VERDICT] and SF.due(day) == "send" and made == []
    tried = []; monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: tried.append(1) or (_ for _ in ()).throw(RuntimeError("the line broke"))); assert SF.run(day)["sent"] == [SF.SENDING] and made == []
    for _ in range(2): assert SF.due(day) != "send" and SF.unsent(day) == []; SF.run(day)      # a second and a third run of the same day send nothing
    assert tried == [1]; return r, day + dt.timedelta(days=1.1), tried

def test_an_upload_that_broke_is_never_sent_twice_and_a_full_quota_waits(made, monkeypatch): _broke(made, monkeypatch)

def test_an_upload_that_broke_and_stands_on_our_list_is_taken_as_it_is(made, monkeypatch):
    r, later, tried = _broke(made, monkeypatch)
    from whatifs import publish as PUB
    row = next(x for x in core.store().rows("Specials") if x["id"] == r["id"]); monkeypatch.setattr(PUB, "unheld_all", lambda title, since=None: [("yt-up", later)]); monkeypatch.setattr(PUB, "yt_duration_s", lambda v: float(row["sec"]))
    assert SF.run(later)["sent"] == ["POSTED"] and tried == [1] and made == []
    assert next(x for x in core.store().rows("Specials") if x["id"] == r["id"])["yt_id"] == "yt-up"

def test_an_upload_that_broke_and_is_not_on_our_list_after_its_day_is_held_with_one_card(made, monkeypatch):
    r, later, tried = _broke(made, monkeypatch)
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "unheld_all", lambda title, since=None: [])
    assert SF.run(later)["sent"] == ["HELD (upload unconfirmed)"] and tried == [1] and len(made) == 1 and "Check YouTube Studio" in made[0]
    assert SF.unsent(later + dt.timedelta(days=2)) == [] and tried == [1]

def test_a_film_that_its_judge_refuses_is_said_once_and_owes_nothing(made, monkeypatch):
    r = SF.run(NOW); made.clear(); monkeypatch.setattr(DOOR, "judge_ready", lambda *a: (True, "")); monkeypatch.setattr(FJ, "film_verdict", lambda *a: ("fail", {"why": "bars"})); assert DOOR.sweep(NOW)["judged"] == [r["id"]]
    row = next(x for x in core.store().rows("Specials") if x["id"] == r["id"]); assert row["status"] == "FILE_HELD (film_verdict)" and len(made) == 1 and "stays private" in made[0] and DOOR.waiting() == []


# ------------------------------------------------------------------ R9: off, nothing changes
def test_with_the_cell_off_nothing_of_a_short_is_another(road, monkeypatch, setting):
    """The same Short with a set on its rows and the cell off, and with no set at all: the same story, words for its makers, plan, price and sizes."""
    def short():
        sc = ST.story("SHx"); st = sc["story"]; return json.dumps([sc, [PICS.picture_words(st, k) for k in ST.pictures(st)], [PICS.clip_words(st, k) for k in ST.filmed(st)], STR.lines([]), PICS.Machine.EDIT, PICS.Machine.CLIP, [type(m).__name__ for m in PICS.makers("SHx", ".")]], sort_keys=True, default=str)
    a = short(); core.store().d["Stories"] = []; SPL.keep(SPL.read(small())); assert core.S("SET_ON", bool) is False and short() == a and DOOR.may_start("setfilm")[0] is False and SF.due() == ""
