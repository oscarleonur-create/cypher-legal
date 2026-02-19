from __future__ import annotations

import pytest
from httpx import AsyncClient

from tests.factories import make_contractor_data, make_declaration_data, make_work_experience_data


@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_create_contractor(client: AsyncClient):
    data = make_contractor_data()
    resp = await client.post("/api/v1/contractors", json=data)
    assert resp.status_code == 201
    body = resp.json()
    assert body["cedula_number"] == "1234567890"
    assert body["first_name"] == "Juan"
    assert body["email"] == "juan.perez@example.com"
    assert body["is_active"] is True
    assert "id" in body


@pytest.mark.asyncio
async def test_create_contractor_duplicate_cedula(client: AsyncClient):
    data = make_contractor_data()
    resp1 = await client.post("/api/v1/contractors", json=data)
    assert resp1.status_code == 201

    data2 = make_contractor_data(email="other@example.com")
    resp2 = await client.post("/api/v1/contractors", json=data2)
    assert resp2.status_code == 409


@pytest.mark.asyncio
async def test_list_contractors(client: AsyncClient):
    await client.post("/api/v1/contractors", json=make_contractor_data())
    await client.post(
        "/api/v1/contractors",
        json=make_contractor_data(
            cedula_number="9876543210", email="maria@example.com", first_name="Maria"
        ),
    )

    resp = await client.get("/api/v1/contractors")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


@pytest.mark.asyncio
async def test_list_contractors_search(client: AsyncClient):
    await client.post("/api/v1/contractors", json=make_contractor_data())
    await client.post(
        "/api/v1/contractors",
        json=make_contractor_data(
            cedula_number="9876543210",
            email="maria@example.com",
            first_name="Maria",
            last_name="Garcia",
        ),
    )

    resp = await client.get("/api/v1/contractors", params={"search": "Maria"})
    assert resp.status_code == 200
    assert resp.json()["total"] == 1


@pytest.mark.asyncio
async def test_get_contractor(client: AsyncClient):
    create_resp = await client.post("/api/v1/contractors", json=make_contractor_data())
    cid = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/contractors/{cid}")
    assert resp.status_code == 200
    assert resp.json()["id"] == cid


@pytest.mark.asyncio
async def test_update_contractor(client: AsyncClient):
    create_resp = await client.post("/api/v1/contractors", json=make_contractor_data())
    cid = create_resp.json()["id"]

    resp = await client.patch(f"/api/v1/contractors/{cid}", json={"phone": "+573009999999"})
    assert resp.status_code == 200
    assert resp.json()["phone"] == "+573009999999"


@pytest.mark.asyncio
async def test_soft_delete_contractor(client: AsyncClient):
    create_resp = await client.post("/api/v1/contractors", json=make_contractor_data())
    cid = create_resp.json()["id"]

    resp = await client.delete(f"/api/v1/contractors/{cid}")
    assert resp.status_code == 200

    get_resp = await client.get(f"/api/v1/contractors/{cid}")
    assert get_resp.json()["is_active"] is False


@pytest.mark.asyncio
async def test_work_experience_crud(client: AsyncClient):
    create_resp = await client.post("/api/v1/contractors", json=make_contractor_data())
    cid = create_resp.json()["id"]

    # Create
    exp_data = make_work_experience_data()
    exp_resp = await client.post(f"/api/v1/contractors/{cid}/experiences", json=exp_data)
    assert exp_resp.status_code == 201
    eid = exp_resp.json()["id"]

    # List
    list_resp = await client.get(f"/api/v1/contractors/{cid}/experiences")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    # Get
    get_resp = await client.get(f"/api/v1/contractors/{cid}/experiences/{eid}")
    assert get_resp.status_code == 200
    assert get_resp.json()["entity_name"] == "Alcaldia de Bogota"

    # Update
    upd_resp = await client.patch(
        f"/api/v1/contractors/{cid}/experiences/{eid}",
        json={"position_title": "Director de Obra"},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["position_title"] == "Director de Obra"

    # Delete
    del_resp = await client.delete(f"/api/v1/contractors/{cid}/experiences/{eid}")
    assert del_resp.status_code == 200


@pytest.mark.asyncio
async def test_declaration_crud(client: AsyncClient):
    create_resp = await client.post("/api/v1/contractors", json=make_contractor_data())
    cid = create_resp.json()["id"]

    # Create
    decl_data = make_declaration_data()
    decl_resp = await client.post(f"/api/v1/contractors/{cid}/declarations", json=decl_data)
    assert decl_resp.status_code == 201
    did = decl_resp.json()["id"]

    # List
    list_resp = await client.get(f"/api/v1/contractors/{cid}/declarations")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    # Get
    get_resp = await client.get(f"/api/v1/contractors/{cid}/declarations/{did}")
    assert get_resp.status_code == 200

    # Update
    upd_resp = await client.patch(
        f"/api/v1/contractors/{cid}/declarations/{did}",
        json={"name": "Updated declaration"},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["name"] == "Updated declaration"

    # Delete
    del_resp = await client.delete(f"/api/v1/contractors/{cid}/declarations/{did}")
    assert del_resp.status_code == 200
