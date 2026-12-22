"""List 2, row 3 (23 Dec 2026, ruling 5): cold start changes the TOPIC first, the OPENING at 10 Shorts in a row under the line, the LOOK last and only with a proof; five that
YouTube hardly showed at all change nothing. Offline."""
import datetime as dt

import pytest

from whatifs import coldstart as R, core, notify as NT

NOW = dt.datetime(2026, 12, 31, 6, 0, tzinfo=dt.timezone.utc)


@pytest.fixture(autouse=True)
def _ship(setting):
    for k in ("COLD_VIEWS_48H", "COLD_OPENING_AT", "COLD_LOOK_AT"): setting(k, core.DEFAULTS[k][0])


def shorts(*v48):
    st = core.store(); st.append("Specials", [{"id": f"SHC{i:02d}", "kind": "short", "format": "A", "title": f"t{i}", "made": core.iso(NOW)} for i in range(len(v48))])
    st.append("Monitor48", [{"yt_id": f"c{i:02d}", "video_key": f"SHC{i:02d}", "kind": "short", "published": f"2026-12-{10 + i:02d}T10:00:00Z", "v24": "", "v48": v} for i, v in enumerate(v48)])


def told(): return [r["text"] for r in core.store().rows("Owner_Actions") if r.get("kind") == "cold_start"]


def test_three_and_five_under_the_line_change_the_topic(monkeypatch):
    shorts(2000, 300, 400, 500); assert R.mode() == "topic" and R.cold_start()["run"] == 3 and R._read_why() is False                  # whatever Analytics says: the topic comes first
    shorts(300, 300); assert R.mode() == "topic"


def test_five_that_were_hardly_shown_change_nothing_and_he_is_told_once():
    shorts(40, 12, 30, 40, 99); assert R.mode() == ""
    assert R.cold_tell(NOW) and "nothing is changed" in told()[0] and "YouTube Studio" in told()[0]
    assert R.cold_tell(NOW + dt.timedelta(days=8)) == "" and len(told()) == 1                              # one line, once - not every week


def test_ten_in_a_row_change_the_opening_where_a_form_can_and_fifteen_leave_the_look(monkeypatch):
    shorts(*[300] * 10); monkeypatch.setattr(R, "_opening_words", lambda: "a new kind of opening each time"); assert R.mode() == "opening"
    assert R.cold_tell(NOW) and "10 Shorts" in told()[0] and "a new kind of opening" in told()[0]
    monkeypatch.setattr(R, "_opening_words", lambda: ""); assert R.mode() == "topic"                        # H1: a form that opens another way every time already
    monkeypatch.setattr(R, "_opening_words", lambda: "a new kind of opening each time"); look = core.S("SHORT_LOOK")
    core.store().append("Specials", [{"id": f"SHD{i}", "kind": "short", "format": "A", "made": core.iso(NOW)} for i in range(5)])
    core.store().append("Monitor48", [{"yt_id": f"d{i}", "video_key": f"SHD{i}", "kind": "short", "published": f"2026-12-{25 + i}T10:00:00Z", "v48": 300} for i in range(5)])
    assert R.mode() == "opening" and R.cold_start()["run"] == 15 and R.cold_tell(NOW + dt.timedelta(days=1)) and "look of the pictures stays" in told()[-1] and core.S("SHORT_LOOK") == look
    assert R.cold_tell(NOW + dt.timedelta(days=9)) == ""


def test_the_cell_at_zero_brings_the_old_order_back(setting):
    setting("COLD_OPENING_AT", "0"); shorts(300, 400, 500); assert R.mode() == ""; setting("COLD_WHY", "topic"); assert R.mode() == "topic"


def test_his_words_fit_his_phone():
    for st in ("unshown", "topic", "opening", "look"):
        for hits in ([{"video_id": "h"}], []):
            ss = NT.sentences(R.count_text(st, 15, 900, hits)); assert len(ss) == 3 and all(len(s) <= 160 for s in ss), (st, [len(s) for s in ss])


def test_a_film_of_before_his_first_resume_starts_nothing(setting):
    shorts(300, 300, 300); assert R.mode() == "topic"; setting("JUDGE_FROM", core.iso(NOW - dt.timedelta(days=1))); assert R.mode() == "" and R.cold_start()["run"] == 0
