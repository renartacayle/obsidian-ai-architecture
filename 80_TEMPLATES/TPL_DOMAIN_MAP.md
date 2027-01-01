---
id: "<domain>-map"
type: domain-map
domain: "<projects|knowledge|guides>"
status: active
summary: "1-2 sentence summary (<=220 chars) describing the domain flow and scope."
updated: "{{date:YYYY-MM-DD}}"
source_of_truth: "./path/to/source"
depends_on: []
used_by:
  - "Dashboard MOC.md"
tags:
  - domain-map
---

# {{title}} — Domain Map (`How It Works`)

## 1. End-to-End Flow (`Source → Sink`)

```text
Input / Trigger
    ↓
Validation / Gate
    ↓
Core Process
    ↓
State / Output / Side Effects
```

## 2. Hard Invariants
- Rule 1 that must never be violated.
- Ownership of `source_of_truth`.

## 3. Domain Component Index (Auto-Generated)

<!-- AUTO_INDEX_START -->
<!-- AUTO_INDEX_END -->

## 4. Cross-Vault Navigation
- *indexed on landing dashboard*: [[Dashboard MOC|Dashboard MOC]]
