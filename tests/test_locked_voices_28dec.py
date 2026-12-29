"""THE LOCKED ROAD of a voices card (28 Dec 2026): the repository, its logs and its artifacts are public, a film's words are not. The card carries voice, steadiness, length and a
fingerprint of each line; the words reach BUY locked for that one run, every take leaves it locked. Made-up words, no key, no network."""
import base64, json, os, re, types
import pytest
import yaml
from whatifs import core, samplekinds as SK, samples as SMP
from tests.test_m0_samples import SAMPLE_YML, Hub, Seller, _ledger, _run, _worth, world  # noqa: F401 (world: the fixture)

LINES = ["[low] The lantern keeper counts the marbles twice.", "Up.", "Nobody painted the seventh staircase!", "Forty wooden geese march past the bakery."]
SALT = "5a" * 32


def _open(n=4, card_id="voice-act-lock1", **kw):
    return {"card_id": card_id, "step": "voices", "prev_runs": [], "items": [{"key": f"t{i:03d}", "kind": "voice_el_v4", "text": LINES[i % 4], "voice": "Brian", "stability": 0.4, **kw} for i in range(n)]}


def locked_card(card, salt, pub):
    """(the public card, what goes into the box) of an open voices card: the words become length and fingerprint. As the PC that holds the words makes it; `pub`: its own public half."""
    said = " ".join(i["text"] for i in card["items"]).lower(); names = re.split(r"[^a-z]+", card["card_id"])
    if any(len(w) > 4 and w in said for w in names): raise SMP.Refused("the card's name holds a word of its lines")
    items = [dict({k: v for k, v in i.items() if k != "text"}, chars=len(i["text"]), fp=SMP.fingerprint(salt, i["key"], i["text"])) for i in card["items"]]
    return dict(card, locked=True, items=items), {"salt": salt, "words": {i["key"]: i["text"] for i in card["items"]}, "pub": pub}


@pytest.fixture
def pc(tmp_path, monkeypatch):
    """This PC's key pair, and the run's own: its private half in RUNNER_TEMP, its public half where the workflow uploads it."""
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path / "rt")); mine = tmp_path / "pc"; SMP.key_pair(str(mine / "key.pem"), str(mine / "pub.pem"))
    return types.SimpleNamespace(key=str(mine / "key.pem"), pub=open(mine / "pub.pem", encoding="utf-8").read())


class Talks(Seller):
    """The fake seller whose extra repeats the words, as the real one's word timings do."""
    def __call__(self, kind, text, **kw):
        kw.pop("stability", None); a = super().__call__(kind, text, **kw); self.calls[-1]["text"] = text
        return dict(a, state="paid", usd=len(text) * 8e-5, data=b"RIFF" + text.encode(), extra=[{"characters": list(text), "said": text}], why="")


def _whole(world, pc, card, seller=None, hub=None, spoil=None):
    """The run as the workflow runs it: gate, lock, box, buy. The public tree is what lies in its folders."""
    from tests.test_m0_samples import _gate
    pub, words = locked_card(card, SALT, pc.pub); g, gh, _p = _gate(world, hub or Hub({}), card=pub); out = str(world.tmp / "out")
    if not g["go"]: return g, gh, None
    assert SMP.main(["lock", out]) == 0
    if spoil: spoil(words)
    os.makedirs(SMP._own(""), exist_ok=True); open(SMP._own("box.bin"), "wb").write(SMP.seal(json.dumps(words).encode(), open(os.path.join(out, "lock", "pub.pem"), encoding="utf-8").read()))
    real, SK.call = SK.call, seller or Talks()
    try: SMP.main(["buy", out, str(world.tmp / "prev"), out])      # the very command of the workflow
    finally: SK.call = real
    return g, gh, json.load(open(os.path.join(out, "ledger", "ledger.json"), encoding="utf-8"))


def _found(blob):
    """Which of the lines, or of their longer words, stand in these bytes: plainly, in base64 or in UTF-16 (a line of three letters is looked for in readable files only: chance puts it into locked ones)."""
    low = blob.lower(); hit = []
    for w in {w for l in LINES for w in [l] + [x for x in l.replace("[", " ").replace("]", " ").replace(".", " ").replace("!", " ").split() if len(x) > 5]}:
        b = w.encode(); b = b if len(b) > 5 or blob.isascii() else b"\0" + b + b"\0never"; b64 = [base64.b64encode(b"x" * k + b)[4 if k else 0:-4] for k in (0, 1, 2)]
        if b.lower() in low or (len(w) > 5 and w.lower().encode("utf-16-le") in low) or any(len(x) > 7 and x in blob for x in b64): hit.append(w)
    return hit


def _public(world, capsys):
    """Everything a stranger can open: each path sample.yml uploads, by name and content, the step outputs, the summary page and the log."""
    root, seen = str(world.tmp), []
    ups = [s for j in yaml.safe_load(open(SAMPLE_YML, encoding="utf-8"))["jobs"].values() for s in j["steps"] if str(s.get("uses", "")).startswith("actions/upload-artifact")]
    for p in {p for s in ups for p in s["with"]["path"].split()} | {"branch/samples/card.json"}:
        for d, _s, f in os.walk(os.path.join(root, p)) if os.path.isdir(os.path.join(root, p)) else [(os.path.dirname(os.path.join(root, p)), [], [os.path.basename(p)] if os.path.isfile(os.path.join(root, p)) else [])]:
            for n in f: seen.append((n, open(os.path.join(d, n), "rb").read()))
    for n in ("gh_out", "gh_sum"):
        if (world.tmp / n).exists(): seen.append((n, (world.tmp / n).read_bytes()))
    o = capsys.readouterr(); return seen + [("log", (o.out + o.err).encode())]


def test_no_word_of_the_card_stands_in_anything_the_run_shows(world, pc, monkeypatch, capsys):
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(world.tmp / "gh_sum")); seller = Talks(); g, gh, L = _whole(world, pc, _open(), seller)
    assert g["go"] and gh["locked"] == "true" and [r["state"] for r in L["rows"]] == ["paid"] * 4 and [c["text"] for c in seller.calls] == LINES
    seen = _public(world, capsys); names = [n for n, _b in seen]
    assert {"card.json", "gate.json", "ledger.json", "pub.pem", "t000.wav.lock", "t000.json.lock", "log"} <= set(names), names
    for n, b in seen: assert _found(b) == [] and _found(n.encode()) == [], (n, _found(b))
    assert not [n for n in names if n.startswith("t0") and not n.endswith(".lock")]
    key = open(SMP._own("key.pem"), encoding="utf-8").read(); assert not [n for n, b in seen if b"PRIVATE KEY" in b] and "PRIVATE KEY" in key
    got = SMP.unseal(open(world.tmp / "out" / "bought" / "t002.wav.lock", "rb").read(), pc.key); assert got == b"RIFF" + LINES[2].encode()      # this PC opens it
    assert json.loads(SMP.unseal(open(world.tmp / "out" / "bought" / "t002.json.lock", "rb").read(), pc.key))[0]["said"] == LINES[2]
    try: assert LINES[2].encode() not in SMP.unseal(open(world.tmp / "out" / "bought" / "t002.wav.lock", "rb").read(), SMP._own("key.pem"))      # nobody else: refused, or noise
    except SMP.Refused: pass


def test_the_search_would_find_them(world, pc):
    """The test's own eyes: the same words in the open are found, plainly, in base64 and in UTF-16."""
    t = LINES[0]
    for b in (t.encode(), base64.b64encode(b"ab" + t.encode()), t.encode("utf-16-le"), b"x lantern x"): assert _found(b), b


def test_a_short_line_cannot_be_guessed_from_its_fingerprint(pc):
    a, w = locked_card(_open(), SALT, pc.pub); b, _w = locked_card(_open(), "77" * 32, pc.pub); c = json.loads(json.dumps(a))
    assert a["items"][1]["fp"] != b["items"][1]["fp"] and SALT not in json.dumps(c) and w["salt"] == SALT and a["items"][1]["chars"] == 3
    assert set(a["items"][0]) == {"key", "kind", "voice", "stability", "chars", "fp"} and SMP.check_card(a, {}) == []


@pytest.mark.parametrize("how, want", [("other", "are not the card's"), ("missing", "are not the card's"), ("salt", "are not the card's"), ("pub", "cannot be locked")])
def test_other_words_than_the_cards_buy_nothing(world, pc, how, want):
    def spoil(w):
        if how == "other": w["words"]["t003"] = "Forty wooden geese march past the bakerz."
        elif how == "missing": del w["words"]["t001"]
        elif how == "salt": w["salt"] = "00" * 32
        else: w["pub"] = "no certificate"
    s = Talks()
    with pytest.raises(SMP.Refused, match=want) as e: _whole(world, pc, _open(), s, spoil=spoil)
    assert s.calls == [] and _found(str(e.value).encode()) == []


def test_a_box_for_another_run_is_refused_and_no_box_means_no_purchase(world, pc, monkeypatch):
    out = str(world.tmp / "out"); SMP.main(["lock", out]); open(SMP._own("box.bin"), "wb").write(SMP.seal(b"{}", pc.pub))
    with pytest.raises(SMP.Refused, match="does not open"): SMP.read_box()
    now = [0.0]; monkeypatch.setattr(SMP.time, "sleep", lambda s: now.__setitem__(0, now[0] + s)); asked = []
    got = types.SimpleNamespace(status_code=404, content=b""); monkeypatch.setenv("GITHUB_RUN_ID", "77"); monkeypatch.setenv("GITHUB_REPOSITORY", "a/b"); monkeypatch.setenv("GH_TOKEN", "tok")
    get = lambda url, **k: (asked.append((url, k["params"])), got)[1]
    with pytest.raises(SMP.Refused, match="no locked words came"): SMP.wait_box(get=get, now=lambda: now[0])
    assert asked[0] == ("https://api.github.com/repos/a/b/contents/box.bin", {"ref": "samplebox-77"}) and 300 <= now[0] <= 660
    got.status_code, got.content = 200, b"LOCKED"; SMP.wait_box(get=get, now=lambda: now[0]); assert open(SMP._own("box.bin"), "rb").read() == b"LOCKED"


@pytest.mark.parametrize("change, want", [(dict(text="Nobody painted it"), "not a field of an item: text"), (dict(fp="xx"), "fp:"), (dict(chars=0), "chars:"), (dict(chars=501), "chars:"), (dict(chars=True), "chars:"),
                                          (dict(key="the-lantern"), "key of a locked card"), (dict(kind="pic_google"), "voice takes only")])
def test_a_locked_card_is_checked_field_by_field(pc, change, want):
    c, _w = locked_card(_open(1), SALT, pc.pub); c["items"][0].update(change); assert any(want in p for p in SMP.check_card(c, {})), SMP.check_card(c, {})


def test_only_a_voices_card_is_locked_and_an_open_card_is_as_before(pc):
    c, _w = locked_card(_open(1), SALT, pc.pub); assert any("locked:" in p for p in SMP.check_card(dict(c, locked="yes"), {}))
    assert any("locked:" in p for p in SMP.check_card(dict(c, step="r1s1"), {})) and SMP.check_card(_open(2), {}) == []
    assert any("fp" in p for p in SMP.check_card(dict(c, items=_open(1)["items"]), {}))      # locked, but its words lie open
    with pytest.raises(SMP.Refused): locked_card(_open(1, card_id="voice-act-lantern"), SALT, pc.pub)      # a word of the film in the card's own name


# ------------------------------------------------------------------ the count by letters
def test_a_take_counts_by_its_letters_and_a_tenth(world, pc):
    hub = Hub({104: _run(ledger=_ledger(104, card="voice-act-23dec", step="voices", rows=_worth(86.14)), step="voices")})      # 13.86 left: at the bound two takes
    card = _open(27); g, _gh, L = _whole(world, pc, card, hub=hub); assert g["go"] and g["ceiling_inr"] == pytest.approx(13.86) and [r["state"] for r in L["rows"]] == ["paid"] * 27
    assert L["rows"][0]["bound_usd"] == pytest.approx(len(LINES[0]) * 0.08 / 1000 * 1.1, abs=2e-6) and SMP.count_inr(L) <= 13.86


def test_the_count_follows_the_live_price_and_never_falls_under_the_tables(world):
    n = 1000; assert SMP.take_usd("voice_el_v4", n) == pytest.approx(0.088)
    for cell, want in (("0.10", 0.11), ("0.01", 0.088)):
        world.core.set_setting("PRICE_ELEVEN_V4_USD_1K", cell); world.core._settings_cache = None; assert SMP.take_usd("voice_el_v4", n) == pytest.approx(want), cell
    assert SMP.take_usd("voice_google", 3) == SK.KINDS["voice_google"]["bound"]      # a seller that does not sell by letters: its bound


def test_a_card_whose_letters_pass_the_room_is_refused_before_any_call(world, pc):
    hub = Hub({104: _run(ledger=_ledger(104, card="voice-act-23dec", step="voices", rows=_worth(99.0)), step="voices")})
    g, *_ = _whole(world, pc, _open(27), hub=hub); assert not g["go"] and "pass this run's ceiling" in g["why"]


# ------------------------------------------------------------------ a whole film's voices
def _film(world, pc, inr=0.0, cell=None, card="voice-film-one-c2", rows_of="voice-film-one-c1"):
    if cell is not None: world.core.set_setting("FILM_VOICES_FOR", cell); world.core._settings_cache = None
    return _whole(world, pc, _open(2, card_id=card), hub=Hub({104: _run(ledger=_ledger(104, card=rows_of, step="voices", rows=_worth(inr)), step="voices")}))[0]


def test_a_films_voices_are_shut_until_the_cell_names_this_film(world, pc):
    assert core.DEFAULTS["FILM_VOICES_FOR"][0] == ""
    g = _film(world, pc); assert not g["go"] and "FILM_VOICES_FOR" in g["why"]
    for other in ("two", "on", "TRUE", ".*", "one-c2"): assert not _film(world, pc, cell=other)["go"], other
    g = _film(world, pc, cell="two", card="voice-film-two-c1", rows_of="voice-film-two-c0"); assert g["go"] and g["ceiling_inr"] == 140.0


def test_a_films_140_is_its_own_and_moves_no_other_stop(world, pc):
    two = dict(card="voice-film-two-c2", rows_of="voice-film-two-c1")
    g = _film(world, pc, 100.0, "two", **two); assert g["ceiling_inr"] == pytest.approx(40.0)
    g = _film(world, pc, 140.0, "two", **two); assert not g["go"] and "no money is left" in g["why"]
    g = _film(world, pc, 90.0, "two", card="voice-film-two-c2", rows_of="voice-act-23dec"); assert g["ceiling_inr"] == 140.0
    past = {"1": {"inr": 100.0, "step": "voices", "card_id": "voice-film-one-c1"}}
    assert SMP.ceiling("voices", past, 5000.0, card_id="voice-act-x") == 100.0 and SMP.ceiling("voices", past, 5000.0) == 30.0 and SMP.ceiling("r2", past, 5000.0) == 400.0
    assert SMP.ceiling("voices", past, 25.0, card_id="voice-film-one-c2") == 25.0 and SMP.ceiling("voices", past, 5000.0, card_id="voice-film-two") == 140.0      # never past the month's room; each film its own


def test_only_a_film_in_the_table_has_a_stop_of_its_own_and_every_other_film_stays_at_140(world, pc):
    assert SMP.VOICE_FILM_OWN_INR == {"one": 218.0} and SMP.VOICE_FILM_MOST_INR == 140.0
    g = _film(world, pc, 140.0, "one"); assert g["go"] and g["ceiling_inr"] == pytest.approx(78.0)
    g = _film(world, pc, 218.0, "one"); assert not g["go"] and "no money is left" in g["why"]
    for name in ("two", "one-more", "ones", "on"): assert SMP.ceiling("voices", {}, 5000.0, card_id="voice-film-" + name) == 140.0, name      # the whole name, never a part of it
    past = {"1": {"inr": 200.0, "step": "voices", "card_id": "voice-film-one-c6"}}
    assert SMP.ceiling("voices", past, 5000.0, card_id="voice-film-one-c7") == pytest.approx(18.0) and SMP.ceiling("voices", past, 4.0, card_id="voice-film-one-c7") == 4.0      # never past the month's room
    assert SMP.ceiling("voices", past, 5000.0, card_id="voice-film-two") == 140.0 and SMP.ceiling("voices", past, 5000.0, card_id="voice-act-x") == 100.0 and SMP.ceiling("voices", past, 5000.0) == 30.0


def test_everything_ever_spent_for_film_ones_voices_ends_within_the_typed_230():
    """The owner's typed word of 29 Dec 2026: at most Rs 230 in all. Its first test ran on a voice-act- card (Rs 11.19, ledger), which film_of never counts for the film: so it is taken off here."""
    before = {"1": {"inr": 11.19, "step": "voices", "card_id": "voice-act-film1-a"}}
    assert 11.19 + SMP.ceiling("voices", before, 5000.0, card_id="voice-film-one-c1") <= 230.0
    spent = dict(before, **{"2": {"inr": 127.42, "step": "voices", "card_id": "voice-film-one-c7"}})
    left = SMP.ceiling("voices", spent, 5000.0, card_id="voice-film-one-c8"); assert left == pytest.approx(90.58) and 11.19 + 127.42 + left == pytest.approx(229.19)


def test_a_films_words_never_lie_open(): assert any("must be locked" in p for p in SMP.check_card(_open(1, card_id="voice-film-one"), {}))


# ------------------------------------------------------------------ the workflow
def test_the_workflow_takes_the_words_in_locked_and_sends_nothing_on():
    y = yaml.safe_load(open(SAMPLE_YML, encoding="utf-8"))["jobs"]; st = y["buy"]["steps"]; run = lambda t: next(i for i, s in enumerate(st) if str(s.get("run", "")) == t)
    a, b, c = run("python -m whatifs.samples lock out"), run("python -m whatifs.samples box out"), run("python -m whatifs.samples buy gate prev out"); up = next(i for i, s in enumerate(st) if (s.get("with") or {}).get("name") == "sample-lock")
    assert a < up < b < c and st[up]["with"]["path"] == "out/lock/" and st[up]["with"]["retention-days"] == 1 and "env" not in st[a]
    assert all(st[i]["if"] == "github.run_attempt == '1' && needs.gate.outputs.locked == 'true'" for i in (a, up, b)) and st[b]["env"] == {"GH_TOKEN": "${{ github.token }}"}
    assert all("needs.gate.outputs.locked != 'true'" in y[j]["if"] for j in ("assemble", "send")) and "locked" not in y["book"]["if"] and y["gate"]["outputs"]["locked"] == "${{ steps.gate.outputs.locked }}"
    assert not [p for j in y.values() for s in j["steps"] if str(s.get("uses", "")).startswith("actions/upload-artifact") for p in s["with"]["path"].split() if "RUNNER_TEMP" in p or "runner.temp" in p]
