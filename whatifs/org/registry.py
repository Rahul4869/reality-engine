"""Department registry: what each department is for, the code it wraps, its rhythm, levers, thinking cap, owned checks and the call sites that really run under the runner. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import ast, json, os
from whatifs.core import S, store, now_utc
from whatifs.org import DEPARTMENTS

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CADENCES = ("tick", "episode", "daily", "weekly", "monthly")
INJECT_MODES = ("brief", "prompt")      # brief = the playbook is handed over with the work order; prompt = it is put into the model's system prompt and proven there
EVERYONE = ("owner_memo", "performance_memo", "problem_memo", "decision_memo", "ticket")       # memo types every department must load

# mission; wraps = the existing modules it owns (wrapped, never duplicated); cadence; levers = the Settings cells it may change (type, range, step and
# the direction that needs the owner: whatifs/org/levers.py); cap_inr = monthly cap for its own paid THINKING (None = it has no paid thinking of its own; production money stays
# with the governor); takes = memo types beyond EVERYONE; inject = how the Palace playbook reaches its work.
DEPTS = {
    "D0":  {"scoreboard": "none: carries his words, which move no viewer number themselves", "mission": "capture every owner input verbatim, route it, guarantee it is honoured; the input desk, his three messages, the click lists, Decided while you were away, delivering the recharge advice", "cadence": "tick", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/wa.py", "whatifs/notify.py", "whatifs/dash.py", "whatifs/owner_view.py", "whatifs/org/desk.py"), "levers": ("WA_ON", "DASH_ON"), "takes": ()},
    "D1":  {"scoreboard": "watch hours", "mission": "goals, the monthly and weekly plan, cadence, priorities, budget allocation, urgency; the department line, the pre-mortem and risk register, the calendar", "cadence": "daily", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/replan.py", "whatifs/manage.py", "whatifs/org/strategy.py", "whatifs/org/risk.py"), "levers": ("STANDARD_MAX_LONG_PER_MONTH", "PUBLISH_DAYS", "VIDEOS_PER_MONTH_EST", "FORMAT_SHARE_F1", "FORMAT_SHARE_F2", "FORMAT_SHARE_F3", "THINK_BOOST_VARIANTS",
                       "SHORTS_PER_WEEK", "SHORTS_PER_MONTH", "MOVING_SHARE_LONG", "DEEP_TRIAL_ON", "CASEFILES_ON", "DRAWN_SHARE_PCT", "EXPLORE_ROUNDS_WEEK", "DEPT_LINE_N", "DEPT_LINE_HIST_MIN", "DEPT_LINE_BAND_PCT"), "takes": ()},      # v12 V4: the plan's cells are Strategy's. v12 DRAWN: + the drawn arm's share (the memo's design question E: D1 once it is wired)
    "D2":  {"scoreboard": "views", "mission": "automatic research: outliers, techniques, platform policy, tools, audience, competitors; the feature and release-mechanics watches", "cadence": "daily", "cap_inr": 300, "inject": "brief",
            "wraps": ("whatifs/org/rnd.py", "whatifs/outlier_lab.py", "whatifs/demand.py", "whatifs/research.py", "whatifs/scout.py", "whatifs/facts_watch.py", "whatifs/aspects.py", "whatifs/observatory.py"), "levers": ("RESEARCH_ON", "IDEA_MIN_VIEWS", "RESEARCH_PER_WEEK", "ASPECT_STALE_DAYS", "OBS_CAP_INR", "OBS_PAIRS_PER_WEEK", "OBS_HIT_MULT", "OBS_ALPHA"), "takes": ()},
    "D3":  {"scoreboard": "share watched", "mission": "assess every research and creative memo: evidence, novelty, impact, feasibility, cost, risk; scoring medium cases, screening knowledge against the core", "cadence": "weekly", "cap_inr": 120, "inject": "brief",
            "wraps": ("whatifs/org/board.py", "whatifs/room2.py"), "levers": ("BOARD_MIN_EVIDENCE",), "takes": ("research_memo",)},
    "D4":  {"scoreboard": "share watched", "mission": "premises, scripts, jokes, hooks, world-building", "cadence": "episode", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/premise.py", "whatifs/room.py", "whatifs/room2.py", "whatifs/hooks.py", "whatifs/show.py", "whatifs/playbook.py", "whatifs/doctor.py"),
            "levers": ("ROOM_MODE", "ROOM_V2_DRAFTS", "REHOOK_MAX_GAP_SEC", "JOKE_EVERY_SEC_LONG", "COLD_OPEN_LORE_FREE_SEC", "DOCTOR_SHARE_PCT"), "takes": ()},
    "D5":  {"scoreboard": "views", "mission": "titles, thumbnails, the promise, packaging tests", "cadence": "episode", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/packaging.py", "whatifs/art.py"), "levers": ("PROMISE_BY_SEC",), "takes": ()},
    "D6":  {"scoreboard": "share watched", "mission": "stills, animated scenes, living characters, particles, micro-cuts, the render", "cadence": "episode", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/media.py", "whatifs/anim.py", "whatifs/living.py", "whatifs/render.py", "whatifs/shotplan.py", "whatifs/opening.py", "whatifs/clips.py", "whatifs/motion.py", "whatifs/stock.py", "whatifs/path.py", "whatifs/drawn.py", "whatifs/scenes.py", "whatifs/lookalike.py"),
            "levers": ("ANIM_SHOTS", "VISUAL_CHANGE_MAX_S", "PARTICLES_ON", "LIVING_CHARACTERS_ON", "RESTYLE_SHARE_PCT", "CAMERA_MOTION", "OPENING_FIT", "OPENING_ENLARGE_MAX", "MOVING_SHARE_MIN_LONG", "STOCK_SHARE_MAX_PCT", "ACT_MIN_S", "PLACE_CHANGES_PER_MIN_MAX",
                       "DRAWN_TEXT_MIN_PCT", "SHORT_GRADE_ON", "LOOK_SIMILAR_MAX"), "takes": ()},      # v12 DRAWN: the drawn scenes' smallest text (the arm's share is D1's: the memo's design question E, D1 wired by V4)      # v12 V2c-b2b: the opening from the Short's footage
    "D7":  {"scoreboard": "share watched", "mission": "voices, sound worlds, story events, the music bed, the pause before a punchline", "cadence": "episode", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/voice.py", "whatifs/tts_gemini.py", "whatifs/sound.py"), "levers": ("SOUND_DESIGN_ON", "TTS_ENGINE", "SHORT_SOUND_BY_S", "MAKER_LINE_MAX_WORDS"), "takes": ()},
    "D8":  {"scoreboard": "share watched", "mission": "the Feature Contract, the Impact Map, the enforcement matrix, problem memos, the repair loop; the never-forget core's checks, the slop and variety rules for additions", "cadence": "episode", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/contract.py", "whatifs/enforce.py", "whatifs/qc.py", "whatifs/fixes.py", "whatifs/org/exam.py", "whatifs/org/repairs.py"), "levers": ("CONTRACT_OFF", "BREAKOUT_HARD_BAR", "CRITIQUE_MIN", "GOLD_PAIRS_PER_CARD", "EXAM_PASS_PCT", "DRIFT_BAND_SLOP", "DRIFT_BAND_SIMILAR", "DRIFT_BAND_SOURCED_PCT", "DRIFT_BAND_FLOOR_PCT", "DRIFT_BAND_VARIETY"), "takes": ("repair_memo",)},
    "D9":  {"scoreboard": "views", "mission": "uploads, the release sheet (every setting of every platform set by code and read back), one native upload of a Short per platform, schedules, spin-offs; the HD gate, release levers, receipts", "cadence": "episode", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/publish.py", "whatifs/spinoff.py", "whatifs/deeptrial.py", "whatifs/specials.py", "whatifs/release.py"),
            "levers": ("REEL1_DELAY_MIN", "NEXT_LINK_ON", "IG_TRIAL_REELS_ON", "SHORT_THUMB_ON", "SHORT_LOCALIZE_ON"), "takes": ()},      # v12 V2c-b2: two rows of the release sheet; v12 F302: + SHORT_LOCALIZE_ON
    "D10": {"scoreboard": "watch hours", "mission": "analytics, technique evidence, sampling, forecasts, the 48-hour monitor, the ladder from a Short to its long video (the promote rule), the winner's follow-up; appetite, psyche results, experiments, action results, promise accuracy", "cadence": "daily", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/org/learning.py", "whatifs/brain.py", "whatifs/breakout.py", "whatifs/growth.py", "whatifs/reach.py", "whatifs/ladder.py"),
            "levers": ("BRAIN_ON", "BRAIN_HOLDOUT", "LADDER_WINDOW_DAYS", "LADDER_MIN_ENGAGED"), "takes": ()},
    "D11": {"scoreboard": "none: guards the month's money, which moves no viewer number", "mission": "caps, the guard, the breakout fund, cost forecasts, spend vetoes; the ring-fence, value per rupee, the treasury, cost lines, pricing medium cases, build caps", "cadence": "daily", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/governor.py", "whatifs/costguard.py", "whatifs/org/finance.py"), "levers": ("BUDGET_GUARD_PCT", "BREAKOUT_FUND_CAP_INR", "AUTO_FIX_PAID_INR", "MONTH_RESERVE_INR", "AUDIT_EVERY_M", "FEATURES_EVERY_D", "EXAM_EVERY_D", "BUILD_CAPS"), "takes": ()},
    "D12": {"scoreboard": "none: keeps the machine running", "mission": "reliability, the watchdog, model ladders, deprecations, incidents, build requests; builds and repairs inside caps, the self-hosted runner, model ladders", "cadence": "tick", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/steward.py", "whatifs/builds.py", "tools/repair.py"), "levers": ("PREFLIGHT_ON",), "takes": ("build_request",)},
    "D13": {"scoreboard": "share watched", "mission": "the viewer's seat: what a first-time viewer meets is measured and repaired before any picture is paid - the promise first, a voice that breathes, few numbers", "cadence": "episode", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/org/audience.py", "whatifs/org/layman.py", "whatifs/org/shortseat.py", "whatifs/org/inside.py"),
            "levers": ("NUMBERS_PER_MIN_MAX", "GRAPHICS_MAX_LONG", "GRAPHICS_FREE_SEC", "BREATH_EVERY_S", "PLAIN_HARD_PER_MIN_MAX", "PLAIN_OPENING_HARD_MAX", "PLAIN_HARD_PER_SENTENCE_MAX",
                       "SHORT_HOOK_WORDS_MAX", "SHORT_HOOK_BY_S", "SHORT_NUMBERS_MAX", "SHORT_EXPERT_MAX", "SHORT_PROMISE_WORDS_MAX", "SHORT_TELLS_MAX",
                       "INSIDE_MIN_PCT_F1", "INSIDE_MIN_PCT_F2", "INSIDE_MIN_PCT_F3", "LECTURE_MAX_F1", "LECTURE_MAX_F2", "LECTURE_MAX_F3", "ENDING_FREE_S",
                       "VIEW_FLOOR_WATCH_S", "VIEW_FLOOR_EYE_WAIT_H", "VIEW_FLOOR_REFS_MAX", "VIEW_FLOOR_DOWNS_MAX", "LOOK_BAR_PCT"), "takes": ()},      # v12 V1c: the judged floor's minute, the owner's eye, his references and down-canaries
    "D14": {"scoreboard": "views", "mission": "the short video as a product of its own: its formats, its brief, three scripts judged blind, every second animated, the loop - built to win alone, never a cut-down", "cadence": "episode", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/shorts2.py",),
            "levers": ("SHORT_SHARE_S1", "SHORT_SHARE_S2", "SHORT_SHARE_S3", "SHORT_SHARE_A", "SHORT_SHARE_B", "SHORT_SHARE_C", "SHORT_SHARE_D", "SHORT_MIN_S", "SHORT_MAX_S_S1", "SHORT_MAX_S_S2", "SHORT_MAX_S_S3",
                       "SHORTS_BREAKOUT_X", "FOLLOWUP_WITHIN_H", "CHALLENGER_SHARE_HOOK", "CHALLENGER_SHARE_TITLE", "CHALLENGER_SHARE_SHORT"), "takes": ()},      # v12 V2c-b: the cadence and the double-down line
    "C":   {"scoreboard": "watch hours", "mission": "bring research, creative, owner, performance and problem memos together, decide, issue tickets - five jobs: the monthly plan with D1, medium decisions (DO, TEST FIRST, LATER, NO), act or explain, the company line and scorecard, answering the auditor", "cadence": "weekly", "cap_inr": 150, "inject": "brief",
            "wraps": ("whatifs/org/council.py",), "levers": ("ORG_SLA_HOURS", "PROMISE_MIN_PCT"), "takes": ("assessment_memo", "creative_memo")},
    "A":   {"scoreboard": "none: it only judges the other departments' facts and moves no viewer number itself", "mission": "once a month read the facts alone - never a reason, a memo's body or a brief - with a model that is not the CEO's, and point out at most five things; it can change nothing", "cadence": "monthly", "cap_inr": None, "inject": "brief",
            "wraps": ("whatifs/org/audit.py",), "levers": (), "takes": ()},      # v12 V4c step 13: no lever, no cap (its money is the maintenance reserve's), no playbook of its own
    "L":   {"scoreboard": "none: keeps the knowledge clean", "mission": "keep the Palace consolidated, free of duplicates and contradictions, versioned and bounded", "cadence": "weekly", "cap_inr": 40, "inject": "brief",
            "wraps": ("whatifs/org/palace.py",), "levers": ("PALACE_PLAYBOOK_TOKENS", "PALACE_PLAYBOOK_TOKENS_BY_DEPT", "PALACE_LIMITS_SHARE", "PALACE_REVIEW_DAYS", "PALACE_KIND_CAPS"),
            "takes": ("takeaway",)},
}
TAKEAWAY_CAP_INR = 60          # monthly cap for model-written takeaways across all departments (about Rs 0.5 each; none is written by a model yet)

# v12 B6a: the creative runs whose playbook goes INTO the model prompts (ORG_PROMPT_INJECT): trigger -> tasks that receive it (never the blind judges,
# never the mechanical passes), the key call that must carry it, the calls that may add ONE proposal for the Council, the narration calls that must
# pay the show's continuity debt (whatifs/org/canon.py). Every other run of the department stays in its base mode.
PROMPT = {
    "D4": {t: {"tasks": ("scout", "showrunner", "memo", "bible", "writer", "rewrite", "punchup"), "key": "writer", "propose": ("showrunner", "bible"),
               "must": ("writer", "rewrite")} for t in ("write", "draft")},
    "D5": {"package": {"tasks": ("packager",), "key": "packager", "propose": ("packager",), "must": ()}},
    "D6": {"plan": {"tasks": ("director",), "key": "director", "propose": ("director",), "must": ()}},
    "D14": {"write": {"tasks": ("short_writer",), "key": "short_writer", "propose": (), "must": ()}},      # v12 V2c: the Short's writers get the Shorts Studio's playbook in their prompt
}
CREATIVE_RUNS = (("D4", "write"), ("D5", "package"), ("D6", "plan"))      # judged by palace_injected / palace_cited (D4 write = the episode's script)

# The call sites that run under the runner today: department -> ((file, trigger), ...). entry_issues() reads the files and fails when a call
# named here is missing or a call found there is not named here.
ENTRY = {
    "D4":  (("whatifs/episode.py", "write"), ("whatifs/preview.py", "draft")),      # v12 B6a: pre-production writing is a D4 run too
    "D5":  (("whatifs/episode.py", "package"), ("whatifs/manage.py", "rescue")),      # v12 B10 (issue 13): the packaging rescue of the daily learning job
    "D6":  (("whatifs/episode.py", "plan"), ("whatifs/episode.py", "assets"), ("whatifs/episode.py", "render"), ("whatifs/episode.py", "drawn"), ("whatifs/episode.py", "look_fix"), ("whatifs/org/repairs.py", "repair")),      # v12 DRAWN: the explaining moments (only with DRAWN_ON: not an EPISODE_RUN)
    "D7":  (("whatifs/episode.py", "voice"), ("whatifs/shorts2.py", "short_voice")),      # v12 V2c: a Short is voiced by the same voice job
    "D8":  (("whatifs/episode.py", "script_gate"), ("whatifs/episode.py", "final_gate"), ("whatifs/shorts2.py", "short_gate"), ("whatifs/shorts2.py", "short_file_gate"), ("whatifs/release.py", "release_gate")),      # v12 V2c-b2: the gate after a Short's uploads
    "D9":  (("whatifs/episode.py", "publish"), ("whatifs/release.py", "short_publish")),      # v12 V2c-b2: a Short goes out through Publishing's own run
    "D10": (("whatifs/cli.py", "daily"), ("whatifs/ladder.py", "promote")),      # v12 V2c-b: the promote rule runs when a long video is about to start
    "D2":  (("whatifs/cli.py", "daily"), ("whatifs/cli.py", "weekly"), ("whatifs/cli.py", "observe"), ("whatifs/cli.py", "brief"), ("whatifs/cli.py", "trends")),             # v12 B5: the learning job runs R&D first (daily always, weekly when due); v12 B10 (issues 13, 44): the hand-started brief and the trends job
    "D3":  (("whatifs/cli.py", "assess"),),                                          # v12 B5: then the Review Board, whenever a research memo waits
    "D1":  (("whatifs/cli.py", "review"),),                                          # v12 V4: Strategy's daily review, in the learning job's strategy round
    "D11": (("whatifs/cli.py", "watch"),),                                           # v12 V4: Finance's daily watch, in the learning job's strategy round
    "D0":  (("whatifs/org/desk.py", "desk"),),      # v12 B9: the owner's desk - a tick that has an input to weigh
    "D12": (("whatifs/org/execute.py", "operate"),),
    "D13": (("whatifs/episode.py", "seat"), ("whatifs/episode.py", "probe"), ("whatifs/shorts2.py", "short_seat"), ("whatifs/episode.py", "floor"), ("whatifs/org/verdicts.py", "verdict"), ("whatifs/shorts2.py", "short_look"), ("whatifs/episode.py", "look"), ("whatifs/org/repairs.py", "repair")),      # v12 V1: the viewer's seat, right before the Animation Director; V2c: the seat for a Short; V1c: the judged floor (never demanded by a gate: it runs only on a film the measured checks passed) and his verdict scoring it (on his tap)
    "A":   (("whatifs/manage.py", "audit"),),                                        # v12 V4c step 13: the independent auditor's monthly run, in the daily learning job
    "L":   (("whatifs/cli.py", "librarian"),),                                      # v12 B8: the Librarian's weekly run, in the daily learning job
    "D14": (("whatifs/shorts2.py", "write"), ("whatifs/shorts2.py", "make"), ("whatifs/cli.py", "special"), ("whatifs/cli.py", "casefiles")),                                        # v12 V2c: the Shorts Studio writes and makes every standalone Short
    "C":   (("whatifs/cli.py", "session"),),      # v12 B6b: the Council's session, in the learning job's council round
}
# Departments with no run of their own yet -> the build batch that wires them. The list is empty: a department without a run is a red build (tests/test_v12_org.py).
PENDING = {}      # v12 B10 (issue 13): empty for good - a department without a run of its own is a red build
OFF_SWITCH = {"C": "COUNCIL_ON", "L": "LIBRARIAN_ON"}      # v12 B6b, RUL-MU2r2 H3: a wired department whose own switch is off cannot act - the ladder skips it and no money is held for it

# The runs an episode must have finished before each gate (the gate itself is the run in flight).
EPISODE_RUNS = {
    "script": (("D4", "write"), ("D7", "voice"), ("D5", "package"), ("D6", "plan"), ("D13", "probe"), ("D13", "seat")),
    "final":  (("D4", "write"), ("D7", "voice"), ("D5", "package"), ("D6", "plan"), ("D13", "probe"), ("D13", "seat"), ("D8", "script_gate"), ("D6", "assets"), ("D6", "render")),
    "short":  (("D14", "write"), ("D7", "short_voice"), ("D13", "short_seat")),          # v12 V2c: a standalone Short before its own gate
    "short_file": (("D14", "write"), ("D7", "short_voice"), ("D13", "short_seat"), ("D8", "short_gate"), ("D14", "make")),      # v12 V2d-b: a Short's finished file before its own gate
    "release": (("D9", "short_publish"),),                                                # v12 V2c-b2: a Short's uploads before its release gate
}
GATE_RUNS = {"script": ("D8", "script_gate"), "final": ("D8", "final_gate"), "short": ("D8", "short_gate"), "short_file": ("D8", "short_file_gate"), "release": ("D8", "release_gate")}

# Which department owns each contract check (a failed check becomes a problem memo to that department).
CHECK_OWNER = {
    "retention": "D4", "no_retired": "D4", "idea_evidence": "D4", "joke_density": "D4", "send_and_awe": "D4", "hook_lab": "D4", "owners_cut": "D4", "cold_open": "D4",
    "emotion_beat": "D4", "audience_asks": "D4", "verdict_style": "D4", "originality": "D4", "end_tease": "D4", "time_ladder": "D4", "exhibits": "D4", "evidence_first": "D4",
    "grimm_prototype": "D4", "verdict_line": "D4", "research": "D2", "brain_playbook": "D10", "docs_current": "D12", "palace_health": "L",
    "designed_voices": "D7", "music_bed": "D7", "animation": "D6", "real_motion": "D6", "no_frozen_frames": "D6", "slop_guard": "D6", "impact_map": "D6",
    "visual_change": "D6", "living_characters": "D6", "aliveness": "D6", "promise_paid": "D6", "thumbnails": "D5", "titles": "D5", "chapters": "D5",
    "self_review": "D8", "breakout_bar": "D1", "dept_contract": "D8", "takeaways_written": "D8", "problem_loop_closed": "D8",
    "decisions_executed": "C", "lever_verified": "D12", "research_cadence": "D2", "strategy_live": "D1", "owner_memos_honoured": "D0", "aspect_map": "D2", "council_held": "C", "learning_due": "D10", "card_fields": "D10", "doctor_learned": "D10","palace_injected": "D4", "palace_cited": "D4", "canon_in_brief": "D4",
    "viewer_numbers": "D13", "viewer_breath": "D13", "viewer_promise": "D13", "viewer_plain": "D13", "viewer_probe": "D13", "viewer_inside": "D13", "format_kept": "D4", "format_ending": "D4",
    "short_open": "D13", "short_plain": "D13", "short_shape": "D13", "short_sights": "D13", "short_first": "D13", "short_kept": "D14", "short_story": "D14", "short_contract": "D8", "topic_ladder": "D10", "release_sheet": "D9",
    "moving_share": "D6", "stock_share": "D6", "short_moving": "D6", "short_sound": "D7", "short_type": "D13", "short_open_move": "D13", "short_scenes": "D13", "short_bed": "D7", "short_stranger": "D13", "film_stranger": "D13",      # v12 V2d-b: the motion ladder, real footage, a Short's first second
    "opening_footage": "D6", "opening_shown": "D6", "camera_path": "D6", "camera_shown": "D6",                                       # v12 V2c-b2b: the long video opens on its Short's footage
    "cliffhanger": "D4",                                                                                                           # v12 V4b step 3b: the launch pair's cliff - the writers' ending (as format_ending)
    "psyche_tags": "D4", "short_psyche": "D4",                                                                                    # v12 V4b step 7: the psyche tags (memo 3.7, D4)
    "depth_frozen": "D4",                                                                                                          # v12 V4b step 8a: the depth brief frozen (memo 3.8 B7; rnd.ORG_CHECKS)
    "appetite_plan": "D1",                                                                                                         # v12 V4b step 6a: the appetite plan before the final gate - the breakout's department
    "viewer_floor": "D13",                                                                                                          # v12 V1c: the judged floor
    "makers_line": "D7",                                                                                                            # v12 V1c: the maker's line
    "one_story": "D5",                                                                                                              # v12 V1c: one story (the thumbnail is the picture the film opens on)
    "look_variety": "D6", "short_variety": "D6",                                                                                  # v12 V5 step 11: a film's pictures against the last ten films of its kind (D6)
    "short_look": "D13", "look_bar": "D13",                                                                                                            # v12 DRAWN-b: the look bar for a Short
    "compilation_new": "D9", "compilation_shape": "D9", "compilation_words": "D9",                                                                              # v12 F301: the month's compilation - RUL-GJ J6-1 / RUL-GJ2 J7-2: D9, whose wraps hold whatifs/spinoff.py, the maker of the compilation and of its judged words
    "drawn_plan": "D6", "drawn_shown": "D6",                                                                                        # v12 DRAWN: the drawn scenes on the shot list and on the finished file
    "long_cold": "D10",                                                                                        # JOB K15: the drawn long films' cold start (the learning core's door reading)
}

RESTS = ("D2", "D3", "C")      # STAGE 1b row 13: the weekly research, the Board that judges it and the Council that decides on it change the old road's films alone. D2's free daily look and its watch on the platforms' rules go on
def rests(dept):
    """Does this department's paid thinking rest, because the story road makes the films? Then it asks nothing, waits for nothing, and no money is kept back for it."""
    from whatifs import storyshort as STY
    return dept in RESTS and STY.on()

def runnable(dept):
    """Can this department act today (does any call site run it under the runner)? The escalation ladder skips a holder that cannot."""
    return dept in ENTRY and (dept not in OFF_SWITCH or S(OFF_SWITCH[dept], bool)) and (dept == "D2" or not rests(dept))

def inject(dept, trigger=None):
    """How the playbook reaches this run: 'prompt' for a creative run named in PROMPT while ORG_PROMPT_INJECT is on, else the department's base mode."""
    if trigger is not None and trigger in PROMPT.get(dept, {}) and S("ORG_PROMPT_INJECT", bool): return "prompt"
    return DEPTS[dept]["inject"]

def prompted(dept):
    """Does any run of this department put its playbook into a model prompt (and so must CITE what it applied)? v12 B6a: D4, D5, D6."""
    return bool(PROMPT.get(dept)) and S("ORG_PROMPT_INJECT", bool)

def prompt_spec(dept, trigger):
    """{'tasks', 'key', 'propose', 'must'} of a creative run ({} when the run has no prompt spec)."""
    return dict(PROMPT.get(dept, {}).get(trigger) or {})

def takes(dept, mtype):
    return mtype in EVERYONE or mtype in DEPTS[dept]["takes"]

def may_change(dept, key):
    """Is this Settings cell one of the department's levers?"""
    return key in DEPTS.get(dept, {}).get("levers", ())

def check_owner(fid):
    return CHECK_OWNER.get(fid, "D8")

def caps():
    """{department: monthly thinking cap in rupees}; setting ORG_CAPS_INR = {"D2": 250} overrides single departments."""
    out = {d: v["cap_inr"] for d, v in DEPTS.items() if v["cap_inr"] is not None}; out["takeaways"] = TAKEAWAY_CAP_INR
    try:
        ov = json.loads(S("ORG_CAPS_INR") or "{}")
        if isinstance(ov, dict): out.update({k: float(v) for k, v in ov.items() if k in out and float(v) >= 0})
    except Exception: pass
    return out

def spent(dept, st=None, now=None):
    """Rupees this department's own thinking runs (budget 'org') have cost this month, from Org_Audit."""
    st = st or store(); mk = (now or now_utc()).strftime("%Y-%m"); total = 0.0
    for r in st.rows("Org_Audit"):
        if r.get("dept") == dept and r.get("budget") == "org" and str(r.get("ts") or "").startswith(mk):
            try: total += float(r.get("cost_inr") or 0)
            except (TypeError, ValueError): pass
    return round(total, 2)

_CALLS: dict = {}
_RUNNER = "whatifs.org.runner"
def _calls(rel, root=None):
    """Every `<x>.work("<dept>", "<trigger>", ...)` / `.run(...)` call written in a file, read from its syntax tree (remembered per file change).
    v12 B10 (issue 219): what the scan cannot read is kept beside it as issues (see _unreadable) - a variable is never resolved."""
    p = os.path.join(root or ROOT, *rel.split("/"))
    try: m = os.path.getmtime(p)
    except OSError: return None
    if _CALLS.get(p, (None, None))[0] != m:
        with open(p, encoding="utf-8") as f: tree = ast.parse(f.read())
        found, bad, names = set(), [], set()
        for n in ast.walk(tree):                                      # the names this file binds to the runner MODULE
            if isinstance(n, ast.Import): names |= {a.asname for a in n.names if a.name == _RUNNER and a.asname}
            elif isinstance(n, ast.ImportFrom) and n.module == "whatifs.org": names |= {a.asname or a.name for a in n.names if a.name == "runner"}
            elif isinstance(n, ast.ImportFrom) and n.module == _RUNNER and any(a.name in ("work", "run") for a in n.names):
                bad.append('imports the runner\'s work by name - call it as RUN.work("<dept>", "<trigger>", ...)')
            if isinstance(n, ast.Import) and any(a.name == _RUNNER and not a.asname for a in n.names): bad.append("imports the runner without a name - write: from whatifs.org import runner as RUN")
            if isinstance(n, ast.ImportFrom) and n.level and ((n.module == "runner" and any(a.name in ("work", "run") for a in n.names)) or (not n.module and any(a.name == "runner" for a in n.names))): bad.append("imports the runner by a relative path - write: from whatifs.org import runner as RUN")
        def ours(x): return isinstance(x, ast.Attribute) and x.attr in ("work", "run") and isinstance(x.value, ast.Name) and x.value.id in names
        called = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("work", "run"):
                called.add(id(n.func))
                if (len(n.args) >= 2 and all(isinstance(a, ast.Constant) and isinstance(a.value, str) for a in n.args[:2])
                        and n.args[0].value in DEPARTMENTS): found.add((n.args[0].value, n.args[1].value))
                elif ours(n.func): bad.append("a runner call whose department or trigger is not written out")
        bad += ["the runner's work is given another name" for n in ast.walk(tree) if ours(n) and id(n) not in called]
        _CALLS[p] = (m, found, sorted(set(bad)))
    return _CALLS[p][1]

def _unreadable(rel, root=None):
    """v12 B10 (issue 219): the runner calls of one file that the scan cannot read: a bare import, a variable department or trigger, another name."""
    return [] if _calls(rel, root) is None else list(_CALLS[os.path.join(root or ROOT, *rel.split("/"))][2])

def entry_issues(root=None):
    """Is the registry honest? Every department is either wired (each named call site exists in the code) or pending - never both, never neither;
    a runner call that exists in ANY file of the package but is missing here is reported too; registry data points only at real files, cells and checks."""
    p = []
    both = set(ENTRY) & set(PENDING); none = set(DEPARTMENTS) - set(ENTRY) - set(PENDING)
    if both: p.append("wired AND pending: " + ", ".join(sorted(both)))
    if none: p.append("neither wired nor pending: " + ", ".join(sorted(none)))
    if set(DEPTS) != set(DEPARTMENTS): p.append("the registry and the department list differ")
    named = {}
    for dept, sites in ENTRY.items():
        for rel, trig in sites: named.setdefault(rel, set()).add((dept, trig))
    base = root or ROOT                                              # v12 V1c (the finish; break S2-44): EVERY file of the package is read - a runner call in a file the registry does not name is reported too
    for dp, _dn, fn in os.walk(os.path.join(base, "whatifs")):
        for f in fn:
            if f.endswith(".py"): named.setdefault(os.path.relpath(os.path.join(dp, f), base).replace(os.sep, "/"), set())
    for rel, want in sorted(named.items()):
        have = _calls(rel, root)
        if have is None: p.append(f"{rel} does not exist"); continue
        p += [f"{rel}: no runner call for {d} '{t}' (the registry says it runs there)" for d, t in sorted(want - have)]
        p += [f"{rel}: runner call for {d} '{t}' is not in the registry" for d, t in sorted(have - want)]
        p += [f"{rel}: {b}" for b in _unreadable(rel, root)]
    wired = {(d, t) for d, sites in ENTRY.items() for _f, t in sites}
    for gate, runs in EPISODE_RUNS.items():
        p += [f"gate '{gate}' requires {d} '{t}', which is not a wired call site" for d, t in runs if (d, t) not in wired]
    return p

def data_issues(root=None):
    """Static truth of the registry data: files exist, levers are real Settings cells, modes and cadences are known, every contract check has an owner."""
    from whatifs import core
    p = []
    for d, v in DEPTS.items():
        p += [f"{d}: wraps a file that does not exist ({w})" for w in v["wraps"] if not os.path.exists(os.path.join(root or ROOT, *w.split("/")))]
        p += [f"{d}: lever {k} is not a Settings cell" for k in v["levers"] if k not in core.DEFAULTS]
        if v["cadence"] not in CADENCES: p.append(f"{d}: unknown cadence '{v['cadence']}'")
        if v["inject"] not in INJECT_MODES: p.append(f"{d}: unknown inject mode '{v['inject']}'")
    seen = {}
    for d, v in DEPTS.items():
        for k in v["levers"]:
            if k in seen: p.append(f"lever {k} has two owners ({seen[k]} and {d})")
            seen[k] = d
    try:
        from whatifs import contract as CON
        ids = {f[0] for f in CON.FEATURES}
        p += [f"contract check '{i}' has no owning department" for i in sorted(ids - set(CHECK_OWNER))]
        p += [f"CHECK_OWNER names a check that does not exist ('{i}')" for i in sorted(set(CHECK_OWNER) - ids)]
    except Exception as e: p.append(f"the contract could not be read: {e}")
    p += [f"CHECK_OWNER sends '{i}' to an unknown department" for i, d in CHECK_OWNER.items() if d not in DEPARTMENTS]
    wired = {(d, t) for d, sites in ENTRY.items() for _f, t in sites}
    for d, by in PROMPT.items():                                     # v12 B6a: a prompt spec names a real run, and its key / proposing / debt calls are calls it injects
        for t, sp in by.items():
            if (d, t) not in wired: p.append(f"PROMPT names {d} '{t}', which is not a wired call site")
            if sp.get("key") not in sp.get("tasks", ()): p.append(f"PROMPT {d} '{t}': key call '{sp.get('key')}' does not receive the playbook")
            p += [f"PROMPT {d} '{t}': '{x}' is not one of its injected calls" for x in tuple(sp.get("propose", ())) + tuple(sp.get("must", ())) if x not in sp.get("tasks", ())]
    p += [f"CREATIVE_RUNS names {d} '{t}' without a prompt spec" for d, t in CREATIVE_RUNS if t not in PROMPT.get(d, {})]
    from whatifs.org import levers as LV
    return p + LV.issues()
