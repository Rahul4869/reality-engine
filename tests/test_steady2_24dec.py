"""THE STEADY RECIPE, what runs outside the story road (24 Dec 2026; STEADY_AUDIT_24DEC.md and READ_69.md): one voice, today's price, a pause that is one, a film nobody takes, whose channel. One section a change.
Offline: FAL_KEY is a dummy, nothing is bought, nobody is asked."""
import datetime as dt, json, re
import pytest, time_machine
from whatifs import core, eleven as EL, looks as LK, manage as MG, notify as NT, publish as PUB, release as REL, shorts2 as SH, voice as VO
from tests.test_lasting_voices_22dec import ID, asked, buttons, cards, cell, seller      # noqa: F401 - fixture
from tests.test_tools_v_eleven import rows, script, voice_of
from tests.test_years_24dec import live, plain      # noqa: F401 - fixture
from tests.channel_mark import mark_our_channel

T0 = dt.datetime(2026, 12, 29, 6, tzinfo=dt.timezone.utc)
H, D = dt.timedelta(hours=1), dt.timedelta(days=1)
def at(t): return time_machine.travel(t, tick=False)


# ------------------------------------------------------------------ 1. one voice: the model is pinned, a refused voice is waited for, after 12 hours the next one stays
def tries(tmp_path, hours, ep="SHW1"):
    """The same Short voiced at these hours after T0, each in a job of its own: who spoke it, or None = it waits."""
    out = []
    for h in hours:
        EL._GONE.clear()
        with at(T0 + h * H):
            try: out.append(voice_of(script("A"), ep, tmp_path / f"h{h}")["timeline"]["eleven_voices"]["NARRATOR"])
            except VO.NewVoiceOnce: out.append(None)
    return out

def test_1_a_refused_voice_is_waited_for_twelve_hours_and_then_the_next_one_stays(seller, tmp_path):
    seller["no"] = {ID["Darian"]}; hours = [0]
    for h in SH.VOICE_WAIT_H: hours += [hours[-1] + h] if hours[-1] < EL.REFUSED_H else []
    assert hours == [0, 1, 4, 12] and EL.REFUSED_H == 12      # the third wait ends with the 12 hours
    assert tries(tmp_path, hours[:-1]) == [None] * (len(hours) - 1) and asked(seller) == [ID["Darian"]] * (len(hours) - 1) and not cards() and cell("SHORT_VOICE_D") in (None, "voice_el_v4|Darian")
    assert tries(tmp_path, hours[-1:]) == ["Sawyer"] and cell("SHORT_VOICE_D") == "voice_el_v4|Sawyer"
    c, = cards(); plain(c["text"]); assert "did not take Darian, the voice of your Shorts, for 12 hours" in c["text"] and "from now on Sawyer speaks for your Shorts" in c["text"] and buttons(c) == ["Keep Sawyer", "Use Eldrin"]
    seller["no"] = set(); seller["seen"].clear()                                          # Darian is back: nothing jumps back by itself
    assert tries(tmp_path, [hours[-1] + 40], "SHW2") == ["Sawyer"] and asked(seller) == [ID["Sawyer"]] and len(cards()) == 1

def test_1_one_passing_error_starts_nothing_that_lasts(seller, tmp_path):
    seller.update(no={ID["Darian"]}, says="fal result 422: unprocessable (fake)"); assert tries(tmp_path, [0]) == [None] and "Darian" in cell("SHORT_VOICE_OUT")
    seller["no"] = set(); assert tries(tmp_path, [1]) == ["Darian"] and cell("SHORT_VOICE_OUT") == ""      # a success clears it
    seller["no"] = {ID["Darian"]}; assert tries(tmp_path, [80, 81], "SHW3") == [None, None]      # another one days later begins at its own first hour
    assert tries(tmp_path, [81 + 24 * 6], "SHW4") == [None] and not cards()               # and so does one after a long pause: six days in which nobody asked are not six days of refusing

def test_1_a_figure_s_voice_is_waited_for_too_and_its_place_is_taken_for_good(seller, tmp_path):
    from whatifs import storyshort as ST, storysound as SS, storyvoice as SV
    from tests.test_story_voice import first
    she = SS.CAST["SHE"]; near = EL.CLOSEST[she]; seller["no"] = {EL._voice_id(she)}
    def go(h, ep):
        EL._GONE.clear()
        with at(T0 + h * H): return SV.speak(first(), ep, str(tmp_path / f"{ep}{h}"))["timeline"]["eleven_voices"]
    for h in (0, 5, 11):
        with pytest.raises(VO.NewVoiceOnce): go(h, "SHW5")
    assert not cards(); v = go(13, "SHW5"); assert v["SHE"] == near and v["NARRATOR"] == "Darian" and len(cards()) == 1 and f"from now on {near} speaks for a figure in your story Shorts" in cards()[0]["text"]
    seller["no"] = set(); seller["seen"].clear(); assert go(120, "SHW6")["SHE"] == near and EL._voice_id(she) not in asked(seller) and cell("SHORT_VOICE_D") in (None, "voice_el_v4|Darian")

def test_1_the_ear_s_second_take_waits_for_nobody_and_moves_no_cell(seller, tmp_path):
    seller["no"] = {ID["Sawyer"]}
    with at(T0), EL.forcing("eleven", "v4", "Sawyer"), pytest.raises(VO.NewVoiceOnce): voice_of(script("A"), "SHW7", tmp_path)
    with at(T0 + 5 * H), EL.forcing("eleven", "v4", "Sawyer"), pytest.raises(VO.NewVoiceOnce): voice_of(script("A"), "SHW7", tmp_path)
    EL._GONE.clear()
    with at(T0 + 13 * H), EL.forcing("eleven", "v4", "Sawyer"): voice_of(script("A"), "SHW7", tmp_path)
    assert cell("SHORT_VOICE_D") in (None, "voice_el_v4|Darian")                          # the cell names another voice than the refused one: it stays

def test_1_a_newer_version_on_the_seller_s_list_never_speaks_and_is_told_once(monkeypatch, setting):
    from whatifs import scout as SC
    ids = [("elevenlabs/tts/eleven-v3", "active"), ("elevenlabs/tts/eleven-v4", "active"), ("elevenlabs/tts/eleven-v5", "active"), ("elevenlabs/tts/eleven-v6", "deprecated"), ("elevenlabs/tts/eleven-v5-turbo", "active")]
    asked_ = []; monkeypatch.setattr(SC, "_get", lambda url, params=None, headers=None: asked_.append(url) or {"models": [{"endpoint_id": i, "metadata": {"status": s}} for i, s in ids]})
    monkeypatch.setattr(EL, "FAKE", False); monkeypatch.setenv("FAL_KEY", "made-up")
    assert EL.model_id() == "elevenlabs/tts/eleven-v4" and EL.model_id("turbo") == "elevenlabs/tts/eleven-v4-turbo" and asked_ == []      # no list is asked before a voice speaks
    said = lambda: [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key")).startswith("newer_voice|")]
    EL.newer(); EL.newer(); r, = said(); plain(r["text"]); assert "version 5" in r["text"] and "nothing changes" in r["text"].lower() and EL.model_id() == "elevenlabs/tts/eleven-v4"
    core.store().replace("Owner_Actions", [dict(x, status="EXPIRED") for x in core.store().rows("Owner_Actions")]); EL.newer(); assert len(said()) == 1      # once for each version, read or not
    ids.append(("elevenlabs/tts/eleven-v7", "active")); EL.newer(); assert len(said()) == 2


# ------------------------------------------------------------------ 2. today's price: the seller's own list, once a day, before the next film is counted
HEYGEN, VOICE = "heygen/heygen-video/image-to-video", "elevenlabs/tts/eleven-v4"

@pytest.fixture
def fal(monkeypatch, setting):
    """fal's price list as a dict the test turns: {model: (price, unit)}; a price that is an error is raised."""
    from whatifs import scout as SC
    p = {HEYGEN: (0.035, "second"), "minimax/h3-max-turbo/image-to-video": (0.05, "second"), VOICE: (0.08, "1000 characters"),
         "elevenlabs/tts/eleven-v4-turbo": (0.04, "1000 characters")}      # try/last86-29dec, the second base: the turbo voice is bought too, so its price is read
    def prices(ids):
        for i in ids:
            if isinstance(p.get(i, (None,))[0], Exception): raise p[i][0]
        return {i: {"endpoint_id": i, "unit_price": p[i][0], "unit": p[i][1], "currency": "USD"} for i in ids if i in p}
    monkeypatch.setattr(SC, "fal_prices", prices); monkeypatch.setenv("FAL_KEY", "made-up"); return p

def day(k):
    from whatifs import scout as SC
    with at(T0 + k * D): SC.prices()

def price_cards(): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == "scout_price"]

def test_2_a_clip_listed_at_twice_its_base_is_counted_and_booked_at_twice(fal, monkeypatch, tmp_path, setting):
    from whatifs import costguard as CG, governor as G, sellers as SL
    from tests.test_s1d_sellers import _answer, _paid_road, _png, _rows
    for k, v in (("STORY_ON", "FALSE"), ("SHORT_SHARE_D", "100"), ("SHORT_SHARE_A", "0"), ("SHORT_SHARE_B", "0"), ("SHORT_SHARE_C", "0"), ("BUDGET_FLOOR_INR", "20000"), ("BUDGET_CEILING_INR", "20000"), ("PAUSED", "FALSE")): setting(k, v)
    line = lambda: next(l for l in CG.lines("short", fmt="D", seconds=60, shots=[{"i": 0, "type": "kling", "src": "picture", "start": 0.0, "end": 5.0}]) if l["key"] == "hero_clips")["unit_inr"]
    def fits():
        with at(T0 + D): getattr(G, "_SHARE", {}).clear(); G._YMEMO.clear(); return G.split()["more"]
    day(0); one, n, v = line(), fits(), EL.usd_1k(VOICE); assert LK.clip_usd() == SL.usd("clip_heygen_768_5s") == 0.175
    fal[HEYGEN] = (0.07, "second"); fal[VOICE] = (0.16, "1000 characters"); day(1)
    assert LK.clip_usd() == SL.usd("clip_heygen_768_5s") == pytest.approx(0.35) and line() == pytest.approx(2 * one, rel=1e-3) and fits() < n and EL.usd_1k(VOICE) == pytest.approx(2 * v) == pytest.approx(0.16)
    start = str(tmp_path / "f.png"); open(start, "wb").write(_png()); u = core.S("USD_INR", float)
    _paid_road(monkeypatch, _answer("paid", usd=0.175, data=b"clip")); SL.buy("clip_heygen_768_5s", "she runs", "SHP1", str(tmp_path / "c.mp4"), start=start)
    _paid_road(monkeypatch, _answer("unsettled"))
    with pytest.raises(SL.Unsettled): SL.buy("clip_heygen_768_5s", "she runs", "SHP2", str(tmp_path / "d.mp4"), start=start)
    assert [round(float(_rows(e)[0]["inr"]) / u, 3) for e in ("SHP1", "SHP2")] == [0.35, 0.35]
    voice_of(script("A"), "SHP3", tmp_path); r, = rows("eleven_tts"); assert float(r["inr"]) == pytest.approx(int(r["units"]) / 1000 * 0.16 * u, abs=0.01)
    fal[HEYGEN] = (0.0175, "second"); day(2); assert LK.clip_usd() == pytest.approx(0.35); day(3); assert LK.clip_usd() == pytest.approx(0.0875)      # down is taken too, against the first listing seen, once a second day says so (25 Dec 2026)

def test_2_he_is_told_once_a_change_above_fifteen_percent(fal):
    day(0); fal[HEYGEN] = (0.039, "second"); day(1); assert not price_cards() and LK.clip_usd() == pytest.approx(0.195)      # 11 percent: counted, not said
    fal[HEYGEN] = (0.042, "second"); day(2); day(3); c, = price_cards(); plain(c["text"]); assert "20 percent more" in c["text"] and "HeyGen" in c["text"]      # with the step before it is 20
    core.store().replace("Owner_Actions", [dict(r, status="EXPIRED") for r in core.store().rows("Owner_Actions")]); day(4); assert len(price_cards()) == 1
    fal[HEYGEN] = (0.021, "second"); day(5); day(6); assert "50 percent less" in price_cards()[-1]["text"]; plain(price_cards()[-1]["text"])

@pytest.mark.parametrize("bad", [(0, "second"), (-1, "second"), (0.2, "second"), (0.005, "second"), (float("nan"), "second"), (0.035, "video")])
def test_2_a_nonsense_listing_is_not_taken_over_and_is_told(fal, bad):
    day(0); fal[HEYGEN] = bad; day(1); day(2); assert LK.clip_usd() == 0.175
    c, = price_cards(); plain(c["text"]); assert "cannot be right" in c["text"] and "HeyGen" in c["text"]
    fal[HEYGEN] = (0.042, "second"); day(3); assert LK.clip_usd() == pytest.approx(0.21)

def test_2_an_unreadable_list_changes_nothing_and_is_said_in_the_log(fal):
    day(0); fal[HEYGEN] = (0.07, "second"); day(1); fal[HEYGEN] = (RuntimeError("503 (fake)"), ""); fal[VOICE] = (0.1, "1000 characters"); day(2); core.flush_log()
    assert LK.clip_usd() == pytest.approx(0.35) and EL.usd_1k(VOICE) == pytest.approx(0.1)      # one model that cannot be read hides no other
    assert any("price list" in r["message"] and "503" in r["message"] for r in core.store().rows("Run_Log")) and len(price_cards()) == 2
    core.set_setting("PRICES_LISTED", "broken"); assert LK.clip_usd() == 0.175; day(3); assert json.loads(core.S("PRICES_LISTED"))["day"] == "2027-01-01"

def test_2_the_weekly_look_at_the_clip_market_does_not_tell_the_same_change_in_other_words(fal, monkeypatch, setting):
    """Its card says "the estimates keep the price": untrue for a clip whose price is followed every day."""
    from whatifs import clips as CL
    setting("CLIP_VALUE_ON", "TRUE"); other = next(r["id"] for r in CL.table() if r["id"] not in fal); monkeypatch.setattr(CL, "refresh", lambda *a, **k: [dict(r, stale="fal's listing moved its base price") if r["id"] in (HEYGEN, other) else r for r in (k.get("rows") or CL.table())])
    day(0); CL.review(); c, = [r for r in core.store().rows("Owner_Actions") if r["kind"] == "clip_price"]; assert other in c["dedupe_key"]

def test_2_every_maker_a_short_buys_from_is_read(fal):
    from whatifs import scout as SC, storypics as SP
    assert SC.STAND_INS == SP.StandIn.CLIPS and set(SC._bought()) == set(fal)

def test_2_the_tick_reads_it_once_a_day_before_it_starts_a_short(live, fal, setting, monkeypatch):
    from whatifs import builds as BLD, scout as SC
    did = []; real = SC.fal_prices; monkeypatch.setattr(SC, "fal_prices", lambda ids: did.append("list") or real(ids)); monkeypatch.setattr(SH, "due", lambda *a, **k: did.append("due") or False)
    for t in (T0, T0 + 2 * H):
        with at(t): MG.tick()
    assert did.index("list") < did.index("due") and did.count("list") == 4 and "due" in did[did.index("due") + 1:]

def test_2_the_story_road_counts_and_holds_its_clips_at_today_s_price(fal, setting):
    from whatifs import costguard as CG, governor as G, storypics as SP, storyrun as STR
    if not all("usd" in f.__code__.co_names for f in (STR.lines, SP.StandIn._price)): pytest.skip("the desk's own two lines (sellers.usd in storyrun.lines and in storypics.StandIn._price) are not in yet")
    for k, v in (("STORY_ON", "TRUE"), ("FREE_MOTION_ON", "FALSE"), ("SHORT_SHARE_D", "100"), ("SHORT_SHARE_A", "0"), ("SHORT_SHARE_B", "0"), ("SHORT_SHARE_C", "0"), ("BUDGET_FLOOR_INR", "20000"), ("BUDGET_CEILING_INR", "20000"), ("PAUSED", "FALSE")): setting(k, v)
    def now():
        with at(T0 + D):
            getattr(G, "_SHARE", {}).clear(); G._YMEMO.clear(); by = SP.StandIn("SHP4", "x")
            return next(l for l in CG.lines("short", fmt="D") if l["key"] == "hero_clips")["unit_inr"], by._price("clip_heygen_768_5s"), by._price("pic_google"), G.split()["more"]
    day(0); a = now(); fal[HEYGEN] = (0.07, "second"); day(1); b = now()
    assert b[0] == pytest.approx(2 * a[0], rel=1e-3) and b[1] == pytest.approx(2 * a[1]) and b[2] == a[2] and b[3] < a[3], (a, b)


# ------------------------------------------------------------------ 3. in a pause no card and no screen names an hour at which something goes public
CLOCK = re.compile(r"\d{1,2}:\d\d [ap]m")

def of(key): return [r for r in core.store().rows("Owner_Actions") if r["dedupe_key"] == key]

def screens(r):
    """Every place he reads the card in: its row, the dashboard's two lists, WhatsApp's list and its message, the e-mail."""
    from whatifs import dash as DS, plain as PL, wa as WA
    need = DS._need_row(r); docket = next((c for c in DS._docket() if c["id"] == r["id"]), {})
    said = [r["text"], json.dumps(need), json.dumps(docket), json.dumps(PL.words(r)), " ".join(WA._decision(r)), NT._email_body(r), WA.send_card(r["id"])]
    return " ## ".join(said), need["due"], docket.get("default_at")

@pytest.mark.parametrize("before", [True, False])
def test_3_in_a_pause_no_screen_names_the_hour_a_short_goes_public(live, setting, before):
    from whatifs import touches as TO
    with at(T0):
        setting("PAUSED", "FALSE" if before else "TRUE"); TO.eye_card("SHP5", "t", 24, " Watch: https://x", fmt="D")
        if before:
            t, due, _ = screens(of("special|SHP5")[0]); assert "It goes public Wed 30 Dec, 11:30 am (India time) unless" in t and due      # not paused: the hour, as ever
            setting("PAUSED", "TRUE")
        assert MG.tick() == {"action": "paused"}; c, = of("special|SHP5"); t, due, at_ = screens(c)
        assert not CLOCK.search(t) and not due and not at_ and "It goes public after your Resume unless you tap Don't publish." in c["text"], t; plain(c["text"].split(" Watch:")[0])
        assert core.parse_iso(c["expires_at"]) == T0 + D                                              # its clock runs on: the Resume decides as before
        setting("PAUSED", "FALSE"); assert screens(c)[1]

def test_3_a_long_video_s_cards_name_no_hour_in_a_pause_and_a_warning_keeps_its_own(live, setting):
    slot = core.iso(T0 + 2 * D); h = NT.his_time(slot)
    with at(T0):
        for i, x in enumerate((f"'T' goes public on {h}. Optional before that.", f"T was approved by your silence and goes public at {h}. Watch it.", f"T: its own slot, {h}, was given to another video, so it goes public at the next free slot, {h}.", f"approved from {h} on - at the pipeline's next run - and goes public on its slot, {h}. Until the slot", f"Goes live {h}. To stop it")):
            NT.send("creative_review", x, [("Approve", "APPROVE E1")], tier="now", default="approved by your silence", expires_h=20, dedupe_key=f"t{i}")
        NT.send("uploads_private", f"If it is there, it goes public by itself at {h} unless it is looked at.", dedupe_key="w")
        setting("PAUSED", "TRUE"); MG.tick()
        for i in range(5): t = of(f"t{i}")[0]["text"]; assert re.search(r"[Gg]oes (public|live) after your Resume", t) and h not in t.split("after your Resume")[1], t
        assert h in of("w")[0]["text"]                                                             # YouTube's own schedule asks nobody's pause: that hour is true


# ------------------------------------------------------------------ 4. two finished films that YouTube does not take: one card after a day, gone once they are out
def waits(n, t, i0=0):
    core.store().append(REL.TAB, [{"ts": core.iso(t), "id": f"SHW{i0 + i}", "platform": "youtube", "kind": "short", "native_id": "", "state": REL.RETRY, "sent": "{}", "got": "{}", "receipts": "{}", "tries": 0,
                                   "note": "waiting: YouTube takes no more uploads from this channel for now"} for i in range(n)])

def stops(): return [r for r in core.store().rows("Owner_Actions") if str(r["dedupe_key"]).startswith("pipeline_stop|films_wait")]

def test_4_two_films_that_wait_a_day_for_youtube_are_told_once_and_the_card_leaves_by_itself(live):
    mark_our_channel(); waits(1, T0 - 3 * D); waits(1, T0, 1)
    def tick(h):
        with at(T0 + h * H): MG.tick()
    tick(1); tick(23); assert REL.no_way_up(T0 + 23 * H) and not stops()                               # the second has waited for less than a day
    tick(25); tick(26); tick(60); c, = stops(); plain(c["text"]); assert c["status"] == "OPEN" and "2 finished Shorts" in c["text"] and "No new Short is made" in c["text"] and str(c["count"]) == "1"
    core.store().update_where(REL.TAB, {"id": "SHW0"}, {"state": REL.DONE, "native_id": "abc"}); tick(61); c, = stops(); assert c["status"] == "ANSWERED" and c["answer"].startswith("done: ")
    waits(1, T0 + 62 * H, 2); tick(80); assert len(stops()) == 1; tick(87); assert len(stops()) == 2      # another stop, another day

def test_4_a_card_he_has_seen_is_not_sent_again_and_one_that_already_says_why_is_enough(live):
    mark_our_channel(); waits(2, T0)
    with at(T0 + 25 * H):
        n = NT.send("pipeline_stop", "The YouTube sign-in opens another channel than ours.", dedupe_key="pipeline_stop|wrong_channel"); MG.tick(); assert not stops()
        NT.answer(n, "SEEN"); MG.tick(); c, = stops(); NT.answer(c["id"], "SEEN")
    with at(T0 + 40 * H): MG.tick(); assert len(stops()) == 1


# ------------------------------------------------------------------ 5. in a pause no comment, title or picture of an old long video is changed (the daily learning job runs on)
def test_5_the_learning_job_writes_no_title_and_no_picture_in_a_pause_and_does_it_after(monkeypatch, setting, tmp_path):
    from tests.test_v12_launch import _db_ep, _db_hist, _db_rec
    from tests.test_v85 import _fakes
    setting("ANTI_MYTH_ON", "TRUE"); setting("PAUSED", "TRUE"); now = core.now_utc(); calls = _fakes(monkeypatch, 170 * 20, tmp_path); _db_hist(3, 168.0); _db_ep("EPS1", 170)
    _db_ep("EPS2", 200, json.dumps({"views": 170 * 20, "src": "views", "age_h": 170.0, "pace": 5.0, "at": core.iso(now - 30 * H), "action": "swapped title", "var": "title", "pred": "pace up"}))
    assert MG.pkg_rescue(now) == [] and calls == {"title": [], "thumb": []}
    assert not next(r for r in core.store().rows("Episodes") if r["episode_id"] == "EPS1")["pkg_check"] and "after" not in _db_rec("EPS2")      # its one check is not used up
    setting("PAUSED", "FALSE"); assert sorted(MG.pkg_rescue(now)) == [("EPS1", "swapped title"), ("EPS2", "judged: unclear")] and calls["title"] == ["Title B"] and len(calls["thumb"]) == 1

def test_5_it_posts_no_comment_and_no_answer_in_a_pause_and_does_it_after(monkeypatch, setting):
    from whatifs import community as CM, publish as PUB
    said = []; monkeypatch.setattr(PUB, "yt_comment", lambda vid, t: said.append(vid) or "c1"); monkeypatch.setattr(PUB, "yt_reply", lambda cid, t: said.append(cid) or True)
    monkeypatch.setattr(CM, "fetch_comments", lambda vid: [{"id": "k1", "author": "@viewer", "text": "I predict that the fish survive", "published": core.iso()}]); monkeypatch.setattr(CM, "triage", lambda t: "prediction")
    e = {"episode_id": "EPS3", "yt_id": "vS3", "title": "t"}; setting("COMMENT_REPLY_MODE", "auto"); setting("PAUSED", "TRUE")
    assert CM.post_jury_comment(e, {}) is False and not [r for r in core.store().rows("Comment_Queue") if r["kind"] == "jury_comment"]      # no row: it is still owed
    CM.process_comments(e, {}); assert said == [] and [r["status"] for r in core.store().rows("Comment_Queue")] == ["QUEUED"]
    setting("PAUSED", "FALSE"); assert CM.post_jury_comment(e, {}) == "c1" and said == ["vS3"]


# ------------------------------------------------------------------ 6. whose channel: only the one whose id was written down beforehand is ever marked as ours
MARK, OURS = "YT_CHANNEL_MARK", "YT_CHANNEL_OURS"

def opens(monkeypatch, channel, name, old="UC-old"): monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"channel": channel, "channel_old": old, "channel_name": name})

def setup_row(): return next(r for r in core.store().rows("Setup_Status") if r["step"] == "youtube_channel")

@pytest.mark.parametrize("ours", ["UC-two", ""])
def test_6_a_third_channel_s_key_is_never_marked_as_ours_and_the_card_names_it(live, monkeypatch, tmp_path, setting, ours):
    from whatifs import drift as DR
    from tests.test_second_channel_key import _film, _went_up
    monkeypatch.setenv("G_REFRESH_YT", "new"); setting(OURS, ours); opens(monkeypatch, "UC-three", "My cooking")
    assert PUB.mark_channel() and core.S(MARK) == "" and setup_row()["status"] == "\u274c"
    with pytest.raises(DR.QuotaHeld): _went_up(monkeypatch, _film(tmp_path))
    c, = [r for r in NT.open_rows() if r["kind"] == "pipeline_stop"]
    for t in ([c["text"]] if ours else []) + [setup_row()["detail"]]: assert "'My cooking'" in t and "UC-three" in t; plain(t.replace(OURS, ""))
    if not ours: assert c["text"] == PUB.UNMARKED["unnamed"]; plain(c["text"])      # no channel named: the hold is said, nothing is asked
    assert ("not our channel" in c["text"]) == bool(ours) and core.S(MARK) == ""
    setting(OURS, "UC-two"); opens(monkeypatch, "UC-two", "Our films"); assert _went_up(monkeypatch, _film(tmp_path)) == ["FAKE_film.mp4"] and core.S(MARK)      # the right key: marked by the first film itself, as before
    assert setup_row()["status"] == "\u2705" and "'Our films'" in setup_row()["detail"] and not [r for r in NT.open_rows() if r["kind"] == "pipeline_stop"]      # ... and the card leaves by itself
    opens(monkeypatch, "UC-three", "My cooking")
    with pytest.raises(PUB.WrongChannel): _went_up(monkeypatch, _film(tmp_path))
    c, = [r for r in NT.open_rows() if r["kind"] == "pipeline_stop"]; assert "'My cooking'" in c["text"]; plain(c["text"].replace(OURS, "").replace(MARK, ""))

def test_6_setup_itself_tells_him_which_channel_the_new_key_opens(live, monkeypatch):
    monkeypatch.setenv("G_REFRESH_YT", "new"); opens(monkeypatch, "UC-three", "My cooking"); MG.setup(); assert core.S(MARK) == ""
    c, = [r for r in NT.open_rows() if r["dedupe_key"] == "pipeline_stop|channel_unnamed"]; assert c["text"] == PUB.UNMARKED["unnamed"] and "'My cooking'" in setup_row()["detail"]

def test_6_the_name_is_read_from_youtube_and_never_logged(monkeypatch):
    from tests.test_second_channel_key import _A
    lines = []; monkeypatch.setattr(PUB, "log", lambda t, *a, **k: lines.append(t)); monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {})
    monkeypatch.setattr(PUB.requests, "get", lambda url, **k: _A({"items": [{"id": "UC-x", "snippet": {"title": "My cooking"}}]})); assert PUB.channel_who() == "the channel 'My cooking' (its id: UC-x)"
    monkeypatch.setattr(PUB.requests, "get", lambda url, **k: _A({}, 500)); assert "did not say" in PUB.channel_who() and not any("cooking" in x or "UC-x" in x for x in lines)
