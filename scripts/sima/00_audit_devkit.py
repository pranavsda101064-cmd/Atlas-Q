from __future__ import annotations

import argparse
import glob
import shutil
import subprocess
from pathlib import Path
from typing import Any

from atlasq.sima.common import (
    environment_snapshot,
    repo_root,
    timestamp_slug,
    utc_now,
    write_json,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Read-only SiMa DevKit audit.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/sima/audit"),
        help="Directory for the audit report.",
    )
    parser.add_argument("--timeout", type=int, default=30)
    return parser.parse_args()


def run_check(name: str, command: list[str], timeout: int) -> dict[str, Any]:
    path = shutil.which(command[0])
    record: dict[str, Any] = {
        "name": name,
        "command": command,
        "executable": path,
        "exit_code": 127,
        "stdout": "",
        "stderr": "",
    }
    if path is None:
        record["stderr"] = f"{command[0]} not found on PATH"
        return record
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        record["exit_code"] = 124
        record["stderr"] = f"timeout after {timeout}s"
        return record
    record.update(
        exit_code=completed.returncode,
        stdout=completed.stdout[-20000:],
        stderr=completed.stderr[-20000:],
    )
    return record


def sdk_inventory() -> list[dict[str, Any]]:
    candidates: list[Path] = []
    for key in ("SIMA_SDK_DIR", "PALETTE_SDK_DIR"):
        value = environment_snapshot((key,)).get(key)
        if value:
            candidates.append(Path(value).expanduser())
    for candidate in ("/opt/sima", "/opt/palette", "~/sima", "~/palette"):
        candidates.append(Path(candidate).expanduser())
    inventory = []
    seen = set()
    for candidate in candidates:
        resolved = candidate.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        entry: dict[str, Any] = {"path": str(resolved), "exists": resolved.is_dir(), "entries": []}
        if resolved.is_dir():
            try:
                entry["entries"] = sorted(
                    item.name + ("/" if item.is_dir() else "") for item in resolved.iterdir()
                )[:100]
            except PermissionError as exc:
                entry["error"] = str(exc)
        inventory.append(entry)
    return inventory


def python_package_inventory(python: str, timeout: int) -> dict[str, Any]:
    code = (
        "import importlib.metadata as m\n"
        "for name in ('sima','sima-cli','palette','neat','onnx','onnxruntime','torch','ultralytics'):\n"
        "    try:\n"
        "        print(f'{name}={m.version(name)}')\n"
        "    except Exception:\n"
        "        print(f'{name}=missing')\n"
    )
    record = run_check("python-packages", [python, "-c", code], timeout)
    packages = {}
    for line in record["stdout"].splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            packages[key] = value
    return {"command": record["command"], "exit_code": record["exit_code"], "packages": packages}


def main() -> None:
    args = parse_args()
    timeout = args.timeout
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    slug = timestamp_slug()

    python3 = shutil.which("python3")
    commands: list[tuple[str, list[str]]] = [
        ("uname", ["uname", "-a"]),
        ("hostname", ["hostname"]),
        ("date", ["date", "-u"]),
        ("nproc", ["nproc"]),
        ("lscpu", ["lscpu"]),
        ("free", ["free", "-h"]),
        ("disk", ["df", "-h"]),
        ("lsblk", ["lsblk"]),
        ("network", ["ip", "-brief", "addr"]),
        ("sockets", ["ss", "-ltn"]),
        ("usb", ["lsusb"]),
        ("pci", ["lspci"]),
        ("python3", ["python3", "--version"]),
        ("pip", ["python3", "-m", "pip", "--version"]),
        ("git", ["git", "--version"]),
        ("docker", ["docker", "images"]),
        ("podman", ["podman", "images"]),
        ("sima-cli-version", ["sima-cli", "--version"]),
        ("sima-cli-help", ["sima-cli", "--help"]),
        ("sima-version", ["sima", "--version"]),
        ("palette-help", ["palette", "--help"]),
    ]
    checks = [run_check(name, command, timeout) for name, command in commands]
    if python3:
        packages = python_package_inventory(python3, timeout)
    else:
        packages = {"packages": {}, "exit_code": 127, "command": ["python3", "-c", "..."]}

    os_release = ""
    os_release_path = Path("/etc/os-release")
    if os_release_path.exists():
        os_release = os_release_path.read_text(encoding="utf-8", errors="replace")

    payload = {
        "stage": "devkit_audit",
        "created_at": utc_now(),
        "repo_root": str(repo_root()),
        "read_only": True,
        "os_release": os_release,
        "checks": checks,
        "sdks": sdk_inventory(),
        "python_packages": packages,
        "environment": environment_snapshot(
            ("SIMA_SDK_DIR", "PALETTE_SDK_DIR", "PATH", "PYTHONPATH", "LD_LIBRARY_PATH", "VIRTUAL_ENV")
        ),
        "serial_devices": sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*")),
        "notes": [
            "This audit is read-only. It does not install, configure, compile, or flash anything.",
            "Exact SiMa commands must be confirmed from this output before executing wrappers.",
        ],
    }
    json_path = output / f"devkit_audit_{slug}.json"
    text_path = output / f"devkit_audit_{slug}.txt"
    write_json(json_path, payload)
    text_path.write_text(render_text(payload), encoding="utf-8")
    print(f"audit json: {json_path}")
    print(f"audit text: {text_path}")


def render_text(payload: dict[str, Any]) -> str:
    lines = [
        "# ATLAS-Q SiMa DevKit audit",
        f"created_at={payload['created_at']}",
        f"read_only={payload['read_only']}",
        "",
    ]
    if payload["os_release"]:
        lines.extend(["## /etc/os-release", payload["os_release"].strip(), ""])
    for check in payload["checks"]:
        lines.append(f"## {check['name']}")
        lines.append("$ " + " ".join(check["command"]))
        lines.append(f"exit_code={check['exit_code']}")
        if check["stdout"]:
            lines.extend(["--- stdout ---", check["stdout"].rstrip()])
        if check["stderr"]:
            lines.extend(["--- stderr ---", check["stderr"].rstrip()])
        lines.append("")
    lines.append("## SDK inventory")
    for entry in payload["sdks"]:
        lines.append(f"{entry['path']} exists={entry['exists']}")
        for item in entry["entries"]:
            lines.append(f"  {item}")
    lines.append("")
    lines.append("## Python packages")
    for key, value in payload["python_packages"]["packages"].items():
        lines.append(f"{key}={value}")
    lines.append("")
    lines.append("## Environment")
    for key, value in payload["environment"].items():
        lines.append(f"{key}={value}")
    lines.append("")
    lines.append("## Notes")
    lines.extend(payload["notes"])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
