---
id: example-service-request-pipeline
type: architecture
domain: projects
status: active
summary: Current v2 async request pipeline replacing the synchronous v1 monolith, covering validation, caching, idempotent writes, and timeout budgets.
updated: '2027-01-01'
source_of_truth: ./services/example-api/src/pipeline
depends_on:
- 10_PROJECTS/example-service/00_MAP.md
used_by:
- 10_PROJECTS/example-service/audits/latency-postmortem-example.md
tags:
- projects
- architecture
- pipeline
---

# Example Service — Request Pipeline (v2)

## 1. How It Works
1. **Ingress Validation**: Reject malformed payloads and verify signed bearer tokens before touching downstream stores.
2. **Read-Through Cache**: Serve hot read queries from a bounded TTL cache with stale-while-revalidate protection.
3. **Idempotent Write Path**: Check the idempotency ledger inside the same database transaction as the state mutation.
4. **Structured Event Sink**: Publish immutable state-change events asynchronously after commit.

## 2. Input / Output Contracts & State Ownership
- **Input**: Authenticated HTTP request with `request_id` and (for writes) `Idempotency-Key`.
- **Output**: Deterministic JSON envelope with status, payload, and trace ID.
- **State Owner**: Primary relational database owns authoritative state; cache is strictly derived.

## 3. Failure Modes & Mitigations
- **Cache Stampede**: Mitigated via per-key singleflight coalescing and jittered TTLs.
- **Slow Downstream Dependency**: Hard timeout budget (2.5 s) with bounded retry and circuit breaker.

## 4. Typed Relationships
- *routed by*: [[10_PROJECTS/example-service/00_MAP|Example Service Domain Map]]
- *replaces*: [[10_PROJECTS/example-service/legacy/v1-monolith-spec|v1 Monolith Spec (Superseded)]]
- *audited by*: [[10_PROJECTS/example-service/audits/latency-postmortem-example|Latency Postmortem Example]]
