import pytest
from tests.test_foursided_2jan import *      # noqa
from tests.test_foursided_2jan import sends, steps      # noqa


@pytest.mark.parametrize("mode", ["EARNED", "TRUE"])
def test_diag(sends, setting, mode):      # noqa: F811
    steps(setting, short="draft"); setting("PROGRAM_UPLOADS_ON", mode); r = TR.go(); sid = r["id"]; a = row(sid)["status"]
    sw = DOOR.sweep(TR.NOW, only=sid); b = row(sid)["status"]; said = REL.short(sid, now=LATER)
    recs = [(x["platform"], x["state"], x.get("note"), x.get("native_id")) for x in REL.records(sid)]
    print("DIAG", mode, "| drafted", HB.drafted(sid), "| after go", a, "| sweep", sw, b, "| short says", str(said)[:500], "| now", row(sid)["status"], "| recs", recs, "| sends", sends)
    assert False
