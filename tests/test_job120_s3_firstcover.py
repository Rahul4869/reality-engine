"""Job 120 seam 3: a film whose check said no and whose bad second was covered (K82, no mend round since K83) is not counted right at the first try in the first-try book (K83). Offline, WI_FAKE=1."""
from whatifs import comicfilm as CF, firsttry as FT
from tests.test_comicfilm import NOW, road, row      # noqa: F401
from tests.test_cover_over_k82 import broken, drawn, finished, red      # noqa: F401

HAND = "at 13 s: a broken hand (a look)"      # a no with its second and no mend: covered, never drawn again


def test_a_covered_check_is_no_first_try(broken):
    broken.verdicts[:] = [("fail", {"why": HAND, "faults": [HAND], "mend": []})] * 12
    r = CF.run(NOW); assert r["ok"], r; assert red(finished(r["id"]), 13.0) and row(r["id"])["yt_id"] == "vidPUB"      # covered, and out
    d = next(d for x, d in FT.rows() if x.get("id") == FT._id(r["id"]))
    assert d["reasons"].get("check"), f"the book says the check was right at the first try: {FT.row_line(d)}"
