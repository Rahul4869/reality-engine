"""27 Dec 2026, from six practice days in which no long film came out: two jobs that take one idea in one second, and a finished film whose page of stills held 23 of 24. Offline."""
import json, subprocess
import pytest
from whatifs import comiccheck as CK, comicfilm as CF, storyshort as ST
from tests.test_comicfilm import NOW, bought_drawings, paper, road      # noqa: F401  (fixtures)


def _between(monkeypatch, other):
    """`other` (the second job) runs whole just before this job's first write."""
    real, once = CF._keep, []
    def keep(p, now=None):
        if not once: once.append(1); other()
        return real(p, now)
    monkeypatch.setattr(CF, "_keep", keep)

def _open(): return [(r["id"], d["idea"], d["step"]) for r, d in paper() if not r["short_id"]]
def _go(w, now): return CF._go_on(CF._paper(w, now, ahead=True), now, None, idea=w[0])

@pytest.fixture
def lanes(road, monkeypatch, setting):
    from whatifs import governor as G
    from whatifs.org import finance as FIN
    monkeypatch.setattr(FIN, "wide_run", lambda *a, **k: ("closed", "closed")); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); wrote = []
    monkeypatch.setattr(CF, "_write", lambda p, *a, **k: wrote.append(p["id"])); return wrote


def test_the_film_job_leaves_an_idea_the_writer_took_first_and_takes_the_next(lanes, monkeypatch):
    _between(monkeypatch, lambda: _go(CF.ideas(), NOW)); p = CF.begin(NOW)
    assert p["idea"] == "idea-spoon" and sorted(x[1] for x in _open()) == ["idea-kettle", "idea-spoon"] and len({r["id"] for r, d in paper()}) == len(paper())
    assert {x["id"]: json.loads(x["json"])["state"] for x in ST.rows("comicidea")} == {"idea-kettle": "taken", "idea-spoon": "taken"}

def test_the_writer_leaves_an_idea_the_film_job_took_first_and_pays_nothing(lanes, monkeypatch):
    w = CF.ideas(); _between(monkeypatch, lambda: CF.begin(NOW))
    assert _go(w, NOW) == "gone" and lanes == [] and [x[1:] for x in _open()] == [("idea-kettle", "script")]
    d = CF.current(); CF._dropped(d, "broken: x", NOW); assert [x[0]["id"] for x in CF.ideas()] == ["idea-kettle", "idea-spoon"]      # the closed second row holds the idea from nobody

@pytest.mark.parametrize("sec", [602.0, 563.8])
def test_the_page_of_stills_is_whole_at_every_length(sec, tmp_path):
    import cv2
    film = str(tmp_path / "f.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=32x18:r=5", "-t", str(sec), "-preset", "ultrafast", "-pix_fmt", "yuv420p", film], check=True)
    assert cv2.imread(CK.page(film, sec, str(tmp_path / "p.jpg"))) is not None

def test_no_cover_is_begun_when_the_job_has_no_time_left_for_it(road, monkeypatch):
    from whatifs import comiccheck, setfilm as SF, shorts2 as SH
    left, laid, look, lay = [100], [], comiccheck.verdict, CF.covers
    monkeypatch.setattr(SH, "time_left_min", lambda *a, **k: left[0]); monkeypatch.setattr(comiccheck, "verdict", lambda *a, **k: left.__setitem__(0, 5) or look(*a, **k)); monkeypatch.setattr(CF, "covers", lambda *a: laid.append(1) or lay(*a))
    p = CF.begin(NOW)
    with pytest.raises(SF.Waits): CF.make(p, str(CF._wd(p)), NOW)
    assert laid == []; left[0] = 100; monkeypatch.setattr(comiccheck, "verdict", look); CF.make(p, str(CF._wd(p)), NOW); assert laid == [1]
