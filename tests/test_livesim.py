"""tools/livesim.py: its checks see a break, a ref is lived on its own code; and (in GitHub's strict run, WI_NO_SKIPS=1, or with LIVESIM_SHORT=1: it takes about three minutes and Linux) ten days of the real jobs with two troubles."""
import json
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


def _lived(letter, *more):
    if "1" not in (os.environ.get("LIVESIM_SHORT"), os.environ.get("WI_NO_SKIPS")): pytest.skip("the ten-day life takes about three minutes (175 s on GitHub, 23 Dec 2026): LIVESIM_SHORT=1 runs it; the strict run always does")
    if not hasattr(os, "fork"): pytest.skip("each job of the life is a process of its own (os.fork): Linux only")
    if not shutil.which("ffmpeg"): pytest.skip("the life's clips and voice need ffmpeg")
    d = pathlib.Path(tempfile.mkdtemp(prefix="livesim_test_")); env = {k: v for k, v in os.environ.items() if not k.startswith(("WI_", "GH_", "GITHUB_"))}
    r = subprocess.run([sys.executable, os.path.join("tools", "livesim.py"), "--life", letter, *more, "--keep", str(d), "--out", str(d / "life.md")], cwd=ROOT, env=env, capture_output=True, text=True, timeout=1800)      # nine and a half minutes alone, more beside other tests
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    with open(d / "world.pkl", "rb") as f: w = pickle.load(f)
    table, sheet = ((d / n).read_text(encoding="ascii") for n in ("life.md", "life_sheet.md")); from tools import livesim_sheet as O; films = O.films(O.load(str(d))); shutil.rmtree(d, ignore_errors=True)
    return dict(w, table=table, sheet=sheet, films=films)

@pytest.fixture(scope="module")
def life(): return _lived("s")

@pytest.fixture(scope="module")
def story_life(): return _lived("g", "--days", "4", "--seed", "2", "--views", "1600,15", "--private-from", "2026-12-27")


def kinds(life, kind): return [b for b in life["breaks"].values() if b["kind"] == kind and not b["own"]]


def test_the_life_runs_to_its_last_day_and_makes_shorts(life):
    assert len(life["lines"]) == 10 and sum(x["made"] for x in life["lines"]) >= 2 and sum(x["public"] for x in life["lines"]) >= 1
    assert len([x for x in life["table"].splitlines() if re.match(r"\| !?20\d\d-", x)]) == 10 and len(life["table"].splitlines()) <= 80
    assert [n for _t, n, how in life["seen"]["troubles"] if how == "on"] == ["the clip maker answers 404", "a job is killed in the middle of a make"]


def test_what_must_hold_every_day_holds_in_the_short_life(life):
    assert not kinds(life, "double"), kinds(life, "double")          # never two uploads of one film
    assert not kinds(life, "judge"), kinds(life, "judge")            # never public without the judge's yes
    assert life["seen"]["months"]["2026-12"]["cap"] == 15203 and life["seen"]["months"]["2027-01"]["cap"] == 13250      # each month's own cap (his tap), read in that month
    # never over the month's cap, and every payment in the books - but for one: the clip the killed job had ordered and was waiting for (a clip is booked when it is there; a fault of the pipeline's, small, seen 24 Dec 2026)
    told = [b for b in kinds(life, "job") if "fal refused the job (404)" in b["why"]]      # row 4 (24 Dec 2026): the one film the life's other trouble stopped - the clip maker answers 404 - ends red and says so
    # the stand-in seller also fails one picture or clip in 200 by itself (livesim_world 'bad'): which film it lands on goes with the order of the jobs, and that film ends red and says so (25 Dec 2026)
    chance = [b for b in kinds(life, "job") if "fal result 422" in b["why"]]
    kill = [r for r in life["runs"] if r["concl"] == "failure"]; assert len(told) == 1 and len(chance) <= 1 and len(kill) == 1 + len(told) + len(chance), (kill, told, chance)
    flight = 117 * sum(p["usd"] for p in life["bill"] if p["who"] == "fal" and abs(p["t"] - kill[-1]["end"]) < 1)
    for b in kinds(life, "money"): x = re.match(r"fal billed more than the books say \(\S+: Rs (\d+) billed, Rs (\d+) written\)$", b["what"]); assert x and int(x[1]) - int(x[2]) <= flight + 1, (b, flight)
    assert [b for b in kinds(life, "job") if b not in chance] == told, kinds(life, "job")            # no job red but the one the life itself killed and the film its dead clip maker stopped
    assert not kinds(life, "observer"), kinds(life, "observer")      # every day's figures were read


def _rows(life, tab): t = life["tabs"].get(tab) or [[]]; return [dict(zip(t[0], r)) for r in t[1:]]


def test_the_story_road_lives_its_days(story_life):
    """24 Dec 2026: with STORY_ON TRUE the same promises hold every day, each story is told once and in the order of the first list, and nothing of the older road is begun or bought for a Short."""
    for kind in ("double", "judge", "money", "job", "observer", "story"): assert not kinds(story_life, kind), kinds(story_life, kind)
    assert len(story_life["lines"]) == 4 and sum(x["public"] for x in story_life["lines"]) >= 1 and not story_life["roles"].get("short_script")
    first = [json.loads(pathlib.Path(ROOT, "whatifs", "data", "story", "first", n).read_text(encoding="utf-8"))["id"] for n in json.loads(pathlib.Path(ROOT, "whatifs", "data", "story", "first.json").read_text(encoding="utf-8"))["stories"]]
    shorts = {r["id"]: r for r in _rows(story_life, "Specials") if r["kind"] == "short"}; told = [(r["short_id"], r["id"]) for r in _rows(story_life, "Stories") if r["kind"] == "story"]; made = [s for i, s in told if shorts[i].get("made") and not shorts[i]["status"].startswith("FILE_HELD")]
    from tools import livesim_checks as C
    first = C.in_their_turn(first, _rows(story_life, "Settings"))      # while WORLDS_ON a story whose world was lately taken waits for its turn (worlds.take)
    assert shorts and all(r["slate"].startswith("story:") for r in shorts.values()) and len(made) >= 2 and len(set(made)) == len(made) and list(dict.fromkeys(s for _i, s in told))[:len(first)] == first[:len({s for _i, s in told})], told
    assert bool(story_life["roles"].get("story_writer")) == (len({s for _i, s in told}) > len(first))      # the writer is asked when the first list is told, not before


def test_every_made_film_of_the_life_has_its_five_things(story_life):
    """24 Dec 2026 (WATCHED_RUNS part E row 1): which story, what it cost, who made it, the judge's word on that very file, what was asked for it - read from the outside, for every film that was made."""
    from tools import livesim_sheet as O
    made = [f for f in story_life["films"] if f["ready"]]; assert len(made) >= 2
    for f in made: assert all(f[k] for k in O.FIVE), f
    assert story_life["asks"] and {"picture", "clip", "voice"} <= {a["role"] for a in story_life["asks"]} and "## 24. " in story_life["sheet"] and "could not be answered" not in story_life["sheet"]


def test_the_story_life_has_its_script_of_views_and_its_private_minutes(story_life):
    """The watched lives (24 Dec 2026): each film's views by the script, the machines billed from the day the code is private, and nothing unlived is called a success."""
    up = [v for v in story_life["videos"].values() if v.get("public_at")]; assert up and all(v.get("by_hand") and v["snippet"]["description"] and v.get("thumb") in (None, 1) for v in up), [(v["job"], v["snippet"]["title"]) for v in up]      # 2 Jan 2027 (QUIET1, his order that nobody but a person touches a posted video): the person puts it up public, whole; the pipeline writes nothing to it, so no cover of its own (a cover it sends has its size in bytes here)
    assert up[0]["total"] == 1600 and all(v["total"] == 15 for v in up[1:]) and all("views_end" in v for v in up)
    m = story_life["machine"]["2026-12"]; assert m["free"] > 0 and m["min"] > 0 and m["usd"] > 0 and not m["shut"] and "GitHub's machines 2026-12" in story_life["sheet"]
    count = json.loads(next(r["value"] for r in _rows(story_life, "Settings") if r["key"] == "MACHINE_TIME_STATE")); assert 0 < sum(count["usd"].values()) <= m["usd"] + 1.0, (count["usd"], m)
    assert not [r for r in story_life["runs"] if r["concl"] == "success" and not r.get("jobs")]


def test_one_price_of_the_pipeline_a_fifth_too_low_turns_the_life_red(life):
    """The world bills by its own list: the same first day without the wrong cell has no such break."""
    assert not [b for b in kinds(life, "money") if b["what"].startswith("claude billed more")]
    low = _lived("s", "--days", "1", "--cell", "PRICE_OPUS_OUT=16"); assert [b for b in kinds(low, "money") if b["what"].startswith("claude billed more than the books say")], low["breaks"]
    assert "claude: Rs" in low["sheet"] and "were billed and stand in no book" in low["sheet"]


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
    try: L_ = types.SimpleNamespace(kit=kit, special={"machine": True}); LR.install(L_, None, None, lambda real, new: pairs.append((real, new))); LR.story(L_, lambda real, new: pairs.append((real, new)))
    finally: CON.FEATURES = was
    assert len(pairs) >= 10
    for real, new in pairs:
        p = inspect.signature(real).parameters.values(); inspect.signature(new).bind(*[1 for x in p if x.kind in (x.POSITIONAL_ONLY, x.POSITIONAL_OR_KEYWORD)])
