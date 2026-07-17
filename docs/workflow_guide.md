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
