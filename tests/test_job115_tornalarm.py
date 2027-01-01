"""Job 115 (hostile reading of update 3), finding: a film our own program leaves torn is laid aside after a day, and laying it aside CLOSES its urgent card (ownfilm._closed); it is drawn again once a day,
is torn again (ownfilm._whole) and rings a NEW urgent alarm about the same film - every day, for as long as the program is broken. An alarm that lasts is counted on its open card (notify._alarm). RED until mended.
No key, no network; everybody is invented."""
import datetime as dt

import pytest

from whatifs import comicfilm as CF, ownfilm as OF
from whatifs.core import iso, now_utc, parse_iso, store

TORN = {"views": {f"v{k}": ({"bare": True} if k < 7 else {}) for k in range(20)}, "lacks": 0}      # 7 of its 20 scenes came out as still pictures


def test_a_film_torn_again_each_day_rings_one_alarm_not_one_a_day():
    p = {"id": "CFTORNX", "title": "an invented film"}
    key = f"pipeline_stop|torn|{p['id']}"
    for day in range(3):      # torn, a day of tries, laid aside; drawn again the next day and torn again
        with pytest.raises(CF.Waits): OF._whole(p, TORN, 20)
        p["own_torn_since"] = iso(parse_iso(p["own_torn_since"]) - dt.timedelta(hours=OF.TORN_MOST_H))      # its day of tries has gone by
        assert OF.stood_a_day(p, OF.TORN, now_utc())
        CF._lay_aside(p, f"{OF.TORN}: 7 of its 20 came out as still pictures, and they are drawn again", now_utc())
    alarms = [r for r in store().rows("Owner_Actions") if r.get("dedupe_key") == key]
    assert len(alarms) == 1, f"{len(alarms)} urgent alarms about the same film in 3 days"
