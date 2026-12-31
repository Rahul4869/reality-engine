"""JOB K19, everything the viewer hears: one test a mend. Offline, made-up stories only."""
import json, os, re
import numpy as np
import pytest
import soundfile as sf
from whatifs import breath as BR, comicfilm as CF, comicwrite as CW, core, score as SC, stagesound as SO, storysound as SS, storyvoice as SV, telling as TL, tellkind as TK
from whatifs import masters as MA, paintfilm as PF


# ------------------------------------------------------------------ 1. a figure's shout never goes out as "calmly"
def _said(tone):
    st = {"figures": [], "beats": [{"lines": [{"who": "hero", "say": "I will not go back there.", "tone": ""}]}, {"lines": [{"who": "hero", "say": "Get away from that door now.", "tone": tone}]}]}
    return SV._units(st)[1][0].mark

def test_every_tone_the_long_films_writer_is_told_to_use_reaches_the_figures_voice():
    asked = re.findall(r"[a-z]+", TL.DIVIDE.split('"tone":')[1].split(".")[0])      # the words the paper's order names
    verbs = re.findall(r"[a-z]+", MA.book("VOICE").split("to somebody")[1].split(":", 1)[1].split(";")[0].split(".")[0])      # ... and those of the voice guide
    assert len(asked) >= 10 and len(verbs) >= 5
    for tone in asked + verbs + ["angry", "shout", "scared", "Angry"]:
        mark = _said(tone); assert mark != "[calmly]" and re.fullmatch(r"\[[a-z]+\]", mark), (tone, mark)
    assert _said("") == "[calmly]" and _said("sings") == "[calmly]" and _said("calm") == "[calmly]"


# ------------------------------------------------------------------ 2. a sound is heard on the frame of its cause
def test_no_placed_recording_begins_late_in_its_own_file():
    late = {}
    for name, row in SS.library().items():
        if row.get("place"): continue
        y = SS._rec(name)
        if y is None: continue
        on = float(np.argmax(np.abs(y) >= 0.1)) / SS._SR      # the first sample within 20 dB of the peak
        if on > 0.2: late[name] = round(on, 2)
    assert late == {}


# ------------------------------------------------------------------ 3. the greatest deed has its silence and its blow
def _painted(strike_hit=True, moments=None, climax=False):
    n = 20; lines = [{"say": "he lifts the whole tower up", "who": "", "tone": ""} for _ in range(n)]
    lines[15].update(strike=True, **({"climax": True} if climax else {}))
    words, cl = [], []
    for i in range(n):
        first = len(words); words += [{"w": w, "t0": 7.0 * i + 0.5 * k, "t1": 7.0 * i + 0.5 * k + 0.4} for k, w in enumerate(lines[i]["say"].split())]; cl.append({"first": first, "last": len(words) - 1, "who": ""})
    shots = [{"t0": 7.0 * i, "t1": 7.0 * (i + 1), "lines": [i + 1], "hits": [{"t": 7.0 * 15 + 1.0, "what": "thud"}] if i == 15 and strike_hit else []} for i in range(n)]
    script = {"lines": lines, "paper": {"moments": moments or []}, "rows": [{"line": i, "place": "yard", "who": []} for i in range(n)], "painted": {"shots": shots, "plans": [{} for _ in range(n)]}}
    return script, {"words": words, "lines": cl}, 140.0

def _bed(tmp_path, monkeypatch, setting, script, clock, total):
    setting("SCORE_ON", "TRUE"); seen = {}
    def wave(s, c, t, fid, blow=None): seen.update(script=s, blow=blow); return np.zeros(int(t * SS._SR)), []
    monkeypatch.setattr(SC, "wave", wave)
    CF.bed(script, clock, total, "SCK19", str(tmp_path / "bed.wav"), 8000)
    return seen, list(SO.LAST["blows"])

def test_a_strike_without_a_moment_mark_still_gets_its_blow_and_its_silence(tmp_path, monkeypatch, setting):
    seen, blows = _bed(tmp_path, monkeypatch, setting, *_painted())
    deep = [b for b in blows if b["deep"]]; assert [b["t"] for b in deep] == [106.0]
    t, a, b = seen["blow"]; assert t == 106.0 and b == pytest.approx(106.0) and 1.0 <= b - a <= 2.5
    assert len(SC.plan(seen["script"], _painted()[1], 140.0)["silences"]) == 1

def test_a_strike_that_nothing_is_painted_to_hit_has_its_silence_and_no_made_up_sound(tmp_path, monkeypatch, setting):
    script, clock, total = _painted(strike_hit=False)
    seen, blows = _bed(tmp_path, monkeypatch, setting, script, clock, total)
    assert blows == [] and SC.plan(seen["script"], clock, total)["deep"][0] == pytest.approx(105.0)      # the line's own first word

def test_the_climax_is_taken_before_a_later_strike_and_the_writers_own_moments_stand(tmp_path, monkeypatch, setting):
    script, clock, total = _painted(climax=True); script["lines"][17]["strike"] = True
    assert SO.told_moment(script, clock, [])["line"] == 15
    own = [{"line": 3, "word": "", "at": 0, "build": [], "out_from": -1.5, "out_to": 0, "hit_sound": "gong", "face_from": 0, "face_to": 1}]
    script, clock, total = _painted(moments=own); seen, _b = _bed(tmp_path, monkeypatch, setting, script, clock, total)
    assert SO.moments(seen["script"]) == own and SO.moments(script) == own
    early = _painted()[0]; early["lines"][15].pop("strike"); early["lines"][1]["strike"] = True
    assert SO.told_moment(early, clock, []) is None      # a turn of the first minute is not the greatest deed


# ------------------------------------------------------------------ 4. the music hears the story's feeling and its kind
def _moods(tones, kind=None):
    lines = [{"tone": t} for t in tones]; clock = {"words": [{"w": "a", "t0": 40.0 * i, "t1": 40.0 * i + 30} for i in range(len(tones))], "lines": [{"first": i, "last": i} for i in range(len(tones))]}
    script = {"lines": lines, "rows": [{"line": i, "place": f"p{i}"} for i in range(len(tones))], "paper": {"tell_kind": kind} if kind else {}}
    return [s[2] for s in SC.sections(script, clock, 40.0 * len(tones))]

def test_the_feelings_of_the_telling_move_the_music():
    assert _moods(["triumphant", "dread", "troubled", "delighted", "urgent"]) == ["EPIC", "MYSTERY", "TENDER", "PLAYFUL", "EPIC"]
    assert _moods(["afraid", "stunned", "defiant", "awed", "awed"])[:3] == ["MYSTERY", "MYSTERY", "EPIC"]

def test_a_quiet_stretch_sounds_like_the_films_kind_and_a_strong_turn_still_wins(setting):
    setting("TELL_KINDS_ON", "TRUE")
    assert _moods(["", "", ""], "MYSTERY")[0] == "MYSTERY" and _moods(["", "", ""], "DANGER")[0] == "EPIC" and _moods(["", "", ""], "NATURE")[0] == "EPIC"      # the branch's tellkind.MOOD
    assert _moods(["", "", ""], "LOVE")[0] == "TENDER" and _moods(["", "", ""], "POWER")[0] == "EPIC" and _moods(["", "", ""], "WISH")[0] == "PLAYFUL"
    assert _moods(["dread", "", ""], "LOVE")[0] == "MYSTERY"
    assert _moods(["", "", ""])[0] == "PLAYFUL"      # no kind: as before


# ------------------------------------------------------------------ 5. the voice guide agrees with the order it stands in
def test_the_voice_guide_does_not_pull_against_the_paper_or_name_a_wrong_mark():
    guide = MA.book("VOICE")
    assert BR.MARK not in guide and "cool swagger" not in guide      # each kind of film has its own mark: the writer need not know it
    assert "1. A figure's tone" in guide and "read out, not told" in guide and len(guide) <= 1790


# ------------------------------------------------------------------ 6. the sound master knows what kind of film it hears
from tests.test_paintfilm_28dec import lines9, road, script_of, seed, _unit_v      # noqa: E402,F401  (road: a fixture)

def test_the_sound_master_is_told_the_films_kind(road, setting, monkeypatch):
    setting("MASTERS_ON", "TRUE"); setting("TELL_KINDS_ON", "TRUE"); base = road.ask; systems = []
    def ask(role, prompt, system="", max_tokens=0, episode=None, step=""):
        if step == "master_sound": systems.append(system); return json.dumps({"shots": [{"n": r["n"], "hits": []} for r in json.loads(prompt)["shots"]]})
        if step.startswith("master_"): return "{}"
        return base(role, prompt, system=system, max_tokens=max_tokens, episode=episode, step=step)
    monkeypatch.setattr(CW, "_door", ask)
    script = script_of(lines9()); script["paper"] = dict(script.get("paper") or {}, tell_kind="MYSTERY")
    wd = os.path.join(road.wd, "k19"); p = seed("SCPFK19", wd, script)
    PF.prepare(p, script, _unit_v(script["lines"]), wd)
    assert systems and "a hum that was there all along" in systems[0] and "TOLD BY" not in systems[0]


# ------------------------------------------------------------------ 7. the film's last sound is let go, not chopped
def test_the_music_of_a_long_film_ends_and_is_not_cut_off(monkeypatch):
    monkeypatch.setattr(SC, "fetch_piece", lambda piece, mood, n, offset, seed: np.ones(n)); monkeypatch.setattr(SS, "remember", lambda *a, **k: None)
    y, _l = SC.wave({"rows": [{"line": 0, "place": "yard"}], "lines": [{}]}, {"words": [{"w": "a", "t0": 0.0, "t1": 129.8}], "lines": [{"first": 0, "last": 0}]}, 130.0, "SCK19")
    at = lambda t: float(np.max(np.abs(y[int(t * SS._SR):int((t + 0.02) * SS._SR)])))
    assert at(129.98) < 0.1 * at(128.0) and at(129.0) > 0.8 * at(128.0)


# ------------------------------------------------------------------ 8. a film the teller named POWER is told with the swagger
def test_a_power_kind_keeps_the_swagger_even_where_the_plot_did_not_say_power(setting):
    setting("TELL_KINDS_ON", "TRUE")
    p = {"plan": {}}; assert BR.nature(p, {"tell_kind": "POWER", "power": False}) is True
    assert BR.SWAGGER in BR.mark([], p["swagger"])
