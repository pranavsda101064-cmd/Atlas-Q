# ATLAS-Q Operations Runbook

Day-to-day operation of the local workstation: environment, data, models, benchmarking, reports, the dashboard, and the database. For the SiMa hardware handoff, see [`SIMA_HANDOFF_RUNBOOK.md`](./SIMA_HANDOFF_RUNBOOK.md).

The governing rule of this project: **a number is only as strong as its provenance label.** Never edit a record's provenance to make a report look better. Fix the measurement instead.

## 1. Environment

```powershell
# one-time
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
cd dashboard; npm install; cd ..

# every session
.\.venv\Scripts\Activate.ps1
```

Requires Python 3.11+ (validated on 3.13), Node 20+ (validated on 25.9). CUDA PyTorch is optional. ONNX Runtime CPU is enough for desktop benchmarks.

Sanity check:

```powershell
atlasq version       # installed console script; prints 0.1.0
make test
make lint
```

## 2. Database and migrations

SQLite lives at `atlasq.db` (gitignored) and is configured through `ATLASQ_DATABASE_URL`.

```powershell
alembic upgrade head          # apply migrations
alembic current               # show the applied revision
alembic history --verbose     # list revisions
```

The app also calls `create_all()` at startup for convenience, but migrations are the source of truth for schema changes. If a table looks stale after a schema change:

```powershell
# destructive, local only: back up first
Copy-Item atlasq.db atlasq.db.bak
# drop the affected tables, then:
alembic upgrade head
make sync
```

`make sync` rebuilds rows from the manifests and artifacts on disk, which is why dropping *derived* tables (calibration, quantization, compilation, benchmark) is safe. Dropping `experiments` loses manual notes.

## 3. Startup and auto-sync

The backend syncs workspace artifacts into SQLite on startup when `ATLASQ_SYNC_ON_STARTUP=true` (default). Sync is idempotent and upserts by natural key.

```powershell
make serve     # http://127.0.0.1:8000
make web       # http://127.0.0.1:5173
```

If startup sync fails, the API still starts and `/api/system/info` reports the warning. Trigger it manually:

```powershell
curl -X POST http://127.0.0.1:8000/api/system/sync
# or: make sync
```

Disable auto-sync for tests or a read-only demo with `ATLASQ_SYNC_ON_STARTUP=false`.

## 4. Regenerating data, models, and configs

Order matters; each step consumes the previous one's output.

```powershell
make data          # download/prepare FaultSeg into data/faultseg
make train         # YOLOv8n checkpoint into artifacts/models
make eval
make export        # ONNX opset 17
make verify-onnx   # parity check, expect max abs diff < 0.001
make eval-onnx
make calibration   # calibration sets A/B/C + NHWC uint8 tensors
make quant-configs # configs/quantization/faultseg_yolov8n_int8_{a,b,c}.yaml
make inspect-onnx  # node/opset inventory used by the Compilation page
make sync
```

Expected invariants after a clean regeneration (verified in M3/M4):

| Item | Expected |
| --- | --- |
| ONNX opset | 17 |
| Input / output | `[1,3,640,640]` / `[1,8,8400]` |
| Calibration tensor layout | NHWC `(100,640,640,3)` `uint8` |
| Calibration sets | A (218 boxes), B (543), C (198) |
| Per-set selection hash | `35081aa0…`, `c89ea958…`, `274b4aa7…` |

Hashes change only if the underlying split or code changes. Treat a changed hash as a finding, not noise.

## 5. Desktop benchmarks

```powershell
make benchmark-desktop
```

Runs 100 iterations of ONNX Runtime CPU on `artifacts/models/faultseg_yolov8n.onnx`, writes a bundle under `artifacts/results/desktop/`, and registers it (`--register`). Equivalent explicit form:

```powershell
python scripts/benchmarks/run_desktop_benchmark.py `
  --model artifacts/models/faultseg_yolov8n.onnx `
  --runtime onnxruntime --device cpu --iterations 100 --register
```

PyTorch CUDA variant:

```powershell
python scripts/benchmarks/run_desktop_benchmark.py `
  --model artifacts/models/faultseg_yolov8n_best.pt `
  --runtime pytorch --device cuda --iterations 100 --register
```

These produce `measured_desktop`. They are a reference baseline for the model, not Modalix evidence. The bundle records `power.status: "unavailable"` because no telemetry is read.

## 6. Importing result bundles

```powershell
make benchmark-import BUNDLE=artifacts/results/sima/benchmark_bundle.json
```

or

```powershell
python scripts/benchmarks/import_result.py artifacts/results/sima/benchmark_bundle.json
```

Schema: `atlasq.result_bundle/v1`. Validation is strict on purpose:

- `measured_hardware` requires `attestation.on_device=true`, a non-empty `command`, a 64-hex `log_sha256`, and both SDK and runtime versions.
- A bundle cannot claim both `desktop` and `sima` device kinds.
- `latency.count` must equal the number of raw samples when samples are supplied.
- Unknown top-level keys are preserved, not silently dropped.
- Re-importing the same canonical bundle is a no-op (`already imported`), not a duplicate row.

A 422 response lists the exact field path. Fix the bundle; do not loosen the schema.

The dashboard equivalent is **Benchmarks → Import result bundle** (paste JSON or give a repo-relative path).

## 7. Reports

```powershell
make report
# writes artifacts/reports/latest/atlasq_report.{md,json,csv,html}
```

API: `GET /api/reports/summary` and `GET /api/reports/export?format=markdown|json|csv|html`. Each export is also written under `artifacts/reports/` and returns `X-Atlasq-Evidence-Digest`, a stable digest of the canonical bundles included.

Report guarantees:

- Runs are ordered strongest evidence first.
- Every row carries provenance, device, runtime, model SHA256, and bundle SHA256.
- The limitations section names missing hardware runs, desktop-only results, missing MPKs, and mock/unavailable compile records.
- A report with no `measured_hardware` run says so in bold terms in every format.

If the digest changes between two exports of the same data, something re-imported or mutated a bundle. Investigate before sharing.

## 8. Dashboard surfaces

| Page | Backing endpoint | What it should show right now |
| --- | --- | --- |
| Models | `/api/models` | ONNX + PT artifacts, parity result |
| Calibration | `/api/calibration/sets` | A/B/C with hashes and class totals |
| Quantization | `/api/quantization/runs` | 4 configs, all `unavailable` |
| Compilation | `/api/compilation/runs`, `/api/compilation/inspection` | Request/mock records, 0 MPKs |
| Benchmarks | `/api/benchmarks/runs` | Desktop runs, hardware count 0 |
| Experiments | `/api/experiments` | A/B/C-selectable side-by-side compare |
| Reports | `/api/reports/*` | Export cards, evidence digest, current limitations |

Any deviation from the right-hand column is worth explaining before a demo.

## 9. Jobs

`/api/jobs` is a lightweight local orchestrator: create, list, poll events, cancel. Jobs are not the provenance mechanism; lifecycle state (`queued/running/succeeded/failed/cancelled`) is deliberately separate from provenance.

## 10. Tests and the definition of done

```powershell
make test                  # pytest
make lint                  # ruff check .
cd dashboard; npm run build; cd ..   # tsc + vite
```

All three must pass before any commit that claims a milestone. For dashboard changes, also load the affected pages against a running backend; a passing `tsc` does not prove the data renders.

## 11. Git hygiene

Committed: source, tests, configs, manifests, small model metadata, request records, docs.
Never committed: `data/`, `artifacts/` payloads, calibration tensors/images, `*.pt`, `*.onnx`, `*.tar.gz` (MPKs), `atlasq.db`, logs, `runs/`.

If a handoff file is ignored by pattern (for example a manifest under `artifacts/`), stage it explicitly:

```powershell
git add -f artifacts/sima/compile/<run>/compile_request.json
```

Before committing, confirm nothing large or sensitive slipped in:

```powershell
git status
git diff --cached --stat
```

Version checks use HTTP/1.1 to avoid stalls on some networks:

```powershell
git config --local http.version HTTP/1.1
```

## 12. Troubleshooting

| Symptom | Likely cause | Action |
| --- | --- | --- |
| `422` on import with a field path | Bundle violates the schema | Fix that field; the message names it |
| Empty dashboard lists | Backend up, DB not synced | `make sync`, reload |
| `calibration_sets` missing after a schema change | Table dropped without migration | `alembic upgrade head`, then `make sync` |
| ONNX parity check fails | Export drift or wrong opset | Re-export; do not benchmark a failing export |
| Desktop benchmark reports `n/a` latency | Runtime error or zero samples | Check the bundle's `warnings`/`notes` |
| Report says "No measured_hardware runs" | Expected until SiMa import | Complete the SiMa runbook, steps 6–7 |
| Push hangs | HTTP/2 negotiation | `git -c http.version=HTTP/1.1 push` |
| Credential helper returns nothing | Stale helper cache | Run `git credential fill` once, then retry the push |
