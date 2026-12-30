"""The two help pages (START_HERE, OWNER_HELP): every button, cell and workflow they name exists in the code; and the texts that were
untrue about testing, the PIN and the voice stay corrected. See docs/CURRENT/SYSTEM.md.

How a page marks a name: **bold** = a button, a tab of the dashboard, a card, or a box or pick of a workflow; "workflow **X**" = a workflow;
`backticks` = a Settings cell, a Sheet tab, a secret, a key of the dashboard's store or a file."""
import ast, functools, glob, os, re
import pytest
from whatifs import core, notify, silence
from tools import guide_check, package

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, OWNER = "docs/CURRENT/START_HERE.md", "docs/CURRENT/OWNER_HELP.md"
GITHUB_WORDS = ("Run workflow", "Submit new issue")      # GitHub's own buttons: each must stand in a text the program shows


def _read(rel):
    with open(os.path.join(ROOT, *rel.split("/")), encoding="utf-8", newline="") as f: return f.read()


def _yml():
    return [_read(os.path.relpath(p, ROOT).replace(os.sep, "/")) for p in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")))]


def _workflows():
    return {m.group(1).strip() for t in _yml() if (m := re.search(r"(?m)^name:\s*(.+)$", t))}


@functools.lru_cache(maxsize=1)
def _program():
    """(every string the program holds, every button label and card name of it)."""
    strings, labels = [], set(notify.NAMES.values())
    for p in sorted(glob.glob(os.path.join(ROOT, "whatifs", "**", "*.py"), recursive=True)):
        with open(p, encoding="utf-8") as f: tree = ast.parse(f.read())
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str): strings.append(n.value)
            if isinstance(n, ast.Tuple) and len(n.elts) == 2 and all(isinstance(x, ast.Constant) and isinstance(x.value, str) for x in n.elts):
                if re.match(r"[A-Z]{3,}", n.elts[1].value): labels.add(n.elts[0].value)          # ("Done", "RENEWED"): a card's button and its verb
    return strings, labels


@functools.lru_cache(maxsize=1)
def _buttons():
    """What can be tapped or read as a heading: the dashboard page, the cards' buttons, and the boxes and picks of the workflows."""
    page = re.sub(r"(?s)/\*.*?\*/|<!--.*?-->", "", _read("mission_control/mission_control.html"))
    page = re.sub(r"(?m)(^|\s)//\s.*$", "", page)
    out = {t.strip() for t in re.findall(r">([^<>{}`$]+)<", page)}
    out |= set(re.findall(r'(?:[?:(,=\[]|[?:(,=\[] )"([^"\n]{2,60})"', page))          # a string in a value's place, never the text between two strings
    out |= _program()[1]
    for t in _yml():
        out |= set(re.findall(r"(?m)^      (\w+):\s*(?:\{.*)?$", t.split("\njobs:")[0]))          # the boxes of "Run workflow"
        out |= set(re.findall(r"(?m)^          - (\w+)\s*$", t.split("\njobs:")[0]))              # the picks of a list
    return out


def _cells():
    worker = _read("mission_control/worker.js")
    return set(core.DEFAULTS) | set(core.TABS) | set(package.SECRET_NAMES) | set(re.findall(r"env\.([A-Z_]{4,})", worker)) | set(re.findall(r'"(pin_hash)"', worker))


def _faults(text):
    """Every marked name of a page that the code does not hold, and every name a page forgot to mark (an unmarked name is never looked up)."""
    bad = []
    prose = re.sub(r"(?s)```.*?```", "", text)
    flows, buttons, strings = _workflows(), _buttons(), _program()[0]
    for before, name in re.findall(r"([Ww]orkflow\s+)?\*\*([^*\n]+)\*\*", prose):
        if before:
            if name not in flows: bad.append(f"no workflow is named {name!r}")
        elif name in GITHUB_WORDS:
            if not any(name in s for s in strings): bad.append(f"the program never says GitHub's {name!r}")
        elif name not in buttons: bad.append(f"no button, tab, card or box is named {name!r}")
    cells, cli = _cells(), guide_check._cli_commands(ROOT)
    for name in re.findall(r"`([^`\n]+)`", prose):
        if name in cells or os.path.isfile(os.path.join(ROOT, *name.split("/"))): continue
        if (m := re.fullmatch(r"python -m whatifs\.cli (\w+)", name)) and m.group(1) in cli: continue
        bad.append(f"`{name}` is no cell, tab, secret or file")
    bad += [f"unmarked name after {m.group(1)!r}: {m.group(0) + prose[m.end():m.end() + 25]!r}"
            for m in re.finditer(r"\b([Tt]ap|[Tt]ouch|[Pp]ress|[Cc]hoose|[Ww]orkflow|[Cc]ell|[Tt]ab)\s+(?!\s|\*\*|`)", prose)]
    for block in re.findall(r"(?s)```.*?```", text):
        bad += [f"no command `cli {c}`" for c in re.findall(r"whatifs\.cli (\w+)", block) if c not in cli]
        bad += [f"no file {p}" for p in re.findall(r"(?:tools|tests|mission_control|whatifs)/[\w./-]+\.\w+", block)
                if not os.path.isfile(os.path.join(ROOT, *p.split("/")))]
    return bad


@pytest.mark.parametrize("page", [START, OWNER])
def test_every_button_cell_and_workflow_named_on_the_page_exists(page):
    text = _read(page)
    assert _faults(text) == [], _faults(text)
    assert re.findall(r"[Ww]orkflow\s+\*\*", text) and re.findall(r"`[A-Z_]{4,}`", text) and len(re.findall(r"\*\*[^*\n]+\*\*", text)) >= 5, "nothing was looked up"


def test_the_lookup_refuses_what_the_code_does_not_hold():
    bad = _faults("Tap **Reset my PIN**, run workflow **Nightly Fix**, look at cell `PIN_RESET`, then press Pause.\n```\npython -m whatifs.cli unlock\n```\n")
    assert len(bad) == 5, bad
    assert _faults("Tap **Pause**, run workflow **Pipeline**, look at cell `PAUSED`.") == []


def test_the_start_page_is_one_page_of_ten_steps_at_most_and_readme_links_it():
    t = _read(START)
    assert t.splitlines()[0] == "# START HERE WHEN SOMETHING IS WRONG"
    steps = [int(n) for n in re.findall(r"(?m)^(\d+)\. ", t)]
    assert steps == list(range(1, len(steps) + 1)) and 5 <= len(steps) <= 10, steps
    assert t.isascii() and "\r" not in t and len(t.splitlines()) <= 70
    readme = _read("README.md")
    assert f"]({START})" in readme and f"]({OWNER})" in readme


def test_the_owners_page_holds_nine_bad_days_of_four_steps_at_most():
    t = _read(OWNER)
    assert t.isascii() and "\r" not in t and len(t.splitlines()) <= 60, len(t.splitlines())
    parts = re.split(r"(?m)^## ", t)[1:]
    assert [p.split(".")[0] for p in parts] == [str(n) for n in range(1, 10)]
    for p in parts:
        steps = [int(n) for n in re.findall(r"(?m)^(\d+)\. ", p.split("\n", 1)[1])]      # below the heading
        assert steps == list(range(1, len(steps) + 1)) and 1 <= len(steps) <= 4, p
        assert re.search(r"(?m)^Takes .+ Meanwhile", p), p


def test_the_papers_give_the_rehearsal_its_flag():
    """tools/rehearsal.py stops without WI_FAKE=1: a paper that says only `cli rehearsal` sends its reader into an error."""
    assert 'assert os.environ.get("WI_FAKE") == "1"' in _read("tools/rehearsal.py")
    for paper, start in (("docs/CURRENT/MANUAL.md", "- `cli rehearsal`"), ("docs/CURRENT/FIRST_RUN.md", "1. the session |")):
        line = next(ln for ln in _read(paper).splitlines() if ln.startswith(start))
        assert "`WI_FAKE=1`" in line, line


def test_the_daily_routine_says_where_to_look_when_the_clock_stands():
    line = next(ln for ln in _read("docs/CURRENT/DAILY_ROUTINE.md").splitlines() if ln.startswith("1. YOUR HAND |"))
    assert START in line


def test_the_pin_screen_does_not_promise_one_typing_a_phone():
    """The login lasts 30 days (mission_control/worker.js), so the PIN is asked for again: the screen may not say it is typed once."""
    assert "signSession(env.SESSION_KEY, 30," in _read("mission_control/worker.js")
    page = _read("mission_control/mission_control.html")
    assert "once on each phone" not in page and "about once a month" in page


def test_the_voice_stop_sends_him_to_no_account_he_does_not_have():
    """whatifs/eleven.py: ElevenLabs is bought through fal, with no account of its own."""
    why, do = silence.STOPS["voice"]
    assert "ElevenLabs" not in do and "Money" in do and "fal" in do, do
