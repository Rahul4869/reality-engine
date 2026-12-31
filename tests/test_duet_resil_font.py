"""JOB 19 item 10 (job 9 #1, second half): A SHORT RENDERED WITHOUT ITS CAPTION FONT FAILS ITS TYPE CHECK AND NEVER POSTS IN A FALLBACK FONT.
The workflows fetch fonts/Anton-Regular.ttf with `|| true` (checks.yml not at all): a fetch that failed drew the Short in a stand-in font and
nothing said so. Here the check is run as in a real job (fake mode off for the check alone; nothing else runs)."""
from whatifs import contract as CON, shortab as AB, core


def _ctx(fmt="S1"): return {"short_file": {"path": "made.mp4", "format": fmt, "units": [], "plan": {"scenes": []}}}


def test_a_short_drawn_without_its_caption_font_fails_its_type_check(monkeypatch, tmp_path):
    monkeypatch.setattr(CON, "FAKE", False); monkeypatch.setattr(AB, "ANTON", str(tmp_path / "fonts" / "Anton-Regular.ttf"))
    for fmt in ("S1", "A", "B"):
        verdict, why = CON.p_short_type(_ctx(fmt))
        assert verdict == CON.FAIL and "caption font" in why and "/" not in why and ".ttf" not in why, (fmt, verdict, why)      # his words: no file path


def test_an_empty_font_file_is_no_font(monkeypatch, tmp_path):
    f = tmp_path / "Anton-Regular.ttf"; f.write_bytes(b"")
    monkeypatch.setattr(CON, "FAKE", False); monkeypatch.setattr(AB, "ANTON", str(f))
    assert CON.p_short_type(_ctx())[0] == CON.FAIL


def test_with_its_font_the_check_is_the_format_s_own(monkeypatch, tmp_path):
    f = tmp_path / "Anton-Regular.ttf"; f.write_bytes(b"font")
    monkeypatch.setattr(CON, "FAKE", False); monkeypatch.setattr(AB, "ANTON", str(f))
    verdict, why = CON.p_short_type(_ctx("S1"))
    assert verdict == CON.NA and "caption font" not in why


def test_the_switch_off_and_the_offline_run_are_not_judged(monkeypatch, tmp_path):
    monkeypatch.setattr(AB, "ANTON", str(tmp_path / "none.ttf"))
    assert CON.p_short_type(_ctx())[0] == CON.NA                                  # fake mode: the stand-in font is drawn on purpose
    monkeypatch.setattr(CON, "FAKE", False); core.set_setting("SHORT_FONT_NEEDED_ON", "FALSE")
    assert CON.p_short_type(_ctx())[0] == CON.NA


def test_a_failed_type_check_holds_the_short_never_posts_it():
    """short_type is a check of the Short's file gate (stage short_file): a FAIL there holds the Short for him (shorts2._file_hold)."""
    row = next(r for r in CON.FEATURES if r[0] == "short_type")
    assert row[1] == "short_file"
