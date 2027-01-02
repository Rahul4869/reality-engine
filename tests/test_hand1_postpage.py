"""HAND1: one page that serves the owner's part, film by film. The snapshot's key "post" (whatifs/postpage.py), the page's part "Post this"
(mission_control.html), the one message with one link, and the "Needs you" rows. Offline, WI_FAKE=1; the page's behaviour is driven in a real headless
browser where one is installed (as tests/test_dash_panel.py), else those tests are skipped."""
import datetime as dt, json, os, re, shutil, subprocess, tempfile, time

import pytest

from whatifs import core, dash as DS, handback as HB, notify as NT, publicdoor as DOOR, publish as PUB, release as REL, shorts2 as SH, shown as SHOWN
from whatifs import comicfilm as CF, makingof as MK
from whatifs import postpage as PP
from tests.test_comicfilm import NOW, bought_drawings, road      # noqa: F401 - fixtures
from tests.test_longbyhand import TITLE, cards, channel, hand, post, row, waiting      # noqa: F401 - fixtures
from tests.test_v12_owner_face import _render
from tests.test_ag8_earned import T0, _earned, _long, _short
from tests.test_drafts_2jan import up      # noqa: F401 - fixture

H = lambda h: dt.timedelta(hours=h)
PAGE = "mission_control/mission_control.html"
PAGE_URL = "https://relay.example.workers.dev/app/abcdefghijklmnopqrstuvwxyz/"
NASTY = 'What If "Your" Cat\'s Shadow <Talked> & Left?'
NASTY_DESC = 'Line one says "hello".\nIt\'s the cat\'s turn.\n\n#Cats <3 & more'


@pytest.fixture(autouse=True)
def before_the_law(monkeypatch):
    for k, v in (("MESSAGES_FEW_ON", "FALSE"), ("DAILY_BRIEF_ON", "TRUE")): monkeypatch.setitem(core.DEFAULTS, k, (v, *core.DEFAULTS[k][1:]))


def _snap(now=NOW): return PP.snapshot(now)


def _plant_long(fid, title, at, word="public", **more):
    """A long film that waits by hand, planted as comicfilm._hand_over leaves it, without its card."""
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": fid, "kind": "setfilm", "format": CF.FORMAT, "status": SH.HAND_WAITS, "title": title, "file": f"drive:F{fid}", "cover": f"drive:C{fid}", "yt_id": "", **more}])
    CF._hand_keep(fid, {"state": "wait", "word": word, "since": core.iso(NOW), "file": f"drive:F{fid}", "sec": 600, "sha": "x"}, NOW, **({"at": core.iso(at)} if at else {}))


def _plant_short(setting, monkeypatch, sid="SH20261221100000", title="What If Cats Could Talk", now=NOW):
    """A story Short that waits: its row as shorts2 leaves it, the judge's yes, and the card the tick writes."""
    setting("POST_BY_HAND_ON", "TRUE"); setting("PAUSED", "FALSE"); setting("QUIET_HOURS_IST", "00:00-00:00"); setting("NOTIFY_NOW_MAX_PER_DAY", "50")
    monkeypatch.setattr(PUB, "drive_rename", lambda fid, name: True)
    core.store().append("Specials", [{"ts": core.iso(now), "id": sid, "kind": "short", "title": title, "slate": "story:cats", "premise": "What if cats could talk?", "file": f"drive:F{sid}", "status": SH.HAND_WAITS, "made": core.iso(now), "sec": "40", "yt_id": ""}])
    DOOR.record(sid, "pass", {}, "d1")
    assert SH.hand_cards(now) == 1
    return sid


# ------------------------------------------------------------------ the data
def test_nothing_waits_no_part(setting, tmp_path):
    setting("TWO_SCREENS_ON", "TRUE")
    assert _snap() is None
    s = DS.build_snapshot(); assert s.get("post") is None
    home = _render(json.loads(json.dumps(s)), tmp_path, "none")["home"]
    assert "Post this" not in home and 'id="post"' not in home


def test_a_waiting_long_film_carries_everything_he_needs(road, waiting, channel):
    fid = waiting(); p = _snap(); v = p["video"]; r = row(fid); at = CF._tried(fid)["at"]
    assert (v["id"], v["title"], v["at"], v["short"]) == (fid, TITLE, at, False)
    assert v["film"] == f"https://drive.google.com/uc?export=download&id={hand(fid)['file'][6:]}"
    assert v["cover"] == f"https://drive.google.com/uc?export=download&id={r['cover'][6:]}"
    assert v["pic"] == f"api/thumb/{PP.thumb_id(fid)}/A" and DS.THUMB_RX.match(PP.thumb_id(fid))
    wd = os.path.join(core.WORK, "check"); os.makedirs(wd, exist_ok=True); desc, _tags, _rec = CF.upload_words(r, wd)
    assert v["desc"] == PUB.clean_meta(r["title"], desc, [])[1] and "\n" in v["desc"]
    assert v["card"] == cards()[0]["id"] and p["cards"] == [cards()[0]["id"]]
    assert "cover" not in v["chips"] and len(v.get("covers") or []) >= 1 and all(c["cover"].startswith("https://drive.google.com/uc?") and c["key"] in "BC" for c in v["covers"])


def test_covers_a_b_c_go_through_put_thumb(road, channel, setting, monkeypatch):
    got = []; monkeypatch.setattr(DS, "put_thumb", lambda vid, path, key="A": got.append((vid, key, os.path.exists(path))) or True)
    setting("LONG_BY_HAND", "public"); r = CF.run(NOW); assert r["ok"], r
    tid = PP.thumb_id(r["id"])
    assert got[0] == (tid, "A", True) and (tid, "B", True) in got and all(x[0] == tid and x[2] for x in got)


def test_a_film_whose_extras_cannot_be_made_still_goes_to_him_and_shows_without_them(road, channel, setting, monkeypatch):
    def boom(*a, **k): raise RuntimeError("planted")
    monkeypatch.setattr(CF, "upload_words", boom)
    setting("LONG_BY_HAND", "public"); r = CF.run(NOW); assert r["ok"], r
    assert row(r["id"])["status"] == SH.HAND_WAITS and len(cards()) == 1
    v = _snap()["video"]; assert v["title"] == TITLE and not v.get("desc") and not v.get("titles") and v["film"]
    for h in (1, 2, 3, 4, 5): CF.by_hand_tick(NOW + H(h))      # asked again a few times, then left: never a stop
    assert row(r["id"])["status"] == SH.HAND_WAITS and int(PP.kept(r["id"])["tries"]) == 3


def test_chips_carry_all_the_seven_steps_said(road, waiting, channel, setting):
    fid = waiting(); at = core.parse_iso(CF._tried(fid)["at"])
    clock = at.astimezone(NT.IST).strftime("%H:%M")
    assert _snap()["video"]["chips"] == [f"Channel: {core.channel_name()}", "Not for kids", "AI: no", f"Schedule {clock}"]
    assert _snap(at + H(1))["video"]["chips"][-1] == "Public"      # its hour is past: put it up now
    CF._hand_keep(fid, dict(hand(fid), word="private"), NOW)
    assert _snap()["video"]["chips"][-1] == f"Schedule {clock}"      # ruling 4: whatever the cell's word, no program opens what a person put up


def test_a_shorts_chips_are_what_its_card_says(setting, monkeypatch):
    sid = _plant_short(setting, monkeypatch); v = _snap()["video"]
    assert v["short"] and "cover" not in v and v["film"].endswith(f"id=F{sid}")
    assert v["chips"] == [f"Channel: {core.channel_name()}", "Not for kids", "AI: no", f"Song if you like: {SH._hand_mood({'id': sid})}, very low", PP.schedule(v["at"], NOW), "Pin the first comment"] and v["chips"][4].startswith("Schedule ")
    assert v["comment"] == SH._hand_comment(next(r for r in core.store().rows("Specials") if r["id"] == sid))
    b = REL.want_youtube(REL.texts(next(r for r in core.store().rows("Specials") if r["id"] == sid)))[0]["snippet"]
    assert (v["title"], v["desc"]) == (b["title"], b["description"])


def test_the_next_hour_comes_first_and_at_most_three_lines_follow(setting):
    setting("PAUSED", "FALSE")
    _plant_long("SC20261221100000", "Later", NOW + H(50)); _plant_long("SC20261221100001", "Sooner", NOW + H(5)); _plant_long("SC20261221100002", "Middle", NOW + H(20))
    _plant_long("SC20261221100003", "Last", NOW + H(90)); _plant_long("SC20261221100004", "Very last", NOW + H(99))
    p = _snap()
    assert p["video"]["title"] == "Sooner"
    assert p["next"] == [{"what": "a long film", "at": core.iso(NOW + H(h))} for h in (20, 50, 90)]
    text = json.dumps(p); assert "Very last" not in text and "Middle" not in text      # only the one video is told whole


def test_the_snapshot_carries_no_secret_and_no_video_that_does_not_wait(setting, monkeypatch):
    setting("TWO_SCREENS_ON", "TRUE"); setting("PAUSED", "FALSE"); setting("DASH_PAGE_URL", PAGE_URL)
    monkeypatch.setenv("SHEET_ID", "sheet-id-0123456789"); monkeypatch.setenv("FAL_KEY", "fal-secret-0123456789")
    _plant_long("SC20261221100000", "Waits", NOW + H(5))
    for fid, status, yt in (("SC20261221200000", "POSTED", "vidPOSTED01"), ("SC20261221200001", "HELD (a check)", ""), ("SC20261221200002", "PRIVATE (x)", "vidPRIV0001")):
        core.store().append("Specials", [{"ts": core.iso(NOW), "id": fid, "kind": "setfilm", "format": CF.FORMAT, "status": status, "title": f"No {fid}", "file": f"drive:F{fid}", "yt_id": yt}])
    s = DS.build_snapshot(); text = json.dumps(s["post"])
    assert s["post"]["video"]["title"] == "Waits"
    assert not re.search(r"SC2026122120000|vidPOSTED01|vidPRIV0001", text)
    whole = json.dumps(s)
    assert "sheet-id-0123456789" not in whole and "fal-secret-0123456789" not in whole and "abcdefghijklmnopqrstuvwxyz" not in whole      # the page's own address too


def test_the_text_of_the_copy_buttons_is_the_very_text(setting):
    """The scrub of the snapshot rewrites "Key <long word>": a title or a description he copies is never rewritten by it."""
    setting("TWO_SCREENS_ON", "TRUE"); setting("PAUSED", "FALSE")
    _plant_long("SC20261221100000", "The Key Responsibilities", NOW + H(5)); PP.keep("SC20261221100000", desc="Key responsibilities of a cat.", ready=True)
    v = DS.build_snapshot()["post"]["video"]
    assert (v["title"], v["desc"]) == ("The Key Responsibilities", "Key responsibilities of a cat.")


def test_a_private_draft_has_one_link_and_one_chip(setting):
    """A long draft as the three steps leave it: its id in LONG_BY_HAND_STATE, its row private, its one card."""
    _earned(setting); setting("LONG_BY_HAND_STATE", json.dumps({"mode": "draft", "base": 100, "film": "SC20261221100000", "trials": ["SC20261221100000"]}))
    r = {"ts": core.iso(NOW), "id": "SC20261221100000", "kind": "setfilm", "format": CF.FORMAT, "status": "PRIVATE (draft waiting for you to publish)", "title": "A Draft", "file": "drive:F", "cover": "drive:C", "yt_id": "vidDRAFT001"}
    core.store().append("Specials", [r]); HB.draft_card(r, "vidDRAFT001", core.iso(NOW + H(5)), NOW)
    p = _snap(); v = p["video"]; c, = [c for c in core.store().rows("Owner_Actions") if c["dedupe_key"] == "draft|SC20261221100000"]
    assert p["cards"] == [c["id"]] == [v["card"]] and NT.his_time(NOW + H(5)) in c["text"] and v["at"] == core.iso(NOW + H(5))
    assert v["draft"] == "https://studio.youtube.com/video/vidDRAFT001/edit" and v["chips"] == [f"Schedule {(NOW + H(5)).astimezone(NT.IST):%H:%M}"]
    assert not v.get("film") and not v.get("cover") and not v.get("desc") and not v.get("covers") and not v.get("titles")
    assert _snap(NOW + H(6))["video"]["chips"] == ["Publish"]
    HB.draft_public("SC20261221100000", "long", NOW + H(6)); p = _snap(NOW + H(7)); assert "video" not in p and p["up"] == {"link": "https://youtu.be/vidDRAFT001"}


def test_a_short_draft_as_the_program_really_leaves_it_waits_on_the_page_until_it_is_public(up):
    """The real road: the program uploaded it private (release._youtube), its row says POSTED; only handback knows that it is a draft."""
    p = PP.snapshot(T0); v = p["video"]; c, = [c for c in core.store().rows("Owner_Actions") if c["dedupe_key"] == "draft|SH50"]
    assert v["short"] and v["draft"] == f"https://studio.youtube.com/video/{up['vid']}/edit" and not v.get("film") and p["cards"] == [c["id"]]
    assert core.parse_iso(v["at"]) > T0 and NT.his_time(v["at"]) in c["text"] and v["chips"] == [PP.schedule(v["at"], T0)]
    core.store().update("Specials", "id", "SH50", {"status": "HELD (a check)"}); assert PP.snapshot(T0) is None
    core.store().update("Specials", "id", "SH50", {"status": "POSTED"}); up["says"]["privacyStatus"] = "public"; HB.daily(T0 + H(24))
    p = PP.snapshot(T0 + H(25)); assert "video" not in p and p["up"] == {"link": f"https://youtu.be/{up['vid']}"}


def test_a_drafts_daily_reminder_does_not_swallow_the_one_for_a_film_to_put_up(setting, monkeypatch):
    setting("PROGRAM_UPLOADS_ON", "EARNED")      # as it ships: with TRUE the program takes the film after a day and reminds nobody
    sid = _plant_short(setting, monkeypatch); c, = cards(); out = []; monkeypatch.setattr(NT, "_deliver_now", lambda r: out.append(r["dedupe_key"]) or True)
    core.store().update("Owner_Actions", "id", c["id"], {"created": core.iso(NOW), "last_at": core.iso(NOW)})
    core.store().append("Owner_Actions", [{"id": "D1", "kind": "post_film", "status": "OPEN", "dedupe_key": "draft|SH9", "created": core.iso(NOW), "last_at": core.iso(NOW + H(24))}])
    SH._hand_again(NOW + H(25)); assert out == [f"special|{sid}"]


def test_the_making_of_film_waits_like_any_other(setting, monkeypatch):
    setting("PAUSED", "FALSE"); setting("PROGRAM_UPLOADS_ON", "FALSE"); pics = []
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "")); monkeypatch.setattr(REL, "master", lambda r, *a: ("x.mp4", "sha")); monkeypatch.setattr(PUB, "drive_download", lambda fid, path: path)
    monkeypatch.setattr(DS, "put_thumb", lambda vid, path, key="A": pics.append((vid, key)) or True); monkeypatch.setattr(PUB, "unheld", lambda title, since=None: ("vidMAKING01", ""))
    r = {"ts": core.iso(NOW), "id": "MK003", "kind": MK.KIND, "format": MK.FORMAT, "title": "How We Made It", "status": MK.MADE, "file": "drive:FMK", "cover": "drive:CMK", "yt_id": "", "line_map": json.dumps({"desc": "How the film was made."})}
    core.store().append("Specials", [r]); assert _snap() is None      # no card yet
    assert MK.send(r, NOW)["did"] == "hand"; v = _snap()["video"]; c, = cards()
    assert c["text"].startswith("A short film of how our best one was made is ready to put on YouTube.\nHow We Made It\n") and NT.long_card(c)
    assert (v["id"], v["title"], v["desc"], v["card"]) == ("MK003", "How We Made It", "How the film was made.", c["id"]) and v["film"].endswith("id=FMK") and v["cover"].endswith("id=CMK")
    assert v["chips"] == [f"Channel: {core.channel_name()}", "Not for kids", "AI: yes", "Public"] and pics == [(PP.thumb_id("MK003"), "A")]      # what its upload by program says too (makingof.send)
    row_ = next(x for x in core.store().rows("Specials") if x["id"] == "MK003"); assert MK.send(row_, NOW + H(13))["did"] == "send"
    p = _snap(NOW + H(14)); assert "video" not in p and p["up"] == {"link": "https://youtu.be/vidMAKING01"} and cards()[0]["status"] != "OPEN"


def test_waiting_shorts_are_given_hours_apart_from_each_other_and_from_a_waiting_long_film(setting):
    setting("PAUSED", "FALSE"); _plant_long("SC20261221100000", "Long", NOW + H(3)); ts = []
    for i in (1, 2):
        r = {"ts": core.iso(NOW), "id": f"SH2026122110000{i}", "kind": "short", "title": f"S{i}", "slate": "story:x", "status": SH.HAND_WAITS, "made": core.iso(NOW), "file": "drive:F", "yt_id": ""}
        core.store().append("Specials", [r]); at = PP.give_hour(r, NOW); assert at and PP.give_hour(r, NOW + H(1)) == at      # written down once
        ts.append(core.parse_iso(at))
    assert abs(ts[1] - ts[0]) >= H(core.S("PUBLIC_GAP_H", float)) and all(abs(t - NOW - H(3)) >= H(core.S("LONG_SHORT_GAP_H", float)) for t in ts)
    assert PP.give_hour(dict(r, kind="setfilm", id="SC9"), NOW) == ""


def test_found_on_the_channel_says_it_is_up_for_a_day_and_the_next_takes_its_place(road, waiting, channel):
    fid = waiting(); _plant_long("SC20261221999999", "Next One", NOW + H(200))
    post(channel, "HANDpub0001"); CF.by_hand_tick(NOW + H(4))
    p = _snap(NOW + H(5))
    assert p["up"] == {"link": "https://youtu.be/HANDpub0001"} and p["video"]["title"] == "Next One" and row(fid)["status"] == "POSTED"
    assert "up" not in _snap(NOW + H(29))


def test_a_long_film_left_private_is_not_called_up_until_it_is_open(road, waiting, channel):
    fid = waiting(); post(channel, "HANDprv0001", privacy="private"); CF.by_hand_tick(NOW + H(4)); assert row(fid)["yt_id"] == "HANDprv0001" and "up" not in (_snap(NOW + H(5)) or {})


def test_the_cover_of_a_short_is_offered_only_where_shorts_get_one(setting, monkeypatch):
    sid = _plant_short(setting, monkeypatch); core.store().update("Specials", "id", sid, {"cover": "drive:CSH"})
    for on in ("FALSE", "TRUE"):
        setting("SHORT_THUMB_ON", on); r = next(r for r in core.store().rows("Specials") if r["id"] == sid)
        assert ("cover" in _snap()["video"]) == ("Cover, where YouTube offers one: " in SH.hand_text(r, NOW)) == (on == "TRUE")


def test_a_short_found_on_the_channel_is_up_even_after_he_tapped_i_put_it_up(setting, monkeypatch, channel):
    sid = _plant_short(setting, monkeypatch); c = cards()[0]
    NT.answer(c["id"], "OK", "dash")
    assert _snap()["video"]["said"] is True
    title = SH._hand_title(next(r for r in core.store().rows("Specials") if r["id"] == sid))
    channel.post("SHORTpub001", title=title, sec=40.0)
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: {v: {"status": {"privacyStatus": "public"}, "snippet": {"publishedAt": core.iso(NOW + H(1))}} for v in ids})
    assert SH.posted_by_hand(NOW + H(2)) == 1
    p = _snap(NOW + H(3))
    assert p["up"] == {"link": "https://youtu.be/SHORTpub001"} and "video" not in p


def test_a_film_posted_under_another_of_its_titles_is_still_found(road, waiting, channel):
    fid = waiting(); PP.keep(fid, titles=["The Other Title"])
    post(channel, "HANDalt0001", title="The Other Title", name="IMG_0001.MOV", sec=channel.film_s); CF.by_hand_tick(NOW + H(4))
    assert row(fid)["yt_id"] == "HANDalt0001"


def test_how_long_his_part_lasts_is_handbacks_own_count_in_each_step(setting):
    """Ruling 5: EARNED speaks in step 1 and in step 2, each kind in its own; FALSE and an unknown word say nothing."""
    _earned(setting)
    for i in range(3): _short(i, T0 + H(i))
    _short(8, T0 + H(8), sources=False); _short(9, T0 + H(9), program=True); _long(1, T0); _long(2, T0 + H(1), covered=2); _long(3, T0 + H(2), by="program")
    assert HB.left() == {"hand": {"shorts": [3, 10], "films": [1, 4]}}
    for w in ("FALSE", "perhaps", ""): setting("PROGRAM_UPLOADS_ON", w); assert HB.left() == {}, w
    setting("PROGRAM_UPLOADS_ON", "TRUE"); assert HB.left() == {"hand": {"shorts": [3, 10], "films": [1, 4]}}
    setting("POST_BY_HAND_ON", "FALSE"); setting("LONG_BY_HAND", ""); assert HB.left() == {}      # TRUE and nobody asked: the program does it already
    _earned(setting); setting("POST_BY_HAND_STATE", json.dumps({"mode": "draft", "base": 300, "draft_ok": 1}))
    assert HB.left() == {"hand": {"films": [1, 4]}, "draft": {"shorts": [1, 3]}}
    setting("POST_BY_HAND_STATE", json.dumps({"mode": "program"})); setting("LONG_BY_HAND_STATE", json.dumps({"mode": "draft"})); assert HB.left() == {"draft": {"films": [0, 3]}}
    setting("LONG_BY_HAND_STATE", json.dumps({"mode": "hand", "next": "2099-01-01T00:00:00Z"})); assert HB.left() == {}      # after a fall its days are waited for: no promise


def test_a_full_count_that_still_waits_for_views_promises_nothing(setting):
    _earned(setting)
    for i in range(10): _short(i, T0 + H(i), days=(1, 1, 1))
    assert HB.left() == {"hand": {"films": [0, 4]}}


# ------------------------------------------------------------------ the message
def test_the_message_is_title_hour_one_link_and_the_way_without_the_page(road, channel, waiting, setting):
    setting("DASH_PAGE_URL", PAGE_URL); fid = waiting(); c, = cards(); r = row(fid); at = CF._tried(fid)["at"]
    assert len(c["text"]) <= 1500 and PAGE_URL not in c["text"] and not re.search(r"^\d\. ", c["text"], re.M) and NT.long_card(c)
    full = PP.full(c); above, below = full.split(f"\n{PP.SEP}\n")
    assert TITLE in above.split("\n") and f"{NT.his_time(at)} (India time)" in above and f"Everything is ready here: {PAGE_URL}" in above.split("\n")
    lines = below.split("\n")
    desc = PP.kept(fid)["desc"]
    assert lines[1] == f"https://drive.google.com/file/d/{r['file'][6:]}/view" and lines[2] == TITLE and "\n".join(lines[3:3 + len(desc.split(chr(10)))]) == desc
    assert f"Channel: {core.channel_name()}, Not for kids, AI: no, Schedule {core.parse_iso(at).astimezone(NT.IST):%H:%M}" in lines
    mail, = channel.mails
    assert mail[1].count(PAGE_URL) == 1 and "Everything is ready here" in mail[1] and "<hr>" in mail[1] and f"<br>{TITLE}<br>" in mail[1] and desc.split("\n")[0] in mail[1]
    phone = NT.phone(c)
    assert PAGE_URL in phone and TITLE in phone.split("\n") and len(phone) <= 1024


def test_with_no_page_address_the_message_says_where_and_has_no_broken_link(road, channel, waiting):
    waiting(); c, = cards(); full = PP.full(c)
    assert "Everything is ready on your dashboard, under Post this." in full and "Everything is ready here" not in full


def test_a_shorts_message_has_the_same_form(setting, monkeypatch):
    sid = _plant_short(setting, monkeypatch); c, = cards(); full = PP.full(c); lines = full.split("\n")
    assert lines[0] == "A Short is ready to put on YouTube." and PP.SEP in lines and NT.long_card(c)
    assert f"https://drive.google.com/file/d/F{sid}/view" in lines
    assert f"Channel: {core.channel_name()}, Not for kids, AI: no, Song if you like: {SH._hand_mood({'id': sid})}, very low, {PP.schedule(PP.kept(sid)['at'], NOW)}, Pin the first comment" in lines and "Never leave it Private." in lines
    at = PP.kept(sid)["at"]; assert core.parse_iso(at) > NOW and f"Goes public {NT.his_time(at)} (India time)" in lines and _snap()["video"]["at"] == at      # its hour: one for the card and the page
    assert lines[lines.index("First comment, then pin it:") + 1] == SH._hand_comment(next(r for r in core.store().rows("Specials") if r["id"] == sid))


def test_one_reminder_a_day_for_all_waiting_videos_together(road, waiting, channel, setting, monkeypatch):
    setting("PROGRAM_UPLOADS_ON", "FALSE"); waiting(); _plant_short(setting, monkeypatch); n = len(channel.mails)
    for h in range(25, 25 + 20):
        SH.hand_cards(NOW + H(h)); CF.by_hand_tick(NOW + H(h))
    assert len(channel.mails) == n + 1
    assert "1 more waits after it." in channel.mails[-1][1]


def test_each_needs_row_is_one_sentence_one_large_button_and_what_happens(setting, tmp_path):
    setting("TWO_SCREENS_ON", "TRUE")
    s = DS.build_snapshot()
    s["needs"] = [{"id": "a", "kind": "special_ready", "title": "A Short is ready", "tap": "x", "means": "Approve: it goes out. Remake: it is made once more.", "cost": "nothing", "leave": "it goes out at noon", "rank": 2, "due": "", "created": "", "verbs": {"Approve": "ACT|a|0", "Remake": "ACT|a|1"}, "links": [], "text": ""},
                  {"id": "b", "kind": "recharge", "title": "A balance needs you", "tap": "recharge it on its own page", "cost": "what you add", "leave": "new videos wait", "rank": 3, "due": "", "created": "", "verbs": {}, "links": ["https://fal.ai/dashboard/billing"], "text": ""}]
    home = _render(json.loads(json.dumps(s)), tmp_path, "needs")["home"]
    a = home.split('id="case-a"')[1].split("</article>")[0]; b = home.split('id="case-b"')[1].split("</article>")[0]
    assert "Approve: it goes out; Remake: it is made once more." in a and "If you do nothing:" in a and "it goes out at noon" in a and "Your tap:" not in a and "It costs:" not in a
    assert "Recharge it on its own page." in b and "It costs:" in b and "what you add" in b and 'href="https://fal.ai/dashboard/billing"' in b and "btn primary" in b


# ------------------------------------------------------------------ the page, in a real browser
DRIVE_JS = r"""
import { readFileSync } from "node:fs";
const [port, url, width, stepsFile] = process.argv.slice(2);
const steps = JSON.parse(readFileSync(stepsFile, "utf8"));
const pg = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(t => t.type === "page");
const ws = new WebSocket(pg.webSocketDebuggerUrl);
await new Promise((ok, no) => { ws.addEventListener("open", ok, { once: true }); ws.addEventListener("error", no, { once: true }); });
let id = 0; const waits = {};
ws.addEventListener("message", ev => { const m = JSON.parse(ev.data); if (m.id && waits[m.id]) { waits[m.id](m); delete waits[m.id]; } });
const call = (method, params = {}) => new Promise(r => { const i = ++id; waits[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
const sleep = ms => new Promise(r => setTimeout(r, ms));
await call("Page.enable");
await call("Emulation.setDeviceMetricsOverride", { width: Number(width), height: 844, deviceScaleFactor: 1, mobile: true });
await call("Page.addScriptToEvaluateOnNewDocument", { source: `window.__copied = []; Object.defineProperty(navigator, "clipboard", { configurable: true, value: { writeText: async t => { if (window.__noclip) throw new Error("no clipboard"); window.__copied.push(t); } } });
  window.open = () => null; document.addEventListener("click", e => { const a = e.target.closest && e.target.closest("a[href^='https://']"); if (a) e.preventDefault(); });` });
const load = async () => {      // the old document is marked: on a busy machine it still answers after the new address was asked for, and its page is no proof of the new one
  await call("Runtime.evaluate", { expression: "window.__old = 1" });
  await call("Page.navigate", { url: "about:blank" }); await sleep(100);
  await call("Page.navigate", { url });
  for (let i = 0; i < 100; i++) { await sleep(100); const r = await call("Runtime.evaluate", { returnByValue: true, expression: `!window.__old && location.protocol === "file:" && document.readyState === "complete" && !!document.querySelector("#home .hx, #home .blk")` }); if (r.result?.result?.value) return; }
  throw new Error("the page did not draw");
};
const out = [];
await load();
for (const s of steps) {
  if (s === "reload") { await load(); continue; }
  const r = await call("Runtime.evaluate", { returnByValue: true, awaitPromise: true, expression: `(async () => { const out = await (async () => { ${s} })(); await new Promise(r => setTimeout(r, 60)); return JSON.stringify(out === undefined ? null : out); })()` });
  if (r.result?.exceptionDetails) { out.push({ error: r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text }); continue; }
  out.push(JSON.parse(r.result.result.value));
}
console.log(JSON.stringify(out));
const bw = new WebSocket((await (await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl);
await new Promise(r => bw.addEventListener("open", r, { once: true })); bw.send(JSON.stringify({ id: 1, method: "Browser.close" }));
setTimeout(() => process.exit(0), 300);
"""


def _browse(tmp_path, snap, steps, width=390):
    from tests.test_dash_panel import _browser
    exe = _browser()
    if not exe or not shutil.which("node"): pytest.skip("no headless Chrome or Edge, or no node")
    d = tempfile.mkdtemp(dir=tmp_path)
    shutil.copy(PAGE, os.path.join(d, "page.html"))
    open(os.path.join(d, "sample.js"), "w", encoding="utf-8").write("const DEMO = " + json.dumps(snap) + ";")
    open(os.path.join(d, "drive.mjs"), "w", encoding="utf-8").write(DRIVE_JS)
    open(os.path.join(d, "steps.json"), "w", encoding="utf-8").write(json.dumps(steps))
    prof = os.path.join(d, "prof")
    proc = subprocess.Popen([exe, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
                             f"--user-data-dir={prof}", "--remote-debugging-port=0", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        pf = os.path.join(prof, "DevToolsActivePort")
        for _ in range(150):
            if os.path.exists(pf) and open(pf).read().strip(): break
            time.sleep(0.2)
        port = open(pf).read().split()[0]
        from pathlib import Path
        run = subprocess.run(["node", os.path.join(d, "drive.mjs"), port, Path(d, "page.html").as_uri(), str(width), os.path.join(d, "steps.json")], capture_output=True, text=True, timeout=120)
        assert run.stdout.strip(), run.stderr[-800:]
        got = json.loads(run.stdout.strip().splitlines()[-1])
        assert not [x for x in got if isinstance(x, dict) and "error" in x], got
        return got
    finally:
        try: proc.wait(timeout=15)
        except subprocess.TimeoutExpired: proc.kill(); proc.wait(timeout=15)


def _iso(t): return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _page_snap(**video):
    """A snapshot as the pipeline writes it, with one waiting long film, its hour tomorrow."""
    now = dt.datetime.now(dt.timezone.utc)
    drive = lambda x: f"https://drive.google.com/uc?export=download&id={x}"
    v = {"id": "SC20261221100000", "short": False, "title": NASTY, "at": _iso(now + H(24)), "pic": "api/thumb/DRAFT90000000000001/A", "card": "A1", "said": False,
         "film": drive("FILM"), "cover": drive("COVERA"), "desc": NASTY_DESC, "titles": ["Second 'title'", "Third \"title\""],
         "covers": [{"key": "B", "pic": "api/thumb/DRAFT90000000000001/B", "cover": drive("COVERB")}, {"key": "C", "pic": "api/thumb/DRAFT90000000000001/C", "cover": drive("COVERC")}],
         "chips": ["Channel: The Kettle Hour", "Not for kids", "AI: no", "Schedule 21:45"]}
    v.update(video)
    return {"generated_at": _iso(now), "engine": {"status": "running"}, "needs": [{"id": "A1", "kind": "post_film", "title": "A video to put on YouTube", "tap": "everything is ready under Post this", "cost": "nothing", "leave": "it waits", "rank": 5, "due": "", "created": "", "verbs": {"Done": "ACT|A1|0"}, "links": [], "text": ""}],
            "post": {"video": v, "next": [{"what": "a Short from this film", "at": _iso(now + H(24))}], "left": {"hand": {"shorts": [3, 10], "films": [1, 4]}}, "cards": ["A1"]}}


def test_the_page_shows_the_video_from_cover_to_the_line_of_his_part(tmp_path):
    got = _browse(tmp_path, _page_snap(), [
        "const p = document.querySelector('#post'); return { first: document.querySelector('#home').firstElementChild.firstElementChild.id || document.querySelector('#home').firstElementChild.id, text: p.innerText, chips: [...p.querySelectorAll('.chip')].map(c => c.textContent), big: [...p.querySelectorAll('.post-btns .btn')].filter(b => !b.closest('details')).map(b => b.textContent.trim()), title: p.querySelector('.post-title').textContent, size: parseFloat(getComputedStyle(p.querySelector('.post-title')).fontSize), img: (p.querySelector('img.post-cover') || {}).getAttribute?.('src') || null }",
        "return { row: document.querySelector('#case-A1').innerText }"])
    a = got[0]
    assert a["first"] == "post" and a["title"] == NASTY and "Tomorrow at " in a["text"] and a["size"] >= 24      # the title in large letters
    assert a["big"] == ["Save the film", "Save the cover", "Copy the title", "Copy the description", "Open YouTube"]
    assert a["chips"] == ["Channel: The Kettle Hour", "Not for kids", "AI: no", "Schedule 21:45"]
    assert "Next: a Short from this film, tomorrow " in a["text"] and "3 of 10 Shorts, 1 of 4 films. After that the program brings private drafts and you only press Publish." in a["text"]
    assert "Go to it" in got[1]["row"]
    s = _page_snap(); s["post"]["left"] = {"draft": {"shorts": [1, 3]}}
    t, = _browse(tmp_path, s, ["return document.querySelector('#post').innerText"]); assert "1 of 3 Short drafts. After that the program posts by itself." in t and "private drafts" not in t


def test_copy_buttons_carry_the_exact_words_and_the_ticks_survive_a_reload(tmp_path):
    click = "document.querySelector('#post [data-copy=\"%s\"]').click(); await new Promise(r => setTimeout(r, 100));"
    state = "return { copied: window.__copied.slice(), labels: [...document.querySelectorAll('#post .post-btns .btn')].map(b => b.textContent.trim()), ticked: [...document.querySelectorAll('#post .btn.ticked')].map(b => b.textContent.trim()) }"
    got = _browse(tmp_path, _page_snap(), [click % "title" + click % "desc" + "document.querySelector('#post [data-post=\"film\"]').click(); await new Promise(r => setTimeout(r, 100));" + state, "reload", state])
    assert got[0]["copied"] == [NASTY, NASTY_DESC]
    assert "Copied" in got[0]["labels"] and got[0]["ticked"] == ["Save the film", "Copied", "Copied"]
    assert got[1]["ticked"] == ["Save the film", "Copied", "Copied"] and got[1]["copied"] == []


def test_without_a_clipboard_the_text_is_selected(tmp_path):
    got = _browse(tmp_path, _page_snap(), ["window.__noclip = true; document.execCommand = () => false; document.querySelector('#post [data-copy=\"desc\"]').click(); await new Promise(r => setTimeout(r, 150)); const t = document.querySelector('#post textarea'); return { sel: t.value.slice(t.selectionStart, t.selectionEnd), ticked: document.querySelectorAll('#post [data-copy].ticked').length }"])
    assert got[0] == {"sel": NASTY_DESC, "ticked": 0}


def test_choosing_cover_b_and_another_title_changes_picture_save_and_copy(tmp_path):
    look = "return { img: document.querySelector('#post img.post-cover')?.getAttribute('src'), save: document.querySelector('#post [data-post=\"cover\"]').getAttribute('href'), title: document.querySelector('#post .post-title').textContent, copied: window.__copied.slice(), ticked: document.querySelectorAll('#post [data-copy=\"title\"].ticked').length }"
    wait = "await new Promise(r => setTimeout(r, 100));"
    steps = [f"document.querySelector('#post [data-copy=\"title\"]').click(); {wait} document.querySelector('#post [data-cover=\"B\"]').click(); {wait} document.querySelector('#post [data-title=\"1\"]').click(); {wait}" + look,
             f"document.querySelector('#post [data-copy=\"title\"]').click(); {wait}" + look, "reload", look]
    got = _browse(tmp_path, _page_snap(), steps)
    # the pictures are not served from a file: the <img> is removed on error, so read what the page asks for
    assert got[0]["save"].endswith("COVERB") and got[0]["title"] == "Second 'title'" and got[0]["ticked"] == 0      # the old copy is no longer what he has
    assert got[1]["copied"][-1] == "Second 'title'" and got[1]["ticked"] == 1
    assert got[2]["save"].endswith("COVERB") and got[2]["title"] == "Second 'title'"
    page = open(PAGE, encoding="utf-8").read(); assert "c.pic" in page and "post-cover" in page


def test_the_draft_has_one_button(tmp_path):
    v = _page_snap(draft="https://studio.youtube.com/video/vidDRAFT001/edit", chips=["Schedule 21:45"])
    for k in ("film", "cover", "desc", "titles", "covers"): v["post"]["video"].pop(k)
    got = _browse(tmp_path, v, ["const p = document.querySelector('#post'); return { btns: [...p.querySelectorAll('button, a.btn')].map(b => b.textContent.trim()), href: p.querySelector('a.btn').getAttribute('href'), chips: p.querySelectorAll('.chip').length, title: p.querySelector('.post-title').textContent }"])
    assert got[0] == {"btns": ["Open it in YouTube"], "href": "https://studio.youtube.com/video/vidDRAFT001/edit", "chips": 1, "title": NASTY}


def test_i_put_it_up_not_seen_yet_and_it_is_up(tmp_path):
    s = _page_snap(at=_iso(dt.datetime.now(dt.timezone.utc) - H(3)))
    got = _browse(tmp_path, s, ["const t = document.querySelector('#post').innerText; document.querySelector('#post [data-put]').click(); await new Promise(r => setTimeout(r, 900)); return { t, after: document.querySelector('#post').innerText }"])
    assert "Not seen on the channel yet" in got[0]["t"] and "I put it up" in got[0]["t"] and "Looking for it on the channel" in got[0]["after"]
    up = _page_snap(); up["post"] = {"up": {"link": "https://youtu.be/vidUP000001"}}
    got = _browse(tmp_path, up, ["const p = document.querySelector('#post'); return { text: p.innerText, href: p.querySelector('a').getAttribute('href'), btns: p.querySelectorAll('button').length }"])
    assert "It is up. Nothing more to do." in got[0]["text"] and got[0]["href"] == "https://youtu.be/vidUP000001" and got[0]["btns"] == 0


@pytest.mark.parametrize("width", [360, 390])
def test_no_sideways_scrolling_both_themes_and_every_button_48_px(tmp_path, width):
    look = """document.querySelectorAll('details').forEach(d => d.open = true); await new Promise(r => setTimeout(r, 100));
      const low = [...document.querySelectorAll('button, a.btn, summary, select')].map(b => [b, b.getBoundingClientRect()]).filter(([b, r]) => r.width && r.height && r.height < 47.5).map(([b, r]) => Math.round(r.height) + ' ' + b.textContent.trim().slice(0, 30));
      const small = [...document.querySelectorAll('#post *')].filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && e.getBoundingClientRect().width && parseFloat(getComputedStyle(e).fontSize) < 13).map(e => e.textContent.trim().slice(0, 30));
      return { low, small, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, bg: getComputedStyle(document.body).backgroundColor };"""
    long = _page_snap(title="Antidisestablishmentarianism" * 4, chips=["Channel: " + "W" * 60, "Not for kids", "AI: no", "Schedule 21:45"])
    got = _browse(tmp_path, long, ["document.documentElement.setAttribute('data-theme', 'dark');" + look, "document.documentElement.setAttribute('data-theme', 'light');" + look], width=width)
    assert got[0]["bg"] != got[1]["bg"]
    for g in got: assert g["low"] == [] and g["small"] == [] and g["sw"] <= g["cw"], (width, g)


def test_ready_answers_are_shown_to_copy_at_most_three_and_only_of_videos_that_are_up(tmp_path):
    say = lambda k: [{"who": "@a", "said": f"why {k}{i}?", "answer": f"Because {k}{i}."} for i in range(2)]
    PP.keep("SHOLD", up="vOLD", up_at=core.iso(NOW - H(24 * 20)), answers=say("old")); PP.keep("SHWAITS", answers=say("wait")); assert _snap() is None
    PP.keep("SH1", up="vONE", up_at=core.iso(NOW - H(50)), answers=say("one")); PP.keep("SH2", up="vTWO", up_at=core.iso(NOW - H(30)), answers=say("two"))
    got = _snap()["answers"]; assert [a["answer"] for a in got] == ["Because two0.", "Because two1.", "Because one0."] and got[0]["link"].endswith("/vTWO") and got[0]["said"] == "why two0?"
    s = _page_snap(); s["post"]["answers"] = got
    text, n, ok = _browse(tmp_path, s, ["document.querySelector('#post [data-copy=\"answer:1\"]').click(); await new Promise(r => setTimeout(r, 300)); const p = document.querySelector('#post'); return [p.innerText, p.querySelectorAll('.post-answer').length, [...p.querySelectorAll('.post-answer')].map(x => x.innerText.includes('Copied'))]"])[0]
    assert "why two0?" in text and "Because one0." in text and n == 3 and ok == [False, True, False]
    assert _browse(tmp_path, _page_snap(), ["return document.querySelectorAll('#post .post-answer').length"]) == [0]      # none ready = no line
