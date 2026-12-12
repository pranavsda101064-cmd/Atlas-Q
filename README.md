# ATLAS-Q

**Edge AI Quantization and Benchmarking Laboratory for SiMa.ai Modalix**

ATLAS-Q is a modular, local-first platform for preparing, quantizing, deploying, and benchmarking edge vision models on SiMa.ai Modalix hardware. It combines a Python/FastAPI backend, a React/TypeScript dashboard, reproducible training and export pipelines, calibration tooling, and a provenance-first benchmarking system.

The first target workload is railway inspection: train a YOLOv8n detector, export it to ONNX, generate calibration datasets, compile it for Modalix, run inference on the DevKit, and compare accuracy, latency, throughput, and power against a desktop reference.

> **Current status:** M5 local implementation complete. The repository includes a repeatable desktop benchmark harness (ONNX Runtime and PyTorch), a versioned result-bundle schema with enforced provenance, idempotent workspace sync, result import, evidence-preserving report exports (JSON, CSV, Markdown, HTML), operator runbooks, and real dashboard pages for models, calibration, quantization, compilation, benchmarks, experiments, and reports. No SiMa compile, MPK, or hardware measurement has been produced. Next: run the handoff on SiMa hardware and import attested results. This README is the project source of truth and will be updated as milestones complete.

---

## Table of Contents

- [1. Why ATLAS-Q Exists](#1-why-atlas-q-exists)
- [2. What We Are Building](#2-what-we-are-building)
- [3. Scope and Non-Goals](#3-scope-and-non-goals)
- [4. Core Principles](#4-core-principles)
- [5. System Architecture](#5-system-architecture)
- [6. Target Hardware and Software](#6-target-hardware-and-software)
- [7. Model and Dataset](#7-model-and-dataset)
- [8. Quantization and Compilation](#8-quantization-and-compilation)
- [9. Benchmarking and Provenance](#9-benchmarking-and-provenance)
- [10. Repository Layout](#10-repository-layout)
- [11. End-to-End Workflow](#11-end-to-end-workflow)
- [12. Local Development Setup](#12-local-development-setup)
- [13. SiMa Handoff Workflow](#13-sima-handoff-workflow)
- [14. Configuration and Secrets](#14-configuration-and-secrets)
- [15. API and Dashboard Scope](#15-api-and-dashboard-scope)
- [16. Reproducibility Manifest](#16-reproducibility-manifest)
- [17. Testing Strategy](#17-testing-strategy)
- [18. Security Model](#18-security-model)
- [19. Risks and Limitations](#19-risks-and-limitations)
- [20. Milestones and Status](#20-milestones-and-status)
- [21. What Happens Next](#21-what-happens-next)
- [22. Open Decisions](#22-open-decisions)
- [23. Glossary](#23-glossary)
- [24. Acknowledgements](#24-acknowledgements)

---

## 1. Why ATLAS-Q Exists

Edge AI benchmarking is usually fragmented:

- Training runs in one tool.
- ONNX export happens in a script.
- Calibration data is assembled by hand.
- Quantization and compilation use vendor-specific commands.
- Latency is measured with different scripts and inconsistent settings.
- Power and thermal telemetry are often missing or misreported.
- Results from a laptop GPU are sometimes presented as if they came from the target accelerator.

That makes comparisons hard to trust. ATLAS-Q treats the entire path as one reproducible experiment:

1. Dataset and model provenance.
2. Training and evaluation.
3. ONNX export and graph validation.
4. Calibration dataset construction.
5. Quantization and compilation.
6. Deployment and inference.
7. Accuracy, latency, throughput, power, and energy measurement.
8. Report generation with explicit evidence labels.

The goal is not just to produce a number. The goal is to produce a number that can be defended.

---

## 2. What We Are Building

ATLAS-Q is a complete laboratory application with five major surfaces:

### 2.1 Experiment platform

- Register datasets, models, calibration sets, compiled artifacts, and benchmark runs.
- Track every experiment through a persistent job system.
- Stream progress over Server-Sent Events (SSE).
- Cancel and recover jobs after process restarts.
- Store artifacts with SHA256 checksums.

### 2.2 Training and model pipeline

- Download and verify the selected public dataset.
- Convert annotations into YOLO detection format.
- Train YOLOv8n with a reproducible configuration.
- Evaluate accuracy with per-class metrics and confusion matrices.
- Export ONNX and verify PyTorch/ONNX output parity.
- Optionally inspect and cut the YOLO graph for accelerator compilation.

### 2.3 Quantization laboratory

- Generate multiple calibration sets with different sampling strategies.
- Produce calibration data in NHWC layout as required by the SiMa toolchain.
- Prepare INT8, BF16, and mixed-precision experiment configurations.
- Track calibration method, preprocessing, and dataset hashes.
- Compare accuracy and size tradeoffs across quantization variants.

### 2.4 Hardware abstraction layer

- **Desktop CPU:** real ONNXRuntime/PyTorch measurements.
- **Desktop CUDA:** real GPU measurements using the workstation GPU.
- **SimaRemote:** SSH/SFTP adapter for a user-owned SiMa build host.
- **SimaMock:** deterministic fake adapter for tests and UI development.
- **ArtifactImport:** import real SiMa result bundles produced by the user.

Desktop results are never labeled as Modalix results. SiMa results are never invented.

### 2.5 Benchmarking and reporting

- Accuracy: mAP50, mAP50-95, precision, recall, per-class results.
- Latency: p50, p95, p99, min, max, mean, standard deviation.
- Throughput: FPS and inferences per second.
- Memory: process and device memory where available.
- Power and energy: only when telemetry is actually available.
- Pipeline latency: decode, preprocess, inference, postprocess, and end-to-end.
- Reports: JSON, CSV, Markdown, and HTML.
- Comparisons across precision modes, calibration sets, devices, and batch sizes.

---

## 3. Scope and Non-Goals

### In scope

- YOLOv8n object detection as the first model family.
- FaultSeg wheel-condition detection as the first open training dataset.
- Local training on the development workstation.
- ONNX export with opset 17 and parity checks.
- Calibration dataset generation and provenance.
- SiMa Modalix compile/deploy/benchmark handoff scripts.
- Real desktop benchmarks and real imported SiMa benchmarks.
- Persistent experiment database and dashboard.
- Reproducibility manifests and provenance-aware reports.

### Out of scope for the first release

- Claiming SiMa performance without running on SiMa hardware.
- Supporting every neural network architecture.
- Automatically fixing unsupported ONNX operators.
- Multi-tenant authentication or cloud deployment.
- Production camera streaming and 24/7 railway deployment.
- Training large foundation models or generative models.
- Measuring wall-outlet power from software telemetry.

### Deliberately deferred

- Multi-model ensembles.
- Automatic hyperparameter search.
- Distributed training.
- Remote job orchestration across many boards.
- Live video pipeline benchmarking beyond a documented prototype.

---

## 4. Core Principles

### 4.1 Provenance before performance

Every metric carries an evidence label. A number without provenance is not a result.

| Provenance | Meaning |
| --- | --- |
| `measured_hardware` | Measured on the actual SiMa Modalix device. |
| `measured_desktop` | Measured on the development workstation CPU/GPU. |
| `simulated` | Produced by a simulator or analytical model. |
| `mock` | Produced by deterministic test fixtures. |
| `unavailable` | The measurement was attempted but could not be collected. |
| `unsupported` | The runtime or compiler does not support the operation or metric. |

A separate lifecycle state (`not_run`, `queued`, `running`, `succeeded`, `failed`, `cancelled`) describes job execution. It does not replace provenance.

### 4.2 Reproducibility

Every experiment records:

- Git commit.
- Dataset version and SHA256.
- Model and ONNX SHA256.
- Calibration set SHA256.
- Training configuration.
- Quantization configuration.
- SDK, compiler, runtime, and driver versions.
- Hardware identity and environment.
- Exact command and logs.
- Timestamp and operator.

### 4.3 Hardware honesty

The desktop RTX GPU is a reference platform, not a Modalix accelerator. The dashboard must make this distinction obvious. If the DevKit has not run a benchmark, the UI says `not_run`, not `0 FPS`.

### 4.4 Local-first development

The full platform must run on the development workstation without SiMa hardware. Hardware-specific operations are isolated behind adapters and scripts. This allows rapid UI, database, and workflow development without pretending that hardware is present.

### 4.5 Safe handoff

The user clones the repository onto the SiMa build host, runs explicitly documented commands, and imports the resulting artifacts. Secrets are never committed. State-changing commands are never executed silently by the platform.

---

## 5. System Architecture

```text
+---------------------------+
| React / TypeScript        |
| Dashboard                 |
+-------------+-------------+
              |
              | REST + SSE
              v
+---------------------------+
| FastAPI Backend           |
| Routes / Services / SSE   |
+------+------+------+------+
       |      |      |
       |      |      +-----------------------------+
       |      |                                    |
       v      v                                    v
+-----------+  +----------------+          +-------------------+
| SQLite    |  | Artifact Store |          | Job Manager       |
| SQLAlchemy|  | SHA256 files   |          | Persistent queue  |
| Alembic   |  +----------------+          | Cancel / recover  |
+-----------+                                +-------------------+
       |
       v
+-------------------------------------------------------------+
| Domain Services                                             |
| Datasets | Models | Training | Export | Calibration         |
| Quantization | Compilation | Benchmarking | Reports          |
+-----------------------------+-------------------------------+
                              |
        +---------------------+---------------------+
        |                     |                     |
        v                     v                     v
+---------------+     +---------------+     +---------------+
| Desktop       |     | SiMa Adapters |     | Training      |
| CPU / CUDA    |     | Remote / Mock |     | Ultralytics   |
| ONNX / Torch  |     | Import        |     | YOLOv8n       |
+---------------+     +---------------+     +---------------+
                              |
                              v
                    +-------------------+
                    | User-run SiMa     |
                    | handoff scripts   |
                    | audit / compile / |
                    | benchmark / export|
                    +-------------------+
```

### Architectural boundaries

- **Backend** owns state, validation, provenance, and job orchestration.
- **Domain package** contains reusable logic that is independent of FastAPI.
- **Adapters** isolate desktop, mock, import, and remote hardware behavior.
- **Dashboard** is a client; it never directly executes shell commands.
- **SiMa scripts** are versioned, auditable, and run by the user on the build host.

---

## 6. Target Hardware and Software

### 6.1 Local development environment

Reference workstation:

| Component | Value |
| --- | --- |
| OS | Windows |
| Python | 3.13.14 |
| pip | 26.3.1 |
| PyTorch | 2.6.0+cu124 |
| ONNXRuntime | 1.32.0 |
| FastAPI | 0.165.0 |
| Pydantic | 2.14.4 |
| SQLAlchemy | 2.0.35 |
| Alembic | 1.13.2 |
| NumPy | 2.4.6 |
| OpenCV | 4.13.0.92 |
| Node.js | 25.9.0 |
| npm | 11.12.1 |
| Git | 2.53.0 |
| GPU | NVIDIA RTX 3050 Ti Laptop, 4 GB VRAM |
| Driver | 596.36 |
| CUDA | 13.2 |
| Docker | Not installed |
| WSL Linux distribution | Not installed |
| SiMa SDK | Not installed locally |

`ultralytics` and `onnx` are not currently installed and will be added to the local environment.

### 6.2 Target SiMa platform

The target is a SiMa.ai Modalix DevKit. Published documentation describes:

- Modalix MLSoC with an MLA accelerator, 8 Arm Cortex-A65 cores, CVU, ISP, and video engines.
- Advertised 50 TOPS accelerator performance.
- Advertised BF16, INT8, and INT16 support.
- 16 GB or 32 GB LPDDR5 depending on DevKit revision.
- eLxr Linux on the DevKit.
- Palette SDK, ModelSDK, MLA Compiler, MPK tools, Neat, and pyneat.
- Sentinel telemetry for board power, temperature, CPU, and memory.

Documented release versions at the time of planning:

| Component | Documented version |
| --- | --- |
| Palette SDK | 3.0.0.2 |
| Compatible DevKit software | 3.0.1 |
| Model Compiler | 3.0.0.2 |
| Neat Library | 0.6.2 |
| Neat C++ ABI | 7 |
| sima-cli | 2.1.22 |

These versions are **not confirmed on the actual board**. The first SiMa task is a read-only audit of the real device. Do not update the board or install a different SDK merely because a newer version exists.

### 6.3 Important hardware caveat

The 50 TOPS figure is an advertised accelerator capability. It does not guarantee a particular YOLO FPS, operator support, memory fit, or power consumption. Actual results depend on the model graph, compiler version, precision mode, calibration data, batch size, preprocessing, and runtime pipeline.

---

## 7. Model and Dataset

### 7.1 First model

- Architecture: **YOLOv8n** object detection.
- Input: 640 x 640 RGB.
- Framework: Ultralytics PyTorch.
- Export: ONNX opset 17.
- Target precision experiments: FP32 desktop reference, INT8 calibration variants, BF16 where supported, mixed precision only if supported by the installed compiler.

### 7.2 First dataset: FaultSeg

FaultSeg is an open dataset from the same research group that later released BogieSeg.

| Field | Value |
| --- | --- |
| Name | FaultSeg: A Dataset for Train Wheel Defect Detection |
| Zenodo record | `13162335` |
| DOI | `10.5281/zenodo.13162335` |
| License | CC BY 4.0 |
| Access | Open, direct file download |
| Task | Wheel defect detection/segmentation |
| Classes | Wheel, Shelling, Discoloration, Cracks/Scratches |
| Annotation formats | YOLO TXT, COCO JSON, Pascal VOC XML, CSV, TFRecord |

FaultSeg is used because it is open, directly downloadable, and relevant to railway wheel inspection. It is **not** a complete wagon-component dataset. It does not provide a unified `wheel / bogie / spring / door` taxonomy.

### 7.3 BogieSeg status

BogieSeg (`10.5281/zenodo.18831526`) is described as a 905-image, 9-class railway bogie component and wheel defect dataset. Its Zenodo record is currently **restricted**: the metadata is public, but the files require access approval.

ATLAS-Q will not use restricted data without explicit access. If access is later granted, BogieSeg can be added as a second dataset and model family.

### 7.4 Training plan

1. Download the original image archive and YOLO label archive.
2. Verify SHA256 checksums and record them in the dataset manifest.
3. Extract images and labels.
4. Inspect label format. Convert polygon labels to bounding boxes if required.
5. Validate that every image/label pair exists and every class ID is valid.
6. Use the dataset's provided split where possible; otherwise create a deterministic stratified split.
7. Train YOLOv8n with a fixed seed and recorded configuration.
8. Evaluate on the held-out split.
9. Save the best checkpoint, last checkpoint, metrics, and confusion matrix.
10. Export ONNX and verify output parity.
11. Record the full reproducibility manifest.

Actual training configuration:

| Parameter | Value |
| --- | --- |
| Model | `yolov8n.pt` |
| Image size | 640 |
| Epochs | 50 |
| Batch | 16 |
| Optimizer | Ultralytics auto (AdamW, lr 0.00125) |
| AMP | Enabled |
| Seed | 42 |
| Determinism | Enabled |
| Device | RTX 3050 Ti Laptop GPU, 4 GB |
| Export | ONNX opset 17, fixed batch 1 |
| Training time | 0.135 hours (~8.1 minutes) |

### 7.5 Evaluation metrics

- mAP50.
- mAP50-95.
- Precision and recall.
- Per-class AP.
- Confusion matrix.
- False positives and false negatives on representative samples.
- ONNX vs PyTorch output parity.

Accuracy claims must identify the dataset, split, model checkpoint, and preprocessing.

### 7.6 Measured desktop baseline: FaultSeg v1

The Roboflow TXT export already contains 640 x 640 images and YOLO polygon labels. ATLAS-Q converted every polygon to a normalized detection box and kept the provided split. The 1.1 GB original image RAR is not required for this training run.

Dataset preparation output:

| Split | Images | Boxes | Cracks-Scratches | Discoloration | Shelling | Wheel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Train | 803 | 2485 | 617 | 289 | 776 | 803 |
| Valid | 17 | 56 | 12 | 6 | 21 | 17 |
| Test | 9 | 24 | 7 | 0 | 8 | 9 |
| Total | 829 | 2565 | 636 | 295 | 805 | 829 |

Measured desktop results (`provenance = measured_desktop`):

| Metric | Validation (17 imgs, all 4 classes) | Test (9 imgs, 3 of 4 classes) |
| --- | ---: | ---: |
| Precision | 0.906 | 0.977 |
| Recall | 0.875 | 0.857 |
| mAP50 | 0.952 | 0.918 |
| mAP50-95 | 0.687 | 0.661 |

**Which column to quote.** Validation is the headline figure: it is the split the
checkpoint was selected on, and it contains instances of all four classes. The test
split is reported because it is the authors' official held-out partition, but it holds
9 images, one class (`Discoloration`) has zero instances in it, and a single box moving
across a threshold shifts these numbers by several points. Do not present test numbers
as a production accuracy estimate and do not compare them to benchmarks measured on
larger splits.

The 803/17/9 partition is the dataset authors' own train/valid/test split (Roboflow
export, version 3, CC BY 4.0) and is preserved exactly. It was not re-cut here, because
re-partitioning would train on the authors' held-out images.

Frames in train and valid share numeric prefixes (for example `frame5984`, `frame5985`)
and differ only by a Roboflow augmentation hash, so augmented variants of one source
frame can appear on both sides of the train/valid boundary. This is an upstream property
of the published dataset; cross-validation results below inherit it.

Test per-class results:

| Class | Precision | Recall | AP50 | AP50-95 |
| --- | ---: | ---: | ---: | ---: |
| Cracks-Scratches | 0.972 | 0.571 | 0.754 | 0.398 |
| Discoloration | n/a | n/a | n/a | n/a |
| Shelling | 0.997 | 1.000 | 1.000 | 0.611 |
| Wheel | 0.961 | 1.000 | 1.000 | 0.974 |

Discoloration has no test-split instances, so test per-class numbers for that class are unavailable. The official validation and test splits are very small (17 and 9 images), so these metrics have high variance and should not be treated as production accuracy estimates.
Export and parity:

| Artifact | Value |
| --- | --- |
| Best PyTorch checkpoint | `artifacts/models/faultseg_yolov8n_best.pt`, 6,507,683 bytes |
| PyTorch SHA256 | `a2b0510d2b134210ccf67053f9d24d6fe1d48a7df23b541f45240741f45c350c` |
| ONNX model | `artifacts/models/faultseg_yolov8n.onnx`, 12,749,266 bytes |
| ONNX SHA256 | `d9220c6b4cf2d5c32c2addb48ccde2c79909ac679cf121c665683ebddaf4b97c` |
| ONNX input/output | `[1, 3, 640, 640]` -> `[1, 8, 8400]` |
| PyTorch/ONNX max abs diff | 8.24e-4 (tolerance 1e-3) |
| PyTorch/ONNX mean abs diff | 1.10e-5 |
| ONNX CPU test mAP50 | 0.909 |
| ONNX CPU test mAP50-95 | 0.657 |
| ONNX CPU inference | 47.6 ms/image (ONNX Runtime CPU) |

The ONNX figures above are the same 9-image test split as the PyTorch column; the
0.004 mAP50-95 gap between them is the export cost, not model error.

All results in this section are desktop measurements, not Modalix measurements.

### 7.x Cross-validation (the number to quote for generalization)

The 17-image validation and 9-image test splits are too small to distinguish a good model
from a lucky one. To get a stable estimate without touching the authors' held-out images,
`scripts/training/cross_validate.py` runs k-fold cross-validation **over the 803 training
images only**. The validation and test partitions are never read, so these figures stay
comparable with the published split.

Two fold construction modes exist, because Roboflow's export ships ~8.6 augmented copies per
source frame (803 images, 93 distinct source frames):

| Fold grouping | Held out | mAP50 | mAP50-95 | Precision | Recall |
| --- | --- | --- | --- | --- | --- |
| **`frame` (frame-disjoint)** | 93 whole source frames | **0.950 ± 0.022** | **0.711 ± 0.004** | 0.960 ± 0.029 | 0.905 ± 0.025 |
| `image` (leaky control) | individual images | 0.949 ± 0.007 | 0.712 ± 0.017 | 0.953 ± 0.024 | 0.904 ± 0.013 |

Both runs are 5-fold, seed 42, 640 px, on the local RTX 3050 Ti.

The frame-disjoint row is the defensible one. In `image` mode a source frame's augmented
siblings routinely straddle the train/validation boundary: 397 of 803 validation images
(49%) had at least one sibling in the training set. In `frame` mode that count is **0**, by
construction, in every fold.

The interesting result is that **leakage was not inflating the score**: mAP50-95 moves from
0.712 (leaky) to 0.711 (frame-disjoint), which is well inside one standard deviation. The
model is therefore generalizing to unseen *frames*, not merely memorizing augmentations of
frames it has already seen. This is a stronger claim than the validation split alone
supports, and it is the one worth making.

Per-class mAP50-95, frame-disjoint (5 folds, mean ± std across folds):

| Class | mAP50-95 | Precision | Recall | Comment |
| --- | --- | --- | --- | --- |
| Cracks-Scratches | 0.391 ± 0.045 | 0.911 | 0.632 | The weak point: thin, low-contrast scratches, and recall is what suffers. |
| Discoloration | 0.718 ± 0.054 | 0.962 | 0.996 | |
| Shelling | 0.753 ± 0.039 | 0.969 | 0.992 | |
| Wheel | 0.980 ± 0.002 | 0.997 | 1.000 | Effectively solved; dominates the overall mean. |

The overall figures are class-averaged, so the strong Wheel score props them up. Judge the
model on Cracks-Scratches: it finds roughly two thirds of real scratches and localizes them
loosely. Per-class numbers come from the same 5 folds and inherit their variance.

Reproduce (writes local JSON under the gitignored `artifacts/` directory):

```powershell
.venv\Scripts\python.exe scripts\training\cross_validate.py --folds 5 --seed 42 --group frame
.venv\Scripts\python.exe scripts\training\cross_validate.py --folds 5 --seed 42 --group image
```

The reports are surfaced in the dashboard on the **Training** page.

---

## 8. Quantization and Compilation

### 8.1 Precision strategy

| Experiment | Desktop | Modalix |
| --- | --- | --- |
| FP32 | Reference evaluation | Only if supported by compiler/runtime |
| BF16 | Reference if available | Compile and benchmark if supported |
| INT8 calibration A | Prepare/evaluate | Compile and benchmark |
| INT8 calibration B | Prepare/evaluate | Compile and benchmark |
| INT8 calibration C | Prepare/evaluate | Compile and benchmark |
| Mixed precision | Reference where applicable | Only if supported |

INT8 is the primary target. BF16 is treated as a preview feature until the installed compiler confirms support.

### 8.2 Calibration sets

Three calibration strategies are implemented. The generated sets use 100 images each from the training split, seed 42:

- **Calibration A:** deterministic random stratified sample by defect presence.
- **Calibration B:** defect-heavy sample weighted toward Cracks, Discoloration, and Shelling boxes.
- **Calibration C:** brightness/contrast-stratified domain-shift sample.

Generated locally:

| Set | Method | Images | Defect boxes | Images with defects | Selection SHA256 | NHWC tensor SHA256 |
| --- | --- | --- | --- | --- | --- | --- |
| A | Random stratified | 100 | 218 | 84 | `35081aa0...e0bc58` | `1f784da5...5ad401a` |
| B | Defect-heavy | 100 | 543 | 100 | `c89ea958...9938ccf` | `56ea5573...aaa34e5` |
| C | Domain-shift | 100 | 198 | 90 | `274b4aa7...9e93bca` | `bbd7283a...a2a3727` |

The exported tensors are `uint8` `(100, 640, 640, 3)` NHWC arrays, 122,880,128 bytes each. They are generated artifacts and are not committed. Each manifest records:

- Source image names and SHA256 hashes.
- Per-class box counts.
- Brightness and contrast statistics.
- Sampling strategy and seed.
- Image list and tensor hash.
- Preprocessing metadata (RGB, resize, layout).

### 8.3 SiMa calibration requirements

SiMa calibration inputs are expected in **NHWC** layout even when the model is NCHW. The platform exports calibration data and metadata explicitly as `(N, 640, 640, 3)` `uint8` tensors with RGB channel order and a recorded resize step; it does not rely on an implicit transpose.

Supported calibration methods documented by SiMa include:

- MSE (default).
- MinMax.
- Moving Average.
- Entropy.
- Percentile.

The initial request configs use MSE. The field names are an ATLAS-Q request schema and may need translation to the installed Palette compiler schema after the DevKit audit.

### 8.4 Graph preparation

The baseline ONNX graph was inspected before handoff:

- Opset 17, IR version 8, 263 nodes, 127 initializers.
- Fixed input `images` `[1, 3, 640, 640]` `FLOAT`.
- Fixed output `output0` `[1, 8, 8400]` `FLOAT`.
- No `NonMaxSuppression`, `GridSample`, `Einsum`, `TopK`, or `ScatterND` nodes.
- Two nearest-neighbor `Resize` nodes at `/model.10/Resize` and `/model.13/Resize`.
- The exported output is a raw detection tensor; NMS is not part of the graph.

Therefore a graph cut is not required for this baseline. It remains an opt-in fallback if the installed compiler rejects `Resize` or any head operator, or if a different export includes postprocessing. Any cut variant must be versioned and parity-checked against the full graph before it is compiled.

The full inspection is written to `artifacts/sima/faultseg_yolov8n_onnx_inspection.json` by `scripts/quantization/inspect_onnx.py`.

### 8.5 MPK artifact

A successful SiMa compile is expected to produce an MPK package such as:

```text
<model>_mpk.tar.gz
```

The package may contain:

- `.elf` executable.
- `.so` runtime library.
- `.yaml` model metadata.
- `_mpk.json` package metadata.

The handoff compile wrapper validates the ONNX, calibration tensor, manifest, and SHA256 values before execution. It only reports success when the user-supplied compiler command exits zero and produces an MPK. The `--mock` mode writes a manifest with `provenance=mock` and no MPK.

### 8.6 Local limitation

The SiMa SDK is not installed on the development workstation. Local work prepares models, calibration data, request configs, inspection reports, and safe handoff scripts, but cannot honestly claim a successful Modalix compile. Compilation and benchmarking happen after the repository is cloned onto the user-owned SiMa build host and the read-only audit is reviewed.

---

## 9. Benchmarking and Provenance

### 9.1 Measurement categories

- Model-only inference latency.
- Full pipeline latency.
- Throughput.
- Memory usage.
- CPU utilization.
- Accelerator utilization if exposed.
- Board power, temperature, and energy if Sentinel telemetry is available.

### 9.2 Latency protocol

- Warmup runs are excluded.
- Reported percentiles: p50, p95, p99.
- Also report min, max, mean, and standard deviation.
- Fixed batch size and input shape.
- Fixed number of iterations or duration.
- Preprocessing and postprocessing measured separately.
- Thermal state recorded when possible.
- Clocks and power mode recorded when possible.

### 9.3 Power honesty

Desktop software telemetry is not equivalent to board power. If Sentinel or an external meter is unavailable, the result is marked `unavailable`. Energy per inference is calculated only from a valid power measurement and a defined timing window.

### 9.4 Pipeline vs model-only

A model-only number can hide real deployment cost. ATLAS-Q reports both:

```text
end-to-end = decode + preprocess + inference + postprocess + output handling
```

If the SiMa runtime performs preprocessing or postprocessing inside the compiled pipeline, that must be documented so the comparison is not misleading.

### 9.5 Result import

Benchmark evidence moves as a versioned `atlasq.result_bundle/v1` JSON bundle. A bundle contains the device identity, runtime and model hashes, input configuration, raw latency samples, throughput, power/accuracy status, environment, limitations, and optional on-device attestation. The schema is defined in `src/atlasq/benchmarks/bundle.py`.

Import is allowed from a validated JSON object or from a path confined to the workspace/artifact root. The database stores the full raw bundle plus a canonical SHA256; duplicate bundles are not inserted twice. Provenance is enforced at validation time:

- `measured_desktop` requires `device.kind=desktop`, a named device, a model SHA256, and raw latency samples.
- `measured_hardware` requires `device.kind=sima`, `attestation.on_device=true`, the exact command, a log SHA256, SDK version, and runtime version.
- `simulated` and `mock` require matching device kinds and are never treated as hardware evidence.
- `unavailable`/`unsupported` must state a reason and cannot carry latency samples.
- Measured power is only accepted from a SiMa device with a telemetry source; measured accuracy requires measured provenance.

Imported results are marked `measured_hardware` only when the bundle proves they came from the device. Desktop bundles are always labeled `measured_desktop` and are stored alongside — never substituted for — hardware evidence.

```powershell
# Run and register a model-only desktop benchmark
python scripts/benchmarks/run_desktop_benchmark.py --model artifacts/models/faultseg_yolov8n.onnx --runtime onnxruntime --device cpu --iterations 100 --register

# Import a bundle collected on the SiMa host
python scripts/benchmarks/import_result.py artifacts/results/sima/benchmark_bundle.json

# Re-register committed manifests and result bundles
python scripts/benchmarks/sync_workspace.py
```

### 9.6 Reports

Reports are a view over imported evidence, never a new source of truth. One payload is rendered four ways:

```powershell
python scripts/reports/export_report.py --format markdown --format json --format csv --format html
# writes artifacts/reports/latest/atlasq_report.{md,json,csv,html}
```

or via the API: `GET /api/reports/summary` and `GET /api/reports/export?format=...`. Every export repeats:

- Each run's provenance, device, runtime, model SHA256, and bundle SHA256.
- A limitations section that explicitly states when no `measured_hardware` run exists, when results are desktop-only, when no MPK is recorded, and when a compile record is mock/unavailable.
- An `X-Atlasq-Evidence-Digest` header: a stable SHA256 over the canonical bundles included, so two exports of the same data can be compared.

Runs are ordered strongest evidence first (`measured_hardware` before `measured_desktop` before `simulated`/`mock`). A report can therefore only ever be as strong as the weakest claim it carries, and it says so in every format.

---

## 10. Repository Layout

Current layout:

```text
Atlas-Q/
├── README.md
├── pyproject.toml
├── Makefile
├── alembic.ini
├── migrations/
│   └── versions/3904cd785287_initial_schema.py
├── backend/
│   └── app/
│       ├── main.py
│       ├── schemas.py
│       ├── deps.py
│       └── routes/
├── dashboard/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── stores/
│   │   ├── styles/
│   │   └── App.tsx
│   └── package.json
├── src/atlasq/
│   ├── calibration/
│   ├── datasets/
│   ├── db/
│   ├── hardware/
│   ├── jobs/
│   ├── ml/
│   ├── reports/
│   ├── sima/
│   ├── config.py
│   ├── paths.py
│   └── provenance.py
├── scripts/
│   ├── calibration/make_calibration_sets.py
│   ├── datasets/prepare_faultseg.py
│   ├── quantization/{make_experiment_configs,inspect_onnx}.py
│   ├── training/{train_faultseg,evaluate,export_onnx,verify_onnx,evaluate_onnx}.py
│   ├── sima/{00_audit_devkit,10_setup_palette,20_compile_int8,30_benchmark_board,40_collect_results}.py
│   ├── benchmarks/{run_desktop_benchmark,import_result,sync_workspace}.py
│   └── reports/export_report.py
├── docs/{SIMA_HANDOFF_RUNBOOK,OPERATIONS_RUNBOOK}.md
├── configs/quantization/        # generated commit-able request configs
├── tests/
├── data/                        # gitignored
└── artifacts/                   # gitignored except selected handoff files
```

Raw data, calibration images/tensors, training runs, databases, and logs are not committed. Selected model, manifest, metrics, and request-config files are committed for handoff.

---

## 11. End-to-End Workflow

### Phase 1: Local preparation

```text
download dataset
    -> verify checksums
    -> convert annotations
    -> train YOLOv8n
    -> evaluate
    -> export ONNX
    -> verify parity
    -> inspect graph
    -> generate calibration sets A/B/C
    -> export NHWC tensors
    -> create quantization request configs
    -> commit and push
```

### Phase 2: SiMa handoff

```text
clone repository on SiMa host
    -> read-only audit
    -> user confirms SDK/compiler/runtime versions
    -> generate/verify environment file
    -> dry-run compile request
    -> optional mock compile manifest
    -> user runs verified compiler command for INT8 A/B/C
    -> deploy MPK
    -> run accuracy evaluation
    -> run latency/telemetry benchmark
    -> collect result bundle
```

### Phase 3: Import and compare

```text
import result bundle
    -> validate provenance and hashes
    -> compare desktop vs Modalix
    -> compare calibrations
    -> generate report
    -> document limitations
```

---

## 12. Local Development Setup

### Prerequisites

- Git.
- Python 3.13 or compatible.
- Node.js and npm.
- Optional: NVIDIA GPU with a working CUDA PyTorch installation.
- No SiMa SDK required for local development.

### Backend

```powershell
git clone https://github.com/pranavsda101064-cmd/Atlas-Q.git
cd Atlas-Q
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
pip install -e ".[dev,ml]"
```

If a CUDA PyTorch build is already installed in the base environment, create the venv with `--system-site-packages` to reuse it instead of downloading another CUDA build.

### Dashboard

```powershell
cd dashboard
npm install
npm run dev
```

### Run the application

```powershell
# Terminal 1: backend
atlasq serve

# Terminal 2: dashboard
cd dashboard
npm run dev
```

### Common commands

```powershell
make test             # backend and domain tests
make lint             # static checks
make data             # prepare FaultSeg detection dataset
make train            # train YOLOv8n on FaultSeg
make eval             # evaluate the PyTorch checkpoint on the test split
make export           # export ONNX
make verify-onnx      # PyTorch/ONNX tensor parity
make eval-onnx        # evaluate ONNX on the test split
make calibration      # build calibration sets A/B/C and NHWC tensors
make quant-configs    # regenerate quantization request configs
make inspect-onnx     # inspect graph for SiMa handoff
make sima-audit       # read-only DevKit audit
make sima-setup       # generate setup_env.sh
make sima-compile-dry # validate a compile request without compiling
make sima-mock        # write a mock compile manifest
make sima-collect     # collect handoff records
make benchmark-desktop # run and register a desktop ONNX Runtime benchmark
make benchmark-import BUNDLE=artifacts/results/sima/benchmark_bundle.json
make sync             # sync manifests and result bundles into SQLite
make report           # export Markdown, JSON, CSV, and HTML reports
```

On Windows without `make`, run the scripts directly:

```powershell
python scripts/datasets/prepare_faultseg.py --data-root data/faultseg
python scripts/training/train_faultseg.py --epochs 50 --batch 16
python scripts/training/evaluate.py
python scripts/training/export_onnx.py
python scripts/training/verify_onnx.py
python scripts/training/evaluate_onnx.py
python scripts/calibration/make_calibration_sets.py
python scripts/quantization/make_experiment_configs.py
python scripts/quantization/inspect_onnx.py
python scripts/sima/00_audit_devkit.py
python scripts/sima/20_compile_int8.py
python scripts/sima/40_collect_results.py
python scripts/benchmarks/run_desktop_benchmark.py --model artifacts/models/faultseg_yolov8n.onnx --runtime onnxruntime --device cpu --iterations 100 --register
python scripts/benchmarks/import_result.py artifacts/results/sima/benchmark_bundle.json
python scripts/benchmarks/sync_workspace.py
python scripts/reports/export_report.py --format markdown --format json --format csv --format html
```

---

## 13. SiMa Handoff Workflow

The user owns the SiMa build host and DevKit. ATLAS-Q does not receive credentials or modify the board remotely.

The operator checklists live in [`docs/SIMA_HANDOFF_RUNBOOK.md`](docs/SIMA_HANDOFF_RUNBOOK.md) (hardware handoff) and [`docs/OPERATIONS_RUNBOOK.md`](docs/OPERATIONS_RUNBOOK.md) (local setup, sync, import, reports, troubleshooting). The summary below is the short version.

### 13.1 Clone

```bash
git clone https://github.com/pranavsda101064-cmd/Atlas-Q.git
cd Atlas-Q
```

### 13.2 Read-only audit

```bash
python3 scripts/sima/00_audit_devkit.py --timeout 30
```

This script inspects, but does not change:

- OS and kernel.
- CPU and memory.
- Storage and PCI devices.
- Network interfaces.
- `sima-cli` presence and version.
- Docker/Podman availability.
- SDK directories and installed SiMa-related packages.

The output is written to `artifacts/sima/audit/` and should be saved and shared before any setup, update, or compile.

### 13.3 Environment and setup

```bash
python3 scripts/sima/10_setup_palette.py
python3 scripts/sima/10_setup_palette.py --execute
```

This writes a reviewable `artifacts/sima/setup_env.sh` and verifies tool discovery. It does **not** install or update packages. If `sima-cli` is missing, stop and follow the official SiMa setup instructions. Do not guess a setup command.

### 13.4 Compile

If calibration tensors are not present in the clone, regenerate the dataset, calibration sets, and request configs first:

```bash
python3 scripts/datasets/prepare_faultseg.py --data-root data/faultseg
python3 scripts/calibration/make_calibration_sets.py
python3 scripts/quantization/make_experiment_configs.py
```

Dry-run a validated request:

```bash
python3 scripts/sima/20_compile_int8.py \
  --config configs/quantization/faultseg_yolov8n_int8_a.yaml
```

Write a mock manifest with `provenance=mock` and no MPK:

```bash
python3 scripts/sima/20_compile_int8.py --mock \
  --config configs/quantization/faultseg_yolov8n_int8_a.yaml
```

Real compile, using only the exact compiler invocation confirmed by the audit:

```bash
export SIMA_COMPILE_CMD='<verified compiler command using ATLASQ_* variables>'
python3 scripts/sima/20_compile_int8.py \
  --config configs/quantization/faultseg_yolov8n_int8_a.yaml \
  --execute --ack
```

Repeat with `faultseg_yolov8n_int8_b.yaml` and `faultseg_yolov8n_int8_c.yaml`. The wrapper validates the ONNX, calibration tensor, manifest, and SHA256 values before execution. It reports success only when the command exits zero and produces an MPK. Full environment-variable contract: `scripts/sima/README.md`.

### 13.5 Benchmark

```bash
python3 scripts/sima/30_benchmark_board.py --mpk <path-to-mpk>

export SIMA_BENCHMARK_CMD='<verified on-device benchmark command>'
python3 scripts/sima/30_benchmark_board.py \
  --mpk <path-to-mpk> \
  --metrics <optional-metrics.json> \
  --execute --ack --confirm-hardware
```

Without `--confirm-hardware`, the record keeps `provenance=unavailable` even if the command exits zero. ATLAS-Q does not parse or invent benchmark metrics; user-supplied metrics are hashed and stored as-is.

### 13.6 Collect and import

```bash
python3 scripts/sima/40_collect_results.py
```

The collector writes `artifacts/sima/handoff_summary.json` with counts, statuses, provenance, warnings, and errors. Import the summary or raw bundle into the dashboard or CLI. Imported results retain their raw logs, hashes, device identity, SDK versions, and provenance.

---

## 14. Configuration and Secrets

### Environment variables

Planned variables:

```text
ATLASQ_ENV=development
ATLASQ_DATABASE_URL=sqlite:///./atlasq.db
ATLASQ_DATA_ROOT=./data
ATLASQ_ARTIFACT_ROOT=./artifacts
ATLASQ_LOG_LEVEL=INFO
ATLASQ_SIMA_REMOTE_ENABLED=false
ATLASQ_SIMA_SSH_HOST=
ATLASQ_SIMA_SSH_USER=
ATLASQ_SIMA_SSH_KEY=
ATLASQ_SIMA_DEVKIT_HOST=
```

### Secret rules

- Never commit SSH keys, passwords, tokens, or dataset credentials.
- Use `.env` locally; commit only `.env.example`.
- Redact secrets from logs and job output.
- Prefer SSH agents and key-based authentication.
- Do not place secrets in shell history or README examples.
- Do not store credentials in SQLite.

### Safety defaults

- `ATLASQ_SIMA_REMOTE_ENABLED` is `false` by default.
- The backend binds to localhost by default.
- State-changing hardware commands require an explicit user action.
- Destructive operations require confirmation.

---

## 15. API and Dashboard Scope

### Dashboard pages

1. **Overview:** recent experiments, device status, provenance summary.
2. **Models:** registered PyTorch/ONNX artifacts, hashes, parity and graph inspection (implemented).
3. **Datasets:** dataset manifests, splits, class maps, checksums (implemented).
4. **Training:** runs, hyperparameters, per-epoch metrics, training curves, PyTorch vs ONNX test-split evaluation, confusion matrices (implemented).
5. **Calibration:** calibration sets, sampling strategy, NHWC tensor metadata (implemented).
6. **Quantization:** precision variants, calibration method, status (implemented).
7. **Compilation:** graph inspection, compiler requests, MPK status (implemented).
8. **Deployment:** read-only readiness derived from the DevKit audit, compile records, and MPK presence (implemented).
9. **Benchmarks:** bundle import, latency, throughput, memory, power provenance (implemented).
10. **Experiments:** side-by-side comparison of latest evidence (implemented).
11. **Reports:** export and share results (implemented).
12. **Hardware:** adapters, device inventory, connection status, audit output (implemented).
13. **Settings:** paths, versions, safety switches (implemented, secrets masked).

### Backend endpoints

Implemented:

```text
GET    /api/health
GET    /api/system/info
POST   /api/system/sync
GET    /api/hardware
POST   /api/hardware/audit
GET    /api/datasets
POST   /api/datasets
GET    /api/models
POST   /api/models
GET    /api/calibration/sets
GET    /api/calibration/sets/{set_id_or_name}
GET    /api/quantization/runs
GET    /api/quantization/runs/{run_id}
GET    /api/compilation/runs
GET    /api/compilation/runs/{run_id}
GET    /api/compilation/inspection
GET    /api/benchmarks/runs
GET    /api/benchmarks/runs/{run_id}
GET    /api/experiments
GET    /api/reports/summary
GET    /api/reports/export?format=markdown|json|csv|html
GET    /api/reports/formats
GET    /api/training/runs
GET    /api/training/runs/plots/{start}-{end}
GET    /api/deployment/readiness
GET    /api/settings
GET    /api/settings/versions
POST   /api/results/import
GET    /api/jobs
GET    /api/jobs/{id}
GET    /api/jobs/{id}/events
POST   /api/jobs/{id}/cancel
POST   /api/jobs/demo
```

Planned groups:

```text
POST   /api/models/import
POST   /api/export/onnx
POST   /api/calibration/sets
POST   /api/quantization/runs
POST   /api/compilation/runs
POST   /api/training/runs   (launching a training job from the UI)```

Final routes will be documented in OpenAPI and may evolve.

---

## 16. Reproducibility Manifest

Every experiment stores a manifest similar to:

```json
{
  "experiment_id": "exp_...",
  "git_commit": "...",
  "created_at": "...",
  "operator": "...",
  "dataset": {
    "name": "faultseg",
    "version": "...",
    "sha256": "...",
    "split": "train/val/test"
  },
  "model": {
    "name": "yolov8n",
    "checkpoint_sha256": "...",
    "onnx_sha256": "...",
    "opset": 17,
    "input_shape": [1, 3, 640, 640]
  },
  "training": {
    "epochs": 50,
    "batch": 16,
    "seed": 42,
    "amp": true,
    "device": "cuda"
  },
  "calibration": {
    "set_id": "cal_a",
    "samples": 100,
    "layout": "NHWC",
    "method": "mse",
    "sha256": "..."
  },
  "compile": {
    "sdk_version": "...",
    "compiler_version": "...",
    "target": "gen2",
    "mpk_sha256": "..."
  },
  "benchmark": {
    "device": "...",
    "runtime": "...",
    "precision": "int8",
    "provenance": "measured_hardware",
    "latency_ms": {
      "p50": null,
      "p95": null,
      "p99": null
    },
    "power": {
      "status": "unavailable"
    }
  }
}
```

Null or unavailable values are valid and honest. Fabricated values are not.

---

## 17. Testing Strategy

### Unit tests

- Configuration parsing.
- Database models and migrations.
- Provenance validation.
- Dataset manifest validation.
- Calibration selection determinism.
- Result import validation.
- Report generation.

### Integration tests

- FastAPI endpoints.
- Job lifecycle, cancellation, and restart recovery.
- SSE event delivery.
- Artifact checksum verification.
- Mock adapter end-to-end experiment.

### Frontend tests

- Component rendering.
- Provenance badges.
- Empty and unavailable states.
- Experiment comparison views.

### Hardware tests

- Opt-in only.
- Read-only audit first.
- Mock adapter used by default in CI.
- Real SiMa tests produce a result bundle, not silent database writes.

### Quality gates

- `pytest` passes.
- Frontend build passes.
- Lint/format checks pass.
- No secrets detected.
- No fabricated benchmark fixtures in production paths.

---

## 18. Security Model

ATLAS-Q is a local development tool, but it handles sensitive infrastructure and potentially proprietary models.

- Backend binds to localhost by default.
- No authentication is assumed in the first local release; deployment beyond localhost requires a security review.
- Shell commands are constructed from validated arguments, not raw user strings.
- Uploaded artifacts are checksummed and size-limited.
- Path traversal is blocked for dataset and artifact operations.
- SSH keys are referenced by path or agent, never stored in the database.
- Logs redact credentials and tokens.
- Remote commands are allowlisted.
- State-changing SiMa operations require explicit confirmation.
- Imported results are treated as untrusted input until schema validation passes.

---

## 19. Risks and Limitations

### Dataset limitations

- FaultSeg covers wheel conditions, not the full `wheel / bogie / spring / door` taxonomy.
- BogieSeg is restricted and cannot be used without access.
- A unified multi-component dataset must be supplied if that taxonomy is required.
- Class imbalance and label quality must be measured, not assumed.
- The official valid/test splits are very small (17 and 9 images), so metrics have high variance.
- Discoloration is absent from the test split; its test AP is reported as unavailable.

### Model limitations

- YOLOv8n is a small detector; accuracy may be limited on small defects.
- High-resolution source images require downscaling to 640, which can hide small defects.
- ONNX export does not guarantee accelerator compatibility.
- Graph surgery is deferred for the baseline; a compiler-rejected head would require a new cut variant and parity check.
- Calibration sets contain 100 images each; larger or more representative sets may improve INT8 accuracy.

### Hardware limitations

- No SiMa SDK or hardware access on the development workstation.
- Actual DevKit revision and SDK versions are unverified.
- Documented versions may not match the installed system.
- Operator support, INT8/BF16 support, and memory fit must be tested.
- Power telemetry may be unavailable or require Sentinel configuration.
- The desktop GPU is not representative of Modalix performance.

### Environment limitations

- Python 3.13 may expose package compatibility issues.
- The GPU has only 4 GB VRAM, limiting batch size and model size.
- RAR extraction may require an additional tool on Windows.
- Network access may be required to download datasets and packages.

### Measurement limitations

- Laptop thermal throttling affects desktop results.
- Wall power cannot be measured from software alone.
- Batch size and preprocessing strongly affect throughput.
- Model-only latency can misleadingly exclude pipeline costs.

---

## 20. Milestones and Status

| Milestone | Description | Status |
| --- | --- | --- |
| M0 | Environment audit, SDK research, dataset selection, architecture, README | Complete |
| M1 | Repository scaffold, config, database, job system, API foundation, dashboard shell | Complete |
| M2 | FaultSeg download/validation, YOLOv8n training, evaluation, ONNX export/parity | Complete |
| M3 | Calibration sets, quantization configs, ONNX inspection, SiMa handoff scripts, mock compile | Complete (local) |
| M4 | Desktop benchmarks, result import, comparison UI, provenance enforcement | Complete (local) |
| M5 | Reports, runbooks, tests, final verification, git push | Complete (local) |

### M0 completion notes

- Workstation environment audited.
- SiMa documentation reviewed.
- BogieSeg access restriction identified.
- FaultSeg selected as the open training dataset.
- Project architecture and milestones defined.
- No SiMa credentials collected or used.
- No SiMa measurements exist yet.

### M1 completion notes

- Python package, backend package, dashboard package, configs, docs, and scripts directories created.
- FastAPI app with health, system info, hardware, datasets, models, and jobs routes.
- SQLite/SQLAlchemy schema plus Alembic initial migration.
- Persistent job records with in-process execution, progress updates, cancellation, and restart recovery.
- Hardware adapter registry with desktop, mock, import, and disabled remote adapters.
- Dashboard shell with 13 routes, provenance badges, hardware audits, dataset registration, and live job overview.
- Backend tests pass; frontend production build passes; Ruff checks pass.

### M2 completion notes

- FaultSeg TXT export downloaded and MD5-verified (`99a71d1aa571d3424ce8c98a2febb39a`).
- Polygons converted to normalized YOLO detection boxes; no invalid lines were skipped.
- Prepared dataset contains 829 images and 2,565 boxes across the provided train/valid/test splits.
- YOLOv8n trained for 50 epochs at 640 px, batch 16, seed 42 on the RTX 3050 Ti.
- Desktop validation metrics (headline): mAP50 0.952, mAP50-95 0.687, precision 0.906, recall 0.875.
- Desktop test metrics (9 images, Discoloration absent; high variance): mAP50 0.918, mAP50-95 0.661, precision 0.977, recall 0.857.
- Best checkpoint and ONNX artifact recorded with SHA256 hashes and reproducibility manifests.
- ONNX opset 17 export verified against PyTorch: max abs diff 8.24e-4, tolerance 1e-3.
- ONNX Runtime CPU validation: mAP50 0.909, mAP50-95 0.657.
- No SiMa compile or hardware measurement has been claimed.

### M3 completion notes

- Calibration sets A/B/C generated with 100 training images each, seed 42.
- Defect boxes per set: A 218, B 543, C 198; images with defects: A 84, B 100, C 90.
- NHWC `uint8` tensors exported as `(100, 640, 640, 3)` with manifests and SHA256 hashes.
- INT8 A/B/C and BF16-preview request configs generated in `configs/quantization`.
- ONNX inspected: 263 nodes, opset 17, fixed input/output, no NMS, two nearest-neighbor `Resize` nodes.
- Graph cut deferred because the baseline output is already a raw detection tensor and no NMS is present.
- SiMa handoff scripts added: read-only audit, environment file, compile dry-run/mock/execute, benchmark, and collection.
- Compile wrappers never guess a compiler command; real execution requires `SIMA_COMPILE_CMD` and `--ack`.
- Mock compile writes `provenance=mock`, `status=simulated`, no MPK, and no metrics.
- Benchmark records stay `provenance=unavailable` unless the user passes `--confirm-hardware`.
- Local suite: 28 tests pass; Ruff passes; dashboard production build passes.
- No SiMa compile, MPK, or hardware benchmark has been claimed.

### M4 completion notes

- Added a model-only desktop benchmark harness for ONNX Runtime and PyTorch with warmup, configurable iterations, batch size, threads, and NHWC calibration-tensor input.
- Bundles always report `measured_desktop`; power stays `unavailable` and accuracy stays `not_measured` unless separately evidenced.
- Added the versioned `atlasq.result_bundle/v1` schema with strict provenance rules, raw latency samples, attestation, canonical hashing, and duplicate detection.
- `measured_hardware` import is gated on SiMa device identity, on-device attestation, exact command, log SHA256, SDK version, and runtime version.
- Added idempotent workspace sync for datasets, model artifacts, calibration manifests, quantization configs, compile records, and result bundles.
- Added calibration, quantization, compilation, benchmark, experiment, and result-import API routes plus startup sync.
- Added Alembic migration `b7c1d2e4f5a6` for `calibration_sets`, `quantization_runs`, and `compilation_runs`.
- Dashboard pages for Models, Calibration, Quantization, Compilation, Benchmarks, and Experiments now consume real records and enforce provenance in their presentation.
- Local suite: 67 tests pass; Ruff passes; dashboard production build passes.
- No SiMa compile, MPK, or hardware benchmark has been claimed. ONNX Runtime on this workstation exposes only CPU and Azure providers; PyTorch CUDA remains available.

### M5 completion notes

- Added `src/atlasq/reports` with one evidence payload rendered as JSON, CSV, Markdown, and HTML.
- Every renderer repeats provenance, device, runtime, model SHA256, bundle SHA256, and the limitations that apply; a report with no hardware run says so explicitly in all four formats.
- Added a limitations builder that names missing hardware evidence, desktop-only runs, missing MPKs, and mock/unavailable compile records.
- Added a stable evidence digest over the canonical bundles in a report, surfaced as `X-Atlasq-Evidence-Digest` on exports.
- Added `GET /api/reports/summary`, `GET /api/reports/export?format=...`, and `GET /api/reports/formats`; exports are also written to `artifacts/reports/`.
- Added `scripts/reports/export_report.py` and `make report`.
- Added the Reports dashboard page with export cards, evidence digest, and the current limitation list.
- Added `docs/SIMA_HANDOFF_RUNBOOK.md` (audit → setup → compile → benchmark → import → report, with checklists and failure modes) and `docs/OPERATIONS_RUNBOOK.md` (environment, migrations, sync, benchmarks, imports, reports, git hygiene, troubleshooting).
- Pinned `http.version=HTTP/1.1` locally after an HTTP/2 push stalled; pushes now complete.
- Local suite: 81 tests pass; Ruff passes; dashboard production build passes (299 kB JS).
- No SiMa compile, MPK, or hardware benchmark has been claimed.

### M6 completion notes (evidence validation and real pages)

- Re-ran `scripts/training/evaluate.py` on the test split: every metric, per-class score, and confusion matrix reproduced the stored values exactly, confirming the checkpoint and metrics are reproducible.
- Verified the shipped `artifacts/models/faultseg_yolov8n_best.pt` is byte-identical (SHA256 `a2b0510d…`) to `runs/detect/faultseg_yolov8n/weights/best.pt`.
- Added an equal-configuration CUDA benchmark (`pytorch 2.6.0+cu124`, 10 warmup, 100 iterations) and re-ran the CPU ONNX benchmark with the same settings. p50: CPU 118.17 ms vs GPU 13.59 ms (8.69x). The earlier 101.50 ms CPU figure used only 5 iterations and is not directly comparable.
- Replaced the Training, Deployment, and Settings placeholders with pages backed by real data; removed `PlaceholderPage`, so no route is a stub any more.
- Added `src/atlasq/training` (reads `results.csv`, `args.yaml`, best checkpoint hash, plots, and evaluation JSON), `src/atlasq/deployment` (readiness derived from the DevKit audit, compile records, and MPK presence), and routes `GET /api/training/runs`, `GET /api/training/runs/plots/{start}-{end}`, `GET /api/deployment/readiness`, `GET /api/settings`, `GET /api/settings/versions`.
- Settings masks SSH key material; only "set" or "not set" is returned.
- Fixed the Experiments comparison: the right-hand fallback previously resolved to `data[1]`, which is `undefined` with a single experiment, leaving the whole right column as `n/a`. It now never resolves to the same experiment as the left column.
- The persisted DevKit audit in `artifacts/sima/audit` was captured on this Windows workstation, not on a DevKit (17 of 21 probes failed, no SiMa SDK). The Deployment page reports that explicitly rather than presenting it as a hardware audit.
- Local suite: 105 tests pass; Ruff passes; dashboard production build passes (320 kB JS).
- Still no SiMa compile, MPK, or hardware benchmark has been claimed.

---

## 21. What Happens Next

### Immediate next step

Run the handoff on real hardware, following [`docs/SIMA_HANDOFF_RUNBOOK.md`](docs/SIMA_HANDOFF_RUNBOOK.md):

1. Clone on the SiMa build host and run the read-only audit.
2. Confirm SDK/compiler/runtime versions and record them.
3. Compile INT8 A/B/C with the verified command; perform the BF16 check if supported.
4. Deploy and run Modalix benchmarks.
5. Build an attested `atlasq.result_bundle/v1`, import it, and generate reports.
6. Compare A/B/C and desktop-vs-hardware in **Experiments**, then export and share.

### Known gaps (deliberately unclaimed)

1. No SiMa compile, MPK, or hardware measurement exists.
2. Desktop benchmarks are model-only; pipeline stages (decode, preprocess, postprocess) are not yet measured.
3. Accuracy is not evaluated on Modalix and is not attached to benchmark bundles.
4. Power and energy remain `unavailable` everywhere; no telemetry source has been read.
5. Deployment (MPK staging onto the DevKit) has no verified, documented procedure yet.
6. Report exports always describe the whole local database; per-experiment filtering is not implemented.
7. The Training page is read-only; training jobs cannot be launched from the UI (`POST /api/training/runs` is not implemented).
8. `Discoloration` has no instances in the test split, so its AP is undefined, not zero, and it is reported as such.
9. The DevKit audit on disk came from this Windows host, not a DevKit, and must be replaced after the handoff.
10. `make` is not available on this Windows workstation; run the documented `python` and `npm` commands directly.

### After local build

The user clones the repository onto the SiMa build host and runs the read-only audit. We then:

1. Confirm SDK/compiler/runtime versions.
2. Adjust the handoff scripts if needed.
3. Compile INT8 calibration variants.
4. Run Modalix benchmarks.
5. Import results and generate reports.

### User decisions still open

- Whether the trained baseline should remain FaultSeg wheel-condition classes or wait for a unified `wheel / bogie / spring / door` dataset.
- Whether to use an available BogieSeg access request.
- Final code license.
- Whether SiMa remote execution should remain disabled by default.

---

## 22. Open Decisions

| Decision | Current default | Needs confirmation |
| --- | --- | --- |
| Trained model taxonomy | FaultSeg four wheel-condition classes | Yes, if a unified component dataset is required |
| Primary calibration method | MSE | Yes, after compiler testing |
| Calibration set size | 100 images per set | Yes, after SiMa accuracy tests |
| BF16 support | Preview only | Yes, after SDK audit |
| Graph cut | Deferred; not required for baseline (no NMS in graph) | Yes, if the compiler rejects head ops |
| SiMa remote adapter | Disabled | Yes, before enabling |
| Code license | TBD | Yes |
| Desktop benchmark scope | Model-only (harness) ; pipeline stages planned | No |
| Result bundle schema | `atlasq.result_bundle/v1`, canonical SHA256 dedupe | Yes, on schema-breaking changes |
| Report schema | `atlasq.report/v1`, generated from the DB at export time | Yes, if per-experiment filtering or archival snapshots are required |

---

## 23. Glossary

| Term | Meaning |
| --- | --- |
| AFE | SiMa.ai model import, quantization, and compilation APIs. |
| APU | Application processor on the Modalix MLSoC. |
| BF16 | BFloat16 numerical precision. |
| Calibration | Representative data used to determine quantization parameters. |
| CVU | Computer Vision Unit on the Modalix MLSoC. |
| INT8 | 8-bit integer quantization. |
| ISP | Image Signal Processor. |
| MLA | Machine Learning Accelerator. |
| MLSoC | Machine Learning System on Chip. |
| MPK | SiMa.ai packaged model/application artifact. |
| Neat | SiMa.ai runtime and pipeline framework. |
| NHWC | Tensor layout: batch, height, width, channels. |
| NCHW | Tensor layout: batch, channels, height, width. |
| ONNX | Open Neural Network Exchange model format. |
| Palette | SiMa.ai containerized SDK environment. |
| Provenance | Evidence label describing how a result was produced. |
| pyneat | Python interface to SiMa.ai Neat. |
| SSE | Server-Sent Events, used for live job progress. |
| Sentinel | SiMa.ai board telemetry service. |

---

## 24. Acknowledgements

- SiMa.ai documentation for Palette, ModelSDK, Neat, pyneat, and Modalix hardware details.
- Ultralytics for YOLOv8 tooling.
- The FaultSeg authors and Zenodo for the open wheel-defect dataset.
- The BogieSeg authors for documenting the dataset; its files remain restricted.

---

## Status Summary

ATLAS-Q now has a working M1 foundation, a measured M2 desktop baseline, a locally complete M3 handoff package, a locally complete M4 evidence pipeline, and a locally complete M5 reporting layer: prepared FaultSeg data, a trained YOLOv8n checkpoint, verified ONNX export, calibration sets A/B/C with NHWC tensors, quantization request configs, ONNX inspection, safe SiMa audit/compile/benchmark wrappers, a repeatable desktop benchmark harness, a versioned result-bundle schema with enforced provenance, idempotent workspace sync, result import, evidence-preserving reports in four formats, operator runbooks, and dashboard pages for models, calibration, quantization, compilation, benchmarks, experiments, and reports. The next concrete deliverable is a real SiMa handoff: audit the host, compile INT8 A/B/C, benchmark on Modalix, and import attested results. No SiMa performance claims will be made until those measurements exist.
