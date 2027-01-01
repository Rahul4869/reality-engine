"""K81: the same question asked once. One board for a film's Shorts, one look at one page's changed places, the writer's law at the repeated-text price, and a month page that counts as the month runs. Offline."""
import datetime as dt, json, os

import pytest
from PIL import Image

from whatifs import besidehit as BH, comicfilm as CF, comicwrite as CW, core, costguard as CG, decided as DEC, models as M, paintbuy as PB, sellers as SL, scenecut as SC, setfilm as SF

NOW = dt.datetime(2027, 1, 2, 12, tzinfo=dt.timezone.utc)
LID = "SC20270101000000"


def pictures(tmp_path, tag):
    out = []
    for n in range(3):
        f = str(tmp_path / f"{tag}{n}.jpg"); Image.new("RGB", (90, 160), (len(tag) * 20, n * 60, 90)).save(f); out.append((f, ""))
    return out


@pytest.fixture
def board(monkeypatch, tmp_path):
    """The shelf with its doors open; every paid look is counted and answers what `said` says."""
    core.set_setting("SHELF_ON", "TRUE")
    monkeypatch.setattr(BH, "shelf_others", lambda *a, **k: [(Image.new("RGB", (261, 464)), "")] * 5)
    from whatifs import governor as G
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    asked = []; said = {"one": None}

    def look(system, prompt, images, episode=None):
        asked.append(prompt)
        if said["one"] == "broken": return {"nothing": 1}
        if "Group A" not in prompt:      # one Short's own question: its second picture
            nums = [int(x) for x in prompt.split("Numbers ")[1].split(" are ONE")[0].replace(" and ", ", ").split(", ")]
            return {"tap": nums, "one": nums[1]}
        one = {}
        for part in prompt.split("Group ")[1:]:
            tag = part[0]
            if part[1:].startswith(" is the numbers "): one[tag] = [int(x) for x in part.split(" is the numbers ")[1].split(".")[0].split(", ")][2]
        return {"tap": [1, 2, 3], "one": one}

    monkeypatch.setattr(M, "ask_vision", look)
    return asked, said


def films(tmp_path):
    return {"1": pictures(tmp_path, "a"), "2": pictures(tmp_path, "bb"), "3": pictures(tmp_path, "ccc")}


def test_one_call_answers_for_three_shorts(board, tmp_path):
    asked, _ = board
    got = BH.shorts_boards({"id": LID}, films(tmp_path))
    assert len(asked) == 1 and set(got) == {"1", "2", "3"} and all(k is not None for k in got.values())


def dressed(monkeypatch, tmp_path, st, scene, own, others):
    monkeypatch.setattr(SC, "_standing", lambda *a: others)
    monkeypatch.setattr(SC, "_keep", lambda *a, **k: None)
    return SC._tapped(LID, st, {"scene": scene}, {"id": LID}, own, {"clock": {}}, str(tmp_path), NOW)


def test_a_standing_short_uses_its_part_and_a_changed_one_asks_again(board, monkeypatch, tmp_path):
    asked, _ = board; f = films(tmp_path); st = {"plan": []}
    first = dressed(monkeypatch, tmp_path, st, 1, f["1"], {"2": f["2"], "3": f["3"]})
    assert len(asked) == 1 and set(st["board"]) == {"1", "2", "3"}
    assert dressed(monkeypatch, tmp_path, st, 2, f["2"], {}) == st["board"]["2"]["k"] and len(asked) == 1      # its part, on its day
    assert dressed(monkeypatch, tmp_path, st, 1, f["1"], {}) == first and len(asked) == 1
    assert dressed(monkeypatch, tmp_path, st, 3, pictures(tmp_path, "dddd"), {}) in (0, 1, 2) and len(asked) == 2      # changed pictures: its own question


def test_a_broken_board_asks_as_before(board, monkeypatch, tmp_path):
    asked, said = board; said["one"] = "broken"; f = films(tmp_path)
    assert dressed(monkeypatch, tmp_path, {"plan": []}, 1, f["1"], {"2": f["2"]}) == 0
    assert len(asked) == 2 and "Group A" not in asked[1]


def test_without_standing_pictures_or_with_the_cell_off_each_asks_its_own(board, monkeypatch, tmp_path):
    asked, _ = board; f = films(tmp_path); st = {"plan": []}
    assert dressed(monkeypatch, tmp_path, st, 1, f["1"], {}) in (0, 1, 2) and "board" not in st
    core.set_setting("SHORTS_ONE_BOARD_ON", "FALSE")
    dressed(monkeypatch, tmp_path, st, 2, f["2"], {"3": f["3"]})
    assert len(asked) == 2 and not any("Group A" in p for p in asked)


def test_a_killed_job_buys_the_board_once(board, monkeypatch, tmp_path):
    asked, _ = board; f = films(tmp_path); groups = {"1": f["1"], "2": f["2"]}
    first = BH.shorts_boards({"id": LID}, groups)
    assert BH.shorts_boards({"id": LID}, groups) == first and len(asked) == 1      # the answer was kept the moment it came


def test_the_board_stays_on_the_films_own_record(monkeypatch):
    part = {"2": {"sign": "x", "k": 1}}
    SC._keep(LID, {"made": [], "now": None, "plan": [], "no": "", "board": part}, NOW)
    assert SC._state(LID)["board"] == part


def test_nothing_stands_for_a_piece_that_has_no_drawn_file(tmp_path):
    st = {"plan": [{"scene": 2, "hook": "A HOOK"}, {"scene": 3, "hook": "B", "early": {"id": "x-up2"}}]}
    assert SC._standing(st, {}, str(tmp_path)) == {}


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


def test_both_switches_say_why_no_check_counts_them():
    assert {"SHORTS_ONE_BOARD_ON", "CHANGED_ONE_LOOK_ON"} <= set(DEC.NO_TRACE_NEEDED) and DEC.guard_switches()
