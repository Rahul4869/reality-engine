"""JOB K35: nothing paid for is bought twice, a passing outage buys nothing anew, and a look that could not look throws nothing good away. All offline. See docs/CURRENT/SYSTEM.md."""
import json, os
import pytest
from whatifs import core, comicfilm as CF, flowplan as FP, loudcover as LC, paintalive as PA, paintbuy as PB, paintfilm as PF, publish as PUB, sellers as SL, setfilm as SF, tellkind as TK


def _png(path, shade=90):
    from PIL import Image
    Image.new("RGB", (640, 360), (shade, shade, shade)).save(str(path)); return str(path)


def _sellers(monkeypatch, fails):
    """Every buy noted; a kind in `fails` raises its error, any other writes its file."""
    calls = []
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None):
        calls.append(kind)
        if kind in fails: raise fails[kind]
        _png(path); return path
    monkeypatch.setattr(SL, "buy", buy); return calls


def _paper(**more): return dict({"id": "CFK35", "title": "t", "seconds": 300}, **more)


def _sheet(): return {"id": "s1", "kind": "figure", "text": "a sheet of one being", "fields": []}


def _buy_sheet(tmp_path, p): return PB.buy_sheet(p["id"], _sheet(), str(tmp_path / "w"), pays=lambda need: True, paper=p)


# 3 ------------------------------------------------------------- the finer painter billed and gave no file
def test_3_a_billed_finer_sheet_without_a_file_is_not_bought_again_from_the_other_painter(tmp_path, setting, monkeypatch):
    setting("PICTURE_HALF_PRICE_ON", "FALSE"); monkeypatch.setattr(PB, "fine_room", lambda p, slot, cover=False: True)
    calls = _sellers(monkeypatch, {PB.FINE_KIND: SL.Unsettled("billed, no file")}); p = _paper()
    with pytest.raises(SL.Unsettled): _buy_sheet(tmp_path, p)
    assert calls == [PB.FINE_KIND] and p["fine_off"] is True


@pytest.mark.parametrize("mark", [{"fine_off": True}, {"fine_asked": ["CFK35|sheet|s1|0"]}])
def test_3_the_finer_kind_leaves_the_list_after_fine_off_and_for_a_slot_already_asked(tmp_path, setting, monkeypatch, mark):
    setting("PICTURE_HALF_PRICE_ON", "FALSE"); calls = _sellers(monkeypatch, {PB.KIND: RuntimeError("answered 500 - nothing billed")})
    assert _buy_sheet(tmp_path, _paper(**mark)) is None and calls == [PB.KIND], calls


def _loud(monkeypatch, tmp_path, fails):
    monkeypatch.setattr(PB, "fine_room", lambda p, slot, cover=False: slot not in (p.get("fine_asked") or []) and not p.get("fine_off"))
    monkeypatch.setattr(LC, "order", lambda idea, script, fault="": "a loud picture"); ref = _png(tmp_path / "ref.png")
    monkeypatch.setattr(LC, "_refs", lambda script, r: [ref]); monkeypatch.setattr(LC, "measure", lambda *a, **k: ([], {}))
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(SL, "pic_later_active", lambda *a, **k: False)
    return _sellers(monkeypatch, fails)


def _buy_one(p, tmp_path): return LC._buy_one(p, {}, str(tmp_path), None, 1, {}, "loudcover1", "loud1.jpg")


def test_3_a_billed_finer_thumbnail_without_a_file_is_not_bought_again_from_google(tmp_path, monkeypatch):
    calls = _loud(monkeypatch, tmp_path, {PB.FINE_KIND: SL.Unsettled("billed, no file")}); p = _paper()
    cand, stop = _buy_one(p, tmp_path)
    assert calls == [PB.FINE_KIND] and not stop and cand["faults"][0][0] == "lost" and p["loud_lost"] == ["loudcover1"], (calls, cand)


# Part 3 --------------------------------------------------------- the loud covers
def test_p3_a_job_killed_in_the_finer_thumbnail_buy_leaves_the_paper_saying_it_went_out(tmp_path, monkeypatch):
    _loud(monkeypatch, tmp_path, {PB.FINE_KIND: KeyboardInterrupt()}); p = _paper()
    with pytest.raises(KeyboardInterrupt): _buy_one(p, tmp_path)
    assert p.get("out") == "loudcover1", p      # make() then counts it lost, as it does for Google's buy: never paid twice


def test_p3_a_billed_google_thumbnail_without_a_file_is_not_bought_again_at_a_later_visit(tmp_path, monkeypatch):
    calls = _loud(monkeypatch, tmp_path, {LC.WIDE_KIND: SL.Unsettled("billed, no file")}); p = _paper(fine_off=True)
    cand, _stop = _buy_one(p, tmp_path)
    assert calls == [LC.WIDE_KIND] and p["loud_lost"] == ["loudcover1"] and cand["faults"], (calls, p)


# 4, 5, 6 ------------------------------------------------------- the clips a film has paid for
def _step(monkeypatch, tmp_path, row, back):
    asked = []
    def order(p, script, wd, take=None, ask=None, had=None, **k):
        asked.append(had); return {"pics": {}, "views": {}}
    def rows(p): return {"alive": {"json": json.dumps({"alive": row})}}
    monkeypatch.setattr(PA, "order", order); monkeypatch.setattr(PA, "on", lambda: True); monkeypatch.setattr(PA, "_enough", lambda *a, **k: None)
    monkeypatch.setattr(PA, "_place", lambda *a: 0); monkeypatch.setattr(SF, "_rows", rows); monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(SF, "_clock", lambda n: None)
    monkeypatch.setattr(CF, "_pays", lambda *a, **k: None); monkeypatch.setattr(PF, "fetch_fields", lambda *a, **k: None); monkeypatch.setattr(PF, "_dump", lambda *a, **k: None)
    return asked


def _fails(e):
    def f(*a, **k): raise e
    return f


ROW = {"pics": {"a.png": {"pic": "fields/alive_x.mp4"}}, "views": {}, "great": 2}


def test_4_a_drive_hiccup_on_a_later_day_makes_the_film_wait_and_buys_nothing(tmp_path, monkeypatch):
    asked = _step(monkeypatch, tmp_path, ROW, _fails(RuntimeError("Drive 503"))); p = _paper(alive_days=1)
    with pytest.raises(CF.Waits): PA.step(p, {"painted": {"plans": [[{}]]}}, {}, str(tmp_path), take=object())
    assert asked == [] and "alive_asked" not in p


def test_4_clips_the_drive_no_longer_has_are_asked_for_again(tmp_path, monkeypatch):
    asked = _step(monkeypatch, tmp_path, ROW, _fails(PUB.DriveGone("404"))); p = _paper(alive_days=1)
    PA.step(p, {"painted": {"plans": [[{}]]}}, {}, str(tmp_path), take=object())
    assert len(asked) == 1


def _spilled(monkeypatch, tmp_path, great):
    """One scene the month's machine does not reach, so it is bought beside the film's own price."""
    (tmp_path / "fields").mkdir(exist_ok=True); _png(tmp_path / "a.png")
    monkeypatch.setattr(PA, "wanted", lambda painted: [("pic", "a.png", 2.0)]); monkeypatch.setattr(PA, "painting", lambda f: True)
    monkeypatch.setattr(PA, "by_machine", lambda: True); monkeypatch.setattr(PA, "month_usd_left", lambda: (0.0, 0.0)); monkeypatch.setattr(PA, "_room", lambda jobs, room: False)
    monkeypatch.setattr(PA, "great_room", lambda *a, **k: True); monkeypatch.setattr(PA, "great_most", lambda: 0); monkeypatch.setattr(PA, "moves", lambda *a, **k: {})
    monkeypatch.setattr(PA, "great", great)


def _order(p, tmp_path, had=None): return PA.order(p, {"painted": {"plans": [], "shots": []}}, str(tmp_path), take=lambda *a, **k: {}, room=1.0, had=had)


def _key():
    import hashlib
    return "p" + hashlib.sha256(b"a.png").hexdigest()[:10]


def test_5_a_clip_paid_before_is_fetched_and_not_bought_again(tmp_path, monkeypatch):
    bought, rel = [], f"fields/great_{_key()}.mp4"
    def back(p, wd, only=""): (tmp_path / rel).write_bytes(b"clip")
    _spilled(monkeypatch, tmp_path, lambda p, jobs, wd, fits=None, kept=None, *a: bought.extend(j["key"] for j in jobs) or {})
    monkeypatch.setattr(SF, "_back", back); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); monkeypatch.setattr(PA, "read", lambda *a, **k: ("no", 0, 0, []))
    _order(_paper(), tmp_path, had={"pics": {}, "views": {}, "bought": {_key(): rel}})
    assert bought == [], bought


def test_5_a_passing_outage_while_bringing_the_paid_clips_writes_no_archive_over_them(tmp_path, monkeypatch):
    wrote = []; _spilled(monkeypatch, tmp_path, lambda *a, **k: wrote.append("bought") or {})
    monkeypatch.setattr(SF, "_back", _fails(RuntimeError("Drive 503"))); monkeypatch.setattr(SF, "_store", lambda *a, **k: wrote.append("stored"))
    with pytest.raises(CF.Waits): _order(_paper(), tmp_path, had={"pics": {}, "views": {}, "bought": {_key(): "fields/great_x.mp4"}})
    assert wrote == []


def test_6_the_money_of_a_clip_bought_beside_stands_on_the_paper_when_the_job_is_killed(tmp_path, monkeypatch):
    def great(p, jobs, wd, fits=None, kept=None, *a):
        for j in jobs:
            (tmp_path / "fields" / f"great_{j['key']}.mp4").write_bytes(b"clip"); kept({j["key"]: str(tmp_path / "fields" / f"great_{j['key']}.mp4")})
        raise KeyboardInterrupt()
    _spilled(monkeypatch, tmp_path, great); monkeypatch.setattr(SF, "_store", lambda *a, **k: None); p = _paper()
    with pytest.raises(KeyboardInterrupt): _order(p, tmp_path)
    assert p.get("beside_inr") == pytest.approx(PA.great_inr()), p


def test_6_the_count_of_great_clips_is_not_lost_by_a_day_with_nothing_to_ask(tmp_path, monkeypatch):
    _spilled(monkeypatch, tmp_path, lambda *a, **k: {}); monkeypatch.setattr(PA, "wanted", lambda painted: [])
    assert _order(_paper(), tmp_path, had={"pics": {}, "views": {}, "great": 3}).get("great") == 3


def test_p3_a_great_clip_billed_and_lost_is_not_bought_again(tmp_path, monkeypatch):
    real = PA.great; _spilled(monkeypatch, tmp_path, real); monkeypatch.setattr(SF, "_store", lambda *a, **k: None)
    calls = _sellers(monkeypatch, {PA.GREAT_KIND: SL.Unsettled("billed, no file")}); monkeypatch.setattr(SL, "booked_inr", lambda: 40.0); p = _paper()
    _order(p, tmp_path); _order(p, tmp_path)
    assert calls == [PA.GREAT_KIND] and p["great_lost"] == [_key()], (calls, p)


def test_p3_a_killed_jobs_record_that_cannot_be_read_now_decides_nothing(tmp_path, monkeypatch):
    seen = []; monkeypatch.setattr(PA, "_enough", lambda *a, **k: seen.append(1)); monkeypatch.setattr(SF, "_rows", _fails(RuntimeError("the Sheet 503")))
    monkeypatch.setattr(PF, "_dump", lambda *a, **k: None); p = _paper(alive_asked=True)
    with pytest.raises(CF.Waits): PA.step(p, {"painted": {"plans": [[{}]]}}, {}, str(tmp_path), take=object())
    assert seen == [] and p["alive_asked"] is True


# 7 ------------------------------------------------------------- the look at the second painting cannot answer
def _moment(monkeypatch, tmp_path, looks):
    def buy_sheet(fid, sheet, wd=None, force=False, **k): return _png(os.path.join(wd, PB.sheet_name(fid, sheet)), 40 + 100 * bool(force))
    def cut(path, sheet, out_dir, **k):
        os.makedirs(out_dir, exist_ok=True)
        names = [str(x["name"]) for x in sheet["fields"]]      # K96 2: a first painting comes back only with every one of its fields
        for n in names:
            with open(path, "rb") as f, open(os.path.join(out_dir, f"{n}.png"), "wb") as g: g.write(f.read())
        return {"faults": [], "fields": [{"name": n, "file": os.path.join(out_dir, f"{n}.png"), "ok": True, "faults": []} for n in names], "ground_line": None}
    def check(files, sheet, look, ep):
        ok, why, missed = looks.pop(0); sheet["_deed"] = missed; return ok, why
    monkeypatch.setattr(PB, "buy_sheet", buy_sheet); monkeypatch.setattr(PB, "cut", cut); monkeypatch.setattr(PB, "_check_moment", check)


@pytest.mark.parametrize("love", [False, True])
def test_7_a_first_painting_that_passed_stays_when_nobody_can_look_at_the_second(tmp_path, setting, monkeypatch, love):
    from PIL import Image
    setting("PICTURE_HALF_PRICE_ON", "FALSE"); _moment(monkeypatch, tmp_path, [(True, "", [(0, "no fall")]), (None, "no answer", []), (None, "no answer", [])])
    sheet = {"id": "m1", "kind": "place", "moment": True, "ground": "none", "layout": "row", "text": "four moments", "fields": [{"name": f"f{k}"} for k in range(1, 5)], **({"grown": []} if love else {})}
    r = PB.sheet_ready("CFK35", sheet, str(tmp_path / "w"))
    assert r["ready"], r["fault"]
    with Image.open(r["sheet_file"]) as im: assert im.convert("L").getpixel((5, 5)) == 40      # the looked-at first painting, not the unchecked second


def test_p3_a_first_figure_looked_at_stays_when_nobody_can_say_whether_the_second_shows_a_child(tmp_path, setting, monkeypatch):
    setting("PICTURE_HALF_PRICE_ON", "FALSE"); _moment(monkeypatch, tmp_path, [])
    looks = [(True, "Somebody", False), (None, None, None)]
    def points(files, sheet, look, ep):
        same, called, young = looks.pop(0); sheet["_child"] = young; return [{}], same, called
    monkeypatch.setattr(PB, "_points_sheet", points)
    sheet = {"id": "f1", "kind": "figure", "of": "the robot", "expects": True, "ground": "green", "layout": "row", "text": "four figures", "grown": [], "fields": [{"name": f"f{k}"} for k in range(1, 5)]}
    r = PB.sheet_ready("CFK35", sheet, str(tmp_path / "w"))
    assert r["ready"], r["fault"]


# 8 ------------------------------------------------------------- one kind of eyes on a love sheet
def test_8_a_love_sheet_asks_for_the_grown_up_eyes_alone_and_every_other_sheet_as_before():
    sheet = {"flow": "wide", "people": [{"name": "Anna", "called": "the tall woman", "look": "thirty", "clothes": "a red coat"}], "fields": [{"text": "they meet"}] * 4}
    love = FP.order(dict(sheet, grown=[])); other = FP.order(sheet)
    assert "small, narrow, natural grown-up eyes with dark irises under heavy lids for the two who love" in love and "solid black" not in love, love
    assert "small, narrow, natural grown-up eyes with dark irises" in other and "heavy lids" not in other      # the grown-up look of 2 Jan 2027


# 9 ------------------------------------------------------------- a scene told again
def test_9_close_is_read_back_and_the_order_asks_only_for_what_is_read(monkeypatch):
    from whatifs import comicwrite as CW, paintplan as PP
    seen = {}
    def ask_read(purse, ask, step, system, prompt, read):
        seen.update(system=system, prompt=prompt)
        return read({"scenes": [{"n": 1, "goes": [{"on": "", "does": "he takes the cup from her hand, hard"}], "close": True, "hits": []}]})
    monkeypatch.setattr(CW, "ask_read", ask_read); monkeypatch.setattr(PF, "paper_shots", lambda *a: [{}]); monkeypatch.setattr(PF, "_clock_of", lambda v: {})
    monkeypatch.setattr(FP, "said", lambda s, rows, clock: [("hello", 0.0)]); monkeypatch.setattr(PF, "_purse", lambda *a: None); monkeypatch.setattr(PP, "_PaintPurse", lambda purse: purse)
    flow = {"place": "a kitchen", "view": "near", "first": "Anna and Ben stand at the table, his hand drawn back.", "goes": [{"at": 0.0, "does": "they only stand there"}], "who": [{"name": "Anna"}, {"name": "Ben"}]}
    shot = {"n": 1, "lines": [1], "t0": 0.0, "t1": 4.0, "secs": 4.0, "flow": flow, "hits": []}
    people = [{"name": n, "called": n.lower(), "look": "grown", "clothes": "a coat"} for n in ("Anna", "Ben")]
    script = {"painted": {"shots": [shot], "plans": [{"layers": []}], "flow": {"people": people, "scenes": [dict(flow, n=1, who=["Anna", "Ben"])]}}}
    assert FP.again({"id": "CFK35"}, script, [0], "they never touch", {}, "", ask=object()) == [0]
    assert shot["flow"]["close"] is True and script["painted"]["flow"]["scenes"][0]["close"] is True
    order = seen["system"] + seen["prompt"]
    assert not any(f'"{k}":' in order for k in ("wears", "place", "who", "view", "first")) or '"first":' in seen["prompt"], order
    assert not any(f'"{k}":' in seen["system"] for k in ("wears", "place", "who", "view", "first", "people")), seen["system"]
