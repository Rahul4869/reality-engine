"""JOB 77 part 2: the key that only sends mail (G_REFRESH_MAIL) stays alive: one harmless refresh a week from caretaker's own run, kept by its day in one cell, one card when Google refuses it. Offline: Google is a stand-in."""
import datetime as dt, json
import pytest
from whatifs import caretaker as CT, core, notify as NT

KEY = "mail-key-value-9f3a"


class _Google:
    """Google's token address as a stand-in: the forms it got, and the answer it gives."""
    def __init__(self, status=200, body=None): self.status, self.body, self.forms = status, body or {"access_" + core.TK: "fresh-access-xyz", "expires_in": 3599}, []
    def __call__(self, url, data=None, timeout=None, **k):
        assert url == f"https://oauth2.googleapis.com/{core.TK}" and timeout
        self.forms.append(dict(data)); g = self
        class R:
            status_code = g.status; text = json.dumps(g.body)
            def json(self): return g.body
        return R()


@pytest.fixture
def google(monkeypatch):
    for k, v in {"G_CLIENT_ID": "cid", "G_CLIENT_KEY": "ck-secret", "G_REFRESH_MAIL": KEY}.items(): monkeypatch.setenv(k, v)
    g = _Google(); monkeypatch.setattr(CT, "_post", g); return g


def _cards(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "") == CT.MAIL_CARD]
def _day(d): return dt.datetime(2026, 12, d, 9, 0, tzinfo=dt.timezone.utc)
def _everything():
    core.flush_log(); return json.dumps([core.store().rows(t) for t in ("Owner_Actions", "Settings", "Run_Log")])


def test_one_refresh_a_week_with_the_mail_key_and_nothing_else(google):
    assert CT.mail_key_alive(_day(1)) == "ok" and len(google.forms) == 1
    f = google.forms[0]; assert f["grant_type"] == "refresh_" + core.TK and f["refresh_" + core.TK] == KEY and f["client_id"] == "cid"
    assert core.S("MAIL_KEY_KEPT") == "ok 2026-12-01"                                                     # the day only
    for d in (1, 2, 5, 7): assert CT.mail_key_alive(_day(d)) is None
    assert len(google.forms) == 1 and CT.mail_key_alive(_day(8)) == "ok" and len(google.forms) == 2 and core.S("MAIL_KEY_KEPT") == "ok 2026-12-08"


def test_no_mail_is_sent_and_no_other_address_is_asked(google, monkeypatch):
    from whatifs import publish as PUB
    sent = []; monkeypatch.setattr(PUB, "email_mime", lambda *a, **k: sent.append(a)); CT.mail_key_alive(_day(1)); assert sent == [] and len(google.forms) == 1


def test_a_refusal_is_one_card_in_plain_words_and_never_the_key(google):
    google.status, google.body = 400, {"error": "invalid_grant", "error_description": f"Token has been expired or revoked. {KEY}"}
    assert CT.mail_key_alive(_day(1)) == "refused" and core.S("MAIL_KEY_KEPT") == "refused 2026-12-01"
    card, = _cards(); t = card["text"]
    assert "G_REFRESH_MAIL" in t and "Google Sign-in (one time)" in t and "channel" in t and "second link" in t
    assert CT.mail_key_alive(_day(8)) == "refused" and len(_cards()) == 1                                 # a week later, still refused: still one card
    assert KEY not in _everything() and "fresh-access" not in _everything() and "ck-secret" not in _everything()
    google.status, google.body = 200, None; assert CT.mail_key_alive(_day(15)) == "ok" and all(c.get("status") == "ANSWERED" for c in _cards())     # renewed: the card leaves


@pytest.mark.parametrize("fault", ["network", 500, 503])
def test_a_network_fault_or_5xx_is_tried_again_at_a_later_run_without_a_card(google, monkeypatch, fault):
    if fault == "network":
        import requests
        def down(*a, **k): raise requests.ConnectionError(f"no route ({KEY})")
        monkeypatch.setattr(CT, "_post", down)
    else: google.status, google.body = fault, {"error": "backendError"}
    assert CT.mail_key_alive(_day(1)) == "failed" and _cards() == [] and core.S("MAIL_KEY_KEPT") == "failed 2026-12-01"
    monkeypatch.setattr(CT, "_post", google); google.status, google.body = 200, None
    assert CT.mail_key_alive(_day(1)) == "ok" and _cards() == [] and core.S("MAIL_KEY_KEPT") == "ok 2026-12-01"      # the next run tries again, the same day
    assert KEY not in _everything()


def test_no_key_set_is_nothing(google, monkeypatch):
    monkeypatch.delenv("G_REFRESH_MAIL"); assert CT.mail_key_alive(_day(1)) is None and google.forms == [] and core.S("MAIL_KEY_KEPT") == "" and _cards() == []


def test_it_runs_from_caretakers_own_clock_check_and_a_fault_there_never_breaks_it(google, monkeypatch):
    from whatifs import dash as DS
    monkeypatch.setattr(DS, "_kv", lambda: None); CT.clock_check(); assert len(google.forms) == 1
    monkeypatch.setattr(CT, "mail_key_alive", lambda now=None: 1 / 0); CT.clock_check()                  # it never stops the clock's own check


def test_the_cell_stands_at_the_end_of_the_defaults_and_is_no_money_cap():
    keys = list(core.DEFAULTS); assert keys.index("MAIL_KEY_KEPT") > keys.index("SILENCE_STOP") and core.DEFAULTS["MAIL_KEY_KEPT"][0] == "" and core.DEFAULTS["MAIL_KEY_KEPT"][1].startswith("auto - ")
