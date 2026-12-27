"""THE HAND-IN OF PAINTED PICTURES: every asset of the repository's DRAFT release named "painted" (seen only with contents: write, never public) is checked (a painted, head, head-list or painted-sheet-field name, under 12 MB, a png that opens, and for a head picture its own measured mouth box in the list beside it) and put into the pipeline's Drive under its own name, replacing an older one of the same name; one line says how many were new, replaced and refused, with why. See docs/CURRENT/SYSTEM.md."""
import io, json, os, sys, tempfile
import requests
from PIL import Image
from whatifs import skins as SK

LIMIT = 12 * 1024 * 1024


def _why_name_size(name, size=None):
    """Why an asset is refused for its name or size alone (before it is fetched), else ""."""
    n = str(name or "")
    if not (SK.PAINTED_NAME.match(n) or SK.HEAD_NAME.match(n) or SK.HEADS_NAME.match(n) or SK.SHEET_NAME.match(n) or SK.FIELD_NAME.match(n)):
        return "the name is not a painted picture, a head picture, a head list or a painted sheet field"
    try:
        if size is not None and int(size) >= LIMIT: return "over 12 MB"
    except (TypeError, ValueError):
        return "its size is not known"
    return ""


def _check(name, data, heads=None):
    """Why this asset is refused, else "": its name, under 12 MB, and a png that opens (a json that parses);
    a head picture also needs its own measured mouth box in its heads list (`heads`: {list name: parsed
    list} from the same hand-in; without it there is no measured box beside it)."""
    data = data or b""
    if why := _why_name_size(name, len(data)): return why
    if str(name).endswith(".png"):
        try:
            with Image.open(io.BytesIO(data)) as im:
                if im.format != "PNG": return "not a png picture"
                im.verify()
        except Exception:
            return "the png does not open"
        if SK.head_parts(name) and SK.mouth_on():
            lst = SK.head_list_name(name); parsed = (heads or {}).get(lst)
            entry = parsed.get(SK.head_parts(name)[2]) if isinstance(parsed, dict) else None
            if entry is None:
                return f"no measured mouth box in {lst} stands beside it"
            try:
                with Image.open(io.BytesIO(data)) as im:
                    pic = im.convert("RGBA"); pic.load()
            except Exception:
                return "the png does not open"
            return SK.mouth_fault(entry, pic)
        return ""
    try:
        json.loads(data.decode("utf-8"))
    except Exception:
        return "the json does not open"
    return ""


def _release_assets(repo, token="", get=None):
    """Every asset of the DRAFT release named "painted" (by tag or title): [{name, url, browser, size}]."""
    get = get or requests.get
    headers = {"Accept": "application/vnd.github+json"}
    if token: headers["Authorization"] = f"Bearer {token}"
    r = get(f"https://api.github.com/repos/{repo}/releases?per_page=100", headers=headers, timeout=30); r.raise_for_status()
    out = []
    for rel in r.json() or []:
        if not isinstance(rel, dict) or not rel.get("draft"): continue
        if rel.get("tag_name") != "painted" and rel.get("name") != "painted": continue
        for a in rel.get("assets") or []:
            if isinstance(a, dict) and a.get("name"):
                out.append({"name": str(a["name"]), "url": a.get("url") or a.get("browser_download_url") or "",
                            "browser": a.get("browser_download_url") or "", "size": a.get("size")})
    return out


def _download(meta, token=""):
    headers = {"Accept": "application/octet-stream"}
    if token: headers["Authorization"] = f"Bearer {token}"
    r = requests.get(meta["url"], headers=headers, timeout=120); r.raise_for_status(); return r.content


def _put(name, data):
    """Into the pipeline's Drive under its own name; an older one of the same name is taken away only after the new one is up. True = it replaced one."""
    from whatifs import publish as PUB, storymask as MASK
    try: olds = MASK._in_store(name) or []
    except Exception: olds = []
    fd, path = tempfile.mkstemp(prefix="art_in_")
    try:
        with os.fdopen(fd, "wb") as f: f.write(data)
        new = PUB.drive_upload(path, name)[0]
    finally:
        try: os.remove(path)
        except OSError: pass
    for oid in olds:
        if oid == new: continue
        try: PUB.drive_delete(oid)
        except Exception: pass
    return bool(olds)


def _line(new, replaced, refused):
    s = f"{new} new, {replaced} replaced, {len(refused)} refused"
    if refused: s += ": " + "; ".join(f"{' '.join(str(n).split())}: {' '.join(str(w).split())}" for n, w in refused)
    return s


def main(argv=(), fetch_release=None, download=None, put=None):
    repo = os.environ.get("GH_REPO") or os.environ.get("GITHUB_REPOSITORY") or ""
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    if fetch_release is None and not repo: raise RuntimeError("no repository is named for the painted release")
    metas = (fetch_release or _release_assets)(repo, token)
    dl = download or (lambda m: _download(m, token))
    put = put or _put
    lists, pre = {}, {}      # the heads lists first, wherever they stand in the release: a head picture is judged beside its own list
    for m in metas:
        n0 = str(m.get("name") or "")
        if _why_name_size(n0, m.get("size")) or not SK.HEADS_NAME.match(n0):
            continue
        try:
            pre[n0] = dl(m); lists[n0] = json.loads(pre[n0].decode("utf-8"))
        except Exception:
            lists.pop(n0, None)
    new = replaced = 0; refused = []
    for m in metas:
        name = str(m.get("name") or "")
        if why := _why_name_size(name, m.get("size")):
            refused.append((name, why)); continue
        data = pre.get(name)
        if data is None: data = dl(m)
        if why := _check(name, data, lists):
            refused.append((name, why)); continue
        if put(name, data): replaced += 1
        else: new += 1
    print(_line(new, replaced, refused)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
