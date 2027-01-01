---
id: example-service-map
type: domain-map
domain: projects
status: active
summary: Reference domain map demonstrating directed end-to-end flow, hard invariants, typed links, active architecture/audit notes, and superseded legacy isolation.
updated: '2027-01-01'
source_of_truth: ./services/example-api
depends_on:
- 10_PROJECTS/example-service/architecture/request-pipeline.md
- 10_PROJECTS/example-service/audits/latency-postmortem-example.md
used_by:
- Dashboard MOC.md
tags:
- projects
- domain-map
- example
---

# Example Service — Domain Map (`How It Works`)

Reference domain showing how to document a real software service so an AI can orient itself in one read before opening only the relevant detail notes.

## 1. End-to-End Flow (`Source → Sink`)

```text
HTTP Client Request
        ↓
Edge Auth & Schema Validation
        ↓
Queue Worker / Cache Lookup (request-pipeline.md)
        ↓
Primary Database Transaction (idempotency key enforced)
        ↓
Audit Event Emission → JSON Response
```

## 2. Hard Invariants
- **Idempotency**: Mutating endpoints require a client-provided `Idempotency-Key` stored atomically with the write transaction.
- **No Legacy Assumptions**: Treat `legacy/v1-monolith-spec.md` (`status: superseded`) strictly as historical context; never derive active behavior from it.
- **Source of Truth**: Verify runtime contracts against `./services/example-api` before changing production code.

## 3. Domain Component Index (Auto-Generated)

<!-- AUTO_INDEX_START -->
#### Active Notes (2)

| Component | Type | Summary | `depends_on` | `updated` |
| :--- | :---: | :--- | :--- | :---: |
| [[10_PROJECTS/example-service/architecture/request-pipeline\|request-pipeline]] | `architecture` | Current v2 async request pipeline replacing the synchronous v1 monolith, covering validation, caching, idempotent writes, and timeout budgets. | `00_MAP` | `2027-01-01` |
| [[10_PROJECTS/example-service/audits/latency-postmortem-example\|latency-postmortem-example]] | `audit` | Sample postmortem showing root-cause tracing from cache TTL expiry synchronization to queue saturation, plus the resulting singleflight fix. | `request-pipeline` | `2027-01-01` |

#### Archived / Superseded (1) — *History Only*

| Note | Status | Replacement (`superseded_by`) | `updated` |
| :--- | :---: | :--- | :---: |
| [[10_PROJECTS/example-service/legacy/v1-monolith-spec\|v1-monolith-spec]] | `superseded` | `request-pipeline` | `2026-06-15` |
<!-- AUTO_INDEX_END -->

## 4. Cross-Vault Navigation
- *indexed on landing dashboard*: [[Dashboard MOC|Dashboard MOC]]
