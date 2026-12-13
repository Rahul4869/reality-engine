"""REST W6 (Duet R12): cold start's opening words are true for each format in use, and its reading leaves every reader the moment cold start ends. See docs/CURRENT/SYSTEM.md."""
from whatifs import core, coldstart as R, formats as FMT, notify as NT
from whatifs.org import shortseat as SEAT


def _shares(setting, **on):
    for k in ("S1", "S2", "S3", "A", "B", "C"): setting(f"SHORT_SHARE_{k}", str(on.get(k, 0)))


def _opening(): return NT.sentences(R.cold_text(100, [], "opening"))[1]


def test_the_opening_words_say_what_really_changes_for_the_formats_in_use(setting):
    setting("SHORT_OPENINGS_2_ON", "TRUE"); setting("SHORT_TITLE_ARMS", "question|statement")
    _shares(setting, S1=40, S2=40, S3=20)
    assert _opening().endswith("a new kind of opening each time.") and "title" not in _opening()          # these formats keep their title form
    _shares(setting, A=50, B=50)                                                                        # B's series title never changes
    assert _opening().endswith("a new kind of opening each time, and a new title form where the format allows.")
    _shares(setting, A=50)
    assert _opening().endswith("a new kind of opening and title form each time.")
    _shares(setting, C=100); assert FMT.short_hooks("C") == ("you_pov",)                                # C opens one way only
    assert _opening().endswith("a new title form each time.") and "opening" not in _opening().split(":")[1]
    for s in R.WHYS:
        for f in ({"S1": 40}, {"A": 50, "B": 50}, {"C": 100}, {"A": 50, "C": 50}):
            _shares(setting, **f); assert all(len(x) <= 160 for x in NT.sentences(R.cold_text(100, [], s))), (s, f)


def test_the_reading_is_not_used_once_cold_start_has_ended(setting):
    setting("COLD_VIEWS_48H", "100"); setting("COLD_WHY", "pace"); setting("SHORT_WPS", "3.0")
    assert not R.cold_start()["on"]
    assert R.mode() == "" and SEAT._wps() == 3.0                                                        # a Short passed the line: no pace reading, before the daily run clears it
