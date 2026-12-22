"""YEARS: my planted case as data for the live simulator (tools/livesim.py, branch desk/livesim-22dec: `LIVES.update(livesim_years.LIVES)`). See docs/CURRENT/SYSTEM.md."""
import calendar, hashlib

START, TURN = calendar.timegm((2026, 12, 26, 0, 0, 0)), 35      # the simulator's first day; the day from which YouTube tests our Shorts no more

def tired(life, w, v, t):
    """Every second Short reaches 4,000 views until day 35 of the life, and none more than 300 after it: the running story order has tired, so another one must be tried by itself."""
    if (t - START) / 86400 >= TURN: return 300
    return 4000 if int(hashlib.sha256(str(v["sha"]).encode()).hexdigest(), 16) % 2 else 500

LIVES = {"y": {"said": "every second Short is tested by YouTube until day 35, none after it", "views": tired}}
