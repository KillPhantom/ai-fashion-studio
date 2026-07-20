# AI Fashion Studio implementation tracker

Last updated: 2026-07-19

Status legend: `Not started`, `In progress`, `Blocked`, `Complete`.

## Milestone summary

| Milestone | Status | Deliverable |
| --- | --- | --- |
| 0. Scaffold and compatibility baseline | Complete | Installable node pack, diagnostic node, configuration, tests, and architecture records |
| 1. Mock vertical slice | Complete | Zero-cost end-to-end workflow with fixture images/video and manifest |
| 2. OpenAI analysis, edit, and image QA | Complete | Real product analysis, optional image edit, and structured evaluation |
| 3. FASHN virtual try-on | Not started | Real candidate generation with polling and normalized metadata |
| 4. Real image-to-video | Not started | Downloaded, previewable MP4 and initial video QA |
| 5. Workflow and reliability hardening | Not started | Modular UI/API workflows, validation, export, and smoke runner |
| 6. Deployment and packaging | Not started | Clean install, CI matrix, deployment guide, and release candidate |

## Milestone 0 — scaffold and compatibility baseline

Objective: establish a small, testable custom-node package before generation logic is introduced.

### Implementation checklist

- [x] Confirm the workspace contains no existing application code.
- [x] Adopt the repository root as the directly installable ComfyUI node pack.
- [x] Add Python package and build metadata.
- [x] Pin the ComfyUI custom-node import to `comfy_api.v0_0_2`.
- [x] Add the `AFS_Diagnostics` node and ComfyUI extension entrypoint.
- [x] Add environment-only configuration with bounded defaults.
- [x] Add `.env.example` without secrets.
- [x] Create the overall project README.
- [x] Record direct-provider and ComfyUI-version architecture decisions.
- [x] Add unit and static extension-contract tests.
- [x] Run the test suite under Python 3.11.
- [x] Verify editable package installation.
- [x] Confirm the target runtime is ComfyUI 0.28.0 on Python 3.13.12.
- [x] Expand package compatibility to include the target Python 3.13 runtime.
- [x] Load the diagnostic node in the user’s exact ComfyUI installation.
- [x] Record the supported ComfyUI release/commit.

### Exit criteria

- [x] `.venv/bin/python -m pytest` passes.
- [x] `.venv/bin/python -m pip install -e ".[dev]"` succeeds in an isolated Python 3.11 environment.
- [x] ComfyUI starts without an import error.
- [x] `AI Fashion Studio / System / Diagnostics` is discoverable and executes.
- [x] Diagnostics contain no credential values.

### Evidence

Evidence will be recorded here after verification:

- Unit test result: 11 passed on Python 3.11.15 on 2026-07-16.
- Syntax compilation result: passed for the package, tests, and root entrypoint.
- Editable install result: `ai-fashion-studio 0.1.0` installed successfully in `.venv`.
- Safe diagnostic result: returned the expected Milestone 0/version/configuration payload with `secrets_included: false`.
- ComfyUI runtime result: passed against ComfyUI 0.28.0, commit `700821e1364eaab0e8f21c538a2131719fec57bf`, Python 3.13.12.
- Real API-contract result: `AFS_Diagnostics` produced a native `NodeOutput` through `comfy_api.v0_0_2`.
- Custom-node loader result: ComfyUI quick-test imported `custom_nodes/ai-fashion-studio` successfully with exit code 0.
- Installation result: the workspace is linked at `ComfyUI/custom_nodes/ai-fashion-studio` for live development.

### Milestone 0 unresolved decisions

- Final Comfy Registry publisher identifier.
- Repository URL and owner.
- Project license.

## Milestone 1 — mock vertical slice

Objective: prove product assets through candidate ranking, mock video, and manifest export without credentials or paid calls.

- [x] Define versioned asset, product, provider, evaluation, and manifest models.
- [x] Implement provider protocols and registry.
- [x] Implement deterministic mock image, evaluation, and video providers.
- [x] Implement safe local storage, media export, scoring, and configuration limits.
- [x] Implement the first complete eight-node workflow set.
- [x] Create mock UI and API-format workflows.
- [x] Add unit, workflow-validation, and full runtime smoke tests.
- [x] Produce a repeatable local run manifest and MP4.

### Milestone 1 acceptance evidence

- Unit result: 25 tests passed on Python 3.11.
- Real runtime result: all nine registered nodes loaded on ComfyUI 0.28.0 / Python 3.13.12.
- Workflow validation: both UI and API JSON passed structural, link, output-node, node-count, and secret checks.
- Direct smoke result: product and model tensors produced three candidates, a selected image, native MP4, QA scores, and manifest.
- ComfyUI API result: prompt `2141bd9a-2add-4948-9894-4481bde4427f` completed successfully with no node errors in 0.13 seconds.
- Export result: `output/ai-fashion-studio/mock-workflow-run/` contains inputs, three candidates, selected PNG, MP4, and manifest.
- Cost result: all provider and asset cost fields are `0.00`; no credential was required.

Milestone 2 began on 2026-07-19 after model choices (gpt-5.5 for analysis/QA, gpt-image-2 for scene edit), the cost ceiling ($10.00/run), and paid-test authorization were confirmed.

## Milestone 2 — OpenAI analysis, edit, and image QA

Objective: replace mock analysis, evaluation, and scene editing with real OpenAI calls while try-on and video remain mocked.

### Implementation checklist

- [x] Confirm model choices, cost ceiling, and paid-test authorization before starting.
- [x] Reverify official OpenAI schemas and pricing at implementation time (gpt-5.5 structured outputs; gpt-image-2 `images.edit`; 2026-07-19).
- [x] Add the `openai` SDK dependency and OpenAI configuration settings.
- [x] Split provider protocols into per-capability interfaces.
- [x] Implement the OpenAI adapter with lazy SDK import, env-only credentials, and injectable client.
- [x] Add shared retry, cost-tracking, and media-encoding services.
- [x] Add provider-dropdown nodes for analysis, spec-aware QA, and scene edit.
- [x] Add the live analysis UI workflow and extend the validator (unknown-node detection).
- [x] Add unit tests with a fake client plus the gated paid smoke test.
- [x] Record acceptance evidence below.

### Milestone 2 acceptance evidence

Evidence will be recorded here after verification:

- Unit result: 52 tests passed (plus 1 gated paid test skipped by default) on Python 3.11 on 2026-07-19.
- Workflow validation: all three workflow JSON files passed structural, link, output-node, node-count, and secret checks.
- Environment result: torch 2.10.0 (MPS available), torchvision 0.25.0, torchaudio 2.10.0, and openai 2.46.0 installed into the ComfyUI standalone env (Python 3.13.12); the pack is linked at `ComfyUI/custom_nodes/ai-fashion-studio`.
- Real runtime result: all 12 registered nodes loaded through `comfy_api.v0_0_2` on ComfyUI 0.28.2 / Python 3.13.12.
- Smoke result: the Milestone 1 mock slice executed end-to-end in the ComfyUI env (3 candidates, selected image, MP4, completed manifest).
- Paid smoke result: both gated tests passed on 2026-07-19 — real gpt-5.5 analysis returned a structured specification for $0.0084, and a real gpt-image-2 scene edit returned a 1024x1024 tensor in 126 s for $0.2191. Total paid spend stayed under the $1.00 test budget.
- Reliability fix during verification: SDK timeout/connection exceptions (no `status_code`) are now classified transient, and the default per-call timeout was raised to 300 s because high-quality gpt-image-2 edits take about two minutes.
- Pending: live workflow execution through the ComfyUI UI.

## Later milestone acceptance checkpoints

### Milestone 2

- [x] Official OpenAI schemas reverified at implementation time.
- [x] Provider-specific formats remain inside adapters.
- [x] Paid smoke test is explicitly gated and cost bounded.

### Milestone 3

- [ ] FASHN submission, polling, download, and errors are normalized.
- [ ] One to four candidates remain independently identifiable and previewable.

### Milestone 4

- [ ] Official video-provider contract is selected and documented.
- [ ] Five-second MP4 is downloaded, previewed, evaluated, and exported.

### Milestone 5

- [ ] Three modular workflows and one full workflow import successfully.
- [ ] Workflow validator detects missing nodes, broken links, and embedded secrets.
- [ ] Mock smoke test runs through ComfyUI’s API format.

### Milestone 6

- [ ] Clean Mac and Linux installation paths are documented.
- [ ] Registry metadata uses a reserved publisher identifier and real repository URL.
- [ ] Release compatibility matrix is published.

## Change log

| Date | Change |
| --- | --- |
| 2026-07-16 | Started Milestone 0 and created the initial implementation tracker. |
| 2026-07-16 | Completed local Milestone 0 scaffold verification: editable install succeeded and 11 tests passed. |
| 2026-07-16 | Identified target runtime as ComfyUI 0.28.0 / Python 3.13.12 and updated the supported Python range. |
| 2026-07-16 | Completed Milestone 0 after real ComfyUI import, node-contract, and quick-start verification. |
| 2026-07-16 | Completed Milestone 1 with 25 tests, validated UI/API workflows, native mock video, manifest export, and a successful real ComfyUI API execution. |
| 2026-07-19 | Confirmed Milestone 2 gates: gpt-5.5 (analysis/QA), gpt-image-2 (scene edit), $10.00/run ceiling, gated paid tests authorized. |
| 2026-07-19 | Implemented Milestone 2: OpenAI adapter, capability protocols, retry/cost services, provider-dropdown nodes, live analysis workflow, 52 tests. |
| 2026-07-19 | Completed Milestone 2: real ComfyUI node load on 0.28.2, mock slice smoke, and gated paid smoke passed (gpt-5.5 analysis $0.0084, gpt-image-2 edit $0.2191); timeout/retry hardening applied. |
