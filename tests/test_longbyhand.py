"""JOB K16: a long drawn film that a person puts up from his phone (cell LONG_BY_HAND; whatifs/comicfilm.py by the parts of the Shorts' hand road). Offline, WI_FAKE=1, the other jobs' parts stood in."""
import datetime as dt, json, os, subprocess

import pytest

from whatifs import core, handback as HB, manage as MG, notify as NT, publicdoor as DOOR, publish as PUB, release as REL, setfilm as SF, setplan as SPL, shorts2 as SH, storyshort as ST
from whatifs import comicfilm as CF, spinoff as SPO
from tests.test_comicfilm import NOW, bought_drawings, road      # noqa: F401 - fixtures

@pytest.fixture(autouse=True)
def before_the_law(monkeypatch):
    """These tests were written for each kind's roads of before (MESSAGES_FEW_ON FALSE) and the morning message (DAILY_BRIEF_ON TRUE). Since 1 Jan 2027 (item 1882) the law of few messages ships: tests/test_messages_1jan.py."""
    for k, v in (("MESSAGES_FEW_ON", "FALSE"), ("DAILY_BRIEF_ON", "TRUE")): monkeypatch.setitem(core.DEFAULTS, k, (v, *core.DEFAULTS[k][1:]))


H = lambda h: dt.timedelta(hours=h)
TITLE = "The Kettle That Flew"


def row(fid): return next(r for r in core.store().rows("Specials") if r["id"] == fid)


def rec(fid): return CF._tried(fid)


def hand(fid): return rec(fid).get("hand") or {}


def cards(kind="post_film"): return [r for r in core.store().rows("Owner_Actions") if r["kind"] == kind]


def said(word): return [r for r in core.store().rows("Owner_Actions") if word in str(r.get("text"))]


def steps(text): return [l for l in text.split("\n") if l[:1].isdigit() and l[1:3] == ". "]


def master(fid): return os.path.join(PUB._fake_drive(), row(fid)["file"][6:])


def seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout
    return float(out.strip())


class Channel:
    """The channel as YouTube shows it, and every call that writes to it."""
    def __init__(self): self.list, self.sec, self.writes, self.asked, self.down = [], {}, [], 0, False

    def post(self, vid, title=TITLE, privacy="public", at=None, sec=60.0, name=None, description="", thumb=False, category="22"):
        at = at or NOW + H(2)
        PUB._fake_put("youtube", vid, sent={"snippet": {"title": title, "description": description, "categoryId": category}, "status": {"privacyStatus": privacy}},
                      at=core.iso(at), file={"name": name or f"{title}.mp4", "size": 1}, **({"thumbnail": "his.jpg"} if thumb else {}))
        self.list.insert(0, (vid, title, core.iso(at))); self.sec[vid] = sec


@pytest.fixture
def channel(road, monkeypatch, setting, tmp_path):
    setting("QUIET_HOURS_IST", "00:00-00:00"); setting("NOTIFY_NOW_MAX_PER_DAY", "50"); setting("PAUSED", "FALSE"); setting("TWO_SCREENS_ON", "TRUE"); setting("PHONE_SHAPE_ON", "TRUE"); setting("ANTI_MYTH_ON", "TRUE")      # as the Sheet ships them
    C = Channel()
    monkeypatch.setattr(SPO, "_publish_long", lambda path, title, desc, ep, kind="", tags=(), publish_at=None: road.up.append(("public", title, desc)) or {"yt_id": "vidPUB", "status": "POSTED"})      # as the real one answers

    def uploads():
        C.asked += 1
        if C.down: raise OSError("no line")
        return list(C.list)
    monkeypatch.setattr(PUB, "uploads", uploads)
    monkeypatch.setattr(PUB, "yt_duration_s", lambda v: C.sec.get(v))
    C.mails, C.renamed = [], []
    monkeypatch.setattr(PUB, "email", lambda subject, html, kind="essential": C.mails.append((subject, html)) or True)
    monkeypatch.setattr(PUB, "drive_rename", lambda fid, name: C.renamed.append((fid, name)) or True)
    for name in ("yt_schedule", "yt_set_privacy", "yt_finish", "yt_captions", "yt_playlist"):
        real = getattr(PUB, name); monkeypatch.setattr(PUB, name, lambda *a, _n=name, _r=real, **k: C.writes.append((_n, a[0])) or _r(*a, **k))
    monkeypatch.setattr(PUB, "yt_thumbnail", lambda vid, path: C.writes.append(("yt_thumbnail", vid, os.path.basename(path))) or True)
    return C


@pytest.fixture
def waiting(road, channel, setting):
    """A finished film that passed every check, handed to the person (cell LONG_BY_HAND public)."""
    def make(word="public"):
        setting("LONG_BY_HAND", word); r = CF.run(NOW); assert r["ok"], r
        fid = r["id"]; channel.film_s = seconds(master(fid))
        for c in cards(): core.store().update("Owner_Actions", "id", c["id"], {"created": core.iso(NOW)})      # the card's clock is the test's clock
        return fid
    return make


def post(channel, vid, **k):
    k.setdefault("sec", channel.film_s); channel.post(vid, **k)


# ------------------------------------------------------------------ point 1: the cell
def test_the_cells_ship_empty_and_no_money_cell_changes():
    D = core.DEFAULTS
    assert D["LONG_BY_HAND"][0] == "" and D["LONG_BY_HAND_STATE"][0] == "{}"
    assert (D["COMIC_FILM_MAX_INR"][0], D["HOUR_MAX_INR"][0], D["BUDGET_CEILING_INR"][0], D["SET_COST_MAX_INR"][0]) == ("450", "90", "6370", "976")


@pytest.mark.parametrize("typed,read", [("", ""), ("public", "public"), ("private", "private"), (" Public ", "public"), ("PRIVATE", "private")])
def test_the_two_words_are_read(setting, typed, read):
    setting("LONG_BY_HAND", typed); assert HB.long_word() == read


def test_a_wrong_word_is_empty_with_one_warn_line(setting, monkeypatch):
    lines = []; monkeypatch.setattr(HB, "log", lambda msg, level="INFO", *a: lines.append((level, msg)))
    setting("LONG_BY_HAND", "publik"); assert HB.long_word() == "" and HB.long_word() == "" and HB.long_word() == ""
    assert len(lines) == 1 and lines[0][0] == "WARN" and "LONG_BY_HAND" in lines[0][1]


# ------------------------------------------------------------------ point 2: the handover
def test_cell_empty_nothing_changes_at_all(road, channel, monkeypatch):
    copies = []; monkeypatch.setattr(CF, "_phone_copy", lambda *a, **k: copies.append(a))
    r = CF.run(NOW); assert r["ok"], r; fid = r["id"]
    assert [u[0] for u in road.up] == ["public"] and (row(fid)["status"], row(fid)["yt_id"]) == ("POSTED", "vidPUB")
    assert "hand" not in rec(fid) and cards() == [] and channel.renamed == [] and copies == []
    assert [w[0] for w in channel.writes] == ["yt_thumbnail", "yt_captions"]
    before = len(channel.writes), channel.asked, len(cards()), len(core.store().rows("Owner_Actions"))
    assert CF.by_hand_tick(NOW + H(100)) == 0 and HB.long_daily(NOW + H(100)) == ""
    assert (len(channel.writes), channel.asked, len(cards()), len(core.store().rows("Owner_Actions"))) == before and core.S("LONG_BY_HAND_STATE") == "{}"


def test_public_no_upload_one_card_one_mail(road, waiting, channel):
    fid = waiting(); r = row(fid)
    assert road.up == [] and r["status"] == SH.HAND_WAITS and not r["yt_id"] and hand(fid)["state"] == "wait"
    assert channel.renamed == [(r["file"][6:], SH.file_name(TITLE))] and hand(fid)["file"] == r["file"]      # the master itself serves
    c, = cards(); t = c["text"]; at = core.parse_iso(rec(fid)["at"])
    assert c["episode_id"] == fid and c["status"] == "OPEN" and len(t) <= 1500
    assert 1 <= len(steps(t)) <= 7 and [s[0] for s in steps(t)] == [str(i + 1) for i in range(len(steps(t)))]
    assert f"https://drive.google.com/file/d/{r['file'][6:]}/view" in t and core.channel_name() in t and "+" in t
    assert "Public" in t and f"{NT.his_time(at)} (India time)" in t and "ot made for kids" in t and "(older apps: Altered content): No" in t and "change nothing in it" in t and "Done" in t
    assert TITLE in t.split("\n")      # alone on its line, to be copied
    assert [v for _l, v in json.loads(c["buttons"])] == ["OK"]
    mail, = channel.mails; body = mail[1]
    assert f"<br>{TITLE}<br>" in body and all(s[:12] in body for s in steps(t)) and "whole text" not in body


def test_private_the_card_names_private_and_no_hour(road, waiting, channel):
    waiting("private"); c, = cards(); t = c["text"]
    assert road.up == [] and "Private" in t and "India time" not in t and "Public" not in t and TITLE in t.split("\n") and len(steps(t)) <= 7


def test_the_card_stays_whole_on_whatsapp_and_the_dashboard(road, waiting, channel):
    from whatifs import dash, plain
    waiting(); c, = cards()
    for shown in (NT.phone(c), dash._text(c)): assert TITLE in shown.split("\n") and all(s[:12] in shown for s in steps(c["text"]))
    assert "private" not in plain.words(c)["tap"]


@pytest.mark.parametrize("why", ["too big", "not plain H.264"])
def test_a_master_the_phone_cannot_use_gets_a_copy_beside_it(road, waiting, channel, monkeypatch, why):
    if why == "too big": monkeypatch.setattr(CF, "PHONE_BYTES", 10)
    else: monkeypatch.setattr(CF, "_plain_mp4", lambda streams: False)
    calls = []; real = subprocess.run

    def run(cmd, *a, **k):
        if "+faststart" in cmd and str(cmd[-1]).endswith(SH.file_name(TITLE)): calls.append(cmd)
        return real(cmd, *a, **k)
    monkeypatch.setattr(CF.subprocess, "run", run)
    fid = waiting(); served = hand(fid)["file"]
    assert len(calls) == 1 and served != row(fid)["file"] and f"/d/{served[6:]}/view" in cards()[0]["text"]
    copy = os.path.join(PUB._fake_drive(), served[6:]); assert CF._plain_mp4(CF._streams(copy)[0]) or why != "too big"
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0", copy], capture_output=True, text=True).stdout.split()
    assert probe == ["h264", "aac"] and os.path.exists(master(fid))


def test_what_counts_as_plain_h264_with_aac():
    v = {"codec_type": "video", "codec_name": "h264", "pix_fmt": "yuv420p"}; a = {"codec_type": "audio", "codec_name": "aac"}
    assert CF._plain_mp4([v, a])
    assert not CF._plain_mp4([dict(v, codec_name="vp9"), a]) and not CF._plain_mp4([dict(v, pix_fmt="yuv444p"), a]) and not CF._plain_mp4([v, dict(a, codec_name="opus")]) and not CF._plain_mp4([])
    assert CF.PHONE_BYTES == 900 * 10**6


def test_a_copy_that_fails_leaves_the_master_to_serve(road, waiting, channel, monkeypatch):
    monkeypatch.setattr(CF, "PHONE_BYTES", 10); real = subprocess.run

    def run(cmd, *a, **k):
        if "+faststart" in cmd and str(cmd[-1]).endswith(SH.file_name(TITLE)): raise subprocess.CalledProcessError(1, cmd)
        return real(cmd, *a, **k)
    monkeypatch.setattr(CF.subprocess, "run", run)
    fid = waiting(); assert hand(fid)["file"] == row(fid)["file"] and len(cards()) == 1


# ------------------------------------------------------------------ point 3: found
def test_found_as_public_the_pipeline_sets_what_is_missing_and_keeps_his_hour(road, waiting, channel):
    fid = waiting(); post(channel, "HANDpub0001", at=NOW + H(3))
    CF.by_hand_tick(NOW + H(4)); r = row(fid)
    assert (r["status"], r["yt_id"]) == ("POSTED", "HANDpub0001") and cards()[0]["status"] != "OPEN" and road.up == []
    got = PUB.yt_read("HANDpub0001"); plat = PUB._fake_get("youtube", "HANDpub0001")
    # RULES.md, first14 F9: chapters under 10 s after the one before are dropped, down to three
    assert got["description"].count("part ") == 3 and core.channel_name() in got["tags"] and got["category"] == "24" and got["language"] == "en"
    assert got["title"] == TITLE and got["privacy"] == "public" and plat["captions"] == "words.srt"
    assert [w for w in channel.writes if w[0] == "yt_thumbnail"] == [("yt_thumbnail", "HANDpub0001", "thumb_up.jpg")]
    assert not [w for w in channel.writes if w[0] in ("yt_schedule", "yt_set_privacy")]      # his hour
    assert core.parse_iso(rec(fid)["at"]) == NOW + H(3) and CF.hours()[fid] == rec(fid)["at"] and hand(fid)["state"] == "done"
    n = len(channel.writes); CF.by_hand_tick(NOW + H(5)); assert len(channel.writes) == n


def test_nothing_he_typed_is_overwritten(road, waiting, channel):
    fid = waiting(); post(channel, "HANDpub0002", description="my own words", thumb=True, category="10")
    CF.by_hand_tick(NOW + H(4)); got = PUB.yt_read("HANDpub0002")
    assert row(fid)["status"] == "POSTED" and got["description"] == "my own words" and got["category"] == "10" and got["title"] == TITLE
    assert not [w for w in channel.writes if w[0] == "yt_thumbnail"]


def test_found_as_private_it_is_opened_at_its_hour(road, waiting, channel):
    fid = waiting("private"); at = rec(fid)["at"]
    post(channel, "HANDprv0001", title="a name the app made", privacy="private", name=SH.file_name(TITLE))      # found by the file's name
    CF.by_hand_tick(NOW + H(1)); r = row(fid); fixed = PUB._fake_get("youtube", "HANDprv0001")["fixed"]
    assert (r["status"], r["yt_id"]) == ("POSTED", "HANDprv0001") and fixed["publish_at"] == at and fixed["privacy"] == "private"
    assert PUB.yt_read("HANDprv0001")["description"] and rec(fid)["at"] == at and cards()[0]["status"] != "OPEN" and road.up == []


def test_a_private_one_found_after_its_hour_gets_the_next_hour(road, waiting, channel):
    fid = waiting("private"); at = core.parse_iso(rec(fid)["at"]); late = at + H(1); post(channel, "HANDprv0002", privacy="private", at=late - H(1))
    CF.by_hand_tick(late); new = core.parse_iso(PUB._fake_get("youtube", "HANDprv0002")["fixed"]["publish_at"])
    assert new > late and core.parse_iso(rec(fid)["at"]) == new


def test_his_typed_address_is_the_second_way(road, waiting, channel, monkeypatch):
    from whatifs import shown as SHOWN
    fid = waiting(); post(channel, "HANDtyp0001", title="typed on the phone", name="other.mp4")
    monkeypatch.setattr(SHOWN, "_ask", lambda ids: {v: {"status": {"privacyStatus": "public"}} for v in ids})
    core.store().update("Specials", "id", fid, {"yt_id": "https://youtu.be/HANDtyp0001"}); CF.by_hand_tick(NOW + H(3))
    assert (row(fid)["status"], row(fid)["yt_id"]) == ("POSTED", "HANDtyp0001")


def test_what_is_not_surely_this_film_changes_nothing(road, waiting, channel):
    fid = waiting(); post(channel, "HANDoth0001", title=TITLE + " two", name="x.mp4"); post(channel, "HANDoth0002", at=NOW - H(72)); post(channel, "HANDoth0003", sec=channel.film_s + 30)
    CF.by_hand_tick(NOW + H(3)); assert row(fid)["status"] == SH.HAND_WAITS and not row(fid)["yt_id"] and channel.writes == []
    assert "HANDoth0003" in cards()[0]["text"]      # a doubt is one line on the card


def test_the_tick_of_the_pipeline_looks_and_the_daily_job_asks(road, waiting, channel, monkeypatch):
    import inspect
    got = []; monkeypatch.setattr(CF, "by_hand_tick", lambda now=None: got.append(1) or 0); monkeypatch.setattr(SF, "start", lambda now=None: False); MG.tick()
    assert got == [1] and "HB.long_daily()" in inspect.getsource(MG.learn)


# ------------------------------------------------------------------ point 4: not forgotten, never twice
def test_a_second_card_after_24_and_after_72_hours(road, waiting, channel):
    fid = waiting()
    for h, mails in ((23, 1), (25, 2), (50, 2), (73, 3), (90, 3)):
        CF.by_hand_tick(NOW + H(h)); assert len(channel.mails) == mails, h
    assert len(cards()) == 1 and int(cards()[0]["count"]) == 3 and row(fid)["status"] == SH.HAND_WAITS


def test_a_tapped_done_does_not_end_the_reminders_while_the_film_is_not_there(road, waiting, channel):
    waiting(); core.store().update("Owner_Actions", "id", cards()[0]["id"], {"status": "ANSWERED", "answer": "OK"})
    CF.by_hand_tick(NOW + H(25)); assert len(channel.mails) == 2 and cards()[0]["status"] == "OPEN"


def test_not_found_for_96_hours_the_program_uploads_it_once(road, waiting, channel):
    fid = waiting(); CF.by_hand_tick(NOW + H(95)); assert row(fid)["status"] == SH.HAND_WAITS
    CF.by_hand_tick(NOW + H(97))
    assert row(fid)["status"] == DOOR.NO_VERDICT and hand(fid)["state"] == "program" and cards()[0]["status"] != "OPEN" and CF.due(NOW + H(97)) == "send"
    r = CF.run(NOW + H(97)); assert r["ok"] and [u[0] for u in road.up] == ["public"] and row(fid)["status"] == "POSTED"
    for h in (98, 120, 200): CF.by_hand_tick(NOW + H(h)); CF.run(NOW + H(h)) if CF.due(NOW + H(h)) == "send" else None
    assert len([u for u in road.up if TITLE == u[1]]) == 1 and len(said("uploads it itself")) == 1 and "\n" not in said("uploads it itself")[0]["text"]
    assert hand(fid)["state"] == "program" and rec(fid)["at"]


def test_a_channel_that_cannot_be_read_uploads_nothing(road, waiting, channel):
    fid = waiting(); channel.down = True; CF.by_hand_tick(NOW + H(97)); assert row(fid)["status"] == SH.HAND_WAITS and road.up == []
    channel.down = False; CF.by_hand_tick(NOW + H(98)); assert row(fid)["status"] == DOOR.NO_VERDICT
    channel.down = True; CF.run(NOW + H(99)); assert road.up == [] and row(fid)["status"] == DOOR.NO_VERDICT


def test_found_right_before_the_program_uploads_it_is_not_uploaded(road, waiting, channel):
    fid = waiting(); CF.by_hand_tick(NOW + H(97)); post(channel, "HANDlat0001", at=NOW + H(97))
    CF.run(NOW + H(98)); assert road.up == [] and (row(fid)["status"], row(fid)["yt_id"]) == ("POSTED", "HANDlat0001")


def test_found_later_beside_the_programs_upload_ours_stays_and_one_card_says_so(road, waiting, channel):
    fid = waiting(); CF.by_hand_tick(NOW + H(97)); CF.run(NOW + H(97))
    PUB._fake_put("youtube", "vidPUB", sent={"snippet": {"title": TITLE}, "status": {"privacyStatus": "public"}})
    post(channel, "HANDdup0001", privacy="private", at=NOW + H(100))
    for h in (101, 110, 130): CF.by_hand_tick(NOW + H(h))
    c, = [x for x in cards("film_changed")]; assert "stays: https://youtu.be/vidPUB" in c["text"] and "studio.youtube.com/video/HANDdup0001" in c["text"]
    assert row(fid)["yt_id"] == "vidPUB" and not [w for w in channel.writes if w[1] == "HANDdup0001"]


def test_his_public_one_beside_our_still_hidden_one_stays_and_ours_never_opens(road, waiting, channel):
    fid = waiting(); CF.by_hand_tick(NOW + H(97)); CF.run(NOW + H(97))
    PUB._fake_put("youtube", "vidPUB", sent={"snippet": {"title": TITLE}, "status": {"privacyStatus": "private", "publishAt": core.iso(NOW + H(200))}})
    post(channel, "HANDdup0002", at=NOW + H(100)); CF.by_hand_tick(NOW + H(101))
    c, = cards("film_changed"); assert "stays: https://youtu.be/HANDdup0002" in c["text"] and "studio.youtube.com/video/vidPUB" in c["text"]
    assert row(fid)["yt_id"] == "HANDdup0002" and ("yt_set_privacy", "vidPUB") in channel.writes and PUB.yt_read("HANDdup0002")["description"]


def test_found_twice_one_stays_and_one_card_says_which(road, waiting, channel):
    fid = waiting(); post(channel, "HANDtwo0001", at=NOW + H(1)); post(channel, "HANDtwo0002", at=NOW + H(2))
    CF.by_hand_tick(NOW + H(3)); CF.by_hand_tick(NOW + H(10))
    c, = cards("film_changed"); keep = row(fid)["yt_id"]; drop = ({"HANDtwo0001", "HANDtwo0002"} - {keep}).pop()
    assert keep == "HANDtwo0001" and f"stays: https://youtu.be/{keep}" in c["text"] and f"studio.youtube.com/video/{drop}" in c["text"]
    assert not [w for w in channel.writes if w[1] == drop]


def test_the_upload_ledger_the_month_and_the_distance_see_it(road, waiting, channel):
    fid = waiting(); post(channel, "HANDled0001", at=NOW + H(3)); CF.by_hand_tick(NOW + H(4))
    led, = [x for x in core.store().rows(PUB.LEDGER) if x["yt_id"] == "HANDled0001"]
    assert led["kind"] == "long" and led["file_sha"] == row(fid)["sha"] and led["public_at"]
    mk = row(fid)["ts"][:7]; assert DOOR._comps_public(mk, "setfilm", "", "comic") == 1
    assert (fid, NOW + H(3)) in REL.outs()


def two_waiting(n=2, word="wait"):
    for i in range(n):
        core.store().append("Specials", [{"id": f"SCw{i}", "kind": "setfilm", "format": "comic", "title": f"Waits {i}", "status": SH.HAND_WAITS, "ts": core.iso(NOW - H(i + 1)), "file": "drive:w", "yt_id": ""}])
        SPL._row(CF.SENDS, f"SCw{i}|send", NOW, json=SPL._js({"hand": {"state": word, "since": core.iso(NOW), "title": f"Waits {i}", "sec": 30, "file": "drive:w"}, "at": core.iso(NOW + H(24 * (i + 1)))}))


@pytest.mark.parametrize("n,cell,room", [(1, "public", True), (2, "public", False), (2, "private", False), (2, "", True)])
def test_at_most_two_wait(setting, n, cell, room):
    setting("COMIC_ON", "TRUE"); setting("LONG_BY_HAND", cell); two_waiting(n); assert CF.room(NOW) is room


def test_a_third_film_is_not_handed_over_while_two_wait(road, waiting, channel, setting):
    fid = waiting(""); assert road.up
    core.store().update("Specials", "id", fid, {"status": DOOR.NO_VERDICT, "yt_id": ""}); road.up.clear(); setting("LONG_BY_HAND", "public"); two_waiting(2)
    assert CF.unsent(NOW) is None and CF.send(row(fid), False, NOW)["status"] == DOOR.NO_VERDICT and road.up == [] and cards() == []


def test_a_joined_film_waits_its_turn_too_and_holds_no_other_job_up(setting):
    from whatifs import hourfilm as HF
    core.store().append("Specials", [{"id": "SChr", "kind": "setfilm", "format": "hour", "title": "An hour", "status": DOOR.NO_VERDICT, "ts": core.iso(NOW), "file": "drive:h", "yt_id": ""}])
    DOOR.record("SChr", "pass", {}, "d"); setting("LONG_BY_HAND", "public"); two_waiting(1); assert HF.unsent(NOW)["id"] == "SChr"
    core.store().update("Specials", "id", "SCw0", {"status": "POSTED"}); two = [{"id": f"SCx{i}", "kind": "setfilm", "format": "comic", "title": "W", "status": SH.HAND_WAITS, "ts": core.iso(NOW), "file": "drive:w", "yt_id": ""} for i in range(2)]
    core.store().append("Specials", two)
    for r in two: SPL._row(CF.SENDS, f"{r['id']}|send", NOW, json=SPL._js({"hand": {"state": "wait"}}))
    assert HF.unsent(NOW) is None


def test_after_the_program_takes_over_the_phones_copy_leaves_the_drive(road, waiting, channel, monkeypatch):
    monkeypatch.setattr(CF, "PHONE_BYTES", 10); fid = waiting(); copy = hand(fid)["file"]; assert copy != row(fid)["file"]
    CF.by_hand_tick(NOW + H(97)); assert not os.path.exists(os.path.join(PUB._fake_drive(), copy[6:])) and os.path.exists(master(fid))


def test_two_waiting_films_get_two_days(setting):
    setting("LONG_BY_HAND", "public"); first = core.parse_iso(CF.publish_slot(NOW))
    core.store().append("Specials", [{"id": "SCw0", "kind": "setfilm", "format": "comic", "title": "W", "status": SH.HAND_WAITS, "ts": core.iso(NOW), "file": "drive:w", "yt_id": ""}])
    SPL._row(CF.SENDS, "SCw0|send", NOW, json=SPL._js({"hand": {"state": "wait"}, "at": core.iso(first)}))
    assert core.parse_iso(CF.publish_slot(NOW)).astimezone(MG.ET).date() != first.astimezone(MG.ET).date()


def test_a_films_hand_record_is_kept_by_the_ordinary_send(setting):
    SPL._row(CF.SENDS, "SCk|send", NOW, json=SPL._js({"hand": {"state": "program"}}))
    CF._try("SCk", {"n": 0}, NOW); assert rec("SCk") == {"n": 0, "hand": {"state": "program"}}


# ------------------------------------------------------------------ point 6: a pause, and both roads at once
def test_in_a_pause_found_but_nothing_written_and_nothing_uploaded(road, waiting, channel, setting):
    fid = waiting("private"); setting("PAUSED", "TRUE")
    CF.by_hand_tick(NOW + H(25)); CF.by_hand_tick(NOW + H(100)); assert len(channel.mails) == 1 and row(fid)["status"] == SH.HAND_WAITS and channel.writes == []
    post(channel, "HANDpau0001", privacy="private"); CF.by_hand_tick(NOW + H(101))
    assert row(fid)["yt_id"] == "HANDpau0001" and cards()[0]["status"] != "OPEN" and channel.writes == []
    setting("PAUSED", "FALSE"); CF.by_hand_tick(NOW + H(102))
    assert row(fid)["status"] == "POSTED" and PUB._fake_get("youtube", "HANDpau0001")["fixed"]["publish_at"]


def test_a_private_one_he_opens_himself_before_the_pipeline_could_has_his_hour(road, waiting, channel, setting):
    fid = waiting("private"); setting("PAUSED", "TRUE"); post(channel, "HANDpau0002", privacy="private"); CF.by_hand_tick(NOW + H(1))
    PUB._fake_put("youtube", "HANDpau0002", fixed={"privacy": "public"}); setting("PAUSED", "FALSE"); CF.by_hand_tick(NOW + H(2))
    assert row(fid)["status"] == "POSTED" and core.parse_iso(rec(fid)["at"]) == NOW + H(2) and not [w for w in channel.writes if w[0] == "yt_schedule"]


def test_both_cells_at_once_each_road_takes_its_own(road, waiting, channel, setting):
    setting("POST_BY_HAND_ON", "TRUE"); fid = waiting()
    core.store().append("Specials", [{"id": "SHshort", "kind": "short", "title": "A Short of ours", "status": SH.HAND_WAITS, "slate": ST.MARK + "x", "made": core.iso(NOW), "ts": core.iso(NOW), "file": "drive:s", "sec": 40, "yt_id": ""}])
    core.store().append("Specials", [{"id": "SCnv", "kind": "setfilm", "format": "comic", "title": "Waits for its job", "status": DOOR.NO_VERDICT, "ts": core.iso(NOW), "file": "drive:n", "yt_id": ""}])
    DOOR.record("SCnv", "pass", {}, "d")
    assert REL.by_phone(core.now_utc() + H(30)) == 0 and row("SCnv")["status"] == DOOR.NO_VERDICT and len(cards()) == 1 and hand(fid)["state"] == "wait"
    post(channel, "HANDbot0001", at=NOW + H(1)); SH.posted_by_hand(NOW + H(3)); assert row(fid)["status"] == SH.HAND_WAITS and row("SHshort")["status"] == SH.HAND_WAITS
    CF.by_hand_tick(NOW + H(3)); assert row(fid)["yt_id"] == "HANDbot0001" and row("SHshort")["status"] == SH.HAND_WAITS and not row("SHshort")["yt_id"]


def test_the_money_stops_untouched(road, waiting, channel):
    fid = waiting(); spent = len(core.store().rows("Cost_Log")); money = {k: core.S(k) for k in ("COMIC_FILM_MAX_INR", "BUDGET_CEILING_INR", "COMIC_KEEP_INR", "HOUR_MAX_INR", "MONTH_CAP_OVERRIDES")}
    CF.by_hand_tick(NOW + H(25)); post(channel, "HANDmon0001"); CF.by_hand_tick(NOW + H(30))
    assert row(fid)["status"] == "POSTED" and len(core.store().rows("Cost_Log")) == spent and money == {k: core.S(k) for k in money}


# ------------------------------------------------------------------ point 5: may the program upload them again
def film(i, views, by="person", ago=40, covered=7, form="comic"):
    """A public long film with its figures on tab Lifetime; by: who put it up ("" = nobody asked anybody)."""
    fid = f"SCf{i}"; up = NOW - dt.timedelta(days=ago)
    core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": form, "title": f"F{i}", "status": "POSTED", "ts": core.iso(up), "yt_id": f"yt{i}"}])
    if by: SPL._row(CF.SENDS, f"{fid}|send", NOW, json=SPL._js({"hand": {"state": "done" if by == "person" else "program", "by": by}}))
    src = json.dumps({"SUBSCRIBER": [[0, views, 0]]}) if views is not None else ""
    core.store().append("Lifetime", [{"yt_id": f"yt{i}", "video_key": fid, "kind": "long", "published": core.iso(up), "sources": src, "days": json.dumps([[0, (views or 0) - 1, 0], [6, 1, 0], [7, 10**6, 0]]), "covered": covered}])
    return fid


def state(): return json.loads(core.S("LONG_BY_HAND_STATE") or "{}")


def test_four_films_by_hand_with_figures_open_one_trial(setting):
    setting("LONG_BY_HAND", "public")
    for i in range(3): film(i, 100, ago=40 - i)
    film(3, 100, ago=30, covered=6)
    assert HB.long_daily(NOW) == "" and HB.step("long") == 1      # no figure = wait
    film(4, 100, ago=20); assert HB.long_daily(NOW) == "draft" and HB.step("long") == 2
    assert HB.long_daily(NOW + H(24)) == "draft" and core.S("LONG_BY_HAND") == "public"


def test_the_trial_film_goes_up_as_a_private_draft_and_a_card_asks_a_person_to_publish_it(road, channel, setting):      # AG8 (2 Jan 2027): between by hand and by program stands the draft
    setting("LONG_BY_HAND", "public")
    for i in range(4): film(i, 100, ago=40 - i)
    HB.long_daily(NOW); r = CF.run(NOW); fid = r["id"]
    assert [u[0] for u in road.up] == ["private"] and row(fid)["status"].startswith("PRIVATE (draft") and state()["film"] == fid
    assert len(cards()) == 1 and "set Visibility to Public" in cards()[0]["text"]


def judged(views, setting, covered=7):
    setting("LONG_BY_HAND", "public")
    for i, v in enumerate((300, 600, 900, 1200)): film(i, v, ago=60 - i)      # the middle of the four: 750
    assert HB.long_daily(NOW - dt.timedelta(days=30)) == "draft"
    if views >= 250:
        for j in range(2):
            st = state(); st["film"] = f"SCf{10 + j}"; st["trials"] = (st.get("trials") or []) + [f"SCf{10 + j}"]; core.set_setting("LONG_BY_HAND_STATE", json.dumps(st))
            film(10 + j, views, by="program", ago=20 - j, covered=7); assert HB.long_daily(NOW - dt.timedelta(days=5)) == "draft"
    else:
        st = state(); st["film"] = "SCf10"; st["trials"] = ["SCf10"]; core.set_setting("LONG_BY_HAND_STATE", json.dumps(st))
        film(10, views, by="program", ago=20, covered=7); assert HB.long_daily(NOW - dt.timedelta(days=5)) == "draft"
    st = state(); st["film"] = "SCf9"; st["trials"] = (st.get("trials") or []) + ["SCf9"]; core.set_setting("LONG_BY_HAND_STATE", json.dumps(st))
    film(9, views, by="", ago=10, covered=covered)
    return HB.long_daily(NOW)


def test_a_third_or_more_empties_the_cell_and_tells_him_in_one_line(setting):
    assert judged(250, setting) == "yes" and core.S("LONG_BY_HAND") == ""
    c, = [x for x in said("long film") if "nothing" in str(x.get("text")).lower()]; assert "\n" not in c["text"]
    assert HB.long_daily(NOW + H(24)) == ""


def test_less_than_a_third_stays_by_hand_and_is_asked_again_after_30_days(setting):
    assert judged(249, setting) == "no" and core.S("LONG_BY_HAND") == "public" and len(said("long film")) == 2
    assert HB.long_daily(NOW + dt.timedelta(days=29)) == "" and HB.long_daily(NOW + dt.timedelta(days=31)) == "draft"


def test_a_trial_without_seven_days_of_figures_waits(setting):
    assert judged(5000, setting, covered=6) == "wait" and core.S("LONG_BY_HAND") == "public"


def test_the_programs_late_upload_is_the_trial_and_no_other_film_is_spent(setting):
    setting("LONG_BY_HAND", "public")
    for i in range(4): film(i, 100, ago=60 - i)
    assert HB.long_daily(NOW - dt.timedelta(days=30)) == "draft"
    assert HB.long_trial("SCf7") is True and HB.long_trial("SCf8") is False
    assert "SCf7" in (state().get("trials") or []) and HB.step("long") == 2


def test_a_pause_judges_nothing(setting):
    setting("LONG_BY_HAND", "public"); setting("PAUSED", "TRUE")
    for i in range(4): film(i, 100)
    assert HB.long_daily(NOW) == "" and core.S("LONG_BY_HAND_STATE") == "{}"


def test_the_shorts_way_back_is_as_it_was_beside_it(setting):
    setting("LONG_BY_HAND", "public"); setting("POST_BY_HAND_ON", "TRUE")
    for i in range(4): film(i, 100, ago=40 - i)
    HB.long_daily(NOW); assert core.S("POST_BY_HAND_STATE") == "{}" and HB.daily(NOW) == "" and HB.step("long") == 2


def test_a_long_film_put_up_with_title_and_file_name_changed_is_found_and_never_uploaded_twice(road, waiting, channel):
    fid = waiting(); CF._hand_keep(fid, dict(hand(fid), sec=600.0), NOW)
    post(channel, "HANDnew0001", title="Another name altogether", name="clip.mp4", sec=600.7)
    for h in (3, 100, 130): CF.by_hand_tick(NOW + H(h))
    assert row(fid)["yt_id"] == "HANDnew0001" and road.up == []
