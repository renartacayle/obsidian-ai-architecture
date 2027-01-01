---
id: guides-domain-map
type: domain-map
domain: guides
status: active
summary: Operational runbooks and step-by-step guides for daily inbox capture, AI-assisted distillation, and automated vault health checks.
updated: '2027-01-01'
depends_on:
- 30_GUIDES/daily-ai-workflow.md
used_by:
- Dashboard MOC.md
tags:
- guides
- domain-map
---

# Guides — Domain Map (`How It Works`)

Actionable SOPs and runbooks for maintaining the vault with minimal manual friction.

## 1. End-to-End Maintenance Flow

```text
Capture in 90_INBOX/ or tag chat `promote`
        ↓
Refresh Queue (`distill_queue.py list`)
        ↓
Generate Context Packet (`distill_queue.py bundle`)
        ↓
Write/Update Layer-1 Note → Mark Done (`distill_queue.py mark-done`)
        ↓
Validate 5 Gates (`validate_and_index.py --rebuild`) → Weekly Timer Auto-Commit
```

## 2. Domain Component Index (Auto-Generated)

<!-- AUTO_INDEX_START -->
#### Active Notes (1)

| Component | Type | Summary | `depends_on` | `updated` |
| :--- | :---: | :--- | :--- | :---: |
| [[30_GUIDES/daily-ai-workflow\|daily-ai-workflow]] | `guide` | Step-by-step operational workflow for capturing raw ideas, distilling them into canonical Layer-1 notes via AI, retiring stale docs, and running weekly validation. | `00_MAP`, `progressive-disclosure-spec` | `2027-01-01` |
<!-- AUTO_INDEX_END -->

## 3. Cross-Vault Navigation
- *indexed on landing dashboard*: [[Dashboard MOC|Dashboard MOC]]
