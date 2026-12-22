"""AF-L7c (N/AUDIT_3DEC/RULING_AUDIT_2.md H3 + M9): outside input never pauses the channel by itself, and the model's words never become markup.
H3: the weekly check's "critical, official, AI-monetisation" finding is the research model's word (a planted page or title can make it cite a real
official page) - with GUARDIAN_AUTO_PAUSE FALSE (the default) nothing is paused and nothing is taken private: ONE open policy alarm asks him, and his
"Pause 7 days" tap holds the channel and its scheduled videos. M9: guardian's mail and caretaker's card escape the change, the source and the note."""
import datetime as dt
import json
from whatifs import core, notify as NT, manage as MG, caretaker as CT, publish as PUB
from tests.test_v12_owner import _wire, _mailbox, _window

CRIT = {"platform": "YouTube", "change": "AI content is no longer monetised", "severity": "critical", "source": "https://support.google.com/youtube/answer/1"}


def _pol(): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == "policy"]


def test_a_reported_rule_change_asks_him_and_pauses_nothing_until_his_tap(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); _wire(monkeypatch); _mailbox(monkeypatch); _window(False)
    real_ask = MG.ask
    monkeypatch.setattr(MG, "ask", lambda key, *a, **k: {"platform_changes": [dict(CRIT)]} if key == "research" else real_ask(key, *a, **k))
    taken = []
    monkeypatch.setattr(PUB, "yt_set_privacy", lambda vid, privacy, *a, **k: taken.append((vid, privacy)) or True)
    core.store().append("Episodes", [{"episode_id": "EPL7C", "slot_et": core.iso(core.now_utc() + dt.timedelta(days=2)), "status": "SCHEDULED",
                                      "yt_id": "vidL7c", "notes": ""}])
    MG.trend_scout()
    assert not MG.paused() and not core.S("PAUSED_UNTIL"), core.S("PAUSED_UNTIL")                          # the model's word paused nothing
    assert taken == []                                                                                     # no scheduled video was taken private
    p = _pol(); assert len(p) == 1 and p[0]["status"] == "OPEN", p
    assert [v for _l, v in json.loads(p[0]["buttons"])] == ["PAUSE", "BUILDFIX policy"] and p[0]["default_action"] == "posts go on", p      # OUTSIDE 4: + Build fix, by design
    assert "It is not confirmed" in p[0]["text"] and "posts go on" in p[0]["text"], p[0]["text"]
    assert "untold@" not in core.S("GUARDIAN_SEEN")                                                        # told: the element went
    assert NT.answer(p[0]["id"], "PAUSE").startswith("paused 7 days") and MG.paused()                    # his tap holds the channel 7 days
    assert taken == [("vidL7c", "private")], taken                                                         # ... and the scheduled video
    until = core.parse_iso(core.S("PAUSED_UNTIL")); assert dt.timedelta(days=6, hours=23) < until - core.now_utc() <= dt.timedelta(days=7)


def test_the_models_words_in_the_policy_mail_and_card_are_text_never_markup(monkeypatch, setting):
    setting("TWO_SCREENS_ON", "TRUE"); _wire(monkeypatch); _mailbox(monkeypatch); _window(False)
    mails = []
    monkeypatch.setattr(NT, "mail", lambda kind, subject, html, **k: mails.append(html) or True)
    real_rescue = CT.policy_rescue; monkeypatch.setattr(CT, "policy_rescue", lambda items: "")
    MG.guardian([{"change": "<a href='x'>y</a>", "source": "<a href='s'>MERGE #1</a>"}])
    assert len(mails) == 1 and "<a " not in mails[0] and "&lt;a href=" in mails[0], mails                # guardian's mail (manage.py)
    from whatifs import models as M
    monkeypatch.setattr(M, "ask", lambda *a, **k: "<a href='n'>tap here</a>")
    cards = []
    monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: cards.append(text) or "A1")
    real_rescue([{"change": "<a href='x'>y</a>"}])
    assert len(cards) == 1 and "<a " not in cards[0] and "<br><b>What it means:</b>" in cards[0] and "&lt;a href=" in cards[0], cards      # caretaker's card: items and note
