import uuid

from sqlalchemy import update

from app.models import Job


def create_job(client, **overrides):
    body = {"job_type": "send_email", "payload": {"to": "a@b.com"}}
    body.update(overrides)
    return client.post("/jobs", json=body)


def test_create_job_returns_pending_job(client):
    response = create_job(client)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "PENDING"
    assert data["attempts"] == 0
    assert data["max_attempts"] == 3
    assert data["payload"] == {"to": "a@b.com"}
    uuid.UUID(data["id"])


def test_create_job_rejects_naive_run_at(client):
    response = create_job(client, run_at="2026-12-05T10:00:00")
    assert response.status_code == 422


def test_create_job_rejects_invalid_max_attempts(client):
    assert create_job(client, max_attempts=50).status_code == 422
    assert create_job(client, max_attempts=0).status_code == 422


def test_get_job_returns_created_job(client):
    job_id = create_job(client).json()["id"]
    response = client.get(f"/jobs/{job_id}")
    assert response.status_code == 200
    assert response.json()["id"] == job_id


def test_get_unknown_job_returns_404(client):
    response = client.get(f"/jobs/{uuid.uuid4()}")
    assert response.status_code == 404


def test_list_jobs_filters_by_status(client):
    keep_id = create_job(client).json()["id"]
    cancel_id = create_job(client).json()["id"]
    client.post(f"/jobs/{cancel_id}/cancel")

    pending = client.get("/jobs", params={"status": "PENDING"}).json()
    assert [job["id"] for job in pending] == [keep_id]

    cancelled = client.get("/jobs", params={"status": "CANCELLED"}).json()
    assert [job["id"] for job in cancelled] == [cancel_id]


def test_cancel_pending_job(client):
    job_id = create_job(client).json()["id"]
    response = client.post(f"/jobs/{job_id}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"
    assert response.json()["finished_at"] is not None


def test_cancel_twice_returns_409(client):
    job_id = create_job(client).json()["id"]
    client.post(f"/jobs/{job_id}/cancel")
    assert client.post(f"/jobs/{job_id}/cancel").status_code == 409


def test_cancel_unknown_job_returns_404(client):
    assert client.post(f"/jobs/{uuid.uuid4()}/cancel").status_code == 404


def test_cancel_running_job_returns_409(client, db_session):
    job_id = create_job(client).json()["id"]
    db_session.execute(
        update(Job).where(Job.id == uuid.UUID(job_id)).values(status="RUNNING")
    )
    db_session.commit()

    response = client.post(f"/jobs/{job_id}/cancel")
    assert response.status_code == 409
    assert client.get(f"/jobs/{job_id}").json()["status"] == "RUNNING"