"""Job 26 T19 (F59, F60): two things the long video said that were not true - the hold mail's "New videos wait until you decide" (production
waits only with HOLD_BLOCK_AFTER at 1), and a one-click fix that passed its thumbnail unchecked. Fake mode."""
import inspect
from whatifs import episode as EP, core, checkpoint as CK, notify as NT


def test_the_hold_mail_says_when_new_videos_wait(setting, monkeypatch, tmp_path):
    setting("HOLD_BLOCK_AFTER", "2")
    sent = []
    monkeypatch.setattr(NT, "mail", lambda kind, subject, html="", **k: sent.append(html))
    monkeypatch.setattr(CK, "save", lambda *a, **k: None)
    core.store().append("Episodes", [{"episode_id": "EPT19", "status": "QC", "notes": ""}])
    chk = {"ok": False, "problems": [{"code": "black", "detail": "no_long_black: 3.1s"}]}
    EP._hold(core.store(), "EPT19", str(tmp_path), chk, [], False)
    html = sent[-1]
    assert "New videos wait until you decide" not in html, html
    assert "New videos go ahead meanwhile." in html, html                          # MOVED (desk P2, 22 Dec): held videos never stop the next one


def test_the_one_click_fix_checks_the_thumbnail_again():
    src = inspect.getsource(EP._finish)
    assert '"thumb_ok": okt,' in src and "okt or have_art" not in src                     # the check's own answer, never "his fix had art"
