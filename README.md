# buddy-skills

Buddy's complete shared skill library (19 skills) — the same playbooks mounted
for every Buddy agent at `/root/.agents/skills/` and for the coding agents at
`~/.claude/skills/` and `~/.config/opencode/skill/`.

## Highlight: REA pipeline

- **skills/rea** — full APK reverse-engineering + rebrand pipeline: decode,
  string rebrand, new package id, logo (user's image or designed via potrace),
  theme engine, launch toast, aapt2 build, sign, install, verify. Handles
  XAPK/APKS/APKM split archives (base.apk pipeline, re-sign all splits,
  pm-session install, obb path rule).
- **skills/rea_big** — the same pipeline for APKs of ANY size: pulls the file
  from phone storage over localhost (sha256-verified, stall detection), works
  on XAPK/APKS/APKM too, installs and verifies on device.
  Templates: `upload_server.py`, `acquire.sh`, `Branding.smali`.

## All skills

app-recipes, arabic-style, automation, clear, code-review, compact, doit,
download_rom, files-downloads, force-do, mem, pdf, phone-triage, rea, rea_big,
research, search, search-g, summarize
