"""JOB 23 PART 2 (his word of 14 Dec 2026: "unorganized and unsectional ... many things buried"): the page has five named tabs - Home, Videos,
Money, Growth, Settled. Home holds the one list, the information lines, then four tiles; More is split (decided and closed things to Settled
with health and controls folded at its end; goal, channel and what was learnt to Growth; the plan to Videos); writing to the pipeline is one tap
from Home; and nothing reachable on the older page becomes unreachable. Proven on the real page with a full snapshot, both ways."""
import re

from tests.test_v12_owner_face import _full, _render

NEW = ("home", "videos", "money", "growth", "settled")


def _reach(d):
    """Everything he can reach or act on in a rendered page: folds, switches, taps, the box, the anchors a tile or a row jumps to."""
    html = "".join(d.values())
    keys = set()
    for attr in ("data-fold", "data-toggle", "data-pause", "data-undo", "data-input", "data-wa", "data-mode", "data-step", "data-fund"):
        keys |= {f"{attr}={v}" for v in re.findall(attr + r'="([^"]*)"', html)}
    keys |= {f"id={v}" for v in re.findall(r'id="(inputBox|nextup|recent|goal|channel)"', html)}
    keys |= {f"case={v}" for v in re.findall(r'id="case-([^"]+)"', html)}
    return keys


def test_five_named_tabs_and_home_holds_the_list_the_lines_and_four_tiles(monkeypatch, setting, tmp_path):
    snap = _full(monkeypatch, setting)
    assert isinstance(snap.get("needs"), list), "the list's switch is on by default"
    d = _render(snap, tmp_path, "five")
    assert d["more"] == "" and all(d[v] for v in NEW)                                                   # More is split up, nothing drawn twice
    home = d["home"]
    order = [home.find(x) for x in ('class="hx-facts"', 'id="needs"', 'id="published"', 'id="hx-road"', 'id="hx-next"', 'id="hx-money"', 'id="hx-learned"', 'data-fold="info"')]
    assert -1 not in order and order == sorted(order), order      # 1 Jan 2027 (item 1882): is it running; what needs him; what went up; the road; what comes next; rupees; what it learned; then what he may like to know
    assert re.findall(r'class="hx-fact[^"]*" data-go="([a-z]+)" data-anchor="([\w-]+)"', home) == [("home", "needs"), ("home", "hx-next"), ("home", "hx-road"), ("home", "hx-money")] * 2      # four figures, each one tap from its part (each view is dumped twice: as it shows, then opened: mission_control/render_check.mjs)
    assert re.search(r'data-go="settled" data-anchor="box"[^>]*>.*?Write to the pipeline', home, re.DOTALL)  # writing: one tap from Home
    assert 'id="box"' in d["settled"] and 'data-input="1"' in d["settled"]
    assert 'data-fold="plan"' in d["videos"] and 'id="goal"' not in d["videos"]                       # the plan goes to Videos
    assert 'id="goal"' in d["growth"] and 'id="channel"' in d["growth"] and 'data-fold="learning"' in d["growth"]
    st = d["settled"]
    assert st.find('id="closed"') < st.find('data-fold="health"') and st.find('data-fold="controls"') > st.find('id="box"')  # health and controls fold at its end
    for row in snap["settled"]:
        if row["why"] != "for your information": assert row["title"].split("<")[0][:20] in st.replace("&#39;", "'").replace("&quot;", '"')


def test_nothing_reachable_on_the_older_page_becomes_unreachable(monkeypatch, setting, tmp_path):
    """Both ways: the older page (the list's switch off) and the new one rendered from the same data; every fold, switch, tap and anchor of the
    older page is on the new one. Cut a part from the new page and the test names what went missing."""
    snap_new = _full(monkeypatch, setting)
    setting("NEEDS_LIST_ON", "FALSE")
    import json

    from whatifs import dash as DS
    snap_old = json.loads(json.dumps(DS.build_snapshot()))
    assert snap_old.get("needs") is None
    old, new = _render(snap_old, tmp_path, "old"), _render(snap_new, tmp_path, "new")
    assert old["growth"] == "" and old["settled"] == "" and old["more"]                                # the older page is the four tabs, unchanged
    lost = _reach(old) - _reach(new) - {f"case={c['id']}" for c in snap_old.get("docket", []) + snap_old.get("decided", [])}
    # a card of the older Needs you is a row of the one list now (or settled): its tap is on the new page under the row's own id
    assert not {k for k in lost if not k.startswith("case=")}, sorted(lost)
    cut = {k: v.replace('data-fold="learning"', "") for k, v in new.items()}
    assert "data-fold=learning" in _reach(old) - _reach(cut)                                            # the check sees a part cut from the new page


def test_an_old_link_to_more_opens_settled():
    page = open("mission_control/mission_control.html", encoding="utf-8").read()
    assert 'if (S && !views().includes(t)) t = t === "more" ? "settled" : "home";' in page
    assert 'const views = () => FIVE() ? ["home", "videos", "money", "growth", "settled"] : ["home", "videos", "money", "more"];' in page
