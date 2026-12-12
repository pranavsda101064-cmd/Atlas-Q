# SiMa Modalix Handoff and Operations Runbook

This runbook is the operator checklist for taking ATLAS-Q from a local workstation to real SiMa Modalix measurements. It assumes the repository at <https://github.com/pranavsda101064-cmd/Atlas-Q>.

**Read this first.** As of the current commit, no SiMa compile, MPK, or hardware measurement exists. Every claim below is a procedure, not a result. Until you personally run steps 4 and 6 and import the bundle in step 7, ATLAS-Q holds only `measured_desktop` evidence, and reports will say so explicitly.

## 0. Invariants

| Rule | Why |
| --- | --- |
| Never label anything `measured_hardware` without an on-device run. | The result schema rejects such bundles; the collector refuses to create them without `--confirm-hardware`. |
| Never guess a compiler or benchmark command. | Wrappers require `SIMA_COMPILE_CMD` / `SIMA_BENCHMARK_CMD` from your verified audit. |
| Never commit credentials, keys, or board serials. | Command text and logs are written to `artifacts/`, which is gitignored. |
| Mock output stays `provenance=mock`. | Easily confused with a real compile later; the dashboard banners on it. |
| Report only what the bundle proves. | `python scripts/reports/export_report.py` states limitations automatically. |

## 1. Prepare the local handoff package (workstation)

```powershell
make test              # expect the full suite to pass before handing off
make lint
make sync              # register manifests/configs/results in SQLite
make benchmark-desktop # optional: refresh the desktop reference bundle
python scripts/reports/export_report.py --format markdown --format json
```

Commit and push anything you generated that belongs in the handoff (`configs/`, `artifacts/models/*manifest*.json`, `artifacts/sima/*/compile_request.json`). Calibration images, tensors, checkpoints, ONNX files, and `atlasq.db` stay out of git.

## 2. Clone on the SiMa build host

```bash
git clone https://github.com/pranavsda101064-cmd/Atlas-Q.git
cd Atlas-Q
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
```

Keep this shell as the reference shell. Record `python --version` and `git rev-parse HEAD` in your notes or handoff log.

## 3. Read-only audit (do not skip)

```bash
python scripts/sima/00_audit_devkit.py --timeout 30
```

Output lands in `artifacts/sima/audit/devkit_audit_<timestamp>.{json,txt}`.

Record and attach to the handoff log:

- [ ] OS, kernel, architecture.
- [ ] `sima-cli` present and its version.
- [ ] SDK / Palette / ModelSDK versions and install location.
- [ ] Compiler binary name and `--help` output.
- [ ] On-device runtime version (Neat/pyneat) and how a model is launched.
- [ ] Container runtime availability (Docker or Podman).
- [ ] DevKit model name, transport (Ethernet/USB), and IP/hostname.

If `sima-cli` is missing, stop. Follow the official SiMa setup instructions. Do not improvise a compile command.

## 4. Environment file and compile

```bash
python scripts/sima/10_setup_palette.py            # writes artifacts/sima/setup_env.sh
. artifacts/sima/setup_env.sh
python scripts/sima/10_setup_palette.py --execute  # verify discovery in this shell
```

Regenerate any inputs missing from the clone (each dataset/calibration step also regenerates the request configs):

```bash
python scripts/datasets/prepare_faultseg.py --data-root data/faultseg
python scripts/calibration/make_calibration_sets.py
python scripts/quantization/make_experiment_configs.py
```

Dry-run each variant, then mock (optional), then real compile **only** with a verified command:

```bash
for v in a b c; do
  python scripts/sima/20_compile_int8.py --config configs/quantization/faultseg_yolov8n_int8_${v}.yaml
done

export SIMA_COMPILE_CMD='<verified compiler command using ATLASQ_* variables>'
for v in a b c; do
  python scripts/sima/20_compile_int8.py \
    --config configs/quantization/faultseg_yolov8n_int8_${v}.yaml \
    --execute --ack
done
```

Expected per-variant output: `artifacts/sima/compile/faultseg_yolov8n_int8_<v>_<timestamp>/` containing `request_config.yaml`, `compile_request.json`, and `compile.log`. On success the same `compile_request.json` gains `status: "succeeded"` and an `mpk` list with each artifact's path, SHA256, and size. There is no separate `compile_manifest.json` unless your compiler produces one.

Checklist before moving on:

- [ ] Compiler exit code 0 for each variant (`exit_code` in `compile_request.json`).
- [ ] `status` is `succeeded` and the `mpk` list is non-empty.
- [ ] Each MPK has a recorded SHA256 and a non-trivial size.
- [ ] Compiler log scanned for operator fallbacks, particularly `Resize`.
- [ ] If the compiler rejects an operator, record it. A graph cut is the documented fallback and must be parity-checked before it is used.

If BF16 support is unconfirmed, leave `faultseg_yolov8n_bf16_preview.yaml` uncompiled and say so.

## 5. Deploy

The deployment step is environment-specific. Confirm the official procedure during the audit and record it in your handoff log. Whatever it is, afterwards verify:

- [ ] The model loads through the documented runtime.
- [ ] An inference on a known image returns the raw `[1, 8, 8400]` tensor without error.
- [ ] Postprocessing (conf/NMS) runs where you expect it to run (host or device).

## 6. Benchmark on device

```bash
export SIMA_BENCHMARK_CMD='<verified on-device benchmark command>'
python scripts/sima/30_benchmark_board.py \
  --mpk <path-to-mpk> \
  --execute --ack --confirm-hardware
```

Notes:

- Without `--confirm-hardware`, the record stays `provenance=unavailable`.
- ATLAS-Q does not parse device output or invent metrics. Pass `--metrics metrics.json` with values you extracted from the device yourself; it is stored with a SHA256 and a provenance label.
- Power and energy are only valid from real telemetry (Sentinel or equivalent). If you cannot read it, leave power `unavailable`.
- Run at least 30 warm iterations before the timed loop, and keep a note of the thermal state.

## 7. Collect and import

```bash
python scripts/sima/40_collect_results.py
```

Then produce an `atlasq.result_bundle/v1` JSON. The bundle must include:

- `provenance: "measured_hardware"`, a `device` block with kind `sima` plus `name`/`accelerator`, `sdk_version`, and `runtime_version` describing the DevKit that produced the numbers.
- `attestation.on_device: true`, `attestation.command` (the exact invocation), `attestation.log_sha256` (64 hex characters of the saved on-device log), `attestation.sdk_version`, and `attestation.runtime_version`.
- `model.sha256` matching the compiled ONNX/MPK lineage.
- Raw `latency.samples_ms` (not only percentiles) and `latency.count` equal to the sample count.
- `power.status: "unavailable"` unless telemetry exists.

The handoff scripts record compile and benchmark *requests*, not a measurement bundle, so they do not emit the `attestation` block. Build it yourself from the device-side log and version output; the validator checks each field above and rejects the bundle if one is missing.

Import on the workstation:

```powershell
python scripts/benchmarks/import_result.py artifacts/results/sima/benchmark_bundle.json
```

Or use **Benchmarks → Import result bundle** in the dashboard, pasting the JSON or giving a path inside the repository.

Expected: `imported: bench_...` with `provenance: measured_hardware`. A validation error here is a real finding. Fix the bundle, do not relax the schema.

## 8. Report and verify

```powershell
python scripts/reports/export_report.py --format markdown --format html --format csv --format json
```

Check before sharing:

- [ ] Summary shows `measured_hardware` > 0.
- [ ] Every run lists a model SHA256 and bundle SHA256.
- [ ] Limitations section names anything still missing (for example, no MPK or no power telemetry).
- [ ] The evidence digest in the header/artifact matches the database snapshot you exported.
- [ ] Dashboard **Experiments** compares A/B/C side by side with the correct provenance badges.

## Troubleshooting

| Symptom | Meaning | Action |
| --- | --- | --- |
| `measured_hardware requires attestation.on_device=true` | Bundle claims hardware without proof | Add real attestation from the device run |
| `device.kind='sima'` validation error | Bundle still says `desktop` | Fix the device block rather than the label |
| Import says `already imported` | Same canonical bundle already stored | Expected on re-sync; regenerate the bundle if numbers changed |
| `No MPK produced` banner on Compilation | Only requests or mock manifests exist | Compile with the verified command |
| Report says "No measured_hardware runs" | No attested bundle imported yet | Complete steps 6–7 |
