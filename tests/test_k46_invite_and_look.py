"""K46c: under every long film exactly one place asks for the viewer's own what-if, and the making-of is looked at before anybody sees it. See docs/CURRENT/SYSTEM.md."""
import os

import pytest

from whatifs import comicfilm as CF, core, ladder as LAD, models as M, setfilm as SF, spinoff as SPO
from tests.test_comment_turns_31dec import NOW, long, said      # noqa: F401 (said is a fixture)
from tests.test_k47_makingof import NOW as MADE_AT, a_film, house, three, uploads      # noqa: F401 (house is a fixture)

WORDS = "What if one wish starts it.\nA windmill turns by itself.\n\n0:00 The hill\n1:00 The wheel\n\n#whatif #story"


def _under(fid, desc=WORDS): return CF._words({"id": fid, "ts": core.iso(NOW)}, {"id": fid, "desc": desc, "tags": []})[0]


def _places(desc, comment): return desc.count(LAD.WISH_ASK) + comment.count(LAD.WISH_ASK)


def test_three_films_in_a_row_each_ask_for_the_viewers_own_what_if_in_exactly_one_place(said):
    under = {}
    for k, ago in enumerate((30, 20, 10)):
        fid = f"F{k}"; long(fid, ago); under[fid] = _under(fid)      # its words are made at the upload, its comment later
        assert LAD.own_comment(NOW) == 1 and _places(under[fid], said[-1][1]) == 1, (fid, under[fid], said[-1][1])
    assert [LAD.WISH_ASK in d for d in under.values()] == [True, True, False]
    for desc in (under["F0"], under["F1"]):
        lines = desc.split("\n"); at = lines.index(LAD.WISH_ASK)
        assert at >= 2 and at >= len(lines) - 4 and lines[-1] == "#whatif #story" and "1:00 The wheel" in lines[:at]      # near the end, before the search words
    assert _under("F0") == under["F0"] and _under("F0", under["F0"]) == under["F0"]      # made again: the same, never twice


def test_the_comment_keeps_its_turn_when_three_films_go_up_before_any_is_asked_under(said):
    under = {}
    for k, ago in enumerate((30, 20, 10)): long(f"F{k}", ago); under[f"F{k}"] = _under(f"F{k}")
    assert LAD.own_comment(NOW) == 3
    by = {v.removeprefix("yt"): t for v, t in said}
    assert [_places(under[f], by[f]) for f in under] == [1, 1, 1], by


@pytest.mark.parametrize("cell", ["SHORT_OWN_COMMENT_ON", "COMMENT_TURNS_ON"])
def test_where_no_comment_will_ask_for_it_the_words_under_the_film_do(setting, cell):
    setting("SHORT_OWN_COMMENT_ON", "TRUE"); setting(cell, "FALSE")
    for k in range(3): long(f"F{k}", 30 - 10 * k); assert _under(f"F{k}").count(LAD.WISH_ASK) == 1


def test_a_one_line_text_never_has_it_in_its_first_two_lines(setting):
    long("F0"); desc = _under("F0", "Only one line.")
    assert desc.split("\n")[:3] == ["Only one line.", "", LAD.WISH_ASK]


def test_a_set_film_carries_it_too(tmp_path, monkeypatch, setting):
    fid = a_film(tmp_path, "SC07"); got = []
    monkeypatch.setattr(SPO, "_publish_long", lambda path, title, desc, ep, **k: got.append(desc) or {"status": "POSTED", "yt_id": "v"})
    row = next(r for r in core.store().rows("Specials") if r["id"] == fid)
    core.store().update("Specials", "id", fid, {"status": "PASSED", "yt_id": ""}); SF.send(dict(row, status="PASSED", yt_id=""), MADE_AT)
    assert got and got[0].count(LAD.WISH_ASK) == 1 and got[0].split("\n").index(LAD.WISH_ASK) >= 2


# ------------------------------------------------------------------ the making-of is looked at
def _eye(monkeypatch, *answers):
    seen, left = [], list(answers)
    def ask_vision(system, prompt, images, episode=None, roles=None, think=None, room=None):
        seen.append((prompt, len(images))); return left.pop(0) if left else None
    monkeypatch.setattr(M, "ask_vision", ask_vision); return seen


@pytest.fixture
def filmed(house, monkeypatch, tmp_path):
    """The making-of built for real from a film without people to speak of: the drawing is stood in by a short picture track whose parts are the real ones' names."""
    from whatifs import makingof as MK
    built = []
    def build(mid, got, wd, without=()):
        r, _m = MK.pick(got, wd); built.append(tuple(without))
        parts = [[n, 9.0] for n in ("open", "idea", "story", "people", "plan", "paint", "move", "best") if n not in without]
        path = os.path.join(wd, f"{mid}.mp4")
        import subprocess
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=5", "-f", "lavfi", "-i", "sine=f=330:sample_rate=48000", "-t", f"{sum(s for _n, s in parts):.0f}",
                        "-af", "loudnorm=I=-14", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", path], check=True)
        cover = os.path.join(wd, "cover.jpg")
        from tests.test_k47_makingof import scene_picture
        scene_picture(cover, size=(640, 360))
        return {"path": path, "cover": cover, "title": f"How we made {r['title']}", "seconds": sum(s for _n, s in parts),
                "note": {"film": r["id"], "said": ["We use AI tools."], "ours": ["Nora"], "desc": "d", "captions": [[0, 1, "We use AI tools."]], "words": 4, "parts": parts, "inr_most": 1.0}}
    monkeypatch.setattr(MK, "build", build); three(tmp_path)
    return house, built


def test_a_clean_making_of_is_seen_and_goes_up(filmed, monkeypatch):
    from whatifs import makingof as MK
    up, built = filmed; seen = _eye(monkeypatch, {"ok": True})
    got = MK.run(MADE_AT); assert got["ok"] and len(uploads(up)) == 1 and built == [()] and len(seen) == 1, (got, seen)
    prompt, pictures = seen[0]
    assert pictures == 17 and all(w in prompt for w in ("broken", "ugly", "unreadable", "cut off", "a tool", "a price", "a name", "a prompt", "a screen of the program", "Nora", "paint", "cover"))      # two of each of 8 parts, and the cover


def test_a_bad_part_is_left_out_once_and_the_film_is_looked_at_again(filmed, monkeypatch):
    from whatifs import makingof as MK
    up, built = filmed; seen = _eye(monkeypatch, {"ok": False, "part": "plan", "why": "a screen of the program"}, {"ok": True})
    got = MK.run(MADE_AT); assert got["ok"] and built == [(), ("plan",)] and len(seen) == 2 and len(uploads(up)) == 1, got
    assert seen[1][1] == 15 and "plan" not in [p for p, _s in MK._note(MK.rows()[0])["parts"]]


@pytest.mark.parametrize("named", ["The rough plan", "PLAN", 9])
def test_the_part_may_be_named_by_the_words_on_the_screen_or_by_a_pictures_number(filmed, monkeypatch, named):
    from whatifs import makingof as MK
    _up, built = filmed; _eye(monkeypatch, {"ok": False, "part": named}, {"ok": True})
    assert MK.run(MADE_AT)["ok"] and built == [(), ("plan",)]


def test_a_bad_cover_is_left_out(filmed, monkeypatch):
    from whatifs import makingof as MK
    up, _built = filmed; seen = _eye(monkeypatch, {"ok": False, "part": "cover", "why": "cut off"}, {"ok": True})
    assert MK.run(MADE_AT)["ok"] and seen[1][1] == 16 and len(uploads(up)) == 1 and not [u for u in up if "yt_thumbnail" in u]


@pytest.mark.parametrize("answers", [({"ok": False, "part": "plan", "why": "ugly"}, {"ok": False, "part": "move", "why": "ugly"}), ({"ok": False, "why": "it is all ugly"},), (None,), ({"fine": "yes"},), ({"ok": "yes"},),
                                     ({"ok": False, "part": "plan"}, None)])
def test_twice_bad_no_part_named_or_no_answer_stays_private_and_waits_for_the_next_film(filmed, monkeypatch, tmp_path, answers):
    from whatifs import makingof as MK
    up, _built = filmed; seen = _eye(monkeypatch, *answers)
    got = MK.run(MADE_AT); assert got["ok"] is False and got["waits"] and not uploads(up) and MK.rows()[0]["status"] == "WAITS" and len(seen) == len(answers), got
    assert MK.run(MADE_AT)["ok"] is False and len(seen) == len(answers)      # not tried every hour
    a_film(tmp_path, "SC04", views=1); assert MK.due(MADE_AT) == "make"


def test_with_no_money_for_the_look_it_waits_and_nothing_is_asked(filmed, monkeypatch):
    from whatifs import governor as G, makingof as MK
    up, _built = filmed; seen = _eye(monkeypatch, {"ok": True}); asked = []
    monkeypatch.setattr(G, "extras_allowed", lambda inr, kind="extra", ref=None, **k: asked.append(inr) or (False, "growth allowance used"))
    got = MK.run(MADE_AT); assert not seen and not uploads(up) and "money" in got["waits"] and asked and 0 < asked[0] < 60


def test_the_look_is_given_the_real_frames_of_the_film(filmed, monkeypatch):
    import base64, io
    from PIL import Image
    from whatifs import makingof as MK
    sizes = []
    monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, **k: sizes.extend(Image.open(io.BytesIO(base64.b64decode(b))).size for _m, b in images) or {"ok": True})
    assert MK.run(MADE_AT)["ok"] and sizes[0] == (768, 432) and max(max(s) for s in sizes) == 768      # as small as a Short's copies (shorts2.STILLS_LOOK_SIDE)
