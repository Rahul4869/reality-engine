"""FACE2 (his face, second list; NOTES/LIVE_AUDIT/FACE2_BRIEF.md, 11 Dec 2026): nothing stale, nothing wrong, nothing log-like on his dashboard and
his cards. One test (or more) per find of COMPANY_AUDIT_F.md, each run through the real code path, each red before its mend."""
import datetime as dt, json
from whatifs import core, notify as NT, dash as DS


def _row(aid, kind, text, created, key=None, buttons=(), **kw):
    """One Owner_Actions row planted as notify.send writes it (status OPEN)."""
    r = {"id": aid, "created": created, "tier": "week", "kind": kind, "episode_id": kw.pop("episode_id", ""), "text": text,
         "buttons": json.dumps([list(b) for b in buttons]), "default_action": "", "expires_at": "", "status": "OPEN", "answered_at": "", "answer": "",
         "channel": "", "delivered_at": "", "dedupe_key": key or f"{kind}|{aid}", "urgent": ""}
    r.update(kw); core.store().append("Owner_Actions", [r]); return r

def _open(kind=None):
    return [r for r in NT.open_rows() if kind is None or r.get("kind") == kind]


# ------------------------------------------------------------------ F2: a recharge closes its top-up reminders; the morning message names the newest
def test_f2_a_recharge_closes_its_topup_reminders_and_the_morning_names_the_newest(setting):
    from whatifs import digests as DG
    setting("TWO_SCREENS_ON", "TRUE"); setting("FAL_FUNDED_USD", "10")
    _row("T1", "topup", "Top-up reminder. fal runs out in about 9 days - recharge by 15 Dec.", "2026-12-01T03:00:00Z", "topup|2026-12-01")
    _row("T2", "topup", "Top-up reminder. fal runs out in about 2 days - recharge by 13 Dec.", "2026-12-10T03:00:00Z", "topup|2026-12-10")
    _row("T3", "topup", "Top-up reminder. Claude runs out in about 4 days - recharge by 15 Dec.", "2026-12-09T03:00:00Z", "topup|2026-12-09")
    head = DG.head("daily")
    assert "about 2 days" in head and "about 9 days" not in head and "Claude runs out" not in head, head      # the newest top-up line only, never the oldest
    assert DS.funded("fal", "20")[0]
    assert [r["id"] for r in _open("topup")] == ["T3"], _open("topup")                                        # fal's reminders closed; Claude's still stands
    assert {r["id"]: r["answer"] for r in core.store().rows("Owner_Actions") if r["id"] in ("T1", "T2")} == {"T1": "done: you recorded a fal recharge", "T2": "done: you recorded a fal recharge"}
    assert "fal runs out" not in DG.head("daily")


# ------------------------------------------------------------------ F3: Resume resumes every pause (the timed one too); WhatsApp's menu shows the true state
def test_f3_resume_ends_a_timed_pause_and_whatsapp_offers_resume_during_it(monkeypatch, setting):
    from whatifs import manage as MG, wa as WA
    later = (core.now_utc() + dt.timedelta(days=6)).strftime("%Y-%m-%dT%H:%M:%SZ")
    setting("PAUSED", "FALSE"); setting("PAUSED_UNTIL", later); assert MG.paused()                                  # his "Pause 7 days"
    said = []
    monkeypatch.setattr(WA, "send_buttons", lambda text, pairs, kind=None, now=None: said.append(pairs) or "wamid.b")
    monkeypatch.setattr(WA, "send_image", lambda path, caption="": "")
    WA.send_section("today"); assert ("Resume", "RESUME") in said[-1], said                                          # the menu tells the truth: paused
    assert DS.route("RESUME") == (True, "resumed") and not MG.paused() and not core.S("PAUSED_UNTIL"), core.S("PAUSED_UNTIL")
    WA.send_section("today"); assert ("Pause", "PAUSE") in said[-1], said
    assert DS.route("PAUSE") == (True, "paused") and MG.paused()                                                     # Pause is as before


# ------------------------------------------------------------------ F4: only films that are really public count as released (Recent, Best video, the word beside them)
def test_f4_only_public_films_are_recent_or_best(setting, monkeypatch):
    fixed = dt.datetime(2026, 12, 15, 12, 0, tzinfo=dt.timezone.utc)      # REVIEW1 B13: the clock is fixed mid-month, so the Best-video line runs on every day (it was skipped in a month's first 80 hours)
    monkeypatch.setattr(core, "now_utc", lambda: fixed); monkeypatch.setattr(DS, "now_utc", lambda: fixed)
    st = core.store(); now = core.now_utc(); past = lambda h: (now - dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    st.append("Episodes", [{"episode_id": "EPLIVE", "yt_id": "v1", "slot_et": past(80), "status": "LIVE", "title": "A Public One"},
                           {"episode_id": "EPKILL", "yt_id": "v2", "slot_et": past(70), "status": "KILLED", "title": "A Killed One"},
                           {"episode_id": "EPHELD", "yt_id": "v3", "slot_et": past(60), "status": "HELD_BY_OWNER", "title": "Taken Down"},
                           {"episode_id": "EPSTUCK", "yt_id": "v4", "slot_et": past(50), "status": "STUCK_PRIVATE", "title": "Stuck Private"},
                           {"episode_id": "EPWAIT", "yt_id": "v5", "slot_et": past(40), "status": "AWAITING_APPROVAL", "title": "Never Approved"}])
    st.append("Analytics", [{"episode_id": e, "views": v} for e, v in (("EPLIVE", "100"), ("EPKILL", "9000"), ("EPHELD", "8000"), ("EPSTUCK", "7000"), ("EPWAIT", "6000"))])
    st.append("Specials", [{"ts": past(5), "id": "SHPOST", "kind": "short", "title": "Posted Short", "yt_id": "s1", "status": "POSTED"},
                           {"ts": past(4), "id": "SHHELD", "kind": "short", "title": "Held Short", "yt_id": "s2", "status": "HELD"}])
    rec = DS._videos()["recent"]
    assert [r["id"] for r in rec] == ["SHPOST", "EPLIVE"], rec                                                       # a KILLED row with a yt_id is not released
    best = next(t for t in DS._channel()["tiles"] if t["id"] == "best")
    assert now.strftime("%Y-%m") == past(80)[:7] and (best["v"], best["title"]) == (100.0, "A Public One"), best   # never a film nobody can watch (REVIEW1 B13: no date guard)


# ------------------------------------------------------------------ F5: an alarm leaves when its cause is gone; the morning message never repeats it
def test_f5_the_success_point_closes_its_own_alarm_and_the_morning_stops_repeating_it(monkeypatch, setting):
    from whatifs import manage as MG, publish as PUB, hdgate as HD, digests as DG
    setting("TWO_SCREENS_ON", "TRUE"); setting("KIDS_GUARD_ON", "TRUE"); now = core.now_utc(); iso = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
    _row("A1", "uploads_private", "A video is stuck on Private. EP1 did not become public at its slot.", iso(now - dt.timedelta(days=2)), "uploads_private|EP1")
    _row("A2", "risk_lock", "The uploads are closed: YouTube rejected a video.", iso(now - dt.timedelta(days=2)), "risk_lock|v9")
    _row("A3", "uploads_private", "URGENT: YouTube is keeping uploads private again.", iso(now - dt.timedelta(days=2)), "uploads_private")
    _row("A4", "kids_flag", "YouTube marked a video as made for kids.", iso(now - dt.timedelta(days=2)), "kids|v1")
    assert DG.head("daily").count("ALARM open:") == 4
    core.store().append("Episodes", [{"episode_id": "EP1", "yt_id": "v1", "slot_et": iso(now - dt.timedelta(days=2)), "status": "STUCK_PRIVATE",
                                      "updated": iso(now - dt.timedelta(days=1)), "title": "Stuck One"}])
    monkeypatch.setattr(PUB, "yt_status", lambda vid: "public")
    MG.recover_stuck(core.store().rows("Episodes"))                                                                   # it became public late
    assert [r["id"] for r in _open()] == ["A2", "A3", "A4"], _open()
    assert DS.route("SET|upload_lock|false")[0] and core.S("UPLOAD_LOCK") == "off"                                     # his switch opens the uploads
    assert [r["id"] for r in _open()] == ["A4"], _open()
    reads = iter([{"kids": False, "ai": None, "privacy": "private"}, {"kids": False, "privacy": "public", "hd": True}])      # the money door (costguard) is not changed:
    monkeypatch.setattr(PUB, "yt_read", lambda vid: next(reads)); monkeypatch.setattr(PUB, "yt_set_privacy", lambda vid, p: True)      # THE door's own read closes it
    HD.go_public("v1", now)
    assert "A4" not in {r["id"] for r in _open()}, _open()                                                            # YouTube's own read: no longer made for kids
    assert "ALARM open" not in DG.head("daily")
    assert {r["id"]: r["answer"] for r in core.store().rows("Owner_Actions")}["A1"] == "done: the video is public now"


# ------------------------------------------------------------------ F6: "Done" on an expiry card is heard
def test_f6_done_on_an_expiry_card_tags_the_row_stops_the_urgent_card_and_moves_the_keys_line(setting):
    from whatifs import caretaker as CT
    setting("TWO_SCREENS_ON", "TRUE"); now = core.now_utc(); st = core.store()
    end = (DS._ist_today() + dt.timedelta(days=10)).isoformat()
    st.append("Expiry_Calendar", [{"item": "Relay key (GH_DISPATCH_TOKEN, Cloudflare)", "expires": end, "renew": "Regenerate it", "reminded": ""},
                                  {"item": "Google AI Pro (Jio)", "expires": (DS._ist_today() + dt.timedelta(days=440)).isoformat(), "renew": "Keep the plan", "reminded": ""}])      # always the later of the two (a fixed 13 March 2028 before: nearer than the last line's 300 days from 18 May 2027 on)
    assert DS._keys()["name"].startswith("Relay key")
    assert CT.expiry_check(now) == ["Relay key (GH_DISPATCH_TOKEN, Cloudflare):14"]
    card = _open("expiry")[0]
    assert NT.answer(card["id"], "RENEWED") == "noted: Relay key (GH_DISPATCH_TOKEN, Cloudflare) is renewed"
    row = next(r for r in st.rows("Expiry_Calendar") if r["item"].startswith("Relay key"))
    assert f"renewed:{end}" in row["reminded"].split(","), row                                                       # the row is tagged
    assert CT.expiry_check(now + dt.timedelta(days=8)) == [] and _open("expiry") == []                               # the urgent 3-day card does not come
    assert DS._keys()["name"] == "Google AI Pro (Jio)" and all(x["name"] != row["item"] for x in CT.expiring())          # the keys line shows the new state
    st.update("Expiry_Calendar", "item", row["item"], {"expires": (DS._ist_today() + dt.timedelta(days=300)).isoformat()})
    assert DS._keys()["name"].startswith("Relay key")                                                                # a new date typed: it is watched again


# ------------------------------------------------------------------ F8: a card with no answer to give never stays for ever (the 336 h rule of inform rows)
def test_f8_a_card_with_no_button_closes_after_336_hours(setting):
    setting("TWO_SCREENS_ON", "TRUE"); now = core.now_utc()
    aid = NT.send("watch_blind", "The dated-duties step could not run this time.", tier="week", dedupe_key="watch_blind|duties|f8")
    row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert NT.klass(row["kind"]) == NT.CARD and json.loads(row["buttons"]) == [] and row["expires_at"], row
    assert abs((core.parse_iso(row["expires_at"]) - now).total_seconds() - NT.INFORM_KEEP_H * 3600) < 120, row["expires_at"]
    NT.expire_defaults(now + dt.timedelta(hours=NT.INFORM_KEEP_H + 1))
    assert aid not in {r["id"] for r in NT.open_rows()}                                                              # closed by time, never for ever
    w = NT.send("org_stuck", "A department is stuck.", dedupe_key="org_stuck|f8|0")                                 # a WAITS card keeps no clock, as before
    assert next(r for r in core.store().rows("Owner_Actions") if r["id"] == w)["expires_at"] == ""


# ------------------------------------------------------------------ F9: no cover-pick card for a dead film; never two for one film
def test_f9_no_cover_pick_for_a_dead_film_and_one_card_a_film(setting):
    st = core.store(); now = core.now_utc(); slot = (now + dt.timedelta(hours=48)).strftime("%Y-%m-%dT%H:%M:%SZ")
    st.append("Episodes", [{"episode_id": e, "slot_et": slot, "status": s, "title": t, "yt_id": "y" + e}
                           for e, s, t in (("EPDROP", "DROPPED", "Dropped Film"), ("EPKILL", "KILLED", "Killed Film"), ("EPFAIL", "FAILED", "Failed Film"),
                                           ("EPOK", "SCHEDULED", "Good Film"))])
    pt = lambda ep, v, t, y: {"episode_id": ep, "yt_id": y, "variant": v, "title": t, "thumb_text": "", "status": "READY", "picked_by": ""}
    st.append("Packaging_Tests", [pt(ep, v, f"{ep} {v}", "y1") for ep in ("EPDROP", "EPKILL", "EPFAIL", "EPOK") for v in "ABC"]
              + [pt("EPOK", v, f"EPOK {v} again", "y2") for v in "ABC"])                                              # a re-upload wrote a second set
    picks = [c for c in DS._docket() if c["kind"] == "pick"]
    assert [c["id"] for c in picks] == ["pick-EPOK"], picks
    assert [o["label"] for o in picks[0]["options"]] == ["EPOK A again", "EPOK B again", "EPOK C again"], picks[0]["options"]


# ------------------------------------------------------------------ F10: health is judged on the newest run
def test_f10_one_old_error_does_not_keep_the_tile_red_after_good_runs(setting):
    from whatifs import caretaker as CT
    now = core.now_utc(); t = lambda h: (now - dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Run_Log", [{"ts": t(9), "job": "tick", "level": "INFO", "message": "a"}, {"ts": t(9), "job": "tick", "level": "ERROR", "message": "b"},
                                    {"ts": t(5), "job": "tick", "level": "INFO", "message": "c"}, {"ts": t(5), "job": "tick", "level": "INFO", "message": "d"},
                                    {"ts": t(6), "job": "learn", "level": "INFO", "message": "e"}, {"ts": t(1), "job": "learn", "level": "ERROR", "message": "f"},
                                    {"ts": t(1), "job": "learn", "level": "INFO", "message": "g"}])
    runs = {r["workflow"]: r["ok"] for r in CT.last_runs()}
    assert runs == {"tick": True, "learn": False}, runs                                                                # the newest run decides, both ways
    texts = [e["text"] for e in DS._events([])["rows"]]
    assert not any(x.startswith("The") and "check" in x and "had an error" in x for x in texts), texts


# ------------------------------------------------------------------ F11: "long videos this month" on his page counts made films only
def test_f11_the_dashboards_long_count_is_made_films_only_and_the_money_door_is_untouched(setting):
    from whatifs import governor as G
    now = core.now_utc(); slot = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Episodes", [{"episode_id": f"EP{i}", "slot_et": slot, "status": s} for i, s in
                                     enumerate(("LIVE", "SCHEDULED", "DROPPED", "VOICING", "HOLD_QC", "KILLED"))])
    assert DS._videos()["month"]["long"]["done"] == 2                                                                # LIVE and SCHEDULED are made; dropped, in progress, held are not
    assert G.long_videos_this_month(now) == 4                                                                        # the join (F11 mended, item 547): a dropped film frees its place; in-progress rows still count


# ------------------------------------------------------------------ F12: a card that names a time shows the time that holds now, after a pause moved it
def test_f12_after_the_pause_the_cards_name_the_new_time(monkeypatch, setting):
    from whatifs import manage as MG, publish as PUB, contract as CON
    setting("TWO_SCREENS_ON", "TRUE"); now = core.now_utc(); old = (now - dt.timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Episodes", [{"episode_id": "EPP", "yt_id": "vp", "slot_et": old, "status": "HELD", "title": "Paused Film"}])
    monkeypatch.setattr(PUB, "yt_schedule", lambda vid, at: True)
    _row("D1", "decided_post", f"Paused Film was approved by your silence and goes public at {CON._ist(old)}.", old, f"decided|EPP|{old}", episode_id="EPP")
    _row("S1", "scheduled", f"Video scheduled. Paused Film. Goes live {old} (UTC).", old, "scheduled|EPP", episode_id="EPP")
    _row("X1", "decided_post", f"Another film goes public at {CON._ist(old)}.", old, "decided|EPX|x", episode_id="EPX")
    MG.resume_held()
    new = next(e for e in core.store().rows("Episodes") if e["episode_id"] == "EPP")["slot_et"]
    assert new != old and core.parse_iso(new) > now
    text = {r["id"]: r["text"] for r in core.store().rows("Owner_Actions")}
    assert CON._ist(new) in text["D1"] and CON._ist(old) not in text["D1"], text["D1"]
    assert new in text["S1"] and old not in text["S1"], text["S1"]
    assert CON._ist(old) in text["X1"]                                                                               # another film's card is not touched


# ------------------------------------------------------------------ F13: no invented balance - a shipped default is never shown as money loaded
def test_f13_an_absent_funded_cell_shows_not_told_and_a_first_recharge_sets_the_amount(setting):
    assert core.DEFAULTS["FAL_FUNDED_USD"][0] == "10" and not any(r.get("key") == "FAL_FUNDED_USD" for r in core.store().rows("Settings"))
    rows = {r["id"]: r for r in DS._balance_rows()}
    for k, name in (("fal", "fal"), ("claude", "Claude")):
        assert (rows[k]["state"], rows[k]["v"]) == ("UNTRACKED", None), rows[k]                                       # never USD 10 or 25 nobody loaded
        assert rows[k]["note"].startswith(f"How much is loaded on {name} is not told yet.") and "I have recharged" in rows[k]["note"], rows[k]
    assert DS.funded("fal", "20") == (True, "fal: USD 20.00 counted") and core.S("FAL_FUNDED_USD", float) == 20.0      # set, not 10 + 20
    r = {x["id"]: x for x in DS._balance_rows()}["fal"]
    assert r["state"] != "UNTRACKED" and r["v"] == 20.0, r
    assert DS.funded("fal", "5")[0] and core.S("FAL_FUNDED_USD", float) == 5.0                                        # REVIEW1 A2: a later recharge SETS the balance the page shows too (was: adds, 25)


# ------------------------------------------------------------------ T1: a held film's card in plain words - no code name of a check, no raw evidence
def test_t1_a_held_films_card_names_its_checks_in_plain_words(setting):
    from whatifs import contract as CON
    setting("TWO_SCREENS_ON", "TRUE")
    core.store().append("Episodes", [{"episode_id": "EPT1", "title": "Rain That Falls Up", "status": "HOLD_QC"}])
    CON.owner_card("EPT1", "script", [("retention", "gap 41.2 s > REHOOK_MAX_GAP_SEC=30 at beat 7"), ("opening_footage", "KeyError('footage') archive id 1x9")])
    t = next(r for r in NT.open_rows() if r["kind"] == "contract_hold")["text"]
    assert t.startswith("Rain That Falls Up is held at the script check: nothing goes public. It did not pass: a fresh hook every few seconds"), t
    assert "that Short's own footage" in t and not any(w in t for w in ("retention", "opening_footage", "REHOOK", "KeyError", "41.2", "EPT1", "Failed:")), t
    assert any("retention: gap 41.2 s" in str(r.get("message")) for r in core._logbuf), core._logbuf                 # the evidence is kept for the repair, in the log


# ------------------------------------------------------------------ T2: no exception class name in what he reads
def test_t2_no_exception_class_name_reaches_his_page_or_his_alarm(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE")
    def boom(*a): raise KeyError("planted")
    assert DS._section(boom) == {"empty": "Not available right now."}
    NT.send("face2_probe", "Pick one.", [("A", "PICK_A"), ("B", "PICK_B")], default="A wins", expires_h=1, dedupe_key="face2_probe|t2")
    NT.register("face2_probe", on_default=boom)                                                                      # a kind no feature registers: nothing else is touched
    try: NT.expire_defaults(core.now_utc() + dt.timedelta(hours=2))
    finally: NT.DEFAULTS.pop("face2_probe", None)
    stop = [r for r in NT.open_rows() if r["kind"] == "pipeline_stop"]
    assert len(stop) == 1 and "KeyError" not in stop[0]["text"] and "may not have been applied." in stop[0]["text"], stop
    monkeypatch.setattr(DS, "decrypt", lambda p: {"id": "t2tap", "verb": "PAUSE"}); monkeypatch.setattr(DS, "route", boom)
    monkeypatch.setattr(DS, "publish", lambda: False)
    assert DS.handle_action("{}") is False
    ack = next(r for r in core.store().rows("Dash_Acks") if r["id"] == "t2tap")
    assert ack["note"] == "not done: it stopped on an error. Tap it again in a few minutes" and "KeyError" not in ack["note"], ack      # REVIEW1 A8: the next step is said


# ------------------------------------------------------------------ T3: no raw evidence dump on his card - the dated-duties card
def test_t3_the_duties_card_holds_no_raw_error(monkeypatch, setting):
    from whatifs import manage as MG
    from whatifs.org import duties as DUT
    setting("TWO_SCREENS_ON", "TRUE")
    def boom(*a, **k): raise RuntimeError("sheet tab 'Duties' row 7: bad cell C:/runner/work/x.json")
    monkeypatch.setattr(DUT, "sweep", boom)
    MG.tick()
    card = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("watch_blind|duties|")]
    assert len(card) == 1 and card[0]["text"].startswith("The dated-duties step could not run this time; it is tried again at the next run."), card
    assert not any(w in card[0]["text"] for w in ("RuntimeError", "row 7", "x.json", "Duties'")), card[0]["text"]
    assert any("duties sweep skipped" in str(r.get("message")) and "row 7" in str(r.get("message")) for r in core._logbuf + core.store().rows("Run_Log"))


# ------------------------------------------------------------------ T4: India time, never a UTC stamp; the answer button, never "type KILL in the Episodes tab"
def test_t4_the_scheduled_row_names_india_time_and_offers_take_it_down(monkeypatch, setting):
    import inspect
    from whatifs import episode as EP, contract as CON
    setting("TWO_SCREENS_ON", "TRUE"); s = "2026-12-12T15:00:00Z"
    words = EP._held_words({"salvo": {"role": "flagship"}}, "The Sun", s) + EP._held_words({"salvo": {"role": "part2"}}, "The Sun 2", s)
    assert "Sat 12 Dec, 8:30 pm" in words and "UTC" not in words and "2026-12-12T" not in words, words
    src = inspect.getsource(EP._finish)
    assert 'Goes live {CON._ist(slot_iso)}. To stop it, tap Take it down.</p>"' in src and 'buttons=[("Take it down", f"UNPOST {ep}")]' in src
    assert 'Its slot is {CON._ist(slot_iso)}.</p>' in src
    got = []; monkeypatch.setattr(CON, "unpost", lambda ep, verdict=True: got.append(ep) or f"{ep} taken down")
    aid = NT.mail("scheduled", "Video scheduled", f"<p>The Sun<br>Goes live {CON._ist(s)}. To stop it, tap Take it down.</p>", level="info",
                  buttons=[("Take it down", "UNPOST EPS")], episode="EPS", dedupe_key="scheduled|EPS")
    row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert NT.klass(row["kind"]) == NT.INFORM and json.loads(row["buttons"])[0][0] == "Take it down" and row["expires_at"], row      # optional: nothing new waits on him
    NT.answer(aid, "UNPOST EPS"); assert got == ["EPS"]                                                              # the tap reaches the take-down that exists


# ------------------------------------------------------------------ T5: no batch name, no stale "after the launch" on his page
def test_t5_the_landed_parts_speak_as_landed_without_a_batch_name(setting):
    setting("TWO_SCREENS_ON", "TRUE"); setting("RECHARGE_ADVICE_ON", "TRUE"); s = DS.build_snapshot()                  # the shipped value (core.DEFAULTS); conftest runs it FALSE
    a, t = s["learning"]["appetite"]["note"], s["money"]["treasury"]["note"]
    assert "first 48 hours" in a and "V4b" not in a and "batch" not in a, a
    assert t.startswith("The savings line is below.") and "after the launch" not in t and "batch" not in t, t
    page = open("mission_control/mission_control.html", encoding="utf-8").read() + open("mission_control/sample.js", encoding="utf-8").read()
    assert "batch V4b" not in page and "the treasury batch after the launch" not in page                             # the page's own sample says the same
    setting("APPETITE_ON", "FALSE"); setting("RECHARGE_ADVICE_ON", "FALSE"); s = DS.build_snapshot()
    assert s["learning"]["appetite"]["note"] == DS.NOTES["appetite_off"] and s["money"]["treasury"]["note"] == DS.NOTES["treasury_off"]


# ------------------------------------------------------------------ T6: no log-like line - the tick's true name; the failure alarm in plain words
def test_t6_the_regular_check_and_the_failure_alarm_in_plain_words(monkeypatch, setting):
    from whatifs import manage as MG, publish as PUB
    from whatifs.org import repairs as RP
    setting("TWO_SCREENS_ON", "TRUE"); now = core.now_utc(); t = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Run_Log", [{"ts": t, "job": "tick", "level": "INFO", "message": "x"}])
    assert [e["text"] for e in DS._events([])["rows"]] == ["The regular check ran fine."]
    page = open("mission_control/mission_control.html", encoding="utf-8").read(); assert "half-hourly" not in page
    mails = []; monkeypatch.setattr(PUB, "email", lambda subject, html, kind="essential": mails.append(html) or True)
    monkeypatch.setattr(RP, "alarm", lambda eps: (True, ["D6 render: the render run stopped with RuntimeError: the encoder stopped"], []))
    core.store().append("Episodes", [{"episode_id": f"EPF{i}", "status": "FAILED", "title": f"Film {i}", "updated": t,
                                      "notes": "QC hold: attempts=2 | KeyError('x') C:/runner/work/a.json"} for i in range(3)])
    MG.failure_watch()
    row = next(r for r in NT.open_rows() if r["kind"] == "pipeline_stop")
    for text in (mails[0], row["text"]):
        assert "Film 0: stopped before it was finished" in text and not any(w in text for w in ("KeyError", "attempts=", "a.json", "RuntimeError", "D6 render")), text
    assert any("D6 render" in str(r.get("message")) for r in core._logbuf + core.store().rows("Run_Log"))            # the reasons are kept for the repair
