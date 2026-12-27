"""26 Dec 2026: the practice life's stand-in for the stage's drawer passes the check's own eye. On its first six days every long film was refused because this picture stood still and wrote no words: a fault of the practice world, read as sixteen bad films."""
import json, os, subprocess

def test_the_stand_in_picture_moves_all_the_time_and_an_inserts_words_can_be_read(tmp_path):
    from tools import livesim_long as LL
    from whatifs import comiccheck as CK
    shots = [{"from": k * 50, "to": (k + 1) * 50, "who": [{"person": "hero"}], **({"insert": {"what": "note", "text": "subscribe"}} if k == 2 else {})} for k in range(5)]
    paper, d, out = str(tmp_path / "p.json"), str(tmp_path / "f"), str(tmp_path / "o.mp4")
    with open(paper, "w", encoding="utf-8") as f: json.dump({"fps": 25, "frames": 250, "shots": shots}, f)
    assert LL._run_draw(paper, d, 0, 250)["frames"] == 250
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "25", "-start_number", "0", "-i", os.path.join(d, "f%05d.jpg"), "-pix_fmt", "yuv420p", "-preset", "ultrafast", out], check=True)
    fr = CK.frames(out); assert max(long for _at, long in fr["runs"]) < CK.STILL_RUN_S
    assert CK.read_words(CK._frame_at(out, 5.0), "subscribe")["found"] and not CK.read_words(CK._frame_at(out, 7.0), "subscribe")["found"]

def test_the_practice_writer_answers_every_step_of_a_paper_and_the_check_and_an_order_of_two(tmp_path):
    """On the second six days the half-price orders and the look at the stills got an answer to another question: 19 papers refused, one film never judged, all by the practice world."""
    from tools import livesim_film as LF, livesim_long as LL
    from whatifs import clickrules as CR, comiccheck as CK, comicwrite as CW
    idea = {"title": "What If You Mended Every Basket For Years", "wish": "to be noticed", "engine": "grows", "palette": "warm", "opening": "line", "ending": "warm"}; steps = []; LL.NOW["says"] = LL._answers()(idea)
    def ask(role, prompt, system="", step="", **k): steps.append(step); return json.loads(LL.answer(f"comic_{step}", prompt, system))
    try:
        got = CW.run(idea, "SCPRACTICE", ask=ask, spent=lambda ep: 0.0, keep=0, stop=5000, work=str(tmp_path / "w"), tries=(2, 1)); assert len(got["lines"]) > 100 and {"spine", "choose", "words", "readers"} <= set(steps)
        from whatifs import scenecut as SC      # 27 Dec: five films public, no Short cut of any: no practice line asked anything
        words, ls, us = [], [], []
        for i, l in enumerate(got["lines"]):
            w = l["say"].split(); first = len(words); words += [{"w": x, "t0": round(4 * i + 3.8 * k / len(w), 3), "t1": round(4 * i + 3.8 * (k + 1) / len(w), 3)} for k, x in enumerate(w)]
            ls.append({"first": first, "last": len(words) - 1, "who": "NAR"}); us.append({"line": i, "words": [{"w": x["w"], "s": x["t0"], "e": x["t1"]} for x in words[first:]]})
        c = SC.choose(got, {"units": us, "clock": {"words": words, "lines": ls}}); assert c and c["j"] == LL.ASKS + 1 and c["question"].endswith("?")
        LF.SAID.update({"first": '{"a": 1}', "second": '{"b": 2}'}); body = json.dumps({"requests": [{"custom_id": x, "params": {"messages": [{"role": "user", "content": c}]}} for x, c in (("1", "second"), ("2", [{"type": "text", "text": "first"}]))]})
        assert LF.hint("POST", "https://api.anthropic.com/v1/messages/batches", body)["texts"] == ['{"b": 2}', '{"a": 1}']
        assert CK.read_look(json.loads(LL.look(CK.STILLS_Q)), "still", CK.STILLS) == [] and json.loads(LL.look(CR.PAINTED_LOOK_Q.replace("{words}", "GET OUT")))["words"] == "GET OUT" and LL.look("What is this?") is None
    finally: LL.NOW.clear(); LF.SAID.clear()


def test_the_practice_writer_takes_another_kind_of_loss_than_the_last_film(tmp_path):
    """On 27 Dec's two practice days the third paper and every one after it fell at the spine: the stand-in answered with one and the same loss, though it is told the last film's. The real writer is told the same."""
    from tools import livesim_long as LL
    from whatifs import comicwrite as CW
    idea = {"title": "What If You Mended Every Basket For Years", "wish": "to be noticed", "engine": "grows", "palette": "warm", "opening": "line", "ending": "warm"}; LL.NOW["says"] = LL._answers()(idea); kinds, lost = [], []
    ask = lambda role, prompt, system="", step="", **k: json.loads(LL.answer(f"comic_{step}", prompt, system))
    try:
        for n in range(4):
            d = CW.read_spine(ask("w", CW._prompt("THE IDEA\ntitle: x" + (f"\nwhat our last films lost, the newest first: {', '.join(lost)}. Never the kind of the first one." if lost else ""), ""), step="spine"), strict=True, last=(lost + [""])[0])
            kinds.append(d["gives_up"]["kind"]); lost = [kinds[-1]] + lost[:1]
            again = ask("w", CW._prompt("THE SPINE\n" + json.dumps(d), "WHAT THE STRANGERS NAMED\nnothing"), step="mend"); assert again["gives_up"]["kind"] == kinds[-1]      # a mend keeps the paper's own loss
    finally: LL.NOW.clear()
    assert all(a != b for a, b in zip(kinds, kinds[1:]))

def test_the_practice_drawer_draws_a_cover_with_its_front(tmp_path):
    """Every long film of the practice days wore a frame of the film: the stand-in drew no cover, so the cover's own road was never walked."""
    from tools import livesim_long as LL
    from whatifs import clickrules as CR
    o = {"line": 0, "hero": "hero", "hero_face": "sly", "other": "grubb", "other_face": "angry", "thing": "clock", "words": "ONE SECOND"}
    path, notes, faults = CR.draw_cover(o, CR.WALLS[0], str(tmp_path / "c"), LL._run_draw)
    assert os.path.isfile(path) and notes["cap_px"] > 0 and len(notes["heads"]) == 2 and not faults

def test_a_long_film_is_known_by_its_number_on_the_practice_channel():
    """The first long film that went public was called 'public without a judge's yes', though the yes stood there for that very file: the practice channel did not know which film it was."""
    from tools import livesim_world as LW
    rows = [{"id": "SC1", "sha": "aa", "sec": "601.9"}, {"id": "SC2", "sha": "bb", "sec": ""}]
    assert LW.film_by_sha(rows, "aa") == ("SC1", 601.9) and LW.film_by_sha(rows, "bb") == ("SC2", None) and LW.film_by_sha(rows, "cc") == ("", None) and LW.film_by_sha([{"id": "X", "sha": ""}], "") == ("", None)
