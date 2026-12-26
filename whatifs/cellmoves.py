"""After a Merge the first job of any kind brings his Sheet the new settings: every one-time move of a cell, and the row of every new cell. See docs/CURRENT/SYSTEM.md."""
# The open rows, row 15 (23 Dec 2026; NEXT_QUESTIONS H5): the moves ran in the daily job alone, and GitHub starts that one 5 to 10 hours late - until then new code worked on old cells.
from __future__ import annotations
import os
from whatifs.core import DEFAULTS, S, log, scrub, set_setting, settings, store

# Every one-time move manage.learn calls, in its order (a test compares the two): each is stamped, so a second run of it changes nothing.
MOVES = ("v810_upgrade", "v931_upgrade", "v94a_upgrade", "v10_upgrade", "v101_upgrade", "v102_upgrade", "v11_upgrade", "v12_upgrade", "v12b6a_upgrade", "v12b6b_upgrade", "v12v1_upgrade", "v12v2c_upgrade",
         "beat_upgrade", "voice_upgrade", "clipprice_upgrade", "ladderprice_upgrade", "waprice_upgrade", "usdinr_upgrade", "stillscap_upgrade", "stillscap51_upgrade", "job56_upgrade", "makeupfrom_upgrade", "rndtopics_upgrade", "localize_upgrade", "noultra_upgrade", "creditcard_upgrade", "v12drawn_upgrade", "v12drawnb_upgrade",
         "drift_upgrade", "m8_watch_upgrade", "j3_short_formats", "mix_c_move", "stage1_form_d", "observatory_off_move", "update1_move", "niche_move", "fundoff_move", "n3_price_rows", "roles_b2_upgrade", "opt_upgrade", "replay_upgrade",
         "v12v2cb_upgrade", "v12v2cb2_upgrade", "v12v2cb2b_upgrade", "v12v2d_upgrade", "v12v2db_upgrade", "retired_marks", "v12v2b_upgrade", "v12v4_upgrade")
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
        moves(st); new_rows(st); return True
    except Exception as e: log(f"the new settings did not reach the Sheet at this start: {scrub(e)[:160]}", "WARN"); return False
