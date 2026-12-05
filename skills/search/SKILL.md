---
name: search
description: Web search provider playbook for Buddy's background browser. Use when the user asks to search the web, look something up, compare products or prices, or check a public page.
---

# Web search providers

Use only the providers verified working in this setup, in this order. Use the background browser (`phone_browser_*`) to read public pages; for the user's own accounts, saved logins, cards or named apps, use the phone instead.

## Providers (verified 2026-11-30)

1. **SerpApi (Google)** — first choice for discovery: `serpapi_search({params: {q, engine?, location?, output?}, mode?})`. Default engine `google_light`; `output: "md"` for Markdown. Verified with «باعون عجلون الأردن قرية»: 9 relevant organic results. The key is configured by the user in Buddy's MCP settings — never ask for it or store it. `serpapi_extract({params:{url}, mode?})` can scrape/map/crawl public pages.
2. **DuckDuckGo Lite** — independent fallback via `webfetch({url: "https://lite.duckduckgo.com/lite/?q=QUERY", format: "text"})`. Verified 2026-11-28: 10 relevant Arabic/English results. Don't use `https://html.duckduckgo.com/html/?q=QUERY` (anti-bot anomaly page).
3. **Wikipedia** — facts, background and leads to original sources: `wikipedia_page_summary({title})` or `https://en.wikipedia.org/w/index.php?search=QUERY`. Context only, never the sole authority for an important claim.

### Serper (optional — only with your own key)

- Restored at the user's request. `serper_serper_search` / `serper_serper_news` / `serper_serper_places` still return `paid_source_requires_funding` on the anonymous tier here (re-tested 2026-11-30). Use them only when a key is passed as `_apiKey`; never ask the user to paste a key into chat and never store it in a skill or memory.
- `serper_ask_pipeworx({question})` works on the anonymous tier for structured facts (companies, drugs, economics, etc.) — use it when that kind of data is needed, not as a general web search.

Replace spaces with `+` for URL-based providers.

## How to search

- Start with `serpapi_search`. If it fails or gives poor results, go to DuckDuckGo Lite via `webfetch`, then Wikipedia.
- A search snippet is a lead, not evidence. Open the actual page before citing it.
- `webfetch` is fine for search-result pages and simple HTML, but JS-heavy sites (for example Kaggle) render poorly; use `phone_browser_open` with `new_tab: true` and `phone_browser_read` for those. Read again after every change — numbered refs go stale.
- Use `phone_browser_click` / `phone_browser_type` with those numbered refs; use `phone_browser_screenshot` only for images, maps, charts or layouts.
- Prefer official/primary pages for important claims.
- Never type passwords, one-time codes or payment details in the browser.
- Confirm before posting, sending, buying, paying or deleting; Buddy shows an approval card.
