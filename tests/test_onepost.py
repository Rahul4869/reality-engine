"""ONEPOST (desk, 23 Dec 2026): a film is posted at most once on Instagram and on Facebook, whatever answer comes back. The call that makes it public is on record
before it is sent; no answer = the platform is ASKED before anything is sent again. Meta is a stand-in here: it can take a Reel and answer late, with a 500, or not at
all. No keys, no network."""
import datetime as dt, glob, hashlib, json, os, re, shutil
import pytest, requests
from whatifs import core, digests as DIG, release as REL, publish as PUB, publicdoor as DOOR
from tests.test_v12_release import _row, _recs, NOW
from tests.test_m9_public_door import _door_on      # noqa: F401 (the real door: a Short goes out on its judge's pass only)

IG, FB = "instagram", "facebook"

class Cut(BaseException):
    """The job is killed: nothing of it runs any more."""

class _R:
    def __init__(self, body, code=200): self.b, self.status_code, self.text = body, code, json.dumps(body)
    def json(self): return self.b

class Meta:
    """Instagram and Facebook. plan[p] = how the next publishing calls answer: "<timeout|500|400|cut|ok> [taken]"; `out` = the Reels people see."""
    def __init__(self):
        self.box, self.out, self.calls, self.plan = {}, {IG: [], FB: []}, {IG: 0, FB: 0}, {IG: [], FB: []}
        self.mute = self.upload_fails = self.no_cover = self.unlisted = False; self.during = None; self.t = NOW; self.roads = []
    def post(self, url, headers=None, data=None, timeout=0, **k):
        if "rupload" in url:
            link = "file_url" in (headers or {}); self.roads.append("link" if link else "direct")
            return _R({"error": "nope"}, 500) if self.upload_fails and not link else _R({"success": True})
        if url.endswith("IG1/media_publish"): return self._publish(IG, data["creation_id"])
        if url.endswith("PG1/video_reels") and data["upload_phase"] == "finish": return self._publish(FB, data["video_id"], data["description"])
        if url.endswith("PG1/video_reels") or url.endswith("IG1/media"):
            if self.no_cover and data.get("cover_url"): return _R({"error": {"message": "the cover could not be fetched"}}, 400)
            if data.get("video_url"): self.roads.append("link")
            n = f"BOX{len(self.box) + 1}"; self.box[n] = dict(data, state="ready"); return _R({"id": n, "video_id": n})
        raise AssertionError(f"a call nobody expected: {url}")
    def _publish(self, p, box, text=""):
        self.calls[p] += 1; how = (self.plan[p].pop(0) if self.plan[p] else "ok taken")
        if self.during: act, self.during = self.during, None; act()
        if "taken" in how:
            nid = f"REEL{len(self.out[p]) + 1}" if p == IG else box
            self.box[box]["state"] = "out"; self.out[p].insert(0, {"id": nid, "caption": self.box[box].get("caption") or text, "at": self.t})
        if how.startswith("timeout"): raise requests.Timeout("read timed out")
        if how.startswith("cut"): raise Cut()
        if how.startswith("ok"): return _R({"id": nid, "success": True})
        if how.startswith("null"): return _R(None)
        if "broken" in how: self.box[box]["state"] = "broken"
        return _R({"error": {"message": "An unexpected error has occurred", "code": 2}}, int(how.split()[0]))
    def get(self, url, headers=None, params=None, timeout=0, **k):
        what, f = url.rsplit("/", 1)[1], (params or {}).get("fields", "")
        asked_after = f in ("status_code", "status") and self.box.get(what, {}).get("asked")
        if f.startswith("status_code"): self.box[what]["asked"] = True
        if self.mute and (asked_after or f == "status" or what == "media"): raise requests.ConnectionError("no route to /v1/IG1/media")
        if what == "media": return _R({"data": [] if self.unlisted else [{"id": "OTHER", "caption": "another film"}] + [{"id": r["id"], "caption": r["caption"]} for r in self.out[IG] if r["at"].timestamp() >= params.get("since", 0)]})
        if f.startswith("status_code"): return _R({"status_code": {"ready": "FINISHED", "out": "PUBLISHED", "broken": "ERROR", "old": "EXPIRED"}[self.box[what]["state"]], "id": what})
        if what in self.box and "status" in f:
            st = self.box[what]["state"]; out = {"status": "complete", "publish_status": "published"} if st == "out" else {"status": "not_started"}
            return _R({"status": {"video_status": {"ready": "upload_complete", "out": "ready", "broken": "error"}[st], "publishing_phase": out}, "description": self.box[what].get("description")
                       or next((r["caption"] for r in self.out[FB] if r["id"] == what), "")})
        r = next((r for r in self.out[IG] if r["id"] == what), None)
        return _R({"id": what, "media_product_type": "REELS", "caption": r["caption"], "is_ai_generated": True, "thumbnail_url": "x"} if r else {"error": {"code": 100}})

@pytest.fixture
def meta(monkeypatch, setting):
    """A Short with its judge's pass, already up on YouTube; Instagram and Facebook are next, on the real code path of publish.py."""
    m = Meta(); film = b"the master"; digest = hashlib.sha256(film).hexdigest(); shutil.rmtree(os.path.join(core.WORK, "SHOP1"), ignore_errors=True)
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "SHOP1", "kind": "short", "title": "Would You Keep the Moon?", "yt_id": "YT1", "status": "APPROVED", "file": "drive:M1",
                                      "premise": "What if the Moon left tonight?", "script": "The moon is yours now. You look up.", "sec": 21, "made": core.iso(NOW), "sha": digest, "cover": "drive:C1", "checks": "pass"}])
    DOOR.record("SHOP1", "pass", {"marks": [5]}, digest, "j1"); REL._save("SHOP1", "youtube", NOW, state=REL.DONE, native_id="YT1", receipts={"title": [REL.KEPT, "x"]})
    for k, v in (("UPLOAD_LOCK", "off"), ("META_ON", "TRUE"), ("IG_USER_ID", "IG1"), ("FB_PAGE_ID", "PG1"), ("SHORT_THUMB_ON", "TRUE"), ("IG_TRIAL_REELS_ON", "TRUE")): setting(k, v)
    monkeypatch.setattr(REL, "probe", lambda path: {"w": 360, "h": 640, "sec": 21.0, "fps": 30.0})      # the third-size render of the tests
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "_meta_key", lambda: "K"); monkeypatch.setattr(PUB.time, "sleep", lambda s: None)
    monkeypatch.setattr(PUB.requests, "post", m.post); monkeypatch.setattr(PUB.requests, "get", m.get)
    monkeypatch.setattr(PUB, "drive_upload", lambda p, name, public=False, parent=None: ("copy_" + name, "https://drive.invalid/" + name))
    monkeypatch.setattr(PUB, "drive_download", lambda fid, path: open(path, "wb").write(film if fid == "M1" else b"a cover"))
    for f in ("drive_private", "drive_delete"): monkeypatch.setattr(PUB, f, lambda fid: True)
    def clock(minutes):
        m.t = NOW + dt.timedelta(minutes=minutes)
        for mod in (REL, PUB): monkeypatch.setattr(mod, "now_utc", lambda: m.t)
        return m.t
    m.clock = clock; m.first = lambda: REL.short("SHOP1", now=clock(0)); m.tick = lambda minutes: REL.settle(clock(minutes)); clock(0); return m

def _rec(p): return _recs("SHOP1")[p]
def _up(m, p, calls=1):
    """The film is out ONCE on platform p, its record holds that very Reel, and it was sent `calls` times."""
    assert len(m.out[p]) == 1 and m.calls[p] == calls, (p, m.calls, m.out[p])
    r = _rec(p); assert r["native_id"] == m.out[p][0]["id"] and r["state"] == REL.DONE, r
    assert "container" not in r["sent"], r["sent"]

# ------------------------------------------------------------------ (a) (d) it was taken, the answer was lost or wrong
@pytest.mark.parametrize("p", [IG, FB])
@pytest.mark.parametrize("how", ["timeout taken", "500 taken", "null taken"])
def test_a_reel_that_was_taken_is_never_posted_again_whatever_was_answered(meta, p, how):
    meta.plan[p] = [how] * 9; meta.first(); _up(meta, p)                                      # RED: up to four of one film
    for minutes in (30, 60, 400): meta.tick(minutes)
    _up(meta, IG); _up(meta, FB); assert json.loads(_rec(IG)["sent"])["cover_url"] and _row("SHOP1")["status"] == "POSTED"      # with its cover, as it was sent

# ------------------------------------------------------------------ (b) it was not taken
@pytest.mark.parametrize("p", [IG, FB])
def test_a_reel_that_was_not_taken_waits_for_a_clear_no_and_then_goes_out_once(meta, p):
    meta.plan[p] = ["timeout"]; meta.first()
    assert meta.calls[p] == 1 and not meta.out[p], (meta.calls, meta.out)                  # RED: another road at once, nobody asked
    r = _rec(p); assert r["state"] == REL.RETRY and r["note"].startswith("waiting:") and not r["native_id"], r
    meta.tick(30); assert meta.calls[p] == 1 and not meta.out[p]                           # "ready, not published" half an hour later may still be on its way
    meta.tick(60); _up(meta, p, calls=2)

@pytest.mark.parametrize("p", [IG, FB])
def test_a_clear_no_right_away_goes_on_without_a_wait_for_the_question(meta, p):
    meta.plan[p] = ["400 broken"]; meta.first()
    if p == FB: assert _rec(FB)["state"] == REL.RETRY and not meta.out[FB]; meta.tick(30)  # Facebook has no other road: the next tick
    _up(meta, p, calls=2)

@pytest.mark.parametrize("p", [IG, FB])
def test_a_platform_that_says_no_every_time_is_tried_as_often_as_the_cell_says(meta, p):
    meta.plan[p] = ["400"] * 9; meta.first()
    for n in range(1, 8): meta.tick(60 * n)
    assert meta.calls[p] == core.S("RELEASE_TRIES_MAX", int) and not meta.out[p] and _rec(p)["state"] == REL.FAILED, (meta.calls, _rec(p))

# ------------------------------------------------------------------ (c) nobody answers the question either
@pytest.mark.parametrize("p", [IG, FB])
@pytest.mark.parametrize("taken", [True, False])
def test_no_answer_to_the_question_waits_and_asks_again_and_sends_nothing(meta, p, taken):
    meta.plan[p] = ["timeout taken" if taken else "timeout"]; meta.mute = True; meta.first()
    for n in range(1, 6):
        meta.tick(30 * n); assert meta.calls[p] == 1 and _rec(p)["state"] == REL.RETRY, (n, meta.calls, _rec(p))      # past the tries' limit too: a question is no try
    assert REL.unanswered(meta.clock(60 * 23)) == "" and REL.unanswered(meta.clock(60 * 24 * 31)) == ""
    line = REL.unanswered(meta.clock(60 * 25)); assert REL.NAMES[p] in line and "twice" in line and "SHOP1" not in line, line
    core.flush_log(); assert not [x for x in core.store().rows("Run_Log") if "has not said" in str(x.get("message")) and "IG1" in str(x.get("message"))]      # the log is public
    meta.mute = False; meta.tick(60 * 26); _up(meta, p, calls=1 if taken else 2); assert REL.unanswered(meta.t) == ""

def test_a_reel_that_is_out_and_not_in_the_list_is_kept_under_its_container(meta):
    """Meta's pages do not say whether a Trial Reel is in the account's media list: PUBLISHED alone is enough for never again."""
    meta.plan[IG] = ["timeout taken"]; meta.unlisted = True; meta.first(); assert _rec(IG)["state"] == REL.RETRY
    meta.tick(30); assert _rec(IG)["state"] == REL.RETRY
    meta.tick(60); r = _rec(IG); assert r["native_id"] == "container BOX1" and r["state"] == REL.DONE and meta.calls[IG] == 1, r
    assert r["receipts"]["reel"][0] == REL.SENT and "could not be read back" in r["receipts"]["reel"][1]

# ------------------------------------------------------------------ (e) the run is killed around the publishing call
@pytest.mark.parametrize("p", [IG, FB])
@pytest.mark.parametrize("taken", [True, False])
def test_a_run_killed_at_the_publishing_call_is_asked_about_before_anything_is_sent(meta, p, taken):
    meta.plan[p] = ["cut taken" if taken else "cut"]
    with pytest.raises(Cut): meta.first()
    assert _rec(p)["state"] == REL.SENDING and json.loads(_rec(p)["sent"])["container"] in meta.box
    meta.tick(359); assert meta.calls[p] == 1
    meta.tick(361); _up(meta, p, calls=1 if taken else 2)

@pytest.mark.parametrize("p", [IG, FB])
def test_a_reel_whose_record_could_not_be_written_is_found_at_the_next_tick(meta, monkeypatch, p):
    real, bad = REL._save, []
    def save(sid, platform, now, **kw):
        if platform == p and kw.get("native_id") and not bad: bad.append(1); raise RuntimeError("Sheets 503")
        return real(sid, platform, now, **kw)
    monkeypatch.setattr(REL, "_save", save); meta.first(); assert bad and _rec(p)["state"] == REL.RETRY
    meta.tick(30); _up(meta, p)

@pytest.mark.parametrize("p", [IG, FB])
def test_a_reel_recorded_as_failed_is_asked_about_before_his_one_more_try_sends_it(meta, monkeypatch, setting, p):
    """The Sheet fails right after the LAST allowed try went out: the record says FAILED, the Reel is out, he keeps it."""
    from whatifs.org import repairs as RP
    setting("RELEASE_TRIES_MAX", "1"); monkeypatch.setattr(RP, "on", lambda: True); real, bad = REL._save, []
    def save(sid, platform, now, **kw):
        if platform == p and kw.get("native_id") and not bad: bad.append(1); raise RuntimeError("Sheets refused the row")      # Job 67 part 9: a 503 now waits (it says nothing against the film); this test is about a record that says FAILED
        return real(sid, platform, now, **kw)
    monkeypatch.setattr(REL, "_save", save); meta.first(); assert _rec(p)["state"] == REL.FAILED and len(meta.out[p]) == 1
    assert "is sent once more" in REL.again("SHOP1", meta.clock(30)); meta.tick(60); _up(meta, p)

@pytest.mark.parametrize("p", [IG, FB])
def test_what_cannot_be_put_on_record_is_not_published(meta, monkeypatch, p):
    real = REL._save
    def save(sid, platform, now, **kw):
        if platform == p and "container" in (kw.get("sent") or {}): raise RuntimeError("Sheets 503")
        return real(sid, platform, now, **kw)
    monkeypatch.setattr(REL, "_save", save); meta.first(); assert meta.calls[p] == 0 and _rec(p)["state"] == REL.RETRY

# ------------------------------------------------------------------ (f) two runs at once, and a send that takes hours
def test_a_send_that_takes_hours_is_never_taken_over(meta):
    seen = []; meta.during = lambda: seen.append(REL.settle(meta.clock(340)))              # a tick, while the first run is still at its first publishing call
    meta.first(); assert seen == [[]], seen
    _up(meta, IG); _up(meta, FB)

def test_the_hold_is_as_long_as_the_longest_job():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    longest = max(int(n) for f in glob.glob(os.path.join(root, ".github", "workflows", "*.yml")) for n in re.findall(r"timeout-minutes: (\d+)", open(f, encoding="utf-8").read()))
    assert REL.SENDING_H * 60 >= longest >= 340

# ------------------------------------------------------------------ (h) a failure BEFORE the publishing call keeps its other roads
def test_the_link_road_and_the_promise_frame_still_save_the_reel(meta):
    meta.upload_fails = True; meta.first(); _up(meta, IG); _up(meta, FB)
    assert meta.roads == ["direct", "link", "direct", "link"]

def test_a_cover_instagram_will_not_take_still_costs_no_reel(meta):
    meta.no_cover = True; meta.first(); _up(meta, IG); sent = json.loads(_rec(IG)["sent"])
    assert "cover_url" not in sent and sent["thumb_offset"] == str(REL.PROMISE_FRAME_MS)

# ------------------------------------------------------------------ the owner: one line, only after a day
def test_the_weekly_message_has_the_line_and_the_daily_one_has_not(monkeypatch):
    monkeypatch.setattr(REL, "unanswered", lambda now=None: "Instagram Reels has not said")
    assert "Instagram Reels has not said" in DIG.head("weekly", NOW) and "has not said" not in DIG.head("daily", NOW)
