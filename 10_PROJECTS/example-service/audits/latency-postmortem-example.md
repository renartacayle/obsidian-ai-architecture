---
id: example-service-latency-audit
type: audit
domain: projects
status: active
summary: Sample postmortem showing root-cause tracing from cache TTL expiry synchronization to queue saturation, plus the resulting singleflight fix.
updated: '2027-01-01'
depends_on:
- 10_PROJECTS/example-service/architecture/request-pipeline.md
used_by:
- 10_PROJECTS/example-service/00_MAP.md
tags:
- projects
- audit
- postmortem
---

# Example Service — Latency Postmortem

## 1. Problem Statement
Tail latency (p99) spiked from 120 ms to 3.4 s every top-of-hour despite steady incoming traffic.

## 2. Empirical Evidence & Root Cause Chain
- **Trigger**: Fixed 3600 s cache TTL without jitter caused hot keys loaded at startup to expire simultaneously.
- **Process**: Concurrent misses bypassed cache and saturated the database connection pool.
- **Impact**: Worker queue depth exceeded timeout budget (2.5 s), triggering retry storms.

## 3. Decision & Trade-off
- **Adopted**: Per-key singleflight coalescing + ±15% TTL jitter.
- **Rejected**: Doubling database pool size (hides symptom and raises memory pressure).

## 4. Affected Canonical Docs
- *updated mechanism & invariants in*: [[10_PROJECTS/example-service/architecture/request-pipeline|Request Pipeline (v2)]]
- *indexed by*: [[10_PROJECTS/example-service/00_MAP|Example Service Domain Map]]
