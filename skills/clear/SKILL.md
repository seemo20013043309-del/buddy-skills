---
name: clear
description: Wipe all OpenCode session history and Buddy local memory, keeping work files and skills. Use when the user types /clear or says to clear all sessions, history or previous data.
---

# /clear — wipe sessions and local memory

Irreversible. The scope is fixed: **session history + local memory only**. Work files, skills, tips, MCP settings and backups are NOT touched.

## Exact targets

- `/root/.local/share/opencode/opencode.db` and its `opencode.db-wal` / `opencode.db-shm` sidecars — every OpenCode session, including the current chat.
- `/root/.buddy/work/local-memory/*.md` — `MEMORY.md`, `profile.md`, `project.md`, `feedback.md`, `compact.md`.

## Procedure

1. Say plainly that this deletes **all** sessions and saved memory and cannot be undone. If the user says "everything", remind them this skill deliberately leaves work files and skills in place so it can be used again.
2. Call `phone_confirm` with the exact action, naming both paths above. Continue only on APPROVED. On CHANGES REQUESTED, make exactly those changes and confirm again. On DENIED, stop.
3. Delete with the shell:
   `rm -f /root/.local/share/opencode/opencode.db /root/.local/share/opencode/opencode.db-wal /root/.local/share/opencode/opencode.db-shm /root/.buddy/work/local-memory/*.md`
   Keep the `local-memory/` directory itself so future sessions can write into it.
4. Verify with `ls -la` on both locations. Never claim success unless the files are actually gone.
5. Tell the user to force-stop and reopen Buddy/OpenCode for a clean state: the running process may still hold the old database until it exits, and a fresh one is created on restart.
6. Reply in the user's language, short and plain.

## Never

- No `rm -rf` on `/root/.buddy/work`, `~/.agents/skills`, `/root/.claude/skills` or `/root/.buddy/tips`.
- Don't delete work projects, reports, PDFs, backups, MCP config or skill files — `/clear` itself must survive.
- Don't skip the approval step, and don't say it worked without checking.
