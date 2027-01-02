"""After a Merge the first job of any kind brings his Sheet the new settings: every one-time move of a cell, and the row of every new cell. See docs/CURRENT/SYSTEM.md."""
# The open rows, row 15 (23 Dec 2026; NEXT_QUESTIONS H5): the moves ran in the daily job alone, and GitHub starts that one 5 to 10 hours late - until then new code worked on old cells.
from __future__ import annotations
import hashlib, json, os
from whatifs.core import DEFAULTS, NEVER_PREFIX, NEVER_READ, OLDER_PREFIX, OLDER_ROAD, S, UNUSED_WORDS, log, scrub, set_setting, settings, store

# Every one-time move manage.learn calls, in its order (a test compares the two): each is stamped, so a second run of it changes nothing.
MOVES = ("v810_upgrade", "v931_upgrade", "v94a_upgrade", "v10_upgrade", "v101_upgrade", "v102_upgrade", "v11_upgrade", "v12_upgrade", "v12b6a_upgrade", "v12b6b_upgrade", "v12v1_upgrade", "v12v2c_upgrade",
         "beat_upgrade", "voice_upgrade", "clipprice_upgrade", "ladderprice_upgrade", "waprice_upgrade", "usdinr_upgrade", "stillscap_upgrade", "stillscap51_upgrade", "job56_upgrade", "makeupfrom_upgrade", "rndtopics_upgrade", "localize_upgrade", "noultra_upgrade", "creditcard_upgrade", "v12drawn_upgrade", "v12drawnb_upgrade",
         "drift_upgrade", "m8_watch_upgrade", "standards_move", "j3_short_formats", "mix_c_move", "stage1_form_d", "observatory_off_move", "update1_move", "niche_move", "fundoff_move", "n3_price_rows", "roles_b2_upgrade", "opt_upgrade", "replay_upgrade",
         "v12v2cb_upgrade", "v12v2cb2_upgrade", "v12v2cb2b_upgrade", "v12v2d_upgrade", "v12v2db_upgrade", "retired_marks", "v12v2b_upgrade", "v12v4_upgrade")
# The switch-on (29 Dec 2026): a standard value that changed after his Sheet's rows were written stays in his cell and wins. manage.standards_move writes today's
# over a cell that still holds exactly one of these older standards of ours. Never a money, pause, key or id cell. Before anything here is added or left out:
# tests/test_standards_29dec.py and its book tests/data/standards.json.
OLD_STANDARDS = {
    "BESIDE_HIT_ON": ("TRUE",),      # 2 Jan 2027: fewer paid looks at a finished film
    "BOARD_MAX_MEMOS": ("6",),
    "KIT_GROW_MOST_INR": ("80",),      # 2 Jan 2027: the number of new pieces follows the story, the stop is money (Rs 120 a story off the free credit)
    "COMIC_FILMS_MONTH": ("12", "20", "14"),      # 2 Jan 2027: 25 films a month, six to seven a week, three Shorts each (the month's money still counts them)
    "COMIC_WEEK_FIRST": ("3",),
    "COMIC_LINE_CREDIT": ("5",),
    "COMIC_STOCK_CREDIT": ("24",),
    "COMIC_STOCK_LAST": ("36",),
    "COMIC_WEEK_THEN": ("5",),
    "COURTROOM_ON": ("TRUE",),
    "CTA_JURY_ON": ("TRUE",),
    "EFFORT_OVERRIDES": ("",),
    "ELEVEN_STABILITY": ("0.5",),
    "FREE_MOTION_ON": ("TRUE",),
    "GEM_TIER_ALIASES": ("",),      # K36 (31 Dec 2026): the empty cell of before gets the family word of Google's new Flash
    "HD_GATE_ON": ("FALSE",),
    "HOUR_FILMS": ("7",),      # 1 Jan 2027: five painted films make a night film
    "IG_TRIAL_REELS_ON": ("TRUE",),
    "JURY_COMMENT_ON": ("TRUE",),
    "MAKER_LINE_ON": ("TRUE",),
    "ORG_QUIET_KINDS": ("org_cap,card_rule,org_build_held,audit_p0,dept_line,drift,org_stuck",),      # 1 Jan 2027: a grave finding of the yearly-alone audit is one of the few messages he gets
    "MOVERS": ("modal",),      # 1 Jan 2027, the owner: bought movement is discarded for every film
    "OWN_SHORTS_MOVER": ("heygen",),      # K92: ... and for the own Shorts
    "PAINTED_ON": ("FALSE",),      # K51 (31 Dec 2026): a painted film is what the channel makes
    "MODEL_AUTO_UPGRADE_ON": ("TRUE",),
    "PAINT_SHEETS_MAX": ("14",),      # 30 Dec 2026: a flowing film (flowplan) has a painting for every scene of four seconds
    "PUBLIC_GAP_H": ("4",),
    "SHORTS_BESIDE_LONG": ("10", "20"),
    "MOVING_CHANGE_MIN": ("0.32",),      # 2 Jan 2027: the grain keeps its finest dust since the colours are turned first, and a held picture under it changes up to 0.35
    "SHORTS_DAY_MOST": ("2",),      # 2 Jan 2027: three Shorts out of each film need three on one day
    "SCENE_AFTER_D": ("0,2,4",),      # 2 Jan 2027: the film first, its Shorts on days 1, 3 and 5
    "SCENE_SHORTS": ("2",),
    "SCENE_SHORTS_MONTH": ("20",),
    "SHORTS_PER_MONTH": ("8",),
    "SHORT_HASHTAGS": ("#whatif #science",),
    "STORY_CLIPS": ("20",),
    "STORY_NEW_TITLE_ON": ("FALSE",),
    "STORY_ON": ("FALSE",),
    "TITLE_FORM_QUOTA_ON": ("FALSE",),      # 2 Jan 2027: the idea step takes all four forms, so they take turns
    "THINK_CAPS": ('{"writer": 14000, "rewrite": 14000, "premise_bank": 12000, "bench": 16000}',),
    "VIEWER_QUESTIONS_ON": ("TRUE",),
    "VOICE_TRIAL_ON": ("TRUE",),
    "WEEK_PICK_ON": ("TRUE",),
    "YT_QUOTA_RESERVE": ("1500",),
}
# ... and the changed cells that are not moved: {cell: (the signature of the standard the reason was given for, the reason)}
KEPT = {
    "AUTO_MERGE_REPAIRS": ("s0ed2d7b5cd", "his yes: set only by him"),
    "BUDGET_CEILING_INR": ("sac8716b61f", "money: the desk sets it, no program moves it"),
    "BUDGET_FLOOR_INR": ("sac8716b61f", "money: the desk sets it, no program moves it"),
    "CHANNEL_NAME": ("sa17c8271ec", "the channel's own name: the desk"),
    "CREDIT_COVER_MONTH_MAX_INR": ("sd566dce13c", "money: the desk sets it, no program moves it"),
    "GOOGLE_CREDIT_CARD_FROM": ("s444076e844", "from 1 January 2027 the older first day and today's let the card go alike"),
    "LLM_EST_INR": ("s717b2f3d88", "money: the desk sets it, no program moves it"),
    "MACHINE_EST_USD": ("sa98335b308", "money: the desk sets it, no program moves it"),
    "OBS_WATCHLIST": ("scf4a987c97", "ids of channels: the desk"),
    "PAINT_ALIVE_USD": ("s5f66ffa0d7", "money: the owner types it, no program moves it"),
    "PAINT_GREAT_CLIPS": ("sda4b9237ba", "money: the desk sets it (2 in the Sheet since 1 January 2027: with four a film stood over its own stop), no program moves it"),
    "PICTURE_HALF_PRICE_ON": ("sfddf1df7c3", "money: the desk sets it, no program moves it"),
    "PRICE_KLING_USD": ("s3886f4c51a", "money: the desk sets it, no program moves it"),
    "PRICE_LIVING_USD": ("s3886f4c51a", "money: the desk sets it, no program moves it"),
    "PROGRAM_UPLOADS_ON": ("sfc1b9cf5af", "who uploads: the desk sets it, no program moves it"),
    "SHORT_SHARE_D": ("s310b86e0b6", "the shares move together (j3_short_formats, stage1_form_d), never one alone"),
    "STILLS_PROOF_MOST_INR": ("s310b86e0b6", "money: its own move, stillsproof.bound_upgrade, runs before the only job that reads it"),
}


def sign(value):
    """A standard value's short signature (the book holds these, never the values). The "s" keeps a signature of digits alone from reading as a telephone number."""
    return "s" + hashlib.sha1(str(value).encode("utf-8")).hexdigest()[:10]


def stamped():
    """STANDARDS_DONE of a Sheet that needs no move: a stand-in Sheet (the demo, the tests) that plants older values on purpose writes it, and they stay."""
    return json.dumps({k: sign(DEFAULTS[k][0]) for k in OLD_STANDARDS})


def same(held, old):
    """Does the cell hold exactly this old standard? The Sheet may write 10 as 10.0 and TRUE as true."""
    a, b = str(held).strip(), str(old).strip()
    if b in ("TRUE", "FALSE"): return a.upper() == b
    try: return float(a) == float(b)
    except ValueError: return a == b


NOT_HERE = ("learn", "setup", "demo", "rehearsal", "prready", "build_ready")      # the first two do it themselves; the others run beside code that is not merged yet

def moves(st):
    from whatifs import manage as MG
    for n in MOVES:
        try: getattr(MG, n)(st)
        except Exception as e: log(f"the one-time move {n} did not run: {scrub(e)[:120]}", "WARN")

def new_rows(st):
    """The row of every cell of core.DEFAULTS the Sheet does not hold yet, in one write; a cell that stands there is never touched. Returns how many."""
    have = {r.get("key") for r in st.rows("Settings")}
    new = [{"key": k, "value": v[0], "note": v[1]} for k, v in DEFAULTS.items() if k not in have] if have else []
    if new: st.append("Settings", new); settings(refresh=True); log(f"{len(new)} new setting(s) have their row in the Sheet, the first is {new[0]['key']}")
    return len(new)

OLD_NOTES = {"PAUSED": "TRUE stops everything"}      # M9b: a note of his Sheet that was never true

def true_notes(st):
    """A cell whose note still is the untrue one gets today's; a cell no person needs any more says so before its note. Its value and the words of his own stay."""
    for r in st.rows("Settings"):
        k, note = r.get("key"), str(r.get("note") or "")
        if k in OLD_NOTES and note == OLD_NOTES[k]: st.update("Settings", "key", k, {"note": DEFAULTS[k][1]})
        elif (k in NEVER_READ or k in OLDER_ROAD) and not note.startswith(UNUSED_WORDS): st.update("Settings", "key", k, {"note": (NEVER_PREFIX if k in NEVER_READ else OLDER_PREFIX) + note})

def first_job(cmd):
    """Asked at the start of every job (cli.main), paused or not. Works once for one merged version of the code: CELLS_AT keeps "version|run", written before the work and read back, so two jobs that
    start together do not both do it. Never raises: the daily job does the moves in any case."""
    try:
        sha = os.environ.get("GITHUB_SHA", "")[:12]
        if cmd in NOT_HERE or not sha or os.environ.get("GITHUB_REF") != "refs/heads/main" or not S("CELLS_EVERY_JOB_ON", bool) or S("CELLS_AT").split("|")[0] == sha: return False
        mine = f"{sha}|{os.environ.get('GITHUB_RUN_ID', '')}|{cmd}"; set_setting("CELLS_AT", mine)
        if settings(refresh=True).get("CELLS_AT") != mine: return False
        st = store()
        try:      # the new tabs and columns first: every tab has to stand before a film, a row or a card is written into it (24 Dec 2026)
            if did := st.fit_tabs(): log(f"{len(did)} tab(s) of the Sheet were made or widened: {', '.join(did)[:300]}")
        except Exception as e: set_setting("CELLS_AT", ""); log(f"the new tabs did not reach the Sheet at this start, the next job tries again: {scrub(e)[:160]}", "WARN")
        moves(st); new_rows(st); true_notes(st); return True
    except Exception as e: log(f"the new settings did not reach the Sheet at this start: {scrub(e)[:160]}", "WARN"); return False
