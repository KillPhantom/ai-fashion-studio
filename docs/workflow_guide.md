# Mock vertical-slice workflow

The Milestone 1 workflow validates orchestration, data flow, preview behavior, ranking, native video handling, and export without API keys or inference costs.

## Visual workflow

Open `workflows/ui/mock_vertical_slice.json` in ComfyUI. Select a product image and a model reference with the two `Load Image` nodes, then run the graph.

The nodes execute in this order:

1. `Load Product Assets` validates native ComfyUI images and creates a run bundle.
2. `Analyze Product (Mock)` derives a deterministic product specification from the supplied text.
3. `Virtual Try-On Candidates (Mock)` creates one to four deterministic image candidates.
4. `Evaluate Image Candidates (Mock)` produces garment-first scores.
5. `Rank Candidates` selects the highest weighted score with deterministic tie-breaking.
6. `Image to Video (Mock)` creates a native ComfyUI video from a short motion sequence.
7. `Evaluate Video (Mock)` produces consistency scores.
8. `Export Run` saves all assets and the manifest.

## Outputs

```text
output/ai-fashion-studio/<run-id>/
├── inputs/
│   ├── product-front.png
│   └── model-reference.png
├── candidates/
│   ├── candidate-1.png
│   ├── candidate-2.png
│   └── candidate-3.png
├── final/
│   ├── selected-image.png
│   └── fashion-video.mp4
└── manifest.json
```

The manifest contains schema and workflow versions, source hashes, product specification, provider metadata, all candidate scores, ranking, video metadata, video QA, output paths, and output hashes.

## API format

`workflows/api/mock_vertical_slice.json` is the matching API prompt. It expects these images in the ComfyUI input directory:

- `afs-mock-product.png`
- `afs-mock-model.png`

The API prompt can be modified before submission to use other uploaded filenames and a unique `run_id`.

## Important limitation

The mock candidate and video pixels are deterministic transformations of the inputs. They verify plumbing and UX only; they do not predict the visual quality of real virtual try-on or video providers.

# Live analysis workflow

`workflows/ui/live_analysis_slice.json` upgrades three stages to real OpenAI calls while candidate generation and video stay mocked (until Milestones 3 and 4):

1. `Analyze Product` sends the product image and text to `gpt-5.5` and parses a strict JSON-schema response into the product specification.
2. `Evaluate Image Candidates` scores each candidate against that specification with `gpt-5.5` — garment fidelity first, then anatomy, identity, aesthetics, and technical quality.
3. `Creative Scene Edit` applies the instruction with `gpt-image-2`, wrapping it with the specification's `must_preserve` and `forbidden_changes` constraints as guardrails.

Each live node has a `provider` dropdown (`openai` or `mock`), so the graph degrades to zero-cost without rewiring. Requirements:

- `OPENAI_API_KEY` in the ComfyUI process environment.
- The pack's `requirements.txt` installed in the ComfyUI Python environment.
- Per-run spend stops at `AIFS_MAX_RUN_COST_USD` (default $10.00); estimated costs land in the manifest's `estimated_cost_usd` fields.

Transient failures (rate limits, 5xx, timeouts) retry with bounded exponential backoff; authentication and validation errors fail immediately.
