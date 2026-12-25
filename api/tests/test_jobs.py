import pytest

JOB = {"customer_name": "Sam Sample", "appliance": "boiler", "urgency": "urgent"}


def add_job(client, **extra):
    reply = client.post("/api/jobs", json={**JOB, **extra})
    assert reply.status_code == 201
    return reply.json()


def test_jobs_need_sign_in(new_client):
    client = new_client()
    assert client.get("/api/jobs").status_code == 401
    assert client.post("/api/jobs", json=JOB).status_code == 401


def test_new_job_waits_for_review(new_client):
    job = add_job(new_client("ana"))
    assert job["status"] == "needs_review"
    assert job["phone"] is None


def test_list_is_newest_first_and_can_be_filtered(new_client):
    client = new_client("ana")
    first, second = add_job(client), add_job(client)
    client.post(f"/api/jobs/{first['id']}/approve")
    ids = [job["id"] for job in client.get("/api/jobs").json()]
    assert ids == [second["id"], first["id"]]
    approved = client.get("/api/jobs?status=approved").json()
    assert [job["id"] for job in approved] == [first["id"]]


@pytest.mark.parametrize(
    ("method", "path"),
    [("GET", ""), ("PATCH", ""), ("POST", "/approve"), ("POST", "/reject")],
)
def test_other_companies_cannot_reach_a_job(new_client, method, path):
    ana, ben = new_client("ana"), new_client("ben")
    url = f"/api/jobs/{add_job(ana)['id']}"
    body = {"phone": "555-0100"} if method == "PATCH" else None
    assert ben.request(method, url + path, json=body).status_code == 404
    assert ben.get("/api/jobs").json() == []
    assert ana.get(url).json()["status"] == "needs_review"


def test_unclear_fields_block_approval_until_checked(new_client):
    client = new_client("ana")
    job = add_job(client, unclear_fields=["phone", "address"])
    url = f"/api/jobs/{job['id']}"

    refused = client.post(f"{url}/approve")
    assert refused.status_code == 409
    assert "phone, address" in refused.json()["detail"]

    # Filling one in, and confirming the other is empty, both count as checked.
    edited = client.patch(url, json={"phone": "555-0100", "address": None}).json()
    assert edited["unclear_fields"] == []
    assert edited["customer_name"] == "Sam Sample"

    approved = client.post(f"{url}/approve").json()
    assert approved["status"] == "approved"
    assert approved["decided_by"] and approved["decided_at"]


@pytest.mark.parametrize("decision", ["approve", "reject"])
def test_a_decided_job_cannot_change(new_client, decision):
    client = new_client("ana")
    url = f"/api/jobs/{add_job(client)['id']}"
    assert client.post(f"{url}/{decision}").status_code == 200
    assert client.patch(url, json={"phone": "555-0100"}).status_code == 409
    assert client.post(f"{url}/approve").status_code == 409
    assert client.post(f"{url}/reject").status_code == 409


@pytest.mark.parametrize(
    "bad",
    [{"urgency": "whenever"}, {"unclear_fields": ["shoe_size"]}, {"status": "approved"}],
)
def test_bad_input_is_refused(new_client, bad):
    assert new_client("ana").post("/api/jobs", json={**JOB, **bad}).status_code == 422
