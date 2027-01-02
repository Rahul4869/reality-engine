"""K81: the same question asked once. One look at one page's changed places, the writer's law at the repeated-text price, and a month page that counts as the month runs. Offline. (The Shorts' one board is out since K96: tests/test_k96_d.py.)"""
import os

import pytest

from whatifs import comicfilm as CF, comicwrite as CW, core, costguard as CG, decided as DEC, models as M, paintbuy as PB, sellers as SL


# ------------------------------------------------------------------ one look at one page's changed places
def page(monkeypatch, tmp_path, answer):
    from whatifs import beside as BS
    asked, backed = [], []
    monkeypatch.setattr(BS, "spots", lambda final, src, faces=(): [[.5, .5, 99]])
    monkeypatch.setattr(BS, "piece", lambda *a: None); monkeypatch.setattr(BS, "picture", lambda *a: ("image/jpeg", ""))
    monkeypatch.setattr(BS, "back", lambda x, src, q: backed.append(os.path.basename(x)))
    files = []
    for name in ("p1", "p2"):
        f = str(tmp_path / f"{name}.png"); open(f, "w").close(); open(BS.source_name(f), "w").close(); files.append({"name": name, "file": f})
    sheet = {"flow": "tall", "fields": [{"name": "p1"}, {"name": "p2"}]}

    def look(system, prompt, images, episode=None):
        asked.append(len(images)); return answer(len(images))

    PB._changed(sheet, files, "EP", "s1", look=look)
    return asked, backed, [os.path.exists(BS.source_name(x["file"])) for x in files]


def test_one_look_gives_both_pictures_their_own_answer(monkeypatch, tmp_path):
    asked, backed, left = page(monkeypatch, tmp_path, lambda k: {"changed": [{"c": 1, "same": True}, {"c": 2, "same": False}]})
    assert asked == [2] and backed == ["p2.png"] and left == [False, False]


def test_the_old_way_stays_behind_its_cell(monkeypatch, tmp_path):
    core.set_setting("CHANGED_ONE_LOOK_ON", "FALSE")
    asked, backed, left = page(monkeypatch, tmp_path, lambda k: {"changed": [{"c": 1, "same": False}]})
    assert asked == [1, 1] and backed == ["p1.png", "p2.png"] and left == [False, False]


# ------------------------------------------------------------------ the repeated opening
def test_the_words_asks_share_one_marked_opening_and_not_a_byte_changes():
    law = CW.as_painted(CW.law().strip())
    systems = [f"A VIEWER.\n\nTHE ROOM\n\n{law}\n\nACT {a}" for a in (1, 2, 3)]
    got = [CW.cached_law(s, "words") for s in systems]
    assert [str(g) for g in got] == systems
    assert len({g.episode for g in got}) == 1 and got[0].episode.endswith(law) and not got[0].glob
    sysf, info = M.CACHE.blocks(got[0], "m", "s")
    assert info["bps"] == 1 and "".join(b["text"] for b in sysf) == systems[0]
    assert CW.cached_law(systems[0], "laws") is systems[0]      # one ask would pay the write and read nothing back


# ------------------------------------------------------------------ the money as it is
def test_half_is_counted_only_for_a_painter_whose_order_goes_at_half(monkeypatch):
    core.set_setting("PICTURE_HALF_PRICE_ON", "TRUE"); core.set_setting("PAINTED_ON", "TRUE")
    assert SL.goes_half("pic_google_wide2k") and not SL.goes_half("pic_gpt_wide") and not SL.goes_half("music_made")
    sheets = lambda half: next(x["usual_inr"] for x in CG.paid_steps("long", half=half) if x["key"] == "painted_sheets")
    for kind, factor in (("pic_google_wide2k", .5), ("pic_gpt_wide", 1.0)):
        core.set_setting("PAINT_SHEET_KIND", kind)
        assert sheets(True) == pytest.approx(sheets(None) * factor, abs=.05), kind
        monkeypatch.setattr(CF, "half_picture_on", lambda p=None: True)
        assert CF.sheet_half({}) == factor


def test_the_switch_says_why_no_check_counts_it():
    assert "CHANGED_ONE_LOOK_ON" in DEC.NO_TRACE_NEEDED and DEC.guard_switches()
