"""23 Dec 2026: a second key for a YouTube channel of its own (G_REFRESH_YT) and the guard of the channel. The one Google key opens YouTube, the Sheet and
the mail; a channel made beside the old one is an account of its own, which may hold no Sheet and no mail. OFF by nature: without the new secret not one
request, key or word is another one than before. THE GUARD: Setup keeps a fingerprint of the channel it was run with (never the id); a film is sent only
while the key still opens that channel."""
import glob, os, re
import pytest
from whatifs import core, drift as DR, manage as MG, notify as NT, preflight as PF, publish as PUB, release as REL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CELL = "YT_CHANNEL_MARK"


class _A:
    def __init__(self, body, code=200): self._b, self.status_code, self.text = body, code, str(body)
    def json(self): return self._b


@pytest.fixture
def google(monkeypatch):
    """Google's sign-in as a stand-in: each key gives a pass with its own name. google.asked = the keys it was asked with; google.dead = keys it refuses."""
    w = type("W", (), {})(); w.asked, w.dead = [], set()
    def post(url, data=None, **k):
        rt = data["refresh_" + core.TK]; w.asked.append(rt)
        return _A({"error": "invalid_grant"}, 400) if rt in w.dead else _A({"access_" + core.TK: "pass-of-" + rt, "expires_in": 3600, "scope": ""})
    monkeypatch.setattr(core.requests, "post", post)
    monkeypatch.setattr(core, "_gtok", {k: {"v": None, "exp": 0, "scope": ""} for k in core._gtok})
    monkeypatch.setenv("G_REFRESH", "old"); monkeypatch.delenv("G_REFRESH_YT", raising=False); monkeypatch.delenv("G_REFRESH_DRIVE", raising=False)
    return w


def _sheet_asked_with(monkeypatch):
    seen = []; monkeypatch.setattr(core.requests, "request", lambda m, u, headers=None, **k: seen.append(headers["Authorization"]) or _A({"values": []}))
    st = core.SheetStore("x")
    try: st._req("GET", "/values/Settings!A1:B2")
    except Exception as e: assert seen, e
    return seen[0]


def test_without_the_new_key_one_pass_opens_everything_as_before(google, monkeypatch):
    assert core.gheaders() == {"Authorization": "Bearer pass-of-old"} == {"Authorization": "Bearer " + core.google_access()}
    assert _sheet_asked_with(monkeypatch) == "Bearer pass-of-old" and core.gdrive_headers() == {"Authorization": "Bearer pass-of-old"}
    assert google.asked == ["old", "old"]      # one for YouTube, Sheet and mail together, one for Drive: as it was


def test_with_the_new_key_youtube_alone_moves(google, monkeypatch):
    monkeypatch.setenv("G_REFRESH_YT", "new")
    assert core.gheaders() == {"Authorization": "Bearer pass-of-new"}
    assert _sheet_asked_with(monkeypatch) == "Bearer pass-of-old" and core.gdrive_headers() == {"Authorization": "Bearer pass-of-old"}


def test_the_mail_stays_with_the_old_key(google, monkeypatch):
    sent = []; monkeypatch.setenv("G_REFRESH_YT", "new"); monkeypatch.setattr(PUB, "FAKE", False); core.set_setting("OPERATOR_EMAIL", "owner@example.com"); ask = core.requests.post
    monkeypatch.setattr(PUB.requests, "post", lambda url, headers=None, **k: ask(url, **k) if "oauth2" in url else (sent.append((url, headers["Authorization"])) or _A({"id": "m1"})))
    PUB.email("x", "<p>x</p>"); assert sent and "gmail" in sent[0][0] and sent[0][1] == "Bearer pass-of-old"


def test_a_dead_new_key_is_told_as_itself_never_as_a_dead_sheet(google, monkeypatch):
    monkeypatch.setenv("G_REFRESH_YT", "new"); google.dead.add("new"); said, oob, rows = [], [], []
    monkeypatch.setattr(NT, "send", lambda kind, text, **k: said.append((kind, text, k.get("dedupe_key"))) or "A1"); monkeypatch.setattr(NT, "out_of_band", lambda *a, **k: oob.append(a))
    PF._google_signin(lambda n, ok, d="", critical=True: rows.append((n, ok, critical)))
    assert ("google sign-in", True, True) in rows and ("youtube sign-in", False, True) in rows and oob == []
    assert len(said) == 1 and "G_REFRESH_YT" in said[0][1] and "Sheet" not in said[0][1], said
    google.dead.clear(); rows.clear(); PF._google_signin(lambda n, ok, d="", critical=True: rows.append((n, ok, critical))); assert ("youtube sign-in", True, True) in rows
    monkeypatch.delenv("G_REFRESH_YT"); rows.clear(); PF._google_signin(lambda n, ok, d="", critical=True: rows.append((n, ok, critical))); assert [r[0] for r in rows] == ["google sign-in"]


# ------------------------------------------------------------------ the guard
@pytest.fixture(autouse=True)
def written_down(setting): setting("YT_CHANNEL_OURS", "UC-one")      # 24 Dec 2026: the id of our channel is written down before Setup marks it (tests/test_steady2_24dec.py holds the rest)

def _opens(monkeypatch, channel, old=None): monkeypatch.setitem(PUB.FAKE_FAULTS, "youtube", {"channel": channel, "channel_old": old or channel})

def _film(tmp_path):
    p = tmp_path / "film.mp4"; p.write_bytes(b"film"); return str(p)

def _went_up(monkeypatch, path):
    sent = []; keep = PUB._fake_put; monkeypatch.setattr(PUB, "_fake_put", lambda pl, nid, **k: sent.append(nid) if "sent" in k else None)
    try: PUB.yt_upload(path, "A title", "words", [], ledger=False, hd_gate=False, privacy="unlisted"); return sent
    finally: monkeypatch.setattr(PUB, "_fake_put", keep)

def _row(step): return next((r for r in core.store().rows("Setup_Status") if r.get("step") == step), None)


def test_setup_keeps_a_fingerprint_never_the_id(monkeypatch):
    _opens(monkeypatch, "UC-one"); PUB.mark_channel(); m = core.S(CELL)
    assert re.fullmatch(r"[0-9a-f]{16}", m) and "UC" not in str(_row("youtube_channel")) and _row("youtube_channel")["status"] == "\u2705"
    PUB.mark_channel(); assert core.S(CELL) == m


def test_the_setup_run_calls_it(monkeypatch):
    called = []; monkeypatch.setattr(PUB, "mark_channel", lambda: called.append(1)); MG.setup(); assert called == [1]


def test_the_marked_channel_gets_its_film(monkeypatch, tmp_path):
    _opens(monkeypatch, "UC-one"); PUB.mark_channel(); assert _went_up(monkeypatch, _film(tmp_path)) == ["FAKE_film.mp4"]


def test_a_key_of_another_channel_sends_nothing_and_he_is_told(monkeypatch, tmp_path):
    said = []; monkeypatch.setattr(NT, "send", lambda kind, text, **k: said.append((kind, k.get("dedupe_key"))) or "A1")
    _opens(monkeypatch, "UC-one"); PUB.mark_channel(); _opens(monkeypatch, "UC-two")
    with pytest.raises(PUB.WrongChannel): _went_up(monkeypatch, _film(tmp_path))
    assert not os.path.exists(PUB._fake_file("youtube", "FAKE_film.mp4")) and said == [("pipeline_stop", "pipeline_stop|wrong_channel")]


def test_a_later_setup_never_takes_another_channel_by_itself(monkeypatch):
    _opens(monkeypatch, "UC-one"); PUB.mark_channel(); m = core.S(CELL); _opens(monkeypatch, "UC-two"); PUB.mark_channel()
    assert core.S(CELL) == m and _row("youtube_channel")["status"] == "\u274c" and CELL in _row("youtube_channel")["detail"]
    core.set_setting(CELL, ""); core.set_setting("YT_CHANNEL_OURS", "UC-two"); PUB.mark_channel(); assert core.S(CELL) not in ("", m)      # the cell emptied and the new id written down = the move is meant


def test_the_old_channel_picked_again_at_the_new_sign_in_is_not_taken(monkeypatch):
    monkeypatch.setenv("G_REFRESH_YT", "new"); _opens(monkeypatch, "UC-one", old="UC-one"); PUB.mark_channel()
    assert core.S(CELL) == "" and _row("youtube_channel")["status"] == "\u274c" and "same channel" in _row("youtube_channel")["detail"]
    core.set_setting("YT_CHANNEL_OURS", "UC-two"); _opens(monkeypatch, "UC-two", old="UC-one"); PUB.mark_channel(); assert core.S(CELL) and _row("youtube_channel")["status"] == "\u2705"


def test_no_mark_yet_no_film_goes_and_it_is_said_once(monkeypatch, tmp_path):
    """JOB K30 G2 (before: the film went): with no channel marked nothing is uploaded."""
    lines = []; monkeypatch.setattr(PUB, "log", lambda t, *a, **k: lines.append(t)); _opens(monkeypatch, "UC-one")
    asked = []; monkeypatch.setattr(PUB, "channel_print", lambda *a, **k: asked.append(1))
    for _ in range(3):
        with pytest.raises(DR.QuotaHeld): _went_up(monkeypatch, _film(tmp_path))
    assert len([x for x in lines if "Setup" in x]) == 1 and asked == []      # nothing asked of YouTube, said once


@pytest.mark.parametrize("second", [False, True])
def test_youtube_does_not_say_which_channel(monkeypatch, tmp_path, second):
    """JOB K30 G2 (before: the one old key sent the film): with either key it waits, no try is counted."""
    _opens(monkeypatch, "UC-one", old="UC-zero"); PUB.mark_channel(); _opens(monkeypatch, "mute")
    if second: monkeypatch.setenv("G_REFRESH_YT", "new")
    with pytest.raises(DR.QuotaHeld): _went_up(monkeypatch, _film(tmp_path))


def test_what_youtube_answers_is_read_as_it_is(monkeypatch):
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {}); web = lambda b, c=200: monkeypatch.setattr(PUB.requests, "get", lambda url, **k: _A(b, c))
    web({"items": [{"id": "UC-one"}]}); a = PUB.channel_print(); web({"items": [{"id": "UC-two"}]}); assert a and PUB.channel_print() not in (a, "", None)
    web({"items": []}); assert PUB.channel_print() == ""; web({"error": {}}, 500); assert PUB.channel_print() is None; web({"error": {}}, 403); assert PUB.channel_print() is None
    monkeypatch.setattr(PUB.requests, "get", lambda *a, **k: (_ for _ in ()).throw(OSError("no line"))); assert PUB.channel_print() is None


def test_a_short_held_by_the_guard_keeps_its_tries(monkeypatch):
    """release.py: a held upload is no failed try; three of them would throw a finished Short away."""
    src = open(REL.__file__, encoding="utf-8").read(); assert re.search(r'type\(e\)\.__name__ in \("QuotaHeld", "WrongChannel", "ByHand"\)', src)      # 2 Jan 2027: nor is one refused because a person puts it up


# ------------------------------------------------------------------ where the key is known
WITHOUT = {"kit3d.yml": "draws: reads the Sheet and Drive, never YouTube", "ownmove.yml": "draws: reads the Sheet and Drive, never YouTube", "stage.yml": "draws: reads the Sheet and Drive, never YouTube", "google_signin.yml": "makes the keys itself", "sample.yml": "reads the Sheet and Drive, never YouTube", "upload_check.yml": "sends a dark clip: it never holds the key of our own channel (launch._ours)", "art_in.yml": "takes the handed-in painted pictures into Drive, never YouTube"}

def test_every_job_with_the_old_key_knows_the_new_one():
    """A job without it would read and write the OLD channel in silence."""
    for p in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")):
        t = open(p, encoding="utf-8").read(); n = len(re.findall(r"^ +G_REFRESH: \$\{\{ secrets\.G_REFRESH \}\}$", t, re.M)); m = len(re.findall(r"^ +G_REFRESH_YT: \$\{\{ secrets\.G_REFRESH_YT \}\}$", t, re.M))
        assert m == (0 if os.path.basename(p) in WITHOUT else n), p


def test_the_new_key_never_reaches_a_log(monkeypatch):
    from tools import package as PK, repair as RP
    monkeypatch.setenv("G_REFRESH_YT", "a-long-value-of-a-key"); assert "a-long-value" not in core.scrub("x a-long-value-of-a-key y") and "G_REFRESH_YT" in PK.SECRET_NAMES and "G_REFRESH_YT" in RP.SECRET_ENVS


def test_the_sign_in_page_offers_the_channel_link_only_when_asked(monkeypatch, capsys):
    from tools import google_signin as GS
    for k in ("G_CLIENT_ID", "G_CLIENT_KEY"): monkeypatch.setenv(k, "x")
    GS.link(); a = capsys.readouterr().out; assert "LINK 1 of 2" in a and "LINK 2 of 2" in a and "channel" not in a.lower().replace("youtube", "")
    GS.main(["channel"]); b = capsys.readouterr().out; links = re.findall(r"https://accounts\.google\.com\S+", b); assert len(links) == 2      # one run shows him both keys he still makes: the channel's, and the one that only sends mail
    assert "youtube.upload" in links[0] and "select_account" in links[0] and "gmail" not in links[0] and "spreadsheets" not in links[0]
    assert "gmail.send" in links[1] and not any(w in links[1] for w in ("youtube", "yt-analytics", "spreadsheets", "drive")) and "include_granted_scopes=false" in links[1]
    assert GS.key_name("https://www.googleapis.com/auth/youtube https://www.googleapis.com/auth/youtube.upload") == "G_REFRESH_YT"
    assert GS.key_name(" ".join(GS.SC)) == "G_REFRESH" and GS.key_name(" ".join(GS.SC_DRIVE)) == "G_REFRESH_DRIVE" and GS.key_name(" ".join(GS.SC_MAIL)) == "G_REFRESH_MAIL"


# ------------------------------------------------------------------ 24 Dec 2026: the key that only sends mail
def _swap(monkeypatch, granted):
    """The sign-in's second run with Google as a stand-in: the mails it sent, as (the pass it used, the text)."""
    import base64
    from tools import google_signin as GS
    for k, v in {"G_CLIENT_ID": "x", "G_CLIENT_KEY": "x", "OWNER_EMAIL": "owner@example.com", "G_REFRESH": "main-key"}.items(): monkeypatch.setenv(k, v)
    out = []
    def post(url, data=None, headers=None, json=None, **k):
        if "gmail" in url: out.append((headers["Authorization"], base64.urlsafe_b64decode(json["raw"]).decode())); return _A({"id": "m"})
        return _A({"access_" + GS.K: "pass-of-main"}) if data["grant_type"].startswith("refresh") else _A({"access_" + GS.K: "pass-of-new", "refresh_" + GS.K: "NEW-LONG-KEY", "scope": granted})
    monkeypatch.setattr(GS.requests, "post", post); GS.main(["http://localhost/?state=x&code=4%2FCODE-OF-HIS&scope=" + granted.replace(" ", "+")]); return out


def test_the_mail_key_has_its_own_name_and_never_takes_the_main_ones_place(monkeypatch, capsys):
    """Before this day such a key was called G_REFRESH: saved under that name it would have shut the Sheet and the channel."""
    from tools import google_signin as GS
    (by, text), = _swap(monkeypatch, GS.SC_MAIL[0]); assert "named G_REFRESH_MAIL." in text and by == "Bearer pass-of-new"      # sent with the new key itself: that mail in his box is the proof that it works
    said = capsys.readouterr().out; assert "NEW-LONG-KEY" not in said and "CODE-OF-HIS" not in said and "LINK 2" not in said


@pytest.mark.parametrize("which", ["SC_YT", "SC_DRIVE", "SC"])
def test_neither_a_new_key_nor_the_pasted_address_is_ever_printed(monkeypatch, capsys, which):
    from tools import google_signin as GS
    (_by, text), = _swap(monkeypatch, " ".join(getattr(GS, which))); said = capsys.readouterr().out; assert "NEW-LONG-KEY" in text and "NEW-LONG-KEY" not in said and "CODE-OF-HIS" not in said and "SUCCESS" in said


def test_the_mail_key_goes_to_the_tick_alone_and_is_hidden_everywhere(monkeypatch):
    from tools import package as PK, repair as RP
    n = {}
    for p in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")):
        c = open(p, encoding="utf-8").read().count("G_REFRESH_MAIL: ${{ secrets.G_REFRESH_MAIL }}")
        if c: n[os.path.basename(p)] = c
    t = open(os.path.join(ROOT, ".github", "workflows", "pipeline.yml"), encoding="utf-8").read(); assert n == {"pipeline.yml": 1} and t.index("cli tick") > t.index("G_REFRESH_MAIL") > t.index("  tick:")
    monkeypatch.setenv("G_REFRESH_MAIL", "a-long-value-of-a-key"); assert "a-long-value" not in core.scrub("x a-long-value-of-a-key y") and "G_REFRESH_MAIL" in PK.SECRET_NAMES and "G_REFRESH_MAIL" in RP.SECRET_ENVS


def test_the_tick_can_write_the_clocks_letter_at_all():
    """24 Dec 2026: it had neither the relay key nor the package that encrypts, so on the live machine the letter was never written, while every test was green."""
    t = open(os.path.join(ROOT, ".github", "workflows", "pipeline.yml"), encoding="utf-8").read(); tick = t[t.index("\n  tick:"):t.index("\n  owner_inbox:")]
    assert "WA_RELAY_KEY: ${{ secrets.WA_RELAY_KEY }}" in tick and re.search(r'pip install.*"cryptography', tick) and all(f"{k}: ${{{{ secrets.{k} }}}}" in tick for k in ("WA_TOKEN", "WA_PHONE_ID", "OWNER_WA", "G_CLIENT_ID", "G_CLIENT_KEY", "CF_KV_TOKEN"))
