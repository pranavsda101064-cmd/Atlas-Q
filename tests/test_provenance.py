from __future__ import annotations

import pytest

from atlasq.provenance import Provenance, is_hardware_evidence


def test_provenance_parse():
    assert Provenance.parse("measured_hardware") is Provenance.MEASURED_HARDWARE
    assert Provenance.parse(Provenance.MOCK) is Provenance.MOCK


def test_invalid_provenance():
    with pytest.raises(ValueError):
        Provenance.parse("definitely_real")


def test_only_hardware_is_hardware_evidence():
    assert is_hardware_evidence(Provenance.MEASURED_HARDWARE)
    assert not is_hardware_evidence(Provenance.MEASURED_DESKTOP)
    assert not is_hardware_evidence(Provenance.MOCK)
