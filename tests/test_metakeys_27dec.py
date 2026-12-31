"""The owner's Meta keys, exercised offline with invented credentials."""
import datetime as dt

from whatifs import caretaker as CT, core, dash, drift, notify, publish, release, wa

NOW = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)
PAGE, WA = "META_PAGE_KEY", "WA_TOKEN"


def _probe(key, until=0, data_until=0, valid=True):
    return drift.probe_tokens((key,), meta=lambda _: (200, {
        "is_valid": valid, "expires_at": until, "data_access_expires_at": data_until,
    }))


def _setup(monkeypatch):
    monkeypatch.setenv(PAGE, "fake-page-for-this-test")
    monkeypatch.setenv(WA, "fake-whatsapp-for-this-test")
    CT.ensure_expiry_seed()


def test_both_meta_dates_and_the_weekly_look(monkeypatch, setting):
    setting("DRIFT_ON", "TRUE")
    _setup(monkeypatch)
    keys = {PAGE: (0, 1893456000), WA: (1893542400, 1893456000)}
    called = []

    def debug(value, app):
        key = PAGE if value == "fake-page-for-this-test" else WA
        assert app == "fake-app-for-" + key
        called.append(key)
        expiry, data_expiry = keys[key]
        return 200, {"is_valid": True, "expires_at": expiry, "data_access_expires_at": data_expiry}

    monkeypatch.setenv("META_PAGE_APP_ACCESS", "fake-app-for-" + PAGE)
    monkeypatch.setenv("WA_APP_ACCESS", "fake-app-for-" + WA)
    debug_request = drift._meta_debug
    monkeypatch.setattr(drift, "_meta_debug", debug)
    monkeypatch.setattr(drift, "BOOK", tuple(r for r in drift.BOOK if r["id"] in ("K2", "K3")))
    drift.run("weekly", NOW)
    drift.run("weekly", NOW + dt.timedelta(days=3))
    assert sorted(called) == sorted(keys)
    rows = {CT.row_key(r["item"]): r for r in core.store().rows("Expiry_Calendar")}
    assert rows[PAGE]["expires"] == rows[WA]["expires"] == "2030-01-01"
    drift.run("weekly", NOW + dt.timedelta(days=7))
    assert sorted(called) == sorted([PAGE, WA] * 2)

    import requests
    from types import SimpleNamespace

    def get(url, *, headers, params, timeout):
        assert url.endswith("/debug_token")
        assert headers == {"Authorization": "Bearer fake-app"}
        assert params == {"input_token": "fake-page"}
        return SimpleNamespace(status_code=400, json=lambda: {"error": {"code": 190, "message": "fake-app"}})

    monkeypatch.setattr(core, "FAKE", False)
    monkeypatch.setattr(requests, "get", get)
    assert debug_request("fake-page", "fake-app") == (400, {})



def test_three_mail_reminders_on_one_card_then_automatic_closure(monkeypatch):
    _setup(monkeypatch)
    mail = []
    monkeypatch.setattr(publish, "email", lambda *args, **kwargs: mail.append(args) or True)
    end = NOW + dt.timedelta(days=21)
    _probe(PAGE, int(end.timestamp()))
    _probe(WA)
    for left in (22, 21, 20, 10, 9, 3, 2):
        CT.expiry_check(end - dt.timedelta(days=left))
    cards = [r for r in notify.open_rows() if "Facebook and Instagram" in r["text"]]
    assert len([args for args in mail if "Facebook and Instagram" in args[0]]) == 3
    assert len(cards) == 1
    assert not any("WhatsApp" in str(args) for args in mail)
    _probe(PAGE, int((end + dt.timedelta(days=90)).timestamp()))
    assert not any(r["id"] == cards[0]["id"] for r in notify.open_rows())


def test_expired_meta_waits_and_recovers_only_two_newest(monkeypatch, setting):
    _setup(monkeypatch)
    setting("META_ON", "TRUE")
    monkeypatch.setattr(publish, "email", lambda *args, **kwargs: True)
    _probe(PAGE, valid=False)
    calls = []

    def send(platform):
        def run(row, *args):
            calls.append((platform, row["id"]))
            return row["id"], {}, {}, {}
        return run

    monkeypatch.setattr(release, "_SEND", {p: send(p) for p in release.PLATFORMS})
    monkeypatch.setattr(release, "fit", lambda *a: [])
    rows = [{"id": f"short-{i}", "kind": "short", "made": core.iso(NOW + dt.timedelta(hours=i))}
            for i in range(4)]
    core.store().append("Specials", rows)
    for row in rows:
        for platform in release.PLATFORMS:
            release._one(platform, row, None, "", None, {}, {}, None, NOW)
    assert calls == [("youtube", r["id"]) for r in rows]
    wa_calls = []
    monkeypatch.setattr(wa, "_wire", lambda body: wa_calls.append(body["text"]["body"]) or "fake-message-id")
    monkeypatch.setattr(wa, "in_window", lambda now=None: True)
    _probe(WA, valid=False)
    for i in range(4):
        wa.send_text(f"message {i}", now=NOW + dt.timedelta(hours=i))
    wa.resume_waiting(NOW)
    assert wa_calls == []
    _probe(PAGE)
    wa.resume_waiting(NOW)
    assert wa_calls == []
    _probe(WA)
    monkeypatch.setattr(wa, "in_window", lambda now=None: False)
    wa.resume_waiting(NOW)
    assert wa_calls == []
    monkeypatch.setattr(wa, "in_window", lambda now=None: True)
    wa.resume_waiting(NOW)
    wa.resume_waiting(NOW)
    assert wa_calls == ["message 2", "message 3"]
    outbox = core.store().rows("WA_Outbox")
    assert [r["status"] for r in outbox] == ["skipped_key", "skipped_key", "sent", "sent"]

    release._trim_meta_backlog(NOW)
    for platform in ("instagram", "facebook"):
        records = [r for r in release.records() if r["platform"] == platform]
        assert [r["id"] for r in records if r["state"] == release.RETRY] == ["short-2", "short-3"]
        assert [r["id"] for r in records if r["state"] == release.SKIPPED] == ["short-0", "short-1"]
        for row, rec in zip(rows, records):
            if rec["state"] == release.RETRY:
                release._one(platform, row, None, "", None, {}, {}, rec, NOW)
    assert calls[4:] == [(p, f"short-{i}") for p in ("instagram", "facebook") for i in (2, 3)]


def test_dashboard_uses_the_same_renewal_steps_as_the_card(monkeypatch):
    _setup(monkeypatch)
    monkeypatch.setattr(publish, "email", lambda *args, **kwargs: True)
    monkeypatch.setattr(dash, "_ist_today", lambda: NOW.date())
    _probe(PAGE, int((NOW + dt.timedelta(days=21)).timestamp()))
    CT.expiry_check(NOW)
    key = dash._keys()
    card = next(r for r in notify.open_rows() if key["name"] in r["text"])
    assert key["name"] == "Facebook and Instagram"
    assert key["renew"] in dash._need_row(card)["text"]
    assert dash.asks_him(card)
    assert "14 and 3" not in key["renew"]
    assert "Settings > Secrets and variables > Actions" in key["renew"]


def _asking(monkeypatch, status, body):
    from types import SimpleNamespace
    from whatifs import meta_keys as MK
    asked = []

    def get(url, token):
        asked.append((url, token))
        return SimpleNamespace(status_code=status, json=lambda: body)

    monkeypatch.setattr(MK, "_get", get)
    for name in ("META_PAGE_APP_ACCESS", "WA_APP_ACCESS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("WA_PHONE_ID", "1234")
    return asked


def test_a_renewed_key_is_seen_within_a_day_with_no_app_access_key(monkeypatch):
    from whatifs import meta_keys as MK
    _setup(monkeypatch)
    asked = _asking(monkeypatch, 200, {"id": "1"})
    MK.mark_dead(PAGE)
    MK.mark_dead(WA)
    CT.expiry_check(NOW, meta_only=True)
    assert not MK.dead(PAGE, NOW) and not MK.dead(WA, NOW)
    assert sorted(token for _, token in asked) == ["fake-page-for-this-test", "fake-whatsapp-for-this-test"]
    assert all("fake-" not in url for url, _ in asked)
    assert any(url.endswith("/me") for url, _ in asked) and any(url.endswith("/1234") for url, _ in asked)
    assert not [r for r in notify.open_rows() if str(r.get("dedupe_key", "")).startswith(MK.KIND)]


def test_a_key_still_refused_is_asked_once_a_day_not_once_a_tick(monkeypatch):
    from whatifs import meta_keys as MK
    _setup(monkeypatch)
    asked = _asking(monkeypatch, 400, {"error": {"code": 190}})
    MK.mark_dead(PAGE)
    for minutes in (0, 5, 600):
        CT.expiry_check(NOW + dt.timedelta(minutes=minutes), meta_only=True)
    assert len(asked) == 1 and MK.dead(PAGE, NOW)
    CT.expiry_check(NOW + dt.timedelta(days=1), meta_only=True)
    assert len(asked) == 2 and MK.dead(PAGE, NOW + dt.timedelta(days=1))


def test_a_live_key_is_never_asked(monkeypatch):
    _setup(monkeypatch)
    asked = _asking(monkeypatch, 200, {"id": "1"})
    CT.expiry_check(NOW, meta_only=True)
    assert not asked
