from __future__ import annotations


def test_dataset_crud(client):
    payload = {
        "name": "faultseg",
        "version": "v1",
        "source_uri": "https://zenodo.org/records/13162335",
        "license": "CC BY 4.0",
        "image_count": 100,
        "class_count": 4,
        "classes": ["Wheel", "Shelling", "Discoloration", "Cracks/Scratches"],
        "manifest": {"split": {"train": 70, "val": 20, "test": 10}},
    }
    created = client.post("/api/datasets", json=payload)
    assert created.status_code == 201
    body = created.json()
    assert body["id"].startswith("ds_")
    assert body["name"] == "faultseg"

    listed = client.get("/api/datasets")
    assert listed.status_code == 200
    assert any(item["id"] == body["id"] for item in listed.json())

    fetched = client.get(f"/api/datasets/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["class_count"] == 4


def test_dataset_not_found(client):
    assert client.get("/api/datasets/ds_missing").status_code == 404
