"""JOB 4 (the owner's face, 11 Dec 2026): his messages, his dashboard, his optional one-taps - and the desk's addition (item 619): an Approve or
release tap for a Short is put to him ONLY for a Short whose every check ran and passed; a held Short's card says in plain words which check did
not pass and asks nothing of him. Every rule is run through the real code path."""
import json
from whatifs import core, notify as NT, contract as CON
from tests.test_v12_owner import _short8, _cards8, _sp_row, _gates8, _GATES8, _SC8, _later


# ------------------------------------------------------------------ item 619: no Approve for a Short whose checks did not all run and pass
def test_619_a_held_short_is_told_in_plain_words_and_asks_nothing(monkeypatch, setting):
    cases = ((_gates8(short_look=(CON.NA, "no look kit")), "the look of its pictures", "short_look"),          # the void look of both real Shorts
             (_gates8(short_sound=(CON.FAIL, "the first sound comes at 0.4 s")), "sound from the very first second", "short_sound"),
             (_gates8(short_psyche=(CON.WAIVED, "waived")), "what pulls the viewer in", "short_psyche"),
             ((_GATES8[0], None), "Not all of its checks ran", "gate"), (None, "Not all of its checks ran", "gate"))
    for n, (gates, words, code) in enumerate(cases):
        SH, SP, sid, posted = _short8(monkeypatch, setting, sid=f"SH20991211091{n}")
        upd = SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=gates)
        c = _cards8(sid); assert len(c) == 1, c
        row = c[0]; text = row["text"]
        assert row["kind"] == "special_held" and json.loads(row["buttons"]) == [] and not NT.asks(row), row          # no tap is put to him
        assert row["id"] not in {r["id"] for r in NT.needs()} and NT.klass(row["kind"]) == NT.INFORM, row          # nothing waits for him
        assert words in text and code not in text and "Approve" not in text and "Nothing for you to do" in text, text
        assert upd["status"] == "HELD" and _sp_row(sid)["status"] == "HELD" and "checks" not in upd, upd
        NT.expire_defaults(now=_later(24 * 365)); SP.ready_sweep(); assert posted == [], posted                     # never posted by anything
    SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912110919")                                      # every check ran and passed
    SH._hand_over({"id": sid}, _SC8, "x.mp4", None, 0, core.now_utc(), gates=_GATES8)
    c = _cards8(sid); assert len(c) == 1 and c[0]["kind"] == "special_ready" and NT.asks(c[0]), c                  # the Approve is put to him
    assert ["Approve", f"SPECIAL APPROVE {sid}"] in json.loads(c[0]["buttons"])

