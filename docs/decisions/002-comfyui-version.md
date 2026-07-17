# ADR 002: Use the versioned ComfyUI V3 node API

- Status: Accepted
- Date: 2026-07-16

## Context

Provider calls and video generation can spend minutes waiting on network I/O. ComfyUI's V3 custom-node API supports asynchronous execution and groups node schema information behind a versioned interface. The moving `comfy_api.latest` alias can change during development.

## Decision

The extension imports `comfy_api.v0_0_2` directly. AI Fashion Studio will use V3 node schemas and async execution for provider milestones. The initial supported baseline is ComfyUI 0.28.0 on Python 3.13.12, verified at commit `700821e1364eaab0e8f21c538a2131719fec57bf`.

## Consequences

- Node definitions follow the current forward-looking API.
- The project avoids accidental changes from the `latest` alias.
- Older ComfyUI installations without this API will not load the pack.
- Hosted platforms must be verified against the pinned compatibility baseline.

## Validation evidence

1. The extension and `AFS_Diagnostics` loaded using the installation's real `comfy_api.v0_0_2` module.
2. The diagnostic node schema and `NodeOutput` executed successfully.
3. ComfyUI's `--quick-test-for-ci` imported the linked custom-node pack with exit code 0.
4. Registry metadata now requires ComfyUI 0.28.0 or newer.

API-format export will be validated with the first runnable workflow in Milestone 1.
