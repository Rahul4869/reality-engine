"""Long-film outage tests on e466e6b2 (WI_FAKE=1): one red test per real fault across scenarios 1 to 8."""
from __future__ import annotations

import datetime as dt, json, os, shutil, subprocess, sys, types
import numpy as np, pytest, soundfile as sf

from whatifs import (
    comicfilm as CF, comicshots as CS, comicstage as CG, comicwrite as CW,
    core, drift as DR, models as M, notify as NT, publicdoor as DOOR,
    publish as PUB, release as REL, sellers as SL, setfilm as SF,
    shorts2 as SH, spinoff as SPO, storyvoice as SV, voice as V,
)

NOW = dt.datetime(2026, 12, 26, 9, 0, tzinfo=dt.timezone.utc)
PLACES = ["kitchen"] * 5 + ["garden"] * 3 + ["roof"] * 2
LINE_S, RATE = 3.0, 8000


def _script():
    lines = [{"say": f"the man puts the kettle down number {i}", "who": "" if i % 2 else "TOM", "place": PLACES[i]} for i in range(10)]
    rows = [{"line": i, "word": 0, "kind": "picture" if i == 3 else "pair", "place": PLACES[i], "crop": "whole", "light": "day",
             "who": [{"person": "TOM", "pose": "stand", "face": "calm", "at": [0.4, 0.9], "scale": 1.0}],
             "move": "none", "camera": "still", "thing": None, "words": "", "sound": "", "wants": "the man wants his tea now",
             "draw": "a kettle that floats over the garden" if i == 3 else ""} for i in range(10)]
    return {"paper": {"want": "tea"}, "lines": lines, "chapters": [{"name": f"part {k}", "line": k} for k in range(8)],
            "rows": rows, "rupees": {"usual": 1.0, "most": 2.0}, "left": []}


class Road:
    def __init__(self):
        self.calls, self.bought, self.drawn, self.verdicts, self.up, self.door, self.sent = [], [], [], [], [], [], []


@pytest.fixture
def road(monkeypatch, setting, tmp_path):
    R = Road()
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "work"))
    setting("COMIC_ON", "TRUE")
    setting("COMIC_FILM_MAX_INR", "500")      # new form (28 Dec): both plots are asked where their minimums fit, so the plan with plots passes the script gate on every resume; these tests are about outages, not the stop
    setting("COMIC_DRAWER", "cutout")
    monkeypatch.setattr(CF, "SECONDS", (20.0, 60.0))
    monkeypatch.setattr(CF, "VOICE_S", 10.0)
    monkeypatch.setattr(SH, "time_left_min", lambda: None)
    core.store().append("Stories", [
        {"ts": core.iso(NOW - dt.timedelta(days=2)), "kind": "comicidea", "id": "idea-kettle",
         "json": json.dumps({"title": "The Kettle That Flew", "wish": "a kettle that flies", "engine": "grows",
                             "palette": "warm", "opening": "thing", "ending": "return", "state": "waiting"})},
        {"ts": core.iso(NOW - dt.timedelta(days=1)), "kind": "comicidea", "id": "idea-spoon",
         "json": json.dumps({"title": "The Spoon", "wish": "a spoon that sings", "engine": "rule",
                             "palette": "sea", "opening": "sound", "ending": "gift", "state": "waiting"})},
    ])

    def write(idea, ep, ask=None, spent=None, keep=0, stop=0, work=None, next_title="", tries=(1, 1), points=()):
        R.calls.append(("script", idea["title"]))
        p = os.path.join(work, "spine.json")
        if not os.path.exists(p):
            core.cost("comic writing", "anthropic", 1, 0.2, ep)
            with open(p, "w") as f: json.dump({"result": 1, "usual": 1, "most": 1}, f)
        return _script()
    monkeypatch.setattr(CW, "run", write)

    def speak(st, ep, wd):
        R.calls.append(("voice", len(st["beats"])))
        os.makedirs(wd, exist_ok=True)
        n = len(st["beats"]); t = np.arange(int(n * LINE_S * RATE)) / RATE
        core.cost("voice", "eleven", 1, 0.1, f"{ep}|short")
        sf.write(os.path.join(wd, "voice.wav"), (0.3 * np.sin(2 * np.pi * 300 * t)).astype(np.float32), RATE)
        units = [{"text": b["lines"][0]["say"], "start": k * LINE_S, "end": k * LINE_S + 2.5,
                  "words": [{"w": w, "s": k * LINE_S + j * 0.4, "e": k * LINE_S + j * 0.4 + 0.35}
                            for j, w in enumerate(b["lines"][0]["say"].split())]}
                 for k, b in enumerate(st["beats"])]
        return {"wav": os.path.join(wd, "voice.wav"), "seconds": n * LINE_S, "timeline": {"units": units}, "clock": []}
    monkeypatch.setattr(SV, "speak", speak)

    def film(rows, places, clock, out, lib, fps=30, procs=None, notes=None):
        d = out + ".scenes"; os.makedirs(d, exist_ok=True); R.calls.append(("scenes", sorted(places)))
        for k, _g in enumerate(CS.scenes(rows)):
            f = os.path.join(d, f"scene{k:03d}_{len(places)}.mp4")
            if not os.path.exists(f): open(f, "wb").write(b"scene"); R.drawn.append(k)
        end = CS.end(clock)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=64x36:r=30",
                        "-t", f"{end:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", out], check=True)
        return out
    monkeypatch.setattr(CS, "film", film)

    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None):
        R.bought.append(os.path.basename(path)); core.cost("picture", "google", 1, 0.05, ep)
        from PIL import Image
        Image.new("RGB", (64, 36), (90, 140, 200)).save(path); return path
    monkeypatch.setattr(SL, "buy", buy)
    monkeypatch.setattr(CF, "music", lambda mood, n, name: np.zeros(n))

    cc = types.ModuleType("whatifs.comiccheck")
    import importlib
    real = importlib.import_module("whatifs.comiccheck"); cc.stills_inr, cc.watch_inr = real.stills_inr, real.watch_inr      # the real prices: the stand-in judges, it does not price
    cc.look_room, cc._watch_room_cost = real.look_room, real._watch_room_cost      # the real look-room rule
    cc.WHOLE_ROOM_TOK, cc.ROOM_MIN_TOK = real.WHOLE_ROOM_TOK, real.ROOM_MIN_TOK
    def verdict(rec, path=None):
        R.calls.append(("check", rec["id"])); core.cost("look", "google", 1, 0.02, rec["id"])
        return R.verdicts.pop(0) if R.verdicts else ("pass", {"why": "", "faults": [], "mend": [], "not_checked": []})
    cc.verdict, cc.alike = verdict, (lambda row, last: [])
    monkeypatch.setitem(sys.modules, "whatifs.comiccheck", cc)
    import whatifs; monkeypatch.setattr(whatifs, "comiccheck", cc, raising=False)

    monkeypatch.setattr(SPO, "_publish_long", lambda path, title, desc, ep, kind="", tags=(), publish_at=None: R.up.append(("public", title, desc)) or {"yt_id": "vidPUB", "status": "POSTED"})
    monkeypatch.setattr(PUB, "yt_upload", lambda path, title, desc, tags, **k: R.up.append((k.get("privacy"), title, desc)) or "vidPRIV")
    monkeypatch.setattr(PUB, "yt_thumbnail", lambda *a, **k: True)

    def door(fid, kind, path):
        R.calls.append(("door", fid)); core.cost("look", "google", 1, 0.02, fid)
        st, ev = R.door.pop(0) if R.door else ("pass", {})
        return st, dict(ev, digest=REL.sha(os.path.join(CF.WORK, fid, "film.mp4")))
    monkeypatch.setattr(DOOR, "judge_ready", lambda form=None: (True, ""))
    monkeypatch.setattr(DOOR, "_judge", lambda: door)

    orig_send = NT.send
    def spy_send(kind, msg, *a, **k):
        R.sent.append((kind, msg, k.get("dedupe_key")))
        return orig_send(kind, msg, *a, **k)
    monkeypatch.setattr(NT, "send", spy_send)
    return R


def _mid_script_fail(monkeypatch, err_fn):
    """Run real CW.Book + CW.ask_read: step 1 (spine) succeeds and is kept; step 2 raises via err_fn."""
    spine_calls = [0]
    def run_write(idea, ep, ask=None, spent=None, keep=0, stop=0, work=None, next_title="", tries=(1, 1), points=()):
        purse = CW.Purse(ep, spent, keep, stop)
        book = CW.Book(ep, work)
        def ask_stub(role, prompt, **kw):
            if kw.get("step") == "spine":
                spine_calls[0] += 1; return {"ok": True}
            raise err_fn()
        book.get("spine", purse, lambda: CW.ask_read(purse, ask_stub, "spine", "sys", "p", lambda d: d))
        book.get("words", purse, lambda: CW.ask_read(purse, ask_stub, "words", "sys", "p", lambda d: d))
        return _script()
    monkeypatch.setattr(CW, "run", run_write)
    return spine_calls


# ------------------------------------------------------------------ (1) Claude: 529, 401, 404, Truncated
def test_1a_claude_529_waits_keeps_paid_steps_tells_once_after_day_and_resumes(road, monkeypatch):
    down = [True]
    spine_calls = _mid_script_fail(monkeypatch, lambda: RuntimeError("all models failed for story_writer: Claude 529: overloaded") if down[0] else StopIteration())
    # When down[0] is False, let words succeed
    orig_run = CW.run
    def run2(*a, **k):
        if not down[0]:
            book = CW.Book(a[1], k["work"])
            assert book.has("spine")
            return _script()
        return orig_run(*a, **k)
    monkeypatch.setattr(CW, "run", run2)

    r1 = CF.run(NOW)
    assert not r1["ok"] and "waits" in r1 and CF.current() is not None
    assert len(road.sent) == 0  # silent on brief 529

    r2 = CF.run(NOW + dt.timedelta(hours=21))
    assert not r2["ok"] and "waits" in r2 and CF.current() is not None
    assert len(road.sent) == 1 and "Claude" in road.sent[0][1]

    # Second tick past 21h does not spam
    CF.run(NOW + dt.timedelta(hours=22))
    assert len(road.sent) == 1

    down[0] = False
    r3 = CF.run(NOW + dt.timedelta(hours=23))
    assert r3["ok"] and spine_calls[0] == 1  # spine never paid twice


def test_1b_claude_401_waits_tells_owner_once_about_key_and_resumes(road, monkeypatch):
    down = [True]
    spine_calls = _mid_script_fail(monkeypatch, lambda: RuntimeError("all models failed for story_writer: Claude 401: invalid x-api-key"))
    orig_run = CW.run
    monkeypatch.setattr(CW, "run", lambda *a, **k: _script() if not down[0] else orig_run(*a, **k))

    r1 = CF.run(NOW)
    assert not r1["ok"] and "waits" in r1 and CF.current() is not None
    assert len(road.sent) == 1 and "key" in road.sent[0][1].lower()
    CF.run(NOW + dt.timedelta(hours=2))
    assert len(road.sent) == 1  # deduplicated

    down[0] = False
    r2 = CF.run(NOW + dt.timedelta(hours=3))
    assert r2["ok"] and spine_calls[0] == 1


def test_1c_claude_404_waits_tells_owner_once_about_missing_model_and_resumes(road, monkeypatch):
    down = [True]
    spine_calls = _mid_script_fail(monkeypatch, lambda: RuntimeError("all models failed for story_writer: Claude 404: model not found"))
    orig_run = CW.run
    monkeypatch.setattr(CW, "run", lambda *a, **k: _script() if not down[0] else orig_run(*a, **k))

    r1 = CF.run(NOW)
    assert not r1["ok"] and "waits" in r1 and CF.current() is not None
    assert len(road.sent) == 1 and "model" in road.sent[0][1].lower()
    assert "could not be read" not in road.sent[0][1].lower()

    down[0] = False
    r2 = CF.run(NOW + dt.timedelta(hours=3))
    assert r2["ok"] and spine_calls[0] == 1


def test_1d_claude_truncated_does_not_pay_twice_and_tells_owner_once(road, monkeypatch):
    asks = [0]
    def run_trunc(idea, ep, ask=None, spent=None, keep=0, stop=0, work=None, next_title="", tries=(1, 1), points=()):
        purse = CW.Purse(ep, spent, keep, stop)
        def ask_stub(role, prompt, **kw):
            asks[0] += 1
            raise RuntimeError("all models failed for story_writer: Claude opus reply was cut at 6000 tokens")
        CW.ask_read(purse, ask_stub, "words", "sys", "p", lambda d: d)
    monkeypatch.setattr(CW, "run", run_trunc)

    r1 = CF.run(NOW)
    assert not r1["ok"] and asks[0] == 1  # ask_read must not pay for a second round after models.ask already retried
    assert len(road.sent) == 1 and "cut" in road.sent[0][1].lower()


def test_1e_write_ahead_claude_outage_does_not_refuse_paper_or_burn_pickups(road, monkeypatch, setting):
    setting("COMIC_PAPERS_ON", "TRUE")
    down = [True]
    spine_calls = _mid_script_fail(monkeypatch, lambda: RuntimeError("all models failed for story_writer: Claude 529: overloaded"))
    orig_run = CW.run
    monkeypatch.setattr(CW, "run", lambda *a, **k: _script() if not down[0] else orig_run(*a, **k))

    for h in range(4):
        res = CF.write_ahead(NOW + dt.timedelta(hours=h))
        assert res["written"] == 0
    # Paper must still be in writing (not refused or broken)
    alive = [d for r, d in CF.papers() if not str(r.get("short_id") or "").strip() and d.get("step") == "writing"]
    assert len(alive) == 1

    down[0] = False
    res = CF.write_ahead(NOW + dt.timedelta(hours=5))
    assert res["written"] == 1 and spine_calls[0] == 1


# ------------------------------------------------------------------ (2) Gemini gone
def test_2a_gemini_gone_in_writing_waits_keeps_paid_steps_and_resumes(road, monkeypatch):
    down = [True]
    spine_calls = _mid_script_fail(monkeypatch, lambda: RuntimeError("all models failed for board_gemini: Gemini 503: unavailable"))
    orig_run = CW.run
    monkeypatch.setattr(CW, "run", lambda *a, **k: _script() if not down[0] else orig_run(*a, **k))

    r1 = CF.run(NOW)
    assert not r1["ok"] and "waits" in r1 and CF.current() is not None
    r2 = CF.run(NOW + dt.timedelta(hours=21))
    assert len(road.sent) == 1 and "Google" in road.sent[0][1]

    down[0] = False
    r3 = CF.run(NOW + dt.timedelta(hours=22))
    assert r3["ok"] and spine_calls[0] == 1


def test_2b_gemini_gone_in_check_tells_owner_once_after_day_and_resumes(road, setting):
    setting("COMIC_OPEN_MOST", "1")      # one film alone: the three answers are its own
    road.verdicts = [
        ("void", {"why": "the looks could not be made: Gemini 503"}),
        ("void", {"why": "the looks could not be made: Gemini 503"}),
        ("pass", {"why": "", "faults": [], "mend": [], "not_checked": []}),
    ]
    r1 = CF.run(NOW)
    assert not r1["ok"] and "waits" in r1 and len(road.sent) == 0
    r2 = CF.run(NOW + dt.timedelta(hours=25))      # K53: a judge without an answer is asked again after a day
    assert not r2["ok"] and "waits" in r2 and len(road.sent) == 1
    r3 = CF.run(NOW + dt.timedelta(hours=50))
    assert r3["ok"]
    assert sum(1 for c in road.calls if c[0] == "scenes") == 1  # film restored from Drive, not redrawn


# ------------------------------------------------------------------ (3) Voice seller gone / balance 0 after half paid
def test_3a_voice_seller_gone_after_half_voices_paid_waits_tells_once_and_resumes(road, monkeypatch):
    orig_speak = SV.speak
    down = [True]; calls = [0]
    def flaky_speak(st, ep, wd):
        calls[0] += 1
        if down[0] and calls[0] >= 3:
            raise V.NewVoiceOnce("the Shorts' voice could not speak: fal 503 service unavailable")
        return orig_speak(st, ep, wd)
    monkeypatch.setattr(SV, "speak", flaky_speak)

    r1 = CF.run(NOW)
    assert not r1["ok"] and "waits" in r1 and CF.current() is not None
    assert not CF.current().get("out")
    assert len(road.sent) == 0

    r2 = CF.run(NOW + dt.timedelta(hours=21))
    assert not r2["ok"] and "waits" in r2 and CF.current() is not None
    assert len(road.sent) == 1

    down[0] = False
    r3 = CF.run(NOW + dt.timedelta(hours=22))
    assert r3["ok"]
    # 4 total pieces: pieces 0 & 1 paid once on r1, pieces 2 & 3 paid on r3 -> 4 successful speak calls (plus 2 failed attempts)
    assert sum(1 for c in road.calls if c[0] == "voice") == 4


def test_3b_voice_balance_zero_402_after_half_voices_paid_waits_without_extra_line_and_resumes(road, monkeypatch):
    orig_speak = SV.speak
    down = [True]; calls = [0]
    def broke_speak(st, ep, wd):
        calls[0] += 1
        if down[0] and calls[0] >= 3:
            raise V.NewVoiceOnce("the Shorts' voice could not speak: fal 402 payment required")
        return orig_speak(st, ep, wd)
    monkeypatch.setattr(SV, "speak", broke_speak)

    r1 = CF.run(NOW)
    assert not r1["ok"] and "waits" in r1 and CF.current() is not None
    r2 = CF.run(NOW + dt.timedelta(hours=21))
    assert not r2["ok"] and "waits" in r2 and CF.current() is not None
    assert len(road.sent) == 0  # 402 is already told by steward.tell_account("fal", ...)

    down[0] = False
    r3 = CF.run(NOW + dt.timedelta(hours=22))
    assert r3["ok"] and sum(1 for c in road.calls if c[0] == "voice") == 4


# ------------------------------------------------------------------ (5) Drive cannot be written / cannot be read
def test_5a_drive_write_fails_at_keep_master_waits_instead_of_losing_finished_film(road, monkeypatch):
    orig_km = SH._keep_master
    fail = [True]
    def flaky_km(ep, out, cov, now):
        if fail[0]: return {"made": core.iso(now), "sha": REL.sha(out)}  # simulates drive_upload failure inside _keep_master
        return orig_km(ep, out, cov, now)
    monkeypatch.setattr(SH, "_keep_master", flaky_km)

    r1 = CF.run(NOW)
    assert not r1["ok"] and "waits" in r1 and CF.current() is not None
    assert not [r for r in core.store().rows("Specials") if r.get("format") == "comic"]

    fail[0] = False
    r2 = CF.run(NOW + dt.timedelta(hours=2))
    assert r2["ok"]


def test_5b_drive_unreadable_for_a_day_does_not_burn_jobs_tells_once_and_resumes(road, monkeypatch):
    # First run stores script, then pauses on time_left_min so script is in Drive
    left = iter([90, 5])
    monkeypatch.setattr(SH, "time_left_min", lambda: next(left, 90))
    r0 = CF.run(NOW)
    assert not r0["ok"] and "waits" in r0

    orig_dl = PUB.drive_download
    monkeypatch.setattr(PUB, "drive_download", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Google Drive 503: unavailable")))
    for i in range(14):
        r = CF.run(NOW + dt.timedelta(hours=i * 2))
        assert not r["ok"] and CF.current() is not None
    assert len(road.sent) == 1 and "Drive" in road.sent[0][1]

    monkeypatch.setattr(PUB, "drive_download", orig_dl)
    r_ok = CF.run(NOW + dt.timedelta(hours=30))
    assert r_ok["ok"]


# ------------------------------------------------------------------ (6) Machine killed right after a paid write step
def test_6_machine_killed_right_after_paid_write_step_keeps_step_and_resumes(road, monkeypatch):
    spine_calls = [0]; kill = [True]
    def run_kill(idea, ep, ask=None, spent=None, keep=0, stop=0, work=None, next_title="", tries=(1, 1), points=()):
        purse = CW.Purse(ep, spent, keep, stop)
        book = CW.Book(ep, work)
        def ask_spine(role, prompt, **kw):
            spine_calls[0] += 1; return {"want": "tea"}
        book.get("spine", purse, lambda: CW.ask_read(purse, ask_spine, "spine", "sys", "p", lambda d: d))
        if kill[0]:
            kill[0] = False
            raise RuntimeError("SIGKILL simulated right after spine.json written")
        return _script()
    monkeypatch.setattr(CW, "run", run_kill)

    CF.run(NOW)
    p = CF.current()
    assert p is not None
    # Simulate fresh runner (empty local disk)
    shutil.rmtree(os.path.join(CF.WORK, p["id"]), ignore_errors=True)

    r2 = CF.run(NOW + dt.timedelta(hours=1))
    assert r2["ok"] and spine_calls[0] == 1  # spine was kept in Drive immediately and not paid twice


# ------------------------------------------------------------------ (7) Disk full during assembly
def test_7_disk_full_during_assembly_waits_tells_owner_once_and_resumes(road, monkeypatch):
    e1 = subprocess.CalledProcessError(1, ["ffmpeg"], stderr="av_interleaved_write_frame(): No space left on device")
    e2 = CG.NotDrawn("its file could not be written: No space left on device")
    assert core.disk_full(e1) and core.disk_full(e2)

    orig_sound = CF.sound
    full = [True]
    def bad_sound(*a, **k):
        if full[0]: raise e1
        return orig_sound(*a, **k)
    monkeypatch.setattr(CF, "sound", bad_sound)

    r1 = CF.run(NOW)
    assert not r1["ok"] and "waits" in r1 and CF.current() is not None
    assert CF.current()["jobs"] == 0
    assert len(road.sent) == 1 and "disk" in road.sent[0][1].lower()

    CF.run(NOW + dt.timedelta(hours=1))
    assert len(road.sent) == 1  # deduplicated

    full[0] = False
    r2 = CF.run(NOW + dt.timedelta(hours=2))
    assert r2["ok"]


# ------------------------------------------------------------------ (8) YouTube upload refused
def test_8a_youtube_upload_limit_exceeded_marks_quota_and_waits(road, setting):
    setting("YT_QUOTA_ON", "TRUE")
    reply = types.SimpleNamespace(status_code=400, text='{"error":{"code":400,"errors":[{"reason":"uploadLimitExceeded"}]}}')
    assert DR.yt_seen(reply, "upload", NOW, "SC1") is True
    assert DR.yt_exceeded("upload", NOW) is True
    assert any(k == "yt_quota" for k, _m, _d in road.sent)


def test_8b_youtube_key_revoked_in_send_propagates_signin_dead_and_does_not_stick_sending(road, monkeypatch):
    monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: (_ for _ in ()).throw(core.GoogleSignInDead("YouTube answers 401")))
    with pytest.raises(core.GoogleSignInDead):
        CF.run(NOW)
    r = next(x for x in core.store().rows("Specials") if x.get("format") == "comic")
    assert r["status"] != CF.SENDING


def test_mend_of_a_waiting_paper_is_tried_again_when_the_writer_was_away(road, monkeypatch):
    p = {"id": "comic-1", "title": "T", "law": {"old": 1}, "own_mend": True}
    monkeypatch.setattr(CW, "new_points", lambda law: ["a new point"]); monkeypatch.setattr(CW, "law_marks", lambda: {"new": 2})
    monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    def away(*a, **k): raise CF.Waits("writing waits: 529")
    monkeypatch.setattr(CF, "_write", away)
    with pytest.raises(CF.Waits): CF._relaw(p, "", {}, NOW)
    assert p["law"] == {"old": 1} and "own_mend" not in p and "mends" not in p
