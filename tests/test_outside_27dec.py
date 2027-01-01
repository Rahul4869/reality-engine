"""Outside answers of 27 Dec 2026: what sellers answer and we did not read (A1-A4), and the eight rules of spreading (C1-C8).
One test per point. Fake mode, no keys, no network: every seller is a stand-in. Where a point is missing the test is red."""
import base64, io, json, os, re, wave
import numpy as np
import pytest
from PIL import Image
from whatifs import core, governor as G, media as MD, outbook as OB, publish as PUB, release as REL, seo as SEO
from whatifs import samplekinds as SK, sellers as SL, tts_gemini as TG
from tests.test_ownhand_24dec import WEEK, film, judge, ready, row  # noqa: F401 - fixtures and helpers (ready needs film+judge)
from tests.test_story_run import quick, road  # noqa: F401 - film's own fixtures


def _png(c=(0, 0, 0)):
    b = io.BytesIO(); Image.new("RGB", (72, 128), c).save(b, "PNG"); return b.getvalue()

def _rows(ep):
    core.flush_costs()
    return [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == ep]

class _R:
    def __init__(self, j=None, code=200, content=b""):
        self.j, self.status_code, self.content, self.headers, self.text = j, code, content, {}, ""
    def json(self):
        if self.j is None: raise ValueError("no json")
        return self.j

class _Fal:
    """fal's queue as a stand-in, one job per submit, in the order given."""
    def __init__(self, jobs):
        self.jobs, self.asked, self.posts = list(jobs), [], 0
    def post(self, url, **k):
        self.asked.append(("post", url)); self.posts += 1
        return _R({"status_url": SK.FAL + f"x/requests/{self.posts}/status", "response_url": SK.FAL + f"x/requests/{self.posts}"})
    def get(self, url, **k):
        self.asked.append(("get", url))
        if url.startswith(SK.FAL):
            tail = url[len(SK.FAL):].removesuffix("/status"); n = int(tail.rsplit("/", 1)[-1]) if "/requests/" in url else self.posts
            st, res = self.jobs[min(n, len(self.jobs)) - 1]
            return _R(st) if url.endswith("/status") else _R(res)
        return _R(None, content=_png())

def _road(monkeypatch, http):
    monkeypatch.setattr(SL, "FAKE", False); monkeypatch.setattr(G, "fal_allowed", lambda: True)
    monkeypatch.setattr(G, "monthly_cap_reached", lambda *a, **k: False); monkeypatch.setattr(G, "makers_shut", lambda *a, **k: False)
    monkeypatch.setattr(SK, "_key", lambda p: "k"); monkeypatch.setattr(SK, "_sleep", lambda s: None)
    monkeypatch.setattr(OB, "Numbered", lambda: http)


# ------------------------------------------------------------------ A1: the seller itself marks the picture refused
def test_a1_a_picture_the_seller_marks_refused_is_never_taken_and_is_asked_again_plain(monkeypatch, tmp_path):
    img = "https://files.example.invalid/p.png"
    # (a) fal's flag as a plain true (not only a list): booked, never written, never looked at
    fal = _Fal([({"status": "COMPLETED"}, {"images": [{"url": img}], "has_nsfw_concepts": True})]); _road(monkeypatch, fal)
    out = str(tmp_path / "p.png")
    with pytest.raises(SL.Refused, match="safety"): SL.buy("pic_plain", "a road at night", "SH27A", out)
    assert not os.path.exists(out) and len(_rows("SH27A")) == 1 and SL.booked_inr() is not None
    # (b) a content-policy field on the long videos' still (media.still): the same refusal, booked, nothing fetched
    monkeypatch.setattr(MD, "FAKE", False); monkeypatch.setattr(MD, "fal_allowed", lambda: True)
    fetched = []
    monkeypatch.setattr(MD, "fal_buy", lambda usd, m, args, **k: {"images": [{"url": img}], "content_policy": "blocked"})
    monkeypatch.setattr(MD, "_paid_dl", lambda url, path: fetched.append(url))
    with pytest.raises(RuntimeError, match="safety|refused"): MD.still("a road", str(tmp_path / "s.png"), "EP27A", model="maker-x")
    assert fetched == [] and not os.path.exists(str(tmp_path / "s.png")) and len(_rows("EP27A")) == 1
    # (c) the story road (storypics): a refusal is asked once more in the plainer words (unlike), without the sheet
    from whatifs import storypics as SP
    calls = []
    def fake_buy(kind, text, ep, path, start=None, refs=(), seed=None, **k):
        calls.append((text, refs)); SL._BOOKED.inr = 3.0
        if len(calls) == 1: raise SL.Refused("pic_plain: the seller's own safety check refused the picture")
        open(path, "wb").write(_png((9, 9, 9))); return path
    monkeypatch.setattr(SL, "buy", fake_buy)
    stand = SP.StandIn("SH27C", str(tmp_path))
    got = stand._buy("pic_plain", 7, "A Warm stylised cartoon 3D look of our own road, a man waits", "png", refs=("sheet.png",), p=1.0)
    assert got and os.path.exists(got) and len(calls) == 2
    assert "Soft rounded 3D cartoon" in calls[1][0] and calls[1][1] == ()
    # (d) the form-D road (looks.buyer): asked once more with the simpler words (PICTURE_SIMPLE), then taken
    from whatifs import looks as LK, shorts2 as SH2
    seen = []
    def buyer_buy(kind, text, ep, path, **k):
        seen.append(text)
        if len(seen) == 1: raise SL.Refused("pic_plain: safety")
        open(path, "wb").write(_png((3, 3, 3))); return path
    monkeypatch.setattr(SL, "buy", buyer_buy)
    shot = {"picture": "a quiet road at night", "figure": False}
    still = LK.buyer(shot, None); out2 = str(tmp_path / "d.png")
    assert still(LK.words(shot), out2, "SH27D") == (out2, None) and os.path.exists(out2)
    assert len(seen) == 2 and SH2.PICTURE_SIMPLE.strip() in seen[1]


# ------------------------------------------------------------------ A2: the Google voice answer is not finished
def _wav_b64(sec, amp=0.05):
    return base64.b64encode(TG.array_to_wav_bytes(np.full(int(sec * TG.SR), amp, dtype=np.float32))).decode()

def test_a2_a_google_voice_that_is_not_finished_is_tried_again_then_asked_in_two_halves(monkeypatch):
    monkeypatch.setenv("GEMINI_KEY", "k-test"); monkeypatch.setattr(TG, "FAKE", False)
    monkeypatch.setattr(TG, "_pace", lambda: None); monkeypatch.setattr(TG.time, "sleep", lambda s: None)
    asked = []
    def post(url, json=None, **k):
        text = json["input"][0]["content"][0]["text"]; asked.append(text); n = len(asked)
        audio = _wav_b64(0.4 + 0.1 * n); use = {"total_output_tokens": 100, "total_input_tokens": 10}
        if text.count(" ") >= 5 and n <= 2:      # the whole line, twice unfinished: once Interactions-shaped, once cut off
            return _R({"status": "incomplete", "steps": [{"content": [{"type": "audio", "data": audio}]}], "usage": use}) if n == 1 else \
                   _R({"candidates": [{"finishReason": "MAX_TOKENS", "content": {"parts": [{"inlineData": {"data": audio}}]}}], "usageMetadata": use})
        return _R({"status": "completed", "steps": [{"content": [{"type": "audio", "data": audio}]}], "usage": use})
    monkeypatch.setattr(TG.requests, "post", post)
    audio, sec = TG.synth([("A", "one two three four five six", "")], {"A": "Puck"}, "EP27V", model="voice-x")
    assert len(asked) == 4 and asked[0] == asked[1] and len(asked[2].split()) == 3 and len(asked[3].split()) == 3
    assert sec > 0.7 and len(audio) > int(0.7 * TG.SR)      # the two halves together, not the cut take
    # sellers' door (voice_google): unfinished once -> asked again -> taken; twice -> in two halves
    class _Gem:
        def __init__(self): self.asked = []
        def post(self, url, **k):
            text = k["json"]["input"][0]["content"][0]["text"]; self.asked.append(text)
            audio = base64.b64encode(b"\x01\x00" * 1200 * max(1, len(text.split()))).decode()
            done = len(text.split()) <= 4      # the whole line is never finished; each half is (a half is never halved again)
            return _R({"status": "completed" if done else "incomplete", "steps": [{"content": [{"type": "audio", "data": audio}]}]})
        def get(self, url, **k): return _R({"models": [{"name": "models/voice-a"}]})
    monkeypatch.setattr(SK, "_voice_model", lambda http: "voice-a"); _road(monkeypatch, _Gem())
    gem = _Gem(); monkeypatch.setattr(OB, "Numbered", lambda: gem)
    import tempfile
    out = os.path.join(tempfile.mkdtemp(), "v.wav")
    assert SL.buy("voice_google", "Then the ice gave way under us all", "SH27V", out, voice="Puck") == out
    assert len(gem.asked) >= 3 and os.path.exists(out)
    with wave.open(out) as w: assert w.getnframes() > 2400


def test_a2_each_billed_try_has_its_row_and_a_line_that_never_finishes_ends_after_six_calls(monkeypatch, tmp_path):
    line = " ".join(f"word{i}" for i in range(40))
    class _Never:
        def __init__(self): self.asked = []
        def post(self, url, **k):
            self.asked.append(k["json"]["input"][0]["content"][0]["text"])
            return _R({"status": "incomplete", "steps": [{"content": [{"type": "audio", "data": base64.b64encode(b"\x01\x00" * 1200).decode()}]}]})
        def get(self, url, **k): return _R({"models": [{"name": "models/voice-a"}]})
    monkeypatch.setattr(SK, "_voice_model", lambda http: "voice-a"); gem = _Never(); _road(monkeypatch, gem)
    with pytest.raises(SL.Unsettled): SL.buy("voice_google", line, "SH27N", str(tmp_path / "n.wav"), voice="Puck")
    assert 2 < len(gem.asked) <= 6 and len(_rows("SH27N")) == len(gem.asked), (len(gem.asked), len(_rows("SH27N")))
    # the long videos' own voice: the same bound
    monkeypatch.setenv("GEMINI_KEY", "k-test"); monkeypatch.setattr(TG, "FAKE", False)
    monkeypatch.setattr(TG, "_pace", lambda: None); monkeypatch.setattr(TG.time, "sleep", lambda s: None)
    asked = []
    def post(url, json=None, **k):
        asked.append(1); return _R({"status": "incomplete", "steps": [{"content": [{"type": "audio", "data": _wav_b64(0.4)}]}], "usage": {"total_output_tokens": 100, "total_input_tokens": 10}})
    monkeypatch.setattr(TG.requests, "post", post)
    with pytest.raises(TG.TTSFailed): TG.synth([("A", line, "")], {"A": "Puck"}, "SH27T", model="voice-x")
    assert 2 < len(asked) <= 6 and len(_rows("SH27T")) == len(asked), (len(asked), len(_rows("SH27T")))


# ------------------------------------------------------------------ A3: an Instagram Reel still being worked on is kept
class _IG:
    def __init__(self, codes): self.codes, self.published, self.media, self.containers = list(codes), [], [], 0
    def post(self, url, data=None, **k):
        if url.endswith("/media"): self.containers += 1; return _R({"id": f"C{self.containers}", "uri": "https://rupload.example.invalid/x"})
        if url.endswith("/media_publish"): self.published.append(data["creation_id"]); self.media.append({"id": "M1", "caption": "cap"}); return _R({"id": "M1"})
        return _R({"success": True})
    def get(self, url, params=None, **k):
        if url.endswith("/media"): return _R({"data": list(self.media)})
        return _R({"status_code": self.codes.pop(0) if len(self.codes) > 1 else self.codes[0]})

def test_a3_a_reel_still_being_worked_on_is_kept_for_a_day_and_a_dead_container_is_made_new_once(monkeypatch, tmp_path):
    vid = str(tmp_path / "r.mp4"); open(vid, "wb").write(b"0" * 100)
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "_meta_key", lambda: "k"); monkeypatch.setattr(PUB.time, "sleep", lambda s: None)
    monkeypatch.setattr(PUB, "_rupload", lambda url, path: True)
    real_s = PUB.S; monkeypatch.setattr(PUB, "S", lambda k, t=str: "IGU" if k == "IG_USER_ID" else False if k == "IG_TRIAL_REELS_ON" else real_s(k, t))
    ig = _IG(["IN_PROGRESS"]); monkeypatch.setattr(PUB.requests, "post", ig.post); monkeypatch.setattr(PUB.requests, "get", ig.get)
    kept = []
    with pytest.raises(PUB.Unsure, match="still being worked on"): PUB.ig_reel(None, "cap", video_path=vid, before=kept.append)
    assert len(kept) == 1 and kept[0]["container"] == "C1" and kept[0].get("waiting") and ig.published == []
    box = kept[0]
    with pytest.raises(PUB.Unsure): PUB.reel_out("instagram", box)
    assert ig.containers == 1 and ig.published == []                       # asked again, never made twice
    ig.codes = ["FINISHED"]; assert PUB.reel_out("instagram", box) == "M1" and ig.published == ["C1"] and ig.containers == 1
    # EXPIRED / ERROR on the kept container: surely not out -> "" (a new one may be made), never published
    for code in ("EXPIRED", "ERROR"):
        ig2 = _IG([code]); ig2.media = []; monkeypatch.setattr(PUB.requests, "post", ig2.post); monkeypatch.setattr(PUB.requests, "get", ig2.get)
        assert PUB.reel_out("instagram", box) == "" and ig2.containers == 0 and ig2.published == []
    # EXPIRED while first making it: the container is dead at once (a new one may be made), not kept waiting
    ig3 = _IG(["EXPIRED"]); monkeypatch.setattr(PUB.requests, "post", ig3.post); monkeypatch.setattr(PUB.requests, "get", ig3.get); kept3 = []
    with pytest.raises(RuntimeError, match="EXPIRED"): PUB.ig_reel(None, "cap", video_path=vid, before=kept3.append)
    assert kept3 == [] and ig3.containers == 1 and ig3.published == []


# ------------------------------------------------------------------ A4: COMPLETED with an error inside counts as failed
def test_a4_a_job_completed_with_an_error_inside_is_failed_booked_and_tried_once_more(monkeypatch, tmp_path):
    img = "https://files.example.invalid/p.png"; start = str(tmp_path / "s.png"); open(start, "wb").write(_png((90, 40, 10)))
    good = ({"status": "COMPLETED"}, {"images": [{"url": img}]})
    # (a) the sellers' door: COMPLETED + error -> a new job is tried; the clean second picture is taken
    fal = _Fal([({"status": "COMPLETED", "error": "the runner broke", "error_type": "runner_disconnected"}, {"video": {"url": "x"}}), good]); _road(monkeypatch, fal)
    out = str(tmp_path / "p.png"); assert SL.buy("pic_plain", "a road at night", "SH27E", out) == out and fal.posts == 2 and os.path.exists(out)
    # (b) COMPLETED + a 5xx detail inside: failed too, tried once more
    fal2 = _Fal([({"status": "COMPLETED", "detail": "upstream 503 exploded"}, {"images": []}), good]); monkeypatch.setattr(OB, "Numbered", lambda: fal2)
    out2 = str(tmp_path / "p2.png"); assert SL.buy("pic_plain", "a road at night", "SH27F", out2) == out2 and fal2.posts == 2
    # (c) COMPLETED with no file in the result: booked at the bound, tried once more; never "done" with nothing
    fal3 = _Fal([({"status": "COMPLETED"}, {}), good]); monkeypatch.setattr(OB, "Numbered", lambda: fal3)
    out3 = str(tmp_path / "p3.png"); assert SL.buy("pic_plain", "a road at night", "SH27G", out3) == out3 and fal3.posts == 2 and len(_rows("SH27G")) >= 1
    # (d) media's queue: a result that carries an error is a failed job (booked on the still road), never a picture
    monkeypatch.setattr(MD, "FAKE", False); monkeypatch.setattr(MD, "fal_allowed", lambda: True)
    monkeypatch.setattr(MD, "fal_buy", lambda usd, m, args, **k: {"error": {"code": 500, "message": "boom"}})
    with pytest.raises(RuntimeError, match="fal failed"): MD.still("a road", str(tmp_path / "m.png"), "EP27E", model="maker-x")
    assert not os.path.exists(str(tmp_path / "m.png")) and len(_rows("EP27E")) == 1
    # (e) both attempts fail that way: booked at the bound, raised, never written
    fal4 = _Fal([({"status": "COMPLETED", "error_type": "internal"}, {"images": [{"url": img}]}), ({"status": "COMPLETED", "error_type": "internal"}, {"images": [{"url": img}]})])
    monkeypatch.setattr(OB, "Numbered", lambda: fal4); out4 = str(tmp_path / "p4.png")
    with pytest.raises(SL.Unsettled, match="error"): SL.buy("pic_plain", "a road at night", "SH27H", out4)
    assert fal4.posts == 2 and not os.path.exists(out4) and len(_rows("SH27H")) == 2 and all(r["basis"] == "unsettled" for r in _rows("SH27H"))      # each billed try has its row


# ------------------------------------------------------------------ C1: an Instagram Reel stands on the Facebook Page too, once
def test_c1_a_reel_on_instagram_stands_on_facebook_once_too(ready):
    from tests.test_twice_roads_24dec import counts
    sid, _channel, sent = ready
    from whatifs import shorts2 as SH
    SH.posted_by_hand(WEEK); REL.settle(WEEK)
    assert sent.count("ig_reel") == 1 and sent.count("fb_reel") == 1
    rec = {r["platform"]: r for r in REL.records(sid)}
    assert rec["instagram"]["native_id"] and rec["facebook"]["native_id"]       # both, from the one master
    once = counts(sent); REL.settle(WEEK); REL.settle(WEEK)
    assert counts(sent) == once                                                  # never a second time


# ------------------------------------------------------------------ C2: never the same file twice on one platform
def test_c2_the_same_file_never_goes_out_twice_on_one_platform(ready):
    from tests.test_twice_roads_24dec import counts
    from whatifs import shorts2 as SH
    sid, _channel, sent = ready
    SH.posted_by_hand(WEEK); REL.settle(WEEK); assert sent.count("ig_reel") == 1 and sent.count("fb_reel") == 1
    path, digest = REL.master(row(sid))
    other = dict(row(sid), id="SHCOPY1")                                    # the same master file under another Short's record
    for platform in ("instagram", "facebook"):
        assert REL._one(platform, other, path, digest, None, REL.probe(path), REL.texts(other), None, WEEK) == REL.SKIPPED
    assert sent.count("ig_reel") == 1 and sent.count("fb_reel") == 1         # not sent again on either platform


# ------------------------------------------------------------------ C3: from one long film at most five Shorts or reels a month (no flood)
def test_c3_a_long_film_makes_no_cutdown_reels_so_no_flood_can_come_from_it():
    from whatifs import truth
    assert any(r["id"] == "cutdown_reels" for r in truth.RETIRED)           # the cut-down road is retired in code, not by a promise
    from whatifs import manage as MG
    assert callable(MG.v12v2cb2b_upgrade)                                   # the one-time move that retired it on the live Sheet


# ------------------------------------------------------------------ C5: never only an advert; the description links the long film once
def test_c5_a_short_is_never_only_an_advert_and_its_description_links_the_long_film_once(monkeypatch):
    from whatifs import scenecut as SC
    monkeypatch.setattr(SC, "long_of", lambda r: "VIDLONG1"); monkeypatch.setattr(SEO, "long_named", lambda v, *a, **k: SEO.named_line("Mina and the Harbour") if v == "VIDLONG1" else "")
    monkeypatch.setattr(SC, "scene_of", lambda r: "LONG1")
    core.store().append("Specials", [{"ts": core.iso(core.now_utc()), "id": "LONG1", "kind": "setfilm", "title": "Mina and the tide", "yt_id": "VIDLONG1", "status": "POSTED"}])
    story = {"id": "SHSC1", "kind": "short", "slate": "story:X1", "title": "Mina and the tide",
             "script": "Mina counted the tide.\nThe harbour bell rang twice.\nWould you wait?"}
    t = REL.texts(story)
    assert t["youtube"]["description"].count("Full film on this channel: Mina and the Harbour") == 1 and "youtu.be" not in t["youtube"]["description"]      # 1 Jan 2027: an address is dead under a Short
    assert "youtu.be" not in t["instagram"]["caption"] and REL.text_issues("instagram", t["instagram"]["caption"]) == []
    assert "youtu.be" not in t["facebook"]["description"] and t["facebook"]["description"].count("The full film is on YouTube: Mina and the tide") == 1      # K65: no YouTube link in any Facebook text
    assert REL.text_issues("facebook", t["facebook"]["description"]) == []
    assert REL.text_issues("youtube", t["youtube"]["description"]) == []    # the one full-story line is ours; no ask, no other link
    science = {"id": "SHSCI1", "kind": "short", "title": "The Day the Moon Left", "format": "S1",
               "script": "The Moon just left. You felt it in your knees.\nThe sea goes quiet."}
    d = REL.texts(science)["youtube"]["description"]
    assert "http" not in d and REL.text_issues("youtube", d) == []          # a science Short's description advertises nothing


# ------------------------------------------------------------------ C6: under 3 of 100 clicks after 48 hours gets its other cover, once
def test_c6_a_long_film_under_three_clicks_in_a_hundred_after_48_hours_gets_its_other_cover_once():
    from whatifs import clickrules as CR
    import datetime as dt
    now = dt.datetime(2026, 12, 27, tzinfo=dt.timezone.utc)
    reach = [("2026-12-25", 1000, 0.02), ("2026-12-26", 1000, 0.02)]
    assert CR.decide(47.0, {}, reach, {}, now)[0] == "wait"
    what, got = CR.decide(49.0, {}, reach, {}, now); assert what == "B" and got["clicks"] == 0.02
    assert CR.decide(49.0, {}, [("2026-12-25", 1000, 0.05)], {}, now)[0] != "B"
    assert CR.decide(200.0, {"step": "B", "at": "2026-12-26T00:00:00Z"}, reach, {}, now)[0] != "B"   # once: never B again


# ------------------------------------------------------------------ C7: Trial Reels only from the follower number Instagram asks
def test_c7_a_trial_reel_waits_for_the_follower_number_the_setting_asks(monkeypatch, setting, ready):
    setting("IG_TRIAL_MIN_FOLLOWERS", "100"); setting("IG_TRIAL_REELS_ON", "TRUE")
    monkeypatch.setitem(PUB.FAKE_FAULTS, "instagram", {"followers": 5})
    assert PUB.trial_ok() is False                                           # under the number: a normal Reel
    sid = ready[0]; monkeypatch.setattr("whatifs.publicdoor.ask", lambda *a, **k: "")
    path, digest = REL.master(row(sid))
    assert REL._one("instagram", row(sid), path, digest, None, REL.probe(path), REL.texts(row(sid)), None, WEEK) in (REL.DONE, REL.OPEN)
    s = json.loads(next(r for r in REL.records(sid) if r["platform"] == "instagram")["sent"])
    assert "trial_params" not in s and s.get("share_to_feed") == "true"      # the gate reaches the sent Reel
    monkeypatch.setitem(PUB.FAKE_FAULTS, "instagram", {"followers": 500})
    assert PUB.trial_ok() is True
    core.store().update_where(REL.TAB, {"id": sid, "platform": "instagram"}, {"native_id": "", "state": REL.RETRY})
    rec = next(r for r in REL.records(sid) if r["platform"] == "instagram")
    assert REL._one("instagram", row(sid), path, digest, None, REL.probe(path), REL.texts(row(sid)), rec, WEEK) in (REL.DONE, REL.OPEN)
    s = json.loads(next(r for r in REL.records(sid) if r["platform"] == "instagram")["sent"])
    assert json.loads(s["trial_params"]) == {"graduation_strategy": "SS_PERFORMANCE"}


# ------------------------------------------------------------------ C8: no links to our films on outside sites
def test_c8_no_link_to_our_films_goes_outside_our_own_platforms():
    r = {"id": "SHT", "kind": "short", "title": "The Day the Moon Left", "format": "S1",
         "script": "The Moon just left. You felt it in your knees.\nThe sea goes quiet.\nWould you look up?"}
    t = REL.texts(r)
    for p, x in (("youtube", t["youtube"]["description"]), ("instagram", t["instagram"]["caption"]), ("facebook", t["facebook"]["description"])):
        assert "http" not in x and REL.text_issues(p, x) == []                # our own texts carry no link out
    assert REL.text_issues("youtube", "Watch our film https://youtu.be/AbCdEfGh_-1") == ["a link"]
    one = "Hook line.\nFull story: https://youtu.be/AbCdEfGh_-1"
    assert REL.text_issues("youtube", one) == []                              # the one line that leads to our long film, on our own platform
    twice = REL.text_issues("youtube", one + "\nFull story: https://youtu.be/AbCdEfGh_-1")
    assert "a link" in twice and len(twice) == 2   # never twice: the second full-story line is an ask and a link
