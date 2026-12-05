#!/usr/bin/env python3
"""Build a designed PDF from a JSON spec (or custom HTML) with Chromium.

Core needs only Python stdlib + Chromium. PyMuPDF/Pillow are optional and add
page rendering, a contact sheet, TOC page numbers and a text QA report.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
import unicodedata
from pathlib import Path

UA = "BuddyPdfSkill/1.0 (+professional PDF publishing)"

try:
    import fitz  # PyMuPDF
except Exception:
    fitz = None
try:
    from pypdf import PdfReader
except Exception:
    PdfReader = None
try:
    from PIL import Image, ImageDraw
except Exception:
    Image = None
    ImageDraw = None


def esc(v) -> str:
    return html.escape(str(v if v is not None else ""), quote=True)


def slug(text: str) -> str:
    s = re.sub(r"[^\w\u0600-\u06ff]+", "-", str(text), flags=re.UNICODE).strip("-").lower()
    return s or "section"


def is_url(value: str) -> bool:
    return str(value).startswith(("http://", "https://"))


def safe_name(name: str, fallback: str = "image") -> str:
    name = os.path.basename(str(name).split("?", 1)[0])
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-")
    return name or fallback


def download_asset(value: str, workdir: Path, spec_dir: Path, cache: dict) -> str:
    """Return a local relative path (from workdir) for a URL or local file."""
    value = str(value)
    assets = workdir / "assets"
    assets.mkdir(parents=True, exist_ok=True)

    if value in cache:
        return cache[value]

    if is_url(value):
        key = hashlib.sha1(value.encode("utf-8")).hexdigest()[:12]
        suffix = Path(urllib.parse.urlparse(value).path).suffix.lower()
        if suffix not in {".jpg", ".jpeg", ".png", ".webp", ".gif"}:
            suffix = ".img"
        dest = assets / f"asset-{key}{suffix}"
        if not dest.exists():
            req = urllib.request.Request(value, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=45) as r:
                data = r.read()
                ctype = r.headers.get("Content-Type", "")
            if len(data) < 1024:
                raise RuntimeError(f"Image too small or invalid: {value}")
            if not suffix or suffix == ".img":
                guess = mimetypes.guess_extension(ctype.split(";")[0].strip()) or ".img"
                if guess != ".img":
                    dest = dest.with_suffix(guess)
            dest.write_bytes(data)
        result = str(dest.relative_to(workdir))
    else:
        src = Path(value)
        if not src.is_absolute():
            src = (spec_dir / src).resolve()
        if not src.exists():
            raise RuntimeError(f"Image file not found: {src}")
        dest = assets / safe_name(src.name)
        if src.resolve() != dest.resolve():
            shutil.copy2(src, dest)
        result = str(dest.relative_to(workdir))

    cache[value] = result
    return result


def css_theme(spec: dict) -> str:
    t = spec.get("theme", {}) or {}
    return f"""
    :root {{
      --accent: {esc(t.get('accent', '#16697a'))};
      --accent2: {esc(t.get('accent2', '#f4a261'))};
      --ink: {esc(t.get('ink', '#17202a'))};
      --muted: {esc(t.get('muted', '#64748b'))};
      --paper: {esc(t.get('paper', '#ffffff'))};
      --soft: {esc(t.get('soft', '#f3f6f8'))};
      --rule: {esc(t.get('rule', '#dde5ea'))};
    }}"""


def base_css(spec: dict) -> str:
    title = esc(spec.get("title", "Document"))
    return f"""
@page {{
  size: A4;
  margin: 17mm 16mm 18mm;
  @top-left {{ content: "{title}"; font-family: 'Noto Sans', sans-serif; font-size: 8pt; color: #94a3b8; }}
  @top-right {{ content: "{esc(spec.get('date', ''))}"; font-family: 'Noto Sans', sans-serif; font-size: 8pt; color: #94a3b8; }}
  @bottom-left {{ content: "{esc(spec.get('author', ''))}"; font-family: 'Noto Sans', sans-serif; font-size: 8pt; color: #94a3b8; }}
  @bottom-right {{ content: counter(page) " / " counter(pages); font-family: 'Noto Sans', sans-serif; font-size: 8pt; color: #94a3b8; }}
}}
* {{ box-sizing: border-box; }}
html {{ font-size: 11pt; }}
body {{
  margin: 0; color: var(--ink); background: var(--paper);
  font-family: 'Noto Naskh Arabic', 'Noto Serif', Georgia, serif;
  line-height: 1.75;
}}
body[dir="ltr"] {{ font-family: 'Noto Serif', Georgia, 'Noto Naskh Arabic', serif; }}
bdi, .ltr {{ direction: ltr; unicode-bidi: isolate; font-family: 'Noto Sans', sans-serif; overflow-wrap: anywhere; word-break: break-word; }}
a {{ overflow-wrap: anywhere; word-break: break-word; }}
li, .refs li, .credits li {{ overflow-wrap: anywhere; word-break: break-word; }}
h1,h2,h3,h4 {{ line-height: 1.25; margin: 0; font-weight: 700; }}
p {{ margin: 0 0 9pt; }}
a {{ color: var(--accent); text-decoration: none; }}
.cover {{
  position: relative; height: 263mm; overflow: hidden; border-radius: 10mm;
  background: var(--soft); display: flex; flex-direction: column; justify-content: flex-end;
  padding: 22mm; break-after: page; page-break-after: always;
}}
.cover .cover-image {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
.cover .veil {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(8,20,28,.10), rgba(8,20,28,.88)); }}
.cover-inner {{ position: relative; z-index: 2; color: white; max-width: 150mm; }}
.cover .kicker {{ display: inline-block; font-family: 'Noto Sans', sans-serif; font-size: 9pt; letter-spacing: .18em; text-transform: uppercase; padding: 3pt 9pt; border: 1px solid rgba(255,255,255,.55); border-radius: 99px; margin-bottom: 10mm; }}
.cover h1 {{ font-size: 31pt; margin-bottom: 6mm; text-wrap: balance; }}
.cover .subtitle {{ font-size: 14pt; opacity: .94; margin-bottom: 12mm; }}
.cover .meta {{ font-family: 'Noto Sans', sans-serif; font-size: 9pt; opacity: .88; }}
.cover .bar {{ width: 28mm; height: 2mm; background: var(--accent2); border-radius: 2mm; margin-bottom: 8mm; }}
.toc {{ break-after: page; page-break-after: always; }}
.toc h2 {{ font-size: 22pt; margin-bottom: 4mm; }}
.toc .rule {{ height: 1.5pt; background: var(--accent); width: 24mm; margin-bottom: 12mm; }}
.toc ol {{ list-style: none; padding: 0; margin: 0; counter-reset: toc; }}
.toc li {{ border-bottom: 1px solid var(--rule); padding: 7mm 0; display: flex; gap: 6mm; align-items: baseline; }}
.toc li .num {{ font-family: 'Noto Sans', sans-serif; color: var(--accent); font-size: 9pt; min-width: 9mm; }}
.toc li a {{ color: var(--ink); font-size: 12.5pt; font-weight: 600; flex: 1; }}
.toc li .pageno {{ color: var(--muted); font-family: 'Noto Sans', sans-serif; font-size: 9pt; min-width: 10mm; text-align: right; }}
body[dir="rtl"] .toc li .pageno {{ text-align: left; }}
.divider {{
  height: 263mm; display: flex; flex-direction: column; justify-content: center;
  padding: 24mm; break-after: page; page-break-after: always;
  background: linear-gradient(135deg, var(--ink), var(--accent));
  color: white; border-radius: 8mm;
}}
.divider .kicker {{ font-family: 'Noto Sans', sans-serif; font-size: 10pt; letter-spacing: .2em; opacity: .8; }}
.divider h2 {{ font-size: 34pt; margin-top: 6mm; }}
.section {{ break-before: auto; }}
.section-head {{ margin-bottom: 10mm; break-after: avoid; page-break-after: avoid; }}
.section-head .kicker {{ font-family: 'Noto Sans', sans-serif; color: var(--accent); font-size: 8.5pt; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; }}
.section-head h2 {{ font-size: 21pt; margin: 2mm 0 3mm; }}
.section-head .rule {{ width: 18mm; height: 1.2pt; background: var(--accent2); margin-top: 4mm; }}
.lead {{ font-size: 13pt; color: var(--ink); border-inline-start: 1.2mm solid var(--accent); padding-inline-start: 5mm; margin-bottom: 10mm; }}
ul, ol {{ margin: 0 0 10mm; padding-inline-start: 7mm; }}
li {{ margin-bottom: 2mm; }}
.callout {{ background: var(--soft); border-inline-start: 1.4mm solid var(--accent2); border-radius: 3mm; padding: 5mm 6mm; margin: 8mm 0; break-inside: avoid; }}
.callout .t {{ font-weight: 700; margin-bottom: 2mm; color: var(--accent); }}
blockquote {{ margin: 9mm 0; padding: 6mm 7mm; background: var(--soft); border-radius: 3mm; font-size: 13pt; break-inside: avoid; }}
blockquote .by {{ display: block; font-family: 'Noto Sans', sans-serif; font-size: 8.5pt; color: var(--muted); margin-top: 3mm; }}
.stats {{ display: flex; gap: 4mm; flex-wrap: wrap; margin: 9mm 0; break-inside: avoid; }}
.stat {{ flex: 1 1 34mm; background: var(--soft); border-radius: 3mm; padding: 5mm; text-align: center; }}
.stat .v {{ display: block; color: var(--accent); font-family: 'Noto Sans', sans-serif; font-size: 17pt; font-weight: 700; }}
.stat .l {{ display: block; color: var(--muted); font-size: 8.5pt; margin-top: 2mm; }}
figure {{ margin: 9mm 0; break-inside: avoid; page-break-inside: avoid; }}
figure img {{ width: 100%; max-height: 96mm; object-fit: cover; border-radius: 3mm; display: block; background: var(--soft); }}
figcaption {{ color: var(--muted); font-size: 8.5pt; margin-top: 2.5mm; line-height: 1.5; }}
.credit {{ color: #94a3b8; font-size: 7.5pt; }}
.source {{ color: var(--muted); font-size: 8pt; margin-top: 2mm; }}
.table-wrap {{ break-inside: avoid; margin: 8mm 0; }}
table {{ width: 100%; border-collapse: collapse; font-size: 9.5pt; }}
caption {{ text-align: start; font-weight: 700; margin-bottom: 3mm; }}
th {{ background: var(--accent); color: white; padding: 3mm; text-align: start; font-family: 'Noto Sans', sans-serif; font-size: 8.5pt; }}
td {{ border-bottom: 1px solid var(--rule); padding: 2.8mm 3mm; }}
tbody tr:nth-child(even) {{ background: var(--soft); }}
.chart {{ break-inside: avoid; margin: 9mm 0; }}
.chart svg {{ width: 100%; height: auto; display: block; background: var(--soft); border-radius: 3mm; }}
.chart h3 {{ font-size: 11pt; margin-bottom: 3mm; }}
.pagebreak {{ break-after: page; page-break-after: always; }}
.refs, .credits {{ break-before: page; page-break-before: always; }}
.refs h2, .credits h2 {{ font-size: 20pt; margin-bottom: 6mm; }}
.refs ol, .credits ul {{ font-size: 9pt; line-height: 1.6; }}
.refs li, .credits li {{ margin-bottom: 3mm; }}
.small {{ color: var(--muted); font-size: 8pt; }}
body[dir="rtl"] bdi, body[dir="rtl"] .ltr {{ text-align: left; }}
"""


def render_block(block: dict, cache: dict, workdir: Path, spec_dir: Path) -> str:
    typ = str(block.get("type", "paragraph")).lower()
    if typ in {"paragraph", "lead"}:
        cls = "lead" if typ == "lead" else ""
        return f'<p{f" class={cls!r}" if cls else ""}>{esc(block.get("text", ""))}</p>'
    if typ in {"bullets", "numbered"}:
        tag = "ul" if typ == "bullets" else "ol"
        items = "".join(f"<li>{esc(i)}</li>" for i in block.get("items", []))
        return f"<{tag}>{items}</{tag}>"
    if typ == "quote":
        by = block.get("attribution")
        byhtml = f'<span class="by">{esc(by)}</span>' if by else ""
        return f"<blockquote>{esc(block.get('text',''))}{byhtml}</blockquote>"
    if typ == "callout":
        t = block.get("title")
        th = f'<div class="t">{esc(t)}</div>' if t else ""
        return f'<div class="callout">{th}<div>{esc(block.get("text",""))}</div></div>'
    if typ == "stats":
        items = block.get("items", [])
        cards = "".join(
            f'<div class="stat"><span class="v">{esc(i.get("value",""))}</span><span class="l">{esc(i.get("label",""))}</span></div>'
            for i in items
        )
        return f'<div class="stats">{cards}</div>'
    if typ == "image":
        src = block.get("file") or block.get("url") or block.get("path")
        if not src:
            return '<p class="source">[missing image source]</p>'
        local = download_asset(src, workdir, spec_dir, cache)
        cap = block.get("caption")
        credit = block.get("credit")
        caph = f"<figcaption>{esc(cap)}" if cap else "<figcaption>"
        if credit:
            caph += f' <span class="credit">Credit: {esc(credit)}</span>'
        caph += "</figcaption>"
        return f'<figure><img src="{esc(local)}" alt="{esc(block.get("alt", cap or "image"))}">{caph}</figure>'
    if typ == "table":
        headers = block.get("headers", [])
        rows = block.get("rows", [])
        hp = "".join(f"<th>{esc(h)}</th>" for h in headers)
        rp = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in row) + "</tr>" for row in rows)
        cap = f"<caption>{esc(block.get('caption',''))}</caption>" if block.get("caption") else ""
        src = f'<div class="source">Source: <bdi>{esc(block["source"])}</bdi></div>' if block.get("source") else ""
        return f'<div class="table-wrap"><table>{cap}<thead><tr>{hp}</tr></thead><tbody>{rp}</tbody></table>{src}</div>'
    if typ == "chart":
        return render_chart(block)
    if typ == "pagebreak":
        return '<div class="pagebreak"></div>'
    return f"<p>{esc(block.get('text',''))}</p>"


def palette(spec: dict) -> list[str]:
    t = spec.get("theme", {}) or {}
    base = [t.get("accent", "#16697a"), t.get("accent2", "#f4a261"), "#8ab17d", "#b05b6f", "#7c6bb2", "#d6a74f"]
    return base


def render_chart(block: dict) -> str:
    kind = str(block.get("kind", "bar")).lower()
    labels = [str(x) for x in block.get("labels", [])]
    values = [float(x) for x in block.get("values", []) if isinstance(x, (int, float))]
    colors = palette(block if block.get("theme") else {})
    title = esc(block.get("title", ""))
    cap = block.get("caption")
    caphtml = f'<figcaption>{esc(cap)}</figcaption>' if cap else ""
    src = f'<div class="source">Source: <bdi>{esc(block["source"])}</bdi></div>' if block.get("source") else ""

    if kind == "donut" and labels and values:
        total = sum(values) or 1
        r, cx, cy, c = 88, 150, 150, 2 * 3.14159265 * 88
        offset = 0.0
        segs = []
        for i, v in enumerate(values):
            length = c * v / total
            segs.append(
                f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{colors[i%len(colors)]}" stroke-width="30" '
                f'stroke-dasharray="{length:.2f} {c-length:.2f}" stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 {cx} {cy})"/>'
            )
            offset += length
        legend = "".join(
            f'<text x="280" y="{58+i*28}" font-size="15" fill="#17202a">{esc(labels[i])} — {values[i]:g}</text>'
            for i in range(min(len(labels), len(values)))
        )
        svg = f'<svg viewBox="0 0 520 300" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{title}">{title and f"<title>{title}</title>" or ""}{"".join(segs)}<text x="{cx}" y="{cy+6}" text-anchor="middle" font-size="22" fill="#17202a">{total:g}</text>{legend}</svg>'
        return f'<div class="chart"><h3>{title}</h3>{svg}{caphtml}{src}</div>'

    if not labels or not values:
        return f'<div class="chart"><h3>{title}</h3><p class="small">[no chart data]</p></div>'

    w, h, left, right, top, bottom = 720, 320, 62, 20, 24, 64
    plot_w, plot_h = w - left - right, h - top - bottom
    vmax = max(values) * 1.12 if max(values) > 0 else 1
    grid = "".join(
        f'<line x1="{left}" x2="{w-right}" y1="{top+i*plot_h/4:.1f}" y2="{top+i*plot_h/4:.1f}" stroke="#dde5ea" stroke-width="1"/>'
        f'<text x="{left-8}" y="{top+i*plot_h/4+5:.1f}" text-anchor="end" font-size="12" fill="#64748b">{vmax*(1-i/4):g}</text>'
        for i in range(5)
    )
    xlabels = "".join(
        f'<text x="{left+(i+.5)*plot_w/len(labels):.1f}" y="{h-22}" text-anchor="middle" font-size="12" fill="#64748b">{esc(l)}</text>'
        for i, l in enumerate(labels)
    )
    if kind == "line":
        pts = " ".join(f"{left+(i+.5)*plot_w/len(values):.1f},{top+plot_h-(v/vmax)*plot_h:.1f}" for i, v in enumerate(values))
        dots = "".join(
            f'<circle cx="{left+(i+.5)*plot_w/len(values):.1f}" cy="{top+plot_h-(v/vmax)*plot_h:.1f}" r="5" fill="{colors[0]}"/>'
            for i, v in enumerate(values)
        )
        body = f'<polyline points="{pts}" fill="none" stroke="{colors[0]}" stroke-width="4" stroke-linejoin="round"/>{dots}'
    else:
        bw = plot_w / len(values) * 0.62
        bars = []
        for i, v in enumerate(values):
            x = left + (i + .5) * plot_w / len(values) - bw / 2
            bh = (v / vmax) * plot_h
            bars.append(f'<rect x="{x:.1f}" y="{top+plot_h-bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="6" fill="{colors[i%len(colors)]}"/>')
            bars.append(f'<text x="{x+bw/2:.1f}" y="{top+plot_h-bh-7:.1f}" text-anchor="middle" font-size="12" fill="#17202a">{v:g}</text>')
        body = "".join(bars)
    svg = f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{title}">{title and f"<title>{title}</title>" or ""}{grid}{body}{xlabels}</svg>'
    return f'<div class="chart"><h3>{title}</h3>{svg}{caphtml}{src}</div>'


def build_html(spec: dict, workdir: Path, spec_dir: Path, cache: dict, toc_pages: dict | None = None) -> str:
    lang = spec.get("language", "en")
    direction = spec.get("direction", "rtl" if lang in {"ar", "fa", "he", "ur"} else "ltr")
    toc_pages = toc_pages or {}
    parts = []
    parts.append(f'<!doctype html><html lang="{esc(lang)}" dir="{esc(direction)}"><head><meta charset="utf-8"><title>{esc(spec.get("title","PDF"))}</title>')
    parts.append(f"<style>{css_theme(spec)}{base_css(spec)}</style></head><body>")

    cover = spec.get("cover_image")
    veil = '<div class="veil"></div>'
    img = ""
    if cover:
        local = download_asset(cover, workdir, spec_dir, cache)
        img = f'<img class="cover-image" src="{esc(local)}" alt="">'
    kicker = spec.get("cover_kicker") or spec.get("kicker") or ""
    parts.append(
        f'<section class="cover">{img}{veil}<div class="cover-inner">'
        f'<div class="kicker">{esc(kicker)}</div><div class="bar"></div>'
        f'<h1>{esc(spec.get("title",""))}</h1>'
        f'<p class="subtitle">{esc(spec.get("subtitle",""))}</p>'
        f'<div class="meta">{esc(spec.get("author",""))} &nbsp;·&nbsp; {esc(spec.get("date",""))}</div>'
        f"</div></section>"
    )

    sections = spec.get("sections", [])
    toc_entries = []
    for idx, s in enumerate(sections):
        if str(s.get("type", "section")).lower() in {"section", "divider"}:
            sid = s.get("id") or slug(s.get("title", f"sec-{idx+1}"))
            s["id"] = sid
            toc_entries.append((sid, s.get("title", ""), s.get("kicker", "")))

    toc_sections = [s for s in sections if str(s.get("type", "")).lower() == "toc"]
    if toc_sections:
        toc_title = toc_sections[0].get("title") or ("المحتويات" if lang == "ar" else "Contents")
        lis = []
        for i, (sid, title, kicker) in enumerate(toc_entries, 1):
            pno = f'<span class="pageno">{toc_pages.get(title, "")}</span>' if toc_pages else ""
            num = f'<span class="num">{esc(kicker or f"{i:02d}")}</span>'
            lis.append(f'<li>{num}<a href="#{esc(sid)}">{esc(title)}</a>{pno}</li>')
        parts.append(f'<section class="toc"><h2>{esc(toc_title)}</h2><div class="rule"></div><ol>{"".join(lis)}</ol></section>')

    for s in sections:
        typ = str(s.get("type", "section")).lower()
        if typ == "toc":
            continue
        if typ == "divider":
            parts.append(
                f'<section class="divider" id="{esc(s.get("id", ""))}"><div class="kicker">{esc(s.get("kicker",""))}</div>'
                f'<h2>{esc(s.get("title",""))}</h2></section>'
            )
            continue
        parts.append(f'<section class="section" id="{esc(s.get("id", slug(s.get("title","section"))))}"><div class="section-head">')
        if s.get("kicker"):
            parts.append(f'<div class="kicker">{esc(s["kicker"])}</div>')
        parts.append(f'<h2>{esc(s.get("title",""))}</h2><div class="rule"></div></div>')
        if s.get("lead"):
            parts.append(f'<p class="lead">{esc(s["lead"])}</p>')
        for b in s.get("blocks", []):
            parts.append(render_block(b, cache, workdir, spec_dir))
        parts.append("</section>")

    refs = spec.get("references", [])
    if refs:
        items = []
        for r in refs:
            url = r.get("url", "")
            meta = " — ".join(x for x in [r.get("publisher"), r.get("date")] if x)
            link = f'<a href="{esc(url)}"><bdi>{esc(url)}</bdi></a>' if url else ""
            items.append(f'<li>{esc(r.get("title",""))}{" — " + esc(meta) if meta else ""}<br>{link}</li>')
        parts.append(f'<section class="refs"><h2>{esc(spec.get("references_title", "المصادر" if lang == "ar" else "References"))}</h2><ol>{"".join(items)}</ol></section>')

    credits = spec.get("image_credits", [])
    if credits:
        items = []
        for c in credits:
            url = c.get("url", "")
            link = f' (<a href="{esc(url)}"><bdi>{esc(url)}</bdi></a>)' if url else ""
            items.append(f'<li>{esc(c.get("title",""))} — {esc(c.get("author",""))} — {esc(c.get("license",""))}{link}</li>')
        parts.append(f'<section class="credits"><h2>{esc(spec.get("credits_title", "حقوق الصور" if lang == "ar" else "Image credits"))}</h2><ul>{"".join(items)}</ul></section>')

    parts.append("</body></html>")
    return "".join(parts)


def chromium_bin() -> str:
    for name in ("chromium", "chromium-browser", "google-chrome"):
        p = shutil.which(name)
        if p:
            return p
    raise RuntimeError("Chromium not found; install chromium or pass --chromium")


def print_pdf(html_path: Path, pdf_path: Path, chromium: str) -> None:
    cmd = [
        chromium, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
        "--virtual-time-budget=12000", f"--print-to-pdf={pdf_path}", html_path.as_uri(),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if proc.returncode != 0 or not pdf_path.exists() or pdf_path.stat().st_size < 2048:
        raise RuntimeError(f"Chromium PDF print failed: {proc.stderr[-1200:]}")


def pdf_page_count(pdf_path: Path) -> int:
    """Fallback page count when PyMuPDF is unavailable."""
    data = pdf_path.read_bytes()
    counts = [int(x) for x in re.findall(rb"/Count\s+(\d+)", data)]
    return max(counts) if counts else len(re.findall(rb"/Type\s*/Page[^s]", data))


def dom_qa(html_path: Path, chromium: str) -> dict:
    """Check loaded images and horizontal overflow via headless Chromium DOM."""
    probe = html_path.with_name(html_path.stem + ".qa.html")
    text = html_path.read_text(encoding="utf-8")
    script = """
<script>
window.addEventListener('load', function () {
  var bad = [];
  document.querySelectorAll('*').forEach(function (el) {
    if (el.scrollWidth > el.clientWidth + 3 && el.clientWidth > 0) {
      bad.push((el.tagName || '') + '.' + (el.className || '') + ' overflow ' + el.scrollWidth + '>' + el.clientWidth);
    }
  });
  var imgs = Array.prototype.slice.call(document.images).map(function (i) {
    return {src: i.getAttribute('src'), ok: i.complete && i.naturalWidth > 0, w: i.naturalWidth, h: i.naturalHeight};
  });
  var d = document.createElement('div');
  d.setAttribute('data-pdf-qa', JSON.stringify({overflow: bad.slice(0, 40), images: imgs}));
  document.body.appendChild(d);
});
</script>
"""
    probe.write_text(text.replace("</body>", script + "</body>"), encoding="utf-8")
    cmd = [chromium, "--headless=new", "--no-sandbox", "--disable-gpu", "--virtual-time-budget=8000", "--dump-dom", probe.as_uri()]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    m = re.search(r'data-pdf-qa="([^"]*)"', proc.stdout)
    if not m:
        return {"ok": False, "reason": "QA probe did not return data"}
    raw = m.group(1).replace("&quot;", '"').replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    try:
        return json.loads(raw)
    except Exception as e:
        return {"ok": False, "reason": str(e), "raw": raw[:500]}


def render_qa(pdf_path: Path, workdir: Path) -> dict:
    if fitz is None:
        if PdfReader is None:
            return {"rendered": False, "reason": "PyMuPDF and pypdf not installed"}
        doc = PdfReader(str(pdf_path))
        texts = [(p.extract_text() or "") for p in doc.pages]
        (workdir / "qa_text.txt").write_text("\n\n=== PAGE ===\n\n".join(texts), encoding="utf-8")
        short = [i + 1 for i, t in enumerate(texts) if len(t.strip()) < 20]
        return {
            "rendered": False,
            "text_extracted": True,
            "pages": len(doc.pages),
            "warnings": [f"Page {i} has very little text; verify visually" for i in short],
            "reason": "PyMuPDF not installed; PNG page render unavailable",
        }
    rendered = workdir / "rendered"
    rendered.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(pdf_path)
    texts = []
    image_counts = []
    for i, page in enumerate(doc):
        pix = page.get_pixmap(matrix=fitz.Matrix(1.4, 1.4), alpha=False)
        pix.save(rendered / f"page-{i+1:02d}.png")
        text = page.get_text("text")
        texts.append(text)
        image_counts.append(len(page.get_images(full=True)))
    (workdir / "qa_text.txt").write_text("\n\n=== PAGE ===\n\n".join(texts), encoding="utf-8")
    contact = None
    if Image is not None:
        files = sorted(rendered.glob("page-*.png"))
        thumbs = []
        for f in files:
            im = Image.open(f).convert("RGB")
            im.thumbnail((300, 420))
            thumbs.append(im.copy())
        cols = 3
        rows = max(1, (len(thumbs) + cols - 1) // cols)
        sheet = Image.new("RGB", (cols * 320, rows * 450), "#e8edf1")
        draw = ImageDraw.Draw(sheet)
        for i, im in enumerate(thumbs):
            x, y = (i % cols) * 320 + 10, (i // cols) * 450 + 10
            sheet.paste(im, (x, y))
            draw.text((x, y + 425), f"Page {i+1}", fill="#334155")
        contact = rendered / "contact-sheet.png"
        sheet.save(contact)
    warnings = []
    for i, (t, n) in enumerate(zip(texts, image_counts), 1):
        if len(t.strip()) < 20 and n == 0:
            warnings.append(f"Page {i} appears empty")
    return {
        "rendered": True,
        "pages": len(doc),
        "page_images": image_counts,
        "page_text_lengths": [len(t.strip()) for t in texts],
        "warnings": warnings,
        "contact_sheet": str(contact) if contact else None,
    }


def find_toc_pages(spec: dict, pdf_path: Path) -> dict:
    if fitz is None and PdfReader is None:
        return {}
    doc = fitz.open(pdf_path) if fitz else PdfReader(str(pdf_path)).pages
    toc_titles = [unicodedata.normalize("NFKC", str(s.get("title", ""))) for s in spec.get("sections", []) if str(s.get("type", "")).lower() == "toc"]
    toc_titles += ["المحتويات", "Contents"]
    result = {}
    for s in spec.get("sections", []):
        title = s.get("title")
        if not title or str(s.get("type", "section")).lower() not in {"section", "divider"}:
            continue
        found = None
        for needle in (title, title[:24], str(s.get("kicker", "")) + " " + title):
            if not needle.strip():
                continue
            for pno, page in enumerate(doc):
                if fitz:
                    page_text = page.get_text()
                    hit = bool(page.search_for(needle))
                else:
                    page_text = page.extract_text() or ""
                    hit = unicodedata.normalize("NFKC", needle) in unicodedata.normalize("NFKC", page_text)
                norm = unicodedata.normalize("NFKC", page_text)
                if any(t and t in norm for t in toc_titles):
                    continue
                if hit:
                    found = pno + 1
                    break
            if found:
                break
        if found:
            result[title] = str(found)
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--spec", type=Path, help="JSON document spec")
    ap.add_argument("--out", type=Path, help="Output PDF path")
    ap.add_argument("--workdir", type=Path, help="Work folder for assets/HTML/QA")
    ap.add_argument("--html", type=Path, help="Use a custom HTML file instead of a spec")
    ap.add_argument("--render-only", action="store_true")
    ap.add_argument("--pdf", type=Path, help="PDF to render with --render-only")
    ap.add_argument("--chromium", default=chromium_bin() if shutil.which("chromium") or shutil.which("chromium-browser") else "chromium")
    args = ap.parse_args()

    if args.render_only:
        if not args.pdf or not args.workdir:
            ap.error("--render-only needs --pdf and --workdir")
        report = render_qa(args.pdf, args.workdir)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    if not args.workdir or not args.out:
        ap.error("--workdir and --out are required")
    workdir = args.workdir.resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    out = args.out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    cache: dict = {}
    if args.html:
        html_path = args.html.resolve()
        spec = {"title": html_path.stem}
    else:
        if not args.spec:
            ap.error("--spec is required unless --html is given")
        spec_path = args.spec.resolve()
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        draft_html = workdir / "document.draft.html"
        draft_html.write_text(build_html(spec, workdir, spec_path.parent, cache), encoding="utf-8")
        draft_pdf = workdir / "document.draft.pdf"
        print_pdf(draft_html, draft_pdf, args.chromium)
        toc_pages = find_toc_pages(spec, draft_pdf)
        html_text = build_html(spec, workdir, spec_path.parent, cache, toc_pages)
        html_path = workdir / "document.html"
        html_path.write_text(html_text, encoding="utf-8")

    print_pdf(html_path, out, args.chromium)
    report = render_qa(out, workdir)
    if not report.get("rendered"):
        report["pages"] = pdf_page_count(out)
        report["dom_qa"] = dom_qa(html_path, args.chromium)
        bad = [x for x in (report.get("dom_qa", {}).get("images", []) or []) if not x.get("ok")]
        report["warnings"] = ([f"Page count: {report['pages']}"] + ([f"Broken images: {len(bad)}"] if bad else []))
    report.update({
        "pdf": str(out),
        "html": str(html_path),
        "assets_cached": len(cache),
        "chromium": args.chromium,
    })
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
