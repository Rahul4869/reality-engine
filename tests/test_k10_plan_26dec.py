"""JOB K10 (26 Dec 2026): two things the older tests showed to be broken under the plan of the month. Past the cover's monthly most the free credit counts against the cap again while no long films are made
(ruling 35 is of the long films' plan); and a test of the hit leaves its planted clock in no module, so the tests after it read the real one. Offline."""
import datetime as dt, os, subprocess, sys

from whatifs import core, governor as G
from whatifs.org import finance as FIN

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_past_the_covers_monthly_most_the_credit_counts_again_while_no_long_films_are_made(setting):
    now = core.now_utc()
    for k, v in (("STRATEGY_ON", "TRUE"), ("CLAUDE_CREDIT_LINES", ""), ("CLAUDE_CREDIT_USD_MONTH", "100"), ("CLAUDE_CREDIT_FROM", now.replace(day=1).date().isoformat()),
                 ("CLAUDE_CREDIT_UNTIL", (now + dt.timedelta(days=20)).date().isoformat()), ("CREDIT_FLOOR_INR", "990"), ("CREDIT_COVER_MONTH_MAX_INR", "3300"), ("STORY_ON", "TRUE"), ("COMIC_ON", "FALSE")):
        setting(k, v)
    core.store().append("Cost_Log", [{"ts": core.iso(now), "episode_id": "EPX", "item": "llm", "provider": "anthropic", "inr": 4000.0, "basis": "measured"}]); FIN.forget(); core._base["v"] = None
    assert G.own_spend_inr() == 700.0 and G.credit_past_cover_inr() == 0.0      # 4,000 less the most 3,300
    setting("COMIC_ON", "TRUE"); assert G.own_spend_inr() == 0.0 and G.credit_past_cover_inr() == 700.0      # ruling 35: long films are made, the running credit covers all it pays


def test_a_test_of_the_hit_leaves_its_planted_clock_in_no_module():
    """A module first imported inside the hit's world bound that world's clock and kept it: in one process the two tests named after it then read January 2027 instead of their own day."""
    after = ["tests/test_hitjoin_22dec.py::test_an_empty_bench_still_gives_the_hit_its_follow_ups_in_its_own_frame",
             "tests/test_money_screen.py::test_the_reminder_names_every_low_service_soonest_first_and_a_count_is_called_a_count",
             "tests/test_tools_partb_money.py::test_h3_every_cell_as_shipped_with_fals_key_the_clip_market_pays_the_hero"]
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *after], cwd=ROOT, capture_output=True, text=True, timeout=600, env=dict(os.environ, RE_SHARD=""))
    assert r.returncode == 0, r.stdout[-3000:]
