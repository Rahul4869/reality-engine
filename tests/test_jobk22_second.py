"""JOB K22, second pass: a finished film still reaches the viewer and the next one is still made - with the cells as they ship, and a model the seller ended."""
import datetime as dt, json, types
import pytest
from whatifs import core
from tests.test_comicfilm import road, bought_drawings, NOW, row, paper, made_steps      # the long film's road with its stand-ins

D = dt.timedelta(days=1)


def told(): return [str(r.get("text") or "") for r in core.store().rows("Owner_Actions")]


def tick(CF, n):
    """One day as it runs: a film job and the tick's own look at what waits (release.way_up_tell, which hands a waiting film to his phone)."""
    import time_machine
    from whatifs import release as REL
    with time_machine.travel(NOW + n * D, tick=False):
        r = CF.run(NOW + n * D); REL.way_up_tell(NOW + n * D)
    return r


def films(): return [r for r in core.store().rows("Specials") if r.get("kind") == "setfilm"]


def more_ideas():
    core.store().append("Stories", [{"ts": core.iso(NOW), "kind": "comicidea", "id": f"idea-{w}", "json": json.dumps({"title": f"The {w} That Flew", "wish": f"a {w} that flies", "engine": "grows",
                                     "palette": "warm", "opening": "thing", "ending": "return", "state": "waiting"})} for w in ("Cup", "Pan", "Lamp", "Chair")])


# ------------------------------------------------------------------ 1. a strike: the next films are still made
def test_a_strike_stops_the_upload_and_not_the_next_film(road, monkeypatch, setting):
    from whatifs import comicfilm as CF, lastday as LD
    setting("POST_BY_HAND_ON", "TRUE")      # as it ships
    shut = [True]; monkeypatch.setattr(LD, "strike_until", lambda now=None: NOW + 8 * D if shut[0] else None)
    for n in range(7): tick(CF, n)
    assert len(films()) >= 2, "no film was made while YouTube took none"
    assert not [t for t in told() if "did not reach YouTube by itself" in t or "is not on YouTube yet" in t], "a film a strike holds was handed to him: he cannot put it up either"
    shut[0] = False
    for k in range(1, 13): tick(CF, 8 + k / 6)      # the jobs come every few hours
    assert all(r.get("yt_id") for r in films()[:2]), [r["status"] for r in films()]


# ------------------------------------------------------------------ 2. a film YouTube would not take, with the hand-post cell as it ships
def test_a_film_handed_to_his_phone_goes_up_by_itself_once_youtube_takes_a_later_one(road, monkeypatch, setting):
    """A channel is marked, as after Setup: with none marked nothing is handed to his phone (JOB K30 G2, a meant wait)."""
    setting("YT_CHANNEL_MARK", "x" * 16)
    from whatifs import comicfilm as CF, drift as DR, spinoff as SPO, notify as NT
    setting("POST_BY_HAND_ON", "TRUE"); more_ideas()
    shut, first, ups = [True], [], []; real = SPO._publish_long
    def up(path, title, desc, ep, **k):
        first[:1] = first[:1] or [ep]
        if shut[0]: raise DR.QuotaHeld("YouTube takes no request")
        ups.append(ep); return real(path, title, desc, ep, **k)
    monkeypatch.setattr(SPO, "_publish_long", up)
    for n in range(4): tick(CF, n)
    fid = first[0]; assert row(fid)["status"].startswith("UPLOAD_WAITING"), row(fid)["status"]      # his card stands
    shut[0] = False
    for n in range(4, 24): tick(CF, n)
    assert row(fid)["yt_id"] == "vidPUB" and ups.count(fid) == 1, (row(fid)["status"], ups)
    assert not [r for r in NT.open_rows() if r.get("dedupe_key") == f"special|{fid}"], "his card still asks for a film that is up"


# ------------------------------------------------------------------ 3. the Drive refuses pictures: nothing is bought over and over, and the film is not lost for it
def test_a_drive_that_refuses_buys_no_picture_again_and_again(road, monkeypatch):
    import requests, time_machine
    from collections import Counter
    from whatifs import comicfilm as CF, publish as PUB
    real, down = PUB.drive_upload, []
    def upload(path, name, **k):
        if "_pic-" in name: down.append(1)
        if down and down[-1] and (down[0] < 2): raise requests.HTTPError("403 Client Error: for url: https://www.googleapis.com/upload/drive/v3/files")
        return real(path, name, **k)
    monkeypatch.setattr(PUB, "drive_upload", upload)
    for n in range(20):
        t = NOW + dt.timedelta(hours=2 * n)
        with time_machine.travel(t, tick=False): CF.run(t)
    bought = Counter(road.bought); assert bought and max(bought.values()) <= 2, bought      # 40 hours: once a day, not once a visit
    down[:] = [2]      # the Drive takes files again
    for n in range(20, 26):
        t = NOW + dt.timedelta(hours=2 * n)
        with time_machine.travel(t, tick=False): r = CF.run(t)
        if r.get("ok"): break
    assert r.get("ok") and {"pic-place_kitchen", "pic-place_garden", "pic-place_roof", "pic-pic_3"} <= made_steps(r["id"]), (r, told())
    assert max(Counter(road.bought).values()) <= 3, Counter(road.bought)


def test_a_film_already_begun_is_finished_on_a_nearly_full_drive(road, monkeypatch):
    from whatifs import comicfilm as CF, preflight as PF, storyvoice as SV, voice as V
    real = SV.speak; n = [0]
    def once(*a, **k):
        n[0] += 1
        if n[0] == 1: raise V.NewVoiceOnce("503 Server Error")
        return real(*a, **k)
    monkeypatch.setattr(SV, "speak", once); tick(CF, 0)
    monkeypatch.setattr(PF, "drive_left_gb", lambda: 0.8)
    r = tick(CF, 1); assert r.get("ok"), r


# ------------------------------------------------------------------ 4. Google ends the model that checks the films and lists only a preview
def test_the_card_says_that_long_films_stop_until_his_one_tap(monkeypatch):
    from whatifs import drift as DR, notify as NT
    G = "gem" + "ini-"      # no model name typed in the tree (K11)
    found = {"gemini": {"ranked": {"gem_pro": []}, "preview_only": {"gem_pro": G + "9-pro-preview"}}}
    assert DR.revive("gem_pro", G + "8-pro", found=found, probe=lambda r, m: (False, "404")) is None
    card, = [r for r in NT.open_rows() if G + "8-pro" in str(r.get("text"))]
    assert "Long films stop until a new judge is in: tap 'Use the preview'" in card["text"] and "Nothing to do" not in card["text"], card["text"]
    assert card["tier"] == "now" and "PREVIEW gem_pro" in card["buttons"]
    DR._use_preview(card, "PREVIEW gem_pro"); assert "gem_pro" in str(core.S("PREVIEW_ALLOWED_ROLES"))      # the tap works


# ------------------------------------------------------------------ 5. fal ends the narrator's voice model
def test_an_ended_voice_model_is_told_truly_and_no_film_after_film_is_written_for_it(road, monkeypatch, setting):
    from whatifs import comicfilm as CF, storyvoice as SV, voice as V
    def speak(*a, **k): raise V.NewVoiceOnce("""the Shorts' voice could not speak: ElevenLabs on fal failed: fal submit 404: {"detail": "Application 'eleven-v4' not found"}""")
    monkeypatch.setattr(SV, "speak", speak)
    for n in range(10): tick(CF, n)
    assert [c[0] for c in road.calls].count("script") == 1, road.calls      # one a week at most, never one every few days
    assert len([t for t in told() if "voice model" in t]) == 1 and not [t for t in told() if "goes on by itself" in t], told()
    for n in range(11, 13): tick(CF, n)
    assert [c[0] for c in road.calls].count("script") == 2      # tried again after its rest: it goes on by itself once the voice is back


# ------------------------------------------------------------------ 1b. a strike while an upload's answer is missing
def test_a_strike_never_parks_production_on_a_half_sent_film(road, monkeypatch, setting):
    from whatifs import comicfilm as CF, lastday as LD, spinoff as SPO, publish as PUB
    def lost(*a, **k): raise RuntimeError("YouTube start 503: backend error")
    monkeypatch.setattr(SPO, "_publish_long", lost); monkeypatch.setattr(PUB, "unheld_all", lambda *a, **k: [])
    tick(CF, 0); fid = films()[0]["id"]; assert films()[0]["status"] == CF.SENDING
    monkeypatch.setattr(LD, "strike_until", lambda now=None: NOW + 20 * D)
    tick(CF, 2)      # the list is asked: it is not there
    assert CF.unsent(NOW + 2 * D + dt.timedelta(hours=2)) is None, "every job of the strike would be spent on this film"


# ------------------------------------------------------------------ corrections of the first pass
def test_a_finished_film_is_sent_when_the_machine_minutes_are_short(monkeypatch, setting):
    from whatifs import baitclip as BC, builds as BLD, comicfilm as CF, machine_time as MT, setfilm as SF
    setting("COMIC_ON", "TRUE"); started = []
    monkeypatch.setattr(BC, "due", lambda now: False); monkeypatch.setattr(BLD, "dispatch", lambda w, i, ref="main": started.append(w) or True)
    monkeypatch.setattr(MT, "_private", lambda: True); monkeypatch.setattr(MT, "room", lambda kind, now=None: (False, "USD 0.80 of machine time is left"))
    monkeypatch.setattr(CF, "due", lambda now=None, hand=False: "send")      # what setfilm really hears for a comic film is "comic", whatever the job would do
    assert SF.start(NOW) and started == ["special.yml"]


def test_no_long_film_is_paid_for_while_its_drawing_cannot_be_started(monkeypatch, setting):
    import requests
    from whatifs import baitclip as BC, builds as BLD, comicfilm as CF, setfilm as SF
    setting("COMIC_ON", "TRUE"); sent = []
    monkeypatch.setattr(BC, "due", lambda now: False); monkeypatch.setattr(BLD, "FAKE", False); monkeypatch.setattr(BLD, "_EXPIRED", [False])
    monkeypatch.setattr(requests, "get", lambda url, headers=None, **k: types.SimpleNamespace(status_code=401, text=""))
    monkeypatch.setattr(requests, "post", lambda url, headers=None, **k: sent.append(url) or types.SimpleNamespace(status_code=204, text=""))
    monkeypatch.setenv("GH_MERGE_TOKEN", "owner"); monkeypatch.setenv("GH_ACTIONS_TOKEN", "actions"); monkeypatch.setenv("GH_REPO", "o/r")
    monkeypatch.setattr(CF, "due", lambda now=None, hand=False: "film")
    assert not SF.start(NOW) and sent == [] and [t for t in told() if "long film" in t and "GH_MERGE_TOKEN" in t]
    monkeypatch.setattr(CF, "due", lambda now=None, hand=False: "send"); assert SF.start(NOW) and len(sent) == 1      # a finished film still goes out


# ------------------------------------------------------------------ what a second reader of this patch found
def test_a_voice_that_came_back_within_the_film_rests_nobody(road, monkeypatch):
    from whatifs import comicfilm as CF, storyvoice as SV, voice as V
    real = SV.speak; n = [0]
    def once(*a, **k):
        n[0] += 1
        if n[0] == 1: raise V.NewVoiceOnce("fal submit 404: Application 'eleven-v4' not found")
        return real(*a, **k)
    monkeypatch.setattr(SV, "speak", once)
    tick(CF, 0); assert tick(CF, 1).get("ok")
    assert CF.room(NOW + 2 * D), "a film that was made rests no one"


def test_a_film_he_put_up_himself_and_left_private_is_not_marked_posted(road, monkeypatch, setting):
    """A channel is marked, as after Setup: with none marked nothing is handed to his phone (JOB K30 G2, a meant wait)."""
    setting("YT_CHANNEL_MARK", "x" * 16)
    from whatifs import comicfilm as CF, drift as DR, spinoff as SPO, publish as PUB, notify as NT
    setting("POST_BY_HAND_ON", "TRUE")
    def up(*a, **k): raise DR.QuotaHeld("YouTube takes no request")
    monkeypatch.setattr(SPO, "_publish_long", up)
    for n in range(4): tick(CF, n)
    r = films()[0]; assert r["status"].startswith("UPLOAD_WAITING")
    monkeypatch.setattr(PUB, "on_channel", lambda title, since=None: "HIS_PRIVATE")      # on his channel, not public yet
    CF._take_up(NOW + 5 * D)
    assert row(r["id"])["status"].startswith("UPLOAD_WAITING") and [c for c in NT.open_rows() if c.get("dedupe_key") == f"special|{r['id']}"], row(r["id"])["status"]


def test_a_full_drive_buys_a_picture_it_cannot_keep_once(road, monkeypatch):
    import requests
    from collections import Counter
    from whatifs import comicfilm as CF, publish as PUB, preflight as PF
    real = PUB.drive_upload
    def upload(path, name, **k):
        if "_pic-" in name:
            monkeypatch.setattr(PF, "drive_left_gb", lambda: 0.0); raise requests.HTTPError("403 Client Error: for url: https://www.googleapis.com/upload/drive/v3/files")
        return real(path, name, **k)
    monkeypatch.setattr(PUB, "drive_upload", upload)
    for n in range(6): tick(CF, n)
    assert Counter(road.bought) == {"place_kitchen.png": 1}, Counter(road.bought)


def test_no_second_resend_is_promised(road):
    from whatifs import comicfilm as CF
    r = tick(CF, 0); fid = r["id"]; core.store().update("Specials", "id", fid, {"yt_id": "", "status": "x"})
    CF._try(fid, {"yt_no": True, "again": True}, NOW); CF._held_up({"id": fid, "title": "T"}, "its upload broke 4 times")
    line = [t for t in told() if "did not reach YouTube" in t][-1]
    assert "tries it again by itself" in line, line      # K53: a film YouTube refused comes back at a later visit, so no line says it is over


def test_a_film_already_waiting_when_a_strike_begins_is_not_handed_to_his_phone(road, monkeypatch, setting):
    import time_machine
    from whatifs import comicfilm as CF, lastday as LD, release as REL, spinoff as SPO
    setting("POST_BY_HAND_ON", "TRUE"); real = SPO._publish_long
    def dead(*a, **k): raise core.GoogleSignInDead("the sign-in")
    monkeypatch.setattr(SPO, "_publish_long", dead)
    with pytest.raises(core.GoogleSignInDead), time_machine.travel(NOW, tick=False): CF.run(NOW)
    monkeypatch.setattr(SPO, "_publish_long", real)
    shut = [True]; monkeypatch.setattr(LD, "strike_until", lambda now=None: NOW + 8 * D if shut[0] else None)
    for n in (2, 4, 7):
        with time_machine.travel(NOW + n * D, tick=False): REL.way_up_tell(NOW + n * D)
    shut[0] = False
    with time_machine.travel(NOW + 8 * D + dt.timedelta(hours=2), tick=False): REL.way_up_tell(NOW + 8 * D + dt.timedelta(hours=2))
    assert films()[0]["status"] == "HELD (no film verdict)", films()[0]["status"]
