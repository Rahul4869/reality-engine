"""JOB 23 Part 4 - his phone, 360 and 390 wide: no sideways scroll, buttons at least 44 px, titles at least 15 px, lines at least 13 px, the first
"Needs you" row in view. These are the rules read from the page's own style sheet (they run everywhere); tests/test_dash_panel.py measures the same
in a headless browser where one is installed."""
import json
import re
import shutil
import subprocess

import pytest

PAGE = "mission_control/mission_control.html"
TITLES = ("h1", "h2", "h3", "h4", ".top h1", ".sec-head h2", ".nd .sec-head h2", ".hx-sec > h2", ".nd-row h3", ".card h3", ".case h3", ".glance .gh",
          "details.fold > summary", ".sub", ".option-title", ".nmain b", ".lrow .lt b", ".bal h4")
TAPS = (".btn", "nav.tabs button", ".icon-btn", ".toggle", ".stepper button", ".thumb", ".mode", ".nmain", ".lrow", ".glance .gh", "details.fold > summary",
        "details.inline > summary", ".nd-more summary", ".nd-btns .btn", "select.choose", ".say input", ".say button")


def _page():
    return open(PAGE, encoding="utf-8").read()


def _css(html=None):
    return re.search(r"<style>(.*?)</style>", html or _page(), re.DOTALL).group(1)


def _rules(css):
    """(selector, declarations) for every rule; an @media header is dropped, its rules kept."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    css = re.sub(r"@media[^{]*\{", "", css)
    out = []
    for sels, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        for s in sels.split(","):
            out.append((" ".join(s.split()), body))
    return out


def _prop(css, sel, prop):
    """The values `prop` takes in every rule whose selector is exactly `sel` (the cascade's later rule last)."""
    return [m.group(1).strip() for s, b in _rules(css) if s == sel for m in re.finditer(r"(?:^|;)\s*" + re.escape(prop) + r"\s*:\s*([^;]+)", b)]


def _px(v):
    m = re.match(r"(\d+(?:\.\d+)?)px", v.strip())
    return float(m.group(1)) if m else None


def _small_fonts(html):
    """Every font size under 13 px the page can draw: the style sheet and the style attributes its templates write."""
    css = _css(html)
    sheet = [(s, v) for s, b in _rules(css) for v in re.findall(r"font-size\s*:\s*([^;]+)", b) if (_px(v) or 99) < 13]
    inline = [v for v in re.findall(r"font-size:\s*([0-9.]+px)", html.split("</style>", 1)[1]) if _px(v) < 13]
    return sheet + inline


def test_every_line_is_at_least_13_px_and_every_title_at_least_15():
    html = _page(); css = _css(html)
    assert _small_fonts(html) == []
    assert re.search(r"(?:^|\n)body\s*\{[^}]*font-size:\s*16px", css)                                     # a line with no size of its own reads 16
    assert "13px" in _prop(css, "small", "font-size")                                                     # a <small> is never shrunk under 13 by the size it sits in
    short = {t: _prop(css, t, "font-size") for t in TITLES}
    assert all(all((_px(v) or 0) >= 15 for v in vs) for vs in short.values()), short
    assert all(short[t] for t in (".sec-head h2", ".hx-sec > h2", ".nd .sec-head h2", ".nd-row h3", ".glance .gh", "details.fold > summary")), short
    cut = html.replace(".hx-sec > h2 { margin: 0 0 10px; font-size: 17px;", ".hx-sec > h2 { margin: 0 0 10px; font-size: 13px;")                   # the rule reads the sheet: a smaller title is caught
    assert cut != html and any((_px(v) or 0) < 15 for v in _prop(_css(cut), ".hx-sec > h2", "font-size"))
    cut = html.replace(".tag { display: inline-flex; align-items: center; gap: 4px; white-space: nowrap; padding: 2px 8px; border-radius: 8px; font-size: 13px;",
                       ".tag { display: inline-flex; align-items: center; gap: 4px; white-space: nowrap; padding: 2px 8px; border-radius: 8px; font-size: 11px;")
    assert cut != html and _small_fonts(cut) == [(".tag", "11px")]


def test_every_tap_is_at_least_44_px_high():
    css = _css()
    got = {t: _prop(css, t, "min-height") for t in TAPS}
    assert all(vs and all((_px(v) or 0) >= 44 for v in vs) for vs in got.values()), got
    cut = css.replace(".glance .gh { min-height: 44px;", ".glance .gh { min-height: 32px;")
    assert cut != css and any((_px(v) or 0) < 44 for v in _prop(cut, ".glance .gh", "min-height"))


def test_five_tabs_sit_on_one_row_and_a_tab_not_offered_is_not_drawn():
    """The bottom bar takes as many equal columns as tabs are shown (four on the older page, five on the new); a hidden tab button is not drawn (a
    `display: flex` rule beats the `hidden` attribute unless the sheet says so)."""
    css = _css()
    nav = " ".join(b for s, b in _rules(css) if s.startswith("nav.tabs .in"))
    assert "grid-auto-flow: column" in nav and "repeat(" not in nav, nav
    assert "none" in _prop(css, "nav.tabs button[hidden]", "display")
    page = _page()
    assert re.search(r'<button data-tab="growth"[^>]*\bhidden\b', page) and re.search(r'<button data-tab="settled"[^>]*\bhidden\b', page)


def test_nothing_in_the_list_pushes_the_page_sideways():
    """A long word, link or button label in "Needs you" or the information wraps inside its row: rows and lines may shrink, buttons wrap their label
    and are never wider than the row; nothing on the page is wider than a 320 px phone outside a wide-screen block."""
    css = _css()
    assert "normal" in _prop(css, ".nd-btns .btn", "white-space") and "100%" in _prop(css, ".nd-btns .btn", "max-width")
    for sel in (".nd", ".nd-row", ".hx-sec", ".nd-line span"): assert "0" in _prop(css, sel, "min-width"), sel
    for sel in (".nd-row", ".hx-list li", ".nd-line span"): assert "anywhere" in _prop(css, sel, "overflow-wrap"), sel
    from tests.test_v12_owner_face import _wide
    assert _wide(css) == []


def _demo_dump():
    """The page as a file:// visit draws it (its own sample snapshot), every view."""
    if not shutil.which("node"): pytest.skip("node not installed")
    harness = open("mission_control/render_check.mjs", encoding="utf-8").read().replace('globalThis.location = { protocol: "https:"', 'globalThis.location = { protocol: "file:"')
    import os
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        js, snap, page = os.path.join(d, "demo.mjs"), os.path.join(d, "none.json"), os.path.join(d, "page.html")
        text = open(PAGE, encoding="utf-8").read(); assert text.count("</body>") == 1
        open(page, "w", encoding="utf-8").write(text.replace("</body>", "<script>" + open("mission_control/sample.js", encoding="utf-8").read() + "</script></body>"))      # G2: the script the page adds by itself in a browser (this stand-in document loads none)
        open(js, "w", encoding="utf-8").write(harness); open(snap, "w", encoding="utf-8").write("{}")
        out = subprocess.run(["node", js, page, snap, "--dump"], capture_output=True, text=True, encoding="utf-8", timeout=60).stdout
    lines = out.strip().splitlines(); assert lines and lines[0] == "ALL TABS RENDERED", out[-600:]
    return json.loads(lines[-1])


def test_the_sample_the_browser_measures_is_the_five_tab_page_with_its_first_row_on_top():
    """tests/test_dash_panel.py measures the page's own sample (a file:// visit): it must be the new page he approved in the picture - the one list
    first (a held video with three answers, a video to approve), the information lines, the settled rows - so the browser measures what he sees."""
    d = _demo_dump()
    for v in ("home", "videos", "money", "growth", "settled"): assert len(d[v]) > 200, v
    assert d["more"] == ""
    home = d["home"]
    assert re.findall(r"<h2[^>]*>([^<]*)</h2>", home)[0] == "Needs you" and home.index("<article class=\"nd-row") < home.index("For your information")
    assert home.count('<article class="nd-row') >= 2 and home.count('class="nd-row urgent') >= 1 and home.count("data-verb=") >= 5
    assert home.count("<li>") >= 2 and "merged on GitHub" in d["settled"] and "the newer version is already in use" in d["settled"]


def _specificity(sel):
    """(ids, classes and attributes, elements) of one simple selector chain - enough for this sheet's selectors."""
    return (sel.count("#"), len(re.findall(r"\.[\w-]+|\[[^\]]*\]|:(?!:)[\w-]+", sel)), len(re.findall(r"(?:^|[\s>+~])([a-z][a-z0-9]*)", sel)))


def test_the_needs_you_count_is_dark_ink_on_the_accent_pill_and_wins_over_the_heads_pale_span():
    """DUET dash 23 mend 2: the count beside "Needs you" was drawn pale on the pale pill - `.sec-head span` (muted, 13 px) outranked `.nd-count`. Its
    rule sets the ink colour on the accent, bold as the tab badge (800), at least 13 px, and its selector outranks `.sec-head span`."""
    css = _css(); sels = [s for s, _ in _rules(css) if s.endswith(".nd-count")]
    assert len(sels) == 1 and "var(--accent)" in _prop(css, sels[0], "background") and _prop(css, sels[0], "color") == ["var(--ink)"], sels
    assert _prop(css, sels[0], "font-weight") == ["800"] == _prop(css, "nav.tabs .dot", "font-weight") and all((_px(v) or 0) >= 13 for v in _prop(css, sels[0], "font-size"))
    assert _prop(css, ".sec-head span", "color") == ["var(--muted)"] and _specificity(sels[0]) > _specificity(".sec-head span"), (sels[0], _specificity(sels[0]))
