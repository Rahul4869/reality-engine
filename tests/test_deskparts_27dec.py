"""27 Dec 2026: the desk's paper brings its own shots, covers, title, words under the film, chapters and tags: they are taken as they stand, what is missing is made as for any film, and what breaks a law is named before anything starts."""
import datetime as dt, json, os, subprocess
import pytest
from whatifs import clickrules as CK, comicfilm as CF, comicwrite as CW, core, setfilm as SF, stagejob as SJ, stagewrite as SW
from tests.test_comicfilm import NOW, road, made_steps, row  # noqa: F401
from tests.test_deskvoices_27dec import desk, paper as desk_paper  # noqa: F401
from tests.test_stagewrite import Planted, a_row

TITLE = "What If Your Spoons Obeyed You?"
WORDS = "alpha bravo counts copper spoons before breakfast today".split()
def lines(): return [{"say": " ".join(WORDS[:7] + [f"number{i}"]), "who": ("hero", "Nina")[i % 2], "place": "kitchen", "tone": "calm", "face": "calm", "seen": "he stands by the fridge", "takes": 2 if i == 3 else 1} for i in range(10)]
def rows(): return [SW.norm(a_row(i, w, l), lines(), [{"place": "kitchen", "set": "kitchen"}], {"hero", "nina"}) for i, l in enumerate(lines()) for w in (0, 4)]
def order(): return {k: {"line": n, "hero": "hero", "hero_face": "sly", "other": "Nina", "other_face": f, "thing": "a note", "words": w} for k, n, f, w in (("a", 0, "scared", "HANDS OFF"), ("b", 2, "angry", "ONE LEFT"))}
def whole(**kw): return dict({"title": TITLE, "lines": lines(), "rows": rows(), "cover_order": order(), "desc": "Two people and a drawer.", "tags": ["what if", "spoons"], "chapters": [{"name": f"Part {k}", "line": k} for k in range(8)], "paper": {"people": [{"name": "hero"}, {"name": "Nina"}]}}, **kw)

def lay(**kw):
    from tools import paper_rows as PR
    st = core.store()
    if any(r.get("id") == "kettle" and r.get("kind") == "comicown" for r in st.rows("Stories")): st.update("Stories", "id", "kettle", {"kind": "gone", "id": "old"})
    raw = {k: v for k, v in whole(**kw).items() if v is not None}; [st.append("Stories", [dict(r, ts=core.iso(NOW))]) for r in PR.paper_rows("comicown", "kettle", json.dumps(raw))]; return raw

class Writer(Planted):
    rooms = staticmethod(lambda *_: {"rooms": [{"place": "kitchen", "set": "kitchen"}]})
    def chapters(self, prompt): return {"chapters": [{"name": f"Bit {k}", "line": k} for k in range(8)]}

@pytest.fixture
def spoken(desk, setting, monkeypatch):
    """The desk's stage film: its voices are bought, its drawing machines and its writer are stand-ins."""
    from whatifs import publish as PUB
    setting("COMIC_DRAWER", "stage"); monkeypatch.setattr(CK, "covers", lambda p, script, wd, n, **k: desk.covers.append(script.get("cover_order")) or CF.stage_covers(p, script, wd)); monkeypatch.setattr(CK, "chapters_fix", lambda ch: ch); monkeypatch.setattr(CF, "CH_LEAST_S", 1.0)      # a made-up film lasts half a minute
    desk.covers, desk.stage, desk.tags, desk.writer = [], [], [], Writer(); monkeypatch.setattr(CW, "_door", desk.writer)
    def scenes(p, sc, v, wd, now=None):
        desk.stage.append(sc); out = os.path.join(wd, "silent.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=640x360:r=25", "-t", f"{v['seconds']:.3f}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", out], check=True); return out
    monkeypatch.setattr(SJ, "scenes", scenes); up = PUB.yt_upload; monkeypatch.setattr(PUB, "yt_upload", lambda path, title, desc, tags, **k: desk.tags.append(tags) or up(path, title, desc, tags, **k))
    lay(rows=None, chapters=None); r = SF.run(NOW, by_hand=True); assert r["ok"], r; setting("LONG_ALONE", "comic kettle"); return desk

def voices(d): return sum(c[0] == "voice" for c in d.calls)

def test_the_driver_is_the_elderly_woman_in_every_film():
    assert CF.cast_voices(["driver", "clerk"], [{"name": "clerk", "voice": "WOMAN"}]) == {"driver": "OLDWOMAN", "clerk": "WOMAN"}

def test_the_parts_the_desk_brings_are_taken_as_they_stand(spoken):
    raw = lay(); n = voices(spoken); r = SF.run(NOW, by_hand=True); assert r["ok"], r
    assert not spoken.writer.log and voices(spoken) == n and not [c for c in spoken.calls if c[0] == "script"]
    assert spoken.stage[0]["rows"] == raw["rows"] and spoken.stage[0]["lines"] == raw["lines"] and spoken.covers[0] == raw["cover_order"]
    how, title, desc = spoken.up[0]; assert how == "private" and title == TITLE and desc.startswith("Two people and a drawer.") and "0:00 Part 0" in desc and "One wish" not in desc and spoken.tags == [["what if", "spoons"]]

def test_what_is_missing_is_made_as_for_any_film_and_no_word_is_written_anew(spoken):
    raw = lay(rows=None, chapters=None, desc=None, tags=None); r = SF.run(NOW, by_hand=True); assert r["ok"], r
    s = set(spoken.writer.steps()); assert {"rooms", "shots", "chapters"} <= s <= {"rooms", "shots", "reshoot", "chapters"}
    assert spoken.stage[0]["lines"] == raw["lines"] and spoken.stage[0]["rows"] and spoken.covers[0] == raw["cover_order"] and "0:00 Bit 0" in spoken.up[0][2] and spoken.tags[0] and spoken.up[0][1] == TITLE

@pytest.mark.parametrize("part, bad", [("title", "Spoons"), ("title", None), ("desc", "Here [TODO] come the words"), ("tags", ["x" * 501]), ("chapters", [{"name": "Only one", "line": 0}]),
                                       ("cover_order", dict(order(), a=dict(order()["a"], words="far too many words here"))), ("rows", [dict(x, light="moonbeam") if i == 5 else x for i, x in enumerate(rows())])])
def test_a_part_that_breaks_a_law_is_named_and_nothing_starts(spoken, setting, capsys, part, bad):
    lay(**{part: bad}); n = len(spoken.calls); capsys.readouterr(); r = SF.run(NOW, by_hand=True); out = capsys.readouterr().out
    assert not r.get("ok") and part in r["why"] and part in out and len(spoken.calls) == n and not spoken.writer.log and not spoken.stage and not spoken.up
    assert "moonbeam" not in out and "too many words" not in out and "Only one" not in out and (part != "rows" or "row 5" in out)      # a public log: the part and its number, never its words
    lay(); assert SF.run(NOW, by_hand=True)["ok"]      # mended, the same voices serve

def test_a_shot_that_the_real_voice_makes_too_long_is_named_not_cut_in_silence(spoken):
    t = [r for r in rows() if (r["line"], r["word"]) not in ((4, 4), (5, 0), (5, 4))]; lay(rows=t); r = SF.run(NOW, by_hand=True); assert not r.get("ok") and "row 8" in r["why"] and not spoken.stage
    t[8] = dict(t[8], own="tow"); lay(rows=t); assert SF.run(NOW, by_hand=True)["ok"] and spoken.stage[0]["rows"] == t      # a moment typed by hand lasts as long as it lasts

def test_parts_that_could_not_be_written_leave_the_voices_open(spoken, monkeypatch):
    lay(rows=None); n = voices(spoken); monkeypatch.setattr(CW, "_door", lambda *a, **k: {"nothing": 1}); r = SF.run(NOW, by_hand=True); assert not r.get("ok") and desk_paper()["step"] == "spoken" and not spoken.stage
    monkeypatch.setattr(CW, "_door", spoken.writer); r = SF.run(NOW, by_hand=True); assert r["ok"] and voices(spoken) == n

def test_the_desk_sees_every_fault_before_the_rows_are_written():
    from tools import paper_rows as PR
    assert PR.too_long("comicown", whole(rows=rows()[:0] or None, chapters=None)) == []
    got = PR.too_long("comicown", whole(title="Spoons", desc="Here [TODO] come the words", rows=None, chapters=None)); assert [g.split(":")[0] for g in got] == ["title", "title", "desc"]

def test_a_film_of_the_desk_is_never_made_public_by_a_later_job(spoken, setting, monkeypatch):
    lay(); real = SJ.scenes; monkeypatch.setattr(SJ, "scenes", lambda *a, **k: (_ for _ in ()).throw(CF.Waits("the job's time is used: goes on from here"))); SF.run(NOW, by_hand=True); fid = desk_paper()["id"]; assert CF.current()["id"] == fid
    monkeypatch.setattr(SJ, "scenes", real); setting("LONG_ALONE", ""); setting("PAUSED", "FALSE"); setting("COMIC_ON", "TRUE"); r = SF.run(NOW + dt.timedelta(hours=9)); assert r["id"] == fid and [u[0] for u in spoken.up] == ["private"]
