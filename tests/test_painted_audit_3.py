"""Offline regressions on the production road for a painted long film."""
import base64
import datetime as dt
import io
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from whatifs import comicfilm as CF, core, paintfilm as PF


NOW = dt.datetime(2026, 12, 28, 12, tzinfo=dt.timezone.utc)


class Killed(BaseException):
    pass


@pytest.fixture
def painted(setting):
    for key, value in {
        "PAINTED_ON": "TRUE", "PICTURE_HALF_PRICE_ON": "TRUE",
        "LOUD_COVER_ON": "TRUE", "COMIC_DRAWER": "stage",
        "VIEWER_ON": "TRUE", "MASTERS_ON": "FALSE",
    }.items():
        setting(key, value)
    return {"id": "SCAUDIT", "title": "The Gate", "ahead": True,
            "slot_at": core.iso(core.now_utc() + dt.timedelta(days=3)),
            "seconds": 525.0, "step": "pictures"}


def test_shot_parts_can_use_room_left_after_the_sheets(painted, monkeypatch, tmp_path):
    names = ["ana_stand", "ana_kneel", "ana_lift", "ana_rest"]
    sheets = [{"id": "ana", "kind": "figure", "of": "ana", "ready": True,
               "fields": [{"name": name} for name in names]}]
    script = {"drawer": "stage", "rows": [], "lines": [
        {"who": "Ana", "place": "yard", "say": "I keep the gate open."}
        for _ in range(140)], "painted": {"sheets": sheets, "fields": {
            name: {"pic": name + ".png"} for name in names}}}
    clock = [(i * 3.75, (i + 1) * 3.75) for i in range(140)]
    had = 275.0
    parts = set()
    faults = []

    def ask(role, prompt, **kwargs):
        nonlocal had
        if "\nMEND THESE SHOTS:\n" in prompt:
            faults.extend(prompt.split("\nMEND THESE SHOTS:\n", 1)[1].splitlines())
        lines = json.JSONDecoder().raw_decode(prompt.split("\n", 1)[1])[0]
        parts.add(lines[0]["line"])
        had += 4.0
        shots = []
        for row in lines:
            idx = row["line"] % len(names)
            poses = names[idx:] + names[:idx]
            views = [{"camera": "pull", "secs": secs, "size": size,
                      "layers": [{"piece": "sky", "cover": True},
                                 {"poses": fields, "when": [0, 1]}]}
                     for secs, size, fields in ((1.75, "whole", poses[:2]), (2.0, "waist", poses[2:]))]
            shots.append({"n": row["line"], "lines": [row["line"]], "t0": row["t0"], "t1": row["t1"],
                          "cuts": views, "hits": [], "feel": "awe", "whose": "Ana"})
        return {"shots": shots}

    monkeypatch.setattr(CF, "_had", lambda fid: had)
    PF.prepare(painted, script, {"clock": clock, "seconds": 525.0}, str(tmp_path), ask=ask)
    assert len(parts) == 4
    assert len(script["painted"]["plans"]) == 140
    assert all(s["camera"] == "pull" for s in script["painted"]["shots"]), faults[:8]


def test_half_price_sheets_wait_for_the_same_beings_reference(painted, monkeypatch, tmp_path):
    from whatifs import paintbuy as PB, sellers as SL

    sheets = [
        {"id": "ana", "kind": "figure", "of": "ana", "ground": "green", "layout": "row",
         "look": "Ana in a red coat", "fields": [{"name": f"ana{i}"} for i in range(4)]},
        {"id": "faces", "kind": "faces", "of": "ana", "ground": "green", "layout": "grid",
         "look": "Ana in a red coat", "fields": [{"name": f"face{i}"} for i in range(4)]},
    ]
    script = {"drawer": "stage", "rows": [], "lines": [{"who": "Ana", "say": "I see it."}],
              "painted": {"sheets": sheets}}
    orders = {}

    def order(kind, text, ep, path, *, slot, refs, **kwargs):
        if slot not in orders:
            orders[slot] = [Path(ref).read_bytes() for ref in refs if Path(ref).parent != Path(PB.STYLE_DIR)]      # our style picture leads every order
            raise SL.PictureLater("out")
        Path(path).write_bytes(b"sheet")

    def cut(path, sheet, out_dir, fid, last=False):
        fields = []
        for field in sheet["fields"]:
            name = field["name"]
            file = Path(out_dir) / PB.field_name(fid, sheet["id"], name)
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(name.encode())
            fields.append({"name": name, "file": str(file), "ok": True})
        return {"faults": [], "fields": fields}

    monkeypatch.setattr(SL, "picture_later", order)
    monkeypatch.setattr(SL, "pic_known", orders.__contains__)
    monkeypatch.setattr(PB, "cut", cut)
    monkeypatch.setattr(PB, "_points_sheet", lambda fields, *a: ([{} for _ in fields], True, None))
    monkeypatch.setattr(CF, "_pays", lambda *a: None)
    v = {"clock": [(0, 3)], "seconds": 3}
    first, second = (f"{painted['id']}|sheet|{s['id']}|0" for s in sheets)
    with pytest.raises(SL.PictureLater):
        PF.prepare(painted, script, v, str(tmp_path / "first"))
    assert orders == {first: []}
    with pytest.raises(SL.PictureLater):
        PF.prepare(painted, script, v, str(tmp_path / "second"))
    assert orders[second] == [b"ana0"]


def test_paid_batch_sheet_is_recovered_when_worker_loses_the_file(painted, monkeypatch, tmp_path):
    from PIL import Image
    import requests
    from whatifs import sellers as SL

    kind, slot = "pic_google_wide2k", f"{painted['id']}|sheet|ana|0"
    key = SL.PIC_LATER + slot
    store = core.store()
    store.append("Text_Batches", [{"ts": core.iso(NOW), "key": key, "batch_id": "batches/a",
                                   "state": "open", "usd": 0.09, "model": "test-image"}])
    png = io.BytesIO()
    Image.new("RGB", (3, 2), "red").save(png, format="PNG")
    item = {"metadata": {"key": SL._pic_id(key)}, "response": {
        "candidates": [{"content": {"parts": [{"inlineData": {
            "data": base64.b64encode(png.getvalue()).decode()}}]}}]}}
    answer = {"metadata": {"state": "JOB_STATE_SUCCEEDED"},
              "response": {"inlinedResponses": [item]}}
    monkeypatch.setattr(requests, "get", lambda *a, **k: SimpleNamespace(status_code=200, json=lambda: answer))
    monkeypatch.setattr(SL, "buy", lambda *a, **k: pytest.fail("a paid order was bought again"))
    write = SL._pic_write

    def killed(*args):
        raise Killed()

    monkeypatch.setattr(SL, "_pic_write", killed)
    with pytest.raises(Killed):
        SL.picture_later(kind, "Ana", painted["id"], tmp_path / "lost.png", slot=slot, p=painted, now=NOW)
    monkeypatch.setattr(SL, "_pic_write", write)
    dest = tmp_path / "restored.png"
    SL.picture_later(kind, "Ana", painted["id"], dest, slot=slot, p=painted, now=NOW + dt.timedelta(days=2))
    assert Image.open(dest).getpixel((0, 0)) == (255, 0, 0)
    assert len([r for r in store.rows("Cost_Log") if r.get("basis") == "measured_batch"]) == 1


def test_unreadable_painted_order_tells_the_owner_once(painted, monkeypatch, tmp_path):
    from whatifs import governor as G, notify as NT, sellers as SL

    sent = []
    monkeypatch.setattr(CF, "current", lambda: painted); monkeypatch.setattr(CF, "open_films", lambda: [y for y in [painted] if y])
    monkeypatch.setattr(CF, "WORK", str(tmp_path))
    monkeypatch.setattr(G, "film_holds", lambda *a: True)
    monkeypatch.setattr(G, "film_over", lambda: None)
    monkeypatch.setattr(NT, "send", lambda kind, words, **kw: sent.append((kind, words)))

    def waits(*a):
        raise SL.PictureLater("the picture batch cannot be read")

    monkeypatch.setattr(CF, "make", waits)
    assert "cannot be read" in CF._film(NOW, False)["waits"] and sent == []
    got = CF._film(NOW + dt.timedelta(days=3), False)      # JOB M16: three days with nothing new and the film is given up, with one line
    assert not got["ok"] and "waited 3 days" in got["why"]
    assert len(sent) == 1 and "was given up" in sent[0][1]


def test_completed_craft_is_kept_while_its_partner_waits(painted, monkeypatch, tmp_path):
    from whatifs import models as M, setfilm as SF

    script = {"painted": {"masters": {}}}
    calls = []

    def one(craft):
        calls.append(craft)
        if craft == "light":
            raise M.BatchLater("still out")
        return {"note": "Keep Ana's eyes on the gate"}

    monkeypatch.setattr(CF, "_master_room", lambda *a: True)
    first = tmp_path / "first"
    with pytest.raises(M.BatchLater):
        PF._ask_masters(painted, script, {}, str(first), ("acting", "light"), one)
    fresh = tmp_path / "next"
    fresh.mkdir()
    SF._back(painted, str(fresh), "script")
    script = json.loads((fresh / "script.json").read_text())
    PF._ask_masters(painted, script, {}, str(fresh), ("acting", "light"),
                    lambda craft: calls.append(craft) or {"note": "Light the gate"})
    assert calls == ["acting", "light", "light"]
    assert script["painted"]["masters"]["acting"]["note"] == "Keep Ana's eyes on the gate"


def test_safe_worker_substitution_is_reported_on_the_join(painted, monkeypatch, tmp_path):
    from whatifs import notify as NT, stagejob as SJ

    script = {"drawer": "stage", "rows": [], "painted": {"plans": [
        {"secs": 1, "layers": [{"pic": "missing.png"}]}]}}
    v = {"clock": {}, "seconds": 1}
    # this is about the report on the join; a stand-in in the opening holding the film is tested in test_painted_add
    monkeypatch.setattr(PF, "SAFE_OPEN_S", 0.0)
    monkeypatch.setattr(PF, "SAFE_ONE_IN", 1)      # (M15b: one safe shot of one is over one in twelve; the count is tested in test_safecount)
    def draw(seg, dest, wd, voice):
        if PF._pics_of(seg["plan"]):
            raise FileNotFoundError("missing.png")
        Path(dest).write_bytes(b"safe segment")

    alerts = []
    monkeypatch.setattr(PF, "_draw_segment", draw)
    monkeypatch.setattr(NT, "send", lambda kind, words, **kw: alerts.append(words))
    probed = json.dumps({"streams": [{"nb_read_packets": "30", "r_frame_rate": "30/1"}]})      # RULES 38 (b): the join reads each scene's frames first
    monkeypatch.setattr(PF.subprocess, "run", lambda cmd, *a, **kw: SimpleNamespace(stdout=probed) if cmd[0] == "ffprobe" else None)
    assert PF.part(painted, script, v, str(tmp_path), 0)["made"] == 1
    SJ.scenes(painted, script, v, str(tmp_path), NOW)
    SJ.scenes(painted, script, v, str(tmp_path), NOW)
    assert len(alerts) == 1
    assert "safe shot" in alerts[0] and "missing.png" in alerts[0]


def test_beside_hit_includes_the_painted_climax_without_a_viewer_answer(painted):
    from whatifs import besidehit as BH

    shots = [{"lines": [i], "t0": start, "t1": end}
             for i, (start, end) in enumerate(((0, 400), (400, 410), (410, 525)), 1)]
    script = {"lines": [{}, {"climax": True}, {}],
              "painted": {"shots": shots, "plans": [{}, {}, {}]}}
    v = {"seconds": 525, "clock": {}}
    parts = BH._our_parts("film.mp4", BH._peak(script, v), v["seconds"])
    assert parts[0] == ("film.mp4", 0, BH.OPEN_S)
    assert len(parts) == 2 and parts[1][1] <= 405 <= parts[1][2]


def test_replan_preserves_two_shots_covering_the_same_spoken_line(painted, monkeypatch):
    from whatifs import paintplan as PP

    def shot(n, a, b, camera):
        return {"n": n, "lines": [1], "t0": a, "t1": b, "secs": b - a,
                "camera": camera, "layers": [{"piece": "sky", "cover": True}],
                "hits": [{"t": a + 1, "what": "table_bang"}]}

    shots = [shot(1, 0, 5, "still"), shot(2, 5, 10, "still")]
    script = {"lines": [{"who": "Ana", "say": "The gate shakes and then closes."}], "rows": [],
              "painted": {"shots": shots, "plans": [PP.plan(s, {}) for s in shots]}}
    v = {"seconds": 10, "clock": [(0, 10)]}
    before = [(s["from"], s["to"]) for s in PF.segments(script, v)]
    monkeypatch.setattr(CF, "_pays", lambda *a: None)
    monkeypatch.setattr(PP, "shots", lambda *a, **k: [
        shot(1, 0, 5, "push"), shot(2, 5, 10, "pull")])
    assert PF.replan(painted, script, [0], v=v) == [0]
    assert [(s["from"], s["to"]) for s in PF.segments(script, v)] == before
    assert [s["camera"] for s in script["painted"]["shots"]] == ["push", "pull"]
    assert PF.hits(script, v) == [(1, "table_bang"), (6, "table_bang")]


def test_viewer_mend_is_archived_before_the_paper_calls_it_done(painted, monkeypatch, tmp_path):
    from whatifs import besidehit as BH, setfilm as SF

    script = {"drawer": "stage", "rows": [{"line": 0}], "painted": {}}
    film = tmp_path / "film.mp4"
    film.write_bytes(b"first cut")
    p = painted
    v = {"clock": {}, "seconds": 525}
    archived = []

    def mix(*a):
        film.write_bytes(b"mended cut")
        return {"path": str(film), "missed": [], "sounds": []}

    def save(p, what, wd, names, note=None):
        if what == "film":
            archived.append(film.read_bytes())

    def paper(p, *args):
        if p.get("viewer_done"):
            assert archived == [b"mended cut"]

    monkeypatch.setattr(SF, "_store", save)
    monkeypatch.setattr(CF, "_keep", paper)
    monkeypatch.setattr(CF, "_pays", lambda *a: None)
    monkeypatch.setattr(CF, "mend", lambda *a: 0.0)
    monkeypatch.setattr(PF, "film", lambda *a: None)
    monkeypatch.setattr(CF, "sound", mix)
    monkeypatch.setattr(CF, "record", lambda *a: {"viewer_done": True})
    monkeypatch.setattr(BH, "on", lambda: False)
    CF._viewer(p, script, v, str(tmp_path), measure=lambda *a, only, **k:
               {"mend": [{"rows": [0], "why": "dark"}]} if only is None else {})
    assert p["viewer_done"] and archived == [b"mended cut"]


def test_sound_masters_shot_second_reaches_the_film_clock(painted):
    from whatifs import comicwrite as CW, masters as MA

    shots = [{"n": 1, "lines": [1], "t0": 0, "t1": 500, "secs": 500, "layers": []},
             {"n": 2, "lines": [2], "t0": 500, "t1": 503, "secs": 3, "layers": []}]
    answers = MA.sound(shots, CW.Purse("", spent=lambda ep: 0, keep=0, stop=450),
                       ask=lambda *a, **k: {"shots": [{"n": 2, "hits": [{"t": 1.5, "what": "table_bang"}]}]})
    assert answers is not None
    script = {"lines": [{}, {}], "painted": {"shots": answers, "plans": [{}, {}]}}
    assert PF.hits(script) == [(501.5, "table_bang")]
