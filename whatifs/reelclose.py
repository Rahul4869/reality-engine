"""THE REELS' CLOSING LINES (2 January 2027): one more piece of the film's own voice sitting speaks the line that closes each planned reel where it stands alone; the Short cut from that reel ends on it. See docs/CURRENT/SYSTEM.md."""
# The piece is no part of the film: not of voice.wav, its clock, its seconds or its captions. Whatever goes wrong costs the line, never the film and never the Short: both go on as they were.
from __future__ import annotations
import json, os, subprocess

from whatifs.core import log, scrub

NAME = "voice_reels"                       # its files beside the film's pieces, and its row among the film's steps
LINES, WORDS, WORDS_MOST = 4, 11, 14       # what the film's price counts: lines of about so many words
REST_S, AFTER_S, EDGE_S = 0.3, 0.35, 0.05  # the quiet before the line; the picture's rest after it; kept round its first and last word
PUSH = 0.05                                # the last picture is moved in on by so much while the line is said


def closes(paper):
    """The closing lines this film buys: of its planned reels, where its Shorts are cut from them (storymix.turn); else none."""
    from whatifs import storymix as MX
    if not isinstance(paper, dict) or not MX.turn(paper): return []
    return [c for c in dict.fromkeys(" ".join(str(r.get("close") or "").split()) for r in paper.get("reels") or () if isinstance(r, dict)) if c and _clean(c)][:LINES]


def _clean(line):
    """May it be said? The telling's own word check (wordcheck.hard) and the words no text of ours bears: a line that fails is never voiced, and its Short ends as before."""
    from whatifs import community as COM, wordcheck as WC
    return not WC.hard({"title": "", "beats": [{"line": line}]}) and not COM.BAD.search(line)


def secs(said=None, most=False):
    from whatifs import storyshort as ST
    return (sum(len(x.split()) for x in said) if said is not None else LINES * (WORDS_MOST if most else WORDS)) / ST.WPS


def speak(p, paper, last, wd, say, pays):
    """After the film's last piece: the closing lines as ONE more piece, in the manner of `last` (its lines). say(lines, folder) orders it, pays is the film's money stop. Asked once a film, written down before it goes out: a killed job never orders it twice. Never raises."""
    js, wav = (os.path.join(wd, f"{NAME}.{e}") for e in ("json", "wav"))
    if os.path.exists(js) or not p.get("reels_due") or p.get("reels_asked"): return
    try:
        said = closes(paper)
        if not said: return
        import soundfile as sf
        from whatifs import comicfilm as CF, setfilm as SF, storyshort as ST
        cheap = (p.get("flags") or {}).get("cheap"); need = CF.voice_inr(secs(said), cheap, most=True)
        if not CF._fits(p, need, "voice"): raise RuntimeError("no room under the film's stop")      # an extra: nothing of the film falls for it
        pays(p, "the closing lines of its reels", need, "voice")
        tone = next((l.get("tone") for l in reversed(last) if str(l.get("who") or "").strip().upper() in ("", ST.NARRATOR) and l.get("tone")), "")
        p["reels_asked"] = 1; CF._keep(p)
        v = say([{"say": x, "who": "", "cut": True, **({"tone": tone} if tone else {})} for x in said], NAME); units = v["timeline"]["units"]
        if not CF._voiced_piece(units, len(said)): raise RuntimeError("it lacks a line or its word times")
        x, r = sf.read(v["wav"], dtype="float32"); sf.write(wav, x if x.ndim == 1 else x.mean(1), r)
        with open(js + ".part", "w", encoding="utf-8", newline="\n") as f: json.dump({"units": [dict(u, say=s) for u, s in zip(units, said)]}, f)
        os.replace(js + ".part", js); SF._store(p, NAME, wd, [os.path.basename(js), os.path.basename(wav)])
    except Exception as e: log(f"comic film {p.get('id')}: the closing lines of its reels are not spoken ({type(e).__name__}: {scrub(e)[:120]}): its Shorts end as before", "WARN", p.get("id"))


class Own(tuple):
    """A piece of a Short's sound (scenecut.pieces) that stands in no recording of the film: read as silence of its length everywhere, and by scenecut.cut_sound from its own files {the recording's name: the file that stands in for it}."""
    own = {}


def _quiet(n): return (-1e6, -1e6, n)      # a second no clock of the film holds


def lay(lid, p, script, voice, wd, src, silent, said, parts, total):
    """scenecut._finish's step before the Short's sound is cut: (silent, said, parts, total) with the quiet, the closing line over the last picture moved in on, and its words; unchanged where there is none. Never raises."""
    was = (silent, said, parts, total); close = " ".join(str((p.get("mark") or {}).get("close") or "").split()) if isinstance(p.get("mark"), dict) else ""; p.pop("close_s", None)
    if not close or not said: return was
    try:
        import numpy as np, soundfile as sf
        from whatifs import filmteaser as TEASE, scenecut as SC, setfilm as SF, truecolour as TC, voiceheard as VH
        js = os.path.join(src, f"{NAME}.json")
        if not os.path.exists(js): SF._back({"id": lid}, src, NAME)
        if not os.path.exists(js): return was
        with open(js, encoding="utf-8") as f: u = next((u for u in json.load(f)["units"] if u.get("say") == close), None)
        if not u: return was
        x, r = sf.read(os.path.join(src, f"{NAME}.wav"), dtype="float64"); a = max(0.0, float(u["words"][0]["s"]) - EDGE_S); b = min(len(x) / r, float(u["words"][-1]["e"]) + EDGE_S); x = x[int(a * r):int(b * r)]; d = len(x) / r; more = round(REST_S + d + AFTER_S, 4)
        if total + more > SC.PIECE_S[1] + 1e-6: log(f"Short {p.get('ep')}: its closing line would make it {total + more:.1f} s, over {SC.PIECE_S[1]:g}: it ends as before", "INFO", p.get("ep")); return was
        # as loud as the narrator of this Short: in the voices as he stands there, in the film's sound as he stands under its mix
        mix, vo = (SC.cut_sound(os.path.join(src, n), parts, os.path.join(wd, f"close_{n}.wav")) for n in ("film.mp4", "voice.wav")); m, mr = VH._load_audio(mix); v = VH._voice_array(vo, mr)
        mine = [q for q in said if str(q.get("who") or "").upper() in ("", "NARRATOR")] or said; spans = VH.spans_of(mine); near = np.concatenate([v[int(s["a"] * mr):int(s["b"] * mr)] for s in spans]); rms = lambda y: float(np.sqrt(np.mean(y ** 2))) if len(y) else 0.0
        up = rms(near) / max(rms(x), 1e-9); film = VH._voice_gain(m, v, spans, mr)
        if not (up > 0 and film > 0): raise RuntimeError("the narrator's level was not read")
        own = {}
        for n, g in (("film.mp4", up * film), ("voice.wav", up)): own[n] = os.path.join(wd, f"close_{n}.wav"); sf.write(own[n], x * min(g, 0.98 / max(float(np.abs(x).max()), 1e-9)), r)
        line = Own(_quiet(round(d + AFTER_S, 4))); line.own = own
        fps = TEASE._rate(silent); n = max(2, round(more * fps)); out = os.path.join(wd, "silent_closed.mp4"); W, H = SC.SIZE
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-filter_complex", f"[0:v]{TC.lead(silent)},fps={fps:g},scale={W}:{H},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration={more + 1:.3f},split[x][y];[x]trim=0:{total:.4f},setpts=PTS-STARTPTS[a];"
                        f"[y]trim={total:.4f}:{total + more:.4f},setpts=PTS-STARTPTS,scale={2 * W}:{2 * H},zoompan=z='1+{PUSH}*on/{n}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={W}x{H}:fps={fps:g},setsar=1,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]",
                        "-map", "[v]", "-an", "-c:v", "libx264", *TC.TAGS, "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out], check=True, timeout=900)
        at = total + REST_S - a; words = [{"w": w["w"], "s": round(w["s"] + at, 3), "e": round(w["e"] + at, 3)} for w in u["words"]]
        p.update(loops=0, close_s=more)      # it ends on this line now, not on words that lead into its first ones
        return out, [*said, {"line": said[-1]["line"], "who": "", "text": close, "start": words[0]["s"], "end": words[-1]["e"], "words": words, "close": True}], [*parts, _quiet(REST_S), line], round(total + more, 4)
    except Exception as e:
        log(f"Short {p.get('ep')}: its closing line was left out ({type(e).__name__}: {scrub(e)[:120]}): it ends as before", "WARN", p.get("ep")); return was
