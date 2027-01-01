---
id: system-map-root
type: system-map
domain: meta
status: active
summary: Primary AI entry point for the 3-layer progressive disclosure vault, listing active domains, strict Layer-2 isolation rules, and source-of-truth invariants.
updated: '2027-01-01'
depends_on: []
used_by: []
tags:
- meta
- system-map
- ai-router
---

# 00 — System Map (AI Router & Progressive Disclosure Index)

This file is the **single entry point for AI assistants** reading this vault. Keep it lean (≤250 lines). Never overwrite it from automated log-sync scripts.

---

## 1. AI Reading Protocol (3-Layer Progressive Disclosure)

```text
[1] Read 00_SYSTEM_MAP.md (domain routing + isolation boundaries)
        ↓
[2] Open only the target domain's 00_MAP.md (end-to-end flow + active component table)
        ↓
[3] Scan YAML frontmatter of candidate notes → load full body only for relevant status: active files
        ↓
[4] Verify implementation claims against `source_of_truth` before making changes
```

---

## 2. Active Domain Maps (Auto-Generated)

<!-- AUTO_SYSTEM_MAP_START -->
| Domain Map | Domain | Active | Archived/Superseded | `source_of_truth` | `updated` |
| :--- | :---: | :---: | :---: | :--- | :---: |
| [[10_PROJECTS/example-service/00_MAP\|10_PROJECTS/example-service]] | `projects` | 2 | 1 | `./services/example-api` | `2027-01-01` |
| [[20_KNOWLEDGE/00_MAP\|20_KNOWLEDGE]] | `knowledge` | 1 | 0 | — | `2027-01-01` |
| [[30_GUIDES/00_MAP\|30_GUIDES]] | `guides` | 1 | 0 | — | `2027-01-01` |
<!-- AUTO_SYSTEM_MAP_END -->

---

## 3. Layer Isolation Rules

| Path | Layer | Default AI Access? | Purpose |
| :--- | :---: | :---: | :--- |
| `00_SYSTEM_MAP.md` | Layer 0 | **Yes (First)** | Lean machine-friendly router |
| `Dashboard MOC.md` | Layer 0 | Optional | Human landing index with auto-rebuilt domain table |
| `10_PROJECTS/` | Layer 1 | **Yes (Lazy-Load)** | Canonical project maps, architectures, audits, and superseded specs |
| `20_KNOWLEDGE/` | Layer 1 | **Yes (Lazy-Load)** | Core concepts, specifications, and architectural standards |
| `30_GUIDES/` | Layer 1 | **Yes (Lazy-Load)** | Operational runbooks and workflow guides |
| `80_TEMPLATES/` | Utility | No | Standardized Obsidian note templates |
| `90_INBOX/` | Layer 2 | No* | Unprocessed human capture & `00_DISTILL_QUEUE.md` |
| `95_RAW_CONVERSATIONS/` | Layer 2 | No* | Filtered, size-capped chat transcripts (`<150 KB`) |
| `99_ARCHIVE/` | Layer 2 | No* | Distilled inbox items and retired notes |
| `_tools/` | Infra | No | Deterministic indexing, validation, distillation, and sync scripts |

*\*Read Layer 2 only on explicit user request or during an Inbox → Canonical distillation pass.*

---

## 4. Vault Invariants

1. **Anti-Poisoned Prior**: Treat only `status: active` notes as current truth. Every `status: superseded` note must declare `superseded_by` pointing to an existing replacement.
2. **Dual-Source Guard**: When a note specifies `source_of_truth`, treat live code/config on disk as authoritative whenever drift occurs.
3. **Zero-Token Validation**: Run `python3 _tools/validate_and_index.py --rebuild && python3 _tools/validate_and_index.py` before committing structural edits.
