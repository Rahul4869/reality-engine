"""T14b of job 26 (the desk's MAIL WORDS, 18 Dec; MENDS_READER2 (d)): the machine-time mails. The "over" mail goes when GitHub still runs past the
counted limit - often because he raised already - so it never says "After you raise"; every mail that asks for "I raised it" asks for the US
dollars he added (not an "exact figure" he may read as the new total); every mail that carries the Budget +5 / -5 taps says they move the count
by USD 5 only (a raise of 8 cannot be told with them). Counts planted as the tick leaves them; no network."""
from tests.test_m12_machine_mails import _plant, _mails, T20, T25
from whatifs import machine_time as MT


def _all(monkeypatch, setting):
    got = _mails(monkeypatch, setting)
    day = {"base": 0.3, "prod": 0.5, "test": 0.2}
    _plant(setting, T20, 5.0, {"2026-12-17": day, "2026-12-18": day, "2026-12-19": day}); MT.watch(T20)
    _plant(setting, T20, 13.0); MT.watch(T20)
    setting("MACHINE_LIMIT_USD", "33"); _plant(setting, T25, 32.0); MT.watch(T25)
    MT.held("produce", "USD 0.50 of machine time is left this month")
    return [(s, h) for s, h in got if not s.startswith("Machine time: ")]


def test_the_over_mail_does_not_ask_him_to_raise_again(monkeypatch, setting):
    setting("MESSAGES_FEW_ON", "FALSE")      # 1 Jan 2027 (item 1882): under the law of few messages these stand on the dashboard alone
    setting("CARDS_RULE_ON", "FALSE")      # G2 (22 Dec 2026): this mail is one of the pipeline's own matters now and is not sent (notify.OWN_BY: machine_time); its words are kept true for the day the rule is off
    over = [h for s, h in _all(monkeypatch, setting) if s == "More machine time is used than the pipeline's limit"]
    assert len(over) == 1 and "After you raise" not in over[0] and "If you raised GitHub's budget" in over[0], over


def test_every_raise_line_asks_for_the_dollars_added(monkeypatch, setting):
    setting("MESSAGES_FEW_ON", "FALSE")      # 1 Jan 2027 (item 1882): under the law of few messages these stand on the dashboard alone
    setting("CARDS_RULE_ON", "FALSE")      # G2 (22 Dec 2026): this mail is one of the pipeline's own matters now and is not sent (notify.OWN_BY: machine_time); its words are kept true for the day the rule is off
    told = _all(monkeypatch, setting)
    assert len(told) == 5, [s for s, _ in told]
    for s, h in told:
        assert "exact figure" not in h and "the US dollars you added" in h, (s, h)


def test_the_plus_five_taps_say_what_they_cannot_record(monkeypatch, setting):
    setting("MESSAGES_FEW_ON", "FALSE")      # 1 Jan 2027 (item 1882): under the law of few messages these stand on the dashboard alone
    setting("CARDS_RULE_ON", "FALSE")      # G2 (22 Dec 2026): this mail is one of the pipeline's own matters now and is not sent (notify.OWN_BY: machine_time); its words are kept true for the day the rule is off
    got = _mails(monkeypatch, setting)
    day = {"base": 0.3, "prod": 0.5, "test": 0.2}
    _plant(setting, T20, 5.0, {"2026-12-17": day, "2026-12-18": day, "2026-12-19": day}); MT.watch(T20)
    _plant(setting, T20, 13.0); MT.watch(T20)
    setting("MACHINE_LIMIT_USD", "33"); _plant(setting, T25, 32.0); MT.watch(T25)
    MT.held("produce", "USD 0.50 of machine time is left this month")
    carded = [(s, h) for s, h in got if s != "Machine time is nearly used"]          # the base mail goes without the two taps
    assert len(carded) >= 4 and any(s.startswith("Machine time: ") for s, _ in carded), [s for s, _ in got]
    for s, h in carded:
        assert "move the count by USD 5 only" in h, (s, h)
    assert all("move the count by USD 5 only" not in h for s, h in got if s == "Machine time is nearly used")
    assert MT.BUTTONS == [("Budget +5 USD", "RAISE5"), ("Budget -5 USD", "LOWER5")]                 # the two taps stay
