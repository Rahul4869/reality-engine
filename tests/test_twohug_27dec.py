"""TWO WHO NAME EACH OTHER IN A HUG (27 Dec 2026): seen in the first long film, both were taken for the one who is held and the hug never closed. One is held (a), the other holds (b), whichever way the writer put it."""
import json, pathlib, re, subprocess
import pytest

PAPER = pathlib.Path(__file__).resolve().parents[1] / "whatifs" / "stage" / "paper.js"


def roles(*who):
    src = PAPER.read_text(encoding="utf-8"); m = re.search(r"  const eff = \(s, p\) => \{.*?\n(?=  const )", src, re.S); assert m, "eff is not where it was"
    head = "\n".join(re.findall(r"^\s*(?:export )?const (?:ALIAS|PAIRS) = .*?;.*$", src, re.M)).replace("export ", "")
    code = head + "\n" + m[0] + f"\nconst s = {{ who: {json.dumps(list(who))} }}; console.log(JSON.stringify(s.who.map(p => {{ const e = eff(s, p); return [e.act, e.role]; }})));"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=60); assert r.returncode == 0, r.stderr[-600:]
    return json.loads(r.stdout)


@pytest.mark.parametrize("a, b", [("comfort", "comfort"), ("hug", "hug"), ("comfort", "hug"), ("hug", "comfort")])
def test_two_who_name_each_other_are_one_held_and_one_holding(a, b):
    got = roles({"person": "hero", "action": a, "target": "Nina"}, {"person": "Nina", "action": b, "target": "hero"})
    assert [x[0] for x in got] == ["comfort", "comfort"] and sorted(x[1] for x in got) == ["a", "b"], got


def test_one_who_holds_another_stays_as_it_was():
    assert roles({"person": "hero", "action": "comfort", "target": "Nina"}, {"person": "Nina", "action": "idle"})[0] == ["comfort", "b"]
