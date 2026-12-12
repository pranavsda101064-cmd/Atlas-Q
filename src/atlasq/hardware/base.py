"""Hardware adapter interfaces."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from atlasq.provenance import Provenance


@dataclass
class HardwareAudit:
    adapter: str
    available: bool
    provenance: Provenance
    checks: dict[str, Any] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "adapter": self.adapter,
            "available": self.available,
            "provenance": self.provenance.value,
            "checks": self.checks,
            "notes": self.notes,
        }


class HardwareAdapter(ABC):
    name: str
    kind: str
    description: str

    @property
    @abstractmethod
    def available(self) -> bool:
        raise NotImplementedError

    @property
    @abstractmethod
    def provenance(self) -> Provenance:
        raise NotImplementedError

    @abstractmethod
    async def audit(self) -> HardwareAudit:
        raise NotImplementedError

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind,
            "description": self.description,
            "available": self.available,
            "provenance": self.provenance.value,
        }
