"""THE HAND-IN: every asset of the repository's DRAFT release named "painted" (seen only with contents: write, never public) is checked (a painted, head, head-list or painted-sheet-field picture, or a handed-in film film_<name>.mp4/.jpg/.srt/.json checked as a film) and put into the pipeline's Drive under its own name, replacing an older one of the same name; one line says how many were new, replaced and refused, with why, and never a word of a film's texts. See docs/CURRENT/SYSTEM.md."""
import io, json, os, re, sys, tempfile
import requests
from PIL import Image
from whatifs import skins as SK

LIMIT = 12 * 1024 * 1024
FILM_NAME = re.compile(r"^film_([a-z0-9][a-z0-9_-]*)\.(mp4|jpg|srt|json)$")
FILM_LIMIT = 2 * 1024 * 1024 * 1024


def _film_match(name):
    """The film hand-in match of a name (groups: its name, its kind), else None."""
    return FILM_NAME.match(str(name or ""))


def _bytes_of(data):
    """Bytes of a small handed-in file (bytes, a path to one, or a stream of one), else None."""
    try:
        if isinstance(data, (str, os.PathLike)) and os.path.isfile(str(data)):
            with open(str(data), "rb") as f: return f.read()
        if isinstance(data, (bytes, bytearray, memoryview)): return bytes(data)
        if hasattr(data, "read"): return data.read() or b""
    except Exception:
        return None
    return None


def _mp4_why(data):
    """Why this is not a handed-in mp4 film, else "": under 2 GB and it begins like an mp4 (its ftyp box)."""
    try:
        if isinstance(data, (str, os.PathLike)) and os.path.isfile(str(data)):
            size = os.path.getsize(str(data))
            with open(str(data), "rb") as f: head = f.read(64)
        elif isinstance(data, (bytes, bytearray, memoryview)):
            size, head = len(data), bytes(data[:64])
        elif hasattr(data, "read"):
            head = data.read(64) or b""
            try: data.seek(0)
            except Exception: pass
            size = None
        else:
            return "not an mp4 film"
    except Exception:
        return "not an mp4 film"
    if size is not None and size >= FILM_LIMIT: return "over 2 GB"
    return "" if b"ftyp" in head else "not an mp4 film (it does not begin like an mp4)"


def _film_json_why(data):
    """Why a handed-in film's json is refused, else "": its title 1 to 100 letters, its description
    under 5000, no '<' or '>' in its texts. Never a word of the texts."""
    raw = _bytes_of(data)
    if raw is None: return "the json does not open"
    try:
        d = json.loads(raw.decode("utf-8"))
    except Exception:
        return "the json does not open"
    if not isinstance(d, dict): return "the json is not a film's words"
    title, desc, tags = d.get("title"), d.get("description", ""), d.get("tags")
    if not isinstance(title, str) or not title.strip() or not 1 <= len(title) <= 100: return "its title is not 1 to 100 letters"
    if desc is None: desc = ""
    if not isinstance(desc, str): return "its description is not words"
    if len(desc) >= 5000: return "its description is 5000 letters or more"
    if tags is not None and not (isinstance(tags, (list, tuple)) and all(isinstance(x, str) for x in tags)): return "its tags are not words"
    if any("<" in w or ">" in w for w in [title, desc, *(tags or ())]): return "its words hold '<' or '>'"
    return ""


def _film_jpg_why(data):
    """Why a handed-in film's thumbnail is refused, else "": it opens, is 16:9 and at least 1280 wide."""
    try:
        if isinstance(data, (str, os.PathLike)) and os.path.isfile(str(data)):
            with Image.open(str(data)) as im: im.load(); w, h = im.size
        else:
            raw = _bytes_of(data)
            if raw is None: return "the thumbnail does not open"
            with Image.open(io.BytesIO(raw)) as im: im.load(); w, h = im.size
    except Exception:
        return "the thumbnail does not open"
    if w < 1280: return "the thumbnail is under 1280 wide"
    return "" if w * 9 == h * 16 else "the thumbnail is not 16:9"


def _why_name_size(name, size=None):
    """Why an asset is refused for its name or size alone (before it is fetched), else ""."""
    n = str(name or "")
    if m := _film_match(n):
        limit = FILM_LIMIT if m.group(2) == "mp4" else LIMIT
        try:
            if size is not None and int(size) >= limit: return "over 2 GB" if m.group(2) == "mp4" else "over 12 MB"
        except (TypeError, ValueError):
            return "its size is not known"
        return ""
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
    if m := _film_match(name):
        if m.group(2) == "mp4": return _mp4_why(data)
        raw = _bytes_of(data)
        if raw is None: return "the thumbnail does not open" if m.group(2) == "jpg" else "the json does not open" if m.group(2) == "json" else "the captions do not open"
        if why := _why_name_size(name, len(raw)): return why
        if m.group(2) == "jpg": return _film_jpg_why(raw)
        if m.group(2) == "json": return _film_json_why(raw)
        try: raw.decode("utf-8")
        except Exception: return "the captions do not open"
        return ""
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


def _stream_to(meta, token, path):
    """One asset streamed to `path` a chunk at a time (never held whole in memory). Returns `path`."""
    headers = {"Accept": "application/octet-stream"}
    if token: headers["Authorization"] = f"Bearer {token}"
    r = requests.get(meta["url"], headers=headers, stream=True, timeout=600); r.raise_for_status()
    try:
        with open(path, "wb") as f:
            if hasattr(r, "iter_content"):
                for chunk in r.iter_content(1 << 20):
                    if chunk: f.write(chunk)
            else:
                f.write(r.content or b"")
    finally:
        close = getattr(r, "close", None)
        if close:
            try: close()
            except Exception: pass
    return path


def _download(meta, token=""):
    headers = {"Accept": "application/octet-stream"}
    if token: headers["Authorization"] = f"Bearer {token}"
    if (m := _film_match(meta.get("name"))) and m.group(2) == "mp4":
        fd, path = tempfile.mkstemp(prefix="art_in_film_"); os.close(fd); return _stream_to(meta, token, path)
    r = requests.get(meta["url"], headers=headers, timeout=120); r.raise_for_status(); return r.content


def _mp4_from(raw):
    """(data, our temp path or "") for one mp4 download result: bytes stay bytes, a file path stays
    a path, a stream or iterator of chunks is streamed to a temp file (never held whole)."""
    if isinstance(raw, (bytes, bytearray, memoryview)): return bytes(raw), ""
    if isinstance(raw, (str, os.PathLike)) and os.path.isfile(str(raw)): return str(raw), ""
    fd, path = tempfile.mkstemp(prefix="art_in_film_")
    with os.fdopen(fd, "wb") as f:
        if hasattr(raw, "read"):
            while True:
                chunk = raw.read(1 << 20)
                if not chunk: break
                f.write(chunk)
        else:
            for chunk in raw or ():
                if chunk: f.write(chunk if isinstance(chunk, (bytes, bytearray, memoryview)) else bytes(chunk))
    return path, path


def _rm(path):
    if path:
        try: os.remove(path)
        except OSError: pass


def _put(name, data):
    """Into the pipeline's Drive under its own name; an older one of the same name is taken away only after the new one is up. True = it replaced one."""
    from whatifs import publish as PUB, storymask as MASK
    try: olds = MASK._in_store(name) or []
    except Exception: olds = []
    if isinstance(data, (str, os.PathLike)) and os.path.isfile(str(data)):
        path, ours = str(data), ""
    else:
        fd, path = tempfile.mkstemp(prefix="art_in_"); ours = path
        with os.fdopen(fd, "wb") as f: f.write(data)
    try:
        new = PUB.drive_upload(path, name)[0]
    finally:
        _rm(ours)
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
    injected_put, dl_is_default = put is not None, download is None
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
        data, temp = pre.get(name), ""
        if data is None:
            if (fm := _film_match(name)) and fm.group(2) == "mp4":
                if dl_is_default:
                    fd, temp = tempfile.mkstemp(prefix="art_in_film_"); os.close(fd); data = _stream_to(m, token, temp)
                else:
                    data, temp = _mp4_from(dl(m))
            else:
                data = dl(m)
        try:
            if why := _check(name, data, lists):
                refused.append((name, why)); continue
            put_arg = data
            if injected_put and isinstance(data, (str, os.PathLike)) and os.path.isfile(str(data)):
                with open(str(data), "rb") as f: put_arg = f.read()      # a stand-in put is given the bytes, as always; our own put streams the file
            if put(name, put_arg): replaced += 1
            else: new += 1
        finally:
            _rm(temp)
    print(_line(new, replaced, refused)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
