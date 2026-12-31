"""24 Dec 2026: the small dated file each story leaves behind that shows how it was made by us. See docs/CURRENT/SYSTEM.md."""
import json, os, subprocess, zipfile
from whatifs.core import iso, store
from whatifs import storyshort as ST

WIDE = 540                         # a try is kept this wide: enough to see what was refused, a few MB a film
KIND = "proof"

def _small(path, out):
    """One picture of a try: itself, or the middle of a clip."""
    from PIL import Image
    from whatifs import storypics as SP
    im = SP.frames(path, 3)[1] if path.endswith(".mp4") else Image.open(path)
    im = im.convert("RGB"); im.thumbnail((WIDE, 4 * WIDE)); im.save(out, quality=78)

def _sounds(st):
    from whatifs import storysound as SS
    used = {SS.recording(h["what"], st.get("id") or "") for b in st["beats"] for h in b["sound"]["hits"]} | {SS.place(b["sound"]["room"]) for b in st["beats"] if b["sound"]["room"]}
    return [{"name": n, **{k: x.get(k) for k in ("maker", "from", "licence")}} for n, x in SS.library().items() if n in used]

def _music(st, ep):
    """What plays under it, mood by mood."""
    from whatifs import storysound as SS
    moods = dict.fromkeys(SS.mood_at(st, k) for k, b in enumerate(st["beats"], 1) if b["sound"]["music"] == "bed")
    return [{"mood": m, **({k: x.get(k) for k in ("name", "title", "maker", "from", "licence")} if (x := SS.choice(m, ep, st.get("id") or "")) else {"name": "a tune made by our own code", "maker": "our own code", "licence": "ours"})} for m in moods]

def keep(ep, wd, st, pl, v):
    """All tries of its pictures and clips, the refused ones too, with the words each tool was given and what was said of them; its story and the story's rows; its voices, sounds and cut: one file in Drive, its id on tab Stories. The Drive id."""
    from whatifs import publish as PUB, storypics as SP
    name = ST._name(st, ep); c = SP._count(ep); z = os.path.join(wd, f"{ep}_proof.zip"); tries = []; own = {what: {k: p for k, (p, _s) in c[what].items()} for what in ("picture", "clip")}; small = os.path.join(wd, "try.jpg")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED) as f:
        for i, t in enumerate(c["tries"], 1):
            taken = own[t["what"]].get(t["shot"]) == t["path"]; p = t["path"] if os.path.exists(t["path"]) else os.path.join(wd, f"c{t['shot'] - 1}.mp4") if taken else ""      # a clip that was taken lies in its place in the film
            n = f"tries/{i:03d}_{t['what']}_{t['shot']}{'' if taken else '_refused'}.jpg"
            try: _small(p, small); f.write(small, n)
            except Exception: n = ""      # a file that is gone or broken: what was said of it stays
            tries.append({"file": n, "taken": taken, **{k: t[k] for k in ("what", "shot", "by", "words", "faults")}})
        cuts = [dict(t) for t in c.get("cuts") or []]
        for i, t in enumerate(cuts, 1):      # a thing cut out by the box a look set: the box, the check's word, the look's word, and what the look saw
            n = f"cuts/{i:02d}_{t['shot']}.jpg"
            try: _small(t["picture"], small); f.write(small, n); t["picture"] = n
            except Exception: t["picture"] = ""
        if v.get("wav") and os.path.exists(v["wav"]):
            o = os.path.join(wd, "voice.ogg"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v["wav"], "-c:a", "libvorbis", "-q:a", "3", o], check=True, timeout=120); f.write(o, "voice.ogg")
        tl = v["timeline"]
        f.writestr("film.json", json.dumps({"id": ep, "made": iso(), "story": st, "rows": [{k: r.get(k) for k in ("ts", "kind", "note")} for r in store().rows(ST.TAB) if str(r.get("id")) == name], "tries": tries, "cuts": cuts, "voices": tl.get("eleven_voices") or {},
                                            "lines": tl.get("units") or [], "cut": (pl or {}).get("shots") or [], "sounds": _sounds(st), "music": _music(st, ep)}, ensure_ascii=False, default=str))
    fid = str(PUB.drive_upload(z, os.path.basename(z))[0]); store().append(ST.TAB, [{"ts": iso(), "kind": KIND, "id": f"{name}|{KIND}", "short_id": fid, "title": st["title"], "note": f"how {ep} was made: {len(tries)} tries", "json": "{}"}]); return fid
