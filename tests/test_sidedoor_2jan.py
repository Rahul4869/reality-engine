"""2 Jan 2027 (M7): a film begun in place of one that gave way is looked at like every new film: keys and prices first. No key, no network."""
import datetime as dt

import pytest

from whatifs import comicfilm as CF, notify as NT, setfilm as SF

NOW = dt.datetime(2027, 1, 2, 6, 0, tzinfo=dt.timezone.utc)


@pytest.mark.parametrize("why, begun", [("", 1), ("key fal: missing", 0)])
def test_the_next_film_begins_in_its_place_only_when_the_check_is_green(monkeypatch, why, begun):
    did, told = [], []; monkeypatch.setattr(CF, "_unsound", lambda now: why); monkeypatch.setattr(CF, "current", lambda: None); monkeypatch.setattr(CF, "room", lambda now: True); monkeypatch.setattr(CF, "begin", lambda *a: did.append(a)); monkeypatch.setattr(CF, "_close", lambda *a: None)
    monkeypatch.setattr(CF.ST, "rows", lambda *a: []); monkeypatch.setattr(SF, "_rows", lambda p: []); monkeypatch.setattr(NT, "send", lambda kind, text, **k: told.append(text))
    assert CF._give_way({"id": "CFTEST", "idea": "I1"}, "a shot stayed missing", NOW)["gave_way"] and len(did) == begun
    assert told[0].endswith("and the next one starts." if begun else "and the next one waits: a check before it failed.")
