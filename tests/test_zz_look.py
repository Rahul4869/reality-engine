"""THROWAWAY (never joined): the wide maker offline on the repository's own second set, told without Shorts; its pictures are cards with the repository's own figures, so framing, pace and moves can be looked at."""
import copy, glob, json, os, subprocess, zlib
import numpy as np, cv2
from whatifs import core, governor as G, notify as NT, setfilm as SF, setplan as SPL, sellers as SL, storypics as PICS, storyshort as ST, shorts2 as SH
from tests.test_story_run import road      # noqa: F401
from tests.test_set_film import NOW, CLEAN

CAST = {os.path.basename(f)[:-4].upper(): cv2.imread(f) for f in glob.glob(os.path.join(ST.DATA, "cast", "*.jpg"))}
def card(path, k, x):
    w, h = 1376, 768; r = np.random.default_rng(k); a, b = r.integers(90, 235, 3), r.integers(90, 235, 3); g = np.linspace(0, 1, h)[:, None, None]; im = np.uint8(np.broadcast_to(a * (1 - g) + b * g, (h, w, 3))).copy()
    for i in range(0, w, 86): cv2.line(im, (i, 0), (i, h), (120, 120, 120), 1)
    for i in range(0, h, 96): cv2.line(im, (0, i), (w, i), (120, 120, 120), 1)
    for i, f in enumerate(x["figures"][:4]):
        s = CAST.get(f)
        if s is None: s = np.full((400, 300, 3), 60 + 40 * i, np.uint8); cv2.putText(s, f[:9], (10, 200), 0, 1.6, (255, 255, 255), 3)
        q = 480 / s.shape[0]; s = cv2.resize(s, (min(420, int(s.shape[1] * q)), 480)); l = 90 + i * 330; e = min(w, l + s.shape[1]); im[h - 500:h - 20, l:e] = s[:, :e - l]
    cv2.putText(im, f"{k}", (20, 90), 0, 3, (0, 0, 0), 8); cv2.putText(im, f"{k}", (20, 90), 0, 3, (255, 255, 255), 3)
    t = x["start"]; [cv2.putText(im, t[i:i + 74], (150, 40 + 34 * n), 0, 0.85, (0, 0, 0), 2) for n, i in enumerate(range(0, min(len(t), 296), 74))]; cv2.imwrite(path, im)

def test_look(road, monkeypatch, tmp_path, setting):
    raw = json.load(open(os.path.join(ST.DATA, "sets", "set-two.json"), encoding="utf-8")); raw.update(id="the-sample", shorts=[], alone=True)
    for part in raw["film"]["parts"]:
        for b in part["beats"]:
            for x in b["shots"]: x.pop("from", None); x.pop("beside", None)
    d = tmp_path / "alone"; d.mkdir(); (d / "the-sample.json").write_text(json.dumps(raw), encoding="utf-8"); monkeypatch.setattr(SPL, "ALONE", str(d))
    for k, v in (("SET_ON", "FALSE"), ("SET_COST_MAX_INR", "3000"), ("LONG_ALONE", "the-sample 3000"), ("SET_FILM_MIN_S", "20"), ("PAUSED", "TRUE")): setting(k, v)
    monkeypatch.setattr("whatifs.contract._channel_lock", lambda: ""); monkeypatch.setattr(SF, "WORK", str(tmp_path / "job")); monkeypatch.setattr(PICS, "look", lambda *a, **k: copy.deepcopy(CLEAN)); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(NT, "send", lambda k, t, **kw: print("CARD", k)); monkeypatch.setattr(G, "film_holds", lambda *a, **k: True); monkeypatch.setattr(SF, "_pays", lambda *a, **k: None)
    p = SPL.alone(); assert p, "not read"; xs = ST.shots(p["film"]["script"]); buy = SL.buy
    def mine(kind, text, ep, path, **k):
        r = buy(kind, text, ep, path, **k)
        if kind == "pic_google_wide": n = int(os.path.basename(path).split("_")[1]); card(path, n, xs[n - 1])
        return r
    monkeypatch.setattr(SL, "buy", mine); import time; t = time.time(); r = SF.run(NOW, by_hand=True); print("RUN", {k: str(v)[:200] for k, v in r.items() if k in ("ok", "waits", "why", "path", "sec", "skipped", "cover")}, round(time.time() - t), "s"); assert r.get("ok"), str(r)[:900]
    out = os.path.join(os.environ.get("GITHUB_WORKSPACE", str(tmp_path)), "look"); os.makedirs(out, exist_ok=True); film = r["path"]; rec = json.loads(r["line_map"]); json.dump({"rec": rec, "how": ["clip" if x["clip"] else x.get("take") or ("laid" if ST.laid(p["film"]["script"], i) else "camera") for i, x in enumerate(xs, 1)], "secs": [s[1] - s[0] for s in rec["shots"]]}, open(os.path.join(out, "rec.json"), "w"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", film, "-vf", "fps=1,scale=384:-1,tile=8x9", os.path.join(out, "sheet_%02d.jpg")], check=True); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", film, "-t", "40", "-vf", "scale=960:-1", "-crf", "28", os.path.join(out, "first40.mp4")], check=True)
    for f in glob.glob(os.path.join(os.path.dirname(film), "thumb*")) + glob.glob(os.path.join(os.path.dirname(film), "words.srt")): import shutil; shutil.copy(f, out)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "60", "-i", film, "-frames:v", "1", os.path.join(out, "full60.png")], check=True)
