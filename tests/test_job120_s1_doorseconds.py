"""Job 120 seam 1: the seconds that K83 buys once a film for a no that names none are kept with the film, so that the cover (K82) of the door's no has them at the next job too (a cover that waited, a film joined again). Offline."""
from whatifs import badsecond as BAD, comiccheck as CC, comicfilm as CF, publicdoor as DOOR


def test_the_doors_no_keeps_its_paid_seconds_at_the_next_job(tmp_path, monkeypatch, setting):
    setting("COVER_OVER_ON", "TRUE"); (tmp_path / "film.mp4").write_bytes(b"x"); asked = []
    monkeypatch.setattr(CC, "covered_look", lambda path, what, fid, secs, **k: asked.append(what) or [12.0]); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    monkeypatch.setattr(CF, "mend", lambda *a, **k: (_ for _ in ()).throw(AssertionError("the whole film was drawn again")))
    p = {"id": "F8", "title": "T"}; DOOR.record("F8", "fail", {"why": "the lamp is hard to read", "faults": ["the lamp is hard to read"]})
    door_no = lambda: DOOR._ev(DOOR._rows("F8", DOOR.VERDICT)[-1])      # as comicfilm.make reads it, each job anew
    first = door_no(); assert CF._again(p, {"rows": []}, str(tmp_path), first, {"seconds": 60.0}) is False and BAD.sort(BAD.faults_of(first))[1]
    again = door_no(); assert CF._again(p, {"rows": []}, str(tmp_path), again, {"seconds": 60.0}) is False      # the cover waited: the next job reads the same no
    assert len(asked) == 1 and BAD.sort(BAD.faults_of(again))[1] == [(12.0, "at 12 s: the lamp is hard to read")]      # paid once, and its seconds are still there
