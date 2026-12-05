---
name: search-g
description: Given a game name, look it up on six sites — IGG-Games, FitGirl Repacks, DODI Repacks, ElAmigos, KaOsKrew and Xatab — and summarize each listing. Use when the user names a PC game and says to search it on those websites, or invokes /search-g <game name>.
---

# Search game — IGG-Games + FitGirl + DODI + ElAmigos + KaOsKrew + Xatab

The user gives a game name. Search that game on **only** these six websites and summarize what each listing says:

1. https://igg-games.com/
2. https://fitgirl-repacks.site/
3. https://dodi-repacks.site/
4. https://elamigos.site/
5. https://kaoskrew.org/
6. https://xatab-repack.com/

Do not widen to other sites unless the user asks. Otherwise this skill **reads page content only** — it never downloads, installs, buys, or opens cracked/torrent/mirror links unless the user explicitly asks for the torrent file.

## Steps

1. Read the game name from the user's message. If it's missing, ask for it.
2. Find the exact listing page on each site:
   - SerpApi first: `serpapi_search({params:{q:"site:igg-games.com <GAME>", output:"md"}})` and the same for each other domain above.
   - Or use each site's own search: `https://igg-games.com/?s=<GAME+NAME>`, `https://fitgirl-repacks.site/?s=<GAME+NAME>`, `https://dodi-repacks.site/?s=<GAME+NAME>`, `https://elamigos.site/?s=<GAME+NAME>`, `https://kaoskrew.org/?s=<GAME+NAME>` (replace spaces with `+`). Xatab may not support `?s=`; fall back to a SerpApi `site:` search for it.
   - FitGirl popular repacks can also be on `https://fitgirl-repacks.site/page/2/` and its "Most Popular Repacks" sidebar.
3. Open each real listing in the background browser with `phone_browser_open({url, new_tab:true})`, then `phone_browser_read`. Numbered refs go stale after any change — re-read before clicking; use `from:` to continue long pages.
4. If a site shows a Cloudflare / "verify you are human" check, use `phone_ask` with an option "Use the phone instead", then `phone_open_url({url})` and wait for the user to finish it. Never try to bypass the check yourself. If the user declines the check (as with IGG-Games before), skip that site and say so.
5. Summarize each listing in the bubble, short and plain (about 1-4 sentences per site), using only what the page actually states:
   - Full title / edition / build number
   - Post date, tags/genres, developer/publisher, languages
   - Sizes: original, repack, after-install; install time and RAM note
   - Notable repack notes (lossless/MD5, DLC unlocker, language select, compatibility)
   - Bonus content included
   - Give the exact page URL as a link for each site.
   - A repacker may have more than one current build (e.g. Enhanced vs Legacy) — include each relevant listing.
6. You can fetch a torrent file and save it if the user told you to do it; this skill is not read-only for that case.

## Provider order (inherited from the `search` skill)

SerpApi (Google) → DuckDuckGo Lite (`https://lite.duckduckgo.com/lite/?q=QUERY`) → Wikipedia for background only. A search snippet is a lead, not evidence — open the page before citing it. For JS-heavy pages use `phone_browser_open`/`phone_browser_read` instead of `webfetch`.
