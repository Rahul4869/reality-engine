"""QUIET1 (2 January 2027): A POSTED VIDEO IS TOUCHED BY NOBODY BUT A PERSON. One question at the lowest door (publish.may_send; cell POSTED_HANDS_OFF_ON): a program writes only to a video it put up itself and that nobody has seen yet,
in every step of PROGRAM_UPLOADS_ON; reading goes on. What a person needs stands on his card. Offline."""
import ast, datetime as dt, json, os, re, sys

import pytest
import requests

from whatifs import core, handback as HB, hours as HR, manage as MG, publicdoor as DOOR, publish as PUB, release as REL, seo as SEO, shorts2 as SH, shown as SHOWN
from whatifs import comicfilm as CF, postpage as PP
from tests.test_comicfilm import NOW, bought_drawings, road      # noqa: F401 - fixtures
from tests.test_longbyhand import before_the_law, channel, waiting, hand, row, cards, post      # noqa: F401 - fixtures
from tests.test_ag8_earned import T0, _earned, _long

H = lambda h: dt.timedelta(hours=h)
SID, SHORT_VID, LONG_VID = "SH202612260001", "HANDshort01", "HANDlong001"
SCRIPT = "You wake up and every clock has stopped. Your kettle hangs in the air and will not fall. Nobody else can move."
# every cell that makes some job write on YouTube, on: the ones that ship TRUE and the ones that ship FALSE
WRITERS = ("SHORT_OWN_COMMENT_ON", "SHORT_ANSWERS_ON", "FIRST_COMMENT_ON", "STORY_NEW_TITLE_ON", "CHANNEL_PAGE_ON", "CHANNEL_WORDS_ON", "NEXT_FILM_ON", "SHORT_WAKE_ON", "PKG_ROTATE_ON", "LOCALIZATIONS_ON",
           "POST_LIST_ON", "HD_GATE_ON", "POST_BY_HAND_ON")


def short_row(): return next(r for r in core.store().rows("Specials") if r["id"] == SID)


def short_waits(tmp_path):
    """A finished story Short that waits for a person: its row, its file and its cover in the Drive."""
    for name in ("s.mp4", "c.jpg"): (tmp_path / name).write_bytes(b"x")      # one byte, as the channel's file of it says
    f, c = (PUB.drive_upload(str(tmp_path / n), f"{SID}_{n}")[0] for n in ("s.mp4", "c.jpg"))
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": SID, "kind": "short", "title": "What If Every Clock Stopped", "status": SH.HAND_WAITS, "yt_id": "", "file": f"drive:{f}", "premise": "What if every clock stopped?",
                                      "script": SCRIPT, "sec": 41.0, "made": core.iso(NOW), "sha": "x", "cover": f"drive:{c}", "slate": "story:clock"}])


@pytest.fixture
def passed(monkeypatch):
    real = DOOR.verdict
    monkeypatch.setattr(DOOR, "verdict", lambda fid, *a: ("pass", "") if fid == SID else real(fid, *a))
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: {v: {"status": {"privacyStatus": g["privacy"]}, "snippet": {"publishedAt": core.iso(NOW + H(1))}} for v in ids if (g := PUB.yt_read(v))})


@pytest.fixture
def clock(monkeypatch):
    """One clock for every module, so that a day of jobs can be walked."""
    at = [NOW]
    for name, m in list(sys.modules.items()):
        if name.startswith("whatifs") and getattr(m, "now_utc", None): monkeypatch.setattr(m, "now_utc", lambda *a: at[0])
    return at


@pytest.fixture
def wire(monkeypatch):
    """Every request that leaves: [(method, url)]. Reads are answered, writes are only counted."""
    sent = []

    class Answer:
        status_code, text, headers = 200, "{}", {}

        def __init__(self, body): self.body = body
        def json(self): return self.body
        def raise_for_status(self): pass

    def call(method):
        def go(url, *a, **k):
            sent.append((method, url))
            return Answer({"items": [{"id": "v", "snippet": {"title": "A film", "description": "words", "tags": [], "categoryId": "24", "publishedAt": core.iso(core.now_utc() - H(wire_age[0]))},
                                      "status": {"privacyStatus": "public"}, "statistics": {"viewCount": "7", "likeCount": "1", "commentCount": "0"}}]})
        return go
    wire_age = [200.0]
    for m in ("get", "post", "put", "delete", "patch"): monkeypatch.setattr(requests, m, call(m.upper()))
    for mod in (PUB, SEO):
        if hasattr(mod, "requests"): monkeypatch.setattr(mod.requests, "get", requests.get)
    monkeypatch.setattr(PUB, "gheaders", lambda: {})
    return sent, wire_age


def writes(sent): return [(m, u) for m, u in sent if m != "GET" and "youtube" in u]


def door_counter(monkeypatch):
    asked, let = [], []
    real = PUB.may_send

    def count(*a, **k):
        ok = real(*a, **k); asked.append(a)
        if ok: let.append(a)
        return ok
    monkeypatch.setattr(PUB, "may_send", count)
    return asked, let


def every_writer(tmp_path):
    p = tmp_path / "t.jpg"; p.write_bytes(b"x")
    srt = tmp_path / "w.srt"; srt.write_text("1\n00:00:00,000 --> 00:00:01,000\nhello\n")
    return [lambda v: PUB.yt_set_title(v, "Another title"), lambda v: PUB.yt_set_description(v, "Other words."), lambda v: PUB.yt_thumbnail(v, str(p)), lambda v: PUB.yt_finish(v, {"description": "d", "tags": ["t"]}),
            lambda v: PUB.yt_add_hashtags(v, ["#clock"]), lambda v: HR.apply(v, {"es": {"title": "t", "description": "d"}}), lambda v: PUB.yt_captions(v, str(srt)), lambda v: PUB.yt_playlist(v, "Our list"),
            lambda v: PUB.yt_comment(v, "Hello?"), lambda v: PUB.yt_reply(v, "Hello."), lambda v: PUB.yt_set_privacy(v, "private"), lambda v: PUB.yt_schedule(v, core.iso(core.now_utc() + H(30))),
            lambda v: PUB.yt_set_label(v, True), lambda v: PUB.yt_set_paid(v, False)]


@pytest.fixture(autouse=True)
def as_it_ships(setting): setting("POSTED_HANDS_OFF_ON", "TRUE")


STEPS = ("hand", "draft", "program")
SENT = {"snippet": {"title": "Its title", "description": "", "tags": [], "categoryId": "22"}, "status": {"privacyStatus": "public"}}
def put(vid, privacy, **k): PUB._fake_put("youtube", vid, sent=dict(SENT, status={"privacyStatus": privacy}), at=core.iso(core.now_utc()), **k)
def all_steps(setting, mode): _earned(setting); [setting(k, json.dumps({"mode": mode, "base": 300, "program_from": core.iso(T0), "trials": []})) for k in ("POST_BY_HAND_STATE", "LONG_BY_HAND_STATE")]


def test_it_ships_on(): assert core.DEFAULTS["POSTED_HANDS_OFF_ON"][0] == "TRUE"


# ------------------------------------------------------------------ the one question
@pytest.mark.parametrize("mode", STEPS)
def test_in_every_step_a_public_video_gets_nothing_and_our_own_private_one_is_finished(setting, tmp_path, mode):
    all_steps(setting, mode); assert HB.step("short") == STEPS.index(mode) + 1
    put("vPUBLIC", "public"); was = PUB._fake_get("youtube", "vPUBLIC")
    for write in every_writer(tmp_path): assert write("vPUBLIC") in (False, None, "person")
    assert PUB._fake_get("youtube", "vPUBLIC") == was
    put("vOURS", "private"); title, words, cover, finish, tags = every_writer(tmp_path)[:5]
    assert title("vOURS") is True and words("vOURS") and PUB.may_send("vOURS") and PUB.may_send("vOURS", "its opening", visibility=True)
    assert PUB.yt_set_privacy("vOURS", "public") is not False and PUB._fake_get("youtube", "vOURS") and title("vOURS") is False      # it opened itself: from here on nobody but a person


def test_once_seen_public_by_our_ledger_it_stays_closed_though_it_is_private_again(setting):
    put("vSEEN", "private"); core.store().append(PUB.LEDGER, [{"ts": core.iso(), "yt_id": "vSEEN", "kind": "short", "public_at": core.iso(NOW)}]); assert not PUB.may_send("vSEEN")


def test_a_video_youtube_does_not_show_or_cannot_be_asked_about_gets_nothing(monkeypatch):
    monkeypatch.setattr(PUB, "yt_read", lambda v: {}); assert not PUB.may_send("vGONE")
    monkeypatch.setattr(PUB, "yt_read", lambda v: 1 / 0); assert not PUB.may_send("vGONE")


@pytest.mark.parametrize("shown", [True, False])
def test_a_pause_takes_the_date_off_a_film_youtube_shows_and_writes_a_letter_about_one_it_does_not(shown):
    at = core.iso(core.now_utc() + H(20)); core.store().append("Episodes", [{"episode_id": "EPHELD", "slot_et": at, "status": "SCHEDULED", "yt_id": "vDATED", "title": "A dated film", "updated": core.iso()}])
    if shown: PUB._fake_put("youtube", "vDATED", sent={"snippet": {"title": "A dated film"}, "status": {"privacyStatus": "private", "publishAt": at}})
    was = PUB._fake_get("youtube", "vDATED"); MG.hold_scheduled(); MG.hold_scheduled(); e = next(r for r in core.store().rows("Episodes") if r["episode_id"] == "EPHELD"); told = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "uploads_private|pause|EPHELD"]
    if shown: assert e["status"] == "HELD" and not PUB.yt_read("vDATED").get("publish_at") and not told
    else: assert e["status"] == "SCHEDULED" and PUB._fake_get("youtube", "vDATED") == was and len(told) == 1 and "could NOT take its date off" in told[0]["text"] and "vDATED" in told[0]["text"]      # nothing was sent; one letter with what to tap


def test_an_hour_that_has_passed_counts_as_posted(monkeypatch):
    for h, free in ((-1, False), (5, True)):
        monkeypatch.setattr(PUB, "yt_read", lambda v: {"privacy": "private", "publish_at": core.iso(core.now_utc() + H(h))}); assert PUB.may_send("vHOUR") is free


def test_a_draft_of_step_two_gets_its_words_but_only_the_owner_opens_it(setting):
    _earned(setting); setting("LONG_BY_HAND_STATE", json.dumps({"mode": "draft", "base": 100, "film": "LF7", "trials": ["LF7"]})); _long(7, T0, by="program")
    vid = next(r["yt_id"] for r in core.store().rows("Specials") if r["id"] == "LF7"); put(vid, "private"); core.store().update("Specials", "id", "LF7", {"status": "PRIVATE (draft waiting for you to publish)"})
    assert HB.drafted("LF7", "long") and PUB.may_send(vid, "its cover") and not PUB.may_send(vid, "its opening", visibility=True) and PUB.yt_set_privacy(vid, "public") is False


def test_what_a_person_put_up_gets_nothing_even_while_it_is_private(setting, monkeypatch):
    put("vHIS", "private"); monkeypatch.setattr(DOOR, "film_of", lambda v: ("SH1", "short")); monkeypatch.setattr(DOOR, "hand_in", lambda f: "vHIS"); assert not PUB.may_send("vHIS")


def test_the_channels_own_page_is_written_only_while_the_program_uploads_both_kinds(setting):
    for mode in STEPS: all_steps(setting, mode); assert PUB.may_send("", "the channel page") is (mode == "program")
    setting("LONG_BY_HAND_STATE", json.dumps({"mode": "hand"})); assert not PUB.may_send("")


def test_the_cell_off_is_as_before(setting, tmp_path):
    setting("POSTED_HANDS_OFF_ON", "FALSE"); put("vOLD", "public"); assert every_writer(tmp_path)[0]("vOLD") is True and PUB.may_send("")


# ------------------------------------------------------------------ a whole day
@pytest.mark.parametrize("cell", ["EARNED", "FALSE"])
def test_a_whole_day_of_the_program_sends_no_writing_request(road, channel, waiting, passed, clock, wire, setting, monkeypatch, tmp_path, cell):
    setting("PROGRAM_UPLOADS_ON", cell)
    for c in WRITERS: setting(c, "TRUE")
    fid = waiting(); short_waits(tmp_path); SH.hand_cards(NOW)
    post(channel, LONG_VID, at=NOW + H(1))
    channel.post(SHORT_VID, title=SH._hand_title(short_row()), at=NOW + H(1), sec=41.0, name=SH.file_name(SH._hand_title(short_row())))
    before = {v: PUB._fake_get("youtube", v) for v in (LONG_VID, SHORT_VID)}
    asked, let = door_counter(monkeypatch)
    for h in range(2, 27):
        clock[0] = NOW + H(h); MG.tick()
    MG.learn()
    assert (row(fid)["status"], row(fid)["yt_id"]) == ("POSTED", LONG_VID) and (short_row()["status"], short_row()["yt_id"]) == ("POSTED", SHORT_VID)      # both were found: a reading goes through
    assert let == [] and writes(wire[0]) == [] and road.up == []
    assert {v: PUB._fake_get("youtube", v) for v in (LONG_VID, SHORT_VID)} == before      # what the person posted is byte for byte what he posted


@pytest.mark.parametrize("mode", STEPS)
def test_at_youtube_itself_nothing_is_put_and_a_reading_goes_through(wire, setting, monkeypatch, tmp_path, mode):
    sent, _age = wire; all_steps(setting, mode); monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(SEO, "FAKE", False)
    for write in every_writer(tmp_path): assert write("vidPOSTED01") in (False, None, "person")      # each writer's own word for "not done"
    assert writes(sent) == [] and PUB.yt_stats(["vidPOSTED01"]) and PUB.yt_read("vidPOSTED01")["title"] == "A film" and {m for m, _u in sent} == {"GET"}
    monkeypatch.setattr(requests, "get", lambda *a, **k: 1 / 0); assert PUB.yt_set_title("v10h", "Another") is False and writes(sent) == []      # unread = unsure = nothing


# ------------------------------------------------------------------ all a person needs is on the card
def _sent_cards(monkeypatch):
    from whatifs import notify as NT
    seen = []; real = NT.send
    def send(kind, text, *a, **k):
        if kind == "post_film": seen.append(text)
        return real(kind, text, *a, **k)
    monkeypatch.setattr(NT, "send", send); return seen


def test_the_card_of_a_short_has_its_title_words_and_cover(passed, setting, monkeypatch, tmp_path):
    setting("PROGRAM_UPLOADS_ON", "FALSE"); setting("SHORT_THUMB_ON", "TRUE"); setting("QUIET_HOURS_IST", "00:00-00:00")
    short_waits(tmp_path); seen = _sent_cards(monkeypatch); assert SH.hand_cards(NOW) == 1
    card, = seen; r = short_row(); say = REL.want_youtube(REL.texts(r))[0]["snippet"]["description"].strip()
    assert SH._hand_title(r) in card and say and say in PP.full(cards()[0]) and r["cover"].removeprefix("drive:") in card and "Never leave it Private" in card and "opens it" not in card and "then writes" not in card


def test_the_whole_description_of_a_long_film_is_kept_before_its_card_goes_out(road, channel, waiting, setting, monkeypatch):
    setting("PROGRAM_UPLOADS_ON", "FALSE"); seen = _sent_cards(monkeypatch); fid = waiting(); card, = seen; k = PP.kept(fid); c, = cards()
    assert k["desc"] and k["desc"] in PP.full(c) and len(card) <= 1500 and "Never leave it Private" in card and "opens it" not in card
    n = k["tries"]; CF.by_hand_tick(NOW + H(1)); assert PP.kept(fid)["tries"] == n      # made once


def test_a_description_that_could_not_be_made_is_asked_for_again_and_holds_no_card(road, channel, waiting, setting, monkeypatch):
    real = CF.upload_words; monkeypatch.setattr(CF, "upload_words", lambda *a: 1 / 0); fid = waiting(); assert cards() and not PP.kept(fid).get("desc")
    monkeypatch.setattr(CF, "upload_words", real); CF.by_hand_tick(NOW + H(1)); c, = cards(); assert PP.kept(fid)["desc"] in PP.full(c)


# ------------------------------------------------------------------ what a person put up as private, and the late upload
def test_a_private_short_is_never_opened_by_the_program_and_he_is_told_once(passed, channel, setting, tmp_path):
    setting("PROGRAM_UPLOADS_ON", "TRUE"); setting("POST_BY_HAND_ON", "TRUE")
    short_waits(tmp_path); SH.hand_cards(NOW); title = SH._hand_title(short_row())
    channel.post(SHORT_VID, title=title, privacy="private", at=NOW + H(1), sec=41.0, name=SH.file_name(title)); was = PUB._fake_get("youtube", SHORT_VID)
    for h in (2, 30, 100): SH.posted_by_hand(NOW + H(h))
    told = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"film_changed|{SID}|private"]
    assert short_row()["status"] == SH.HAND_WAITS and PUB._fake_get("youtube", SHORT_VID) == was and channel.writes == [] and len(told) == 1 and SHORT_VID in told[0]["text"]


def test_a_persons_file_found_right_before_or_after_our_upload_is_his(monkeypatch):
    monkeypatch.setattr(SH, "_look", lambda r, now, own="": ("vHIS", ""))
    with pytest.raises(RuntimeError): SH.hand_late({"id": SID}, NOW)      # YouTube does not say how it stands
    put("vHIS", "private")
    with pytest.raises(PUB.ByHand): SH.hand_late({"id": SID}, NOW)
    with pytest.raises(PUB.ByHand): SH.one_of_two({"id": SID}, "vOURS", NOW)
    put("vHIS", "public"); assert SH.hand_late({"id": SID}, NOW) == "vHIS" == SH.one_of_two({"id": SID}, "vOURS", NOW) == DOOR.hand_in(SID)
    monkeypatch.setattr(SH, "_look", lambda r, now, own="": ("", None))
    with pytest.raises(RuntimeError): SH.hand_late({"id": SID}, NOW)
    monkeypatch.setattr(SH, "_look", lambda r, now, own="": ("", "")); assert SH.hand_late({"id": SID}, NOW) == "" and SH.one_of_two({"id": SID}, "vOURS", NOW) == "vOURS"


@pytest.mark.parametrize("mode", STEPS[:2])
def test_in_steps_one_and_two_nothing_waits_for_a_late_upload(road, channel, waiting, passed, setting, tmp_path, mode):
    all_steps(setting, "hand"); fid = waiting(); short_waits(tmp_path); SH.hand_cards(NOW); assert len(cards()) == 2; all_steps(setting, mode)      # both cards ask him before the step is earned: a film finished in step 2 is its draft
    for h in (25, 97, 200): SH.posted_by_hand(NOW + H(h)); SH.hand_cards(NOW + H(h)); CF.by_hand_tick(NOW + H(h)); assert (CF.unsent(NOW + H(h)) or {}).get("id") != fid
    assert short_row()["status"] == row(fid)["status"] == SH.HAND_WAITS and road.up == []
    assert not [r for r in core.store().rows("Owner_Actions") if re.search(r"puts? it up itself|uploads it itself", str(r.get("text")) + str(r.get("default_action")))]


# ------------------------------------------------------------------ the one exception: the first comment and the answers, in step 3
def ours(vid="vOPEN", kind="short", fid="SH77", sha="s77"):
    """A film the program uploaded: its row, its ledger line, private on the channel."""
    core.store().append("Specials", [{"id": fid, "kind": "short" if kind == "short" else CF.KIND, "title": "The Bell That Waited", "status": "POSTED", "yt_id": vid, "made": core.iso(NOW)}])
    PUB._ledger_add(vid, kind, sha, sha, NOW); put(vid, "private"); return vid


def says(monkeypatch, **k): real = PUB.yt_read; monkeypatch.setattr(PUB, "yt_read", lambda v: dict(real(v) or {}, **k))


@pytest.mark.parametrize("mode", STEPS)
def test_only_what_the_program_opened_in_step_three_gets_a_comment_and_an_answer(setting, tmp_path, mode):
    all_steps(setting, mode); vid = ours(); assert PUB.yt_set_privacy(vid, "public"); PUB.UNDER["c9"] = vid
    assert bool(PUB.yt_comment(vid, "What would you do first?")) is PUB.yt_reply("c9", "The bell knew it first.") is PUB.may_comment(vid) is (mode == "program")
    title, words, cover, finish, tags, languages, captions_, listing = every_writer(tmp_path)[:8]
    for write in (title, words, cover, finish, tags, languages, captions_, listing): assert write(vid) in (False, None, "person")      # the rest stays closed, in step 3 too
    assert PUB.yt_set_privacy(vid, "private") is False


def test_a_draft_the_owner_opened_gets_neither(setting, monkeypatch):
    all_steps(setting, "program"); vid = ours(); setting("POST_BY_HAND_STATE", json.dumps({"mode": "program", "base": 300, "program_from": core.iso(T0), "trials": ["SH77"], "opened": ["SH77"]}))
    says(monkeypatch, privacy="public"); assert not PUB.may_comment(vid) and PUB.yt_comment(vid, "Hello there?") is None
    core.store().update(PUB.LEDGER, "yt_id", vid, {"opened": "program"}); assert not PUB.may_comment(vid)      # not even with a mark on it


def test_a_drop_back_ends_comments_and_answers_for_what_it_opened_too(setting):
    all_steps(setting, "program"); vid = ours(); PUB.yt_set_privacy(vid, "public"); PUB.UNDER["c9"] = vid; assert PUB.may_comment(vid)
    for mode in STEPS[:2]: all_steps(setting, mode); assert not PUB.may_comment(vid) and PUB.yt_comment(vid, "Hello there?") is None and PUB.yt_reply("c9", "Hm.") is False
    setting("PROGRAM_UPLOADS_ON", "TRUE"); assert PUB.may_comment(vid)
    setting("PROGRAM_UPLOADS_ON", "FALSE"); assert not PUB.may_comment(vid)


def test_an_hour_the_program_gave_counts_only_when_it_opened_at_that_hour(setting, monkeypatch):
    all_steps(setting, "program"); vid = ours(kind="long", fid="LF77"); at = core.now_utc() + H(5); assert PUB.yt_schedule(vid, core.iso(at)) and not PUB.may_comment(vid)
    for h, free in ((0, True), (-3, False)): monkeypatch.setattr(PUB, "yt_read", lambda v: {"privacy": "public", "published": core.iso(at + H(h))}); assert PUB.may_comment(vid) is free
    monkeypatch.setattr(PUB, "yt_read", lambda v: {"privacy": "public"}); assert not PUB.may_comment(vid)      # not sure


def test_no_mark_or_an_unknown_comment_is_no(setting):
    all_steps(setting, "program"); vid = ours(); put(vid, "public"); assert not PUB.may_comment(vid) and not PUB.may_comment("") and PUB.yt_reply("cUNKNOWN", "Hm.") is False


@pytest.mark.parametrize("mode", STEPS)
def test_the_answers_are_sent_in_step_three_and_kept_ready_before(setting, monkeypatch, mode):
    from whatifs import community as COM, governor as GOV, lifetime as LIFE, models as M
    all_steps(setting, mode); setting("SHORT_ANSWERS_ON", "TRUE"); vid = ours(); PUB.yt_set_privacy(vid, "public"); start = NOW; asked = []; sent = []; reply = PUB.yt_reply
    cs = [{"id": f"c{i}", "author": f"@v{i}", "text": t, "likes": i} for i, t in enumerate(("The bell waited for the baker all night", "The ferry turned round without anyone on board", "The lantern in the tower was lit again", "The clockmaker hid the key under the bread"))]
    monkeypatch.setattr(LIFE, "_public", lambda: [("SH77", vid, core.iso(start), "short")]); monkeypatch.setattr(COM, "fetch_comments", lambda v, n=100: [dict(c) for c in cs]); monkeypatch.setattr(GOV, "extras_allowed", lambda est, *a, **k: (True, ""))
    words = ("That baker owes the bell a very long apology", "An empty ferry still steers better than my uncle", "Somebody climbs those tower stairs every single night", "Nobody ever checks the bread for brass keys")
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: asked.append(1) or {"answers": [{"n": n, "text": next(w for w, c in zip(words, cs) if c["text"] in line)} for n, line in enumerate(prompt.split("THE COMMENTS:")[1].strip().split("\n")[:4], 1)]})
    monkeypatch.setattr(PUB, "yt_reply", lambda cid, t: sent.append(cid) or reply(cid, t))
    n = COM.answer_viewers(start + H(1)); ready = PP.kept("SH77").get("answers") or []
    if mode == "program": assert n == len(sent) == 4 and not ready
    else: assert n == 0 and not sent and [(a["who"], a["said"], a["answer"]) for a in ready] == [(f"v{i}", cs[i]["text"], words[i]) for i in (3, 2, 1)]
    assert len(asked) == 1 and COM.answer_viewers(start + H(20)) == 0 and len(asked) == 1      # no new comment: nobody is paid


def test_the_first_comment_of_a_short_is_tried_and_counted_only_where_it_may_stand(setting, monkeypatch):
    from whatifs import ladder as LAD
    setting("SHORT_OWN_COMMENT_ON", "TRUE"); vid = ours(); r = {"id": "SH77", "yt_id": vid, "posted": core.iso(NOW - H(1)), "title": "The Bell That Waited"}; asked = []
    monkeypatch.setattr(LAD, "rows", lambda *a: [r]); monkeypatch.setattr(LAD, "own_text", lambda *a: asked.append(1) or "What would you do first?")
    all_steps(setting, "hand"); PUB.yt_set_privacy(vid, "public"); assert LAD.own_comment(NOW) == 0 and not asked and not core.S("OWN_COMMENT_STATE").strip("[]")
    all_steps(setting, "program"); core.store().update(PUB.LEDGER, "yt_id", vid, {"opened": "program"}); assert LAD.own_comment(NOW) == 1 and asked


# ------------------------------------------------------------------ step 3: everything stands on it before it opens
def test_a_short_opens_only_with_its_cover_on_or_at_its_cap(setting, monkeypatch):
    from whatifs import hdgate as HG
    all_steps(setting, "program"); vid = ours(); HG.enter(vid, "short", NOW, ai=False); monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, ""))
    REL._save("SH77", "youtube", NOW, native_id=vid, state=REL.OPEN, receipts={"thumbnail": [REL.WAITING, "processing"], "captions": [REL.SENT, ""]}); assert REL.owed("SH77") == ["thumbnail"]
    ok, why = HG.go_public(vid, NOW + H(0.5)); assert not ok and "thumbnail" in why and PUB.yt_read(vid)["privacy"] == "private"
    REL._save("SH77", "youtube", NOW, receipts={"thumbnail": [REL.SENT, ""]}); assert HG.go_public(vid, NOW + H(0.6))[0] and PUB.yt_read(vid)["privacy"] == "public" and PUB.may_comment(vid)


def test_a_film_a_person_opened_while_it_waited_is_written_down_and_not_written_to(setting, monkeypatch):
    from whatifs import hdgate as HG
    all_steps(setting, "program"); vid = ours(); HG.enter(vid, "short", NOW, ai=False); monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "")); put(vid, "public"); was = PUB._fake_get("youtube", vid)
    assert HG.go_public(vid, NOW + H(0.5))[0] and HG.row(vid)["state"] == HG.PUBLIC and PUB._fake_get("youtube", vid) == was and not PUB.may_comment(vid)


# ------------------------------------------------------------------ no writer can be added past the door
def test_every_writing_request_to_youtube_asks_the_door():
    """The code is read: a requests.post / put / delete / patch whose address is YouTube's stands in a function that asks may_send or may_comment, itself or by the decorator _hands_off."""
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs"); found, open_ = set(), []
    for folder, _dirs, files in os.walk(root):
        for name in (f for f in files if f.endswith(".py")):
            tree = ast.parse(open(os.path.join(folder, name), encoding="utf-8").read())
            for fn in (n for n in tree.body if isinstance(n, ast.FunctionDef)):
                urls = [ast.unparse(c.args[0]) for c in ast.walk(fn) if isinstance(c, ast.Call) and c.args and re.fullmatch(r"requests\.(post|put|delete|patch|request)", ast.unparse(c.func))]
                if not any(re.search(r"\b(PUB\.)?(YT|UP)\b|youtube/v3", u) for u in urls): continue
                found.add(fn.name)
                asks = any(isinstance(c, ast.Call) and ast.unparse(c.func).split(".")[-1] in ("may_send", "may_comment") for c in ast.walk(fn)) or any(ast.unparse(d).startswith("_hands_off(") for d in fn.decorator_list) or fn.name == "take_down"      # the owner's own tap (help desk 5's ruling, 2 Jan 2027): its own door, read in test_quiet2_2jan
                if fn.name == "yt_upload":      # it makes a new video, so there is none to ask about: its door is the step (handback.program), and a no raises before anything is sent
                    lines = [n.lineno for n in ast.walk(fn) if isinstance(n, ast.If) and "HB.program(" in ast.unparse(n.test) and any(isinstance(x, ast.Raise) and ast.unparse(x.exc).startswith("ByHand(") for x in n.body)]
                    asks = bool(lines) and all(c.lineno > lines[0] for c in ast.walk(fn) if isinstance(c, ast.Call) and ast.unparse(c.func).startswith("requests."))
                if not asks: open_.append(f"{name}:{fn.name}")
    assert not open_ and {"yt_upload", "yt_set_title", "yt_thumbnail", "yt_set_privacy", "yt_reply", "apply", "channel_film", "channel_words"} <= found, (open_, found)
