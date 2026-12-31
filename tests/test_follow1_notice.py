"""NO NOTICE TO THE SUBSCRIBERS OF A SMALL CHANNEL (FOLLOW1 row 4, 23 Dec 2026): videos.insert gets notifySubscribers=false for a Short while the channel has under NOTIFY_FROM_SUBS subscribers. Fake mode, no keys."""
import datetime as dt
import pytest
from whatifs import core, publish as PUB
from tests import duet_outage_kit as K

NO = "&notifySubscribers=false"; SESSION = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&upload_id=XYZ"

@pytest.fixture
def sent(monkeypatch, tmp_path):
    """The addresses the upload is started at, on the real path against a planted network."""
    K.real(monkeypatch, PUB); monkeypatch.setattr(PUB, "gheaders", lambda: {"Authorization": "x"}); core.set_setting("HD_GATE_ON", "FALSE"); f = tmp_path / "m.mp4"; f.write_bytes(b"\x00" * 4096); urls = []
    def answer(method, url, kw):
        if method == "POST": urls.append(url); return K.Resp(200, {}, {"Location": SESSION})
        return K.Resp(200, {"id": "VID1"})
    K.install(monkeypatch, answer); K.waits(monkeypatch)
    def up(short): urls.clear(); PUB.yt_upload(str(f), "What if the tide stopped", "d", ["t"], verify=False, ledger=False, short=short); return urls[0]
    return up

def subs(n, days=0): core.store().append("Scoreboard", [{"date": (core.now_utc() - dt.timedelta(days=days)).date().isoformat(), "subs": n}])

def test_a_short_of_a_small_channel_goes_out_without_a_notice_a_long_video_with_one(sent):
    subs(140, 2); subs(99); assert core.DEFAULTS["NOTIFY_FROM_SUBS"][0] == "100" and sent(True).endswith(NO) and NO not in sent(False)

@pytest.mark.parametrize("rows", [[], [("", 0)], [(100, 0)], [(2500, 0)], [("many", 0)], [(12, 30)]])
def test_from_a_hundred_on_and_when_the_number_was_not_read_youtubes_own_default_stands(sent, rows):
    for n, days in rows: subs(n, days)
    assert "notifySubscribers" not in sent(True)

def test_the_newest_number_that_was_read_counts_and_the_cell_moves_the_line(sent, setting):
    subs(12, 1); subs("", 0); assert sent(True).endswith(NO); setting("NOTIFY_FROM_SUBS", "0"); assert NO not in sent(True)

def test_a_tab_that_cannot_be_read_stops_no_upload(sent, monkeypatch):
    st = core.store(); real = st.rows; monkeypatch.setattr(st, "rows", lambda t, *a, **k: real(t, *a, **k) if t != "Scoreboard" else (_ for _ in ()).throw(RuntimeError("away"))); assert "notifySubscribers" not in sent(True)

def test_a_second_start_of_the_same_upload_says_the_same(monkeypatch, tmp_path):
    src = open("whatifs/publish.py", encoding="utf-8").read(); assert src.count('videos?uploadType=resumable&part=" + yt_parts(body)') == src.count('videos?uploadType=resumable&part=" + yt_parts(body) + quiet') == 4
