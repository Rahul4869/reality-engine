"""JOB K26, a film that waits keeps what it paid for, and three neighbours of it. Offline, made-up stories only."""
import json, os, re
import pytest
from whatifs import storyvoice as SV

# what the branch at 5bfbed8 already sent to the voice (storyvoice.MARKS, eleven.TAGS_USED, the one-word feelings of breath.FEELINGS)
KNOWN = set("""quietly whispers calmly warmly softly smiling amused mischievously laughs excited surprised breathless tearful nervously sighs exhales curious
awed wondering urgent afraid stunned delighted triumphant troubled defiant""".split())


# 1 -------------------------------------------------------------- K19: until heard the known tags stay
def test_no_tone_goes_out_with_a_tag_nobody_has_heard():
    new = {w: m for w, m in {**SV.TOLD, **SV.MARKS}.items() if m.strip("[]") not in KNOWN and not m.startswith("[incredulous, ")}
    assert not new, new


# 2 -------------------------------------------------------------- K22-6: what a waiting film paid for is kept for its next try
from tests.test_comicfilm import NOW, bought_drawings, paper, road      # noqa: E402,F401  the offline road of a comic film
import datetime as dt      # noqa: E402
from whatifs import comicshots as CS, core, setfilm as SF      # noqa: E402


def test_a_voiced_film_given_up_for_waiting_buys_nothing_twice(road, monkeypatch):
    from whatifs import comicfilm as CF, storyshort as ST, setplan as SPL
    spoon = next(r for r in ST.rows("comicidea") if r["id"] == "idea-spoon")
    SPL._row("comicidea", "idea-spoon", NOW, json=json.dumps(dict(json.loads(spoon["json"]), state="later")))
    film = CS.film
    def away(*a, **k): raise CF.Waits("the drawing is away")
    monkeypatch.setattr(CS, "film", away)
    r = CF.run(NOW); fid = r["id"]; assert r["waits"] and road.bought, r
    did = [c[0] for c in road.calls]; pictures = list(road.bought); spent = CF._spent(fid); assert did.count("script") == 1 and did.count("voice") == 4
    later = NOW + dt.timedelta(days=CF.WAIT_D + 1)
    r = CF.run(later); assert not r["ok"] and "back on the list" in r["why"] and CF.current() is None, r
    assert [x[0]["id"] for x in CF.ideas(later)] == ["idea-kettle"] and CF._unwritten(later) == []      # it goes to the film alone: no paper is written ahead over what was paid
    monkeypatch.setattr(CS, "film", film)
    r = CF.run(later + dt.timedelta(days=1)); assert r["ok"], r
    did = [c[0] for c in road.calls]; assert r["id"] == fid and did.count("script") == 1 and did.count("voice") == 4, did      # zero writer calls, zero voices bought
    assert road.bought == pictures and CF._spent(fid) >= spent      # no picture twice; what it cost still counts against its own stop
    (pr, pd), = paper(); assert pr["short_id"] == f"made: {fid}" and pd["idea"] == "idea-kettle"


# 3 -------------------------------------------------------------- K22-12: a price rise in mid film gives nothing up
def test_a_price_rise_after_the_voice_keeps_the_film_and_tells_once(road, monkeypatch, setting):
    from whatifs import comicfilm as CF, notify as NT
    cards = []; monkeypatch.setattr(NT, "send", lambda kind, line, *a, **k: cards.append(line))
    pays = CF._pays
    def away(p, what, need, after):
        if after == "pictures": raise CF.Waits("the painter is away")
        return pays(p, what, need, after)
    monkeypatch.setattr(CF, "_pays", away)
    r = CF.run(NOW); fid = r["id"]; assert r["waits"] and [c[0] for c in road.calls].count("voice") == 4, r
    monkeypatch.setattr(CF, "_pays", pays); was = core.S("USD_INR"); monkeypatch.setattr(core, "FX_HIGH", 1e9); setting("USD_INR", "20000")      # JOB 125: a rate over 250 is read as a slip; here it stands for a price rise
    at = lambda h: NOW + dt.timedelta(hours=h)
    for h in (1, 2, 3, 28, 29):      # at once at half price, at once without our own look, then a day's rest each
        r = CF.run(at(h)); assert not r["ok"] and r.get("waits"), (h, r)
    (pr, pd), = paper(); assert not pr.get("short_id") and CF.current()["id"] == fid and road.bought == [] and "voice" in SF._rows(pd)
    told = [x for x in cards if "short by Rs" in x]; assert len(told) == 1 and len(cards) == 1, cards      # one card, and it names what is short
    assert not (pd.get("flags") or {}).get("nosecond")      # our own look is not given away while it would not help
    setting("USD_INR", was)
    r = CF.run(at(54)); assert r["ok"] and r["id"] == fid and [c[0] for c in road.calls].count("voice") == 4, r


# 4 -------------------------------------------------------------- a paid voice counts from 440 s, no share under it
from tests.test_comiccheck import dir_, film, rec      # noqa: E402,F401


@pytest.mark.parametrize("sec,short", [(420.0, True), (438.5, False)])      # 2 s: the film's frames against its voice (comiccheck.length_of)
def test_the_check_of_a_finished_film_takes_no_share_under_the_paid_voice(monkeypatch, film, sec, short):
    from whatifs import comiccheck as CC, qc as QC
    real = QC.check_video
    def measured(path, expect):
        ok, q = real(path, expect); return ok, dict(q, duration=(True, sec))
    monkeypatch.setattr(QC, "check_video", measured)
    assert any("length:" in f for f, _m in CC.code_faults(film, rec())[0]) is short


def test_the_maker_holds_a_voice_of_420_s_before_any_picture(road, monkeypatch):
    """K30 G5: held as before; the first time the telling is mended and the film stays open, so the reason stands in "waits"."""
    from tests import test_comicfilm as T
    from whatifs import comicfilm as CF
    monkeypatch.setattr(CF, "SECONDS", (480.0, 660.0)); monkeypatch.setattr(T, "LINE_S", 42.0)      # ten lines: 420 s of voice
    r = CF.run(NOW); assert not r["ok"] and "420 s long" in r.get("waits", "") and road.bought == [] and "scenes" not in [c[0] for c in road.calls], r
