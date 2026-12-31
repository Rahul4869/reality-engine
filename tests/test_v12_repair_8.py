"""v12 B7 step 8 - the rehearsal's forced failure (DESIGN_B7 step 8; 03 line 123): the fake Drive refuses ONE download when it is told to and
then works; the rehearsal forces that one failure on the promoted Short's archive and asserts that the repair loop mended it by itself."""
import os
import pytest
from whatifs import publish as PUB

K2 = 'PUB.FAKE_FAULTS["drive"] = {"download_fail": 1}'
K2_WHY = "# v12 B7: ONE forced failure - the Short's archive cannot be fetched the first time"

def test_the_forced_download_fault_fails_once_then_works(monkeypatch, tmp_path):
    p = os.path.join(str(tmp_path), "archive.zip")
    with open(p, "wb") as f: f.write(b"the Short's archive")
    fid, _url = PUB.drive_upload(p, "b7s8_archive.zip")
    monkeypatch.setitem(PUB.FAKE_FAULTS, "drive", {"download_fail": 1})
    first = os.path.join(str(tmp_path), "first.zip")
    with pytest.raises(RuntimeError, match="the download failed"): PUB.drive_download(fid, first)
    assert PUB.FAKE_FAULTS["drive"]["download_fail"] == 0 and not os.path.exists(first)          # the fault is spent by the one failure
    with open(PUB.drive_download(fid, os.path.join(str(tmp_path), "second.zip")), "rb") as f: assert f.read() == b"the Short's archive"

def test_the_rehearsal_forces_one_failure_and_asserts_its_repair():
    src = [l.strip() for l in open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "rehearsal.py"), encoding="utf-8").read().splitlines()]
    i = next((n for n, l in enumerate(src) if l.startswith(K2) and l.endswith(K2_WHY)), None)
    assert i is not None and src[i + 1].startswith("r = EP.produce(slot, episode_id=epid)"), "the forced failure is not set directly before the long video about the promoted Short"
    j = next(n for n, l in enumerate(src) if n > i and l.startswith('assert r.get("ok"), '))
    after = "\n".join(src[j + 1:j + 7])
    assert "the forced failure was not repaired and proven" in after and "the problem was not closed by its repair" in after and '"repair_verified"' in after
    assert '"problem_loop_closed": "PASS"' in after and '"contract_hold"' in after and 'PUB.FAKE_FAULTS["drive"]["download_fail"] == 0' in after
