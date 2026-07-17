# ADR 001: Call providers directly in the MVP

- Status: Accepted for MVP
- Date: 2026-07-16

## Context

AI Fashion Studio begins as a single-user, local ComfyUI workflow. External image and video providers already own inference and asynchronous task execution. A local gateway would add another deployed service and duplicate state before there is a demonstrated multi-worker or multi-user need.

## Decision

Custom nodes will call normalized provider adapters directly. Credentials come from the process environment. Shared services will own retry classification, polling, cost checks, redaction, and asset downloads so these concerns can later move behind a gateway without changing workflow node contracts.

## Consequences

- Local setup has one process fewer to operate.
- A running ComfyUI job owns provider polling and must handle cancellation and deadlines.
- Credentials exist in the ComfyUI process environment but never in workflows or manifests.
- Durable callbacks, centralized quotas, and cross-worker coordination are deferred.

## Revisit when

Multiple workers share quotas, callbacks must survive restarts, users need separate credentials, or centralized auditing becomes a product requirement.
