"""RULES 39: the one biggest deed of a film is the greatest thing one hears. Offline; every piece and film here is made up."""
import hashlib
import json

import numpy as np
import pytest
import soundfile as sf

from whatifs import core, score as SC, storysound as SS
from tests.test_music29 import _build_script, _clear_store_music

SR = SS._SR
NAMES = {"epic_endgame_choir": 44.0, "epic_boss_battle": 17.0}


def _shelf(tmp_path, monkeypatch):
    """The two great pieces (quiet until their break, loud from it) and one even piece a mood."""
    d = tmp_path / "music"
    d.mkdir()
    pieces = []

    def put(name, mood, y, **extra):
        sf.write(str(d / f"{name}.wav"), y, SR)
        pieces.append(dict({"name": name, "file": f"{name}.wav", "moods": [mood], "sha256": hashlib.sha256((d / f"{name}.wav").read_bytes()).hexdigest()}, **extra))
    t = np.arange(int(90 * SR)) / SR
    for name, br in NAMES.items():
        put(name, "EPIC", np.where(t >= br, 0.8, 0.05) * np.sin(2 * np.pi * 220 * t), breaks_at=br)
    even = 0.2 * np.sin(2 * np.pi * 330 * t)
    for mood in ("EPIC", "MYSTERY", "TENDER", "PLAYFUL"):
        put(f"even_{mood.lower()}", mood, even)
    (d / "list.json").write_text(json.dumps({"pieces": pieces}), encoding="utf-8")
    monkeypatch.setattr(SS, "PIECES", str(d))
    SS.pieces.cache_clear()


def _film(deep_line):
    """240 s in four parts; a small moment early, the deep one at the end of `deep_line`, in a quiet, tender part."""
    lines = [{"move": "run", "pose": "run"}] * 6 + [{"face": "happy"}] * 6 + [{"face": "sad", "move": "hug", "pose": "hug"}] * 6 + [{"face": "happy"}] * 6
    script, clock, total = _build_script(lines, chapters=[{"name": f"p{k}", "line": 6 * k} for k in range(4)])
    moment = {"word": "", "at": 0.0, "build": [], "hit_sound": "slap", "face_from": 0.0, "face_to": 0.0}
    script["moments"] = [dict(moment, line=2, out_from=-0.7, out_to=0.0), dict(moment, line=deep_line, out_from=-2.0, out_to=0.0)]
    return script, clock, total


def _rising(seg):
    """The second at which the piece breaks out: the first loud tenth after a quiet one."""
    step = SR // 10
    peak = [float(np.abs(seg[i:i + step]).max()) for i in range(0, len(seg) - step, step)]
    return next((k / 10 for k in range(1, len(peak)) if peak[k] > 0.4 and peak[k - 1] < 0.1), None)


@pytest.mark.parametrize("heard, want", [(None, "epic_endgame_choir"), ("epic_endgame_choir", "epic_boss_battle")])
@pytest.mark.parametrize("deep_line", [14, 16])
def test_the_biggest_deed_takes_a_great_piece_which_breaks_on_the_blow_after_the_silence(tmp_path, monkeypatch, heard, want, deep_line):
    _clear_store_music()
    _shelf(tmp_path, monkeypatch)
    if heard:
        SS.remember("AN_EARLIER_FILM", "EPIC", heard)
    script, clock, total = _film(deep_line)
    blow = (deep_line + 1) * 10.0      # the end of the deep moment's line
    got = []
    real = SC.fetch_piece

    def spy(piece, mood, n, offset, seed):
        y = real(piece, mood, n, offset, seed)
        got.append(((piece or {}).get("name"), y))
        return y
    monkeypatch.setattr(SC, "fetch_piece", spy)
    out, laid = SC.wave(script, clock, total, "DEEP_FILM")
    assert laid[2][1] == f"music: EPIC {want}", laid
    assert [x[1].split()[2] for x in laid].count(want) == 1, laid      # the great piece is kept for the deed
    seg = got[2][1]
    assert _rising(seg) == pytest.approx(blow - 120.0, abs=0.15)      # it breaks out ON the blow
    at = lambda a, b: out[int(a * SR):int(b * SR)]
    assert np.abs(at(blow - 1.9, blow - 0.02)).max() == 0.0      # silent before it
    loud = lambda a, b: float(np.sqrt(np.mean(at(a, b) ** 2)))
    after = loud(blow + 0.1, blow + 2.0)
    assert after > 2 * max(loud(a, a + 2.0) for a in (5.0, 65.0, 190.0)), "the biggest deed is not the greatest thing one hears"

    # a film drawn again keeps what it played
    again, laid_again = SC.wave(script, clock, total, "DEEP_FILM")
    assert laid_again == laid and np.allclose(again, out)


def test_the_silence_before_the_last_moment_never_swallows_the_breaking_out(tmp_path, monkeypatch):
    """A later, small moment a few seconds after the deed: its 6 to 8 s without music ends at the deed."""
    _clear_store_music()
    _shelf(tmp_path, monkeypatch)
    script, clock, total = _film(14)
    script["lines"][14]["tone"] = "out"
    later = {"word": "", "at": 4.0, "build": [], "hit_sound": "slap", "out_from": -0.5, "out_to": 0.0, "line": 14}
    script["moments"].append(later)
    monkeypatch.setattr(SC, "_deep_of", lambda *a: (150.0, 148.0, 150.0))
    out, _laid = SC.wave(script, clock, total, "LATE_MOMENT")
    assert float(np.abs(out[int(150.1 * SR):int(151.0 * SR)]).max()) > 0.05


def test_on_our_stage_the_piece_breaks_on_the_strike_that_is_heard(tmp_path, monkeypatch, setting):
    """The mixer lays a drawn deed's own sound as the blow where it falls just before the moment: the music breaks there too."""
    from whatifs import stagesound as SO
    setting("SCORE_ON", "TRUE")
    _clear_store_music()
    _shelf(tmp_path, monkeypatch)
    script, clock, total = _film(14)
    script["moments"][1].update(at=-9.7, hit_sound="slap")      # it lands 0.3 s after its row's own slap
    for r in script["rows"]:
        r.update(camera={"size": "waist"}, kind="scene", set=r["place"])      # as our stage writes them
    script["rows"][14]["sound"] = "slap"
    asked = []
    real = SC.wave
    monkeypatch.setattr(SC, "wave", lambda *a, **k: asked.append(k.get("blow")) or real(*a, **k))
    SO.bed(script, clock, total, "STAGE_FILM", str(tmp_path / "bed.wav"), SR, lambda n: np.zeros(n), apart=True)
    struck = [b for b in SO.LAST["blows"] if b.get("deep")]
    assert struck and asked[-1] is not None and asked[-1][0] == pytest.approx(struck[0]["t"], abs=0.02), (asked, struck)


def test_a_painted_film_strikes_its_biggest_deed_too():
    from whatifs import stagesound as SO
    script, clock, _total = _film(14)
    script["moments"][1]["hit_sound"] = "slap"
    near = [{"t": 9.0, "name": "slap", "gain": 1.0}, {"t": 149.7, "name": "door_slam", "gain": 1.0}]
    assert SO.deep_strike(script, clock, near) == (149.7, "slap", 1)      # a shot's hit just before it IS the blow
    assert SO.deep_strike(script, clock, near[:1]) == (150.0, "slap", None)
    script["moments"][1]["hit_sound"] = ""
    assert SO.deep_strike(script, clock, near[:1]) is None and SO.deep_strike({}, clock, near) is None
