"""JOB 23 PART 3 (his word of 14 Dec 2026: "many things are not understandable"): no text the page shows carries a Settings cell's name
(WORDS_LIKE_THIS), a version date (2026-10-21), a pull request's number or a source line (the cost model's credit lines ...). The page's data is
built in fake mode with one row of every kind - each sent with the words its own sender writes (the scan of every NT.send / NT.mail call) - the
page is drawn and its visible text read. Proven both ways: a planted token in any shown field makes it red."""
import ast
import json
import re

from tests.test_v12_owner import _sends
from tests.test_v12_owner_face import _full, _render
from whatifs import dash as DS
from whatifs import notify as NT

CELL = re.compile(r"\b[A-Z][A-Z0-9]{1,}(?:_[A-Z0-9]+)+\b")
DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b")
PRNO = re.compile(r"(?i)\b(?:PR|pull request)\s*#?\s*\d+\b|#\d{2,}\b")
SOURCE = re.compile(r"(?i)\(Settings:|\bSettings: the\b|\bcost model's\b|\bwhatifs[/.]|\.py\b|\bcostguard\b|\bgovernor\.|\bCost_Log\b|\bOwner_Actions\b")


def tokens(text):
    """Every forbidden token in a text he reads."""
    return [m.group(0) for rx in (CELL, DATE, PRNO, SOURCE) for m in rx.finditer(text or "")]


def shown(html):
    """The visible text of rendered HTML: tags, attributes, scripts and styles out; entities read."""
    html = re.sub(r"<(script|style)\b.*?</\1>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    t = re.sub(r"<[^>]+>", " ", html)
    for a, b in (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&#39;", "'"), ("&amp;", "&"), ("&nbsp;", " ")): t = t.replace(a, b)
    return re.sub(r"\s+", " ", t)


def _sample(node):
    """The words a send call writes: its literal parts, a placeholder figure for each formatted value."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str): return node.value
    if isinstance(node, ast.JoinedStr): return "".join(v.value if isinstance(v, ast.Constant) else "12" for v in node.values)
    if isinstance(node, ast.BinOp): return _sample(node.left) + _sample(node.right)
    return ""


def _buttons(node):
    try: b = ast.literal_eval(node)
    except Exception: return [("OK", "OK"), ("Not now", "PARK")]
    return [tuple(x) for x in b if isinstance(x, (list, tuple)) and len(x) == 2] or [("OK", "OK")]


def _every_kind():
    """One row of every kind: the sender's own words where a call writes them, else the kind's plain name."""
    import os
    seen = {}; assert len(_sends()) >= 50
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for top in ("whatifs", "tools"):
        for dp, _dn, fn in os.walk(os.path.join(root, top)):
            for f in sorted(fn):
                if not f.endswith(".py"): continue
                for n in ast.walk(ast.parse(open(os.path.join(dp, f), encoding="utf-8").read())):
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "send" and isinstance(n.func.value, ast.Name) \
                            and n.func.value.id == "NT" and len(n.args) >= 2 and isinstance(n.args[0], ast.Constant) and n.args[0].value in NT.KINDS:
                        k = n.args[0].value; txt = _sample(n.args[1])
                        if txt and k not in seen: seen[k] = (txt, _buttons(n.args[2]) if len(n.args) > 2 else [])
    return {k: seen.get(k, (f"{NT.name(k)}.", [("OK", "OK")])) for k in NT.KINDS}


def _page(monkeypatch, setting, tmp_path, plant=None):
    snap = _full(monkeypatch, setting)
    for k, (txt, btns) in _every_kind().items():
        NT.send(k, txt if plant is None else txt + plant, btns, tier="week", expires_h=48, dedupe_key=f"plainwords|{k}", episode="EP20261120F")
    snap = json.loads(json.dumps(DS.build_snapshot(), default=str))
    return snap, _render(snap, tmp_path, "plain" if plant is None else "planted")


def test_no_cell_name_date_pr_number_or_source_line_on_any_text_the_page_shows(monkeypatch, setting, tmp_path):
    snap, d = _page(monkeypatch, setting, tmp_path)
    assert len(snap["needs"]) >= 20 and snap["info"], (len(snap["needs"]), len(snap["info"]))          # the page really holds a row of many kinds
    bad = {v: sorted(set(tokens(shown(h)))) for v, h in d.items() if tokens(shown(h))}
    assert not bad, bad


def test_the_check_sees_a_planted_token(monkeypatch, setting, tmp_path):
    """Both ways: the same token planted in every row's words is cleaned on the page (it is never shown raw), and the reader itself is not blind."""
    assert tokens("Set MONTH_CAP_INR on 2026-10-21 after PR #412 (Settings: the wide lanes' cells)") == ["MONTH_CAP_INR", "2026-10-21", "PR #412", "(Settings:"]
    snap, d = _page(monkeypatch, setting, tmp_path, plant=" See MONTH_CAP_INR, changed 2026-10-21 by PR #412 (Settings: the wide lanes' cells).")
    bad = {v: sorted(set(tokens(shown(h)))) for v, h in d.items() if tokens(shown(h))}
    assert not bad, bad
    assert "See a setting, changed 21 Oct 2026 by the change." in shown("".join(d.values()))               # the planted words were drawn - in plain words
    import subprocess
    page = open("mission_control/mission_control.html", encoding="utf-8").read()
    assert page.count("plainHTML(guard(k, f))") == 1
    raw = tmp_path / "raw.html"; raw.write_text(page.replace("plainHTML(guard(k, f))", "guard(k, f)"), encoding="utf-8")   # the page without its plain words
    js = tmp_path / "s.json"; js.write_text(json.dumps(snap), encoding="utf-8")
    out = subprocess.run(["node", "mission_control/render_check.mjs", str(raw), str(js), "--dump"], capture_output=True, text=True, encoding="utf-8", timeout=60).stdout
    seen = set(tokens(shown("".join(json.loads(out.strip().splitlines()[-1]).values()))))
    assert {"MONTH_CAP_INR", "2026-10-21", "PR #412", "(Settings:"} <= seen, seen                       # red without it


def test_a_number_sign_is_a_pull_request_only_where_the_text_speaks_of_one_and_his_own_words_are_drawn_as_typed(monkeypatch, setting, tmp_path):
    """DUET dash 23 mend 4: the last rule of the plain words turned EVERY "#<digits>" into "the change" - a title "The #1 Reason the Moon Fell" read
    "The the change Reason ...", and the text of his own inputs was reworded as well. A bare "#<digits>" is a pull request's number only where the same
    text speaks of one (a merge, a reject); the text of each of his inputs ("Your inputs") is drawn exactly as he typed it, as his typing in the box is."""
    from tests.test_v12_owner_face import _full
    from whatifs import core
    from whatifs.org import desk as DESK
    _full(monkeypatch, setting)
    core.store().update("Episodes", "episode_id", "EP20261120F", {"title": "The #1 Reason the Moon Fell"})
    NT.send("build_ready", "#41 is ready to merge", [("Merge", "MERGE #41"), ("Reject", "REJECT #41")], tier="week", expires_h=48, dedupe_key="plainwords|own41")
    DESK.take("keep MONTH_CAP_INR as it is, see #3", "dashboard", ref="face-2")
    snap = json.loads(json.dumps(DS.build_snapshot(), default=str)); snap["info"] = list(snap["info"]) + [{"text": "Episode #12 is out"}]
    d = _render(snap, tmp_path, "own"); every = shown("".join(d.values()))
    assert "The #1 Reason the Moon Fell" in every and "the change Reason" not in every, every[:400]                # a title keeps its number
    assert "Episode #12 is out" in shown(d["home"])                                                                 # an information line keeps its number
    assert "the change is ready to merge" in shown(d["home"]) and "#41 is ready" not in every                     # a pull request's number is still put in plain words
    assert "keep MONTH_CAP_INR as it is, see #3" in shown(d["settled"])                                            # his own words, as he typed them
