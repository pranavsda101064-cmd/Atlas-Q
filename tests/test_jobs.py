from __future__ import annotations

import time


def test_demo_job_lifecycle(client):
    response = client.post("/api/jobs/demo", json={"message": "test"})
    assert response.status_code == 202
    job_id = response.json()["id"]

    deadline = time.time() + 5
    job = None
    while time.time() < deadline:
        fetched = client.get(f"/api/jobs/{job_id}")
        assert fetched.status_code == 200
        job = fetched.json()
        if job["status"] in {"succeeded", "failed", "cancelled", "interrupted"}:
            break
        time.sleep(0.05)

    assert job is not None
    assert job["status"] == "succeeded"
    assert job["progress"] == 100
    assert job["result"]["provenance"] == "mock"


def test_cancel_terminal_job_conflicts(client):
    response = client.post("/api/jobs/demo", json={"message": "cancel test"})
    job_id = response.json()["id"]

    deadline = time.time() + 5
    while time.time() < deadline:
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in {"succeeded", "failed", "cancelled", "interrupted"}:
            break
        time.sleep(0.05)

    cancel = client.post(f"/api/jobs/{job_id}/cancel")
    assert cancel.status_code == 409


def test_job_not_found(client):
    assert client.get("/api/jobs/job_missing").status_code == 404
