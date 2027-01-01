---
id: knowledge-domain-map
type: domain-map
domain: knowledge
status: active
summary: Core architectural standards and principles explaining how progressive disclosure, typed links, and frontmatter contracts maximize LLM reasoning accuracy.
updated: '2027-01-01'
depends_on:
- 20_KNOWLEDGE/progressive-disclosure-spec.md
used_by:
- Dashboard MOC.md
tags:
- knowledge
- domain-map
---

# Knowledge — Domain Map (`How It Works`)

Canonical repository for reusable technical principles, design specs, and domain knowledge.

## 1. End-to-End Flow (`Raw Capture → Verified Spec`)

```text
Unstructured Idea / Research Note (90_INBOX/)
        ↓
Distillation Bundle (distill_queue.py bundle)
        ↓
Canonical Spec with Frontmatter & Typed Links (20_KNOWLEDGE/)
        ↓
Health Gate Check (validate_and_index.py)
```

## 2. Hard Invariants
- One cohesive reasoning unit per note (~100–300 lines; split notes exceeding 400 lines).
- Every claim about a live system must carry a verifiable `source_of_truth`.

## 3. Domain Component Index (Auto-Generated)

<!-- AUTO_INDEX_START -->
#### Active Notes (1)

| Component | Type | Summary | `depends_on` | `updated` |
| :--- | :---: | :--- | :--- | :---: |
| [[20_KNOWLEDGE/progressive-disclosure-spec\|progressive-disclosure-spec]] | `spec` | Technical rationale explaining why directed text flow maps with YAML frontmatter and source pointers outperform raw context dumps and visual mind maps for LLMs. | `00_MAP` | `2027-01-01` |
<!-- AUTO_INDEX_END -->

## 4. Cross-Vault Navigation
- *indexed on landing dashboard*: [[Dashboard MOC|Dashboard MOC]]
