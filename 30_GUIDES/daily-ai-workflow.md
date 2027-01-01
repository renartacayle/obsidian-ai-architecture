---
id: daily-ai-workflow-guide
type: guide
domain: guides
status: active
summary: Step-by-step operational workflow for capturing raw ideas, distilling them into canonical Layer-1 notes via AI, retiring stale docs, and running weekly validation.
updated: '2027-01-01'
depends_on:
- 30_GUIDES/00_MAP.md
- 20_KNOWLEDGE/progressive-disclosure-spec.md
used_by: []
tags:
- guides
- workflow
- automation
---

# Daily AI Distillation & Maintenance Workflow

## 1. Capture Without Friction
- Create new rough notes directly in `90_INBOX/` (configured as default in `.obsidian/app.json`).
- When an AI chat inside `95_RAW_CONVERSATIONS/` contains durable findings, add `promote` to its YAML `tags` list.

## 2. Distill into Layer 1
1. Build the queue:
   `python3 _tools/distill_queue.py list`
2. Export a token-budgeted context packet containing only `00_SYSTEM_MAP.md`, target domain frontmatter summaries, and queued items:
   `python3 _tools/distill_queue.py bundle --domain projects --max-chars 24000`
3. Update or create canonical notes in Layer 1 using templates from `80_TEMPLATES/`. If new knowledge replaces an old note, mark the old note `status: superseded` with `superseded_by: <new_path>`.
4. Archive the processed source item:
   `python3 _tools/distill_queue.py mark-done 90_INBOX/<file>.md --into 10_PROJECTS/<domain>/<note>.md`

## 3. Validate & Automate
- Rebuild auto-index tables and verify all 5 hard gates:
  `python3 _tools/validate_and_index.py --rebuild && python3 _tools/validate_and_index.py`
- Schedule `_tools/weekly_maintenance.sh` using the example systemd units in `_tools/systemd/` to keep sync, queue, validation, and Git snapshots healthy automatically.

## 4. Typed Relationships
- *routed by*: [[30_GUIDES/00_MAP|Guides Domain Map]]
- *implements principles from*: [[20_KNOWLEDGE/progressive-disclosure-spec|Progressive Disclosure Specification]]
