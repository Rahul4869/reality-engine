"""THE JOIN of 11 Dec 2026 (the desk's JOIN2 list, J3): what the five builders' work needed to work TOGETHER. Fake mode, no keys, no network.
c K14b: a long video's opening is HEARD before its pictures are paid - one more reason in L1's list; a miss sends the script back, never a held film.
d Plain words where he reads: never the raw status RESUMING, never "moved=1", "stops=N" or "degraded: plain font".
e The final-QC hold e-mails: no "type KILL" - a Drop it button on the card, as the rest of T4.
f F11: a dropped film frees its place - the month still makes its full count of long videos (item 547).
g V6: the voice builder's questions are asked in the stranger's one form (no new call); his line says whether the voice fitted."""
import datetime as dt, json, os, shutil
from whatifs import core, notify as NT, contract as CON, episode as EP, stranger as STRG, costguard as CG, governor as G


# ------------------------------------------------------------------ c. K14b: the long video's opening is heard before any picture is paid
_MISS = {"about": "Something about a kitchen.", "happens": ["someone talks"], "understood_at_s": None,
         "voice": {"clear": "yes", "natural": "yes", "same_tone": "yes", "person": "yes", "fits": "no", "why": "flat"}, "watch": 3, "watch_why": "I lost the thread"}

def _ear(monkeypatch, answer):
    """The stranger's ear answers `answer` for a long video's opening (every other look is the fake one); the kinds it was asked for."""
    asked, real = [], STRG._ask
    def ask(kind, path, premise, title, ep):
        asked.append((kind, os.path.basename(str(path))))
        return answer if kind == "ear_long" else real(kind, path, premise, title, ep)
    monkeypatch.setattr(STRG, "_ask", ask)
    return asked

def test_k14b_a_long_videos_opening_missed_by_the_ear_is_written_once_more_before_any_picture(monkeypatch, setting):
    from tests.test_long_l1 import _start, _made, _row
    seen = _start(monkeypatch, setting, 8); asked = _ear(monkeypatch, _MISS); ep = "EP209906010900"; r = _made(ep)
    assert [k for k, _p in asked if k == "ear_long"] == ["ear_long"], asked                                                  # heard once, before the pictures
    assert r.get("skipped") == "rewrite" and r["problems"] == ["contract:" + STRG.KEY_EAR_LONG], r
    assert seen["rewrite"] == [[STRG.KEY_EAR_LONG]] and seen["card"] == [] and seen["assets"] == 0, seen                    # sent back: no picture money, no card
    assert _row(ep)["status"] == "DROPPED", _row(ep)

def test_k14b_a_miss_that_cannot_be_written_again_goes_on_and_is_never_a_held_film(monkeypatch, setting):
    from tests.test_long_l1 import _start, _made
    seen = _start(monkeypatch, setting, 8, rewrite=False); _ear(monkeypatch, _MISS); ep = "EP209906020900"; r = _made(ep)
    assert r.get("ok") and not r.get("held"), r
    assert seen["rewrite"] == [[STRG.KEY_EAR_LONG]] and seen["card"] == [] and seen["assets"] == 1, seen                    # the same rule as a Short: never a failed film

def test_k14b_an_ear_that_could_not_hear_adds_no_reason(monkeypatch, setting):
    from tests.test_long_l1 import _start, _made
    seen = _start(monkeypatch, setting, 8); asked = _ear(monkeypatch, None); r = _made("EP209906030900")                   # None = could not hear
    assert r.get("ok") and seen["rewrite"] == [] and seen["assets"] == 1 and [k for k, _p in asked if k == "ear_long"] == ["ear_long"], (r, seen, asked)

def test_k14b_an_opening_the_ear_passes_goes_on(monkeypatch, setting):                                                       # its own Sheet: a second offline film on one Sheet is a copy by construction
    from tests.test_long_l1 import _start, _made
    seen = _start(monkeypatch, setting, 8); r = _made("EP209906040900")                                                      # the offline stranger passes it
    assert r.get("ok") and seen["rewrite"] == [] and seen["assets"] == 1, (r, seen)

def test_k14b_the_hearing_is_priced_by_the_cost_models_hearing_line_for_a_long_video():
    for kind in ("long", "ladder"):
        ln = next(l for l in CG.lines(kind) if l["key"] == "stranger_ear")
        assert ln["inr"] == STRG.inr(core.S("LONG_STRANGER_S", float), picture=False) > 0 and ln["stage"] == "ai_writing", ln
    s, why, line = STRG.verdict(_MISS, "What if the Moon fell into the sea?", "The Moon Falls", "ear_long")
    assert s == "fail" and "heard only the opening" in line and "keep listening only 3/10" in why, (why, line)
    late = dict(STRG.fake_answer("What if the Moon fell into the sea?", "The Moon Falls", picture=False), understood_at_s=10)    # past a Short's 5 s, inside a long video's 15 s
    assert STRG.verdict(late, "What if the Moon fell into the sea?", "The Moon Falls", "ear_long")[0] == "pass" and STRG.verdict(late, "What if the Moon fell into the sea?", "The Moon Falls", "ear")[0] == "fail"      # the long video's bars
    assert STRG.system(False, True).startswith("You are a stranger") and "OPENING" in STRG.system(False, True) and '"mismatch"' not in STRG.system(False, True)


# ------------------------------------------------------------------ d. plain words where he reads
def test_d_resuming_and_the_notes_marks_reach_him_as_plain_sentences(monkeypatch, setting):
    from whatifs import publish as PUB, dash as DS
    from whatifs.org import salvo as SAL
    raw = "stopped by the job clock: the pictures need up to 20 min and the job has 5 min left | stops=2 | moved=1 | attempts=1"
    for t in (NT.plain_notes(raw), NT.plain_notes("degraded: plain font: Anton-Regular.ttf missing, DejaVuSans.ttf used")):
        assert t and not any(x in t for x in ("stops=", "moved=", "attempts=", "degraded:", "RESUMING")), t
    assert "next run" in NT.plain_notes(raw) and "font" in NT.plain_notes("degraded: plain font: a missing, b used")
    assert NT.plain_status("RESUMING") != "RESUMING" and "nothing to do" in NT.plain_status("RESUMING").lower() and NT.plain_status("LIVE") == "LIVE"
    assert SAL._checks({"status": "FAILED", "notes": raw}) == NT.plain_notes(raw)
    now = core.now_utc(); slot = (now + dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    core.store().append("Episodes", [{"episode_id": "EPRES1", "slot_et": slot, "status": "RESUMING", "title": "The Moon Falls", "notes": raw}])
    mails = []; monkeypatch.setattr(PUB, "email", lambda subject, html, kind="info", **k: mails.append(html) or True)
    NT.digest(force=True); body = " ".join(mails)
    assert "The Moon Falls" in body and "RESUMING" not in body and NT.plain_status("RESUMING") in body, body[:600]
    nxt = DS._videos()["next"]; assert nxt and nxt["steps"] and [s["state"] for s in nxt["steps"]][2] == "now", nxt      # the dashboard shows its steps, never a blank


# ------------------------------------------------------------------ e. the final-QC hold e-mails: a Drop it button, never "type KILL"
def test_e_the_final_check_hold_mails_offer_drop_it_on_the_card_and_never_ask_him_to_type(monkeypatch, setting):
    from whatifs import publish as PUB, manage as MG
    setting("TWO_SCREENS_ON", "TRUE"); mails = []
    monkeypatch.setattr(PUB, "email", lambda subject, html, kind="info", **k: mails.append(html) or True)
    ep = "EPJOINE1"; out = os.path.join(core.WORK, ep); os.makedirs(out, exist_ok=True)
    core.store().append("Episodes", [{"episode_id": ep, "status": "PLANNING", "title": "The Moon Falls"}])
    try: EP._hold(core.store(), ep, out, {"problems": [{"code": "black_frames", "detail": "planted"}]}, [], False)
    finally: shutil.rmtree(out, ignore_errors=True)
    setting("HOLD_BLOCK_AFTER", "1")                                              # desk P2 (22 Dec): the reminder is the strict rule's only
    held = [{"episode_id": f"EPJOINE{i}", "status": "HOLD_QC", "updated": core.iso()} for i in range(2, 2 + max(1, core.S("HOLD_BLOCK_AFTER", int)))]
    setting("HOLD_MAIL_AT", ""); assert MG._produce_slot(held) is None
    assert len(mails) == 2 and not [m for m in mails if "KILL" in m or "kill cell" in m] and all("Drop it" in m for m in mails), mails
    for stage in ("quality", "final"):
        CON.owner_card(ep, stage, [("black_frames", "planted")], "Nothing was uploaded.")
        c = next(r for r in NT.open_rows() if r.get("dedupe_key") == f"contract|{ep}|{stage}")
        assert ["Drop it", f"FLOOR DROP {ep}"] in json.loads(c["buttons"]), c["buttons"]
    assert NT.answer(c["id"], f"FLOOR DROP {ep}") == f"{ep} is dropped" and next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep)["kill"] == "KILL"


# ------------------------------------------------------------------ f. F11: a dropped film frees its place
def test_f_a_dropped_film_frees_its_place_and_the_month_still_plans_its_full_count(setting):
    now = core.now_utc(); slot = now.strftime("%Y-%m-%dT%H:%M:%SZ"); n = G.max_long_videos()
    core.store().append("Episodes", [{"episode_id": f"EPF11{i}", "slot_et": slot, "status": "LIVE"} for i in range(n - 1)])
    before = n - G.long_videos_this_month(now)
    core.store().append("Episodes", [{"episode_id": "EPF11D", "slot_et": slot, "status": "DROPPED", "notes": "dropped (repair loop: self_review)"}])
    assert n - G.long_videos_this_month(now) == before == 1                                                                   # drop one: the month still plans the same number
    assert "at most" not in G.can_start_episode()[1]                                                                          # its place is free for the film that replaces it


# ------------------------------------------------------------------ g. V6: the voice builder's questions in the stranger's one form
def test_g_the_stranger_is_asked_the_voice_questions_in_the_same_call_and_says_if_the_voice_fitted():
    for pic, long in ((True, False), (True, True), (False, False), (False, True)):
        f = STRG.system(pic, long)
        for q in ('"same_tone"', '"grabs"', '"hanging"', '"odd_stress"', '"too_quiet"', '"person"', '"fits"'): assert q in f, (q, pic, long)
    a = STRG.fake_answer("What if the Moon fell into the sea?", "The Moon Falls")
    assert {"grabs", "hanging", "odd_stress", "too_quiet"} <= set(a["voice"]), a
    st, _w, line = STRG.verdict(a, "What if the Moon fell into the sea?", "The Moon Falls"); assert st == "pass" and line.endswith("The voice fitted."), line
    b = dict(a, voice=dict(a["voice"], fits="no", why="too cheerful for a disaster"))
    st, _w, line = STRG.verdict(b, "What if the Moon fell into the sea?", "The Moon Falls"); assert st == "pass" and "The voice did not fit: too cheerful for a disaster." in line, line

# ---------------- J3i (the free rehearsal's Kling placement, red on b570d4f): the footage replaces the opening's OWN clip, never a second scene
def test_the_footage_replaces_one_own_clip_and_a_second_one_it_covers_is_moved_never_lost(setting):
    from tests.test_v12_opening import _units, _man, _shots
    from whatifs import opening as OPEN
    u, m = _units(), _man(); sh = _shots(); sh[2].update(type="kling", opening_hook=True); sh[8].update(type="kling", impact=True)   # 2 and 3 lie under the footage (0..4)
    own = lambda s: [i for i, x in enumerate(s) if x.get("type") == "kling" and not x.get("short")]
    s1 = OPEN.mark(sh, u, m)
    assert OPEN.marked(s1) == [0, 1, 2, 3, 4] and len(own(s1)) == len(own(sh)) - 1 == 2 and 8 in own(s1), own(s1)      # one paid shot fewer (the opening's own clip), the other one moved
    assert all(i > 5 for i in own(s1)) and OPEN.mark(s1, u, m) == s1                                               # after the footage, never beside it; marking twice changes nothing
    one = _shots(); s2 = OPEN.mark(one, u, m); assert own(s2) == [] and OPEN.marked(s2) == [0, 1, 2, 3, 4]           # ONE own clip under the footage: it is the one the footage replaces (as before)


# ------------------------------------------------------------------ JOIN3 P3 (his item 638): his time on his cards and lines, never a UTC clock
_UTC_CLOCK = r"\} UTC|%M UTC|\(UTC\)|:00 UTC \("      # a text that prints a clock time and then the letters UTC

def test_p3_his_cards_and_lines_give_his_time_short_and_human_never_a_utc_clock(monkeypatch, setting):
    """A man in India read "(at 2026-12-14 12:19 UTC)" under every card's default. His time is India's (notify.IST: the zone his quiet hours,
    digest and day already run on; no cell names another), written short and human with no zone letters: "(by Mon 14 Dec, 5:49 pm)"."""
    import re
    from whatifs import packaging as PK, machine_time as MT, publish as PUB, drift as DR, dash as DS, wa as WA
    assert NT.his_time("2026-12-14T12:19:00Z") == "Mon 14 Dec, 5:49 pm"
    assert NT.his_time(dt.datetime(2026, 12, 14, 18, 30, tzinfo=dt.timezone.utc)) == "Tue 15 Dec, 12:00 am"
    assert NT.his_time(dt.datetime(2026, 12, 14, 6, 30)) == "Mon 14 Dec, 12:00 pm"                     # a time with no zone is UTC, as the Sheet keeps it
    assert NT.his_time("not a time") == "not a time" and NT.his_time("") == ""                         # what cannot be read is shown as it came
    monkeypatch.setenv("GH_REPO", "owner/repo")
    row = {"id": "A1", "text": "Pick the clip model", "buttons": json.dumps([["Pick A", "PICK A"], ["Pick B", "PICK B"]]), "default_action": "PICK A",
           "expires_at": "2026-12-14T12:19:00Z"}
    raw = NT._email_body(row); assert "If you do nothing: &ldquo;Pick A&rdquo; is chosen for you (by Mon 14 Dec, 5:49 pm).</i>" in raw and "UTC" not in raw, raw
    assert DR.yt_reset() == "1:30 pm"                                                                  # YouTube's day starts at 08:00 UTC: 1:30 pm in India
    for mod in (NT, PK, MT, PUB, DR, EP, DS, WA):                                                       # no owner text left that prints a UTC clock time
        assert not re.findall(_UTC_CLOCK, open(mod.__file__, encoding="utf-8").read()), mod.__name__
