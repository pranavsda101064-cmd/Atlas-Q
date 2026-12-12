"""Hardware adapter registry."""

from __future__ import annotations

from atlasq.config import Settings
from atlasq.hardware.base import HardwareAdapter
from atlasq.hardware.desktop import DesktopCPUAdapter, DesktopCUDAAdapter
from atlasq.hardware.mock import SimaImportAdapter, SimaMockAdapter
from atlasq.hardware.remote import SimaRemoteAdapter


def build_adapters(settings: Settings) -> list[HardwareAdapter]:
    return [
        DesktopCPUAdapter(),
        DesktopCUDAAdapter(),
        SimaMockAdapter(),
        SimaImportAdapter(),
        SimaRemoteAdapter(settings),
    ]


def get_adapter(name: str, settings: Settings) -> HardwareAdapter | None:
    for adapter in build_adapters(settings):
        if adapter.name == name:
            return adapter
    return None
