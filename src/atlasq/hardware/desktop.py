"""Desktop hardware adapters."""

from __future__ import annotations

import importlib.util
import platform
import sys
from typing import Any

import psutil

from atlasq.hardware.base import HardwareAdapter, HardwareAudit
from atlasq.provenance import Provenance


class DesktopCPUAdapter(HardwareAdapter):
    name = "desktop_cpu"
    kind = "desktop"
    description = "Local CPU reference using ONNXRuntime or PyTorch."

    @property
    def available(self) -> bool:
        return True

    @property
    def provenance(self) -> Provenance:
        return Provenance.MEASURED_DESKTOP

    async def audit(self) -> HardwareAudit:
        memory = psutil.virtual_memory()
        return HardwareAudit(
            adapter=self.name,
            available=True,
            provenance=self.provenance,
            checks={
                "platform": platform.platform(),
                "machine": platform.machine(),
                "processor": platform.processor(),
                "python": sys.version.split()[0],
                "cpu_count_logical": psutil.cpu_count(logical=True),
                "cpu_count_physical": psutil.cpu_count(logical=False),
                "memory_total_bytes": memory.total,
                "memory_available_bytes": memory.available,
            },
            notes=["Desktop CPU results are reference measurements, not Modalix results."],
        )


class DesktopCUDAAdapter(HardwareAdapter):
    name = "desktop_cuda"
    kind = "desktop"
    description = "Local NVIDIA GPU reference using PyTorch CUDA."

    @property
    def _torch(self) -> Any | None:
        if importlib.util.find_spec("torch") is None:
            return None
        import torch  # noqa: PLC0415

        return torch

    @property
    def available(self) -> bool:
        torch = self._torch
        return bool(torch is not None and torch.cuda.is_available())

    @property
    def provenance(self) -> Provenance:
        return Provenance.MEASURED_DESKTOP

    async def audit(self) -> HardwareAudit:
        torch = self._torch
        if torch is None:
            return HardwareAudit(
                adapter=self.name,
                available=False,
                provenance=Provenance.UNAVAILABLE,
                notes=["PyTorch is not installed in this environment."],
            )
        if not torch.cuda.is_available():
            return HardwareAudit(
                adapter=self.name,
                available=False,
                provenance=Provenance.UNAVAILABLE,
                checks={"torch_version": torch.__version__},
                notes=["CUDA is not available to PyTorch."],
            )

        device = torch.cuda.current_device()
        props = torch.cuda.get_device_properties(device)
        return HardwareAudit(
            adapter=self.name,
            available=True,
            provenance=self.provenance,
            checks={
                "torch_version": torch.__version__,
                "cuda_version": torch.version.cuda,
                "device_name": torch.cuda.get_device_name(device),
                "device_capability": f"{props.major}.{props.minor}",
                "total_memory_bytes": props.total_memory,
                "device_count": torch.cuda.device_count(),
            },
            notes=["Desktop GPU results are reference measurements, not Modalix results."],
        )
