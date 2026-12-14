"""DUET 20 finding 8: the stall alarm reads "made" and its key from the stamp only a made video writes - `uploaded_at` (the upload is its one
writer) - never from `updated`, which the packaging check, the swap judge and recover_stuck rewrite on an old LIVE row with no new video. Such a
rewrite neither closes the open stall alarm ("a long video is in the making again", false) nor opens a second alarm for the same stall days later.
A video really made (uploaded) closes it as before. Fake mode."""
import datetime as dt
import inspect
from whatifs import core
from whatifs.org import memos as M

Z = "%Y-%m-%dT%H:%M:%SZ"


def _stall_rows(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "pipeline_stop"]
def _open(): return [r for r in _stall_rows() if r.get("status") in ("OPEN", "QUEUED")]


def _old(setting):
    setting("TWO_SCREENS_ON", "TRUE")
    st = core.store(); now = core.now_utc(); old = (now - dt.timedelta(days=12)).strftime(Z)
    st.append("Episodes", [{"episode_id": "EPOLD", "status": "LIVE", "yt_id": "y1", "slot_et": old, "updated": old, "uploaded_at": old}])
    assert M.stall(st, now) and len(_open()) == 1
    return st, now, old


def test_a_rewritten_updated_stamp_neither_closes_the_alarm_nor_opens_a_second(setting):
    st, now, old = _old(setting)
    key = _stall_rows()[0]["dedupe_key"]; assert key == M.STALL_KEY + old, key                 # the stall's own start: the old video's upload
    st.update("Episodes", "episode_id", "EPOLD", {"updated": core.iso(now + dt.timedelta(hours=1))})      # the packaging check stamps the old LIVE row
    assert M.stall(st, now + dt.timedelta(hours=2)) == "" and len(_open()) == 1, _stall_rows()   # still open: nothing is in the making
    assert M.stall(st, now + dt.timedelta(days=9)) == "" and len(_stall_rows()) == 1, _stall_rows()      # the same stall: no second alarm


def test_a_video_really_made_closes_it(setting):
    st, now, old = _old(setting)
    t = now + dt.timedelta(days=1)
    st.append("Episodes", [{"episode_id": "EPNEW", "status": "AWAITING_APPROVAL", "yt_id": "y2", "slot_et": t.strftime(Z), "updated": t.strftime(Z), "uploaded_at": t.strftime(Z)}])
    assert M.stall(st, t + dt.timedelta(hours=1)) == "" and _open() == []


def test_the_upload_is_the_one_writer_of_the_stamp():
    import pathlib, re
    root = pathlib.Path(__file__).resolve().parent.parent / "whatifs"
    writers = [str(p.relative_to(root)) for p in root.rglob("*.py") if re.search(r'"uploaded_at":\s*iso\(', p.read_text(encoding="utf-8"))]
    assert writers == ["episode.py"], writers
    assert '"status": "UPLOADED", "uploaded_at": iso()' in inspect.getsource(__import__("whatifs.episode", fromlist=["x"]))
