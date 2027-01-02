"""Recheck of K81: a half answer of a joined call is asked as the old calls were, never a pass. Offline."""
import os

from whatifs import beside as BS, paintbuy as PB


def page(monkeypatch, tmp_path, answer):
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
    return asked, backed


def test_a_picture_the_one_look_says_nothing_of_gets_its_own_look(monkeypatch, tmp_path):
    # the one look for both pictures answers only for the first; the second was never judged
    asked, backed = page(monkeypatch, tmp_path, lambda k: {"changed": [{"c": 1, "same": True}]} if k == 2 else {"changed": [{"c": 1, "same": False}]})
    assert asked == [2, 1] and backed == ["p2.png"]


def test_a_whole_answer_or_none_asks_nothing_more(monkeypatch, tmp_path):
    asked, backed = page(monkeypatch, tmp_path, lambda k: {"changed": [{"c": 1, "same": True}, {"c": 2, "same": False}]})
    assert asked == [2] and backed == ["p2.png"]
    asked, backed = page(monkeypatch, tmp_path, lambda k: None)
    assert asked == [2] and backed == []
