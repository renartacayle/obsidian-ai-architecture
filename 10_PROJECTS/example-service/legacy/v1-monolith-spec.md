---
id: example-service-v1-legacy
type: spec
domain: projects
status: superseded
superseded_by: 10_PROJECTS/example-service/architecture/request-pipeline.md
summary: Historical synchronous v1 monolith specification retained for evolution tracking only; replaced by the v2 async request pipeline.
updated: '2026-06-15'
depends_on: []
used_by: []
tags:
- projects
- spec
- legacy
---

# Example Service — v1 Monolith Spec (Superseded)

> **Status: `superseded`** — Replaced by [[10_PROJECTS/example-service/architecture/request-pipeline|Request Pipeline (v2)]]. Retained solely for historical reference.

## Historical Notes
- Handled auth, validation, database writes, and outbound webhook calls sequentially inside one HTTP worker thread.
- Retired due to cascading timeouts when downstream webhook endpoints degraded.

## Typed Relationships
- *superseded by*: [[10_PROJECTS/example-service/architecture/request-pipeline|Request Pipeline (v2)]]
- *archived under*: [[10_PROJECTS/example-service/00_MAP|Example Service Domain Map]]
