"""JOB 4 (the owner's face, 11 Dec 2026): his messages, his dashboard, his optional one-taps - and the desk's addition (item 619): an Approve or
release tap for a Short is put to him ONLY for a Short whose every check ran and passed; a held Short's card says in plain words which check did
not pass and asks nothing of him. Every rule is run through the real code path."""
import json
import re
import pytest
from whatifs import core, notify as NT, contract as CON
from tests.test_v12_owner import _short8, _cards8, _sp_row, _gates8, _GATES8, _SC8, _later

@pytest.fixture(autouse=True)
def before_the_law(monkeypatch):
    """These tests were written for each kind's roads of before (MESSAGES_FEW_ON FALSE) and the morning message (DAILY_BRIEF_ON TRUE). Since 1 Jan 2027 (item 1882) the law of few messages ships: tests/test_messages_1jan.py."""
    for k, v in (("MESSAGES_FEW_ON", "FALSE"), ("DAILY_BRIEF_ON", "TRUE")): monkeypatch.setitem(core.DEFAULTS, k, (v, *core.DEFAULTS[k][1:]))



# ------------------------------------------------------------------ item 619: no Approve for a Short whose checks did not all run and pass
def test_619_a_held_short_is_told_in_plain_words_and_asks_nothing(monkeypatch, setting):
    cases = ((_gates8(short_look=(CON.NA, "no look kit")), "the look of its pictures", "short_look"),          # the void look of both real Shorts
             (_gates8(short_sound=(CON.FAIL, "the first sound comes at 0.4 s")), "sound from the very first second", "short_sound"),
             (_gates8(short_psyche=(CON.WAIVED, "waived")), "what pulls the viewer in", "short_psyche"),
             ((_GATES8[0], None), "could not run, so it is not a checked video", "gate"), (None, "could not run, so it is not a checked video", "gate"))      # JOINB J1 (a71fb44): a gate missing, or both, is named
    for n, (gates, words, code) in enumerate(cases):
        SH, SP, sid, posted = _short8(monkeypatch, setting, sid=f"SH20991211091{n}")
        upd = SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=gates)
        c = _cards8(sid); assert len(c) == 1, c
        row = c[0]; text = row["text"]
        assert row["kind"] == "special_held" and json.loads(row["buttons"]) == [] and not NT.asks(row), row          # no tap is put to him
        assert row["id"] not in {r["id"] for r in NT.needs()} and NT.klass(row["kind"]) == NT.INFORM, row          # nothing waits for him
        assert words in text and code not in text and "Approve" not in text and "Nothing for you to do" in text, text
        assert upd["status"].startswith("HELD (") and _sp_row(sid)["status"] == upd["status"] and "checks" not in upd, upd      # K1 (MEND list): the kept status names its checks (specials.kept_status)
        NT.expire_defaults(now=_later(24 * 365)); SP.ready_sweep(); assert posted == [], posted                     # never posted by anything
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912110919")                                      # every check ran and passed
    SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=_GATES8)
    c = _cards8(sid); assert len(c) == 1 and c[0]["kind"] == "special_ready" and NT.asks(c[0]), c                  # the Approve is put to him
    assert ["Approve", f"SPECIAL APPROVE {sid}"] in json.loads(c[0]["buttons"])


# ------------------------------------------------------------------ JOB 4 (a): every message reads on a phone - a headline, three lines at most, one action
LONG = ("The upload of your long video finished at 14:02. YouTube is still processing it in HD. The first check of the picture passed. "
        "The second check of the sound passed. Watch it: https://studio.youtube.com/video/abc123/edit before it goes out. A sixth sentence nobody needs.")

def _phone(monkeypatch, setting, on="TRUE"):
    from whatifs import wa as WA, publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); setting("PHONE_SHAPE_ON", on); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    said, mails = [], []
    monkeypatch.setattr(WA, "in_window", lambda now=None: True)
    monkeypatch.setattr(WA, "send_buttons", lambda text, pairs, kind=None, now=None: said.append((text, pairs)) or "wamid.b")
    monkeypatch.setattr(WA, "send_text", lambda text, kind=None, now=None: said.append((text, [])) or "wamid.t")
    monkeypatch.setattr(WA, "send_list", lambda text, button, rows, header="", kind=None, now=None: said.append((text, rows)) or "wamid.l")
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": mails.append((str(subj), str(html))) or True)
    return WA, said, mails

def test_a_card_on_whatsapp_is_a_headline_three_lines_and_its_answers(monkeypatch, setting):
    WA, said, _m = _phone(monkeypatch, setting)
    aid = NT.send("creative_review", LONG, [("Approve", "APPROVE EP1"), ("Hold", "HOLDREVIEW EP1")], episode="EP1", default="it goes out at its slot", expires_h=24)
    WA.send_card(aid); text, pairs = said[-1]; lines = text.split("\n"); body = [x for x in lines if not x.startswith("Watch: ")]      # K5 (MEND list): the film's link is a line of its own, outside the three
    assert lines[0] == "*" + NT.name("creative_review") + "*" and len(body) <= 4 and "Watch: https://studio.youtube.com/video/abc123/edit" in lines, text      # the headline, then three lines at most
    assert lines[-1].startswith("If you do nothing: it goes out at its slot") and "(whole text: your dashboard)" in body[-2], text
    assert "sixth sentence" not in text and [p[0] for p in pairs] == ["Approve", "Hold"], (text, pairs)    # every answer of his is still there
    assert next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)["text"] == LONG              # the row keeps every word

def test_an_alarm_push_and_its_mail_read_on_a_phone(monkeypatch, setting):
    WA, said, mails = _phone(monkeypatch, setting)
    aid = NT.send("pipeline_stop", LONG, dedupe_key="pipeline_stop|job4")
    text = next(t for t, _p in said); lines = text.split("\n"); body = [x for x in lines if not x.startswith("Watch: ")]      # K5: the link outside the three lines
    assert lines[0] == "*" + NT.name("pipeline_stop") + "*" and len(body) <= 4 and "sixth sentence" not in text, text
    subj, html = mails[-1]; assert subj.startswith("URGENT") and "sixth sentence" not in html and "whole text: your dashboard" in html, html
    row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid); assert row["text"] == LONG      # the row keeps every word for the dashboard

def test_a_mail_whose_text_no_screen_shows_keeps_every_word(monkeypatch, setting):
    WA, said, mails = _phone(monkeypatch, setting)
    NT.send("special_ready", LONG, [("Approve", "SPECIAL APPROVE S1")], episode="S1", tier="now", default="posted after 72 hours", expires_h=72)
    assert "sixth sentence" in mails[-1][1]                                                                   # the e-mail is where a script lives (DASH_PRIVATE)

def test_with_the_cell_off_the_words_are_as_before(monkeypatch, setting):
    WA, said, mails = _phone(monkeypatch, setting, on="FALSE")
    aid = NT.send("creative_review", LONG, [("Approve", "APPROVE EP1")], episode="EP1", tier="now", default="it goes out", expires_h=24)
    WA.send_card(aid); assert said[-1][0].startswith(LONG) and LONG in mails[-1][1]

def test_a_technical_note_that_needs_no_act_of_his_does_not_reach_him(monkeypatch, setting):
    WA, said, mails = _phone(monkeypatch, setting)
    before = len(core.store().rows("Owner_Actions"))
    assert NT.send("card_rule", "A message of kind 'x' was sent without a default or an expiry.", tier="now") == ""
    assert len(core.store().rows("Owner_Actions")) == before and not mails and not said                     # no row, no mail, no push: the desk's log has it
    setting("PHONE_SHAPE_ON", "FALSE"); assert NT.send("card_rule", "the same note", tier="week") and len(core.store().rows("Owner_Actions")) == before + 1


def test_a_quoted_comment_is_never_split_and_the_held_short_fits_three_lines(monkeypatch, setting):
    lines, cut = NT.phone_lines('A viewer wrote: "Guilty! The phone did it.". A reply is ready: "Noted. Counted.". Optional: tap Send this reply to post it.')
    assert lines == ['A viewer wrote: "Guilty! The phone did it.".', 'A reply is ready: "Noted. Counted.".', "Optional: tap Send this reply to post it."] and not cut, lines
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912110930")
    SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=_gates8(short_look=(CON.NA, "no look kit")))
    setting("PHONE_SHAPE_ON", "TRUE"); text = NT.phone(_cards8(sid)[0])
    assert text.splitlines()[0] == "*Kept, not posted*" and "\nWatch: https://drive.google.com/file/d/f8c/view" in text and "whole text" not in text, text      # K5: "Watch: <link>", a line of its own

# ------------------------------------------------------------------ JOB 4 (b): the dashboard's first screen - what was published and how it did, what waits for a tap, the month's money
def test_the_first_screen_says_what_went_out_how_it_did_what_waits_and_the_money(monkeypatch, setting, tmp_path):
    from tests.test_v12_owner_face import _full, _render
    setting("NEEDS_LIST_ON", "FALSE")                                                                          # JOB 23: the older Home (behind the switch) keeps this order
    s = _full(monkeypatch, setting)
    s["videos"]["recent"] = [{"id": "vid1", "title": "Your Phone Weighs 400 Kilos", "kind": "long", "at": "2026-12-09T13:30:00Z", "views": 1840, "verdict": "Strong", "thumb": ""},
                             {"id": "sh1", "title": "You wake up at noon", "kind": "short", "at": "2026-12-10T05:00:00Z", "views": 912, "verdict": "Good", "thumb": ""},
                             {"id": "sh2", "title": "The Moon stops", "kind": "short", "at": "2026-12-08T05:00:00Z", "views": None, "verdict": "Waiting", "thumb": ""},
                             {"id": "sh3", "title": "A fourth one", "kind": "short", "at": "2026-12-01T05:00:00Z", "views": 10, "verdict": "Below", "thumb": ""}]
    s["money"]["cap"], s["money"]["month_spend"] = 6500, 2310
    home = _render(s, tmp_path, "job4_home")["home"]
    pub, need, money, goal = (home.find(x) for x in ('id="published"', 'id="needs"', '>Money<', '>Goal<'))
    assert -1 < pub < need and -1 < money < goal, (pub, need, money, goal)                                  # published first, then what waits; money before the goal
    block = home[pub:need]
    assert "Published" in block and "Your Phone Weighs 400 Kilos" in block and "1,840" in block and "Strong" in block and "You wake up at noon" in block
    assert "A fourth one" not in block and "The Moon stops" in block and "Not read yet" in block                  # the newest three; a video not read yet says so
    assert "of " in home[money:goal] and "6,500" in home[money:goal]                                          # the month's money against the ceiling
    empty = _render(dict(s, videos=dict(s["videos"], recent=[])), tmp_path, "job4_home_empty")["home"]
    assert "Nothing is public yet" in empty
    setting("NEEDS_LIST_ON", "TRUE")                                                                           # JOB 23: the new Home is the picture he approved -
    new = _render(dict(_full(monkeypatch, setting), videos=s["videos"], money=s["money"]), tmp_path, "job4_new")      # the one list first, the Videos tile,
    assert -1 < new["home"].find('id="needs"') < new["home"].find('id="published"') < new["home"].find('id="hx-money"')      # 1 Jan 2027 (item 1882): what went out and the money stand on Home again, drawn from the field `home`; the Videos tab keeps the whole list
    rec = new["videos"][new["videos"].find('id="recent"'):]
    assert "Your Phone Weighs 400 Kilos" in rec and "1,840" in rec and "You wake up at noon" in rec and "Strong" in rec, rec[:600]
    assert re.search(r'id="hx-money".*? of \S*[\d,]+ spent', new["home"], re.S)      # the month's money against the ceiling


# ------------------------------------------------------------------ JOB 4 (c): his optional one-taps - the pipeline never waits for any of them
def _out_long(slot_h=-3, ep="EPJ4A"):
    import datetime as dt
    st = core.store(); slot = (core.now_utc() + dt.timedelta(hours=slot_h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    st.append("Episodes", [{"episode_id": ep, "yt_id": "vidJ4", "slot_et": slot, "status": "LIVE", "title": "Your Phone Weighs 400 Kilos"}])      # REVIEW1 A3: a public long video's status (PUBLIC_LONG); "PUBLISHED" is none a long video takes
    st.append("Packaging_Tests", [{"episode_id": ep, "yt_id": "vidJ4", "variant": k, "title": f"Title {k}", "thumb_text": "9 SECONDS", "thumb_file": f"drive:th{k}",
                                   "status": "LIVE" if k == "A" else "READY"} for k in "ABC"])
    return ep

def test_three_titles_and_thumbnails_are_kept_ready_for_youtubes_own_test(monkeypatch, setting):
    import inspect
    from whatifs import packaging as PK, manage as MG
    setting("TWO_SCREENS_ON", "TRUE"); setting("NATIVE_TEST_REMINDER_ON", "TRUE"); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    _out_long(slot_h=5, ep="EPJ4F"); assert PK.ab_ready() == 0                                              # not out yet: nothing
    ep = _out_long(); assert PK.ab_ready() == 1 and PK.ab_ready() == 0                                     # once a long video, after its slot
    row = next(r for r in core.store().rows("Owner_Actions") if r.get("kind") == "ab_ready")
    t = row["text"]; assert row["episode_id"] == ep and "A/B Testing" in t and "computer" in t and "studio.youtube.com/video/vidJ4" in t, t
    assert all(f"Title {k}" in t and f"drive.google.com/file/d/th{k}/view" in t for k in "ABC"), t
    assert row["id"] not in {r["id"] for r in NT.needs()} and ["I started it", f"NATIVETEST {ep}"] in json.loads(row["buttons"])      # optional: never waits
    NT.answer(row["id"], f"NATIVETEST {ep}")
    e = next(x for x in core.store().rows("Episodes") if x["episode_id"] == ep); setting("ANTI_MYTH_ON", "TRUE")
    assert PK.may_edit(e)[0] is False and "A/B Testing" in PK.may_edit(e)[1]                            # his tap: code edits nothing inside his test
    setting("NATIVE_TEST_REMINDER_ON", "FALSE"); _out_long(ep="EPJ4B"); assert PK.ab_ready() == 0          # his switch off: nothing
    assert "ab_ready()" in inspect.getsource(MG.tick)

def test_the_first_comments_come_with_a_ready_reply_he_may_send_with_one_tap(monkeypatch, setting):
    from whatifs import community as CM, publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    setting("COMMENT_REPLY_ASK_ON", "TRUE")      # REVIEW1 A1: the ask ships OFF (item 636); TRUE is the behaviour JOB 4 (c) made, tested here as it was
    sent = []; monkeypatch.setattr(PUB, "yt_reply", lambda cid, text: sent.append((cid, text)) or True)
    st = core.store(); e = {"episode_id": "EPJ4C", "yt_id": "vidJ4C", "title": "T"}
    st.append("Comment_Queue", [{"ts": core.iso(), "episode_id": "EPJ4C", "comment_id": f"c{i}", "author": f"@v{i}", "kind": "prediction", "text": f"Guilty! {i}",
                                 "draft": f"Noted for the record, @v{i}.", "status": "QUEUED", "replied_at": ""} for i in range(5)]
              + [{"ts": core.iso(), "episode_id": "EPJ4C", "comment_id": "cx", "author": "@x", "kind": "other", "text": "hm", "draft": "", "status": "QUEUED", "replied_at": ""}])
    assert CM.reply_ready(e) == 3 and CM.reply_ready(e) == 0                                                 # the first three with a ready reply, once
    rows = [r for r in st.rows("Owner_Actions") if r.get("kind") == "comment_reply"]
    assert len(rows) == 3 and all(r["id"] not in {x["id"] for x in NT.needs()} for r in rows)              # optional: never waits for him
    assert "Guilty! 0" in rows[0]["text"] and "Noted for the record, @v0." in rows[0]["text"] and ["Send this reply", "REPLY c0"] in json.loads(rows[0]["buttons"])
    NT.answer(rows[0]["id"], "REPLY c0"); assert sent == [("c0", "Noted for the record, @v0.")]
    assert next(r for r in st.rows("Comment_Queue") if r["comment_id"] == "c0")["status"] == "REPLIED"
    setting("TWO_SCREENS_ON", "FALSE"); assert CM.reply_ready({"episode_id": "EPJ4C", "yt_id": "vidJ4C"}) == 0


# ------------------------------------------------------------------ J4 (the join; his item 619, job 4's gap): no Approve for a Short whose FILE failed a check
def test_j4_a_short_whose_made_file_failed_a_check_is_kept_and_told_in_plain_words_with_no_button(monkeypatch, setting):
    """J4: shorts2._file_hold put a Short whose made file failed a check to him with an Approve. Such a Short is kept as 967eba7 keeps one not fully
    checked: one row, no button, the check named in plain words (and what it found), nothing that posts it - on both switches. Every check of
    job 3 has its plain words; short_story is a check of the script (a Short it fails is not made, so nothing reaches him)."""
    from whatifs import specials as SP
    from whatifs import contract as CON2
    job3 = ("short_story", "short_type", "short_open_move", "short_scenes", "short_bed")
    short_checks = [f[0] for f in CON2.FEATURES if f[1] in ("short", "short_file")]
    assert set(job3) <= set(short_checks) and [f for f in short_checks if f not in SP.SHORT_CHECK_WORDS] == [], short_checks
    for n, (on, name, found) in enumerate((("TRUE", "short_type", "the captions are 2.5% of the frame height (at least 4%)"),
                                           ("FALSE", "short_open_move", "the first three seconds do not move"),
                                           ("TRUE", "short_bed", "no music bed under the voice"),
                                           ("TRUE", "short_scenes", "5 of 8 planned scenes counted on the file"))):
        SH, _SP, sid, posted = _short8(monkeypatch, setting, on=on, sid=f"SH20991211092{n}")
        upd = SH._file_hold({"id": sid, "file": "drive:f8c"}, {"ok": False, "failed": [(name, found)]}, True)
        c = _cards8(sid); assert len(c) == 1, c
        row = c[0]; text = row["text"]
        assert row["kind"] == "special_held" and json.loads(row["buttons"]) == [] and not NT.asks(row) and NT.klass(row["kind"]) == NT.INFORM, row      # no tap is put to him
        assert row["id"] not in {r["id"] for r in NT.needs()} and "Approve" not in text and "Nothing for you to do" in text, text
        assert SP.SHORT_CHECK_WORDS[name] in text and name not in text and found in text and "drive.google.com/file/d/f8c" in text, text      # the check in plain words, what it found, the film
        assert upd == {"status": f"FILE_HELD ({name})"} and _sp_row(sid)["status"] == f"FILE_HELD ({name})", (upd, _sp_row(sid))      # one row, kept
        NT.expire_defaults(now=_later(24 * 365)); _SP.ready_sweep(); assert posted == [], posted                                       # never posted by anything
