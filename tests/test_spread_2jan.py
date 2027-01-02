"""GAPS 5 (2 Jan 2027): winning, keeping and bringing back viewers. Offline, WI_FAKE=1."""
import json

import pytest
from whatifs import carousel as CA, core, comicwrite as CW, filmteaser as FT, release as REL
from tests.test_filmteaser_1jan import film, short, picker, plan, on      # noqa: F401 - fixture

LINE = "Send this to the one who would take the deal"


# ------------------------------------------------------------------ 2. a reason to send it
def test_only_an_honest_send_line_is_kept():
    assert CW.send_of({"send_line": LINE + "."}) == LINE
    for bad in ("Send this to everyone you know right now today", "Please send this to the one who would take it", "Send this to the one; who=x would do it here",
                "Like and send this to the one who would", "Send this to a friend", "Tell the one who would take this deal today", "", None):
        assert CW.send_of({"send_line": bad}) == "", bad


def test_the_writer_is_asked_for_it_and_a_mend_keeps_it():
    assert "send_line" in CW.SEND_ASK
    out = CW._keep_sub({"x": 1}, {"send_line": LINE})
    assert out["send_line"] == LINE


def test_the_reel_s_last_row_carries_it(on, setting):
    setting("META_ON", "TRUE"); setting("IG_PROFILE_LINK_SURE", "TRUE")
    t, p = plan(ask=picker()[0]); p["send"] = LINE
    rows = FT.small(p, "meta"); words = [r[2] for r in rows]
    bottom = max(rows, key=lambda r: r[4])[2]
    assert "SEND THIS TO" in bottom and any("FULL FILM" in w for w in words)
    assert not any("SEND THIS" in r[2] for r in FT.small(p, "youtube"))
    assert FT.turns(p).endswith(";send=" + LINE)
    assert FT.turns_again("story_scene_of=X" + FT.turns(p), {}) == "story_scene_of=X"


def test_without_the_link_row_the_send_line_takes_the_follow_row_s_place(on, setting):
    setting("META_ON", "TRUE"); setting("FOLLOW_REST_SURE", "TRUE")
    t, p = plan(ask=picker()[0]); p["send"] = LINE
    words = " ".join(r[2] for r in FT.small(p, "meta"))
    assert "SEND THIS TO" in words and "FOLLOW" not in words


def test_no_line_no_send(on, setting):
    setting("META_ON", "TRUE")
    t, p = plan(ask=picker()[0])
    assert "SEND" not in " ".join(r[2] for r in FT.small(p, "meta")) and "send=" not in FT.turns(p)
    row = {"id": "S1", "kind": "short", "title": "What if cats could talk?", "script": "Your cat talks.", "turns": ""}
    assert "Send" not in json.dumps(REL.texts(row))


def test_the_caption_carries_it_on_instagram_and_facebook_only():
    row = {"id": "S1", "kind": "short", "title": "What if cats could talk?", "script": "Your cat talks.", "turns": "story_scene_of=L;send=" + LINE}
    tx = REL.texts(row)
    assert LINE + "." in tx["instagram"]["caption"] and LINE + "." in tx["facebook"]["description"]
    assert LINE not in tx["youtube"]["description"]
    assert not tx["instagram"]["caption"].split("\n")[-1].startswith(LINE) or "#" not in tx["instagram"]["caption"]
    assert REL.text_issues("instagram", tx["instagram"]["caption"]) == [] and REL.text_issues("facebook", tx["facebook"]["description"]) == []


# ------------------------------------------------------------------ 1. picture posts from the story films
def _public_film(setting, fid="LF1", hours=48):
    setting("META_ON", "TRUE")
    at = core.now_utc() - __import__("datetime").timedelta(hours=hours)
    core.store().append("Specials", [{"ts": core.iso(at), "id": fid, "kind": "setfilm", "format": "comic", "status": "POSTED", "yt_id": "v1", "title": "What If Your Kettle Could Fly?", "file": "drive:F1", "publish_at": core.iso(at)}])


def test_the_words_of_a_picture_post():
    got = CA.story_words("What If Your Kettle Could Fly?", {"mirror": "Your mum would ground it.", "dare": {"claim": "It only flies when you lie.", "ask": "Would you lie?"}})
    assert 4 <= len(got) <= 6 and got[0][0] == "What If Your Kettle Could Fly?" and got[-1][0] == "THE WHOLE STORY"
    assert 4 <= len(CA.story_words("What If Dogs Talk", {})) <= 6


def test_stills_are_cut_from_the_film_to_four_by_five(tmp_path):
    import subprocess
    from PIL import Image
    film = str(tmp_path / "f.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=10:duration=20", film], check=True)
    got = CA.stills(film, 5, str(tmp_path / "s"))
    assert len(got) == 5 and all(Image.open(p).size == (864, 1080) for p in got)


def test_a_public_film_gets_one_picture_post_a_day(setting, monkeypatch):
    _public_film(setting); _public_film(setting, "LF2", 30)
    from whatifs import shown as SHOWN
    monkeypatch.setattr(SHOWN, "public_hours", lambda rows, now: {r["id"]: core.parse_iso(r["ts"]) for r in rows})

    def make(row):
        core.store().append("Carousels", [{"ts": core.iso(), "episode_id": k, "files": "a,b,c,d", "caption": "q?", "status": "READY", "ig_id": ""} for k in (row["id"], row["id"] + "|fb")]); return True
    monkeypatch.setattr(CA, "story_make", make); from whatifs import judgejob as JJ
    monkeypatch.setattr(JJ, "can_look", lambda: False); assert CA.story_tick() is None and not core.store().rows("Carousels") and CA.owed()["id"] == "LF2" and not CA.make_owed()      # the tick's machine has no ffmpeg: no try, no FAILED row
    monkeypatch.setattr(JJ, "can_look", lambda: True); assert CA.make_owed() and CA.owed() is None; monkeypatch.setattr(JJ, "can_look", lambda: False)
    assert CA.story_tick() == "LF2"
    monkeypatch.setattr(JJ, "can_look", lambda: True)
    st = {r["episode_id"]: r["status"] for r in core.store().rows("Carousels")}
    assert st == {"LF2": "POSTED", "LF2|fb": "POSTED"}
    assert CA.story_tick() is None                                                          # its own day
    assert CA.story_tick(core.now_utc() + __import__("datetime").timedelta(hours=21)) == "LF1"


def test_the_switch_and_the_door_stop_the_picture_post(setting, monkeypatch):
    _public_film(setting, hours=2)
    from whatifs import shown as SHOWN
    monkeypatch.setattr(SHOWN, "public_hours", lambda rows, now: {r["id"]: core.parse_iso(r["ts"]) for r in rows})
    assert CA.story_tick() is None and not core.store().rows("Carousels")                       # never the day it went public
    setting("PICTURE_POSTS_ON", "FALSE"); assert CA.story_tick(core.now_utc() + __import__("datetime").timedelta(days=2)) is None


# ------------------------------------------------------------------ 7. the hand list
def test_one_block_of_the_hand_list_in_the_order_of_doing(setting, monkeypatch):
    from whatifs import postpage as PP, shown as SHOWN
    _public_film(setting)
    monkeypatch.setattr(SHOWN, "public_hours", lambda rows, now: {r["id"]: core.parse_iso(r["ts"]) for r in rows})
    PP.keep("LF1", titles=["What If Your Kettle Flew?"], covers={"B": "drive:CB"})
    core.store().append("Specials", [{"id": "SH1", "kind": "short", "yt_id": "s1", "turns": "story_scene_of=LF1;story_scene=1", "slate": "story:LF1.1"}])
    got = PP.hand_list()
    assert len(got) == 1 and got[0]["id"] == "LF1"
    do = [s["do"] for s in got[0]["steps"]]
    for word in ("cover 2 and title 2", "playlist", "pin", "Related video", "end screen", "dubs", "story", "first" if False else "one group", "second group", "Answer two comments"):
        assert any(word.lower() in x.lower() for x in do), word
    assert "What If Your Kettle Flew?" == got[0]["steps"][0]["copy"]
    assert PP.snapshot()["hand"][0]["id"] == "LF1"
    html = open("mission_control/mission_control.html", encoding="utf-8").read()
    assert "function postHand(" in html and "${postHand(p)}" in html


def test_what_the_program_did_itself_is_not_listed(setting, monkeypatch):
    from whatifs import postpage as PP, shown as SHOWN, seo as SEO
    _public_film(setting)
    monkeypatch.setattr(SHOWN, "public_hours", lambda rows, now: {r["id"]: core.parse_iso(r["ts"]) for r in rows})
    core.store().append("Feature_Ledger", [{"stage": SEO.LONG_STAGE, "episode_id": "LF1", "status": "added", "feature": "playlist"}])
    assert not any("playlist '" in s["do"] for s in PP.hand_list()[0]["steps"])


def test_two_weak_days_give_one_card_with_a_new_title_and_cover(setting, monkeypatch):
    from whatifs import daytwo as DT, handback as HB, postpage as PP, notify as NT, longcold as LC
    setting("DAY_TWO_ON", "TRUE"); monkeypatch.setattr(HB, "hands_off", lambda: True)
    now = core.now_utc(); pub = now - __import__("datetime").timedelta(hours=72)
    monkeypatch.setattr(LC, "_films", lambda n: [({"id": "LF1", "yt_id": "v1", "title": "What If Your Kettle Could Fly?"}, pub)])
    monkeypatch.setattr(DT, "_numbers", lambda r, p: {"impressions": 0.0, "ctr": None, "avg_view_pct": None, "ret30": None})
    monkeypatch.setattr(DT, "_days_there", lambda *a: True)
    PP.keep("LF1", titles=["What If Your Kettle Flew?"], covers={"B": "drive:CB"})
    DT.read(now); DT.read(now)
    got = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "daytwo_hand|LF1"]
    assert len(got) == 1 and "What If Your Kettle Flew?" in got[0]["text"] and "CB" in got[0]["text"]


# ------------------------------------------------------------------ 3. Instagram and Facebook count
def test_a_reel_that_keeps_people_is_a_winner():
    from whatifs import breakout as BO
    sig = {"reach": 100000, "shares": 0, "reposts": 0, "ig_reels_avg_watch_time": 36000}
    assert BO.reel_hit(100, [], sig, 40)[0] == "stays"
    assert BO.reel_hit(100, [], dict(sig, ig_reels_avg_watch_time=12000), 40)[0] == ""
    assert BO.reel_hit(100, [], dict(sig, reach=3), 40)[0] == ""


def test_a_winning_reel_steers_the_next_long_film(monkeypatch):
    from whatifs import breakout as BO, longlearn as LL, scenecut as SC
    got = []
    monkeypatch.setattr(SC, "_special", lambda k: {"SH1": {"id": "SH1", "turns": "story_scene_of=LF1;story_scene=1", "slate": "story:LF1.1"}, "LF1": {"id": "LF1", "yt_id": "v1"}}.get(k, {}))
    monkeypatch.setattr(LL, "hit", lambda *a, **k: got.append((a[0], a[1], k.get("reel"))))
    BO._steers("SH1", 50000, "instagram", core.now_utc())
    assert got == [("LF1", "v1", "Instagram")]


def test_demand_and_the_newest_hit_lift_an_idea(setting):
    from whatifs import comicidea as CI, comicfilm as CF
    kept = [{"title": "plain", "best": 7.0}, {"title": "wanted", "best": 6.0}, {"title": "proven", "best": 6.5, "hit": "v9"}]
    CI.rank_up(kept, [{"hit": "v9", "views": 5e6}], lambda q: [2_000_000] if q == "wanted" else [10])
    best = {i["title"]: i["best"] for i in kept}
    assert best == {"plain": 7.0, "wanted": 8.0, "proven": 7.5}


def test_the_tick_sends_for_the_job_that_cuts_the_slides_and_not_every_hour(setting, monkeypatch):
    """2 Jan 2027: the slides were cut by the tick, whose machine has no ffmpeg: every film got one FAILED row and no picture post, for ever."""
    import datetime as dt
    from whatifs import builds as BLD, judgejob as JJ, judgenext as JN, manage as MG, shown as SHOWN, smallproof as SMP
    _public_film(setting); sent = []; now = core.now_utc()
    monkeypatch.setattr(SHOWN, "public_hours", lambda rows, now: {r["id"]: core.parse_iso(r["ts"]) for r in rows}); monkeypatch.setattr(JJ, "can_look", lambda: False); monkeypatch.setattr(JJ, "open_films", lambda: [])
    monkeypatch.setattr(SMP, "due", lambda now: ""); monkeypatch.setattr(JN, "due", lambda now: None); monkeypatch.setattr(MG, "paused", lambda *a: False); monkeypatch.setattr(MG, "_gh", lambda *a, **k: {"workflow_runs": []}); monkeypatch.setattr(BLD, "dispatch", lambda w, i: sent.append((w, i)) or True)
    assert JJ.start(now) and sent == [("special.yml", {"kind": JJ.KIND})] and not JJ.start(now + dt.timedelta(minutes=30)) and JJ.start(now + dt.timedelta(minutes=70)) and not JJ.start(now + dt.timedelta(minutes=150))
    setting("PICTURE_POSTS_ON", "FALSE"); assert not JJ.start(now + dt.timedelta(hours=9)) and len(sent) == 2
