"""2 Jan 2027, part A "words" 1, 5, 6 and 8: the words under a post, a Short's cover, its days, and the long film's covers. Offline, made-up words only."""
import json, os
import pytest
from PIL import Image, ImageDraw
from whatifs import cellmoves as CM, clickrules as CK, comicfilm as CF, core, hourfilm as HF, loudcover as LC, paintfilm as PF, release as REL, scenecut as SC, seo as SEO
from tests.test_paintedcover_27dec import DRAWN_BG, TITLE, fake_drawer, near_bg, rig, script

STORY = {"id": "SHW", "kind": "short", "slate": "story:w", "title": "What If Your Kettle Could Fly?", "script": "Your kettle lifts off the stove. You watch it go."}
OLD = {"id": "SHT", "kind": "short", "title": "The Day the Moon Left", "script": "The Moon just left. You felt it in your knees."}


def _marks(text): return [w for w in text.split() if w.startswith("#")]


def test_no_credit_line_no_fixed_hashtag_and_short_tags_without_a_fixed_phrase(setting):
    setting("SHORT_HASHTAGS", "#whatif #science")
    for row in (STORY, OLD):
        tx = REL.texts(row); yt = tx["youtube"]
        every = [yt["description"], tx["instagram"]["caption"], tx["facebook"]["description"]]
        assert not any("Original story" in t for t in every), every
        for t in every:
            assert 1 <= len(_marks(t)) <= 3 and "#whatif" not in t and "#science" not in t, t
        assert "what if" not in yt["tags"] and "whatif" not in yt["tags"] and not any(t.startswith(("what if ", "what would ", "what to do ")) for t in yt["tags"]), yt["tags"]
        assert len(",".join(yt["tags"])) <= SEO.TAGS_MAX <= 200
    assert REL.HOW in REL.texts(OLD)["youtube"]["description"]      # how it was made still stands
    setting("SHORT_HASHTAGS", ""); assert not _marks(REL.texts(STORY)["youtube"]["description"] + " " + REL.texts(OLD)["instagram"]["caption"])


def test_the_channel_words_are_its_name_alone_and_a_night_film_is_tagged_with_its_films_own_words(setting):
    setting("CHANNEL_NAME", "Lantern Orchard"); assert SEO.channel_keywords() == '"Lantern Orchard" lanternorchard'
    got = HF.night_tags(["What if your kettle could fly?", "What if the lantern spoke?"]); assert "kettle" in got and "lantern" in got and len(got) <= 8 and not any("stories" in t or "sleep" in t for t in got)


def _drawn_text(monkeypatch):
    seen = []; real = ImageDraw.ImageDraw.text
    monkeypatch.setattr(ImageDraw.ImageDraw, "text", lambda self, xy, text, *a, **k: seen.append(str(text)) or real(self, xy, text, *a, **k)); return seen


def test_a_shorts_cover_is_in_capitals_without_quotation_marks(tmp_path, monkeypatch):
    frame = str(tmp_path / "f.png"); Image.new("RGB", (1080, 1920), (60, 90, 120)).save(frame); seen = _drawn_text(monkeypatch)
    said = [{"who": "hero", "text": '"Do not open it."', "start": 0.5, "end": 2.0}, {"who": "hero", "text": "It was never mine.", "start": 2.0, "end": 4.0}]
    SC.cover(frame, "What if a box hummed?", str(tmp_path / "c.jpg"), said=said, hero=("hero",))
    drawn = " ".join(seen); assert drawn and drawn == drawn.upper() and '"' not in drawn and "OPEN" in drawn


def test_a_child_is_not_the_main_face_of_a_shorts_cover(tmp_path, monkeypatch):
    sc = {"paper": {"people": [{"name": "Nia", "age": "8"}, {"name": "Omar", "age": "30"}]}, "lines": [{"who": "Nia"}, {"who": "Omar"}],
          "rows": [{"line": 0, "who": [{"person": "Nia"}, {"person": "Omar"}], "camera": {"on": "Nia"}}, {"line": 1, "who": [{"person": "Omar"}], "camera": {"on": "Omar"}}]}
    said = [{"line": 0, "start": 0.0, "end": 2.0}, {"line": 1, "start": 2.0, "end": 4.0}]
    assert SC.child_seen(sc, said, 1.0) and not SC.child_seen(sc, said, 3.0) and not SC.child_seen(sc, [], 1.0)
    monkeypatch.setattr(SC.subprocess, "run", lambda *a, **k: None); monkeypatch.setattr(SC, "readable", lambda shot: {"ok": True}); monkeypatch.setattr(SC, "strong_seconds", lambda *a: [1.0, 3.0])
    assert SC.cover_frame("s.mp4", 4.0, str(tmp_path), 0.5, "x.png", lambda t: SC.child_seen(sc, said, t))[0] == 3.0
    assert SC.cover_frame("s.mp4", 4.0, str(tmp_path), 0.5, "x.png")[0] == 0.5


def test_the_shorts_of_a_film_go_out_on_days_1_3_and_5():
    assert [SC.after_d(n) for n in (1, 2, 3)] == [1, 3, 5] and core.DEFAULTS["SCENE_AFTER_D"][0] == "1,3,5" and SC.AFTER_D == (1, 3, 5)
    assert "0,2,4" in CM.OLD_STANDARDS["SCENE_AFTER_D"]


def test_a_cover_the_painter_fails_is_a_picture_of_the_film_and_not_the_drawing(tmp_path, monkeypatch):
    bought, _looked = rig(tmp_path, monkeypatch, look_mode="no")
    monkeypatch.setattr(CF, "plain_cover", lambda sc, wd, k, out: Image.new("RGB", (1280, 720), (10, 200, 10)).save(out) or out, raising=False)
    out = CK.covers({"id": "FW", "title": TITLE}, script(), str(tmp_path), 2, fake_drawer([]))
    assert len(bought) == 3 and all(near_bg(p, (10, 200, 10)) and not near_bg(p, DRAWN_BG) for p in out)


def test_the_stills_of_a_film_carry_no_letters(tmp_path, monkeypatch):
    def grab(cmd, **k): Image.new("RGB", (1280, 720), (80, 80, 160)).save(cmd[-1])
    for mod in (CF, PF): monkeypatch.setattr(mod.subprocess, "run", grab)
    from whatifs import comicshots as CS
    monkeypatch.setattr(CS, "spans", lambda rows, clock, fps: [(0, 50) for _ in rows]); monkeypatch.setattr(PF, "shot_times", lambda s, v=None: [(0.0, 2.0), (2.0, 4.0)]); monkeypatch.setattr(PF, "_shot_scores", lambda s, v: [2, 1])
    (tmp_path / "voice.json").write_text(json.dumps({"clock": {}}), encoding="utf-8"); seen = _drawn_text(monkeypatch)
    sc = {"rows": [{"kind": "scene", "who": [{"person": "hero"}], "camera": {"size": "face", "on": "hero"}}]}
    got = CF.stage_covers({"id": "F", "title": TITLE}, sc, str(tmp_path)); PF.still_cover({"id": "F", "title": TITLE}, sc, str(tmp_path), 1)
    assert len(got) == CF.COVERS and all(os.path.isfile(p) for p in got) and seen == []


def _cand(tmp_path, n, moment=None, faults=()):
    f = str(tmp_path / f"loud{n}.jpg"); Image.new("RGB", (1280, 720), (40 * n, 60, 60)).save(f)
    return {"n": n, "path": f, "faults": list(faults), "facts": {"pull": 9.0 - n}, "idea": {"moment": moment or f"deed {n}", "thing_giant": moment or f"thing {n}", "from_line": 1 if moment else n}}


def test_the_third_cover_differs_from_both_and_stands_on_his_card(tmp_path, monkeypatch):
    a, b, twin, c = _cand(tmp_path, 1), _cand(tmp_path, 2), _cand(tmp_path, 3, "deed 1"), _cand(tmp_path, 4)
    twin["idea"] = dict(a["idea"])
    assert not LC._three([a, b, twin]) and LC._three([a, b, c])
    LC.pick([a, b, twin], str(tmp_path), "FT"); assert LC.third(str(tmp_path)) == []      # a twin of one of the two is no third
    LC.pick([a, b, twin, c], str(tmp_path), "FT"); assert LC.third(str(tmp_path)) and CK.row("FT")["cover3"]["n"] == 4
    from whatifs import publish as PUB
    monkeypatch.setattr(CK, "_covers", lambda fid: str(tmp_path)); monkeypatch.setattr(PUB, "drive_upload", lambda path, name: (name, ""))
    assert len(CK._thumb_links("FT")) == 3
