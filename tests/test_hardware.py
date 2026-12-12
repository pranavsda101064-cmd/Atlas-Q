from __future__ import annotations


def test_list_hardware(client):
    response = client.get("/api/hardware")
    assert response.status_code == 200
    names = {item["name"] for item in response.json()}
    assert {"desktop_cpu", "desktop_cuda", "sima_mock", "sima_import", "sima_remote"} <= names


def test_mock_audit_is_marked_mock(client):
    response = client.post("/api/hardware/sima_mock/audit")
    assert response.status_code == 200
    body = response.json()
    assert body["available"] is True
    assert body["provenance"] == "mock"


def test_remote_adapter_does_not_connect(client):
    response = client.post("/api/hardware/sima_remote/audit")
    assert response.status_code == 200
    body = response.json()
    assert body["available"] is False
    assert body["provenance"] == "unavailable"
    assert body["checks"]["enabled"] is False


def test_unknown_hardware(client):
    response = client.get("/api/hardware/does_not_exist")
    assert response.status_code == 404
