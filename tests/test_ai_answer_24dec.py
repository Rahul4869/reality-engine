"""24 Dec 2026: YouTube asks "altered or synthetic?" only for what looks REAL (Help 14328491). A film of the story road is stylised 3D: the answer is no. Every other film keeps its yes. And a finished file names no program."""
import json, os, subprocess
import pytest
from whatifs import core, publish as PUB, release as REL, hdgate as HG, shorts2 as SH, storyshort as ST
from tests.test_v12_release import NOW, _bench, _checked_shorts, _no_faults, _quiet, _recs, _sent, _rc      # noqa: F401 - fixtures

STORY, REAL = {"id": "SH1", "slate": ST.MARK + "shoes"}, {"id": "SH2", "slate": ""}
TX = {"youtube": {"title": "t", "description": "d", "tags": []}}

def test_a_story_answers_no_and_every_other_film_answers_as_the_cell_says(setting):
    assert ST.told(STORY) and not ST.told(REAL)
    assert REL.ai_answer(STORY) is False and REL.ai_answer(REAL) is True and REL.ai_answer({}) is True
    body, want = REL.want_youtube(TX, REL.ai_answer(STORY)); assert body["status"]["containsSyntheticMedia"] is False and want["ai"] is False
    assert REL.want_youtube(TX)[1]["ai"] is True
    setting("AI_LABEL_DEFAULT", "FALSE"); assert REL.ai_answer(REAL) is False

def test_youtubes_own_label_on_a_film_that_answered_no_is_no_fault():
    assert REL.compare("youtube", {"ai": False}, {"ai": True})["ai"][0] == REL.KEPT and REL.compare("youtube", {"ai": False}, {"ai": False})["ai"][0] == REL.KEPT
    assert REL.compare("youtube", {"ai": True}, {"ai": False})["ai"][0] == REL.DRIFT      # a yes that was dropped is still one

@pytest.mark.parametrize("row,asked", [(STORY, False), (REAL, True)])
def test_what_goes_up_what_waits_at_the_gate_and_what_is_checked_all_ask_the_same(monkeypatch, tmp_path, row, asked):
    from whatifs import publicdoor as DOOR
    seen = {}; monkeypatch.setattr(DOOR, "ask", lambda *a, **k: None); monkeypatch.setattr(DOOR, "record_sent", lambda *a, **k: None); monkeypatch.setattr(DOOR, "record_adopted", lambda *a, **k: None)
    def stop(*a, **k): seen["sent"] = k["ai_label"]; raise KeyboardInterrupt
    monkeypatch.setattr(PUB, "orphan", lambda *a, **k: ""); monkeypatch.setattr(PUB, "yt_upload", stop)
    with pytest.raises(KeyboardInterrupt): REL._youtube(dict(row, script="{}"), str(tmp_path / "x.mp4"), "d", "", TX, None, NOW)
    monkeypatch.setattr(HG, "enter", lambda vid, kind, now, ai: seen.update(gate=ai) or False); REL._rebuild("v", NOW, REL.ai_answer(row))
    monkeypatch.setattr(PUB, "verify_upload", lambda vid, p, at, want: seen.update(back=want)); REL._adopted(row["id"], "v", REL.ai_answer(row))
    assert seen == {"sent": asked, "gate": asked, "back": asked}

def test_a_film_that_answered_no_passes_the_gate_without_a_label_being_set(monkeypatch):
    set_ = []; monkeypatch.setattr(PUB, "yt_set_label", lambda *a, **k: set_.append(a) or True); monkeypatch.setattr(PUB, "yt_status_full", lambda vid: {"privacyStatus": "private", "containsSyntheticMedia": False}); monkeypatch.setattr(PUB, "FAKE", False)
    assert PUB.verify_upload("v", "private", None, False) == [] and set_ == []

def test_the_finished_file_names_no_program(tmp_path, monkeypatch):
    p = lambda n: str(tmp_path / n)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=108x192:r=30:d=1.2", "-c:v", "libx264", "-pix_fmt", "yuv420p", p("a.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=d=1.2:r=48000", p("a.wav")], check=True)
    ass = tmp_path / "c.ass"; ass.write_text("[Script Info]\nScriptType: v4.00+\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize\nStyle: D,Arial,20\n[Events]\nFormat: Layer, Start, End, Style, Text\n", encoding="ascii"); monkeypatch.chdir(tmp_path)
    SH._assemble([{"start": 0, "end": 1}], [p("a.mp4")], p("a.wav"), "c.ass", ".", p("out.mp4"), 1.0)
    raw = open(p("out.mp4"), "rb").read(); assert not [m for m in (b"Lavf", b"Lavc", b"x264", b"libx264", b"ffmpeg") if m.lower() in raw.lower()]
    d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,nb_frames,sample_rate:format=duration", "-of", "json", p("out.mp4")], capture_output=True, text=True, check=True).stdout)
    assert [s["codec_name"] for s in d["streams"]] == ["h264", "aac"] and d["streams"][0]["nb_frames"] == "30"
