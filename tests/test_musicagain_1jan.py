"""1 January 2027: a middle piece of a film's music may be one of ours from an earlier film, only where a viewer of both films would not notice it."""
import copy, hashlib, os
import pytest
from whatifs import comicfilm as CF, musicmade as MM, setfilm as SF

TOOLS = ["felt piano", "solo cello", "harp", "warm strings"]
def paper(mid="tender sorrow", at=100.0, great=170.0, full="sparse", tools=TOOLS):
    return {"instruments": list(tools), "stretches": [[0, 60, "rising unease", "medium", "moving"], [60, 130, mid, full, "slow"], [130, 200, "soaring triumph", "full", "moving"]],
            "moments": [{"at": 25.0, "great": False}, {"at": at, "great": great == at}, {"at": 170.0, "great": great == 170.0}]}
def order(k=1): return {"a": [0.0, 60.0, 130.0][k], "b": [60.0, 130.0, 200.0][k], "at": [25.0, 100.0, 170.0][k], "secs": 82.0}
SONG = b"ID3 a middle piece of ours"; SHA = hashlib.sha256(SONG).hexdigest()


@pytest.fixture
def shelf(monkeypatch, tmp_path, setting):
    """Earlier films of ours on the books, the oldest first, each with its music; their archives are fakes."""
    setting("MUSIC_AGAIN_ON", "TRUE"); films, got = [], []
    def add(fid, kind="LOVE", p=None, pieces=None):
        films.append({"id": fid, "begun": f"2027-01-{len(films) + 1:02d}", "music": {"kind": kind, "paper": p or paper(), "pieces": pieces or [{"k": k, "file": f"music_{k + 1}.mp3", "a": order(k)["a"], "b": order(k)["b"], "at": order(k)["at"], "sha": SHA if k == 1 and fid == "OLD" else f"{fid}{k}"} for k in range(3)]}})
    monkeypatch.setattr(CF, "papers", lambda: [({"ts": ""}, d) for d in films]); monkeypatch.setattr(CF, "_keep", lambda p, *a: None)
    def back(p, wd, only=""): got.append(p["id"]); open(os.path.join(wd, "music_2.mp3"), "wb").write(SONG); return {}
    monkeypatch.setattr(SF, "_back", back)
    def ask(k=1, kind="LOVE", pap=None): p = {"id": "NEW", "music": {"kind": kind, "paper": pap or paper(), "pieces": []}}; return MM._borrow(p, k, order(k), str(tmp_path)), p
    return type("S", (), {"add": staticmethod(add), "ask": staticmethod(ask), "films": films, "got": got, "wd": tmp_path})

def fill(s, **k):
    s.add("OLD", **k)
    for n in range(3): s.add(f"F{n}", kind="DANGER")


def test_the_middle_piece_of_an_older_film_of_the_same_feeling_plays_again_and_nothing_is_bought(shelf):
    fill(shelf); ok, p = shelf.ask(); assert ok and p["music"]["pieces"] == [{"k": 1, "file": "music_2.mp3", "a": 60.0, "b": 130.0, "at": 100.0, "sha": SHA, "from": "OLD"}] and (shelf.wd / "music_2.mp3").read_bytes() == SONG

def test_never_the_opening_and_never_the_greatest_moment_of_either_film(shelf):
    fill(shelf); assert not shelf.ask(0)[0] and not shelf.ask(2)[0] and not shelf.ask(1, pap=paper(great=100.0))[0] and not shelf.got
    shelf.films[0]["music"]["paper"] = paper(great=100.0); assert not shelf.ask()[0]

@pytest.mark.parametrize("new", [paper("angry and driving"), paper(full="full"), paper(tools=["taiko", "brass", "snare", "horn"])])
def test_another_feeling_another_weight_or_other_instruments_get_their_own_piece(shelf, new): fill(shelf); assert not shelf.ask(pap=new)[0]

def test_another_kind_of_story_and_a_film_that_names_no_kind_get_their_own_piece(shelf): fill(shelf); assert not shelf.ask(kind="DANGER")[0] and not shelf.ask(kind="")[0]

def test_never_two_films_in_a_row_never_from_the_last_three_and_no_piece_a_third_time(shelf):
    shelf.add("OLD"); shelf.add("F0", kind="DANGER"); shelf.add("F1", kind="DANGER"); assert not shelf.ask()[0]      # it still rests
    shelf.add("F2", kind="DANGER"); assert shelf.ask()[0]
    shelf.films[-1]["music"]["pieces"][1]["from"] = "X"; assert not shelf.ask()[0]      # the film before this one had one
    shelf.add("F3", kind="DANGER"); assert shelf.ask()[0]; shelf.films[1]["music"]["pieces"][1].update({"from": "OLD", "sha": SHA}); assert not shelf.ask()[0]      # played twice

def test_a_film_that_was_given_up_is_no_rest_for_a_piece(shelf, monkeypatch):
    fill(shelf); real = CF.papers(); monkeypatch.setattr(CF, "papers", lambda: [(dict(r, short_id="none: given up" if d["id"] == lost[0] else "made"), d) for r, d in real]); lost = [""]; assert shelf.ask()[0]; lost[0] = "F1"; assert not shelf.ask()[0]

def test_a_piece_that_cannot_be_fetched_or_is_another_file_is_made_new(shelf, monkeypatch):
    fill(shelf); shelf.films[0]["music"]["pieces"][1]["sha"] = "other"; assert not shelf.ask()[0]
    monkeypatch.setattr(SF, "_back", lambda *a: (_ for _ in ()).throw(OSError("no Drive"))); assert not shelf.ask()[0]

def test_a_film_never_plays_the_same_piece_twice_and_the_cell_switches_it_off(shelf, setting):
    fill(shelf); _ok, p = shelf.ask(); assert not MM._borrow(p, 1, order(1), str(shelf.wd)); setting("MUSIC_AGAIN_ON", "FALSE"); assert not shelf.ask()[0]

from tests.test_k38_music import film      # noqa: E402,F401
def test_in_a_whole_film_the_borrowed_piece_is_laid_and_one_order_less_goes_out(film, monkeypatch, tmp_path, setting):      # noqa: F811
    from tests.test_k38_music import tune
    setting("MUSIC_AGAIN_ON", "TRUE"); song = tune(118.0, seed=9)
    def borrow(p, k, o, wd):
        if k != 1: return False
        open(os.path.join(wd, "music_2.mp3"), "wb").write(song); p["music"]["pieces"].append({"k": 1, "file": "music_2.mp3", "a": o["a"], "b": o["b"], "at": o["at"], "sha": "s", "from": "OLD"}); return True
    monkeypatch.setattr(MM, "_borrow", borrow); got = film.ready(); assert len(film.lyria) == 2 and [x["k"] for x in got] == [0, 1, 2] and film.p["music"]["kind"] == "LOVE" and film.p["music"]["usd"] == pytest.approx(0.2) and MM.LAID
