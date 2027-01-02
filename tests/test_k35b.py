"""JOB K35b: a look that failed is not an answer, what a person closed or changed stays so, a typing slip never brings the old road back, a refused film never blocks the next. All offline. See docs/CURRENT/SYSTEM.md."""
import copy, datetime as dt, json, os
import pytest
from whatifs import core, comicfilm as CF, flowplan as FP, governor as G, hdgate as HG, notify as NT, paintfilm as PF, preflight as PRE, publicdoor as DOOR, publish as PUB, reachhelps as RH, release as REL, setfilm as SF, setplan as SPL
from whatifs.org import appetite as APP, salvo as SAL
from tests.test_k27_reach import film, wake_short, privacy, led, SID, T0, H, M      # noqa: F401
from tests.test_flowplan_30dec import film as painted_film

VID = f"FAKE_{SID}.mp4"
D = dt.timedelta(days=1)


@pytest.fixture(autouse=True)
def clean(setting):
    PUB.FAKE_FAULTS.clear(); setting("UPLOAD_LOCK", "off"); yield; PUB.FAKE_FAULTS.clear()


def boom(*a, **k): raise RuntimeError("planted: the look failed")


def unreadable(monkeypatch, tab):
    """This one tab cannot be read; every other can."""
    st = core.store(); real = st.rows
    def rows(t):
        if t == tab: raise RuntimeError("planted: the Sheet did not answer")
        return real(t)
    monkeypatch.setattr(st, "rows", rows)
    return lambda: monkeypatch.setattr(st, "rows", real)


def down(film):
    wake_short(film); assert RH.wake(T0 + 25 * H) == SID and privacy() == "private"


# 1 ------------------------------------------------------------- a look that failed is "not known"
@pytest.mark.parametrize("tab", ["Specials", "Owner_Actions", "HD_Wait", "Decisions"])
def test_1_a_wake_opens_nothing_while_a_record_of_it_cannot_be_read(film, monkeypatch, tab):
    down(film); mend = unreadable(monkeypatch, tab)
    RH.restore(T0 + 26 * H); assert privacy() == "private" and RH.waking(), tab
    mend(); RH.restore(T0 + 26 * H + 10 * M); assert privacy() == "public"


def test_1_a_log_tab_that_cannot_be_read_gives_nothing_back(film, monkeypatch):
    down(film); real = RH._read
    monkeypatch.setattr(RH, "_read", boom); RH.restore(T0 + 26 * H); assert privacy() == "private"
    monkeypatch.setattr(RH, "_read", real); RH.restore(T0 + 26 * H + 10 * M); assert privacy() == "public"


@pytest.mark.parametrize("look", ["verdict", "his_refusal"])
def test_1_give_back_needs_a_true_answer(film, monkeypatch, look):
    down(film); mend = unreadable(monkeypatch, "Specials") if look == "his_refusal" else None
    if look == "verdict": monkeypatch.setattr(DOOR, "verdict", boom)
    assert HG.give_back(SID, VID, T0 + 26 * H) is False and privacy() == "private"


def test_1_an_ai_question_that_cannot_be_read_closes_nothing(film, monkeypatch):
    down(film); PUB.yt_set_privacy(VID, "public"); RH.restore(T0 + 26 * H)      # seen public once
    PUB._fake_put("youtube", VID, fixed=dict(PUB._fake_get("youtube", VID)["fixed"], ai=False))
    monkeypatch.setattr(REL, "_short_row", boom); RH.restore(T0 + 27 * H)
    assert RH.waking() and "back" not in led("wake|youtube")


def test_1_a_wake_cell_that_cannot_be_read_counts_as_waking(monkeypatch):
    monkeypatch.setattr(RH, "_cell", boom); assert RH.waking(VID) is True


# 2 ------------------------------------------------------------- what he closed again stays closed
def test_2_private_again_stays_when_the_opening_could_not_be_written_down(film, monkeypatch):
    down(film); looks = []; real = PUB.yt_look; st = core.store(); append = st.append
    def look(ids):
        looks.append(1); return real(ids) if len(looks) == 1 else None
    def lossy(t, rows):
        if any(r.get("status") in ("opened", "public", "back") for r in rows): raise RuntimeError("planted: the Sheet did not take the row")
        return append(t, rows)
    write = RH.set_setting
    monkeypatch.setattr(PUB, "yt_look", look); monkeypatch.setattr(st, "append", lossy); monkeypatch.setattr(RH, "_note_cell", lambda **k: None if "opened" in k else write("SHORT_WAKE_OPEN", json.dumps(dict(RH._cell(), **k))))
    RH.restore(T0 + 26 * H); assert real([VID])[VID]["privacy"] == "public"
    monkeypatch.setattr(PUB, "yt_look", real); monkeypatch.setattr(st, "append", append)
    PUB.yt_set_privacy(VID, "private"); RH.restore(T0 + 27 * H)      # his hand, in Studio
    assert privacy() == "private" and led("wake|youtube")[-1] == "left" and not RH.waking()


def test_2_a_record_put_back_to_before_the_opening_never_opens_days_later(film):
    down(film); st = core.store(); before = copy.deepcopy(st.d)
    RH.restore(T0 + 26 * H); assert privacy() == "public"
    st.d = before; st.save(); core._settings_cache = None      # the program has lost its own record of the opening
    PUB.yt_set_privacy(VID, "private"); RH.restore(T0 + 3 * D)
    assert privacy() == "private" and led("wake|youtube")[-1] == "left"
    assert [r for r in st.rows("Owner_Actions") if r.get("dedupe_key") == f"uploads_private|wake|{SID}"]      # his tap, and one line that says where


# 3 ------------------------------------------------------------- a typing slip never takes the old road
@pytest.mark.parametrize("typed, read", [("TRUEE", True), ("flase", True), ("", True), ("FALSE", False), ("no", False), ("TRUE", True)])
def test_3_a_misspelt_painted_on_counts_as_true(setting, typed, read):
    setting("PAINTED_ON", typed); assert core.S("PAINTED_ON", bool) is read


# 4 ------------------------------------------------------------- a writer that refuses for good
def refuses(role, prompt, step="", **k): raise RuntimeError("all models failed for comic: Claude comic declined this request")


@pytest.mark.parametrize("flow", ["TRUE", "FALSE"])
def test_4_a_refusal_after_the_voice_is_no_wait(tmp_path, monkeypatch, setting, flow):
    p, script, v, wd, bought = painted_film(tmp_path, monkeypatch, setting, refuses); setting("PAINT_FLOW_ON", flow)
    with pytest.raises(CF.Held): PF.prepare(p, script, v, wd)
    assert not bought


def test_4_the_film_is_set_aside_with_one_card_and_the_next_one_goes_on(tmp_path, monkeypatch, setting):
    p, script, v, wd, bought = painted_film(tmp_path, monkeypatch, setting, refuses)
    SPL._row(SF.MADE, f"{p['id']}|voice", short_id="drive-voice", json="{}")
    monkeypatch.setattr(CF, "make", lambda q, _wd, _now: PF.prepare(q, script, v, wd)); monkeypatch.setattr(G, "film_holds", lambda *a, **k: True); monkeypatch.setattr(PRE, "drive_room", lambda *a: True)
    got = CF._film(dt.datetime(2026, 12, 30, 12, tzinfo=dt.timezone.utc), False)
    cards = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key")).startswith(f"comic_none|{p['id']}")]
    assert got["ok"] is False and CF.current() is None and len(cards) == 1, (got, cards)
    assert "set aside" in cards[0]["text"] and "voice is kept in your Drive" in cards[0]["text"] and "voice" in SF._rows(p)


# 5 ------------------------------------------------------------- what he changed in Studio is his
def _hand(monkeypatch, got, h, at="2027-01-05T17:00:00Z"):
    wrote = []
    def back(p, wd, only=""):
        os.makedirs(wd, exist_ok=True)
        with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8") as f: json.dump({}, f)
    monkeypatch.setattr(PUB, "yt_read", lambda vid: got); monkeypatch.setattr(PUB, "yt_finish", lambda *a, **k: True)
    monkeypatch.setattr(PUB, "yt_schedule", lambda vid, t: wrote.append(("schedule", t)) or True); monkeypatch.setattr(PUB, "yt_set_privacy", lambda *a: wrote.append(("privacy", a[1])) or True)
    monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(CF, "_words", lambda *a: ("words", ["t"])); monkeypatch.setattr(CF, "_went", lambda row, g, wd, public, **k: None)
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "pass"))
    row = {"ts": "2026-12-30T09:00:00Z", "id": "SCH1", "kind": CF.KIND, "status": "x", "yt_id": "vidH", "title": "T", "file": "drive:f"}
    core.store().append("Specials", [row]); CF._try("SCH1", {"at": at, "hand": h}, dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc))
    CF._finish(row, h, dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)); return wrote


@pytest.mark.parametrize("got, h", [({"privacy": "private", "publish_at": "2027-01-09T17:00:00Z"}, {"state": "found"}),      # an hour of his own
                                    ({"privacy": "unlisted", "publish_at": ""}, {"state": "found"}),
                                    ({"privacy": "private", "publish_at": ""}, {"state": "found", "set_at": "2027-01-05T17:00:00Z"})])      # our hour, taken off by him
def test_5_the_finishing_of_a_hand_upload_leaves_his_choice(monkeypatch, got, h):
    assert _hand(monkeypatch, got, h) == []


def test_5_a_hidden_one_he_left_alone_is_asked_about_and_never_written_to(monkeypatch):
    """Until 2 Jan 2027 the program gave it its hour; by the owner's order nothing is written to what a person put up (QUIET1): one card asks him to open it."""
    assert _hand(monkeypatch, {"privacy": "private", "publish_at": ""}, {"state": "found"}) == []
    c, = [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == "film_changed|SCH1|private"]; assert "vidH" in c["text"] and "Nothing opens it by itself" in c["text"]


def _back(monkeypatch, shows):
    opened = []
    core.store().append("Episodes", [{"episode_id": "EPP2", "yt_id": "vidP2", "status": "HELD_BY_OWNER"}])
    monkeypatch.setattr(APP, "undone", lambda ep, st=None: {"ep": "EPF", "note": "was SCHEDULED", "undone_at": "x"}); monkeypatch.setattr(PUB, "yt_look", lambda ids: shows)
    monkeypatch.setattr(HG, "go_public", lambda *a, **k: opened.append(a) or (True, "public"))
    said = SAL.back("EPP2", dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)); return opened, said


@pytest.mark.parametrize("shows", [{"vidP2": {"privacy": "unlisted", "publish_at": ""}}, {"vidP2": {"privacy": "private", "publish_at": "2027-02-01T17:00:00Z"}}, None, {}])
def test_5_bring_it_back_opens_nothing_he_changed_or_that_cannot_be_read(monkeypatch, shows):
    opened, said = _back(monkeypatch, shows)
    assert opened == [] and "public again" not in said, said


def test_5_bring_it_back_still_opens_the_one_as_his_undo_left_it(monkeypatch):
    opened, said = _back(monkeypatch, {"vidP2": {"privacy": "private", "publish_at": ""}})
    assert len(opened) == 1 and said.startswith("Part 2 is public again")


def test_5_the_end_of_a_pause_leaves_a_film_he_made_unlisted(monkeypatch):
    wrote = []
    core.store().append("Specials", [{"ts": "2026-12-30T09:00:00Z", "id": "SCU1", "kind": CF.KIND, "status": CF.PAUSE_HELD, "yt_id": "vidU", "title": "T"}])
    monkeypatch.setattr(PUB, "yt_status_full", lambda vid: {"privacyStatus": "unlisted"}); monkeypatch.setattr(PUB, "yt_schedule", lambda *a: wrote.append(a) or True)
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "pass")); CF._try("SCU1", {"was": "2027-01-05T17:00:00Z"}, dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc))
    CF.resume_dated(dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)); assert wrote == []


@pytest.mark.parametrize("shows", ["2027-01-01T21:00:00Z", ""])
def test_5_the_gate_moves_no_time_he_set_or_took_off(setting, monkeypatch, shows):
    setting("HD_GATE_ON", "TRUE"); wrote = []; now = dt.datetime(2027, 1, 1, 16, 50, tzinfo=dt.timezone.utc)
    core.store().append("Episodes", [{"episode_id": "EPG1", "yt_id": "vidG", "status": "SCHEDULED", "slot_et": "2027-01-01T17:00:00Z"}])
    monkeypatch.setattr(PUB, "yt_read", lambda vid: {"privacy": "private", "publish_at": shows, "processed": True, "hd": False}); monkeypatch.setattr(PUB, "yt_schedule", lambda *a: wrote.append(a) or True)
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "pass")); HG.long_tick(now); assert wrote == []
