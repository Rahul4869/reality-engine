"""JOB 105 (1 Jan 2027), list A items 6, 7 and 10: the month's extra place goes to the film begin() really takes, a month of one film is not kept for a hit,
and the deep voice is lifted once from the untouched voice however often the sound is made. Offline, made-up ideas only."""
import datetime as dt, json, os, subprocess
import numpy as np
import soundfile as sf
from whatifs import comicfilm as CF, core, phonesound as PH, storyshort as ST
from tests.test_comicfilm import NOW, road      # noqa: F401  (fixture: the ideas idea-kettle and idea-spoon wait)
from tests.test_job98_stops import month, _paper_row, _mark_first, _begun      # noqa: F401

D28 = dt.datetime(2026, 12, 28, 9, tzinfo=dt.timezone.utc)


# ------------------------------------------------------------------ ITEM 6: the hit's place is not taken by another film
def test_a_full_month_with_an_ordered_paper_gives_no_place_above_the_number_when_begin_would_not_take_the_hit(month):
    _begun(6, dt.datetime(2026, 12, 2, 9, tzinfo=dt.timezone.utc)); _mark_first("idea-spoon")
    _paper_row("SCORD", step="ordered")                           # a plain paper that waits for its order: begin() takes it before any idea
    ok = CF.room(D28); p = CF.begin(D28)
    assert p and p["id"] == "SCORD" and not p.get("first")       # begin's own order
    assert not ok                                                 # so the one place above the number was not for it


def test_a_full_month_with_an_owed_film_gives_no_place_above_the_number(month):
    _begun(6, dt.datetime(2026, 12, 2, 9, tzinfo=dt.timezone.utc)); _mark_first("idea-spoon")
    _paper_row("SCOWE", step="pictures", short="none: waited out", owed=True, idea="idea-owed")
    core.store().append("Stories", [{"ts": core.iso(NOW), "kind": CF.IDEA, "id": "idea-owed", "json": json.dumps({"title": "The Owed Chair", "wish": "a chair that waits", "state": "waiting", "kept": "SCOWE"})}])
    ok = CF.room(D28); p = CF.begin(D28)
    assert p and p["id"] == "SCOWE" and not p.get("first")
    assert not ok


def test_a_full_month_still_gives_the_hit_its_place_when_begin_takes_the_hit(month):
    _begun(6, dt.datetime(2026, 12, 2, 9, tzinfo=dt.timezone.utc))
    _paper_row("SCHIT", step="ordered", first=True)               # the hit's own paper is the one begin() takes
    ok = CF.room(D28); p = CF.begin(D28)
    assert ok and p["id"] == "SCHIT"


# ------------------------------------------------------------------ ITEM 7: a month of one film
def test_a_month_of_one_film_is_not_kept_for_a_hit(month, monkeypatch):
    from whatifs import governor as G
    monkeypatch.setattr(G, "comic_month", lambda: 1)
    assert CF.room(dt.datetime(2026, 12, 5, 9, tzinfo=dt.timezone.utc))      # its only place: an ordinary idea takes it on the 5th
    monkeypatch.setattr(G, "comic_month", lambda: 2)
    _begun(1, dt.datetime(2026, 12, 2, 9, tzinfo=dt.timezone.utc))
    assert not CF.room(dt.datetime(2026, 12, 5, 9, tzinfo=dt.timezone.utc))  # two a month: the last is still kept for a hit until the 25th


# ------------------------------------------------------------------ ITEM 10: the deep voice is lifted once
SR = 48000


def _voice(path, under_db):
    """The narrator's line, then a giant's line whose phone part stands under_db under it (made-up noise and a 70 Hz hum)."""
    nar = {"line": 0, "who": "", "start": 0.2, "end": 2.2, "text": "so", "words": [{"w": "so", "s": 0.2, "e": 2.2}]}
    gi = {"line": 1, "who": "Giant", "start": 2.6, "end": 4.6, "text": "no", "words": [{"w": "no", "s": 2.6, "e": 4.6}]}
    n = 5 * SR; y = np.zeros(n); i, j = int(2.6 * SR), int(4.6 * SR); a, b = int(0.2 * SR), int(2.2 * SR); g = np.random.default_rng(3)
    y[a:b] = 0.1 * PH.band(g.standard_normal(b - a), SR, 400, 4000)
    t = np.arange(j - i) / SR; y[i:j] = 0.3 * np.sin(2 * np.pi * 70 * t) + 10 ** (-under_db / 20) * 0.1 * PH.band(g.standard_normal(j - i), SR, 400, 4000)
    sf.write(path, np.stack([y, y], 1).astype(np.float32), SR); return [nar, gi]


def test_the_sound_made_twice_lifts_the_deep_voice_once(tmp_path, monkeypatch, setting):
    from whatifs import stagesound as SO
    for c in ("PHONE_BLOW_ON", "VOICE_SAME_ON"): setting(c, "FALSE")
    setting("DEEP_VOICE_ON", "TRUE"); monkeypatch.setattr(CF, "papers", lambda: [])
    wd = str(tmp_path); vp = os.path.join(wd, "voice.wav"); units = _voice(vp, 16.0); raw = sf.read(vp)[0]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=64x36:r=30", "-t", "5", "-c:v", "libx264", "-preset", "ultrafast", os.path.join(wd, "silent.mp4")], check=True)
    def bed(script, clock, total, fid, path, rate):
        SO.LAST["blows"] = []; sf.write(path, np.zeros(int(total * rate), np.float32), rate); return []
    monkeypatch.setattr(CF, "bed", bed)
    p = {"id": "DEEP1"}; v = {"seconds": 5.0, "clock": CF.clock_of(units), "units": units}; script = {"rows": [], "plan": {"palette": "warm"}, "painted": {}}
    CF.sound(p, script, v, wd, reader=lambda _p: None)
    first, lift1 = sf.read(vp)[0], p["deep_lines"][0]["lift_db"]
    assert 0 < lift1 <= PH.DEEP_LIFT_MOST_DB and not np.allclose(first, raw, atol=1e-4)      # lifted once
    CF.sound(p, script, v, wd, reader=lambda _p: None)
    again = sf.read(vp)[0]
    assert p["deep_lines"][0]["lift_db"] == lift1 and np.allclose(again, first, atol=1e-5)      # made anew: the same one lift, from the untouched voice
    i, j = int(2.6 * SR), int(4.6 * SR); phone = lambda y: PH._db(PH.band(y[i:j].mean(1), SR, PH.PHONE_HZ))
    assert phone(again) - phone(raw) <= PH.DEEP_LIFT_MOST_DB + 0.5                              # at most 5 dB in all
