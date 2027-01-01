"""K74 (1 Jan 2027): the whole film asks first whether the Facebook page can be posted to; it waits quietly, and a failed post there never touches YouTube."""
import datetime as dt, inspect

import pytest
from whatifs import core, publish as PUB, release as REL, publicdoor as DOOR, shown as SHOWN, setfilm as SF, dash as DASH, manage as MG, meta_keys as MK, drift as DR

NOW = dt.datetime(2027, 1, 2, 12, 0, tzinfo=dt.timezone.utc)
H = lambda n: dt.timedelta(hours=n)


@pytest.fixture
def box(monkeypatch, tmp_path):
    """One public long film that is due; every call to Facebook, every log line and every mail is kept."""
    f = tmp_path / "film.mp4"; f.write_bytes(b"not a real video")
    core.store().append("Specials", [{"ts": core.iso(NOW - H(30)), "id": "LF1", "kind": SF.KIND, "format": "comic", "title": "A film", "yt_id": "vidLF1", "status": "POSTED", "file": str(f)}])
    REL._save("LF1", "youtube", NOW - H(30), kind="film", native_id="vidLF1", state=REL.DONE)
    b = {"sends": [], "lists": 0, "logs": [], "mails": [], "yt": [], "fail": None}
    def video(*a, **k):
        b["sends"].append(a)
        if b["fail"]: raise b["fail"]
        return "FBV1"
    def listed():
        b["lists"] += 1; return []
    monkeypatch.setattr(PUB, "fb_video", video)
    monkeypatch.setattr(PUB, "fb_page_videos", listed)
    monkeypatch.setattr(PUB, "fb_read", lambda vid: {"published": True, "permalink": ""})
    for name in ("yt_upload", "yt_schedule", "yt_set_privacy"): monkeypatch.setattr(PUB, name, lambda *a, **k: b["yt"].append(a))
    monkeypatch.setattr(PUB, "email", lambda *a, **k: b["mails"].append(a))
    monkeypatch.setattr(SHOWN, "long_films", lambda now: [(core.store().rows("Specials")[0], NOW - H(30))])
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "pass"))
    monkeypatch.setattr(REL, "log", lambda text, level="INFO", *a, **k: b["logs"].append((level, str(text))))
    return b


def _fb(): return [r for r in REL.records("LF1") if r["platform"] == "facebook"]
def _youtube(): return [r for r in core.store().rows("Release_Sheet") if r["platform"] == "youtube"] + core.store().rows("Specials")
def _said(b): return [t for _l, t in b["logs"] if "waits for our Facebook page" in t]


@pytest.mark.parametrize("cell,value,why", [("META_ON", "FALSE", "not connected"), ("FB_POST_RIGHT", "NO", "pages_manage_posts")])
def test_a_page_that_cannot_be_posted_to_waits_quietly_and_is_named_once(box, cell, value, why):
    core.set_setting(cell, value); cards = len(core.store().rows("Owner_Actions"))
    for h in (0, 1, 30, 200): assert REL.fb_film(NOW + H(h))["skipped"] == "facebook"
    assert box["sends"] == [] and box["lists"] == 0 and _fb() == [] and box["mails"] == []
    assert len(_said(box)) == 1 and not [1 for level, _t in box["logs"] if level != "INFO"]
    assert why in DASH._health()["fb_wait"] and len(core.store().rows("Owner_Actions")) == cards
    core.set_setting(cell, "TRUE" if cell == "META_ON" else "")
    assert REL.fb_film(NOW + H(201))["ok"] and DASH._health()["fb_wait"] == ""


def test_a_dead_key_waits_too(box, monkeypatch):
    monkeypatch.setattr(MK, "dead", lambda key, now=None: True)
    assert "stopped working" in REL.fb_film(NOW)["why"] and box["sends"] == [] and box["lists"] == 0


@pytest.mark.parametrize("error", [RuntimeError("FB video start: {'error': {'message': 'no', 'code': 200}}"), MK.Rejected("Meta refused the key")])
def test_a_refusal_of_the_right_uses_no_try_and_is_not_asked_again_for_hours(box, monkeypatch, error):
    dead = []; monkeypatch.setattr(MK, "mark_dead", lambda *a, **k: dead.append(a))
    box["fail"] = error; before = _youtube()
    for h in (0, 1, 3, 5): REL.fb_film(NOW + H(h))
    assert len(box["sends"]) == 1 and int(_fb()[0]["tries"]) == 0 and len(_said(box)) == 1 and dead == [] and box["mails"] == []
    assert "no right to post" in DASH._health()["fb_wait"]
    for h in (7, 14, 21, 28): REL.fb_film(NOW + H(h))
    assert len(box["sends"]) == 5 and int(_fb()[0]["tries"]) == 0 and len(_said(box)) == 1
    box["fail"] = None
    assert REL.fb_film(NOW + H(35))["ok"] and DASH._health()["fb_wait"] == ""
    assert _youtube() == before and box["yt"] == []


def test_a_failed_post_never_touches_the_youtube_post(box):
    box["fail"] = RuntimeError("FB video finish: offline fault"); before = _youtube()
    for h in (0, 3, 6, 9, 12): REL.fb_film(NOW + H(h))
    assert len(box["sends"]) == REL.FB_FILM_TRIES and _fb()[0]["state"] == REL.FAILED
    assert _youtube() == before and box["yt"] == []


def test_the_tick_does_facebook_after_every_youtube_step():
    src = inspect.getsource(MG.tick); at = src.index("REL65.fb_film(")
    for step in ("RELW.settle()", "RELW.way_up_tell()", "HGT.tick()", "CFO.owed_tick()", "SEON.link_next()", "SEOF.channel_film()"):
        assert src.index(step) < at, step


@pytest.mark.parametrize("scopes,cell", [(["pages_show_list"], "NO"), (["pages_manage_posts"], "")])
def test_the_daily_look_keeps_what_meta_says_of_the_right(monkeypatch, scopes, cell):
    monkeypatch.setenv("META_PAGE_KEY", "k"); monkeypatch.setenv("META_PAGE_APP_ACCESS", "a")
    monkeypatch.setattr(DR, "_meta_debug", lambda *a: (200, {"is_valid": True, "scopes": scopes}))
    assert REL.fb_right_look() == cell
    core.set_setting("FB_POST_RIGHT", "NO"); monkeypatch.setattr(DR, "_meta_debug", lambda *a: (500, {}))
    assert REL.fb_right_look() == "NO"                                # no answer changes nothing
    monkeypatch.delenv("META_PAGE_APP_ACCESS")
    assert REL.fb_right_look() == ""                                  # it cannot be asked: not known, the post itself will say


# ------------------------------------------------------------------ 2 Jan 2027: the end of the tick's job, and the reason after the last try
def test_an_upload_begins_only_with_eight_minutes_left(box, monkeypatch):
    monkeypatch.setenv("GITHUB_JOB", "tick"); monkeypatch.setattr(REL, "_TICK_T0", REL.time.monotonic() - 6 * 60)
    assert REL.fb_film(NOW)["skipped"] == "time" and box["sends"] == [] and _fb() == []      # no try, no record
    monkeypatch.setattr(REL, "_TICK_T0", REL.time.monotonic() - 60); assert REL.fb_film(NOW)["ok"]


def test_the_ticks_length_is_the_workflows():
    import re
    with open(".github/workflows/pipeline.yml", encoding="utf-8") as f: src = f.read()
    assert int(re.search(r"\n  tick:\n.*?timeout-minutes: (\d+)", src, re.S)[1]) == REL.TICK_JOB_MIN


def test_an_upload_a_killed_job_cut_off_uses_no_try_and_not_without_end(box):
    box["fail"] = KeyboardInterrupt(); tries = []      # the job dies in the upload: nothing is written after it
    for h in range(0, 18, 3):
        with pytest.raises(KeyboardInterrupt): REL.fb_film(NOW + H(h))
        tries.append(int(_fb()[0]["tries"]))
    assert tries == [1, 1, 1, 1, 2, 3]; assert REL.fb_film(NOW + H(30)).get("skipped") == "nothing due" and len(box["sends"]) == 6
    box["fail"] = None


def test_after_the_last_try_the_dashboard_says_why_and_nobody_is_called(box, monkeypatch):
    box["fail"] = RuntimeError("FB video finish: the file is too long"); cards = len(core.store().rows("Owner_Actions"))
    for h in (0, 3): REL.fb_film(NOW + H(h))
    assert REL.fb_film_lost(NOW + H(4)) == ""      # it is still tried
    REL.fb_film(NOW + H(6)); said = REL.fb_film_lost(NOW + H(7)); assert "'A film' is not on our Facebook page" in said and "the file is too long" in said
    monkeypatch.setattr(DASH, "now_utc", lambda: NOW + H(7)); assert DASH._health()["fb_wait"] == said and len(core.store().rows("Owner_Actions")) == cards and box["mails"] == []
    assert REL.fb_film_lost(NOW + dt.timedelta(days=20)) == ""
