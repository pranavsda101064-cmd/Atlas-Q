from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import yaml

from atlasq.sima.common import environment_snapshot, find_mpk, sha256_file, validate_sha256


def test_find_mpk(tmp_path):
    (tmp_path / "nested").mkdir()
    (tmp_path / "a_mpk.tar.gz").write_bytes(b"a")
    (tmp_path / "b.mpk").write_bytes(b"b")
    (tmp_path / "nested" / "c_mpk.tar.gz").write_bytes(b"c")
    (tmp_path / "notes.txt").write_text("ignored")
    found = find_mpk(tmp_path)
    assert [path.name for path in found] == ["a_mpk.tar.gz", "b.mpk", "c_mpk.tar.gz"]


def test_validate_sha256(tmp_path):
    path = tmp_path / "blob.bin"
    path.write_bytes(b"atlasq")
    digest = sha256_file(path)
    assert validate_sha256(path, digest) == digest
    assert validate_sha256(path, None) == digest
    try:
        validate_sha256(path, "0" * 64)
    except ValueError as exc:
        assert "mismatch" in str(exc)
    else:
        raise AssertionError("expected a mismatch")


def test_environment_snapshot_redacts_secrets(monkeypatch):
    monkeypatch.setenv("SIMA_SDK_DIR", "/opt/sima")
    monkeypatch.setenv("SIMA_API_TOKEN", "secret-value")
    snapshot = environment_snapshot(("SIMA_SDK_DIR", "SIMA_API_TOKEN", "MISSING"))
    assert snapshot == {"SIMA_SDK_DIR": "/opt/sima", "SIMA_API_TOKEN": "<redacted>"}


def test_compile_dry_run(tmp_path):
    repo = Path(__file__).resolve().parents[1]
    onnx = tmp_path / "model.onnx"
    onnx.write_bytes(b"fake-onnx")
    tensor = tmp_path / "calibration.npy"
    tensor.write_bytes(b"fake-tensor")
    calibration_dir = tmp_path / "calibration"
    calibration_dir.mkdir()
    manifest = calibration_dir / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    config = {
        "experiment": {"name": "dry-run-test", "status": "prepared"},
        "model": {"onnx": str(onnx), "sha256": sha256_file(onnx)},
        "precision": "int8",
        "calibration": {
            "tensor": {"path": str(tensor), "sha256": sha256_file(tensor)},
            "manifest": str(manifest),
            "manifest_sha256": sha256_file(manifest),
        },
        "calibration_path": str(calibration_dir),
    }
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    output = tmp_path / "compile"
    completed = subprocess.run(
        [
            sys.executable,
            str(repo / "scripts" / "sima" / "20_compile_int8.py"),
            "--config",
            str(config_path),
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "PYTHONPATH": str(repo / "src") + os.pathsep + str(repo)},
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    request = yaml.safe_load((output / "compile_request.json").read_text(encoding="utf-8"))
    assert request["status"] == "prepared"
    assert request["provenance"] == "unavailable"
    assert request["command"] is None
    assert request["inputs"]["onnx_sha256"] == sha256_file(onnx)
    assert (output / "request_config.yaml").exists()

    mock_output = tmp_path / "mock"
    completed_mock = subprocess.run(
        [
            sys.executable,
            str(repo / "scripts" / "sima" / "20_compile_int8.py"),
            "--config",
            str(config_path),
            "--output",
            str(mock_output),
            "--mock",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "PYTHONPATH": str(repo / "src") + os.pathsep + str(repo)},
        check=False,
    )
    assert completed_mock.returncode == 0, completed_mock.stderr
    mock = yaml.safe_load((mock_output / "mock_compile_manifest.json").read_text(encoding="utf-8"))
    assert mock["provenance"] == "mock"
    assert mock["status"] == "simulated"
    assert mock["simulated_mpk"] is None
