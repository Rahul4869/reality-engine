"""Job 120 seam 3: the proof kept of a long film says the door's word as it is written: "covered" (K82) is never kept there as a pass the judge did not give. Offline, WI_FAKE=1."""
import json
from whatifs import publicdoor as DOOR
from tests.test_proof_27dec import T0, _read_zip, _zip_of, film_folder


def test_the_proof_of_a_covered_film_keeps_the_word_covered(tmp_path, setting):
    from whatifs import proof as PRF
    setting("PROOF_ON", "TRUE"); wd = film_folder(tmp_path, pid="SCPROOF9")
    DOOR.record("SCPROOF9", "fail", {"why": "at 13 s: a hand is bent the wrong way"}, "d" * 64)
    DOOR.record("SCPROOF9", DOOR.COVERED, {"why": "the judge said no to small things: each is covered by another view or noted"}, "e" * 64)
    out = PRF.make("SCPROOF9", wd, T0); assert out and out["ok"]
    names, data = _read_zip(_zip_of(out)); man = json.loads(data[next(n for n in names if n.endswith("manifest.json"))])
    assert man["checks"]["door"][0] == "covered", man["checks"]["door"]
    assert man["checks"]["door"][1] == "e" * 64
