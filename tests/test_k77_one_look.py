"""K77: one round asks YouTube for up to 50 videos in one call; it keeps its own clock; publishing comes before looking."""
import datetime as dt, json, urllib.parse
import pytest
from whatifs import core, drift as DR, hdgate as HG, publicdoor as DOOR, publish as PUB, setfilm as SF


class Reply:
    def __init__(self, body, code=200): self.body, self.status_code, self.text = body, code, json.dumps(body)
    def json(self): return json.loads(self.text)


class Tube:
    """A YouTube that counts its videos.list calls and its seconds."""
    def __init__(self, n):
        self.calls, self.puts, self.now, self.cost = [], [], 0.0, 1.0
        self.videos = {f"vid{i:03d}": {"id": f"vid{i:03d}", "snippet": {"title": f"Film {i}", "description": "words", "categoryId": "27", "publishedAt": "2020-01-01T00:00:00Z"},
                                      "status": {"privacyStatus": "public"}, "processingDetails": {"processingStatus": "succeeded"},
                                      "contentDetails": {"definition": "hd", "duration": "PT40S"}, "statistics": {"viewCount": "5"}} for i in range(n)}

    def get(self, url, **k):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query); self.now += self.cost
        if "/videos?" not in url: return Reply({"items": []})
        ids = q["id"][0].split(","); assert len(ids) <= 50
        self.calls.append(ids)
        return Reply({"items": [self.videos[i] for i in ids if i in self.videos]})

    def put(self, url, json=None, **k):
        self.puts.append(json); self.now += self.cost
        for part in ("snippet", "status"):
            if part in json: self.videos[json["id"]][part] = dict(self.videos[json["id"]][part], **json[part])
        return Reply({})


def start():
    if hasattr(PUB, "round_start"): PUB.round_start()


def end():
    if hasattr(PUB, "round_end"): PUB.round_end()


@pytest.fixture
def tube(monkeypatch):
    def make(n):
        t = Tube(n)
        monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {})
        monkeypatch.setattr(PUB.requests, "get", t.get); monkeypatch.setattr(PUB.requests, "put", t.put)
        monkeypatch.setattr(PUB, "_clock", lambda: t.now, raising=False)
        core.store().append("Episodes", [{"episode_id": f"E{i}", "yt_id": v, "status": "LIVE"} for i, v in enumerate(t.videos)])
        return t
    yield make
    end()


def test_sixty_videos_are_asked_in_two_calls_and_counted_as_two(tube, setting):
    setting("YT_QUOTA_ON", "TRUE"); t = tube(60); DR._YT_PENDING.clear(); start()
    titles = [PUB.yt_read(v)["title"] for v in t.videos]
    assert titles == [f"Film {i}" for i in range(60)]
    assert len(t.calls) <= 2, f"{len(t.calls)} calls"
    assert [PUB.yt_status(v) for v in t.videos] == ["public"] * 60 and PUB.yt_views("vid007") == 5 and PUB.yt_duration_s("vid007") == 40
    assert len(t.calls) <= 2, f"{len(t.calls)} calls"
    assert DR.yt_count("main") == len(t.calls)


def test_a_title_changed_in_the_round_survives_the_old_shared_answer(tube):
    t = tube(3); start()
    assert PUB.yt_read("vid001")["title"] == "Film 1"
    t.videos["vid001"]["snippet"]["title"] = "His new title"      # by hand in Studio, after the shared read
    assert PUB.yt_set_description("vid001", "new words") is True
    assert t.puts[-1]["snippet"]["title"] == "His new title"
    assert PUB.yt_read("vid001")["title"] == "His new title"      # read back after our write: asked again, not the old answer
    assert PUB.yt_set_title("vid002", "Ours") is True and PUB.yt_read("vid002")["title"] == "Ours"


def test_when_the_time_is_up_the_due_video_is_published_and_the_rest_comes_first_next_round(tube, monkeypatch, setting):
    setting("HD_GATE_ON", "TRUE")
    t = tube(4); now = core.now_utc()
    t.videos["vid000"]["status"]["privacyStatus"] = "private"
    monkeypatch.setattr(DOOR, "film_of", lambda v: ("S1", "short")); monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, ""))
    HG.enter("vid000", "short", now - dt.timedelta(minutes=5), ai=False)
    core.store().append("Specials", [{"id": f"F{i}", "kind": SF.KIND, "yt_id": f"vid{i:03d}", "ts": core.iso(now), "title": f"Film {i}"} for i in (1, 2, 3)])
    seen = []; real = PUB.yt_read
    monkeypatch.setattr(PUB, "yt_read", lambda v: (seen.append(v), real(v))[1])
    t.cost = 400.0; start()                                        # every call takes 400 seconds: the round's time runs out while it publishes
    HG.tick(now)
    assert t.videos["vid000"]["status"]["privacyStatus"] == "public"
    assert not {"vid001", "vid002", "vid003"} & set(seen)
    end()
    assert sorted(json.loads(core.S("LOOK_STATE"))["owed"]) == ["vid001", "vid002", "vid003"]
    seen.clear(); t.cost = 1.0; start()
    assert PUB.owed_first([{"v": "vid000"}, {"v": "vid002"}], lambda r: r["v"])[0]["v"] == "vid002"
    HG.tick(now)
    assert {"vid001", "vid002", "vid003"} <= set(seen)
    end()
    assert "owed" not in json.loads(core.S("LOOK_STATE") or "{}")


def test_a_settled_video_rests_a_day_and_an_unsettled_one_does_not(tube):
    t = tube(3); t.videos["vid001"]["contentDetails"]["definition"] = "sd"
    t.videos["vid002"]["snippet"]["publishedAt"] = core.iso(core.now_utc())
    start()
    for v in t.videos: PUB.yt_read(v); PUB.rest(v, "next")
    end(); start()
    assert [PUB.resting(v, "next") for v in t.videos] == [True, False, False]
    assert not PUB.resting("vid000", "another film")
