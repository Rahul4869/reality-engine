"""v12 B8 step 10 - the rehearsal says what the learning loop learned: one line before "REHEARSAL: GREEN", read from `learning.issues` (the
cases on the docket, the window memos written) and from the Librarian's own record - never assumed."""
import datetime as dt
import pytest
from whatifs import core
from whatifs.core import store
from whatifs.org import learning as LRN, librarian as LIB, memos as MEM

NOW = dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def loop_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE")


def _memo(y, window):
    key = f"perf|{y}|{window}"
    MEM.write({"type": "performance_memo", "from_dept": "D10", "to_depts": LRN._to(LRN.WANT[window]), "subject": f"{window}: video {y}",
               "body": {"window": window, "video": f"K{y}", "metrics": {"metric": "public views", "views": 10}, "changes": ["a starting number"]},
               "evidence": [{"source": f"Analytics:{y}:{window}", "date": "2026-12-01", "type": "own data", "finding": f"10 public views in the {window} window"}],
               "links": {"key": key}, "dedupe_key": key}, store(), NOW)


def test_the_rehearsal_says_what_was_learned(monkeypatch):
    src = open("tools/rehearsal.py", encoding="utf-8").read()
    assert 0 <= src.find("print(LRN10.said())") < src.find('print("REHEARSAL: GREEN")'), "the rehearsal's learning line is gone, or after GREEN"
    assert LRN.said(now=NOW) == "learning: 0 case(s), 0 window memo(s), the Librarian has not run"
    LRN.file_seed(now=NOW); _memo("y1", "7d"); _memo("y2", "48h")
    monkeypatch.setattr(LIB, "last_run_days", lambda st=None, now=None: (0, 0))
    assert LRN.said(now=NOW) == f"learning: {len(LRN.seed())} case(s), 2 window memo(s), the Librarian ran"
