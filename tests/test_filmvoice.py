"""A voice for the agent's film (FILM_AGENT_BUILD order 3, 23 Dec 2026): one take before the machines, sealed, fixed for the agent, over the rest, its words lit; and then the voice's gates judge. All offline."""
import datetime as dt, json, os, re, sys, types
import numpy as np
import pytest
import soundfile as sf
import yaml
from whatifs import core, costguard as CG, filmagent as FA, filmrun as FR, filmtools as T, freemotion as FM, shortab as AB, shortfacts as SF, shorts2 as SH
from tests.test_filmrun import HAND, ROOT, _judges, _loop, _own, opened      # noqa: F401 (fixtures)

LINES = ["One step, and the ground turns to liquid.", "You drop to the waist.", "Lean back.", "Firm sand. Breathe."]
CUTS = [{"file": "a.mp4", "from": 0, "to": 2}, {"file": "b.mp4", "from": 0, "to": 2}, {"file": "c.mp4", "from": 0, "to": 2}, {"file": "b.mp4", "from": 0.5, "to": 2.5}, {"file": "a.mp4", "from": 0.5, "to": 3}]
SOUNDS = [{"file": "wind.wav", "at": 0, "db": -6}] + [{"file": "hit.wav", "at": t, "db": 0} for t in (2.0, 4.0, 6.0, 8.0)]          # a hit on every cut
TOP = {"text": "It holds you till the tide", "from": 0, "to": 1.9}


@pytest.fixture
def open_road(setting, monkeypatch): opened(setting, monkeypatch)


@pytest.fixture
def short(monkeypatch, tmp_path):
    """The topic, cut to four lines: the road is the same, the film short."""
    t = json.load(open(FR.TOPICS, encoding="utf-8")); t[0]["beats"] = [{"line": l} for l in LINES]; p = tmp_path / "topics.json"; p.write_text(json.dumps(t)); monkeypatch.setattr(FR, "TOPICS", str(p))


@pytest.fixture
def spoken(open_road, short, monkeypatch, tmp_path):
    """The job before has run with a voice; its sealed file lies where the agent's job finds it. The stand-in voice speaks by the film's id, so by the minute: here always the same one."""
    monkeypatch.setattr(FR, "now_utc", lambda: dt.datetime(2026, 12, 23, 5, 39, tzinfo=dt.timezone.utc))
    out = tmp_path / "out.txt"; monkeypatch.setenv("GITHUB_OUTPUT", str(out)); monkeypatch.setenv("FILM_VOICE", "yes")
    assert FR.main(["before", "quicksand"]) == 0; [monkeypatch.setenv(k, v) for k, v in HAND.items()]; return dict(l.split("=", 1) for l in out.read_text().splitlines())


def _clip(path, sec, col, sound=False):
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=0x{col}:s=360x640:r=24:d={sec},noise=alls=8:allf=t,crop=320:600:x='20+18*sin(9*t)':y='20+18*cos(7*t)',scale=360:640", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", path], check=True)


@pytest.fixture
def job(spoken, tmp_path):
    """The agent's job as filmrun gives it to the loop: its folder, and the take it cannot reach."""
    from whatifs import filmvoice as FV
    wd = FR._wd(); [_clip(os.path.join(wd, n), 3, c) for n, c in (("a.mp4", "C8B090"), ("b.mp4", "203050"), ("c.mp4", "E8F0F0"))]; r = np.random.default_rng(1); t = np.arange(int(12 * T.SR)) / T.SR
    sf.write(os.path.join(wd, "wind.wav"), (r.normal(0, .2, len(t))).astype(np.float32), T.SR); sf.write(os.path.join(wd, "hit.wav"), (.9 * np.sin(2 * np.pi * 90 * t[:T.SR // 2])).astype(np.float32), T.SR)
    return types.SimpleNamespace(wd=wd, script=FR.topic("quicksand")["script"], topic="x", left_usd=4.0, ep=HAND["FILM_EP"], voice=FV.given(wd))
def do(job, name, **a): return T.TOOLS[name]["fn"](job, **a)
def _join(job, **k): return do(job, "join", **dict({"cuts": CUTS, "sounds": SOUNDS, "captions": [TOP, {"text": "Lean back", "from": 5.0, "to": 6.0, "do": True}]}, **k))
rms = lambda x: 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)


# ------------------------------------------------------------------ the take
def test_no_is_exactly_todays_road(open_road, monkeypatch, tmp_path):
    """The input's default: no voice is asked, no file is sealed, the words handed on are the same five."""
    monkeypatch.setattr(SH, "voice", lambda *a, **k: pytest.fail("a voice was bought")); out = tmp_path / "out.txt"; monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    for v in (None, "no", ""):
        monkeypatch.delenv("FILM_VOICE", raising=False) if v is None else monkeypatch.setenv("FILM_VOICE", v); out.write_text(""); assert FR.main(["before", "quicksand"]) == 0
        assert {l.split("=")[0] for l in out.read_text().splitlines()} == {"go", "ep", "cells", "price", "models"} and not os.path.exists(os.path.join(core.WORK, "voice.sealed"))


def test_yes_makes_one_take_on_the_shorts_own_voice_road_and_hands_it_on_sealed(open_road, short, monkeypatch, tmp_path, capsys):
    n = []; real = SH.voice; monkeypatch.setattr(SH, "voice", lambda sc, ep, wd, *a, **k: n.append([b["line"] for b in sc["beats"]]) or real(sc, ep, wd, *a, **k)); out = tmp_path / "out.txt"; monkeypatch.setenv("GITHUB_OUTPUT", str(out)); monkeypatch.setenv("FILM_VOICE", "yes")
    assert FR.main(["before", "quicksand"]) == 0 and n == [LINES] and "voice=true" in out.read_text().splitlines() and "liquid" not in capsys.readouterr().out
    raw = open(os.path.join(core.WORK, "voice.sealed"), "rb").read(); assert b"liquid" not in raw and b"RIFF" not in raw[:4096]
    from whatifs import filmvoice as FV
    wd = FR._wd(); v = FV.given(wd); assert os.path.isfile(v["wav"]) and not os.path.realpath(v["wav"]).startswith(os.path.realpath(wd) + os.sep) and " ".join(u["text"] for u in v["units"]) == " ".join(LINES)
    assert all(w["e"] > w["s"] for u in v["units"] for w in u["words"]) and v["seconds"] >= v["units"][-1]["end"] and os.path.isfile(os.path.join(wd, "voice", "voice.wav"))
    monkeypatch.setenv("GITHUB_RUN_ID", "778"); assert pytest.raises(FR.Shut, FV.given, wd)          # another run's take does not open


@pytest.mark.parametrize("case,code", [("topic", "topic"), ("lock", "his_lock"), ("proof", "machines"), ("money", "money"), ("wrong", "facts")])
def test_the_voice_is_the_last_question_and_never_paid_when_another_is_a_no(case, code, open_road, setting, monkeypatch, capsys):
    monkeypatch.setenv("FILM_VOICE", "yes"); monkeypatch.setattr(SH, "voice", lambda *a, **k: pytest.fail("a voice was bought"))
    if case == "lock": setting("SCENE_FELT_OK", "FALSE")
    if case == "proof": setting("FREE_MOTION_PROOF", "")
    if case == "money": monkeypatch.setattr("whatifs.governor.production_room_inr", lambda: FR._most() + 1)          # enough for a silent film, not for one that speaks
    if case == "wrong": monkeypatch.setattr(SF, "look", lambda *a, **k: {"ok": False, "why": "x", "bad": []})
    assert FR.main(["before", "nowhere" if case == "topic" else "quicksand"]) == 1 and f"NOT BEGUN: {code}." in capsys.readouterr().out


@pytest.mark.parametrize("case", ["falls", "empty", "no words", "too long", "held"])
def test_a_voice_that_cannot_be_made_stops_the_film_before_a_machine_is_asked(case, open_road, short, monkeypatch, capsys, tmp_path):
    real = SH.voice; out = tmp_path / "out.txt"; monkeypatch.setenv("GITHUB_OUTPUT", str(out)); monkeypatch.setenv("FILM_VOICE", "yes"); monkeypatch.setattr(FM, "film", lambda *a, **k: pytest.fail("a machine was asked"))
    def bad(sc, ep, wd, *a, **k):
        if case == "falls": raise RuntimeError("no voice today: One step, and the ground")
        v = real(sc, ep, wd, *a, **k); us = v["timeline"]["units"]
        return {"empty": dict(v, timeline={"units": []}), "no words": dict(v, timeline={"units": [dict(u, words=[]) for u in us]}), "too long": dict(v, seconds=55.0)}.get(case, v)
    if case == "held":
        from whatifs import shorthook as SHH
        monkeypatch.setattr(SHH, "topic_held", lambda *a, **k: [("topic_gate", "no")]); monkeypatch.setattr(SH, "voice", lambda *a, **k: pytest.fail("a line the topic gate held was voiced"))
    else: monkeypatch.setattr(SH, "voice", bad)
    assert FR.main(["before", "quicksand"]) == 1; said = capsys.readouterr().out; assert "NOT BEGUN: voice." in said and "ground" not in said and "go=false" in out.read_text() and not os.path.exists(os.path.join(core.WORK, "voice.sealed"))


def test_its_money_is_a_line_of_the_one_table_and_only_of_a_film_that_speaks():
    a, b = CG.lines("film"), CG.lines("film", seconds=40.0); extra = [l for l in b if l["key"] not in {x["key"] for x in a}]; assert [l for l in b if l not in extra] == a and [l["key"] for l in extra][0] == "voice" and extra[0] == CG._voice_line("D", 40.0)
    assert sum(l["inr"] for l in b) > sum(l["inr"] for l in a)


# ------------------------------------------------------------------ the agent's job
def test_the_agent_is_told_the_seconds_and_without_a_voice_its_page_is_todays(spoken, monkeypatch):
    from whatifs import filmvoice as FV
    pages = {}; wd = FR._wd()
    def page(**k):
        j = types.SimpleNamespace(wd=wd, script=FR.topic("quicksand")["script"], topic="x", left_usd=4.0, ep="E", **k); f = FA._Film(j, T.TOOLS, None, lambda: 0.0, None, types.SimpleNamespace(up=False, code="none"), None); f.handbook = ""; f.new_page(); return [b["text"] for b in f.first]
    now, none, v = page(), page(voice=None), page(voice=FV.given(wd)); assert now == none and len(v) == len(now) + 1 and [x for x in v if x not in now] == [v[1]]
    t = v[1]; assert all(l in t.replace("\n", " ") or all(s in t for s in re.findall(r"[^.]+\.", l)) for l in LINES) and re.search(r"\d\.\d\d-\d+\.\d\d", t) and "do: true" in t and "5 dB" in t


def test_the_agents_job_takes_the_take_in_and_a_broken_one_starts_no_agent(spoken, monkeypatch, capsys):
    got = {}; monkeypatch.setenv("FILM_VOICE", "true")
    def run(job, tools): got.update(v=job.voice); return {"ok": False, "film": None, "saved": [], "usd_api": 0.1, "usd_machine": 0.0, "calls": 1, "minutes": 1.0, "stop": "idle", "join": "no_saved_list"}
    _loop(monkeypatch, run); FR.main(["agent", "quicksand"]); assert got["v"]["units"] and got["v"]["wav"]
    p = os.path.join(core.WORK, "voice.sealed"); b = bytearray(open(p, "rb").read()); b[-3] ^= 1; open(p, "wb").write(bytes(b)); got.clear(); assert FR.main(["agent", "quicksand"]) == 1 and not got and "voice" in capsys.readouterr().out
    os.remove(p); assert FR.main(["agent", "quicksand"]) == 1 and not got


# ------------------------------------------------------------------ the join
def test_the_voice_stands_at_least_5_db_over_the_rest_in_every_sentence(job):
    r = _join(job); assert r["ok"], r; m = job.voice["made"][-1]; bed, vo = (sf.read(m["stems"][k])[0] for k in ("bed", "voice")); sr = sf.info(m["stems"]["bed"]).samplerate
    for u in job.voice["units"]: a, b = int(u["start"] * sr), int(u["end"] * sr); assert rms(vo[a:b]) - rms(bed[a:b]) >= 5.0, u["text"]
    us = job.voice["units"]; gap = max(((p["end"], q["start"]) for p, q in zip(us, us[1:])), key=lambda g: g[1] - g[0]); a, b = int((gap[0] + .08) * sr), int((gap[1] - .08) * sr)
    if b - a > .05 * sr: assert rms(bed[a:b]) > -60          # the place goes on sounding between them
    whole = T.wave(os.path.join(job.wd, r["files"][0])); n = min(len(whole), int(len(bed) * T.SR / sr)); t = lambda x: np.interp(np.arange(n) / T.SR, np.arange(len(x)) / sr, x); assert np.corrcoef(whole[:n], t(bed + vo)[:n])[0, 1] > .93          # the stems are the film's own sound


@pytest.mark.parametrize("where", ["before", "inside", "at its end"])
def test_a_hit_beside_or_inside_a_sentence_is_heard_over_the_place(open_road, short, where, tmp_path):
    """Whatever the voice's own timing (it changes with the film's id): a hit in the short gap before a sentence was pressed down with it, and the check found 3 accents of 4 in 6 voices of 16 (23 Dec 2026)."""
    from whatifs import filmvoice as FV
    for m in (33, 36, 40, 41, 42, 45): _one_voice(FV, FV.take(FR.topic("quicksand"), f"SHA2026122305{m}", 39.5), where)


def _one_voice(FV, v, where):
    us = v["timeline"]["units"]; v = {"wav": v["wav"], "units": us, "made": []}; cuts = [{"before": u["start"] - .1, "inside": (u["start"] + u["end"]) / 2, "at its end": u["end"] - .1}[where] for u in us]; n = int((us[-1]["end"] + 1.5) * T.SR); t = np.arange(n) / T.SR
    wind, hits = np.random.default_rng(3).normal(0, .1, n), np.zeros(n); h = .9 * np.sin(2 * np.pi * 90 * t[:T.SR // 2])
    for c in cuts: i = int(c * T.SR); hits[i:i + len(h)] += h
    mix, more = FV.lay(wind, hits, v, T.SR, [(0.0, n / T.SR)] + [(c, .5) for c in cuts]); r = AB.bed_report(mix, us, FV.plan(dict(more, top="x", top_s=1.9, captions={}, type={}), more["stems"]) | {"scenes": [{"start": 0.0}] + [{"start": c} for c in cuts]}); assert not r["problems"], r
    bed, vo = (sf.read(more["stems"][k])[0] for k in ("bed", "voice"))
    for u in us: a, b = int(u["start"] * T.SR), int(u["end"] * T.SR); assert rms(vo[a:b]) - rms(bed[a:b]) >= 5.0


def test_no_change_of_the_agents_copy_reaches_the_film(job):
    sf.write(os.path.join(job.wd, "voice", "voice.wav"), np.zeros(100, np.float32), 24000); open(os.path.join(job.wd, "voice", "words.txt"), "w").write("other words"); assert _join(job)["ok"]
    m = job.voice["made"][-1]; assert not any(os.path.realpath(p).startswith(os.path.realpath(job.wd) + os.sep) for p in m["stems"].values()) and rms(sf.read(m["stems"]["voice"])[0]) > -40


@pytest.mark.parametrize("k,why", [({"cuts": CUTS[:2]}, "speaks until"), ({"captions": [{"text": "Lean back", "from": 5, "to": 6, "do": True}]}, "first frame"), ({"captions": [TOP, {"text": "You drop to the waist", "from": 3, "to": 4}]}, "lit by the runner"),
                                   ({"captions": [dict(TOP, text="It holds you here till the tide comes in")]}, "six words")])
def test_a_join_that_would_cut_double_or_miss_the_words_is_refused(job, k, why): r = _join(job, **k); assert not r["ok"] and why in r["note"], r


def test_without_a_voice_a_join_is_todays(job):
    job.voice = None; r = _join(job, captions=[{"text": "You drop to the waist", "from": 3, "to": 4}]); assert r["ok"] and len(r["files"]) == 2


def test_its_words_are_lit_as_a_shorts_are_and_seen_on_the_sheet(job, setting):
    import cv2
    setting("SHORT_CAPTION_LIT_ON", "TRUE")          # as it ships; the older tests run without it (conftest)
    r = _join(job); f = os.path.join(job.wd, r["files"][0]); m = job.voice["made"][-1]; pl = {"top_s": m["top_s"], "type": m["type"], "captions": m["captions"], "promise": {"text": m["top"]}, "felt": {"ordeal": True}}
    y = AB.type_report(f, pl, job.voice["units"]); assert not y["problems"], y
    u = job.voice["units"][1]; at = (u["words"][1]["s"] + u["words"][1]["e"]) / 2; c = cv2.VideoCapture(f); c.set(cv2.CAP_PROP_POS_FRAMES, round(at * T.OUT_FPS)); g = c.read()[1]; c.release()
    band = g[int(.62 * g.shape[0]):int(.72 * g.shape[0])].reshape(-1, 3).astype(int); white = (band.min(1) > 235).sum(); amber = (band[:, 2] > 200) & (band[:, 1] > 120) & (band[:, 1] < 215) & (band[:, 0] < 130); assert white > 500 and amber.sum() > 300          # some words white, the one being said in the accent
    s = cv2.imread(os.path.join(job.wd, r["files"][1])); assert np.percentile(s[195:235, 5:175].min(2), 97) > 200 > np.percentile(s[10:60, 5:175].min(2), 99)          # the promise stands on the first frame of the sheet, at the height of all words, nothing at the top
    c = cv2.VideoCapture(f); fs = [c.read()[1] for _i in range(int(T.OUT_FPS * 6.5))]; c.release(); H = fs[0].shape[0]
    def rows(t, col): x = fs[round(t * T.OUT_FPS)].astype(int); on = (np.abs(x - np.array(col)).max(2) < 60).sum(1) > 3; on[:int(.55 * H)] = on[int(.8 * H):] = False; z = np.nonzero(on)[0]; return (z.min(), z.max()) if len(z) else None
    own, spoken = rows(5.5, T.DO), rows(at, (255, 255, 255)); assert own and spoken and abs(sum(own) - sum(spoken)) / 2 < .012 * H, (own, spoken)          # one height for the agent's line and the spoken words
    assert rows(5.5, (32, 178, 255)) is None          # one line at a time: no word is lit while it stands


def test_the_agent_hears_at_every_join_what_the_gates_will_say_of_its_sound_and_words(job):
    """Free, by the gates' own measures: a cut without a sound of its own is known while it can be mended, not at the door."""
    us = job.voice["units"]; g = max(((p["end"], q["start"]) for p, q in zip(us, us[1:])), key=lambda x: x[1] - x[0]); g = round((g[0] + g[1]) / 2, 2); to = []          # one cut in the middle of the longest pause, the others two seconds apart
    for c in [t for t in (2.0, 4.0, 6.0, 8.0) if abs(t - g) > .4] + [g, 10.5]: to.append(c)
    to = sorted(to); cuts = [{"file": "abc"[i % 3] + ".mp4", "from": 0, "to": round(y - x, 2)} for i, (x, y) in enumerate(zip([0.0] + to, to))]; hit = lambda skip: SOUNDS[:1] + [{"file": "hit.wav", "at": t, "db": 0} for t in to[:-1] if t != skip]
    a, b = _join(job, cuts=cuts, sounds=hit(None)), _join(job, cuts=cuts, sounds=hit(g)); assert "THE GATES" not in a["note"], a["note"]; assert "THE GATES" in b["note"] and "accent on" in b["note"] and len(b["note"]) <= 300, b["note"]


# ------------------------------------------------------------------ the whole way: said, sealed, judged
def test_the_film_that_speaks_is_said_sealed_and_its_three_gates_judge(job, monkeypatch, tmp_path):
    """No stand-in for the gate of the file: with the timeline, the promise and the stems it judges what it could not before - and a film whose words were left out is a no, not a 'cannot judge'."""
    monkeypatch.setenv("FILM_VOICE", "true"); cut = {"cuts": CUTS, "sounds": SOUNDS, "captions": [TOP, {"text": "Lean back", "from": 5.0, "to": 6.0, "do": True}]}
    def run(j, tools): r = tools["join"]["fn"](j, **cut); assert r["ok"], r; return {"ok": True, "film": os.path.join(j.wd, r["files"][0]), "saved": cut, "usd_api": 5.0, "usd_machine": 1.0, "calls": 9, "minutes": 9.0, "stop": "finished", "join": "joined"}
    _loop(monkeypatch, run); assert FR.main(["agent", "quicksand"]) == 0 and FR.main(["seal"]) == 0; d = str(tmp_path / "there"); FR.unseal(os.path.join(core.WORK, FR.SEALED), d); m = json.load(open(os.path.join(d, "film.json")))
    assert m["voice"] is True and [u["text"] for u in m["timeline"]["units"]] and m["lines"][:4] == LINES and TOP["text"] in m["lines"] and os.path.isfile(os.path.join(d, "stem_bed.wav")) and os.path.isfile(os.path.join(d, "stem_voice.wav"))
    from whatifs import contract as CON
    real = CON.run; _judges(monkeypatch); monkeypatch.setattr(CON, "run", real); r = FR.door(d, "SHA9"); w, y = r["gates"]["file"]; assert "no voice" not in y and "cannot" not in y, (w, y)
    led = {x["feature"]: x for x in core.store().rows("Feature_Ledger") if x["episode_id"] == "SHA9"}; assert {led[k]["status"] for k in ("short_type", "short_bed", "short_sound")} == {"PASS"}, {k: (led[k]["status"], led[k]["evidence"]) for k in ("short_type", "short_bed", "short_sound")}
    m["timeline"]["units"] = [dict(u, start=u["start"] + 3, end=u["end"] + 3) for u in m["timeline"]["units"]]; json.dump(m, open(os.path.join(d, "film.json"), "w")); os.remove(os.path.join(d, "stem_bed.wav"))
    assert FR.door(d, "SHA10")["gates"]["file"][0] == "no"


def test_a_film_that_speaks_but_brings_no_seconds_of_its_words_cannot_be_judged_on_them(open_road, monkeypatch, tmp_path):
    _judges(monkeypatch, file={"ok": False, "failed": [("short_sound", FR.NO_VOICE), ("short_type", "the captions are 0% of the frame height"), ("short_bed", "no voice was measured on the file")], "rows": []}); p = str(tmp_path / "f.mp4"); _clip(p, 3, "C8B090"); d = tmp_path / "kit"; d.mkdir(); os.replace(p, d / "film.mp4"); (d / "film.json").write_text(json.dumps({"premise": "p", "title": "t", "lines": ["x"], "facts": [], "voice": True, "maker": "by hand", "cuts": [0], "api_usd": 1, "usd": 1}))
    w, y = FR.door(str(d), "SHA11")["gates"]["file"]; assert w == "cannot judge" and "seconds of its words" in y, (w, y)


# ------------------------------------------------------------------ the workflow
def test_the_form_asks_no_voice_by_itself_and_no_key_of_one_lies_about_unasked():
    w = yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", "calibrate.yml"), encoding="utf-8")); q = (w.get("on") or w[True])["workflow_dispatch"]["inputs"]["voice"]; j = w["jobs"]
    assert q["type"] == "choice" and q["options"] == ["no", "yes"] and q["default"] == "no"; b, a = j["film_before"], j["film_agent"]
    asks = [s for s in b["steps"] if "filmrun before" in str(s.get("run"))]; keys = ("FAL_KEY", "MODAL_TOKEN_SECRET")          # one command, two steps: only the one of a film that speaks holds the voice's two keys, and only it runs then
    assert [(s["id"], s["if"], s.get("env")) for s in asks] == [("ask", "inputs.voice != 'yes'", None), ("ask_voice", "inputs.voice == 'yes'", {k: "${{ secrets." + k + " }}" for k in keys})] and asks[0]["run"] == asks[1]["run"]
    assert not any(k in b["env"] or k in str([s for s in b["steps"] if s is not asks[1]]) for k in keys) and all(v == "${{ steps.ask.outputs." + k + " || steps.ask_voice.outputs." + k + " }}" for k, v in b["outputs"].items())
    assert b["env"]["FILM_VOICE"] == "${{ inputs.voice }}" and a["env"]["FILM_VOICE"] == "${{ needs.film_before.outputs.voice }}" and "FAL_KEY" not in a["env"]
    up = [s for s in b["steps"] if "upload-artifact" in str(s.get("uses"))]; assert len(up) == 1 and up[0]["with"]["path"] == "film_work/voice.sealed" and up[0]["if"] == "steps.ask_voice.outputs.voice == 'true'" and up[0]["with"]["if-no-files-found"] == "error"
    down = [s for s in a["steps"] if "download-artifact" in str(s.get("uses"))]; assert len(down) == 1 and down[0]["if"] == "needs.film_before.outputs.voice == 'true'" and down[0]["with"]["name"] == up[0]["with"]["name"] and not down[0].get("continue-on-error")
    ff = next(s for s in b["steps"] if "actions/ffmpeg" in str(s.get("uses"))); assert ff["if"] == "inputs.voice == 'yes'" and b["steps"].index(ff) < next(i for i, s in enumerate(b["steps"]) if s.get("id") == "ask_voice")


def test_the_take_is_a_step_of_its_department_that_the_register_knows():
    """An unregistered runner call holds every ordinary Short at its gate (seen 23 Dec 2026)."""
    from whatifs.org import registry
    assert registry.entry_issues() == [] and ("whatifs/filmvoice.py", "short_voice") in registry.ENTRY["D7"]
