"""JOB K47: the making-of film, by itself (whatifs/makingof.py). Offline, WI_FAKE=1: the voice, the director and the painter are pretend; the making-of's own code is real. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json, os, subprocess
import numpy as np, pytest, soundfile as sf
from PIL import Image, ImageDraw
from whatifs import comicfilm as CF, core, publicdoor as DOOR, publish as PUB, release as REL, setfilm as SF, storyvoice as SV

NOW = dt.datetime(2026, 12, 31, 9, 0, tzinfo=dt.timezone.utc)
SAID = ["Nora keeps the only windmill on the long hill.", "Every evening she climbs the stairs and turns the wheel.", "But one evening the wheel turns by itself.",
        "Her small helper Tim pulls the lever with both hands.", "The wind lifts a barn out of the grass.", "Nora grabs the rail and the tower leans."]
FOLK = [{"name": "Nora", "called": "the tall woman in the red coat", "look": "tall", "clothes": "a red coat"}, {"name": "Tim", "called": "the small boy", "look": "small", "clothes": "a green jumper"}]


def clock_of(lines, at=1.0):
    words, spans = [], []
    for t in lines:
        f = len(words)
        for w in t.split(): words.append({"w": w, "t0": round(at, 3), "t1": round(at + .3, 3)}); at += .33
        spans.append({"first": f, "last": len(words) - 1, "who": ""}); at += .4
    return {"words": words, "lines": spans}


def scene_picture(path, k=0, size=(1376, 768)):
    """A pretend painting: an evening sky, a hill, a windmill, two figures."""
    w, h = size; im = Image.new("RGB", size); d = ImageDraw.Draw(im)
    for y in range(h): d.line([(0, y), (w, y)], fill=(70 + 150 * y // h, 90 + 60 * y // h, 160 - 60 * y // h))
    d.ellipse([w * .62, h * .12, w * .78, h * .12 + w * .16], fill=(255, 214, 140)); d.pieslice([-w * .3, h * .55, w * 1.3, h * 1.7], 180, 360, fill=(74, 110, 62))
    d.polygon([(w * .42, h * .68), (w * .47, h * .3), (w * .55, h * .3), (w * .6, h * .68)], fill=(214, 190, 150)); hub = (w * .51, h * .3)
    for a in (20 + 7 * k, 110 + 7 * k, 200 + 7 * k, 290 + 7 * k): d.line([hub, (hub[0] + w * .17 * np.cos(np.radians(a)), hub[1] + w * .17 * np.sin(np.radians(a)))], fill=(120, 80, 50), width=18)
    for x, tall, c in ((.22, .34, (190, 52, 44)), (.75, .24, (60, 150, 90))):
        d.ellipse([w * x - 34, h * (.86 - tall), w * x + 34, h * (.86 - tall) + 68], fill=(240, 200, 170)); d.polygon([(w * x - 30, h * (.86 - tall) + 66), (w * x + 30, h * (.86 - tall) + 66), (w * x + 66, h * .86), (w * x - 66, h * .86)], fill=c)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True); im.save(path); return path


def a_film(tmp_path, fid, days=5, views=100, script=None, keep=True):
    """A public long story film as the program keeps it: its row, its master in the Drive, its record and its painted sheets."""
    wd = str(tmp_path / "films" / fid); os.makedirs(wd, exist_ok=True); clock = clock_of(SAID)
    mp4 = os.path.join(wd, f"{fid}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=30", "-f", "lavfi", "-i", "sine=f=330:sample_rate=48000", "-t", "20", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", mp4], check=True)
    ref = PUB.drive_upload(mp4, f"{fid}.mp4")[0]
    for name in ("cast1.png", "s001.png"): scene_picture(os.path.join(wd, name), size=(640, 360))
    shot = {"n": 1, "t0": 4.0, "t1": 10.0, "layers": [{"place": "flow_s001"}], "hits": [{"t": 7.0, "what": "boom"}],
            "flow": {"first": "Nora stands left by the wheel, near. Tim hangs on the lever to the right, far behind.", "view": "from the side", "place": "the wheel room", "who": FOLK}}
    painted = script or {"painted": {"flow": {"people": FOLK, "scenes": []}, "shots": [shot], "fields": {"flow_s001": {"pic": "s001.png"}, "cast_1": {"pic": "cast1.png"}},
                                     "sheets": [{"id": "cast1", "flow": "cast", "ready": True, "fields": [{"name": "cast_1"}]}, {"id": "flow_01", "flow": "wide", "ready": True, "fields": [{"name": "flow_s001"}]}]},
                         "paper": {"people": [{"name": "Nora"}, {"name": "Tim"}]}, "plan": {"palette": "warm"}}
    rec = {"lines": [{"say": s, "who": ""} for s in SAID], "clock": clock, "painted": {"strongest": 0}, "wish": "a wind that turns a wheel by itself"}
    for name, what in (("script.json", painted), ("comic.json", rec)):
        with open(os.path.join(wd, name), "w", encoding="utf-8") as f: json.dump(what, f)
    if keep:
        SF._store({"id": fid}, "rec", wd, ["comic.json", "script.json"]); SF._store({"id": fid}, "paint-cast1", wd, ["cast1.png"]); SF._store({"id": fid}, "paint-flow_01", wd, ["s001.png"])
    t = core.iso(NOW - dt.timedelta(days=days))
    core.store().append("Specials", [{"ts": t, "id": fid, "kind": "setfilm", "format": "comic", "title": "The Mill That Turned", "status": "POSTED", "yt_id": "yt_" + fid, "premise": "a wind that turns a wheel by itself",
                                      "file": "drive:" + str(ref), "sha": REL.sha(mp4), "views_7d": views}])
    return fid


def three(tmp_path, n=3, keep=True):
    return [a_film(tmp_path, f"SC{k:02d}", days=30 - k, views=100 * k, keep=keep) for k in range(1, n + 1)]


def speak(st, ep, wd):
    os.makedirs(wd, exist_ok=True); rate = 48000; units, waves, at = [], [], 0.0
    for b in st["beats"]:
        say = b["lines"][0]["say"]; sec = len(say.split()) / 2.8 + .2; t = np.arange(int(sec * rate)) / rate
        waves.append((.2 * np.sin(2 * np.pi * 220 * t) * (np.sin(2 * np.pi * 3 * t) > -.3)).astype(np.float32)); units.append({"start": round(at, 3), "end": round(at + sec - .2, 3)}); at += sec
    sf.write(os.path.join(wd, "voice.wav"), np.concatenate(waves), rate); core.cost("voice", "eleven", 1, .02, f"{ep}|short")
    return {"wav": os.path.join(wd, "voice.wav"), "seconds": at, "timeline": {"units": units}}


@pytest.fixture
def house(monkeypatch, setting, tmp_path):
    from whatifs import makingof as MK
    for k, v in (("COMIC_ON", "TRUE"), ("YT_CHANNEL_MARK", "our-channel"), ("HD_GATE_ON", "FALSE"), ("LONG_BY_HAND", ""), ("POST_BY_HAND_ON", "FALSE"), ("SHORT_LUFS", "-14")): setting(k, v)
    monkeypatch.setattr(MK, "WORK", str(tmp_path / "work")); monkeypatch.setattr(SV, "speak", speak)
    up = []
    monkeypatch.setattr(PUB, "yt_upload", lambda path, title, desc, tags, **k: up.append(dict(k, title=title, desc=desc, path=path)) or f"vidMK{len(up)}")
    for name in ("yt_thumbnail", "yt_captions"): monkeypatch.setattr(PUB, name, lambda vid, path, _n=name: up.append({_n: vid}) or True)
    return up


@pytest.fixture
def quick(house, monkeypatch, tmp_path):
    """The same house with the drawing itself stood in: the rules of when and whether are tested on it."""
    from whatifs import makingof as MK
    def build(mid, got, wd):
        r, _m = MK.pick(got, wd); path = os.path.join(wd, f"{mid}.mp4")
        with open(path, "wb") as f: f.write(b"film " + mid.encode())
        cover = scene_picture(os.path.join(wd, "cover.jpg"), size=(64, 36))
        return {"path": path, "cover": cover, "title": f"How we made {r['title']}", "note": {"film": r["id"], "said": ["We use AI tools."], "ours": [], "desc": "d", "captions": [[0, 1, "We use AI tools."]], "words": 100, "inr_most": 9.0}, "seconds": 75.0}
    def verdict(row, path=None): return "pass", {"digest": REL.sha(REL.master(row, path)[0]), "version": MK.VERSION}
    monkeypatch.setattr(MK, "build", build); monkeypatch.setattr(MK, "verdict", verdict); return house


def uploads(up): return [u for u in up if "title" in u]
def lines_told(): return [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("making_up")]


# ------------------------------------------------------------------ when: not before the third, once, again after every tenth
def test_not_before_the_third_public_long_film(quick, tmp_path):
    from whatifs import makingof as MK
    three(tmp_path, 2); assert MK.due(NOW) == "" and not MK.rows()
    a_film(tmp_path, "SC03", views=50); assert MK.due(NOW) == "make"


def test_made_once_and_once_only_and_again_after_every_tenth(quick, tmp_path):
    from whatifs import makingof as MK
    three(tmp_path); assert MK.run(NOW)["ok"]; assert len(uploads(quick)) == 1 and MK.rows()[0]["status"] == "POSTED"
    for _ in range(3): assert MK.due(NOW) in ("", "tell") and MK.run(NOW) is not None
    for k in range(4, 10): a_film(tmp_path, f"SC{k:02d}", views=10)
    MK.run(NOW); assert len(uploads(quick)) == 1 and MK.due(NOW) == ""
    a_film(tmp_path, "SC10", views=10); assert MK.due(NOW) == "make" and MK.run(NOW)["ok"] and len(uploads(quick)) == 2 and [r["id"] for r in MK.rows()] == ["MK003", "MK010"]
    assert [MK._note(r)["film"] for r in MK.rows()] == ["SC03", "SC02"]      # the best one, then the best that has had none
    assert [MK.milestone(n, 3) for n in (2, 3, 9, 10, 19, 20)] == [0, 3, 3, 10, 10, 20]


def test_the_cell_says_after_how_many_and_the_switch_turns_it_off(quick, tmp_path, setting):
    from whatifs import makingof as MK
    assert core.DEFAULTS["MAKING_OF_ON"][0] == "TRUE" and core.DEFAULTS["MAKING_OF_AFTER"][0] == "3"
    three(tmp_path); setting("MAKING_OF_AFTER", "5"); assert MK.due(NOW) == ""
    setting("MAKING_OF_AFTER", "3"); setting("MAKING_OF_ON", "FALSE"); assert MK.due(NOW) == "" and MK.run(NOW).get("skipped")


def test_he_is_told_in_one_line_once(quick, tmp_path):
    from whatifs import makingof as MK
    three(tmp_path); MK.run(NOW); MK.run(NOW); MK.run(NOW)
    got = lines_told(); assert len(got) == 1 and "\n" not in str(got[0]) and "youtu.be/vidMK1" in json.dumps(got[0])


# ------------------------------------------------------------------ something missing: tried again after the next film, nothing stops
@pytest.mark.parametrize("what", ["files", "voice", "money"])
def test_what_is_missing_is_tried_again_after_the_next_film(house, tmp_path, monkeypatch, what):
    from whatifs import governor as G, makingof as MK, voice as V
    three(tmp_path, keep=what != "files"); said = []
    if what == "voice":
        def none(*a, **k): said.append(1); raise V.NewVoiceOnce("no key")
        monkeypatch.setattr(SV, "speak", none)
    if what == "money":
        monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (False, "growth allowance used")); monkeypatch.setattr(SV, "speak", lambda *a, **k: said.append(1))
    got = MK.run(NOW); assert got["ok"] is False and got["waits"] and what.rstrip("s") in got["waits"] and not uploads(house)
    assert MK.rows()[0]["status"] == "WAITS" and MK.due(NOW) == "" and len(said) == (1 if what == "voice" else 0)
    a_film(tmp_path, "SC04", views=1); assert MK.due(NOW) == "make"


def test_a_film_whose_old_pictures_were_swept_still_has_its_material(house, tmp_path):
    """After OLD_D days the painted sheets' archives go; the people's sheet and the cut fields stay under their own names (setfilm._sheet_apart)."""
    from whatifs import makingof as MK, setplan as SPL
    fid = a_film(tmp_path, "SC01", days=90)
    for sid in ("cast1", "flow_01"):
        row = SF._rows({"id": fid})[f"paint-{sid}"]; SF._sheet_apart(fid, sid, row["short_id"]); PUB.drive_delete(row["short_id"]); SPL._row(SF.MADE, row["id"], short_id="")
    m = MK.material(next(r for r in core.store().rows("Specials") if r["id"] == fid), str(tmp_path / "again"))
    assert os.path.isfile(m["painting"]) and m["sheet"] and all(os.path.isfile(x) for x in m["sheet"]) and os.path.isfile(m["film"])


def test_a_fault_of_its_own_never_raises(quick, tmp_path, monkeypatch):
    from whatifs import makingof as MK
    three(tmp_path); monkeypatch.setattr(MK, "build", lambda *a: 1 / 0); assert MK.run(NOW)["ok"] is False and not uploads(quick)
    assert MK.rows()[0]["status"] == "WAITS" and MK.due(NOW) == ""      # not tried again every hour


@pytest.mark.parametrize("reached", [True, False])
def test_an_upload_whose_answer_was_lost_is_never_sent_twice(quick, tmp_path, monkeypatch, reached):
    from whatifs import makingof as MK
    three(tmp_path); tries = []
    def lost(*a, **k): tries.append(1); raise RuntimeError("the line dropped")
    monkeypatch.setattr(PUB, "yt_upload", lost); monkeypatch.setattr(PUB, "unheld", lambda title, since=None: ("vidLOST" if reached else "", None))
    assert MK.run(NOW)["ok"] is False and MK.rows()[0]["status"] == CF.SENDING
    MK.run(NOW); MK.run(NOW); row = MK.rows()[0]
    assert len(tries) == 1 and (row["status"], row["yt_id"]) == (("POSTED", "vidLOST") if reached else ("HELD", ""))


def test_with_no_uploads_by_program_it_gets_one_card_and_is_found_on_the_channel(quick, tmp_path, monkeypatch, setting):
    """2 Jan 2027: it stood made for ever and nobody was told. Now: one card, no upload, looked for twice a day, told when it is up."""
    from whatifs import makingof as MK
    setting("PROGRAM_UPLOADS_ON", "FALSE"); three(tmp_path); there = []; looked = []
    monkeypatch.setattr(PUB, "unheld", lambda title, since=None: looked.append(1) or (there[0] if there else "", None))
    cards = lambda: [r for r in core.store().rows("Owner_Actions") if r["kind"] == "post_film"]
    later = lambda h: NOW + dt.timedelta(hours=h)
    for h in (0, 1, 2, 24): MK.run(later(h)) if MK.due(later(h)) else None
    row = MK.rows()[0]; assert row["status"] == "MADE" and not uploads(quick) and len(cards()) == 1 and row["title"] in cards()[0]["text"] and "Not for kids, AI: yes, Public\n" in cards()[0]["text"] and len(looked) <= 2
    there.append("vidHAND"); assert MK.due(later(40)) == "send" and MK.run(later(40))["ok"]
    row = MK.rows()[0]; assert (row["status"], row["yt_id"]) == ("POSTED", "vidHAND") and not uploads(quick) and len(cards()) == 1


def test_the_idea_is_one_sentence():
    from whatifs import makingof as MK
    assert MK.words_of("A lamp walks home. It never comes back.", [])["idea"][1] == "This one began with this idea: A lamp walks home."


# ------------------------------------------------------------------ what it never shows or says
BAD = ["We asked Gemini to paint it.", "Claude wrote the story.", "It cost us 400 rupees.", "It costs very little.", "We have 90 subscribers.", "Our channel grew.", "It got many views.",
       "Here is the prompt we typed.", "The guide told it so.", "Our program does the rest.", "Look in our repository.", "Open comic.json to see.", "We saved it as paint_cast.png.",
       "This is our YouTube account.", "Then Tom checked it.", "Ask at www.example.com today.", "It ran on ffmpeg.", "We showed it to Elon first."]


@pytest.mark.parametrize("line", BAD)
def test_a_forbidden_sentence_is_found(line, monkeypatch):
    from whatifs import makingof as MK
    monkeypatch.setenv("OWNER_EMAIL", "tom.x@example.com"); assert MK.faults(line, ["Nora", "Tim"])


def test_our_own_words_pass_and_stay_inside_their_count():
    from whatifs import makingof as MK
    for idea in ("a wind that turns a wheel by itself", "What if the Moon vanished for one night?", "", "a very " * 30 + "long idea"):
        said = MK.words_of(idea, ["Nora"]); all_ = [s for v in said.values() for s in v]; n = sum(len(s.split()) for s in all_)
        assert 90 <= n <= 150 and not [s for s in all_ if MK.faults(s, ["Nora"])] and said["honest"] == MK.SAY["honest"], (idea, n)
        assert all(" I " not in f" {s} " for s in all_) and any(s.startswith(("We ", "Every film of ours")) for s in all_)


def test_a_hit_leaves_the_sentence_out_and_nothing_else():
    from whatifs import makingof as MK
    said = MK.words_of("Gemini paints a windmill", []); assert said["idea"] == ["Every film of ours begins as one sentence."] and said["plan"]
    rec = {"lines": [{"say": "Nora opens the window of the mill."}, {"say": "She pays 5 dollars to the baker today."}, {"say": "Tim runs after the red kite."}], "clock": None}
    rec["clock"] = clock_of([l["say"] for l in rec["lines"]])
    assert [s for s, _a, _b in MK.story_lines(rec, ["Nora", "Tim"])] == ["Nora opens the window of the mill.", "Tim runs after the red kite."]
    assert MK.title_of("The Mill That Turned", []) == 'How we made "The Mill That Turned"' and MK.title_of("The YouTube Mill", []) == "How we made one of our films"


def test_the_rough_plan_stands_people_where_the_words_put_them():
    from whatifs import makingof as MK
    got = MK.stands("Nora stands left, near. Tim waits on the right, far behind.", ["Nora", "Tim"]); assert got == [(.22, 1.25), (.78, .65)]
    assert MK.stands("They look up.", ["A", "B"]) == [(.33, 1.0), (.67, 1.0)]


# ------------------------------------------------------------------ the money
def test_the_narrators_words_are_its_only_cost(house, tmp_path, monkeypatch):
    from whatifs import governor as G, makingof as MK
    asked = []; real = G.extras_allowed
    monkeypatch.setattr(G, "extras_allowed", lambda inr, kind="extra", **k: asked.append((inr, kind)) or real(inr, kind, **k))
    three(tmp_path); monkeypatch.setattr(MK, "render", lambda mat, s, total, mid, wd: (_ for _ in ()).throw(MK.Missing("stop here")))
    MK.run(NOW); paid = [r for r in core.store().rows("Cost_Log") if str(r.get("episode_id") or "").startswith("MK")]
    core.flush_costs(); paid = [r for r in core.store().rows("Cost_Log") if str(r.get("episode_id") or "").startswith("MK")]
    assert len(asked) == 1 and asked[0][1] == "extra" and 0 < asked[0][0] < 60 and paid and {r["item"] for r in paid} == {"voice"}
    calls = len(paid); a_film(tmp_path, "SC04", views=1); MK.run(NOW); core.flush_costs()
    assert len([r for r in core.store().rows("Cost_Log") if str(r.get("episode_id") or "").startswith("MK")]) == calls and len(asked) == 1      # the words kept: nothing is bought twice


# ------------------------------------------------------------------ the calendar, the Shorts, the lessons
def test_the_calendar_is_unchanged_and_it_is_no_film(quick, tmp_path, setting):
    from whatifs import makingof as MK, shown as SHOWN
    three(tmp_path)
    look = lambda: (CF.publish_slot(NOW), CF.week_most(NOW), DOOR.month_full("setfilm", "SCxx", NOW), DOOR.month_full("short", "Sxx", NOW), [r["id"] for r, _t in SHOWN.long_films(NOW)],
                    sorted(r["id"] for r in core.store().rows("Specials") if r.get("kind") in ("setfilm", "short")))
    before = look(); assert MK.run(NOW)["ok"] and look() == before and MK.rows()[0]["kind"] == "making"


def test_the_sets_job_asks_it_last(quick, tmp_path, monkeypatch):
    from whatifs import hourfilm as HF, makingof as MK
    three(tmp_path); monkeypatch.setattr(CF, "due", lambda now=None: ""); monkeypatch.setattr(HF, "due", lambda now=None: ""); assert SF.due(NOW) == "making"
    monkeypatch.setattr(CF, "due", lambda now=None: "film"); assert SF.due(NOW) == "comic"


def test_it_takes_no_films_day(quick, tmp_path):
    from whatifs import makingof as MK
    three(tmp_path); a_film(tmp_path, "SC04", days=0, views=1); MK.run(NOW)
    assert not uploads(quick) and MK.rows()[0]["status"] == "MADE" and MK.due(NOW) == ""
    assert MK.due(NOW + dt.timedelta(days=1)) == "send" and MK.run(NOW + dt.timedelta(days=1))["ok"] and len(uploads(quick)) == 1


def test_its_figures_are_read_by_nothing_that_learns(quick, tmp_path, monkeypatch):
    from whatifs import brain as BR, lifetime as LIFE, makingof as MK, names as NM, notify as NT, shortslab as LAB, silence as SIL, specials as SP
    three(tmp_path); MK.run(NOW); vid = MK.rows()[0]["yt_id"]; later = NOW + dt.timedelta(days=8)
    assert vid not in [y for _k, y, *_ in BR._short_ids()] and vid not in [y for _k, y, *_ in LIFE._public()]
    asked = []; monkeypatch.setattr(PUB, "yt_engaged_views", lambda v, d: asked.append(v) or 5); monkeypatch.setattr(PUB, "yt_views", lambda v: 5)
    SP.record_views(later); assert vid not in asked
    assert vid not in [v for v, *_ in LAB._shorts(7, NOW + dt.timedelta(days=1))] and "MK003" not in [r["id"] for _t, r in NM._public_specials(NOW + dt.timedelta(days=1))]
    assert not [x for x in NT._week_public(NOW + dt.timedelta(hours=1)) if str(x[1]).startswith("How we made")]
    assert SIL.last_public(NOW + dt.timedelta(hours=1)) < NOW


# ------------------------------------------------------------------ the door
def test_it_passes_the_door_and_goes_up_with_the_ai_label_and_one_thumbnail(quick, tmp_path):
    from whatifs import makingof as MK
    three(tmp_path); MK.run(NOW)
    assert uploads(quick)[0]["ai_label"] is True and not uploads(quick)[0].get("publish_at") and [u for u in quick if "yt_thumbnail" in u] == [{"yt_thumbnail": "vidMK1"}]
    assert DOOR.verdict("MK003")[0] == "pass"


def test_without_a_pass_nothing_is_sent(quick, tmp_path, monkeypatch):
    from whatifs import makingof as MK
    three(tmp_path); monkeypatch.setattr(MK, "verdict", lambda row, path=None: ("fail", {"why": "too long"}))
    got = MK.run(NOW); assert got["ok"] is False and not uploads(quick) and MK.rows()[0]["status"] == "WAITS"


def test_the_hd_gate_opens_it_though_the_months_shorts_are_full(quick, tmp_path, setting, monkeypatch):
    from whatifs import hdgate as HG, makingof as MK, makeup as MU
    three(tmp_path); MK.run(NOW); vid = MK.rows()[0]["yt_id"]; monkeypatch.setattr(MU, "month_count", lambda *a, **k: 0)
    monkeypatch.setattr(PUB, "yt_read", lambda v: {"privacy": "public", "hd": True, "ai": True, "kids": False, "processed": True, "title": "t"}); monkeypatch.setattr(PUB, "yt_set_privacy", lambda v, p: True)
    HG.enter(vid, "video", NOW, ai=True); ok, note = HG.go_public(vid, NOW); assert ok, note


# ------------------------------------------------------------------ one made by the pretend film road to the end
def test_one_made_by_the_pretend_film_road_to_the_end(house, tmp_path, monkeypatch, setting):
    """The painted road's own planning and drawing (pretend director, painter and eye), then the making-of's own words, pictures, sound, check and door."""
    from whatifs import makingof as MK
    from PIL import ImageFont
    from whatifs import media as MED
    monkeypatch.setattr(MED, "font", lambda size, bold=True: ImageFont.load_default(size))      # this machine has no house fonts; the built-in one at the size asked
    fid = road_film(tmp_path, monkeypatch, setting)
    for k in (2, 3): a_film(tmp_path, f"SC{k:02d}", views=k)
    got = MK.run(NOW); row = MK.rows()[0]; note = MK._note(row)
    assert got["ok"] and row["status"] == "POSTED", (got, note.get("why"))
    assert note["film"] == fid and 90 <= note["words"] <= 150 and 60 <= float(row["sec"]) <= 100 and DOOR.verdict("MK003")[0] == "pass"
    path = os.path.join(MK.WORK, "MK003", "MK003.mp4"); info = REL.probe(path); assert (info["w"], info["h"]) == (1920, 1080) and 60 <= info["sec"] <= 100
    assert [p for p, _s in note["parts"]] == ["open", "idea", "story", "people", "plan", "paint", "move", "quiet", "sound", "honest", "best"] and dict(note["parts"])["open"] == 2.0
    if os.environ.get("K47_KEEP"):
        import shutil
        os.makedirs(os.environ["K47_KEEP"], exist_ok=True)
        for n in ("MK003.mp4", "cover.jpg"): shutil.copy(os.path.join(MK.WORK, "MK003", n), os.environ["K47_KEEP"])
        with open(os.path.join(os.environ["K47_KEEP"], "note.json"), "w", encoding="utf-8") as f: json.dump(note, f, indent=1)


def people_sheet():
    """A pretend sheet of the two people: each alone on grey, front and half from the side."""
    im = Image.new("RGB", (1376, 768), (214, 214, 214)); d = ImageDraw.Draw(im)
    for k, c in enumerate(((190, 52, 44), (60, 150, 90), (190, 52, 44), (60, 150, 90))):
        x, y = 688 * (k % 2) + 344 + (30 if k > 1 else 0), 384 * (k // 2) + 40 + (70 if k % 2 else 0)
        d.ellipse([x - 40, y, x + 40, y + 80], fill=(240, 200, 170)); d.polygon([(x - 36, y + 80), (x + 36, y + 80), (x + 80, 384 * (k // 2) + 350), (x - 80, 384 * (k // 2) + 350)], fill=c)
    return im


def road_film(tmp_path, monkeypatch, setting):
    """A painted film made by the real road with its paid parts pretended, kept and put public as the road keeps and puts it."""
    from tests import test_flowplan_30dec as FT
    from whatifs import paintfilm as PF, sellers as SL, comicwrite as CW
    p, script, v, wd, _bought = FT.film(tmp_path, monkeypatch, setting, lambda role, prompt, step="", **k: FT.answer(prompt)); n = [0]
    def buy(kind, text, ep, path, refs=(), **k):      # a sheet of four fields, each its own pretend painting
        sheet = Image.new("RGB", (1376, 768))
        for c in range(4):
            n[0] += 1; sheet.paste(Image.open(scene_picture(str(tmp_path / "f.png"), n[0])).resize((688, 384)), (688 * (c % 2), 384 * (c // 2)))
        if "cast" in os.path.basename(path): sheet = people_sheet()
        a = np.asarray(sheet).astype(np.int16) + np.random.default_rng(n[0]).integers(-14, 15, (768, 1376, 1), np.int16)      # grain: the road refuses a flat picture
        Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(path); return path
    monkeypatch.setattr(SL, "buy", buy); setting("PAINT_ALIVE_ON", "TRUE")
    script = PF.prepare(p, script, v, wd); assert script["painted"].get("flow") and script["painted"].get("shots")
    silent = PF.film(p, script, v, wd); sec = REL.probe(silent)["sec"]
    fid = p["id"]; master = os.path.join(wd, f"{fid}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-f", "lavfi", "-i", "sine=f=262:sample_rate=48000", "-t", f"{sec:.3f}", "-c:v", "copy", "-c:a", "aac", master], check=True)
    rec = {"lines": [{"say": l["say"], "who": ""} for l in script["lines"]], "clock": v["clock"], "painted": {"strongest": PF.strongest(script, v)}, "wish": "a wind that turns a wheel by itself"}
    with open(os.path.join(wd, "comic.json"), "w", encoding="utf-8") as f: json.dump(rec, f)
    with open(os.path.join(wd, "script.json"), "w", encoding="utf-8") as f: json.dump(script, f)
    SF._store(p, "rec", wd, ["comic.json", "script.json"])
    core.store().append("Specials", [{"ts": core.iso(NOW - dt.timedelta(days=3)), "id": fid, "kind": "setfilm", "format": "comic", "title": "The Mill", "status": "POSTED", "yt_id": "yt_road", "premise": "a wind that turns a wheel by itself",
                                      "file": "drive:" + str(PUB.drive_upload(master, f"{fid}.mp4")[0]), "sha": REL.sha(master), "views_7d": 900}])
    return fid
