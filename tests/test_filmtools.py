"""FILM_AGENT (23 Dec 2026), PART K: the tools the film-making agent works with (whatifs/filmtools.py) - the frozen seam, the work folder nobody leaves, the machines' orders (words checked and every picture
looked at before a clip, one film's machines kept up between its asks), what code draws and never a model, the joined draft. No key, no network, no money: the machines are stand-ins here, tests/test_filmtools_real.py runs them through."""
import json, os, types
import cv2, numpy as np, pytest, soundfile as sf
from whatifs import core, filmtools as T, freemotion as FM, models as M

NAMES = "pictures edit clips sharpen sheet measure mark fall rise dark dye black_clock shake crop strain layer caption sound join".split()
W, H, FPS = 180, 320, 24
SKIN = (120, 150, 205)      # BGR


def _frame(k=0, w=W, h=H):
    """A man of blocks: a face and two hands of skin, a dark blue jumper, sand behind, a black hole low on the right; k moves him to the right."""
    rng = np.random.default_rng(3); f = np.full((h, w, 3), (150, 190, 215), np.uint8); f = np.clip(f.astype(int) + rng.integers(-22, 22, (h, w, 1)), 0, 255).astype(np.uint8)
    x = int(40 + k); f[130:251, x:x + 91] = np.clip(np.array((90, 40, 25)) + rng.integers(-14, 14, (121, 91, 1)), 0, 255); cv2.ellipse(f, (x + 45, 90), (28, 36), 0, 0, 360, SKIN, -1); cv2.circle(f, (x + 34, 82), 4, (30, 30, 30), -1); cv2.circle(f, (x + 56, 82), 4, (30, 30, 30), -1)
    cv2.rectangle(f, (x - 12, 200), (x + 8, 230), SKIN, -1); cv2.line(f, (x + 10, 140), (x + 80, 240), (120, 70, 50), 2); cv2.circle(f, (150, 285), 18, (4, 4, 4), -1); return f

def _clip(path, n=48, step=0.4, fps=FPS, w=W, h=H): T.write([_frame(k * step, w, h) for k in range(n)], fps, str(path)); return str(path)

@pytest.fixture
def job(tmp_path):
    wd = tmp_path / "film"; wd.mkdir(); _clip(wd / "a.mp4"); cv2.imwrite(str(wd / "p.png"), _frame()); return types.SimpleNamespace(wd=str(wd), script={"premise": "What if you step in quicksand?"}, left_usd=4.0, topic="quicksand")

def do(job, tool, /, **k):
    r = T.TOOLS[tool]["fn"](job, **k); assert set(r) == {"ok", "usd", "files", "note", "api_usd"} and isinstance(r["ok"], bool) and isinstance(r["usd"], float) and len(r["note"]) <= 300 and json.dumps(r), r
    for f in r["files"]: assert not os.path.isabs(f) and os.path.isfile(os.path.join(job.wd, f)), f
    return r
def frames(job, f): return T.read(os.path.join(job.wd, f))
def skin(f, k=0): x = int(40 + k); return f[70:110, x + 25:x + 60].reshape(-1, 3).mean(0)
def cloth(f, k=0): x = int(40 + k); return f[215:245, x + 20:x + 40].reshape(-1, 3).mean(0)


# ------------------------------------------------------------------ the seam
def test_the_list_is_closed_and_every_tool_says_what_it_takes():
    assert list(T.TOOLS) == NAMES
    for n, t in T.TOOLS.items():
        assert set(t) == {"schema", "say", "fn"} and callable(t["fn"]) and "\n" not in t["say"] and 20 < len(t["say"]) < 420, n
        s = t["schema"]; assert s["type"] == "object" and s["additionalProperties"] is False and set(s["required"]) <= set(s["properties"]) and all(p.get("description") for p in s["properties"].values()), n
    assert len(json.dumps([{"name": n, "description": t["say"], "input_schema": t["schema"]} for n, t in T.TOOLS.items()])) < 18000      # it is sent with every call of the agent


@pytest.mark.parametrize("name,k,why", [
    ("fall", {"file": "a.mp4"}, "at"), ("fall", {"file": "a.mp4", "at": 1.0, "wind": 3}, "wind"), ("fall", {"file": "a.mp4", "at": "late"}, "at"), ("mark", {"file": "p.png", "kind": "blood", "box": [0, 0, 1, 1], "amount": [0, 1]}, "kind"),
    ("fall", {"file": "../../etc/passwd", "at": 1.0}, "work folder"), ("measure", {"file": "/etc/passwd"}, "work folder"), ("fall", {"file": "gone.mp4", "at": 1.0}, "gone.mp4"), ("join", {"cuts": []}, "cut")])
def test_a_bad_order_never_raises_and_says_why(job, name, k, why):
    r = do(job, name, **k); assert not r["ok"] and why in r["note"] and r["files"] == [] and r["usd"] == 0.0, r


def test_a_link_out_of_the_work_folder_is_no_file_of_it(job, tmp_path):
    (tmp_path / "key.txt").write_text("secret"); _clip(tmp_path / "out.mp4", 8); os.symlink(tmp_path / "out.mp4", os.path.join(job.wd, "in.mp4")); r = do(job, "measure", file="in.mp4"); assert not r["ok"] and "work folder" in r["note"]


# ------------------------------------------------------------------ the machines
class Road:
    """The film's machines (freemotion.film) as a stand-in: one Film for the whole job, a file a try in takes/ under its ask's name, the ask's own dollars, and what they were asked."""
    def __init__(s, monkeypatch, usd=0.4): s.asked, s.usd, s.none = [], usd, False; monkeypatch.setattr(FM, "film", lambda job: types.SimpleNamespace(**{w: (lambda jobs, w=w: s.go(w, jobs, job)) for w in ("pictures", "edit", "clips")})); monkeypatch.setattr(FM, "on", lambda: True)
    def go(s, what, jobs, job):
        s.asked.append((what, jobs)); fs = []; os.makedirs(os.path.join(job.wd, "takes"), exist_ok=True)
        for j in [] if s.none else jobs:
            for t in range(j.get("tries") or j.get("seeds")):
                p = os.path.join(job.wd, "takes", f"{what}{len(s.asked)}__{j['key']}_s{t + 1}." + ("mp4" if what == "clips" else "jpg")); _clip(p, 40) if what == "clips" else cv2.imwrite(p, _frame(t)); fs.append(p)
        return {"ok": bool(fs), "usd": s.usd, "files": fs, "note": f"{len(fs)} takes; warm" if fs else "nothing for hold"}
@pytest.fixture
def road(monkeypatch): return Road(monkeypatch)
@pytest.fixture
def looks(monkeypatch):
    """The look at a picture before its clip (models.ask_watch), answering `says`."""
    q = types.SimpleNamespace(asked=[], says={"seen": "a man in sand", "yes": []})
    def ask(role, system, prompt, views, **k):
        q.asked.append((role, prompt, len(views)))
        if isinstance(q.says, Exception): raise q.says
        core.cost("look", "anthropic", 1, 0.01, episode=k.get("episode")); return q.says
    monkeypatch.setattr(M, "ask_watch", ask); return q


def test_all_pictures_are_one_ask_with_their_bill_and_lie_in_the_work_folder(job, road):
    r = do(job, "pictures", orders=[{"name": "hold", "words": "A man to the waist in wet sand."}, {"name": "sky", "words": "The grey sky over a wide beach."}], seeds=3)
    assert r["ok"] and r["usd"] == 0.4 and "warm" in r["note"] and sorted(r["files"]) == [f"takes/pictures1__{n}_s{i}.jpg" for n in ("hold", "sky") for i in (1, 2, 3)] and [w for w, _j in road.asked] == ["pictures"]
    j = road.asked[0][1]; assert [x["make"] for x in j] == ["scene"] * 2 and all(x["seeds"] == 3 and (x["w"], x["h"]) == (1152, 2048) and x["refs"] == [] for x in j)


def test_an_edit_is_made_from_one_picture_and_no_more(job, road):
    r = do(job, "edit", file="p.png", words="The same man, his eyes shut.", seeds=2); assert r["ok"] and r["files"] == ["takes/edit1__p-edit_s1.jpg", "takes/edit1__p-edit_s2.jpg"] and road.asked[0][0] == "edit"
    j = road.asked[0][1][0]; assert j["make"] == "edit" and j["refs"] == [os.path.join(job.wd, "p.png")] and j["seeds"] == 2 and (j["w"], j["h"]) == (928, 1664)


def test_no_clip_is_asked_before_its_words_are_checked_and_its_picture_is_looked_at(job, road, looks):
    o = {"name": "pull", "first": "p.png", "words": "The sand grips him, he strains back.", "frames": 97}; r = do(job, "clips", orders=[o], seeds=2)
    assert r["ok"] and r["usd"] == 0.4 and r["files"] == ["takes/clips1__pull_s1.mp4", "takes/clips1__pull_s2.mp4"] and len(looks.asked) == 1 and r["api_usd"] == pytest.approx(0.01, abs=1e-3)      # the look is the API's bill, not the machine's
    j = road.asked[0][1][0]; assert j["first"] == os.path.join(job.wd, "p.png") and j["tries"] == 2 and j["secs"] == pytest.approx(97 / 24, abs=.01) and j["after"] is None and (j["w"], j["h"]) == (720, 1280)
    do(job, "clips", orders=[dict(o, name="pull2")], seeds=1); assert len(looks.asked) == 1      # one picture is looked at once
    r = do(job, "clips", orders=[dict(o, name="gore", words="blood and gore pour out of his leg")], seeds=1); assert not r["ok"] and "gore" in r["note"] and len(road.asked) == 2


@pytest.mark.parametrize("says", [{"seen": "x", "yes": ["bare"]}, {"seen": "x", "yes": ["wound"]}, {"seen": "x", "yes": ["child"]}, {"seen": "x"}, None, RuntimeError("no answer")])
def test_a_picture_that_is_not_seen_clean_buys_no_clip(job, road, looks, says):
    looks.says = says; r = do(job, "clips", orders=[{"name": "pull", "first": "p.png", "words": "He strains back.", "frames": 97}], seeds=1); assert not r["ok"] and road.asked == [] and "p.png" in r["note"], r
    looks.says = {"seen": "a man", "yes": []}; r = do(job, "clips", orders=[{"name": "pull", "first": "p.png", "words": "He strains back.", "frames": 97}], seeds=1); assert r["ok"] is not bool(isinstance(says, dict) and says.get("yes"))      # a no stands; a look that could not be made is made again


def test_the_look_keeps_its_answer_though_the_films_folder_is_not_there_yet(looks, tmp_path):
    """The machines' own code asks the same look before a film's folder is made (freemotion._looked)."""
    p = str(tmp_path / "p.png"); cv2.imwrite(p, _frame()); j = types.SimpleNamespace(wd=str(tmp_path / "not" / "there"), topic="x", ep="SHL"); assert T.seen(j, {"api_usd": 0.0}, p) == "" == T.seen(j, {"api_usd": 0.0}, p) and len(looks.asked) == 1


def test_one_bad_order_leaves_the_others_standing(job, road, looks):
    r = do(job, "clips", orders=[{"name": "ok", "first": "p.png", "words": "He strains back.", "frames": 57}, {"name": "gone", "first": "none.png", "words": "He falls.", "frames": 57}], seeds=1); assert r["ok"] and r["files"] == ["takes/clips1__ok_s1.mp4"] and "gone" in r["note"]


def test_the_reason_of_a_refused_order_is_not_cut_off_by_the_machines_words(job, road, looks, monkeypatch):
    long_ = "; ".join(["2 takes for 1 of 1 orders", "loaded in 47 s"] + ["faulty: " + "x" * 60] * 4)[:300]; go = road.go; monkeypatch.setattr(road, "go", lambda *a: dict(go(*a), note=long_))
    r = do(job, "clips", orders=[{"name": "ok", "first": "p.png", "words": "He strains back.", "frames": 57}, {"name": "gone", "first": "none.png", "words": "He falls.", "frames": 57}], seeds=1); assert r["ok"] and "gone not asked" in r["note"] and "none.png" in r["note"] and "2 takes" in r["note"]


def test_no_machine_is_asked_while_they_are_shut(job, road, looks, monkeypatch):
    monkeypatch.setattr(FM, "on", lambda: False)
    for r in (do(job, "pictures", orders=[{"name": "hold", "words": "A man in wet sand."}], seeds=1), do(job, "clips", orders=[{"name": "pull", "first": "p.png", "words": "He strains.", "frames": 97}], seeds=1)): assert not r["ok"] and "machines" in r["note"]
    assert road.asked == [] and looks.asked == []      # nor is a look paid for a clip nobody can make


def test_a_machine_that_sends_nothing_home_says_so_and_its_bill_stands(job, road):
    road.none = True; r = do(job, "pictures", orders=[{"name": "hold", "words": "A man in wet sand."}], seeds=1); assert not r["ok"] and r["usd"] == 0.4 and "nothing" in r["note"]
