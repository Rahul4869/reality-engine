"""K64: the own Short (whatifs/ownshort.py), a painted upright Short that is a story of its own: rehearsed whole offline, its money, its calendar, and FALSE changes nothing."""
import datetime as dt, hashlib, json, os, re, subprocess
import numpy as np, pytest
from whatifs import comicfilm as CF, comicwrite as CW, core, fakes as FK, flowplan as FP, ownshort as OWN, paintalive as PA, paintplan as PP, setplan as SPL

NOW = dt.datetime(2026, 12, 31, 9, tzinfo=dt.timezone.utc)
PEOPLE = [{"name": "Lead", "called": "the tall one in the red coat", "look": "about thirty, tall, short black hair", "clothes": "a long closed red coat, grey trousers, black boots", "child": False}]
LIVE = {"PAINT_SHEET_KIND": "pic_gpt_wide", "USD_INR": "118.9", "OWN_SHORTS_MOVER": "machine", "OWN_SHORTS_INR_MONTH": "100000"}      # job 92: these tests keep the patch's machine road and a money line that holds one


def director(prompt):
    """A director who answers every scene he is asked (as tests/test_flowplan_30dec.answer)."""
    rows = [json.loads(x) for x in prompt[prompt.rindex("\nSCENES\n") + 8:].splitlines() if x.startswith("{")]
    return {"people": PEOPLE, "scenes": [{"n": r["n"], "place": "a great stone hall at night, torches near, a high window far", "who": ["Lead"], "view": "whole bodies, from the left side",
            "first": f"The tall one in the red coat stands wide with one arm thrown up, scene {r['n']}.",
            "goes": [{"on": "", "does": f"The tall one in the red coat swings the whole body round, scene {r['n']}."}, {"on": r["words"].split()[-2], "does": "The floor jumps under the boots."}],
            "hits": [{"on": r["words"].split()[-1], "what": PP.hit_names()[0]}], **({"power": "great"} if r["n"] == 3 else {})} for r in rows], "power_look": {"what": "a red glow runs along the arm", "colour": "red"}}


def ask(role, prompt, system="", step="", **k):
    if step in (OWN.WRITE_STEP, OWN.PICK_STEP): return json.loads(FK.fake_reply("comic_" + step, prompt))
    return director(prompt)


def take_of(booked, refuse_first=False, rate=24):
    """The machine: a clip that moves from its first picture, booked as paid machine on the Short's own id."""
    import cv2
    seen = set()
    def take(what, jobs, ep, film=None):
        out = {}
        for j in jobs:
            if refuse_first and j["key"] not in seen: seen.add(j["key"]); out[j["key"]] = [_still(j)]; booked.append(j["key"]); core.cost("rented_machine", "modal", 1, PA.SHORT_USD / 8, episode=ep); continue
            path = os.path.join(os.path.dirname(j["first"]), f"{j['key']}_{len(booked)}.mp4"); w, h = j["w"], j["h"]
            wr = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), rate, (w, h)); im = cv2.resize(cv2.imread(j["first"]), (w, h))
            for f in range(int(j["secs"] * rate)): wr.write(np.roll(im, 4 * f, axis=1))
            wr.release(); out[j["key"]] = [path]; booked.append(j["key"]); core.cost("rented_machine", "modal", 1, PA.SHORT_USD / 8, episode=ep)
        return out
    return take


def _still(j):
    import cv2
    path = os.path.join(os.path.dirname(j["first"]), f"{j['key']}_still.mp4"); wr = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 24, (j["w"], j["h"])); im = cv2.resize(cv2.imread(j["first"]), (j["w"], j["h"]))
    for _f in range(int(j["secs"] * 24)): wr.write(im)
    wr.release(); return path


def setup(tmp_path, monkeypatch, setting, twice=False):
    from PIL import Image
    from whatifs import models as M, publish as PUB, sellers as SL
    for n in os.listdir(PUB._fake_drive()):
        if n.startswith("paint"): os.remove(os.path.join(PUB._fake_drive(), n))
    for k, x in {"OWN_SHORTS_ON": "TRUE", "PAINTED_ON": "TRUE", "PAINT_FLOW_ON": "TRUE", "PAINT_ALIVE_ON": "TRUE", "STAGE_OUT_FPS": "30", "PICTURE_HALF_PRICE_ON": "FALSE", "MASTERS_ON": "FALSE",
                 "LEARNING_ON": "FALSE", "PAUSED": "FALSE", **LIVE}.items(): setting(k, x)
    monkeypatch.setattr(OWN, "WORK", str(tmp_path / "work")); monkeypatch.setattr(core, "now_utc", lambda: NOW)
    monkeypatch.setattr(OWN, "shelf_next", lambda now=None: "")      # job 92: the shelf's stories come first; these tests keep the patch's road from a waiting idea (tests/test_job92_own.py has the shelf)
    SPL._row(CF.IDEA, "IDEA1", NOW, json=SPL._js({"state": "waiting", "title": "What if your shadow could fight for you", "tell_kind": ""}))
    bought, sheets = [], {}
    def buy(kind, text, ep, path, refs=(), **k):
        key = hashlib.md5(text.encode()).hexdigest(); sheets[key] = sheets.get(key, 0) + 1
        bought.append({"file": os.path.basename(path), "kind": kind, "ep": ep}); core.cost("pic_gpt_wide", "openai", 1, float(SL.usd(kind)), episode=ep)
        a = np.random.default_rng(len(bought)).integers(40, 215, (27, 48, 3), np.uint8); Image.fromarray(a).resize((1376, 768), Image.BICUBIC).save(path); return path
    looked = {}
    def see(system, prompt, images, **k):
        if "clip" in system or '"rows"' in prompt: return {"rows": [{"row": n, "ok": True, "good": 8, "why": ""} for n in range(1, 49)]}
        n = looked[prompt] = looked.get(prompt, 0) + 1
        if twice and n == 1: return {"ok": False, "fault": "a face is wrong", "faces": [[[.5, .4]]] * 4, "wrong": [True] * 4}      # each painting is refused once: made twice
        return {"ok": True, "fault": "", "faces": [[[.5, .4]]] * 4, "wrong": [False] * 4}
    monkeypatch.setattr(CW, "_door", ask); monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(M, "ask_vision", see)
    from whatifs import shorts2 as SH, storyvoice as SV
    import soundfile as sf
    def speak(st, ep, wd, rate=48000):      # the voice seller offline: one take a piece, each word a third of a second, booked on its own id
        os.makedirs(wd, exist_ok=True); units, at = [], 0.0
        for b in st["beats"]:
            ws = b["lines"][0]["say"].split(); units.append({"text": b["lines"][0]["say"], "start": at, "end": at + .33 * len(ws), "words": [{"w": w, "s": round(at + j * .33, 3), "e": round(at + j * .33 + .3, 3)} for j, w in enumerate(ws)]}); at += .33 * len(ws) + .25
        t = np.arange(int(at * rate)) / rate; sf.write(os.path.join(wd, "voice.wav"), (0.3 * np.sin(2 * np.pi * 220 * t) * (np.sin(2 * np.pi * 3 * t) > -.3)).astype(np.float32), rate)
        core.cost("voice", "eleven", 1, CF.voice_inr(at) / core.S("USD_INR", float), f"{ep}|own")
        return {"wav": os.path.join(wd, "voice.wav"), "seconds": round(at, 3), "timeline": {"units": units}}
    monkeypatch.setattr(SV, "speak", speak); monkeypatch.setattr(SH, "time_left_min", lambda: None)
    return bought


def probe(path, what):
    return subprocess.run(["ffprobe", "-v", "error", "-show_entries", what, "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()


# ------------------------------------------------------------------ the whole road, offline
def test_a_whole_rehearsal_makes_an_upright_story_of_its_own_with_voice_music_and_captions(tmp_path, monkeypatch, setting):
    bought = setup(tmp_path, monkeypatch, setting); booked = []
    out = OWN.run(NOW, rehearse=True, take=take_of(booked), vision=lambda *a, **k: {"weak": [], "broken": False, "dangerous": False})
    assert out.get("path") and os.path.isfile(out["path"]), out
    path = out["path"]; secs = float(probe(path, "format=duration"))
    assert probe(path, "stream=width,height").splitlines()[0] == "1080,1920" and OWN.SECONDS[0] - 2 <= secs <= OWN.SECONDS[1] + 2.5
    assert "audio" in probe(path, "stream=codec_type") and os.path.isfile(os.path.join(os.path.dirname(path), "captions.ass")) and "Dialogue: 1," in open(os.path.join(os.path.dirname(path), "captions.ass")).read()
    st = OWN.state(); rec = st["made"][-1]; assert not rec.get("failed") and rec["about"]["mark"] == OWN.MARK and OWN.SCENES[0] <= rec["about"]["scenes"] <= OWN.SCENES[1]
    row = next(r for r in core.store().rows("Specials") if r["id"] == out["id"]); assert OWN.own_of(row) == out["id"] and row["kind"] == "short"
    assert all(b["ep"] == out["id"] for b in bought) and len(booked) == rec["about"]["scenes"]      # every scene moved by the machine, every painting booked on its own id
    import shutil; shutil.copyfile(path, str(tmp_path.parent / "k64_rehearsal.mp4")) if os.environ.get("K64_KEEP") else None
    if os.environ.get("K64_KEEP"): shutil.copyfile(path, os.environ["K64_KEEP"])


def test_every_scene_moves_and_the_first_picture_is_in_frame_one(tmp_path, monkeypatch, setting):
    setup(tmp_path, monkeypatch, setting); booked = []
    out = OWN.run(NOW, rehearse=True, take=take_of(booked), vision=lambda *a, **k: {})
    silent = os.path.join(os.path.dirname(out["path"]), "silent.mp4")
    first, later = OWN.detail(silent, 0.0), OWN.detail(silent, 1.0)
    assert first > 1.0 and first >= OWN.FIRST_LEAST * later      # the first painting stands in frame 1, no fade in
    rows = [r for r in core.store().rows("Feature_Ledger") if r.get("episode_id") == out["id"] and r.get("feature") == "story_film"]; assert rows and rows[-1]["status"] == "PASS", rows
    a, b = (OWN.detail(silent, t) for t in (0.1, 0.9)); assert a != b      # it moves


def test_a_story_that_breaks_the_law_is_refused_by_code():
    s = json.loads(FK._fake_own_stories("TOPIC: a wind that obeys"))["stories"][0]; assert OWN.story_faults(s) == []
    assert any("subscribe" in f or "ask" in f for f in OWN.story_faults(dict(s, lines=s["lines"] + [{"say": "Subscribe for part two."}])))
    assert OWN.story_faults(dict(s, lines=s["lines"][:2])) and OWN.story_faults(s, told={s["title"].lower()}) == ["it tells a film's story"]
    assert len(OWN.LAW) <= 1200 and "second 0" in OWN.LAW.lower() and "two thirds" in OWN.LAW and "subscribe" in OWN.LAW


# ------------------------------------------------------------------ its money
def test_the_stop_holds_when_each_painting_is_made_twice_and_each_clip_once_more(tmp_path, monkeypatch, setting):
    setup(tmp_path, monkeypatch, setting, twice=True); booked = []
    out = OWN.run(NOW, rehearse=True, take=take_of(booked, refuse_first=True), vision=lambda *a, **k: {})
    ep = out.get("id") or OWN.state()["made"][-1]["ep"]
    assert CF._spent(ep) <= OWN.stop_inr() + 1e-6, (CF._spent(ep), OWN.stop_inr())
    assert OWN.stop_inr() == pytest.approx(1.4 * OWN.price_inr(), abs=.01) and len(booked) > 0


def test_refused_when_a_film_to_come_would_lose_its_money(tmp_path, monkeypatch, setting):
    from whatifs import governor as G
    setup(tmp_path, monkeypatch, setting)
    monkeypatch.setattr(OWN, "_films_still_need", lambda now: (G.production_room_inr() + G._begun_comic_had() - OWN.price_inr() + 1.0, 0.0))
    out = OWN.run(NOW, rehearse=True)
    assert out.get("skipped") == "no room" and not OWN.state()["now"] and not OWN.state()["made"]
    monkeypatch.setattr(OWN, "_films_still_need", lambda now: (0.0, 0.0)); assert OWN.may_begin(NOW)[0]


def test_its_price_reads_the_live_cells_line_by_line(setting):
    for k, v in LIVE.items(): setting(k, v)
    lines = OWN.price_lines(); assert len(lines) == 10 and all(x >= 0 for _w, x in lines)      # K97: the machine road: ten lines
    assert dict(lines)[f"the machine, {PA.SHORT_USD:g} dollars"] == pytest.approx(PA.SHORT_USD * 118.9, abs=.01) and OWN.price_inr() == pytest.approx(sum(x for _w, x in lines), abs=.02)


# ------------------------------------------------------------------ its calendar
def test_never_on_a_day_another_short_of_ours_has_never_paused_and_spread_over_the_month(setting, monkeypatch):
    setting("OWN_SHORTS_ON", "TRUE"); setting("PAUSED", "FALSE"); setting("OWN_SHORTS_MONTH", "8")
    late = NOW.replace(day=30); assert OWN.due(late) == ""
    core.store().append("Specials", [{"id": "SH1", "kind": "short", "ts": core.iso(late), "status": "MADE", "made": core.iso(late)}]); assert "another Short" in OWN.due(late)
    early = NOW.replace(day=1); OWN._keep({"made": [{"ep": "OS1", "at": core.iso(early)}], "now": None}); assert "spread" in OWN.due(early)
    setting("PAUSED", "TRUE"); assert OWN.due(late) == "the pipeline is paused" and OWN.due(late.replace(day=31), rehearse=True) == ""
    setting("OWN_SHORTS_MONTH", "1"); setting("PAUSED", "FALSE"); assert "has its 1" in OWN.due(NOW.replace(day=29))


def test_only_the_very_first_waits_for_a_look_48_hours_at_most(tmp_path, monkeypatch, setting):
    """Job 92 (ADDED 01:28 IST): FIRST_OK goes. The very first own Short, all its checks passed, waits FIRST_WAIT_H hours for a look and his silence posts it; a later one waits for nobody."""
    from whatifs import shorts2 as SH, specials as SP
    setup(tmp_path, monkeypatch, setting); seen, waits = [], []
    monkeypatch.setattr(SH, "_hand_over", lambda rec, sc, out, cov, reviewed, now, gates=None: (seen.append(reviewed), {})[1])
    monkeypatch.setattr(SH, "_not_checked", lambda gates: "")
    monkeypatch.setattr(SP, "_await_review", lambda path, c, kind, ep, beats, checks="", seen="", wait_h=None, fid=None: (waits.append((kind, checks, wait_h)), {"status": "AWAITING"})[1])
    OWN.run(NOW, rehearse=True, take=take_of([]), vision=lambda *a, **k: {})
    assert waits == [("short", "pass", OWN.FIRST_WAIT_H)] and seen == [] and OWN.FIRST_WAIT_H == 48
    OWN.run(NOW + dt.timedelta(hours=1), rehearse=True, take=take_of([]), vision=lambda *a, **k: {})
    assert len(waits) == 1 and seen and seen[0] >= core.S("SHORTS_REVIEW_FIRST_N", int)      # the second goes the ordinary road of a checked Short


# ------------------------------------------------------------------ FALSE changes nothing
def test_false_changes_nothing(setting, monkeypatch):
    from whatifs import governor as G, scenecut as SC, tellkind as TK
    assert core.DEFAULTS["OWN_SHORTS_ON"][0] == "FALSE" and core.DEFAULTS["OWN_SHORTS_MONTH"][0] == "8"
    setting("OWN_SHORTS_ON", "FALSE"); assert OWN.run(NOW) == {"ok": False, "skipped": "off"} and OWN.due(NOW) == "off" and not OWN.state()["made"]
    before = (CF.price_inr({"id": "", "ahead": True, "flags": {}}), G.long_price(), FP.short_inr(), SC.room(NOW), SC.learn_rows(NOW), TK.for_step("SYS", "telling"), TK.for_step("SYS", "paint_shots"), CW._door)
    setting("OWN_SHORTS_ON", "TRUE"); after = (CF.price_inr({"id": "", "ahead": True, "flags": {}}), G.long_price(), FP.short_inr(), SC.room(NOW), SC.learn_rows(NOW), TK.for_step("SYS", "telling"), TK.for_step("SYS", "paint_shots"), CW._door)
    assert before == after
    import inspect; assert inspect.signature(CF.speak).parameters["pays"].default is None and inspect.signature(SC.learn_rows).parameters["kind"].default == SC.KIND


def test_it_learns_under_its_own_mark(setting):
    from whatifs import scenecut as SC
    OWN._keep({"made": [{"ep": "OS9", "at": core.iso(NOW), "lid": OWN.ROW, "about": {"mark": OWN.MARK}}], "now": None})
    core.store().append("Specials", [{"id": "OS9", "kind": "short", "yt_id": "y9", "views_7d": "5000", "ts": core.iso(NOW - dt.timedelta(days=20)), "made": core.iso(NOW - dt.timedelta(days=20)), "turns": f"{OWN.MARK}=OS9", "status": "POSTED"}])
    assert OWN.own_of({"turns": f"{OWN.MARK}=OS9"}) == "OS9" and SC.mark({"turns": f"{OWN.MARK}=OS9"})[0] == ""      # its own mark, never a scene's
    got = OWN.compare(NOW); assert set(got) == {"own", "scene"} and got["own"]["n"] in (0, 1)
