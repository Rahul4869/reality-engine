"""T28 of job 26 (his items 570, 638; PLAN_MENDS_18DEC.md T28): the old lines he still sees leave in a pause too. Every test: PAUSED TRUE and
TWO_SCREENS_ON TRUE, ONE paused manage.tick, then the morning head + the whole mail AND the dashboard's group rows and needs() read alike.
The fixture is his 45 OPEN Owner_Actions rows as the desk read them on 18 Dec (DUET/JOB26/OWNER_ACTIONS_OPEN_18DEC.md: row, created, key, kind,
the text's first 90 characters, due) - the buttons are the ones the code sends for that kind. Fake mode, no keys."""
import datetime as dt, json
import pytest
from whatifs import core, notify as NT, digests as DG, governor as G, machine_time as MT, settle as SE, manage as MG, wa as WA
from whatifs.org import duties as DUT

NOW = dt.datetime(2026, 12, 18, 6, 0, tzinfo=dt.timezone.utc)      # Fri 18 Dec, ISO week 2026-W51

# DUET/JOB26/OWNER_ACTIONS_OPEN_18DEC.md, the OPEN rows, word for word (the text cut at 90 characters as the desk read it)
HIS_45 = (
    (27, "2026-12-05T05:05:15Z", "drift|known|sampling|text-model-b", "api_drift", "text-model-b refused the temperature setting; the call was sent again without it. Kno", ""),
    (28, "2026-12-05T05:05:23Z", "drift|known|sampling|text-model-a", "api_drift", "text-model-a refused the temperature setting; the call was sent again without it. Known", ""),
    (55, "2026-12-06T18:24:19Z", "advice|2026-12|1", "advice", "Recharge advice for the month - fal: Rs 3,382 left, runway about 205 days; anthropic: Rs 9", "2026-12-20T18:24:19Z"),
    (56, "2026-12-06T18:25:18Z", "strategy|DEC-f2c17f64cb", "strategy", "Strategy decided: DOCTOR_SHARE_PCT from 100 to 50 (DOCTOR_SHARE_PCT 100 -> 50). Why: the ", ""),
    (64, "2026-12-07T02:11:47Z", "machine_time|2026-12|50", "machine_time", "Machine time: 50% of this month's USD 24 used. Machine time (GitHub): USD 13.68 of 24.00 ", "2026-12-21T02:11:47Z"),
    (65, "2026-12-07T02:11:48Z", "machine_time|2026-12|pace", "machine_time", "Machine time runs out on 9 Dec at this pace. Machine time (GitHub): USD 13.68 of 24.00 us", "2026-12-21T02:11:48Z"),
    (73, "2026-12-07T18:31:24Z", "verdict|SH202612070132", "owner_verdict", "Your verdict on the new Short 'The Cave Where Your Skin Fogs Up': [LINK] - one tap. If you", "2026-12-21T18:31:24Z"),
    (74, "2026-12-07T18:31:25Z", "makerline|SH202612070132", "maker_line", "Your own last words for 'The Cave Where Your Skin Fogs Up' (optional): add ONE sentence af", "2026-12-21T18:31:25Z"),
    (75, "2026-12-07T23:49:28Z", "strategy|DEC-71899e17df", "strategy", "Strategy decided: GOLD_PAIRS_PER_CARD from 30 to 20 (GOLD_PAIRS_PER_CARD 30 -> 20). Why:  ", ""),
    (76, "2026-12-08T01:12:22Z", "machine_time|2026-12|75", "machine_time", "Machine time: 75% of this month's USD 24 used. Machine time (GitHub): USD 18.01 of 24.00 ", "2026-12-22T01:12:22Z"),
    (77, "2026-12-08T02:01:30Z", "org_stuck|M-73C94153BB42|0", "org_stuck", "Stuck past its deadline: Savings hunt: bench read 0% of its input from the cache (under 50", ""),
    (78, "2026-12-08T02:52:20Z", "pipeline_stop|machine|2026-12", "pipeline_stop", "Held for machine time. The next long video is held for machine time: USD 4.05 of machine t", ""),
    (79, "2026-12-08T02:53:20Z", "machine_time|2026-12|held|produce", "machine_time", "The next long video is held for machine time. The next long video is held for machine time", "2026-12-22T02:53:20Z"),
    (80, "2026-12-09T21:22:11Z", "org_stuck|M-DD0FA72FC081|1", "org_stuck", "Stuck past its deadline: Savings hunt: read 0% of its input from the cache (under 50%) (pr", ""),
    (81, "2026-12-10T00:42:43Z", "credit_line|2026-12-10|2027-01-10|0", "credit_line", "Has your Claude credit arrived?. Your Claude plan's API credit of USD 200 is due from 2026", "2026-12-24T00:42:43Z"),
    (84, "2026-12-10T04:02:47Z", "org_stuck|M-E44F288A7924|1", "org_stuck", "Stuck past its deadline: Look bar void: the judge could not be calibrated on this film (pr", ""),
    (86, "2026-12-11T20:51:54Z", "pipeline_stop|machine_base|2026-12", "pipeline_stop", "Machine time is nearly used. Only USD 1.11 of machine time is left this month, and the clo", ""),
    (87, "2026-12-11T22:31:45Z", "machine_time|2026-12|90", "machine_time", "Machine time: 90% of this month's USD 24 used. Machine time (GitHub): USD 22.99 of 24.00 ", "2026-12-25T22:31:45Z"),
    (89, "2026-12-12T15:41:38Z", "machine_time|2026-12|over", "machine_time", "More machine time is used than the pipeline's limit. GitHub still runs jobs, so nothing is", "2026-12-26T15:41:38Z"),
    (93, "2026-12-13T01:44:33Z", "strategy|job3_short_formats", "strategy", "From today your Shorts come in two new shapes: 'If this happened to you' and 'Your first d", "2026-12-27T01:44:33Z"),
    (95, "2026-12-13T01:48:26Z", "linkpack|2026-W50", "linkpack", "This week's winning Shorts: link each to its full episode (Studio, about 3 taps each):<br>", "2026-12-19T01:48:26Z"),
    (96, "2026-12-13T01:52:25Z", "advisor|2026-W50", "advisor", "This week: spend Rs 644 of Rs 5800 (standard mode). ", "2026-12-19T01:52:25Z"),
    (97, "2026-12-13T01:53:50Z", "clip_family|happy-wan", "clip_family_new", "A clip model family the build does not know appeared: happy-wan/prime/image-to-video; it i", "2026-12-20T01:53:50Z"),
    (98, "2026-12-13T01:55:36Z", "scout|2026-W50", "model_new", "Model scout this week: found 25 new image-to-video model(s). Skipped: alibaba/happy-wan/i", "2026-12-19T01:55:36Z"),
    (100, "2026-12-13T18:40:56Z", "week_pick|2026-W51|0", "week_pick", "The Short topics coming up - tap Topic 1 to Topic 8 for any you would watch (optional: wit", "2026-12-20T18:30:01Z"),
    (103, "2026-12-14T03:01:15Z", "duty_late|2026-12-12|read the duration of the first weekly run...", "duty", "LATE - a duty of yours was due on 2026-12-12 and is not done: read the duration of the fir", ""),
    (104, "2026-12-14T03:01:18Z", "duty_late|2026-12-12|Claude API credit: the line API credit (Max)...", "duty", "LATE - a duty of yours was due on 2026-12-12 and is not done: Claude API credit: the line ", ""),
    (106, "2026-12-14T03:04:05Z", "pipeline_stop|stall|2026-11-10T14:50:00Z", "pipeline_stop", "No long video was made in 7 days: the one due on Sat 12 Dec, 9:45 pm was not made, and no", ""),
    (107, "2026-12-14T03:08:10Z", "drift|known|sampling|text-model-c", "api_drift", "text-model-c refused the temperature setting; the call was sent again without it. Know", "2026-12-28T03:08:10Z"),
    (108, "2026-12-14T03:14:49Z", "push|on", "push_on", "Push on until 31 Jan: Rs 821 spent of Rs 7,775 this month (winner Shorts Rs 0 of Rs 550).", "2027-02-01T18:30:02Z"),
    (111, "2026-12-14T18:50:58Z", "verdict|SH202612100222", "owner_verdict", "Your verdict on the new Short 'Your Sink Drains Into Space. What Would You Do?': [LINK] -  ", "2026-12-28T18:50:58Z"),
    (112, "2026-12-14T18:51:00Z", "makerline|SH202612100222", "maker_line", "Your last words for 'Your Sink Drains Into Space. What Would You Do?', if you like: a long", "2026-12-28T18:51:00Z"),
    (113, "2026-12-14T22:52:11Z", "drift|price|picture-model-n", "text_model_price", "The price of picture-model-n (gem_image) is not known: no price page was read for it.", "2026-12-21T22:52:11Z"),
    (114, "2026-12-14T22:53:19Z", "drift|avnew|gem_image|picture-model-n", "model_new", "A newer picture model is listed for gem_image: picture-model-n (in use: picture-model-f", "2026-12-21T22:53:19Z"),
    (115, "2026-12-15T03:16:16Z", "voice_missed|2026-12", "voice_month", "The new voice is back. This month Google's stand-by voice spoke 4 of your videos while the", "2026-12-29T03:16:16Z"),
    (116, "2026-12-15T03:26:59Z", "clip_sound_missed|2026-12", "voice_month", "This month a video got none of its clips' own sounds (the sound service did not answer), s", "2026-12-29T03:26:59Z"),
    (117, "2026-12-15T03:29:06Z", "special|SH202612150312", "special_held", "Your new Short is made and kept; it is not posted. it did not pass these checks: every pla", "2026-12-29T03:29:06Z"),
    (118, "2026-12-15T03:30:39Z", "voice_blind|2026-12-15T03:30:39Z", "voice_trial", "Your videos' voice: the same lines said the same way three times - tap a link to hear it, ", "2026-12-18T03:30:39Z"),
    (119, "2026-12-15T07:08:42Z", "strategy|mix_c_move", "strategy", "From today your Shorts come in three shapes: 'If this happened to you', 'Your first day'  ", "2026-12-29T07:08:42Z"),
    (120, "2026-12-15T07:15:01Z", "strategy|DEC-aab53f635a", "strategy", "Strategy decided: DOCTOR_SHARE_PCT from 50 to 100. Why: the line is behind its curve and D", ""),
    (122, "2026-12-16T04:46:25Z", "strategy|DEC-9132b5b4c2", "strategy", "Strategy decided: 2 more scripts for every Short instead of 0. Why: the credit paid Rs 268", ""),
    (123, "2026-12-16T04:47:07Z", "drift|closing|gem_pro|text-model-p", "watch_blind", "The closing look of text-model-p for gem_pro could not judge twice. gem_pro stay", "2026-12-30T04:47:07Z"),
    (124, "2026-12-16T04:50:51Z", "shorts_kept|SH202612140304", "shorts_kept", "Shorts are being kept: 1 of the last 3 Shorts were made and kept, not posted. The last one", "2026-12-19T04:50:51Z"),
    (127, "2026-12-17T16:13:56Z", "strategy|DEC-7817e14fef", "strategy", "Strategy decided: 4 more scripts for every Short instead of 2. Why: the credit paid Rs 279", ""),
    (128, "2026-12-17T16:52:20Z", "budget|2026-12|clip_sound,short_music,voice_long,voice_short|short|7775", "budget", "Rs 7,775 this month is Rs 167 short of the plan; all 12 Shorts and 4 long videos are still", "2027-01-01T16:52:20Z"),
)
# the buttons each kind is sent with by the code (machine_time.BUTTONS; caretaker's advisor; duties' Done); the other rows' buttons were not read
BUTTONS = {"machine_time": MT.BUTTONS, "advisor": [("Discuss", "DISCUSS advisor"), ("OK", "OK")], "duty": [("Done", "DONE")]}
# PLAN line 5: the advice row names the ended line's day (the brief of 17 Dec as the help desk read it); the rest of its words were not read
ADVICE_TAIL = ", the credit line ends 2026-12-09."


@pytest.fixture
def paused(fresh_store, setting, monkeypatch):
    for k, v in (("PAUSED", "TRUE"), ("TWO_SCREENS_ON", "TRUE"), ("MACHINE_LIMIT_USD", "53"), ("CLAUDE_CREDIT_PENDING", "")):
        setting(k, v)
    import whatifs.dash as DS, whatifs.org.finance as FI, whatifs.caretaker as CT
    for mod in (NT, G, MT, DUT, DG, MG, DS, FI, CT, WA):
        if hasattr(mod, "now_utc"): monkeypatch.setattr(mod, "now_utc", lambda: NOW)
    monkeypatch.setattr(MG, "hold_scheduled", lambda reason="paused": 0)
    _reading(setting, 20.0)                                                  # USD 20 of 53: room, no pace foreseen
    return setting

def _reading(setting, used):
    setting("MACHINE_TIME_STATE", json.dumps({"m": NOW.strftime("%Y-%m"), "day": NOW.date().isoformat(), "done": {}, "usd": {"base": used, "prod": 0.0, "test": 0.0},
                                              "days": {}, "live": 0.0, "avg": {"produce": [], "short": [], "checks": []},
                                              "at": core.iso(NOW - dt.timedelta(hours=1)), "behind": False, "err": "", "last": {}}))

def _plant(rows):
    out = []
    for n, created, key, kind, text, due in rows:
        if n == 55: text = text + ADVICE_TAIL
        out.append({"id": f"A{n}", "created": created, "tier": "week", "kind": kind, "episode_id": "", "text": text,
                    "buttons": json.dumps([list(b) for b in BUTTONS.get(kind, [])]), "default_action": "", "expires_at": due, "status": "OPEN",
                    "answered_at": "", "answer": "", "channel": "", "delivered_at": created, "dedupe_key": key, "urgent": "", "count": "1",
                    "last_at": created, "last_text": ""})
    core.store().append("Owner_Actions", out)

def _tick():
    assert MG.tick() == {"action": "paused"}

def _open(): return {r["id"] for r in NT.open_rows()}

def _seen():
    """Every text he sees: the morning head, the whole mail, the dashboard's groups and needs()."""
    rows = list(NT.needs())
    for g, _t in WA.MENU_GROUPS:
        rows += [r for r in NT.group_rows(g, NOW) if not (g == "decided" and r.get("channel") == "self")]   # "closed by itself" for 48 hours (PK1) is the truth, not an ask
    txt = "\n".join(l for l in (DG.head(now=NOW) + "\n" + DG.whole(now=NOW)).splitlines() if "(closed by itself:" not in l)   # PK1's 48-hour record line is the truth, not an ask
    return txt, {r["id"] for r in rows}

def _gone(ids):
    txt, shown = _seen()
    for i in ids:
        r = next(x for x in core.store().rows("Owner_Actions") if x["id"] == i)
        assert r["status"] not in ("OPEN", "QUEUED"), (i, r["status"])
        assert i not in shown and NT.whole(r["text"], 60)[:60] not in txt, i

def _alike():
    """The head's "Needs you: N" equals the dashboard's needs()."""
    txt, _s = _seen(); n = len(NT.needs())
    assert f"Needs you: {n}" in txt, (n, txt[:400])
    return n


def test_his_45_open_rows_after_one_paused_tick(paused):
    _plant(HIS_45); assert len(_open()) == 45
    _tick()
    _gone(["A64", "A65", "A76", "A79", "A87", "A89"])                                     # line 1: the USD 24 limit's machine-time lines (his limit is 53, room left)
    _gone(["A86"])                                                                        # line 1: the base alarm closes itself
    _gone(["A81"])                                                                        # the credit ask: its line is no longer pending (he answered a later ask)
    _gone(["A96"])                                                                        # line 2: last week's spend line
    _gone(["A55"])                                                                        # line 5: the advice naming 9 Dec
    left = _open()
    assert {"A103", "A104"} <= left                                                      # line 4: the late duties stay (no Duties row names their cells: still undone)
    assert {"A78", "A106"} <= left                                                       # NAMED GAP: the long video's "Held for machine time" alarm and the stall alarm (no rule of T28)
    assert len(left) == 45 - 10
    _alike()                                                                              # line 6: the head's count is the dashboard's


def test_a_machine_time_line_of_an_old_limit_leaves_paused_or_not(paused):
    paused("MACHINE_LIMIT_USD", "33"); _reading(paused, 20.0)                            # 20 of 33: past 50%, under 75% and 90%
    paused("MACHINE_WARN_SENT", "2026-12:50,2026-12:75,2026-12:90,2026-12:pace")
    _plant([r for r in HIS_45 if r[0] in (64, 65, 76, 87)])
    _tick()
    _gone(["A65", "A76", "A87"])
    assert "A64" in _open()                                                              # 50% of today's 33 is still passed: true, it stays
    sent = core.S("MACHINE_WARN_SENT")
    assert "2026-12:75" not in sent and "2026-12:90" not in sent and "2026-12:50" in sent  # a closed percent may fire again at the new limit
    paused("PAUSED", "FALSE"); _plant([(764, "2026-12-08T01:12:22Z", "machine_time|2026-12|75", "machine_time", "Machine time: 75% of this month's USD 24 used.", "")])
    assert SE.run() == 1 and "A764" not in _open()                                       # not paused: the same test


def test_last_weeks_spend_line_leaves(paused):
    cap = round(G.cap_inr())
    _plant([r for r in HIS_45 if r[0] == 96] + [(196, "2026-12-14T01:52:25Z", "advisor|2026-W51", "advisor", f"This week: spend Rs 100 of Rs {cap} (standard mode). ", "2026-12-20T01:52:25Z")])
    _tick()
    _gone(["A96"]); assert "A196" in _open()


def test_the_all_in_line_names_his_20000_tap(paused, monkeypatch):
    from whatifs import allin as AI
    AI.card()
    monkeypatch.setattr(G, "yields", lambda now=None: {"off": ["voice_long"], "bridge": None})
    monkeypatch.setattr(G, "budget_figure", lambda now=None: 6000); monkeypatch.setattr(G, "limit_inr", lambda *a, **k: 6000.0)
    aid = G.yield_tell(NOW); text = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)["text"]
    assert "is the most" not in text and AI.WAIT_LINE.rstrip(".") in text, text
    monkeypatch.setattr(G, "cells_most_inr", lambda: 6000)
    aid = G.cap_reached_tell("test"); r = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert AI.WAIT_LINE in r["text"] and "nothing more can be added" not in r["text"], r["text"]


def _duty(paused, what, cells, was):
    paused("DUTIES_ON", "TRUE")                                                          # his sheet's value; conftest gives every test FALSE (RULING_B10D (4))
    core.store().append("Duties", [{"date": "2026-12-12", "what": what, "where": "", "cells": cells, "done": "", "told": "2026-12-05T03:00:00Z",
                                    "late": "2026-12-14T03:01:15Z", "was": json.dumps(was), "every": ""}])
    _plant([(900 + len(what), "2026-12-14T03:01:15Z", f"duty_late|2026-12-12|{what}", "duty", f"LATE - a duty of yours was due on 2026-12-12 and is not done: {what}", "")])
    return f"A{900 + len(what)}"


def test_a_late_duty_whose_cells_changed_closes_while_paused(paused):
    paused("CREDIT_TRUE_ZERO_OK", "FALSE")
    a = _duty(paused, "Claude API credit: the line", "CREDIT_TRUE_ZERO_OK", {"CREDIT_TRUE_ZERO_OK": "TRUE"})
    _tick()
    _gone([a])


def test_a_late_duty_still_undone_stays(paused):
    paused("CREDIT_TRUE_ZERO_OK", "TRUE")
    a = _duty(paused, "Claude API credit: the line", "CREDIT_TRUE_ZERO_OK", {"CREDIT_TRUE_ZERO_OK": "TRUE"})
    _tick()
    assert a in _open() and a in _seen()[1]


def test_an_advice_naming_a_past_date_leaves(paused):
    _plant([r for r in HIS_45 if r[0] == 55])
    _plant([(155, "2026-12-17T18:24:19Z", "advice|2026-12|2", "advice", "Recharge advice for the month - anthropic: Rs 9,000 left, the credit line ends 2027-01-10.", "2026-12-31T18:24:19Z")])
    _tick()
    _gone(["A55"]); assert "A155" in _open()


def test_needs_counts_only_what_still_needs_him(paused):
    keep = [r for r in HIS_45 if r[0] in (73, 74, 77, 106, 117, 124)]                     # true by their own rules after the tick
    gone = [r for r in HIS_45 if r[0] in (64, 65, 76, 79, 87, 89, 86, 96, 55)]
    _plant(keep + gone); before = len(NT.needs())
    _tick()
    _gone([f"A{r[0]}" for r in gone])
    n = _alike()
    assert n == len([r for r in NT.needs() if r["id"] in {f"A{k[0]}" for k in keep}]) and n <= before


def test_the_machine_base_alarm_closes_itself_and_one_still_true_stays(paused):
    _plant([r for r in HIS_45 if r[0] == 86])
    _tick(); _gone(["A86"])
    assert "pipeline_stop|machine_base|" in NT.SELF_CLOSE_KEYS
    paused("MACHINE_LIMIT_USD", "21"); _reading(paused, 20.5)                            # USD 0.5 left: the base condition holds
    paused("MACHINE_WARN_SENT", "2026-12:base")
    _plant([(186, "2026-12-11T20:51:54Z", "pipeline_stop|machine_base|2026-12", "pipeline_stop", "Machine time is nearly used.", "")])
    _tick(); assert "A186" in _open()
