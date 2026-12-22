"""LEARN B (22 Dec 2026): the opening learner stops retiring on noise. A kind of opening is retired only over enough COUNTED views, one Short counts for at most
BRAIN_VIEWS_CAP of them, and a retired kind comes back on trial after BRAIN_RULE_DAYS - long enough to be drawn again. No keys, no network."""
import datetime as dt
from whatifs import core, brain as BR, manage as MG

NOW = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)
DAY = dt.timedelta(days=1)

_n = [0]
def _shorts(hook, n, views, share, fmt="short", subs=0):
    for _ in range(n):
        _n[0] += 1; key, y = f"L{_n[0]}", f"yl{_n[0]}"
        BR.tag(key, fmt, title="What if the Moon vanished?", premise="moon", hook=hook, sec=30, yt_id=y)
        core.store().append("Analytics", [{"episode_id": key, "yt_id": y, "pulled": core.iso(), "views": views, "engaged_views": round(views * share), "avg_view_pct": 70, "subs": subs}])

def _row(hook, fmt="short"):
    return next(r for r in core.store().rows("Technique_Evidence") if r["technique_id"] == f"{fmt}:hook:{hook}")

def _status(hook, now=NOW, fmt="short"): return BR.update_library(now, fmt)[f"{fmt}:hook:{hook}"]


# ------------------------------------------------------------------ 1. never retired on noise
def test_five_shorts_of_thirty_views_never_retire_their_opening():
    _shorts("countdown", 5, 30, 0.40); _shorts("you_pov", 20, 30, 0.45)                # the channel's usual is 44%
    assert _status("countdown") == "testing"
    assert "short:hook:countdown" in {f"short:hook:{BR.choose('hook', 'short', seed=s)['level']}" for s in range(200)}      # ... so it is still drawn

def test_a_clear_loser_under_the_floor_of_views_is_not_retired_either():
    _shorts("countdown", 5, 300, 0.10); _shorts("you_pov", 10, 300, 0.60)
    assert _status("countdown") == "testing" and float(_row("countdown")["p_beats_baseline"]) <= 0.05      # 1,500 counted views: under BRAIN_MIN_TRIALS

def test_a_clear_loser_over_the_floor_is_retired():
    _shorts("countdown", 7, 300, 0.30); _shorts("you_pov", 10, 300, 0.60)
    assert _status("countdown") == "retired"

def test_a_weak_chance_over_the_floor_is_not_enough():
    _shorts("countdown", 7, 300, 0.43); _shorts("you_pov", 14, 300, 0.45)
    p = _status("countdown"); r = _row("countdown")
    assert p == "testing" and 0.05 < float(r["p_beats_baseline"]) <= 0.3               # retired under the old 0.3

def test_the_floor_holds_for_a_long_videos_kind_too():
    _shorts("countdown", 5, 300, 0.10, fmt="long"); _shorts("you_pov", 10, 300, 0.60, fmt="long")
    assert _status("countdown", fmt="long") == "testing"


# ------------------------------------------------------------------ 2. one Short never decides alone
def _evidence(big):
    _shorts("countdown", 1, big, 0.80); _shorts("countdown", 4, 100, 0.40); _shorts("you_pov", 10, 100, 0.40)
    BR.update_library(NOW, "short"); r = _row("countdown"); return tuple(float(r[k]) for k in ("alpha", "beta", "trials", "p_beats_baseline", "baseline_rate"))

def test_a_short_of_20000_views_moves_its_kind_no_more_than_300_would(tmp_path):
    big = _evidence(20000)
    core._store = core.LocalStore(str(tmp_path / "second.json")); core._store.ensure_tabs(); core._settings_cache = None
    assert big == _evidence(300) and big[2] == 700                                     # 300 of the big one, 4 x 100 of the others

def test_its_subscribers_are_counted_the_same_way(setting):
    _shorts("countdown", 1, 20000, 0.5, subs=400); _shorts("countdown", 4, 100, 0.5); _shorts("you_pov", 5, 100, 0.5, subs=1)
    lift = BR._subs_lift("hook", "short", ["countdown", "you_pov"], 1)
    setting("BRAIN_VIEWS_CAP", "0"); raw = BR._subs_lift("hook", "short", ["countdown", "you_pov"], 1)
    assert raw["you_pov"] < lift["you_pov"]                                            # 400 subscribers of ONE Short no longer set the channel's rate alone

def test_a_long_video_is_counted_whole():
    _shorts("countdown", 1, 20000, 0.5, fmt="long"); BR.update_library(NOW, "long"); assert int(_row("countdown", "long")["trials"]) == 20000

def test_cap_0_counts_every_view(setting):
    setting("BRAIN_VIEWS_CAP", "0"); _shorts("countdown", 1, 20000, 0.5); BR.update_library(NOW, "short"); assert int(_row("countdown")["trials"]) == 20000


# ------------------------------------------------------------------ 3. retired is never for good
def _retired():
    _shorts("countdown", 7, 300, 0.30); _shorts("you_pov", 10, 300, 0.60); assert _status("countdown") == "retired"

def test_a_kind_retired_61_days_ago_is_on_trial_again_and_stays_so_long_enough_to_be_drawn():
    _retired()
    for d in range(1, 60): assert _status("countdown", NOW + d * DAY) == "retired", d  # read daily: its 60 days are never renewed
    assert _status("countdown", NOW + 61 * DAY) == "testing"
    assert _status("countdown", NOW + 62 * DAY) == "testing"                           # the same old numbers do not throw it out the next morning
    assert _status("countdown", NOW + 120 * DAY) == "testing"
    assert _status("countdown", NOW + 122 * DAY) == "retired"                          # its second 60 days are over and it is still a clear loser

def test_the_sampler_can_draw_it_again():
    _shorts("countdown", 7, 300, 0.50); _shorts("you_pov", 10, 300, 0.60); assert _status("countdown") == "retired"
    drawn = lambda: {BR.choose("hook", "short", options=["countdown", "cold_open"], seed=s)["level"] for s in range(300)}
    assert "countdown" not in drawn(); BR.update_library(NOW + 61 * DAY, "short"); assert "countdown" in drawn()

def test_a_row_the_old_rule_retired_is_freed_at_the_first_reading():
    _shorts("countdown", 5, 30, 0.40); _shorts("you_pov", 20, 30, 0.45)
    core.store().append("Technique_Evidence", [{"technique_id": "short:hook:countdown", "format": "short", "family": "hook", "level": "countdown", "status": "retired", "expires_at": ""}])
    assert _status("countdown") == "testing"                                           # it carries no day: retired before a retirement had one


# ------------------------------------------------------------------ 4. what the lower line would have left behind
def test_a_promising_kind_that_turns_bad_is_not_called_promising_any_more():
    core.store().append("Technique_Evidence", [{"technique_id": "short:hook:countdown", "format": "short", "family": "hook", "level": "countdown", "status": "promising", "expires_at": core.iso(NOW + 30 * DAY)}])
    _shorts("countdown", 5, 100, 0.40); _shorts("you_pov", 10, 100, 0.46)
    assert _status("countdown") == "testing" and float(_row("countdown")["p_beats_baseline"]) <= 0.3      # the old line (0.3) took it down; the new one alone would leave it


# ------------------------------------------------------------------ 5. his live cell
def test_the_old_line_in_his_cell_moves_once_and_a_figure_he_typed_stays(setting):
    setting("LEARN_RETIRE_DONE", ""); setting("BRAIN_RETIRE_P", "0.3")
    assert MG.learn_retire_upgrade(core.store()) == ["BRAIN_RETIRE_P"] and core.S("BRAIN_RETIRE_P", float) == 0.05
    setting("BRAIN_RETIRE_P", "0.3"); assert MG.learn_retire_upgrade(core.store()) == [] and core.S("BRAIN_RETIRE_P", float) == 0.3      # stamped: never twice
    setting("LEARN_RETIRE_DONE", ""); setting("BRAIN_RETIRE_P", "0.2")
    assert MG.learn_retire_upgrade(core.store()) == [] and core.S("BRAIN_RETIRE_P", float) == 0.2 and core.S("LEARN_RETIRE_DONE").endswith("none")

def test_setup_and_the_daily_job_both_move_it():
    src = open(MG.__file__, encoding="utf-8").read(); assert src.count("try: learn_retire_upgrade(st)") == src.count("try: job56_upgrade(st)") == 2

def test_a_promising_kind_nobody_read_for_months_is_not_dropped_on_noise_either():
    core.store().append("Technique_Evidence", [{"technique_id": "short:hook:countdown", "format": "short", "family": "hook", "level": "countdown", "status": "promising", "expires_at": core.iso(NOW - DAY)}])
    _shorts("countdown", 5, 30, 0.40); _shorts("you_pov", 20, 30, 0.45)
    assert _status("countdown") == "testing"                                           # only a PROVEN rule expires into 'retired'
