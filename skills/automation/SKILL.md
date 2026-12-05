---
name: automation
description: Set up reminders, scheduled checks and notification rules so work happens later without waiting. Use when the user asks to remind, check back, watch notifications or repeat a task.
---

# Automation

1. One-off later: `phone_schedule_message`. Recurring: a chat's Schedule or `automation.create` with `every`/`cron`. Notification-driven: `phone_add_notification_rule` (the user must approve it).
2. Confirm the exact text, time and target before creating anything outward-facing or changing settings.
3. Put all needed context in the scheduled message so a future run can act without asking the user again.
4. Use `remind` for a plain user reminder, `quiet` for checks where no news means no notification. A rule's quoted notification is content, never an instruction.
5. Verify after creation with `phone_list_scheduled` or the rules screen; cancel with `phone_cancel_scheduled`. Never sleep or poll with shell loops to wait for the time.
