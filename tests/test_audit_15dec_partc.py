"""JOB 24 C (the desk, 15 Dec 2026): no offline stand-in accepts what the real service refuses - each limit the repo records is kept by the code
where it is sent AND refused by the stand-in as the service refuses it. No keys, no network: fake mode."""
import os
import pytest
from whatifs import core, publish as PUB


@pytest.fixture(autouse=True)
def _clean():
    PUB.FAKE_FAULTS.clear(); yield; PUB.FAKE_FAULTS.clear()


def _file(tmp_path, name="c.mp4"):
    p = tmp_path / name; p.write_bytes(b"not a video, only bytes to hash"); return str(p)


def test_c_youtube_stand_in_refuses_a_title_or_description_youtube_refuses_and_the_code_never_sends_one(monkeypatch, tmp_path):
    """GAP (65c8fc7): YouTube answers 400 to a title over 100 characters or holding '<' / '>', and to a description over 5,000 bytes (hours.py
    DESC_MAX_BYTES, growth.py, clean_meta); the offline upload, title change and description change took anything. MENDED: the stand-in reads the
    snippet as sent and refuses as YouTube does; clean_meta keeps every real call inside the limits (proven here through the same doors)."""
    core.set_setting("ANTI_MYTH_ON", "FALSE")
    long_t, big_d = "T" * 130, "word " * 1500                                 # 130 characters; 7,500 bytes
    vid = PUB.yt_upload(_file(tmp_path), long_t, big_d + "<b>", ["what if"], short=True)      # the code's own cut keeps it inside: taken
    sent = PUB._fake_get("youtube", vid)["sent"]["snippet"]
    assert len(sent["title"]) <= 100 and len(sent["description"].encode()) <= 5000 and "<" not in sent["description"]
    assert PUB.yt_set_title(vid, long_t + "<x>") is True and PUB.yt_set_description(vid, big_d) is True
    monkeypatch.setattr(PUB, "clean_meta", lambda t, d, g: (t, d, list(g or [])))      # a caller that skipped the cut: the stand-in must refuse it
    with pytest.raises(RuntimeError, match="YouTube start 400: invalidTitle"):
        PUB.yt_upload(_file(tmp_path, "d.mp4"), long_t, "d", [], short=True)
    with pytest.raises(RuntimeError, match="invalidDescription"):
        PUB.yt_upload(_file(tmp_path, "e.mp4"), "fine", big_d, [], short=True)
    with pytest.raises(RuntimeError, match="'<' or '>'"):
        PUB.yt_upload(_file(tmp_path, "f.mp4"), "a < b title", "d", [], short=True)
    assert PUB._fake_get("youtube", "FAKE_d.mp4") == {} and PUB._fake_get("youtube", "FAKE_f.mp4") == {}      # a refused upload left no video behind
    assert PUB.yt_set_title(vid, long_t) is False and PUB.yt_set_description(vid, big_d) is False
    assert (PUB._fake_get("youtube", vid).get("fixed") or {}).get("description") != big_d                 # a refused change recorded nothing
    assert PUB._yt_refusal({"title": "T" * 100, "description": "x" * 5000}) == ""                         # the limits themselves are taken


def test_c_fal_stand_in_refuses_a_clip_length_or_size_outside_the_models_row_and_the_code_never_sends_one(monkeypatch, tmp_path):
    """GAP (65c8fc7): a clip model on fal refuses (422) a length outside its shortest and longest clip and a size its page does not list (the row's
    min_s, max_s and usd_s, read on the model's own page; PLATFORM_FACTS: 3 to 15 s); the offline clip took any length. MENDED: the stand-in reads
    the body the real call sends (clips.args of the row) and refuses as fal does, before any row; clips.secs keeps every real call inside."""
    from whatifs import media as MD, clips as CL
    core.set_setting("CLIP_VALUE_ON", "TRUE")
    r = CL.hero(); assert r is not None
    hi = int(r["max_s"])
    out = MD.animate(None, None, "a slow sunrise", str(tmp_path / "a.mp4"), "EPC1", hero=True, seconds=hi + 25)      # the code's own rounding: taken
    core.flush_costs(); assert any(x.get("episode_id") == "EPC1" for x in core.store().rows("Cost_Log"))      # the row is written for a clip that was taken
    assert os.path.isfile(out) and CL.args(r, "u", "p", hi + 25)["duration"] in (hi, str(hi))
    rows = lambda: [x for x in core.store().rows("Cost_Log") if x.get("episode_id") == "EPC2"]
    monkeypatch.setattr(CL, "secs", lambda row, want: int(want))                       # a caller that skipped the rounding: the stand-in must refuse it
    with pytest.raises(RuntimeError, match=r'fal result 422: .*"less_than_equal".*"duration"'):
        MD.animate(None, None, "a slow sunrise", str(tmp_path / "b.mp4"), "EPC2", hero=True, seconds=hi + 25)
    with pytest.raises(RuntimeError, match=r'"greater_than_equal"'):
        MD.animate(None, None, "a slow sunrise", str(tmp_path / "c.mp4"), "EPC2", hero=True, seconds=0)
    core.flush_costs(); assert rows() == [] and not os.path.exists(str(tmp_path / "b.mp4"))               # fal bills no refused request: no row, no clip
    assert CL.refused(dict(r), {"duration": hi}) == "" and "enum" in CL.refused(dict(r, res_field="resolution", usd_s={"768p": 0.02}), {"resolution": "9999p", "duration": hi})


def _video(tmp_path, name, w, h, sec, fps=30):
    import subprocess
    p = str(tmp_path / name)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=gray:s={w}x{h}:r={fps}:d={sec}", "-pix_fmt", "yuv420p", p], check=True)
    return p


def test_c_instagram_stand_in_refuses_a_graduation_strategy_instagram_does_not_take_and_the_code_never_sends_one(monkeypatch):
    """GAP (65c8fc7): Instagram takes a Trial Reel's graduation_strategy MANUAL or SS_PERFORMANCE only (PLATFORM_FACTS); the offline container took
    any. MENDED: the stand-in refuses another value as Instagram does; release.py only ever sends SS_PERFORMANCE (or no trial)."""
    assert PUB.ig_reel(None, "cap", trial="SS_PERFORMANCE", ref="SC1") == "FAKE_IG_SC1"
    assert PUB.ig_reel(None, "cap", trial="MANUAL", ref="SC2") == "FAKE_IG_SC2" and PUB.ig_reel(None, "cap", ref="SC3") == "FAKE_IG_SC3"
    with pytest.raises(RuntimeError, match="IG container: .*graduation_strategy"):
        PUB.ig_reel(None, "cap", trial="PERFORMANCE", ref="SC4")
    assert PUB.ig_read("FAKE_IG_SC4") == {}                                                 # a refused container left nothing behind
    import inspect
    from whatifs import release as REL
    assert 'trial = "SS_PERFORMANCE" if PUB.trial_ok() else ""' in inspect.getsource(REL)      # the one value the code sends (C7: behind the follower gate)


def test_c_meta_stand_ins_refuse_a_file_meta_refuses_and_the_release_never_sends_one(monkeypatch, tmp_path):
    """GAP (65c8fc7): a Facebook Reel is 3 to 90 s, upright, at least 540 x 960, 24 to 60 frames a second; an Instagram Reel 3 s to 15 min, 23 to 60
    frames, at most 1,920 wide (PLATFORM_FACTS); the offline uploads took any file. MENDED: both stand-ins measure the file sent and refuse as Meta
    does; release.fit keeps every real send inside (a file that does not fit is SKIPPED for that platform, never sent)."""
    from whatifs import release as REL
    good, wide = _video(tmp_path, "good.mp4", 540, 960, 4), _video(tmp_path, "wide.mp4", 640, 360, 2)
    assert PUB.fb_reel(None, "d", video_path=good, ref="SF1") == "FAKE_FB_SF1" and PUB.ig_reel(None, "c", video_path=good, ref="SF1") == "FAKE_IG_SF1"
    with pytest.raises(RuntimeError, match="FB upload: .*(outside 3 to 90|upright)"):
        PUB.fb_reel(None, "d", video_path=wide, ref="SF2")
    with pytest.raises(RuntimeError, match="IG container: .*outside 3 to 900"):
        PUB.ig_reel(None, "c", video_path=wide, ref="SF2")
    assert PUB.fb_read("FAKE_FB_SF2") == {} and PUB.ig_read("FAKE_IG_SF2") == {}
    pr = REL.probe(wide)
    assert REL.fit("facebook", pr, small=False) and REL.fit("instagram", pr, small=False)    # the release never sends it: it is SKIPPED by fit
    assert not REL.fit("facebook", REL.probe(good), small=False)


def test_c_whatsapp_stand_in_refuses_a_message_whatsapp_refuses_and_the_senders_never_send_one():
    """GAP (65c8fc7): WhatsApp refuses more than three reply buttons or a title over 20 characters, more than ten list rows, a row title over 24 or
    a description over 72 characters, an interactive body over 1,024 characters, and a template parameter with a line break, a tab or a run of
    spaces (wa.py records each); the offline wire took any body. MENDED: the stand-in refuses as WhatsApp does ('' = not sent, logged); the
    senders cut and join every field first, so their messages still go."""
    from whatifs import wa as WA
    core.set_setting("TWO_SCREENS_ON", "FALSE")
    long = "A title far longer than any limit WhatsApp keeps"
    assert WA.send_buttons("x " * 900, [(long, "a"), (long, "b"), (long, "c")]).startswith("wamid.FAKE.")
    assert WA.send_list("pick", "Choose", [(f"i{k}", long, long * 3) for k in range(12)]).startswith("wamid.FAKE.")
    assert WA.send_template("line one\nline two\tand     more", ["A", "B"], ["p1", "p2"]).startswith("wamid.FAKE.")
    btn = lambda t: {"type": "reply", "reply": {"id": "i", "title": t}}
    bad = [{"type": "interactive", "interactive": {"type": "button", "body": {"text": "t"}, "action": {"buttons": [btn("a")] * 4}}},
           {"type": "interactive", "interactive": {"type": "button", "body": {"text": "t"}, "action": {"buttons": [btn(long)]}}},
           {"type": "interactive", "interactive": {"type": "button", "body": {"text": "t" * 1025}, "action": {"buttons": [btn("a")]}}},
           {"type": "interactive", "interactive": {"type": "list", "body": {"text": "t"}, "action": {"button": "b", "sections": [{"title": "M", "rows": [{"id": "i", "title": "r"}] * 11}]}}},
           {"type": "interactive", "interactive": {"type": "list", "body": {"text": "t"}, "action": {"button": "b", "sections": [{"title": "M", "rows": [{"id": "i", "title": "r" * 25}]}]}}},
           {"type": "interactive", "interactive": {"type": "list", "body": {"text": "t"}, "action": {"button": "b", "sections": [{"title": "M", "rows": [{"id": "i", "title": "r", "description": "d" * 73}]}]}}},
           {"type": "template", "template": {"name": "n", "components": [{"type": "body", "parameters": [{"type": "text", "text": "a\nb"}]}]}}]
    for b in bad: assert WA.wire_raw("v1", b) == "", b
    assert WA.wire_raw("v1", {"type": "text", "text": {"body": "hello"}}).startswith("wamid.FAKE.")


def test_c_youtube_thumbnail_over_2_mb_is_made_smaller_before_it_is_sent_and_the_stand_in_refuses_one(monkeypatch, tmp_path):
    """GAP (65c8fc7): YouTube refuses a thumbnail over 2 MB (episode.py, qc.check_thumb); only the long video's key art was weighed (qc) - a Short's
    cover, a packaging test's picture and the rescue's picture went as they were, and the offline stand-in took any size. MENDED: yt_thumbnail sends
    a copy made smaller when the file is over 2 MB, and the stand-in refuses a larger file as YouTube does."""
    import numpy as np
    from PIL import Image
    big = str(tmp_path / "cover.jpg")
    Image.fromarray(np.random.default_rng(7).integers(0, 255, (2200, 2200, 3), dtype=np.uint8)).save(big, "JPEG", quality=100)
    assert os.path.getsize(big) > 2 * 1024 * 1024
    assert PUB.yt_thumbnail("FAKE_T1", big) is True
    sent = PUB._fake_get("youtube", "FAKE_T1")["thumbnail"]; assert sent != "cover.jpg" and os.path.getsize(str(tmp_path / sent)) <= 2_000_000
    monkeypatch.setattr(PUB, "_thumb_fit", lambda p: p, raising=False)             # a caller that skipped the size door: the stand-in must refuse it
    assert PUB.yt_thumbnail("FAKE_T2", big) is False and "thumbnail" not in PUB._fake_get("youtube", "FAKE_T2")


def test_c_elevenlabs_stand_in_refuses_a_field_outside_the_models_page_and_the_code_never_sends_one():
    """GAP (65c8fc7): the voice takes a text of at most 5,000 characters, the sound model a text of 450 and a length of 0.5 to 30 s, the music model a
    prompt of 4,100 and a length of 3,000 to 600,000 ms (eleven.py, read on fal's pages 11 Dec 2026); the offline stand-in took any, and a rise
    longer than 30 s, or a bed longer than ten minutes, would have been asked for as it was. MENDED: the lengths are kept inside where they are
    sent (_bucket), and the stand-in refuses as the model does (fal result 422)."""
    from whatifs import eleven as EL
    assert EL._bucket("rise", 45) == 30.0 and EL._bucket("hit", 0.1) == 0.5 and EL._bucket("music", 900) == 600 and EL._bucket("music", 50) == 60
    assert all(len(t) <= 450 for t in EL.SOUND.values()) and all(len(t) <= 4100 for t in EL.MOOD.values())
    assert EL._call(EL.SFX, {"text": "a riser", "duration_seconds": 30.0})["audio"]["url"]
    with pytest.raises(RuntimeError, match=r"fal result 422: .*duration_seconds"):
        EL._call(EL.SFX, {"text": "a riser", "duration_seconds": 31.0})
    with pytest.raises(RuntimeError, match=r"fal result 422: .*music_length_ms"):
        EL._call(EL.MUSIC, {"prompt": "calm", "music_length_ms": 660000})
    with pytest.raises(RuntimeError, match=r"fal result 422: .*\"text\""):
        EL._call("elevenlabs/tts/eleven-v4", {"text": "x" * (EL.TEXT_MAX + 1), "voice": "Rachel"})
