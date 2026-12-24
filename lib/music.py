"""python music.py <shard> <of> <out>: every CC0 piece of four makers on archive.org, 65 s to 7 min, heard by CLAP and AST for the films' four moods; the best of each mood cut to 80 s from a beat where the piece is awake."""
import json, os, re, subprocess, sys, time, urllib.parse as up, urllib.request as u
import librosa, numpy as np, soundfile as sf, torch
from transformers import ASTFeatureExtractor, ASTForAudioClassification, ClapModel, ClapProcessor
SH, OF, OUT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; os.makedirs(OUT, exist_ok=True); nn = torch.nn.functional.normalize; T0 = time.time(); SR = 48000
def get(url, n=3):
    for k in range(n):
        try: return u.urlopen(u.Request(url, headers={"User-Agent": "python"}), timeout=90).read()
        except Exception as e: time.sleep(3 + 5 * k)
    return None
Q = 'mediatype:audio AND licenseurl:(*zero*) AND (creator:(Komiku) OR creator:("Loyalty Freak Music") OR creator:(HoliznaCC0) OR creator:("Monplaisir"))'
docs = json.loads(get("https://archive.org/advancedsearch.php?" + up.urlencode([("q", Q), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "creator"), ("fl[]", "licenseurl"), ("rows", "300"), ("output", "json")])))["response"]["docs"]
docs = sorted((d for d in docs if "zero/1.0" in d["licenseurl"] and not re.search(r"live|meditation|stream|metal", str(d.get("title")), re.I)), key=lambda d: d["identifier"])[SH::OF]; songs = []
for d in docs:
    m = json.loads(get(f"https://archive.org/metadata/{d['identifier']}/files") or b'{"result":[]}').get("result", []); best = {}
    for f in m:
        if f.get("format") not in ("Flac", "24bit Flac", "VBR MP3", "Ogg Vorbis", "WAVE", "128Kbps MP3", "MP3"): continue
        try: L = f.get("length", "0"); sec = sum(float(x) * 60 ** i for i, x in enumerate(reversed(str(L).split(":"))))
        except ValueError: continue
        if 65 <= sec <= 420 and int(f.get("size", 0)) < 60e6:
            k = os.path.splitext(f["name"])[0]; r = {"VBR MP3": 0, "MP3": 1, "128Kbps MP3": 3, "Ogg Vorbis": 2}.get(f["format"], 4); best.setdefault(k, []).append((r, f["name"], sec))
    for k, v in best.items(): r = min(v); songs.append({"album": d["identifier"], "maker": str(d.get("creator")), "file": r[1], "best": max(v, key=lambda q: q[0] == 4)[1], "sec": round(r[2])})
print(len(docs), "albums,", len(songs), "pieces", flush=True)
MOOD = {"PLAYFUL": ["playful plucked strings and pizzicato, light and funny", "cheeky happy ukulele and finger snaps, a comedy film score", "a bouncy cute instrumental with xylophone and plucked strings"],
        "EPIC": ["epic orchestral film music with low drums and a growing choir", "a heroic adventure theme with drums and strings that rises", "grand cinematic music, huge and hopeful"],
        "TENDER": ["a tender slow piano, warm and emotional", "a gentle music box lullaby", "a soft touching piano for a sad and loving film scene"],
        "MYSTERY": ["mysterious quiet music with a low pulse and glassy tones", "curious mysterious film music, celesta and soft strings", "a secretive suspenseful ambient pulse, night, wonder"]}
FOIL = ["harsh electronic noise", "distorted electric guitar rock", "techno dance music with a hard kick", "old 8-bit video game chiptune music", "a person singing with words", "badly recorded lo-fi home demo with hiss", "heavy metal", "a drone without melody"]
cm = ClapModel.from_pretrained("laion/clap-htsat-unfused").eval(); cp = ClapProcessor.from_pretrained("laion/clap-htsat-unfused"); an = "MIT/ast-finetuned-audioset-10-10-0.4593"; fe = ASTFeatureExtractor.from_pretrained(an); am = ASTForAudioClassification.from_pretrained(an).eval(); LAB = [am.config.id2label[i] for i in range(527)]; SING = [i for i, l in enumerate(LAB) if re.search(r"speech|singing|vocal|rapping|choir|chant|human voice", l, re.I) and l != "Choir"]
def txt(t):
    with torch.no_grad(): return nn(cm.get_text_features(**cp(text=t, return_tensors="pt", padding=True)), dim=-1)
TX = {k: txt(v) for k, v in MOOD.items()}; FX = txt(FOIL)
def load(s, name):
    b = get(f"https://archive.org/download/{s['album']}/{up.quote(name)}")
    if not b: return None
    p = "in" + os.path.splitext(name)[1]; open(p, "wb").write(b); r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True); x = np.frombuffer(r.stdout, "<f4"); return x if len(x) > 60 * SR else None
rows = []
for q, s in enumerate(songs):
    x = load(s, s["file"])
    if x is None: continue
    L = len(x) / SR; at = [float(a) for a in np.linspace(2, max(3, min(L, 200) - 12), 6)]; ys = [x[int(a * SR):int((a + 10) * SR)] for a in at]; lv = [float(np.sqrt((y ** 2).mean())) + 1e-9 for y in ys]; ys = [y / (np.abs(y).max() + 1e-9) * 0.8 for y in ys]
    with torch.no_grad():
        A = nn(cm.get_audio_features(**cp(audios=[y for y in ys], sampling_rate=SR, return_tensors="pt")), dim=-1); M = am(**fe([librosa.resample(np.array(y), orig_sr=SR, target_sr=16000) for y in ys[1::2]], sampling_rate=16000, return_tensors="pt")).logits.sigmoid()
    foil = (A @ FX.T).max(1).values; r = {**s, "sing": round(float(M[:, SING].max()), 2), "top": [LAB[i] for i in torch.topk(M.mean(0), 4).indices.tolist()], "swing_db": round(20 * float(np.log10(max(lv) / min(lv))), 1), "foil": FOIL[int((A @ FX.T).mean(0).argmax())]}
    for k, t in TX.items(): c = (A @ t.T).mean(1); r[k] = round(float((c - 0.5 * foil).mean() + 0.5 * (c - 0.5 * foil).min()), 3)
    r["mood"] = max(TX, key=lambda k: r[k]); rows.append(r)
    if q % 20 == 0: print(q, f"{time.time() - T0:.0f} s", flush=True)
json.dump(rows, open(os.path.join(OUT, f"rows_{SH}.json"), "w"), indent=1)
for k in TX:
    for i, r in enumerate(sorted((r for r in rows if r["sing"] < 0.12), key=lambda r: -r[k])[:4]):
        x = load(r, r["best"]); x = load(r, r["file"]) if x is None else x
        if x is None: continue
        n = SR // 10; e = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)); live = np.convolve(e, np.ones(20) / 20, "valid"); lim = max(1, len(e) - 810); a = int(np.argmax(live[:lim] > np.median(e) * 0.7)) / 10
        try: _t, bt = librosa.beat.beat_track(y=librosa.resample(x[int(a * SR):int((a + 20) * SR)], orig_sr=SR, target_sr=22050), sr=22050, units="time"); a += float(bt[0]) if len(bt) else 0; r["bpm"] = round(float(np.atleast_1d(_t)[0]))
        except Exception: pass
        z = x[max(0, int((a - 0.02) * SR)):][:80 * SR].astype(np.float64).copy(); z[:SR // 100] *= np.linspace(0, 1, SR // 100); z = z / np.abs(z).max() * 0.7; f = f"{k}_{SH}_{i}.ogg"; subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", "4", os.path.join(OUT, f)], input=z.astype("<f4").tobytes(), check=True)
        print(k, f, r[k], "sing", r["sing"], "swing", r["swing_db"], "bpm", r.get("bpm"), f"{len(z) / SR:.0f} s from {a:.1f}", r["maker"], "|", r["album"], "|", r["file"][:60], "|", r["foil"], flush=True)
print(f"done in {time.time() - T0:.0f} s")
