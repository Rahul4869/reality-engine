"""THE FIRST-PICTURES ROAD (the desk, 22 Dec 2026): the launch slate's five first pictures are bought as stills by the sample maker (step "stills", its
own stop of Rs 70 inside the Rs 500 of all sample runs, the man's kept sheet as the reference), seen by him, and an approved file IS scene 1 of its Short:
nothing is bought for it, no eye redraws it, its clip starts on these bytes. Fake mode, no keys, no network."""
import hashlib
import json
import os
import subprocess
import sys
import numpy as np
import pytest
from PIL import Image
from whatifs import core, fakes as FK, formats as FMT, launch as LA, looks as LK, models as M, samples as SMP, sellers as SL, shorts2 as SH
from whatifs.org import shortseat as SEAT
from tests import test_s1d_look as LT
from tests.test_m0_samples import Hub, Seller, _buy, _gate, _item, _ledger, _run, _worth, world  # noqa: F401 (world: the fixture)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEPT = "kept:sheet_B"
LIGHT_LEAST = 82.0                       # FIRST_PICTURES.md section 3: a clip comes back 3.6 to 5.4 grey darker than its start picture, and the film gate asks 75


def _card(items=None, **kw):
    return dict({"card_id": "first-pictures", "step": "stills", "prev_runs": [], "items": items or [_item(f"p{i}", refs=[KEPT]) for i in range(5)]}, **kw)

def _picture(path, grey=140, size=(756, 1344)):
    a = np.clip(np.random.default_rng(7).normal(grey, 45, (size[1], size[0], 3)), 0, 255).astype(np.uint8); Image.fromarray(a).save(path, "PNG"); return path

def _sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()

@pytest.fixture
def approved(monkeypatch, tmp_path):
    """Row 1 of the shipped slate with an approved picture of its own: its file in the slate's folder, its sha256 in the row."""
    d = tmp_path / "slate"; d.mkdir(); p = _picture(str(d / "1-thundercloud.png")); rows = json.load(open(SH.SLATE_PATH, encoding="utf-8"))
    rows[0].update(kept_picture="1-thundercloud.png", kept_sha256=_sha(p)); f = tmp_path / "slate.json"
    monkeypatch.setattr(SH, "SLATE_PATH", str(f)); monkeypatch.setattr(SH, "SLATE_PICTURES", str(d))
    def write(**kw): rows[0].update(kw); f.write_text(json.dumps(rows), encoding="utf-8"); return rows[0]
    write(); return p, write

def _script(row):
    s = json.loads(FK.fake_reply("short_script", f"PREMISE: {row['premise']}\nSHORT FORMAT: D\n"))
    SH._pin_slate(s, dict({k: row.get(k, "") for k in SH.SLATE_TEXT}, slate_id=row["id"], **({"clothes": row["clothes"]} if row.get("clothes") else {})), "SHT", "x"); return s

def _made(tmp_path, monkeypatch, setting, row, ep, first="", eye=None):
    """The slate Short of `row` through the real make() up to its captions, its plan carrying `first` (as run() puts it there)."""
    monkeypatch.setattr(LT, "SC", _script(row)); real = getattr(SH.make, "door", SH.make)
    def make(sc, v, pl, *a, **k): pl.update({"first_picture": first} if first else {}); return real(sc, v, pl, *a, **k)
    make.door = real; monkeypatch.setattr(SH, "make", make)
    return LT._make(tmp_path, monkeypatch, setting, ep, eye=eye)


# ------------------------------------------------------------------ the purchase
def test_the_cards_words_are_the_words_the_short_would_buy_its_first_picture_with(tmp_path, monkeypatch, setting):
    p = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "first_stills.py"), "first-pictures"], cwd=ROOT, env=dict(os.environ, WI_FAKE="1", WI_WORK=str(tmp_path / "w")), capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr[-800:]
    card = json.loads(p.stdout); rows = json.load(open(SH.SLATE_PATH, encoding="utf-8"))
    assert SMP.check_card(p.stdout.encode()) == [] == SMP.check_card(p.stdout.encode(), {}) and card["step"] == "stills"
    assert [(i["key"], i["kind"], i["refs"]) for i in card["items"]] == [(r["id"], "pic_google", [KEPT]) for r in rows] and len(rows) == 5
    setting("SHORT_PICTURE_MEND_ON", "FALSE")
    for r, i in zip(rows, card["items"]):
        assert r["first_picture"] in i["text"] and ("T-shirt with one broad" in i["text"]) == (not r.get("clothes")), i["text"]
    for k in (0, 1):                                                                               # row 1, and row 2 in its suit: the live make's own first purchase
        bought, *_ = _made(tmp_path, monkeypatch, setting, rows[k], f"SHCARD{k}"); assert bought[0]["i"] == 0 and bought[0]["text"] == card["items"][k]["text"]


PAST = {101: _run(ledger=_ledger(101, card="run-one", rows=_worth(257.61))), 102: _run(ledger=_ledger(102, card="run-one", step="r2", rows=_worth(151.57)))}      # as counted on 22 Dec: Rs 409.18

def test_the_stills_step_has_its_own_stop_of_70_and_the_500_of_all_runs_holds(world):
    stills = lambda inr, card="other-stills": _run(ledger=_ledger(103, card=card, step="stills", rows=_worth(inr)), step="stills")
    g, gh, p = _gate(world, Hub(PAST), card=_card()); assert g["go"] and g["ceiling_inr"] == 70.0 and gh["step"] == "stills" and gh["prev"] == "false", g
    g, *_ = _gate(world, Hub({**PAST, 103: stills(30)}), card=_card([_item("p1", refs=[KEPT])])); assert g["go"] and g["ceiling_inr"] == pytest.approx(40.0)      # every stills run together, not each
    g, *_ = _gate(world, Hub({**PAST, 103: stills(70)}), card=_card()); assert not g["go"] and "no money is left" in g["why"]
    g, *_ = _gate(world, Hub({**PAST, 104: _run(ledger=_ledger(104, card="run-two", step="r2", rows=_worth(60)))}), card=_card([_item("p1")])); assert g["ceiling_inr"] == pytest.approx(500 - 409.18 - 60)
    g, *_ = _gate(world, Hub({**PAST, 104: _run(ledger=_ledger(104, card="run-two", step="r2", rows=_worth(60)))}), card=_card()); assert not g["go"] and "pass this run's ceiling" in g["why"]      # five at their bounds: Rs 35.10
    g, *_ = _gate(world, Hub(PAST), card=dict(_card([_item("p1")]), step="r1s1")); assert not g["go"] and "no money is left" in g["why"]      # run 1's own stop: untouched
    past = {"1": {"inr": 60.0, "step": "stills"}, "2": {"inr": 380.0, "step": "r2"}}
    assert SMP.ceiling("r2", past, 5000.0) == 60.0 and SMP.ceiling("r1s2", past, 5000.0) == 60.0 and SMP.ceiling("stills", past, 5000.0) == 10.0 and SMP.ceiling("stills", {}, 25.0) == 25.0


@pytest.mark.parametrize("card, why", [(_card([_item("c", "clip_h3max_768_3s", start="p1")]), "step stills buys pictures only"), (_card([_item("v", "voice_el_v4", voice="v1")]), "step stills buys pictures only"),
                                       (_card(prev_runs=["101"]), "prev_runs: [] for stills"), (_card([_item("p1", refs=["kept:sheet_A"])]), "'kept:sheet_A' is no earlier item"),
                                       (_card([_item("p1", refs=[KEPT])], step="r1s1"), f"'{KEPT}' is no earlier item")], ids=["clip", "voice", "prev", "unknown_sheet", "kept_in_run_1"])
def test_a_stills_card_buys_pictures_on_the_kept_sheet_and_nothing_else(card, why):
    probs = SMP.check_card(card, {}); assert any(why in x for x in probs), probs


def test_the_kept_sheets_own_bytes_go_with_each_picture_and_a_changed_file_is_refused(tmp_path, monkeypatch):
    sheet = open(os.path.join(ROOT, "whatifs", "data", "figure", "sheet_B.png"), "rb").read(); s = Seller()
    L, st = _buy(tmp_path / "1", _card(), s, ceiling=70.0)
    assert st == ["paid"] * 5 and all(c["refs"] == [(sheet, "image/png")] and c["kind"] == "pic_google" for c in s.calls)
    monkeypatch.setattr(LK, "SHEET_KEPT", {"B": (LK.SHEET_KEPT["B"][0], "0" * 64)}); s = Seller()
    L, st = _buy(tmp_path / "2", _card(), s, ceiling=70.0)
    assert st == ["held"] * 5 and s.calls == [] and "source not bought: " + KEPT in L["rows"][0]["why"] and SMP.count_inr(L) == 0      # another man is never bought


# ------------------------------------------------------------------ the approved picture is scene 1
def test_nothing_is_bought_for_scene_1_and_its_clip_starts_on_the_approved_bytes(tmp_path, monkeypatch, setting, approved):
    pic, write = approved; bytes_ = open(pic, "rb").read(); setting("SHORT_PICTURE_MEND_ON", "TRUE"); looked = []
    eye = lambda system, prompt, images, episode=None: looked.append(len(images)) or {"shows": True, "clean": True, "why": ""}
    bought, shots, _, err = _made(tmp_path, monkeypatch, setting, write(), "SHKEPT", first=SH.slate_picture("1-thundercloud"), eye=eye); assert err is None, err
    others = [s["i"] for s in shots if s.get("src") == "picture" and s["i"]]
    assert 0 not in [b["i"] for b in bought] and {b["i"] for b in bought} == set(others) and looked.count(1) == len(others)      # not bought, not looked at alone
    c = [x for x in LT.CLIPS if x["i"] == 0]; assert len(c) == 1 and open(c[0]["start"], "rb").read() == bytes_ and open(pic, "rb").read() == bytes_
    bought, *_ = _made(tmp_path, monkeypatch, setting, write(), "SHNONE"); assert 0 in [b["i"] for b in bought]      # no approved picture: today's buy


def test_the_look_over_all_stills_sees_it_and_never_redraws_it(tmp_path, monkeypatch, setting, approved):
    pic, write = approved; setting("SHORT_PICTURE_MEND_ON", "TRUE"); setting("SHORT_STILLS_LOOK_ON", "TRUE"); sets = []
    monkeypatch.setattr(SH, "_stills_eye", lambda paths, ep, roles=None: sets.append([_sha(p) for p in paths]) or {})
    said = iter([{"ok": False, "noes": ["figure"], "named": [(0, "figure", ""), (1, "figure", "")]}])
    monkeypatch.setattr(SH, "stills_verdict", lambda r, n: next(said, {"ok": True, "noes": [], "named": []}))      # DESK B1b (batch 1): the set with a new picture in it is looked at once more, and that answer stands
    monkeypatch.setattr(SH, "_picture_eye", lambda *a, **k: {"ok": True, "shows": True, "clean": True, "why": ""})
    bought, shots, _, err = _made(tmp_path, monkeypatch, setting, write(), "SHLOOK", first=SH.slate_picture("1-thundercloud")); assert err is None, err
    assert len(sets) == 2 and [s[0] for s in sets] == [_sha(pic)] * 2 and sets[0] != sets[1]        # picture 1 of the set is his, in both looks
    again = [b["i"] for b in bought if str(b["seed"]).endswith("|look")]; assert len(again) == 1 and again[0] != 0 and 0 not in [b["i"] for b in bought]
    assert open([x for x in LT.CLIPS if x["i"] == 0][0]["start"], "rb").read() == open(pic, "rb").read()


def test_a_changed_or_missing_file_buys_as_today_with_one_warning(monkeypatch, approved):
    pic, write = approved; said = []; monkeypatch.setattr(SH, "log", lambda t, lv="INFO", *a, **k: said.append((lv, t)))
    assert SH.slate_picture("1-thundercloud") == pic and SH.slate_picture("2-space-leak") == "" == SH.slate_picture("") == SH.slate_picture("slate") and said == []
    for kw in ({"kept_sha256": "0" * 64}, {"kept_picture": "gone.png"}, {"kept_picture": "../slate/1-thundercloud.png"}):
        write(**{"kept_picture": "1-thundercloud.png", "kept_sha256": _sha(pic), **kw}); del said[:]
        assert SH.slate_picture("1-thundercloud") == "" and [lv for lv, _ in said] == ["WARN"] and "1-thundercloud" in said[0][1], (kw, said)
    wide = _picture(os.path.join(os.path.dirname(pic), "wide.png"), size=(1344, 756)); write(kept_picture="wide.png", kept_sha256=_sha(wide)); del said[:]
    assert SH.slate_picture("1-thundercloud") == "" and len(said) == 1                             # not upright: no first picture of a Short


def test_a_second_voice_try_and_a_file_mend_keep_it(tmp_path, monkeypatch, setting, approved):
    from whatifs.voice import NewVoiceOnce
    pic, write = approved; write(); setting("SHORT_SHEET_FILE", LT._png(tmp_path / "sheet.png")); setting("SHORT_HOOK_BY_S", "6"); LT.calibrated("D")
    monkeypatch.setattr(LA, "lock_state", lambda: "off"); monkeypatch.setattr(FMT, "short_pick", lambda *a, **k: "D"); got = []; voices = []; real = SH.voice
    def voice(sc, ep, *a, **k):
        voices.append(ep)
        if len(voices) == 1: raise NewVoiceOnce("the new voice failed")
        return real(sc, ep, *a, **k)
    s = _script(write()); s["beats"][-1]["line"] = "And the thundercloud is still there when you look back."
    monkeypatch.setattr(SH, "voice", voice); writes = SH.write; monkeypatch.setattr(SH, "write", lambda *a, **k: writes(*a, **k) and json.loads(json.dumps(s)))      # the offline writer's own last line does not hand back to a slate's first
    def make(sc, v, pl, *a, **k): got.append(pl.get("first_picture")); raise RuntimeError("the pictures are reached")
    monkeypatch.setattr(SH, "make", make); monkeypatch.setattr(SH, "_make_again", lambda *a, **k: None)
    now = core.now_utc(); r = SH.run(force=True, publish=False, now=now); assert r.get("skipped") == "voice", r
    r = SH.run(force=True, publish=False, now=now); assert got == [pic], r      # voiced again first, on its kept script: the approved picture is on its plan
    monkeypatch.undo()
    # a file mend that makes shot 0 again: a new clip, on the same picture
    monkeypatch.setattr(SH, "SLATE_PATH", str(tmp_path / "slate.json")); setting("SHORT_PICTURE_MEND_ON", "FALSE"); row = json.load(open(SH.SLATE_PATH))[0]
    mends = []; real = SH.make
    def twice(sc, v, pl, ep, wd, **k):
        try: real(sc, v, pl, ep, wd)
        except LT.Stop: mends.append(len(LT.CLIPS))
        real(sc, v, pl, ep, wd, redo={0: " The thing is moving."})
    twice.door = twice; monkeypatch.setattr(SH, "make", twice)
    bought, shots, _, err = _made(tmp_path, monkeypatch, setting, row, "SHMEND", first=pic); assert err is None, err
    assert 0 not in [b["i"] for b in bought] and [c["i"] for c in LT.CLIPS[mends[0]:]] == [0] and open(LT.CLIPS[-1]["start"], "rb").read() == open(pic, "rb").read()


def _fit(p):
    with Image.open(p) as im: w, h = im.size
    return ([] if h > w else ["not upright"]) + ([] if SEAT.light_of(p)["luma"] >= LIGHT_LEAST else ["too dark for its clip"])

def test_each_kept_picture_of_the_shipped_slate_is_upright_and_bright_enough(tmp_path):
    assert _fit(_picture(str(tmp_path / "a.png"))) == [] and _fit(_picture(str(tmp_path / "b.png"), grey=78)) == ["too dark for its clip"] and _fit(_picture(str(tmp_path / "c.png"), size=(1344, 756))) == ["not upright"]
    for r in SH.launch_slate():
        if not r.get("kept_picture"): continue                                                     # none on 22 Dec: his eye comes first
        p = SH.slate_picture(r["id"]); assert p and _fit(p) == [], (r["id"], p and _fit(p))
