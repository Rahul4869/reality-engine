"""JOB 19 item 8 (job 15 F13): THE FAILED-TRIES MAIL AND ITS CARD SAY THE CAUSE IN PLAIN WORDS when an outside service stopped a try - never the
raw notes (FACE2 T6), and nothing when the cause is our own. The red case of job 15 is tests/test_duet_outage_production.py. Fake mode."""
from whatifs import core, manage as MG
from whatifs.core import set_setting


def _row(notes): return {"title": "Video 1", "status": "FAILED", "notes": notes, "updated": core.iso()}


def test_an_outside_cause_is_said_in_plain_words():
    assert MG._failed_words(_row("fal submit 402: User is locked. Reason: Exhausted balance. | attempts=1 | outside=1")).endswith(": fal's balance ran out.")
    assert MG._failed_words(_row("all models failed for bench: Claude 401: invalid x-api-key | attempts=2")).endswith(": Claude refused the pipeline's key.")
    assert MG._failed_words(_row("youtube upload: 503 backend error | attempts=1")).endswith(": YouTube did not answer.")


def test_our_own_failure_names_no_cause_and_no_raw_words():
    for notes in ("QC hold: attempts=2 | KeyError('x') C:/runner/work/a.json", "stopped by the job clock | attempts=1", ""):
        w = MG._failed_words(_row(notes))
        assert w.startswith("Video 1: stopped before it was finished") and w.endswith(")."), w
        assert not any(k in w for k in ("KeyError", "attempts", "a.json", "clock")), w


def test_the_switch_off_says_only_that_it_stopped():
    set_setting("FAIL_CAUSE_ON", "FALSE")
    w = MG._failed_words(_row("fal submit 402: Exhausted balance | attempts=1"))
    assert "balance" not in w and w.startswith("Video 1: stopped before it was finished")
