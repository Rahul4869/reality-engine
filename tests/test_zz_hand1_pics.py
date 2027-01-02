"""Scratch, never committed: the two pictures of the page (390 px wide), an invented film."""
import datetime as dt, json, os, shutil, subprocess, tempfile, time, base64
import pytest
from PIL import Image, ImageDraw, ImageFont
from whatifs import core, dash as DS, postpage as PP, publicdoor as DOOR, publish as PUB, shorts2 as SH, comicfilm as CF, handback as HB, setplan as SPL
from tests import test_hand1_postpage as T

def cover(path, size, text):
    w, h = size; im = Image.new("RGB", size); d = ImageDraw.Draw(im)
    for y in range(h): d.line([(0, y), (w, y)], fill=(28 + 120 * y // h, 40 + 60 * y // h, 92 + 20 * y // h))
    d.polygon([(0, h * .82), (w * .4, h * .74), (w, h * .86), (w, h), (0, h)], fill=(24, 34, 44))
    x = w * .68; d.polygon([(x - w * .05, h * .84), (x - w * .03, h * .3), (x + w * .03, h * .3), (x + w * .05, h * .84)], fill=(232, 222, 204)); d.rectangle([x - w * .04, h * .22, x + w * .04, h * .3], fill=(250, 214, 110))
    d.polygon([(x, h * .25), (0, h * .05), (0, h * .4)], fill=(210, 190, 130))
    try: f = ImageFont.truetype("fonts/Anton-Regular.ttf", int(w * .1))
    except OSError: f = ImageFont.load_default()
    d.text((w * .05, h * .48), text, font=f, fill=(255, 255, 255), stroke_width=6, stroke_fill=(10, 10, 20)); im.save(path, "JPEG")

SHOT = T.DRIVE_JS.replace('if (s === "reload") { await load(); continue; }', '''if (s === "reload") { await load(); continue; }
  if (s.startsWith("shot:")) { await sleep(600); const h = Math.ceil((await call("Runtime.evaluate", { returnByValue: true, expression: "document.querySelector('#post').getBoundingClientRect().bottom + window.scrollY + 24" })).result.result.value);
    await call("Emulation.setDeviceMetricsOverride", { width: 390, height: h, deviceScaleFactor: 2, mobile: true }); await sleep(400);
    const p = await call("Page.captureScreenshot", { format: "png" }); (await import("node:fs")).writeFileSync(s.slice(5), Buffer.from(p.result.data, "base64")); out.push(1); continue; }''')

@pytest.mark.parametrize("what", ["short", "long"])
def test_pic(tmp_path, setting, monkeypatch, what):
    now = core.now_utc(); setting("TWO_SCREENS_ON", "TRUE"); setting("PROGRAM_UPLOADS_ON", "EARNED"); setting("PAUSED", "FALSE"); setting("LONG_BY_HAND", "public"); setting("POST_BY_HAND_ON", "TRUE")
    if what == "short":
        sid = T._plant_short(setting, monkeypatch, title="The Lighthouse That Walked Home", now=now); size = (720, 1280)
    else:
        sid = "SC20270102100000"; T._plant_long(sid, "The Lighthouse That Walked Home", now + dt.timedelta(hours=26), ts=core.iso(now)); size = (1280, 720)
        PP.keep(sid, desc="One night the lighthouse stepped off its rock.\nEveryone who followed its light had to choose: go home, or go with it.\n\n#WhatIf", titles=["It Left The Rock At Midnight", "Never Follow The Light"], covers={"B": "drive:CB", "C": "drive:CC"}, ready=True)
        r = next(x for x in core.store().rows("Specials") if x["id"] == sid); CF._send_card(r, CF._hand(sid), now)
    setting("PROGRAM_UPLOADS_ON", "EARNED")
    snap = DS.build_snapshot(); assert snap["post"]["video"]["id"] == sid
    real = tempfile.mkdtemp
    def made(*a, **k):
        d = real(*a, **k); tid = PP.thumb_id(sid); os.makedirs(os.path.join(d, "api", "thumb", tid), exist_ok=True)
        for key, text in (("A", "IT WALKED"), ("B", "FOLLOW IT"), ("C", "GONE")): cover(os.path.join(d, "api", "thumb", tid, key), size, text)
        return d
    monkeypatch.setattr(T.tempfile, "mkdtemp", made); monkeypatch.setattr(T, "DRIVE_JS", SHOT)
    os.makedirs("out", exist_ok=True); png = os.path.abspath(f"out/post_this_{what}_390.png")
    json.dump(snap["post"], open(f"out/post_this_{what}.json", "w"), indent=1)
    from whatifs import notify as NT
    open(f"out/card_{what}.txt", "w").write(PP.full(next(c for c in core.store().rows("Owner_Actions") if c.get("kind") == "post_film")))
    T._browse(tmp_path, json.loads(json.dumps(snap)), ["return 1", "shot:" + png]); assert os.path.getsize(png) > 20000
