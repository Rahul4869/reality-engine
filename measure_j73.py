import json, sys
sys.path.insert(0, ".")
from whatifs import core, comicwrite as CW, paintplan as PP, models as M
from tests import test_paintfilm_28dec as PT
base = PT.lines9()
lines = [dict(base[i % 9], climax=False) for i in range(150)]
rows = [dict(r, line=i + 1, t0=i * 3.5, t1=(i + 1) * 3.5, n=i + 1) for i, r in enumerate(PT.script_of(lines)["lines"][:40])]
sheets = PT.GOOD_SHEETS.get("sheets", PT.GOOD_SHEETS) if isinstance(PT.GOOD_SHEETS, dict) else PT.GOOD_SHEETS
for label, system, prompt, answer in (
        ("shots part", PP._clock_system(sheets), "THE SCRIPT LINES\n" + json.dumps(rows) + "\nTHE SHEETS\n" + json.dumps(sheets), json.dumps({"shots": PT._clock_shots(rows, sheets, 0)})),
        ("sheets", PP.sheets_system(), "THE SCRIPT\n" + json.dumps(PT.script_of(lines)["lines"]), json.dumps(PT.GOOD_SHEETS))):
    i, o = CW._in(system, prompt), 1.5 * len(answer) / 3.5
    print(label, "system", len(system), "prompt", len(prompt), "answer", len(answer), "tokens in", int(i), "out", int(o),
          "rs", round(CW.price(PP.PAINT_ROLE, (i, o)), 2), "route", M.route(PP.PAINT_ROLE))
