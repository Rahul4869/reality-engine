"""JOB K33 c and d: what a person closed stays closed, and nothing paid before the update is bought twice. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import pytest
from whatifs import core, publish as PUB, reachhelps as RH
from tests.test_k27_reach import film, wake_short, short, privacy, led, SID, T0, H, M      # noqa: F401

VID = f"FAKE_{SID}.mp4"


@pytest.fixture(autouse=True)
def clean(setting):
    PUB.FAKE_FAULTS.clear(); setting("UPLOAD_LOCK", "off"); yield; PUB.FAKE_FAULTS.clear()


def cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("dedupe_key") == f"uploads_private|wake|{SID}"]
def closed_stays(): assert privacy() == "private" and led("wake|youtube")[-1] == "left" and not RH.waking() and len(cards()) == 1 and "it is tried again" not in cards()[0]["default_action"]


def test_a_refused_closing_never_opens_what_he_closes_later(film):
    wake_short(film); PUB.FAKE_FAULTS["youtube"] = {"refuse": ("privacy",)}
    RH.wake(T0 + 25 * H); PUB.FAKE_FAULTS["youtube"].pop("refuse"); PUB.yt_set_privacy(VID, "private")      # by hand
    RH.restore(T0 + 26 * H); RH.restore(T0 + 30 * H)
    assert privacy() == "private" and not RH.waking()


def test_a_closing_youtube_never_confirmed_stays_closed_with_one_line(film, monkeypatch):
    wake_short(film)
    def boom(*a): raise RuntimeError("planted")
    real = PUB.yt_set_privacy; monkeypatch.setattr(PUB, "yt_set_privacy", boom); RH.wake(T0 + 25 * H); monkeypatch.setattr(PUB, "yt_set_privacy", real)
    PUB.yt_set_privacy(VID, "private")
    for k in (26, 28, 30): RH.restore(T0 + k * H)
    closed_stays()


@pytest.mark.parametrize("what", ["description", "title", "tags", "kids"])
def test_a_woken_short_somebody_touched_stays_closed(film, what):
    wake_short(film); assert RH.wake(T0 + 25 * H) == SID
    PUB.FAKE_FAULTS["youtube"] = {"video": {VID: {what: {"description": "mine now", "title": "Mine now", "tags": ["mine"], "kids": True}[what]}}}
    RH.restore(T0 + 26 * H); RH.restore(T0 + 27 * H)
    closed_stays()


def test_private_again_a_minute_after_it_was_seen_public_is_somebodys_hand(film):
    wake_short(film); RH.wake(T0 + 25 * H); RH.restore(T0 + 26 * H); assert privacy() == "public"
    PUB.yt_set_privacy(VID, "private")
    RH.restore(T0 + 26 * H + 2 * M)
    closed_stays()


def test_a_change_youtube_took_and_somebody_undid_is_not_made_again(film, monkeypatch):
    wake_short(film); RH.wake(T0 + 25 * H); real = PUB.yt_look; late = []
    monkeypatch.setattr(PUB, "yt_look", lambda ids: {VID: dict(real(ids)[VID], privacy="private")}); RH.restore(T0 + 26 * H); monkeypatch.setattr(PUB, "yt_look", real)      # the read behind it lags
    PUB.yt_set_privacy(VID, "private"); RH.restore(T0 + 27 * H)
    closed_stays()


def test_an_untouched_woken_short_still_comes_back_and_a_silent_youtube_is_waited_for(film):
    wake_short(film); RH.wake(T0 + 25 * H); PUB.FAKE_FAULTS["youtube"] = {"look_fail": True}
    RH.restore(T0 + 26 * H); assert privacy() == "private" and RH.waking()      # nothing is opened that could not be compared
    PUB.FAKE_FAULTS["youtube"].pop("look_fail"); RH.restore(T0 + 40 * H)
    assert privacy() == "public"


# ------------------------------------------------------------------ the other roads that open a Short
def test_a_short_that_was_public_and_is_closed_by_hand_is_not_opened_by_the_watcher(film, monkeypatch):
    from whatifs import shown as SHOWN, hdgate as HG, publicdoor as DOOR
    wake_short(film, views=0); HG.enter(VID, "short", T0); HG._set(VID, state=HG.PUBLIC)
    PUB.yt_set_privacy(VID, "private"); monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, ""))
    got = SHOWN._public((SID, VID, T0, "short"), {"status": {"privacyStatus": "private"}}, T0 + 3 * H)
    assert got[0] == "closed" and privacy() == "private"


@pytest.mark.parametrize("his", [{"privacy": "unlisted"}, {"publish_at": "2027-02-01T00:00:00Z"}])
def test_the_hd_gate_leaves_a_short_he_changed_while_it_waited(film, monkeypatch, his):
    from whatifs import hdgate as HG, publicdoor as DOOR
    wake_short(film); PUB.yt_set_privacy(VID, his.get("privacy", "private")); HG.enter(VID, "short", T0)
    monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, "")); PUB.FAKE_FAULTS["youtube"] = {"drift": his}
    ok, note = HG.go_public(VID, T0 + H)
    assert not ok and note.startswith("blocked") and privacy() == his.get("privacy", "private") and HG.row(VID)["state"] == HG.BLOCKED


def test_the_hd_gate_marks_a_short_he_opened_himself_at_once(film, monkeypatch):
    from whatifs import hdgate as HG, publicdoor as DOOR
    wake_short(film); HG.enter(VID, "short", T0); monkeypatch.setattr(DOOR, "may_go_public", lambda *a, **k: (True, ""))
    PUB.FAKE_FAULTS["youtube"] = {"sd": True}
    HG.finish(VID, 0, T0 + M); assert HG.row(VID)["state"] == HG.PUBLIC


# ------------------------------------------------------------------ d: a film begun before the update finds what it paid for
SHEET = {"id": "s1", "kind": "place", "ground": "none", "layout": "grid", "fields": [{"name": "f0", "text": "t"}], "text": "A hall."}


def old_file(fid, sid, data=b"\x89PNG paid"):
    """A painting in the store as the code on main kept it: under the sheet's name, with no order."""
    from whatifs import paintbuy as PB
    import os
    with open(os.path.join(PUB._fake_drive(), PB.sheet_name(fid, sid)), "wb") as f: f.write(data)


def test_a_paid_painting_nobody_looked_at_is_found_under_its_old_name_once(tmp_path):
    from whatifs import paintbuy as PB
    bought = []
    def buy(kind, text, ep, path, refs=()): bought.append(text); open(path, "wb").write(b"\x89PNG new")
    def get(sheet, at): (tmp_path / at).mkdir(); return PB.buy_sheet("OLDF", sheet, str(tmp_path / at), buy=buy, pays=lambda *a: True, paper={})
    old_file("OLDF", "s1")
    first = get(SHEET, "a"); assert first and not bought and open(first, "rb").read() == b"\x89PNG paid"
    assert get(SHEET, "b") and not bought
    assert get(dict(SHEET, text="Another hall."), "c") and len(bought) == 1      # a new order under the new code is bought by the normal rules
    assert get(SHEET, "d") and len(bought) == 1


def test_a_half_price_order_that_is_out_keeps_the_name_it_was_ordered_under(tmp_path, monkeypatch, setting):
    from whatifs import paintbuy as PB, sellers as SL
    setting("PICTURE_HALF_PRICE_ON", "TRUE"); slot = "HALFF|sheet|s1|0"; seen = []
    core.store().append("Text_Batches", [{"ts": core.iso(), "key": SL.PIC_LATER + slot, "batch_id": "batches/1", "episode_id": "HALFF", "role": PB.sheet_name("HALFF", "s1"), "family": "google", "model": "m", "state": "open", "usd": 0.05}])
    monkeypatch.setattr(SL, "picture_later", lambda k, t, ep, path, **kw: seen.append(kw["slot"]) or open(path, "wb").write(b"x"))
    monkeypatch.setattr(SL, "buy", lambda *a, **k: (_ for _ in ()).throw(AssertionError("bought again")))
    assert PB.buy_sheet("HALFF", SHEET, str(tmp_path), pays=lambda *a: (_ for _ in ()).throw(AssertionError("asked for money again")), paper={}) and seen == [slot]


def as_main_left_it(fid, rows_too=True):
    """The store of a flowing film turned back into what the code on main writes: a row {"sheet": id}, an archive and files without an order."""
    import os, zipfile
    from whatifs import paintbuy as PB, setfilm as SF, setplan as SPL
    drive = PUB._fake_drive(); n = 0
    for what, r in SF._rows({"id": fid}).items():
        if not what.startswith("paint-"): continue
        sid = what[len("paint-"):]; z = os.path.join(drive, "old.zip"); PUB.drive_download(r["short_id"], z); out = os.path.join(drive, "old2.zip")
        with zipfile.ZipFile(z) as a, zipfile.ZipFile(out, "w") as b:
            for m in a.namelist():
                if not m.endswith(".order"): b.writestr(m, a.read(m))
        SPL._row(SF.MADE, f"{fid}|{what}", short_id=str(PUB.drive_upload(out, f"old_{fid}_{sid}.zip")[0]), json=SPL._js({"sheet": sid})); os.remove(z); os.remove(out); n += 1
        for f in os.listdir(drive):
            if f.startswith(PB.sheet_name(fid, sid)[:-4] + "_") and len(f) == len(PB.sheet_name(fid, sid)) + 9: os.replace(os.path.join(drive, f), os.path.join(drive, PB.sheet_name(fid, sid)))
    return n


def test_the_ready_sheets_of_a_film_begun_on_main_are_not_bought_or_judged_again(tmp_path, monkeypatch, setting):
    import copy, json, os
    from tests.test_k30_faces import flowed
    from whatifs import paintfilm as PF, comicfilm as CF, models as M, setfilm as SF
    first, calls = flowed(tmp_path, monkeypatch, setting); had = len(calls); assert as_main_left_it("FLOWFILM")
    old = copy.deepcopy(first)
    for s in old["painted"]["sheets"]:
        s.pop("ready", None); s.pop("kept", None)
        for f in s["fields"]: old["painted"]["fields"].pop(f["name"], None)
    looked = []; monkeypatch.setattr(M, "ask_vision", lambda system, prompt, images, **k: looked.append(prompt) or {"ok": False, "fault": "x", "faces": [], "wrong": [True] * 4})
    p = next(d for _r, d in CF.papers() if d.get("id") == "FLOWFILM"); wd = str(tmp_path / "fresh"); os.makedirs(wd); SF._back(p, wd, "script")
    v = json.load(open(tmp_path / "film" / "voice.json"))
    got = PF.prepare(p, old, v, wd)
    assert len(calls) == had and not looked and all(s["ready"] for s in got["painted"]["sheets"]), (len(calls) - had, len(looked))
    assert all(json.loads(r["json"]).get("order") for w, r in SF._rows(p).items() if w.startswith("paint-"))      # from now on the normal rules
