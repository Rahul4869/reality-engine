"""29 Dec 2026: X out, baitclip on the set job, and the names/comment-wish faults of read219 part B."""
import datetime as dt, importlib, json
import pytest
from whatifs import core, names as NM, comicidea as CI, comicfilm as CF, publish as PUB, setplan as SPL, governor as G, models as M

NOW = dt.datetime(2027, 1, 20, 12, tzinfo=dt.timezone.utc); D = dt.timedelta(days=1)


def _long(fid, days, title="A Door In The Moon", claim="The moon has a door", ask="What is behind it?"):
    core.store().append("Specials", [{"id": fid, "kind": "setfilm", "status": "POSTED", "yt_id": "y" + fid, "title": title,
                                      "ts": core.iso(NOW - days * D), "posted": core.iso(NOW - days * D)}])
    SPL._row(CI.REC, fid, NOW - days * D, title=title, json=json.dumps({"id": fid, "title": title, "dare": {"claim": claim, "ask": ask}}))


def test_x_gone():
    assert "X_POSTS_ON" not in core.DEFAULTS
    assert not any("x_post" in str(r.get("item") or "") for r in __import__("whatifs.costguard", fromlist=["x"]).lines("long"))
    import pathlib
    assert not pathlib.Path("whatifs/xpost.py").exists()
    assert "XP29" not in pathlib.Path("whatifs/manage.py").read_text(encoding="utf-8")


def test_b11_b17_tick_reads_dare_then_choose_once_at_upload(setting, monkeypatch):
    setting("NAMES_IN_FILM_ON", "TRUE"); _long("F32", 8)
    PUB.FAKE_FAULTS["youtube"] = {"comments": {"yF32": [
        {"id": "1", "author": "Spam", "text": "http://bad.example buy now", "published": core.iso(NOW)},
        {"id": "2", "author": "Ana", "text": "The door opens on tomorrow.", "published": core.iso(NOW)},
    ]}}
    seen = []; real = M.ask
    def ask(role, system, prompt, **k):
        seen.append((role, str(system), str(prompt))); return real(role, system, prompt, **k)
    monkeypatch.setattr(M, "ask", ask)
    assert NM.judge_inr() < 1.0
    assert NM.tick(NOW) == 1
    assert any("The moon has a door" in p and "What is behind it?" in p and "A Door In The Moon" in p for _r, _s, p in seen)
    src = next(r for r in core.store().rows("Stories") if r.get("kind") == NM.KIND and r.get("id") == "F32")
    assert json.loads(src["json"]).get("read_at")
    # the source film's own record is untouched until the next film takes the name
    rec = next(json.loads(r.get("json") or "{}") for r in core.store().rows("Stories") if r.get("kind") == CI.REC and r.get("id") == "F32")
    assert "next_name" not in rec
    assert "next_name" not in CF.short_rec({"title": "A Door In The Moon"}, {"engine": "rule", "palette": "sea", "opening": "thing", "ending": "gift"}, {"lines": [], "paper": {}})
    importlib.reload(NM)
    assert NM.tick(NOW + D) == 0                         # read once, persisted in the row
    assert NM.for_film("F33") == ""                      # a read chooses nothing (a comment, a preview)
    words = lambda fid: CF._words({"id": fid, "ts": core.iso(NOW)}, {"id": fid, "chapters": [], "title": "T", "wish": "w", "lines": []})[0]
    assert NM.name_line("Ana") in words("F33") and not words("F33").startswith(NM.name_line("Ana"))   # chosen at the film's upload, in the words under it, after the story (his order, 31 Dec 2026)
    assert NM.for_film("F33") == "Ana"
    importlib.reload(NM)
    assert NM.for_film("F33") == "Ana"                   # reloaded: same choice
    assert NM.take("F34") == ""                          # the source was used once
    assert NM.mark("F33", "Bo", NOW)                       # F33's own answers become a fresh source for F34
    assert NM.for_film("F33") == "Ana"                   # and F33 keeps the name it went up with
    assert NM.take("F34") == "Bo"
    assert NM.take("F35") == ""
    setting("NAMES_IN_FILM_ON", "FALSE")
    assert NM.for_film("F35", {"id": "F35", "next_name": "Ana"}) == ""
    assert NM.for_film("F33") == ""
    assert all(r.get("id") != "F35" or str(r.get("json")).find("from") < 0 for r in core.store().rows("Stories") if r.get("kind") == NM.KIND)


def test_b15_shut_money_door_does_not_burn_the_read_then_allows_it(setting):
    setting("NAMES_IN_FILM_ON", "TRUE"); _long("F40", 8)
    PUB.FAKE_FAULTS["youtube"] = {"comments": {"yF40": [{"id": "1", "author": "Ana", "text": "A clear answer here.", "published": core.iso(NOW)}]}}
    setting("GROWTH_ALLOWANCE_INR", "0")
    for k in range(4): assert NM.tick(NOW + k * D) == 0
    assert not [r for r in core.store().rows("Stories") if r.get("kind") == NM.KIND]      # a shut door is no try and no read
    setting("GROWTH_ALLOWANCE_INR", "700")
    assert NM.tick(NOW + 5 * D) == 1
    st = json.loads(next(r["json"] for r in core.store().rows("Stories") if r.get("kind") == NM.KIND and r.get("id") == "F40"))
    assert st.get("read_at") and st.get("next_name") == "Ana" and not st.get("tries")


def test_b15_three_asks_at_most_a_killed_job_counted(setting, monkeypatch):
    setting("NAMES_IN_FILM_ON", "TRUE"); _long("F41", 8)
    PUB.FAKE_FAULTS["youtube"] = {"comments": {"yF41": [{"id": "1", "author": "Ana", "text": "A clear answer here.", "published": core.iso(NOW)}]}}
    asks = []
    def killed(role, system, prompt, **k):
        asks.append(role); raise KeyboardInterrupt
    monkeypatch.setattr(M, "ask", killed)
    for k in range(5):
        try: NM.tick(NOW + k * D)
        except KeyboardInterrupt: pass
    assert len(asks) == 3
    st = json.loads(next(r["json"] for r in core.store().rows("Stories") if r.get("kind") == NM.KIND and r.get("id") == "F41"))
    assert int(st.get("tries")) == 3 and not st.get("read_at")


def test_b15_comments_off_is_persisted_and_not_asked_four_times(setting):
    setting("NAMES_IN_FILM_ON", "TRUE"); _long("F42", 8)
    PUB.FAKE_FAULTS["youtube"] = {"comments_off": True}
    assert NM.tick(NOW) == 0
    st = json.loads(next(r["json"] for r in core.store().rows("Stories") if r.get("kind") == NM.KIND and r.get("id") == "F42"))
    assert st.get("off") is True and not st.get("tries")
    PUB.FAKE_FAULTS["youtube"] = {"comments": {"yF42": [{"id": "1", "author": "Ana", "text": "A clear answer here.", "published": core.iso(NOW)}]}}
    importlib.reload(NM)
    assert NM.tick(NOW + D) == 0
    assert NM.take("F43") == ""


def test_b16_thirty_comments_and_short_lines_stay_under_the_cap(setting, monkeypatch):
    setting("NAMES_IN_FILM_ON", "TRUE"); _long("F50", 8)
    cs = [{"id": str(i), "author": f"User{i}", "text": ("long " * 70).strip(), "published": core.iso(NOW)} for i in range(35)]
    PUB.FAKE_FAULTS["youtube"] = {"comments": {"yF50": cs}}
    seen = []; real = M.ask
    def ask(role, system, prompt, **k):
        seen.append((system, prompt)); return real(role, system, prompt, **k)
    monkeypatch.setattr(M, "ask", ask)
    assert NM.tick(NOW) == 1
    system, prompt = seen[-1]
    assert len([ln for ln in prompt.splitlines() if ln[:1].isdigit() and '. "' in ln]) <= NM.JUDGE_MAX_COMMENTS
    assert NM._price(system, prompt) < NM.JUDGE_MAX_INR
    texts = [json.loads(ln.split(". ", 1)[1]) for ln in prompt.splitlines() if ln[:1].isdigit() and '. "' in ln]
    assert texts and all(len(t) <= NM.JUDGE_MAX_CHARS for t in texts)


def test_b12_b13_b14_viewer_wish_kept_exactly_capped_marked_and_ordered():
    assert CI.wish_from_comment("what if the moon had a door") == "what if the moon had a door"
    assert CI.wish_from_comment("please tell me what if the moon had a door") == ""
    assert CI.wish_from_comment("what if http://x.y bad") == ""
    # five waiting viewer wishes; the sixth is refused while they wait
    got = 0
    for i in range(6):
        got += CI.file_comment_wishes([{"id": str(i), "author": f"V{i}", "text": f"what if the moon had a door {i}", "published": core.iso(NOW)}], now=NOW)
    assert got == 5 and len(CI.waiting_comment_wishes()) == 5
    found = [{"wish": f"what if the moon had a door {i}", "from_comment": {"said": "x", "by": f"V{i}"}, "state": "waiting"} for i in range(5)]
    found += [{"wish": "to get one lost day back", "hit": "vid", "views": 1000}, {"wish": "to know what people think"}]
    ws = CI.round_wishes(found, NOW)
    assert len(ws) == CI.FROM_WISHES
    assert sum(1 for d in ws if isinstance(d.get("from_comment"), dict)) == 2
    assert any(d.get("hit") for d in ws)
    # a round that kept ideas marks the used viewer wishes with the film number
    CI._taken_comment_wishes(ws, "CIR-2027-01-20", NOW)
    taken = [d for _r, d in CI.newest(CI.WISH) if d.get("state") == "taken"]
    assert len(taken) == 2 and all(d.get("film") == "CIR-2027-01-20" and d.get("used") == "CIR-2027-01-20" for d in taken)
    # the store keeps the last twenty viewer wishes: roll 25 through, still twenty comment-wish rows
    for i in range(25):
        CI.file_comment_wishes([{"id": f"z{i}", "author": "Z", "text": f"what if a river ran backwards {i}", "published": core.iso(NOW)}], now=NOW + dt.timedelta(minutes=i))
    rows = [json.loads(r.get("json") or "{}") for r in core.store().rows("Stories") if r.get("kind") == CI.WISH]
    assert sum(1 for d in rows if isinstance(d.get("from_comment"), dict)) <= CI.COMMENT_WISHES_KEEP


def test_a_film_made_of_a_viewers_wish_marks_it_with_its_own_number():
    wish = "what if my shadow walked away one day and never came back"
    assert CI.file_comment_wishes([{"id": "1", "author": "V", "text": wish, "published": core.iso(NOW)}], now=NOW) == 1
    SPL._row(CI.IDEA, "CI1", NOW, title="What If Your Shadow Left", json=json.dumps({"title": "What If Your Shadow Left", "state": "waiting", "viewer": wish}))
    w = CF.ideas()
    importlib.reload(CF)
    CF._take(w[0], NOW, "CF77")
    d = next(d for _r, d in CI.newest(CI.WISH) if d.get("wish") == wish)
    assert d["state"] == "taken" and d["film"] == "CF77"
    assert CI.waiting_comment_wishes() == []
    assert not any(x.get("from_comment") for x in CI.round_wishes([d], NOW))
