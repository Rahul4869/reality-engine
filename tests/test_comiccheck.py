"""Job 73: the comic check (whatifs/comiccheck.py). Code finds a comic film's faults first; a model is only asked what is broken and where. Every film here is made up by ffmpeg (a test picture that turns
negative every few seconds, a pink noise), every word is invented and trivial, every look is a faked answer: offline, no key, nothing is paid (WI_FAKE=1)."""
import json, os, pathlib, re, subprocess

import numpy as np
import pytest

from whatifs import comiccheck as CC, core, release as REL, setfilm as SF

SEC, CUT = 64, 3.0
FAST = ("-c:v", "libx264", "-preset", "ultrafast", "-crf", "30", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-ar", "48000")
ff = lambda *a: subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True, capture_output=True, timeout=600)
WORDS_ROW, SOUND_ROW = 10, 1          # the row with words on its picture, the row with a sound
KINDS = ("pair", "face", "hand", "crowd", "walk", "map", "split", "thought")


# ------------------------------------------------------------------ a made-up comic film and its record
def clock(sec=SEC, cut=CUT):
    """A line every cut seconds, two words each; the last word ends with the film."""
    words, lines, t, n = [], [], 0.0, 0
    while t < sec - 1e-9:
        lines.append({"first": len(words), "last": len(words) + 1, "who": "hero"}); e = min(sec, t + cut)
        words += [{"w": f"w{n}a", "t0": round(t, 3), "t1": round(t + 0.4, 3)}, {"w": f"w{n}b", "t0": round(t + 0.5, 3), "t1": round(e if e >= sec else t + 1.2, 3)}]; t += cut; n += 1
    return {"words": words, "lines": lines}

def rows(n=None, words="HELLO THERE"):
    c = clock(); n = n or len(c["lines"]); out = []
    for i in range(n):
        out.append({"line": i, "word": 0, "kind": KINDS[i % len(KINDS)], "place": "abc"[i % 3], "crop": ("whole", "left", "middle", "right")[i % 4], "light": ("day", "night", "dusk")[(i // 3) % 3],
                    "who": [{"person": "hero", "pose": "stand", "face": "calm", "at": [0.4, 0.9], "scale": 1.0}], "move": "walk", "camera": "drift", "thing": None,
                    "words": words if i == WORDS_ROW else "", "sound": "cafe" if i == SOUND_ROW else "", "wants": "he wants the cup back", "draw": ""})
    return out

def rec(**kw):
    c = clock(); rs = rows()
    return dict({"id": "SC0001", "seconds": float(SEC), "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return", "lines": [{"say": "a b", "who": "hero", "place": "abc"[i % 3]} for i in range(len(c["lines"]))],
                 "clock": c, "rows": rs, "chapters": [[0, "One"]], "sounds": [[CUT * SOUND_ROW, "cafe"]], "missed": []}, **kw)

def box(path, s, px=64, ink=(20, 20, 20), paper=(250, 250, 245)):
    """A box of words as comicshots draws it (drawn.font, its paper, its pad)."""
    from PIL import Image, ImageDraw
    from whatifs import drawn as DR
    f = DR.font(px); x0, y0, x1, y1 = f.getbbox(s); pad = px // 3
    im = Image.new("RGB", (x1 - x0 + 2 * pad, y1 - y0 + 2 * pad), paper); ImageDraw.Draw(im).text((pad - x0, pad - y0), s, font=f, fill=ink); im.save(path); return path

def make(out, sec=SEC, cut=CUT, vf="", af="", words=("HELLO THERE", 64, (20, 20, 20), (250, 250, 245)), y=40, size="1920x1080"):
    """The film: a test picture that turns negative every cut seconds (a picture change) and moves all the time, pink noise at -14 LUFS, a box of words over the words row's shot (none: words=None)."""
    text = box(str(out) + ".png", words[0], *words[1:]) if words else None
    pic = f"testsrc2=size={size}:rate=10:duration={sec},negate=enable='lt(mod(t\\,{2 * cut})\\,{cut})'" + (f",{vf}" if vf else "")
    snd = "loudnorm=I=-14:TP=-3:LRA=7" + (f",{af}" if af else "")
    a, b = CUT * WORDS_ROW, CUT * (WORDS_ROW + 1)
    if text: ff("-f", "lavfi", "-i", pic, "-f", "lavfi", "-i", f"anoisesrc=color=pink:duration={sec}:sample_rate=48000:seed=7", "-i", text, "-filter_complex", f"[0:v][2:v]overlay=x=(W-w)/2:y={y}:enable='between(t,{a},{b})'[v]", "-map", "[v]", "-map", "1:a", "-af", snd, *FAST, "-shortest", out)
    else: ff("-f", "lavfi", "-i", pic, "-f", "lavfi", "-i", f"anoisesrc=color=pink:duration={sec}:sample_rate=48000:seed=7", "-af", snd, *FAST, "-shortest", out)
    return pathlib.Path(out)

@pytest.fixture(scope="module")
def dir_():
    from tests.conftest import _TMP
    d = pathlib.Path(_TMP) / "comic_check"; d.mkdir(exist_ok=True); return d

@pytest.fixture(scope="module")
def film(dir_):
    p = dir_ / "clean.mp4"
    return p if p.exists() else make(p)

@pytest.fixture
def short(monkeypatch):
    monkeypatch.setattr(CC, "LENGTH_S", (60.0, 70.0))      # the length bound injected: a film of 64 s, every other bound stands

def faults(path, r=None):
    return [f for f, _m in CC.code_faults(path, r or rec())[0]]

def one(path, word, r=None):
    got = faults(path, r); assert got and any(word in f for f in got), got
    assert all(f.startswith("at ") and " s: " in f for f in got), got
    return got


# ------------------------------------------------------------------ part 1: code on the film
def test_the_clean_short_film_has_no_fault(film, short):
    found, m = CC.code_faults(film, rec()); assert found == [], found
    assert m["size"] == CC.SIZE and m["changes"] >= 20 and m["longest_still_s"] <= 0.2 and m["still_share"] == 0, m
    assert CC.still_s_of({"runs": [(0.0, CC.STILL_RUN_S), (9.0, 1.2), (20.0, 0.01)]}) == CC.STILL_RUN_S + 1.2

def test_its_length_outside_540_to_840_s(film):
    got = one(film, "length: 64 s"); assert got[0].startswith("at 0 s: length")

def test_a_film_not_1920_by_1080(dir_, short):
    one(make(dir_ / "small.mp4", size="1280x720"), "size: 1280x720")

def test_black_bars(dir_, short):
    one(make(dir_ / "bars.mp4", vf="scale=1920:800,pad=1920:1080:0:140"), "bars:")

def test_frozen_for_1_6_s(dir_, short):
    p = make(dir_ / "frozen.mp4", vf="split[a][b];[a][b]freezeframes=first=201:last=215:replace=200")      # 1.6 s at 10 frames a second, from 20 s
    got = one(p, "frozen: nothing changes for 1.6 s"); assert any(f.startswith("at 20 s: frozen") for f in got), got
    assert not any("frozen" in f for f in faults(make(dir_ / "frozen_15.mp4", vf="split[a][b];[a][b]freezeframes=first=201:last=214:replace=200"), rec())), "1.5 s is not over 1.5 s"

def test_silent_for_1_s(dir_, short):
    got = one(make(dir_ / "silent.mp4", af="volume=enable='between(t,20,21.3)':volume=0"), "silent: nothing is heard"); assert any(f.startswith("at 20 s: silent") for f in got), got
    assert not any("silent" in f for f in faults(make(dir_ / "silent_07.mp4", af="volume=enable='between(t,20,20.7)':volume=0"))), "under a second is no silence"

def test_nine_picture_changes_a_minute(dir_, short):
    got = one(make(dir_ / "nine.mp4", cut=6.6), "picture changes in the minute from here, under 17"); assert any(" 9 picture changes" in f or ": 9 picture" in f for f in got), got

def test_still_for_over_3_per_cent(dir_, short):
    vf = ";".join(f"{'' if k == 0 else f'[c{k - 1}]'}split[a{k}][b{k}];[a{k}][b{k}]freezeframes=first={f + 1}:last={f + 7}:replace={f}" + (f"[c{k}]" if k < 3 else "") for k, f in enumerate((50, 150, 250, 450)))
    p = make(dir_ / "still.mp4", vf=vf)      # four stills of 0.8 s each: none of them frozen, 3.2 s of 64 together
    got = one(p, "still:"); assert not any("frozen" in f for f in got), got

def test_black_loud_and_peak(dir_, short):
    one(make(dir_ / "black.mp4", vf="drawbox=c=black:t=fill:enable='between(t,40,43.5)'"), "black: the picture is black")
    one(make(dir_ / "quiet.mp4", af="volume=-20dB"), "loudness:")
    one(make(dir_ / "loud.mp4", af="volume=14dB"), "loudness: its peak is")

def test_spoken_words_missing_and_a_sound_never_placed(film, short):
    got = one(film, "line 3 is not heard", rec(missed=[3])); assert any(f.startswith(f"at {CUT * 3:.0f} s: line 3") for f in got), got
    got = one(film, "its sound 'cafe' is never placed", rec(sounds=[])); assert any(f.startswith(f"at {CUT * SOUND_ROW:.0f} s: row {SOUND_ROW}") for f in got), got
    one(film, "never placed", rec(sounds=[[SEC + 5.0, "cafe"]]))      # placed after the film ends is not placed

def test_words_code_cannot_read(dir_, film, short):
    one(make(dir_ / "w_small.mp4", words=("HELLO THERE", 24, (20, 20, 20), (250, 250, 245))), "pixels high, under 40")
    one(make(dir_ / "w_grey.mp4", words=("HELLO THERE", 64, (120, 120, 120), (160, 160, 160))), "contrast of 1.")
    one(make(dir_ / "w_low.mp4", y=930), "lowest fifth, under a caption")
    one(make(dir_ / "w_none.mp4", words=None), "the words 'HELLO THERE' cannot be read by code")
    r = rec(); r["rows"][WORDS_ROW]["words"] = "GOOD NIGHT"; one(film, "the words 'GOOD NIGHT' cannot be read by code", r)      # the words of the row are not on its picture

def test_the_rows_are_checked_by_comicshots(film, short):
    r = rec(); r["rows"][5]["kind"], r["rows"][5]["crop"] = r["rows"][4]["kind"], r["rows"][4]["crop"]
    got = one(film, "the same kind and crop as the row before", r); assert any(f.startswith(f"at {CUT * 5:.0f} s: row 5") for f in got), got

def store_rec(fid, r, tmp_path):
    wd = tmp_path / "rec"; wd.mkdir(exist_ok=True); (wd / "comic.json").write_text(json.dumps(r), encoding="utf-8"); SF._store({"id": fid}, "rec", str(wd), ["comic.json"])

def film_row(fid, path, **kw):
    row = dict({"id": fid, "kind": "setfilm", "format": "comic", "sha": REL.sha(str(path)), "file": f"drive:{fid}.mp4", "checks": "", "status": "", "title": "x"}, **kw)
    core.store().append("Specials", [row]); return row

def test_a_film_or_record_that_cannot_be_read_is_void_never_pass(film, short, tmp_path):
    row = film_row("SC0002", film); assert CC.verdict(row, str(film))[0] == "void"      # no record in Drive
    store_rec("SC0002", rec(id="SC0002"), tmp_path); s, ev = CC.verdict(row, str(film)); assert s in ("pass", "fail") and ev["faults"] == [], ev
    bad = tmp_path / "bad.mp4"; bad.write_bytes(b"not a film"); s, ev = CC.verdict(dict(row, sha=REL.sha(str(bad))), str(bad)); assert s == "void" and "could not be measured" in ev["why"], ev
    s, ev = CC.verdict(dict(row, sha="0" * 64), str(film)); assert s == "void" and "could not be had" in ev["why"]
    store_rec("SC0003", {"id": "SC0003"}, tmp_path); s, ev = CC.verdict(film_row("SC0003", film), str(film)); assert s == "void" and "record" in ev["why"]

def test_a_fault_fails_the_film_and_names_its_second(film, short, tmp_path):
    store_rec("SC0004", rec(id="SC0004", missed=[2]), tmp_path); s, ev = CC.verdict(film_row("SC0004", film), str(film))
    assert s == "fail" and ev["faults"] == [f"at {CUT * 2:.0f} s: line 2 is not heard: its words are missing in the finished sound"] and CC.SAYS in ev["why"], ev


# ------------------------------------------------------------------ part 2: sameness
SAY = "the cup is on the table and the small dog looks at it for a long time"

def short_rec(fid, **kw):
    return {"kind": "comicrec", "id": fid, "json": json.dumps(dict({"title": "x", "engine": "grows", "palette": "warm", "opening": "thing", "ending": "return"}, **kw))}

def test_the_same_engine_within_the_last_3_films():
    me = short_rec("SC0100", engine="hunt", palette="sea", opening="chase", ending="gift")
    last = [short_rec("SC0099"), short_rec("SC0098"), short_rec("SC0097", engine="hunt")]
    assert CC.alike(me, last) == ["engine: 'hunt' as one of the last 3 films"]
    assert CC.alike(me, last[:2] + [short_rec("SC0097")] + [short_rec("SC0096", engine="hunt")]) == []      # the fourth film back may have it

def test_the_same_palette_within_the_last_4_films():
    me = short_rec("SC0100", engine="hunt", palette="sea", opening="chase", ending="gift")
    assert CC.alike(me, [short_rec("SC0099"), short_rec("SC0098"), short_rec("SC0097"), short_rec("SC0096", palette="sea")]) == ["palette: 'sea' as one of the last 4 films"]
    assert CC.alike(me, [short_rec(f"SC00{90 + k}") for k in range(4)] + [short_rec("SC0089", palette="sea")]) == []

def test_the_same_opening_or_ending_as_either_of_the_last_2():
    me = short_rec("SC0100", engine="hunt", palette="sea", opening="chase", ending="gift")
    assert CC.alike(me, [short_rec("SC0099"), short_rec("SC0098", opening="chase")]) == ["opening: 'chase' as one of the last 2 films"]
    assert CC.alike(me, [short_rec("SC0099", ending="gift"), short_rec("SC0098")]) == ["ending: 'gift' as one of the last 2 films"]
    assert CC.alike(me, [short_rec("SC0099"), short_rec("SC0098"), short_rec("SC0097", opening="chase", ending="gift")]) == []
    full = rec(id="SC0101", engine="hunt", palette="sea", opening="chase", ending="gift", lines=[]); assert CC.alike(full, [short_rec("SC0099", engine="hunt")]) == ["engine: 'hunt' as one of the last 3 films"]      # a full record and a short one alike

def test_words_too_near_by_the_similarity_check():
    a = rec(id="SC0110", lines=[{"say": SAY, "who": "hero", "place": "a"}] * 3, engine="rule", palette="cool", opening="sound", ending="riddle")
    assert CC.alike(a, []) == []
    b = dict(a, id="SC0111"); got = CC.alike(b, [a]); assert any(f.startswith("words: 100 per cent of them as in film SC0110") for f in got), got
    c = dict(a, id="SC0112", lines=[{"say": "a red kite flies over the hill while two birds sing in the old tree by the gate", "who": "hero", "place": "a"}]); assert not any(f.startswith("words") for f in CC.alike(c, [a]))

def test_frames_too_near_by_the_look_check(film, dir_):
    a = rec(id="SC0120", lines=[], engine="trade", palette="candy", opening="person", ending="twist")
    assert CC.alike(a, [], path=str(film)) == []
    got = CC.alike(dict(a, id="SC0121"), [a], path=str(film)); assert any(f.startswith("frames: 100 per cent of them near those of film SC0120") for f in got), got
    other = make(dir_ / "other.mp4", vf="hue=h=90,rotate=PI/2"); assert not any(f.startswith("frames") for f in CC.alike(dict(a, id="SC0122"), [a], path=str(other)))

def test_inside_one_film_comicshots_check_is_called_not_copied(monkeypatch):
    r = rec(id="SC0130", lines=[]); r["rows"][5]["kind"], r["rows"][5]["crop"] = r["rows"][4]["kind"], r["rows"][4]["crop"]
    assert CC.alike(r, []) == [f"at {CUT * 5:.0f} s: row 5: the same kind and crop as the row before ({r['rows'][5]['kind']}, {r['rows'][5]['crop']})"]
    r = rec(id="SC0131", lines=[]); n = len(r["rows"])
    for i in range(0, n, 2): r["rows"][i]["kind"] = "pair"
    for i in range(1, n, 2): r["rows"][i]["kind"] = "face"
    got = CC.alike(r, []); assert any("kind pair has" in f and "over 35 per cent" in f for f in got), got
    r = rec(id="SC0132", lines=[]); r["rows"][3].update(place=r["rows"][0]["place"], light=r["rows"][0]["light"], crop=r["rows"][0]["crop"])
    got = CC.alike(r, []); assert any("comes back with the same light and crop" in f for f in got), got
    from whatifs import comicshots as CS
    asked = []; monkeypatch.setattr(CS, "check", lambda rows, clock: asked.append(len(rows)) or ["row 2 at 6.00 s: the same kind and crop as the row before (face, left)", "row 4 at 12.00 s: missing field camera"])
    assert CC.alike(rec(id="SC0133", lines=[]), []) == ["at 6 s: row 2: the same kind and crop as the row before (face, left)"] and asked == [len(rows())]      # its sameness, not its other faults
    src = open(CC.__file__, encoding="utf-8").read(); assert "KIND_MOST" not in src and "0.35" not in src      # held by comicshots, never a copy here


# ------------------------------------------------------------------ part 3: two looks, faked answers
class Looks:
    """Faked looks: what each is asked, and the answer it gives."""
    def __init__(self, a=None, b=None): self.a, self.b, self.asked = a if a is not None else {"broken": []}, b if b is not None else {"broken": []}, []
    def see(self, page_path, prompt, episode=None):
        import cv2
        im = cv2.imread(page_path); self.asked.append(("see", prompt, im.shape[:2])); return self.a
    def watch(self, small, prompt, seconds, episode=None, room=None): self.asked.append(("watch", prompt, os.path.getsize(small), room)); return self.b

def judged(fid, film, tmp_path, lk, **kw):
    store_rec(fid, rec(id=fid, **kw), tmp_path); return CC.verdict(film_row(fid, film), str(film), see=lk.see, watch=lk.watch)

@pytest.fixture
def room(monkeypatch):
    from whatifs import governor as G
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 5000.0)

def test_both_looks_are_asked_after_clean_code_and_only_what_is_broken(film, short, tmp_path, room):
    lk = Looks(); s, ev = judged("SC0200", film, tmp_path, lk); assert s == "pass" and [x[0] for x in lk.asked] == ["see", "watch"], (s, ev)
    assert lk.asked[0][2] == (4 * 270, 6 * 480)      # one page of 24 stills
    for q in (CC.STILLS_Q, CC.WATCH_Q):
        low = q.lower(); assert "only what is broken" in low or "name only what is broken" in low
        for w in ("good", "best", "score", "rate", "like", "enjoy", "funny", "would you"): assert not re.search(rf"\b{w}\b", low), (w, q)
    assert CC.SAYS in ev["why"] and "good" not in ev["why"].replace(CC.SAYS, "")      # nothing ever says a film is good

def test_a_broken_still_fails_the_film_at_its_second_and_the_whole_film_is_not_bought(film, short, tmp_path, room):
    lk = Looks(a={"broken": [{"still": 5, "what": "an arm bent the wrong way"}], "why": "a fine film otherwise"}); s, ev = judged("SC0201", film, tmp_path, lk)
    t = CC.still_s(5, SEC); assert s == "fail" and ev["faults"] == [f"at {t:.0f} s: still 5: an arm bent the wrong way (a look)"] and [x[0] for x in lk.asked] == ["see"], ev

def test_the_whole_film_names_a_second(film, short, tmp_path, room):
    lk = Looks(b={"broken": [{"second": 40, "what": "the voice breaks off"}, {"second": 999, "what": "outside the film"}, {"what": "no second"}]}); s, ev = judged("SC0202", film, tmp_path, lk)
    assert s == "fail" and ev["faults"] == ["at 40 s: the voice breaks off (a look)"] and ev["mend"] == [CC.mend_of_row(rec()["rows"], 13)], ev

def test_an_answer_that_only_praises_adds_nothing_and_one_not_read_is_void(film, short, tmp_path, room):
    lk = Looks(a={"broken": [], "why": "a lovely film, the best yet"}, b={"broken": [], "score": 10}); s, ev = judged("SC0203", film, tmp_path, lk); assert s == "pass" and "lovely" not in json.dumps(ev)
    for a, b in (({"verdict": "great film"}, None), (None, None), ("broken", None), ({"broken": []}, {"looks": "fine"}), ({"broken": []}, None)):
        lk = Looks(a=a if a is not None else 0, b=b if b is not None else 0); lk.a = a; lk.b = b
        s, ev = judged("SC0204", film, tmp_path, lk); assert s == "void" and "could not be read" in ev["why"], (a, b, ev)

def test_no_look_when_code_finds_a_fault(film, short, tmp_path, room):
    lk = Looks(); s, ev = judged("SC0205", film, tmp_path, lk, missed=[1]); assert s == "fail" and lk.asked == []

def test_each_look_is_paid_only_when_the_money_door_holds_it(film, short, tmp_path, monkeypatch):
    from whatifs import governor as G
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 0.0); lk = Looks(); s, ev = judged("SC0206", film, tmp_path, lk)
    assert s == "void" and "the money door said no" in ev["why"] and lk.asked == []
    left = [CC.stills_inr() + 0.01, CC.watch_inr(SEC) - 0.01]; monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: left.pop(0))      # the page fits, then what is left does not hold the whole film
    lk = Looks(); s, ev = judged("SC0207", film, tmp_path, lk)
    assert s == "pass" and [x[0] for x in lk.asked] == ["see", "watch"], (s, ev)
    assert lk.asked[-1][-1] is not None and lk.asked[-1][-1] < CC.WHOLE_ROOM_TOK
    a, b = CC.stills_inr(), CC.watch_inr(600); assert 0 < a and 0 < b; print(f"comic check looks, the most by the code's prices: stills Rs {a:.2f}, the whole film of 600 s Rs {b:.2f}, of 840 s Rs {CC.watch_inr(840):.2f}")

def test_the_default_roads_are_models_ask_vision_and_ask_video(film, short, tmp_path, room, monkeypatch):
    from whatifs import models as M
    got = []; rv, rw = M.ask_vision, M.ask_video
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: got.append("vision") or rv(*a, **k)); monkeypatch.setattr(M, "ask_video", lambda *a, **k: got.append(("video", k.get("role"))) or rw(*a, **k))
    store_rec("SC0208", rec(id="SC0208"), tmp_path); s, ev = CC.verdict(film_row("SC0208", film), str(film)); assert s == "pass" and got == ["vision", ("video", CC.WATCH_ROLE)], (got, ev)


# ------------------------------------------------------------------ part 4: mending
def row_of(fid):
    return next(r for r in core.store().rows("Specials") if r.get("id") == fid)

def test_each_fault_names_its_mend():
    rs = rows(); rs[4]["kind"] = "picture"
    assert CC.mend_of_row(rs, 4) == {"picture": 4} and CC.mend_of_row(rs, 5) == {"scene": 5}
    assert CC.mend_of_row(rs, 7, "place b comes back with the same light and crop as last time (day, left)") == {"place": "b"}
    rs[6]["place"] = rs[5]["place"]; assert CC.mend_of_row(rs, 6) == {"scene": 5}      # the first row of its scene: the rows in a row with one place
    c = clock(); assert CC.line_at(c, 7.0) == 2 and CC.line_at(c, 0.0) == 0

def test_two_rounds_of_mends_then_a_fault_is_final(film, short, tmp_path, room):
    store_rec("SC0300", rec(id="SC0300", missed=[4]), tmp_path); row = film_row("SC0300", film)
    s, ev = CC.verdict(row, str(film)); assert s == "fail" and ev["mend"] == [{"line": 4}] and not ev.get("final") and "mend 1" in row_of("SC0300")["checks"], ev
    s, ev = CC.verdict(row_of("SC0300"), str(film)); assert s == "fail" and ev["mend"] == [{"line": 4}] and "mend 2" in row_of("SC0300")["checks"], ev
    s, ev = CC.verdict(row_of("SC0300"), str(film)); assert s == "fail" and ev["mend"] == [] and ev["final"] and "final" in row_of("SC0300")["checks"], ev
    assert ev["faults"] == [f"at {CUT * 4:.0f} s: line 4 is not heard: its words are missing in the finished sound"]

def test_a_fault_no_mend_reaches_is_final_at_once(film, tmp_path, room):
    store_rec("SC0301", rec(id="SC0301"), tmp_path); s, ev = CC.verdict(film_row("SC0301", film), str(film))      # 64 s: outside 540 to 840 s, nothing drawn again makes it longer
    assert s == "fail" and ev["final"] and ev["mend"] == [] and "final" in row_of("SC0301")["checks"] and "mend" not in row_of("SC0301")["checks"].replace("no mend", ""), ev

def test_what_no_code_and_no_look_can_see_stands_not_checked(film, short, tmp_path, room):
    store_rec("SC0302", rec(id="SC0302"), tmp_path); s, ev = CC.verdict(film_row("SC0302", film), str(film)); ch = row_of("SC0302")["checks"]
    assert s == "pass" and ev["not_checked"][:4] == ["is it funny", "is it felt", "voice by ear", "a title already taken"]
    assert "NOT CHECKED: is it funny, is it felt, voice by ear, a title already taken" in ch and CC.SAYS in ch, ch
    r = rec(id="SC0303"); r["rows"][2].update(kind="count", words="ten days")
    store_rec("SC0303", r, tmp_path); s, ev = CC.verdict(film_row("SC0303", film), str(film)); assert "the running numbers of a count" in ev["not_checked"] and "the running numbers of a count" in row_of("SC0303")["checks"], ev
    for k in ("SC0300", "SC0302"):
        if any(x.get("id") == k for x in core.store().rows("Specials")): assert "NOT CHECKED" in row_of(k)["checks"]

def test_a_void_leaves_the_round_as_it_was(film, short, tmp_path, room):
    row = film_row("SC0304", film, checks="code: mend 1"); s, _ev = CC.verdict(row, str(film)); assert s == "void" and row_of("SC0304")["checks"] == "code: mend 1"



# ------------------------------------------------------------------ part 5: one branch in setjudge.verdict
def test_a_comic_film_goes_to_the_comic_check_before_the_proof_of_the_sets_looks(film, monkeypatch):
    from whatifs import joinfilm as JF, setjudge as SJ
    asked = []; monkeypatch.setattr(CC, "verdict", lambda row, path=None: asked.append((row["id"], path)) or ("pass", {"why": "stand-in"}))
    monkeypatch.setattr(JF, "verdict", lambda row, path=None: asked.append(("joined", row["id"])) or ("fail", {"why": "joined stand-in"}))
    film_row("SC0400", film); assert SJ.verdict("SC0400", str(film)) == ("pass", {"why": "stand-in"}) and asked == [("SC0400", str(film))]      # no proof of the sets' looks is asked of it
    film_row("SJ0400", film, format="joined"); assert SJ.verdict("SJ0400", str(film))[1]["why"] == "joined stand-in" and asked[-1] == ("joined", "SJ0400")      # a joined film as before
    film_row("SF0400", film, format=""); s, ev = SJ.verdict("SF0400", str(film)); assert s == "void" and ev["why"].startswith("NOT CHECKED: ") and len(asked) == 2      # a set's film as before: its looks not proven
    film_row("SC0401", film, kind="short"); assert SJ.verdict("SC0401", str(film))[0] == "void" and len(asked) == 2      # only a film of kind setfilm

def test_the_version_of_the_sets_judge_is_unchanged():
    from whatifs import setjudge as SJ
    assert SJ.version() == "98210e8ceb9c"      # as at 4b3928b9: the branch hashes nothing new

def test_the_maker_may_hand_over_the_full_record_with_the_film_at_hand(film, short, tmp_path, room):
    lk = Looks(); s, ev = CC.verdict(rec(id="SC0500"), str(film), see=lk.see, watch=lk.watch); assert s == "pass" and len(lk.asked) == 2, ev      # comicfilm (Job 74) calls it so, before its row is written
    assert CC.verdict(rec(id="SC0501", missed=[1]), str(film), see=lk.see, watch=lk.watch)[1]["mend"] == [{"line": 1}]
    assert CC.verdict(rec(id="SC0502"), None)[0] == "void" and CC.verdict(rec(id="SC0502"), str(tmp_path / "none.mp4"))[0] == "void"


# ------------------------------------------------------------------ 26 Dec 2026 (gap 70): the door does not pay for the maker's question a second time, it asks a stranger's
def test_the_door_asks_a_stranger_what_the_maker_did_not_ask(film, short, tmp_path, monkeypatch):
    from whatifs import release as REL
    asked = []; said = {"about": "a man whose kettle tells the truth", "leave": [{"second": 41, "why": "the same joke again"}], "lost": []}
    def watch(small, prompt, seconds, ep=None): asked.append(prompt); return said
    never = lambda *a, **k: pytest.fail("the maker's question was paid again")
    store_rec("SC0600", rec(id="SC0600", looked=REL.sha(str(film))), tmp_path); s, ev = CC.verdict(film_row("SC0600", film), str(film), see=never, watch=watch)
    assert s == "pass" and asked == [CC.viewer_question("the biggest hit of its kind that you know")] and {k: ev["stranger"][k] for k in said} == said, ev      # V1 (29 Dec 2026): his question gets two lines more, the direction at its head
    ch = row_of("SC0600")["checks"]; assert "a stranger: a man whose kettle tells the truth" in ch and "would leave at 41 s: the same joke again" in ch


def test_a_stranger_who_cannot_be_had_holds_no_film_the_maker_looked_at(film, short, tmp_path):
    from whatifs import release as REL
    def broken(*a, **k): raise RuntimeError("no answer")
    for i, w in enumerate((broken, lambda *a, **k: "no list")):
        fid = f"SC061{i}"; store_rec(fid, rec(id=fid, looked=REL.sha(str(film))), tmp_path); s, ev = CC.verdict(film_row(fid, film), str(film), watch=w); assert s == "pass" and "what a stranger says of it" in ev["not_checked"], ev


def test_a_film_other_than_the_one_the_maker_looked_at_is_looked_at_anew(film, short, tmp_path):
    lk = Looks(); store_rec("SC0620", rec(id="SC0620", looked="0" * 64), tmp_path); s, ev = CC.verdict(film_row("SC0620", film), str(film), see=lk.see, watch=lk.watch); assert s == "pass" and len(lk.asked) == 2, ev
