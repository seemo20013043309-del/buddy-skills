#!/usr/bin/env python3
"""Search Wikimedia Commons, download candidate images and write credits.

Always inspect the thumbnails/files before using them in a document.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

UA = "BuddyPdfSkill/1.0 (image research; contact: local user)"
API = "https://commons.wikimedia.org/w/api.php"


def clean(value: str) -> str:
    value = re.sub(r"<[^>]+>", " ", str(value or ""))
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def safe_name(value: str, index: int) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", str(value).replace("File:", "")).strip("-")[:70]
    return f"{index:02d}-{stem or 'image'}"


def commons_search(query: str, limit: int) -> list[dict]:
    params = {
        "action": "query",
        "format": "json",
        "formatversion": "2",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": "6",
        "gsrlimit": str(min(max(limit, 1), 20)),
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size|mime",
        "iiurlwidth": "1600",
    }
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=45) as r:
        data = json.loads(r.read().decode("utf-8"))
    pages = (data.get("query") or {}).get("pages", [])
    out = []
    for p in pages:
        info = (p.get("imageinfo") or [{}])[0]
        mime = info.get("mime", "")
        if not mime.startswith("image/"):
            continue
        if mime in {"image/svg+xml", "image/gif"}:
            continue
        meta = info.get("extmetadata", {}) or {}
        out.append({
            "title": p.get("title", ""),
            "thumb": info.get("thumburl") or info.get("url"),
            "url": info.get("descriptionurl") or info.get("url"),
            "file": info.get("url"),
            "width": info.get("width"),
            "height": info.get("height"),
            "author": clean(meta.get("Artist", {}).get("value", "")),
            "license": clean(meta.get("LicenseShortName", {}).get("value", "")),
            "description": clean(meta.get("ImageDescription", {}).get("value", ""))[:500],
        })
    return out[:limit]


def download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if len(data) < 2048:
        raise RuntimeError(f"Download too small: {url}")
    dest.write_bytes(data)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--query", required=True)
    ap.add_argument("--limit", type=int, default=6)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, help="Where to write JSON candidate list")
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    candidates = commons_search(args.query, args.limit)
    manifest = []
    for i, c in enumerate(candidates, 1):
        suffix = Path(urllib.parse.urlparse(c["thumb"] or c["file"]).path).suffix.lower() or ".jpg"
        name = safe_name(c["title"], i) + suffix
        dest = args.out_dir / name
        try:
            download(c["thumb"] or c["file"], dest)
            ok, error = True, None
        except Exception as e:
            ok, error = False, str(e)
        item = dict(c)
        item.update({"query": args.query, "file_saved": str(dest.resolve()) if ok else None, "ok": ok, "error": error})
        manifest.append(item)
        print(f"[{i}] {c['title']} | {c['license']} | {c['author'][:60]} | {dest if ok else 'FAILED: '+str(error)}")

    if args.manifest:
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        args.manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"count": len(manifest), "ok": sum(1 for m in manifest if m["ok"]), "manifest": str(args.manifest) if args.manifest else None}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
