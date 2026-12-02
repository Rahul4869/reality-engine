"""v12 B10 step 12 (d): `cli setup --ask` - the settings a buyer must give, asked one by one (whatifs/org/seed/buyer.json). See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, os

SEED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "org", "seed", "buyer.json")

def questions() -> list:
    """[{key, ask, example}] - every setting a buyer must give; each key is a key of DEFAULTS."""
    with open(SEED, encoding="utf-8") as f: return list(json.load(f)["questions"])

def collect(answers_path: str | None = None, ask_fn=input) -> dict:
    """{key: answer} for every question: from the file `answers_path` (a JSON object), or asked one by one with `ask_fn`. An answer that is missing, empty
    or not a question of the list is NAMED and nothing is returned - nothing is guessed and no default is put in its place."""
    qs = questions(); keys = [q["key"] for q in qs]; given, unknown = {}, []
    if answers_path:
        with open(answers_path, encoding="utf-8") as f: given = json.load(f)
        if not isinstance(given, dict): raise SystemExit(f"setup --ask: {answers_path} must be a JSON object {{setting: answer}}")
        unknown = [k for k in given if k not in keys]
    out, missing = {}, []
    for q in qs:
        if answers_path: v = given.get(q["key"])
        else:
            try: v = ask_fn(f"{q['ask']} (for example: {q['example']})\n{q['key']} > ")
            except EOFError: v = None
        v = str(v if v is not None else "").strip()
        if v: out[q["key"]] = v
        else: missing.append(q["key"])
    if missing or unknown:
        raise SystemExit("setup --ask: " + ("no answer for " + ", ".join(missing) if missing else "") + ("; " if missing and unknown else "")
                         + ("not a question of the list: " + ", ".join(unknown) if unknown else "") + ". Nothing was set and nothing is guessed.")
    return out

def run(argv: list, ask_fn=input) -> dict:
    """The command: the answers first (a missing one stops here, before anything is written), then `manage.setup()` as today, then one `set_setting` an answer."""
    path = argv[argv.index("--answers") + 1] if "--answers" in argv and argv.index("--answers") + 1 < len(argv) else None
    answers = collect(path, ask_fn)
    from whatifs.manage import setup
    from whatifs.core import set_setting
    setup()
    for k, v in answers.items(): set_setting(k, v)
    return answers
