"""The two painted switches go on together (28 Dec 2026): the free health check says in one line when painted films are on and half-price pictures are off."""
from whatifs import preflight


def lines():
    return [(d, c) for n, ok, d, c in preflight.run(need_voice=False) if n == "painted price" and not ok]


def test_painted_on_without_half_price_is_said_in_one_line(setting):
    setting("PAINTED_ON", "TRUE"); setting("PICTURE_HALF_PRICE_ON", "FALSE")
    got = lines(); assert len(got) == 1 and "PICTURE_HALF_PRICE_ON" in got[0][0] and got[0][1] is False
    setting("PICTURE_HALF_PRICE_ON", "TRUE"); assert lines() == []
    setting("PAINTED_ON", "FALSE"); setting("PICTURE_HALF_PRICE_ON", "FALSE"); assert lines() == []
