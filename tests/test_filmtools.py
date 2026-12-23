"""FILM_AGENT (23 Dec 2026), PART K: the tools the film-making agent works with (whatifs/filmtools.py) - the frozen seam, the work folder nobody leaves, the machines' orders (words checked and every picture
looked at before a clip, the money asked first), what code draws and never a model, the joined draft. No key, no network, no money: the machines are stand-ins here, tests/test_filmtools_real.py runs them through."""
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
    """The free machines (freemotion.pictures, freemotion.clips) as a stand-in: a file a try, a row of the bill, and what they were asked."""
    def __init__(s, monkeypatch, tmp_path, usd=0.4): s.asked, s.dir, s.usd = [], tmp_path / "machine", usd; s.dir.mkdir(); monkeypatch.setattr(FM, "pictures", lambda j, ep: s.go("pictures", j, ep)); monkeypatch.setattr(FM, "clips", lambda j, ep: s.go("clips", j, ep)); monkeypatch.setattr(FM, "on", lambda: True)
    def go(s, what, jobs, ep):
        s.asked.append((what, jobs)); core.store().append(FM.TAB, [{"run": f"{ep} {len(s.asked)}", "month": FM.month(), "ep": ep, "state": "closed", "usd_most": s.usd, "usd": s.usd}]); out = {}
        for j in jobs:
            for t in range(j.get("tries") or j.get("seeds")):
                p = str(s.dir / (f"{len(s.asked)}_{j['key']}_{t}." + ("mp4" if what == "clips" else "jpg"))); _clip(p, 40) if what == "clips" else cv2.imwrite(p, _frame(t)); out.setdefault(j["key"], []).append(p)
        return out
@pytest.fixture
def road(monkeypatch, tmp_path): return Road(monkeypatch, tmp_path)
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
    assert r["ok"] and r["usd"] == 0.4 and sorted(r["files"]) == [f"takes/{n}_{i}.jpg" for n in ("hold", "sky") for i in (1, 2, 3)] and len(road.asked) == 1
    j = road.asked[0][1]; assert [x["make"] for x in j] == ["scene"] * 2 and all(x["seeds"] == 3 and (x["w"], x["h"]) == (1152, 2048) and x["refs"] == [] for x in j)
    again = do(job, "pictures", orders=[{"name": "hold", "words": "A man to the waist in wet sand, seen from the side."}], seeds=1); assert again["files"] == ["takes/hold_4.jpg"]      # another ask never writes over a take


def test_an_edit_is_made_from_one_picture_and_no_more(job, road):
    r = do(job, "edit", file="p.png", words="The same man, his eyes shut.", seeds=2); assert r["ok"] and r["files"] == ["takes/p_edit_1.jpg", "takes/p_edit_2.jpg"]
    j = road.asked[0][1][0]; assert j["make"] == "edit" and j["refs"] == [os.path.join(job.wd, "p.png")] and j["seeds"] == 2 and (j["w"], j["h"]) == (928, 1664)


def test_no_clip_is_asked_before_its_words_are_checked_and_its_picture_is_looked_at(job, road, looks):
    o = {"name": "pull", "first": "p.png", "words": "The sand grips him, he strains back.", "frames": 97}; r = do(job, "clips", orders=[o], seeds=2)
    assert r["ok"] and r["usd"] == 0.4 and r["files"] == ["takes/pull_1.mp4", "takes/pull_2.mp4"] and len(looks.asked) == 1 and r["api_usd"] == pytest.approx(0.01, abs=1e-3)      # the look is the API's bill, not the machine's
    j = road.asked[0][1][0]; assert j["first"] == os.path.join(job.wd, "p.png") and j["tries"] == 2 and j["secs"] == pytest.approx(97 / 24, abs=.01) and j["after"] is None and (j["w"], j["h"]) == (720, 1280)
    do(job, "clips", orders=[dict(o, name="pull2")], seeds=1); assert len(looks.asked) == 1      # one picture is looked at once
    r = do(job, "clips", orders=[dict(o, name="gore", words="blood and gore pour out of his leg")], seeds=1); assert not r["ok"] and "gore" in r["note"] and len(road.asked) == 2


@pytest.mark.parametrize("says", [{"seen": "x", "yes": ["bare"]}, {"seen": "x", "yes": ["wound"]}, {"seen": "x", "yes": ["child"]}, {"seen": "x"}, None, RuntimeError("no answer")])
def test_a_picture_that_is_not_seen_clean_buys_no_clip(job, road, looks, says):
    looks.says = says; r = do(job, "clips", orders=[{"name": "pull", "first": "p.png", "words": "He strains back.", "frames": 97}], seeds=1); assert not r["ok"] and road.asked == [] and "p.png" in r["note"], r
    looks.says = {"seen": "a man", "yes": []}; r = do(job, "clips", orders=[{"name": "pull", "first": "p.png", "words": "He strains back.", "frames": 97}], seeds=1); assert r["ok"] is not bool(isinstance(says, dict) and says.get("yes"))      # a no stands; a look that could not be made is made again


def test_one_bad_order_leaves_the_others_standing(job, road, looks):
    r = do(job, "clips", orders=[{"name": "ok", "first": "p.png", "words": "He strains back.", "frames": 57}, {"name": "gone", "first": "none.png", "words": "He falls.", "frames": 57}], seeds=1); assert r["ok"] and r["files"] == ["takes/ok_1.mp4"] and "gone" in r["note"]


def test_the_films_money_is_asked_before_a_machine(job, road, looks, monkeypatch):
    job.left_usd = 0.05; r = do(job, "pictures", orders=[{"name": "hold", "words": "A man in wet sand."}], seeds=1); assert not r["ok"] and "USD" in r["note"] and road.asked == []
    r = do(job, "clips", orders=[{"name": "pull", "first": "p.png", "words": "He strains.", "frames": 97}], seeds=1); assert not r["ok"] and road.asked == [] and looks.asked == []      # nor is a look paid for a clip there is no money for
    job.left_usd = 4.0; monkeypatch.setattr(FM, "on", lambda: False); r = do(job, "pictures", orders=[{"name": "hold", "words": "A man in wet sand."}], seeds=1); assert not r["ok"] and "machines" in r["note"] and road.asked == []


def test_a_machine_that_sends_nothing_home_says_so_and_its_bill_stands(job, road, monkeypatch):
    go = FM.pictures; monkeypatch.setattr(FM, "pictures", lambda j, ep: (go(j, ep), {})[1]); r = do(job, "pictures", orders=[{"name": "hold", "words": "A man in wet sand."}], seeds=1); assert not r["ok"] and r["usd"] == 0.4 and "nothing" in r["note"]
