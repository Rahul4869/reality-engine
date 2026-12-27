"""THE SEVEN SMALL PARTS (27 Dec 2026): mayor, waiter, barber, gymman, oldman, firechief and nurse
are looks of the stage (whatifs/stage/people_small.js, taken into LOOKS by people.js), each told
apart from every other look by hair kind or top and by main colour, named by a paper row, and the
mayor's two shoes differ."""
import json
import os
import subprocess

from whatifs import clickrules as CR, stagerows as SR

SMALL = ("mayor", "waiter", "barber", "gymman", "oldman", "firechief", "nurse")
STAGE_DIR = os.path.join(os.path.dirname(SR.__file__), "stage")


def _node(code):
    r = subprocess.run(
        ["node", "--input-type=module", "-e", code],
        cwd=STAGE_DIR,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert r.returncode == 0, f"node failed: {r.stderr}\n{r.stdout}"
    return json.loads(r.stdout.strip().splitlines()[-1])


def _looks():
    js = """
    globalThis.document = { createElement: () => ({ width: 2, height: 2, getContext: () => new Proxy({}, { get: (t, p) => p in t ? t[p] : () => {} }) }) };
    const { LOOKS, person } = await import('./people.js');
    const pick = l => ({ hairKind: l.hairKind || null, top: l.top === undefined ? null : l.top, main: (l.col || l.tee || '').toLowerCase(),
      shoeL: l.shoeL || null, shoeR: l.shoeR || null, shoeLSh: l.shoeLSh || null, shoeRSh: l.shoeRSh || null });
    const out = { looks: {}, made: {} };
    for (const n of Object.keys(LOOKS)) out.looks[n] = pick(LOOKS[n]);
    for (const n of ['mayor', 'waiter', 'barber', 'gymman', 'oldman', 'firechief', 'nurse']) out.made[n] = person(n).name;
    console.log(JSON.stringify(out));
    """
    return _node(js)


def test_the_seven_are_looks_and_made_by_name():
    """Each of the seven is in LOOKS and person(name) builds that person (no fall-back to plain)."""
    out = _looks()
    for name in SMALL:
        assert name in out["looks"], f"{name} missing from LOOKS"
        assert out["made"][name] == name, f"person({name!r}) fell back to {out['made'][name]!r}"


def test_each_differs_from_every_other_look():
    """Each of the seven differs from every other look (the eleven we had and the other six) in at
    least hair kind or top, and in main colour (its coat colour, or its shirt colour where it has no coat)."""
    looks = _looks()["looks"]
    assert len(looks) == 18, f"expected the eleven old looks and the seven new ones, got {sorted(looks)}"
    for name in SMALL:
        mine = looks[name]
        for other, o in looks.items():
            if other == name:
                continue
            assert mine["hairKind"] != o["hairKind"] or mine["top"] != o["top"], (
                f"{name} has the same hair kind and top as {other}: {mine['hairKind']}/{mine['top']}")
            assert mine["main"] != o["main"], f"{name} has the same main colour as {other}: {mine['main']}"


def test_a_row_naming_one_is_accepted_by_the_papers_check():
    """A paper row may only name people the code knows (stagerows.in_cast, the check comicwrite's
    _in_cast asks): each of the seven is known, with its line in CAST_TEXT."""
    for name in SMALL:
        row = {"person": name, "spot": "desk", "action": "talk"}
        assert SR.in_cast(row["person"]), f"a row naming {name!r} is not accepted"
        assert name in SR.CAST_TEXT and SR.CAST_TEXT[name].strip(), f"{name} missing from CAST_TEXT"
        assert name in CR.FIGURES, f"{name} missing from clickrules.FIGURES"


def test_the_mayors_two_shoes_differ():
    """The mayor's left shoe is black and his right shoe is brown, in colour and in shade."""
    mayor = _looks()["looks"]["mayor"]
    assert mayor["shoeL"] and mayor["shoeR"] and mayor["shoeL"].lower() != mayor["shoeR"].lower()
    assert mayor["shoeLSh"] and mayor["shoeRSh"] and mayor["shoeLSh"].lower() != mayor["shoeRSh"].lower()
