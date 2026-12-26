"""TOOLS PART B (builder W, 12 Dec 2026): the words he reads - every card read as he reads it, on WhatsApp, on the dashboard and in the e-mail's
first lines. One test an item (W1-W4, W6-W10, W12, W13); each is red on 8015d81 and green with its commit. Every rule runs through the real code."""
import datetime as dt, json, re
from whatifs import core, notify as NT

Z = "%Y-%m-%dT%H:%M:%SZ"
def _open(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind and r.get("status") in ("OPEN", "QUEUED")]
def _all(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]


# ------------------------------------------------------------------ W1: two lines never run together when a card is flattened
def test_w1_flattened_lines_keep_a_space_and_a_stop_between_them():
    assert NT.subject("<p>The upload finished</p><p>Watch it tonight</p>") == "The upload finished - Watch it tonight"
    assert NT.one_line("First line\nSecond line.") == "First line - Second line." and NT.one_line("Ends with a stop.\nNext") == "Ends with a stop. Next"
    assert NT.one_line("<p>One</p><p>Two</p>") == "One - Two" and NT.lines_of("a<br>b</div>c") == ["a", "b", "c"]
    assert NT._screen_text("Subj", "<p>a b</p><p>c d</p>") == "Subj. a b\nc d"          # the dashboard row keeps the card's lines


# ------------------------------------------------------------------ W13: WhatsApp keeps his lines where the message type carries them
def test_w13_a_whatsapp_body_keeps_its_lines_and_a_template_parameter_has_none_and_no_run_together(monkeypatch, setting):
    from whatifs import wa as WA
    went = []
    monkeypatch.setattr(WA, "_go", lambda body, kind=None, now=None: went.append(body) or "wamid.x")
    monkeypatch.setattr(WA, "_post", lambda body, kind=None, now=None: went.append(body) or "wamid.t")
    WA.send_buttons("*Ready*\nLine one.\nKeep it keeps it.", [("Keep it", "K")]); WA.send_text("A.\nB."); WA.send_list("Two.\nLines.", "Open", [("r1", "Row", "")])
    assert went[0]["interactive"]["body"]["text"] == "*Ready*\nLine one.\nKeep it keeps it." and went[1]["text"]["body"] == "A.\nB.", went
    assert went[2]["interactive"]["body"]["text"] == "Two.\nLines.", went[2]
    WA.send_template("*Ready*\nThe first line\nThe second line.", ["Keep it"], ["K"])
    p = went[3]["template"]["components"][0]["parameters"][0]["text"]
    assert p == "*Ready* - The first line - The second line." and "\n" not in p and "  " not in p, p
    WA.send_open("ALARM", "Line one\nLine two.", "OPEN|alarm|x")
    assert went[4]["template"]["components"][0]["parameters"][1]["text"] == "Line one - Line two.", went[4]
    long_ = "\n".join(f"Sentence number {i} says something he may need to know." for i in range(40)) + "\nKeep it keeps the Short."
    WA.send_buttons(long_, [("Keep it", "K")]); b = went[5]["interactive"]["body"]["text"]
    assert len(b) <= 1024 + 60 and b.endswith("Keep it keeps the Short.") and all(x.endswith(".") for x in b.split("\n")), b      # the 1,024 never cuts a sentence; the button's sentence stays


# ------------------------------------------------------------------ W2: the card itself says what each button does; nothing sends him to the e-mail
def test_w2_the_phone_card_keeps_every_button_sentence_whole_and_never_names_the_email(setting):
    setting("PHONE_SHAPE_ON", "TRUE")
    text = ("A first sentence about what this card is. A second sentence with a detail. A third one with another. A fourth one. "
            "Keep it leaves the video as it is; Drop it removes it from the plan.")
    row = {"kind": "title_pick", "text": text, "buttons": json.dumps([["Keep it", "K"], ["Drop it", "D"]]), "default_action": "it stays"}
    out = NT.phone(row)
    assert "Keep it leaves the video as it is; Drop it removes it from the plan." in out and "A first sentence about what this card is." in out, out
    assert "e-mail" not in out and out.endswith("If you do nothing: it stays."), out
    from whatifs import dash as DS
    r = {"kind": "title_pick", "text": "Words of a long card. " * 30 + "Keep it leaves the video as it is.", "buttons": json.dumps([["Keep it", "K"]])}
    t = DS._text(r)
    assert t.endswith("Keep it leaves the video as it is.") and all(s.endswith(".") for s in NT.sentences(t)), t      # the 400 cut keeps whole sentences and the button's one


def test_w2_a_script_preview_card_shows_its_opening_and_its_promise_and_stays_off_the_dashboard(setting):
    from whatifs import preview as PV, dash as DS
    setting("PHONE_SHAPE_ON", "TRUE")
    t = PV.card_words("The Moon Stops", [{"text": "Tonight the moon stops. Everyone looks up."}], {"promise": {"text": "what one night without the moon would cost us"}})
    row = {"kind": "script_preview", "text": t, "buttons": json.dumps([["Approve", "APPROVE D1"], ["Reject", "REJECT D1"]]),
           "default_action": "the draft is not used: the next slot writes its own script"}
    out = NT.phone(row)
    assert "'The Moon Stops'" in out and '"Tonight the moon stops. Everyone looks up."' in out and "promises what one night without the moon would cost us" in out, out
    assert "Approve makes it your next long video; Reject drops it." in out and "e-mail" not in out, out
    assert "Moon" not in DS._text(row) and "Approve" in json.dumps(json.loads(row["buttons"]))      # the privacy choice stays: the dashboard shows its plain name only


# ------------------------------------------------------------------ W2: every tap on the card is said on the card, and a numbered list stays one line a topic
def test_w2_an_alarms_one_seen_button_is_said_on_the_phone_and_never_twice(setting):
    setting("TWO_SCREENS_ON", "TRUE")
    aid = NT.send("uploads_private", "YouTube is keeping uploads private again. New videos are paused.", tier="now", dedupe_key="w2seen|1")
    row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid); ph = NT.phone(row, "")
    assert NT.labels(row) == ["Seen"] and ph.endswith("New videos are paused. Seen closes this message.") and ph.count("Seen") == 1, ph
    said = dict(row, text="This closes by itself when it mends (Seen closes it now).")
    assert NT.phone(said, "").count("Seen") == 1, NT.phone(said, "")                                # a card that says it already is not told twice


def _named(r):
    """The buttons of row r that its WhatsApp words (notify.phone) never name."""
    words = NT.phone(r, "")
    return [b for b in NT.labels(r) if not NT.says_button(words, [b])]

def test_w2_every_tap_of_the_pick_pin_review_ab_breakout_and_week_cards_is_said_on_the_card(monkeypatch, setting):
    from whatifs import publish as PUB, packaging as PK, ladder as LAD, touches as TO, contract as CON
    from tests import test_v12_owner as OW, test_v12_afb_bowner as AF, test_roles_o as RO
    setting("TWO_SCREENS_ON", "TRUE"); setting("PHONE_SHAPE_ON", "TRUE")
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": True)
    for site in [x for x in OW.ROAD if x[0] in (1, 27)]: site[-1](monkeypatch, setting)      # the pin card and the title pick, as PART 2 drives them
    st = core.store(); now = core.now_utc()
    st.append("Episodes", [{"episode_id": "EPW2", "yt_id": "vW2", "slot_et": (now - dt.timedelta(days=1)).strftime(Z), "status": "LIVE", "title": "The Moon Stops"}])
    st.append("Packaging_Tests", [{"episode_id": "EPW2", "yt_id": "vW2", "variant": k, "title": f"T {k}", "thumb_file": ""} for k in "AB"])
    setting("NATIVE_TEST_REMINDER_ON", "TRUE"); PK.ab_ready(now)
    st.append("Ladder", [{"id": "SHW2", "topic": "moons", "title": "Moon Short", "yt_id": "ytW2", "state": "POSTED"}])
    LAD.order_followup("SHW2", "ytW2", 900, 100, 48, now=now)
    setting("WEEK_PICK_ON", "TRUE"); RO._bench(4); TO.week_pick(now)
    AF._quiet(monkeypatch); vid = AF._long("EPW2R", "UPLOADED"); CON.await_approval("EPW2R", vid, core.iso(AF.SLOT), "s")
    rows = {r["kind"]: r for r in st.rows("Owner_Actions")}
    for k in ("pin_comment", "title_pick", "ab_ready", "breakout", "week_pick", "creative_review"):
        assert k in rows and not _named(rows[k]), (k, _named(rows.get(k) or {"buttons": "[]"}), NT.phone(rows[k], "") if k in rows else "")
    assert "Moon Short" in rows["breakout"]["text"] and "SHW2" not in rows["breakout"]["text"]                     # W6: named by its title
    assert "vidROW1" not in rows["pin_comment"]["text"] and "API" not in rows["pin_comment"]["text"]
    w = NT.phone(rows["week_pick"], "")
    assert "\n1. Headline 0" in w and not re.search(r"^\d+\.$", w, re.M), w                                         # a numbered line is one line, never "1." alone
    assert NT.sentences("1. Headline 0\n2. Headline 1") == ["1. Headline 0", "2. Headline 1"]
    from whatifs import wa as WA
    assert WA._own_line(rows["week_pick"], "Topic 2") == "Headline 1" and WA._own_line(rows["breakout"], "Stop it") == ""      # a list's choice carries its own line


def test_w2_the_ready_short_card_says_what_remake_does_and_its_subject_stays(monkeypatch, setting):
    from tests import test_mend_11dec as M
    SH, SP, sid, posted = M._short8(monkeypatch, setting, sid="SH209912120302"); M._queued(monkeypatch)
    setting("TWO_SCREENS_ON", "TRUE"); setting("PHONE_SHAPE_ON", "TRUE"); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    SH._hand_over({"id": sid}, M._SC8, "x.mp4", None, 0, core.now_utc(), gates=M._GATES8)
    r = _open("special_ready"); assert len(r) == 1 and not _named(r[0]), (r, NT.phone(r[0], "") if r else "")
    assert NT.sentences(r[0]["text"])[0] == "Your new Short waits for your Approve (nothing is posted yet)."      # the e-mail's subject is still this sentence
    assert "only your own hand in each app takes it down" in NT.phone(r[0], "If you do nothing: x.")         # what no button takes back stays on his phone


def test_w6_the_pin_region_late_upload_pick_below_bar_and_skipped_cards_name_no_id(monkeypatch, setting):
    from whatifs import publish as PUB
    from tests import test_v12_owner as OW
    setting("TWO_SCREENS_ON", "TRUE"); monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": True)
    for site in [x for x in OW.ROAD if x[0] in (1, 3, 18, 28, 29, 30)]: site[-1](monkeypatch, setting)      # PART 2's own drivers
    kinds = ("pin_comment", "region", "uploads_private", "pick_ack", "below_bar", "slot_skipped")
    rows = [r for r in core.store().rows("Owner_Actions") if r["kind"] in kinds]
    assert {r["kind"] for r in rows} == set(kinds) and not [r for r in rows if re.search(r"EPROW|vidROW|\(\)", r["text"])], [r["text"][:120] for r in rows]
    said = {r["kind"]: r["text"] for r in rows}                                                   # W1/W7: no sentence said twice, no ISO day
    assert said["pick_ack"].count("applied: B") == 1 and "2099-11-27" not in said["slot_skipped"] and "due on Fri 27 Nov" in said["slot_skipped"], said


# ------------------------------------------------------------------ W3: the keys with no end date are ONE card, which leaves by itself when settled
def test_w3_the_undated_keys_are_one_card_that_leaves_when_every_key_has_its_date(monkeypatch):
    from whatifs import caretaker as CT
    from tests.conftest import OLD_DRIFT
    for k in OLD_DRIFT: core.set_setting(k, core.DEFAULTS[k][0])                        # the shipped cells (DRIFT_ON TRUE), as tests/test_v12_drift.py runs
    for k in CT.READ_BY_PROBE: monkeypatch.delenv(k, raising=False)
    CT.ensure_expiry_seed(); t0 = dt.datetime(2026, 12, 1, 9, 0, tzinfo=dt.timezone.utc)
    sent = CT.expiry_check(t0); items = [x[:-len(":nodate")] for x in sent if x.endswith(":nodate")]
    und = _all("token_undated")
    assert len(items) >= 2 and len(und) == 1 and all(i in und[0]["text"] for i in items), (sent, und)
    assert "under 'expires'" in und[0]["text"] and und[0]["default_action"] and und[0]["expires_at"], und
    assert CT.expiry_check(t0 + dt.timedelta(hours=1)) == [] and len(_all("token_undated")) == 1      # asked once
    for i in items: core.store().update("Expiry_Calendar", "item", i, {"expires": "2027-06-30"})
    CT.expiry_check(t0 + dt.timedelta(days=1))
    assert _open("token_undated") == [] and len(_all("token_undated")) == 1, _all("token_undated")      # settled: it left by itself


# ------------------------------------------------------------------ W4: the weekly cost check is one plain line
def test_w4_the_weekly_cost_check_is_one_plain_line(monkeypatch, setting):
    from whatifs import costguard as CG
    setting("TWO_SCREENS_ON", "TRUE")
    monkeypatch.setattr(CG, "deviation_report", lambda days=7: [("visuals", 300.0, 200.0, 50), ("voice", 20.0, 25.0, -20)])
    assert CG.weekly_deviation_mail()
    r = _all("cost_check")[0]; t = r["text"]
    assert "\n" not in t and "<" not in t and "%" not in t and "visuals" not in t, t
    assert "cost more than planned: about Rs 320 a video against Rs 225" in t and t.endswith("Nothing to do."), t


# ------------------------------------------------------------------ W6: no id, no tab-row-column words; a video is named by its title
def test_w6_the_similar_script_card_names_the_two_titles_and_the_likeness_in_words(setting):
    from whatifs import similarity as SIM
    core.store().append("Episodes", [{"episode_id": "EPA1", "title": "The Moon Stops", "status": "LIVE"}, {"episode_id": "EPB2", "title": "The Sun Waits", "status": "PLANNING"}])
    a = "the moon stops and the tides forget the shore while every clock in the town keeps counting the hours nobody can use " * 8
    SIM.check(a, "EPA1"); assert SIM.check(a, "EPB2")[0] > core.S("SCRIPT_SIMILARITY_MAX", float)
    c = _all("similar_script")
    assert c and "'The Sun Waits'" in c[-1]["text"] and "'The Moon Stops'" in c[-1]["text"] and "of their wording is the same" in c[-1]["text"], c
    assert "EPA1" not in c[-1]["text"] and "EPB2" not in c[-1]["text"], c


def test_w6_the_verdict_and_line_cards_never_name_a_row_or_an_id(monkeypatch, setting):
    from whatifs.org import verdicts as V
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    setting("OWNER_VERDICT_ON", "TRUE"); setting("MAKER_LINE_ON", "TRUE"); setting("OWNER_VERDICT_SINCE", (core.now_utc() - dt.timedelta(days=3)).strftime(Z))
    core.store().append("Ladder", [{"id": "SHW6", "topic": "pillows", "title": "Pillow Short", "yt_id": "ytS", "posted": (core.now_utc() - dt.timedelta(days=1)).strftime(Z), "state": "POSTED"}])
    V.sync()
    for r in _all("owner_verdict") + _all("maker_line"):
        assert "SHW6" not in r["text"] and "row SH" not in r["text"] and "column" not in r["text"] and "LINE " not in r["text"], r["text"]
        assert "'Pillow Short'" in r["text"], r["text"]


def test_w6_the_ladder_reason_and_the_title_pick_name_no_rank_sum_and_no_id():
    import inspect
    from whatifs import ladder as LAD, packaging as PK
    assert 'f"rank sum {tot}' not in inspect.getsource(LAD.rank) and "processed days" not in inspect.getsource(LAD.rank)
    assert '"Pick the title + thumbnail of your next long video"' in inspect.getsource(PK) and 'f"Pick the title + thumbnail ({ep})"' not in inspect.getsource(PK)


# ------------------------------------------------------------------ W7: every clock word in his India form
def test_w7_every_clock_word_is_his_india_form():
    import inspect
    from whatifs import contract as CON, hdgate as HD, digests as DG, drift as DR, owner_view as OV
    assert CON._ist("2026-12-12T04:28:00Z") == "Sat 12 Dec, 9:58 am"
    for f in (HD, DG, DR, OV):
        src = inspect.getsource(f)
        assert not re.search(r"strftime\(\"%H:%M\"\)|:%a %H:%M\}|:%d %b %H:%M\}|%H:%M IST|Tonight \{at\}", src), f.__name__
    assert "NT.his_time(slot)" in inspect.getsource(HD)


# ------------------------------------------------------------------ W8: the voice-trial card - one sample a line, a link he can hear, the price on each line
def test_w8_the_voice_trial_card_one_sample_a_line_with_a_link_he_can_hear_and_its_price(monkeypatch, setting):
    from whatifs import voice_trial as VL
    from tests.test_job4b_face import _made_short, _rows_of
    for k, v in (("TWO_SCREENS_ON", "TRUE"), ("PHONE_SHAPE_ON", "TRUE"), ("VOICE_TRIAL_ON", "TRUE"), ("VOICE_TRIAL_AT", ""), ("SHORT_GUIDE_VOICE", ""), ("TTS_CACHE_ON", "FALSE")): setting(k, v)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    _made_short("SH209912120941", yt="vidV", status="POSTED"); VL.trial(short={"ok": True, "made": "2099-12-12T09:41:00Z"})
    row = _rows_of("voice_trial")[0]; uses = [x for x in row["text"].split("\n") if x.startswith("Use ")]
    assert [x.split(":")[0] for x in uses] == [b[0] for b in json.loads(row["buttons"])] == ["Use 1", "Use 2", "Use 3"], (uses, row["buttons"])
    assert all(re.match(r"Use \d: https://drive\.google\.com/file/d/[^/\s]+/view - .*Rs \d+\.\d\d", x) for x in uses), uses
    assert ".." not in row["text"] and "example.invalid" not in row["text"], row["text"]
    out = NT.phone(row); assert all(x in out for x in uses) and "e-mail" not in out, out      # every line whole on his phone


# ------------------------------------------------------------------ W9: the kept-Shorts card says why in plain words and never promises what may not clear
def test_w9_the_kept_shorts_card_says_why_in_plain_words(monkeypatch, setting):
    from whatifs import shorts2 as SH, specials as SP
    from tests.test_mend_11dec import _rp_on, _kept_rows
    _rp_on(setting); SP.register(); now = core.now_utc()
    _kept_rows(now, ("SH209912120711", 30, "HELD (not every gate ran)"), ("SH209912120712", 29, "HELD (not every gate ran)"), ("SH209912120713", 28, "HELD (not every gate ran)"))
    SH.cadence(now); c = _all("shorts_kept"); t = c[0]["text"]
    assert len(c) == 1 and "The last one was kept because one round of its checks could not run, so it is not a checked video." in t, t
    assert "these checks" not in t and "gate" not in t and "ladder" not in t and "Nothing for you to do" not in t and "until it can run again" in t, t
    assert SP.held_words("(short_look)").startswith("it did not pass these checks: ")      # a named check keeps its plain words


# ------------------------------------------------------------------ W10: his line's card is compact and leaves once its use has passed
def test_w10_the_line_card_is_compact_and_leaves_once_his_line_is_on_record(monkeypatch, setting):
    from whatifs.org import verdicts as V
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    setting("OWNER_VERDICT_ON", "TRUE"); setting("MAKER_LINE_ON", "TRUE"); setting("OWNER_VERDICT_SINCE", (core.now_utc() - dt.timedelta(days=3)).strftime(Z))
    for sid, topic in (("SHW10", "pillows"), ("SHW11", "spoons")):
        core.store().append("Ladder", [{"id": sid, "topic": topic, "title": f"Short {sid}", "yt_id": "yt" + sid, "posted": (core.now_utc() - dt.timedelta(days=1)).strftime(Z), "state": "POSTED"}])
    setting("OWNER_VERDICT_ASK_MAX_PER_DAY", "9"); setting("NOTIFY_NOW_MAX_PER_DAY", "9"); V.sync()
    a = _open("maker_line"); assert len(a) == 2, a
    t = a[0]["text"]
    assert len(t) <= 400 and "Silence is fine" in t and "would end on your answer to" in t and "My line" in t, (len(t), t)
    core.store().update("Owner_Verdicts", "ref", "SHW10", {"maker_line": "I would keep it for one day, then beg for gravity back."}); V.sync()
    assert [r["episode_id"] for r in _open("maker_line")] == ["SHW11"], _open("maker_line")      # his line is on record: its card left
    core.store().update("Ladder", "id", "SHW11", {"state": "USED"}); V.sync()
    assert _open("maker_line") == [] and len(_all("maker_line")) == 2                            # its long video is planned: its card left


# ------------------------------------------------------------------ W12: a stall reaches him once; a video in the making is in the making
def test_w12_producing_holds_a_resume_an_approval_wait_a_qc_hold_and_a_failed_row_waiting_for_its_retry():
    from whatifs.org import memos as M
    st = core.store(); now = core.now_utc()
    assert {"RESUMING", "AWAITING_APPROVAL", "HOLD_QC"} <= set(M.PRODUCING)
    st.append("Episodes", [{"episode_id": "EPF1", "status": "FAILED", "slot_et": (now - dt.timedelta(hours=2)).strftime(Z), "notes": "attempts=1", "yt_id": ""}])
    assert M._in_production(st, now)                                                  # it waits for its second try
    st.update("Episodes", "episode_id", "EPF1", {"notes": "attempts=2"}); assert not M._in_production(st, now)      # both tries spent
    st.update("Episodes", "episode_id", "EPF1", {"notes": "attempts=1"}); assert not M._in_production(st, now + dt.timedelta(hours=5))      # its slot is 6 hours past


def test_w12_a_stall_reaches_him_once_and_leaves_when_a_video_is_in_the_making(setting):
    from whatifs.org import memos as M
    setting("TWO_SCREENS_ON", "TRUE")                                                           # as shipped: the stall is an alarm, with its Seen button
    from whatifs.manage import next_slots; now = next_slots(1, after=core.now_utc() - dt.timedelta(days=8))[0] + dt.timedelta(hours=1)      # an hour after a slot: a week's slots move by hours, so at some hours of a slot's day none lies in the last seven days
    st = core.store(); old = (now - dt.timedelta(days=12)).strftime(Z)
    st.append("Episodes", [{"episode_id": "EPOLD", "status": "LIVE", "yt_id": "y1", "slot_et": old, "updated": old}])
    assert M.stall(st, now)
    for h in (1, 30, 24 * 9): assert M.stall(st, now + dt.timedelta(hours=h)) == ""         # the same stall: never a second message, however many slots it misses
    c = _all("pipeline_stop"); assert len(c) == 1 and "No long video was made in 7 days" in c[0]["text"] and "closes by itself" in c[0]["text"], c
    assert re.search(r"due on \w{3} \d+ \w{3}, \d+:\d\d [ap]m", c[0]["text"]), c[0]["text"]
    bt = [b[0] for b in json.loads(c[0].get("buttons") or "[]")]; ph = NT.phone(c[0], "")                 # W2: its one button is said on the phone's lines
    assert bt == ["Seen"] and NT.says_button(ph, bt) and "Seen closes it now" in ph, (bt, ph)
    st.append("Episodes", [{"episode_id": "EPNEW", "status": "PLANNING", "slot_et": (now + dt.timedelta(days=1)).strftime(Z)}])
    assert M.stall(st, now + dt.timedelta(days=10)) == "" and _open("pipeline_stop") == [], _all("pipeline_stop")      # a video in the making: it left by itself
    import inspect; assert 'rep["stall"] = stall(st, now)' in inspect.getsource(M.watchdog)
