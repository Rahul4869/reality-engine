"""1 Jan 2027 (his item 1882): the dashboard's first screen answers his five questions from real rows (whatifs/face.py), the Sunday message says the same, and what belongs to a channel that was replaced is never told as this one's."""
import datetime as dt, json, os, shutil, subprocess
import pytest
from whatifs import core, dash as DS, digests as DG, face as FACE, notify as NT

PAGE = "mission_control/mission_control.html"
NOW = core.now_utc
def ago(h): return core.iso(NOW() - dt.timedelta(hours=h))
def day(n): return (NOW() - dt.timedelta(days=n)).date().isoformat()

def channel(setting):
    """A channel three weeks old: two long films and three Shorts out, one film in the making and one with its hour, a month's rows of money, a card that waits, a rule learned."""
    for k, v in {"TWO_SCREENS_ON": "TRUE", "MESSAGES_FEW_ON": "TRUE", "STORY_ON": "TRUE", "COMIC_ON": "TRUE", "NEEDS_LIST_ON": "TRUE", "CARDS_RULE_ON": "TRUE", "YT_CHANNEL_REPLACED_AT": ago(24 * 21), "RETENTION_MIN_VIEWS": "100", "JUDGED_ON": "TRUE"}.items(): setting(k, v)
    st = core.store()
    st.append("Scoreboard", [{"date": day(40), "subs": "900", "hours": "3000", "shorts_90": "5", "src": "old"}] + [{"date": day(n), "subs": str(430 - 18 * n), "hours": str(610 - 27 * n), "shorts_90": str(210000 - 9000 * n), "src": "YouTube Analytics"} for n in range(20, -1, -1)])
    films = [("SF1", "setfilm", "The Town That Forgot Your Name", 24 * 9, "", 742), ("SF2", "setfilm", "You Wake Up Invisible on Your Wedding Day", 24 * 4, "", 815), ("SH1", "short", "Your Shadow Leaves Without You", 24 * 7, "18400", 48), ("SH2", "short", "One Door Opens Into Yesterday", 24 * 3, "9100", 52), ("OLD", "short", "A Film Of The Old Channel", 24 * 30, "7", 50)]
    st.append("Specials", [{"ts": ago(h), "made": ago(h), "id": i, "kind": k, "title": t, "yt_id": "y" + i, "status": "POSTED", "views_7d": v, "sec": str(s)} for i, k, t, h, v, s in films] + [{"ts": ago(2), "id": "SF3", "kind": "setfilm", "title": "The Last Train Runs Under the Sea", "yt_id": "ySF3", "status": "POSTED", "sec": "801"}])
    st.append("Publish_Ledger", [{"ts": ago(h), "yt_id": "y" + i, "public_at": ago(h)} for i, _k, _t, h, _v, _s in films]) if "Publish_Ledger" in core.TABS else None
    st.append("Stories", [{"ts": ago(3), "kind": "comicsend", "id": f"{i}|send", "json": json.dumps({"n": 0, "at": at})} for i, at in (("SF1", ago(24 * 9)), ("SF2", ago(24 * 4)), ("SF3", ago(-26)))]
              + [{"ts": ago(20), "kind": "comicfilm", "id": "CF9", "title": "A City Where Nobody Can Lie", "short_id": "", "json": json.dumps({"id": "CF9", "title": "A City Where Nobody Can Lie", "step": "pictures", "begun": ago(20)})}])
    life = lambda i, k, h, views, pct, subs: {"yt_id": "y" + i, "video_key": i, "kind": k, "published": ago(h), "marks": json.dumps({"7": [7.0, views]}), "days": json.dumps([[0, views // 2, views // 3, views * pct / 200, 9, subs // 2], [1, views - views // 2, views // 3, views * pct / 200, 9, subs - subs // 2]]), "sources": "{}", "covered": "5", "best": str(views // 2), "state": "", "verdict": "", "read_at": ago(5)}
    st.append("Lifetime", [life("SF1", "long", 24 * 9, 5200, 34, 96), life("SF2", "long", 24 * 4, 12400, 43, 210), life("SH1", "short", 24 * 7, 18400, 81, 40), life("SH2", "short", 24 * 3, 9100, 74, 12), life("OLD", "short", 24 * 30, 700, 9, 0)])
    at = core.iso(NOW().replace(hour=0, minute=1))
    st.append("Cost_Log", [{"ts": at, "episode_id": e, "item": i, "provider": p, "inr": str(r), "basis": "measured"} for e, i, p, r in
                           (("CF9", "claude_opus", "anthropic", 412), ("CF9", "gemini_pro", "google", 96), ("CF9", "hero_clip", "fal", 388), ("CF9", "image", "fal", 251), ("CF9", "eleven_tts", "eleven", 183), ("CF9", "eleven_sound_music", "eleven", 59), ("", "whatsapp", "meta", 3))])
    st.append("Playbook", [{"rule_id": "P1", "department": "story", "rule": "The first picture shows the deed itself, not the place", "status": "active", "added": ago(40), "since": ago(40), "for": "short"}])
    st.append("Run_Log", [{"ts": ago(0.2), "job": "tick", "level": "INFO", "message": "ok"}])
    return st

def test_the_newest_film_stands_first_and_the_message_says_the_same_views(setting, monkeypatch):
    from whatifs import longcold as LC
    monkeypatch.setattr(LC, "week_lines", lambda now=None: ["12,400 views: " + LC.PLAIN["followup_next"] + ".", "Shown to 90,000, clicked by 1 in 12: " + LC.PLAIN["followup_next"] + "."])
    channel(setting); went = FACE.went()["rows"]
    assert [r["at"] for r in went] == sorted((r["at"] for r in went), reverse=True) and went[0]["title"] == "One Door Opens Into Yesterday"
    assert "You Wake Up Invisible on Your Wedding Day (12,400 views)" in NT.week_line() and "not read yet" not in NT.week_line()
    learned = FACE.learned()["rows"]; assert "A film reached 12,400 views, so its follow-up is made next." in learned and "A film took off (shown to 90,000, clicked by 1 in 12), so its follow-up is made next." in learned and not any("stand-in" in x for x in learned), learned

def rendered(snap, tmp_path, name="s"):
    if not shutil.which("node"): pytest.skip("node not installed")
    p = tmp_path / f"{name}.json"; p.write_text(json.dumps(snap), encoding="utf-8")
    run = subprocess.run(["node", "mission_control/render_check.mjs", PAGE, str(p), "--dump"], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert run.returncode == 0 and run.stdout.startswith("ALL TABS RENDERED"), run.stdout[-600:] + run.stderr[-300:]
    return json.loads(run.stdout.strip().splitlines()[-1])

def test_the_first_screen_answers_from_real_rows(setting, tmp_path):
    channel(setting); NT.send("recharge", "fal has USD 3 left; the next film needs USD 9. Recharge fal.", [("Done", "FUNDED fal")], tier="now", default="the next film waits", dedupe_key="recharge|fal")
    snap = DS.build_snapshot(); h = snap["home"]; out = os.environ.get("DASHQ_OUT")
    if out: open(out, "w", encoding="utf-8").write(json.dumps(snap))
    went = h["went"]["rows"]; assert went[0]["id"] == "SH2" and all(r["views"] and r["src"] for r in went)
    assert "A Film Of The Old Channel" not in json.dumps(h)
    sf2 = next(r for r in went if r["id"] == "SF2"); assert sf2["pct"] == 43 and sf2["stay"] == "43% watched, about 5 min 50 s" and sf2["subs"] == 210
    long_, short_ = h["stay"]["rows"]; assert (long_["pct"], long_["films"], long_["aim"]) == (40, 2, 40) and short_["pct"] == 79
    nx = h["next"]["rows"]; assert [r["title"] for r in nx][:2] == ["The Last Train Runs Under the Sea", "A City Where Nobody Can Lie"] and nx[0]["when"] and "Finished. It opens" in nx[0]["say"]
    assert nx[1]["say"].startswith("Now its pictures are being painted.") and [s["state"] for s in nx[1]["steps"]] == ["done", "done", "now", "", "", ""]
    m = h["money"]; assert m["left"] == m["cap"] - m["spent"] and {r["label"]: r["inr"] for r in m["rows"]} == {"Stories, writing and checks": 508, "Moving scenes": 388, "Pictures": 251, "Voices": 183, "Music and sounds": 59, "Messages to you": 3}
    assert any("The first picture shows the deed itself" in x for x in h["learned"]["rows"])
    page = rendered(snap, tmp_path)["home"]
    for words in ("Everything is running", "What went up", "Do people stay?", "The road to income", "What comes next", "Rupees,", "Learned and changed by itself", "430", "watch hours"): assert words in page, words
    for word in ("Scoreboard", "Cost_Log", "Lifetime", "setfilm", "undefined", "NaN", "null"): assert word not in page, word

def test_a_replaced_channel_leaves_no_loss_and_no_film_behind(setting):
    channel(setting)
    bars = {b["id"]: b for b in DS._goal()["bars"]}; assert bars["subs"]["v"] == 430 and bars["subs"]["change_7d"] == 126
    setting("YT_CHANNEL_REPLACED_AT", ago(24 * 2)); bars = {b["id"]: b for b in DS._goal()["bars"]}
    assert bars["subs"]["change_7d"] is None      # two days of readings: nothing is said about seven
    assert DS._released_shorts() == [] and FACE.went()["rows"] == [] and "No film is public on this channel yet" in FACE.went()["empty"]
    setting("YT_CHANNEL_REPLACED_AT", ""); assert "OLD" in [r["id"] for r in DS._released_shorts()]      # a channel that never changed keeps every film

def test_an_empty_channel_says_in_one_line_when_each_part_comes(setting, tmp_path, monkeypatch):
    from whatifs import decided
    monkeypatch.setattr(decided, "off_line", lambda now=None: "")      # since 1 Jan 2027 the month's first days also name the cells that stand switched off: no lesson of a film
    for k, v in (("TWO_SCREENS_ON", "TRUE"), ("NEEDS_LIST_ON", "TRUE")): setting(k, v)
    snap = DS.build_snapshot(); h = snap["home"]
    for k in ("went", "stay", "next", "learned"): assert h[k]["rows"] == [] and h[k]["empty"].endswith("."), k
    page = rendered(snap, tmp_path)["home"]
    for k in ("went", "stay", "learned"): assert h[k]["empty"][:40] in page, k

def test_a_part_that_cannot_be_read_says_so_and_the_others_stand(setting, monkeypatch, tmp_path):
    channel(setting); monkeypatch.setattr(FACE, "PARTS", tuple((n, (lambda *_a: 1 / 0) if n == "money" else f) for n, f in FACE.PARTS))
    snap = DS.build_snapshot(); assert "could not be read just now" in snap["home"]["money"]["empty"] and snap["home"]["went"]["rows"]
    assert "could not be read just now" in rendered(snap, tmp_path)["home"]

def test_every_figure_of_the_first_screen_has_its_source(setting):
    channel(setting); assert DS.unsourced({"home": FACE.home()}) == []
    assert DS.unsourced({"home": {"went": {"rows": [{"views": 3}]}}}) != []

def test_the_month_s_rupees_stand_under_what_they_paid_for():
    for item, want in (("sample_clip_h3max_768_3s", "Moving scenes"), ("clip_sound", "Music and sounds"), ("eleven_sound_sfx", "Music and sounds"), ("sample_pic_plain", "Pictures"), ("gemini_tts", "Voices"), ("gemini_flash", "Stories, writing and checks"), ("zzz", "Other")): assert FACE.group(item) == want, item

def test_the_sunday_message_is_short_and_says_what_the_dashboard_says(setting):
    channel(setting); t = DG.week_text(); lines = t.splitlines()
    assert len(lines) <= 8 and len(t) <= DG.WEEK_CHARS and lines[0].startswith("Your week, "), t
    m = FACE.money(); assert f"Rs {m['spent']:,} spent, Rs {m['left']:,} left." in t and "430 of 1,000 subscribers (+126 this week), 610 of 4,000 watch hours." in t
    assert "Went up: " in t and "People watch 40 percent of a long film" in t and "Next: long film 'The Last Train Runs Under the Sea'" in t and lines[-1] == "Nothing waits for you."

def test_the_other_tabs_carry_no_log_and_no_inner_names(setting, tmp_path):
    """A matter closed the same way ten times is one line; a pause is a pause, not a fault; a stop with nothing to tap stands open; a measure nobody could take yet is one line."""
    channel(setting); snap = json.loads(json.dumps(DS.build_snapshot(), default=str)); at = ago(3)
    snap["settled"] = [{"title": "A change to the pipeline is ready", "why": "merged on GitHub", "at": at}] * 9 + [{"title": "A new voice", "why": "you tapped Use it", "at": at}]
    snap["engine"]["status"] = "paused"; snap["alarms"] = [{"id": "S1", "name": "Uploads are on hold", "text": "x", "title": "x", "buttons": {}, "last_at": at, "kind": "pipeline_stop", "count": 1}]
    snap["info"] = [{"id": "S1", "kind": "pipeline_stop", "text": "No channel is named yet.", "at": at, "links": []}, {"id": "N1", "kind": "plan", "text": "A quiet note.", "at": at, "links": []}]
    snap["goal"]["measures"] = {"effect": {"text": "To the Partner Programme: not measured yet. Views per Short this month: not measured yet."}, "efficiency": {"text": "This month: per 1,000 views not measured yet."}}
    snap["desk"] = {"line": "0 of 0 inputs answered, 0 told late, 0 waiting inside their hour", "memos": "The organisation's memos: 5 open, 2 past their own clock, 1 at your level"}
    d = rendered(snap, tmp_path, "tabs")      # every tab is drawn twice in this dump, folded and unfolded: one line = 2
    first = d["home"].split('class="hx-facts"')[0]
    assert d["settled"].count("A change to the pipeline is ready") == 2 and "9 times" in d["settled"] and "memos" not in d["settled"] and "0 of 0" not in d["settled"]
    assert "Paused" in first and "Something is broken" not in first and "Uploads are on hold" in first and 'data-pause="RESUME"' in first
    stop = d["home"].split('id="hx-stops"')[1].split('id="published"')[0]; assert "Uploads are on hold." in stop and "No channel is named yet." in stop and "A quiet note." not in stop and "A quiet note." in d["home"]
    assert "stands here after the first films" in d["growth"] and "not measured yet" not in d["growth"]
