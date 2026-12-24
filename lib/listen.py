"""python listen.py <shard> <of> <out folder>: for each wanted sound of this shard the best CC0 clip of FSD50K: found by words, heard by CLAP (against every other wanted sound) and by AST, no words in it (Whisper), cut to its action. A name with no good clip stays out."""
import concurrent.futures as cf, csv, io, json, math, os, re, subprocess, sys, time, urllib.request as u
import numpy as np, soundfile as sf, librosa, torch
from transformers import ASTFeatureExtractor, ASTForAudioClassification, ClapModel, ClapProcessor, pipeline
SH, OF, OUT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; os.makedirs(OUT, exist_ok=True); torch.set_num_threads(os.cpu_count() or 4); nn = torch.nn.functional.normalize; T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); csv.field_size_limit(10 ** 7)
want = []
for l in open(os.path.join(HERE, "wanted.txt"), encoding="utf-8"):
    if "|" in l and not l.startswith("#"): n, t = l.strip().split("|", 1); n, _, many = n.partition("*"); want.append({"many": int(many or 1), "name": n.strip().removeprefix("place_"), "place": t.startswith("PLACE "), "text": t.removeprefix("PLACE ").strip()})
have = set(json.load(open(os.path.join(HERE, "have.json")))); todo = [w for w in want if w["name"] not in have][SH::OF]
STOP = set("a an the of on in at to and with by from its it is as for into onto over one two up down off out some something someone somebody person man's being going goes".split())
def stem(w): return re.sub(r"(ing|ed|es|s|e)$", "", w) if len(w) > 4 else w.rstrip("s") if len(w) > 3 else w
def words(t): return [stem(w) for w in re.findall(r"[a-z]+", t.lower().replace("_", " ")) if w not in STOP]
idx = [r for r in csv.DictReader(open(os.path.join(HERE, "cc0_index.csv"), encoding="utf-8"))]
for r in idx: r["w"] = {}; [r["w"].__setitem__(w, max(g, r["w"].get(w, 0))) for f, g in (("description", 1), ("title", 2), ("tags", 2), ("labels", 3)) for w in words(r[f] or "")]
df = {}
for r in idx:
    for w in r["w"]: df[w] = df.get(w, 0) + 1
def cands(w, most):
    q = {x: math.log(len(idx) / (1 + df.get(x, 0))) for x in set(words(w["text"] + " " + w["name"])) if df.get(x)}
    s = sorted(((sum(g * r["w"].get(x, 0) for x, g in q.items()) / (1 + 0.02 * len(r["w"])), i) for i, r in enumerate(idx)), reverse=True); return [idx[i] for v, i in s[:most] if v > 0]
for w in todo: w["c"] = cands(w, 18 if w["place"] else 26 * min(3, w["many"]))
def get(r):
    for k in range(3):
        try:
            b = u.urlopen(f"https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/main/clips/{r['set']}/{r['id']}.wav", timeout=60).read(); x, sr = sf.read(io.BytesIO(b), dtype="float32"); return r["id"], (x if x.ndim == 1 else x.mean(1)), sr
        except Exception as e: time.sleep(2 + 4 * k)
    return r["id"], None, 0
need = {r["id"]: r for w in todo for r in w["c"]}
with cf.ThreadPoolExecutor(8) as ex: snd = {i: (x, sr) for i, x, sr in ex.map(get, need.values()) if x is not None}
print(f"{len(todo)} names, {len(need)} clips, {len(need) - len(snd)} not fetched, {time.time() - T0:.0f} s", flush=True)
cm = ClapModel.from_pretrained("laion/clap-htsat-unfused").eval(); cp = ClapProcessor.from_pretrained("laion/clap-htsat-unfused"); an = "MIT/ast-finetuned-audioset-10-10-0.4593"; fe = ASTFeatureExtractor.from_pretrained(an); am = ASTForAudioClassification.from_pretrained(an).eval(); LAB = [am.config.id2label[i] for i in range(len(am.config.id2label))]
def txt(t):
    with torch.no_grad(): return torch.cat([nn(cm.get_text_features(**cp(text=t[i:i + 32], return_tensors="pt", padding=True)), dim=-1) for i in range(0, len(t), 32)])
ALL = txt(["the sound of " + w["text"] for w in want]); KIND = torch.tensor([w["place"] for w in want]); LT = txt(["the sound of " + l.lower() for l in LAB]); at = {w["name"]: i for i, w in enumerate(want)}; SPEECH = [i for i, l in enumerate(LAB) if l in ("Speech", "Male speech, man speaking", "Female speech, woman speaking", "Child speech, kid speaking", "Conversation", "Narration, monologue")]; MUSIC = LAB.index("Music")
def windows(x, sr, W):
    d = len(x) / sr; return [0.0] if d <= W + 0.8 else [float(s) for s in np.arange(0, min(d, 3 * W) - W + 0.01, W / 2)]
def hear(ys, sr_):
    """[(CLAP's ear, AST's 527 marks)] of these pieces."""
    a, t = [], []
    for i in range(0, len(ys), 8):
        y = ys[i:i + 8]
        with torch.no_grad():
            a.append(nn(cm.get_audio_features(**cp(audios=[librosa.resample(z, orig_sr=s, target_sr=48000) for z, s in y], sampling_rate=48000, return_tensors="pt")), dim=-1))
            t.append(am(**fe([librosa.resample(z, orig_sr=s, target_sr=16000) for z, s in y], sampling_rate=16000, return_tensors="pt")).logits.sigmoid())
    return torch.cat(a), torch.cat(t)
seen = {}
def ears(i, W):
    if (i, W) not in seen:
        x, sr = snd[i]; ws = [s for s in windows(x, sr, W) if np.abs(x[int(s * sr):int((s + W) * sr)]).max() > 2e-3]; ys = [x[int(s * sr):int((s + W) * sr)] for s in ws]; seen[(i, W)] = (ws, *hear([(y / np.abs(y).max() * 0.8, sr) for y in ys], None)) if ws else ([], None, None)
    return seen[(i, W)]
asr = pipeline("automatic-speech-recognition", model="openai/whisper-base")
def said(y, sr):
    try: return len(re.findall(r"[A-Za-z]{2,}", asr({"raw": librosa.resample(y.astype(np.float32), orig_sr=sr, target_sr=16000), "sampling_rate": 16000})["text"]))
    except Exception: return 0
def level(z, r, ms): n = max(1, r * ms // 1000); m = len(z) // n; return np.sqrt((z[:m * n].reshape(m, n) ** 2).mean(1)) + 1e-9, n
def action(x, sr, a, W):
    """An event cut out: from where it begins to where it has died away, 3.7 s at most. A steady sound (it never falls 14 dB) is a piece of it."""
    z = x[int(a * sr):int((a + W + 0.5) * sr)]; e, n = level(z, sr, 10); top = np.percentile(e, 99); pk = int(np.argmax(e >= top * 0.9)); steady = np.mean(e > top * 0.2) > 0.85
    if steady: s, t = 0, min(len(e), 260)
    else:
        s = pk
        while s > 0 and pk - s < 150 and e[max(0, s - 6):s].max() > top * 0.06: s -= 1
        t = pk
        while t < len(e) and t - s < 370 and e[t:t + 35].max() > top * 0.035: t += 1
    q = z[max(0, s * n - n // 2):max(s * n + sr // 6, t * n)].astype(np.float64).copy(); i, o = max(1, int(0.005 * sr)), min(len(q) // 2, int((0.35 if steady else 0.12) * sr)); q[:i] *= np.linspace(0, 1, i); q[-o:] *= np.cos(np.linspace(0, np.pi / 2, o)); return q
def bed(x, sr, a, W):
    z = x[int(a * sr):int((a + 13) * sr)].astype(np.float64); m = int(0.6 * sr); t = np.linspace(0, np.pi / 2, m); return np.r_[z[-m:] * np.cos(t) + z[:m] * np.sin(t), z[m:-m]]      # its end lies over its start: a loop without a seam
def write(q, sr, name, bedded):
    q = q / np.abs(q).max() * 10 ** (-3 / 20); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-map_metadata", "-1", "-ar", "48000", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", "3" if bedded else "4", os.path.join(OUT, name + ".ogg")], input=q.astype("<f4").tobytes(), check=True)
VOICE = re.compile(r"\b(man|men|woman|women|child|children|kid|kids|baby|boy|girl|person|people|crowd|audience|group|laugh|cry|scream|gasp|cough|sneeze|sigh|yawn|snore|hum|whistl|cheer|voice|mouth|breath|burp|hiccup)", re.I); res = []
for w in todo:
    W = 9.0 if w["place"] else 4.0; k = at[w["name"]]; rows = []; said_ = set(words(w['text'] + ' ' + w['name'])); near = [i for i, l in enumerate(LAB) if said_ & set(words(l))]; lab = (near or []) + torch.topk(LT @ ALL[k], 2 if near else 4).indices.tolist(); voice = bool(VOICE.search(w["text"]))
    for r in w["c"]:
        if r["id"] not in snd: continue
        x, sr = snd[r["id"]]
        if w["place"] and len(x) / sr < 8.5: continue
        ws, A, M = ears(r["id"], W)
        for j, s in enumerate(ws):
            sim = ALL @ A[j]; peers = KIND == w["place"]; rank = int((sim[peers] > sim[k]).sum()) + 1; ast = float(M[j][lab].max()); sp = float(M[j][SPEECH].max()); mu = float(M[j][MUSIC])
            rows.append({"id": r["id"], "maker": r["maker"], "title": r["title"], "at": s, "clap": round(float(sim[k]), 3), "rank": rank, "known": bool(said_ & set(words(r["labels"] or ""))), "ast": round(ast, 2), "speech": round(sp, 2), "music": round(mu, 2), "top": [LAB[q] for q in torch.topk(M[j], 3).indices.tolist()]})
    rows.sort(key=lambda q: -(q["clap"] - 0.012 * min(q["rank"], 20) + 0.3 * min(q["ast"], 0.5) + 0.05 * q["known"] - (0.08 if voice else 0.25) * q["speech"] - 0.12 * q["music"])); pick = None
    for q in [q for q in rows[:14 * w["many"]] if (q["rank"] <= 3 or (q["rank"] <= 8 and q["ast"] >= 0.25) or (q["rank"] <= 5 and q["known"])) and q["clap"] >= 0.25 and q["speech"] < (0.6 if voice or w["place"] else 0.25)]:
        x, sr = snd[q["id"]]; y = bed(x, sr, q["at"], W) if w["place"] else action(x, sr, q["at"], W); n = said(y, sr) if q["speech"] > 0.08 or voice or w["place"] else 0
        if n >= 3 and q["speech"] > 0.15: q["words"] = n; continue
        if not w["place"]:      # heard once more as it is cut
            a2, m2 = hear([((y / np.abs(y).max() * 0.8).astype(np.float32), sr)], None); s2 = ALL @ a2[0]; q["cut_rank"] = int((s2[~KIND] > s2[k]).sum()) + 1; q["cut_clap"] = round(float(s2[k]), 3)
            if q["cut_rank"] > 8 or q["cut_clap"] < 0.2 or len(y) / sr < 0.12: continue
        got = w.setdefault("got", []); q["seconds"] = round(len(y) / sr, 2)
        if any(g["maker"] == q["maker"] for g in got): continue      # another recording of another person
        got.append(q); q["as"] = w["name"] + ("" if len(got) == 1 else f"_{len(got)}"); write(y, sr, q["as"], w["place"]); pick = pick or q
        if len(got) >= w["many"]: break
    res.append({**{a: w[a] for a in ("name", "place", "text")}, "pick": pick, "got": w.get("got", []), "next": [q for q in rows[:4] if q is not pick], "labels": [LAB[i] for i in lab]}); print(w["name"], "->", (pick["id"], pick["rank"], pick["clap"], pick["ast"], pick["seconds"], pick["title"][:40]) if pick else "NONE", f"{time.time() - T0:.0f} s", flush=True)
json.dump(res, open(os.path.join(OUT, f"picks_{SH}.json"), "w"), indent=1); print(sum(1 for r in res if r["pick"]), "of", len(res), f"in {time.time() - T0:.0f} s")
