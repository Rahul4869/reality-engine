"""The open rows, row 18 (23 Dec 2026): the public privacy page says what the code really does with other people's public words and numbers. Offline."""
import os, re

from whatifs import core, observatory as OBS, smallwatch as SW

PAGE = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "PRIVACY.md"), encoding="utf-8").read()


def test_the_page_no_longer_says_that_nothing_about_others_is_kept():
    for untrue in ("No data about other people is stored", "stores nothing about anyone except its owner", "no other person's data to delete"): assert untrue not in PAGE


def test_the_30_days_it_promises_are_the_codes_own():
    assert "deleted within 30 days" in PAGE and SW.PURGE_AT <= 30 and OBS.PURGE_AT <= OBS.PURGE_DAYS == 30


def test_what_is_kept_longer_is_said_and_the_tabs_that_keep_it_exist():
    assert {"author", "text"} <= set(core.TABS["Comment_Queue"]) & set(core.TABS["Viewer_Questions"]) and "under the owner's own videos" in PAGE and "weekly backups" in PAGE and "short fixed list" in PAGE


def test_the_page_names_nobody():
    assert "@" not in PAGE and not re.search(r"https?://", PAGE)
