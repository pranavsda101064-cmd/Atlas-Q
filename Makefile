.PHONY: install serve test lint format web build-web data train eval export verify-onnx eval-onnx calibration quant-configs inspect-onnx sima-audit sima-setup sima-compile-dry sima-mock sima-collect benchmark-desktop benchmark-import sync report

install:
	python -m pip install -e ".[dev]"

serve:
	python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000

test:
	python -m pytest

lint:
	python -m ruff check .

format:
	python -m ruff format .

web:
	cd dashboard && npm run dev

build-web:
	cd dashboard && npm run build

data:
	python scripts/datasets/prepare_faultseg.py --data-root data/faultseg

train:
	python scripts/training/train_faultseg.py --epochs 50 --batch 16

eval:
	python scripts/training/evaluate.py

export:
	python scripts/training/export_onnx.py

verify-onnx:
	python scripts/training/verify_onnx.py

eval-onnx:
	python scripts/training/evaluate_onnx.py

calibration:
	python scripts/calibration/make_calibration_sets.py

quant-configs:
	python scripts/quantization/make_experiment_configs.py

inspect-onnx:
	python scripts/quantization/inspect_onnx.py

sima-audit:
	python scripts/sima/00_audit_devkit.py

sima-setup:
	python scripts/sima/10_setup_palette.py

sima-compile-dry:
	python scripts/sima/20_compile_int8.py

sima-mock:
	python scripts/sima/20_compile_int8.py --mock

sima-collect:
	python scripts/sima/40_collect_results.py

benchmark-desktop:
	python scripts/benchmarks/run_desktop_benchmark.py --model artifacts/models/faultseg_yolov8n.onnx --runtime onnxruntime --device cpu --iterations 100 --register

benchmark-import:
	python scripts/benchmarks/import_result.py "$(BUNDLE)"

sync:
	python scripts/benchmarks/sync_workspace.py

report:
	python scripts/reports/export_report.py --format markdown --format json --format csv --format html
