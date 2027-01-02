"""WHO HOLDS A PAINTING BESIDE WHAT IT SHOULD BE (1 Jan 2027): the people's sheets beside every scene while it can still be painted, a changed picture beside its source at full size. Offline, made-up stories only."""
import copy, json, os, re

import cv2, numpy as np, pytest

from whatifs import beside as BS, earlylook as EL, flowplan as FP, lookfirst as LF, paintalive as PA, paintbuy as PB, paintfilm as PF, paintletters as LT
from tests import test_flowplan_30dec as TF, test_madegood_30dec as MG

NORA = {"who": "Nora", "looks": "tall woman with long black hair, in a closed long red coat", "at": "on the left, at the wheel", "near": True}
TIM = {"who": "Tim", "looks": "small boy with short brown hair, in a green jumper", "at": "on the right, at the lever", "near": True}
OTHER = {"who": "Ada", "looks": "old woman with white hair, in a grey shawl", "at": "on the left, at the wheel", "near": True}
BEARD = {"who": "stranger", "looks": "broad man with a black beard, in a blue coat", "at": "on the left, at the wheel", "near": True}


class Sees(MG.Eye):
    """MG's eyes, and the one who says who is in each painting: wrong = {scene: what its answer differs in}; changed = what is said of the places our cleaning changed."""
    def __init__(self, wrong=None, changed=None, moment=None, **k): super().__init__(**k); self.wrong, self.changed, self.moment = wrong or {}, changed, moment
    def __call__(self, system, prompt, images, episode=None, **k):
        if "animation director" in system:
            rows = [json.loads(x) for x in prompt[prompt.rindex("\nSCENES\n") + 8:].splitlines() if x.startswith("{")]; self.asked.append(("people", prompt, len(images)))
            return {"rows": [{"n": r["n"], "light": "a wheel room in evening light", "people": [dict(NORA), dict(TIM)], "crowd": "", "missing": [], "acts": 1, "deed": "throws the whole weight against the wheel", **self.wrong.get(int(re.search(r"Scene (\d+)", r["painted"])[1]), {})} for r in rows]}
        if "compare places" in system: self.asked.append(("places", prompt, len(images))); return self.changed or {}
        if "MOMENT SHEET CHECK" in prompt and self.moment: self.asked.append(("moment", prompt, len(images))); return self.moment(prompt, len(images))
        got = super().__call__(system, prompt, images, episode, **k)
        return {**got, **(self.changed or {})} if "CHANGED PLACES" in prompt and isinstance(got, dict) else got


def film(tmp_path, monkeypatch, setting, eye, lines=TF.LINES[:4]): setting("LOOK_FIRST_ON", "TRUE"); return MG.flowing(tmp_path, monkeypatch, setting, eye, lines=lines)      # five scenes; a longer one only where the list must be long


# ------------------------------------------------------------------ the wrong person, while he can still be painted
def test_a_wrong_person_is_painted_anew_before_any_movement_and_the_right_ones_stay(tmp_path, monkeypatch, setting):
    eye = Sees({2: {"people": [OTHER, TIM], "missing": ["Nora"]}, 4: {"people": [BEARD, TIM]}, 5: {"people": [NORA], "missing": ["Tim"]}}, better="A"); p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, eye, MG.MANY)
    script["painted"]["flow"]["people"].append({"name": "Ada", "called": "the round-headed old woman in the grey shawl", "look": "white hair", "clothes": "a grey shawl"}); was = MG.paintings(script); assert len(was) >= 8
    EL.step(p, script, v, wd); now = MG.paintings(script)
    assert [n for n in was if now[n] != was[n]] == [2, 4, 5] and len(bought) == 1 and not script["painted"].get("alive"), "the three, on one sheet, although the comparison would have kept every first painting"
    q = eye.of("people"); assert all("SHEETS OF ITS PEOPLE" in x[1] for x in q) and [x[2] for x in q] == [-(-min(LF.LOT, len(was) - a) // LF.PER_SHEET) + 1 for a in range(0, len(was), LF.LOT)]      # the sheet of the people lies beside them
    assert set(script["painted"]["early"]["people"]) == {"2", "4", "5"} and "Seen large and clear in it: Nora, Tim." in bought[0]["text"] and not script["painted"]["early"].get("unjudged_people")


def test_the_movement_pays_no_second_look_for_a_painting_that_stands(tmp_path, monkeypatch, setting):
    from tests.test_lookfirst_31dec import Desk, row
    eye = Sees({3: {"people": [BEARD, TIM]}}); p, script, v, wd, _b = film(tmp_path, monkeypatch, setting, eye); EL.step(p, script, v, wd)
    monkeypatch.setattr(PA, "_large", lambda path: True); monkeypatch.setattr(PA, "read", lambda path, pics=PA.PICS: ("", 4.5, .1, [np.zeros((144, 256, 3), np.uint8)] * pics)); setting("PAINT_GREAT_CLIPS", "0")
    os.rename(os.path.join(wd, LF.FILE), os.path.join(wd, "gone.json")); EL.step(p, script, v, wd); assert os.path.isfile(os.path.join(wd, LF.FILE)), "another machine: what was seen comes down"
    desk = Desk(wd); known = PA.order(p, script, wd, desk.take, desk.ask, room=50.0)
    assert known["views"] and [re.search(r"Scene (\d+)", r["painted"])[1] for rows in desk.asked for r in rows] == ["3"], "only the one painted anew is looked at again"


def test_so_many_wrong_ones_are_not_believed(tmp_path, monkeypatch, setting):
    eye = Sees({n: {"people": [BEARD]} for n in range(1, 8)}); p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, eye); EL.step(p, script, v, wd); assert not bought


def test_a_blind_look_is_written_down(tmp_path, monkeypatch, setting):      # a film of its own: what was seen in one of the same id comes down from Drive
    eye = Sees({n: {"people": [{"who": "x"}]} for n in range(1, 4)}); p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, eye); EL.step(p, script, v, wd)
    assert not bought and script["painted"]["early"]["unjudged_people"] == 3


def test_a_borrowed_painting_goes_to_the_head_of_the_list_a_nose_is_a_note_and_never_more_than_one_sheet_more(tmp_path, monkeypatch, setting):
    eye = Sees(weak=[1, 2, 3, 6, 7, 8], better="B"); p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, eye, MG.MANY); painted = script["painted"]
    s = painted["shots"][3]; s["flow"]["lent"] = 3; s["flow"]["closer"] = [.5, .4, 1.3]; s["layers"] = copy.deepcopy(painted["shots"][2]["layers"]); next(f for sh in painted["sheets"] for f in sh["fields"] if f["name"] == FP.field(5))["nose"] = True
    EL.step(p, script, v, wd); assert p["early"]["weak"][0]["n"] == 4 and [x.get("fact") for x in p["early"]["weak"]] == ["lent"] + [None] * 6 and 5 not in [x["n"] for x in p["early"]["weak"]] and len(bought) == 2      # K83: a head with a nose buys no second painting
    assert painted["shots"][3]["layers"][0]["place"].startswith("early_") and not {"lent", "closer"} & set(painted["shots"][3]["flow"]) and EL.AGAIN_MOST == 4 * (-(-EL.WEAK_MOST // 4) + 1)


def test_a_paid_second_painting_that_tells_it_better_is_used(tmp_path, monkeypatch, setting):
    for better in "BA":
        d = tmp_path / better; d.mkdir(); eye = Sees(better=better if better == "B" else lambda k: "A" if k == 1 else "B");      # 1 Jan 2027: a first painting that wins is shown once more with the sides changed, and wins there too
        p, script, v, wd, bought = film(d, monkeypatch, setting, eye); painted = script["painted"]; f = painted["fields"]
        for x in [x for x in f if x.endswith("_b")]: f.pop(x)
        f["flow_s002_b"] = copy.deepcopy(f["flow_s003"]); EL.step(p, script, v, wd)
        assert not bought and len(eye.of("compare")) == (1 if better == "B" else 2) and MG.paintings(script)[2] == ("flow_s002_b" if better == "B" else "flow_s002") and painted["early"]["taken"] == ([2] if better == "B" else [])


def test_the_painters_eye_holds_every_field_beside_the_peoples_sheets_and_the_upright_one_beside_the_wide(tmp_path, setting):
    setting("PAINTED_ON", "TRUE")
    def pic(name, grey): cv2.imwrite(str(tmp_path / name), np.full((90, 160, 3), grey, np.uint8)); return str(tmp_path / name)
    files = [pic(f"f{k}.png", 50 * k) for k in range(4)]; seen = []; sheet = {"kind": "place", "moment": True, "flow": "tall", "beings": ["Nora"], "looks": {"Nora": "tall"}, "refs": [("", pic("cast.png", 9))], "beside": [files[0], None, files[2], None], "fields": [{"name": f"up_s00{k}", "deed": "she runs"} for k in range(4)]}
    look = lambda system, prompt, images, episode=None: seen.append((prompt, len(images))) or {"ok": True, "fault": "", "wrong": [False, True, False, False], "faces": [[[.5, .5]]] * 4, "drawn": [True, True, False, True]}
    assert PB._check_moment(files, sheet, look, "x")[0] is True and sheet["_wrong"] == [1] and [bool(f.get("nose")) for f in sheet["fields"]] == [False, False, True, False]
    assert seen[0][1] == 6 and "SHEETS OF ITS PEOPLE" in seen[0][0] and "SOMEBODY ELSE" in seen[0][0] and "WIDE film" in seen[0][0] and "THE FIELDS are the last 4 pictures" in seen[0][0]
    PB._check_moment(files, {**sheet, "flow": "cast"}, look, "x"); assert seen[1][1] == 4 and "SHEETS OF ITS PEOPLE" not in seen[1][0]


def test_an_upright_painting_with_the_wrong_people_is_painted_once_more_and_no_third_time(tmp_path, monkeypatch, setting):
    def moment(prompt, pics): return {"ok": True, "fault": "", "faces": [[[.5, .4]]] * 4, "wrong": [True, False, False, False] if "WIDE film" in prompt else [False] * 4}
    eye = Sees(moment=moment); p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, eye); S_ = script["painted"]["shots"]; kept, sp = [], {"ep": "SHFLOW"}
    mk = lambda at: {"w": 1080, "h": 1920, "fps": 30, "secs": S_[at]["secs"], "at": at, "trim": {"skip": 0.0, "whole": S_[at]["secs"]}, "layers": [{"pic": "wide.png"}]}
    go = lambda: FP.short("FLOWFILM", script, sp, [mk(k) for k in range(4)], wd, [], lambda: kept.append(1), lambda inr: True)[0]
    got = go(); assert len(bought) == 2 and all(m[2] == 6 for m in eye.of("moment")) and "Scene 1." in bought[1]["text"] and "Scene 2." not in bought[1]["text"] and all("up_" in x["layers"][0]["pic"] or "wide" in x["layers"][0]["pic"] for x in got)
    assert "wide.png" not in json.dumps(got), "its second painting, on another field of the sheet, serves"; go(); assert len(bought) == 2


# ------------------------------------------------------------------ the changed picture beside its source
def painting(seed=3, size=(540, 960)):
    """Something painted: soft bodies, ink lines and brush grain."""
    rng = np.random.default_rng(seed); h, w = size; im = cv2.resize(rng.integers(30, 190, (7, 12, 3), np.uint8), (w, h), interpolation=cv2.INTER_CUBIC); im = np.clip(im + cv2.GaussianBlur(rng.normal(0, 60, (h, w)).astype(np.float32), (0, 0), 1.2)[..., None], 0, 255).astype(np.uint8)
    for k in range(6): cv2.ellipse(im, (int(w * (k + .5) / 6), h // 2), (w // 14, h // 4), 20 * k, 0, 360, (12, 10, 14), 4, cv2.LINE_AA)
    return im


def tiles(im):
    """The stone fist: flat tiles with dark seams where a body was painted."""
    out = im.copy(); h, w = im.shape[:2]
    for y in range(h // 4, 3 * h // 4, h // 8):
        for x in range(w // 4, 3 * w // 4, w // 8): cv2.rectangle(out, (x, y), (x + w // 8, y + h // 8), (150, 90, 30), -1); cv2.rectangle(out, (x, y), (x + w // 8, y + h // 8), (20, 12, 8), 5)
    return out


def laid(tmp_path, a, b): src, final = str(tmp_path / "raw.png"), str(tmp_path / "f.png"); cv2.imwrite(src, a); assert BS.keep(src, final); cv2.imwrite(final, b); return final, BS.source_name(final)


def test_tiles_a_smear_and_a_pale_spot_are_found_and_a_clean_enlargement_is_not(tmp_path):
    a = painting(); big = cv2.resize(a, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC); sharp = np.clip(1.5 * big.astype(np.float32) - .5 * cv2.GaussianBlur(big, (0, 0), 2), 0, 255).astype(np.uint8)
    assert BS.spots(*laid(tmp_path, a, sharp)) == [], "sharper and finer is no other material"
    smear = a.copy(); smear[200:300, 300:520] = cv2.blur(smear[200:300, 300:301], (1, 9)).repeat(220, axis=1); pale = a.copy(); cv2.ellipse(pale, (600, 380), (70, 50), 0, 0, 360, (215, 210, 200), -1); pale = np.where(np.any(pale != a, axis=2, keepdims=True), cv2.GaussianBlur(pale, (0, 0), 9), a)
    for b, (x, y) in ((tiles(a), (.5, .5)), (smear, (.43, .46)), (pale, (.62, .7))):
        at = BS.spots(*laid(tmp_path, a, b)); assert at and abs(at[0][0] - x) < .28 and abs(at[0][1] - y) < .28 and at[0][2] >= BS.FLOOR, at
    im = BS.piece(*laid(tmp_path, a, tiles(big)), [.5, .5]); assert im.shape == (BS.PIECE + 36, 2 * BS.PIECE + 16, 3)      # cut out at the size of the film, not the whole made small


def test_the_source_comes_back_only_where_it_was_spoiled_and_whole_where_much_was(tmp_path):
    a = painting(); smear = a.copy(); smear[200:300, 300:520] = 255; other = smear.copy(); other[20:60, 20:60] = 0
    final, src = laid(tmp_path, a, other); assert BS.back(final, src, [.43, .46]); now = cv2.imread(final)
    assert np.abs(now[200:300, 300:520].astype(int) - a[200:300, 300:520]).mean() < 3 and (now[25:55, 25:55] == 0).all(), "a place nobody refused stays as it is"
    final, src = laid(tmp_path, a, tiles(np.uint8(np.clip(a.astype(int) + 60, 0, 255)))); BS.back(final, src, [.5, .5]); assert np.abs(cv2.imread(final).astype(int) - a).mean() < 2


def spoiled(script, wd, n=2):
    """Scene n's painting as our own cleaning might have left it: its source kept beside it, the places noted as paintbuy notes them."""
    f = FP.field(n); path = os.path.join(wd, script["painted"]["fields"][f]["pic"]); a = painting(); cv2.imwrite(path, a); BS.keep(path, path); cv2.imwrite(path, tiles(a)); x = next(x for sh in script["painted"]["sheets"] for x in sh["fields"] if x["name"] == f)
    x["changed"] = BS.spots(path, BS.source_name(path)); return path, a


@pytest.mark.parametrize("says", ["no", "yes", "nothing"])
def test_the_early_look_lays_the_painters_picture_back_on_a_no_alone(tmp_path, monkeypatch, setting, says):
    changed = {"no": {"changed": [{"c": 1, "same": False}]}, "yes": {"changed": [{"c": 1, "same": True}, {"c": "c2", "same": True}]}, "nothing": None}[says]; eye = Sees(changed=changed, strongest=4); p, script, v, wd, bought = film(tmp_path, monkeypatch, setting, eye); path, a = spoiled(script, wd); was = cv2.imread(path)
    plain = eye.of("early"); EL.step(p, script, v, wd); q = eye.of("early")[len(plain):]; now = cv2.imread(path); early = script["painted"]["early"]
    assert len(q) == 1 and "CHANGED PLACES" in q[0][1] and q[0][2] >= 2 and not bought
    if says == "no": assert np.abs(now.astype(int) - a).mean() < 3 and early["laid_back"] == [FP.field(2)]
    else: assert (now == was).all() and "laid_back" not in early and bool(early.get("unjudged_places")) == (says == "nothing")


def test_the_buyer_keeps_a_source_only_where_something_changed_and_judges_an_upright_one_itself(tmp_path, monkeypatch):
    from whatifs import skins as SK
    kept = []; monkeypatch.setattr(SK, "_keep", lambda name, path: kept.append(name)); a = painting()
    def go(flow, b, answer=None):
        final, src = laid(tmp_path, a, b); sheet = {"flow": flow, "fields": [{"name": "x", "changed": "old"}]}; PB._changed(sheet, [{"name": "x", "file": final}], "E", "s", lambda *q, **k: answer); return sheet["fields"][0].get("changed"), os.path.isfile(src), cv2.imread(final)
    assert go("wide", a)[:2] == (None, False) and not kept
    at, there, _im = go("wide", tiles(a)); assert at and there and kept == ["f.src.jpg"]
    assert np.abs(go("tall", tiles(a), {"changed": [{"c": 1, "same": False}]})[2].astype(int) - a).mean() < 3
    at, there, im = go("tall", tiles(a), {}); assert (im == tiles(a)).all() and not at and not there


def test_every_scene_sheet_is_cut_with_its_source_beside_it(tmp_path, monkeypatch):
    seen = []; monkeypatch.setattr(BS, "keep", lambda raw, final: seen.append((cv2.imread(raw).shape, final))); monkeypatch.setattr(PB, "_enlarge", lambda raw, ep="", do=True: cv2.imwrite(raw, np.zeros((9, 9, 3), np.uint8)) and raw)
    big = str(tmp_path / "sheet.png"); cv2.imwrite(big, np.vstack([np.hstack([painting(1), painting(2)]), np.hstack([painting(4), painting(5)])])); sheet = {"id": "flow_01", "kind": "place", "moment": True, "flow": "wide", "layout": "grid", "ground": "none", "fields": [{"name": f"flow_s00{k}"} for k in range(4)]}
    PB.cut(big, sheet, str(tmp_path), fid="E"); assert len(seen) == 4 and all(s[0] > 400 for s, _f in seen), "before the enlarger writes over it"
    PB.cut(big, {**sheet, "flow": "cast"}, str(tmp_path), fid="E"); assert len(seen) == 4


def test_what_the_two_mends_cost_a_film_stays_under_their_figures(setting):
    from whatifs import storyrun as STR
    one = PB.sheet_inr() + STR.look_inr(); assert one * (EL.AGAIN_MOST // 4 - -(-EL.WEAK_MOST // 4)) + EL.inr("", "", 2) - EL.inr("", "", 1) <= 25
    q = lambda n, t="": EL.inr(EL.SYSTEM, EL.ASK + t, n); assert q(2 + BS.MOST, BS.ASK) - q(2) <= 3


# ------------------------------------------------------------------ the people's sheet painted twice and faulty twice: the better one stays
def made(k):
    from PIL import Image
    return Image.fromarray(np.random.default_rng(k).integers(40, 215, (27, 48, 3), np.uint8)).resize((1376, 768), Image.BICUBIC)


def people_twice(tmp_path, better, love=False, room=True, faulty=(1, 2)):
    """The people's sheet bought by sheet_ready, each painting its own picture (made(1), made(2)); better = the one an eye would keep. -> (its record, the sheet, the questions, the folder)."""
    import base64, io
    from PIL import Image
    sheet = {"id": "flow_cast_1", "kind": "place", "moment": True, "flow": "cast", "of": "the people", "layout": "grid", "ground": "none", "look": FP.LOOK, "beings": ["Nora"], "looks": {"Nora": "tall, long black hair"}, "text": "four pictures of Nora",
             "fields": [{"name": f"cast_{k}", "text": "Nora"} for k in range(4)], **({"grown": ["Nora"]} if love else {})}
    bought, asked = [], []; wd = str(tmp_path / "wd"); os.makedirs(wd, exist_ok=True)
    def buy(kind, text, ep, path, refs=(), **k): bought.append(text); made(len(bought)).save(path); return path
    def look(system, prompt, images, episode=None, **k):
        if "SHEETS A AND B" in prompt:
            far = [float(np.abs(np.asarray(Image.open(io.BytesIO(base64.b64decode(b))).convert("RGB").resize((48, 27)), float) - np.asarray(made(better or 1).resize((48, 27)), float)).mean()) for _m, b in images]; at = int(np.argmin(far)); asked.append((prompt, len(images), min(far)))
            return {"better": "AB"[at], "wrong": {"AB"[at]: "the left hand has six fingers", "AB"[1 - at]: "her hair is white"}} if better else {"better": "both"}
        no = len(bought) in faulty; return {"ok": not no, "fault": "her hair is wrong" if no else "", "faces": [[[.5, .4]]] * 4, "wrong": [no] * 4, "drawn": [True] * 4, "child": [False] * 4}
    rec = PB.sheet_ready("PEOPLE", sheet, wd, buy=buy, look=look, pays=lambda inr: room or len(bought) < 2 or inr > 5); return rec, sheet, asked, wd, bought


def same_picture(path, k):
    from PIL import Image
    with Image.open(path) as im: return float(np.abs(np.asarray(im.convert("RGB"), float) - np.asarray(made(k), float)).mean()) < 1


@pytest.fixture
def clean_store():
    from whatifs import publish as PUB
    for n in os.listdir(PUB._fake_drive()):
        if n.startswith("paint"): os.remove(os.path.join(PUB._fake_drive(), n))


@pytest.mark.parametrize("better", [1, 2, None])
def test_of_two_faulty_sheets_of_the_people_the_better_one_stays_and_its_fault_is_told_to_the_painters_eye(tmp_path, setting, clean_store, better):
    for k, x in {"PAINTED_ON": "TRUE", "PICTURE_HALF_PRICE_ON": "FALSE"}.items(): setting(k, x)
    rec, sheet, asked, wd, bought = people_twice(tmp_path, better); kept = better or 2
    assert rec["ready"] and len(bought) == 2 and len(asked) == 1 and asked[0][1] == 2 and "first painting" not in asked[0][0] and "second painting" not in asked[0][0] and same_picture(rec["sheet_file"], kept) and len(rec["fields"]) == 4
    os.rename(rec["sheet_file"], rec["sheet_file"] + ".gone"); still = "the left hand has six fingers" if better else "her hair is wrong"
    got = FP.refs("PEOPLE", wd, {"beings": ["Nora"]}, [dict(sheet, ready=True, kept=rec["kept"])]); assert len(got) == 1 and same_picture(got[0][1], kept), "another machine brings the same one down"
    _pics, said = PB._beside({"flow": "wide", "refs": [("", got[0][1])], "fields": []}, wd); assert f"KNOWN TO BE WRONG in these sheets themselves: {still}." in said


def test_nobody_is_asked_about_a_sound_sheet_or_without_room_and_love_never_goes_back_to_the_first(tmp_path, setting, clean_store):
    for k, x in {"PAINTED_ON": "TRUE", "PICTURE_HALF_PRICE_ON": "FALSE"}.items(): setting(k, x)
    for name, k in (("sound", {"faulty": (1,)}), ("poor", {"room": False}), ("love", {"love": True})):
        d = tmp_path / name; d.mkdir(); clean = __import__("whatifs.publish", fromlist=["x"])._fake_drive(); [os.remove(os.path.join(clean, n)) for n in os.listdir(clean) if n.startswith("paint")]
        rec, sheet, asked, _wd, bought = people_twice(d, 1, **k); assert len(bought) == 2 and not asked and (not rec["ready"] or same_picture(rec["sheet_file"], 2)), name
        if name == "sound": assert rec["ready"] and not any(f.get("still") for f in sheet["fields"])
