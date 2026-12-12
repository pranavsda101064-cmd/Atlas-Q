"""Provenance labels for benchmark evidence."""

from __future__ import annotations

from enum import StrEnum


class Provenance(StrEnum):
    """How a result was produced.

    This is deliberately separate from job lifecycle state. A job can succeed
    while its result is still marked unavailable or unsupported.
    """

    MEASURED_HARDWARE = "measured_hardware"
    MEASURED_DESKTOP = "measured_desktop"
    SIMULATED = "simulated"
    MOCK = "mock"
    UNAVAILABLE = "unavailable"
    UNSUPPORTED = "unsupported"

    @classmethod
    def parse(cls, value: str | Provenance) -> Provenance:
        if isinstance(value, cls):
            return value
        return cls(value)


def is_hardware_evidence(value: Provenance) -> bool:
    return value is Provenance.MEASURED_HARDWARE
