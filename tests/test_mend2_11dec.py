"""MEND2 (Fable desk e60af892, 11 Dec 2026; NOTES/LIVE_AUDIT/MEND2_BRIEF.md) - Duet's first two reports, decided by the desk: the prompts stop
contradicting themselves (DUET/REPORT_JOB_5.md on duet/table-read) and the research job holds no merge token (DUET/REPORT_JOB_6.md on
duet/first-run). Each test captures the prompt, the pick or the workflow and fails on the old contradiction (red on b570d4f)."""
import json, os, re
import yaml
from whatifs import core, formats as FMT, fakes as FK, shortab as AB
from whatifs.org import shortseat as SEAT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _wf(name):
    return yaml.safe_load(open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8"))


def _script(fmt, premise="What if the Moon left tonight?"):
    return json.loads(FK.fake_reply("short_script", f"PREMISE: {premise}\nSHORT FORMAT: {fmt}\n"))


# ------------------------------------------------------------------ M1: Duet job 5's mends (c0547c5, abd4356, 789c14e)
def test_m1_the_writer_of_a_and_b_is_told_the_hook_the_seat_lets_through_and_the_roles_and_fields_the_gate_reads(setting):
    wps = max(60.0, core.S("WPM_ESTIMATE", float)) / 60.0; by = core.S("SHORT_HOOK_BY_S", float)
    hw = min(core.S("SHORT_HOOK_WORDS_MAX", int), int((by * 1.15 - SEAT.LEAD_S) * wps))
    assert SEAT.LEAD_S + hw / wps <= by * 1.15 < SEAT.LEAD_S + (hw + 1) / wps, hw          # the words told are exactly the words the seat lets through
    a, b = FMT.short_brief("A"), FMT.short_brief("B")
    for br in (a, b):
        assert f"(about {hw} words at the guide's pace)" in br and "the hook shorter" in br and "spoken number in the whole Short" in br
        assert "never in the spoken lines" not in br                                          # the old line that broke a number hook
    assert "appeared on your table" not in a and "asks the premise as ONE plain question" in a
    turn = FMT.SHORTS["B"]["turn"]; assert all(f'"{r}"' in b for r in turn), turn               # the role values short_kept reads, by name
    j = b[b.rindex("JSON"):]
    assert '"series"' in j and '"bar"' in j and '"promise"' not in j and '"verdict"' not in j, j   # B's own fields; no promise or verdict shortab.plan throws away
    ja = a[a.rindex("JSON"):]; assert '"promise"' in ja and '"verdict"' in ja                    # A keeps its promise and verdict


def test_m1_the_one_fix_never_tells_b_to_end_like_a_and_names_the_hook_words(setting):
    sc = _script("B"); sc["beats"][-1]["line"] = "And the night goes on, quiet and dark without the moon."
    fix = " ".join(AB.story_issues(sc, "B"))
    assert "what tomorrow brings" in fix and "unfinished" not in fix and "verdict in two words" not in fix, fix
    two = json.loads(json.dumps(_script("B"))); two["beats"][9]["role"] = "wrong"
    kept = " ".join(FMT.short_kept_issues(two, "B"))
    assert "Keep exactly the format's beats and ending" in kept and "with that ending" not in kept, kept
    long_hook = json.loads(json.dumps(_script("A"))); long_hook["beats"][0]["line"] = "You wake up and the whole Moon has quietly left the sky above your town tonight."
    hk = [x for x in SEAT.script_issues(long_hook, "A") if x.startswith("THE HOOK")]
    assert hk and "(about 7 words)" in hk[0], hk


def test_m1_the_short_jury_is_asked_only_about_what_it_hears():
    r = FMT.short_rubric()
    assert "eye" not in r and "picture" not in r and "does every line bring something new" in r and "hear the first line again" in r


# ------------------------------------------------------------------ M1 (Duet job 6: 049f189 without the merge token, cb78130, fd04a5b) and M3
def test_m1_an_approve_tap_releases_with_the_meta_page_key_in_all_three_jobs_that_take_it():
    for wf, job in (("dash.yml", "act"), ("whatsapp.yml", "inbound"), ("pipeline.yml", "owner_inbox")):
        assert _wf(wf)["jobs"][job]["env"].get("META_PAGE_KEY") == "${{ secrets.META_PAGE_KEY }}", (wf, job)


def test_m3_the_research_job_reads_github_with_its_own_read_only_token_and_holds_no_merge_token(monkeypatch):
    assert "GH_MERGE_TOKEN" not in open(os.path.join(ROOT, ".github", "workflows", "research.yml"), encoding="utf-8").read()
    job = _wf("research.yml")["jobs"]["run"]; env = job["env"]
    assert job["permissions"] == {"contents": "read", "pull-requests": "read", "checks": "read"}, job.get("permissions")      # read only, nothing more
    assert env.get("GH_ACTIONS_TOKEN") == "${{ github.token }}" and env.get("GH_REPO") == "${{ github.repository }}", env
    assert all(env.get(k) == "${{ secrets.%s }}" % k for k in ("WA_TOKEN", "WA_PHONE_ID", "OWNER_WA"))      # a cap message reaches WhatsApp
    assert int(job["timeout-minutes"]) >= core.S("ORG_BATCH_WAIT_MIN", int) + 10                            # one overhead batch wait fits
    from whatifs import builds as BLD                                                                          # the variable is the one pr_state reads
    for k in ("GH_MERGE_TOKEN", "GH_TOKEN"): monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GH_ACTIONS_TOKEN", "run-token-read-only")
    assert BLD._h()["Authorization"] == "Bearer run-token-read-only"

