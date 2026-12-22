"""MENDS 22 Dec 2026, point 9 (recheck 1 and 2; P1_RULING "PR 2"): A LOOK AT EACH BOUGHT CLIP of a form-D Short before it is laid into the film. Free checks by
code first (another shape, frozen, a late start, a first frame darker than its picture), then ONE cheap look (the figure whole, nothing grown, nothing
melted). A no = one more take inside the Short's own money, then its picture moved by code - never a lost film. Every first answer is counted in the
step "clips" that January's count is decided from. Offline: the sellers' stand-ins, three of our own real clips, nothing bought."""
import json, os, subprocess
import pytest
from whatifs import clipeye as CE, core, costguard as CG, formats as FMT, governor as G, looks as LK, models as M, push as PU, sellers as SL, shorts2 as SH
from whatifs.org import finance as FIN
from tests import test_s1d_look as LT
from tests.test_job53_janfit import JAN, _rows as _jan_rows, push      # noqa: F401
from tests.test_p1_share import month, _real_clock_after      # noqa: F401

BASES = os.path.join(os.path.dirname(LK.__file__), "data", "judge_bases")
FINE = {"whole": True, "grown": False, "melted": False, "why": "fine"}
MELTED = {"whole": True, "grown": False, "melted": True, "why": "his left hand runs into the coat at moment 4"}


def ff(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)

def frozen(path, start):
    ff("-loop", "1", "-i", start, "-t", "5", "-r", "24", "-vf", "scale=720:1280", "-pix_fmt", "yuv420p", "-crf", "20", path); return path


# ------------------------------------------------------------------ the free checks, on our own real clips
def test_our_real_clips_pass_the_free_checks_and_a_faulty_copy_of_each_kind_does_not(tmp_path):
    for n in ("base_heygen_v1", "base_heygen_v2", "base_h3turbo_v1"):
        c = os.path.join(BASES, n + ".mp4"); pic = str(tmp_path / f"{n}.png"); ff("-i", c, "-frames:v", "1", pic)
        assert CE.code_fault(c, pic, True, 1.6) == "", (n, CE.changed(c))                                             # bought as they are, also as the first scene
    src = os.path.join(BASES, "base_heygen_v1.mp4"); pic = str(tmp_path / "base_heygen_v1.png"); p = lambda n: str(tmp_path / n)
    assert CE.code_fault(frozen(p("frozen.mp4"), pic), pic, False, 1.6) == "frozen"
    ff("-i", src, "-vf", "tpad=start_mode=clone:start_duration=0.8", "-an", p("late.mp4"))
    assert CE.code_fault(p("late.mp4"), pic, True, 1.6) == "late" and CE.code_fault(p("late.mp4"), pic, False, 1.6) == ""      # the ruling: scene 0 moves by half a second
    ff("-i", src, "-vf", "eq=brightness=-0.05", "-an", p("dark.mp4")); assert CE.code_fault(p("dark.mp4"), pic, False, 1.6) == "dark"
    ff("-i", src, "-vf", "crop=iw:iw,scale=720:720", "-an", p("square.mp4")); assert CE.code_fault(p("square.mp4"), pic, False, 1.6) == "shape"
    with open(p("none.mp4"), "wb") as f: f.write(b"no clip at all")
    assert CE.code_fault(p("none.mp4"), pic, False, 1.6) == "broken"


# ------------------------------------------------------------------ the make: form D's real one, to the end of its pictures and clips
def made(tmp_path, monkeypatch, setting, ep, bad=None, says=lambda n: FINE):
    """form D's make() to its captions. bad(shot, take) = True: that take comes back frozen (the seller's stand-in writes a still file); says(n) = the look's
    n-th answer. Returns (the clips bought as (shot, seed), shots, the looks asked, the clip file each shot is laid with, error)."""
    setting("SHORT_PICTURE_MEND_ON", "FALSE"); real = SL._stand_in; looks = []; laid = {}
    def stand_in(kind, text, path, start, seed):
        i, again = os.path.basename(str(path)), "again" in str(seed)
        return frozen(path, start) if kind.startswith("clip_") and bad and bad(int(i[1:-4]), 2 if again else 1) else real(kind, text, path, start, seed)
    monkeypatch.setattr(SL, "_stand_in", stand_in)
    def eye(system, prompt, images, episode=None): looks.append((prompt, len(images), core.COST_MARK.name)); r = says(len(looks)); return (_ for _ in ()).throw(r) if isinstance(r, Exception) else r
    still = SH._sight_still
    def moved(img, out, s, e): laid[s["i"]] = "still"; return still(img, out, s, e)
    monkeypatch.setattr(SH, "_sight_still", moved)
    _b, shots, _s, err = LT._make(tmp_path, monkeypatch, setting, ep, eye=eye)
    return [(c["i"], str(c["seed"])) for c in LT.CLIPS], shots, looks, laid, err

def bought_once(shots): return [s["i"] for s in shots if s["type"] == "kling" and s.get("src") == "picture"]
def step_(ep): return SH._STEPS_SEEN[ep]["clips"]


def test_every_bought_clip_is_looked_at_once_and_counted(tmp_path, monkeypatch, setting):
    got, shots, looks, laid, err = made(tmp_path, monkeypatch, setting, "SHM9A"); assert err is None, err
    want = bought_once(shots); assert [i for i, _ in got] == want and len(looks) == len(want) >= 3
    p, n, mark = looks[0]; assert n == 2 and mark == CE.MARK and shots[want[0]]["picture"][:40] in p and p.isascii()      # its picture and six moments of it, with what the scene is meant to show
    assert step_("SHM9A") == {"n": len(want), "first": len(want), "mended": 0, "still": 0} and not [i for i in laid if i in want]


def test_a_no_buys_one_more_take_with_other_words_and_another_seed(tmp_path, monkeypatch, setting):
    got, shots, looks, laid, err = made(tmp_path, monkeypatch, setting, "SHM9B", bad=lambda i, k: i == 0 and k == 1); assert err is None, err
    want = bought_once(shots); assert [i for i, _ in got] == [want[0]] * 2 + want[1:] and got[0][1] != got[1][1]
    a, b = [c["text"] for c in LT.CLIPS if c["i"] == 0]; assert a != b and "first frame" in b and len(b) <= 2000
    assert len(looks) == len(want)                                                                                    # the frozen take was found for nothing: no look is paid for it
    assert step_("SHM9B") == {"n": len(want), "first": len(want) - 1, "mended": 1, "still": 0} and 0 not in laid


def test_two_noes_and_its_picture_moves_instead_the_film_is_never_lost(tmp_path, monkeypatch, setting):
    says = lambda n: MELTED if n in (2, 3) else FINE
    got, shots, looks, laid, err = made(tmp_path, monkeypatch, setting, "SHM9C", says=says); assert err is None, err
    want = bought_once(shots); k = want[1]; assert [i for i, _ in got].count(k) == 2 and laid[k] == "still" and shots[k]["fell"] is True
    assert step_("SHM9C") == {"n": len(want), "first": len(want) - 1, "mended": 0, "still": 1}
    views = [s["i"] for s in shots if s.get("src") == "same" and s.get("of") == k and s["type"] == "kling"]; assert all(laid[i] == "still" for i in views), (views, laid)      # a later view of it never shows the melted clip
    from whatifs import clipsound as CS
    asked = []; monkeypatch.setattr(CS, "on", lambda: True); monkeypatch.setattr(CS, "sounds", lambda pairs, ep: asked.extend(pairs) or {}); monkeypatch.setattr(CS, "_missed", lambda ep: None)
    CS.short_pieces(shots, [__file__] * len(shots), {}, [], str(tmp_path), "SHM9C"); assert len(asked) == len(want) - 1      # no sound is bought for a picture moved by code


def test_a_clip_in_another_shape_no_longer_loses_the_short_and_off_is_as_before(tmp_path, monkeypatch, setting):
    from whatifs import clips as CL
    real = CL.shape_ok; monkeypatch.setattr(CL, "shape_ok", lambda c, p: (False, "720 x 720") if os.path.basename(str(c)) == "c0.mp4" and "again" not in str(c) else real(c, p))
    got, shots, looks, laid, err = made(tmp_path, monkeypatch, setting, "SHM9D"); assert err is None, err
    assert [i for i, _ in got][:2] == [0, 0] and step_("SHM9D")["mended"] == 1
    setting("SHORT_CLIP_LOOK_ON", "FALSE")
    got, shots, looks, laid, err = made(tmp_path, monkeypatch, setting, "SHM9E"); assert "another shape" in str(err) and looks == [] and len(got) == 1, (err, got)
    assert "clips" not in SH._STEPS_SEEN.get("SHM9E", {})


def test_a_second_take_is_bought_only_inside_the_shorts_own_money_and_its_time(tmp_path, monkeypatch, setting):
    every = lambda i, k: True
    got, shots, looks, laid, err = made(tmp_path, monkeypatch, setting, "SHM9F", bad=every); assert err is None, err
    want = bought_once(shots); most = CE.again_most(len(want)); assert len(got) == len(want) + most and most < len(want)      # never more takes than its estimate holds
    assert all(laid.get(i) == "still" for i in want) and looks == [] and step_("SHM9F")["still"] == len(want)
    asked = []; monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (False, "test"))[1])
    got, *_x, err = made(tmp_path, monkeypatch, setting, "SHM9G", bad=every); assert err is None and len(got) == len(want) and asked and all(a >= LK.clip_usd() * core.S("USD_INR", float) for a in asked)
    monkeypatch.undo(); monkeypatch.setattr(SH, "time_left_min", lambda: CE.FINISH_MIN - 1.0)
    got, *_x, looks, laid, err = made(tmp_path, monkeypatch, setting, "SHM9H", bad=every); assert err is None and len(got) == len(want) and looks == []      # no time: no second take and no look, the free checks go on


def test_a_look_that_gives_no_answer_keeps_the_clip_and_is_not_counted(tmp_path, monkeypatch, setting):
    says = lambda n: None if n == 1 else RuntimeError("503") if n == 2 else {"whole": "maybe"} if n == 3 else FINE
    got, shots, looks, laid, err = made(tmp_path, monkeypatch, setting, "SHM9I", says=says); assert err is None, err
    want = bought_once(shots); assert [i for i, _ in got] == want and not [i for i in laid if i in want]
    n = max(0, len(want) - 3); assert SH._STEPS_SEEN["SHM9I"].get("clips", {"n": 0})["n"] == n


# ------------------------------------------------------------------ the count January is decided from, and his page
def _dec(*clips):
    core.store().append("Specials", [{"id": f"SH2026121{i:03d}", "kind": "short", "ts": f"2026-12-{10 + i:02d}T10:00:00Z", "steps": json.dumps({"stills": "1", "clips": c})} for i, c in enumerate(clips)])

def test_januarys_27_can_be_earned_from_the_clips_own_first_answers(push, monkeypatch):
    monkeypatch.setattr(G, "motion_share", lambda now=None, count=None: {"clips": 9}); c = lambda n, f: {"n": n, "first": f, "mended": n - f, "still": 0}
    _dec(c(12, 9), c(12, 10), c(8, 7), c(8, 6)); assert PU.first_tries("2026-12")["clips"] == (3.2, 4)                  # 32 of 40 clips right at once, over 4 Shorts
    assert PU.terms(JAN, 3, 12)[1] == 27; ev = json.loads(_jan_rows()[0]["evidence"]); assert ev["clips"]["rate"] == 0.8 and ev["clips"]["measured"] == 4, ev

def test_one_clip_in_every_short_made_again_is_no_poor_month_but_three_of_ten_is(push):
    c = lambda n, f: {"n": n, "first": f, "mended": n - f, "still": 0}
    _dec(*[c(10, 7)] * 5); assert PU.terms(JAN, 3, 12)[1] == 23 and json.loads(_jan_rows()[0]["evidence"])["clips"]["rate"] == 0.7

def test_his_page_says_how_many_clips_were_right_at_once(push):
    from whatifs import dash as D
    _dec({"n": 12, "first": 9, "mended": 2, "still": 1}, {"n": 8, "first": 8, "mended": 0, "still": 0})
    s = D._pass_line(JAN.replace(year=2026, month=12)); assert "moving clips 17 of 20 first time, 2 after a mend, 1 shown as a moving picture" in s, s


# ------------------------------------------------------------------ the money
def test_the_look_and_the_second_takes_are_in_every_estimate_and_no_cap_moves(month):
    month.at("2027-01-05 12:00"); month.fresh(); cap = G.cap_inr(); u = core.S("USD_INR", float)
    PU._DECIDING.append(1)
    try:
        with G.assume((), None, 7 * LK.clip_s()): L = {l["key"]: l for l in CG.lines("short", fmt="D")}
        core.set_setting("SHORT_CLIP_LOOK_ON", "FALSE")
        with G.assume((), None, 7 * LK.clip_s()): off = CG.lines("short", fmt="D")
    finally: PU._DECIDING.clear(); core.set_setting("SHORT_CLIP_LOOK_ON", "TRUE")
    a, b = L["clip_look"], L["clip_retake"]; assert a["n"] == 7 + CE.again_most(7) and a["calls"] == {"vision": 7} and 0.3 < a["unit_inr"] < 2.2, a
    assert CE.again_most(7) == 3 and b["inr"] == pytest.approx(3 * LK.clip_usd() * u, abs=0.1) and b["item"] == "hero_clip" and b["stage"] == "visuals", b
    assert not {"clip_look", "clip_retake"} & {l["key"] for l in off} and "clip_look" in FIN.GOOGLE_LINES and G.cap_inr() == cap
    assert "SHORT_CLIP_LOOK_ON" in G.SHARE_CELLS and [CE.again_most(k) for k in (0, 1, 3, 12)] == [0, 1, 1, 5]


def test_the_second_takes_are_priced_at_the_rate_our_own_clips_showed(month):
    now = month.at("2027-01-05 12:00"); put = lambda i, ts, n, f: core.store().append("Specials", [{"id": f"SHR{i}", "kind": "short", "ts": ts, "steps": json.dumps({"clips": {"n": n, "first": f, "mended": n - f, "still": 0}})}])
    assert CE.rate(now) == CE.FIRST_RATE == 0.70 and CE.again_most(12, now) == 5                                      # nothing measured: the paper's figure
    put(1, "2026-12-27T10:00:00Z", 9, 9); assert CE.rate(now) == 0.70                                                 # nine clips are too few
    put(2, "2026-12-29T10:00:00Z", 11, 10); assert CE.rate(now) == 0.95 and CE.again_most(12, now) == 1 == CE.again_most(3, now)      # 19 of 20: one second take a Short is enough, and one is always there
    put(3, "2026-11-20T10:00:00Z", 90, 0); assert CE.rate(now) == 0.95                                                # older than 30 days
    put(4, "2027-01-04T10:00:00Z", 60, 6); assert CE.rate(now) == CE.RATE_LOW == 0.5 and CE.again_most(12, now) == 12  # a bad month: never more than one more take a clip
