"""Job 105 items 8 and 9: the films' road for repairs (Job 99) has an end when the second reader does not say ok, and it never lets in a changed delete.
A stand-in GitHub (tests/test_job63_repairs.py), no keys, no network."""
import pytest
from whatifs import builds as BLD
from tests.test_job63_repairs import _f, _rows, _cards, _in
from tests.test_job99_repairs import hub, _start, B_MEND      # noqa: F401 (hub is the fixture)

CHANGED_DELETE = _f("whatifs/paintcut.py", "@@ -224,1 +224,1 @@\n-            os.remove(big); return out\n+            os.remove(path); return out")
WIDER_DELETE = _f("whatifs/paintcut.py", "@@ -1721,1 +1721,1 @@\n-    shutil.rmtree(frames, ignore_errors=True)\n+    shutil.rmtree(os.path.dirname(out), ignore_errors=True)")
DROPPED_DELETE = _f("whatifs/paintcut.py", "@@ -224,1 +224,1 @@\n-            os.remove(big); return out\n+            return out")


@pytest.mark.parametrize("said", [("wait", "no second reader of another maker has read it yet: x"), ("", "")])
def test_item8_a_reader_that_does_not_say_ok_ends_in_his_card_after_repair_wait_h_and_is_asked_no_more(hub, setting, monkeypatch, said):
    from whatifs import repairread as RR
    asked = []; monkeypatch.setattr(RR, "read", lambda n, files, sig, now, head=None: (asked.append(n) or said))
    setting("REPAIR_FILM_FILES_H", "48"); _start(hub, [B_MEND])
    BLD.repairs_in(_in(1)); assert asked == [] and not _cards()
    BLD.repairs_in(_in(49)); assert asked == ["63"] and not _cards() and hub.merged == []
    BLD.repairs_in(_in(60)); assert len(asked) == 2 and not _cards()
    BLD.repairs_in(_in(49 + BLD.REPAIR_WAIT_H + 0.5))
    c, = _cards(); assert hub.merged == [] and "It did not go in by itself" in c["text"] and "63" in c["text"]
    n = len(asked)
    for h in (80, 100, 200): BLD.repairs_in(_in(h))
    assert len(asked) == n and len(_cards()) == 1 and hub.merged == []


@pytest.mark.parametrize("name, diff", [("a delete aimed elsewhere", CHANGED_DELETE), ("a wider delete", WIDER_DELETE), ("a delete taken out", DROPPED_DELETE)])
def test_item9_on_the_films_road_a_changed_line_that_deletes_holds_the_repair(hub, setting, name, diff):
    assert BLD._repair_held([diff], film=True), name
    assert BLD._repair_held([B_MEND], film=True) == ""          # a plain mend of the same file still passes the films' road
    setting("REPAIR_FILM_FILES_H", "48"); _start(hub, [diff])
    BLD.repairs_in(_in(25)); BLD.repairs_in(_in(49))
    assert hub.merged == [] and not _rows("repair_film") and len(_cards()) == 1, name
