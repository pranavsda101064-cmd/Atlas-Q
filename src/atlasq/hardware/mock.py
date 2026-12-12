"""Mock and imported-result adapters."""

from __future__ import annotations

from atlasq.hardware.base import HardwareAdapter, HardwareAudit
from atlasq.provenance import Provenance


class SimaMockAdapter(HardwareAdapter):
    name = "sima_mock"
    kind = "sima"
    description = "Deterministic SiMa adapter for UI development and tests."

    @property
    def available(self) -> bool:
        return True

    @property
    def provenance(self) -> Provenance:
        return Provenance.MOCK

    async def audit(self) -> HardwareAudit:
        return HardwareAudit(
            adapter=self.name,
            available=True,
            provenance=self.provenance,
            checks={
                "simulated_device": "Modalix Mock",
                "simulated_compiler": "mock-afe",
                "simulated_runtime": "mock-pyneat",
            },
            notes=[
                "Mock adapter only. Never use these values as hardware evidence.",
                "No SiMa hardware was contacted.",
            ],
        )


class SimaImportAdapter(HardwareAdapter):
    name = "sima_import"
    kind = "sima"
    description = "Import result bundles produced by the user on a real SiMa host."

    @property
    def available(self) -> bool:
        return True

    @property
    def provenance(self) -> Provenance:
        return Provenance.MEASURED_HARDWARE

    async def audit(self) -> HardwareAudit:
        return HardwareAudit(
            adapter=self.name,
            available=True,
            provenance=Provenance.UNAVAILABLE,
            checks={"import_ready": True},
            notes=[
                "No bundle has been imported yet.",
                "Imported data is marked measured_hardware only after validation.",
            ],
        )
