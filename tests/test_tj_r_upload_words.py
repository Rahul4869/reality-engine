"""TOOLS JOIN PART B, list R (rework of Duet's ea4d692 / 7cd5493, JOB 19 (3)): the "done, id unknown" alarm never says both "it is not uploaded
again" and "it can be uploaded a second time". An upload with no script (Case Files, spinoff.py) has nothing that asks YouTube first on the next
run (publish._upload_unknown: kept False), so the sentence before must speak of THIS run only. Real path of publish.yt_upload against a planted
network; fake mode otherwise."""
import pytest
from whatifs import publish as PUB
from tests import duet_outage_kit as K
from tests.test_duet_outage_youtube import live, _yt      # noqa: F401 (the fixture)


def _alarm(live, monkeypatch, sha):
    K.install(monkeypatch, _yt(put=lambda kw: K.Resp(200, {"kind": "youtube#video"}))); K.waits(monkeypatch)
    with pytest.raises(PUB.UploadIdLost):
        PUB.yt_upload(live, "What if the tide stopped", "desc", ["tide"], publish_at="2026-12-13T14:00:00Z", verify=False, script_sha=sha)
    (text,) = [r["text"] for r in K.owner_rows() if r.get("kind") == "pipeline_stop"]
    return text


def test_an_upload_with_no_script_is_not_promised_never_again(live, monkeypatch):
    text = _alarm(live, monkeypatch, "")
    assert "can be uploaded a second time" in text and "not uploaded again by this run" in text, text
    assert "so it is not uploaded again." not in text, text


def test_an_episode_upload_still_says_the_next_run_checks_first(live, monkeypatch):
    text = _alarm(live, monkeypatch, "sha-script-1")
    assert "the next run checks there first" in text and "not uploaded again" in text and "second time" not in text, text
