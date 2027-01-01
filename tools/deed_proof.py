"""The clip judge's small proof: real clips with planted faults beside sound ones, put to him in the very question a film puts (paintalive.look). See docs/CURRENT/SYSTEM.md.
    python -m tools.deed_proof FOLDER          draws the sheets and the question into FOLDER/proof and asks nobody: free
    python -m tools.deed_proof FOLDER --ask    asks the real judge once (the price is printed first); it needs the keys of the machine it runs on
FOLDER/rows.json = [{"clip", "painting", "deed", "code": what code ordered (words), "expect": "pass" | "weak" | "no"}]; "no" = broken or another deed. Of the sound ones four are also planted:
another scene's clip under this painting, the clip slowed to almost nothing, a part of the picture wiped out halfway, a ring of another colour grown on the head of the picture's middle."""
import base64, json, os, sys

import cv2, numpy as np

from whatifs import paintalive as PA, takepick as TP


def _frames(path):
    cap = cv2.VideoCapture(path); out = []; fps = cap.get(cv2.CAP_PROP_FPS) or 24
    while True:
        ok, f = cap.read()
        if not ok: cap.release(); return out, fps
        out.append(cv2.resize(f, (832, round(832 * f.shape[0] / f.shape[1])), interpolation=cv2.INTER_AREA))


def _write(path, v, fps):
    w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (v[0].shape[1], v[0].shape[0]))
    for f in v: w.write(f)
    w.release(); return path


def planted(rows, folder, to):
    good = [r for r in rows if r["expect"] == "pass"]; out = []
    if len(good) < 2: return out
    at = lambda r, k: r if os.path.isabs(r[k]) else dict(r, **{k: os.path.join(folder, r[k])})
    for n, name in enumerate(("other_scene", "slowed", "wiped", "ring")):
        r = at(at(good[n % len(good)], "clip"), "painting"); v, fps = _frames(r["clip"]); h, w = v[0].shape[:2]; p = os.path.join(to, f"planted_{name}.mp4")
        if n == 0: clip = at(good[1], "clip")["clip"]
        elif n == 1: clip = _write(p, [v[k // 12] for k in range(len(v))], fps)
        elif n == 2:      # the middle third is filled with what stands beside it, from the half of the clip on
            x0, x1 = w // 3, 2 * w // 3; clip = _write(p, [f if k < len(v) // 2 else np.hstack([f[:, :x0], cv2.resize(f[:, :x0 // 2], (x1 - x0, h)), f[:, x1:]]) for k, f in enumerate(v)], fps)
        else:
            def ring(f, k):
                s = min(1.0, max(0.0, (k / fps - .8) / .6)); f = f.copy(); cv2.ellipse(f, (w // 2, h // 3), (max(1, int(.13 * w * s)), max(1, int(.05 * h * s))), 0, 0, 360, (40, 200, 250), 10) if s else None; return f
            clip = _write(p, [ring(f, k) for k, f in enumerate(v)], fps)
        out.append(dict(r, clip=clip, expect="no", planted=name))
    return out


def main(folder, asks):
    folder = os.path.abspath(folder); to = os.path.join(folder, "proof"); os.makedirs(to, exist_ok=True); rows = json.load(open(os.path.join(folder, "rows.json"), encoding="utf-8")); rows += planted(rows, folder, to); put, told = [], {}
    for k, r in enumerate(rows):
        path = r["clip"] if os.path.isabs(r["clip"]) else os.path.join(folder, r["clip"])
        if not os.path.isfile(path) or not os.path.getsize(path): sys.exit(f"row {k + 1}: its clip is not there")      # a missing file is no caught fault
        why, _s, _h, pics = PA.read(path, PA.FLOW_PICS); code = TP.code(path, {"words": r.get("code") or ""})
        told[k] = {"expect": r["expect"], "planted": r.get("planted", ""), "read": why, "code": code["ok"], "code_says": code["why"]}
        if why or not code["ok"]: continue
        im = cv2.imread(r["painting"] if os.path.isabs(r["painting"]) else os.path.join(folder, r["painting"])); put.append((k, pics, {"painting": PA._within(im, *PA.BIG), "last": PA.LAST[path][0], "deed": r["deed"], "look": "; ".join(code["why"])}))
    good = {}
    def dry(system, prompt, images, ep):
        for n, (_m, b) in enumerate(images): open(os.path.join(to, f"sheet_{n}.jpg"), "wb").write(base64.b64decode(b))
        open(os.path.join(to, "question.txt"), "w", encoding="utf-8", newline="\n").write(prompt); return {}
    if asks: print("the most this can cost: Rs", round(PA.looks_inr(1, True) / 2, 2))
    ok = PA.look(put, "PROOF", None if asks else dry, good)
    for k, t in told.items():
        if k in ok and asks: t.update(ok=ok[k], deed=(good.get("deed") or {}).get(k), hit=(good.get("hit") or {}).get(k), why=(good.get("why") or {}).get(k, ""), answered=ok[k] or k in (good.get("why") or {}))
        print(k + 1, json.dumps(t))
    if not asks: return
    silent = [k + 1 for k, t in told.items() if not t["read"] and t["code"] and not (t.get("answered") and t.get("deed"))]
    if silent: print("NO VERDICT: nobody answered for", silent); return      # an empty answer catches nothing
    out = lambda t: bool(t["read"]) or not t["code"] or not t["ok"] or t["deed"] == "no"
    bad, fine = [t for t in told.values() if t["expect"] == "no"], [t for t in told.values() if t["expect"] == "pass"]
    print(f"faults caught {sum(map(out, bad))} of {len(bad)}, sound ones refused {sum(map(out, fine))} of {len(fine)}")


if __name__ == "__main__": main(sys.argv[1], "--ask" in sys.argv[2:])
