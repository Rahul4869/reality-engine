"""Faults found by the whole run after the K26 join, each with the test that bites it."""
import json

from whatifs import comicwrite as CW, paintplan as PP


class _Purse:
    ep, film = "SCK4", None

    def __init__(self, *replies): self.replies, self.n = list(replies), 0
    def call(self, fn, step, system, prompt, role): self.n += 1; return self.replies.pop(0)


def test_a_reader_that_counts_its_tries_hears_one_paid_reply_once():
    short = json.dumps({"sheets": [{"id": "fig_ana", "kind": "figure", "of": "ana", "fields": [{"name": "ana_stand", "text": "ana standing tall"}]}]})
    rows = [{"n": 1, "who": "ana", "place": "yard", "say": "Mine.", "seen": "ana in the yard"}]
    purse = _Purse(short, short)
    CW.ask_read(purse, None, PP.SHEETS_STEP, "s", "p", PP._sheet_reader(rows))
    assert purse.n == 2                                        # its faults are heard once, not taken as the second answer
    purse = _Purse(json.dumps({"data": json.loads(short)}), short)      # a wrapped answer is still opened and read
    got = CW.ask_read(purse, None, PP.SHEETS_STEP, "s", "p", PP._sheet_reader(rows))
    assert purse.n == 2 and any(s["id"] == "fig_ana" for s in got)
