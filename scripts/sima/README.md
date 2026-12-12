# SiMa Handoff Scripts

These scripts prepare and record a SiMa Modalix handoff. They are intentionally conservative:

- No SSH credentials are collected.
- No package is installed automatically.
- No compiler or benchmark command is guessed.
- No result is labeled `measured_hardware` unless the user explicitly confirms an on-device run.
- Mock records are labeled `mock` and never contain a fake MPK.

Run these on the SiMa build host after cloning the repository. The local workstation cannot verify SiMa toolchain behavior.

## Prerequisites

```bash
cd Atlas-Q
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
```

At minimum the scripts need Python 3.11+ plus the base dependencies (`PyYAML`, `numpy`, `Pillow`).

Do not put passwords, tokens, or keys directly in `SIMA_COMPILE_CMD` or `SIMA_BENCHMARK_CMD`. Reference environment variables or a credential helper instead. Command text is written to the run log and request record.

If calibration tensors or images are not present in the clone, regenerate them before compiling:

```bash
python scripts/datasets/prepare_faultseg.py --data-root data/faultseg
python scripts/calibration/make_calibration_sets.py
python scripts/quantization/make_experiment_configs.py
```

The calibration tensors are large and are not committed. The model, metrics, manifests, and request configs are committed for handoff.

## 1. Read-only audit

```bash
python scripts/sima/00_audit_devkit.py --timeout 30
```

Writes `artifacts/sima/audit/devkit_audit_<timestamp>.json` and `.txt`. It inspects the OS, CPU, memory, storage, devices, network, `sima-cli`, Docker/Podman, SDK directories, and Python packages. It does not modify the board.

Review the audit before changing anything. Confirm the real SDK, compiler, runtime, and `sima-cli` versions.

## 2. Environment file

```bash
python scripts/sima/10_setup_palette.py
```

Writes `artifacts/sima/setup_env.sh` and `setup.json`. It only adds existing SDK `bin`, `lib`, and `python` directories to environment variables. It does not install or update packages.

To verify tool discovery in the current process:

```bash
python scripts/sima/10_setup_palette.py --execute
```

If `sima-cli` is still missing, stop and follow the official SiMa setup instructions. Do not guess a setup command.

## 3. Compile

Dry-run the validated request:

```bash
python scripts/sima/20_compile_int8.py \
  --config configs/quantization/faultseg_yolov8n_int8_a.yaml
```

This checks the ONNX, calibration tensor, calibration manifest, and SHA256 values, then writes `compile_request.json`. It does not compile anything.

Write a clearly labeled mock manifest:

```bash
python scripts/sima/20_compile_int8.py --mock \
  --config configs/quantization/faultseg_yolov8n_int8_a.yaml
```

A mock manifest has `provenance=mock`, `status=simulated`, no MPK, and no metrics.

Real execution requires the exact compiler invocation confirmed by the audit:

```bash
export SIMA_COMPILE_CMD='<verified compiler command using ATLASQ_* variables>'
python scripts/sima/20_compile_int8.py \
  --config configs/quantization/faultseg_yolov8n_int8_a.yaml \
  --execute --ack
```

Available variables:

| Variable | Meaning |
| --- | --- |
| `ATLASQ_CONFIG` | Absolute config path |
| `ATLASQ_OUTPUT` | Absolute compile output directory |
| `ATLASQ_ONNX` | Absolute ONNX path |
| `ATLASQ_TENSOR` | Absolute NHWC calibration tensor path, if present |
| `ATLASQ_CALIBRATION_DIR` | Absolute calibration directory, if present |
| `ATLASQ_IMAGES` | Absolute calibration image directory, if present |
| `ATLASQ_MANIFEST` | Absolute calibration manifest path, if present |
| `ATLASQ_EXPERIMENT` | Experiment name |
| `ATLASQ_PRECISION` | `int8` or `bf16` |

The wrapper succeeds only when the command exits zero and at least one MPK artifact exists. Compile records keep `provenance=unavailable` because a compiler artifact is not a hardware benchmark.

## 4. Benchmark

Dry-run:

```bash
python scripts/sima/30_benchmark_board.py --mpk <path-to-mpk>
```

Real run:

```bash
export SIMA_BENCHMARK_CMD='<verified on-device benchmark command>'
python scripts/sima/30_benchmark_board.py \
  --mpk <path-to-mpk> \
  --metrics <optional-metrics.json> \
  --execute --ack --confirm-hardware
```

Without `--confirm-hardware`, the record keeps `provenance=unavailable` even if the command exits zero. ATLAS-Q does not parse or invent metrics; `--metrics` copies a user-supplied JSON file and records its SHA256.

Benchmark environment variables: `ATLASQ_MPK`, `ATLASQ_OUTPUT`, `ATLASQ_CALIBRATION_DIR`, `ATLASQ_IMAGES`, and `ATLASQ_NAME`.

## 5. Collect

```bash
python scripts/sima/40_collect_results.py
```

Writes `artifacts/sima/handoff_summary.json` with counts, statuses, provenance, warnings, and errors. It never fabricates hardware results.

## Artifact layout

```text
artifacts/sima/
├── audit/devkit_audit_<timestamp>.{json,txt}
├── setup_env.sh
├── setup.json
├── compile/<experiment>_<timestamp>/
│   ├── compile_request.json
│   ├── request_config.yaml
│   ├── compile.log
│   └── mock_compile_manifest.json   # only with --mock
├── benchmark/<name>_<timestamp>/
│   ├── benchmark_request.json
│   ├── benchmark.log
│   └── benchmark_record.json
└── handoff_summary.json
```
