"""24 Dec 2026, THE CHECKER OF A STORY'S PICTURES AND CLIPS (SHOES, the first real film): five of its seven "faults" were none, two of those stopped the film, the one that mattered (the orange sock was missing) was not seen, and the clips that
were paid were thrown away. Stand-in makers and an offline seller only: no key, no network, no money."""
import io, json, os, zipfile
import pytest
from PIL import Image
from whatifs import models as M, publish as PUB, sellers as SL, shorts2 as SH, storypics as SP, storyrun as STR, storyshort as ST
from tests import test_story_pics as TP, test_story_run as TR
from tests.test_story_pics import Maker, bad, eye, fine, first      # noqa: F401 - fixture
from tests.test_shoes_24dec import tale
from tests.test_story_run import quick, road      # noqa: F401 - fixture

ONE, SURE = "You look for faults in one", "Is it really broken"

@pytest.fixture
def looks(monkeypatch):
    """What the two looks say: looks.first = {shot: [an answer for each try of its clip]} (whole when not named), looks.pics the same for pictures, looks.second = the answer of the second look; looks.asked = [(which, prompt, the pictures' sizes)]."""
    said = type("Said", (), {"first": {}, "pics": {}, "second": None, "asked": []})()
    def look(system, prompt, images, episode=None, roles=None):
        if "tries of ONE person" in prompt: return {"best": 1}
        size = [Image.open(io.BytesIO(__import__("base64").b64decode(b))).size for _m, b in images]; said.asked.append(("second" if SURE in prompt else "first", prompt, size))
        if SURE in prompt: return said.second(prompt) if callable(said.second) else said.second
        clip = f"{ONE} clip" in prompt; line = next((v for k, v in (said.first if clip else said.pics).items() if f'The scene: "{(ST.seen(ST.shots(said.st)[k - 1]) if clip else ST.shots(said.st)[k - 1]["start"])}"'.replace('"', "'")[13:-1] in prompt.replace('"', "'")), None)
        return fine() if not line else line.pop(0) if len(line) > 1 else line[0]
    monkeypatch.setattr(M, "ask_vision", look); return said

@pytest.fixture
def shop(monkeypatch, tmp_path, looks, setting):
    """The REAL bought maker before an offline seller: go(st, day) makes one try of the film on its own disk and keeps what was paid when it is held; shop.clips, shop.pics = the shots bought in that try, in their order; shop.disk = Drive."""
    setting("STORY_ON", "TRUE"); monkeypatch.setattr(SP, "_FILM", {}); disk = {}
    monkeypatch.setattr(SP, "frames", lambda path, n=20: [Image.new("RGB", (90, 160), (i * 10, i, i)) for i in range(n)]); monkeypatch.setattr(SP, "moved", lambda img, out, secs, k, fps=30: open(out, "wb").write(b"code") and out)
    def up(p, n, **k): disk[f"D{len(disk)}"] = open(p, "rb").read(); return f"D{len(disk) - 1}", ""
    monkeypatch.setattr(PUB, "drive_upload", up); monkeypatch.setattr(PUB, "drive_download", lambda fid, p: open(p, "wb").write(disk[fid]))      # go.gone = the shots whose first order brings nothing
    def go(st, day=1):
        go.clips, go.pics, go.disk, looks.st = [], [], disk, st; ep = f"SHC{day}"; wd = tmp_path / f"d{day}"; wd.mkdir()
        def buy(kind, text, ep_, path, start=None, refs=(), voice=None, seed=None, model=None):
            k = os.path.basename(path).split("_", 1)[1].rsplit("_", 1)[0]
            if path.endswith("png"): go.pics.append(k); return TP._pic(path, len(go.pics))
            go.clips.append(int(k))
            if int(k) in go.gone: go.gone.discard(int(k)); raise RuntimeError("made up: the seller brought nothing")
            open(path, "wb").write(b"clip %d" % len(go.clips)); return path
        monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(SP, "makers", lambda ep_, wd_: [SP.StandIn(ep, str(wd))]); SP.back(st, str(wd))
        try: return SP.make(st, [2.0] * len(ST.shots(st)), ep, str(wd))
        except SP.Held: SP.save(st, ep, str(wd)); raise
    go.gone = set(); go.disk = disk; go.wd = lambda day: str(tmp_path / f"d{day}"); return go

def grave(kind="leg", what="an extra leg comes out of the bin", moment=9): return fine(faults=[{"kind": kind, "what": what, "moment": moment}])
NO, YES = {"broken": False, "seen": False, "wanted": True, "why": "his own foot"}, {"broken": True, "seen": True, "wanted": False, "why": "a third leg"}


# ------------------------------------------------------------------ 2. a grave fault counts after a second look
def test_a_grave_fault_the_second_look_takes_back_costs_no_clip_and_one_it_confirms_is_made_again(shop, looks):
    st = first(); a, b = ST.filmed(st)[-2:]; looks.first = {a: [grave()], b: [grave("face", "his face is broken"), fine()]}; looks.second = lambda p: NO if "extra leg" in p else YES; r = shop(st)
    assert [shop.clips.count(k) for k in (a, b)] == [1, 2] and r["stood_in"] == [] and r["soft"] == {} and sum(1 for w, *_ in looks.asked if w == "second") == 2

@pytest.mark.parametrize("answer", [None, {}, {"broken": "maybe"}, YES, RuntimeError("out")])
def test_no_answer_and_no_plain_no_leave_the_first_look_standing(shop, looks, answer):
    def second(_p):
        if isinstance(answer, Exception): raise answer
        return answer
    st = first(); a = ST.filmed(st)[-1]; looks.first = {a: [grave(), fine()]}; looks.second = second; shop(st); assert shop.clips.count(a) == 2

def test_the_second_look_sees_the_moment_large_with_the_one_before_and_the_one_after_and_the_scenes_own_words(shop, looks):
    st = first(); a = ST.filmed(st)[-1]; x = ST.shots(st)[a - 1]; looks.first = {a: [grave(moment=9)]}; looks.second = NO; shop(st); (_w, prompt, size), = [q for q in looks.asked if q[0] == "second"]
    assert size[:3] == [(90, 160)] * 3 and len(size) == 4 and "The last picture is the sheet" in prompt and "an extra leg comes out of the bin" in prompt and all(x[k].replace('"', "'") in prompt for k in ("start", "act", "end")) and "normal speed on a phone" in prompt

def test_without_a_moment_it_sees_all_of_them(shop, looks):
    st = first(); a = ST.filmed(st)[-1]; looks.first = {a: [fine(faults=[{"kind": "leg", "what": "a third leg"}])]}; looks.second = NO; shop(st)
    one = [len(size) for w, p, size in looks.asked if w == "first" and f"{ONE} clip" in p and ST.seen(ST.shots(st)[a - 1]).replace('"', "'") in p]; assert [len(size) for w, _p, size in looks.asked if w == "second"] == one[:1]

def test_a_small_fault_is_not_looked_at_twice(shop, looks):
    st = first(); a = ST.filmed(st)[-1]; looks.first = {a: [bad("scene", "the cup is missing"), fine()]}; shop(st); assert not [1 for w, *_ in looks.asked if w == "second"] and shop.clips.count(a) == 2


# ------------------------------------------------------------------ 3. the film's sign
def test_the_shoe_story_names_its_sign_and_every_look_at_him_asks_for_it():
    st = tale("shoes"); you = st["figures"][0]; assert "ORANGE" in you["sign"] and "no shoe" in you["sign"] and SP._sign(st, 4) == SP._sign(st, 11) != "" == SP._sign(st, 2) == SP._sign(st, 14)

def test_a_missing_sign_is_a_note_and_never_holds_the_film(shop, looks):
    st = first(); st["figures"][0]["sign"] = "a red scarf round the neck"; me = st["figures"][0]["id"]; a = next(k for k in ST.filmed(st) if me in ST.shots(st)[k - 1]["figures"]); other = [k for k in ST.filmed(st) if me not in ST.shots(st)[k - 1]["figures"]]
    looks.first = {a: [grave("sign", "the scarf is not there")]}; looks.second = YES; r = shop(st); assert shop.clips.count(a) == 1 and r["stood_in"] == [] and r["soft"][a] == ["sign"]      # K83 (his item 1931): no second clip for it
    due = [p for w, p, _s in looks.asked if w == "first" and "a red scarf round the neck" in p]; assert due and all("sign" in p for p in due) and not any(ST.seen(ST.shots(st)[k - 1]) in p for p in due for k in other)

def test_a_story_without_a_sign_is_not_asked_for_one(shop, looks): shop(first()); assert not any("THE SIGN" in p for _w, p, _s in looks.asked)


# ------------------------------------------------------------------ 4. the grave ones first, and the camera never
def test_the_money_for_second_tries_goes_to_the_grave_ones_and_the_sign_first(shop, looks):
    st = first(); film = ST.filmed(st); a, b = film[-2:]; looks.first = {**{k: [bad("scene", "the cup is missing")] for k in film[:-2]}, a: [grave(), fine()], b: [grave("face", "his face is broken"), fine()]}; looks.second = YES; r = shop(st)
    assert shop.clips[len(film):len(film) + 2] == [a, b] and shop.clips.count(a) == shop.clips.count(b) == 2 and r["stood_in"] == []

def test_a_shot_nobody_brought_comes_before_the_small_ones_too(shop, looks):
    st = first(); film = ST.filmed(st); b = film[-1]; looks.first = {k: [bad("scene", "the cup is missing")] for k in film[:-1]}; shop.gone = {b}; r = shop(st); assert shop.clips[len(film)] == b and r["stood_in"] == []

def test_where_the_camera_stands_buys_nothing_again(shop, looks):
    st = first(); looks.first = {k: [bad("frame", "the camera is not low")] for k in ST.filmed(st)}; looks.pics = {k: [bad("frame", "she is not at the edge")] for k in ST.pictures(st)}; r = shop(st)
    assert sorted(shop.clips) == ST.filmed(st) and r["again"] == 0 and r["soft"] == {} and all("frame = " in p for w, p, _s in looks.asked if w == "first")


# ------------------------------------------------------------------ 1. nothing that was paid is thrown away
def _box(shop): return zipfile.ZipFile(io.BytesIO(shop.disk[max(shop.disk, key=lambda x: int(x[1:]))]))

def test_a_stopped_film_keeps_every_picture_and_clip_with_the_words_of_its_looks(shop, looks, monkeypatch):
    st = first(); film = ST.filmed(st); a = next(k for k in film if k > 1 and k + 1 in film); looks.first = {**{k: [bad("scene", "the cup is missing")] for k in film}, a: [grave()], a + 1: [grave("face", "his face is broken")]}; looks.second = YES
    said = []; monkeypatch.setattr(SP, "log", lambda m, *k: said.append(m))
    with pytest.raises(SP.Held, match="a fault stays"): shop(st)
    z = _box(shop); d = json.loads(z.read(SP.BACK)); names = set(z.namelist()); assert len(d["tries"]) == len(shop.clips) + len([p for p in shop.pics if p.isdigit()]) and all(t["file"] in names and t["shot"] and t["faults"] is not None for t in d["tries"])
    assert set(map(int, d["clips"])) == set(film) - {a, a + 1} and any("an extra leg comes out of the bin" in m and f"shot {a}" in m for m in said) and any("the cup is missing" in m for m in said)
    looks.first = {}; bought = len(shop.pics); shop(st, 2); assert sorted(shop.clips) == [a, a + 1] and bought and not [p for p in shop.pics if p.isdigit()]      # the next day only the two are bought

def test_a_second_stop_before_its_pictures_loses_nothing_the_first_one_had_kept(shop, looks, tmp_path):
    """SHOES' rescued pieces: its new first picture may be refused again, and the six clips must still be there on the third day."""
    st = first(); film = ST.filmed(st); a = next(k for k in film if k > 1 and k + 1 in film); looks.first = {a: [grave()], a + 1: [grave()]}; looks.second = YES
    with pytest.raises(SP.Held): shop(st)
    wd = tmp_path / "again"; wd.mkdir(); SP.back(st, str(wd)); had = json.loads((wd / SP.BACK).read_text()); (wd / "one.png").write_bytes(b"refused"); SP._count("SHC2")["tries"].append({"what": "picture", "shot": 1, "path": str(wd / "one.png"), "faults": [["arm", "a third arm"]]}); SP.save(st, "SHC2", str(wd), first=False)
    d = json.loads(_box(shop).read(SP.BACK)); assert {w: set(d[w]) for w in ("pictures", "clips")} == {w: set(had[w]) for w in ("pictures", "clips")} and len(d["tries"]) == len(had["tries"]) + 1 and d["tries"][-1]["faults"] == [["arm", "a third arm"]] and {t["file"] for t in d["tries"]} <= set(_box(shop).namelist()) and SP.FIRST + ".png" not in _box(shop).namelist()
    looks.first = {}; shop(st, 3); assert sorted(shop.clips) == [a, a + 1] and not [p for p in shop.pics if p.isdigit() and int(p) != 1]

def test_the_archive_never_holds_clips_of_two_makers(shop, looks, tmp_path):
    """Update 2: one clip maker a film. When the second one had to make them all once more, the first one's are not laid beside them for the next try."""
    st = first(); wd = tmp_path / "two"; wd.mkdir(); fine = {"faults": [], "appeal": 8.0, "draw": ""}
    for n in ("a", "b", "c"): (wd / f"{n}.mp4").write_bytes(n.encode())
    old = {"pictures": {}, "clips": {"3": ["a.mp4", fine, "x", 5.0], "5": ["b.mp4", fine, "x", 5.0]}, "by": "clip_heygen_768_5s", "anew": False}; new = {"pictures": {}, "clips": {"3": [str(wd / "c.mp4"), fine, "x", 3.0]}, "by": "clip_h3turbo_768_3s", "anew": True}
    (wd / SP.BACK).write_text(json.dumps(old)); (wd / f"{SP.PAID}.json").write_text(json.dumps(new)); SP.save(st, "SHC8", str(wd)); d = json.loads(_box(shop).read(SP.BACK)); assert set(d["clips"]) == {"3"} and (d["by"], d["anew"]) == ("clip_h3turbo_768_3s", True)
    (wd / f"{SP.PAID}.json").write_text(json.dumps(dict(new, by=old["by"], anew=False))); SP.save(st, "SHC8", str(wd)); assert set(json.loads(_box(shop).read(SP.BACK))["clips"]) == {"3", "5"}      # the same maker: both days' clips

def test_a_film_that_never_bought_anything_leaves_the_archive_alone(shop, looks, tmp_path):
    st = first(); wd = tmp_path / "none"; wd.mkdir(); (wd / SP.BACK).write_text(json.dumps({"pictures": {}, "clips": {}})); SP.save(st, "SHC7", str(wd)); assert ST.rows(SP.PAID) == []

@pytest.mark.parametrize("how, stops", [("held", [False]), ("missed", []), ("money", [True])])      # missed: since item 1312 the better opening goes on and the film is made
def test_the_road_keeps_the_first_picture_wherever_it_stops(quick, monkeypatch, how, stops):      # noqa: F811
    kept = []; monkeypatch.setattr(SP, "save", lambda st, ep, wd, first=True, **k: kept.append(first)); pays = iter([(True, "")] * 1 + [(how != "money", "no money")] * 5)
    def zero(st, ep, wd):
        if how == "held": raise SP.Held("a third arm")
        return st, {"status": "missed" if how == "missed" else "named", "why": "nobody understood it", "answer": {}}
    monkeypatch.setattr(SP, "frame_zero", zero); monkeypatch.setattr(STR, "_pays", lambda *a: next(pays)); monkeypatch.setattr(SH, "est_inr", lambda form, pl=None, **k: 900.0 if pl else 100.0)
    TR.go(); assert kept == stops

def test_a_film_that_is_stopped_at_its_first_picture_keeps_that_one_too(shop, looks, tmp_path, monkeypatch):
    st = dict(first(), openings=[]); looks.st = st; looks.pics = {1: [grave("arm", "a third arm")]}; looks.second = YES
    monkeypatch.setattr(SL, "buy", lambda kind, text, ep, path, **k: TP._pic(path, 1)); wd = str(tmp_path / "z"); monkeypatch.setattr(SP, "makers", lambda ep, wd_: [SP.StandIn("SHZ", wd)])
    with pytest.raises(SP.Held): SP.frame_zero(st, "SHZ", wd)
    shop.disk = {}; monkeypatch.setattr(PUB, "drive_upload", lambda p, n, **k: shop.disk.update(D0=open(p, "rb").read()) or ("D0", "")); SP.save(st, "SHZ", wd); d = json.loads(_box(shop).read(SP.BACK)); assert d["pictures"] == {} and len(d["tries"]) == 2
