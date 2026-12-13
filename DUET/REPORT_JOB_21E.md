CREDIT: USD 302 of 500 used

# JOB 21 ROUND 2 - FINAL HEAD 6 (ddff245a)

Order of this file: E3 (the review, done first because it needs no machine), then E1 (the unit tests, running: six shards
started 08:46 UTC on this 4-core machine) and E2 (the calendar). Each part is pushed when it ends.

## E3. THE REVIEW of git diff d5c3d11...ddff245a - faults only, most serious first
Read by two readers in parallel (notify / resume / taps; and hook score / retention / cold start / titles / the earlier
suspicions), then the top findings checked by me against the code. Line numbers are in ddff245a.

### R1. A card older than 14 days still runs its default after a Resume - notify.py:166-173 with expire_defaults 742-747 (CONFIRMED)
Case: a special_ready card created 13.5 days before Resume, 72 h window, ended during the pause. First tick after Resume:
stale (more than CARD_LAPSE_H 48 h late) and renewable (13.5 <= CARD_OLD_DAYS 14) -> renew() gives it now + 72 h. At
Resume + 72 h it is overdue but only minutes late, so not stale: expire_defaults marks it DEFAULTED and runs its handler.
The card is then 16.5 days old. The same road auto-merges a build_ready tweak and posts an old Short via special_ready.
Why: the 14-day test is made only at renew time, and the fresh window is added on top of it.
Mend: judge the age again when the renewed window ends (lapse a renewed card whose created is past CARD_OLD_DAYS at that
moment), or cap the fresh window at created + CARD_OLD_DAYS.

### R2. The follow-up gate passes when it could not look - breakout.py:136-147 retention_gate (CONFIRMED)
Its own docstring says "a follow-up spends his money, so views alone never order one", but when YouTube Analytics has no
reading yet (it is 48 to 72 h late; most orders are judged at the 24 h mark) or the read fails, it returns True, "retention
not read", and the paid follow-up is ordered on views alone. An order placed at 24 h is never judged again at 48 h.
Mend: not readable -> not yet (wait for the 48 h mark, then a readable answer or no order), never a pass.

### R3. A failed views read is written as 0 views and now drives cold start - breakout.py:173 (CONFIRMED; reported in 21C, still present)
YouTube refuses videos.list (quota, 403) -> _views returns {} -> at the 24/48 h mark row[col] = views.get(y, 0); the mark is
never read again (line 171 skips a filled cell). Three such Shorts give coldstart.cold_start three readings of 0 against
COLD_VIEWS_48H 100: cold start switches on, he is told "Your last 3 Shorts each got under 100 views ..." (false), and
COLD_WHY changes topic, opening, pace and word rate of the next Shorts. The ladder's fast clock and short_winner see 0 too.
Mend: write nothing for an id the read did not return (the cell stays empty and is read at the next tick).

### R4. risk_gone around a Resume - risk.py:79-82, notify.py:164/170, dash.py:327 (LIKELY)
During the pause the row is hidden from both screens once its expiry is 48 h past, so he loses "Close the uploads now".
At Resume it is renewed for 12 h with no new push: for those 12 h uploads stay open while, in the same first tick,
resume_held re-schedules, release.settle sends and the review/ready sweeps approve - what this default exists to stop.
(Expiry less than 48 h before Resume: the default runs at once instead, after resume_held but before release.settle.)
Mend: a protective default runs at the first tick after a Resume (RENEW_ALWAYS should mean "act", not "wait 12 h again").

### R5. False message after a lapse - notify.py:767-785 _default_alarms_gone, and lapse() notify.py:214 (CONFIRMED by a reader's snippet)
A card whose default failed carries the alarm "A default stopped with an error ... tried again at the next run". When the
card then lapses, the alarm closes as "closed by itself: you answered the message" - he answered nothing and the default
was never retried. lapse() also always says "from before the pause" for a row not aged, also when there was no pause.

### R6. Three sweeps re-ask an old refused default with no age rule - contract.py:1613 review_sweep, specials.py:546 ready_sweep, org/floor.py:624 eye_sweep (POSSIBLE)
The lapse rule covers only OPEN rows. A creative_review / special_ready / floor_eye card that DEFAULTED before the pause and
was refused (uploads locked) is asked again every tick; at the first tick after Resume with locks open it approves or posts
a long video or Short of any age. The diff gave an age rule to resume_held and hand_again, not to these three.

### R7. Taps whose words do not match the handler - notify.py:233-239, dash.py:283 (CONFIRMED / POSSIBLE)
- The idea tap says the build "comes back to you as a card with Merge and Reject before it goes in"; for an idea the model
  marked tweak, request_build(spec, "tweak") builds a tweak, and with AUTO_MERGE_TWEAKS_ON TRUE (default) builds.py:452-457
  merges it 24 h after green when he stays silent. (CONFIRMED by reading)
- Mode tap "A tap switches to this mode from now on": with GROWTH_AUTO_ON TRUE and revenue logged, a tap on Standard
  leaves governor.budget_mode() at growth. (POSSIBLE)
- dash.py:57-60, 109-114, 327-331: a card whose default raised is reopened with its old, past expires_at, so both screens
  remove its taps while the pipeline_stop alarm tells him "you can still answer it". (CONFIRMED by reading)

### R8. A protective tap on an old row is refused - notify.py:717 answer() (LIKELY)
"Take it down" on a decided_post card (168 h window, no default handler) tapped more than about 9 days into a pause is
lapsed: nothing is unposted and he is told it "closed with nothing done". Before this diff the tap ran.

### R9. overdue_words promises the wrong thing - notify.py:193-203 (CONFIRMED by a reader's snippet)
`young` reads DEFAULTS without _ensure_handlers(); in the paused tick's dash.publish DEFAULTS is not filled, so build_ready,
special_ready, creative_review and others are shown "later it closes with nothing done" although renewable() will renew
them. And `young` is judged at display time, not at the Resume it talks about.

### R10. Money with no line in costguard.lines (hard rule 2) - outlier_lab.py:28, clipsound.py:316 (CONFIRMED; 21C, still present)
- OBS_LAB_ENDS_ON, SMALL_WATCH_ON and OUTLIER_LAB_ON default TRUE, so the Outlier Lab runs again: up to 3 watched hits a day
  at about Rs 2.3 each (about Rs 200 a month), gated by extras_allowed but with no cost line.
- Clip sounds: every later view of a clip scene (src "same") is a new file and a new paid sound request, running to the
  clip's end; costguard counts only non-"same" shots and reconcile does not flag it. Small money, paid twice.

### R11. A public comment can be posted twice, and its retries can eat the upload quota - ladder.py:585-606 own_comment (LIKELY)
State is saved once after the loop: a raise for the next row, a cut job or a POST that succeeds but times out -> the next
pass posts the same comment again. A refused insert is retried every 30-minute tick for 48 h, about 4,900 quota units per
Short against 10,000 a day, with no drift.yt_allowed guard. SHORT_OWN_COMMENT_ON ships TRUE (FIRST_COMMENT_ON ships off
pending a policy review).

### R12. Smaller
- coldstart.py:60: "a new opening, first line and title form each time" - format C has one hook kind and B's title form never
  changes; COLD_WHY outlives cold start up to a day (shortab.views and shortseat read COLD.mode() unguarded).
- coldstart.py:39 cold_why: one Short's Analytics reading decides the cause for all three.
- contract.py:1028: an unmeasured loudness is written "the Short is None LUFS loud, outside -16 to -12".
- manage.py:155-163 _held_young: the summary row is written before the notes are marked, in one try - if the notes update
  fails, it repeats every tick; at Resume two "Old items closed" rows appear (lapse and _held_young). Old HELD videos stay
  HELD with no tap, and owner_view.today lists them as in progress.
- shorts2 hand_again: when made and ts both fail parse_iso (Z form only), born is None and the Short is handed over at any age.
- hdgate.py:164-171 (older code): every WAITING Short is finished at the first tick after Resume, whatever its age.

### Checked and found sound
- (d) shorthook.py: no double payment on a VOICE_WAITING retry (score and tries come from the row), never holds a Short, a
  failed or empty judge leaves the script unchanged, calls logged via models.ask -> core.cost, line short_hook_score in
  costguard.py:331-335. month_fit(4, 12) with defaults on the 1st: need Rs 4,912, room Rs 5,460, fits, no yield. Watch: the
  judge's cost line counts 1,100 output tokens but its limit is 3,000 with thinking (worst about Rs 3.6 a call).
  With SHORT_HOOK_TRIES above 0 (ships 0) a rewrite is checked by shortseat only, not against the drawn hook kind.
- (e) the title arms: both statement sentences are swapped in the A and C briefs; the arm is never a hold.
- Earlier suspicions now fixed: SHORT_VOICE_BY_S 0.4 is only an aim, the hold is at SHORT_VOICE_HOLD_S 1.0; end_db None is
  aim-only, no longer a gate.

## E1. THE UNIT TESTS (six shards running since 08:46 UTC; the rehearsal started 09:05 UTC)
### First: round 1's reds run again alone on ddff245a (no fonts folder, WI_NO_SKIPS=1, real clock 13 Dec)
The 4 date tests, both t13 idle-tick tests and the whole of test_v12_b10.py are GREEN now (test_partb_to.py, test_third_t13.py,
test_v12_b10.py, test_joinb j7: 155 passed). Two REDS:

E1-1. tests/test_partb_to.py::test_to2_a_tweak_with_red_checks_is_tried_daily_only_inside_its_7_days
  AssertionError: {'id': ..., 'created': '2026-12-05T20:48:04Z', 'kind': 'build_ready', ...} assert ('LAPSED' == 'DEFAULTED')
  Cause: the test ages the card 7.5 days and then jumps the clock 8 days in one step; to DASH1 L that is a pause - the card is
  then 15.5 days old and more than 48 h late, so it lapses instead of reaching build_ready's own 7-day close. In running, the
  tick meets the renewed day's end within 30 minutes. The product is right here; the test's jump is not a running tick.
  TEST-ONLY MEND (test_partb_to.py: 26 passed; Plan Guard GREEN): the tick after the renewed day ends.
```
diff --git a/tests/test_partb_to.py b/tests/test_partb_to.py
index ff3c040..5bc0c66 100644
--- a/tests/test_partb_to.py
+++ b/tests/test_partb_to.py
@@ -109,7 +109,7 @@ def test_to2_a_tweak_with_red_checks_is_tried_daily_only_inside_its_7_days(githu
     monkeypatch.setattr(BLD, "pr_state", lambda n: {"merged": False, "state": "open", "checks": "red"})
     _age(aid, 1.0); NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=25))
     c = _card(aid); assert c["status"] == "OPEN" and c["text"].endswith("Not merged yet: a check failed.") and c["expires_at"], c      # tried again in 24 h
-    _age(aid, 7.5); NT.expire_defaults(now=core.now_utc() + dt.timedelta(hours=24 * 8))
+    _age(aid, 7.5); NT.expire_defaults(now=core.parse_iso(_card(aid)["expires_at"]) + dt.timedelta(minutes=30))      # the tick after its renewed day ends (a jump of 8 days is a pause: DASH1's lapse)
     c = _card(aid); assert c["status"] == "DEFAULTED" and c["answer"].startswith("closed after 7 days with no answer"), c     # never re-fired for ever
 
 
```

E1-2. tests/test_v12_owner.py::test_every_decision_has_a_plain_name
  AssertionError: ['cold_start', 'lapsed'] - set(NT.NAMES) == set(asked) fails: Extra items in the left set: 'lapsed', 'cold_start'
  Cause: notify.py:74-75 gives two INFORM kinds a plain name ("Shorts not shown yet", "Old items closed"); the test demands the
  names be exactly the asked kinds. The names are right for him (both rows show on his screens); the 77 asked kinds are unchanged.
  TEST-ONLY MEND (passes; the extras named one by one, so a third unnamed extra still fails):
```
diff --git a/tests/test_v12_owner.py b/tests/test_v12_owner.py
index b2054f1..7753072 100644
--- a/tests/test_v12_owner.py
+++ b/tests/test_v12_owner.py
@@ -1004,7 +1004,7 @@ def test_every_decision_has_a_plain_name():
     name of its own within WhatsApp's 24 characters - never the code's word ("Floor eye", "Hd blocked", "Ypp tier"); a kind outside the table keeps
     its own word with spaces."""
     asked = [k for k, (c, _g) in NT.KINDS.items() if c in (NT.ALARM, NT.HOLD, NT.CARD)]
-    assert len(asked) == 77 and "input_unread" in asked and set(NT.NAMES) == set(asked), sorted(set(asked) ^ set(NT.NAMES))      # the join: + shorts_kept (the MEND list's card: Shorts are being kept), 71 -> 72; U1b finding 4: 49 -> 50; DRAWN-b L3 look_hold: 50 -> 51 (re-counted on the U1 stack, RB-U1-d)      # RB-U2-V4c: V4c adds audit_p0 (HOLD, step 13) and feature_b (CARD, step 16): 51 -> 53 (a pin moved BY DESIGN; V4c on its own base: 48 -> 50)      # RB-U3-DRIFT-1: DRIFT adds watch_blind (CARD, the outside check that could not look twice): 53 -> 54 (a pin moved BY DESIGN; DRIFT on its own base: 49 -> 50)      # RB-U3-DRIFT-2: DRIFT-2 adds text_model_new and model_preview_only (both CARD): 54 -> 56 (a pin moved BY DESIGN; DRIFT-2 on its own base: 50 -> 52)      # RB-U3-DRIFT-3: DRIFT-3 adds text_model_price (CARD): 56 -> 57 (a pin moved BY DESIGN; DRIFT-3 on its own base: 52 -> 53)      # RB-U3-DRIFT-6: DRIFT-5 adds text_model_switch, text_model_back, model_rerouted and DRIFT-6 adds api_drift, search_lost (all CARD): 57 -> 62 (a pin moved BY DESIGN; DRIFT-6 on its own base: 53 -> 58)      # RB-U3-DRIFT-7: DRIFT-7 adds yt_quota (CARD): 62 -> 63 (a pin moved BY DESIGN; DRIFT-7 on its own base: 58 -> 59)      # RB-U3-DRIFT-8: DRIFT-8 adds google_testing and token_undated (CARD): 63 -> 65 (a pin moved BY DESIGN; DRIFT-8 on its own base: 59 -> 61)      # RB-U3-DRIFT-9: DRIFT-9 adds voice_gone and clip_family_new (CARD): 65 -> 67 (a pin moved BY DESIGN; DRIFT-9 on its own base: 61 -> 63)      # RB-U3-DRIFT-10: DRIFT-10 adds google_signin_dead (CARD, a Google sign-in that stopped): 67 -> 68 (a pin moved BY DESIGN; DRIFT-10 on its own base: 63 -> 64)      # RB-B10I-3: B10 step 11 adds duty (CARD, a dated duty of his, in WAITS - whatifs/org/duties.py): 68 -> 69 (a pin moved BY DESIGN; B10 on its own base: 68 -> 69)      # JOB 4B F3: short_title 69 -> 70; F4: voice_trial 70 -> 71      # tools V5: voice_budget (CARD, the budget card of the new voice and sound): the tools join 72 -> 73 (a pin moved BY DESIGN; on its own base 71 -> 72)      # TOOLS I2 (item 630, AMENDMENT 1): build_wait (CARD, a build that waits for the 1st): the tools join 73 -> 74 (a pin moved BY DESIGN; on its own base 71 -> 72)      # ROLES B5 (item 639): push (CARD, the push's one card): the tools join 74 -> 75 (a pin moved BY DESIGN; on its own base 71 -> 72)      # JOB 19 (1): + recharge (CARD, a provider says its balance ran out): 75 -> 76 (a pin moved BY DESIGN; Duet's 847c53e on its base: 72 -> 73)      # TOOLS JOIN PART B (the join): R's recharge AND M's budget (the tools join part B h2: the one plain line while a tool waits for money) both: 76 -> 77 (a pin moved BY DESIGN at the join; each on its own base 75 -> 76)
+    assert len(asked) == 77 and "input_unread" in asked and set(NT.NAMES) == set(asked) | {"cold_start", "lapsed"}, sorted(set(asked) ^ set(NT.NAMES))      # 21E: two INFORM rows with a plain name of their own (U5 cold start, DASH1 lapsed)      # the join: + shorts_kept (the MEND list's card: Shorts are being kept), 71 -> 72; U1b finding 4: 49 -> 50; DRAWN-b L3 look_hold: 50 -> 51 (re-counted on the U1 stack, RB-U1-d)      # RB-U2-V4c: V4c adds audit_p0 (HOLD, step 13) and feature_b (CARD, step 16): 51 -> 53 (a pin moved BY DESIGN; V4c on its own base: 48 -> 50)      # RB-U3-DRIFT-1: DRIFT adds watch_blind (CARD, the outside check that could not look twice): 53 -> 54 (a pin moved BY DESIGN; DRIFT on its own base: 49 -> 50)      # RB-U3-DRIFT-2: DRIFT-2 adds text_model_new and model_preview_only (both CARD): 54 -> 56 (a pin moved BY DESIGN; DRIFT-2 on its own base: 50 -> 52)      # RB-U3-DRIFT-3: DRIFT-3 adds text_model_price (CARD): 56 -> 57 (a pin moved BY DESIGN; DRIFT-3 on its own base: 52 -> 53)      # RB-U3-DRIFT-6: DRIFT-5 adds text_model_switch, text_model_back, model_rerouted and DRIFT-6 adds api_drift, search_lost (all CARD): 57 -> 62 (a pin moved BY DESIGN; DRIFT-6 on its own base: 53 -> 58)      # RB-U3-DRIFT-7: DRIFT-7 adds yt_quota (CARD): 62 -> 63 (a pin moved BY DESIGN; DRIFT-7 on its own base: 58 -> 59)      # RB-U3-DRIFT-8: DRIFT-8 adds google_testing and token_undated (CARD): 63 -> 65 (a pin moved BY DESIGN; DRIFT-8 on its own base: 59 -> 61)      # RB-U3-DRIFT-9: DRIFT-9 adds voice_gone and clip_family_new (CARD): 65 -> 67 (a pin moved BY DESIGN; DRIFT-9 on its own base: 61 -> 63)      # RB-U3-DRIFT-10: DRIFT-10 adds google_signin_dead (CARD, a Google sign-in that stopped): 67 -> 68 (a pin moved BY DESIGN; DRIFT-10 on its own base: 63 -> 64)      # RB-B10I-3: B10 step 11 adds duty (CARD, a dated duty of his, in WAITS - whatifs/org/duties.py): 68 -> 69 (a pin moved BY DESIGN; B10 on its own base: 68 -> 69)      # JOB 4B F3: short_title 69 -> 70; F4: voice_trial 70 -> 71      # tools V5: voice_budget (CARD, the budget card of the new voice and sound): the tools join 72 -> 73 (a pin moved BY DESIGN; on its own base 71 -> 72)      # TOOLS I2 (item 630, AMENDMENT 1): build_wait (CARD, a build that waits for the 1st): the tools join 73 -> 74 (a pin moved BY DESIGN; on its own base 71 -> 72)      # ROLES B5 (item 639): push (CARD, the push's one card): the tools join 74 -> 75 (a pin moved BY DESIGN; on its own base 71 -> 72)      # JOB 19 (1): + recharge (CARD, a provider says its balance ran out): 75 -> 76 (a pin moved BY DESIGN; Duet's 847c53e on its base: 72 -> 73)      # TOOLS JOIN PART B (the join): R's recharge AND M's budget (the tools join part B h2: the one plain line while a tool waits for money) both: 76 -> 77 (a pin moved BY DESIGN at the join; each on its own base 75 -> 76)
     for k in asked:
         n = NT.name(k); assert n == NT.NAMES[k] and 3 < len(n) <= 24 and "_" not in n and n[0].isupper(), (k, n)
     assert NT.name("floor_eye") == "Watch before it posts" and NT.name("hd_blocked") == "Video kept private" and NT.name("ypp_tier") == "Apply for monetisation"
```

E1-3 (PRODUCT, money - THE MOST SERIOUS RED OF THIS HEAD). Six red tests, one cause: the new first-line score (UPDATE2 H2,
SHORT_HOOK_SCORE_ON ships TRUE; costguard line short_hook_score, 1 judge call at Rs 1.4256 per Short). With SHORT_HOOK_SCORE_ON
FALSE all six are green (tests/test_tools_partb_money.py: 17 passed; the two joinb tests pass). Commit 54c2bb0 is titled "a hook
call never costs a video its tools" - at his own Rs 5,800 it does:
- tests/test_tools_partb_money.py::test_h2_his_5800_the_tools_yield_in_order_and_every_short_is_made
  tests/test_tools_partb_money.py:96: Left contains 2 more items, first extra item: 'sound_variety' (['sound_variety', ..., 'voice_long'])
  At Rs 5,800 two more tools yield than before: the Shorts' sound variety and the long video's voice.
- tests/test_tools_partb_money.py::test_h8_the_push_january_is_9000_all_in_and_its_shorts_are_priced
  tests/test_tools_partb_money.py:253: 8750 == 8720 (G.month_need_inr()) - the push January needs Rs 30 more (its Shorts' judge calls).
- tests/test_tools_partb_money.py::test_count_never_reduced_his_5800_in_january_the_reserve_bridges_and_the_card_goes_once
  tests/test_tools_partb_money.py:272: assert ('A2027010112000000000003' is None) - a second yield card goes to him in January.
- tests/test_tools_partb_money.py::test_t11_the_plan_counts_every_music_length_a_formats_band_reaches
  tests/test_tools_partb_money.py:150: assert ([]) - format B's Short no longer carries its sound line (the sound yielded).
- the two tests/test_joinb.py tests below.
The new line: score (UPDATE2 H2, SHORT_HOOK_SCORE_ON ships TRUE; costguard line short_hook_score, 1 judge call at Rs 1.4256 per Short).
- tests/test_joinb.py::test_j3_the_yield_line_the_budget_card_and_the_alarm_offer_one_figure_even_with_the_library_full
  tests/test_joinb.py:234: AssertionError: (6375, 6380) - assert 6375 == 6375 and 6380 <= 6375 (G.month_need_inr(now=DEC))
  The fault: with the sound library full, a full December now needs Rs 6,380, and the highest figure his budget card, the
  yield line and the alarm can offer is Rs 6,375 (G.cells_most_inr / budget_figure). So the card tells him "Tap Set Rs 6,375"
  for a month that does not fit at Rs 6,375 - a false message on his money, and the month must yield after he did as told.
  With SHORT_HOOK_SCORE_ON FALSE the need is about Rs 6,363 and the test is green.
  Mend: the desk's choice, a product change - let budget_figure / cells_most_inr reach the month's real need (with the hook
  line), or make room for the line inside the old ceiling. Not mine to pick: both move a money limit.
- tests/test_joinb.py::test_j7_guard_b_at_5800_in_january_a_repair_starts_from_the_free_part_and_the_bridge_stays
  tests/test_joinb.py:285: AssertionError: {'room_inr': 4890.0, ...} assert (78.0 == 61)
  The reserve's bridge for January at Rs 5,800 is now Rs 78: Rs 61 + 12 Shorts x Rs 1.43 (with the hook score off it is 61
  again and the test passes). The rest of the guard holds at 78 (the month fits, all 12 Shorts, the repair starts).
  TEST-ONLY MEND, only if the desk keeps the hook line as it is (it is a fixed number moving with a new line, not a limit):
```
diff --git a/tests/test_joinb.py b/tests/test_joinb.py
index d795263..b31ea2f 100644
--- a/tests/test_joinb.py
+++ b/tests/test_joinb.py
@@ -278,11 +278,11 @@ def test_j7_guard_a_at_6375_with_the_reserve_unspent_a_repair_starts_with_no_car
 
 
 def test_j7_guard_b_at_5800_in_january_a_repair_starts_from_the_free_part_and_the_bridge_stays(setting, monkeypatch):
-    """Guard (b): Rs 61 of the reserve bridges January at Rs 5,800; the repair starts from the free part; afterwards the month still fits (all 12 Shorts)
+    """Guard (b): Rs 78 of the reserve bridges January (21E: Rs 61 before UPDATE2 H2 - the first-line judge, 12 Shorts x Rs 1.43) at Rs 5,800; the repair starts from the free part; afterwards the month still fits (all 12 Shorts)
     and the reserve still covers the bridge."""
     from tests.test_tools_partb_money import JAN
     BLD, started = _repair_door(setting, monkeypatch, JAN, 5800)
-    sp0 = G.split(); assert sp0["reserve_bridge_inr"] == 61 and sp0["fits"] and sp0["fit"] == 12, sp0
+    sp0 = G.split(); assert sp0["reserve_bridge_inr"] == 78 and sp0["fits"] and sp0["fit"] == 12, sp0
     assert G.build_room_inr() < BLD.est_inr() <= G.build_room_inr(repair=True), (G.build_room_inr(), G.build_room_inr(repair=True))
     assert BLD.request_build("REPAIR. a traceback", "repair") and len(started) == 1 and not _waits(), (started, _waits())
     sp1 = G.split()
```

E1-4 to E1-7: seven more reds, found early by the calendar run and then run on the real clock (13 Dec): all seven are red today,
in the plain suite too. All are tests not moved with a deliberate change of this head; the product does what its commit says.
Each mend is TEST-ONLY and tested on ddff245a (the four files pass whole; Plan Guard GREEN with all of them in).

E1-4. tests/test_partb_d_release.py::test_d2_his_good_his_silence_and_the_sweep_send_nothing_when_a_look_could_not_look
  tests/test_partb_d_release.py:37: AssertionError: ('silence', 'AWAITING_APPROVAL') assert 'AWAITING_APPROVAL' == 'HELD (short_look)'
  Cause: "his silence" is played as one jump of 80 h; to DASH1 L that is a pause (more than CARD_LAPSE_H 48 h late), so the card
  is given a fresh window and nothing runs. The same as E1-1. Mend: the tick after its time ends (4 passed, 452 s).
```
diff --git a/tests/test_partb_d_release.py b/tests/test_partb_d_release.py
index 9777f5d..b20f55c 100644
--- a/tests/test_partb_d_release.py
+++ b/tests/test_partb_d_release.py
@@ -31,9 +31,9 @@ def test_d2_his_good_his_silence_and_the_sweep_send_nothing_when_a_look_could_no
     for sid, how in (("SH209912120911", "good"), ("SH209912120912", "silence"), ("SH209912120913", "sweep")):
         n = _eye_short(monkeypatch, setting, sid); _void_look(sid); card = _cards(sid, "special_ready")[0]
         if how == "good": said = NT.answer(card["id"], f"SPECIAL GOOD {sid}")
-        elif how == "silence": NT.expire_defaults(core.now_utc() + dt.timedelta(hours=80)); said = _cards(sid, "special_ready")[0]["status"]
+        elif how == "silence": NT.expire_defaults(core.parse_iso(card["expires_at"]) + dt.timedelta(minutes=30)); said = _cards(sid, "special_ready")[0]["status"]
         else: core.store().update("Owner_Actions", "id", card["id"], {"status": "DEFAULTED"}); said = SP.ready_sweep()
-        assert n == {"youtube": 0, "instagram": 0, "facebook": 0}, (how, n, said)                                   # FAILED before: posted on all three
+        assert n == {"youtube": 0, "instagram": 0, "facebook": 0}, (how, n, said)                                   # FAILED before: posted on all three (21E: silence = the tick after its time ends; 80 h at once is a pause to DASH1 L)
         row = _row(sid); assert row["status"] == "HELD (short_look)" and SH._kept(row) and not row["yt_id"], (how, row["status"])      # kept: it costs the month no Short
         held = _cards(sid, "special_held"); assert len(held) == 1 and "kept, not posted" in held[0]["text"], (how, held)              # the one held line he knows
         assert all(r["state"] == REL.SKIPPED and r["checked"] for r in REL.records(sid)), (how, REL.records(sid))                   # nothing left for settle to send
```

E1-5. tests/test_patch2_owner.py::test_an_idea_card_on_the_page_shows_the_words_its_tap_builds and
      tests/test_patch2_owner.py::test_the_older_docket_shows_the_words_its_idea_tap_builds
  tests/test_patch2_owner.py:31: assert 'Build this? ...ay on record.' == 'Build this? ... and make its' (+ " Build it: the pipeline
  writes this change (about Rs 148, at most Rs 198, ...) ... Not now: nothing is built; your words stay on record.")
  tests/test_patch2_owner.py:53: AssertionError: (745, 500)
  Cause: DASH1 B1 (c3e4aa3) puts notify.tap_words after the card's words. The words the tap builds are still whole and first,
  and the tap still builds exactly them. Mend: each assertion keeps its exact form with tap_words after it (7 passed).
  (Note R7: for an idea the model marks tweak, those same tap words are not true - the review's finding, not this test's.)
```
diff --git a/tests/test_patch2_owner.py b/tests/test_patch2_owner.py
index 5524285..d351ce8 100644
--- a/tests/test_patch2_owner.py
+++ b/tests/test_patch2_owner.py
@@ -14,6 +14,10 @@ def _desk_idea(n):
     """An idea row as the desk writes it (whatifs/org/desk.py 517): 300 characters of his line in its text, 500 in its key."""
     return NT.send("idea", f"Build this? {LINE[:300]}", TAPS, tier="week", dedupe_key=f"idea|desk{n}|" + json.dumps({"spec": LINE, "kind": "feature"}))
 
+def _tw(aid):
+    """21E: DASH1 B1 puts what each tap does after the card's words (notify.tap_words) - the words the tap builds stay whole before it."""
+    return " " + NT.tap_words(next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid))
+
 def _build_calls(monkeypatch):
     """Every build a tap starts, as (kind, words) - whatever road starts it (route's own, or the row's handler: both import builds.request_build)."""
     import whatifs.builds as BD
@@ -28,10 +32,10 @@ def test_an_idea_card_on_the_page_shows_the_words_its_tap_builds(monkeypatch, se
     setting("TWO_SCREENS_ON", "TRUE")
     aid = _desk_idea(7)
     card = next(c for c in DS._groups(True)["inputs"] if c["id"] == aid)
-    assert card["text"] == f"Build this? {LINE}" and card["verbs"] == {"Build it": f"ACT|{aid}|0", "Not now": f"ACT|{aid}|1"}, card
+    assert card["text"] == f"Build this? {LINE}" + _tw(aid) and card["verbs"] == {"Build it": f"ACT|{aid}|0", "Not now": f"ACT|{aid}|1"}, card
     calls = _build_calls(monkeypatch)
     assert DS.route(card["verbs"]["Build it"]) == (True, "build started")
-    assert calls == [("feature", LINE)] and card["text"] == f"Build this? {calls[0][1]}", calls
+    assert calls == [("feature", LINE)] and card["text"] == f"Build this? {calls[0][1]}" + _tw(aid), calls
     assert all(c["id"] != aid for c in DS._groups(True)["inputs"])                                          # answered: the card is gone
 
 
@@ -50,9 +54,9 @@ def test_the_older_docket_shows_the_words_its_idea_tap_builds(monkeypatch, setti
         card = cards[aid]; calls.clear()
         assert card["verbs"]["Build it"] == f"ACT|{aid}|0" and card["title"] == card["why"][:90], card
         assert DS.route(card["verbs"]["Build it"]) == (True, "build started") and len(calls) == 1, calls
-        assert card["why"] in (calls[0][1], f"Build this? {calls[0][1]}"), (len(card["why"]), len(calls[0][1]))
-    assert cards[keyed]["why"] == f"Build this? {LINE}" and len(cards[keyed]["why"]) == 512
-    assert cards[own]["why"] == calls[0][1] and len(cards[own]["why"]) == 1230
+        assert card["why"] in (calls[0][1] + _tw(aid), f"Build this? {calls[0][1]}" + _tw(aid)), (len(card["why"]), len(calls[0][1]))
+    assert cards[keyed]["why"] == f"Build this? {LINE}" + _tw(keyed) and len(cards[keyed]["why"]) == 512 + len(_tw(keyed))
+    assert cards[own]["why"] == calls[0][1] + _tw(own) and len(cards[own]["why"]) == 1230 + len(_tw(own))
 
 
 # ------------------------------------------------------------------ O3: one unread record keeps the other; the unknown one is neither done nor told
```

E1-6. tests/test_third_f10.py::test_f10_the_time_of_a_long_default_is_whole_in_his_list and
      tests/test_third_f10.py::test_f10_the_row_as_whatsapp_gets_it_ends_on_the_whole_time
  tests/test_third_f10.py:17: ('nothing changes; it is reported in the morning message', 'Its time ended: nothing changes; ...')
  tests/test_third_f10.py:27: ' in the morning message' != ' at Sat 12 Dec, 9:58 am'
  Cause: DATE-BOUND. The row's time is fixed at 12 Dec 09:58 IST; since that passed, DASH1 L (wa.py:189) rightly shows "Its time
  ended". Mend: the test holds its own clock before that time (2 passed).
```
diff --git a/tests/test_third_f10.py b/tests/test_third_f10.py
index c098317..9c13880 100644
--- a/tests/test_third_f10.py
+++ b/tests/test_third_f10.py
@@ -1,12 +1,20 @@
 """THIRD PR (the desk, 12 Dec 2026; Duet's review of 7a5a1fa, finding 10): his WhatsApp list of the decisions that wait shows each card's default
 "at <his time>" (wa._decision); a list row's description is cut at 72 characters (wa.send_list), so a long default lost the time - "... message at
 Sat 12 Dec, 9:" for the cards' own fallback default. The time is always whole: a long default is shortened at a word, with "...", never the time."""
+import datetime as dt
+import pytest
 from whatifs import notify as NT
 from whatifs import wa as WA
 
 AT = "2026-12-12T04:28:00Z"        # 9:58 am in India
 
 
+@pytest.fixture(autouse=True)
+def _clock_before_at(monkeypatch):
+    """21E: the row's time is still ahead (the tests were written on 12 Dec; past AT, DASH1 L shows "Its time ended")."""
+    monkeypatch.setattr(NT, "now_utc", lambda: dt.datetime(2026, 12, 12, 3, 0, tzinfo=dt.timezone.utc))
+
+
 def _row(default): return {"id": "A-F10", "kind": "push", "default_action": default, "expires_at": AT}
 
 
```

E1-7. tests/test_tools_v_eleven.py::test_v1_past_the_months_stop_the_voice_is_googles_and_one_plain_note_tells_him and
      tests/test_tools_v_eleven.py::test_v3_any_piece_missing_or_the_caps_make_the_whole_bed_code_made
  tests/test_tools_v_eleven.py:195: assert (True and True is False) where True = EL.wanted(); :326: assert (True is False)
  Cause: THE ONE PR V1 (bc73b49) moved ELEVEN_MONTH_USD from 6 to 10; the figures in these tests (5.99 + 0.02, 4.5) were the
  stop at 6. Mend: these two tests set the stop they were written for; what they prove (the stop, the note, the voice first) is
  unchanged (19 passed).
```
diff --git a/tests/test_tools_v_eleven.py b/tests/test_tools_v_eleven.py
index 1cbd8fc..6929992 100644
--- a/tests/test_tools_v_eleven.py
+++ b/tests/test_tools_v_eleven.py
@@ -191,6 +191,7 @@ def test_v1_the_cache_never_pays_twice_and_is_keyed_by_engine_model_voice_text_a
 
 # ------------------------------------------------------------------ V1 (d): the month stop and its ONE plain note
 def test_v1_past_the_months_stop_the_voice_is_googles_and_one_plain_note_tells_him(tmp_path, fal, setting):
+    setting("ELEVEN_MONTH_USD", "6")      # 21E: the stop these figures were written for (THE ONE PR V1 ships 10: the stop itself is what this test proves)
     core.cost("eleven_tts", "fal", 70000, 5.99, "OLD"); core.flush_costs()
     assert EL.wanted() and EL.door(0.02)[0] is False                                        # the door: what is left cannot pay this narration
     v = voice_of(script("A"), "SHEL5A", tmp_path)
@@ -322,7 +323,7 @@ def test_v3_any_piece_missing_or_the_caps_make_the_whole_bed_code_made(tmp_path,
         setting("ELEVEN_SOUND_USD_MONTH", "0.5"); n = len(rows("eleven_sound"))
         p = AB.music_bed(31.0, [4.0, 9.5], "SHCAP", str(tmp_path / "cap.wav"), sounds=SOUNDS)[0]
         assert np.array_equal(sf.read(p)[0], code("SHCAP", "c2.wav")) and len(rows("eleven_sound")) == n      # the sound's month cap: nothing bought
-        setting("ELEVEN_SOUND_USD_MONTH", "1.5"); core.cost("eleven_tts", "fal", 60000, 4.5, "V"); core.flush_costs()
+        setting("ELEVEN_SOUND_USD_MONTH", "1.5"); setting("ELEVEN_MONTH_USD", "6"); core.cost("eleven_tts", "fal", 60000, 4.5, "V"); core.flush_costs()      # 21E: the stop of these figures (ships 10)
         assert EL.door(0.6, "sound")[0] is False and "voice keeps" in EL.door(0.6, "sound")[1]      # the voice has first call on the month's money
         monkeypatch.setattr(EL, "music", lambda pieces, n: np.asarray(pieces["music"][:n], np.float64) * 40)      # a bed so loud no accent stands out
         setting("ELEVEN_MONTH_USD", "50"); p = AB.music_bed(31.0, [4.0, 9.5], "SHLOUD", str(tmp_path / "loud.wav"), sounds=SOUNDS)[0]
```
Seen while E1-7 ran: the agent proxy refused three connections to trends.google.com from this machine during that minute. Six
shards and the calendar run were running beside it, so I cannot yet say which test reached for a real service; I will look.

E1-8. Two more stale tests of DASH1 L (the same class as E1-1 and E1-4):
- tests/test_mend_11dec.py::test_k12_a_default_never_says_ran_by_default_for_a_refused_merge_and_never_expires_while_open
  tests/test_mend_11dec.py:418: 'OPEN' and False - the text is still 'Change #21 (tweak) is built and its checks are running. ...'
  Cause: one jump of 8 days (_later(24 * 8)) is a pause to DASH1 L: the cards are renewed and nothing runs.
- tests/test_mend2_11dec.py::test_m5_the_research_job_has_no_road_to_a_merge_or_a_build_start_and_the_tick_merges_on_its_pass
  tests/test_mend2_11dec.py:298: [('merge', '41')] == [('merge', '41'), ('merge', '42')] - Right contains ('merge', '42')
  Cause: DATE-BOUND and DASH1 L: the tweak's card expiry is fixed at 2026-12-01, now 12 days late, so it is renewed, not merged.
TEST-ONLY MEND (both files whole: 46 passed): the tick after each card's time ends; an expiry just past.
```
diff --git a/tests/test_mend2_11dec.py b/tests/test_mend2_11dec.py
index d508b9b..812110b 100644
--- a/tests/test_mend2_11dec.py
+++ b/tests/test_mend2_11dec.py
@@ -282,7 +282,7 @@ def test_m5_the_research_job_has_no_road_to_a_merge_or_a_build_start_and_the_tic
     monkeypatch.setenv("GH_REPO", "owner/repo"); monkeypatch.setenv("GH_MERGE_TOKEN", "merge-token-of-the-tick"); setting("AUTO_MERGE_TWEAKS_ON", "TRUE")
     t1 = _code_ticket("D12", "Add a sound check for the pause before a punchline"); EXE.apply(MEM.get(t1["id"]))      # the tick's D12 run started a build
     BLD.build_ready("41", "feature", "", EXE._get(t1["id"], core.store())["request_id"]); pr["41"] = {"checks": "green"}      # its pull request: open, every check green, inside the scope
-    aid = BLD.build_ready("42", "tweak"); core.store().update("Owner_Actions", "id", aid, {"expires_at": "2026-12-01T00:00:00Z"})      # a tweak's card past its auto-merge time
+    aid = BLD.build_ready("42", "tweak"); core.store().update("Owner_Actions", "id", aid, {"expires_at": core.iso(core.now_utc() - dt.timedelta(minutes=5))})      # a tweak's card past its auto-merge time (21E: just past - a date 12 days gone is a pause to DASH1 L)
     t2 = _code_ticket("D2", "Add a sound check for the breath before a reveal")                 # a code ticket in D2's own inbox
     st = core.store(); row1, led1, cards, n = dict(EXE._get(t1["id"], st)), [r for r in st.rows("Lever_Changes") if r["ticket_id"] == t1["id"]], st.rows("Owner_Actions"), len(calls)
     assert row1["state"] == "pr_open" and calls == [("dispatch", "claude-build.yml")]
diff --git a/tests/test_mend_11dec.py b/tests/test_mend_11dec.py
index 2b3c16a..21a0c6a 100644
--- a/tests/test_mend_11dec.py
+++ b/tests/test_mend_11dec.py
@@ -1,6 +1,6 @@
 """THE MEND LIST after the one review (desk e60af892, 11 Dec 2026; NOTES/LIVE_AUDIT/MEND_BRIEF.md): K1 the release rule holds for every Short; K2 the
 three honest states of a row that is not PASS; K3 a kept Short costs him no Short; K4..K9 and K11 the stranger's eye. Every rule through the real code path."""
-import json
+import datetime as dt, json
 from whatifs import core, notify as NT, contract as CON
 from tests.test_v12_owner import _short8, _cards8, _sp_row, _gates8, _GATES8, _SC8, _later
 
@@ -413,7 +413,7 @@ def test_k12_a_default_never_says_ran_by_default_for_a_refused_merge_and_never_e
     BD.ensure_registered(); tw = _merge_cards(monkeypatch, setting, "21", kind="tweak")["21"]; ft = _merge_cards(monkeypatch, setting, "22", "23")
     monkeypatch.setattr(BD, "merge_pr", lambda n, why="owner": (False, f"#{n} not merged: checks are red"))
     monkeypatch.setattr(BD, "pr_state", lambda n: {"merged": n == "23", "state": "closed" if n == "23" else "open", "checks": "red"})
-    NT.expire_defaults(now=_later(24 * 8))
+    for cid in (tw, ft["22"], ft["23"]): NT.expire_defaults(now=core.parse_iso(_card(cid)["expires_at"]) + dt.timedelta(minutes=30))      # 21E: the tick after each card's time ends (8 days at once is a pause to DASH1 L)
     c = _card(tw)
     assert c["status"] == "OPEN" and c["text"].endswith("Not merged yet: a check failed.") and c["expires_at"], c          # tried again in 24 h, never "ran by default"
     c = _card(ft["22"]); assert c["status"] == "OPEN" and c["expires_at"] and BD._left_h(c) > 0, c            # open on GitHub: it waits - TO2 (a pin moved BY DESIGN): until its 7 days from the card end, then the change and the card close (tests/test_partb_to.py)
```

### The free rehearsal on ddff245a (fonts folder in, as shard 1 has it): GREEN, rc 0, 979 s.

E1-3 WIDENED AGAIN (the six shards on ddff245a, 13 Dec ~10:15 UTC): four more red tests in tests/test_tools_partb_money.py,
the same one cause. Each is red as shipped and green with SHORT_HOOK_SCORE_ON FALSE (the four together: 4 failed -> 4 passed):
- test_h8_the_standing_need_is_the_seed_and_under_his_ceiling
  tests/test_tools_partb_money.py:203: (2026-12-15 12:00 UTC, 6380) assert 6380 == 6370
  The clearest form of the fault: the default month now needs Rs 6,380, above the shipped BUDGET_FLOOR_INR = BUDGET_CEILING_INR
  = Rs 6,370 and above the most his cells can offer (G.cells_most_inr() = Rs 6,375). Out of the box the month does not fit.
- test_h8_at_6375_with_an_empty_library_in_a_full_month_everything_is_paid
  tests/test_tools_partb_money.py:214: y["off"] = {'sound_variety', 'voice_long'} - at Rs 6,375 two tools yield.
- test_h7_the_variety_yields_only_as_far_as_the_hero_needs
  tests/test_tools_partb_money.py:161: y["off"] = {'sound_variety', ..., 'voice_long'} where none should yield.
- test_h2_one_plain_line_names_the_tap_and_leaves_by_itself
  tests/test_tools_partb_money.py:121: after "Set Rs 6,375" the yields are not empty (the tap he is told to make does not fit).
So E1-3 is ten red tests. No test-only mend: the expected figures are his money limits. The mend stays the desk's (see above).

E1-9 (found in the re-run after the disk stretch; red alone too): two tests of tests/test_v12_owner.py
- tests/test_v12_owner.py::test_an_after_launch_note_says_what_it_asks_of_him
  tests/test_v12_owner.py:1503: assert '' == 'The department line is built. It speaks after about ten long videos: ...'
- tests/test_v12_owner.py::test_both_screens_show_the_same_and_what_ran_by_default
  tests/test_v12_owner.py:936: ... and snap["plan"]["department_line"]["note"] -> ''
Cause: commit 01c4fb4 (DASH1 P, his word of 13 Dec) empties the plan block's department-line note while DASH_TIDY_ON (whatifs/dash.py:403,
"its note is a builder's line, not his"); DASH_TIDY_ON ships TRUE. The tests still ask for the note in the plan block. Not a fault.
TEST-ONLY MEND: the plan's note is empty while DASH_TIDY_ON, and as before when it is FALSE. Green both ways (2 passed with the cell TRUE,
2 passed with it FALSE); the learning block's note is still asserted word for word.
```
diff --git a/tests/test_v12_owner.py b/tests/test_v12_owner.py
index b2054f1..f998b88 100644
--- a/tests/test_v12_owner.py
+++ b/tests/test_v12_owner.py
@@ -933,7 +933,7 @@ def test_both_screens_show_the_same_and_what_ran_by_default(monkeypatch, setting
     from whatifs import manage as MG                                                                    # the next five slots inside next_slots' 21 days (3 at one a week)
     assert snap["plan"]["slots"] and [s["at"] for s in snap["plan"]["slots"]] == [s.strftime("%Y-%m-%dT%H:%M:%SZ") for s in MG.next_slots(5)]
     assert snap["money"]["whatsapp"]["src"] and "cap" in snap["money"]["whatsapp"]
-    assert snap["learning"]["appetite"]["note"].endswith("It needs nothing from you.") and "batch" not in snap["learning"]["appetite"]["note"] and snap["plan"]["department_line"]["note"]      # FACE2 T5 (moved): the appetite reading has landed; never a batch name
+    assert snap["learning"]["appetite"]["note"].endswith("It needs nothing from you.") and "batch" not in snap["learning"]["appetite"]["note"] and (snap["plan"]["department_line"]["note"] == "") == core.S("DASH_TIDY_ON", bool)      # DASH1 P: no builder's note in the plan while tidy; FACE2 T5 (moved): the appetite reading has landed; never a batch name
 
 def test_no_number_without_its_source(monkeypatch, setting):
     """PART 6 (P13's lesson: never a number without its source). PLANTED: a research item with views and no `src` is left out of the snapshot and an
@@ -1500,7 +1500,7 @@ def test_an_after_launch_note_says_what_it_asks_of_him(setting):
     treasury's note, which names his own recharge, says what holds until then."""
     setting("TWO_SCREENS_ON", "TRUE"); s = DS.build_snapshot()
     assert s["learning"]["department_line"]["note"] == "The department line is built. It speaks after about ten long videos: each of its five numbers needs 4 new videos against 6 before. It needs nothing from you."
-    assert s["plan"]["department_line"]["note"] == s["learning"]["department_line"]["note"]
+    assert s["plan"]["department_line"]["note"] == ("" if core.S("DASH_TIDY_ON", bool) else s["learning"]["department_line"]["note"])      # DASH1 P: the plan block carries no builder's note while DASH_TIDY_ON
     assert s["learning"]["features"]["note"] == "The feature watch comes after the launch. It needs nothing from you."
     assert s["money"]["treasury"]["note"] == DS.NOTES["treasury_off"] == "The monthly recharge advice is switched off; the top-up reminders reach you as before."      # FACE2 T5 (moved): the treasury has landed; conftest runs RECHARGE_ADVICE_ON FALSE, so the note says what holds (its ON words: tests/test_face2.py T5)
     assert all("after the launch" not in n or "nothing from you" in n for n in DS.NOTES.values()), DS.NOTES
```

### The six shards on ddff245a
RESULT (checks.yml's way: six shards, WI_NO_SKIPS=1, no fonts folder, Python 3.11; started 08:41 UTC):
| shard | first pass                         | minutes |
| 1/6   | 7 failed, 761 passed, 217 errors   | 173     |
| 2/6   | 10 failed, 732 passed, 236 errors  | 162     |
| 3/6   | 5 failed, 702 passed, 248 errors   | 165     |
| 4/6   | 12 failed, 721 passed, 220 errors  | 170     |
| 5/6   | 12 failed, 694 passed, 245 errors  | 162     |
| 6/6   | 5 failed, 733 passed, 239 errors   | 167     |
Every error is "No space left on device" (my machine's disk, see the note below). Every id reported ERROR or FAILED was run again on
ddff245a: shards 2, 3, 5 (756 ids): 12 failed, 744 passed, 0 errors (49 min); shards 1, 4, 6 (700 ids): 11 failed, 689 passed,
0 errors (55 min). So the whole suite on ddff245a has 23 red tests and no others, all traced above: E1-1 (1), E1-2 (1), E1-3 (10,
the money fault), E1-4 (1), E1-5 (2), E1-6 (2), E1-7 (2), E1-8 (2), E1-9 (2). With the eight test-only mends, 13 of them are green;
the 10 of E1-3 wait on the desk's money decision.
DISK NOTE (my machine, not the product): around 11:00-11:30 UTC this machine's disk allowance ran out (old test folders from
earlier rounds in /tmp). Every shard took a stretch of "OSError: [Errno 28] No space left on device" errors (about 200-250 each) and the
calendar run of 1 Jan errored the same way. I cleared the old folders (27 GB free again). Nothing is counted from that stretch: every id a
shard reported as ERROR or FAILED is run again on ddff245a (same settings: WI_NO_SKIPS=1, no fonts folder), and 1 Jan runs again.
Shards 2, 3 and 5 ended (rc 1, 2 h 42 to 2 h 45). Their FAILED lines hold 17 ids I had not seen red before (v12_release, v12_repair_1..4, v12_owner, v12_money, v12_motion); they failed inside the disk-full stretch and are in the re-run with the rest - nothing is called a fault before the re-run says so. The shards' own time limit
(21000 s) was paused so that the slow machine cannot cut a shard short.
(results when they end)
## E2. THE CALENDAR (all six dates done)

How it runs: the clock door is time-machine (a Python package, pip-installed in the job's own venv): a pytest plugin travels the
whole test process to the date at pytest_configure, with the clock ticking (/home/claude/e2/dateplug.py; never the machine's clock).
What runs: the 236 test files that reach governor.py, push.py, finance.py, scoreboard.py, org/strategy.py, org/memos.py, notify.py or
manage.py. 175 of them (2,242 tests) run at every date; the 61 heavier ones that make whole productions (about 2 h a date on this
4-core machine beside the six shards) are left out at faked dates, and the date-bound helpers found below were traced into them by hand.
Left out: test_af_L2.py test_af_L7a.py test_finish_7dec_b.py test_job_imports.py test_join6_rewrite_slot.py test_join_11dec.py test_joinb.py test_mend2_11dec.py test_mend_11dec.py test_onepr_g.py test_partb_to.py test_partb_words.py test_patch1_publish.py test_pr10_machine_time.py test_red1_two_trials.py test_review1_b.py test_tools_partb_money.py test_tv_bad_day.py test_v10_growth.py test_v12_afb_bowner.py test_v12_b10.py test_v12_council_8.py test_v12_craftbook_f309.py test_v12_creative.py test_v12_cutdowns.py test_v12_desk9_11.py test_v12_drawn_b.py test_v12_exec.py test_v12_f305.py test_v12_floor.py test_v12_floor_holds.py test_v12_floor_report.py test_v12_hdgate.py test_v12_ladder.py test_v12_launch.py test_v12_layman.py test_v12_learn_1.py test_v12_learn_10.py test_v12_learn_16.py test_v12_look.py test_v12_money.py test_v12_motion.py test_v12_mru1e.py test_v12_opening_e2e.py test_v12_org.py test_v12_owner.py test_v12_pk.py test_v12_release.py test_v12_repair_9.py test_v12_strategy.py test_v12_u1fix_256.py test_v12_v4c_1.py test_v12_v4c_7.py test_v12_v5_8.py test_v810.py test_v82.py test_v83.py test_v87.py test_v89.py test_v891.py test_v94a.py
Order of the dates: 31 Dec 23:30, 1 Jan 00:30, 1 Feb 06:00, 14 Dec 00:30, 30 Jan 18:00, 13 Dec 15:00 (UTC).

### 31 Dec 2026 23:30 UTC: 12 failed, 2,229 passed, 1 skipped (86 min)
Seven of the twelve are red on the real clock too (E1-4 d2, E1-5 patch2_owner x2, E1-6 f10 x2, E1-7 eleven v1/v3): not date-only.
The other five are date-only:

E2-1 (DATE-BOUND TESTS THAT GO RED ON THE REAL CALENDAR ABOUT 20 DEC - mend before then). No product fault.
- tests/test_v12_learn_b8b.py::test_a_dropped_line_never_shifts_a_maker
  tests/test_v12_learn_b8b.py:167: assert [('', '')] == [('fable', 'sonnet')]
- tests/test_v12_learn_b8b.py::test_two_titles_of_one_rank_are_a_tie_never_the_first_listed
  tests/test_v12_learn_b8b.py:191: assert (0 == 3) - no challenger lines (9 candidates, not 12)
- tests/test_v12_learn_b8b.py::test_the_title_duel_wins_only_the_applied_title
  tests/test_v12_learn_b8b.py:212: 'The Sea Left And Nobody Told Us' in [] - the challenger's title never came
- tests/test_v12_fx_e.py::test_a_challengers_line_the_lab_did_not_choose_never_wins_the_hook_duel
  tests/test_v12_fx_e.py:214: 'Did the sea really leave for a day?' in set() - no challenger lines
- found by tracing the same kind of helper in a left-out file (red at 31 Dec, green on the real clock):
  tests/test_v12_launch.py::test_the_hook_card_adds_three_challenger_lines_before_the_blind_judging_the_judge_never_sees_a_family_and_one_row_says_who_won
  tests/test_v12_launch.py::test_the_title_card_joins_one_challenger_set_to_the_packagers_titles_only_when_drawn_and_its_lines_show_only_while_a_card_can_act
Cause: the helpers b8b._lane (tests/test_v12_learn_b8b.py:25) and launch._ch_lane (tests/test_v12_launch.py:1694) type
CLAUDE_CREDIT_UNTIL = "2026-12-31", and models.challenger_share (whatifs/models.py:213-217) gives the challenger share x0.5 inside the
last 14 days before that day and x0 inside the last 7 - as meant. So these tests lose their challengers as the real calendar nears 31 Dec.
Measured with the clock door (fx_e + b8b + the five _ch_lane tests, 45 in all): green at 16 Dec and 17 Dec 12:00; 3 red at 20 Dec and at
24 Dec 12:00; 6 red from 31 Dec on. CI on the real clock goes red around 20 Dec.
TEST-ONLY MEND (the tests hold their own clock: the credit ends 60 days after the test's now). With it, all 45 are green on the real clock
and at all six dates (b8b + fx_e: 40 passed at each; the five _ch_lane tests: 5 passed at each). The _ch_lane tests that pass their own
fixed now (27 Nov) and type their own CLAUDE_CREDIT_UNTIL are unchanged.
```
diff --git a/tests/test_v12_learn_b8b.py b/tests/test_v12_learn_b8b.py
index 5b201f4..4673a9c 100644
--- a/tests/test_v12_learn_b8b.py
+++ b/tests/test_v12_learn_b8b.py
@@ -22,7 +22,7 @@ def _rows(card=None):
 def _lane(monkeypatch, setting, open_=True):
     from whatifs import governor as G
     from whatifs.org import finance as FIN
-    setting("CHALLENGER_ON", "TRUE"); setting("CLAUDE_CREDIT_UNTIL", "2026-12-31")
+    setting("CHALLENGER_ON", "TRUE"); setting("CLAUDE_CREDIT_UNTIL", (core.now_utc() + dt.timedelta(days=60)).strftime("%Y-%m-%d"))      # holds its own clock: 60 days ahead of the test's now, outside the last-14-days taper
     for c in ("HOOK", "TITLE", "SHORT"): setting(f"CHALLENGER_SHARE_{c}", "100")
     monkeypatch.setattr(FIN, "lane", lambda now=None: {"open": True} if open_ else None); monkeypatch.setattr(G, "claude_allowed", lambda *a, **k: True)
diff --git a/tests/test_v12_launch.py b/tests/test_v12_launch.py
index 884935a..803dea7 100644
--- a/tests/test_v12_launch.py
+++ b/tests/test_v12_launch.py
@@ -1691,8 +1691,9 @@ def _ch_rows(wins, card):
 def _ch_key(pct):
     return next(f"K{i}" for i in range(5000) if int(hashlib.sha1(f"K{i}".encode()).hexdigest(), 16) % 100 == pct)
 
-def _ch_lane(monkeypatch, setting, until="2026-12-31"):
+def _ch_lane(monkeypatch, setting, until=None):
     import datetime as dt
+    until = until or (core.now_utc() + dt.timedelta(days=60)).strftime("%Y-%m-%d")      # holds its own clock: the credit ends 60 days after the test's now, outside the taper
     from whatifs import governor as G
     from whatifs.org import finance as FIN
     setting("CHALLENGER_ON", "TRUE"); setting("CLAUDE_CREDIT_UNTIL", until); lane = [{"open": True}]
```

E2-2 (NOT A FAULT - the clock door cannot reach node): tests/test_v12_owner_face.py::test_a_failed_health_read_is_never_the_green_light
  tests/test_v12_owner_face.py:355: ('old', ['every recent run is fine', 'tag high">OK<', 'class="light "'])
The case "old" sets generated_at = the test's now - 5 h and renders the page with node (mission_control/render_check.mjs, called at
tests/test_v12_owner_face.py:107); node reads the machine's clock, which a Python clock door does not move. At a faked date later
than today the "5 hours old" snapshot is not old to node, so the page is rightly green. Red also at 13 Dec 15:00 for the same reason
(a few hours ahead of the machine). Green on the real clock. No mend: under a whole-process clock (libfaketime) both sides agree.

Plan Guard with all eight test-only mends of E1 and E2 applied together on ddff245a (to2, owner name, d2, f10, eleven, k12/m5, b8b, launch): GREEN.

### 1 Jan 2027 00:30 UTC: spoiled by the disk stretch (629 errors); it runs again after the last date.

### 1 Feb 2027 06:00 UTC: 16 failed, 2,225 passed, 1 skipped (71 min)
Twelve are the ones above (the seven real-clock reds, E2-1's four, E2-2). Four are new:

E2-3 (PRODUCT RULE BROKEN BY A DATED PRICE - from 1 Jan 2027 00:00 UTC; say first): format B becomes dearer to make than the dearest
of S1-S3, which the rule forbids.
- tests/test_job3_short_formats.py::test_a_made_short_of_format_b_counts_its_fifteen_scenes_fills_its_bar_and_passes_every_check_of_its_file
  tests/test_job3_short_formats.py:250: (103.9, 104.8, {'S1': 100.9, 'S2': 103.8, 'S3': 98.5}) assert 104.8 <= 103.8
Cause: whatifs/tts_gemini.py:44 price_out switches to PRICE_GEM_TTS_OUT_2027 (USD 18 a million, from USD 9; core.py:651-652) on
1 Jan 2027, by itself, as meant. The Short's voice line (whatifs/costguard.py:326, voice_inr by the second) doubles from Rs 2.62 to Rs 5.23
for B, and B is the longest format, so its making estimate rises past S2's. The rule (the test's comment, K11/K14: "no Short dearer to
MAKE than today's dearest"; only the stranger's eye and ear, priced by the second, may rise) is then broken. Green at 31 Dec 23:30, red
at 1 Jan 00:30 and 1 Feb 06:00. On the real calendar CI goes red on 1 Jan 2027.
No test-only mend: pinning the test's clock would hide a broken rule, and leaving the voice out of the comparison loosens it. The
desk's choice, a product or rule decision: (a) the rule also lets the voice rise by the second (as the stranger's eye and ear), or
(b) B's making is brought back under S2 in 2027 (fewer paid seconds, or its length band), or (c) the bar is set from 2027 prices.

E2-4 (DATE-BOUND TESTS - red on the real calendar from about 26 Jan and 31 Jan 2027). No product fault.
- tests/test_v12_v4c_5.py::test_the_bench_never_grows_past_its_target
  tests/test_v12_v4c_5.py:41: {'made': 1, 'entered': 1, 'displaced': 0} != displaced 1
- tests/test_roles_r.py::test_r3_the_drives_a_short_paid_for_reach_the_learning_core_and_it_learns_per_drive
- tests/test_roles_r.py::test_r3_cell_false_keeps_the_old_row
  tests/test_roles_r.py:173: {'ok': False, 'skipped': 'no topic'}
Cause: the tests stamp bench rows at their own fixed time (v4c_5 through _open's patched core clock: 11 Dec 06:00; roles_r: added =
16 Dec), but whatifs/premise.py:160-163 _age_days reads premise's own now_utc, which the tests leave on the machine's clock. Once the
machine is more than PREMISE_BENCH_MAX_AGE_DAYS (45) past the stamp, bench_rows (premise.py:170) drops the rows as stale. A small product
note beside it: shorts2.pick_topic(now=...) (shorts2.py:395) does not hand its `now` to the bench's age check, so a run told another
time still judges age by the machine's date; harmless in production, where both are the machine's.
TEST-ONLY MEND (the tests hold their own clock for the age check too). Green: 49 passed on the real clock, at 13 Dec 15:00, 30 Jan 18:00
and 1 Feb 06:00.
```
diff --git a/tests/test_roles_r.py b/tests/test_roles_r.py
index baeaa13..9ad30b6 100644
--- a/tests/test_roles_r.py
+++ b/tests/test_roles_r.py
@@ -165,8 +165,9 @@ def test_r2_the_occasion_heads_up_goes_to_him_only_when_a_special_will_really_be
 
 # ------------------------------------------------------------------ R3: what a Short paid for is used - its drives reach the learning core
 def _whole_short(monkeypatch, sid, when):
-    from whatifs import shorts2 as SH, publish as PUB, notify as NT
+    from whatifs import shorts2 as SH, publish as PUB, notify as NT, premise as PRM
     monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
+    monkeypatch.setattr(PRM, "now_utc", lambda: when)      # holds its own clock: the bench row added at `when` is judged for age at `when`, never by the machine's date
     st().append("Premise_Bench", [{"bench_id": f"B{sid}", "premise": f"What if the Moon left tonight {sid}?", "headline": "x", "family": "", "ptype": "collective",
                                    "status": "READY", "claude_score": 9, "gemini_score": 9, "combined": 9, "added": iso(when)}])
     core.set_setting("SHORTS_REVIEW_FIRST_N", "3"); core.set_setting("PSYCHE_TAGS_ON", "TRUE")
diff --git a/tests/test_v12_v4c_5.py b/tests/test_v12_v4c_5.py
index 642198d..d823355 100644
--- a/tests/test_v12_v4c_5.py
+++ b/tests/test_v12_v4c_5.py
@@ -36,6 +36,7 @@ def test_exploration_needs_a_judge_that_sees(setting, monkeypatch):
 
 def test_the_bench_never_grows_past_its_target(setting, monkeypatch):
     _open(setting, monkeypatch); _exam_row("premise", 90, TS); setting("PREMISE_BENCH_TARGET", "2")
+    monkeypatch.setattr(PRM, "now_utc", lambda: NOW)      # holds its own clock: the bench rows stamped at NOW are judged for age at NOW, never by the machine's date
     lo = _bench("A low premise about tides", 6.0); _bench("A high premise about moons", 7.0)
     monkeypatch.setattr(PRM, "_bench_make", _cands(("A better premise about dust", 9.0)))
     r = PRM.explore_bench(NOW); assert r == {"made": 1, "entered": 1, "displaced": 1}, r
```

### The other four dates: nothing new
- 14 Dec 2026 00:30: 8 failed, 2,233 passed, 1 skipped (89 min) - the seven real-clock reds and E2-2 (node's clock).
- 13 Dec 2026 15:00: 8 failed, 2,233 passed, 1 skipped (96 min) - the same eight.
- 1 Jan 2027 00:30 (run again after the disk stretch): 13 failed, 2,228 passed, 1 skipped (96 min) - the eight, E2-1's four, E2-3.
- 30 Jan 2027 18:00: 14 failed, 2,227 passed, 1 skipped (96 min) - the eight, E2-1's four, E2-3, and E2-4's bench test (v4c_5;
  the roles_r pair is still green here, as computed: its rows are 45 days old only from 31 Jan 06:00).

### E2 in one place
All six dates ran (the 175 lighter files at each; the challenger and bench helpers traced by hand into the heavier ones).
- PRODUCT: E2-3 - from 1 Jan 2027 the dated TTS price step (tts_gemini.py:44) makes format B dearer to make than S1-S3's dearest; the
  desk decides how the rule and B meet.
- Date-bound tests that will go red on the real calendar (test-only mends above, each green at every date):
  about 20 Dec 2026 - E2-1 (six challenger tests: the typed 31 Dec credit end); about 26 Jan 2027 - E2-4 v4c_5; 31 Jan 2027 - E2-4 roles_r.
- Not a fault: E2-2 (node reads the machine's clock).
- No other test is red under any of the six dates.

## THE END OF ROUND 2
On ddff245a: the review (E3, R1-R12), the whole suite (E1: 23 red tests, 13 with test-only mends, 10 one money fault, E1-3), the free
rehearsal GREEN, Plan Guard GREEN with every mend, and the calendar (E2: one product finding, nine date-bound tests with mends).
The desk's decisions, most serious first: E1-3 (the hook line breaks his Rs 6,375 / Rs 6,370 money limits), R1 (an old card acts after
a Resume), E2-3 (format B over its cost rule from 1 Jan 2027), then R2-R12.
