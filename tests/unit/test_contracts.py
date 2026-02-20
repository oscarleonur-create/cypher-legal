from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from tests.factories import make_contract_data, make_contractor_data


async def _create_contractor(client: AsyncClient) -> str:
    resp = await client.post("/api/v1/contractors", json=make_contractor_data())
    assert resp.status_code == 201
    return resp.json()["id"]


# --- Contract CRUD ---


@pytest.mark.asyncio
async def test_create_contract(client: AsyncClient):
    cid = await _create_contractor(client)
    data = make_contract_data(cid)
    resp = await client.post("/api/v1/contracts", json=data)
    assert resp.status_code == 201
    body = resp.json()
    assert body["contractor_id"] == cid
    assert body["objeto"] == data["objeto"]
    assert body["phase"] == "pre_contractual"
    assert body["status"] == "draft"
    assert body["is_active"] is True


@pytest.mark.asyncio
async def test_create_contract_missing_contractor(client: AsyncClient):
    data = make_contract_data("00000000-0000-0000-0000-000000000000")
    resp = await client.post("/api/v1/contracts", json=data)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_get_contract(client: AsyncClient):
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/contracts/{contract_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == contract_id
    assert "contract_documents" in resp.json()


@pytest.mark.asyncio
async def test_list_contracts(client: AsyncClient):
    cid = await _create_contractor(client)
    await client.post("/api/v1/contracts", json=make_contract_data(cid))
    await client.post(
        "/api/v1/contracts",
        json=make_contract_data(cid, objeto="Otro contrato"),
    )

    resp = await client.get("/api/v1/contracts")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


@pytest.mark.asyncio
async def test_list_contracts_filter_by_contractor(client: AsyncClient):
    cid = await _create_contractor(client)
    await client.post("/api/v1/contracts", json=make_contract_data(cid))

    resp = await client.get("/api/v1/contracts", params={"contractor_id": cid})
    assert resp.status_code == 200
    assert resp.json()["total"] == 1

    resp2 = await client.get(
        "/api/v1/contracts",
        params={"contractor_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert resp2.json()["total"] == 0


@pytest.mark.asyncio
async def test_update_contract(client: AsyncClient):
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/contracts/{contract_id}",
        json={"rubro_presupuestal": "2.3.2.02.02.009", "cdp_number": "CDP-001"},
    )
    assert resp.status_code == 200
    assert resp.json()["rubro_presupuestal"] == "2.3.2.02.02.009"
    assert resp.json()["cdp_number"] == "CDP-001"


@pytest.mark.asyncio
async def test_delete_contract(client: AsyncClient):
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    resp = await client.delete(f"/api/v1/contracts/{contract_id}")
    assert resp.status_code == 200

    get_resp = await client.get(f"/api/v1/contracts/{contract_id}")
    assert get_resp.status_code == 404


# --- Contract Status ---


@pytest.mark.asyncio
async def test_contract_status_initial(client: AsyncClient):
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/contracts/{contract_id}/status")
    assert resp.status_code == 200
    body = resp.json()
    assert body["phase"] == "pre_contractual"
    assert body["status"] == "draft"
    assert body["can_advance_to_contractual"] is False
    assert len(body["missing_documents"]) == 9  # all doc types
    # Only requerimiento_tecnico should be available (no deps)
    assert any("requerimiento_tecnico" in s for s in body["next_steps"])


# --- Document Generation (static templates) ---


@pytest.mark.asyncio
async def test_generate_requerimiento_tecnico(client: AsyncClient):
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    resp = await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
        json={},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["contract_document"]["contract_doc_type"] == "requerimiento_tecnico"
    assert body["contract_document"]["generation_status"] == "completed"
    assert body["contract_document"]["generation_method"] == "static_template"


@pytest.mark.asyncio
async def test_generate_respects_dependencies(client: AsyncClient):
    """solicitud_cdp requires requerimiento_tecnico."""
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    # Try to generate solicitud_cdp without requerimiento_tecnico
    resp = await client.post(
        f"/api/v1/contracts/{contract_id}/documents/solicitud_cdp/generate",
        json={"rubro_presupuestal": "2.3.2.02.02.009", "fuente_financiacion": "inversion"},
    )
    assert resp.status_code == 400
    assert "Missing required documents" in resp.json()["error"]


@pytest.mark.asyncio
async def test_generate_solicitud_cdp_after_requerimiento(client: AsyncClient):
    cid = await _create_contractor(client)
    data = make_contract_data(cid, rubro_presupuestal="2.3.2.02.02.009")
    create_resp = await client.post("/api/v1/contracts", json=data)
    contract_id = create_resp.json()["id"]

    # Generate requerimiento first
    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
        json={},
    )

    # Now solicitud_cdp should work
    resp = await client.post(
        f"/api/v1/contracts/{contract_id}/documents/solicitud_cdp/generate",
        json={"fuente_financiacion": "inversion"},
    )
    assert resp.status_code == 201
    assert resp.json()["contract_document"]["contract_doc_type"] == "solicitud_cdp"


@pytest.mark.asyncio
async def test_cannot_generate_uploaded_doc_type(client: AsyncClient):
    """CDP type must be uploaded, not generated."""
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    resp = await client.post(
        f"/api/v1/contracts/{contract_id}/documents/cdp/generate",
        json={},
    )
    assert resp.status_code == 400
    assert "must be uploaded" in resp.json()["error"]


@pytest.mark.asyncio
async def test_duplicate_generation_blocked(client: AsyncClient):
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    # Generate requerimiento
    resp1 = await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
        json={},
    )
    assert resp1.status_code == 201

    # Try again without force
    resp2 = await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
        json={},
    )
    assert resp2.status_code == 400
    assert "already exists" in resp2.json()["error"]


@pytest.mark.asyncio
async def test_regenerate_endpoint(client: AsyncClient):
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    # Generate requerimiento
    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
        json={},
    )

    # Regenerate via dedicated endpoint
    resp = await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/regenerate",
        json={},
    )
    assert resp.status_code == 201


# --- Contract Documents List/Get ---


@pytest.mark.asyncio
async def test_list_contract_documents(client: AsyncClient):
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
        json={},
    )

    resp = await client.get(f"/api/v1/contracts/{contract_id}/documents")
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["contract_doc_type"] == "requerimiento_tecnico"


@pytest.mark.asyncio
async def test_get_specific_contract_document(client: AsyncClient):
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
        json={},
    )

    resp = await client.get(f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico")
    assert resp.status_code == 200
    assert resp.json()["contract_doc_type"] == "requerimiento_tecnico"


@pytest.mark.asyncio
async def test_download_contract_document(client: AsyncClient):
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
        json={},
    )

    resp = await client.get(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/download"
    )
    assert resp.status_code == 200
    assert "openxmlformats" in resp.headers.get("content-type", "")


# --- Status Progression ---


@pytest.mark.asyncio
async def test_status_progresses_after_generation(client: AsyncClient):
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    # Generate requerimiento
    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
        json={},
    )

    # Check status
    status_resp = await client.get(f"/api/v1/contracts/{contract_id}/status")
    body = status_resp.json()
    assert body["status"] == "requerimiento"
    assert "requerimiento_tecnico" not in body["missing_documents"]


@pytest.mark.asyncio
async def test_status_only_advances_forward(client: AsyncClient):
    """Status should never go backward even if a lower doc is regenerated."""
    cid = await _create_contractor(client)
    data = make_contract_data(cid, rubro_presupuestal="2.3.2.02.02.009")
    create_resp = await client.post("/api/v1/contracts", json=data)
    contract_id = create_resp.json()["id"]

    # Generate requerimiento -> status = requerimiento
    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
        json={},
    )
    # Generate solicitud_cdp -> status = cdp_solicitado
    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/solicitud_cdp/generate",
        json={"fuente_financiacion": "inversion"},
    )

    status_resp = await client.get(f"/api/v1/contracts/{contract_id}/status")
    assert status_resp.json()["status"] == "cdp_solicitado"

    # Regenerate requerimiento — status should NOT go back to "requerimiento"
    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/regenerate",
        json={},
    )
    status_resp2 = await client.get(f"/api/v1/contracts/{contract_id}/status")
    assert status_resp2.json()["status"] == "cdp_solicitado"


# --- Attach Endpoint ---


@pytest.mark.asyncio
async def test_attach_document(client: AsyncClient):
    """Attach an uploaded document to a contract."""
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    # Generate requerimiento first (CDP depends on requerimiento via solicitud_cdp path,
    # but estudios_sector depends on estudios_previos which depends on requerimiento)
    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
        json={},
    )

    # Upload a document to attach as estudios_sector (after estudios_previos)
    # First we need estudios_previos for estudios_sector dependency.
    # Instead, let's upload a document and attach it as CDP (no deps besides being uploaded type)
    # Actually CDP has no dependencies in DOCUMENT_DEPENDENCIES since it's not listed
    # Let's attach as estudios_sector — needs estudios_previos first.
    # Let's just use a mock approach: upload a doc, then attach as a type with met deps.

    # Upload a document for the contractor
    import io

    file_content = b"test document content"
    files = {"file": ("test.pdf", io.BytesIO(file_content), "application/pdf")}
    upload_resp = await client.post(
        f"/api/v1/contractors/{cid}/documents",
        files=files,
        data={"title": "Estudios del Sector", "document_type": "estudios_sector"},
    )
    assert upload_resp.status_code == 201
    document_id = upload_resp.json()["document"]["id"]

    # Need estudios_previos before we can attach estudios_sector.
    # Generate estudios_previos (AI type) — mock the Claude call.
    mock_result = {
        "content_bytes": b"PK\x03\x04mock docx content",
        "model": "claude-sonnet-4-20250514",
        "input_tokens": 100,
        "output_tokens": 200,
        "processing_time_ms": 500,
    }
    with patch(
        "app.generation.claude_generator.generate_document_content",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/estudios_previos/generate",
            json={},
        )
        assert resp.status_code == 201

    # Now attach estudios_sector
    attach_resp = await client.post(
        f"/api/v1/contracts/{contract_id}/documents/estudios_sector/attach",
        json={"document_id": document_id},
    )
    assert attach_resp.status_code == 201
    body = attach_resp.json()
    assert body["contract_doc_type"] == "estudios_sector"
    assert body["generation_method"] == "uploaded"
    assert body["generation_status"] == "completed"


@pytest.mark.asyncio
async def test_attach_rejects_missing_dependencies(client: AsyncClient):
    """Attach endpoint should reject if dependencies are not met."""
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    # Upload a document
    import io

    files = {"file": ("test.pdf", io.BytesIO(b"content"), "application/pdf")}
    upload_resp = await client.post(
        f"/api/v1/contractors/{cid}/documents",
        files=files,
        data={"title": "Test", "document_type": "other"},
    )
    document_id = upload_resp.json()["document"]["id"]

    # Try to attach as estudios_sector without estudios_previos
    resp = await client.post(
        f"/api/v1/contracts/{contract_id}/documents/estudios_sector/attach",
        json={"document_id": document_id},
    )
    assert resp.status_code == 400
    assert "Missing required documents" in resp.json()["error"]


@pytest.mark.asyncio
async def test_attach_rejects_invalid_doc_type(client: AsyncClient):
    """Attach endpoint should reject invalid doc types."""
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    resp = await client.post(
        f"/api/v1/contracts/{contract_id}/documents/invalid_type/attach",
        json={"document_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert resp.status_code == 400
    assert "Invalid document type" in resp.json()["error"]


# --- AI Generation (mocked) ---


@pytest.mark.asyncio
async def test_ai_generation_mocked(client: AsyncClient):
    """Test AI generation path with mocked Claude API."""
    cid = await _create_contractor(client)
    create_resp = await client.post("/api/v1/contracts", json=make_contract_data(cid))
    contract_id = create_resp.json()["id"]

    # Generate requerimiento first (dependency for estudios_previos)
    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
        json={},
    )

    mock_result = {
        "content_bytes": b"PK\x03\x04mock docx",
        "model": "claude-sonnet-4-20250514",
        "input_tokens": 500,
        "output_tokens": 1000,
        "processing_time_ms": 2000,
    }

    with patch(
        "app.generation.claude_generator.generate_document_content",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        resp = await client.post(
            f"/api/v1/contracts/{contract_id}/documents/estudios_previos/generate",
            json={},
        )
    assert resp.status_code == 201
    body = resp.json()
    assert body["contract_document"]["generation_method"] == "claude_ai"
    assert body["contract_document"]["claude_model_used"] == "claude-sonnet-4-20250514"
    assert body["contract_document"]["claude_input_tokens"] == 500
    assert body["contract_document"]["claude_output_tokens"] == 1000
    assert body["contract_document"]["processing_time_ms"] == 2000


# --- Phase Auto-Advancement ---


@pytest.mark.asyncio
async def test_phase_advances_to_contractual(client: AsyncClient):
    """Phase should advance from pre_contractual to contractual when all 5 pre-contractual docs are done."""
    cid = await _create_contractor(client)
    data = make_contract_data(cid, rubro_presupuestal="2.3.2.02.02.009")
    create_resp = await client.post("/api/v1/contracts", json=data)
    contract_id = create_resp.json()["id"]

    # 1. requerimiento_tecnico (static)
    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/requerimiento_tecnico/generate",
        json={},
    )

    # 2. solicitud_cdp (static)
    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/solicitud_cdp/generate",
        json={"fuente_financiacion": "inversion"},
    )

    mock_result = {
        "content_bytes": b"PK\x03\x04mock",
        "model": "claude-sonnet-4-20250514",
        "input_tokens": 100,
        "output_tokens": 200,
        "processing_time_ms": 500,
    }

    # 3. estudios_previos (AI)
    with patch(
        "app.generation.claude_generator.generate_document_content",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        await client.post(
            f"/api/v1/contracts/{contract_id}/documents/estudios_previos/generate",
            json={},
        )

    # 4. estudios_sector (uploaded — attach)
    import io

    files = {"file": ("sector.pdf", io.BytesIO(b"sector content"), "application/pdf")}
    upload_resp = await client.post(
        f"/api/v1/contractors/{cid}/documents",
        files=files,
        data={"title": "Estudios del Sector", "document_type": "estudios_sector"},
    )
    document_id = upload_resp.json()["document"]["id"]
    await client.post(
        f"/api/v1/contracts/{contract_id}/documents/estudios_sector/attach",
        json={"document_id": document_id},
    )

    # Verify still pre_contractual (need 5th doc)
    status_resp = await client.get(f"/api/v1/contracts/{contract_id}/status")
    assert status_resp.json()["phase"] == "pre_contractual"

    # 5. certificado_inexistencia (AI)
    with patch(
        "app.generation.claude_generator.generate_document_content",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        await client.post(
            f"/api/v1/contracts/{contract_id}/documents/certificado_inexistencia/generate",
            json={},
        )

    # Now should be contractual
    status_resp2 = await client.get(f"/api/v1/contracts/{contract_id}/status")
    assert status_resp2.json()["phase"] == "contractual"
    assert status_resp2.json()["can_advance_to_contractual"] is True


# --- Validation ---


@pytest.mark.asyncio
async def test_contract_create_validation(client: AsyncClient):
    """ContractCreate validators should reject invalid values."""
    cid = await _create_contractor(client)

    # valor_total <= 0
    data = make_contract_data(cid, valor_total="0")
    resp = await client.post("/api/v1/contracts", json=data)
    assert resp.status_code == 422

    # plazo_meses <= 0
    data = make_contract_data(cid, plazo_meses=0)
    resp = await client.post("/api/v1/contracts", json=data)
    assert resp.status_code == 422

    # year out of range
    data = make_contract_data(cid, year=1999)
    resp = await client.post("/api/v1/contracts", json=data)
    assert resp.status_code == 422
