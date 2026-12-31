"""JOB 62 part 3, A THIRD ALARM: when neither the Google sign-in nor WhatsApp works, ONE issue in this repository, assigned to its owner, and GitHub mails him; never a
second while the first is open; healthy again by itself; plain words, nothing private; issues: write on that one job of the pipeline alone. Built on 24 Dec 2026 (notify.by_github,
C1); these tests hold the job's own words against it. No network: GitHub is planted."""
import re
import yaml
from tests.test_b_years_24dec import DAY, H, T0, _at, _tick, dead, hub      # noqa: F401 - fixtures
from whatifs import notify as NT

PRIVATE = re.compile(r"@|https?://|docs\.google\.com|\b1[A-Za-z0-9_-]{40,}\b|\bsk-|AIza|Rs\s*\d|USD\s*\d")      # an address, a link, a Sheet id, a key, a sum of money

def test_with_google_and_whatsapp_dead_one_issue_is_opened_for_the_owner_and_never_a_second_while_it_is_open(dead):
    with _at(T0): _tick(dead)
    for h in (1, 6, 30, 60):
        with _at(T0 + h * H): _tick(dead)
    i, = dead.issues; assert i["assignees"] == ["someone"] and i["state"] == "open" and sum(m == "POST" and p == "/issues" for m, p, *_x in dead.calls) == 1

def test_it_settles_by_itself_once_the_sign_in_works_again(dead):
    with _at(T0): _tick(dead)
    dead.healthy[0] = True
    with _at(T0 + 2 * H): _tick(dead)
    i, = dead.issues; assert i["title"].startswith("Settled, nothing to do")

def test_its_words_hold_no_key_no_address_no_sheet_id_and_nothing_of_his():
    for title, words in NT.GH_SAYS.values(): assert not PRIVATE.search(title + " " + words + " " + NT.GH_SETTLES), title
    assert all(ord(c) < 128 for t, w in NT.GH_SAYS.values() for c in t + w)

def test_only_one_job_of_the_pipeline_may_write_issues():
    jobs = yaml.safe_load(open(".github/workflows/pipeline.yml", encoding="utf-8"))["jobs"]; top = yaml.safe_load(open(".github/workflows/pipeline.yml", encoding="utf-8"))["permissions"]
    assert "issues" not in top and [n for n, j in jobs.items() if (j.get("permissions") or {}).get("issues") == "write"] == ["tick"]
