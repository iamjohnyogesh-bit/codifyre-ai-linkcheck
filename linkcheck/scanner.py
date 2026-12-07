"""Link extraction and checking. Standard library only."""
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

MD_EXT = (".md", ".markdown")
HTML_EXT = (".html", ".htm")
MD_LINK = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
MD_REF = re.compile(r"^\s*\[[^\]]+\]:\s*<?(\S+?)>?(?:\s+.*)?$")
HTML_LINK = re.compile(r"""(?:href|src)\s*=\s*["']([^"']+)["']""", re.I)
MD_HEAD = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$")
HTML_ID = re.compile(r"""\sid\s*=\s*["']([^"']+)["']""", re.I)
HTML_HEAD = re.compile(r"<h[1-6][^>]*>(.*?)</h[1-6]>", re.I | re.S)
FENCE = re.compile(r"^\s*(```|~~~)")


@dataclass
class Link:
    file: str
    line: int
    target: str
    kind: str      # internal, anchor, external, mailto
    status: str    # ok, broken_file, broken_anchor, external, unchecked, dead, error
    detail: str = ""


def slugify(text):
    """GitHub style heading slug."""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[`*_~]", "", text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def anchors_for(path):
    """Return the set of valid anchors in a file."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            src = fh.read()
    except OSError:
        return set()
    out = set()
    if path.lower().endswith(MD_EXT):
        seen = {}
        in_fence = False
        for line in src.splitlines():
            if FENCE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            m = MD_HEAD.match(line)
            if m:
                s = slugify(m.group(1))
                n = seen.get(s, 0)
                seen[s] = n + 1
                out.add(s if n == 0 else f"{s}-{n}")
        out.update(HTML_ID.findall(src))
    else:
        out.update(HTML_ID.findall(src))
        for h in HTML_HEAD.findall(src):
            out.add(slugify(h))
    return out


def extract(path):
    """Yield (line_number, target) for every link in a doc."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    is_md = path.lower().endswith(MD_EXT)
    in_fence = False
    for i, line in enumerate(lines, 1):
        if is_md:
            if FENCE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            line = re.sub(r"`[^`]*`", "", line)
            for m in MD_LINK.finditer(line):
                yield i, m.group(1)
            m = MD_REF.match(line)
            if m:
                yield i, m.group(1)
            for m in HTML_LINK.finditer(line):
                yield i, m.group(1)
        else:
            for m in HTML_LINK.finditer(line):
                yield i, m.group(1)


def check_external(url, timeout=8):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "codifyre-linkcheck/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return ("ok", str(r.status)) if r.status < 400 else ("dead", str(r.status))
    except urllib.error.HTTPError as e:
        if e.code in (403, 405, 429, 501):
            return "ok", f"{e.code} (server refuses HEAD, treated as alive)"
        return "dead", str(e.code)
    except Exception as e:  # network error, DNS, timeout
        return "error", type(e).__name__


def find_docs(root):
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in (".git", "node_modules", "__pycache__", "out"))
        for f in sorted(files):
            if f.lower().endswith(MD_EXT + HTML_EXT):
                yield os.path.join(base, f)


def scan(root, online=False, timeout=8):
    """Scan every doc under root. Returns a list of Link."""
    root = os.path.abspath(root)
    anchor_cache = {}
    ext_cache = {}
    results = []
    for doc in find_docs(root):
        rel = os.path.relpath(doc, root)
        for line, target in extract(doc):
            t = target.strip()
            if not t:
                continue
            if t.lower().startswith("mailto:") or t.lower().startswith("tel:"):
                results.append(Link(rel, line, t, "mailto", "ok"))
                continue
            if re.match(r"^[a-z][a-z0-9+.\-]*://", t, re.I) or t.startswith("//"):
                if online:
                    if t not in ext_cache:
                        ext_cache[t] = check_external(t if not t.startswith("//") else "https:" + t, timeout)
                    st, d = ext_cache[t]
                    results.append(Link(rel, line, t, "external", st, d))
                else:
                    results.append(Link(rel, line, t, "external", "unchecked", "run with --online"))
                continue
            parsed = urllib.parse.urlsplit(t)
            path = urllib.parse.unquote(parsed.path)
            frag = urllib.parse.unquote(parsed.fragment)
            if not path:
                dest, kind = doc, "anchor"
            else:
                base = root if path.startswith("/") else os.path.dirname(doc)
                dest, kind = os.path.normpath(os.path.join(base, path.lstrip("/") if path.startswith("/") else path)), "internal"
            if not os.path.exists(dest):
                results.append(Link(rel, line, t, kind, "broken_file", "target file not found"))
                continue
            if frag and os.path.isfile(dest) and dest.lower().endswith(MD_EXT + HTML_EXT):
                if dest not in anchor_cache:
                    anchor_cache[dest] = anchors_for(dest)
                if frag.lower() not in {a.lower() for a in anchor_cache[dest]}:
                    results.append(Link(rel, line, t, kind, "broken_anchor", f"no heading or id '{frag}'"))
                    continue
            results.append(Link(rel, line, t, kind, "ok"))
    return results


def summarize(results):
    s = {"total": len(results), "ok": 0, "broken": 0, "unchecked": 0, "by_status": {}, "by_file": {}}
    for r in results:
        s["by_status"][r.status] = s["by_status"].get(r.status, 0) + 1
        if r.status in ("broken_file", "broken_anchor", "dead", "error"):
            s["broken"] += 1
            s["by_file"][r.file] = s["by_file"].get(r.file, 0) + 1
        elif r.status == "unchecked":
            s["unchecked"] += 1
        else:
            s["ok"] += 1
    s["by_file"] = dict(sorted(s["by_file"].items(), key=lambda kv: -kv[1]))
    return s
