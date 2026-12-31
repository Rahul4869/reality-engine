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

@pytest.mark.parametrize("kind", ["long", "compilation", "casefiles"])
def test_the_look_of_a_long_film_decides_not_its_road(setting, kind):
    """Row L52. A compilation is cut from our own long films, so it has their look (25 Dec 2026)."""
    assert REL.ai_answer({"id": "SET1", "kind": "set"}) is False and REL.ai_answer({"id": "C1", "kind": kind}) is False
    setting("ART_STYLE", "photoreal"); assert REL.ai_answer({"id": "C1", "kind": kind}) is True and REL.ai_answer({"id": "SET1", "kind": "set"}) is False

@pytest.mark.parametrize("style,asked", [("toybox_noir", False), ("photoreal", True)])
def test_a_compilation_goes_up_with_the_answer_of_its_look(monkeypatch, setting, style, asked):
    from whatifs import publicdoor as DOOR, spinoff as SO
    setting("ART_STYLE", style); sent = []; monkeypatch.setattr(SO, "FAKE", False); monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "")); monkeypatch.setattr(DOOR, "record_sent", lambda *a, **k: None); monkeypatch.setattr(REL, "sha", lambda p: "x")
    monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: sent.append(k["ai_label"]) or "vid"); assert SO._publish_long("x.mp4", "t", "d", "CP1")["yt_id"] == "vid" and sent == [asked]

@pytest.fixture
def upload(monkeypatch):
    """up(film's row, YouTube's stored answer, has the gate a row of it?) = a private upload whose film the judge passed."""
    from whatifs import publicdoor as DOOR
    PUB.FAKE_FAULTS.clear(); monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "")); core.set_setting("AI_LABEL_DEFAULT", "TRUE")
    def up(row, stored, gate=True):
        vid = "yt" + row["id"]; core.store().append("Specials", [dict(row, kind=row.get("kind", "short"), yt_id=vid)])
        PUB._fake_put("youtube", vid, sent={"snippet": {"title": "t"}, "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": stored}}, fixed={})
        if gate: HG.enter(vid, "short", NOW, ai=stored)
        return vid
    yield up; PUB.FAKE_FAULTS.clear()

@pytest.mark.parametrize("row", [dict(STORY, id="SHD1"), {"id": "SETD1", "slate": "", "kind": "set"}])
@pytest.mark.parametrize("gate", [True, False])
def test_a_drawn_film_that_says_yes_is_put_right_before_it_opens(upload, row, gate):
    vid = upload(row, True, gate); assert HG.go_public(vid, NOW)[0]; got = PUB.yt_read(vid); assert (got["privacy"], got["ai"]) == ("public", False)

def test_a_drawn_film_the_gate_has_no_row_of_is_not_given_a_yes(upload):
    vid = upload(dict(STORY, id="SHD2"), False, gate=False); assert HG.go_public(vid, NOW)[0] and PUB.yt_read(vid)["ai"] is False

def _cards(vid): return [r["dedupe_key"] for r in core.store().rows("Owner_Actions") if vid in str(r.get("dedupe_key")) and r.get("status") in ("OPEN", "QUEUED")]

def test_a_yes_that_does_not_go_away_is_asked_away_for_six_hours_and_then_the_film_opens_with_one_card(upload, monkeypatch):
    """Row L52, ruling of 24 Dec: a film nobody opens is seen by nobody."""
    import datetime as dt
    vid = upload(dict(STORY, id="SHD3"), True); PUB.FAKE_FAULTS["youtube"] = {"ignore": ("label",)}; asked = []; real = PUB.yt_set_label; monkeypatch.setattr(PUB, "yt_set_label", lambda v, on=True: asked.append(on) or real(v, on)); at = lambda h: NOW + dt.timedelta(hours=h)
    for h in (1, 3, 6.9): HG.tick(at(h)); assert PUB.yt_read(vid)["privacy"] == "private" and HG.row(vid)["state"] == HG.WAITING and _cards(vid) == [], h      # six hours from the first refusal, not from the upload
    assert asked == [False] * 3; HG.tick(at(7)); HG.tick(at(8)); assert PUB.yt_read(vid)["privacy"] == "public" and len(asked) == 4 and _cards(vid) == [f"film_changed|{vid}|answer"]

def test_an_answer_that_could_not_be_read_in_between_gives_the_six_hours_no_second_start(upload, monkeypatch):
    import datetime as dt
    vid = upload(dict(STORY, id="SHD4"), True); PUB.FAKE_FAULTS["youtube"] = {"ignore": ("label",)}; real = PUB.yt_read; cap = core.S("HD_SHORT_CAP_MIN", float) / 60
    for n in range(0, 60):
        monkeypatch.setattr(PUB, "yt_read", (lambda v: {}) if n % 2 else real); HG.tick(NOW + dt.timedelta(hours=n))
        if HG.row(vid)["state"] != HG.WAITING: break
    assert real(vid)["privacy"] == "public" and n <= cap + 7

def test_the_answer_taken_on_a_later_try_opens_it_with_no_card(upload):
    import datetime as dt
    vid = upload(dict(STORY, id="SHD5"), True); PUB.FAKE_FAULTS["youtube"] = {"ignore": ("label",)}; HG.tick(NOW); PUB.FAKE_FAULTS.clear(); HG.tick(NOW + dt.timedelta(hours=1)); got = PUB.yt_read(vid); assert (got["privacy"], got["ai"]) == ("public", False) and _cards(vid) == []

@pytest.mark.parametrize("gate", [True, False])
def test_a_realistic_film_keeps_its_yes(upload, gate):
    vid = upload(dict(REAL, id="SHR1"), True, gate); assert HG.go_public(vid, NOW)[0] and PUB.yt_read(vid)["ai"] is True

def test_the_finished_file_names_no_program(tmp_path, monkeypatch):
    p = lambda n: str(tmp_path / n)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=108x192:r=30:d=1.2", "-c:v", "libx264", "-pix_fmt", "yuv420p", p("a.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=d=1.2:r=48000", p("a.wav")], check=True)
    ass = tmp_path / "c.ass"; ass.write_text("[Script Info]\nScriptType: v4.00+\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize\nStyle: D,Arial,20\n[Events]\nFormat: Layer, Start, End, Style, Text\n", encoding="ascii"); monkeypatch.chdir(tmp_path)
    SH._assemble([{"start": 0, "end": 1}], [p("a.mp4")], p("a.wav"), "c.ass", ".", p("out.mp4"), 1.0)
    raw = open(p("out.mp4"), "rb").read(); assert not [m for m in (b"Lavf", b"Lavc", b"x264", b"libx264", b"ffmpeg") if m.lower() in raw.lower()]
    d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,nb_frames,sample_rate:format=duration", "-of", "json", p("out.mp4")], capture_output=True, text=True, check=True).stdout)
    assert [s["codec_name"] for s in d["streams"]] == ["h264", "aac"] and d["streams"][0]["nb_frames"] == "30"
