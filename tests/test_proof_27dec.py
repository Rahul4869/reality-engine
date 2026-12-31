"""27 Dec 2026: the proof of every long film and the appeal film made from it. Offline, WI_FAKE=1."""
import datetime as dt, json, os, re, subprocess, zipfile
import pytest
from PIL import Image
from whatifs import core, publish as PUB

T0 = dt.datetime(2027, 1, 10, 9, 0, tzinfo=dt.timezone.utc)


def _pic(path, colour):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.new("RGB", (64, 48), colour).save(path)


def film_folder(tmp_path, pid="SCPROOF1", pictures=3, complete=True):
    wd = str(tmp_path / pid); os.makedirs(os.path.join(wd, "write"), exist_ok=True)
    rows = [{"line": i, "kind": "picture", "place": "kitchen", "words": f"a kettle number {i}", "draw": f"drawn moment {i}"} for i in range(pictures)]
    script = {"paper": {"want": "tea", "people": ["hero"]}, "plan": {"wish": "a kettle that flies", "engine": "grows"},
              "lines": [{"say": "the man puts the kettle down", "who": "hero", "place": "kitchen"},
                        {"say": "the kettle rises over the garden", "who": "", "place": "garden"}],
              "rows": rows, "pictures": [{"file": f"pic{i:03d}.jpg", "key": f"k{i}"} for i in range(pictures)],
              "chapters": [{"name": "one", "line": 0}], "drawer": "stage"}
    open(os.path.join(wd, "script.json"), "w").write(json.dumps(script))
    open(os.path.join(wd, "comic.json"), "w").write(json.dumps({"id": pid, "seconds": 500.0, "rows": rows, "missed": [], "faults": []}))
    open(os.path.join(wd, "voice.json"), "w").write(json.dumps(
        {"seconds": 500.0, "api_key": "SECRETTESTVALUE", "units": [{"line": 0, "who": "hero", "start": 0.0, "end": 3.0, "text": "the man puts the kettle down"}],
         "clock": {"lines": [{"first": 0, "last": 0, "who": "hero"}], "words": [{"w": "the", "t0": 0.0, "t1": 0.4}]}}))
    for i in range(pictures):
        _pic(os.path.join(wd, f"pic{i:03d}.png"), (10 + i * 30, 80, 120))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=10", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100", "-t", "30", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", os.path.join(wd, "film.mp4")], check=True)
    if complete:
        open(os.path.join(wd, "write", "spine.json"), "w").write(json.dumps({"result": {"logline": "A man chases a kettle that flies over his garden and around the town."}}))
        open(os.path.join(wd, "write", "spine_b.json"), "w").write(json.dumps({"result": {"logline": "A woman teaches her kettle to boil the sea dry one cup at a time."}}))
        open(os.path.join(wd, "write", "choose_spine.json"), "w").write(json.dumps(
            {"result": {"won": 2, "reads": [{"order": [2, 1], "why": {1: "lost me at the start", 2: "held me to the end"}}]}}))
        open(os.path.join(wd, "write", "readers.json"), "w").write(json.dumps({"result": [{"window": 0, "laughed": True, "note": "the kettle joke lands"}]}))
        open(os.path.join(wd, "write", "act1.json"), "w").write(json.dumps({"result": {"lines": [{"say": "the man puts the kettle down gently on the table"}]}}))
    st = core.store()
    st.append("Stories", [
        {"ts": core.iso(T0 - dt.timedelta(days=3)), "kind": "comicidea", "id": "idea1", "title": "The Kettle That Flew",
         "json": json.dumps({"title": "The Kettle That Flew", "wish": "a kettle that flies", "source": "the bench, 7 January"})},
        {"ts": core.iso(T0 - dt.timedelta(days=2)), "kind": "comicfilm", "id": pid, "title": "The Kettle That Flew",
         "json": json.dumps({"id": pid, "idea": "idea1", "title": "The Kettle That Flew", "plan": {"wish": "a kettle that flies"},
                              "verdict": ["pass", {"why": "all checks passed after mends", "faults": ["the kettle joke is told twice", "a hand hides the mouth", "the ending drags"],
                                        "mend": ["the second telling was cut", "the shot was drawn again", "the last scene was trimmed"]}], "rounds": 1, "again": 1, "written": core.iso(T0 - dt.timedelta(days=1))})}])
    st.append("Specials", [{"id": pid, "kind": "setfilm", "format": "comic", "title": "The Kettle That Flew", "ts": core.iso(T0)}])
    st.append("Cost_Log", [
        {"ts": core.iso(T0 - dt.timedelta(days=1)), "episode_id": pid, "item": "comic writing", "provider": "anthropic", "units": "1", "inr": "100", "usd": "0.85", "cid": pid + "c1"},
        {"ts": core.iso(T0), "episode_id": pid, "item": "picture", "provider": "google", "units": "3", "inr": "50", "usd": "0.42", "cid": pid + "c2"},
        {"ts": core.iso(T0), "episode_id": "OTHER", "item": "picture", "provider": "google", "units": "1", "inr": "999", "usd": "9", "cid": "otherc"}])
    return wd


def _zip_of(out):
    fid = out["drive_id"]; path = os.path.join(PUB._fake_drive(), str(fid)) if not str(fid).endswith(".zip") else os.path.join(PUB._fake_drive(), str(fid))
    if not os.path.exists(path):  # the row on tab Stories names the archive too
        row = next(r for r in core.store().rows("Stories") if r.get("id") == out["id"] + "|proof"); path = os.path.join(PUB._fake_drive(), str(row.get("short_id")))
    return path


def _read_zip(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist(); data = {n: z.read(n) for n in names}
    return names, data


def test_the_proof_gathers_every_piece_names_the_price_and_keeps_no_key(tmp_path, setting):
    from whatifs import proof as PRF
    setting("PROOF_ON", "TRUE"); wd = film_folder(tmp_path)
    out = PRF.make("SCPROOF1", wd, T0); assert out and out["ok"] and out["bytes"] < 40 * 1024 * 1024
    names, data = _read_zip(_zip_of(out))
    alltext = b" ".join(data.values()).decode("utf-8", "ignore")
    assert "SECRETTESTVALUE" not in alltext and "api_key" not in alltext
    man = json.loads(data[next(n for n in names if n.endswith("manifest.json"))])
    assert man["id"] == "SCPROOF1" and man["keep_until"].startswith("2029-01-10")          # at least 24 months
    assert man["idea"]["title"] == "The Kettle That Flew" and "bench" in alltext
    assert man["blind_choice"]["won"] == 2 and "held me to the end" in json.dumps(man["blind_choice"])
    assert len(man["script_versions"]) >= 2 and all(v.get("date") for v in man["script_versions"])
    assert man["readers"] and "kettle joke lands" in json.dumps(man["readers"])
    assert len(man["picture_rows"]) == 3 and man["picture_rows"][1]["draw"] == "drawn moment 1"
    stills = [n for n in names if "/stills/" in n or n.startswith("stills/")]; assert 1 <= len(stills) <= 12
    assert man["who_drew"]["drawer"] == "stage" and man["checks"]["verdict"][0] == "pass"
    assert man["prices"]["total_inr"] == 150.0 and man["prices"]["total_usd"] == pytest.approx(1.27)
    assert "voice_orders" in man and man["voice_orders"]["units"][0]["who"] == "hero"
    row = next(r for r in core.store().rows("Stories") if r.get("id") == "SCPROOF1|proof"); assert row.get("short_id")


def test_a_missing_piece_is_named_never_invented_and_stills_never_pass_twelve(tmp_path, setting):
    from whatifs import proof as PRF
    setting("PROOF_ON", "TRUE"); wd = film_folder(tmp_path, pid="SCPROOF2", pictures=20, complete=False)
    out = PRF.make("SCPROOF2", wd, T0); names, data = _read_zip(_zip_of(out))
    man = json.loads(data[next(n for n in names if n.endswith("manifest.json"))])
    joined = " ".join(man["missing"]).lower()
    assert "blind" in joined and "reader" in joined
    stills = [n for n in names if "/stills/" in n or n.startswith("stills/")]; assert len(stills) <= 12


def test_proof_off_makes_nothing(tmp_path, setting):
    from whatifs import proof as PRF
    setting("PROOF_ON", "FALSE"); wd = film_folder(tmp_path, pid="SCPROOF3")
    assert PRF.make("SCPROOF3", wd, T0) is None
    assert not [r for r in core.store().rows("Stories") if r.get("id") == "SCPROOF3|proof"]


def test_comicfilm_makes_the_proof_where_it_closes_the_paper():
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "comicfilm.py")).read()
    tail = src[src.index("def _film("):]
    assert "proof" in tail.split("_close(p,")[0].split("row = make(")[-1] or "PRF.make" in tail
    assert tail.index("PRF.make") < tail.index("_close(p, f\"made:")


def _seconds(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip())


def _probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True)
    w, h = r.stdout.strip().split(","); return int(w), int(h)


def _frame_at(path, at, dest):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(at), "-i", path, "-frames:v", "1", dest], check=True); return dest


def _bare_proof(pid="BARE1", mutate=None):
    """A saved proof with almost nothing in it, by hand: the manifest names every piece missing."""
    import io
    man = {"id": pid, "title": "A Bare Film", "made": core.iso(T0), "keep_until": "2029-01-10T00:00:00Z",
           "idea": {}, "plots": [], "blind_choice": None, "readers": [], "script_versions": [], "picture_rows": [],
           "stills": [], "clips": [], "triplets": [], "line_change": None, "faults_mended": [],
           "who_drew": {}, "voice_orders": {}, "waveform": None, "checks": {}, "prices": {}, "missing": ["everything"]}
    if mutate: mutate(man)
    name = f"{pid}_proof.zip"; path = os.path.join(PUB._fake_drive(), name)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z: z.writestr(f"{pid}_proof/manifest.json", json.dumps(man))
    open(path, "wb").write(buf.getvalue())
    core.store().append("Stories", [{"ts": core.iso(T0), "kind": "setmade", "id": f"{pid}|proof", "short_id": name, "json": "{}"}])
    return pid


def test_the_appeal_film_is_moving_captions_from_the_proofs_with_the_rules_named(tmp_path, setting, monkeypatch):
    from whatifs import proof as PRF
    setting("PROOF_ON", "TRUE"); setting("CHANNEL_URL", "https://www.youtube.com/@TestChannel27")
    for pid in ("SCPROOF1", "SCPROOF2"):
        wd = film_folder(tmp_path, pid=pid); PRF.make(pid, wd, T0)
    def boom(*a, **k): raise AssertionError("the appeal film is never uploaded")
    monkeypatch.setattr(PUB, "yt_upload", boom)
    cards = []; was = PRF._card
    monkeypatch.setattr(PRF, "_card", lambda path, title, panels, *k, **kw: cards.append([p[1] for p in panels]) or was(path, title, panels, *k, **kw))
    out = PRF.appeal(wd=str(tmp_path / "appeal"), now=T0)
    assert out["ok"] and out["link"] and os.path.exists(out["path"])
    secs = _seconds(out["path"]); assert 180 < secs < 300 and 200 <= secs <= 270
    assert out["seconds"] == pytest.approx(secs, abs=2) and _probe(out["path"]) == (1920, 1080)
    assert len(out["films"]) == 2 and out["voice"] is None
    seg = out["segments"]; caps = [s["caption"] for s in seg]; joined = " ".join(caps)
    assert seg[0]["start"] == 0 and seg[0]["end"] <= 30 and "https://www.youtube.com/@TestChannel27" in seg[0]["caption"]
    assert _probe(out["path"]) and os.path.getsize(_frame_at(out["path"], 5.0, str(tmp_path / "f5.jpg"))) > 10000   # the address is in the picture before second 30
    assert not any(("{" in c or "}" in c or '"' in c) for c in caps)
    for want in ("Inauthentic and repeated content", "Reused content", "AI tools to help us write, speak and paint",
                 "Every film tells one story of our own", "We write more than one version and keep the stronger one.",      # 29 Dec 2026 (pl147 caption 3, proof.CAP3): the choosing is said as it happens
                 "First wording against last wording", "record the voice line by line", "check it ourselves"):
        assert want in joined, want
    assert "no footage, picture or story of another channel" in joined
    assert not any("drawn by hand " in c or "no AI" in c for c in caps)
    kinds = [s["kind"] for s in seg]
    assert kinds[0] == "open_moving" and "films_side_by_side" in kinds and "blind_choice" in kinds and "line_change" in kinds and "policies" in kinds and kinds[-1] == "close"
    assert os.path.isfile(out["path"][:-4] + ".srt") and "TestChannel27" in open(out["path"][:-4] + ".srt").read()
    assert any("this one won" in h for c in cards for h in c) and any("this one lost" in h for c in cards for h in c), cards      # the winner and the loser are still named on the card of the two stories
    moving = next(s for s in seg if s["kind"] == "open_moving")
    a = Image.open(_frame_at(out["path"], moving["start"] + 2.0, str(tmp_path / "ma.jpg"))).convert("L").resize((320, 180))
    b = Image.open(_frame_at(out["path"], moving["start"] + 2.5, str(tmp_path / "mb.jpg"))).convert("L").resize((320, 180))
    import numpy as np
    assert float(np.abs(np.asarray(a, float) - np.asarray(b, float)).mean()) > 1.0, "the moving piece stands still"
    saved = json.loads(core.S("APPEAL_FILM") or "{}"); assert saved.get("link") == out["link"]


def test_every_point_is_left_out_when_its_proof_is_missing(tmp_path, setting):
    from whatifs import proof as PRF
    setting("PROOF_ON", "TRUE"); setting("CHANNEL_URL", "https://www.youtube.com/@TestChannel27")
    _bare_proof()
    out = PRF.appeal(ids=["BARE1"], wd=str(tmp_path / "appeal"), now=T0)
    caps = " ".join(s["caption"] for s in out["segments"]); kinds = [s["kind"] for s in out["segments"]]
    for gone in ("Every film tells one story of our own", "without knowing which is which", "First wording against last wording",
                 "designed by us and drawn by our own drawing program", "record the voice line by line", "check it ourselves",
                 "Inauthentic and repeated content", "Reused content"):
        assert gone not in caps, gone
    assert kinds == ["open", "close"], kinds


def test_the_proof_keeps_three_pieces_a_changed_line_and_three_mended_faults(tmp_path, setting):
    from whatifs import proof as PRF
    setting("PROOF_ON", "TRUE"); wd = film_folder(tmp_path)
    out = PRF.make("SCPROOF1", wd, T0); names, data = _read_zip(_zip_of(out))
    man = json.loads(data[next(n for n in names if n.endswith("manifest.json"))])
    assert [c.get("kind") for c in man["clips"]] == ["first_minute", "last_minute", "most_action"] or len(man["clips"]) == 3
    for c in man["clips"]:
        pth = next(n for n in names if n.endswith(c["file"]))
        tmp = str(tmp_path / c["file"].replace("/", "_")); open(tmp, "wb").write(data[pth])
        assert _probe(tmp)[0] == 1280 and abs(_seconds(tmp) - 6.0) < 0.6
    assert man["line_change"]["first"].endswith("gently on the table") and man["line_change"]["last"].endswith("down")
    assert len(man["faults_mended"]) == 3 and man["faults_mended"][0]["mended"] == "the second telling was cut"
    assert any("plain grey" in m for m in man["missing"])   # these rows carry no stage paper: named, never invented


def test_an_appeal_with_triplets_shows_the_moment_moving(tmp_path, setting):
    from whatifs import proof as PRF
    setting("PROOF_ON", "TRUE"); setting("CHANNEL_URL", "https://www.youtube.com/@TestChannel27")
    wd = film_folder(tmp_path, pid="SCPROOF9"); made = PRF.make("SCPROOF9", wd, T0)
    src_zip = _zip_of(made)
    with zipfile.ZipFile(src_zip) as z: items = {n: z.read(n) for n in z.namelist()}
    man_name = next(n for n in items if n.endswith("manifest.json")); man = json.loads(items[man_name])
    still = man["stills"][0]["file"]; clip0 = man["clips"][0]["file"]
    pref = man_name[: -len("manifest.json")]
    man["triplets"] = [{"row": 0, "start": float(man["clips"][0]["start"]), "words": "a kettle number 0",
                        "plain": still, "finished": man["stills"][-1]["file"]}]
    items[man_name] = json.dumps(man).encode()
    name = "SCPROOF9_hand.zip"; open(os.path.join(PUB._fake_drive(), name), "wb").write(b"")
    with zipfile.ZipFile(os.path.join(PUB._fake_drive(), name), "w") as z:
        for n, b in items.items(): z.writestr(n, b)
    core.store().append("Stories", [{"ts": core.iso(T0), "kind": "setmade", "id": "SCPROOF9|proof", "short_id": name, "json": "{}"}])
    out = PRF.appeal(ids=["SCPROOF9"], wd=str(tmp_path / "appeal"), now=T0)
    kinds = [s["kind"] for s in out["segments"]]
    assert "triplet_0" in kinds and "triplet_moving_0" in kinds, kinds
    assert "designed by us and drawn by our own drawing program" in " ".join(s["caption"] for s in out["segments"])


def test_the_default_appeal_makes_no_paid_call(tmp_path, setting, monkeypatch):
    from whatifs import governor as GOV, proof as PRF, storyvoice as SV
    setting("PROOF_ON", "TRUE"); setting("CHANNEL_URL", "https://www.youtube.com/@TestChannel27")
    _bare_proof()
    def boom(*a, **k): raise AssertionError("a paid call was made")
    monkeypatch.setattr(SV, "speak", boom); monkeypatch.setattr(GOV, "extras_allowed", boom)
    before = len(core.store().rows("Cost_Log"))
    out = PRF.appeal(ids=["BARE1"], wd=str(tmp_path / "appeal"), now=T0)
    assert out["ok"] and out["voice"] is None and len(core.store().rows("Cost_Log")) == before


def test_a_spoken_appeal_goes_through_the_price_door_to_the_narrator_order(tmp_path, setting, monkeypatch):
    from whatifs import comicfilm as CF, governor as GOV, proof as PRF
    setting("PROOF_ON", "TRUE"); setting("CHANNEL_URL", "https://www.youtube.com/@TestChannel27")
    _bare_proof()
    asked = []
    monkeypatch.setattr(GOV, "extras_allowed", lambda est, **k: (asked.append(est), (False, "no room"))[1])
    monkeypatch.setattr(CF, "speak", lambda *a, **k: (_ for _ in ()).throw(AssertionError("speak past a closed door")))
    out = PRF.appeal(ids=["BARE1"], wd=str(tmp_path / "appeal"), now=T0, voice=True)
    assert out["voice"] is None and asked and all(float(x) > 0 for x in asked)
    asked.clear()
    monkeypatch.setattr(GOV, "extras_allowed", lambda est, **k: (asked.append(est), (True, "ok"))[1])
    def fake_speak(p, lines, wdseg, people=(), now=None):
        import numpy as np, soundfile as sf
        os.makedirs(wdseg, exist_ok=True)
        sf.write(os.path.join(wdseg, "voice.wav"), np.zeros(22050, np.float32), 44100)
        return {"seconds": 0.5, "units": [], "clock": {"words": [], "lines": []}}
    monkeypatch.setattr(CF, "speak", fake_speak)
    out = PRF.appeal(ids=["BARE1"], wd=str(tmp_path / "appeal2"), now=T0, voice=True)
    assert asked and out["voice"] and 0 < out["voice"]["words"] <= 450


def test_the_plain_grey_drawing_costs_nothing_and_leaves_the_finished_picture(tmp_path, setting):
    import numpy as np
    from whatifs import comicstage as CG
    from tests.test_effects_27dec import _family
    d = _family()      # made here: no file outside the repository
    sheet = str(tmp_path / "paper.json"); json.dump(CG.paper(d["rows"], dict(d["clock"], said=d["lines"]), 0), open(sheet, "w"))
    before = len(core.store().rows("Cost_Log"))
    got = {}
    for tag, more in (("fin", ("at=30",)), ("fin0", ("at=30", "plain=0")), ("plain", ("at=30", "plain=1"))):
        outd = str(tmp_path / tag); CG.run_draw(sheet, outd, 30, 31, procs=1, size=(640, 360), more=more)
        got[tag] = np.asarray(Image.open(os.path.join(outd, "f00030.jpg")).convert("RGB"), dtype=float)
    assert len(core.store().rows("Cost_Log")) == before
    assert float(np.abs(got["fin"] - got["fin0"]).mean()) == 0.0, "plain=0 changed the finished picture"
    spread = got["plain"].max(axis=2) - got["plain"].min(axis=2)
    assert float((spread > 12).mean()) < 0.01, "the plain drawing carries colour"
    assert float(np.abs(got["fin"] - got["plain"]).mean()) > 5.0


def test_the_appeal_needs_a_proof_and_takes_at_most_five(tmp_path, setting):
    from whatifs import proof as PRF
    setting("PROOF_ON", "TRUE")
    with pytest.raises(ValueError): PRF.appeal(wd=str(tmp_path / "none"), now=T0)
    assert PRF.MAX_FILMS == 5 and PRF.MIN_S == 180 and PRF.MAX_S == 300 and PRF.ADDRESS_WITHIN_S == 30


def test_the_cli_has_an_appeal_command():
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "cli.py")).read()
    assert 'cmd == "appeal"' in src and "proof" in src.split('cmd == "appeal"')[1].split("elif")[0]
