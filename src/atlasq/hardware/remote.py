"""Remote SiMa adapter stub.

The adapter is intentionally inert in the local-first build. It records what
would be contacted, but does not open SSH connections or run hardware commands.
"""

from __future__ import annotations

from atlasq.config import Settings
from atlasq.hardware.base import HardwareAdapter, HardwareAudit
from atlasq.provenance import Provenance


class SimaRemoteAdapter(HardwareAdapter):
    name = "sima_remote"
    kind = "sima"
    description = "Disabled-by-default SSH adapter for a user-owned SiMa build host."

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def available(self) -> bool:
        return bool(
            self.settings.sima_remote_enabled
            and self.settings.sima_ssh_host
            and self.settings.sima_ssh_user
        )

    @property
    def provenance(self) -> Provenance:
        return Provenance.UNAVAILABLE

    async def audit(self) -> HardwareAudit:
        notes = [
            "Remote execution is disabled by default.",
            "No SSH connection was attempted.",
            "Use scripts/sima on the build host and import the result bundle.",
        ]
        if not self.settings.sima_remote_enabled:
            notes.append("Set ATLASQ_SIMA_REMOTE_ENABLED=true only after review.")
        return HardwareAudit(
            adapter=self.name,
            available=self.available,
            provenance=Provenance.UNAVAILABLE,
            checks={
                "enabled": self.settings.sima_remote_enabled,
                "ssh_host_configured": bool(self.settings.sima_ssh_host),
                "ssh_user_configured": bool(self.settings.sima_ssh_user),
                "devkit_host_configured": bool(self.settings.sima_devkit_host),
            },
            notes=notes,
        )
