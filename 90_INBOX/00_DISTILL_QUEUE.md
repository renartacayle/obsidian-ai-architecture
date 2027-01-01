---
id: distill-queue-index
type: inbox
domain: meta
status: active
summary: Auto-generated queue of 90_INBOX notes and promote-tagged chats awaiting distillation into Layer 1.
updated: '2027-01-01'
tags:
- inbox
- distill-queue
---

# Distillation Queue (`90_INBOX` & Promoted Chats → Layer 1)

- **Updated:** `2027-01-01`
- **Queued Total:** `0` (`inbox`: `0`, `promoted-chat`: `0`)

## Workflow
1. Generate a token-budgeted context packet: `python3 _tools/distill_queue.py bundle --domain <domain>`
2. Create or update canonical Layer-1 notes using templates from `80_TEMPLATES/`.
3. Archive processed items: `python3 _tools/distill_queue.py mark-done <source_rel_path> --into <canonical_rel_path>`

## Queued Items

*(Queue empty — no unprocessed notes in `90_INBOX/` or `promote`-tagged chats in `95_RAW_CONVERSATIONS/`.)*
