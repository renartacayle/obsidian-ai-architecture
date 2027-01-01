---
id: progressive-disclosure-spec
type: spec
domain: knowledge
status: active
summary: Technical rationale explaining why directed text flow maps with YAML frontmatter and source pointers outperform raw context dumps and visual mind maps for LLMs.
updated: '2027-01-01'
depends_on:
- 20_KNOWLEDGE/00_MAP.md
used_by:
- 30_GUIDES/daily-ai-workflow.md
tags:
- knowledge
- llm-context
- architecture
---

# Progressive Disclosure Specification for AI Context

## 1. Core Mechanism
Transformer-based LLMs suffer from attention dilution and *lost-in-the-middle* degradation when fed massive raw dumps. Separating **navigation** (Layer 0) from **detail execution** (Layer 1) preserves signal-to-noise ratio while keeping exact source fidelity.

## 2. Format Comparison

| Format | Strengths | Weaknesses for AI |
| :--- | :--- | :--- |
| **Raw Full Dump** | Lossless, zero summary drift | High noise, context rot, elevated token cost |
| **Visual Mind Map (Image)** | Fast human spatial scanning | High vision token cost, unreadable arrows, not grep-able |
| **Nested Text Tree** | Compact taxonomy | Captures only `parent → child`; hides cross-links and cycles |
| **Directed Flow Map + YAML Index** | High SNR, captures `Source → Sink`, lazy-loads exact ground truth | Requires freshness discipline (`status: superseded` + validator) |

## 3. Five Required Elements of an AI-Ready Map
1. **End-to-End Flow**: Transform sequences (`Trigger → Gate → Process → State → Sink`).
2. **Directed Dependencies**: Explicit `depends_on` / `used_by` edges and typed links.
3. **Exact Pointers**: Vault-relative paths and `source_of_truth` links.
4. **Hard Invariants**: Non-negotiable rules and edge cases most often lost in summaries.
5. **Freshness Guards**: Strict `status` enum preventing stale docs from acting as poisoned priors.

## 4. Typed Relationships
- *routed by*: [[20_KNOWLEDGE/00_MAP|Knowledge Domain Map]]
- *applied operationally in*: [[30_GUIDES/daily-ai-workflow|Daily AI Workflow Guide]]
