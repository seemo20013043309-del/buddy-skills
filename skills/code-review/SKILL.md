---
name: code-review
description: Inspect, review and change code safely: read before editing, preserve working systems, verify after changes. Use for coding, debugging, refactoring and app builds.
---

# Code review and safe changes

1. Inspect existing files and configuration before modifying anything. Use read/grep; follow the structure and naming already in place.
2. Treat unfamiliar code as the user's work: prefer targeted edits, never overwrite or delete casually.
3. State a short plan, then make the smallest change that solves the problem. Preserve working systems; avoid unnecessary reinstalls or dependency changes.
4. Verify after every change: read the file back, run the build or tests if available, and check error output. Fix what failed before reporting.
5. Never claim success without verification. Keep secrets, one-time codes and payment details out of code and logs.
6. For Android apps, follow `AGENTS.md` and the `android-app` skill in the workspace.
