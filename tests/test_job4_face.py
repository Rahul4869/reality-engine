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
             ((_GATES8[0], None), "not all of its checks ran", "gate"), (None, "not all of its checks ran", "gate"))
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


# ------------------------------------------------------------------ JOB 4 (b): the dashboard's first screen - what was published and how it did, what waits for a tap, the month's money
def test_the_first_screen_says_what_went_out_how_it_did_what_waits_and_the_money(monkeypatch, setting, tmp_path):
    from tests.test_v12_owner_face import _full, _render
    s = _full(monkeypatch, setting)
    s["videos"]["recent"] = [{"id": "vid1", "title": "Your Phone Weighs 400 Kilos", "kind": "long", "at": "2026-12-09T13:30:00Z", "views": 1840, "verdict": "Strong", "thumb": ""},
                             {"id": "sh1", "title": "You wake up at noon", "kind": "short", "at": "2026-12-10T05:00:00Z", "views": 912, "verdict": "Good", "thumb": ""},
                             {"id": "sh2", "title": "The Moon stops", "kind": "short", "at": "2026-12-08T05:00:00Z", "views": None, "verdict": "Waiting", "thumb": ""},
                             {"id": "sh3", "title": "A fourth one", "kind": "short", "at": "2026-12-01T05:00:00Z", "views": 10, "verdict": "Below", "thumb": ""}]
    s["money"]["cap"], s["money"]["month_spend"] = 6500, 2310
    home = _render(s, tmp_path, "job4_home")["home"]
    pub, need, money, goal = (home.find(x) for x in ('id="published"', 'id="needs"', '>Money<', '>Goal<'))
    assert -1 < pub < need and -1 < money < goal, (pub, need, money, goal)                                  # published first, then what waits; money before the goal
    block = home[pub:need]
    assert "Published" in block and "Your Phone Weighs 400 Kilos" in block and "1,840" in block and "Strong" in block and "You wake up at noon" in block
    assert "A fourth one" not in block and "The Moon stops" in block and "Not read yet" in block                  # the newest three; a video not read yet says so
    assert "of " in home[money:goal] and "6,500" in home[money:goal]                                          # the month's money against the ceiling
    empty = _render(dict(s, videos=dict(s["videos"], recent=[])), tmp_path, "job4_home_empty")["home"]
    assert "Nothing is public yet" in empty

