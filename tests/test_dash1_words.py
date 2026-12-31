"""DASH1 C: the Shorts-a-week control says what its tap does and costs, read from the snapshot - never a typed figure. See docs/CURRENT/SYSTEM.md."""
import pathlib
PAGE = pathlib.Path(__file__).resolve().parents[1] / "mission_control" / "mission_control.html"

def test_the_shorts_stepper_says_what_a_tap_does_and_costs():
    html = PAGE.read_text(encoding="utf-8")
    assert "A tap sets how many a week at once, from the next Short on" in html and "each Short costs about ${inr(S.videos.cost.short_inr)}" in html
    assert "Each one is animated in every second." not in html
