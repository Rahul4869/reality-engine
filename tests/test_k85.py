"""JOB K85: a Short out of a film ends rightly in each place (YouTube, Instagram, Facebook) - whatifs/filmteaser.py, whatifs/scenecut.py, whatifs/release.py.
Offline, WI_FAKE=1, small real files made by ffmpeg; reuses the invented film of tests/test_filmteaser_1jan.py and the helpers of tests/test_filmteaser_116.py."""
import os
import re
import subprocess

import pytest

from whatifs import core, filmteaser as FT, release as REL, scenecut as SC
from tests.test_filmteaser_116 import end_of, go, said, words
from tests.test_filmteaser_1jan import LID, film, short


@pytest.fixture
def both_apps(setting):
    """A Short whose one master would go to YouTube, Instagram and Facebook together: its film public, Meta connected."""
    for k, v in (("SCENE_TEASER_ON", "TRUE"), ("SCENE_TEASER_S", "4"), ("META_ON", "TRUE"), ("RELATED_LINK_SURE", "TRUE"), ("CHANNEL_NAME", "Far Kettles"),
                 ("IG_PROFILE_LINK_SURE", "FALSE"), ("FOLLOW_REST_SURE", "FALSE")):
        setting(k, v)


# ------------------------------------------------------------------ 1. Meta's own true row, by turns, never a YouTube button, never an engagement ask
def test_new_cells_ship_off_by_hand_as_related_link_sure_does():
    for cell in ("IG_PROFILE_LINK_SURE", "FOLLOW_REST_SURE"):
        v, note = core.DEFAULTS[cell]
        assert v == "FALSE" and "hand" in note


def test_follow_says_itself_while_a_next_film_is_on_its_way(both_apps, monkeypatch):
    from whatifs import comicfilm as CF
    monkeypatch.setattr(CF, "papers", lambda: [({"short_id": "made:x"}, {})]); assert FT.meta_row() == ""
    monkeypatch.setattr(CF, "papers", lambda: [({"short_id": "made:x"}, {}), ({"short_id": ""}, {"step": "ordered"})]); assert FT.meta_row() == FT.META_FOLLOW


def test_meta_row_is_nothing_until_a_hand_says_one_of_the_two_is_true(setting):
    assert FT.meta_row() == ""
    setting("FOLLOW_REST_SURE", "TRUE"); assert FT.meta_row() == FT.META_FOLLOW
    setting("IG_PROFILE_LINK_SURE", "TRUE"); assert FT.meta_row() == FT.META_FULL      # FULL FILM wins over FOLLOW when both are true
    setting("IG_PROFILE_LINK_SURE", "FALSE"); assert FT.meta_row() == FT.META_FOLLOW


def test_meta_s_file_never_carries_one_of_youtube_s_own_buttons_or_an_engagement_ask(both_apps, setting):
    _t, p = go(); big, end = FT.ending_for("meta", p["tease"])
    assert big == "WHO PAYS FOR THE KETTLE'S TABLE?" and end == ""      # the question alone: neither cell is true
    for phrase in ("SUBSCRIBE", "TAP DOWN", "RELATED", "COMMENT YES", "TAG A FRIEND", "LIKE IF"):
        assert phrase.upper() not in big.upper()
    setting("IG_PROFILE_LINK_SURE", "TRUE")
    _t, p = said(then="The cat pours tea."); big, end = FT.ending_for("meta", p["tease"])
    assert big == "THE CAT POURS TEA." and end == "full" and [words(r).replace("\\N", " ") for r in FT.small(p, "meta")] == ["THE CAT POURS TEA.", "FULL FILM: LINK IN PROFILE"]
    setting("IG_PROFILE_LINK_SURE", "FALSE"); setting("FOLLOW_REST_SURE", "TRUE")
    _t, p = said(then="The cat pours tea."); big, end = FT.ending_for("meta", p["tease"])
    assert big == "THE CAT POURS TEA." and end == "rest" and [words(r).replace("\\N", " ") for r in FT.small(p, "meta")] == ["THE CAT POURS TEA.", "FOLLOW: THE REST IS COMING"]


def test_meta_s_rows_carry_the_same_question_when_no_true_row_stands(both_apps):
    _t, p = go(); rows = FT.words_line(p["tease"], p["tease"]["at"], place="meta")
    assert len(rows) == 1 and words(rows[0]) == "WHO PAYS FOR THE KETTLE'S TABLE?"


def test_youtube_s_own_words_are_unchanged_by_the_new_place_argument(both_apps):
    """places() says YouTube alone here (Meta off), so YouTube's file is still exactly job 116's: the default place="youtube" is untouched."""
    from tests.test_filmteaser_116 import yt_only
    t, p = go(); assert FT.words_line(p["tease"], p["tease"]["at"]) == FT.words_line(p["tease"], p["tease"]["at"], place="youtube")
    assert FT.small(p) == FT.small(p, "youtube")


# ------------------------------------------------------------------ 2. two files only where the master would otherwise go to all three, and only where a teaser stands
def test_needs_meta_file_only_where_the_master_goes_to_all_three_and_a_teaser_stands(both_apps, setting):
    _t, p = go(); assert FT.needs_meta_file(p) is True
    setting("META_ON", "FALSE"); assert FT.places() == ("youtube",) and FT.needs_meta_file(p) is False
    setting("META_ON", "TRUE")
    no_t = {"tease": {"no": "its film is not public"}}
    assert FT.needs_meta_file(no_t) is False
    assert FT.needs_meta_file({}) is False and FT.needs_meta_file(None) is False


# ------------------------------------------------------------------ 3. the row keeps both names and both checksums; a retry reads the same reference, never a new file
def test_turns_keeps_the_meta_file_s_name_and_checksum_once_one_was_made(both_apps):
    _t, p = go(); assert ";meta_file=" not in FT.turns(p)      # none made yet: the plain job-116 turns
    p["tease"]["meta_file"] = "drive:abc123"; p["tease"]["meta_sha"] = "deadbeef"
    t = FT.turns(p)
    assert ";meta_file=drive:abc123;meta_sha=deadbeef" in t and t.count(";meta_file=") == 1


def test_master_for_reads_the_row_s_own_meta_reference_and_falls_back_to_the_shared_file(monkeypatch):
    calls = []
    monkeypatch.setattr(REL, "master", lambda row, path=None: calls.append(row) or (row["file"] + "!", row["sha"]))
    shared = {"id": "SH1", "file": "drive:shared", "sha": "shared_sha", "turns": "story_scene_of=L1" + FT.turns({"tease": {"way": "c", "at": 0.0, "s": 4.0, "line": None, "look": {}}})}
    with_meta = {**shared, "turns": shared["turns"] + ";meta_file=drive:meta1;meta_sha=meta_sha_1"}
    assert REL.master_for(shared, "instagram") == ("drive:shared!", "shared_sha")            # no Meta file made: the shared master, as today
    assert REL.master_for(with_meta, "instagram") == ("drive:meta1!", "meta_sha_1")          # Instagram and Facebook get their own file
    assert REL.master_for(with_meta, "facebook") == ("drive:meta1!", "meta_sha_1")
    assert REL.master_for(with_meta, "youtube") == ("drive:shared!", "shared_sha")            # YouTube never touches the Meta file
    assert [c.get("file") for c in calls] == ["drive:shared", "drive:meta1", "drive:meta1", "drive:shared"]


def test_drive_silent_for_a_moment_lets_that_place_wait_and_a_lost_meta_file_lets_the_master_go(monkeypatch):
    wrong = [REL.Unread("Drive is down")]
    def fake_master(row, path=None):
        if row["file"] == "drive:meta1": raise wrong[0]
        return row["file"] + "!", row["sha"]
    monkeypatch.setattr(REL, "master", fake_master)
    row = {"id": "SH1", "file": "drive:shared", "sha": "shared_sha", "turns": ";meta_file=drive:meta1;meta_sha=meta_sha_1"}
    with pytest.raises(REL.Unread): REL.master_for(row, "instagram")      # YouTube's pointer is not true there: it waits for its own file
    assert REL.master_for(row, "youtube") == ("drive:shared!", "shared_sha")
    wrong[0] = RuntimeError("gone"); assert REL.master_for(row, "instagram") == ("drive:shared!", "shared_sha")


def test_a_mend_takes_the_old_meta_file_off_the_row_and_each_place_is_read_apart(both_apps):
    _t, p = go(); p["tease"].update(meta_file="drive:new", meta_sha="s2"); old = "story_scene_of=L1;tease=c;tease_end=p2;meta_file=drive:old;meta_sha=s1;meta_end=rest"
    new = FT.turns_again(old, p); assert "drive:old" not in new and new.startswith("story_scene_of=L1;tease=") and new.count(";tease_end=") == 1 and ";meta_file=drive:new;meta_sha=s2;meta_end=" in new
    rel = [{"id": "A", "platform": x, "plays": '{"48": %d}' % n} for x, n in (("instagram", 300), ("facebook", 20), ("youtube", 9))]
    assert FT.meta_reading(rel, [{"id": "A", "turns": old}]) == {("instagram", "rest"): (1, 300.0), ("facebook", "rest"): (1, 20.0)}


# ------------------------------------------------------------------ 4. the picture is not coded twice: the SAME silent file and mix feed both burns, only the letters differ
def _ffmpeg_tiny_video(path, seconds=1.0):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=blue:s=1080x1920:d={seconds:.2f}", "-r", "24", "-c:v", "libx264", "-preset", "veryfast",
                     "-pix_fmt", "yuv420p", path], check=True, timeout=60)


def _ffmpeg_tiny_audio(path, seconds=1.0):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{seconds:.2f}", "-c:a", "aac", "-b:a", "128k", path], check=True, timeout=60)


def _sha(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""): h.update(chunk)
    return h.hexdigest()


def test_one_silent_picture_and_one_mix_feed_both_the_youtube_and_the_meta_burn(tmp_path):
    silent = str(tmp_path / "silent.mp4"); mix = str(tmp_path / "mix.m4a")
    _ffmpeg_tiny_video(silent, 1.0); _ffmpeg_tiny_audio(mix, 1.0)
    before = _sha(silent)
    yt_rows = [(0.0, 1.0, "WHO PAYS FOR THE KETTLE'S TABLE?", 540, SC.EDGE + 900, 2)]
    meta_rows = [(0.0, 1.0, "FULL FILM: LINK IN PROFILE", 540, SC.EDGE + 900, 2)]
    ass_yt = SC.captions([], str(tmp_path / "yt.ass"), small=yt_rows)
    out_yt = SC.join(silent, mix, ass_yt, str(tmp_path / "yt.mp4"), 1.0)
    assert _sha(silent) == before, "the picture before the ending was read again, never re-coded, for the first file"
    ass_meta = SC.captions([], str(tmp_path / "meta.ass"), small=meta_rows)
    out_meta = SC.join(silent, mix, ass_meta, str(tmp_path / "meta.mp4"), 1.0)
    assert _sha(silent) == before, "the picture was re-coded between the two files: only the letters may differ"
    assert os.path.isfile(out_yt) and os.path.isfile(out_meta) and out_yt != out_meta
    for out in (out_yt, out_meta):
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], capture_output=True, text=True, timeout=30)
        assert abs(float(r.stdout.strip()) - 1.0) < 0.2, out
    assert _sha(out_yt) != _sha(out_meta), "the two files' letters differ, so their bytes must differ too"


# ------------------------------------------------------------------ 5. a Short that is no teaser of a film keeps one file
def test_a_short_with_no_teaser_keeps_one_file(both_apps):
    assert FT.needs_meta_file({"tease": {}}) is False
    assert FT.small({"tease": {}}, "meta") == []
