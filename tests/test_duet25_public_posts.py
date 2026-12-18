"""JOB 25 PART B (helper 3): the roads by which a comment, a title or a card's default makes something public - each test is RED on main 6ea856a."""
import datetime as dt, json, os
from PIL import Image
from whatifs import core, publish as PUB, manage as MG, notify as NT
from whatifs.packaging import ad_risk


def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _comments(vid): return [c.get("text") for c in (PUB._fake_get("youtube", vid).get("comments") or [])]


# ------------------------------------------------------------------ 1. the packaging rescue puts the runner-up title on a public video unchecked

def test_the_long_videos_channel_comment_goes_public_with_a_gore_word(monkeypatch, setting):
    """When his long video goes public the channel posts the Packager's comment under it word for word, even a line with a word his advertiser-safety rule rejects everywhere else."""
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {}); monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); monkeypatch.setattr(PUB, "yt_status", lambda v: "public")
    ep, vid = "EP209912180901", "VDU25COMMENT"
    core.store().append("Episodes", [{"episode_id": ep, "slot_et": _iso(core.now_utc() - dt.timedelta(hours=1)), "status": "SCHEDULED", "yt_id": vid, "title": "T"}])
    os.makedirs(os.path.join(core.WORK, ep), exist_ok=True)
    with open(os.path.join(core.WORK, ep, "release.json"), "w", encoding="utf-8") as f:
        json.dump({"pinned": "Guilty or not guilty? Tell us who survives the bloodbath."}, f)
    MG.release(ep)
    posted = _comments(vid)
    assert posted, "precondition: the release posted its comment"
    bad = [c for c in posted if ad_risk(c)]
    assert not bad, f"channel comments posted under the public video that the advertiser-safety rule rejects: {bad}"


# ------------------------------------------------------------------ 3. the daily jury comment is posted under a film the pipeline dropped
def test_the_daily_job_posts_the_jury_comment_under_a_dropped_film_and_asks_him_to_pin_it(monkeypatch, setting):
    """The daily learning job posts Nana Rosa's jury comment under a long video the pipeline dropped and never posted, and sends him a card to pin it."""
    setting("TWO_SCREENS_ON", "TRUE")                                           # as shipped: his cards reach WhatsApp and the dashboard
    monkeypatch.setattr(PUB, "FAKE_FAULTS", {}); monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(MG, "pkg_rescue", lambda now=None: []); monkeypatch.setattr(MG, "_evolve", lambda: None)
    monkeypatch.setattr(MG, "_analytics", lambda vid, t: {"pending": True})
    vid = "VDU25DROPPED"
    plan = {"jury_prompts": [{"kind": "guilty", "text": "Is the Moon guilty of stopping?"}], "charge": "The Moon stopped turning"}
    core.store().append("Episodes", [{"episode_id": "EPDU25DROP", "slot_et": _iso(core.now_utc() - dt.timedelta(days=2)), "status": "DROPPED", "yt_id": vid,
                                      "title": "The Moon Stops Turning", "draw_json": json.dumps({"show_plan": plan}),
                                      "notes": "dropped on his silence: the stranger's eye did not pass it; not posted, the film is kept private"}])
    MG.learn()
    posted = _comments(vid)
    pins = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "pin_comment"]
    assert not posted and not pins, f"under the dropped film: comments {posted}; pin cards {[r.get('dedupe_key') for r in pins]}"


# ------------------------------------------------------------------ 4. a floor_eye card's default with TWO_SCREENS_ON FALSE skips every check
