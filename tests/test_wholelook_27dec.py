"""THE WHOLE LOOK (27 Dec 2026): a made-up stage film of 180 pictures (360 s, two seconds a picture), each variant breaking one floor alone. Offline, WI_FAKE=1, no keys."""
import copy, datetime as dt, json
import pytest
from whatifs import comicwrite as CW, comicfilm as CF, core, stagerows as SR, stagewrite as ST, wholelook as WL
from tests import test_comicwrite as TCW

PLACES = ("kitchen", "street", "office", "park")
FACES4 = ("calm", "happy", "sad", "surprised")
TONES4 = ("plain", "warm", "bright", "soft")
SIZES = ("face", "waist", "whole", "room", "eyes", "thing")
VIEWS = ("front", "left", "right")
LIGHTS = ("day", "evening", "night", "rain")
NOW = dt.datetime(2026, 12, 27, 9, 0, tzinfo=dt.timezone.utc)


def film(n=180, moments=(15, 45, 75, 105, 135, 165)):
    """One invented stage script and its clock: a row every two seconds, a big deed every fifth picture, a touch every tenth, a crowd every twentieth."""
    rows, lines, words, clock_lines = [], [], [], []
    for i in range(n):
        place = PLACES[(i // 10) % 4]
        line = {"say": "one two three four five six", "who": ("hero", "Nina", "")[i % 3], "place": place,
                "tone": TONES4[i % 4], "face": FACES4[i % 4]}
        lines.append(line); first = len(words)
        for j in range(6): words.append({"w": "word", "t0": i * 2.0 + j / 3, "t1": i * 2.0 + (j + 1) / 3})
        clock_lines.append({"first": first, "last": len(words) - 1, "who": line["who"]})
        cam = {"view": VIEWS[i % 3], "on": "hero", "size": SIZES[i % 6], "move": "still" if i % 2 else "push_in"}
        common = {"line": i, "word": 0, "place": place, "set": place, "light": LIGHTS[(i // 15) % 4], "camera": cam, "sound": "knock"}
        if i % 30 == 17:
            rows.append(dict(common, kind="insert", who=[], things=[], insert={"what": "note", "text": "TIP"}, beats=[], wants="", camera=dict(cam, size="thing")))
            continue
        if i % 10 == 3: hero_a, nina_a = "comfort", "comfort"
        elif i % 5 == 0: hero_a, nina_a = "run", "write"
        else: hero_a, nina_a = "write", "point"
        r = dict(common, kind="scene",
                 who=[{"person": "hero", "spot": "left", "to_spot": None, "action": hero_a, "target": None, "faces": "you", "face": FACES4[i % 4], "holds": None},
                      {"person": "Nina", "spot": "right", "to_spot": None, "action": nina_a, "target": None, "faces": "you", "face": FACES4[(i + 1) % 4], "holds": None}],
                 things=[], insert=None, beats=[], wants="he wants tea")
        if i % 20 == 10: r["crowd"] = [{"n": 4, "deed": "clap"}]
        if i % 25 == 7: r["animals"] = [{"animal": "dog", "action": "bark", "near": "hero"}]
        rows.append(r)
    script = {"drawer": "stage", "rows": rows, "lines": lines,
              "paper": {"moments": [{"line": m, "word": 0} for m in moments if m < n], "people": [{"name": "hero"}, {"name": "Nina"}]},
              "rooms": [{"place": p, "set": p} for p in PLACES]}
    return script, {"words": words, "lines": clock_lines}


def _both(row, action):
    for p in row.get("who") or []: p["action"] = action


def variant(kind):
    s, c = copy.deepcopy(film()); rows, lines = s["rows"], s["lines"]
    if kind == "empty_share":
        for r in rows:      # every plain deed row talks (counted on 23 films, 27 Dec 2026: the share fault is now over 45 per cent, was 18): the share breaks, no stretch does
            if r["kind"] == "scene" and r["who"][0]["action"] == "write" and r["who"][1]["action"] == "point": _both(r, "talk")
    elif kind == "empty_gap":
        for i in range(21, 32): _both(rows[i], "idle")      # 22 s at a stretch: over the counted 20 s (was 4 s)
    elif kind == "big_rate":
        for i, r in enumerate(rows):
            if r["who"] and r["who"][0]["action"] == "run" and i % 10: r["who"][0]["action"] = "write"
    elif kind == "big_gap":
        for i in (80, 85, 90, 95): rows[i]["who"][0]["action"] = "write"
        for i in (41, 42, 44, 48): rows[i]["who"][0]["action"] = "run"      # the count is made up elsewhere: only the gap breaks
    elif kind == "touch_gap":
        for r in rows:
            for p in r.get("who") or []:
                if p["action"] == "comfort": p["action"] = "write"
    elif kind == "crowd_gap":
        for r in rows: r.pop("crowd", None)
    elif kind == "deed_sound":
        k = 0
        for r in rows:
            if r.get("who"):
                if k % 2: r["sound"] = ""
                k += 1
    elif kind == "camera":
        for r in rows: r["camera"]["move"] = "still"
    elif kind == "place_first":
        for r in rows[:50]: r.update(place="kitchen", set="kitchen")      # 100 s: over the counted 95 s (was 45 s in the first two minutes)
    elif kind == "place_later":
        for r in rows[110:160]: r.update(place="office", set="office")      # 100 s: over the counted 95 s (was 60 s later)
    elif kind == "moments_low": s["paper"]["moments"] = [{"line": m, "word": 0} for m in (35, 70, 105, 140)]
    elif kind == "moments_high": s["paper"]["moments"] = [{"line": m, "word": 0} for m in range(0, 150, 15)]
    elif kind == "moments_gap": s["paper"]["moments"] = [{"line": m, "word": 0} for m in (15, 20, 25, 30, 35, 40)]
    elif kind == "tone":
        for l in lines: l["tone"] = "calm"
    elif kind == "face":
        for r in rows:
            for p in r.get("who") or []: p["face"] = "calm"
    return s, c


def test_the_switch_ships_true_beside_comic_on():
    keys = list(core.DEFAULTS); assert core.DEFAULTS["WHOLE_LOOK_ON"][0] == "TRUE" and keys.index("WHOLE_LOOK_ON") == keys.index("COMIC_ON") + 2      # own scenes stands between, as test_score has the four


def test_a_film_that_meets_every_floor_has_no_faults_and_is_counted_in_all_its_parts():
    s, c = film(); m = WL.measure(s, c)
    assert WL.faults(s, c) == []
    assert m["seconds"] == 360.0 and m["rows"] == 180 and m["people"] == ["hero", "Nina"]
    assert m["EMPTY"]["share"] == 0.0 and m["BIG"]["per_minute"] == 6.0 and m["BIG"]["longest_without_s"] <= 25.0
    assert m["DEED_SOUND"] == {"share": 100.0, "rows": 174, "with_sound": 174, "longest_without": (0.0, 0.0), "longest_without_s": 0.0, "per_minute": 29.0}
    assert m["CAMERA"]["rows_share"] >= 50.0 and m["PLACES"]["number"] == 4 and m["PLACES"]["longest_s"] == 20.0
    assert m["MOMENTS"]["number"] == 6 and m["MOMENTS"]["longest_without_s"] <= 90.0
    assert m["TONES"]["different"] == 4 and m["TONES"]["most"][1] == 25.0 and m["FACES"]["most"][1] <= 40.0
    assert sum(m["LIGHT"]["shares"].values()) == pytest.approx(100.0, abs=0.1) and set(m["VOICES"]["shares"]) == {"hero", "Nina", "narrator"}
    assert m["PLATE"]["rows"] == 6 and m["WORDS"]["rows"] == 6 and m["CROWD"]["rows"] == 9 and m["ANIMAL"]["rows"] == 6      # one animal picture is an insert's (counted as a plate's)
    u = WL.unused(s)
    assert "run" not in u["deeds"] and "comfort" not in u["deeds"] and "jump" in u["deeds"] and "angry" in u["faces"]
    assert u["sizes"] == [] and u["views"] == [] and u["lights"] == [] and "follow" in u["moves"] and "stand" in u["crowd_deeds"] and "cat" in u["animals"]
    p = WL.page(s, c); assert "WHOLE LOOK 360s 180 pictures" in p and "DEED_SOUND 100%" in p and "FAULTS none" in p


@pytest.mark.parametrize("kind, says", [
    ("empty_share", "per cent of the film"), ("empty_gap", "nobody does anything for"),
    ("deed_sound", "deed rows have a sound"), ("camera", "camera moves in only"), ("place_first", "one place (kitchen)"),
    ("place_later", "one place (office)"), ("moments_low", "only 4 big moments"), ("moments_high", "10 big moments"),
    ("moments_gap", "no big moment for"), ("tone", "one tone (calm)"), ("face", "one face (calm)"),
])      # counted on 23 films, 27 Dec 2026: big_rate, big_gap, touch_gap and crowd_gap are told as numbers now, never faults, so they are not here
def test_a_script_breaking_one_floor_alone_gets_exactly_that_fault(kind, says, monkeypatch):
    if kind == "camera":      # the slow push the code lays by itself counts as a moving camera (27 Dec: 61 to 74 in a hundred shots of the hits have it): here it lays none
        from whatifs import comicstage as CG
        monkeypatch.setattr(CG, "pushes", lambda *a, **k: {}); monkeypatch.setattr(CG, "moves", lambda *a, **k: {})
    s, c = variant(kind); got = WL.faults(s, c)
    assert len(got) == 1 and says in got[0], got
    assert " to " in got[0] and "row" in got[0] and "; " in got[0].split(": ", 1)[1]      # a time, its rows, and what would mend it


def test_a_short_is_judged_by_empty_big_and_deed_sound_only():
    s, c = film(30, moments=()); assert WL.faults(s, c) == []
    for r in s["rows"]:      # break every long-film floor at once: tone, face, camera, place, touch, crowd, moments
        r["camera"]["move"] = "still"; r.update(place="kitchen", set="kitchen"); r.pop("crowd", None)
        for p in r.get("who") or []: p["face"] = "calm"; p["action"] = "write" if p["action"] == "comfort" else p["action"]
    for l in s["lines"]: l["tone"] = "calm"
    s["paper"]["moments"] = []
    assert WL.faults(s, c) == []      # EMPTY, BIG and DEED_SOUND still hold, so a Short is not judged on the rest
    s, c = film(30, moments=())
    for r in s["rows"]:
        if r.get("who") and r["who"][0]["action"] == "write":
            for p in r["who"]:
                p["action"] = "talk"      # counted on 23 films, 27 Dec 2026: a Short is judged by EMPTY and DEED_SOUND (BIG is told, never a fault)
    got = WL.faults(s, c); assert len(got) == 1 and "per cent of the film, over 45 per cent" in got[0], got


# ------------------------------------------------------------------ the writer's mend and the film's road
def _writer_lines(n=180):
    places = ("kitchen", "street", "office", "park")
    return [CW.read_line({"say": "one two three four five six", "who": "hero" if i % 2 else "Nina", "place": places[(i // 45) % 4], "tone": "calm", "face": "calm"}) for i in range(n)]


class _Ask:
    def __init__(self): self.calls, self.shots_rows = [], []
    def __call__(self, role, prompt, **kw):
        step = kw["step"]; self.calls.append((step, prompt))
        if step == "shots":
            rows = []
            for x in json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\n")[0]):
                i, spots = x["i"], SR.spots_of(x["place"])
                hero = "moonwalk" if i == 0 else "write" if i % 10 == 0 else "talk"
                rows.append({"line": i, "word": 0, "kind": "scene", "place": x["place"], "light": "day",
                             "camera": {"view": "front", "on": "hero", "size": "waist", "move": "still"},
                             "who": [{"person": "hero", "spot": spots[0], "to_spot": None, "action": hero, "target": None, "faces": "you", "face": "calm", "holds": None},
                                     {"person": "Nina", "spot": spots[1], "to_spot": None, "action": "talk", "target": None, "faces": "you", "face": "calm", "holds": None}],
                             "things": [], "insert": None, "beats": [], "wants": "he wants tea", "sound": ""})
            self.shots_rows += rows; return {"rows": rows}
        if step == "reshoot":
            asked = json.loads(prompt.split("REFUSED ROWS\n", 1)[1].split("\n\n")[0]); out = []
            for x in asked:
                r = copy.deepcopy(x["row"])
                if r.get("who") and r["who"][0].get("action") == "moonwalk": r["who"][0] = dict(r["who"][0], action="talk")
                out.append(dict(r, i=x["i"]))
            return {"rows": out}
        return {}


def test_the_writer_sees_at_most_twelve_whole_look_faults_and_no_new_call_is_paid(tmp_path, setting):
    setting("WHOLE_LOOK_ON", "TRUE")
    lines, rooms, ask = _writer_lines(), [{"place": p, "set": p} for p in ("kitchen", "street", "office", "park")], _Ask()
    ST.shots_step(lines, {}, rooms, CW.Purse("WL1", spent=lambda ep: 0.0), ask, CW.Book("WL1", str(tmp_path / "wl")))
    assert [s for s, _p in ask.calls] == ["shots", "shots", "shots", "reshoot"]      # the one reshoot of today, nothing added
    people = CW.cast(lines, {})
    normed = [ST.norm(r, lines, rooms, people) for r in ask.shots_rows]
    all_faults = WL.faults({"rows": normed, "lines": lines, "paper": {}, "rooms": rooms}, CW.estimate(lines))
    shown = ask.calls[-1][1].split("THE WHOLE LOOK\n", 1)[1].strip().splitlines()
    assert 0 < len(shown) <= 12 and len(shown) == min(12, len(all_faults)) and any("nobody does anything" in f for f in shown)
    mend = WL.mend_text({"rows": normed, "lines": lines, "paper": {}, "rooms": rooms}, CW.estimate(lines))
    assert mend.startswith("TOLD, NEVER FAULTS") and len(mend.splitlines()) == 2 + len(shown)      # the told numbers, its header and at most 12 faults (counted on 23 films, 27 Dec 2026: BIG/TOUCH/CROWD are told now)


def test_the_drawn_rows_writer_also_gets_the_whole_look_in_its_one_mend(tmp_path, setting):
    setting("WHOLE_LOOK_ON", "TRUE"); setting("COMIC_DRAWER", "cutout")
    lines, calls = TCW.good(), []
    def ask(role, prompt, **kw):
        calls.append((kw["step"], prompt))
        if kw["step"] == "shots":
            first = json.loads(prompt.split("THE LINES\n", 1)[1].split("\n\n")[0])[0]["i"]
            rows = [TCW.a_row(i) for i in range(first, min(len(lines), first + 50))]
            if first == 0: rows[0] = TCW.a_row(0, kind="dance")      # one refused row: the mend that already runs carries the whole look too
            return {"rows": rows}
        asked = json.loads(prompt.split("REFUSED ROWS\n", 1)[1].split("\n\n")[0])
        return {"rows": [dict(x["row"], i=x["i"], kind="pair") for x in asked]}
    CW.shots_step(lines, {}, CW.Purse("WL2", spent=lambda ep: 0.0), ask, CW.Book("WL2", str(tmp_path / "wl2")))
    assert [s for s, _p in calls] == ["shots", "shots", "shots", "reshoot"]
    shown = calls[-1][1].split("THE WHOLE LOOK\n", 1)[1].strip().splitlines()
    assert 0 < len(shown) <= 12 and any("deed rows have a sound" in f for f in shown)      # counted on 23 films, 27 Dec 2026: big deeds are told, never a fault


class _Stop(Exception): pass


def test_comicfilm_logs_the_page_and_tells_a_severe_floor_but_never_waits(tmp_path, monkeypatch, setting):
    """Nobody is there to end a wait (item 1051): a floor missed by more than half is told and kept with the paper, and the film goes on."""
    setting("WHOLE_LOOK_ON", "TRUE")
    s, _c = film()
    for r in s["rows"]: _both(r, "talk")      # nobody does anything, in every picture: EMPTY missed by far more than half
    wd = tmp_path / "film"; wd.mkdir(); (wd / "script.json").write_text(json.dumps(s), encoding="utf-8")
    bought = []; p = {"id": "SCWL", "plan": {}, "flags": {}, "step": "script"}
    def speak(*a, **k): bought.append(1); raise _Stop
    monkeypatch.setattr(CF, "speak", speak)
    with pytest.raises(_Stop): CF.make(p, str(wd), NOW, have={"script": 1})
    assert bought == [1] and "nobody does anything" in p["look"][0]      # counted on 23 films, 27 Dec 2026: BIG is told, never a fault; the EMPTY floor is the severe one here
    core.flush_log(); logs = [r["message"] for r in core.store().rows("Run_Log")]
    assert any("WHOLE LOOK" in m and "EMPTY" in m for m in logs) and any("missed by more than half" in m for m in logs)
    # and a film that meets its floors has nothing to tell
    good, _c = film(); wd = tmp_path / "good"; wd.mkdir(); (wd / "script.json").write_text(json.dumps(good), encoding="utf-8")
    q = {"id": "SCWG", "plan": {}, "flags": {}, "step": "script"}
    with pytest.raises(_Stop): CF.make(q, str(wd), NOW, have={"script": 1})
    assert bought == [1, 1] and q["look"] == []
