"""RULINGS OF 22 DEC 2026 (his item 1055: right means winning) - form D only, every other form as it was: "you" stands anywhere in the first sentence.
The evidence: WINNING_RULES of 22 Dec, row 18. Fake mode, no keys, no network."""
import re
from whatifs import formats as FMT, shorts2 as SH

OTHERS = ("S1", "S2", "S3", "A", "B", "C")


# ------------------------------------------------------------------ a. "you" is in the first sentence, wherever it falls
PLACE = re.compile(r"first (?:second|\w+ words?)\b", re.I)

def test_no_order_of_form_d_asks_for_a_place_of_you():
    """A form-D writer reads "'you' may come later in the sentence" in its kind of opening; the rules above it said "among its first four words"."""
    briefs = [FMT.short_brief("D", k) for k in FMT.short_hooks("D")] + [FMT.short_brief("D", "when", fixed=SH.slate_fixed(dict(SH.launch_slate()[4], origin="slate", slate_id="5")))]
    for b in briefs:
        assert not [s for s in re.split(r"(?<=[.;:])\s", b) if PLACE.search(s) and re.search(r"'you'", s)], [s for s in re.split(r"(?<=[.;:])\s", b) if PLACE.search(s)]
        assert "it has 'you' or 'your' in it" in b
    for f in OTHERS: assert "(among its first four words)" in FMT.short_brief(f), f
