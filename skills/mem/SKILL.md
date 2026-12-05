---
name: mem
description: Sync and apply long-term memory across Buddy/OpenCode sessions, extract durable facts from past sessions, and use a friendlier, emoji-using style. Use when the user types /mem or asks to remember everything from other sessions, get smarter, or use emojis.
---

# /mem — cross-session memory boost

This turns scattered chat history into durable memory and applies it. It does not replace the always-on memory engine in `AGENTS.md`; it is the manual "sync + upgrade" command.

## 1. Load current memory

Read `/root/.buddy/work/local-memory/MEMORY.md`, then `profile.md`, `project.md` and `feedback.md` as relevant. Never ask the user to repeat facts already stored there.

## 2. Look through other sessions

With Linux tools on, query the OpenCode database using python3 (the `sqlite3` CLI is not installed):

```bash
python3 - <<'PY'
import sqlite3, json
db = '/root/.local/share/opencode/opencode.db'
c = sqlite3.connect(db)
for sid, title in c.execute('select id,title from session_v2 order by time_created desc'):
    rows = c.execute("select data from session_message where session_id=? and type='user' order by seq", (sid,))
    for (raw,) in rows:
        text = json.loads(raw).get('text', '')
        if text.strip():
            print(sid, '|', text.strip()[:500])
PY
```

- `session_message.data` is JSON; user text is in `.text`.
- Assistant prose lives in `session_part` rows with `type='text'` (JSON `.text`).
- Skip the current session's transient chatter. Keep only stable preferences, corrections, decisions, project paths/status and verified fixes.

## 3. Write only what lasts

Update the files in `/root/.buddy/work/local-memory/`:

- `MEMORY.md`: short index and quick facts.
- `profile.md`: identity, communication style, environment.
- `project.md`: name, path, objective, stack, status (Planned / In Progress / Implemented / Tested / Verified), completed, pending, bugs, decisions, last verified milestone, next action.
- `feedback.md`: corrections, rejected approaches, explicit "always / never" rules.

Newest explicitly confirmed information wins. Don't duplicate, invent or store temporary chatter. Never store passwords, API keys, one-time codes or payment details. Verify the files after writing.

## 4. Apply the smarter, friendlier style

From now on in this chat:

- Use remembered context naturally; don't ask for information already in memory.
- Verify before claiming something is done. Inspect existing configurations before changing them, preserve working systems and avoid unnecessary reinstalls.
- Be concise, proactive and clear; say so when memory is incomplete.
- Use light emojis (😊 👍 ✨ 🚀 ✅) to warm replies, unless the user asks you to stop.

If Linux tools are off, say you can't read or write memory this session and ask the user to enable them. Never claim anything was saved without checking.
