---
name: pdf
description: Create visually stunning, professional PDFs with research, licensed images, charts, Arabic/RTL support, and visual QA. Use when the user asks for a PDF, report, guide, magazine, portfolio, brochure, ebook, or any designed document.
---

# PDF — professional document publishing

Turn a topic into a polished, publication-quality PDF. Research first, design deliberately, use only relevant licensed visuals, and verify every page before delivery.

## Workflow

1. **Understand the request.** Confirm only what is essential: topic, language (`ar` or `en`), audience/purpose, approximate length, and output name. If enough is given, decide the rest yourself and proceed.
2. **Research the topic.** Use the `research` skill (all four providers) or `search` skill for faster lookups. Cross-check facts with independent/official sources. Record source URLs, dates and any uncertainty. Never invent facts or citations.
3. **Find visuals.** Search for images that genuinely explain or illustrate the content:
   - Prefer Wikimedia Commons, official sites, public-domain collections, or clearly licensed Unsplash/Pexels images.
   - Use `scripts/fetch_images.py` for Commons searches; it downloads the file and extracts author/license/source.
   - Inspect thumbnails before use: reject irrelevant, low-resolution, watermarked or misleading images.
   - Use diagrams/charts for data and abstract ideas; use photographs for real places/people/objects.
   - Record a credit for every external image and a source line for every chart/table.
4. **Plan the document.** Choose a clear narrative: cover → summary/TOC → sections with headings → visual evidence → conclusion/recommendations → references → image credits. For short documents, skip the TOC and divider pages.
5. **Design the visual identity.** Pick one palette (accent + accent-2), one type system, consistent margins, and a repeating header/footer with page numbers. Every page must breathe: short paragraphs, generous whitespace, balanced image/text ratio.
6. **Build the PDF.** Write a JSON spec (schema below) and run `scripts/build_pdf.py`. The script generates HTML/CSS, downloads images, creates SVG charts, prints via headless Chromium, and optionally renders every page for QA.
7. **QA — mandatory.** Render every page to PNG. Inspect all pages visually (use `read` on the PNGs or a contact sheet). Check: Arabic shaping/direction, clipped text, overflow, missing/broken images, stretched images, chart labels, captions, TOC links, page numbers, empty pages, and references. Fix, rebuild, and re-inspect the final version.
8. **Deliver.** Send the final PDF path, a one-line description, and mention credits/sources are included. Save to the phone's Downloads with `phone_save_to_downloads` when the user asks for it there.

## Design rules

- A4 portrait by default; 16–18 mm margins; 11–12 pt body; strong typographic hierarchy (kicker, h1, h2, lead, body, caption).
- Cover: full-bleed or half-page image with a dark/light gradient, large title, short subtitle, date/author line. Never place text over a busy area without a contrast overlay.
- Use section dividers only for long documents; use small kickers and rules for short ones.
- Images: high resolution (prefer ≥1200 px on the long edge), correct aspect ratio via `object-fit: cover`, captions, and credit lines. Never stretch or randomly place images.
- Charts: clean SVG with labeled axes/values, accessible colors, source note. Use bar/line/donut only when they clarify the data.
- Tables: header row, zebra stripes, aligned numbers, caption and source.
- Arabic: `lang="ar" dir="rtl"`, Noto Naskh Arabic, `text-align: right`; wrap URLs/numbers in `<bdi>` where needed. Mixed English should stay LTR inside `<bdi>`/`<span dir="ltr">`.
- Keep links clickable in the PDF. Avoid walls of text, excessive decoration, and inconsistent spacing.

## Technical implementation

Core path is **HTML/CSS → Chromium headless → PDF** because it handles Arabic shaping and RTL better than ReportLab and produces embedded-font, vector PDFs. Python stdlib is enough to build. Optional extras improve QA:

```sh
python3 -m venv /tmp/opencode/pdfvenv
/tmp/opencode/pdfvenv/bin/pip install pypdf pillow pymupdf
```

`pypdf` is lightweight and enables text checks and TOC page numbers. `pymupdf` adds PNG rendering of every page (recommended). Pillow builds a contact sheet. If a visual-inspection tool that can read images is available, inspect the rendered PNGs/contact sheet; otherwise run the DOM/image/text QA and say plainly that visual inspection was not available. The scripts auto-detect these packages and still work without them. Chromium is invoked directly:

```sh
chromium --headless=new --no-sandbox --disable-gpu --no-pdf-header-footer \
  --print-to-pdf=OUTPUT.pdf --virtual-time-budget=10000 file:///path/document.html
```

## Scripts

- `scripts/build_pdf.py` — build a PDF from a JSON spec, download/cache images, generate charts, print with Chromium, render PNGs, and emit a QA report.
- `scripts/fetch_images.py` — search Wikimedia Commons, download candidate images and write a credit manifest. Always inspect the results before using them.

Run from any directory:

```sh
SKILL=/root/.agents/skills/pdf
python3 $SKILL/scripts/fetch_images.py --query "Ajlun Jordan castle" --limit 6 \
  --out-dir /root/.buddy/work/myreport/assets --manifest /root/.buddy/work/myreport/images.json

python3 $SKILL/scripts/build_pdf.py --spec /root/.buddy/work/myreport/spec.json \
  --out /root/.buddy/work/myreport/report.pdf \
  --workdir /root/.buddy/work/myreport
```

Add `--html path/to/custom.html` to print an already crafted HTML file instead of a spec. Add `--render-only --pdf path/to/file.pdf --workdir ...` to re-render QA images.

## Spec schema

```json
{
  "title": "Doc title",
  "subtitle": "Short subtitle",
  "language": "ar",
  "direction": "rtl",
  "author": "Name or team",
  "date": "November 2026",
  "theme": {"accent": "#16697a", "accent2": "#f4a261", "ink": "#17202a", "muted": "#64748b"},
  "cover_image": "https://.../photo.jpg",
  "sections": [
    {"type": "toc", "title": "المحتويات"},
    {"type": "divider", "title": "الفصل الأول", "kicker": "01"},
    {
      "type": "section",
      "id": "overview",
      "title": "نظرة عامة",
      "kicker": "01",
      "lead": "One-sentence summary.",
      "blocks": [
        {"type": "paragraph", "text": "..."},
        {"type": "bullets", "items": ["...", "..."]},
        {"type": "callout", "title": "ملاحظة", "text": "..."},
        {"type": "stats", "items": [{"value": "5,865", "label": "population"}]},
        {"type": "image", "file": "assets/photo.jpg", "caption": "...", "credit": "...", "source": "..."},
        {"type": "table", "caption": "...", "headers": ["A", "B"], "rows": [["x", "y"]], "source": "..."},
        {"type": "chart", "kind": "bar", "title": "...", "labels": ["A", "B"], "values": [3, 5], "caption": "...", "source": "..."},
        {"type": "quote", "text": "...", "attribution": "..."}
      ]
    }
  ],
  "references": [
    {"title": "...", "url": "https://...", "publisher": "...", "date": "..."}
  ],
  "image_credits": [
    {"title": "...", "author": "...", "license": "CC BY-SA 4.0", "url": "https://..."}
  ]
}
```

Block types supported: `paragraph`, `lead`, `bullets`, `numbered`, `quote`, `callout`, `stats`, `image`, `table`, `chart` (`bar`, `line`, `donut`), `pagebreak`.

## QA checklist

- [ ] Research claims checked against at least two independent sources where possible.
- [ ] Every image relevant, licensed, credited, high-resolution and not distorted.
- [ ] Every page rendered to PNG and visually inspected; contact sheet reviewed.
- [ ] No clipped text, overflow, empty pages, broken images or ugly page breaks.
- [ ] Arabic text renders correctly oriented and shaped; Latin/numbers readable.
- [ ] TOC, headings, captions, source notes, page numbers and links work.
- [ ] Final PDF re-rendered and re-inspected after fixes.
