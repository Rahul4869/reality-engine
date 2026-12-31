"""DUET 20 finding 13: a Short's bought music piece is never paid again. Live, Drive names the kept file by an id that does not carry the Short's tag:
the row keeps the piece's own name beside the id, so the own-piece lookup finds it on any machine (a remake buys nothing). After its Cost_Log row, a
failure to keep it - Drive's upload, the Sheet's row - never drops the paid piece: it plays in this Short, and a remake on the same machine finds it
in the work folder. Fake mode (the fal stand-in of tests/test_tools_v_eleven.py; Drive answering with live-shaped ids)."""
import os, shutil
import numpy as np
import pytest
from whatifs import core, eleven as EL, publish as PUB
from tests.test_tools_v_eleven import fal, rows      # noqa: F401  (the fixture and the Cost_Log reader)


@pytest.fixture
def drive(monkeypatch):
    """Drive answering as it does live: an id that is not the file's name ('1Ab...'), the file fetched back by that id."""
    kept = {}
    def up(path, name, public=False, parent=None):
        fid = f"1AbCd{len(kept):03d}"; dst = os.path.join(PUB._fake_drive(), fid); shutil.copyfile(path, dst); kept[fid] = name
        return fid, "https://drive.usercontent.google.com/download?id=" + fid
    monkeypatch.setattr(PUB, "drive_upload", up)
    return kept


def _lib(): return core.store().rows("Sound_Library")


def _another_machine(): shutil.rmtree(os.path.join(core.WORK, "_sound_lib"), ignore_errors=True)


def _variety(monkeypatch):
    """The month's money lets a variety piece be bought (governor's h7 door open), so a lookup that misses the own piece buys again."""
    from whatifs import governor as G
    monkeypatch.setattr(G, "tool_on", lambda k: True); monkeypatch.setattr(G, "variety_left_usd", lambda *a, **k: 100.0)


def test_the_own_piece_is_found_by_a_live_drive_id(fal, drive, setting, monkeypatch):      # noqa: F811 (the fixture fal, imported above)
    setting("ELEVEN_SOUND_VARIANTS", "3"); _variety(monkeypatch)
    a = EL.piece("music", "A", 60, "SHF13A")
    assert a is not None and len(fal) == 1 and len(_lib()) == 1 and _lib()[0]["file"].startswith("drive:1AbCd000")
    _another_machine()
    b = EL.piece("music", "A", 60, "SHF13A")                       # the same Short made again, on another machine
    assert b is not None and len(fal) == 1 and len(rows("eleven_sound")) == 1 and np.allclose(a, b, atol=1e-3)      # read back from Drive, never bought again
    EL.piece("music", "A", 60, "SHF13B")                           # another Short: a variety piece may be bought, as before
    assert len(fal) == 2


def test_an_upload_that_fails_after_the_row_never_drops_the_paid_piece(fal, setting, monkeypatch):      # noqa: F811 (the fixture fal, imported above)
    setting("ELEVEN_SOUND_VARIANTS", "3"); _variety(monkeypatch)
    def down(path, name, public=False, parent=None): raise RuntimeError("drive upload 503")
    monkeypatch.setattr(PUB, "drive_upload", down)
    a = EL.piece("music", "A", 60, "SHF13C")
    assert a is not None and len(fal) == 1 and len(rows("eleven_sound")) == 1 and _lib() == []      # it plays in this Short
    assert EL.piece("music", "A", 60, "SHF13C") is not None and len(fal) == 1                      # a remake on this machine buys nothing


def test_a_row_that_was_not_written_never_drops_the_paid_piece(fal, setting, monkeypatch):      # noqa: F811 (the fixture fal, imported above)
    setting("ELEVEN_SOUND_VARIANTS", "3"); _variety(monkeypatch)
    monkeypatch.setattr(EL, "safe_append", lambda tab, rows_: False)
    a = EL.piece("music", "A", 60, "SHF13D")
    assert a is not None and len(fal) == 1 and _lib() == []
    assert EL.piece("music", "A", 60, "SHF13D") is not None and len(fal) == 1


def test_a_fake_rows_file_is_written_as_before(fal, setting):      # noqa: F811 (the fixture fal, imported above)
    EL.piece("music", "A", 60, "SHF13E")
    f = _lib()[0]["file"]; assert f.startswith("drive:sound_music_A_60_") and f.endswith(".wav") and "#" not in f
