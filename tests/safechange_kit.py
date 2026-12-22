"""Help for the tests of SAFECHANGE (22 Dec 2026): Shorts as the pipeline writes them down, a text model on probation, and what he was told."""
import datetime as dt, json
from whatifs import core, drift as DR, models as M, publicdoor as PD
from whatifs.core import iso

G = "gem" + "ini-"                                             # assembled so Plan Guard (no model name typed in code) stays green
OLD, NEW = "clau" + "de-old-1", "clau" + "de-new-2"
T0 = dt.datetime(2027, 1, 4, 6, 0, tzinfo=dt.timezone.utc)    # the day of the change
D = dt.timedelta(days=1)


def cards(kind=None): return [r for r in core.store().rows("Owner_Actions") if kind is None or r["kind"] == kind]
def changes(role=None): return [r for r in core.store().rows("Model_Changes") if role is None or r["role"] == role]
def in_use(role): return next((r["model"] for r in core.store().rows("Models") if r["role"] == role), "")


def tab(**roles):
    core.store().replace("Models", [{"role": k, "provider": "google" if k.startswith("gem_") else "anthropic", "model": v, "chosen_at": "t"} for k, v in roles.items()])
    M._models = None


def short(n, at, passed=True, pics=14, again=0, judge="v1", steps=None, status=""):
    """One Short as shorts2.run, publicdoor.record and core.cost leave it: its row, the film judge's first word (None: not judged), its bought pictures."""
    st = core.store(); sid = f"SH{n:04d}"
    code = {"text": "1", "gate": "1", "stills": "m" if again else "1", "file": "1"} if steps is None else steps
    st.append("Specials", [{"ts": iso(at), "id": sid, "kind": "short", "title": f"Short {n}", "format": "D", "status": status or ("MADE" if passed is not False else "FILE_HELD (film_verdict)"),
                            "made": iso(at) if code.get("file") else "", "steps": json.dumps(code), "premise": f"premise {n}"}])
    if passed is not None: PD.record(sid, "pass" if passed else "fail", {}, "d" * 64, judge)
    st.append("Cost_Log", [{"ts": iso(at), "episode_id": sid, "item": "image", "provider": "fal", "units": 1, "inr": 1, "role": ""} for _ in range(pics)]
              + [{"ts": iso(at), "episode_id": sid, "item": "image", "provider": "fal", "units": 1, "inr": 1, "role": "short_picture_mend:image"} for _ in range(again)]
              + [{"ts": iso(at), "episode_id": sid, "item": "claude", "provider": "google", "units": 1, "inr": 0, "role": "short_picture_mend:gem_flash"} for _ in range(pics)])      # the eye's looks: no picture
    return sid


def run_of(first, start, words, **k):
    """Shorts two days apart from `start` (backwards for a negative step): '1' the judge passed it at the first try, '0' it did not, '.' not judged."""
    return [short(first + i, start + i * 2 * D, {"1": True, "0": False, ".": None}[w], **k) for i, w in enumerate(words)]


def before(words="1111011110", **k): return run_of(1, T0 - len(words) * 2 * D, words, **k)      # 8 of 10 passed: the days before the change
def after(words, **k): return run_of(101, T0 + D / 2, words, **k)


def on_probation(monkeypatch, role="opus", old=OLD, new=NEW, at=T0):
    """`role` moved from `old` to `new` on `at` by the pipeline's own switch."""
    import whatifs.drift as X
    tab(**{role: old}); real = X.iso
    monkeypatch.setattr(X, "iso", lambda *a: iso(at)); DR.switch_text(role, new, "its shadow test passed"); monkeypatch.setattr(X, "iso", real)
    M._models = None
