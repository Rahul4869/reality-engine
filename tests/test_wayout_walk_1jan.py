"""SIXTY DAYS ALONE (1 Jan 2027): every third film's scenes are refused by the machine whatever is asked, and no person is there. The calendar, the papers and the ways of movement are the real ones; the writer, the
painter, the voice, the machine and its judge are stand-ins. No key, no network; every story is invented."""
import datetime as dt, json, os, shutil

import pytest

from tests.test_alive_asks_1jan import drive, on_table
from tests.test_lookfirst_31dec import flowing, shot      # noqa: F401 - flowing is a fixture
from tests.test_wayout_1jan import Way
from whatifs import comicfilm as CF, core, facts as FCT, governor as G, manage as MG, paintalive as PA, paintfilm as PF, setfilm as SF

T0 = dt.datetime(2027, 1, 4, 1, 0, tzinfo=dt.timezone.utc)
PAINT_H, DRAW_H, SCENES = 26, 6, 15      # hours until a film's paintings lie there, and until it is drawn, sounded and looked at


@pytest.fixture
def walk(flowing, setting, monkeypatch, tmp_path):      # noqa: F811
    import time_machine
    for k, x in {"COMIC_ON": "TRUE", "TELLING_ON": "TRUE", "COMIC_FILMS_MONTH": "20", "PUBLISH_HOUR_ET": "11:00"}.items(): setting(k, x)
    drive(monkeypatch); on_table(monkeypatch); monkeypatch.setattr(PF, "fetch_fields", lambda *a, **k: None); monkeypatch.setattr(PA, "_nearer", lambda *a: None); monkeypatch.setattr(PA, "_smooth", lambda path: False); monkeypatch.setattr(PA, "pages", lambda *a: []); monkeypatch.setattr(PA, "painting", lambda path: True); monkeypatch.setattr(PA, "picture", lambda x, wd, path: shutil.copyfile(os.path.join(wd, (x.get("was") or x["layers"])[0]["pic"]), path))
    real_keep = CF.SPL._row; monkeypatch.setattr(CF, "_keep", lambda p, now=None: real_keep(CF.PAPER, p["id"], now, json=CF.SPL._js(p)))
    monkeypatch.setattr(CF, "WORK", str(tmp_path / "work")); monkeypatch.setattr(PA, "affordable", lambda *a: True); monkeypatch.setattr(PA, "standing", lambda *a, **k: []); monkeypatch.setattr(G, "films_now", lambda now=None: 9); monkeypatch.setattr(FCT, "held", lambda now: "")
    monkeypatch.setattr(SF, "sweep_old", lambda now: None); monkeypatch.setattr(PF, "is_painted", lambda s: False)
    core.store().append("Stories", [{"ts": core.iso(T0 - dt.timedelta(days=9) + dt.timedelta(minutes=k)), "kind": "comicidea", "id": f"idea-{k:02d}", "json": json.dumps({"title": f"The Kettle {k}", "state": "waiting", "wish": "a kettle that flies"})} for k in range(60)])
    monkeypatch.setattr(core.LocalStore, "save", lambda self: None)      # kept in memory: seven hundred visits would write its whole file thousands of times
    films, visits, desks, begun = {}, {}, {}, {}
    def go(bad, days=60):
        def make(p, wd, now):
            fid = p["id"]; films.setdefault(fid, len(films) + 1); visits[fid] = visits.get(fid, 0) + 1; begun.setdefault(fid, now)
            if now < begun[fid] + dt.timedelta(hours=PAINT_H): p["step"] = "pictures"; raise CF.Waits("its paintings are on their way")
            if not p.get("moved"):
                p["step"] = "scenes"; fid in desks or [os.remove(z) for z in [str(tmp_path / "fields" / "looked.json")] if os.path.isfile(z)]; q, s, wd = flowing([shot(k) for k in range(1, SCENES + 1)]); desk = desks.setdefault(fid, Way(wd, s["painted"], range(1, SCENES + 1) if bad(films[fid]) else ())); desk.wd = wd
                PA.step(p, s, {}, wd, take=desk.take, ask=desk.ask); p["moved"] = core.iso(now)
            if now < core.parse_iso(p["moved"]) + dt.timedelta(hours=DRAW_H): raise CF.Waits("its pictures are being drawn")
            return {"id": fid, "sec": 480, "title": p["title"]}
        def send(row, private, now):
            at = CF.publish_slot(now, but=row["id"]); core.store().append("Specials", [{"ts": core.iso(now), "id": row["id"], "kind": CF.KIND, "status": "PUBLIC" if not private else "PRIVATE", "yt_id": f"v{row['id']}", "sec": 480}]); CF._try(row["id"], {"at": at}, now); up.append((core.parse_iso(at), row["id"], private)); return {"status": "PUBLIC", "yt_id": "v"}
        up = []; monkeypatch.setattr(CF, "make", make); monkeypatch.setattr(CF, "send", send); monkeypatch.setattr(CF, "unsent", lambda now: None)
        for h in range(0, days * 24, 2):
            now = T0 + dt.timedelta(hours=h)
            with time_machine.travel(now, tick=False): CF.run(now)
        return sorted(up), films, visits, desks
    return go


def told(): return [str(r.get("text") or "") for r in core.store().rows("Owner_Actions")]
def ends(): return {d["id"]: str(r.get("short_id") or "") for r, d in CF.papers()}


def test_sixty_days_in_which_every_third_film_cannot_be_moved(walk):
    up, films, visits, desks = walk(lambda k: k % 3 == 0); how = ends(); bad = [f for f, k in films.items() if k % 3 == 0]; days = [t.astimezone(MG.ET).date() for t, _f, _p in up]
    print(len(films), len(bad), len(up), [(b - a).days for a, b in zip(days, days[1:])], max(visits.values()))
    assert len(bad) >= 10 and all(how[f].startswith("none: given up") for f in bad if how[f]) and sum(not x for x in how.values()) <= 1      # each has its end and its reason; one film at most is in the making
    assert all(how[f].startswith("made") for f in films if f not in bad and how[f]) and not any(private for _t, _f, private in up)      # nothing is finished for nobody to see
    assert max(visits.values()) <= 24 and all(len(desks[f].lots) <= 4 for f in bad if f in desks)      # a fixed number of visits; of a film that cannot be moved four small lots, never its whole
    assert len(set(days)) == len(days) and max((b - a).days for a, b in zip(days, days[1:])) <= 3      # no empty week, no day with two: the next story takes the day
    assert not [t for t in told() if "coding assistant" in t or "tap" in t.lower()]      # nobody is asked for anything


def test_the_films_that_go_out_are_as_many_as_if_none_had_been_refused(walk):
    up, films, _v, _d = walk(lambda k: False); print(len(films), len(up)); assert len(films) == len([x for x in ends().values() if x.startswith("made")]) + sum(not x for x in ends().values())
    days = [t.astimezone(MG.ET).date() for t, _f, _p in up]; assert max((b - a).days for a, b in zip(days, days[1:])) <= 3
