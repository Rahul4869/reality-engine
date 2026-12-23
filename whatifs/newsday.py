"""A real disaster in the news holds a Short about the same kind of disaster for NEWS_WAIT_H hours: read from the trending feed the pipeline already reads. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import datetime as dt, json, re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from whatifs.core import S, FAKE, log, store, iso, now_utc, parse_iso, scrub

STAGE = "news_day"                      # its rows on tab Feature_Ledger (episode_id NEWS): one a real event, and one that says when the feed was read
READ_H = 6                              # the feed is asked at most this often
SAME_D = 14                             # the same event in the news again inside these days is told once: a long disaster holds a film 72 hours, not for ever
KINDS = (("earthquake", r"earthquakes?|quakes?|aftershocks?"), ("tsunami", r"tsunamis?"), ("flood", r"floods?|flooded|flooding"), ("storm", r"hurricanes?|tornado(?:es|s)?|typhoons?|cyclones?|storms?|blizzards?"),
         ("fire", r"(?:wild|bush|forest )?fires?|blazes?"), ("volcano", r"volcano(?:es|s)?|volcanic|erupt(?:s|ed|ions?)?|lava"), ("landslide", r"landslides?|mudslides?|avalanches?|sinkholes?"),
         ("plane crash", r"(?:air)?planes?|airliners?|jets?|helicopters?|aircraft"), ("train crash", r"trains?|derail\w*"), ("shipwreck", r"ships?|ferry|ferries|boats?|submarines?|capsiz\w*"),
         ("collapse", r"collaps\w+"), ("explosion", r"explo\w+|blasts?|bomb\w*"), ("outbreak", r"outbreaks?|virus(?:es)?|plagues?|pandemics?|epidemics?"), ("shark attack", r"sharks?"),
         ("attack", r"wars?|shootings?|gunm[ae]n|terror\w*|missiles?"))
KINDS = tuple((k, re.compile(rf"\b(?:{w})\b", re.I)) for k, w in KINDS)
HARM = re.compile(r"\b(?:dead|deaths?|death toll|dies|died|kills?|killed|killing|missing|victims?|survivors?|evacuat\w+|devastat\w+|trapped)\b", re.I)      # a warning, a watch or a lesson harms nobody
GAME = re.compile(r"\b(?:vs?\.?|game|games|season|coach|playoffs?|score|nhl|nfl|nba|mlb|mls|movie|film|episode|trailer|review)\b", re.I)                      # Avalanche, Hurricanes and Lightning are teams too


def _feed():
    from whatifs import research as R
    return "" if FAKE else R._http("https://trends.google.com/trending/rss", {"geo": "US"}, kind="text")

def _rows(): return [r for r in store().rows("Feature_Ledger") if r.get("stage") == STAGE]

def _put(feature, status, at, ev): store().append("Feature_Ledger", [{"ts": iso(at), "episode_id": "NEWS", "stage": STAGE, "feature": feature, "status": status, "evidence": json.dumps(ev, ensure_ascii=False)[:400], "promise": ""}])

def read(now=None):
    """The hourly tick's: the trending feed, at most every READ_H hours; each real event of a kind is ONE row with the time it came up. A feed that fails is a line in the log: nothing is held on it."""
    now = now or now_utc()
    if S("NEWS_WAIT_H", float) <= 0: return []
    have = _rows(); last = next((r for r in have if r.get("feature") == "read"), None)
    if last and now - (parse_iso(last.get("ts")) or now) < dt.timedelta(hours=READ_H): return []
    try: xml = _feed(); items = list(ET.fromstring(xml).iter("item")) if xml else []
    except Exception as e: log(f"the news of the day was not read ({scrub(e)[:100]}) - asked again at the next tick, nothing is held on it", "WARN"); return []
    if not xml: return []
    if last: store().update_where("Feature_Ledger", {"episode_id": "NEWS", "stage": STAGE, "feature": "read"}, {"ts": iso(now)})
    else: _put("read", "ok", now, {})
    from whatifs.research import _clean
    known = {(r.get("feature"), _ev(r).get("event")) for r in have if r.get("status") == "real" and now - (parse_iso(r.get("ts")) or now) < dt.timedelta(days=SAME_D)}; out = []
    for it in items:
        event = _clean(it.findtext("title"), 80).lower(); lines = [event] + [_clean(x.text, 200) for x in it.iter("{https://trends.google.com/trending/rss}news_item_title")]
        try: at = min(now, parsedate_to_datetime(it.findtext("pubDate")))
        except (TypeError, ValueError): at = now
        for k, w in KINDS:
            line = next((t for t in lines if w.search(t) and HARM.search(t) and not GAME.search(t)), None)
            if line and (k, event) not in known: known.add((k, event)); _put(k, "real", at, {"event": event, "line": line}); out.append(k)
    return out

def _ev(r):
    try: return json.loads(r.get("evidence") or "{}")
    except ValueError: return {}

def wait(row, now=None):
    """Why this Short waits, or "": a real disaster of a kind its premise or title names came up in the news inside NEWS_WAIT_H hours. Asked by the one door of every Short (release._door)."""
    now, h = now or now_utc(), S("NEWS_WAIT_H", float); text = f"{row.get('premise') or ''} {row.get('title') or ''}"
    mine = {k for k, w in KINDS if h > 0 and w.search(text)}
    for r in _rows() if mine else []:
        t = parse_iso(r.get("ts"))
        if r.get("status") == "real" and r.get("feature") in mine and t and dt.timedelta(0) <= now - t < dt.timedelta(hours=h):
            return f"a real disaster of its kind ({r['feature']}) is in the news: it waits until {iso(t + dt.timedelta(hours=h))[:16].replace('T', ' ')} UTC"
    return ""
