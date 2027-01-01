"""K96 point 8: the Shorts' one board (K81 point 1) never ran on the real road, because a further Short has no drawn file and no written hook when the first is dressed. It is out whole: each Short asks its own question.
Three painted Shorts of one invented film through scenecut.run; the painter, the drawer, the writer and the look are stood in. Offline."""
import copy, json, os, subprocess

from PIL import Image

from whatifs import besidehit as BH, core, decided as DEC, governor as G, manage as MG, models as M, paintcut as PC, paintfilm as PF, publish as PUB, scenecut as SC, setplan as SPL, shorts2 as SH, storyshort as ST
from tests import test_sceneshort_27dec as TS


def road(tmp_path, setting, monkeypatch):
    """The real road of a painted Short up to its finished file; returns the shelf's questions."""
    for key, value in (("SCENE_ON", "TRUE"), ("SCENE_SHORTS", "3"), ("SCENE_SHORTS_MONTH", "60"), ("SHELF_ON", "TRUE"), ("PAINTED_ON", "TRUE")): setting(key, value)
    script, voice = TS._rich_film()
    shots = [{"n": i + 1, "lines": [i + 1], "layers": [], "camera": "push"} for i in range(len(script["lines"]))]
    script["painted"] = {"shots": shots, "plans": [], "fields": {}}
    for s, (a, b) in zip(shots, PF.shot_times(script, voice)): s.update(t0=a, t1=b, secs=b - a)
    script["painted"]["plans"] = [{"w": 1920, "h": 1080, "fps": 30, "secs": s["secs"], "layers": []} for s in shots]
    TS._add_long(); TS._kept_film(tmp_path, script, voice)
    monkeypatch.setattr(SC, "WORK", str(tmp_path / "work")); monkeypatch.setattr(PUB, "yt_status", lambda *_: "public")
    monkeypatch.setattr(TS.DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))
    monkeypatch.setattr(SC, "_painted", lambda s: True); monkeypatch.setattr(PF, "fetch_fields", lambda *a, **k: None)
    monkeypatch.setattr(PC, "upright", lambda plans, shots, fields, first, last, folder=None: [copy.deepcopy(p) for p in plans[first:last]])
    monkeypatch.setattr(SC, "look_pick", lambda script, voice, cands, *a, **k: [dict(c) for c in cands])
    drawn, worded = [], []

    def draw(ups, folder, wd, out):      # each Short its own pictures
        drawn.append(1)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=size=270x480:rate=5:d={sum(q['secs'] for q in ups) + 1:.2f}", "-vf", f"hue=h={90 * len(drawn)}", "-c:v", "libx264", "-preset", "ultrafast", out], check=True, timeout=120)
        return out

    def words(*a, **k):
        worded.append(1); n = "ONE TWO THREE".split()[len(worded) - 1]
        return {"hook": f"BRICKS FALL {n}", "hooks": [f"RUN NOW {n}", f"WHO LIED {n}"], "title": f"Bricks fall {n}", "words_by": "writer"}

    monkeypatch.setattr(PC, "draw", draw); monkeypatch.setattr(SC, "hook_words", words)
    monkeypatch.setattr(SC, "_finish", lambda lid, st, p, long_, script, voice, wd, src, silent, now: SC._closed(lid, st, p, now, {"ok": True, "id": p["ep"]}))
    monkeypatch.setattr(BH, "shelf_others", lambda *a, **k: [(Image.new("RGB", (261, 464)), "")] * 5)
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    asked = []

    def look(system, prompt, images, episode=None, **k):
        if "THE SHELF" not in prompt: return {}
        asked.append(prompt)
        nums = [int(x) for x in prompt.split("Numbers ")[1].split(" are ONE")[0].replace(" and ", ", ").split(", ")]
        return {"tap": nums, "one": nums[1]}

    monkeypatch.setattr(M, "ask_vision", look)
    return asked


def test_each_of_a_film_s_three_shorts_asks_its_own_question_and_no_board_is_left(tmp_path, setting, monkeypatch):
    asked = road(tmp_path, setting, monkeypatch)
    got = SC.run(TS.LID, TS.NOW); assert got["ok"], got
    st = SC._state(TS.LID)
    assert len(st["plan"]) == 2 and not any(c.get("ep") or c.get("words_done") for c in st["plan"])      # why no board can be asked: the further two are neither drawn nor worded here
    SPL._row(SC.KIND, TS.LID, TS.NOW, json=json.dumps({**st, "board": {str(c["scene"]): {"sign": "old", "k": 2} for c in st["plan"]}}))      # a board note the old code left on the film's record
    for day in (1, 2):
        got = SC.run(TS.LID, TS.NOW + TS.dt.timedelta(days=day)); assert got["ok"], got
    made = SC._state(TS.LID)["made"]
    assert len({m["scene"] for m in made}) == 3 and not any(m.get("failed") for m in made), made
    assert len(asked) == 3 and all(q.count("are ONE video") == 1 and "Group " not in q for q in asked), asked      # one question a Short, about its own pictures alone
    for n, m in zip("ONE TWO THREE".split(), made):
        assert m["kept"]["hook"] in (f"BRICKS FALL {n}", f"RUN NOW {n}", f"WHO LIED {n}") and not m["kept"].get("unjudged"), m["kept"]
    assert "board" not in SC._state(TS.LID) and '"board"' not in next(r["json"] for r in ST.rows(SC.KIND) if r.get("id") == TS.LID)      # the old note is read by nobody and goes
    assert "SHORTS_ONE_BOARD_ON" not in core.DEFAULTS and "SHORTS_ONE_BOARD_ON" not in DEC.NO_TRACE_NEEDED
    assert not [x for x in ("_standing", "_tapped", "_dressed") if hasattr(SC, x)] and not hasattr(BH, "shorts_boards") and not hasattr(BH, "BOARD_ASK")
    with open(os.path.join(os.path.dirname(__file__), "data", "standards.json"), encoding="ascii") as f: assert "SHORTS_ONE_BOARD_ON" not in json.load(f)["cells"]


def test_the_board_s_cell_on_an_older_sheet_is_marked_retired_and_moves_nothing(setting):
    st = core.store(); st.replace("Settings", [r for r in st.rows("Settings") if r.get("key") != "SHORTS_ONE_BOARD_ON"])
    st.append("Settings", [{"key": "SHORTS_ONE_BOARD_ON", "value": "TRUE", "note": "One board for a film's Shorts"}]); core.settings(refresh=True)
    assert "SHORTS_ONE_BOARD_ON" in MG.retired_marks(st) and "SHORTS_ONE_BOARD_ON" not in MG.retired_marks(st)
    row = next(r for r in st.rows("Settings") if r.get("key") == "SHORTS_ONE_BOARD_ON")
    assert row["value"] == "TRUE" and str(row["note"]).startswith("RETIRED") and "SHORTS_ONE_BOARD_ON" not in MG.standards_move(st)
