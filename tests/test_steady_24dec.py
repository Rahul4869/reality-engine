"""24 Dec 2026, THE STEADY RECIPE: one clip maker a film, one ceiling a film, a writer that never falls to a smaller model. Stand-in makers and an offline seller only: no key, no network, no money."""
import json, os
import pytest
from whatifs import core, publish as PUB, sellers as SL, shorts2 as SH, storypics as SP, storyrun as STR, storyshort as ST
from tests import test_story_pics as TP
from tests.test_story_pics import Maker, bad, eye, first, scene      # noqa: F401 - fixture

HEY, H3 = SP.StandIn.CLIPS

# ------------------------------------------------------------------ a. ONE CLIP MAKER A FILM
@pytest.fixture
def shop(monkeypatch, tmp_path, eye, setting):
    """The REAL bought maker before an offline seller. go(st, day, no={kind: shots it does not bring}, machine) makes one try of the film on its own disk; shop.clips = [(kind, shot)] of that try, shop.asked = what the month was asked for."""
    setting("STORY_ON", "TRUE"); monkeypatch.setattr(SP, "_FILM", {}); disk = {}
    monkeypatch.setattr(SP, "frames", lambda path, n=5: [TP.Image.new("RGB", (9, 16), (i, i, i)) for i in range(n)]); monkeypatch.setattr(SP, "moved", lambda img, out, secs, k, fps=30: open(out, "wb").write(b"code") and out)
    def up(p, n, **k): disk[f"D{len(disk)}"] = open(p, "rb").read(); return f"D{len(disk) - 1}", ""
    monkeypatch.setattr(PUB, "drive_upload", up); monkeypatch.setattr(PUB, "drive_download", lambda fid, p: open(p, "wb").write(disk[fid]))
    def go(st, day=1, no=None, machine=None, may=True):
        go.clips, go.pics, go.asked = [], [], []; ep = f"SHD{day}"; wd = tmp_path / f"d{day}"; wd.mkdir()
        def buy(kind, text, ep_, path, start=None, refs=(), voice=None, seed=None):
            k = os.path.basename(path).split("_", 1)[1].rsplit("_", 1)[0]
            if path.endswith("png"): go.pics.append(k); return TP._pic(path, len(go.pics))      # a picture, or the sheet of a new person
            k = int(k)
            if k in (no or {}).get(kind, ()): raise RuntimeError("the seller did not answer")
            go.clips.append((kind, k)); open(path, "wb").write(b"clip"); return path
        monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(STR, "_pays", lambda ep_, est, now: go.asked.append(est) or (may, "Rs 90 left"))
        monkeypatch.setattr(SP, "makers", lambda ep_, wd_: ([machine] if machine else []) + [SP.StandIn(ep, str(wd))]); SP.back(st, str(wd))
        try: return SP.make(st, [2.0] * len(ST.shots(st)), ep, str(wd))
        except SP.Held: SP.save(st, ep, str(wd)); raise
    return go

def kinds(shop): return {k for k, _s in shop.clips}
def three(st): return ST.filmed(st)[2:5]

def test_a_maker_that_is_away_leaves_the_whole_film_to_the_other_one(shop): st = first(); r = shop(st, no={HEY: range(99)}); assert kinds(shop) == {H3} and sorted(k for _m, k in shop.clips) == ST.filmed(st) and r["stood_in"] == []

def test_a_film_half_made_is_never_finished_by_another_maker_it_waits_a_day(shop):
    st = first(); lack = three(st)
    with pytest.raises(SP.Held, match=SH.WAITS): shop(st, no={HEY: lack})
    assert kinds(shop) == {HEY}
    shop(st, 2); assert shop.pics == [] and sorted(shop.clips) == [(HEY, k) for k in lack]      # the next day its maker brings what was missing: nothing else is paid again

def test_a_maker_that_brings_them_on_no_day_gives_way_with_the_whole_film(shop):
    st = first(); lack = three(st)
    with pytest.raises(SP.Held, match=SH.WAITS): shop(st, no={HEY: lack})
    r = shop(st, 2, no={HEY: lack}); assert shop.pics == [] and sorted(shop.clips) == [(H3, k) for k in ST.filmed(st)] and r["stood_in"] == []
    price = 0.175 * core.S("USD_INR", float) * len(ST.filmed(st)); assert len(shop.asked) == 1 and shop.asked[0] >= price      # the month is asked for all of them before one is ordered

def test_the_whole_film_anew_is_ordered_only_when_the_month_holds_it(shop):
    st = first()
    with pytest.raises(SP.Held): shop(st, no={HEY: three(st)})
    with pytest.raises(SP.Held, match=SH.WAITS): shop(st, 2, no={HEY: three(st)}, may=False)
    assert shop.clips == []

def test_when_the_other_one_fails_too_it_is_a_failed_try_and_no_third_day_of_waiting(shop):
    st = first()
    with pytest.raises(SP.Held): shop(st, no={HEY: three(st)})
    with pytest.raises(SP.Held) as e: shop(st, 2, no={HEY: three(st), H3: three(st)})
    assert SH.WAITS not in str(e.value) and "no maker gave a clip" in str(e.value)

def test_two_shots_without_a_clip_are_moved_by_code_and_no_second_maker_is_asked(shop):
    st = first(); f = ST.filmed(st); one = next(k for k in f[1:]); two = next(k for k in f if k > one + 1); r = shop(st, no={HEY: [one, two]}); assert kinds(shop) == {HEY} and r["stood_in"] == [one, two]

def test_a_free_machine_that_leaves_a_film_half_made_leaves_none_of_its_clips_in_it(shop, tmp_path):
    st = first(); m = Maker("machine", tmp_path, gone={("c", k) for k in three(st)}); r = shop(st, machine=m); assert sorted(shop.clips) == [(HEY, k) for k in ST.filmed(st)] and r["stood_in"] == [] and shop.pics == []
    assert all(k in r["by_code"] for k in range(1, len(ST.shots(st)) + 1) if k not in ST.filmed(st))

def test_he_is_told_about_the_wait_in_its_own_words(monkeypatch):
    from whatifs import notify as NT
    said = []; monkeypatch.setattr(NT, "send", lambda kind, text, **k: said.append(text)); STR._told("SH1", f"{SH.WAITS}: its clips did not all come: no maker gave a clip for shot 4", False); STR._told("SH1", f"{SH.WAITS}: the free machine did not bring everything, Rs 90 left", False)
    assert "tomorrow" in said[0] and "money" not in said[0] and "free machine" not in said[0] and "free machine" in said[1]
