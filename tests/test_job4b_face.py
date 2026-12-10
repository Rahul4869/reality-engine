"""JOB 4B (the owner's face, the second closed list, 11 Dec 2026): the money he sees, the voice price of 2027, an optional title pick for a
Short and the one voice trial. Every rule is run through the real code path; the voice is the fake one."""
import json, os, re
from whatifs import core, notify as NT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _read(rel): return open(os.path.join(ROOT, rel), encoding="utf-8").read()


# ------------------------------------------------------------------ F1: the month's money he sees is his own, never the stale Rs 5,350
def test_f1_the_page_sample_and_his_texts_show_his_money_not_the_stale_5350():
    html = _read("mission_control/mission_control.html")
    m = re.search(r"money: \{\s*month_spend: \d+, cap: (\d+),", html)
    assert m and m.group(1) == "5800", "the sample's month money is the cap cells his Sheet holds (Rs 5,800, his items 548 and 560)"
    assert re.search(r'id: "standard", name: "Standard", cost: 5800,', html)
    for f in ("mission_control/mission_control.html", "mission_control/worker.js", "whatifs/notify.py", "whatifs/wa.py", "whatifs/dash.py"):
        assert not re.search(r"5,?350", _read(f)), f                                    # nothing he reads names the old figure
    from tools import gen_docs as GEN
    money = next(l for l in GEN.render().splitlines() if l.startswith("- Money:"))
    assert "Rs 6,500 a month allowed as a ceiling, everything included" in money and "Rs 5,800" in money, money
    assert "hard cap Rs 5,350 a month, everything included" not in money, money
