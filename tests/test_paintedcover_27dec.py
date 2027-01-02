"""THE PAINTED COVER (27 Dec 2026, board L199): our stage draws a cover, the picture maker paints over that drawing, one vision look beside the drawing and the letters measured again at phone size decide; a no gets one second try in all for a film (three pictures at most), or the drawn cover goes. Offline, WI_FAKE=1: every buy and every look is a stand-in."""
import json, os, re
import pytest
from whatifs import core

TITLE = "What If You Could Stop The Kettle"
DRAWN_BG = (47, 143, 157)


class Killed(BaseException):
    pass


def lines(n=20):
    out = [{"say": f"you hold the kettle still and number {i} goes by slowly", "who": {1: "hero", 3: "grubb"}.get(i % 6, ""), "place": "kitchen", "seen": f"the deed at gate {i} happens", "shown": "ONE RULE" if i == 2 else "", "hurt": i == 1} for i in range(n)]
    out[6]["place"] = "garden"
    return out


def clock(ls):
    from whatifs import comicwrite as CW
    return CW.estimate(ls)


def good(k="a"):
    return {"line": 0 if k == "a" else 6, "hero": "hero", "hero_face": "sly", "other": "grubb", "other_face": "angry", "thing": "clock", "words": "ONE SECOND" if k == "a" else "NOT HERE"}


def script():
    return {"lines": lines(), "drawer": "stage", "paper": {"people": [{"name": "hero"}, {"name": "grubb"}], "carrier": "clock"}, "cover_order": {"a": good("a"), "b": good("b")}}


HEADS = {"hero": [60, 130, 410, 470], "other": [870, 130, 1220, 440]}


def drawn(d, heads=HEADS, bg=DRAWN_BG, note=None):
    from PIL import Image, ImageDraw
    os.makedirs(d, exist_ok=True)
    im = Image.new("RGB", (1280, 720), bg)
    dr = ImageDraw.Draw(im)
    n = note or [425, 290, 430, 340]
    for b in heads.values():
        dr.ellipse(b, fill=(234, 150, 91))
    dr.rectangle((n[0], n[1], n[0] + n[2], n[1] + n[3]), fill=(255, 210, 63))
    im.save(os.path.join(d, "f00000.jpg"), quality=95)
    Image.new("RGB", (1280, 720), (255, 0, 255)).save(os.path.join(d, "z00000.png"))
    with open(os.path.join(d, "notes.json"), "w", encoding="utf-8") as f:
        json.dump({"cover": {"heads": heads, "hands": [], "boxes": {}}}, f)
    return d


def fake_drawer(seen):
    def run(paper, out, a, b, **kw):
        with open(paper, encoding="utf-8") as f:
            C = json.load(f)["cover"]
        seen.append((C, kw))
        n = next(e for e in C["elements"] if e["kind"] == "note")["box"]
        drawn(out, note=n)
    return run


def painted_image(path, size=(1280, 720), big=True, ink=(255, 210, 63), outline=(10, 10, 10), strip=None, words=("ONE", "SECOND")):
    """What the picture maker would give back: bright colour, two faces with eyes, and the words in one of the ordered inks with a thick black outline (or on a dark strip)."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = size
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    im = Image.new("RGB", size, (222, 96, 36))
    dr = ImageDraw.Draw(im)
    for x0, skin in ((0.03, (234, 150, 91)), (0.72, (120, 84, 60))):      # two faces in thick ink, each with two white eyes
        dr.ellipse((x0 * W, 0.30 * H, (x0 + 0.25) * W, 0.80 * H), fill=skin, outline=(10, 10, 10), width=max(3, W // 160))
        for e in (0.06, 0.15):
            dr.ellipse(((x0 + e) * W, 0.45 * H, (x0 + e + 0.035) * W, 0.45 * H + 0.035 * W), fill=(255, 255, 255), outline=(10, 10, 10), width=max(2, W // 320))
    size_px = int(H * (0.20 if big else 0.04))
    while size_px > 8 and dr.textlength("SECOND", font=ImageFont.load_default(size=size_px)) > 0.8 * W:
        size_px = int(size_px * 0.9)
    font, stroke = ImageFont.load_default(size=size_px), 0 if outline is None else max(2, size_px // 12)
    if strip:
        dr.rectangle((0.10 * W, 0.02 * H, 0.90 * W, 0.03 * H + 2.3 * size_px), fill=strip)
    for i, t in enumerate(words):
        dr.text((W // 2, int(0.05 * H + size_px * (0.5 + 1.1 * i))), t, font=font, fill=ink, anchor="mm", stroke_width=stroke, stroke_fill=outline)
    im.save(path)
    return path


def buy_stub(seen, plan=()):
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None):
        refs = list(refs or ())
        seen.append({"kind": kind, "text": text, "ep": ep, "path": path, "refs": refs, "ref_exists": [os.path.isfile(r if isinstance(r, str) else "") for r in refs]})
        mode = plan[len(seen) - 1] if len(seen) - 1 < len(plan) else "good"
        if mode == "away":
            raise RuntimeError("the seller is away (503)")
        core.cost("image", "google", 1, 0.05, ep)
        if mode == "kill":
            raise Killed()
        painted_image(path, size=(720, 1280) if kind == "pic_google" else (1280, 720), big=(mode != "small"))
        return path
    return buy


def look_stub(seen, mode="good"):
    def ask(system, prompt, images, episode=None, **kw):
        seen.append({"system": system, "prompt": prompt, "n": len(images), "episode": episode})
        m = re.search(r"note's words are: ([A-Z0-9 ]+)\.", prompt)
        words = m.group(1).strip() if m else ""
        base = {"people": "yes", "clothes": "yes", "sides": "yes", "words": words, "only_words": "yes", "hands": "yes", "feelings": "yes", "mark": "no"}
        if mode == "none":
            return None
        if mode == "no" or (mode == "first_no" and len(seen) == 1):
            return dict(base, people="no", words="WRONG WORDS", hands="no")
        return base
    return ask


def rig(tmp_path, monkeypatch, buy_plan=(), look_mode="good", setting=None):
    from whatifs import clickrules as CK, models as M, sellers as SL
    ls = lines()
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f:
        json.dump({"clock": clock(ls)}, f)
    bought, looked = [], []
    monkeypatch.setattr(SL, "buy", buy_stub(bought, buy_plan))
    monkeypatch.setattr(M, "ask_vision", look_stub(looked, look_mode))
    return bought, looked


def fake_stage(monkeypatch):
    from whatifs import clickrules as CK
    orig = CK.finish
    monkeypatch.setattr(CK, "finish", lambda table, d, run=None: orig(table, d, fake_drawer([])))


def bg_of(path):
    from PIL import Image
    return Image.open(path).convert("RGB").getpixel((8, 8))


def near_bg(path, rgb):
    return all(abs(a - b) <= 6 for a, b in zip(bg_of(path), rgb))


# ------------------------------------------------------------------ the cell and the words
def test_the_cell_ships_true_beside_the_click_cells_and_reads_in_code(setting):
    from whatifs import clickrules as CK
    assert core.DEFAULTS["COVER_PAINTED_ON"][0] == "TRUE"
    assert CK.painted_on() is True
    setting("COVER_PAINTED_ON", "FALSE")
    assert CK.painted_on() is False


def test_the_painted_words_are_the_kinds_style_filled_from_the_script():
    from whatifs import clickrules as CK
    s = script()
    text = CK.paint_words(good("a"), s, "16:9")
    assert text.startswith("Make one 16:9 animated cover from the attached drawing for adults (18-34).")
    assert "ONE / SECOND" in text and "No yellow sticky note." in text
    assert "hero and grubb" in text and "the deed at gate 0 happens" in text and "kitchen" in text and "clock" in text
    assert "a muted world, one warm accent light" in text and "bold confident black outline" in text      # 2 Jan 2027: one inked look for film and cover
    assert text.isascii() and len(text) <= 2400 and "{" not in text
    again = CK.paint_words(good("b"), s, "16:9")
    assert "garden" in again and "NOT / HERE" in again and "the deed at gate 6 happens" in again
    assert not any(name in t for t in CK.COVER_TEMPLATES.values() for name in ("Kettle", "Nina", "Grubb"))


def test_cover_a_is_the_first_moment_so_the_painted_words_use_its_line():
    from whatifs import clickrules as CK
    s = script()
    late = dict(good("a"), line=3)
    order, _ = CK.mend_order({"a": late, "b": good("b")}, s["lines"], clock(s["lines"]), {"hero", "grubb"}, TITLE, "clock")
    text = CK.paint_words(order["a"], s, "16:9")
    assert "the deed at gate 0 happens" in text
    faults = CK.first_faults(s["lines"], clock(s["lines"]), [], [], {"a": {"line": 3}}, "", "")
    assert any("not in the first second" in f for f in faults)


# ------------------------------------------------------------------ the letters measured again on the painted picture
def test_the_painted_measure_names_small_letters(tmp_path):
    from whatifs import clickrules as CK
    big = painted_image(str(tmp_path / "big.jpg"), big=True)
    small = painted_image(str(tmp_path / "small.jpg"), big=False)
    assert CK.painted_measure(big, "16:9", "ONE SECOND")[0] == []
    assert any(c == "letters" for c, _ in CK.painted_measure(small, "16:9", "ONE SECOND")[0])
    assert CK.painted_measure(big, "16:9", "ONE SECOND")[1]["letters_px"] >= 12


# ------------------------------------------------------------------ the road
def test_a_painted_cover_that_passes_replaces_the_drawn_one_and_the_look_is_one_call_a_picture(tmp_path, monkeypatch):
    from whatifs import clickrules as CK
    bought, looked = rig(tmp_path, monkeypatch)
    out = CK.covers({"id": "F1", "title": TITLE}, script(), str(tmp_path), 2, fake_drawer([]))
    assert [b["kind"] for b in bought] == ["pic_google_wide", "pic_google_wide"]
    assert all(b["ep"] == "F1" for b in bought)
    assert all(len(b["refs"]) == 1 and b["ref_exists"] == [True] and os.path.basename(b["refs"][0]).startswith("cover") for b in bought)
    assert all("Make one 16:9 animated cover" in b["text"] for b in bought)
    assert len(looked) == 2 and all(x["n"] == 2 and x["episode"] == "F1" for x in looked)
    assert all(near_bg(p, (222, 96, 36)) for p in out)
    row = CK.row("F1")
    assert row["covers"]["a"]["painted"] is True and row["covers"]["a"]["two_faces"]
    spent = [r for r in core.store().rows("Cost_Log") if str(r.get("episode_id") or "") == "F1"]
    assert len(spent) == 2


def test_a_no_from_the_look_gets_one_second_try_with_the_fault_named(tmp_path, monkeypatch):
    from whatifs import clickrules as CK
    bought, looked = rig(tmp_path, monkeypatch, look_mode="first_no")
    out = CK.covers({"id": "F2", "title": TITLE}, script(), str(tmp_path), 2, fake_drawer([]))
    assert len(bought) == 3 and len(looked) == 3
    assert "Fix this fault" in bought[1]["text"] and "people" in bought[1]["text"]
    assert all(near_bg(p, (222, 96, 36)) for p in out)


def test_still_no_means_the_drawn_cover_goes_and_never_more_than_three_pictures_a_film(tmp_path, monkeypatch):
    from whatifs import clickrules as CK, sellers as SL
    bought, looked = rig(tmp_path, monkeypatch, look_mode="no")
    out = CK.covers({"id": "F3", "title": TITLE}, script(), str(tmp_path), 2, fake_drawer([]))
    assert len(bought) == 3, bought
    assert len(bought) * SL.usd("pic_google_wide") * core.S("USD_INR", float) <= 21.1
    assert all(near_bg(p, DRAWN_BG) for p in out)
    assert CK.row("F3")["covers"]["a"]["painted"] is False


def test_the_seller_away_means_the_drawn_cover_goes_for_that_one(tmp_path, monkeypatch):
    from whatifs import clickrules as CK
    bought, looked = rig(tmp_path, monkeypatch, buy_plan=("away", "good"))
    out = CK.covers({"id": "F4", "title": TITLE}, script(), str(tmp_path), 2, fake_drawer([]))
    assert len(bought) == 2
    assert near_bg(out[0], DRAWN_BG) and near_bg(out[1], (222, 96, 36))
    assert CK.row("F4")["covers"]["a"]["painted"] is False and CK.row("F4")["covers"]["b"]["painted"] is True


def test_small_letters_on_the_painted_picture_get_the_second_try_even_when_the_look_says_yes(tmp_path, monkeypatch):
    from whatifs import clickrules as CK
    bought, looked = rig(tmp_path, monkeypatch, buy_plan=("small", "good", "good"))
    out = CK.covers({"id": "F5", "title": TITLE}, script(), str(tmp_path), 2, fake_drawer([]))
    assert len(bought) == 3
    assert "letters" in bought[1]["text"]
    assert all(near_bg(p, (222, 96, 36)) for p in out)


def test_a_look_that_cannot_answer_means_the_drawn_cover_goes(tmp_path, monkeypatch):
    from whatifs import clickrules as CK
    bought, looked = rig(tmp_path, monkeypatch, look_mode="none")
    out = CK.covers({"id": "F6", "title": TITLE}, script(), str(tmp_path), 2, fake_drawer([]))
    assert len(bought) == 3 and len(looked) == 3
    assert all(near_bg(p, DRAWN_BG) for p in out)


def test_with_the_cell_off_nothing_is_bought_and_no_look_is_asked(tmp_path, monkeypatch, setting):
    from whatifs import clickrules as CK
    setting("COVER_PAINTED_ON", "FALSE")
    bought, looked = rig(tmp_path, monkeypatch)
    out = CK.covers({"id": "F7", "title": TITLE}, script(), str(tmp_path), 2, fake_drawer([]))
    assert bought == [] and looked == []
    assert all(near_bg(p, DRAWN_BG) for p in out)


def test_a_shorts_painted_cover_is_the_same_with_9_to_16(tmp_path, monkeypatch):
    from whatifs import clickrules as CK
    bought, looked = rig(tmp_path, monkeypatch)
    out = CK.covers({"id": "F8", "title": TITLE}, script(), str(tmp_path), 2, fake_drawer([]), aspect="9:16")
    assert [b["kind"] for b in bought] == ["pic_google", "pic_google"]
    assert all(b["text"].startswith("Make one 9:16 animated cover") for b in bought)
    from PIL import Image
    assert all(Image.open(p).size == (720, 1280) for p in out)


def test_offline_the_fake_vision_reply_carries_the_first_painted_cover(tmp_path, monkeypatch):
    from whatifs import clickrules as CK, sellers as SL
    ls = lines()
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f:
        json.dump({"clock": clock(ls)}, f)
    seen = []
    monkeypatch.setattr(SL, "buy", buy_stub(seen))
    out = CK.covers({"id": "F9", "title": TITLE}, script(), str(tmp_path), 1, fake_drawer([]))
    assert len(seen) == 1 and near_bg(out[0], (222, 96, 36))


# ------------------------------------------------------------------ the money stop and keeping, through comicfilm
def test_comicfilm_asks_its_money_stop_before_each_painted_picture(tmp_path, monkeypatch):
    from whatifs import clickrules as CK, comicfilm as CF, models as M, sellers as SL
    ls = lines()
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f:
        json.dump({"clock": clock(ls)}, f)
    events = []
    def buy(kind, text, ep, path, start=None, refs=(), voice=None, seed=None, model=None):
        events.append(("buy", kind))
        painted_image(path)
        return path
    fake_stage(monkeypatch)
    monkeypatch.setattr(SL, "buy", buy)
    monkeypatch.setattr(M, "ask_vision", look_stub([]))
    monkeypatch.setattr(CF, "_pays", lambda p, what, need, after: events.append(("pays", what, need, after)))
    monkeypatch.setattr(CF, "_keep", lambda p, now=None: None)
    monkeypatch.setattr(CF.SF, "_store", lambda *a, **k: None)
    p = {"id": "SC9", "title": TITLE, "plan": {}, "flags": {}}
    out = CF.covers(p, dict(script(), drawer="stage"), str(tmp_path))
    pays = [e for e in events if e[0] == "pays"]
    assert [e[0] for e in events] == ["pays", "buy", "pays", "buy"]
    assert all(e[2] == CF.picture_inr() and e[3] == "check" for e in pays)
    assert all(near_bg(x, (222, 96, 36)) for x in out)


def test_when_the_money_stop_says_no_the_drawn_cover_goes_and_nothing_is_bought(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, models as M, sellers as SL
    ls = lines()
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f:
        json.dump({"clock": clock(ls)}, f)
    bought = []
    fake_stage(monkeypatch)
    monkeypatch.setattr(SL, "buy", buy_stub(bought))
    monkeypatch.setattr(M, "ask_vision", look_stub([]))
    def held(p, what, need, after):
        raise CF.Held("money: no room")
    monkeypatch.setattr(CF, "_pays", held)
    p = {"id": "SC8", "title": TITLE, "plan": {}, "flags": {}}
    out = CF.covers(p, dict(script(), drawer="stage"), str(tmp_path))
    assert bought == [] and all(near_bg(x, DRAWN_BG) for x in out)


def test_a_painted_cover_made_is_kept_and_a_job_that_dies_never_pays_it_twice(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF, models as M, sellers as SL
    ls = lines()
    with open(tmp_path / "voice.json", "w", encoding="utf-8") as f:
        json.dump({"clock": clock(ls)}, f)
    bought, looked = [], []
    fake_stage(monkeypatch)
    monkeypatch.setattr(SL, "buy", buy_stub(bought, ("good", "kill")))
    monkeypatch.setattr(M, "ask_vision", look_stub(looked))
    monkeypatch.setattr(CF, "_keep", lambda p, now=None: None)
    p = {"id": "SC7", "title": TITLE, "plan": {}, "flags": {}}
    with pytest.raises(Killed):
        CF.covers(p, dict(script(), drawer="stage"), str(tmp_path))
    assert len(bought) == 2
    assert "paintedcover1" in CF.SF._rows(p)
    assert p.get("out") == "paintedcover2"
    bought2, looked2 = [], []
    monkeypatch.setattr(SL, "buy", buy_stub(bought2))
    monkeypatch.setattr(M, "ask_vision", look_stub(looked2))
    out = CF.covers(p, dict(script(), drawer="stage"), str(tmp_path))
    assert bought2 == [] and looked2 == []
    assert near_bg(out[0], (222, 96, 36)) and near_bg(out[1], DRAWN_BG)


def test_a_job_that_died_in_a_painted_picture_does_not_hold_the_film_at_its_restart(tmp_path, monkeypatch):
    from whatifs import comicfilm as CF
    p = {"id": "SC6", "title": TITLE, "plan": {}, "flags": {}, "out": "paintedcover2"}
    monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    def waits(*a, **k):
        raise CF.Waits("the next job goes on")
    monkeypatch.setattr(CF, "_pays", waits)
    with pytest.raises(CF.Waits):
        CF.make(p, str(tmp_path), None, have={})
    assert p.get("painted_lost") == ["2"] and "out" not in p or not p.get("out")


def test_both_covers_are_drawn_before_one_is_painted(tmp_path, monkeypatch):
    """A second drawing that breaks must cost nothing: no painting is bought before both drawings lie there."""
    from whatifs import clickrules as CK
    rig(tmp_path, monkeypatch); seen = []; real = CK.draw_cover
    monkeypatch.setattr(CK, "draw_cover", lambda *a, **k: seen.append("drawn") or real(*a, **k)); monkeypatch.setattr(CK, "paint_cover", lambda *a, **k: seen.append("painted") or (None, [], 1))
    CK.covers({"id": "F9", "title": TITLE}, script(), str(tmp_path), 2, fake_drawer([])); assert seen == ["drawn", "drawn", "painted", "painted"]
