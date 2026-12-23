"""FILM_AGENT (23 Dec 2026), PART K: the tools the film-making agent works with (whatifs/filmtools.py) - the frozen seam, the work folder nobody leaves, the machines' orders (words checked and every picture
looked at before a clip, one film's machines kept up between its asks), what code draws and never a model, the joined draft. No key, no network, no money: the machines are stand-ins here, tests/test_filmtools_real.py runs them through."""
import json, os, subprocess, types
import cv2, numpy as np, pytest, soundfile as sf
from whatifs import core, filmtools as T, freemotion as FM, models as M

NAMES = "pictures edit clips sharpen sheet look check measure mark fall rise dark dye black_clock shake crop strain layer caption sound join".split()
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
    assert len(json.dumps([{"name": n, "description": t["say"], "input_schema": t["schema"]} for n, t in T.TOOLS.items()])) < 20000      # it is sent with every call of the agent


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


# ------------------------------------------------------------------ the close look and the flag on a picture (BRIEFS/FILM_AGENT_BUILD.md, added 23 Dec 07:56)
def test_a_close_look_shows_one_moment_and_one_part_as_large_as_it_can_be_read(job):
    r = do(job, "look", file="a.mp4", crop=[0.2, 0.2, 0.7, 0.4], frames=4, **{"from": 0.5, "to": 1.5}); assert r["ok"], r; im = cv2.imread(os.path.join(job.wd, r["files"][0])); assert len(r["files"]) == 1 and max(im.shape[:2]) == T.SHEET_SIDE
    assert all(x in r["note"] for x in ("a.mp4", "0.5", "1.5", "4 stills", "0.2, 0.2, 0.7, 0.4")), r["note"]
    skin_ = lambda m: float((np.abs(m.astype(int) - np.array(SKIN)).max(2) < 26).mean()); whole = cv2.imread(os.path.join(job.wd, do(job, "look", file="a.mp4", frames=4)["files"][0])); assert skin_(im) > 2 * skin_(whole) > 0      # his face fills it, not the beach


@pytest.mark.parametrize("k,why", [({"from": 1.5, "to": 0.5}, "from"), ({"from": 9}, "2.0 s"), ({"crop": [0.5, 0.5, 0.5, 0.9]}, "box")])
def test_a_close_look_at_nothing_says_so(job, k, why): r = do(job, "look", file="a.mp4", **k); assert not r["ok"] and why in r["note"] and not r["files"], r


def test_a_close_look_at_a_picture_and_a_sheet_of_one_picture_are_shown_at_full_size(job):
    cv2.imwrite(os.path.join(job.wd, "big.png"), cv2.resize(_frame(), (1152, 2048)))
    for r in (do(job, "look", file="big.png", crop=[0, 0, 1, 1]), do(job, "sheet", files=["big.png"])): assert r["ok"] and max(cv2.imread(os.path.join(job.wd, r["files"][0])).shape[:2]) == T.SHEET_SIDE, r


def test_the_whole_film_is_looked_at_without_holding_all_its_frames(job, monkeypatch):
    """Thirty seconds of finished film are 900 frames, over 5 GB when they are all held at once: more than its machine has to spare."""
    from whatifs import takes as TK
    want = [do(job, t, **k) for t, k in (("look", {"file": "a.mp4", "from": 0.5, "frames": 3}), ("sheet", {"files": ["a.mp4", "a.mp4"]}), ("measure", {"file": "a.mp4"}))]; first = [cv2.imread(os.path.join(job.wd, r["files"][0])) for r in want[:2]]
    all_ = lambda *a: pytest.fail("every frame was held"); monkeypatch.setattr(T, "read", all_); monkeypatch.setattr(TK, "_read", all_); held = []; from whatifs import takepick as TP; monkeypatch.setattr(TP, "_face", lambda f: held.append(f.shape))
    r = do(job, "look", file="a.mp4", frames=3, **{"from": 0.5}); s = do(job, "sheet", files=["a.mp4", "a.mp4"]); m = do(job, "measure", file="a.mp4"); assert r["ok"] and s["ok"] and m["ok"] and len(held) >= 12 and m["note"].split(";")[0] == want[2]["note"].split(";")[0] and "2.0 s, 48 frames, 24 a second, 180 x 320" in m["note"], (r, s, m)
    for a, x in zip(first, (r, s)): assert np.abs(cv2.imread(os.path.join(job.wd, x["files"][0])).astype(int) - a).mean() < 0.5          # the same picture as before


def test_a_clip_whose_header_does_not_say_how_long_it_is_is_counted(job):
    """A stream written without its length would else be read as one single frame, and nobody told."""
    from whatifs import takes as TK
    p = os.path.join(job.wd, "s.webm")
    with open(p, "wb") as f: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(job.wd, "a.mp4"), "-an", "-c:v", "libvpx", "-f", "webm", "pipe:1"], stdout=f, check=True)
    got, n, fps = TK.few(p, lambda n, f: [0, n // 2, n - 1]); assert (n, fps, [x for x, _g in got]) == (48, 24.0, [0, 24, 47]) and np.abs(got[0][1].astype(int) - got[2][1]).mean() > 1


CHECKED = {k: {"evidence": f"{k} looked at", "verdict": "pass"} for k in ("first_sight", "body", "foreign", "direction", "paint", "man")}
def test_the_flag_names_what_it_saw_and_never_decides(job, looks, monkeypatch):
    shown = []; ask = M.ask_watch; monkeypatch.setattr(M, "ask_watch", lambda role, system, prompt, views, **k: shown.append((role, prompt, cv2.imread(views[0]["frames"][0]).shape)) or ask(role, system, prompt, views, **k))
    looks.says = dict(CHECKED, body={"evidence": "his left hand, low left: six fingers", "verdict": "fail"}, man={"evidence": "his face is turned away", "verdict": "cannot_tell"}); r = do(job, "check", picture="p.png", order="A man buried to the waist in wet sand, dark blue jumper.")
    assert r["ok"] and "body" in r["note"] and "six fingers" in r["note"] and "cannot tell: man" in r["note"] and "paint" not in r["note"] and r["api_usd"] > 0 and r["usd"] == 0.0, r
    role, prompt, size = shown[0]; assert M.CHAINS[M.ROUTES[role][0]][0] == ("c", "sonnet") and "buried to the waist" in prompt and "What if you step in quicksand?" in prompt and not any(x in prompt for x in ("{FILM}", "{WISH}", "{MAN}", "{CLOTHES}", "{OTHERS}", "{KEYS}")) and max(size[:2]) <= T.SHEET_SIDE
    assert all(f'"{k}"' in prompt and f"\n{k}: " in prompt for k in CHECKED), prompt; again = do(job, "check", picture="p.png", order="A man buried to the waist in wet sand, dark blue jumper."); assert again["note"] == r["note"] and again["api_usd"] == 0 and len(shown) == 1      # the same question is not paid for twice
    looks.says = CHECKED; r = do(job, "check", picture="p.png", order="A man in sand."); assert r["ok"] and "nothing" in r["note"] and "15 of 19" in r["note"], r


@pytest.mark.parametrize("face", [None, (110, 110, 110, 150)])
def test_the_fresh_eye_gets_his_parts_larger_than_the_whole_picture_shows_them(monkeypatch, face):
    from whatifs import takepick as TP
    monkeypatch.setattr(TP, "_face", lambda f: (face, None) if face else None); im = T._enlarged(cv2.resize(_frame(), (1152, 2048))); assert max(im.shape[:2]) == T.SHEET_SIDE
    st = cv2.connectedComponentsWithStats((np.abs(im.astype(int) - np.array(SKIN)).max(2) < 26).astype(np.uint8))[2][1:]; a, b = sorted(st.tolist(), key=lambda x: -x[4])[:2]; assert a[2] > 1.5 * b[2] and a[0] > b[0] + b[2], (a, b)      # the largest patch of skin is his face enlarged, beside the whole


def test_the_flag_is_for_pictures_alone_and_a_look_that_fails_stops_nothing(job, looks):
    r = do(job, "check", picture="a.mp4", order="He sinks."); assert not r["ok"] and ".png" in r["note"] and looks.asked == []
    for says in (RuntimeError("nobody"), {"seen": "odd"}): looks.says = says; r = do(job, "check", picture="p.png", order="He sinks."); assert not r["ok"] and "go on without it" in r["note"], r
    looks.says = {"seen": "a man in sand", "yes": []}; assert T.seen(job, {"api_usd": 0.0}, os.path.join(job.wd, "p.png")) == ""      # the look that may stop a clip is another one and does not read the flag


def test_the_question_is_the_one_that_was_measured():
    import hashlib
    with open(T.QUESTION, "rb") as f: b = f.read()
    assert hashlib.sha256(b).hexdigest() == T.QUESTION_IS and b.decode("ascii") and b"\r" not in b
