---
name: files-downloads
description: Manage files across Buddy Linux workspace, incoming files, and Android Downloads. Use when the user asks to find, move, rename, unzip, organize, share, or save files to the phone.
---

# Files & Downloads — clean, safe file handling

Use this skill for file chores between Buddy’s Linux workspace and Android Downloads. Optimize for **correct paths, no data loss, no blind overwrites**.

## Key locations
- Workdir: `/root/.buddy/work` (project files). [VERIFIED]
- Incoming user files for Linux tools: `/root/.buddy/sessions/<session>/incoming` (check message for exact path). [VERIFIED]
- Android Downloads bridge: `phone_save_to_downloads` copies to `Downloads/Buddy`. [VERIFIED]
- Temp: prefer `/tmp/opencode` for scratch. [VERIFIED env]

## Golden rules
- Inspect before acting: `ls`, `find`, `file`, `du -h`, `sha256sum` as needed. [LIKELY]
- **Never overwrite silently**. If destination exists, pick a new name or ask. [LIKELY]
- Confirm before delete, bulk move/rename, or anything destructive/outward-facing sharing. [VERIFIED for outward-facing; caution for destructive]
- For archives: `unzip` and `tar` installed; `7z` needs `apk add 7zip`. [VERIFIED]
- Large files: avoid unnecessary copies; report size. [LIKELY]

## Common workflows

### 1) Find a file
- Get clues (name/ext/date/size). Run `find /root/.buddy/work /root/.buddy/sessions -iname '*pattern*' -maxdepth 6 -type f` or narrower. [LIKELY]
- Return exact path(s), size, modified time. If many hits, show top relevant few and ask which one.

### 2) Save to phone Downloads
- Verify source exists and is in allowed area (`/root/.buddy/work` or session files). 
- `phone_save_to_downloads({path, name?})`. [VERIFIED]
- Report saved name/location: `Downloads/Buddy/...`.

### 3) Bring/inspect incoming file
- Use exact incoming path from message. Do not guess session dirs. [VERIFIED]
- Inspect type/size; copy into workdir if user wants to work on it: `cp -n` or unique name.

### 4) Extract archive
- Detect type: `file <archive>`. 
- Make target dir: `/root/.buddy/work/<project>/` or `/tmp/opencode/<name>/`.
- Extract: `unzip -n` / `tar -xf` / `7z x -aos` (install 7zip first if needed). [VERIFIED]
- List key contents after extraction; report destination.

### 5) Rename/organize
- Propose naming scheme if helpful; execute with non-overwriting moves (`mv -n`) or explicit confirmed overwrite.
- For bulk ops, show planned changes count/pattern first; get confirmation if risky.

### 6) Share to another app
- Ensure file is in workdir/session files; use `phone_share({path, text?, title?})`. [VERIFIED]
- Sharing is outward-facing in effect (user picks app) but tool opens sheet; still be clear and get intent.

## Verification
- After copy/move/extract, verify with `ls -lh`, count files, or checksum for critical transfers. [LIKELY]
- End with one-line status: `DONE`/`UNTESTED`/`NEEDS INPUT` when appropriate for big jobs.

## Output
Short: what moved/where, exact paths, size/count, any overwrite avoided, next action if blocked.