"""JOB 66 (24 Dec 2026): what the pipeline does when a model it uses is ended by its maker. One section a part; offline, stand-ins only."""
import datetime as dt, json, os, re
import pytest, time_machine
from whatifs import core, drift as DR

D = dt.timedelta(days=1)
def _utc(*a): return dt.datetime(*a, tzinfo=dt.timezone.utc)
def _at(t): return time_machine.travel(t, tick=False)
def plain(text): assert text.isascii() and not re.search(r"\b[A-Z]+_[A-Z_]+\b|\w+\.py|None|TRUE|FALSE", text), text


# ------------------------------------------------------------------ part 1: the end of a judge's model is known before it comes
# Google's page of ending models in the form it has today (read 25 Dec 2026 at drift.ENDS_PAGE): a table per family, the columns Model, Release date,
# Shutdown date, Recommended replacement; a row a model; days as "Month D, YYYY" or "Month YYYY". The ids are stand-ins (no model name is typed in code).
PAGE = """<html><body><nav>Docs</nav><h1>Gemini deprecations</h1>
<p>The shutdown dates listed in the table indicate the earliest possible dates on which a model might be retired.</p>
<h2>Pro models</h2><table><thead><tr><th>Model</th><th>Release date</th><th>Shutdown date</th><th>Recommended replacement</th></tr></thead><tbody>
<tr><td><code>judgepro-b</code></td><td>June 17, 2026</td><td>No shutdown date announced</td><td></td></tr>
<tr><td><code>judgepro-a</code></td><td>June 17, 2025</td><td>February 3, 2027</td><td><code>judgepro-b</code></td></tr>
<tr><td>Preview models</td><td></td><td></td><td></td></tr>
<tr><td><code>judgepro-a-preview</code></td><td>March 3, 2025</td><td>December 2, 2025</td><td><code>judgepro-a</code></td></tr>
</tbody></table>
<h2>Flash models</h2><table><thead><tr><th>Model</th><th>Release date</th><th>Shutdown date</th><th>Recommended replacement</th></tr></thead><tbody>
<tr><td><code>judgeflash-b</code></td><td>August 13, 2026</td><td>N/A</td><td><code>judgeflash-c</code></td></tr>
<tr><td><code>judgeflash-old</code></td><td>February 5, 2025</td><td>June 1, 2026</td><td><code>judgeflash-a</code></td></tr>
<tr><td><code>judgeflash-x</code></td><td></td><td>March 2027</td><td><code>judgeflash-b</code></td></tr>
</tbody></table></body></html>"""

def _page(): return DR._lines(PAGE)
def _ends(): return {r["item"]: r["expires"] for r in core.store().rows("Expiry_Calendar")}

def test_66_1_the_page_gives_the_right_day_for_the_right_model_and_nothing_for_a_replacement_or_another_row():
    t = _page()
    assert DR.ends_of(t, "judgepro-a") == "2027-02-03", "the shutdown cell of its own row"
    assert DR.ends_of(t, "models/judgepro-a") == "2027-02-03"
    assert DR.ends_of(t, "judgepro-b") == "", "no shutdown announced; it is the replacement of another row, never that row's end"
    assert DR.ends_of(t, "judgeflash-a") == "", "named only as the one to go to"
    assert DR.ends_of(t, "judgeflash-b") == "", "N/A is no end"
    assert DR.ends_of(t, "judgeflash-x") == "2027-03-01", "a month alone: its first day, the earliest"
    assert DR.ends_of(t, "judgepro") == "" and DR.ends_of(t, "judgepro-a-preview") == "2025-12-02", "a whole id, never a part of one"
    assert DR.ends_of("<h1>Models</h1><p>judgepro-a ends on February 3, 2027</p>", "judgepro-a") is None, "another form: unknown, not 'no end'"

def test_66_1_once_a_week_the_day_stands_in_the_calendar_for_the_judge_on_that_model(setting, monkeypatch):
    core.store().append("Models", [{"role": "gem_pro", "model": "judgepro-a"}, {"role": "gem_flash", "model": "judgeflash-a"}, {"role": "opus", "model": "writer-a"}])
    asked = []
    def fetch(url): asked.append(url); return _page()
    monkeypatch.setattr(DR, "_fetch_page", fetch)
    with _at(_utc(2026, 12, 28, 6)):
        DR._expiry(DR.judge_ends(DR._current()), DR._current())
        assert asked == [DR.ENDS_PAGE] and _ends() == {"Text model gem_pro (judgepro-a) is retired by its maker": "2027-02-03"}, "the flash judge's model is only a replacement on the page"
    with _at(_utc(2026, 12, 31, 6)): assert DR.judge_ends(DR._current()) == {} and len(asked) == 1, "the second reading in the same week asks nobody"
    with _at(_utc(2027, 1, 4, 6)): DR.judge_ends(DR._current()); assert len(asked) == 2, "the next week it is read again"

def test_66_1_a_page_not_read_or_of_another_form_changes_nothing_and_is_one_log_line(setting, monkeypatch):
    core.store().append("Models", [{"role": "gem_pro", "model": "judgepro-a"}, {"role": "gem_flash", "model": "judgeflash-a"}])
    core.store().append("Expiry_Calendar", [{"item": "Text model gem_pro (judgepro-a) is retired by its maker", "expires": "2027-02-03", "renew": "x", "reminded": ""}])
    lines = []; monkeypatch.setattr(DR, "log", lambda msg, *a, **k: lines.append(msg))
    def down(url): raise OSError("no connection")
    with _at(_utc(2026, 12, 28, 6)):
        assert DR.judge_ends(DR._current(), fetch=down) == {} and len(lines) == 1 and "not read" in lines[0]
        assert DR.judge_ends(DR._current(), fetch=lambda u: "<h1>Models</h1><p>judgepro-a ends on May 1, 2027</p>") == {} and len(lines) == 2 and "form" in lines[1]
        assert DR.judge_ends(DR._current(), fetch=lambda u: _page()) == {}, "the week's reading is spent on the page of another form"
    assert _ends() == {"Text model gem_pro (judgepro-a) is retired by its maker": "2027-02-03"}, "never taken as 'no end'"

def test_66_1_discover_reads_the_page_beside_claude_s_list(setting, monkeypatch):
    setting("DRIFT_ON", "TRUE"); core.store().append("Models", [{"role": "gem_pro", "model": "judgepro-a"}])
    monkeypatch.setattr(DR, "_fetch_page", lambda url: _page())
    def get(url): return {"data": [], "models": []}
    with _at(_utc(2026, 12, 28, 6)): DR.discover(get=get)
    assert _ends() == {"Text model gem_pro (judgepro-a) is retired by its maker": "2027-02-03"}
