"""Test setup: offline fake mode, a throw-away work folder, a fresh local store for every test. No keys, no network."""
import os, sys, tempfile, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
_TMP = tempfile.mkdtemp(prefix="wi_tests_")
os.environ["WI_FAKE"] = "1"; os.environ["WI_SMALL"] = "1"; os.environ["WI_WORK"] = os.path.join(_TMP, "work")
for k in ("SHEET_ID", "G_REFRESH", "ANTHROPIC_KEY", "GEMINI_KEY", "FAL_KEY"): os.environ.pop(k, None)
import pytest
from whatifs import core
_REAL_NOW = core.now_utc      # the one real clock, held before any test can plant its own in core (27 Dec 2026: a module first imported under a planted core clock kept that clock in its own binding for the rest of the worker - monkeypatch only ever restores core itself, never a binding a new module took from it)
from whatifs import art as _art      # STAGE 1B item 6: art keeps the media.still it finds when first imported; imported here, before any test, it is the real one - first imported inside a test that
                                     # fakes media.still (episode.py imports art at load time; tests/test_qc_mend_15dec.py), it kept that fake for every later test of the process (5 look tests red in one process)
import importlib as _il      # 30 Dec 2026: the same for EVERY module: one first imported inside a test that had set core.FAKE False stayed "live" for every later test of that process
for _f in sorted(os.listdir(os.path.join(ROOT, "whatifs"))):      # (repairread said "Google's key is not set" in one of twelve parts); 287 modules, about 3 s
    if _f.endswith(".py") and not _f.startswith("__"): _il.import_module("whatifs." + _f[:-3])
from tests import _fresh      # and what a test file leaves behind in a module goes back to that fresh state when the file ends (tests/_fresh.py)


def pytest_collection_finish(session): _fresh.keep()      # after every test file has been read: what a file sets for itself at its head stays


_FILE = [None]
def pytest_runtest_logstart(nodeid, location):      # the file before has ended, its fixtures are put away
    if _FILE[0] not in (None, location[0]): _fresh.back()
    _FILE[0] = location[0]

# v12 V2d: what the older tests were written for - the hero clip model of that time at a flat price for a 5-second clip, and a cadence the month's money does not bind
OLD_CLIPS = {"CLIP_VALUE_ON": "FALSE", "SPLIT_ON": "FALSE", "FAL_HERO_MODEL": "fal-ai/kling-video/o3/standard/image-to-video", "PRICE_KLING_USD": "0.42"}
# v12 V2d-b: ... and with living stills as they were (eight flat-priced five-second clips, a clip cut by the micro-cuts, the older sound under a Short). The motion
# ladder has its own tests (test_v12_motion), the rehearsal and the sweep run it. The money tests of V2d-a switch the clip market on and keep THIS off.
OLD_MOTION = {"MOTION_LADDER_ON": "FALSE", "FAL_LIVING_MODEL": "fal-ai/ltx-video/image-to-video", "PRICE_LIVING_USD": "0.02"}
# v12 V2b: ... and with the inside of a format as it was (no voice rule, no camera path, the asks and the tease of every format, a name chip for every voice,
# the shares 70 / 30 / 0). Each entry is added in the step of the batch that adds its cell; the batch's own tests are tests/test_v12_inside.py.
OLD_INSIDE = {"INSIDE_ON": "FALSE", "ENDINGS_ON": "FALSE", "CHIP_DRAWN_ONLY_ON": "FALSE", "CAMERA_PATH_ON": "FALSE",
              "FORMAT_SHARE_F1": "70", "FORMAT_SHARE_F2": "30", "FORMAT_SHARE_F3": "0"}
# v12 V1c: ... and with the floor, his verdict, the maker's line, one story and the cast by format switched off (each entry is added in the step of the
# batch that adds its cell; the batch's own tests are tests/test_v12_floor.py).
OLD_VIEW = {"CAST_BY_FORMAT_ON": "FALSE", "VIEW_FLOOR_ON": "FALSE", "OWNER_VERDICT_ON": "FALSE", "MAKER_LINE_ON": "FALSE", "ONE_STORY_ON": "FALSE"}
OLD_V4B = {"SHORT_TELLS_ON": "FALSE", "HOOK_STAKE_ON": "FALSE", "ANTI_MYTH_ON": "FALSE", "SALVO_ON": "FALSE", "PSYCHE_TAGS_ON": "FALSE", "DEPTH_ON": "FALSE", "CHALLENGER_ON": "FALSE", "RING_FENCE_ON": "FALSE", "CREDIT_BURN_ON": "FALSE", "ASK_RULE_ON": "FALSE"}      # v12 V4b: ... and without the launch week's switches (FALSE = exactly the code V4b is built on; each step adds its own) - a change BY DESIGN: the batch's own tests set them
OLD_RETELL = {"RETELL_ON": "FALSE", "STORY_RETELL_ON": "FALSE", "STORY_IDEA_ON": "FALSE", "STORY_MARKS_ON": "FALSE", "STORY_SECOND_WORDS_ON": "FALSE", "STORY_SECOND_READER_ON": "FALSE", "STORY_DRAW_ON": "FALSE", "STORY_VIEW_ON": "FALSE", "STORY_FIRST_CLIP_ON": "FALSE", "STORY_UGLY_ON": "FALSE", "STORY_COVER_ON": "FALSE", "STORY_FILM_MAX_INR": "0"}      # FOLLOW1 row 8 (23 Dec 2026): the older tests count a story's calls as they were (draft, judge, rewrite); the retelling has its own tests: tests/test_follow1_retell.py
OLD_STRATEGY = {"STRATEGY_ON": "FALSE", "ORG_BUILDS_ON": "TRUE"}      # v12 V4: the older tests run without the CEO (no scoreboard line, no review, no watch, no desk; the credit a view) - a change BY DESIGN; the older tests keep the organisation's code builds on as they were - tests/test_v12_exec.py walks that road (RR-36, BY DESIGN)
# v12 DRAWN: ... and with the number cards as they were (no drawn scene, no writer's call). The batch's own tests are tests/test_v12_drawn.py.
OLD_DRAWN = {"DRAWN_ON": "FALSE"}
OLD_RETELL["FIRST_GO_ON"] = "FALSE"      # Q1 (29 Dec 2026): the older tests see no lesson of a refusal in their questions; its own tests: tests/test_q1_29dec.py
OLD_RETELL["VOICE_BREATH_ON"] = OLD_RETELL["TELLING_ON"] = "FALSE"      # T1 (29 Dec 2026): the older tests speak line by line and write without a telling; the job's own tests are tests/test_telling_29dec.py
OLD_RETELL["KIT_ONLY_ON"] = "FALSE"      # order 2040: the older tests make painted long films with the kit off and pin its way back; the new rule: tests/test_kitonly_2jan.py
OLD_RETELL["NARRATOR_PLAIN_ON"] = "FALSE"      # 2 Jan 2027: the older tests hear the marks they were written for; the plain reading: tests/test_plainreading_2jan.py
OLD_RETELL["NARRATOR_UNEVEN_ON"] = "FALSE"      # 1 Jan 2027: the older tests hear the one manner of before; the uneven reading has its own tests: tests/test_uneven_1jan.py
OLD_RETELL["SHOT_JUMPS_ON"] = "FALSE"      # 1 Jan 2027: the older tests join their made-up films unmeasured; the measure at the cuts has its own tests: tests/test_shotjump_1jan.py
OLD_RETELL["SAME_STORY_ON"] = "FALSE"      # K80: the older tests write films like one another; its own tests: tests/test_samestory_1jan.py
OLD_RETELL["WISH_LINE_ON"] = OLD_RETELL["KEYS_LIVE_ON"] = "FALSE"      # K88: the older tests see a long film's first comment and its words as they were; the invitation under every question has its own tests, and so has the live look at every key: tests/test_k88.py
OLD_RETELL["STORY_DIRECT_ON"] = "FALSE"      # L1 (24 Dec 2026): the older tests film a story as it was written; the director's own tests are tests/test_director_24dec.py
OLD_LOOK = {"LOOK_BAR_ON": "FALSE", "SHORT_TITLE_KEPT_ON": "FALSE"}      # v12 DRAWN-b: the older tests run without the look bar (its own tests: tests/test_v12_look.py); LOOK G19 (13 Dec 2026): and with the top line leaving after its opening seconds, as the JOIN5/T10/J3 layout pins were written (its own tests: tests/test_look_g19_title.py)
OLD_V4C = {"CREDIT_WIDE_ON": "FALSE", "AUDITOR_FROM": "", "EXAM_ON": "FALSE", "DOCTOR_ON": "FALSE", "EXPLORE_ROUNDS_WEEK": "0", "CORE_PIN_ON": "FALSE", "CORE_SCREEN_ON": "FALSE", "ACT_OR_EXPLAIN_ON": "FALSE", "INVEST_CASE_ON": "FALSE", "PREMORTEM_ON": "FALSE", "AUDITOR_ON": "FALSE", "TREASURY_ON": "FALSE", "RECHARGE_ADVICE_ON": "FALSE", "FEATURE_WATCH_ON": "FALSE", "BUILD_CAPS_ON": "FALSE", "CREDIT_WINDOW_MAX_D": "120"}      # v12 V4c (step 18: the older tests plant a window of up to ~50 days; the step's own tests set 35): the older tests run without the credit's wide lanes (steps 6-7 add CORE_PIN_ON, CORE_SCREEN_ON; each step adds its own switch here; the batch's own tests are tests/test_v12_v4c_<n>.py)
# v12 DRAWN (P19): the older tests run with the talking cast on, as they were written
OLD_LIVING = {"LIVING_CHARACTERS_ON": "TRUE", "V12DRAWN_FLIPS_DONE": "test", "V12DRAWNB_FLIPS_DONE": "test"}      # v12 DRAWN-b (F-2): neither move runs in an older test
# v12 B-OWNER: ... and with the owner's messages as they were (the e-mail path; every entry is added in the step of the batch that adds its cell). The batch's own tests are tests/test_v12_owner.py.
# RUL-MU2fix 2: from TAKEAWAY_SCOREBOARD_FROM (30 Nov) the older tests' real-clock Takeaways rows would be judged on the scoreboard; its own tests (test_v12_learn_8) switch it on
OLD_LEARN = {"LEARN_LOOP_ON": "FALSE", "STRATEGY_UNREAD_FAILS": "FALSE", "LIBRARIAN_ON": "FALSE", "COMMENT_FILTER_ON": "FALSE", "TAKEAWAY_SCOREBOARD_ON": "FALSE", "DRAWN_FREE_ON": "FALSE", "DRAWN_JUDGE_ON": "FALSE", "DRAWN_SCRIPT_CHECK_ON": "FALSE"}          # v12 B8: the older tests see HEAD - no case, memo or verdict of the learning loop; its own tests switch it on (tests/test_v12_learn_<n>.py)
OLD_ROLES_R = {"RESULTS_DIGEST_CHARS": "0", "OCCASION_AHEAD_DAYS": "0", "SHORT_OFFER_CHARS": "0", "OCCASION_HEADSUP_IF_MADE": "FALSE", "SUBS_EVIDENCE_WEIGHT": "0", "RESEARCH_RESULTS_N": "0", "RESEARCH_NO_USE_DAYS": "0", "OPT_JUDGED_BY_VIEWERS": "FALSE", "SHORT_LOST_LINES_ON": "FALSE"}      # ROLES PART R (item 636): the older tests run without the results reaching the next video (each cell's old value = today's bytes); its own tests: tests/test_roles_r.py
OLD_TURN = {"DRAWN_TURN_ON": "FALSE"}      # v12 F305: the older tests - and B8's one-look tests (test_v12_learn_15, _16) - run without the turned look; its own tests: tests/test_v12_f305.py
OLD_SCREENS = {"TWO_SCREENS_ON": "FALSE", "HD_GATE_ON": "FALSE"}
# v12 V5: ... and without the aspect map and the Observatory (each entry is added in the step of the batch that adds its cell). The batch's own tests are tests/test_v12_v5_<n>.py.
OLD_OBS = {"ASPECT_MAP_ON": "FALSE", "OBS_LAB_ENDS_ON": "FALSE", "EVIDENCE_FIRST_ON": "FALSE", "LOOK_GUARD_ON": "FALSE",
           "OBSERVATORY_ON": "FALSE", "OBS_WATCHLIST": "", "OBS_OFF_DONE": "test"}      # STAGE 1B item 4: ... and with the Observatory off and its list empty, as they were written (its own tests: tests/test_stage1b.py)
OLD_COUNCIL = {"COUNCIL_ON": "FALSE", "PALACE_PLAYBOOK_TOKENS_BY_DEPT": '{"D4": 2400}'}      # v12 B6b: the older tests run without the Council (test_v12_council_*)
# v12 B7: ... and with the repair loop off (a failure holds at once, as before B7). The batch's own tests are tests/test_v12_repair_<n>.py.
OLD_REPAIR = {"REPAIR_LOOP_ON": "FALSE"}
OLD_DESK9 = {"DESK_CLOCK_ON": "FALSE"}      # v12 B9: the older tests run with the desk's clock off (HEAD's acknowledgement, no due, no late row, the check N/A) - the clock has its own tests (tests/test_v12_desk9_*.py)
OLD_DRIFT = {"DRIFT_ON": "FALSE", "YT_QUOTA_ON": "FALSE"}      # v12 DRIFT: the older tests run without the drift book (the reason: they pin the behaviour before it); tests/test_v12_drift.py turns it on
OLD_F314 = {"SHORT_LOCALIZE_HOLDOUT": "0", "LANGUAGE_WATCH_ON": "FALSE"}      # v12 F314: the older tests translate every Short they run (no Short is held out by its id) and their ticks read no Short by country; the lane has its own tests (tests/test_v12_f314.py)
OLD_ROLES_B = {"GATE_RECORD_ROWS": "", "PRE_VOICE_CHECK_ON": "FALSE", "MONTHLY_BRIEF_ON": "TRUE", "ORG_QUIET_KINDS": "", "ROLES_B2_DONE": "test", "YPP_FIRST_BARS": "", "YPP_KEEP": "", "MAKEUP_ON": "FALSE", "PUSH_OFFERED": "test"}      # ROLES B (item 636): every entry is added in the item that adds its cell (builder B's own line)
OLD_JOB2B = {"OWNER_ACT_ONLY_ON": "FALSE"}      # JOB 2B N2: the older tests climb the memo ladder and ping a dead model as before; its own tests: tests/test_job2b_quiet.py
OLD_FACE = {"PHONE_SHAPE_ON": "FALSE"}      # JOB 4 (a): the older tests read every message whole, as before; the phone shape has its own tests (tests/test_job4_face.py)
OLD_MEND2 = {"PALACE_STALE_OUT_ON": "FALSE"}      # MEND2 ruling 5: the older tests count the founding items as seeded and serve his concept in every format; its own tests: tests/test_mend2_11dec.py
OLD_HOOK2 = {"SHORT_HOOK_SCORE_ON": "FALSE", "HOOK_TRIES": "1"}      # UPDATE2 H2: the older tests make their Shorts without the first line's score (their calls and cost lines as written); its own tests: tests/test_update2_h2.py
OLD_BILL = {"SHORT_SCRIPT_INR": "0", "FILM_PACE_HOLDS": "TRUE", "FILM_STILL_MAX": "0", "TOPIC_ROAD_ON": "FALSE", "LONG_FIRST_FREE": "FALSE"}      # row 6 of the open rows (23 Dec 2026): the older tests count a Short's writing at the written allowance they pin; its own tests: tests/test_ow6_bill.py; and list 2 row 1: with the pace a hold and no second cut for standing still, as they pin it (tests/test_ow8_pace.py)
OLD_WHOLELOOK = {"WHOLE_LOOK_ON": "FALSE"}      # 27 Dec 2026: the older tests run without the whole look (whatifs/wholelook.py), whose floors would hold their made-up films; its own tests are tests/test_wholelook_27dec.py and switch it on
OLD_MOVE = {"MOVE_LAW_ON": "FALSE"}      # 27 Dec 2026: the older tests run without the move law (whatifs/moves.py, stagewrite's row mend), whose deeds would change their made-up shot tables; its own tests are tests/test_movelaw_27dec.py and switch it on
OLD_COVER = {"COVER_OVER_ON": "FALSE"}      # K82: the older tests hold and wait as they were written; the cover over a bad second has its own tests: tests/test_cover_over_k82.py
OLD_VIEWER = {"VIEWER_ON": "FALSE"}      # 27 Dec 2026: the older tests run without the viewer (whatifs/viewer.py), whose redraws would change their made-up films; its own tests are tests/test_viewerstep_27dec.py and switch it on
OLD_SAIDSEEN = {"SAIDSEEN_ON": "FALSE"}      # 27 Dec 2026: the older tests run without said is seen (whatifs/saidseen.py), whose mend would change their made-up shot tables; its own tests are tests/test_saidseen_27dec.py and switch it on
OLD_JANUARY = {"OWN_FILMS_FIRST": "2026-01-01T00:00:00Z", "HIT_DAILY_ON": "FALSE", "MAKEUP_FROM": "", "MAKEUPFROM_FLIPS_DONE": "test", "HIT_VIEWS_6H": "0"}      # 25 Dec 2026: the last one, hour 6, has its own tests (tests/test_hour6_25dec.py). Group 2b (23 Dec 2026): the older tests run with our films looked at long ago, the planned Shorts at their own pace and every month's unmade ones carried; what ships has its own tests (test_g2b_mends_23dec.py, test_g2b_hit_23dec.py, test_evenjan_23dec.py)
OLD_SHORTLEARN = {"LOCALIZE_AFTER_HIT_ON": "FALSE", "LOCALIZE_LANGS": "hi,es,pt,de,fr,id", "LOCALIZE_FLIPS_DONE": "test", "OPT_MIN_SHORTS": "0"}      # 23 Dec 2026: the older tests translate from the first film on, in the ranking of before, and run the optimizer with no Short shown; what ships has its own tests (tests/test_shortlearn_23dec.py)
OLD_SIGHTS = {"SHORT_SIGHTS_ON": "FALSE"}      # PR14: the older tests plan a Short one clip a beat with the whole last beat as its loop; the sights have their own tests (tests/test_pr14_short_pictures.py)
OLD_ROLES_O = {"OWNER_READBACK_ON": "FALSE", "MEASURES_ON": "FALSE", "SHORT_EYE_ON": "FALSE", "WEEK_PICK_ON": "FALSE", "PARTS_EARN_ON": "FALSE"}      # PART O: the older tests run with the desk as it was (a wish TAKEN as a standing rule, an order adopted at once); its own tests: tests/test_roles_o.py
OLD_UPDATE1 = {"SMALL_WATCH_ON": "FALSE", "UPDATE1_DONE": "test", "COLD_VIEWS_48H": "0", "COLD_OPENING_AT": "0", "WINNER_FLOOR_VIEWS": "0", "SHORT_TITLE_ARMS": "question", "SHORT_OPENINGS_2_ON": "FALSE", "SHORT_PLAYBOOK_RULES": "0", "SHORT_BRIEF_LINES": "0", "SHORT_WPS": "0", "SHORT_BED_PAD_ON": "TRUE", "SHORT_LUFS": "0", "SHORT_END_WITHIN_DB": "0", "SHORT_BED_UNDER_DB": "14", "SHORT_VOICE_BY_S": "1.0", "SHORT_OWN_COMMENT_ON": "FALSE", "SHORT_VIEW_S": "0", "WINNER_ENGAGED_MIN": "0", "WINNER_APV_MIN": "0", "WINNER_APV_MIN_C": "0", "SHORT_GAP_MAX_S": "0", "SHORT_CAPTION_LIT_ON": "FALSE", "SHORT_NAME_MARK_ON": "FALSE"}      # UPDATE 1 (13 Dec 2026): the older tests run without the small channels' watch, cold start, the winner's floor, the title arms, the second openings and the Shorts' rules and brief line; their own tests: tests/test_update_*.py
OLD_LONGCOLD = {"LONG_COLD_ON": "FALSE"}      # JOB K15: the older tests run without the drawn long films' cold start (their learn() writes no longcold row and sends no door card); its own tests are tests/test_longcold.py and switch it on
OLD_NEXTFILM = {"NEXT_FILM_ON": "FALSE"}      # 27 Dec 2026: the older tests keep the title opening a description, no link-line rewrites and no comment tail; each is tested in tests/test_nextfilm_27dec.py, which switches it on
OLD_ENDING_GUESS = {"ENDING_GUESS_ON": "FALSE"}      # 27 Dec 2026: the older tests run without the ending guessing step (their faked writers answer no guess); its own tests are tests/test_guessed_27dec.py and switch it on
OLD_PROMISE = {"PROMISE_ON": "FALSE"}      # 27 Dec 2026: the older tests run without THE PROMISE step (their faked writers answer no promise calls and pin their orders unchanged); its own tests are tests/test_promise_27dec.py and switch it on
OLD_FLOW = {"PAINT_FLOW_ON": "FALSE", "PAINT_FINISH_ON": "FALSE", "PAINT_GREAT_CLIPS": "0", "PAINT_SHEETS_MAX": "14", "PICTURE_HALF_PRICE_ON": "FALSE", "FREE_MOTION_LIMIT_USD": "1000", "COMIC_FILMS_MONTH": "20"}      # 30 Dec 2026: the older tests make their painted films of laid shots, as they were written; a flowing film has its own tests (tests/test_flowplan_30dec.py)
OLD_LOUD = {"LOUD_COVER_ON": "FALSE"}      # the older tests run with the painted and drawn covers as before; tests/test_loudcover_27dec.py switches the loud cover on
OLD_K45 = {"IDEA_JUDGE_CHECK_ON": "FALSE"}      # JOB K45: the older tests count the ideas' calls without the judge's own check; its tests are tests/test_k45_judge_proof.py and switch it on
OLD_WORLDS = {"WORLDS_ON": "FALSE"}      # 27 Dec 2026: the older tests run with the idea step, the judge and the taking as they were written (one impossible thing, titles beginning What If You); worlds have their own tests (tests/test_worlds_27dec.py, which switches it on)
OLD_OPENINGS = {"OPENINGS_ON": "FALSE"}      # K41b: the older tests count the telling's asks as they were; tests/test_k41b_laws_openings.py switches them on
OLD_MASTERS = {"MASTERS_ON": "FALSE"}      # 28 Dec 2026: the older tests run without the craft masters (their orders and cost lines as they were); tests/test_masters_28dec.py switches them on
OLD_CLICK = {"CLICK_KEPT_ON": "FALSE"}      # 29 Dec 2026: the older tests run without law 16 and the timed loud covers; tests/test_clickkept_29dec.py switches it on
OLD_SUPERVISOR = {"SCRIPT_SUPERVISOR_ON": "FALSE", "VOICE_EAR_ON": "FALSE", "VOICE_SAME_ON": "FALSE", "LAST_MENDS_ON": "FALSE", "SOUND_NEW_ON": "TRUE"}      # K52 (31 Dec 2026): the older tests count a flowing film's asks as they were; the script supervisor's own tests are tests/test_k52_31dec.py and switch it on
OLD_SCENE_RULES = {"SCENE_RULES_ON": "FALSE"}      # 1 Jan 2027: the older tests order a flowing film's scenes as their made-up director told them; the viewers' rules have their own tests (tests/test_scenerules_1jan.py), which switch them on
OLD_LOOK_FIRST = {"LOOK_FIRST_ON": "FALSE"}      # 31 Dec 2026: the older tests order a scene by the words written before its painting; the look before the movement has its own tests (tests/test_lookfirst_31dec.py), which switch it on
OLD_SUPERVISOR["BUILDUP_ON"] = "FALSE"      # JOB 93 (31 Dec 2026): the older tests hear a painted film's bed as it was; the build's own tests are tests/test_job93_buildup.py and switch it on
OLD_SUPERVISOR["DEEP_VOICE_ON"] = OLD_SUPERVISOR["PHONE_BLOW_ON"] = "FALSE"      # K91: the older tests hear a film as it was; its own tests: tests/test_k91.py
OLD_SUPERVISOR["PROGRAM_UPLOADS_ON"] = OLD_SUPERVISOR["EFFECTS_ON"] = OLD_SUPERVISOR["SHORT_EXTRAS_ON"] = "TRUE"      # 2 Jan 2027: the older tests upload by program, draw over the paintings and write on Shorts as they were written; what ships has its own tests: tests/test_minimum_2jan.py
OLD_SUPERVISOR["POSTED_HANDS_OFF_ON"] = "FALSE"      # QUIET1 (2 January 2027): the older tests change a film that is public already; what ships has its own tests: tests/test_quiet1_2jan.py
OLD_SUPERVISOR["SCENE_QUESTION_ON"] = "FALSE"      # Job 96 (1 Jan 2027): the older tests see a scene Short without its standing question; its own tests are tests/test_job96_question.py
OLD_SUPERVISOR["PIECE_MARKS_ON"] = OLD_SUPERVISOR["PIECE_LOOK_ON"] = "FALSE"      # JOB 88 (31 Dec 2026): the older tests cut a film's upright scenes by the present search; the little stories' own tests are tests/test_job88_pieces.py and switch it on
OLD_SUPERVISOR["MIX_ON"] = "FALSE"      # 2 Jan 2027: the older tests pin the teller's order and everybody's after it as they were; the mix has its own tests (tests/test_mix_2jan.py), which switch it on
OLD_SUPERVISOR["TITLE_FORM_QUOTA_ON"] = "FALSE"      # 2 Jan 2027: the older tests' ideas begin "What If"; the four forms have their own tests (tests/test_titleforms_2jan.py), which switch them on
OLD_SUPERVISOR["BESIDE_HIT_ON"] = "TRUE"      # 2 Jan 2027: it ships FALSE (tests/test_onelistener_2jan.py); the older tests look beside a hit as they were written
OLD_PAINTED = {"PAINTED_ON": "FALSE"}      # K51 (31 Dec 2026): the older tests make their films on the road they were written for; the painted road's tests switch it on themselves

# 29 Dec 2026, the switch-on: the older tests' Sheets have had manage.standards_move, so the old values they plant above stay where they plant them; the move has its own tests (tests/test_standards_29dec.py)
from whatifs import cellmoves as _CM
OLD_STANDARD = {"STANDARDS_DONE": _CM.stamped()}

# CARDS, G2 (22 Dec 2026): NO lump for the card rule - every older test runs with CARDS_RULE_ON as it ships; a test that pins a road of before switches it off itself, its reason beside it

OLD_ROADS = {"STORY_ON": "FALSE", "STORY_NEW_TITLE_ON": "FALSE", "FREE_MOTION_ON": "TRUE", "SHORT_SHARE_S1": "40", "SHORT_SHARE_S2": "40", "SHORT_SHARE_S3": "20", "SHORT_SHARE_D": "0", "SHORT_HASHTAGS": "#whatif #science", "MODEL_AUTO_UPGRADE_ON": "TRUE"}      # 24 Dec 2026 (help desk 4: safe values are what ships, not cells): the older tests make their Shorts on the older road, with the free machines as they were written; the story road's tests switch it on themselves; what ships: tests/test_story_write.py, test_freemotion.py, test_follow1_title.py
OLD_SHOW = {k: "TRUE" for k in ("JURY_COMMENT_ON", "CTA_JURY_ON", "VIEWER_QUESTIONS_ON", "IG_TRIAL_REELS_ON", "VOICE_TRIAL_ON")} | {"CHANNEL_NAME": "Reality on " "Trial"}      # 24 Dec 2026 (GAP_B 13): the old show's name and what it switched on; the new channel ships its own name and FALSE (tests/test_b_years_24dec.py)
OLD_GAP = {"PUBLIC_GAP_H": "0", "POST_BY_HAND_ON": "FALSE"}      # FOLLOW2 row 1 (23 Dec 2026): the older tests send several Shorts at one minute; the hours between two public films have their own tests: tests/test_follow2_gap.py
OLD_LEARN22 = {"SHORT_TRIAL_ON": "FALSE", "SHORT_TRIAL_GAP_900": "0"}      # LEARN D (22 Dec 2026): the older tests run without the Shorts' one rule on trial; its own tests: tests/test_learn_trial.py
OLD_SLOW = {"LOW_VIEWS_SLOW_ON": "TRUE"}      # 29 Dec 2026: the older tests rest and wait on few views as they were written; what ships has its own tests (tests/test_firstviewers_29dec.py)

class NetworkBlocked(OSError):
    """T0 (F51): a test tried to connect to an address that is not this machine."""

def _loopback(address):
    import ipaddress
    if not isinstance(address, tuple) or not address: return True          # a Unix socket path: never the internet
    host = str(address[0])
    if host in ("localhost", ""): return True
    try: return ipaddress.ip_address(host.split("%")[0]).is_loopback
    except ValueError: return False                                         # a name that is not this machine is refused

# JOB 26 T11: the test files written before the public door, BUILT BY RUNNING the whole suite with the door on (125 files red, 18 Dec): in these files
# a film with no verdict row passes the door and the film judge counts as calibrated, as before the door. Every other file (the door's own tests first) meets the real door. The list may only shrink. T11 (list), 18 Dec: 18 files left it - the rerun of the 125 with the older door gave each the same reds as with the door on.
LEGACY_DOOR_FILES = (
    'test_af_L1.py', 'test_af_L2.py', 'test_audit.py', 'test_audit_15dec.py', 'test_company_short.py', 'test_dash1_held.py',
    'test_duet20_f2_outage_cap.py', 'test_duet25_mends_t21t14.py', 'test_duet25_mends_t6t8.py', 'test_duet_outage_production.py',
    'test_duet_resil_slot.py', 'test_face2.py', 'test_finish_7dec_b.py', 'test_hardening.py', 'test_integration.py', 'test_job2b_tick.py',
    'test_join6_rewrite_slot.py', 'test_join_11dec.py', 'test_joinb.py', 'test_long_l1.py', 'test_long_l2.py', 'test_long_l3.py', 'test_long_l5.py',
    'test_m4_pause_owed.py', 'test_m5_voice_roads.py', 'test_m6_picture_stop.py', 'test_m_gates_guarded.py', 'test_m_keep_after_make.py',
    'test_m_pause_paid.py', 'test_m_t10_free_first.py', 'test_mend2_11dec.py', 'test_mend_11dec.py', 'test_onepr_d.py', 'test_partb_d_paid_again.py',
    'test_partb_d_release.py', 'test_partb_d_reorder.py', 'test_partb_to.py', 'test_patch1_publish.py', 'test_patch2_runs.py', 'test_patch2_whole.py',
    'test_pr10_machine_time.py', 'test_pr14_short_pictures.py', 'test_review1_b.py', 'test_review1_s.py', 'test_roles_o.py', 'test_roles_r.py',
    'test_short_fixes.py', 'test_third_t9.py', 'test_tools_partb_money.py', 'test_update2_h2.py', 'test_v101.py', 'test_v102.py',
    'test_v11_shorts.py', 'test_v11_spinoff.py', 'test_v12_b10.py', 'test_v12_cutdowns.py', 'test_v12_desk9_11.py', 'test_v12_drawn.py',
    'test_v12_drawn_b.py', 'test_v12_drawn_film.py', 'test_v12_drawn_film_b.py', 'test_v12_drift.py', 'test_v12_exec.py', 'test_v12_f301.py',
    'test_v12_f301b.py', 'test_v12_f302.py', 'test_v12_f314.py', 'test_v12_floor.py', 'test_v12_floor_his_word.py', 'test_v12_floor_holds.py',
    'test_v12_floor_report.py', 'test_v12_hdgate.py', 'test_v12_inside.py', 'test_v12_ladder.py', 'test_v12_launch.py', 'test_v12_layman.py',
    'test_v12_learn_11.py', 'test_v12_look.py', 'test_v12_money.py', 'test_v12_motion.py', 'test_v12_opening_e2e.py', 'test_v12_org.py',
    'test_v12_owner.py', 'test_v12_pk.py', 'test_v12_pk3.py', 'test_v12_release.py', 'test_v12_repair_9.py', 'test_v12_repairc_2.py',
    'test_v12_rnd.py', 'test_v12_seat.py', 'test_v12_short.py', 'test_v12_strategy.py', 'test_v12_u1c_fix.py', 'test_v12_u1fix_177.py',
    'test_v12_u1fix_218.py', 'test_v12_u1fix_236.py', 'test_v12_u1fix_239.py', 'test_v12_v4c_15.py', 'test_v12_v4c_4_prod.py', 'test_v810.py',
    'test_v82.py', 'test_v83.py', 'test_v891.py', 'test_v91_e2e.py', 'test_v91_flaky_root.py', 'test_v91_paidcalls.py', 'test_v931.py',
)
LEGACY_DOOR_MAX = 107

def _test_file():
    """The running test's file name, without `request` (the proof's serial runner gives no `request`: tests/test_v12_floor.py) - pytest names the test
    in PYTEST_CURRENT_TEST before its fixtures run; another runner is found by the first test file on the call stack."""
    cur = os.environ.get("PYTEST_CURRENT_TEST", "")
    if cur: return os.path.basename(cur.split("::")[0])
    f = sys._getframe(1)
    while f is not None:
        name = os.path.basename(f.f_code.co_filename)
        if name.startswith("test_") and name.endswith(".py"): return name
        f = f.f_back
    return ""

@pytest.fixture(autouse=True)
def _public_door_legacy(monkeypatch):
    from whatifs import publicdoor as DOOR
    monkeypatch.setattr(DOOR, "LEGACY", _test_file() in LEGACY_DOOR_FILES)

# JOB K30 G2: with no channel marked nothing is uploaded. The older tests stand on an installation whose Setup marked its channel long ago: with no mark and the one old key their upload goes on as it did. The files
# that test the mark itself meet the real guard (and test_k30_private.py: no mark, no upload).
REAL_GUARD_FILES = ("test_k30_private.py", "test_second_channel_key.py", "test_posting_24dec.py", "test_steady2_24dec.py", "test_gravest_24dec.py", "test_alarms_24dec.py", "test_uploadcheck_26dec.py", "test_switch_on_audit.py", "test_years_24dec.py")

@pytest.fixture(autouse=True)
def marked_long_ago(monkeypatch):
    if _test_file() in REAL_GUARD_FILES: return
    from whatifs import publish as PUB
    real = PUB._right_channel
    def guard():
        if not str(core.S("YT_CHANNEL_MARK") or "").strip() and not core.env("G_REFRESH_YT"): return
        real()
    monkeypatch.setattr(PUB, "_right_channel", guard)

@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """T0 (F51): no test reaches the internet - every connect to an address that is not loopback raises NetworkBlocked."""
    import socket
    real, real_ex = socket.socket.connect, socket.socket.connect_ex
    def connect(self, address):
        if not _loopback(address): raise NetworkBlocked(f"test tried to reach {address!r}: tests run offline")
        return real(self, address)
    def connect_ex(self, address):
        if not _loopback(address): raise NetworkBlocked(f"test tried to reach {address!r}: tests run offline")
        return real_ex(self, address)
    monkeypatch.setattr(socket.socket, "connect", connect); monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    yield

@pytest.fixture(autouse=True)
def old_home(monkeypatch):
    """K31: no long film is sent while no channel is marked as ours. The older tests send theirs on a Sheet without the mark, as they were written: for them a home is marked. What ships: tests/test_k31_flow.py."""
    if _test_file() != "test_k31_flow.py":
        from whatifs import comicfilm as CF
        monkeypatch.setattr(CF, "_home", lambda: True)

@pytest.fixture(autouse=True)
def old_stories(monkeypatch):
    """STAGE 1 (24 Dec 2026): the older tests know the five stories and the two people they were written for (data/story/cast/old); as they ship: tests/test_stage1_cast.py, tests/test_stage1_first.py"""
    import json; from whatifs import storyshort as ST
    monkeypatch.setattr(ST, "first_list", lambda: [ST.read(x) | {"id": x["id"]} for x in json.loads(ST._file("first_old.json"))["stories"]])
    monkeypatch.setattr(ST, "cast", lambda: [dict(c, file="old/" + c["file"]) for c in json.loads(ST._file(os.path.join("cast", "old", "cast.json")))["figures"]])

SHIPPED_BEFORE = {**OLD_ROADS, "PUBLIC_GAP_H": "4"}      # what stood in core.DEFAULTS before update 2 shipped the story road (24 Dec 2026)
SHIPPED_BEFORE_FILES = {f"test_{x}.py" for x in ("evenjan_23dec", "format_c", "g2b_hit_23dec", "google_balance_22dec", "hitjoin_22dec", "joinb", "onepr_g", "ow6_bill", "p1_credit", "p1_share", "patch2_shipped_s2", "patch2_whole", "s1e_hears", "s1z_fit",
                                                  "slate_back_22dec", "tools_partb_money", "v12_b10", "v12_drawn_b", "v12_floor_his_word", "v12_money", "v12_opening_e2e", "v12_strategy", "v12_v5_9", "v91_flaky_root")}
@pytest.fixture(autouse=True)
def old_shipped(monkeypatch):
    """The older files that open a Sheet of their own, as it ships: the older road's figures are what they pin. What ships today has its own tests (test_story_write.py, test_freemotion.py, test_follow1_title.py)."""
    if os.path.basename(os.environ.get("PYTEST_CURRENT_TEST", "").split("::")[0]) in SHIPPED_BEFORE_FILES:
        for k, v in SHIPPED_BEFORE.items(): monkeypatch.setitem(core.DEFAULTS, k, (v, *core.DEFAULTS[k][1:]))

SHELF_ON_FILES = ("test_b_years2_24dec.py", "test_c2_long_stop.py", "test_claude_end_24dec.py", "test_duet_resil_guards.py", "test_gap_a1_24dec.py", "test_livesim.py", "test_refused_24dec.py", "test_standin_writer_25dec.py", "test_row30_24dec.py", "test_steady_24dec.py", "test_v94a.py")

@pytest.fixture(autouse=True)
def old_shelf(monkeypatch):
    """26 December 2026: the free shelf of 3D Short stories and old long drafts is off (preprod.OLD_SHELF, STORY_AHEAD_N 0); the older tests of those roads switch it on. As it ships: test_newworld_26dec.py"""
    if _test_file() in SHELF_ON_FILES:
        from whatifs import preprod as PP
        monkeypatch.setattr(PP, "OLD_SHELF", True); monkeypatch.setitem(core.DEFAULTS, "STORY_AHEAD_N", ("30", core.DEFAULTS["STORY_AHEAD_N"][1]))

@pytest.fixture(autouse=True)
def no_long_look(monkeypatch):
    """26 December 2026: the lab's weekly long film is picked from fresh uploads, which in fake mode change by the day: only its own test looks (test_newworld_26dec.py)."""
    if _test_file() != "test_newworld_26dec.py":
        from whatifs import outlier_lab as OL
        monkeypatch.setattr(OL, "_long", lambda seen: None)

@pytest.fixture(autouse=True)
def the_3d_road(monkeypatch):
    """The 3D story Shorts ship OFF (26 Dec 2026, test_no3d_26dec.py); the tests of that road, whose code stays, run it."""
    if "test_no3d_26dec.py" not in os.environ.get("PYTEST_CURRENT_TEST", ""): monkeypatch.setitem(core.DEFAULTS, "STORY_3D_ON", ("TRUE", *core.DEFAULTS["STORY_3D_ON"][1:]))

OWN_MOVE_FILES = ("test_ownfilm_2jan.py", "test_wholemove_1jan.py", "test_recipes_1jan.py", "test_firstday_1jan.py", "test_engine_home_2jan.py")

@pytest.fixture(autouse=True)
def the_machine_road(monkeypatch):
    """2 January 2027: our own movement makes every film (MOVERS = own). The older tests are of the road of the film machine and the bought makers, whose code stays for a trial: they run it. As it ships: test_ownfilm_2jan.py, and any file with WI_ROAD=own in the environment"""
    if _test_file() not in OWN_MOVE_FILES and os.environ.get("WI_ROAD") != "own": monkeypatch.setitem(core.DEFAULTS, "MOVERS", ("modal", core.DEFAULTS["MOVERS"][1]))

@pytest.fixture(autouse=True)
def nobody_acts(monkeypatch):
    """2 January 2027: the people of our films act (ACTING_ON), which makes scenes longer and adds pages. The older tests are of the film without it, whose road stays for every scene that has no action page; as it ships: test_acting_2jan.py."""
    if _test_file() not in ("test_acting_2jan.py", "test_monthmoney_27dec.py"): monkeypatch.setitem(core.DEFAULTS, "ACTING_ON", ("FALSE", core.DEFAULTS["ACTING_ON"][1]))

def _stand_in_drawing(d, names, env=None):
    """What ownmove.drawn gives back, at once: each scene a real clip of its own length, size and rate, its painting slid across the picture, and its report."""
    import json, subprocess
    from whatifs import ownmove as OM, truecolour as TC
    for n in names:
        with open(os.path.join(d, n + ".json"), encoding="utf-8") as f: plan = json.load(f)
        w, h = (OM.H, OM.W) if plan.get("tall") else (OM.W, OM.H); k = max(2, round(float(plan["secs"]) * OM.FPS)); big = f"scale={w + 192}:{h + 192}:force_original_aspect_ratio=increase:flags=fast_bilinear,crop={w}:{h}:x='96*n/{k}':y='48*n/{k}'"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(OM.FPS), "-i", os.path.join(d, plan["pic"]), "-vf", big, "-frames:v", str(k), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30", "-pix_fmt", "yuv420p", *TC.TAGS, os.path.join(d, n + ".mp4")], check=True, timeout=120)
        OM.strip(os.path.join(d, n + ".mp4"), os.path.join(d, n + ".jpg"), plan); yield n, {"marks": plan.get("marks") or [], "faces": [], "draw_s": 1.0}

@pytest.fixture(autouse=True)
def the_own_machines(monkeypatch):
    """1 January 2027: a walk on our own road (WI_ROAD=own) proves the order of the steps, the money and the waits. The six machines of ownmove.yml are played by the code they really run (ownmove.part) while the film waits for them, on a clock
    of its own; the drawing itself is a stand-in (test_wholedraw_2jan.py draws for real). Without it every walk waited forty real minutes for machines that no test starts, and then drew seventy scenes by itself."""
    if os.environ.get("WI_ROAD") != "own" or _test_file() in OWN_MOVE_FILES: return
    from whatifs import ownmove as OM
    monkeypatch.setattr(OM, "drawn", _stand_in_drawing); real = OM.make
    def make(jobs, p, wd, **how):
        t = [0.0]
        def sleep(s):
            if not t[0]: [OM.part(p["id"], k) for k in range(OM.MACHINES)]
            t[0] += s
        return real(jobs, p, wd, **{"sleep": sleep, "clock": lambda: t[0], **how})
    monkeypatch.setattr(OM, "make", make)

def _heal_clocks():
    """Every loaded whatifs module's own now_utc binding back to the real clock: a module first imported while a test had planted core.now_utc bound the planted clock itself (from core import now_utc at import time), and no undo of core's reaches it - premise._age_days then judged a 60-day-old bench row by the planted day and let it back into the coming lists."""
    core.now_utc = _REAL_NOW
    for m in list(sys.modules.values()):
        try:
            if str(getattr(m, "__name__", "")).startswith("whatifs") and getattr(m, "now_utc", None) is not None and m.now_utc is not _REAL_NOW: m.now_utc = _REAL_NOW
        except Exception: pass

@pytest.fixture(autouse=True)
def fresh_store(tmp_path):
    _heal_clocks()
    core._store = core.LocalStore(str(tmp_path / "sheet.json")); core._store.ensure_tabs()
    core._settings_cache = None
    with core._clock: core._cost_buf.clear(); core._session.clear()      # v8.1: spend counters are module-level, so every test starts with an empty month
    with core._lock: core._logbuf.clear()          # ... and an EMPTY log buffer: core.log keeps up to 40 lines in memory, so a line of one test was flushed into a LATER test's Sheet (found by the six-part run of the Checks: tests/test_v12_v5_9.py saw an earlier test's 'owner action' line); a line of one test never reaches the next test's Run_Log
    core._last_cost_flush[0] = __import__("time").time()          # v12 V2d: ... and with a FRESH flush clock - the cost log sends its rows by itself when its last sending is over 45 s old, which emptied the buffer under a test that reads it whenever a slow test had run before in the same process
    core._base["v"] = None; core._UNRELEASED.clear()          # G2: one test's Short never cuts the words of another test's lines
    from whatifs.org import finance as _fin; _fin.forget()          # v12 V4: Finance's cached read of Cost_Log never leaks between tests
    from whatifs import models as _m, fakes as _f          # v8.11: cache bookkeeping and the fake cache server start empty in every test
    _m.CACHE.__init__(); _f.FAKE_ANTHROPIC.reset(); _m._models = None
    from whatifs import governor as _g; _g._TRIAL.clear()          # the trial Short's own stop belongs to one job, never to the next test
    _sh = __import__("sys").modules.get("whatifs.shorts2"); _sh and _sh._TRIAL.clear()          # ... nor its id: an id is a minute long, so a later test of the same minute was taken for the trial (24 Dec 2026)
    _ss = __import__("sys").modules.get("whatifs.storysound"); _ss and hasattr(_ss.pieces, "cache_info") and _ss.pieces.cache_info().currsize and _ss.pieces.cache_clear()      # ... nor another test's shelf of music (2 Jan 2027)
    _sp = __import__("sys").modules.get("whatifs.storypics"); _sp and (_sp._FILM.clear(), _sp._FREE.clear())      # ... nor what a film of the same minute had bought (24 Dec 2026)
    _pb = __import__("sys").modules.get("whatifs.publish"); _pb and [os.remove(os.path.join(_pb._fake_drive(), n)) for n in os.listdir(_pb._fake_drive()) if n.startswith("paid_")]      # ... nor the archive of its paid pictures in the stand-in Drive: a new Sheet looks for it there (row 19)
    [os.remove(p) for p in __import__("glob").glob(os.path.join(core.WORK, "*", "back.json"))]      # ... nor the list of what an earlier try paid for, in the folder of a film of the same minute (25 Dec 2026)
    core.JOB.update(name="job", episode="")          # nor the job's name: a test that ran the daily learning job left "learn", and the next paused test's looks were refused (24 Dec 2026)
    _m.WAITED["s"] = 0.0          # the daily job's wait for half-price answers is one job's (24 Dec 2026: a test that waits by a false clock used up the next test's)
    _m._REFUSED.clear()          # JOB 19 (12): a provider's refusal remembered by one test's "job" never reaches the next test
    import shutil as _sh; _sh.rmtree(os.path.join(core.WORK, "_tts_cache"), ignore_errors=True)      # v9: the audio cache never leaks between tests
    _sh.rmtree(os.path.join(core.WORK, "_platform"), ignore_errors=True)          # ... nor what the offline platforms were sent: every test has a channel of its own (24 Dec 2026: the sender asks the channel first)
    core.set_setting("CREATIVE_REVIEW_FIRST_N", "0")
    core.set_setting("V11_FLIPS_DONE", "test")
    core.set_setting("FORMAT_FORCE", "F2")                      # v12 V2a: the older tests are the trial's tests; formats are tested on their own (test_v12_formats)
    core.set_setting("STAGE_OUT_FPS", "25")                     # SMOOTH (27 Dec 2026): the older tests draw a stage film at 25 a second as they were written; the out rates have their own tests (test_smooth_27dec), which set the cell
    core.set_setting("LADDER_ON", "FALSE")                      # v12 V2c-b: the older tests make long videos straight from the premise bench; the ladder has its own tests (test_v12_ladder), the rehearsal and the sweep walk it
    for _k, _v in list(OLD_ROADS.items()) + list(OLD_SCENE_RULES.items()) + list(OLD_SHOW.items()) + list(OLD_STANDARD.items()) + list(OLD_GAP.items()) + list(OLD_RETELL.items()) + list(OLD_BILL.items()) + list(OLD_JANUARY.items()) + list(OLD_SHORTLEARN.items()) + list(OLD_ROLES_B.items()) + list(OLD_LEARN22.items()) + list(OLD_SLOW.items()) + list(OLD_CLIPS.items()) + list(OLD_MOTION.items()) + list(OLD_INSIDE.items()) + list(OLD_VIEW.items()) + list(OLD_STRATEGY.items()) + list(OLD_DRAWN.items()) + list(OLD_LOOK.items()) + list(OLD_V4C.items()) + list(OLD_LIVING.items()) + list(OLD_SCREENS.items()) + list(OLD_V4B.items()) + list(OLD_OBS.items()) + list(OLD_SAIDSEEN.items()) + list(OLD_COUNCIL.items()) + list(OLD_REPAIR.items()) + list(OLD_LEARN.items()) + list(OLD_TURN.items()) + list(OLD_DESK9.items()) + list(OLD_DRIFT.items()) + list(OLD_F314.items()) + list(OLD_SIGHTS.items()) + list(OLD_HOOK2.items()) + list(OLD_JOB2B.items()) + list(OLD_FACE.items()) + list(OLD_MEND2.items()) + list(OLD_ROLES_R.items()) + list(OLD_ROLES_O.items()) + list(OLD_UPDATE1.items()) + list(OLD_WHOLELOOK.items()) + list(OLD_LONGCOLD.items()) + list(OLD_NEXTFILM.items()) + list(OLD_ENDING_GUESS.items()) + list(OLD_PROMISE.items()) + list(OLD_LOUD.items()) + list(OLD_FLOW.items()) + list(OLD_MOVE.items()) + list(OLD_VIEWER.items()) + list(OLD_COVER.items()) + list(OLD_WORLDS.items()) + list(OLD_MASTERS.items()) + list(OLD_CLICK.items()) + list(OLD_K45.items()) + list(OLD_PAINTED.items()) + list(OLD_OPENINGS.items()) + list(OLD_SUPERVISOR.items()) + list(OLD_LOOK_FIRST.items()):
        if _k == "CLICK_KEPT_ON" and "clickkept" in _test_file(): continue      # law 16 and the timed loud covers are proved in tests/test_clickkept_29dec.py
        if _k in ("RETELL_ON", "BESIDE_HIT_ON") and _test_file() == "test_monthmoney_27dec.py": continue      # the month's one list and docs table ship today's cells
        core.set_setting(_k, _v)      # v12 V2d: the older tests buy 5-second clips of the model they were written for; the clip market and the month's split have their own tests (test_v12_money), the rehearsal and the sweep run them
    from whatifs import formats as _fm; _fm.use("")
    from whatifs import sellers as _sl; _sl.FIRST_FULL = False      # 30 Dec 2026: the older tests of the half price stand before any film was made; the exception has its own test (test_flowplan_30dec)
    core.set_setting("DEEP_TRIAL_ON", "FALSE")                  # v11: the monthly Deep Trial is tested on its own (test_v11_deeptrial)                  # v11: the November allowance flip is tested on its own (test_v11_stage_a)            # v10.2: older tests expect direct scheduling; the owner review gate is tested in test_v102 + the rehearsal
    core.set_setting("DUTIES_ON", "FALSE")      # RULING_B10D (4): the dated seed duty (2027-01-01) never makes another test depend on today's date; duties tests set TRUE
    core.set_setting("CLIP_SOUND_ON", "FALSE")      # TOOLS S1: the older tests pin today's sound and today's cost lines; the clips' own sounds have their own tests (tests/test_tools_clip_sound.py)
    core.set_setting("RND_STANDING_TOPICS", "")      # DUET JOB 42: the older tests run without R&D's standing monthly topics (they pin the agenda and the Board's memos as written); its own tests: tests/test_job42_rnd_topics.py
    core.set_setting("GEMINI_FUNDED_USD", "1000")      # G2 (22 Dec 2026): the older tests' Sheet has told Google's balance, so the door stays ON for them; a blank, zero or short one has its own tests (tests/test_google_balance_22dec.py)
    core.set_setting("SEED_ON", "FALSE")      # SEED (12 Dec): the older tests run without the seed (their benches, judge calls and research agenda as written); its own tests: tests/test_seed_s.py
    core.set_setting("SCENE_FELT_OK", "TRUE")      # his lock (item 1081): no Short before he felt a scene; every test that makes one says he did - the lock's own tests: tests/test_rehearse_22dec.py
    core.set_setting("SHORT_HOOK_WORDS_AIM", "12")      # UPDATE2 E2: the older tests' briefs keep the hook of 12 words they were written to; the aim of 8 has its own tests (tests/test_update2_e2.py)
    yield
    core._settings_cache = None

_SKIPPED = []          # v12 B0b: every skipped test of the run, for the no-skip rule (tests/skip_policy.py)
_FAILED_IDS = []       # v12 B0b: the episode ids a FAILED test printed. Some tests make time-based ids and the fake pipeline is seeded by the id, so the id reproduces the failure (tools/sweep.py)
def pytest_runtest_logreport(report):
    if report.skipped and not hasattr(report, "wasxfail"):
        why = report.longrepr[2] if isinstance(report.longrepr, tuple) and len(report.longrepr) == 3 else report.longrepr
        _SKIPPED.append(f"{report.nodeid}: {why}")
    if getattr(report, "failed", False):
        import re
        ids = sorted(set(re.findall(r"EP\d{12}", str(getattr(report, "capstdout", "") or "") + str(getattr(report, "capstderr", "") or ""))))
        line = f"{report.nodeid}: {', '.join(ids[:6])}"
        if ids and line not in _FAILED_IDS: _FAILED_IDS.append(line)

def _no_skip_verdict(session):
    from tests.skip_policy import verdict
    ok, msg = verdict(_SKIPPED)
    if msg: print("\n" + msg, flush=True)
    if not ok and session.exitstatus == 0: session.exitstatus = 1          # a strict run (GitHub's Checks) is RED when any test skipped; another failure code is never replaced

def pytest_sessionfinish(session, exitstatus):
    shutil.rmtree(_TMP, ignore_errors=True)
    for line in _FAILED_IDS: print("\nEPISODE-IDS " + line, flush=True)          # read by tools/ci_report.py: the ids go onto the public run page
    _no_skip_verdict(session)

# The unit suite in parallel parts (tests/_shard.py): RE_SHARD="i/N" keeps part i of N (GitHub's Checks run N parts, one machine each); unset or empty = every test
def pytest_report_header(config):
    from tests._shard import from_env
    part = from_env(os.environ)
    return None if part is None else f"RE_SHARD {part[0]}/{part[1]}: this run holds one of {part[1]} parts of the suite"

def pytest_collection_modifyitems(config, items):
    from tests._shard import from_env, split
    part = from_env(os.environ)
    if part is None: return                                                       # no RE_SHARD: nothing is deselected
    kept, dropped = split(items, part)                                            # raises when a part keeps none of a real suite
    if dropped:
        config.hook.pytest_deselected(items=dropped); items[:] = kept

@pytest.fixture
def setting():
    def _set(key, value): core.set_setting(key, value)
    return _set

