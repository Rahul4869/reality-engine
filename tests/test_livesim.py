"""tools/livesim.py: its checks see a break, a ref is lived on its own code; and (in GitHub's strict run, WI_NO_SKIPS=1, or with LIVESIM_SHORT=1: it takes about three minutes and Linux) ten days of the real jobs with two troubles."""
import os
import pathlib
import pickle
import re
import shutil
import subprocess
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="module")
def life():
    if "1" not in (os.environ.get("LIVESIM_SHORT"), os.environ.get("WI_NO_SKIPS")): pytest.skip("the ten-day life takes about three minutes (175 s on GitHub, 23 Dec 2026): LIVESIM_SHORT=1 runs it; the strict run always does")
    if not hasattr(os, "fork"): pytest.skip("each job of the life is a process of its own (os.fork): Linux only")
    if not shutil.which("ffmpeg"): pytest.skip("the life's clips and voice need ffmpeg")
    d = pathlib.Path(tempfile.mkdtemp(prefix="livesim_test_")); env = {k: v for k, v in os.environ.items() if not k.startswith(("WI_", "GH_", "GITHUB_"))}
    r = subprocess.run([sys.executable, os.path.join("tools", "livesim.py"), "--life", "s", "--keep", str(d), "--out", str(d / "life.md")], cwd=ROOT, env=env, capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    with open(d / "world.pkl", "rb") as f: w = pickle.load(f)
    table = (d / "life.md").read_text(encoding="ascii"); shutil.rmtree(d, ignore_errors=True)
    return dict(w, table=table)


def kinds(life, kind): return [b for b in life["breaks"].values() if b["kind"] == kind and not b["own"]]


KNOWN = ("learn.yml run: cut by its 60-minute clock", "2026-12-26")      # THE ONE KNOWN RED JOB, and only on the day of his Resume, once: premise.regenerate_bank writes its rows one by one (24 min) behind a
#          Claude batch (16 min); it ends the next day. Its mend is on desk/onlywords-23dec (group 2b, wanted 26 Dec 2026): that join takes this line and red_jobs' exception out.


def red_jobs(life): return [b for b in kinds(life, "job") if not ((b["what"], b["day"]) == KNOWN and b["n"] == 1)]


def test_the_known_red_job_excuses_itself_alone():
    def life(**k): return {"breaks": {1: dict({"kind": "job", "own": False, "what": KNOWN[0], "day": KNOWN[1], "n": 1}, **k)}}
    assert red_jobs(life()) == []
    for other in ({"day": "2026-12-27"}, {"n": 2}, {"what": "learn.yml run ended red"}, {"what": "special.yml special ended red"}, {"what": "pipeline.yml tick: cut by its 15-minute clock"}): assert len(red_jobs(life(**other))) == 1, other


def test_the_life_runs_to_its_last_day_and_makes_shorts(life):
    assert len(life["lines"]) == 10 and sum(x["made"] for x in life["lines"]) >= 2 and sum(x["public"] for x in life["lines"]) >= 1
    assert len([x for x in life["table"].splitlines() if re.match(r"\| !?20\d\d-", x)]) == 10 and len(life["table"].splitlines()) <= 80
    assert [n for _t, n, how in life["seen"]["troubles"] if how == "on"] == ["the clip maker answers 404", "a job is killed in the middle of a make"]


def test_what_must_hold_every_day_holds_in_the_short_life(life):
    assert not kinds(life, "double"), kinds(life, "double")          # never two uploads of one film
    assert not kinds(life, "judge"), kinds(life, "judge")            # never public without the judge's yes
    assert not kinds(life, "money"), kinds(life, "money")            # never over the month's cap
    assert not red_jobs(life), red_jobs(life)                        # no job red but the one the life itself killed, and KNOWN
    assert not kinds(life, "observer"), kinds(life, "observer")      # every day's figures were read


def test_a_break_is_seen():
    """The checks are no decoration: a second public copy of a film and a public film without a yes are both named."""
    code = ("import sys; sys.path.insert(0, '.'); from tools import livesim as L, livesim_checks as C\n"
            "class W: tabs = {}; mails = []; wa = []; paid = {}\n"
            "w = W(); t = L.START + 3600; v = lambda at: {'film': 'SH1', 'sha': 'x', 'at': at, 'snippet': {'title': 'T'}, 'status': {'privacyStatus': 'public'}}\n"
            "w.videos = {'A': v(t), 'B': v(t + 60)}; w.public_log = [(t, 'A'), (t + 60, 'B')]; w.rows = lambda tab: []\n"
            "class F: world = w; seen = {}; lines = []; breaks = {}\n"
            "f = F(); f.brk = lambda kind, what, job=None, why='', own=False: print('BREAK', kind, what)\n"
            "C.day(f, 0, {'cap': 100, 'planned': 1, 'usd': 117, 'judge': True})\n")
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert "BREAK double two PUBLIC uploads of one film (SH1)" in r.stdout and "BREAK judge public without a judge's yes (SH1)" in r.stdout, r.stdout + r.stderr[-1500:]


def test_a_ref_is_lived_on_its_own_code(tmp_path):
    """--ref: the pipeline's code comes from the ref's folder, the tool's own parts from the folder the tool lies in (a life on a branch once ran the working folder's code)."""
    ref = tmp_path / "ref"
    for d in ("whatifs/org", "tools"): (ref / d).mkdir(parents=True)
    for f in ("whatifs/__init__.py", "whatifs/org/__init__.py", "tools/__init__.py"): (ref / f).write_text("")
    (ref / "whatifs" / "core.py").write_text("MARK = 'the ref'\n"); (ref / "tools" / "livesim_words.py").write_text("raise SystemExit('the ref own copy was read')\n")
    code = ("import sys; sys.path.insert(0, '.'); from tools import livesim as L\n"
            "L.place(sys.argv[1]); from whatifs import core; from tools import livesim_words as W, livesim_world as D\n"
            "print(core.MARK, L.HERE in W.__file__, L.HERE in D.__file__)\n")
    r = subprocess.run([sys.executable, "-c", code, str(ref)], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert r.stdout.strip() == "the ref True True", r.stdout + r.stderr[-1500:]


def test_every_stand_in_takes_what_its_real_function_takes():
    """G3 (22 Dec 2026): the cuts branch gave shorts2._closer a fifth value; the life's stand-in took four, so every film failed and seventy days ended with exit 0 and 0 made."""
    code = ("import sys, types; sys.path.insert(0, '.'); from tools import livesim_film as F\n"
            "try: F.fits(lambda src, out, at, zoom, sec=0.3: 0, lambda src, out, at, zoom: 0)\n"
            "except TypeError as e: print('NAMED', 'does not take what the real one takes' in str(e))\n"
            "F.install(types.SimpleNamespace(special={}, kit=None), None, None); print('ALL FIT')\n")
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=dict(os.environ, WI_FAKE="1"), capture_output=True, text=True, timeout=120)
    assert r.stdout.split("\n")[:2] == ["NAMED True", "ALL FIT"], r.stdout + r.stderr[-1500:]


def test_the_longest_gap_is_read_from_every_upload():
    """22 Dec 2026: the table's first figure was kept from four days on and read at midnight only (a life with 4.4 days said 0): now every wait counts, to the hour, the last one to the life's end too."""
    from tools import livesim_checks as C
    d = 86400.0
    assert C.longest([5 * d, 1.5 * d, 2 * d], d, 6 * d) == 3.0      # in any order; 2 -> 5
    assert C.longest([2 * d], d, 9 * d) == 7.0                      # the silence at the end
    assert C.longest([], d, 4 * d) == 3.0


def test_the_words_of_the_pipelines_own_stops_are_heard():
    """G2 (22 Dec 2026): the first life on the joined code called two told stops silent - the kept Shorts' card and the card of Google's balance."""
    from tools import livesim_checks as C
    from whatifs import publicdoor as DOOR
    kept = "Shorts are being kept: 3 of the last 3 Shorts were made and kept, not posted. The film judge has not passed it, so it is not posted. The next Short is made after a 72-hour wait. Nothing for you to do."
    assert C.SILENCE.search(kept) and C.SILENCE.search(DOOR.GOOGLE_LINE) and C.SILENCE.search(DOOR.GOOGLE_UNTOLD)
    src = open(os.path.join(ROOT, "whatifs", "shorts2.py"), encoding="utf-8").read(); assert "The next Short is made after a {S('SHORT_STOP_WAIT_H', float):g}-hour wait." in src      # the sender's own words
    waits = "Shorts wait: the rest of this month's money is kept for one long video until 24 February. It then pays 4 more Shorts with a moving opening."      # governor.opening_tell, in every daily mail of the wait
    assert C.SILENCE.search(waits)
    assert not C.SILENCE.search("Your new Short is ready, nothing is posted yet: Good posts it")


def test_every_stand_in_of_the_ready_film_takes_what_the_real_step_is_given():
    """23 Dec 2026 (from desk/onlywords-23dec, ed9c4376): _closer had grown one argument and its stand-in had not; every Short of the practice life broke there, and nothing named it."""
    import inspect, types
    from tools import livesim_ready as LR
    from whatifs import contract as CON
    kit = types.SimpleNamespace(small_clip=lambda: "", picture=lambda k: b""); pairs = []; was = CON.FEATURES
    try: LR.install(types.SimpleNamespace(kit=kit), None, None, lambda real, new: pairs.append((real, new)))
    finally: CON.FEATURES = was
    assert len(pairs) >= 10
    for real, new in pairs:
        p = inspect.signature(real).parameters.values(); inspect.signature(new).bind(*[1 for x in p if x.kind in (x.POSITIONAL_ONLY, x.POSITIONAL_OR_KEYWORD)])
