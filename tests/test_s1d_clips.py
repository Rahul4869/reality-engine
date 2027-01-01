"""STAGE 1 D7 - THE CLIPS of a form-D Short (looks.clip, cell SHORT_CLIP_KIND; the desk's change of 18 Dec, 07:40 UTC): every paid clip is bought
through the sellers' door in the kind the cell names - the HeyGen kind as shipped, the four other kinds of the sample card valid - started on its
own picture, with the figure's sheet where the kind takes references; a clip that comes back in another shape than its picture, or that the seller
refuses, fails the Short, and a failed Short is not counted as made (the month still owes it); an unknown value of the cell fails the Short before
any paid call. Fake mode, no keys, no network."""
import os, pytest
from whatifs import clips as CL, core, formats as FMT, looks as LK, models as M, samplekinds as SK, sellers as SL, shorts2 as SH
from tests import test_s1d_look as LT
from tests.test_s1d_look import SC, _make, _png, _rows

KINDS = ("clip_heygen_768_5s", "clip_h3max_768_3s", "clip_h3turbo_768_3s", "clip_h3turbo_768_2s", "clip_omni_720_3s", "clip_omni_wide_3s", "clip_omni_wide_5s", "clip_omni_tall_5s", "clip_omni_wide_8s", "clip_omni_tall_8s",      # the plan's five (m0's table)
         "clip_mischief480_wide_5s", "clip_longcat480_wide_5s", "clip_longcat480_tall_5s", "clip_mischief1_wide_5s", "clip_longcat_wide_5s", "clip_longcat_tall_5s", "clip_mischief2_wide_5s", "clip_mischief2_tall_5s", "clip_heygen480_wide_5s", "clip_heygen480_tall_5s")      # the next makers (1 Jan 2027)


def _d_run(monkeypatch, tmp_path, setting, judge="pass"):
    """A form-D Short is the one run() makes: the sheet filed, the format and the topic fixed, the film judge calibrated for form D (D12; judge=None: no row)."""
    setting("SHORT_SHEET_FILE", _png(tmp_path / "sheet.png")); assert LK.ready() == ""
    if judge: LT.calibrated("D", status=judge)
    monkeypatch.setattr(FMT, "short_pick", lambda ep, hist=(), premise=None: "D")
    monkeypatch.setattr(SH, "pick_topic", lambda order=None, now=None, fmt=None: {"premise": "What if a tornado crossed your road?", "follow_of": "", "family": "F01"})


def test_the_default_clip_kind_is_the_heygen_kind(setting):
    assert core.DEFAULTS["SHORT_CLIP_KIND"][0] == "clip_heygen_768_5s" and LK.clip_kind() == "clip_heygen_768_5s"
    setting("SHORT_SHEET_FILE", "sheet.png"); assert LK.ready() == ""                               # the shipped value is a valid one


def test_every_kind_is_a_valid_cell_value(monkeypatch, tmp_path, setting):
    assert LK.CLIP_KINDS == KINDS == tuple(k for k, v in SK.KINDS.items() if v["ext"] == "mp4") == tuple(SL.SECONDS)      # nothing removed, nothing typed twice
    _d_run(monkeypatch, tmp_path, setting)
    for k in KINDS:
        setting("SHORT_CLIP_KIND", k); assert LK.ready() == "" and LK.clip_kind() == k, k
    for fn in ("write", "voice", "make"): monkeypatch.setattr(SH, fn, lambda *a, **k: pytest.fail("nothing of the Short may be started"))
    monkeypatch.setattr(M, "ask", lambda *a, **k: pytest.fail("no paid call"))
    for n, bad in enumerate(("clip_kling_5s", "", "CLIP_HEYGEN_768_5S ", "pic_google", "voice_el_v4")):
        setting("SHORT_CLIP_KIND", bad)
        assert "SHORT_CLIP_KIND" in LK.ready() and repr(bad.strip()) in LK.ready(), (bad, LK.ready())
        r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id=f"SHD7X{n}")
        assert r["ok"] is False and r["skipped"] == "form_d" and "SHORT_CLIP_KIND" in r["why"], r
        assert _rows(f"SHD7X{n}") == [] and not [x for x in core.store().rows("Specials") if x.get("id") == f"SHD7X{n}"], bad      # nothing paid, nothing on record
    with pytest.raises(ValueError, match="SHORT_CLIP_KIND"): LK.clip("f1.png", "leaves stream past", "c1.mp4", "SHD7X", "sheet.png")      # never bought on a guess


def test_a_reference_kind_gets_the_sheet(monkeypatch, tmp_path, setting):
    setting("SHORT_PICTURE_MEND_ON", "FALSE")
    assert {k for k in KINDS if SK.KINDS[k]["max_refs"] > 0} == {"clip_h3max_768_3s", "clip_omni_720_3s"}      # as on the sample card
    for n, kind in enumerate(k for k in KINDS if "_wide_" not in k):      # a wide clip is a long film's: beside an upright start picture it is refused for its shape
        setting("SHORT_CLIP_KIND", kind); ep = f"SHD7R{n}"
        _bought, shots, sheet, err = _make(tmp_path, monkeypatch, setting, ep); assert err is None, (kind, err)
        clips = list(LT.CLIPS); paid = [s for s in shots if s.get("type") == "kling" and s.get("src") == "picture"]
        assert len(paid) >= 1 and [c["i"] for c in clips] == [s["i"] for s in paid], (kind, [c["i"] for c in clips])      # every paid clip, each once, through the door
        for c in clips:
            assert c["kind"] == kind and c["start"] == os.path.join(str(tmp_path / ep), f"f{c['i']}.png"), c          # started on its own picture
            assert c["refs"] == ([sheet] if SK.KINDS[kind]["max_refs"] > 0 else []), c                            # the sheet where the kind takes references - and only there
            assert c["text"].isascii() and "\n" not in c["text"] and 0 < len(c["text"]) <= SK.TEXT_MOST, c
        rows = [r for r in _rows(ep) if r["item"] == "hero_clip"]
        assert len(rows) == len(clips) and all(float(r["units"]) == SL.SECONDS[kind] for r in rows), (kind, rows)      # on record by the kind's own seconds


def test_a_refused_clip_fails_the_short_and_it_is_owed(monkeypatch, tmp_path, setting):
    setting("SHORT_PICTURE_MEND_ON", "FALSE")
    # the clip comes back in another shape than its start picture: the Short is not made of it
    monkeypatch.setattr(CL, "shape_ok", lambda clip, picture: (False, "the clip is 1280 x 720, its start picture 720 x 1280"))
    _b, _s, _sheet, err = _make(tmp_path, monkeypatch, setting, "SHD7S"); assert isinstance(err, RuntimeError) and "1280 x 720" in str(err) and "shape" in str(err), err
    monkeypatch.undo()
    # the seller refuses the clip: the whole run fails, nothing is booked for the clip, and the Short is not counted as made
    _d_run(monkeypatch, tmp_path, setting); real = SL.buy; asked = []
    def refuse(kind, *a, **k):
        if kind.startswith("clip_"): asked.append(kind); raise RuntimeError(f"{kind}: the seller refused - nothing billed")
        return real(kind, *a, **k)
    monkeypatch.setattr(SL, "buy", refuse)
    before = SH.made_this_month()
    r = SH.run(force=True, publish=False, now=core.now_utc(), episode_id="SHD7F")
    assert r["ok"] is False and "the seller refused" in str(r.get("why")), r
    assert asked and set(asked) == {"clip_heygen_768_5s"}
    row = [x for x in core.store().rows("Specials") if x.get("id") == "SHD7F"][-1]
    assert str(row["status"]).startswith("FAILED") and not SH._made(row) and SH.made_this_month() == before      # owed: the month's count does not hold it
    assert not [x for x in _rows("SHD7F") if x["item"] == "hero_clip" and float(x.get("usd") or 0) > 0]          # a refused clip is not billed
