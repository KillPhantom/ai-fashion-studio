# ADR 003: OpenAI for analysis, image QA, and scene editing

- Status: Accepted
- Date: 2026-07-19

## Context

Milestone 2 replaces the deterministic mock analysis, evaluation, and scene
edit stages with real provider calls while virtual try-on (Milestone 3) and
video (Milestone 4) remain mocked. Product fidelity outranks creative
quality, so QA must judge candidates against the analyzed product
specification, not generic aesthetics.

## Decision

- Product analysis and candidate QA use `gpt-5.5` with Responses-API
  structured outputs (strict JSON schema), so specifications and scores are
  machine-checkable without free-text parsing.
- Scene editing uses `gpt-image-2` through `images.edit`; the user's
  instruction is wrapped with the specification's `must_preserve` and
  `forbidden_changes` constraints as guardrails.
- Provider capabilities are separate protocols (`ProductAnalyzer`,
  `ImageEvaluator`, `SceneEditor`) so later milestones add try-on and video
  adapters without growing a monolithic interface.
- The official `openai` SDK is a runtime dependency, but the adapter imports
  it lazily at construction; unit tests inject a fake client and never touch
  the network.
- Cost is estimated from response token usage against a versioned price
  table (`services/cost.py`) and enforced by a per-run `CostTracker` ceiling
  (default $10.00). Unknown models fall back to the most expensive known
  schedule so pricing surprises fail safe.
- Retries are classified and bounded in `services/retry.py` (429/5xx and
  connection failures only, exponential backoff); the SDK's own retry is
  disabled to keep policy in one place.
- Paid tests exist behind the `paid` marker and the
  `AIFS_ENABLE_PAID_TESTS=1` gate.

## Consequences

- Model IDs are configuration (`AIFS_OPENAI_ANALYSIS_MODEL`,
  `AIFS_OPENAI_EDIT_MODEL`), so catalog changes do not require code edits.
- Every OpenAI call carries a measured cost into manifests; a run stops
  before crossing its ceiling.
- Node schemas stay provider-agnostic: provider selection is a dropdown on
  each node, keeping mock and live workflows visually identical.

## Revisit when

Pricing changes materially, a vision model with better garment-fidelity
judgment ships, or the QA stage needs multi-image comparison (candidate
against product and model reference in one call).
